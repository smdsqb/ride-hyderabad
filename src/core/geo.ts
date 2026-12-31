// Conversions between latitude/longitude and the game's local metres. The zero point and the areas stand in areas.json, which pipeline/geo.py reads as well.
import world from './areas.json' with { type: 'json' }
export const LAT0 = world.lat, LON0 = world.lon, MX = 106212, MZ = 110668, SEA = 560
export const TILE = 256
/** The parts of the one map (docs/AREAS.md): box = x0, z0, x1, z1 in metres. Neighbours share a border line; there the rider goes through. */
export interface Area { id: string; name: string; box: number[]; planned?: boolean }   // planned: the box and its fetch stand in areas.json, but the bake has not run yet, so no table of it ships
export const AREAS: readonly Area[] = world.areas
const R = AREAS.map(a => a.box)
/** The rectangle round all areas. Not all of it is map: ask `inside`. */
export const BOUNDS = { x0: Math.min(...R.map(b => b[0])), x1: Math.max(...R.map(b => b[2])), z0: Math.min(...R.map(b => b[1])), z1: Math.max(...R.map(b => b[3])) }
export const inside = (x: number, z: number) => { for (const b of R) if (x >= b[0] && x <= b[2] && z >= b[1] && z <= b[3]) return true; return false }
/** Metres from a point to the end of the map, straight along x (`alongZ` false) or z, towards plus or minus. Borders between two areas do not count. */
export function reach(x: number, z: number, alongZ: boolean, plus: boolean): number {
  const a = alongZ ? 1 : 0, from = alongZ ? z : x, other = alongZ ? x : z; let p = from
  for (let n = 0; n <= R.length; n++) {
    let far = p; for (const b of R) if (other >= b[1 - a] && other <= b[3 - a] && p >= b[a] - 0.5 && p <= b[a + 2] + 0.5) far = plus ? Math.max(far, b[a + 2]) : Math.min(far, b[a])
    if (far === p) break; p = far
  }
  return Math.abs(p - from)
}
/** Metres to the nearest end of the map; 0 outside. */
export const toEnd = (x: number, z: number) => inside(x, z) ? Math.min(reach(x, z, false, false), reach(x, z, false, true), reach(x, z, true, false), reach(x, z, true, true)) : 0
/** The nearest point of the map, at least `m` metres inside its outer border where there is room. */
export function within(x: number, z: number, m = 0): { x: number; z: number } {
  let best = 1e18, X = x, Z = z
  for (const b of R) { const u = clamp(x, b[0], b[2]), v = clamp(z, b[1], b[3]), d = (u - x) ** 2 + (v - z) ** 2; if (d < best) { best = d; X = u; Z = v } }
  if (m > 0) for (const alongZ of [false, true]) { const lo = reach(X, Z, alongZ, false), hi = reach(X, Z, alongZ, true); if (lo + hi > 2 * m) { const s = lo < m ? m - lo : hi < m ? hi - m : 0; if (alongZ) Z += s; else X += s } }
  return { x: X, z: Z }
}
/** The area whose box holds the point, or null. */
export const areaAt = (x: number, z: number): Area | null => AREAS.find(a => x >= a.box[0] && x <= a.box[2] && z >= a.box[1] && z <= a.box[3]) ?? null
/** 256 m tiles that hold part of the map. */
export const hasTile = (i: number, j: number) => { for (const b of R) if ((i + 1) * TILE > b[0] && i * TILE < b[2] && (j + 1) * TILE > b[1] && j * TILE < b[3]) return true; return false }
export const toX = (lon: number) => (lon - LON0) * MX
export const toZ = (lat: number) => -(lat - LAT0) * MZ
export const toLon = (x: number) => LON0 + x / MX
export const toLat = (z: number) => LAT0 - z / MZ
/** Degrees clockwise from north to a unit direction (x east, z south). */
export const headingDir = (deg: number) => { const a = deg * Math.PI / 180; return { x: Math.sin(a), z: -Math.cos(a) } }
export const dirHeading = (x: number, z: number) => (Math.atan2(x, -z) * 180 / Math.PI + 360) % 360
/** three.js yaw (rotation.y) for a model that faces -z, given a compass heading. */
export const headingYaw = (deg: number) => -deg * Math.PI / 180
export const tileOf = (x: number, z: number) => ({ i: Math.floor(x / TILE), j: Math.floor(z / TILE) })
export const tileKey = (i: number, j: number) => `${i}_${j}`
export const clamp = (v: number, a: number, b: number) => v < a ? a : v > b ? b : v
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t
export const smooth = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t) }
/** Frame-rate independent approach: fraction to move towards a target in dt with time constant tau. */
export const ease = (dt: number, tau: number) => 1 - Math.exp(-dt / tau)
