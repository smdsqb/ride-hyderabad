// "What is in this square?" for a whole city in three plain arrays. A Map of lists costs some 90 bytes for every square and as much again in spare room of the lists;
// here a number is four bytes and a square eight to sixteen. Filled, then read: the first question sorts it, and putting something in after that opens it again, which is slow. Numbers of one square come back in the order they were put in.
const EMPTY = -0x80000000, mix = (k: number) => { k = Math.imul(k ^ k >>> 16, 0x45d9f3b); return (k ^ k >>> 16) >>> 0 }
export class Cells {
  private keys = new Int32Array(1).fill(EMPTY); private from = new Int32Array(2); private mask = 0; /** all numbers, square by square */ items = new Int32Array(0); /** squares that hold something */ size = 0
  private wait: Int32Array | null = new Int32Array(1024); private n = 0
  /** Puts a number into a square; `key` any whole number but -2^31. */
  put(key: number, item: number) { let w = this.wait ?? this.open(); if (this.n + 2 > w.length) { const b = new Int32Array(w.length * 2); b.set(w); this.wait = w = b } w[this.n++] = key; w[this.n++] = item }
  private open() { const w = new Int32Array(Math.max(1024, this.items.length * 4)); let n = 0; for (const [k, l] of this.all()) for (const i of l) { w[n++] = k; w[n++] = i } this.n = n; return this.wait = w }
  /** Sorts what was put in. */
  close(): this {
    const w = this.wait; if (!w) return this; const n = this.n; let cap = 1024; const spot = (keys: Int32Array, k: number) => { let i = mix(k) & keys.length - 1; while (keys[i] !== k && keys[i] !== EMPTY) i = i + 1 & keys.length - 1; return i }
    let keys = new Int32Array(cap).fill(EMPTY), size = 0
    for (let q = 0; q < n; q += 2) { const i = spot(keys, w[q]); if (keys[i] !== EMPTY) continue; keys[i] = w[q]; if (++size * 1.5 > cap) { cap *= 2; const b = new Int32Array(cap).fill(EMPTY); for (const k of keys) if (k !== EMPTY) b[spot(b, k)] = k; keys = b } }
    const from = new Int32Array(cap + 1); for (let q = 0; q < n; q += 2) from[spot(keys, w[q]) + 1]++; for (let i = 0; i < cap; i++) from[i + 1] += from[i]
    const at = from.slice(0, cap), items = new Int32Array(n / 2); for (let q = 0; q < n; q += 2) items[at[spot(keys, w[q])]++] = w[q + 1]
    this.keys = keys; this.from = from; this.items = items; this.mask = cap - 1; this.size = size; this.wait = null; return this
  }
  /** Where the numbers of a square begin in `items`, or -1. They end at `end(place)`. Use: for (let i = c.at(key), e = c.last; i < e; i++) c.items[i] */
  at(key: number): number { if (this.wait) this.close(); const K = this.keys; let i = mix(key) & this.mask; while (K[i] !== key) { if (K[i] === EMPTY) { this.last = 0; return 0 } i = i + 1 & this.mask } this.last = this.from[i + 1]; return this.from[i] }
  /** end of the square asked for last */ last = 0;
  /** Every square with its numbers, in no order that means anything. */
  *all(): Generator<[number, Int32Array]> { for (let i = 0; i < this.keys.length; i++) if (this.keys[i] !== EMPTY) yield [this.keys[i], this.items.subarray(this.from[i], this.from[i + 1])] }
}
