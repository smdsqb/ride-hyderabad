import test from 'node:test'
import assert from 'node:assert/strict'
import { Mesher } from '../src/core/mesh.ts'
import { BLOCK, CityPlan, DIST, HIGH, LOOKS, MAP, ROOFS, rung, slotOf, STACK, STEP, WINDOW, windowAt, lookOf, type House, type Model } from '../src/core/citymap.ts'
// The map that glass walks across (src/core/citymap.ts): are walls where the data has them, and is a long stride always safe?
const box = (id: string, x: number, z: number, a: number, b: number, h: number, turn = 0): House => { const c = Math.cos(turn), s = Math.sin(turn), at = (u: number, v: number): [number, number] => [x + u * c - v * s, z + u * s + v * c]; return { id, p: [at(-a, -b), at(a, -b), at(a, b), at(-a, b)], y: 5, h, lv: Math.round(h / 4), use: 'office', style: 'it_glass_blue', seed: 1, col: 0 } }
const B = [box('low', 0, 0, 20, 10, 12), box('tower', 90, 30, 15, 15, 70, 0.5)], flat = { x0: -2300, z0: -2500, nx: 2, nz: 2, step: 5000, h: new Int16Array(4).fill(500) }, N = 512 /* texels: 1 km round the zero point */, A = -N / 2 * STEP
const bake = (houses: House[], models: Model[] = []) => { const p = new CityPlan(houses, [], null, flat, models, []); return { ...p.piece(-N / 2, -N / 2, N, N), looks: p.looks } }, m = bake(B)
const dist = (b: House, x: number, z: number) => { let q = 1e9, inside = false; b.p.forEach(([ax, az], i) => { const [bx, bz] = b.p[(i + 1) % 4], ex = bx - ax, ez = bz - az, u = Math.max(0, Math.min(1, ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez))); q = Math.min(q, Math.hypot(x - ax - ex * u, z - az - ez * u)); if ((az > z) !== (bz > z) && x < ex * (z - az) / ez + ax) inside = !inside }); return inside ? -q : q }
const cell = (x: number, z: number) => (Math.floor((z - A) / STEP) * N + Math.floor((x - A) / STEP)) * 4, mid = (v: number) => Math.floor(v / STEP) * STEP + STEP / 2

test('walls lie where the outline has them, to a texel byte', () => { for (let x = -40; x < 140; x += 7) for (let z = -40; z < 80; z += 7) { const cx = mid(x), cz = mid(z), d = Math.min(...B.map(b => dist(b, cx, cz))), got = m.map[cell(x, z)] / DIST.per + DIST.lo; if (d > DIST.lo && d < 23.8) assert.ok(Math.abs(got - d) < 0.13, `${x},${z}: ${got} is not ${d}`) } })
test('roof, ground and look of the house', () => { const k = cell(0, 0); assert.ok(Math.abs(m.map[k + 2] / HIGH.per + HIGH.lo - 17) < 0.5); assert.ok(Math.abs(m.map[k + 1] / HIGH.per + HIGH.lo - 5) < 0.5); assert.ok(m.map[k + 3] > 0); assert.equal(m.map[cell(-400, -400) + 2], 0); assert.equal(m.looks.length, LOOKS * 12) })
test('a stride is never longer than the way to the next house that is high enough', () => {
  let close = 0, n = 0; for (let l = 0; l < STACK.n; l++) for (let x = -60; x < 160; x += 5) for (let z = -60; z < 110; z += 5) {
    const i = Math.floor((x - A) / STACK.step), j = Math.floor((z - A) / STACK.step), got = m.stack[(l * N / 2 + j) * N / 2 + i] / STACK.per, cx = A + (i + 0.5) * STACK.step, cz = A + (j + 0.5) * STACK.step, d = Math.min(127.5, ...B.filter(b => b.y + b.h > rung(l) + 0.8).map(b => Math.max(0, dist(b, cx, cz)))); assert.ok(got <= d + 0.01, `layer ${l} at ${x},${z}: ${got} > ${d}`); if (d > 10 && d < 100) { n++; close += got / d } }
  assert.ok(close / n > 0.75, `strides are only ${(close / n).toFixed(2)} of what is free`)
})
test('landmarks keep the colours of their dossier whatever the building list says', () => { const l = lookOf({ ...B[0], id: 'w122449741', style: 'house' }); assert.ok(l.wall[0] > 0.75 && l.w === 1 && l.mirror > 0.7) })
test('a landmark stands in the map as it is drawn, not as its outline in the building list has it', () => {
  // Drawn six metres inside its outline, as Argus is: walls of light panels, the south side with glass in front of them.
  const g = new Mesher(), at: [number, number, number] = [300, 5, -200], H = 40; g.look({ col: 0xc8c8c8 }).box(0, 0, 0, 48, H, 28); g.glass(0x1b3c50, 0.5, 0.4, 1, { spandrel: 0.25 }).quad([-24, 0, 14.05], [24, 0, 14.05], [24, H, 14.05], [-24, H, 14.05], 0, 0, 32, 10)
  const models = g.out().flatMap((b, i) => b.ni && i < 2 ? [{ id: 'mark', at, glass: i === 1, pos: b.pos, att: b.att, index: b.index }] : []), house = { ...box('mark-way', 300, -200, 30, 20, H), lm: 'mark' }, drawn = box('', 300, -200, 24, 14, H)
  assert.equal(models.length, 2); const q = bake([...B, house], models); let n = 0
  for (let x = 262; x < 340; x += 3) for (let z = -232; z < -166; z += 3) { const cx = mid(x), cz = mid(z), d = dist(drawn, cx, cz), got = q.map[cell(x, z)] / DIST.per + DIST.lo; if (d < DIST.lo + 0.2 || d > 20) continue; n++; assert.ok(Math.abs(got - d) < 0.2, `${x},${z}: ${got.toFixed(2)} is not ${d.toFixed(2)}`) }
  assert.ok(n > 200); assert.ok(Math.abs(q.map[cell(300, -200) + 2] / HIGH.per + HIGH.lo - 45) < 0.6, 'roof')
  const share = (z: number) => { const l = q.map[cell(300, z) + 3]; return q.looks[(LOOKS * 2 + l) * 4 + 1] }, south = share(-184), north = share(-216); assert.ok(south > 60 && north === 0, `glass share south ${south}, north ${north}`)
  const old = bake([...B, house]); assert.ok(Math.abs(old.map[cell(300, -183)] / DIST.per + DIST.lo + 3) < 1.2, 'without the model the outline counts')
})
test('blocks baked one by one are the same as a large piece: no seam, whatever stands across a border', () => {
  const many = Array.from({ length: 60 }, (_, k) => box('b' + k, -900 + (k * 377) % 1800, -900 + (k * 613) % 1800, 8 + k % 5 * 9, 6 + k % 7 * 5, 6 + k * 1.9, k * 0.37)), n = BLOCK / STEP, p = new CityPlan(many, [], null, flat), all = p.piece(-2 * n, -2 * n, 4 * n, 4 * n)
  for (let j = -2; j < 2; j++) for (let i = -2; i < 2; i++) { const b = p.piece(i * n, j * n, n, n); let bad = 0
    for (let v = 0; v < n; v++) for (let u = 0; u < n * 4; u++) if (b.map[v * n * 4 + u] !== all.map[((j + 2) * n + v) * n * 16 + (i + 2) * n * 4 + u]) bad++
    for (let l = 0; l < STACK.n; l++) for (let v = 0; v < n / 2; v++) for (let u = 0; u < n / 2; u++) if (b.stack[(l * n / 2 + v) * n / 2 + u] !== all.stack[(l * n * 2 + (j + 2) * n / 2 + v) * n * 2 + (i + 2) * n / 2 + u]) bad++
    for (let v = 0; v < 8; v++) for (let u = 0; u < 8; u++) if (b.roofs[v * 8 + u] !== all.roofs[((j + 2) * 8 + v) * 32 + (i + 2) * 8 + u]) bad++; assert.equal(bad, 0, `block ${i},${j}`) }
})
test('the window follows the rider: always 1.6 km round him, each block has a place of its own, and riding to and fro over a border asks for nothing', () => {
  let w: { i: number; j: number } | null = null, moves = 0; for (let z = -7300; z < 2400; z += 3) { const x = -1800 + 400 * Math.sin(z / 500), was: { i: number; j: number } | null = w; w = windowAt(x, z, w); if (was && (was.i !== w.i || was.j !== w.j)) moves++; assert.ok(Math.min(x - w.i * BLOCK, (w.i + WINDOW) * BLOCK - x, z - w.j * BLOCK, (w.j + WINDOW) * BLOCK - z) > 1600) }
  assert.ok(moves < 40, `${moves} moves`); assert.equal(MAP.w * STEP, WINDOW * BLOCK); assert.equal(STACK.w * STACK.step, WINDOW * BLOCK)
  const s = new Set<number>(); for (let j = -9; j < -9 + WINDOW; j++) for (let i = -5; i < -5 + WINDOW; i++) s.add(slotOf(i, j)); assert.equal(s.size, WINDOW * WINDOW); assert.equal(slotOf(-3, 5), slotOf(-3 + WINDOW, 5 - WINDOW))
  let a = windowAt(256, 0, null); const first = a; for (let k = 0; k < 20; k++) a = windowAt(256 + (k % 2 ? 60 : -60), 0, a); assert.deepEqual(a, first); assert.ok(ROOFS.w * ROOFS.h < 110000)   // Jeedimetla reaches 8.1 km east and 9.8 km north, Shamshabad 24.5 km south: 190 x 537 squares of 64 m over the baked areas
})
test('an area that is added leaves the looks of the areas before it as they were', () => {
  const far = { ...box('far', -2200, -6300, 20, 20, 30), style: 'villa' as const }, one = new CityPlan(B, [], null, flat), two = new CityPlan([far, ...B], [], null, flat); assert.deepEqual([...two.looks.subarray(4, 4 + one.nLooks * 4)], [...one.looks.subarray(4, 4 + one.nLooks * 4)]); assert.ok(two.nLooks > one.nLooks)
})
