"""Bakes what the distant view needs (run after the ground bake of an area, and after ring_fetch.py osm, overture, heights):
  src/ground/far/over-<area>.webp  an area seen from above, 2 m a pixel: average colour of each surface (src/ground/looks.ts) over the surface raster of its tiles
  src/ground/far/ring.webp         the country round the areas (ring_box.py), 8 m a pixel, alpha = land (0 = water)
  src/ground/far/ring.bin          ground heights of that rectangle, 128 m apart, Int16 centimetres
  src/ground/far/blocks.bin        buildings outside the areas as boxes, see groups() in src/ground/far/frame.ts
  public/world/around.json, .bin   ground heights in the gaps between and beside the areas, 16 m apart, Int16 centimetres (src/core/join.ts fills the height table with them)
Each picture also comes at half size (.s.webp) for phones. An area without tiles or heights yet is left to the country's picture and the elevation model; run this again when it has them.
Sources: Copernicus GLO-30 (heights), OpenStreetMap (roads, water, parks), Overture (building boxes), Google Open Buildings 2.5D (building heights).
Usage: node tools/heavy.mjs cpu -- data/.venv/bin/python src/ground/bake/far_bake.py [over] [heights] [ring] [blocks]
FAR_FROM=<folder> reads the areas' own tables from another public/world where it has them."""
import gzip, json, math, os, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates, minimum_filter, label, find_objects, zoom
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ring_box import ROOT, LAT0, LON0, MX, MZ, Y0, TILE, AREAS, PLANNED, TI, I0, I1, J0, J1, X0, Z0, X1, Z1
RAW, WORLD, OUT = f'{ROOT}/data/raw', f'{ROOT}/public/world', f'{ROOT}/src/ground/far'; os.makedirs(OUT, exist_ok=True)
X = lambda lon: (np.asarray(lon) - LON0) * MX
Z = lambda lat: -(np.asarray(lat) - LAT0) * MZ
def own_file(p):
    """A table of an area: from FAR_FROM (another tree's public/world, while an area is still being baked there) if it is there, else from this tree."""
    f = os.environ.get('FAR_FROM'); return f'{f}/{p}' if f and os.path.exists(f'{f}/{p}') else f'{WORLD}/{p}'
table = lambda n, p: own_file(p if n == 'hitec' else f'areas/{n}/{p}')
def unpacked(p):
    b = open(p, 'rb').read(); return gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
def picture(rgb, name, q, qs):
    """The picture and its half: every pixel of the half is the plain mean of 2 x 2, as in tools/small/pictures.py."""
    a = (rgb * 255).round().clip(0, 255).astype(np.uint8); mode, c = ('RGBA', 4) if a.shape[2] == 4 else ('RGB', 3); more = dict(alpha_quality=60) if c == 4 else {}
    Image.fromarray(a, mode).save(f'{OUT}/{name}.webp', quality=q, method=6, **more)
    b = a.astype(np.uint16); h = ((b[0::2, 0::2] + b[1::2, 0::2] + b[0::2, 1::2] + b[1::2, 1::2] + 2) // 4).astype(np.uint8); Image.fromarray(h, mode).save(f'{OUT}/{name}.s.webp', quality=qs, method=6, exact=True, **(dict(alpha_quality=95) if c == 4 else {}))
    return f"{a.shape[1]} x {a.shape[0]}, {os.path.getsize(f'{OUT}/{name}.webp') // 1024} kB, half {os.path.getsize(f'{OUT}/{name}.s.webp') // 1024} kB"
srgb = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
lin = lambda h: np.array([((c / 255 + .055) / 1.055) ** 2.4 if c / 255 > .04045 else c / 255 / 12.92 for c in (int(h[i:i + 2], 16) for i in (1, 3, 5))])
def noise(n, cells, seed, octaves=4):
    r = np.random.default_rng(seed); o = np.zeros((n, n)); a = 1.
    for _ in range(octaves): g = r.random((cells + 3, cells + 3)); o += a * zoom(g, (n + 2 * n / cells) / (cells + 3) * 1.02, order=3)[:n, :n]; a *= .55; cells *= 2
    return (o - o.mean()) / o.std()
def over():
    pal = json.loads(subprocess.check_output(['node', '--input-type=module', '-e', f"import('{Path(ROOT).as_uri()}/src/ground/looks.ts').then(m => console.log(JSON.stringify(Array.from({{length: 32}}, (_, i) => m.meanColour(i)))))"])); P = np.array(pal, np.float32); P = np.vstack([P, np.repeat(P[15:16], 224, 0)]); P[21] = P[1]; P[0] = P[15]
    for n in AREAS:
        if n in PLANNED: continue   # an area with no bake yet has no tiles, and its picture waits for the bake
        t = [k for k, v in TI.items() if v == n]; have = [k for k in t if os.path.exists(own_file(f'surf/t_{k[0]}_{k[1]}.bin'))]
        if len(have) < len(t) / 2 or not t: print('over', n, 'has', len(have), 'of', len(t), 'tiles: left as it is'); continue
        i0, j0 = min(i for i, _ in t), min(j for _, j in t); W, H = (max(i for i, _ in t) + 1 - i0) * 128, (max(j for _, j in t) + 1 - j0) * 128; img = np.zeros((H, W, 3), np.float32) + P[15]
        for i, j in have: s = np.frombuffer(unpacked(own_file(f'surf/t_{i}_{j}.bin')), np.uint8).reshape(1024, 1024); a, b = (i - i0) * 128, (j - j0) * 128; img[b:b + 128, a:a + 128] = P[s].reshape(128, 8, 128, 8, 3).mean((1, 3))
        print('over', n, len(have), 'tiles,', picture(srgb(img), f'over-{n}', 78, 84))
HS = 16                                                       # the ground of the country is worked out 16 m apart
def known():
    """The areas' own ground on that lattice, NaN where nobody knows it. Where two areas know a point the later one counts, as in src/core/join.ts."""
    k = np.full(((Z1 - Z0) // HS + 1, (X1 - X0) // HS + 1), np.nan)
    for n in AREAS:
        f = table(n, 'height.json')
        if not os.path.exists(f): print('heights:', n, 'has none yet, the elevation model stands in'); continue
        m = json.load(open(f)); h = np.frombuffer(unpacked(table(n, m.get('file', 'height.bin'))), '<i2').reshape(m['nz'], m['nx']) / 100.; q = int(HS / m['step']); a, b = int(m['x0'] - X0) // HS, int(m['z0'] - Z0) // HS; h = h[::q, ::q]; k[b:b + h.shape[0], a:a + h.shape[1]] = h
    return k
def bare():
    """The elevation model without its roofs and trees, 32 m apart: a sheet as in pipeline/terrain_dem.py, where what stands above it pulls a tenth as hard as what lies below, and built-up places hardly count.
    Against the ground of HITEC City (29 December 2026): half within 0.5 m, 90 % within 1.8 m."""
    import scipy.sparse as sp; from scipy.sparse.linalg import cg
    s = 32; d = np.load(f'{RAW}/dem_cop30.npz'); GX, GZ = np.meshgrid(np.arange(X0, X1 + 1, s), np.arange(Z0, Z1 + 1, s)); lat, lon = LAT0 - GZ / MZ, LON0 + GX / MX; z = map_coordinates(d['z'].astype(float), [(lat - d['lat0']) / d['dlat'], (lon - d['lon0']) / d['dlon']], order=1, mode='nearest') - Y0; nz, nx = z.shape; f = s // 4
    b = gaussian_filter(np.pad(tall() > 2.4, f // 2)[:nz * f, :nx * f].reshape(nz, f, nx, f).mean((1, 3)).astype(float), .5); w0 = np.clip(1 - 1.6 * b, .03, 1); dens = np.clip(gaussian_filter(b, 1.5) / .22, 0, 1); q = ((13 + 27 * dens * dens * (3 - 2 * dens)) / s) ** 2
    one = lambda m: sp.identity(m, format='csr'); d2 = lambda m: sp.diags([1., -2., 1.], [0, 1, 2], shape=(m - 2, m)); d1 = lambda m: sp.diags([-1., 1.], [0, 1], shape=(m - 1, m)); A = [sp.kron(one(nz), d2(nx)), sp.kron(d2(nz), one(nx)), math.sqrt(2) * sp.kron(d1(nz), d1(nx))]
    L = sp.vstack([sp.diags(w.ravel()) @ a for w, a in zip([q[:, 1:-1], q[1:-1], (q[1:, 1:] + q[:-1, :-1]) / 2], A)]).tocsr(); Q = (L.T @ L).tocsr(); h = z.copy()
    for _ in range(6):
        r = z - h; w = w0 * np.where(r > 0, 1 / (1 + (r / 1.2) ** 2) * .5 + .05, 1.); m = Q + sp.diags(w.ravel()); h, bad = cg(m.tocsr(), (w * z).ravel(), x0=h.ravel(), rtol=1e-5, maxiter=400, M=sp.diags(1 / m.diagonal())); h = h.reshape(nz, nx); assert not bad
    return h
_g = None
def ground():
    """Bare ground of the country on a 16 m lattice. The difference to the areas' own heights along their borders fades out over some 420 m (a sheet that falls back to nothing by itself, so that between two areas there is no step either)."""
    global _g
    if _g is not None: return _g
    k = known(); e = map_coordinates(bare(), np.meshgrid(np.arange(k.shape[0]) / 2, np.arange(k.shape[1]) / 2, indexing='ij'), order=3, mode='nearest'); on = ~np.isnan(k); c = np.where(on, k - e, 0.); pad = lambda v: np.pad(v, 1, mode='edge'); w = 4 + (HS / 420) ** 2
    print('elevation model against the areas:', np.percentile(np.abs(c[on]), [50, 90, 99]).round(1), 'm off, mean', c[on].mean().round(2))
    for s in (8, 4, 2, 1):                                     # from coarse to fine, so that it settles quickly
        o, v = on[::s, ::s], np.where(on, k - e, 0.)[::s, ::s]; u = c[::s, ::s] if s == 8 else np.where(o, v, map_coordinates(u, np.meshgrid(np.arange(v.shape[0]) / 2, np.arange(v.shape[1]) / 2, indexing='ij'), order=1, mode='nearest')); ws = 4 + (HS * s / 420) ** 2; red = np.indices(v.shape).sum(0) % 2 == 0
        for _ in range(160):
            for half in (red, ~red): p = pad(u); n = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / ws; u = np.where(half & ~o, u + 1.5 * (n - u), u)
    _g = np.where(on, k, e + u); return _g
at_ground = lambda x, z: map_coordinates(ground(), [(np.asarray(z) - Z0) / HS, (np.asarray(x) - X0) / HS], order=1, mode='nearest')
def heights():
    g = ground(); q = 128 // HS; (g[::q, ::q] * 100).round().clip(-32768, 32767).astype('<i2').tofile(f'{OUT}/ring.bin'); x0, z0 = I0 * TILE, J0 * TILE; a, b = (x0 - X0) // HS, (z0 - Z0) // HS; nx, nz = (I1 - I0) * TILE // HS + 1, (J1 - J0) * TILE // HS + 1
    h = (g[b:b + nz, a:a + nx] * 100).round().clip(-32768, 32767); deep = minimum_filter(~np.isnan(known()[b:b + nz, a:a + nx]), 5, mode='nearest'); h[deep] = 0          # nobody reads it inside the areas: zeros travel for nothing
    h.astype('<i2').tofile(f'{WORLD}/around.bin'); json.dump(dict(x0=x0, z0=z0, nx=nx, nz=nz, step=HS), open(f'{WORLD}/around.json', 'w')); print('ring.bin', g[::q, ::q].shape, 'heights', g.min().round(), g.max().round(), '; around', nz, nx, f'{deep.mean():.0%} known by the areas')
def rings(name):
    out = []
    for e in json.load(open(f'{RAW}/ring/osm_{name}.json'))['elements']:
        if 'geometry' in e: out.append((e.get('tags', {}), [np.stack([X([p['lon'] for p in e['geometry']]), Z([p['lat'] for p in e['geometry']])], 1)]))
        elif 'members' in e: # join the outer ways end to end
            w = [np.stack([X([p['lon'] for p in q['geometry']]), Z([p['lat'] for p in q['geometry']])], 1) for q in e['members'] if q.get('role') != 'inner' and 'geometry' in q]; parts = []
            while w:
                a = w.pop(0); go = True
                while go and np.hypot(*(a[0] - a[-1])) > 1:
                    go = False
                    for i, b in enumerate(w):
                        if np.hypot(*(a[-1] - b[0])) < 1: a = np.vstack([a, b[1:]]); w.pop(i); go = True; break
                        if np.hypot(*(a[-1] - b[-1])) < 1: a = np.vstack([a, b[::-1][1:]]); w.pop(i); go = True; break
                parts.append(a)
            out.append((e.get('tags', {}), parts))
    return out
def boxes():
    import duckdb; q = duckdb.connect().execute(f"SELECT lon, lat, w, d, coalesce(h, 0), coalesce(f, 0) FROM read_parquet('{RAW}/ring/ov_boxes_*.parquet')").fetchnumpy(); k = list(q); return np.stack([X(q[k[0]]), Z(q[k[1]]), q[k[2]], q[k[3]], q[k[4]], q[k[5]]], 1).astype(np.float32)
S = 4; NX, NZ = (X1 - X0) // S, (Z1 - Z0) // S               # pictures of the country are drawn 4 m a pixel and halved at the end
px = lambda p: [((a - X0) / S, (b - Z0) / S) for a, b in p]
WIDE = {'motorway': 30, 'trunk': 26, 'primary': 22, 'secondary': 16, 'tertiary': 11, 'residential': 6, 'unclassified': 7}
def tall(): return np.load(f'{RAW}/ring/heights_4m.npz')['h'].astype(np.float32)
def dice(x, z, k):
    """A number from 0 to 1 that belongs to a place, so that a house keeps its colour when the bake is repeated with other data."""
    v = np.sin(np.floor(x) * 127.1 + np.floor(z) * 311.7 + k * 74.7) * 43758.5453; return v - np.floor(v)
def spread(c, s):
    """Noise over the 16 km round HITEC City, as it always was, mirrored outwards from there."""
    n = zoom(noise(1024, c, s), 4, order=1).astype(np.float32); a, b = max(0, (-8192 - X0) // S), max(0, (-8192 - Z0) // S); n = np.pad(n, ((b, max(0, NZ - b - 4096)), (a, max(0, NX - a - 4096))), mode='reflect'); i, j = max(0, (X0 + 8192) // S), max(0, (Z0 + 8192) // S); return n[j:j + NZ, i:i + NX]
def ring():
    t = time.time(); B = boxes(); built = tall() > 2.4; dens = gaussian_filter(built.astype(np.float32), 22); n1, n2, n3 = spread(18, 1), spread(60, 2), spread(170, 5)
    soil, scrub, tree, roof, road = (lin(c).astype(np.float32) for c in ('#9c8a70', '#7e7c54', '#4f5d37', '#b4aea3', '#726e67'))
    G = Image.new('L', (NX, NZ)); D = ImageDraw.Draw(G)
    for tg, ps in rings('green'):
        v = 130 if tg.get('leisure') in ('golf_course', 'pitch') or tg.get('landuse') in ('grass', 'recreation_ground') else 220 if tg.get('natural') in ('wood',) or tg.get('landuse') == 'forest' or tg.get('leisure') == 'park' else 90
        for p in ps:
            if len(p) > 2: D.polygon(px(p), fill=v)
    L = Image.new('L', (NX, NZ)); D = ImageDraw.Draw(L)
    for e in sorted(json.load(open(f'{RAW}/ring/osm_roads.json'))['elements'], key=lambda e: WIDE.get(e.get('tags', {}).get('highway'), 6)):
        if 'geometry' in e: w = WIDE.get(e['tags'].get('highway'), 6); D.line(px(zip(X([p['lon'] for p in e['geometry']]), Z([p['lat'] for p in e['geometry']]))), fill=255 if w > 9 else 190, width=max(1, round(w / S)))
    # Roofs, each with its own tone, a dark side to the north-west where its shadow falls. Boxes from Overture, holes in the raster from the height model.
    M = Image.new('I', (NX, NZ)); D = ImageDraw.Draw(M)
    for k, b in enumerate(B): D.rectangle([*px([(b[0] - b[2] * .42, b[1] - b[3] * .42)])[0], *px([(b[0] + b[2] * .42, b[1] + b[3] * .42)])[0]], fill=k + 1)
    who = np.asarray(M); has = (who > 0) | built; shade = np.roll(np.roll(has, 1, 0), 1, 1) & ~has; tone = np.concatenate([[.95], (1 + .24 * np.sqrt(-2 * np.log(dice(B[:, 0], B[:, 1], 1) * .998 + .001)) * np.cos(2 * np.pi * dice(B[:, 0], B[:, 1], 2))).clip(.4, 1.6)]).astype(np.float32); kind = np.concatenate([[0], dice(B[:, 0], B[:, 1], 3)]).astype(np.float32)
    W = Image.new('L', (NX, NZ)); D = ImageDraw.Draw(W)
    for tg, ps in rings('water'):
        for p in ps:
            if len(p) > 2: D.polygon(px(p), fill=255)
    G, L, W = (np.asarray(v) for v in (G, L, W)); out = np.zeros((NZ // 2, NX // 2, 4), np.float32); q = lambda a: a.reshape(a.shape[0] // 2, 2, NX // 2, 2, -1).mean((1, 3))
    for z in range(0, NZ, 512):                                # in bands, for the sake of memory
        k = slice(z, min(NZ, z + 512)); d = dens[k]; s1 = np.clip(.5 + .5 * n1[k] - d * 1.2, 0, 1)[..., None]; img = soil * (1 - s1) + scrub * s1
        tr = np.clip((n2[k] * .6 + n3[k] * .7 - .25) * 1.6, 0, 1)[..., None] * (.75 - .35 * np.clip(d * 2, 0, 1))[..., None]; img = img * (1 - tr) + tree * tr
        g = G[k].astype(np.float32)[..., None] / 255; gm = (g > 0) * np.float32(.8); img = img * (1 - gm) + (lin('#7b8048') * (1 - g) + lin('#48572f') * g) * gm * np.clip(1 + .16 * n3[k][..., None], .5, 1.5)
        r = L[k].astype(np.float32)[..., None] / 255; img = img * (1 - r) + road * r; o = who[k]; c = kind[o]; T = np.zeros(img.shape, np.float32) + roof; T[c > .93] = lin('#8f5a45'); T[(c > .89) & (c <= .93)] = lin('#6d8296'); T *= tone[o][..., None]
        h = has[k][..., None]; img = np.where(h, T, img); img[shade[k]] *= .55; w = W[k].astype(np.float32)[..., None] / 255; img = img * (1 - w) + np.array([.022, .034, .03]) * w; out[z // 2:(z + len(d)) // 2] = np.dstack([srgb(q(img)), 1 - q(w)[..., 0]])
    print('ring', picture(out, 'ring', 66, 80), round(time.time() - t), 's')
def houses(least=0, grow=0):
    """Every outline the game itself draws, 4 m a pixel. Only those of at least so many metres, and so many metres wider all round."""
    I = Image.new('1', (NX, NZ)); D = ImageDraw.Draw(I)
    for n in AREAS:
        f = table(n, 'buildings/all.json')
        if os.path.exists(f):
            for r in json.loads(unpacked(f)):
                if r['h'] < least: continue
                q = px(r['p']); D.polygon(q, fill=1)
                if grow: D.line([*q, *q[:2]], fill=1, width=round(2 * grow / S))
    return np.asarray(I)
def blocks(least=None):
    """`least`: how much a box must count to be drawn, its size against its distance from the nearest area."""
    B = boxes(); H = tall(); x, z = B[:, 0], B[:, 1]; free = lambda x, z: np.logical_and.reduce([(x < b[0]) | (x > b[2]) | (z < b[1]) | (z > b[3]) for b in AREAS.values()]); far = lambda x, z: np.min([np.hypot(np.maximum(np.maximum(b[0] - x, x - b[2]), 0), np.maximum(np.maximum(b[1] - z, z - b[3]), 0)) for b in AREAS.values()], 0)
    at = lambda R, x, z: R[((z - Z0) / S).astype(int).clip(0, NZ - 1), ((x - X0) / S).astype(int).clip(0, NX - 1)]; seven = ((0, 0), (.25, .25), (-.25, .25), (.25, -.25), (-.25, -.25), (.12, 0), (-.12, 0)); own = houses()
    I = Image.new('1', (NX, NZ)); D = ImageDraw.Draw(I)
    for e in json.load(open(f'{RAW}/ring/osm_roads.json'))['elements']:
        w = WIDE.get(e.get('tags', {}).get('highway'), 0)
        if w > 9 and 'geometry' in e and not e['tags'].get('tunnel'): D.line(px(zip(X([p['lon'] for p in e['geometry']]), Z([p['lat'] for p in e['geometry']]))), fill=1, width=max(1, round(w / S)))
    way = np.asarray(I); over = lambda R, B: np.stack([at(R, B[:, 0] + dx * B[:, 2], B[:, 1] + dz * B[:, 3]) for dx, dz in seven]).mean(0)
    n0 = len(B); B = B[free(x, z) & (x > X0 + 60) & (x < X1 - 60) & (z > Z0 + 60) & (z < Z1 - 60) & (far(x, z) < 6400)]; mine, road = over(own, B) > .2, over(way, B) > .4; print('boxes', n0, 'outside the areas', len(B), '; drawn by an area', int(mine.sum()), '; on main roads', int((road & ~mine).sum())); B = B[~mine & ~road]
    s = np.stack([at(H, B[:, 0] + dx * B[:, 2], B[:, 1] + dz * B[:, 3]) for dx, dz in seven]); h = np.percentile(s, 75, axis=0); fill = (s > 3).mean(0)
    tag = np.maximum(B[:, 4], B[:, 5] * 3.3); h = np.where(tag > 3, tag, h); h = np.where((h < 3) & (fill == 0), 4.5, np.maximum(h, 4.)); w, d = B[:, 2] * (.62 + .3 * fill), B[:, 3] * (.62 + .3 * fill)
    # Towers the maps do not have yet: islands of the height raster over 24 m with no box on them.
    M = Image.new('1', (NX, NZ)); D = ImageDraw.Draw(M)
    for b in B: D.rectangle([(b[0] - b[2] / 2 - X0) / S - 1, (b[1] - b[3] / 2 - Z0) / S - 1, (b[0] + b[2] / 2 - X0) / S + 1, (b[1] + b[3] / 2 - Z0) / S + 1], fill=1)
    # The raster has some towers up to 10 m beside their outline: a piece that hugs one the game draws is that tower, not another.
    L, n = label((H > 24) & ~np.asarray(M) & ~own); add = []
    for k, sl in enumerate(find_objects(L)):
        zz, xx = sl
        if (L[sl] == k + 1).sum() < 14: continue
        for z0 in range(zz.start, zz.stop, 11):                # big islands in pieces of about 40 m, so that a cluster of towers does not become one slab
            for x0 in range(xx.start, xx.stop, 11):
                q = L[z0:min(z0 + 11, zz.stop), x0:min(x0 + 11, xx.stop)] == k + 1
                if q.sum() < 12: continue
                c = np.argwhere(q); lo, hi = c.min(0), c.max(0) + 1; hh = np.percentile(H[z0:min(z0 + 11, zz.stop), x0:min(x0 + 11, xx.stop)][q], 80); add.append((X0 + (x0 + (lo[1] + hi[1]) / 2) * S, Z0 + (z0 + (lo[0] + hi[0]) / 2) * S, (hi[1] - lo[1]) * S * .8, (hi[0] - lo[0]) * S * .8, hh))
    A = np.array(add, np.float32).reshape(-1, 5); A = A[free(A[:, 0], A[:, 1]) & (far(A[:, 0], A[:, 1]) > 20) & (far(A[:, 0], A[:, 1]) < 6400) & (over(own, A) < .2) & (over(houses(60, 16), A) < .6)]; x, z, w, d, h = (np.concatenate([p, q]) for p, q in zip((B[:, 0], B[:, 1], w, d, h), A.T)); h = np.where(h > 30, h * 1.12, h)     # the model flattens tall towers
    dist = far(x, z); score = (h - 2.5) ** 1.35 * np.sqrt(np.minimum(np.maximum(w, d), 90.)) / (dist + 160); o = np.flatnonzero(score > (LEAST if least is None else least))
    y = at_ground(x[o], z[o]); a = np.zeros(len(o), np.dtype([('p', '<i2', 6), ('c', 'u1', 2)])); a['p'] = np.stack([x[o], z[o], (y - 1.5) * 10, (h[o] + 1.5) * 10, w[o].clip(5, 160) * 10, d[o].clip(5, 160) * 10], 1).round().clip(-32768, 32767); a['c'][:, 0] = dice(x[o], z[o], 4) * 255.99; a['c'][:, 1] = (h[o] > 32) * 1 + (w[o] * d[o] > 1800) * 2
    G = 4096; key = ((z[o] - Z0) // G).astype(int) * 64 + ((x[o] - X0) // G).astype(int); s = np.lexsort((x[o], key)); _, many = np.unique(key, return_counts=True); open(f'{OUT}/blocks.bin', 'wb').write(np.array([len(many), *many], '<i4').tobytes() + a[s].tobytes())
    print('blocks', len(o), 'of', len(x), 'in', len(many), 'groups; unmapped towers', len(A), '; over 30 m', int((h[o] > 30).sum()), '; reach', int(dist[o].max()), 'm; size', os.path.getsize(f'{OUT}/blocks.bin') // 1024, 'kB; nearer than 400 m', int((dist[o] < 400).sum()), 'of', int((dist < 400).sum()))
    return x, z, w, d, h, o
LEAST = .1033                                                 # what the 9000th box counted when the map was HITEC City alone: its skyline keeps every box
if __name__ == '__main__':
    for k in sys.argv[1:] or ['over', 'heights', 'ring', 'blocks']: {'over': over, 'heights': heights, 'ring': ring, 'blocks': blocks}[k]()
