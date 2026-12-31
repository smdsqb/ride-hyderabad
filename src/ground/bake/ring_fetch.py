"""Fetches what lies round the areas (6 km past their borders, ring_box.py): OSM roads, water, green land; Overture buildings; heights of buildings.
Usage: data/.venv/bin/python src/ground/bake/ring_fetch.py osm|overture|heights      Output: data/raw/ring/. What is there for the present frame is kept; a new area asks for all again."""
import json, os, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ring_box import ROOT, LAT0, LON0, MX, MZ, X0, Z0, X1, Z1
OUT = f'{ROOT}/data/raw/ring'; os.makedirs(OUT, exist_ok=True)
M = 200                                                       # metres more all round
S, W, N, E = LAT0 - (Z1 + M) / MZ, LON0 + (X0 - M) / MX, LAT0 - (Z0 - M) / MZ, LON0 + (X1 + M) / MX
BB = f'{S:.5f},{W:.5f},{N:.5f},{E:.5f}'
def have(name):
    """Is this file there, and was it fetched for this frame?"""
    try: return json.load(open(f'{OUT}/frame.json')).get(name) == BB
    except (OSError, ValueError): return False
def done(name):
    try: d = json.load(open(f'{OUT}/frame.json'))
    except (OSError, ValueError): d = {}
    d[name] = BB; json.dump(d, open(f'{OUT}/frame.json', 'w'))
Q = {
    'roads': f'(way["highway"~"^(motorway|trunk|primary|secondary|tertiary|motorway_link|trunk_link|primary_link|unclassified|residential)$"]({BB});way["railway"~"^(rail|subway|light_rail)$"]({BB}););out tags geom;',
    'water': f'(way["natural"="water"]({BB});relation["natural"="water"]({BB}););out tags geom;',
    'green': f'(way["landuse"~"^(forest|grass|recreation_ground|cemetery|military)$"]({BB});way["leisure"~"^(park|golf_course|pitch|garden)$"]({BB});way["natural"~"^(wood|scrub|bare_rock|grassland)$"]({BB});relation["natural"~"^(wood|scrub|bare_rock)$"]({BB});relation["leisure"~"^(park|golf_course)$"]({BB}););out tags geom;',
}
MIRRORS = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']
def osm():
    for k, q in Q.items():
        f = f'{OUT}/osm_{k}.json'
        if have(k): print(k, 'have'); continue
        for t in range(9):
            u = MIRRORS[t % len(MIRRORS)]; t0 = time.time()
            try:
                r = urllib.request.Request(u, data=('data=' + urllib.parse.quote(f'[out:json][timeout:110];{q}')).encode(), headers={'User-Agent': 'city-ride-build/0.1', 'Content-Type': 'application/x-www-form-urlencoded'})
                s = urllib.request.urlopen(r, timeout=120).read(); n = len(json.loads(s)['elements'])
                if n: open(f, 'wb').write(s); done(k); print(k, n, 'elements', round(len(s) / 1e6, 1), 'MB', round(time.time() - t0), 's', flush=True); break
            except Exception as e: print(k, 'retry', type(e).__name__, u, flush=True); time.sleep(2 * (t + 1))
        else: print(k, 'FAILED'); sys.exit(1)
def overture():
    """Boxes only (position, size, height): enough for blocks seen from kilometres away."""
    import duckdb; t0 = time.time(); c = duckdb.connect()
    c.execute("SET memory_limit='1200MB'; SET threads=4; INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2'")
    c.execute(f"""COPY (SELECT (bbox.xmin+bbox.xmax)/2 AS lon, (bbox.ymin+bbox.ymax)/2 AS lat,
      (bbox.xmax-bbox.xmin)*{MX} AS w, (bbox.ymax-bbox.ymin)*{MZ} AS d, height AS h, num_floors AS f
      FROM read_parquet('s3://overturemaps-us-west-2/release/2026-12-16.0/theme=buildings/type=building/*', hive_partitioning=1)
      WHERE bbox.xmin < {E} AND bbox.xmax > {W} AND bbox.ymin < {N} AND bbox.ymax > {S})
      TO '{OUT}/ov_boxes_0.parquet' (FORMAT PARQUET)""")
    done('overture'); print(c.execute(f"SELECT count(*), count(h), count(f), max(h), max(f), sum((h>=30)::int), sum((f>=9)::int) FROM read_parquet('{OUT}/ov_boxes_0.parquet')").fetchall(), round(time.time() - t0), 's')
def heights():
    """Google Open Buildings 2.5D Temporal (2023, CC BY 4.0): building height above ground, here the 4 m overview, on our metres. Needs the reader of the building pipeline."""
    import struct, zlib, numpy as np; from pyproj import Transformer; from concurrent.futures import ThreadPoolExecutor
    sys.path.insert(0, f'{ROOT}/pipeline'); import buildings_fetch_heights as F
    man = json.load(open(F.OUT + '/manifest_2023.json')); to = Transformer.from_crs(4326, 32644, always_xy=True); t0 = time.time(); STEP = 4
    gx, gz = np.arange(X0 + STEP / 2, X1, STEP), np.arange(Z0 + STEP / 2, Z1, STEP); cx, cz = np.arange(X0, X1 + 1, 256.), np.arange(Z0, Z1 + 1, 256.); X, Z = np.meshgrid(cx, cz); lat, lon = LAT0 - Z / MZ, LON0 + X / MX; ce, cn = to.transform(lon, lat)
    from scipy.ndimage import map_coordinates; out = np.zeros((len(gz), len(gx)), np.float32); size = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 12: 8}
    jrow = (gx - X0) / 256.                                                     # the full 4 m grid would be 155 M cells: work a strip of rows at a time
    strips = 64
    def strip_rows(A):                                                          # lattice-projected UTM, row-interpolated once (like map_coordinates(order=1))
        r = (gz - Z0) / 256.; i0 = np.clip(np.floor(r).astype(int), 0, len(cz) - 2); fr = r - i0
        return A[i0] * (1 - fr)[:, None] + A[i0 + 1] * fr[:, None]              # (len(gz), len(cx))
    rows_e, rows_n = strip_rows(ce), strip_rows(cn)
    def bilinear(rows):                                                         # then across the columns, a strip at a time
        j0 = np.clip(np.floor(jrow).astype(int), 0, len(cx) - 2); fj = jrow - j0
        return rows[:, j0] * (1 - fj) + rows[:, j0 + 1] * fj
    E2min, E2max = ce.min() - 500, ce.max() + 500; N2min, N2max = cn.min() - 500, cn.max() + 500
    for s_ in man['tilesets'][0]['sources']:
        A, W0, H0 = s_['affineTransform'], s_['dimensions']['width'], s_['dimensions']['height']
        if A['translateX'] > E2max or A['translateX'] + W0 * .5 < E2min or A['translateY'] < N2min or A['translateY'] - H0 * .5 > N2max: continue
        url = (man['uriPrefix'] + s_['uris'][0]).replace('gs://', 'https://storage.googleapis.com/'); o = struct.unpack('<I', F.get(url, 4, 8))[0]; tags = None
        while o:
            b = F.get(url, o, o + 8192); n = struct.unpack('<H', b[:2])[0]; t = {}
            for i in range(n): tag, ty, c = struct.unpack('<HHI', b[2 + i * 12:10 + i * 12]); t[tag] = (ty, c, b[10 + i * 12:14 + i * 12])
            o = struct.unpack('<I', b[2 + n * 12:6 + n * 12])[0]; w = struct.unpack('<I' if t[256][0] == 4 else '<HH', t[256][2])[0]
            if 3000 < w < 3300: tags = t; break
        if tags is None: print('no 4 m level in', url); continue
        def val(k):
            ty, c, raw = tags[k]; m = size[ty] * c
            if m > 4: q = struct.unpack('<I', raw)[0]; raw = F.get(url, q, q + m)
            return np.frombuffer(raw[:m], {3: '<u2', 4: '<u4'}[ty])
        W, H, bw, bh, bits, pred = (int(val(k)[0]) for k in (256, 257, 322, 323, 258, 317)); off, cnt = val(324), val(325); across = -(-W // bw); per = across * -(-H // bh); planar = int(val(284)[0]); assert planar == 2
        px = W0 * .5 / W; data, got = {}, 0
        for z0_, z1_ in zip(range(0, len(gz), strips), range(strips, len(gz) + strips, strips)):
            E2 = bilinear(rows_e[z0_:z1_]); N2 = bilinear(rows_n[z0_:z1_])
            col, row = (E2 - A['translateX']) / px, (A['translateY'] - N2) / px; ok = (col >= 0) & (col < W) & (row >= 0) & (row < H); c, r = col[ok].astype(int), row[ok].astype(int); blk = (r // bh) * across + c // bw; need = np.unique(blk)
            miss = [k for k in need if k not in data]
            with ThreadPoolExecutor(10) as ex: data.update(zip(miss, ex.map(lambda k: F.decode(F.get(url, int(off[per + k]), int(off[per + k]) + int(cnt[per + k])), bw, bits, pred) if cnt[per + k] else np.zeros((bh, bw), np.float32), miss)))
            v = np.zeros(c.shape, np.float32)
            for k in need: q = blk == k; v[q] = data[k][r[q] % bh, c[q] % bw]
            out[z0_:z1_][ok] = v; got += len(need); del E2, N2, col, row, ok, c, r, blk, need, v
        print(url.split('/')[-1], W, 'blocks', got, round(time.time() - t0), 's', flush=True)
    out = np.nan_to_num(out, nan=0); out[out < 0] = 0; np.savez_compressed(f'{OUT}/heights_4m.npz', h=out.astype(np.float16), step=STEP, x0=X0, z0=Z0); done('heights'); print('percentiles', np.percentile(out, [50, 90, 99, 99.9, 100]).round(1))
if __name__ == '__main__': {'osm': osm, 'overture': overture, 'heights': heights}[sys.argv[1]]()
