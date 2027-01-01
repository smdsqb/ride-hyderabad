"""Roads of Shaikpet in plan: they begin at exactly the points where HITEC City's end. Called by roads_graph.py."""
from geo import *
import shapely
from shapely import LineString
from . import facts, seam
from kondapur.roads import _ends, after

SIGNALS = facts.SIGNALS

def fix(E, pos, edge_nodes, c):
    for e in E:
        e['given'] = None; r = next((facts.WAYS[w] for w in e['ways'] if w in facts.WAYS), {}); e.update(r)
        if 'w' in r: e['w0'] = r['w']
    for s in seam.sides():
        G, near = seam.edges(s); box = s.region(); keep = []
        for e in E:                                              # our own stubs beyond the line give way to their roads
            if not e['out'] or not s.beyond(e['p'][:, 1].mean()): keep.append(e); continue
            r = LineString(e['p']).difference(box.buffer(8)); parts = [g for g in getattr(r, 'geoms', [r]) if g.length > 12 and max(q[0] for q in g.coords) > box.bounds[2]]      # east of their tiles nobody else has the ground
            for g in parts:
                p = shapely.get_coordinates(g); q = {**e, 'p': p}
                for key, k in (('a', 0), ('b', -1)):
                    if np.hypot(*(p[k] - e['p'][k])) > .02: q[key] = ('cut', len(pos)); pos[q[key]] = p[k]
                keep.append(q)
        E[:] = keep; _ends(E, pos, edge_nodes, s, near, c)
        for g in G:
            for key, k in (('a', 0), ('b', -1)): pos.setdefault(g[key], g['p'][k].copy())
        E += G; c(s.area, len(G), 'edges taken over')
    return E
