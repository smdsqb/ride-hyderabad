// Folded shapes (src/core/fold.ts): what comes out is what went in. Run: node --test tests/fold.test.ts
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { fold, unfold } from '../src/core/fold.ts'
test('every kind of number comes back the same, each in a buffer of its own', async () => {
  const n = 999, r = (k: number) => Math.sin(k * 12.9898) * 43758.5453 % 1, of = { nrm: Int8Array.from({ length: n * 4 }, (_, i) => r(i) * 127), pos: Float32Array.from({ length: n * 3 }, (_, i) => r(i) * 5000), b: Uint16Array.from({ length: n * 4 }, (_, i) => Math.abs(r(i)) * 65535), index: Uint32Array.from({ length: n * 6 }, (_, i) => i * 7 % n), a: Uint8Array.from({ length: n * 4 + 1 }, (_, i) => i) }
  const f = await fold(of), back = await unfold(f); assert.equal(f.bytes, Object.values(of).reduce((s, a) => s + a.byteLength, 0)); assert.deepEqual(Object.keys(back).sort(), Object.keys(of).sort())
  for (const [k, a] of Object.entries(of)) { assert.equal(back[k].constructor, a.constructor, k); assert.deepEqual(back[k], a, k); assert.equal(back[k].buffer.byteLength, a.byteLength, k) }
})
test('a view of a part of a larger buffer folds only that part, and nothing folds to nothing', async () => {
  const all = Float32Array.from({ length: 100 }, (_, i) => i), back = await unfold(await fold({ pos: all.subarray(10, 20), index: new Uint16Array(0) })); assert.deepEqual([...back.pos], [10, 11, 12, 13, 14, 15, 16, 17, 18, 19]); assert.equal(back.index.length, 0)
})
