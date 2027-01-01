// Pictures at a quarter of their size on the graphics chip. They come down the line as small webp files, are unpacked to four bytes a pixel, and used to stay that way for the whole ride. Here the chip packs them
// itself, a few thousand blocks of 4 x 4 pixels in each frame, into the format its own sampler reads (BC7: one byte a pixel; BC5 for two channels), and the packed picture takes the place of the plain one: same name, same
// mip levels, no pause, nothing more to download. A maker asks for it with texture.userData.squeeze = 'colour' or 'pair'. Not for tables and not for pictures whose four channels have nothing to do with each
// other: they lose too much (docs/MEMORY.md has the figures). Where the chip lacks the format or the drawing goes through WebGL, everything stays as it is. ?squeeze=0 is the old way.
//
// BC7: every block is tried in mode 6 (one line through RGBA, 16 steps) and in mode 5 (one line through RGB, 4 steps, alpha on its own), best end points by least squares, the smaller error wins.
// Bit layouts: https://learn.microsoft.com/windows/win32/direct3d11/bc7-format-mode-reference and the Khronos Data Format Specification.
import type { Texture, WebGPURenderer } from 'three/webgpu'

const WGSL = /* wgsl */`
struct Job { layer: u32, level: u32, x: u32, y: u32, w: u32, h: u32, stride: u32, srgb: u32, first: u32, cut: u32, p0: u32, p1: u32 }
@group(0) @binding(0) var src: SRC;
@group(0) @binding(1) var<storage, read_write> out: array<u32>;
@group(0) @binding(2) var<uniform> job: Job;
fn back(c: vec3f) -> vec3f { return select(1.055 * pow(max(c, vec3f(0.0)), vec3f(1.0 / 2.4)) - 0.055, c * 12.92, c <= vec3f(0.0031308)); }
fn pixel(p: vec2u) -> vec4f { let size = textureDimensions(src, job.level); let q = min(p, size - 1u); var c = LOAD; if (job.srgb == 1u) { c = vec4f(back(c.rgb), c.a); } return round(c * 255.0); }
var<private> px: array<vec4f, 16>; var<private> wt: array<f32, 16>; var<private> bits: vec4u;
fn put(at: u32, n: u32, v: u32) { let i = at >> 5u; let s = at & 31u; bits[i] |= v << s; if (s + n > 32u) { bits[i + 1u] |= v >> (32u - s); } }
const W4 = array<f32, 16>(0., 4., 9., 13., 17., 21., 26., 30., 34., 38., 43., 47., 51., 55., 60., 64.);
const W2 = array<f32, 4>(0., 21., 43., 64.);
struct Line { a: vec4f, b: vec4f }
// End points on the main axis of the weighted pixels. mask: which channels count.
fn axis(mask: vec4f) -> Line {
  var mu = vec4f(0.0); var s = 0.0; for (var i = 0u; i < 16u; i++) { mu += px[i] * wt[i]; s += wt[i]; } mu /= s;
  var c0 = vec4f(0.0); var c1 = vec4f(0.0); var c2 = vec4f(0.0); var c3 = vec4f(0.0);
  for (var i = 0u; i < 16u; i++) { let d = (px[i] - mu) * mask; let e = d * wt[i]; c0 += d * e.x; c1 += d * e.y; c2 += d * e.z; c3 += d * e.w; }
  var v = vec4f(1.0, 0.9, 0.8, 0.7) * mask; for (var k = 0u; k < 8u; k++) { v = c0 * v.x + c1 * v.y + c2 * v.z + c3 * v.w; let l = max(max(abs(v.x), abs(v.y)), max(abs(v.z), abs(v.w))); if (l < 1e-6) { v = vec4f(0.0); break; } v /= l; }
  let n = dot(v, v); if (n > 0.0) { v /= sqrt(n); } var lo = 1e9; var hi = -1e9; for (var i = 0u; i < 16u; i++) { let t = dot(px[i] - mu, v); lo = min(lo, t); hi = max(hi, t); }
  return Line(clamp(mu + v * lo, vec4f(0.0), vec4f(255.0)), clamp(mu + v * hi, vec4f(0.0), vec4f(255.0)));
}
// Best end points for given steps (least squares).
fn solve(l: Line, w: array<f32, 16>) -> Line {
  var aa = 0.0; var bb = 0.0; var ab = 0.0; var u = vec4f(0.0); var z = vec4f(0.0);
  for (var i = 0u; i < 16u; i++) { let t = w[i] / 64.0; let k = wt[i]; aa += (1.0 - t) * (1.0 - t) * k; bb += t * t * k; ab += t * (1.0 - t) * k; u += px[i] * ((1.0 - t) * k); z += px[i] * (t * k); }
  let d = aa * bb - ab * ab; if (abs(d) < 1e-3) { return l; } return Line(clamp((u * bb - z * ab) / d, vec4f(0.0), vec4f(255.0)), clamp((z * aa - u * ab) / d, vec4f(0.0), vec4f(255.0)));
}
fn mixed(a: vec4f, b: vec4f, w: f32) -> vec4f { return floor((a * (64.0 - w) + b * w + 32.0) / 64.0); }
struct End { v: vec4f, p: f32 }
fn seven(e: vec4f) -> End { let q0 = clamp(round(e / 2.0), vec4f(0.0), vec4f(127.0)) * 2.0; let q1 = clamp(round((e - 1.0) / 2.0), vec4f(0.0), vec4f(127.0)) * 2.0 + 1.0; let d0 = e - q0; let d1 = e - q1; if (dot(d0, d0) <= dot(d1, d1)) { return End(q0, 0.0); } return End(q1, 1.0); }
var<private> best: f32;
fn mode6() {
  var l = axis(vec4f(1.0)); for (var k = 0u; k < 3u; k++) {
    var A = seven(l.a); var B = seven(l.b); var err = 0.0; var ix: array<u32, 16>; var w: array<f32, 16>; var pal: array<vec4f, 16>; for (var j = 0u; j < 16u; j++) { pal[j] = mixed(A.v, B.v, W4[j]); }
    let dir = B.v - A.v; let len = max(dot(dir, dir), 1e-6);
    for (var i = 0u; i < 16u; i++) { let g = i32(round(clamp(dot(px[i] - A.v, dir) / len, 0.0, 1.0) * 15.0)); var m = 1e9; var at = 0u; for (var j = max(g - 1, 0); j <= min(g + 1, 15); j++) { let d = px[i] - pal[j]; let e = dot(d, d); if (e < m) { m = e; at = u32(j); } } ix[i] = at; w[i] = W4[at]; err += m * wt[i]; }
    if (err < best) { best = err; bits = vec4u(0u); if (ix[0] > 7u) { let t = A; A = B; B = t; for (var i = 0u; i < 16u; i++) { ix[i] = 15u - ix[i]; } }
      put(0u, 7u, 64u); let a = vec4u(A.v) >> vec4u(1u); let b = vec4u(B.v) >> vec4u(1u); for (var c = 0u; c < 4u; c++) { put(7u + c * 14u, 7u, a[c]); put(14u + c * 14u, 7u, b[c]); } put(63u, 1u, u32(A.p)); put(64u, 1u, u32(B.p)); put(65u, 3u, ix[0]); for (var i = 1u; i < 16u; i++) { put(64u + i * 4u, 4u, ix[i]); } }
    l = solve(l, w);
  }
}
fn wide(e: vec4f) -> vec4f { let v = clamp(round(e * 127.0 / 255.0), vec4f(0.0), vec4f(127.0)); return v * 2.0 + floor(v / 64.0); }
fn mode5() {
  let rgb = vec4f(1.0, 1.0, 1.0, 0.0); var l = axis(rgb); var lo = 255.0; var hi = 0.0; for (var i = 0u; i < 16u; i++) { lo = min(lo, px[i].a); hi = max(hi, px[i].a); }
  var ae = 1e9; var a0 = lo; var a1 = hi; var ax: array<u32, 16>; var s0 = lo; var s1 = hi;
  for (var k = 0u; k < 3u; k++) { var err = 0.0; var ix: array<u32, 16>; var aa = 0.0; var bb = 0.0; var ab = 0.0; var u = 0.0; var z = 0.0; let q0 = round(s0); let q1 = round(s1);
    for (var i = 0u; i < 16u; i++) { var m = 1e9; for (var j = 0u; j < 4u; j++) { let d = px[i].a - floor((q0 * (64.0 - W2[j]) + q1 * W2[j] + 32.0) / 64.0); if (d * d < m) { m = d * d; ix[i] = j; } } err += m; let t = W2[ix[i]] / 64.0; aa += (1.0 - t) * (1.0 - t); bb += t * t; ab += t * (1.0 - t); u += px[i].a * (1.0 - t); z += px[i].a * t; }
    if (err < ae) { ae = err; a0 = q0; a1 = q1; ax = ix; } let d = aa * bb - ab * ab; if (abs(d) < 1e-3) { break; } s0 = clamp((u * bb - z * ab) / d, 0.0, 255.0); s1 = clamp((z * aa - u * ab) / d, 0.0, 255.0); }
  for (var k = 0u; k < 3u; k++) {
    var A = wide(l.a); var B = wide(l.b); var err = ae; var ix: array<u32, 16>; var w: array<f32, 16>;
    for (var i = 0u; i < 16u; i++) { var m = 1e9; for (var j = 0u; j < 4u; j++) { let d = (px[i] - mixed(A, B, W2[j])) * rgb; let e = dot(d, d); if (e < m) { m = e; ix[i] = j; } } w[i] = W2[ix[i]]; err += m * wt[i]; }
    if (err < best) { best = err; bits = vec4u(0u); if (ix[0] > 1u) { let t = A; A = B; B = t; for (var i = 0u; i < 16u; i++) { ix[i] = 3u - ix[i]; } } var e0 = a0; var e1 = a1; var ay = ax; if (ay[0] > 1u) { e0 = a1; e1 = a0; for (var i = 0u; i < 16u; i++) { ay[i] = 3u - ay[i]; } }
      put(0u, 6u, 32u); let a = vec4u(A) >> vec4u(1u); let b = vec4u(B) >> vec4u(1u); for (var c = 0u; c < 3u; c++) { put(8u + c * 14u, 7u, a[c]); put(15u + c * 14u, 7u, b[c]); } put(50u, 8u, u32(e0)); put(58u, 8u, u32(e1));
      put(66u, 1u, ix[0]); put(97u, 1u, ay[0]); for (var i = 1u; i < 16u; i++) { put(65u + i * 2u, 2u, ix[i]); put(96u + i * 2u, 2u, ay[i]); } }
    l = solve(l, w);
  }
}
// BC4: 8 steps between two ends of 8 bits. BC5 is two of them.
fn single(c: u32) -> vec2u {
  var lo = 255.0; var hi = 0.0; for (var i = 0u; i < 16u; i++) { lo = min(lo, px[i][c]); hi = max(hi, px[i][c]); } if (hi <= lo) { return vec2u(u32(hi) | (u32(lo) << 8u), 0u); }
  var r = vec2u(u32(hi) | (u32(lo) << 8u), 0u); for (var i = 0u; i < 16u; i++) { let k = u32(round((hi - px[i][c]) * 7.0 / (hi - lo))); let v = select(select(k + 1u, 1u, k == 7u), 0u, k == 0u); let at = 16u + i * 3u; if (at < 32u) { r.x |= v << at; if (at > 29u) { r.y |= v >> (32u - at); } } else { r.y |= v << (at - 32u); } } return r;
}
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  if (id.x >= job.w || id.y >= job.h) { return; } let at = (vec2u(job.x, job.y) + id.xy) * 4u; for (var i = 0u; i < 16u; i++) { px[i] = pixel(at + vec2u(i & 3u, i >> 2u)); wt[i] = select(1.0, max(px[i].a / 255.0, 0.02), job.cut == 1u); }
  bits = vec4u(0u); best = 1e30; if (PAIR) { bits = vec4u(single(0u), single(1u)); } else { mode6(); if (best > 0.0) { mode5(); } }
  let o = job.first + (id.y * job.stride + id.x) * 4u; out[o] = bits.x; out[o + 1u] = bits.y; out[o + 2u] = bits.z; out[o + 3u] = bits.w;
}`
/** Blocks in one frame: half a megabyte of finished picture. */
const STEP = 32768
interface Job { t: Texture; from: any; to: any; pair: boolean; srgb: boolean; w: number; h: number; layers: number; levels: number; /** next piece */ layer: number; level: number; row: number }
export class Squeeze {
  /** Megabytes given back so far, pictures done and left. */ saved = 0; done = 0; private jobs: Job[] = []; private waiting: Texture[] = []; private old: { t: any; at: number }[] = []; private frame = 0; private pipes = new Map<string, any>(); private store: any = null; private device: any; private r: any; readonly on: boolean
  /** for the proof: called with the plain and the packed picture before the plain one goes */ check: ((t: Texture, from: any, to: any) => Promise<void>) | null = (globalThis as any).__squeezeProof ?? null
  constructor(renderer: WebGPURenderer, want = true) { this.r = renderer; const b = this.r.backend; this.device = b.isWebGPUBackend ? b.device : null; this.on = want && !!this.device?.features?.has('texture-compression-bc') }
  get left() { return this.jobs.length + this.waiting.length }
  add(t: Texture) { if (this.on && t.userData.squeeze && !this.waiting.includes(t)) this.waiting.push(t) }
  private pipe(array: boolean, pair: boolean) {
    const k = `${array}-${pair}`; let p = this.pipes.get(k); if (p) return p
    const code = WGSL.replace('SRC', array ? 'texture_2d_array<f32>' : 'texture_2d<f32>').replace('LOAD', array ? 'textureLoad(src, q, job.layer, job.level)' : 'textureLoad(src, q, job.level)').replace('if (PAIR)', `if (${pair})`)
    p = { ready: null as any }; this.pipes.set(k, p); this.device.createComputePipelineAsync({ label: 'squeeze', layout: 'auto', compute: { module: this.device.createShaderModule({ code }), entryPoint: 'main' } }).then((q: any) => { p.ready = q }, (e: Error) => { console.warn('[squeeze]', e.message); (this as { on: boolean }).on = false; this.jobs.length = this.waiting.length = 0 }); return p
  }
  /** Once a frame, before the picture is drawn. */
  tick(blocks = STEP) {
    if (!this.on) return; this.frame++; while (this.old.length && this.old[0].at < this.frame) this.old.shift()!.t.destroy()
    const w = this.waiting.shift(); if (w) this.begin(w); const j = this.jobs[0]; if (!j) return; const p = this.pipe(j.layers > 1, j.pair); if (!p.ready) return
    const D = this.device, U = 256; this.store ??= { out: D.createBuffer({ size: STEP * 16 + 65536, usage: 128 | 4 /* STORAGE | COPY_SRC */ }), job: D.createBuffer({ size: U * 16, usage: 64 | 8 /* UNIFORM | COPY_DST */ }) }
    const enc = D.createCommandEncoder({ label: 'squeeze' }), copies: (() => void)[] = [], words = new Uint32Array(U * 4); let used = 0, n = 0
    while (n < 16 && used < blocks && j.level < j.levels) {
      const lw = Math.max(1, j.w >> j.level), lh = Math.max(1, j.h >> j.level), bw = Math.ceil(lw / 4), bh = Math.ceil(lh / 4), stride = Math.ceil(bw / 16) * 16, rows = Math.min(bh - j.row, Math.floor((blocks - used) / stride)); if (rows < 1) break
      const { layer, level, row } = j, first = used * 4; words.set([layer, level, 0, row, bw, rows, stride, j.srgb ? 1 : 0, first, (j.t.userData.cut ?? false) ? 1 : 0], n * U / 4)
      const g = D.createBindGroup({ layout: p.ready.getBindGroupLayout(0), entries: [{ binding: 0, resource: j.from.createView({ dimension: j.layers > 1 ? '2d-array' : '2d' }) }, { binding: 1, resource: { buffer: this.store.out } }, { binding: 2, resource: { buffer: this.store.job, offset: n * U, size: 48 } }] })
      const pass = enc.beginComputePass(); pass.setPipeline(p.ready); pass.setBindGroup(0, g); pass.dispatchWorkgroups(Math.ceil(bw / 8), Math.ceil(rows / 8)); pass.end()
      copies.push(() => enc.copyBufferToTexture({ buffer: this.store.out, offset: first * 4, bytesPerRow: stride * 16, rowsPerImage: rows }, { texture: j.to, mipLevel: level, origin: [0, row * 4, layer] }, [bw * 4, rows * 4, 1]))
      used += rows * stride; n++; j.row += rows; if (j.row >= bh) { j.row = 0; if (++j.layer >= j.layers) { j.layer = 0; j.level++ } }
    }
    if (!n) return; for (const c of copies) c(); D.queue.writeBuffer(this.store.job, 0, words); D.queue.submit([enc.finish()]); if (j.level >= j.levels) { this.jobs.shift(); if (this.check) this.check(j.t, j.from, j.to).then(() => this.swap(j)); else this.swap(j) }
  }
  private begin(t: Texture) {
    const from = this.r.backend.get(t).texture; if (!from) { this.waiting.push(t); return } const pair = t.userData.squeeze === 'pair', srgb = from.format === 'rgba8unorm-srgb'
    if (from.width % 4 || from.height % 4 || from.format !== (pair ? 'rg8unorm' : srgb ? 'rgba8unorm-srgb' : 'rgba8unorm')) { console.warn('[squeeze] stays plain:', t.name, from.width, from.height, from.format); return }
    const layers = from.depthOrArrayLayers, levels = from.mipLevelCount, to = this.device.createTexture({ label: t.name + ' packed', size: [from.width, from.height, layers], mipLevelCount: levels, format: pair ? 'bc5-rg-unorm' : srgb ? 'bc7-rgba-unorm-srgb' : 'bc7-rgba-unorm', usage: 4 | 2 | 1 /* TEXTURE_BINDING | COPY_DST | COPY_SRC */ })
    this.jobs.push({ t, from, to, pair, srgb, w: from.width, h: from.height, layers, levels, layer: 0, level: 0, row: 0 })
  }
  /** The packed picture under the name of the plain one. three.js makes its bind groups anew when the version has moved on; the plain one goes when no frame can still hold it. */
  private swap(j: Job) {
    const d = this.r.backend.get(j.t), q = this.r._textures.get(j.t); if (d.texture !== j.from) { j.to.destroy(); return } // was thrown away meanwhile
    d.texture = j.to; for (const k of Object.keys(d)) if (k.startsWith('view-')) delete d[k]; (j.t as { version: number }).version++; q.version = q.generation = j.t.version; this.old.push({ t: j.from, at: this.frame + 3 })
    let px = 0; for (let l = 0; l < j.levels; l++) px += Math.max(1, j.w >> l) * Math.max(1, j.h >> l); this.saved += px * j.layers * ((j.pair ? 2 : 4) - 1) / 1e6; this.done++; if (!this.left && this.store) { this.store.out.destroy(); this.store.job.destroy(); this.store = null }
  }
}
