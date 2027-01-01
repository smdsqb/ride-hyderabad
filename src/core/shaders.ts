// The text of a shader is needed while a pipeline is being made from it and never again; but as long as the page holds the module, the browser keeps everything that it worked out of the text.
// three.js holds them all for good: with 197 programs (3.5 MB of text) that was 266 MB in the process that draws, measured on 30 December. Here a module is let go a few seconds after it was last
// asked for, and made anew from the text, which three.js keeps, if a later pipeline wants it. ?modules=1 is the old way.
interface Held { module: object | null; at: number }
/** So long after the last question for it a module may go. */
const KEEP = 5000
export class Shaders {
  /** modules held now, let go, and made a second time */ held = 0; gone = 0; again = 0; private all = new Set<Held>(); private due = 0
  constructor(backend: any) {
    if (!backend.isWebGPUBackend) return; const make = backend.createProgram.bind(backend)
    backend.createProgram = (p: { code: string; stage: string; name: string }) => {
      make(p); const d = backend.get(p), own = d.module as { module: object; entryPoint: string }, q: Held = { module: own.module, at: performance.now() }; this.all.add(q); this.held++
      // three.js copies these two into the description of a pipeline (Object.assign), which asks the getter
      d.module = { entryPoint: own.entryPoint, get module() { return ask() } }; own.module = null as never
      const ask = () => { q.at = performance.now(); if (!q.module) { q.module = backend.device.createShaderModule({ label: `${p.stage}_${p.name}`, code: p.code }); this.all.add(q); this.held++; this.again++ } return q.module }
    }
  }
  /** Once a frame; looks once a second. `busy`: pipelines are being made. */
  tick(busy: boolean) {
    const t = performance.now(); if (busy || t < this.due || !this.all.size) return; this.due = t + 1000
    for (const q of this.all) if (t - q.at > KEEP) { q.module = null; this.all.delete(q); this.held--; this.gone++ }
  }
}
