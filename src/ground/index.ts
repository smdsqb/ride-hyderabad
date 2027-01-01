import { isShared } from '../core/tidy.ts'
import { Box2, BufferAttribute, BufferGeometry, DataTexture, LinearFilter, Mesh, NoColorSpace, RGBAFormat, Sphere, UnsignedByteType, Vector2, Vector3 } from 'three/webgpu'
import { LAYER, type Ctx, type System } from '../core/types'
import { groundMaterials, type GroundMats } from './material'
import { FarGround } from './far'
import type { Packed } from './worker'
import { TEX_SETS, TexArrays } from '../core/texindex'
import { Spray } from './spray'
import { unfold, type Folded } from '../core/fold.ts'
import { withRoads } from './deck'
import { toneOf } from './tones'
interface Slot { i: number; j: number; key: string; want: number; have: number; mesh: Mesh | null; tris: number; done: (() => void)[] }
const slots = new Map<string, Slot>(), queue: any[] = []
let mats: GroundMats, worker: Worker, far: FarGround, synth = false, lastUpdate = -1e9, src: DataTexture | null = null, loadMs = 0, buildMs = 0, built = 0, applyMs = 0, applyMax = 0, missing = 0, tex: TexArrays | null = null, full = false, sorted = false, spray: Spray | null = null, noise: Uint8Array | null = null
const chunks: { mesh: Mesh; x: number; z: number; r: number }[] = [], waiting: ((v: void) => void)[] = []
const dst = new Vector2(), region = new Box2(new Vector2(0, 0), new Vector2(512, 512))
/** Rails, cables and lamps of the bridges, drawn within SEEN metres: folded while the rider is far, laid out before they are seen, dropped again well after. */
interface Fine { f: Folded; ni: number; sphere: Packed['sphere']; mesh: Mesh | null; busy: boolean }
const fine: Fine[] = [], SEEN = 150, OPEN = 450, SHUT = 700, off = (c: Fine, p: { x: number; z: number }) => Math.hypot(c.sphere[0] - p.x, c.sphere[2] - p.z) - c.sphere[3]
async function layOut(c: Fine, ctx: Ctx) {
  if (c.busy || c.mesh) return; c.busy = true
  try { const a = await unfold(c.f), k = make({ ...a, sphere: c.sphere } as unknown as Packed, 'deck detail', true, true); k.geometry.userData.own = true; k.visible = off(c, ctx.player) < SEEN; c.mesh = k; ctx.scene.add(k) } finally { c.busy = false }
}
export function geometry(p: Pick<Packed, 'pos' | 'nrm' | 'a' | 'b' | 'c' | 'index' | 'sphere'>) {
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(p.pos, 3)); g.setAttribute('normal', new BufferAttribute(p.nrm, 4, true)); g.setAttribute('ga', new BufferAttribute(p.a, 4, true)); g.setAttribute('gb', new BufferAttribute(p.b, 4, true)); g.setAttribute('gc', new BufferAttribute(p.c, 4, true)); g.setIndex(new BufferAttribute(p.index, 1))
  g.boundingSphere = new Sphere(new Vector3(p.sphere[0], p.sphere[1], p.sphere[2]), p.sphere[3]); return g
}
// For measuring: ?ground=2 draws with material2.ts, a trial version, when there is one in the folder. ?ground=both lets several versions take turns in one page (window.__ground).
let level = -1, alt: GroundMats | null = null; const nearOf = () => (alt ?? mats).ground, midOf = () => (alt ?? mats).mid, deckOf = () => (alt ?? mats).deck ?? nearOf()
const make = (p: Packed, name: string, near = true, deck = false) => { const m = new Mesh(geometry(p), deck ? deckOf() : near ? nearOf() : midOf()); m.name = name; m.matrixAutoUpdate = false; m.receiveShadow = true; m.renderOrder = 400; return m }
const slot = (i: number, j: number, key: string) => { let s = slots.get(key); if (!s) slots.set(key, s = { i, j, key, want: -1, have: -1, mesh: null, tris: 0, done: [] }); return s }
const settle = (s: Slot) => { const d = s.done; s.done = []; for (const f of d) f() }
function drop(s: Slot, ctx: Ctx) { if (s.mesh) { ctx.scene.remove(s.mesh); s.mesh.geometry.dispose(); s.mesh = null; s.tris = 0 } s.have = -1; far.cover(s.i, s.j, false) }
/** Puts one finished tile in place. Main thread cost: a few uploads, no loops. */
function apply(m: any, ctx: Ctx) {
  const s = slots.get(m.key); if (!s) return; if (s.want !== m.lod) { settle(s); return } // changed its mind while loading
  if (m.mesh) { const n = make(m.mesh, 'ground ' + s.key, m.lod === 0); ctx.scene.add(n); if (s.mesh) { ctx.scene.remove(s.mesh); s.mesh.geometry.dispose() } s.mesh = n; s.tris = m.mesh.ni / 3; far.cover(s.i, s.j, true) } else { missing++; if (s.mesh) drop(s, ctx) }
  s.have = m.lod; if (m.surf) ctx.ground.surf.set(s.key, m.surf)
  if (m.info) { // into the wrapped raster round the rider
    if (src) { (src.image as any).data = m.info; src.needsUpdate = true } else { src = new DataTexture(m.info, 512, 512, RGBAFormat, UnsignedByteType); src.magFilter = src.minFilter = LinearFilter; src.generateMipmaps = false; src.colorSpace = NoColorSpace; src.needsUpdate = true }
    dst.set((((s.i % 4) + 4) % 4) * 512, (((s.j % 4) + 4) % 4) * 512); ctx.renderer.copyTextureToTexture(src, mats.info as any, region, dst)
  }
  settle(s)
}
/** The ground shader wets and greens the shore of one lake: the one nearest to the rider. Box and level of each. */
let shores: number[][] = [], shore = -1
function shoreAt(x: number, z: number) { let best = -1, near = 1e9; for (let i = 0; i < shores.length; i++) { const s = shores[i], d = Math.hypot(Math.max(s[0] - x, 0, x - s[2]), Math.max(s[1] - z, 0, z - s[3])) + (i === shore ? -20 : 0); if (d < near) { near = d; best = i } } if (best < 0 || best === shore) return; shore = best; const s = shores[best]; mats.u.lake.value.set(s[0], s[1], s[2], s[3]); mats.u.lakeY.value = s[4] }
const sys: System = {
  name: 'ground', first: true,
  async init(ctx) {
    synth = ctx.params.has('synth'); sorted = ctx.params.has('gsort'); { const g = ctx.params.get('ground'), trial = (import.meta.glob<typeof import('./material')>('./material2.ts') as Record<string, (() => Promise<typeof import('./material')>) | undefined>)['./material2.ts'], make2 = trial && g ? (await trial()).groundMaterials : groundMaterials; mats = g === '2' ? make2(ctx) : groundMaterials(ctx)
      if (g === 'both') (window as any).__ground = { mats, add: (gx: string, shipped = false) => { ctx.params.set('gx', gx); const m = (shipped ? groundMaterials : make2)(ctx); ctx.params.delete('gx'); if (noise) m.setNoise(noise); ctx.renderer.copyTextureToTexture(mats.info as any, m.info as any); m.u.info.value = mats.u.info.value; m.full(true); return m }, use: (m: GroundMats | null) => { alt = m; for (const s of slots.values()) if (s.mesh) s.mesh.material = s.have === 0 ? nearOf() : midOf(); for (const c of chunks) c.mesh.material = Math.hypot(c.x - ctx.player.x, c.z - ctx.player.z) - c.r < 180 ? deckOf() : midOf(); for (const c of fine) if (c.mesh) c.mesh.material = deckOf() } } }
    far = new FarGround(ctx, mats); worker = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module', name: 'ground' }); const smith = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module', name: 'decks' })
    const g = ctx.ground, base = new URL(ctx.assets.url(''), location.href).href, edges = ctx.roads.edges
    smith.onmessage = worker.onmessage = ev => {
      const m = ev.data
      if (m.t === 'noise') { noise = m.data; mats.setNoise(m.data) } else if (m.t === 'decks') {
        for (const c of m.chunks as Packed[]) { const k = make(c, 'deck', true, true); k.castShadow = true; k.layers.enable(LAYER.SHADOW_NEAR); k.layers.enable(LAYER.SHADOW_FAR); ctx.scene.add(k); const q = c.sphere; chunks.push({ mesh: k, x: q[0], z: q[2], r: q[3] }) }
        ctx.solids.begin('ground:decks'); const w = m.walls; for (let k = 0; k < w.length; k += 6) ctx.solids.addWall(w[k], w[k + 1], w[k + 2], w[k + 3], w[k + 4], w[k + 5]); const p = m.posts; for (let k = 0; k < p.length; k += 5) ctx.solids.addCircle(p[k], p[k + 1], p[k + 2], p[k + 3], p[k + 4]); ctx.solids.end()
      } else if (m.t === 'fine') {
        smith.terminate(); for (const q of m.list) fine.push({ ...q, mesh: null, busy: false })
        Promise.all(fine.filter(c => off(c, ctx.player) < OPEN).map(c => layOut(c, ctx))).catch(e => console.error('[ground] bridge details', e)).then(() => { for (const f of waiting) f(); waiting.length = 0 })
      } else if (m.t === 'tile') { m.key = `${m.i}_${m.j}`; ctx.assets.bytes += m.bytes; loadMs += m.load; buildMs += m.build; built++; if (performance.now() - lastUpdate > 80) apply(m, ctx); else queue.push(m) }
      else if (m.t === 'error') { console.error('[ground worker]', m.of, m.i, m.j, m.text); const s = slots.get(`${m.i}_${m.j}`); if (s) settle(s); if (m.of === 'init') { smith.terminate(); for (const f of waiting) f(); waiting.length = 0 } }
    }
    smith.onerror = worker.onerror = e => { console.error('[ground worker]', e.message); for (const f of waiting) f(); waiting.length = 0; for (const s of slots.values()) settle(s) }
    ctx.assets.json('world/water.json').then((b: { y: number; rings: [number, number][][] }[]) => { shores = b.flatMap(q => { const a = q.rings[0]; if (!a) return []; const x = a.map(p => p[0]), z = a.map(p => p[1]); return [[Math.min(...x) - 15, Math.min(...z) - 15, Math.max(...x) + 15, Math.max(...z) + 15, q.y]] }); shoreAt(ctx.player.x, ctx.player.z) }).catch(() => {}) // without the file the shores are dry ground
    const flatEdges = edges.map(e => ({ pts: e.pts, w: e.w, cls: e.cls, surf: e.surf ?? 1, oneway: e.oneway, flat: !e.bridge && !e.tunnel && !(e.layer > 0), a: e.a, b: e.b, tone: toneOf(e) })), h = isShared(g.h) ? g.h : g.h.slice(), H = { x0: g.x0, z0: g.z0, nx: g.nx, nz: g.nz, step: g.step }
    const ready = new Promise<void>(r => waiting.push(r))
    worker.postMessage({ t: 'init', base, synth, fit: ctx.params.has('fit') /* near ground follows the grid that feet stand on: a trial until it was seen and timed */, light: (ctx.params.get('gx') ?? '').split('-').includes('aerial'), H, h, edges: flatEdges }, isShared(h) ? [] : [h.buffer])
    smith.postMessage({ t: 'init', job: 'decks', base, synth, H, h: g.h, decks: synth ? [] : withRoads(g.decks, edges), under: flatEdges.filter(e => e.flat && e.cls !== 'foot') })
    // Texture arrays: core/mats.ts loads them. The road wants its first part (asphalt, pavers, kerbs) in the first picture; the rest may come later (standin.ts).
    const M = ctx.mats as any; mats.full(false)
    if (M.ready && typeof M.attach === 'function') { const t0 = performance.now(); while (!M.ready.value && ctx.assets.pending > 0 && performance.now() - t0 < 20000) await new Promise(r => setTimeout(r, 25)) }
    else { const t = await TexArrays.open(ctx.renderer, TEX_SETS.solid, p => ctx.assets.url(p), ctx.quality.level === 0).catch(e => { console.error('[ground] textures', e); return null }), r = ctx.renderer as any; if (t) { /* all of it goes up before pump() marks single layers */ r.initTexture(t.a); r.initTexture(t.b); M.colorTex.value = t.a; M.normalTex.value = t.b; tex = t } }
    await Promise.all([ready, far.init()]); if (ctx.quality.level > 0 && ctx.movers) spray = new Spray(ctx, noise!)
  },
  tile(t, on, ctx) {
    const s = slot(t.i, t.j, t.key), lod = on ? t.lod : -1; s.want = lod
    if (lod !== 0) ctx.ground.surf.delete(t.key)
    if (lod < 0 || lod === 2) { if (s.mesh || s.have !== lod) drop(s, ctx); s.have = lod; settle(s); return }
    if (s.have === lod) return
    worker.postMessage({ t: 'tile', i: t.i, j: t.j, lod }); return new Promise<void>(r => s.done.push(r))
  },
  update(dt, ctx) {
    lastUpdate = performance.now(); const p = ctx.player
    if (queue.length) { apply(queue.shift(), ctx); applyMs = performance.now() - lastUpdate; if (applyMs > applyMax) applyMax = applyMs }
    if (sorted && (ctx.frame & 7) === 0) { const near = (m: Mesh) => { const q = m.geometry.boundingSphere!; m.renderOrder = 400 + Math.min(9, Math.max(0, Math.hypot(q.center.x - p.x, q.center.z - p.z) - q.radius) / 400) }; for (const s of slots.values()) if (s.mesh) near(s.mesh); for (const c of chunks) near(c.mesh); for (const c of fine) if (c.mesh) near(c.mesh) } // ?gsort=1, for measuring
    if ((ctx.frame & 31) === 0) shoreAt(p.x, p.z)
    if ((ctx.frame & 7) === 0) for (const c of chunks) { const d = Math.hypot(c.x - p.x, c.z - p.z) - c.r, m = d < 180 ? deckOf() : midOf(); if (c.mesh.material !== m) c.mesh.material = m }
    if ((ctx.frame & 7) === 0) for (const c of fine) { const d = off(c, p); if (c.mesh) { c.mesh.visible = d < SEEN; if (d > SHUT) { ctx.scene.remove(c.mesh); c.mesh.geometry.dispose(); c.mesh = null } } else if (d < OPEN && !c.busy) layOut(c, ctx).catch(e => console.error('[ground] bridge details', e)) }
    // The rider's own lamp, for the glass beads in the paint.
    if (level !== ctx.quality.level) { level = ctx.quality.level; mats.u.detail.value = [0.02, 0.3, 1, 1][level] }
    const a = p.heading * Math.PI / 180, u = mats.u; u.head.value = p.mode === 'ride' ? Math.max(0, ctx.env.night - 0.2) * 1.25 : 0; u.headPos.value.set(p.x, p.y + 0.95, p.z); u.headDir.value.set(Math.sin(a) * 0.998, -0.06, -Math.cos(a) * 0.998)
    spray?.update(dt, ctx); mats.shade?.update(dt, ctx); far.update(ctx); if (tex && tex.pump()) tex = null; if (!full && !tex) { const M = ctx.mats as any; if (!M.ready || M.ready.value && !M.tex) { full = true; mats.full(true) } }
  },
  stats: () => { let t0 = 0, t1 = 0; for (const s of slots.values()) { if (s.have === 0) t0 += s.tris; else if (s.have === 1) t1 += s.tris } return { trisNear: t0, trisMid: t1, deckTris: chunks.reduce((n, c) => n + (c.mesh.geometry.index!.count / 3), 0) + fine.reduce((n, c) => n + c.ni / 3, 0), fine: fine.length, fineOut: fine.filter(c => c.mesh).length, fineMB: +(fine.reduce((n, c) => n + c.f.data.byteLength, 0) / 1e6).toFixed(1), fineWhole: +(fine.reduce((n, c) => n + c.f.bytes, 0) / 1e6).toFixed(1), loadMs: Math.round(loadMs / Math.max(1, built)), buildMs: Math.round(buildMs / Math.max(1, built)), applyMax: +applyMax.toFixed(2), sprayBorn: spray?.born ?? 0, splashes: spray?.splashes ?? 0, queued: queue.length, missing } },
}
export default sys
