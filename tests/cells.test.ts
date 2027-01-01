import assert from 'node:assert/strict'
import { test } from 'node:test'
import { Cells } from '../src/core/cells.ts'
import { free } from '../src/core/free.ts'
test('squares give back what was put in, in the same order, also after more is added', () => {
  const c = new Cells(), m = new Map<number, number[]>(); let s = 7; const r = (n: number) => (s = s * 16807 % 2147483647) % n
  const check = () => { for (const [k, l] of m) { const got: number[] = []; for (let i = c.at(k), e = c.last; i < e; i++) got.push(c.items[i]); assert.deepEqual(got, l) } assert.equal(c.size, m.size); assert.equal(c.at(999 << 16 | 5), c.last) }
  const put = (n: number) => { for (let i = 0; i < n; i++) { const k = r(180) - 90 << 16 | (r(180) - 90) & 0xffff; c.put(k, i); const l = m.get(k); if (l) l.push(i); else m.set(k, [i]) } }
  assert.equal(c.at(3), c.last); put(30000); check(); put(500); check(); let n = 0; for (const [k, l] of c.all()) { assert.deepEqual([...l], m.get(k)); n++ } assert.equal(n, m.size)
})
test('an array is ended at once, a view of a part of one is left alone', () => {
  const a = new Float32Array(100); assert.ok(free(a)); assert.equal(a.length, 0); const b = new Uint8Array(100), part = b.subarray(0, 50); assert.ok(!free(part)); assert.equal(b.length, 100); assert.ok(!free(null)); assert.ok(!free(new Uint8Array(0)))
})
