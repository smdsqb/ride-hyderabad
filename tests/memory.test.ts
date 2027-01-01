// What the game holds for the whole ride, whether the rider is near or not, must grow slowly with the city: one day it covers all of Hyderabad. This adds up, without a graphics chip, the tables that stay in
// memory for every area on the map, and compares them with a limit for each square kilometre. How the figures of a running game are measured: docs/MEMORY.md. Run: node --test tests/memory.test.ts
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { City } from '../src/build/plan.ts'
import { lettering } from '../src/build/names.ts'
import { atlas, MAX_H } from '../src/build/signs.ts'
import { pack } from '../src/build/squares.ts'
import { fold } from '../src/core/fold.ts'
import { AREAS } from '../src/core/geo.ts'
import { heights } from '../src/core/join.ts'
import { RoadGraph } from '../src/core/roads.ts'
import { buildDecks, withRoads } from '../src/ground/deck.ts'
import { hasWorld } from './build-load.ts'
import { get, whole } from './ride-world.ts'
const MB = 1e6, km2 = AREAS.reduce((s, { box: [a, b, c, d] }) => s + (c - a) * (d - b) / 1e6, 0)
/** kB for each square kilometre of the areas. Set on 30 December 2026 a third above what three areas took; whoever needs more says why in the pull request. */
const LIMIT = { heights: 315, houses: 365, rails: 150, decks: 555 }
test('what stays in memory for every area keeps to its limit', { skip: !hasWorld }, async t => {
  const { meta: m, h } = await heights(get), roads = new RoadGraph(), city = new City(), at = (x: number, z: number) => { const i = Math.round(Math.min(m.nx - 1, Math.max(0, (x - m.x0) / m.step))), j = Math.round(Math.min(m.nz - 1, Math.max(0, (z - m.z0) / m.step))); return h[j * m.nx + i] * 0.01 }
  roads.load(await whole('roads.json')); city.ground = at; city.roads = roads; city.add(await whole('buildings/all.json'))
  const byCell = new Map<number, number[]>(); city.recs.forEach((_, n) => { const c = city.plan(n).cell, l = byCell.get(c); if (l) l.push(n); else byCell.set(c, [n]) })
  const got = { heights: h.byteLength, houses: 0, rails: 0, decks: 0 }; for await (const p of pack(city, byCell, { x0: m.x0, z0: m.z0, nx: m.nx, nz: m.nz, step: m.step, data: h })) got.houses += p.data.length
  const edges = roads.edges as any[], D = await whole('decks.json'), under = edges.filter(e => !e.bridge && !e.tunnel && !(e.layer > 0) && e.cls !== 'foot').map(e => ({ pts: e.pts, w: e.w }))
  for (const c of buildDecks(withRoads(D.decks ?? D, edges), under, at).chunks) { const { pos, nrm, a, b, c: gc, index } = c.mesh; if (c.cable) got.rails += (await fold({ pos, nrm, a, b, c: gc, index: c.mesh.nv < 65536 ? new Uint16Array(index) : index })).data.length; else got.decks += [pos, nrm, a, b, gc].reduce((s, v) => s + v.byteLength, 0) + index.length * (c.mesh.nv < 65536 ? 2 : 4) }
  const names = lettering(city.recs); t.diagnostic(`${AREAS.length} areas, ${km2.toFixed(1)} km2, ${city.recs.length} buildings; name sheet ${atlas.h} of ${MAX_H} rows for ${names.real.length} names, ${names.over} left out`)
  for (const k of Object.keys(LIMIT) as (keyof typeof LIMIT)[]) t.diagnostic(`${k}: ${(got[k] / MB).toFixed(1)} MB, ${Math.round(got[k] / km2 / 1e3)} kB a km2 (limit ${LIMIT[k]})`)
  for (const k of Object.keys(LIMIT) as (keyof typeof LIMIT)[]) assert.ok(got[k] / km2 / 1e3 <= LIMIT[k], `${k}: ${Math.round(got[k] / km2 / 1e3)} kB for each square kilometre, the limit is ${LIMIT[k]}. This stays in memory for the whole ride, wherever the rider is: docs/MEMORY.md`)
  assert.ok(names.over <= 500, `${names.over} real shop names have no room on the sheet (src/build/signs.ts). Nothing is wrong with the data of a new area: the sheet has to learn to hold only the names round the rider, docs/MEMORY.md. With every area of Hyderabad in, 399 of 2259 wait for that sheet`) // the whole city overflows the one sheet; the near-rider sheet of docs/MEMORY.md is still to be built
})
