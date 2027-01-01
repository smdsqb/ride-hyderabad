// The near houses of a whole city in a few megabytes. Every square of 256 m is a packet with all that its houses need: their records, the neighbours whose walls they look at, the roads they front and
// the ground they stand on, squeezed. The helper that lives as long as the ride (keep.worker.ts) opens the squares round the rider and nothing else, so what it holds does not grow with the city.
// A house made from a packet is the same to the last corner as one made from the whole city (tests/build-squares.test.ts).
import { through } from '../core/fold.ts'
import { RoadGraph } from '../core/roads.ts'
import { CELL, City, CNX, CX0, CZ0 } from './plan.ts'
import type { BuildingRec } from './styles.ts'

export const SQUARE = 256
/** How far from its walls a house looks for neighbours (City.at) and for roads (RoadGraph.nearest, 34 m), with room to spare. */
const LOOK = 24, ROAD = 48, GROUND = 24
export interface Heights { x0: number; z0: number; nx: number; nz: number; step: number; data: Int16Array }
export interface Packet { key: number; data: Uint8Array }
interface Head { /** numbers of the records in the whole city, rising: whoever stood first there stands first here */ n: number[]; recs: BuildingRec[]; /** short number of a cell -> places in `recs` of the houses drawn in it */ cells: [number, number[]][]; edges: object[]; /** patch of the ground, in steps of the whole table */ g: [number, number, number, number] | null }
export const squareOf = (cell: number) => Math.floor((CX0 + (cell % CNX + 0.5) * CELL) / SQUARE) << 16 | Math.floor((CZ0 + (Math.floor(cell / CNX) + 0.5) * CELL) / SQUARE) & 0xffff

/** Ground height as every helper reads it, from the whole table or from a patch of it: the sums are the same, only the place in memory differs. */
export function reader(h: Heights, g: [number, number, number, number] | null = null): (x: number, z: number) => number {
  const a0 = g ? g[0] : 0, b0 = g ? g[1] : 0, w = g ? g[2] : h.nx, d = h.data
  return (x, z) => { let u = (x - h.x0) / h.step, v = (z - h.z0) / h.step; u = Math.min(h.nx - 1.001, Math.max(0, u)); v = Math.min(h.nz - 1.001, Math.max(0, v)); const i = u | 0, j = v | 0, a = u - i, b = v - j, k = (j - b0) * w + i - a0; return ((d[k] * (1 - a) + d[k + 1] * a) * (1 - b) + (d[k + w] * (1 - a) + d[k + w + 1] * a) * b) * 0.01 }
}
/** Makes the packets, one after the other, for whoever sends them on. `byCell`: the houses drawn in each cell. */
export async function* pack(city: City, byCell: ReadonlyMap<number, number[]>, h: Heights | null): AsyncGenerator<Packet> {
  const squares = new Map<number, number[]>(); for (const c of byCell.keys()) { const k = squareOf(city.raw[c]), l = squares.get(k); if (l) l.push(c); else squares.set(k, [c]) }
  for (const [key, cells] of squares) {
    const own = cells.flatMap(c => byCell.get(c)!), all = new Set(own), roads = new Set<number>(), box = [1e9, 1e9, -1e9, -1e9]
    for (const n of own) { const b = city.box(n); for (let i = 0; i < 2; i++) { box[i] = Math.min(box[i], b[i]); box[i + 2] = Math.max(box[i + 2], b[i + 2]) } city.round(b, LOOK, all); city.roads?.round(b, ROAD, roads) }
    const n = [...all].sort((a, b) => a - b), at = new Map(n.map((q, i) => [q, i])); let g: Head['g'] = null, patch = new Int16Array(0)
    if (h) { const lim = (v: number, m: number) => Math.min(m, Math.max(0, v)), i0 = lim(Math.floor((box[0] - GROUND - h.x0) / h.step), h.nx - 2), j0 = lim(Math.floor((box[1] - GROUND - h.z0) / h.step), h.nz - 2), i1 = lim(Math.ceil((box[2] + GROUND - h.x0) / h.step) + 1, h.nx - 1), j1 = lim(Math.ceil((box[3] + GROUND - h.z0) / h.step) + 1, h.nz - 1); g = [i0, j0, i1 - i0 + 1, j1 - j0 + 1]; patch = new Int16Array(g[2] * g[3]); for (let j = 0; j < g[3]; j++) for (let i = 0, was = 0; i < g[2]; i++) { const v = h.data[(j + j0) * h.nx + i + i0]; patch[j * g[2] + i] = v - was; was = v } }
    const edges = [...roads].sort((a, b) => a - b).flatMap(id => { const e = city.roads!.edges[id]; return e.cls === 'foot' || e.bridge ? [] : [{ a: 0, b: 0, pts: e.pts, w: e.w, oneway: true, cls: e.cls, name: e.name || `lane ${id}`, bridge: false, tunnel: e.tunnel }] })
    const head: Head = { n, recs: n.map(q => city.recs[q]), cells: cells.map(c => [c, byCell.get(c)!.map(q => at.get(q)!)]), edges, g }, text = new TextEncoder().encode(JSON.stringify(head)), start = 4 + text.length + (text.length & 1), out = new Uint8Array(start + patch.byteLength)
    new DataView(out.buffer).setUint32(0, text.length, true); out.set(text, 4); out.set(new Uint8Array(patch.buffer), start); yield { key, data: await through(out, new CompressionStream('deflate-raw')) }
  }
}
export interface Square { city: City; cells: Map<number, number[]>; ground(x: number, z: number): number }
/** Opens one. `numbers`: City.raw of the whole city, and the way back; `h`: the table of heights without its data. */
export async function unpack(data: Uint8Array, numbers: { raw: number[]; short: Map<number, number> }, h: Omit<Heights, 'data'> | null): Promise<Square> {
  const b = await through(data, new DecompressionStream('deflate-raw')), len = new DataView(b.buffer).getUint32(0, true), q = JSON.parse(new TextDecoder().decode(b.subarray(4, 4 + len))) as Head, start = 4 + len + (len & 1), city = new City(numbers); let ground = (_x: number, _z: number) => 0
  if (q.g && h) { const p = new Int16Array(b.buffer.slice(start, start + q.g[2] * q.g[3] * 2)), w = q.g[2]; for (let i = 0; i < p.length; i++) if (i % w) p[i] += p[i - 1]; ground = reader({ ...h, data: p }, q.g); city.ground = ground }
  city.roads = new RoadGraph(); city.roads.load({ nodes: [[0, 0, 0, 0]], edges: q.edges }); city.add(q.recs); return { city, cells: new Map(q.cells), ground }
}
