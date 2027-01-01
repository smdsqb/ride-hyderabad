"""How far the country round the areas reaches, for ring_fetch.py and far_bake.py. The same rule stands in src/ground/far/frame.ts: the areas come from src/core/areas.json, so a new area moves the frame by itself."""
import json, math, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
with open(f'{ROOT}/src/core/areas.json') as f: W_ = json.load(f)
LAT0, LON0, MX, MZ, Y0, TILE = W_['lat'], W_['lon'], 106212.0, 110668.0, 560.0, 256
AREAS = {a['id']: a['box'] for a in W_['areas']}
PLANNED = {a['id'] for a in W_['areas'] if a.get('planned')}
REACH = 5960                                                  # metres of country past every border: the camera sees 7000 m, and the haze has nearly all of the last kilometre
lo, hi = lambda v: math.floor(v / TILE) * TILE, lambda v: math.ceil(v / TILE) * TILE
X0, Z0 = (lo(min(b[k] for b in AREAS.values()) - REACH) for k in (0, 1)); X1, Z1 = (hi(max(b[k] for b in AREAS.values()) + REACH) for k in (2, 3))
def tiles():
    """Every 256 m tile that holds map, with the area whose picture shows it: the first in the list that touches it. As in src/core/geo.ts, a tile only counts if some ground of it lies inside the box."""
    t = {}
    for n, b in AREAS.items():
        for i in range(math.floor(b[0] / TILE), math.ceil(b[2] / TILE)):
            for j in range(math.floor(b[1] / TILE), math.ceil(b[3] / TILE)): t.setdefault((i, j), n)
    return t
TI = tiles(); I0, I1, J0, J1 = min(i for i, _ in TI), max(i for i, _ in TI) + 1, min(j for _, j in TI), max(j for _, j in TI) + 1      # the rectangle of tiles round all areas
