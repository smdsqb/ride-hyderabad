// Memory handed back at once. A browser clears away dead arrays only when a thread goes on asking for memory; a thread that rests after the start keeps its rubbish for the whole ride
// (29 December: 700 MB of arrays in the page, 280 of them in use). An array that is moved away ends in the same instant, collection or not.
/** Ends an array whose maker knows that nobody will read it again: afterwards it has no length. Nothing happens to a view of a part of a larger buffer, for the rest may still be wanted. */
export function free(v: ArrayBufferView | ArrayBufferLike | null | undefined): boolean {
  if (!v) return false; const b = (ArrayBuffer.isView(v) ? v.byteLength === v.buffer.byteLength ? v.buffer : null : v) as (ArrayBuffer & { transfer?: (n: number) => ArrayBuffer }) | null
  if (!b?.byteLength || typeof b.transfer !== 'function') return false; try { b.transfer(0); return true } catch { return false } // older browsers wait for their collection, as before
}
