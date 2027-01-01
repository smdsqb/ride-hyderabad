// A house that the lasting helper makes from its packet (src/build/squares.ts) is the same, byte for byte, as one made from the whole city.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { test } from 'node:test'
import { make, type Ask, type Place } from '../src/build/make.ts'
import { pack, squareOf, unpack } from '../src/build/squares.ts'
import { groundTable, hasWorld, loadCity } from './build-load.ts'
const print = (v: unknown) => { const h = createHash('sha256'), eat = (v: any) => { if (!v || typeof v !== 'object') h.update(String(v)); else if (ArrayBuffer.isView(v)) { h.update(v.constructor.name + v.byteLength); h.update(new Uint8Array(v.buffer, v.byteOffset, v.byteLength)) } else for (const k of Object.keys(v).sort()) if (k !== 'ms') { h.update(k); eat(v[k]) } }; eat(v); return h.digest('hex') }
test('houses from packets are the same as houses from the whole city', { skip: !hasWorld }, async () => {
  const { city, env } = loadCity(), byCell = new Map<number, number[]>(), h = groundTable(); city.recs.forEach((_, n) => { const c = city.plan(n).cell, l = byCell.get(c); if (l) l.push(n); else byCell.set(c, [n]) })
  const numbers = { raw: city.raw, short: new Map(city.raw.map((c, n) => [c, n])) }, { data: _, ...bare } = h; let k = 0, made = 0, bytes = 0
  for await (const p of pack(city, byCell, h)) {
    bytes += p.data.length; if (k++ % 13) continue; const s = await unpack(p.data, numbers, bare), whole = (c: number): Place => ({ city, list: byCell.get(c)!, env }), piece = (c: number): Place => ({ city: s.city, list: s.cells.get(c)!, env: { ground: s.ground, names: env.names } })
    for (const c of s.cells.keys()) { assert.equal(squareOf(city.raw[c]), p.key); for (const t of ['near', 'close', 'solids'] as const) { const a: Ask = { t, id: 1, key: 1, list: [c] }; assert.equal(print(make(a, piece).msg), print(make(a, whole).msg), `${t} of cell ${c}`); made++ } }
  }
  assert.ok(made > 300, `${made} parts`); assert.ok(bytes < 12e6, `${(bytes / 1e6).toFixed(1)} MB for all near houses`)
})
