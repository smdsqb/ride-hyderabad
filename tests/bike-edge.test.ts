import test from 'node:test'
import assert from 'node:assert/strict'
import { Bike, IDS, DT, clear, world } from './bike-lib.ts'
import { holdBack, nearEdge } from '../src/bike/edge.ts'
import { AREAS, areaAt, toEnd } from '../src/core/geo.ts'

const BOUNDS = (([x0, z0, x1, z1]) => ({ x0, z0, x1, z1 }))(AREAS[0].box), FAR = AREAS.find(a => a.id === 'miyapur')!.box, STRIP = AREAS.find(a => a.id === 'kondapur')!.box, EAST = (AREAS.find(a => a.id === 'jubilee') ?? AREAS[0]).box
/** Metres to the end of the map; the borders between two areas are open. */
const distXY = (x: number, z: number) => toEnd(x, z), dist = (b: Bike) => distXY(b.out.x, b.out.z)
const go = (b: Bike, w: ReturnType<typeof world>, s: number, steer = 0, until = 0) => { let low = 1e9; for (let n = 0; n < s / DT; n++) { clear(b); b.input.throttle = 1; b.input.sprint = 1; b.input.steer = steer; holdBack(b.input, b.out.x, b.out.z, b.out.vx, b.out.vz, b.out.heading); b.step(DT, w); low = Math.min(low, dist(b)); assert.equal(b.out.mode, 0, 'stays on the wheels'); const v = Math.hypot(b.out.vx, b.out.vz); if (until && (v < 0.05 || (dist(b) < until && v < 0.3))) break } return low }   // the map grew past the first three areas (Shamshabad, the ORR corridors): ride until the machine has settled at the border, not for a fixed 150 s — a U-turn needs the pace holdBack leaves in the TURN band

for (const id of IDS) for (const wet of [0, 1]) test(`${id}: flat out at the border, ${wet ? 'wet' : 'dry'}: stops short of it and can turn round`, t => {
  for (const [x, z, h] of [[0, BOUNDS.z0 + 700, 0], [EAST[2] - 700, 300, 90], [BOUNDS.x1 - 420, BOUNDS.z1 - 420, 135], [BOUNDS.x0 + 300, -900, -60], [-2000, FAR[1] + 700, 0], [STRIP[0] + 500, -4000, -90]] as const) {
    // the map grew past the first three areas: each start marches along its heading until the border is 700 m away, so the ride stays a ride to the border on any map
    let sx = x, sz = z; for (let k = 0; k < 2000 && distXY(sx, sz) > 700; k++) { sx += Math.sin(h * Math.PI / 180) * 40; sz += -Math.cos(h * Math.PI / 180) * 40 }
    const w = world({ wet }), b = new Bike(id); b.reset(w, sx, sz, h * Math.PI / 180, 1e9, 6); const low = go(b, w, 900, 0, 30);
    assert.ok(low > 5, `came to ${low.toFixed(2)} m from the border at heading ${h}`); assert.ok(dist(b) < 30, 'gets close to it all the same')    // now round: bars over until it points inwards, then straight on
    const inward = () => { const hx = Math.sin(b.out.heading), hz = -Math.cos(b.out.heading), l = Math.hypot(b.out.x, b.out.z); return -(hx * b.out.x + hz * b.out.z) / l }
    let back = 1e9, n = 0; while (inward() < 0.8 && n++ < 120) back = Math.min(back, go(b, w, 0.5, 1)); assert.ok(n < 120, 'turned round within 60 s'); assert.ok(back > 0.5, `turning round came to ${back.toFixed(2)} m`)
    go(b, w, 12); assert.ok(dist(b) > 40, `rides away again: ${dist(b).toFixed(0)} m`); t.diagnostic(`heading ${h}: stops at ${low.toFixed(1)} m, ${back.toFixed(1)} m while turning (${(n / 2).toFixed(0)} s)`)
  }
})
test('no hindrance away from the border or along it', () => {
  assert.equal(nearEdge(0, 0, 30, 0, 1, 0).max, Infinity); assert.equal(nearEdge(BOUNDS.x1 - 20, 0, 0, 20, 0, 1).max, Infinity); assert.equal(nearEdge(BOUNDS.x1 - 5, 0, -8, 0, -1, 0).max, Infinity)
  const I = { throttle: 1, brake: 0, sprint: 1, steer: 0 }; assert.equal(holdBack(I, BOUNDS.x1 - 5, 0, -8, 0, -Math.PI / 2), false); assert.deepEqual(I, { throttle: 1, brake: 0, sprint: 1, steer: 0 })
})

test('the border between two areas is open: from HITEC City to Miyapur without being held', () => {
  const w = world({}), b = new Bike('bullet'), seen = new Set<string>(); b.reset(w, -1776, -2100, -10 * Math.PI / 180, 1e9, 6)
  for (let n = 0; n < 400 / DT && b.out.z > FAR[1] + 400; n++) { clear(b); b.input.throttle = 1; b.input.steer = Math.max(-1, Math.min(1, -(b.out.heading + (b.out.x > -2560 ? 0.25 : 0)) * 2)); const was = b.input.throttle; holdBack(b.input, b.out.x, b.out.z, b.out.vx, b.out.vz, b.out.heading); assert.equal(b.input.throttle, was, `held at ${b.out.x.toFixed(0)}, ${b.out.z.toFixed(0)}`); b.step(DT, w); seen.add(areaAt(b.out.x, b.out.z)?.id ?? 'outside') }
  assert.deepEqual([...seen], ['hitec', 'kondapur', 'miyapur'])
})
