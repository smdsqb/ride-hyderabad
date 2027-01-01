// Makes the near parts of houses, their close relief and what one bumps into, for whichever helper is asked: the one that knows the whole city (worker.ts) or the one that opens it square by square (keep.worker.ts).
import { Mesher } from '../core/mesh.ts'
import { posts } from './city.ts'
import { detail, type Env } from './detail.ts'
import type { City } from './plan.ts'
import { buffersOf, Skin, type SkinOut } from './skin.ts'
import { fence, fenceSolids, flight, flightSolids } from './street.ts'

export interface Ask { t: 'near' | 'close' | 'solids'; id: number; key: number; list: number[] }
export interface Made { t: 'made'; id: number; kind: string; key: number; skin: SkinOut | null; parts: PartsOut | null; walls: Float32Array | null; ms: number; tris: number }
export interface PartsOut { built: ReturnType<Mesher['out']>; codes: Uint16Array; /** the first so many indices throw shadows */ cast: number }
/** Sorts the triangles so that those wide enough to throw a visible shadow come first; bars and wires have none. */
function castFirst(b: { pos: Float32Array; index: Uint16Array | Uint32Array; ni: number }) {
  const p = b.pos, x = b.index, thin: number[] = [], V = (i: number, j: number) => { const a = x[i] * 3, c = x[j] * 3; return Math.hypot(p[a] - p[c], p[a + 1] - p[c + 1], p[a + 2] - p[c + 2]) }; let n = 0
  for (let i = 0; i < b.ni; i += 3) { const e = V(i, i + 1), f = V(i + 1, i + 2), g = V(i + 2, i), h = (e + f + g) / 2, wide = 2 * Math.sqrt(Math.max(0, h * (h - e) * (h - f) * (h - g))) / Math.max(e, f, g, 1e-6), q = [x[i], x[i + 1], x[i + 2]]; if (wide > 0.05) { x[n++] = q[0]; x[n++] = q[1]; x[n++] = q[2] } else thin.push(...q) }
  for (let i = 0; i < thin.length; i++) x[n + i] = thin[i]; return n
}
export interface Place { city: City; list: readonly number[]; env: Env }
/** `at`: the houses drawn in a cell, and the city (or the piece of it) that they stand in. */
export function make(a: Ask, at: (cell: number) => Place | undefined): { msg: Made; move: ArrayBufferLike[] } {
  const t0 = performance.now(); let skin: SkinOut | null = null, parts: PartsOut | null = null, walls: Float32Array | null = null, tris = 0
  if (a.t === 'solids') {
    const w: number[] = []; for (const c of a.list) { const q = at(c); if (q) for (const n of q.list) { const city = q.city, pl = city.plan(n); if (pl.st.pattern === 'open') { for (const [x, z] of posts(pl)) w.push(1, x, z, 0.24, 0, pl.foot, pl.top); continue } for (const e of pl.walls) w.push(0, e.ax, e.az, e.bx, e.bz, pl.foot, pl.top); const f = fence(city, pl); if (f) fenceSolids(pl, f, w); const u = flight(pl); if (u) flightSolids(pl, u, w) } }
    walls = new Float32Array(w)
  } else {
    const s = new Skin(), m = new Mesher(), codes: number[] = [], lod = a.t === 'close' ? 2 : 1
    for (const c of a.list) { const q = at(c); if (q) for (const n of q.list) { try { detail(q.city, q.city.plan(n), s, m, lod, q.env) } catch (e) { console.warn('[build] detail', q.city.recs[n].id, e) } while (codes.length < m.b[0].nv) codes.push(lod << 13 | c) } }
    skin = s.out(); tris = s.tris + m.tris; if (m.b[0].ni) { const cc = new Uint16Array(codes.length * 2); for (let i = 0; i < codes.length; i++) cc[i * 2 + 1] = codes[i]; const built = m.out(); parts = { built, codes: cc, cast: castFirst(built[0]) } }
  }
  const msg: Made = { t: 'made', id: a.id, kind: a.t, key: a.key, skin, parts, walls, ms: performance.now() - t0, tris }
  const tr = new Set<ArrayBufferLike>(buffersOf(skin)); if (parts) { tr.add(parts.codes.buffer); for (const b of parts.built) for (const v of Object.values(b)) if (ArrayBuffer.isView(v)) tr.add(v.buffer) } if (walls) tr.add(walls.buffer)
  return { msg, move: [...tr] }
}
