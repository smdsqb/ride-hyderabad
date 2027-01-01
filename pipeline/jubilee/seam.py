"""Where Jubilee Hills touches HITEC City: the line x 2230.452, HITEC City to the west.

HITEC City stays as it is. West of the line everything is its own: road edges with their heights, decks, the height grid, the ground's polygons and the paint,
taken from the results of its bake (data/build). Without them this area cannot be baked."""
from geo import *
import shapely
from shapely import LineString

QU = 1 / 256
class Side:
    area = 'hitec'
    def __init__(s):
        s.x, s.cut, s.col, s._ = PX0, round(PX0 / QU) * QU, math.ceil(PX0 / STEP) * STEP, {}
    def __call__(s, name):
        if name not in s._:
            f = f'{area_build(s.area)}/{name}.pkl'
            if not os.path.exists(f): raise SystemExit(f'{f} is missing: bake the ground of HITEC City first')
            with open(f, 'rb') as h: s._[name] = pickle.load(h)
        return s._[name]
    def beyond(s, x): return np.asarray(x) < s.x
    def grid(s):
        """Origin and values of its height grid."""
        w, sth, e, n = (AREAS['areas'][0]['fetch'][k] for k in (1, 0, 3, 2)); x0, x1 = (math.floor((v - LON0) * MX / TILE) for v in (w, e)); z0, z1 = (math.floor(-(v - LAT0) * MZ / TILE) for v in (n, sth)); h = s('level')['h']
        assert h.shape == (int((z1 - z0 + 1) * TILE / STEP) + 1, int((x1 - x0 + 1) * TILE / STEP) + 1), h.shape
        return x0 * TILE, z0 * TILE, h
    def region(s):
        """Its part of our tiles."""
        x0, z0, h = s.grid(); return shapely.box(max(TX0, x0), max(TZ0, z0), s.cut, min(TZ1, z0 + (h.shape[0] - 1) * STEP))

_S = []
def side():
    if not _S: _S.append(Side())
    return _S[0]

def edges(s):
    """Its road edges on our tiles and up to 60 m beyond, as edges of our graph, and those that end on the line. Node names: ('hitec', number)."""
    win = shapely.box(TX0 - 60, TZ0 - 60, TX1 + 60, TZ1 + 60); out = []; near = {}
    for i, e in enumerate(s('level')['edges']):
        p = np.asarray(e['p'], float)
        if not s.beyond(p[:, 0] - .02).all() or not LineString(p).intersects(win): continue
        q = {'hw': e['cls'], 'width': None, 'passage': False, 'w0': e['w'], 'layer': 0, 'emb': False, 'steps': False, 'rab': False, **e}
        q.update(a=(s.area, e['a']), b=(s.area, e['b']), p=p.copy(), y0=np.asarray(e['y'], float).copy(), out=True, given=(s.area, i), fix=True)
        for k in ('y', 's0', 'dash'): q.pop(k, None)
        out.append(q)
        for k, n in (('a', 0), ('b', -1)):
            if abs(p[n][0] - s.x) < .02: near.setdefault(q[k], []).append((q, n))
    return out, near

def metro(): return next(d for d in side()('level')['decks'] if d['kind'] == 'metro')

def decks(E):
    """Its decks that reach our tiles, linked to the edges of our graph. The metro runs on past the line to x 2333."""
    s = side(); win = shapely.box(TX0 - 30, TZ0 - 30, TX1 + 30, TZ1 + 30); by = {e['given']: e for e in E if e.get('given')}; out = []
    for d in s('level')['decks']:
        p = np.asarray(d['p'], float)
        if d['kind'] != 'metro' and not s.beyond(p[:, 0] - .02).all() or not LineString(p).intersects(win): continue
        q = {**d, 'p': p.copy(), 'y': np.asarray(d['y'], float).copy(), 'e': by.get((s.area, d.get('i'))), 'i': -1, 'given': s.area, 'cover': d.get('cover') or [], 'draw': d.get('draw', True), 'lift': d.get('lift', False)}
        if 'gy' not in q: x0, z0, h = s.grid(); q['gy'] = Grid(h / 100., x0, z0).at(p[:, 0], p[:, 1])
        out.append(q)
    return out
