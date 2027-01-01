// The browser clears away what nobody needs only when a page goes on asking for memory. A ride does not: what the start left behind (about 230 MB of objects, and in the process that draws everything
// that hung on the let-go shader modules, core/shaders.ts) stayed for as long as anybody rode. A page cannot order a collection, but it may ask how much memory it uses, and to answer that Chrome collects
// first, in small steps between the frames. Measured on 30 December: 618 MB back in both processes, longest frame 22 ms with and without it. The function is there only in a page that
// is isolated from others: the two Cross-Origin lines in public/_headers and vite.config.ts. Elsewhere nothing happens. ?tidy=0 switches it off.
const AFTER = 7000, EVERY = 300000
export class Tidy {
  /** bytes in use by the page and its helpers at the last count, as the browser says */ bytes = 0; counts = 0; private next = 0; private ask: (() => Promise<{ bytes: number }>) | null
  constructor(want = true) { const p = performance as unknown as { measureUserAgentSpecificMemory?: () => Promise<{ bytes: number }> }; this.ask = want && globalThis.crossOriginIsolated && p.measureUserAgentSpecificMemory ? () => p.measureUserAgentSpecificMemory!() : null }
  /** Once a frame. `busy`: the start still leaves things behind. */
  tick(busy: boolean) {
    if (!this.ask) return; const t = performance.now(); if (busy) { if (!this.counts) this.next = t + AFTER; return } if (t < this.next) return
    this.next = t + EVERY; this.ask().then(r => { this.bytes = r.bytes; this.counts++ }, () => { this.ask = null })
  }
}
/** Numbers that several helpers read and nobody changes any more: one copy for all of them where the page is isolated, else one each, as before. */
export const forAll = (n: number): Int16Array => globalThis.crossOriginIsolated && typeof SharedArrayBuffer !== 'undefined' ? new Int16Array(new SharedArrayBuffer(n * 2)) as unknown as Int16Array : new Int16Array(n)
export const isShared = (v: ArrayBufferView) => typeof SharedArrayBuffer !== 'undefined' && v.buffer instanceof SharedArrayBuffer
