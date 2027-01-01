// Shapes that nobody sees yet, folded small. What a far bridge has in rails, cables and lamps is drawn within 150 m only, yet lay in memory whole, for every bridge of the city: 19.6 MB in December for three
// areas, 3.5 folded, and it grows with every flyover. Folding loses nothing: the numbers that come out are the numbers that went in (tests/fold.test.ts).
/** Bytes through one of the browser's own packers. It works beside the thread that asks. */
export const through = async (b: Uint8Array, s: { readable: ReadableStream; writable: WritableStream }) => new Uint8Array(await new Response(new Blob([b as Uint8Array<ArrayBuffer>]).stream().pipeThrough(s as any)).arrayBuffer())
type Numbers = Float32Array | Uint32Array | Int32Array | Uint16Array | Int16Array | Uint8Array | Int8Array
const KINDS = { Float32Array, Uint32Array, Int32Array, Uint16Array, Int16Array, Uint8Array, Int8Array } as const
/** name, kind, how many numbers; widest numbers first, so that each stands where its kind may stand */
export interface Folded { parts: [string, keyof typeof KINDS, number][]; data: Uint8Array; /** unfolded */ bytes: number }
export async function fold(of: Record<string, Numbers>): Promise<Folded> {
  const list = Object.entries(of).sort((a, b) => b[1].BYTES_PER_ELEMENT - a[1].BYTES_PER_ELEMENT), bytes = list.reduce((n, [, a]) => n + a.byteLength, 0), all = new Uint8Array(bytes); let o = 0
  for (const [, a] of list) { all.set(new Uint8Array(a.buffer, a.byteOffset, a.byteLength), o); o += a.byteLength }
  return { parts: list.map(([k, a]) => [k, a.constructor.name as keyof typeof KINDS, a.length]), data: await through(all, new CompressionStream('deflate-raw')), bytes }
}
/** Every array comes back with a buffer of its own, so that each can be let go by itself (core/free.ts). */
export async function unfold(f: Folded): Promise<Record<string, Numbers>> {
  const b = (await through(f.data, new DecompressionStream('deflate-raw'))).buffer, out: Record<string, Numbers> = {}; let o = 0
  for (const [k, kind, n] of f.parts) { const K = KINDS[kind], e = o + n * K.BYTES_PER_ELEMENT; out[k] = new K(b.slice(o, e)); o = e }
  return out
}
