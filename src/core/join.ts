// Puts the tables of the areas together into those of the one map (docs/AREAS.md). HITEC City's lie in public/world, those of the others in public/world/areas/<id>; the game asks for `world/roads.json` as if there were one.
// Pure code without three.js or DOM: the page, the workers and the tests use the same.
import { free } from './free.ts'
import { forAll } from './tidy.ts'
import { AREAS, BAKED as geo_baked } from './geo.ts'
import { PROP, PROPS, PROP0 } from './kinds.ts'
import { NODE } from './roads.ts'
export type Get = <T = any>(path: string, kind: 'json' | 'bin') => Promise<T>
/** Where an area keeps a file that is written `world/...` in the code. */
export const inArea = (path: string, id: string) => id === 'hitec' ? path : path.replace(/^world\//, `world/areas/${id}/`).replace(/^assets\/ui\/(map\.json|footprints\.bin)$/, `world/areas/${id}/$1`).replace(/^assets\/audio\/(places\.)/, `world/areas/${id}/audio/$1`)

/** How far the road and node numbers of each area are moved, and which nodes became one with a neighbour's. */
export interface Shift { edge: number; node: Int32Array }
const MEET = 0.3
/** Roads: numbers run on from area to area, and two ends at the border of the map that lie together become one crossing point. */
export function joinRoads(list: { nodes: [number, number, number, number][]; edges: any[] }[]): { nodes: [number, number, number, number][]; edges: any[]; shifts: Shift[] } {
  const nodes: [number, number, number, number][] = [], edges: any[] = [], shifts: Shift[] = [], ends: number[] = []
  list.forEach((a, k) => {
    const node = new Int32Array(a.nodes.length), edge = edges.length, mine: number[] = []
    a.nodes.forEach((n, i) => {
      if (n[3] & NODE.WORLD_EDGE) {
        const m = k ? ends.find(q => Math.abs(nodes[q][0] - n[0]) < MEET && Math.abs(nodes[q][2] - n[2]) < MEET && Math.abs(nodes[q][1] - n[1]) < 1) : undefined
        if (m !== undefined) { node[i] = m; nodes[m][3] = (nodes[m][3] | n[3]) & ~(NODE.WORLD_EDGE | NODE.DEAD_END); return }
        mine.push(nodes.length)
      }
      node[i] = nodes.length; nodes.push([...n])
    })
    for (const e of a.edges) edges.push({ ...e, a: node[e.a], b: node[e.b] })
    shifts.push({ edge, node }); ends.push(...mine)
  })
  return { nodes, edges, shifts }
}
const moved = <T extends { edge?: number; edges?: number[] }>(q: T, s: Shift): T => ({ ...q, ...(q.edge !== undefined && q.edge >= 0 && { edge: q.edge + s.edge }), ...(q.edges && { edges: q.edges.map(e => e + s.edge) }) })

export interface HeightTable { x0: number; z0: number; nx: number; nz: number; step: number; lakeY?: number; waters?: number[][]; [k: string]: unknown }
/** Heights: one lattice round all areas. Of two areas that both know a point the later one counts: it was fitted to the earlier one (docs/AREAS.md). Between the areas lies `around`, a coarse
 * lattice of the country outside, or else the nearest known height of the row. `zones`: where one water level holds for a whole area. */
export function joinHeights(list: { meta: HeightTable; h: Int16Array; box: number[] }[], around?: { meta: HeightTable; h: Int16Array } | null): { meta: HeightTable & { zones: number[][] }; h: Int16Array } {
  const step = list[0].meta.step, zones = list.filter(a => !a.meta.waters?.length && a.meta.lakeY !== undefined).map(a => [...a.box, a.meta.lakeY!]), waters = list.flatMap(a => a.meta.waters ?? [])
  if (list.length === 1) return { meta: { ...list[0].meta, zones: [] }, h: list[0].h }
  let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (const { meta: m } of list) { if (m.step !== step || (m.x0 / step) % 1 || (m.z0 / step) % 1) throw new Error('the height lattices of the areas do not fall together'); x0 = Math.min(x0, m.x0); z0 = Math.min(z0, m.z0); x1 = Math.max(x1, m.x0 + (m.nx - 1) * step); z1 = Math.max(z1, m.z0 + (m.nz - 1) * step) }
  const nx = (x1 - x0) / step + 1, nz = (z1 - z0) / step + 1, h = forAll(nx * nz), known = new Uint8Array(nx * nz)
  for (const { meta: m, h: a } of list) { const i = (m.x0 - x0) / step, j = (m.z0 - z0) / step; for (let v = 0; v < m.nz; v++) { const at = (j + v) * nx + i; h.set(a.subarray(v * m.nx, (v + 1) * m.nx), at); known.fill(1, at, at + m.nx) } }
  if (around) { const m = around.meta, a = around.h, k = step / m.step; for (let v = 0, o = 0; v < nz; v++) { const w = Math.min(m.nz - 1.001, Math.max(0, (z0 - m.z0) / m.step + v * k)), r = w | 0, f = w - r; for (let u = 0; u < nx; u++, o++) if (!known[o]) { const s = Math.min(m.nx - 1.001, Math.max(0, (x0 - m.x0) / m.step + u * k)), q = s | 0, e = s - q, p = r * m.nx + q; h[o] = Math.round((a[p] * (1 - e) + a[p + 1] * e) * (1 - f) + (a[p + m.nx] * (1 - e) + a[p + m.nx + 1] * e) * f) } } }
  else for (let v = 0; v < nz; v++) { let last = -1; for (let u = 0; u < nx; u++) { const o = v * nx + u; if (known[o]) { if (last < 0) h.fill(h[o], v * nx, o); last = o } else if (last >= 0) h[o] = h[last] } }
  return { meta: { ...list[0].meta, x0, z0, nx, nz, step, waters, zones }, h }
}

/** Things that name a crossing and a road by number. */
const SIGNAL = new Set(PROPS.flatMap((n, i) => n.startsWith('signal') ? [PROP0 + i] : []))
/** Names on street boards: each once. Also gives the new number of each area's names. */
export function joinNames(list: ({ names: [string, string, string?][] } | null)[]) { const names: [string, string, string?][] = [], at = new Map<string, number>(), to = list.map(l => (l?.names ?? []).map(n => { const k = n.join('|'); let i = at.get(k); if (i === undefined) { i = names.length; names.push(n); at.set(k, i) } return i })); return { names, to } }
/** 'PRP1' (src/props/pack.ts): the things of all areas in one pack, a tile that two of them share only once, and signals and signs under the numbers of the joined roads. */
export function joinProps(list: (ArrayBuffer | null)[], shifts: Shift[], names: number[][] = []): ArrayBuffer {
  const own = list.map((b, k) => ({ b: b!, k })).filter(q => q.b); if (own.length === 1 && !own[0].k) return own[0].b
  const P = own.map(({ b, k: area }) => { const d = new DataView(b); if (d.getUint32(0, true) !== 0x31505250) throw new Error('props.bin: not a PRP1 file'); const n = d.getUint32(4, true), nt = d.getUint32(8, true), t: [string, number, number][] = []; let at = 0; for (let k = 0, o = 12; k < nt; k++, o += 8) { const c = d.getUint32(o + 4, true); t.push([d.getInt16(o, true) + '_' + d.getInt16(o + 2, true), at, c]); at += c } return { n, t, cols: 12 + nt * 8, b, area } })
  const parts = new Map<string, [number, number, number][]>(); P.forEach((p, k) => { for (const [key, at, c] of p.t) { const l = parts.get(key); if (l) l.push([k, at, c]); else parts.set(key, [[k, at, c]]) } })
  const n = P.reduce((s, p) => s + p.n, 0), out = new ArrayBuffer(12 + parts.size * 8 + n * 20), D = new DataView(out); D.setUint32(0, 0x31505250, true); D.setUint32(4, n, true); D.setUint32(8, parts.size, true)
  let o = 12; for (const [key, l] of parts) { const [i, j] = key.split('_').map(Number); D.setInt16(o, i, true); D.setInt16(o + 2, j, true); D.setUint32(o + 4, l.reduce((s, q) => s + q[2], 0), true); o += 8 }
  const F = new Float32Array(out, o, n), U = Array.from({ length: 8 }, (_, c) => new Uint16Array(out, o + n * 4 + c * n * 2, n)); let w = 0
  for (const l of parts.values()) for (const [k, at, c] of l) {
    const p = P[k], f = new Float32Array(p.b, p.cols, p.n), u = U.map((_, q) => new Uint16Array(p.b, p.cols + p.n * 4 + q * p.n * 2, p.n)); F.set(f.subarray(at, at + c), w); U.forEach((q, r) => q.set(u[r].subarray(at, at + c), w))
    if (p.area) { const extra = new Int16Array(p.b, p.cols + p.n * 4 + 7 * p.n * 2, p.n), to = new Int16Array(out, o + n * 4 + 7 * n * 2, n), S = shifts[p.area], N = names[p.area]; for (let q = 0; q < c; q++) { const kind = u[0][at + q], e = extra[at + q]; if (SIGNAL.has(kind)) { const node = f[at + q]; F[w + q] = S?.node[node] ?? node; if (e !== -32768) to[w + q] = e + (S?.edge ?? 0) } else if (kind === PROP.name_board && N) to[w + q] = N[Math.max(0, e)] ?? e } }
    w += c
  }
  return out
}

/** 'PLT3' (pipeline/scatter_plants.py): the plants of all areas on one lattice of 32 m cells. */
const PLT3 = 0x33544c50, LOP1 = 0x31504f4c, /** as LOP1, but the steps have three bytes, the third behind the rest: in the joined list the trees of one area can lie more than 65535 plants after those of another */ LOP3 = 0x33504f4c, PAV1 = 0x31564150, CELL = 32, LUSH = 16
interface Plants { n: number; x0: number; z0: number; nx: number; nz: number; many: Uint16Array; planes: Uint8Array[]; y: Int32Array; green: Uint8Array | null; rings: Uint8Array; ringN: number; lop: [number, number, number][]; paved: Uint8Array | null; pavedN: number }
function readPlants(raw: ArrayBuffer): Plants {
  const v = new DataView(raw); if (v.getUint32(0, true) !== PLT3) throw new Error('plants_all.bin is of another format')
  const n = v.getUint32(4, true), x0 = v.getFloat32(8, true), z0 = v.getFloat32(12, true), nx = Math.round(v.getFloat32(16, true) / CELL), nz = Math.round(v.getFloat32(20, true) / CELL), cells = nx * nz, many = new Uint16Array(raw.slice(24, 24 + 2 * cells)), B = 24 + 2 * cells
  const planes = Array.from({ length: 7 }, (_, k) => new Uint8Array(raw, B + k * n, n)), y = new Int32Array(n); for (let i = 0, q = 0; i < n; i++) { const d = planes[2][i] | planes[3][i] << 8; q += d & 1 ? -(d + 1 >> 1) : d >> 1; y[i] = q }
  const G = B + 7 * n, gn = nx * 2 * nz * 2, R = G + gn, out: Plants = { n, x0, z0, nx, nz, many, planes, y, green: raw.byteLength >= R ? new Uint8Array(raw, G, gn) : null, rings: new Uint8Array(0), ringN: 0, lop: [], paved: null, pavedN: 0 }
  if (raw.byteLength > R + 2) {
    out.ringN = v.getUint16(R, true); let o = R + 2; for (let k = 0; k < out.ringN; k++) o += 4 + v.getUint16(o, true) * 8; out.rings = new Uint8Array(raw, R + 2, o - R - 2)
    if (raw.byteLength >= o + 8 && v.getUint32(o, true) === LOP1) { const m = v.getUint32(o + 4, true), b = new Uint8Array(raw, o + 8); for (let i = 0, at = 0; i < m; i++) { at += b[i] | b[m + i] << 8; out.lop.push([at, b[2 * m + i], b[3 * m + i]]) } o += 8 + 4 * m }
    if (raw.byteLength >= o + 8 && v.getUint32(o, true) === PAV1) { out.pavedN = v.getUint32(o + 4, true); out.paved = new Uint8Array(raw, o + 8, out.pavedN * 36) }
  }
  return out
}
export function joinPlants(all: (ArrayBuffer | null)[]): ArrayBuffer {
  const list = all.filter(b => b) as ArrayBuffer[]
  if (list.length === 1) return list[0]
  const P = list.map(readPlants), x0 = Math.min(...P.map(p => p.x0)), z0 = Math.min(...P.map(p => p.z0)), nx = Math.round((Math.max(...P.map(p => p.x0 + p.nx * CELL)) - x0) / CELL), nz = Math.round((Math.max(...P.map(p => p.z0 + p.nz * CELL)) - z0) / CELL), cells = nx * nz, n = P.reduce((s, p) => s + p.n, 0)
  for (const p of P) if ((p.x0 - x0) % CELL || (p.z0 - z0) % CELL) throw new Error('the plant lattices of the areas do not fall together')
  const ring = P.reduce((s, p) => s + p.rings.length, 0), pav = P.reduce((s, p) => s + p.pavedN, 0), green = nx * 2 * nz * 2, bare = 24 + 2 * cells + 7 * n + green + 2 + ring, first = P.map(p => { const f = new Uint32Array(p.nx * p.nz + 1); for (let c = 0; c < p.many.length; c++) f[c + 1] = f[c] + p.many[c]; return f })
  const many = new Uint16Array(cells), body = new Uint8Array(7 * n), to = P.map(p => new Uint32Array(p.n)); let i = 0, was = 0
  for (let r = 0; r < nz; r++) for (let c = 0; c < nx; c++) for (let k = 0; k < P.length; k++) {
    const p = P[k], a = c - (p.x0 - x0) / CELL, b = r - (p.z0 - z0) / CELL; if (a < 0 || b < 0 || a >= p.nx || b >= p.nz) continue; const cell = b * p.nx + a
    for (let q = first[k][cell]; q < first[k][cell + 1]; q++, i++) { const d = p.y[q] - was, z = (d < 0 ? -2 * d - 1 : 2 * d) & 0xffff; was = p.y[q]; for (const w of [0, 1, 4, 5, 6]) body[w * n + i] = p.planes[w][q]; body[2 * n + i] = z & 255; body[3 * n + i] = z >> 8; to[k][q] = i }
    many[r * nx + c] += p.many[cell]
  }
  const lop = P.flatMap((p, k) => p.lop.map(([q, a, b]) => [to[k][q], a, b])).sort((a, b) => a[0] - b[0]), wide: number[][] = []; let last = 0
  for (const [q, a, b] of lop) { wide.push([q - last, a, b]); last = q }
  const out = new Uint8Array(bare + 8 + 5 * wide.length + (pav ? 8 + 36 * pav : 0)), v = new DataView(out.buffer); v.setUint32(0, PLT3, true); v.setUint32(4, n, true); v.setFloat32(8, x0, true); v.setFloat32(12, z0, true); v.setFloat32(16, nx * CELL, true); v.setFloat32(20, nz * CELL, true)
  out.set(new Uint8Array(many.buffer), 24); let o = 24 + 2 * cells; out.set(body, o); o += 7 * n; out.fill(110, o, o + green)
  for (const p of P) if (p.green) { const a = (p.x0 - x0) / LUSH, b = (p.z0 - z0) / LUSH, w = p.nx * 2; for (let r = 0; r < p.nz * 2; r++) out.set(p.green.subarray(r * w, (r + 1) * w), o + (b + r) * nx * 2 + a) } o += green
  v.setUint16(o, P.reduce((s, p) => s + p.ringN, 0), true); o += 2; for (const p of P) { out.set(p.rings, o); o += p.rings.length }
  v.setUint32(o, LOP3, true); v.setUint32(o + 4, wide.length, true); o += 8; wide.forEach(([d, a, b], q) => { out[o + q] = d & 255; out[o + wide.length + q] = d >> 8 & 255; out[o + 4 * wide.length + q] = d >> 16; out[o + 2 * wide.length + q] = a; out[o + 3 * wide.length + q] = b }); o += 5 * wide.length
  if (pav) { v.setUint32(o, PAV1, true); v.setUint32(o + 4, pav, true); o += 8; for (const p of P) if (p.paved) { out.set(p.paved, o); o += p.paved.length } }
  return out.buffer
}

const flat = (l: any[][]) => l.flat()
/** The sound map: one lattice, quiet between the areas. */
export function joinSounds(list: { meta: any; g: Uint8Array }[]): { meta: any; g: Uint8Array } {
  if (list.length === 1) return list[0]
  const { step, ch } = list[0].meta, x0 = Math.min(...list.map(a => a.meta.x0)), z0 = Math.min(...list.map(a => a.meta.z0)), nx = Math.max(...list.map(a => (a.meta.x0 - x0) / step + a.meta.nx)), nz = Math.max(...list.map(a => (a.meta.z0 - z0) / step + a.meta.nz)), g = new Uint8Array(nx * nz * ch); for (let i = 0; i < g.length; i += ch) g[i] = 255
  for (const { meta: m, g: a } of list) for (let r = 0; r < m.nz; r++) g.set(a.subarray(r * m.nx * ch, (r + 1) * m.nx * ch), (((m.z0 - z0) / step + r) * nx + (m.x0 - x0) / step) * ch)
  return { meta: { ...list[0].meta, x0, z0, nx, nz, points: flat(list.map(a => a.meta.points)) }, g }
}
/** Outlines for the map screen: u16 number of polygons, then for each u8 n and n pairs of i16. Beyond 65,535 polygons the files stay apart: hence a list. */
export const joinMap = (list: any[]) => ({ ...list[0], places: flat(list.map(a => a.places)), areas: flat(list.map(a => a.areas)), water: flat(list.map(a => a.water)), parks: flat(list.map(a => a.parks)), metro: flat(list.map(a => a.metro)), streets: Object.assign({}, ...list.map(a => a.streets)) })
/** Where people come from (src/people/world.ts). `paths` count from one list to the next like everything else here. */
export function joinCrowd(list: any[]) {
  const cells = new Map<string, number[]>(); for (const a of list) for (const [i, j, ...v] of a.grid) { const k = i + '_' + j, h = cells.get(k); if (h) v.forEach((q: number, n: number) => { h[n + 2] += q }); else cells.set(k, [i, j, ...v]) }
  const out: any = { ...list[0], grid: [...cells.values()] }; for (const k of ['gates', 'bus', 'metro', 'parks', 'it', 'shore', 'paths']) out[k] = flat(list.map(a => a[k] ?? [])); return out
}

/** The files that come in one piece per area, with what makes one of them. */
export const JOINED = new Set(['world/roads.json', 'world/decks.json', 'world/water.json', 'world/bumps.json', 'world/towers.json', 'world/buildings/all.json', 'world/scatter/props_places.json', 'world/scatter/props_names.json', 'assets/ui/map.json', 'world/scatter/plants_all.bin', 'world/scatter/props.bin'])
/** All pieces of one file, in the order of the areas. A piece that is missing counts as empty, and the city goes on without it. */
const BAKED = geo_baked                                                     // the ORR corridors (docs/ORR.md) stand in the frame, their bake comes later
const pieces = (path: string, get: Get) => Promise.all(BAKED.map(async a => { const p = inArea(path, a.id); try { return await get(p, path.endsWith('.bin') ? 'bin' : 'json') as any } catch (e) { if (a.id === 'hitec') throw e; console.warn('[map]', p, 'is missing:', String(e)); return null } }))
const NONE = { nodes: [], edges: [] }
/** How far the numbers of each area move. Kept for each reader, and not the roads themselves: they are the largest table. */
const known = new WeakMap<Get, Promise<Shift[]>>()
const roadsOf = (get: Get) => { const all = pieces('world/roads.json', get).then(l => joinRoads(l.map(r => r ?? NONE))), S = all.then(r => r.shifts); S.catch(() => known.delete(get)); known.set(get, S); return all }
const shiftsOf = (get: Get) => known.get(get) ?? roadsOf(get).then(r => r.shifts)
/** Loads one file of the joined map. `get` reads a file by its real path. */
export async function joined(path: string, get: Get): Promise<any> {
  if (path === 'world/roads.json') return roadsOf(get)
  const needs = path === 'world/decks.json' || path === 'world/scatter/props_places.json' || path === 'world/scatter/props.bin', [all, S] = await Promise.all([pieces(path, get), needs ? shiftsOf(get) : null])
  switch (path) {
    case 'world/decks.json': return all.flatMap((l: any[] | null, k) => (l ?? []).map(d => moved(d, S![k])))
    case 'world/scatter/props_places.json': return { gates: all.flatMap((q, k) => (q?.gates ?? []).map((g: any) => moved(g, S![k]))), stops: all.flatMap((q, k) => (q?.stops ?? []).map((g: any) => moved(g, S![k]))) }
    case 'world/scatter/props_names.json': return { names: joinNames(all).names }
    case 'world/scatter/props.bin': return joinProps(all, S!, joinNames(await pieces('world/scatter/props_names.json', get)).to)
    case 'world/scatter/plants_all.bin': return joinPlants(all)
    case 'world/towers.json': return { ...all[0], towers: all.flatMap(t => t?.towers ?? []) }
    case 'assets/ui/map.json': return joinMap(all.filter(a => a))
    default: return all.flatMap(a => a ?? [])
  }
}
/** The ground heights of the whole map, with the country between the areas (world/around.json). */
export async function heights(get: Get) {
  const one = async (a: { id: string; box: number[] }) => { const p = inArea('world/height.json', a.id), meta = await get<HeightTable>(p, 'json'); return { meta, h: new Int16Array(await get<ArrayBuffer>(p.replace('height.json', (meta.file as string) ?? 'height.bin'), 'bin')), box: a.box } }
  const [list, around] = await Promise.all([Promise.all(BAKED.map(a => one(a).catch(e => { if (a.id === 'hitec') throw e; console.warn('[map] heights of', a.id, 'are missing:', String(e)); return null }))), (async () => { const meta = await get<HeightTable>('world/around.json', 'json'); return { meta, h: new Int16Array(await get<ArrayBuffer>('world/around.bin', 'bin')) } })().catch(() => null)])
  const own = list.filter(a => a) as NonNullable<(typeof list)[number]>[], out = joinHeights(own, around); for (const a of [...own, around]) if (a && a.h !== out.h) free(a.h); return out}
/** Where people come from, for every area but the first, whose table lies in the code (src/people/places.json). */
export const crowds = (get: Get) => pieces('world/crowd.json', (p, kind) => p === 'world/crowd.json' ? Promise.resolve(null as any) : get(p, kind)).then(l => l.filter(a => a))
export async function sounds(get: Get) { const [m, g] = await Promise.all([pieces('assets/audio/places.json', get), pieces('assets/audio/places.bin.gz', (p, _k) => get(p, 'bin'))]); return joinSounds(m.flatMap((meta, k) => meta && g[k] ? [{ meta, g: new Uint8Array(g[k]) }] : [])) }
/** For workers, which fetch by themselves: `url` gives the address of a path, `ready` what came ahead (Assets.handed). */
export const fetcher = (url: (p: string) => string, open: (b: ArrayBuffer) => Promise<ArrayBuffer>, openJson: (b: ArrayBuffer) => Promise<any>, ready: Record<string, ArrayBuffer> = {}): Get => async (p, kind) => {
  let b = ready[p]; if (!b) { const r = await fetch(url(p)); if (!r.ok || (r.headers.get('content-type') ?? '').startsWith('text/html')) throw new Error(`${p}: ${r.status}`); b = await r.arrayBuffer() } else delete ready[p] /* opening uses it up */; return kind === 'json' ? openJson(b) : open(b) as any
}
