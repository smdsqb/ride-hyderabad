"""Street lamps for the areas after HITEC City: packed like scatter_props.py packs the city,
straight from the roads and the height table (docs/AREAS.md). The city's own script knows every
plot and landmark of HITEC City; these areas have none of that yet, and their streets still want
their lamps. Run: data/.venv/bin/python pipeline/props_area.py   (HYD_AREA picks the area)

Rows and the pack are the same PRP1 the game reads (src/props/pack.ts); props_places keeps its
empty gates and stops until the corridors' traffic comes."""
import gzip, json, math, os
import numpy as np
from geo import WORLD, ROOT

KIND = {'lamp_twin': 101, 'lamp_single': 102}                        # src/core/kinds.ts, PROP0 = 100
MAJOR = ('primary', 'trunk', 'motorway', 'secondary', 'tertiary')

meta = json.load(open(f'{WORLD}/height.json')); H = np.fromfile(f'{WORLD}/height.bin', '<i2').reshape(meta['nz'], meta['nx']).astype(float)
def ground(x, z):
    u = (x - meta['x0']) / meta['step']; v = (z - meta['z0']) / meta['step']
    i, j = int(u), int(v)
    if i < 0 or j < 0 or i + 1 >= meta['nx'] or j + 1 >= meta['nz']: return None
    a, c = u - i, v - j; h = H[j:j + 2, i:i + 2]
    return float((h[0][0] * (1 - a) + h[0][1] * a) * (1 - c) + (h[1][0] * (1 - a) + h[1][1] * a) * c) / 100

R = json.load(open(f'{WORLD}/roads.json')); OUT = {}; rng = np.random.default_rng(7); n = 0
# every road segment in a 32 m grid, so a lamp can be measured against the carriageway it stands beside
SEG = {}
for e in R['edges']:
    p = np.array(e['pts'], float)[:, [0, 2]]
    for k in range(len(p) - 1):
        a, b = p[k], p[k + 1]
        for gx in range(int(min(a[0], b[0]) // 32) - 1, int(max(a[0], b[0]) // 32) + 2):
            for gz in range(int(min(a[1], b[1]) // 32) - 1, int(max(a[1], b[1]) // 32) + 2):
                SEG.setdefault((gx, gz), []).append((a, b, e['w']))
def clear_of_road(x, z):
    # metres between the point and the nearest carriageway edge, or None when no road is near
    best = None
    for gx in range(int(x // 32) - 1, int(x // 32) + 2):
        for gz in range(int(z // 32) - 1, int(z // 32) + 2):
            for a, b, w in SEG.get((gx, gz), ()):
                ex, ez = b[0] - a[0], b[1] - a[1]; L2 = ex * ex + ez * ez or 1e-9
                t = max(0, min(1, ((x - a[0]) * ex + (z - a[1]) * ez) / L2))
                d = math.hypot(x - a[0] - ex * t, z - a[1] - ez * t) - w / 2
                best = d if best is None else min(best, d)
    return best
for e in R['edges']:
    if e['cls'] not in MAJOR or e.get('bridge') or e.get('tunnel') or e.get('layer', 0) != 0: continue
    if e['w'] < 6: continue
    p = np.array(e['pts'], float)[:, [0, 2]]; d = np.diff(p, axis=0); seg = np.hypot(d[:, 0], d[:, 1]); L = float(seg.sum())
    if L < 24: continue
    s = np.concatenate([[0], np.cumsum(seg)]); step = 26.0; t = np.arange(step / 2, L, step)
    q = np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)
    ux, uz = np.interp(t, s, np.concatenate([[d[0][0] / max(seg[0], 1e-9)], d[:, 0] / np.maximum(seg, 1e-9)])), np.interp(t, s, np.concatenate([[d[0][1] / max(seg[0], 1e-9)], d[:, 1] / np.maximum(seg, 1e-9)]))
    hd = np.degrees(np.arctan2(ux, uz)) % 360                        # along the road; the lamp's arms reach across it
    kind = 'lamp_twin' if e['w'] >= 11 else 'lamp_single'
    for m in range(len(t)):
        for side in (1, -1):
            ln = max(math.hypot(ux[m], uz[m]), 1e-9)
            x = float(q[m][0] - uz[m] / ln * side * (e['w'] / 2 + 1.1))
            z = float(q[m][1] + ux[m] / ln * side * (e['w'] / 2 + 1.1))
            y = ground(x, z)
            if y is None or abs(y) > 320: continue
            d = clear_of_road(x, z)
            if d is None or d < 0.55: continue   # a lamp swings onto the carriageway where the road bends: keep only what stands clear
            row = [KIND[kind], round(x, 2), round(y, 2), round(z, 2), round(float(hd[m]) % 360, 3), 1.0, int(rng.integers(0, 1000))]
            OUT.setdefault((int(x // 256), int(z // 256)), []).append([int(v) if isinstance(v, float) and v == int(v) else v for v in row]); n += 1

tiles = [(i, j, rows) for (i, j), rows in sorted(OUT.items()) if rows]
import scatter_pack
raw = scatter_pack.props(tiles)
out = f'{WORLD}/scatter'; os.makedirs(out, exist_ok=True)
open(f'{out}/props.bin.tmp', 'wb').write(gzip.compress(raw, 9, mtime=0)); os.replace(f'{out}/props.bin.tmp', f'{out}/props.bin')
json.dump({'gates': [], 'stops': []}, open(f'{out}/props_places.json', 'w'), separators=(',', ':'))
print(f'lamps {n} in {len(tiles)} tiles, props.bin {os.path.getsize(f"{out}/props.bin") / 1024:.0f} kB gzipped')
