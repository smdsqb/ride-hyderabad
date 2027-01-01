// Addresses with a version (src/core/dated.ts) and what browsers may keep (public/_headers). Run: node --test tests/dated.test.ts
import assert from 'node:assert/strict'
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
const root = fileURLToPath(new URL('..', import.meta.url)), walk = (d: string): string[] => readdirSync(d).flatMap(f => { const p = join(d, f); return statSync(p).isDirectory() ? walk(p) : /\.ts$/.test(f) ? [p] : [] })
const blocks: { path: string; says: string[] }[] = []; for (const l of readFileSync(root + 'public/_headers', 'utf8').split('\n')) if (l.startsWith('/')) blocks.push({ path: l, says: [] }); else if (/^ {2}\S/.test(l)) blocks.at(-1)!.says.push(l.trim())
const rules = blocks.filter(b => b.says.some(h => /^cache-control:/i.test(h))).map(b => b.path), folders = rules.map(r => r.slice(1).replace(/\/(\*|:file)$/, '')).filter(f => f !== 'assets')
test('only files with a hash in their name are kept for good, and index.html never', () => { const t = readFileSync(root + 'public/_headers', 'utf8'); assert.equal(t.match(/immutable/g)!.length, 1); assert.match(t, /^\/assets\/:file\n {2}Cache-Control: public, max-age=31536000, immutable$/m); assert.ok(blocks.length <= 100 && !rules.some(r => r === '/*' || r.includes('index'))); assert.ok(readdirSync(root + 'public/assets').every(f => statSync(join(root, 'public/assets', f)).isDirectory()), 'a file directly in public/assets has no hash in its name') })
test('whoever reads such a folder by itself puts the version into the address', () => {
  const at = new RegExp(`['"\`/](${folders.map(f => f.replace('/', '\\/')).join('|')})\\/`), bad: string[] = []
  for (const f of walk(root + 'src')) readFileSync(f, 'utf8').split('\n').forEach((l, i) => { for (const m of l.matchAll(/(?<![.\w])(fetch|getJson|get|loadAsync|src:)\s*\(([^;]{0,90})/g)) if (at.test(m[2]) && !/dated\(|assets\.url\(|\burl\(/.test(m[2]) && !l.trim().startsWith('//')) bad.push(`${f.slice(root.length)}:${i + 1} ${m[0].slice(0, 90)}`) })
  assert.deepEqual(bad, [])
})
test('every page is isolated, here as on the site, and the rule for all files says nothing about keeping them', () => {
  const all = blocks.find(b => b.path === '/*')!, here = readFileSync(root + 'vite.config.ts', 'utf8'); assert.deepEqual(all.says, ['Cross-Origin-Opener-Policy: same-origin', 'Cross-Origin-Embedder-Policy: require-corp'])
  for (const h of all.says) { const [k, v] = h.split(': '); assert.ok(here.includes(`'${k}': '${v}'`), `${k} is missing in vite.config.ts`) }
})
test('without a finished build an address stays as it is', async () => { const { dated } = await import('../src/core/dated.ts'); assert.equal(dated('world/ground/t_0_0.bin'), 'world/ground/t_0_0.bin') })
