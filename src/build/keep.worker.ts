// Makes near houses for the whole ride. It holds the city as packets (squares.ts) and opens only the squares it is asked for, the last dozen of them. The helpers of the start, which know every house at once,
// make the skyline and are then closed: together they held 480 MB, most of it left over from the start.
import type { Lettering } from './names.ts'
import { make, type Ask, type Place } from './make.ts'
import { setReal } from './signs.ts'
import { squareOf, unpack, type Packet, type Square } from './squares.ts'
import type { Base } from './worker.ts'
const packets = new Map<number, Uint8Array>(), open = new Map<number, Promise<Square>>(), OPEN = 12; let base: { raw: number[]; short: Map<number, number>; names: Lettering; h: Base['h'] } | null = null
function square(key: number): Promise<Square> | null {
  const b = packets.get(key); if (!b || !base) return null; let q = open.get(key); if (q) open.delete(key); else q = unpack(b, base, base.h); open.set(key, q)
  if (open.size > OPEN) for (const k of open.keys()) { open.delete(k); break } return q
}
async function answer(a: Ask) {
  const got = new Map<number, Place>(); for (const c of a.list) { const s = await square(squareOf(base!.raw[c])), list = s?.cells.get(c); if (s && list) got.set(c, { city: s.city, list, env: { ground: s.ground, names: base!.names } }); else console.error('[build] no packet holds the houses of cell', c) }
  const r = make(a, c => got.get(c)); postMessage(r.msg, r.move as any)
}
onmessage = (e: MessageEvent<Base | ({ t: 'packet' } & Packet) | { t: 'packed' } | Ask>) => {
  const m = e.data; if (m.t === 'base') { const raw = [...m.raw]; setReal(m.names.fronts, m.names.real.length - m.names.fronts); base = { raw, short: new Map(raw.map((c, n) => [c, n])), names: m.names, h: m.h } }
  else if (m.t === 'packet') packets.set(m.key, m.data); else if (m.t === 'packed') postMessage({ t: 'ready', squares: packets.size, bytes: [...packets.values()].reduce((s, b) => s + b.length, 0) }); else answer(m).catch(err => { console.error('[build] near houses', err); postMessage({ t: 'made', id: m.id, kind: m.t, key: m.key, skin: null, parts: null, walls: null, ms: 0, tris: 0 }) })
}
