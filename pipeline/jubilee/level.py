"""Heights at the border and of the metro; called by roads_profile.py."""
from geo import *
import shapely
from shapely import LineString, Point
from shapely.ops import linemerge
from . import seam, facts

BLEND = 52.      # metres over which the ground passes from the neighbour's heights to ours

def known(E):
    """Heights of the neighbour's roads, vertex by vertex: they are not solved again."""
    return [(i, float(k), float(y), 60.) for i, e in enumerate(E) if e.get('given') and not (e['bridge'] or e['tunnel'] or e['emb']) for k, y in zip(cum(e['p']), e['y0'])]

def _theirs(s):
    """(rows, columns, heights) of the part of its grid that lies on ours, and how far each column is behind its last one."""
    x0, z0, h = s.grid(); i, j = int((TX0 - x0) / STEP), int((TZ0 - z0) / STEP); assert i >= 0 and j >= 0
    q = h[j:j + NZ, i:i + NX] / 100.; return slice(0, q.shape[0]), slice(0, q.shape[1]), q, np.maximum(TX0 + np.arange(q.shape[1]) * STEP - s.col, 0)[None, :]

def hold(E, goal, wr, near):
    js, is_, h, d = _theirs(seam.side()); w = 400 * np.clip(1 - d / BLEND, 0, 1) ** 3 * (near[js, is_] > 5.7); own = np.broadcast_to(d == 0, h.shape)
    g, r = goal[js, is_], wr[js, is_]; m = (w > r) & ~own; g[m], r[m] = h[m], w[m]; g[own], r[own] = h[own], 1e7

def force(h):
    h = h.copy(); js, is_, q, d = _theirs(seam.side()); own = np.broadcast_to(d == 0, q.shape); v = h[js, is_]; most = np.abs(v[own] - q[own]).max(); v[own] = q[own]
    print(f'    heights of HITEC City kept; largest change undone {most:.2f} m'); return h

def line():
    """The middle between the two metro tracks, from the end of HITEC City's viaduct eastwards."""
    T = [LineString(way_xz(e)) for e in load_osm('roads') if e['tags'].get('railway') == 'subway']; m = linemerge(T); a = max(getattr(m, 'geoms', [m]), key=lambda l: l.length); o = shapely.union_all([t for t in T if not a.buffer(.5).contains(t) and t.length > 100])
    p = shapely.get_coordinates(a.segmentize(5.)); q = shapely.get_coordinates(shapely.shortest_line(shapely.points(p), o))[1::2]; k = np.hypot(*(q - p).T) < 7; p = p[k] + (q[k] - p[k]) / 2
    p = p if p[0, 0] < p[-1, 0] else p[::-1]; end = seam.metro(); e = np.array(end['p'][-1], float); at = LineString(p).project(Point(e)); s = cum(p); p = np.vstack([e, p[s > at + 12]]); p = resample(p[p[:, 0] < TX1 + 30], 5.); raw = p.copy()
    for _ in range(8): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    assert np.hypot(*(p - raw).T).max() < 1.5; return p, end

def metro(c=print):
    import roads_profile as rp
    p, end = line(); u = np.array(end['p'][-1]) - end['p'][-2]; slope = (end['y'][-1] - end['y'][-2]) / np.hypot(*u); g = Grid(load('dem')['bare']); gy = g.at(p[:, 0], p[:, 1]); s = cum(p)
    a, b = (LineString(p).project(Point(q)) for q in facts.STATION); a, b = min(a, b), max(a, b); mid = (s[1:] + s[:-1]) / 2; grade = np.where((mid > a - 6) & (mid < b + 6), .0002, .03)
    st = [dict(p=p, a='j0', b='j1', w=facts.METRO_W, target=gy + facts.METRO_Y, tw=np.full(len(p), 1.), grade=grade, R=2200., lo=[(k, gy[k] + 7.2) for k in range(1, len(p))], hi=[], pins=[(k, 0., float(end['y'][-1] + slope * s[k]), 8000.) for k in (1, 2)])]
    y = rp.lp(st, 'metro', c, 'Hyderabad Metro Blue Line', {'j0': float(end['y'][-1])})[0]
    c(f'    metro: {s[-1]:.0f} m, begins at {y[0]:.2f} (HITEC City ends at {end["y"][-1]:.2f}), station at {np.interp((a + b) / 2, s, y):.2f}, {(y - gy).min():.1f} to {(y - gy).max():.1f} m above the ground')
    return dict(kind='metro', name='Hyderabad Metro Blue Line', e=None, i=-1, p=p, y=y, gy=gy, w=facts.METRO_W, cover=[], level=2)

_D = []
def decks(E):
    if not _D: _D.extend(seam.decks(E) + [metro()])
    return list(_D)

def _joints(e):
    for d in _D:
        f = d['e']
        if d.get('given') and f is not None:
            for n, k, m in ((f['a'], 0, 1), (f['b'], -1, -2)):
                if n in (e['a'], e['b']): yield d, n, k, m

def ends(E, st):
    """Heights where our decks go on from a deck of the neighbour's."""
    return {n: float(d['y'][k]) for s in st for d, n, k, _ in _joints(s)}

def pins(E, e, p):
    """The same slope behind the border as in front of it: the first two samples of ours lie on the tangent of its last ones."""
    out = []; sc = cum(p)
    if e.get('given'): return out
    for d, n, k, m in _joints(e):
        g = (d['y'][k] - d['y'][m]) / np.hypot(*(d['p'][k] - d['p'][m])); q = range(1, min(3, len(p))) if e['a'] == n else range(len(p) - 2, max(len(p) - 4, -1), -1)
        for i in q: a = min(i, len(p) - 2); out.append((a, float(i - a), float(d['y'][k] + g * (sc[i] if e['a'] == n else sc[-1] - sc[i])), 8000.))
    return out

def survey(): return []
def below(under, g): pass
