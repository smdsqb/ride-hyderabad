// Everything past the detailed tiles. (1) One instanced patch per far tile that holds map, heights from the height grid, colour from a picture of its area
// seen from above. (2) The country round and between the areas as plain ground, 6 km past every border. (3) The skyline: real buildings as plain boxes.
// All three are baked by bake/far_bake.py; sources are listed there. Which tiles, whose picture and how far: far/frame.ts.
import { open } from '../core/pack.ts'
import { early } from '../core/early'
import { BoxGeometry, BufferAttribute, BufferGeometry, DataTexture, DynamicDrawUsage, FloatType, Frustum, InstancedBufferAttribute, InstancedBufferGeometry, InstancedInterleavedBuffer, InterleavedBufferAttribute, LinearFilter, LinearMipmapLinearFilter, Matrix4, Mesh, MeshStandardNodeMaterial, NearestFilter, RedFormat, SRGBColorSpace, Sphere, Texture, Vector2, Vector3 } from 'three/webgpu'
import { attribute, float, floor, Fn, fract, int, ivec2, max, mix, normalize, normalGeometry, positionGeometry, sin, smoothstep, step, texture, transformNormalToView, uniform, varying, vec2, vec3 } from 'three/tsl'
import type { Ctx } from '../core/types'
import { AREAS, TILE } from '../core/geo'
import { country, groups, pictured, RING, TILES, type Country } from './far/frame.ts'
import { dimLight, type GroundMats } from './material'
import ringUrl from './far/ring.webp?url'
import ringSmall from './far/ring.s.webp?url'
import ringBin from './far/ring.bin?url'
import blocksBin from './far/blocks.bin?url'
const T = (v: any): any => v
/** Night light on ground too far off for the map of lamps: the glow of the city plus the average of many lamp pools. guess: set by eye to meet the near ground without a step. */
const NIGHT = vec3(0.19, 0.17, 0.145)
/** Pictures of the areas from above, by area. One that has none yet is shown by the country's picture. */
const OVER = import.meta.glob<string>('./far/over-*.webp', { query: '?url', import: 'default', eager: true })
/** Ground heights the patches ask for: 16 m apart over all tiles, which is all a patch has corners for. */
const HS = 16, HX = Math.min(...TILES.map(t => t.i)) * TILE - HS, HZ = Math.min(...TILES.map(t => t.j)) * TILE - HS, HN = (Math.max(...TILES.map(t => t.i + 1)) * TILE - HX) / HS + 2, HM = (Math.max(...TILES.map(t => t.j + 1)) * TILE - HZ) / HS + 2
interface Patches { mesh: Mesh; off: InstancedBufferAttribute; tiles: number[] }
const picture = async (url: string) => { const b = await (await fetch(url)).blob(), im = await createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), t = new Texture(im as any); t.colorSpace = SRGBColorSpace; t.flipY = false; t.generateMipmaps = true; t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.anisotropy = 8; t.premultiplyAlpha = false; t.name = 'far ' + im.width + ' x ' + im.height; t.userData.squeeze = 'colour'; t.needsUpdate = true; return { t, bytes: b.size } }
const binary = async (url: string) => {
  const res = await fetch(url)
  if (!res.ok) throw Error(url + ' ' + res.status)
  return open(await res.arrayBuffer())
}
export class FarGround {
  private covered = new Uint8Array(TILES.length); private lo = new Float32Array(TILES.length); private hi = new Float32Array(TILES.length); private nr = new Map(TILES.map((t, k) => [t.i + '_' + t.j, k])); private sets: Patches[] = []; private fr = new Frustum(); private pm = new Matrix4(); private sp = new Sphere(new Vector3(), 1); visible = 0; blocks = 0
  private ctx: Ctx; private mats: GroundMats
  constructor(ctx: Ctx, mats: GroundMats) { this.ctx = ctx; this.mats = mats }
  cover(i: number, j: number, on: boolean) { const k = this.nr.get(i + '_' + j); if (k !== undefined) this.covered[k] = on ? 1 : 0 }
  async init() {
    const g = this.ctx.ground, half = this.ctx.quality.small ? '.s.webp' : '.webp'; if (!g.nx) return
    const [ring, rb, bb, ...over] = await Promise.all([picture(half === '.webp' ? ringUrl : ringSmall), binary(ringBin), binary(blocksBin), ...AREAS.map(a => OVER[`./far/over-${a.id}${half}`]).map(u => u ? picture(u) : null)]); this.ctx.assets.bytes += ring.bytes + rb.byteLength + bb.byteLength + over.reduce((n, o) => n + (o?.bytes ?? 0), 0); early(this.ctx, ring.t, ...over.map(o => o?.t))
    const own = (x: number, z: number) => g.h[Math.max(0, Math.min(g.nz - 1, Math.round((z - g.z0) / g.step))) * g.nx + Math.max(0, Math.min(g.nx - 1, Math.round((x - g.x0) / g.step)))] / 100, X1 = g.x0 + (g.nx - 1) * g.step, Z1 = g.z0 + (g.nz - 1) * g.step
    const f = new Float32Array(HN * HM); for (let v = 0, k = 0; v < HM; v++) for (let u = 0; u < HN; u++) f[k++] = own(HX + u * HS, HZ + v * HS)
    const ht = new DataTexture(f, HN, HM, RedFormat, FloatType); ht.minFilter = ht.magFilter = NearestFilter; ht.needsUpdate = true
    TILES.forEach((t, k) => { const a = (t.i * TILE - HX) / HS, b = (t.j * TILE - HZ) / HS; let l = 1e9, h = -1e9; for (let v = 0; v <= 16; v++) for (let u = 0; u <= 16; u++) { const y = f[(b + v) * HN + a + u]; l = Math.min(l, y); h = Math.max(h, y) } this.lo[k] = l; this.hi[k] = h })
    // One patch: 16 x 16 cells of 16 m, with a skirt.
    const N = 16, pos: number[] = [], idx: number[] = []; for (let z = 0; z <= N; z++) for (let x = 0; x <= N; x++) pos.push(x / N, 0, z / N); for (let z = 0; z < N; z++) for (let x = 0; x < N; x++) { const a = z * (N + 1) + x; idx.push(a, a + N + 1, a + 1, a + 1, a + N + 1, a + N + 2) }
    const rim: number[] = []; for (let x = 0; x < N; x++) rim.push(x); for (let z = 0; z < N; z++) rim.push(z * (N + 1) + N); for (let x = N; x > 0; x--) rim.push(N * (N + 1) + x); for (let z = N; z > 0; z--) rim.push(z * (N + 1)); const s0 = pos.length / 3; for (const r of rim) pos.push(pos[r * 3], -1, pos[r * 3 + 2]); rim.forEach((r, k) => { const q = rim[(k + 1) % rim.length], a = s0 + k, b = s0 + (k + 1) % rim.length; idx.push(r, q, a, q, b, a) })
    const at0 = new BufferAttribute(new Float32Array(pos), 3)
    AREAS.forEach((_, area) => { const box = pictured(area), tiles = TILES.flatMap((t, k) => t.area === area ? [k] : []); if (box) this.sets.push(this.patches(at0, idx, ht, tiles, over[area] ? { t: over[area]!.t, x: box[0] * TILE, z: box[1] * TILE, w: (box[2] - box[0]) * TILE, h: (box[3] - box[1]) * TILE } : { t: ring.t, x: RING.x0, z: RING.z0, w: RING.x1 - RING.x0, h: RING.z1 - RING.z0 })) })
    this.ring(ring.t, country((x, z) => x >= g.x0 && x <= X1 && z >= g.z0 && z <= Z1 ? own(x, z) : NaN, new Int16Array(rb))); this.skyline(bb); this.cull()
  }
  /** The far tiles of one area. The areas share one shader: only the picture and where it lies differ. */
  private patches(at0: BufferAttribute, idx: number[], ht: DataTexture, tiles: number[], from: { t: Texture; x: number; z: number; w: number; h: number }): Patches {
    const geo = new InstancedBufferGeometry(); geo.setAttribute('position', at0); geo.setIndex(idx); const off = new InstancedBufferAttribute(new Float32Array(tiles.length * 2), 2); off.setUsage(DynamicDrawUsage); geo.setAttribute('off', off); geo.instanceCount = 0
    const m = new MeshStandardNodeMaterial(); m.name = 'ground-far'; m.metalness = 0; const h = texture(ht) as any
    const at = (p: any) => T(h.load(ivec2(int(T(p.x).clamp(0, HN - 1)), int(T(p.y).clamp(0, HM - 1)))).x)
    const o = T(attribute('off', 'vec2')), p = T(positionGeometry), xz = T(vec2(p.x, p.z).mul(TILE).add(o)), cell = T(xz.sub(vec2(HX, HZ)).div(HS).add(0.5)).floor()
    m.positionNode = Fn(() => vec3(xz.x, at(cell).add(p.y.mul(6)), xz.y))()
    const n = T(varying(vec3(at(cell.sub(vec2(1, 0))).sub(at(cell.add(vec2(1, 0)))), 32, at(cell.sub(vec2(0, 1))).sub(at(cell.add(vec2(0, 1))))), 'vFn')); m.normalNode = transformNormalToView(normalize(n))
    const w = T(varying(xz, 'vFx')), pic = texture(from.t, w.sub(uniform(new Vector2(from.x, from.z))).div(uniform(new Vector2(from.w, from.h)))) as any
    const alb = T(pic.rgb.mul(this.mats.drift(vec2(w.x, w.y.negate())))).toVar(); m.colorNode = alb; m.emissiveNode = T(dimLight(alb, NIGHT)).mul(NIGHT).mul(T(this.ctx.env.u.night)); m.roughnessNode = mix(float(0.95), float(0.5), T(this.ctx.env.u.wet))
    const mesh = new Mesh(geo, m); mesh.name = 'ground far'; mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; mesh.receiveShadow = true; mesh.renderOrder = 410; this.ctx.scene.add(mesh); return { mesh, off, tiles }
  }
  private ring(tex: Texture, c0: Country) {
    const geo = new BufferGeometry(); geo.setAttribute('position', new BufferAttribute(c0.pos, 3)); geo.setAttribute('uv', new BufferAttribute(c0.uv, 2)); geo.setIndex(new BufferAttribute(c0.index, 1)); geo.computeVertexNormals()
    const m = new MeshStandardNodeMaterial(); m.name = 'ground-ring'; m.metalness = 0; const c = texture(tex) as any, land = smoothstep(0.35, 0.65, c.a), w = T(varying(positionGeometry.xz, 'vRx')); const alb = T(c.rgb.mul(mix(float(1), this.mats.drift(vec2(w.x, w.y.negate())), land))).toVar(); m.colorNode = alb; m.emissiveNode = T(dimLight(alb, NIGHT)).mul(NIGHT).mul(land).mul(T(this.ctx.env.u.night)); m.roughnessNode = mix(float(0.12), mix(float(0.95), float(0.55), T(this.ctx.env.u.wet)), land)
    const mesh = new Mesh(geo, m); mesh.name = 'ground ring'; mesh.matrixAutoUpdate = false; mesh.renderOrder = 420; mesh.frustumCulled = false; this.ctx.scene.add(mesh)
  }
  private skyline(b: ArrayBuffer) {
    const { counts, rows: ib } = groups(b), box = new BoxGeometry(1, 1, 1); box.translate(0, 0.5, 0); { // no bottom
      const i = box.index!.array as Uint16Array, keep: number[] = []; for (let k = 0; k < i.length; k += 3) if (!(k >= 18 && k < 24)) keep.push(i[k], i[k + 1], i[k + 2]); box.setIndex(keep) }
    const m = new MeshStandardNodeMaterial(); m.name = 'skyline'; m.metalness = 0; const e = this.ctx.env.u as any
    const a = T(attribute('bp', 'vec3')), s = T(attribute('bs', 'vec3')), c = T(attribute('bc', 'vec2')), p = T(positionGeometry), size = T(vec3(s.y, s.x, s.z).mul(0.1)), local = T(p.mul(size)); m.positionNode = local.add(vec3(a.x, a.z.mul(0.1), a.y))
    const tone = T(varying(c.x, 'vBt')), kind = T(varying(floor(c.y.mul(255).add(0.5)), 'vBk')), L = T(varying(local, 'vBl')), n = T(varying(normalGeometry, 'vBn')), H = T(varying(size.y, 'vBh'))
    const wall = Fn(() => { // floors and bays, painted plaster below thirty metres and glass bands above
      const side = step(0.5, T(n.y).abs().oneMinus()), u = mix(L.x, L.z, T(n.x).abs()), tall = step(0.5, fract(kind.mul(0.5)).mul(2)), r = fract(sin(tone.mul(255).mul(78.233)).mul(43758.5)), r2 = fract(sin(tone.mul(255).mul(12.9898)).mul(4375.85))
      const paint = mix(mix(vec3(0.50, 0.46, 0.39), vec3(0.40, 0.38, 0.35), r), mix(vec3(0.46, 0.33, 0.24), vec3(0.56, 0.55, 0.52), r2), step(0.55, r)), glass = mix(vec3(0.10, 0.13, 0.155), vec3(0.20, 0.215, 0.22), r2), fy = fract(L.y.div(3.3)), fx = fract(u.div(3.1))
      const win = smoothstep(0.28, 0.36, fy).mul(smoothstep(0.78, 0.7, fy)).mul(smoothstep(0.2, 0.28, fx)).mul(smoothstep(0.82, 0.74, fx)), band = smoothstep(0.3, 0.36, fy).mul(smoothstep(0.98, 0.9, fy)), face = mix(mix(paint, vec3(0.07, 0.075, 0.08), win.mul(0.75)), mix(paint.mul(0.8), glass, band), tall.mul(step(0.35, r2)))
      const roof = mix(vec3(0.36, 0.34, 0.31), vec3(0.25, 0.235, 0.22), r2); return mix(roof, face.mul(mix(float(0.62), float(1), smoothstep(0, 7, L.y))), side)
    })
    const lit = Fn(() => { const side = step(0.5, T(n.y).abs().oneMinus()), u = mix(L.x, L.z, T(n.x).abs()), cell = floor(vec2(u.div(3.1), L.y.div(3.3))), h = fract(sin(cell.x.mul(127.1).add(cell.y.mul(311.7)).add(tone.mul(255).mul(17.3))).mul(43758.5)), h2 = fract(h.mul(91.7)), fy = fract(L.y.div(3.3)), fx = fract(u.div(3.1)), win = smoothstep(0.28, 0.36, fy).mul(smoothstep(0.78, 0.7, fy)).mul(smoothstep(0.16, 0.26, fx)).mul(smoothstep(0.84, 0.74, fx)); return mix(vec3(1, 0.72, 0.42), vec3(0.8, 0.92, 1), step(0.55, h2)).mul(win).mul(step(h, 0.26)).mul(side).mul(e.night).mul(1.1).add(vec3(1, 0.05, 0.03).mul(smoothstep(1.6, 0, H.sub(L.y))).mul(step(45, H)).mul(e.night).mul(0.5)) })
    m.colorNode = wall(); m.emissiveNode = lit(); m.roughnessNode = float(0.85); m.normalNode = transformNormalToView(normalize(n))
    const stride = 7; let at = 0
    for (const nb of counts) { if (nb) { const g = new InstancedBufferGeometry(); g.index = box.index; g.setAttribute('position', box.getAttribute('position')); g.setAttribute('normal', box.getAttribute('normal')); const f = new Float32Array(nb * 6), cb = new Uint8Array(nb * 4); let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9, y1 = 0
      for (let k = 0; k < nb; k++) { const q = (at + k) * stride; for (let i = 0; i < 6; i++) f[k * 6 + i] = ib[q + i]; const c2 = ib[q + 6]; cb[k * 4] = c2 & 255; cb[k * 4 + 1] = (c2 >> 8) & 255; x0 = Math.min(x0, f[k * 6]); x1 = Math.max(x1, f[k * 6]); z0 = Math.min(z0, f[k * 6 + 1]); z1 = Math.max(z1, f[k * 6 + 1]); y1 = Math.max(y1, f[k * 6 + 2] * 0.1 + f[k * 6 + 3] * 0.1) }
      const ib2 = new InstancedInterleavedBuffer(f, 6, 1); g.setAttribute('bp', new InterleavedBufferAttribute(ib2, 3, 0)); g.setAttribute('bs', new InterleavedBufferAttribute(ib2, 3, 3)); g.setAttribute('bc', new InstancedBufferAttribute(cb, 4, true)); g.instanceCount = nb
      g.boundingSphere = new Sphere(new Vector3((x0 + x1) / 2, y1 / 2, (z0 + z1) / 2), Math.hypot(x1 - x0, z1 - z0) / 2 + 120); const mesh = new Mesh(g, m); mesh.name = 'skyline'; mesh.matrixAutoUpdate = false; mesh.renderOrder = 380; this.ctx.scene.add(mesh); this.blocks += nb } at += nb }
    void max; void Fn
  }
  private cull() {
    const c = this.ctx.camera; this.pm.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); this.fr.setFromProjectionMatrix(this.pm, c.coordinateSystem, (c as any).reversedDepth); this.visible = 0
    for (const { mesh, off, tiles } of this.sets) {
      let n = 0; const a = off.array as Float32Array
      for (const k of tiles) { if (this.covered[k]) continue; const t = TILES[k], y = (this.lo[k] + this.hi[k]) / 2; this.sp.center.set((t.i + 0.5) * TILE, y, (t.j + 0.5) * TILE); this.sp.radius = 182 + (this.hi[k] - this.lo[k]) / 2; if (!this.fr.intersectsSphere(this.sp)) continue; a[n * 2] = t.i * TILE; a[n * 2 + 1] = t.j * TILE; n++ }
      this.visible += n; mesh.visible = n > 0; if (!n) continue; off.clearUpdateRanges(); off.addUpdateRange(0, n * 2); off.needsUpdate = true; (mesh.geometry as InstancedBufferGeometry).instanceCount = n
    }
  }
  update(_ctx: Ctx) { this.cull() }
}
