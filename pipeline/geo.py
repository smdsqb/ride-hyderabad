"""Shared constants, projection, caching and small geometry helpers for the ground pipeline. Same numbers as src/core/geo.ts."""
import os, json, math, hashlib, pickle, time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# One map, made of areas (src/core/areas.json). Every area is baked by itself, but in the same metres from the same zero point and on the same
# 256 m tiles, so nothing is moved when they are put together. HYD_AREA picks the one to bake; without it, HITEC City. See docs/AREAS.md.
MX, MZ, Y0_ASL = 106212.0, 110668.0, 560.0
with open(f'{ROOT}/src/core/areas.json') as f: AREAS = json.load(f)
LAT0, LON0, AREA = AREAS['lat'], AREAS['lon'], os.environ.get('HYD_AREA', 'hitec')
_area = next(a for a in AREAS['areas'] if a['id'] == AREA)
def area_raw(i): return f'{ROOT}/data/raw' if i == 'hitec' else f'{ROOT}/data/raw/{i}'
def area_build(i): return f'{ROOT}/data/build' if i == 'hitec' else f'{ROOT}/data/build/{i}'
RAW, BUILD = area_raw(AREA), os.path.join(ROOT, os.environ['HYD_BUILD']) if 'HYD_BUILD' in os.environ else area_build(AREA)
TILES = os.path.join(ROOT, os.environ.get('HYD_WORLD', 'public/world'))      # ground/, paint/ and surf/ of every area. HYD_BUILD=data/build/next HYD_WORLD=data/build/world bakes next to the published world
WORLD = TILES if AREA == 'hitec' else f'{TILES}/areas/{AREA}'                 # the tables of this area
if AREA == 'hitec': PLAY = tuple(_area['fetch'])                              # s, w, n, e
else: PLAY = (LAT0 - _area['box'][3] / MZ, LON0 + _area['box'][0] / MX, LAT0 - _area['box'][1] / MZ, LON0 + _area['box'][2] / MX)
PX0, PX1 = (PLAY[1] - LON0) * MX, (PLAY[3] - LON0) * MX     # play area in metres
PZ0, PZ1 = -(PLAY[2] - LAT0) * MZ, -(PLAY[0] - LAT0) * MZ
HITEC = AREA == 'hitec'       # steps with coordinates and lists of HITEC City run only there
if AREA == 'kondapur': PZ1 = -(AREAS['areas'][0]['fetch'][2] - LAT0) * MZ      # the line where HITEC City's roads really end: -2434.696, in the table of areas rounded to -2435
if AREA == 'jubilee': PX0 = (AREAS['areas'][0]['fetch'][3] - LON0) * MX      # likewise in the east: 2230.452, in the table 2230
if AREA == 'shaikpet': PZ0 = -(AREAS['areas'][0]['fetch'][0] - LAT0) * MZ      # likewise in the south: 2434.696, in the table 2435
def own(part):
    """The module pipeline/<area>/<part>.py with what only this area needs, or None."""
    import importlib, importlib.util
    try: found = importlib.util.find_spec(f'{AREA}.{part}')
    except ModuleNotFoundError: found = None
    return importlib.import_module(f'{AREA}.{part}') if found else None
TILE = 256.0
TI0, TI1 = math.floor(PX0 / TILE), math.floor(PX1 / TILE)   # inclusive tile range
TJ0, TJ1 = math.floor(PZ0 / TILE), math.floor(PZ1 / TILE)
TX0, TX1, TZ0, TZ1 = TI0 * TILE, (TI1 + 1) * TILE, TJ0 * TILE, (TJ1 + 1) * TILE
STEP = 4.0
NX, NZ = int((TX1 - TX0) / STEP) + 1, int((TZ1 - TZ0) / STEP) + 1

def ll2xz(lat, lon): return (np.asarray(lon) - LON0) * MX, -(np.asarray(lat) - LAT0) * MZ
def xz2ll(x, z): return LAT0 - np.asarray(z) / MZ, LON0 + np.asarray(x) / MX
def tiles(): return [(i, j) for j in range(TJ0, TJ1 + 1) for i in range(TI0, TI1 + 1)]
def heading(dx, dz): return math.degrees(math.atan2(dx, -dz)) % 360

def load_osm(name):
    with open(f'{RAW}/osm_{name}.json') as f: return json.load(f)['elements']

def way_xz(e): return np.array([((p['lon'] - LON0) * MX, -(p['lat'] - LAT0) * MZ) for p in e['geometry']])

class Grid:
    """Regular height grid, z outer, sampled bilinearly exactly as the game does."""
    def __init__(s, h, x0=TX0, z0=TZ0, step=STEP): s.h, s.x0, s.z0, s.step = np.asarray(h, np.float64), x0, z0, step
    def at(s, x, z):
        nz, nx = s.h.shape
        u = np.clip((np.asarray(x, float) - s.x0) / s.step, 0, nx - 1 - 1e-9); v = np.clip((np.asarray(z, float) - s.z0) / s.step, 0, nz - 1 - 1e-9)
        i, j = u.astype(int), v.astype(int); fu, fv = u - i, v - j; h = s.h
        return (h[j, i] * (1 - fu) + h[j, i + 1] * fu) * (1 - fv) + (h[j + 1, i] * (1 - fu) + h[j + 1, i + 1] * fu) * fv

def cum(p): return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))])

def resample(p, step, keep_ends=True):
    """Points about `step` apart along a polyline (ends kept)."""
    s = cum(p); n = max(1, int(round(s[-1] / step))); t = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)

def normals(p):
    """Unit left-hand normals (left of travel seen from above: x east, z south) at each vertex of a polyline."""
    d = np.gradient(p[:, :2], axis=0) if len(p) > 2 else np.repeat(np.diff(p[:, :2], axis=0), 2, 0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    return np.stack([d[:, 1], -d[:, 0]], 1)

def save(name, obj):
    os.makedirs(BUILD, exist_ok=True); tmp = f'{BUILD}/{name}.pkl.{os.getpid()}'
    with open(tmp, 'wb') as f: pickle.dump(obj, f, 5)
    os.replace(tmp, f'{BUILD}/{name}.pkl')

def load(name):
    with open(f'{BUILD}/{name}.pkl', 'rb') as f: return pickle.load(f)

def stale(out, *deps):
    """True when BUILD/out.pkl is missing or older than any dependency (paths, or names of other stages)."""
    o = f'{BUILD}/{out}.pkl'
    if not os.path.exists(o): return True
    t = os.path.getmtime(o)
    for d in deps:
        d = d if os.path.sep in d else f'{BUILD}/{d}.pkl'
        if os.path.exists(d) and os.path.getmtime(d) > t: return True
    return False

class Clock:
    def __init__(s): s.t = time.time()
    def __call__(s, *a): n = time.time(); print(f'  [{n - s.t:6.1f}s]', *a, flush=True); s.t = n

def surfaces():
    """The table in src/core/surfaces.ts: {key: (id, raise)}."""
    import re
    out = {}
    for l in open(f'{ROOT}/src/core/surfaces.ts'):
        m = re.search(r"id: (\d+), key: '(\w+)', raise: ([\d.]+)", l)
        if m: out[m[2]] = (int(m[1]), float(m[3]))
    return out
