"""Roads of the Financial District in plan: the ends at the border, and the widths that pass into the neighbour's. Called by roads_graph.py."""
from geo import *
import shapely
from shapely import LineString
from . import facts, seam
from kondapur.roads import after

SIGNALS = facts.SIGNALS

def _ends(E, pos, edge_nodes, s, near, c):
    """Our roads begin at exactly the points where the neighbour's end: the end is moved there and the shift fades out over 45 m."""
    n = lost = 0; far = []; taken = set()
    for e in E:
        if e.get('given') or e['out']: continue
        for key, k in (('a', 0), ('b', -1)):
            q = e['p'][k]
            if e[key] not in edge_nodes or abs(q[0] - s.x) > .02: continue
            C = sorted((np.hypot(*(f['p'][m] - q)), str(node), node, f, m) for node, L in near.items() for f, m in L if set(f['ways']) & set(e['ways']) or f['name'] and f['name'] == e['name'])
            if not C or C[0][0] > 9: lost += 1; print('    road at the border of', s.area, 'without a partner:', e['name'], e['ways'][:3], q.round(1), 'nearest', round(C[0][0], 1) if C else None); continue
            d, _, node, f, m = C[0]; to = f['p'][m]; p = shapely.get_coordinates(LineString(e['p']).segmentize(4.)); sc = cum(p); sc = sc if k == 0 else sc[-1] - sc; reach = min(45., sc.max()); t = np.clip(1 - sc / reach, 0, 1)
            p = p + (t * t * (3 - 2 * t))[:, None] * (to - q)
            u = f['p'][1 if m == 0 else -2] - to; u = -u / np.hypot(*u)      # straight on from their last piece for a few metres
            line = to + u * sc[:, None]; w = np.clip(1 - (sc - 2) / 22, 0, 1) * (np.hypot(*(line - p).T) < 3.5); w = (w * w * (3 - 2 * w))[:, None]; p = line * w + p * (1 - w); p[k] = to
            e['p'] = p; e[key] = node; pos[node] = to.copy(); edge_nodes.add(node); taken.add(node); n += 1; far.append(d); e.setdefault('seam', {})[key] = f
    c(f'border to {s.area}: {n} roads begin where its roads end, moved by up to {max(far, default=0):.2f} m; without a partner {lost}; ends of its roads that go nowhere: {[ (f["name"] or f["cls"], np.round(f["p"][m], 1).tolist()) for node, L in near.items() if node not in taken for f, m in L[:1] if PZ0 < f["p"][m][1] < PZ1]}')

def fix(E, pos, edge_nodes, c):
    for e in E:
        e['given'] = None; r = next((facts.WAYS[w] for w in e['ways'] if w in facts.WAYS), {}); e.update(r)
        if 'w' in r: e['w0'] = r['w']
    for s in seam.sides():
        G, near = seam.edges(s); box = s.region(); keep = []
        for e in E:                                              # our own stubs beyond the line give way to their roads
            if not e['out'] or not s.beyond(e['p'][:, 0].mean()): keep.append(e); continue
            r = LineString(e['p']).difference(box.buffer(8)); parts = [g for g in getattr(r, 'geoms', [r]) if g.length > 12 and max(q[1] for q in g.coords) > box.bounds[3]]      # south of their tiles nobody else has the ground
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
