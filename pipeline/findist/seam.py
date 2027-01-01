"""Where the Financial District touches the area that was there before it: HITEC City in the east, on the line of constant x -2230.452 (`PX1`, geo.py).

The neighbour stays as it is. Beyond the border line everything is theirs: road edges with their heights, decks, the height grid, the ground's polygons and
the paint, taken from the results of its bake (data/build), without which this area cannot be baked. As in kondapur/seam.py, but the line runs north to south."""
from geo import *
import shapely
from shapely import LineString
import kondapur.seam
from kondapur.seam import QU

class Side:
    def __init__(s, area, x, sign):
        s.area, s.x, s.sign = area, x, sign                       # sign +1: the neighbour lies at greater x (east)
        s.dir = area_build(area); s.cut = round(x / QU) * QU      # the line on the plan's own grid of 1/256 m
        s.col = math.floor(x / STEP) * STEP if sign > 0 else math.ceil(x / STEP) * STEP      # first column of the height grid that is theirs: both columns round the line are, so that heights on the line agree
        s._ = {}
    def __call__(s, name):
        if name not in s._:
            with open(f'{s.dir}/{name}.pkl', 'rb') as f: s._[name] = pickle.load(f)
        return s._[name]
    def beyond(s, x): return (np.asarray(x) - s.x) * s.sign > 0
    def grid(s):
        """Their height grid's origin and size, from its tiles."""
        P = AREAS['areas'][[a['id'] for a in AREAS['areas']].index(s.area)]
        if s.area == 'hitec': f = P['fetch']; b = (f[1] - LON0) * MX, -(f[2] - LAT0) * MZ, (f[3] - LON0) * MX, -(f[0] - LAT0) * MZ
        else: b = P['box']
        x0, z0 = math.floor(b[0] / TILE) * TILE, math.floor(b[1] / TILE) * TILE; h = s('level')['h']
        assert h.shape == (int((math.floor(b[3] / TILE) + 1) * TILE - z0) // 4 + 1, int((math.floor(b[2] / TILE) + 1) * TILE - x0) // 4 + 1), (s.area, h.shape)
        return x0, z0, h
    def region(s):
        """Their part of our tiles: their own tiles, beyond the line, over the z that both tile sets share."""
        x0, z0, h = s.grid(); z1 = z0 + (h.shape[0] - 1) * STEP; x1 = x0 + (h.shape[1] - 1) * STEP; Z0, Z1 = max(TZ0, z0), min(TZ1, z1)
        return shapely.box(s.cut, Z0, x1, Z1) if s.sign > 0 else shapely.box(x0, Z0, s.cut, Z1)

_S = [Side('hitec', PX1, 1)]
def sides(): return _S

def edges(s):
    """Their road edges on our tiles and up to 60 m beyond, as edges of our graph. Node names: ('<area>', number)."""
    L = s('level'); win = shapely.box(TX0 - 60, TZ0 - 60, TX1 + 60, TZ1 + 60); out = []; near = {}
    for i, e in enumerate(L['edges']):
        p = np.asarray(e['p'], float)
        if not s.beyond(p[:, 0] + s.sign * .02).all() or not LineString(p).intersects(win): continue
        q = {'hw': e['cls'], 'width': None, 'passage': False, 'fix': True, 'w0': e['w'], 'layer': 0, 'emb': False, 'steps': False, 'rab': False, **e}
        q.update(a=(s.area, e['a']), b=(s.area, e['b']), p=p.copy(), y0=np.asarray(e['y'], float).copy(), out=True, given=(s.area, i), fix=True); q.pop('y', None); q.pop('s0', None); q.pop('dash', None); out.append(q)
        for k, n in (('a', 0), ('b', -1)):
            if abs(p[n][0] - s.x) < .02: near.setdefault(q[k], []).append((q, n))
    return out, near

def decks(E):
    """Their decks that reach our tiles, linked to the edges of our graph."""
    win = shapely.box(TX0 - 30, TZ0 - 30, TX1 + 30, TZ1 + 30); by = {e['given']: e for e in E if e.get('given')}; out = []
    for s in sides():
        for d in s('level')['decks']:
            p = np.asarray(d['p'], float)
            if not s.beyond(p[:, 0] + s.sign * .02).all() or not LineString(p).intersects(win): continue
            q = {**d, 'p': p.copy(), 'y': np.asarray(d['y'], float).copy(), 'e': by.get((s.area, d.get('i'))), 'i': -1, 'given': s.area, 'cover': d.get('cover') or [], 'draw': d.get('draw', True), 'lift': d.get('lift', False)}
            if 'gy' not in q: x0, z0, h = s.grid(); q['gy'] = Grid(h / 100., x0, z0).at(p[:, 0], p[:, 1])
            out.append(q)
    return out

kondapur.seam._S[:] = _S      # kondapur/local.py asks that list for the neighbours and uses region() and the results of each
