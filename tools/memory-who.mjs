#!/usr/bin/env node
// Reads a heap snapshot (tools/memory.mjs --snap file) and says who holds the array buffers: the shortest way from the page to each, by the names of the fields.
// node tools/memory-who.mjs file.heapsnapshot [how many, 40]
import { readFileSync } from 'node:fs'
const J = JSON.parse(readFileSync(process.argv[2], 'utf8')), m = J.snapshot.meta, N = J.nodes, E = J.edges, S = J.strings, nf = m.node_fields.length, ef = m.edge_fields.length, count = N.length / nf
const nT = m.node_fields.indexOf('type'), nN = m.node_fields.indexOf('name'), nS = m.node_fields.indexOf('self_size'), nE = m.node_fields.indexOf('edge_count'), eT = m.edge_fields.indexOf('type'), eN = m.edge_fields.indexOf('name_or_index'), eTo = m.edge_fields.indexOf('to_node'), kinds = m.edge_types[0], types = m.node_types[0]
const from = new Int32Array(count).fill(-1), by = new Int32Array(count).fill(-1), first = new Int32Array(count + 1); for (let i = 0, e = 0; i < count; i++) { first[i] = e; e += N[i * nf + nE]; first[i + 1] = e }
// breadth first from the root, weak links left out; the plain ways of the page before those through the machinery of the browser
let line = [0]; from[0] = 0; const weak = kinds.indexOf('weak'), late = []
while (line.length || late.length) { if (!line.length) line = late.splice(0); const next = []; for (const i of line) for (let e = first[i]; e < first[i + 1]; e++) { const t = E[e * ef + eT]; if (t === weak) continue; const to = E[e * ef + eTo] / nf; if (from[to] < 0) { from[to] = i; by[to] = e; next.push(to) } } line = next }
const name = i => S[N[i * nf + nN]].slice(0, 40), edge = e => { const t = kinds[E[e * ef + eT]], v = E[e * ef + eN]; return t === 'element' || t === 'hidden' ? `[${v}]` : S[v].slice(0, 40) }
const way = i => { const w = []; for (let k = i; k !== 0 && w.length < 40; k = from[k]) w.unshift(`${edge(by[k])}`); return w.filter(q => !/^(\[\d+\]|elements|backing_store|properties|table|context|previous|scope_info|shared|feedback_cell|map|code|native_context|global_proxy_object)$/.test(q)) }
const sum = new Map(); let all = 0; for (let i = 0; i < count; i++) { if (!/ArrayBufferData/.test(name(i))) continue; const n = N[i * nf + nS]; all += n; if (n < 32768) continue; const w = way(i).slice(-9).map(q => q.replace(/\d{2,}/g, '#')).join(' . '), q = sum.get(w) ?? [0, 0]; q[0] += n; q[1]++; sum.set(w, q) }
console.log('array buffers in all', (all / 1048576).toFixed(0), 'MB'); for (const [w, [n, c]] of [...sum].sort((a, b) => b[1][0] - a[1][0]).slice(0, +(process.argv[3] ?? 40))) console.log((n / 1048576).toFixed(1).padStart(7), 'MB', String(c).padStart(5), w.slice(-170))
const sizes = new Map(); for (let i = 0; i < count; i++) { const k = types[N[i * nf + nT]] + ' ' + name(i), q = sizes.get(k) ?? [0, 0]; q[0] += N[i * nf + nS]; q[1]++; sizes.set(k, q) } console.log('--- objects by kind'); for (const [k, [n, c]] of [...sizes].sort((a, b) => b[1][0] - a[1][0]).slice(0, 14)) console.log((n / 1048576).toFixed(1).padStart(7), 'MB', String(c).padStart(8), k)

// Objects by who holds them: the shortest ways make a tree; what hangs under each branch is added up, and a branch is named where it carries more than a tenth of a megabyte less than its parent.
const under = new Float64Array(count), order = []; { let l = [0]; const kids = Array.from({ length: count }, () => null); for (let i = 1; i < count; i++) if (from[i] >= 0) (kids[from[i]] ??= []).push(i); while (l.length) { const n = []; for (const i of l) { order.push(i); if (kids[i]) for (const k of kids[i]) n.push(k) } l = n } }
for (let k = order.length - 1; k >= 0; k--) { const i = order[k]; if (!/ArrayBufferData|ExternalStringData/.test(name(i))) under[i] += N[i * nf + nS]; if (i) under[from[i]] += under[i] }
const big = order.filter(i => under[i] > 4e5), kid = new Map(); for (const i of big) if (i) kid.set(from[i], Math.max(kid.get(from[i]) ?? 0, under[i]))
console.log('--- objects by holder (array buffers and source text not counted)'); const seenWay = new Set(); let shown = 0
for (const i of big.sort((a, b) => under[b] - under[a])) { if ((kid.get(i) ?? 0) > under[i] * 0.82) continue; const w = way(i).slice(-6).map(q => q.replace(/\d{2,}/g, '#')).join(' . '); if (seenWay.has(w)) continue; seenWay.add(w); console.log((under[i] / 1048576).toFixed(1).padStart(7), 'MB', name(i).slice(0, 18).padEnd(18), w.slice(-150)); if (++shown > 44) break }
