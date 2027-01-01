"""Roads of Jubilee Hills in plan: they begin at exactly the points where HITEC City's end. Called by roads_graph.py."""
from geo import *
from shapely import LineString
from kondapur.roads import after
from . import facts, seam

SIGNALS = []
REACH = 45.      # metres over which a road that was moved at the border comes back to its mapped line

def _ends(E, pos, edge_nodes, s, near, c):
    far, lost, taken = [], [], set()
    for e in E:
        if e['given'] or e['out']: continue
        for key, k in (('a', 0), ('b', -1)):
            q = e['p'][k]
            if e[key] not in edge_nodes or abs(q[0] - s.x) > .02: continue
            C = sorted((np.hypot(*(f['p'][m] - q)), str(n), n, f, m) for n, L in near.items() if n not in taken for f, m in L if set(f['ways']) & set(e['ways']) or f['name'] and f['name'] == e['name'])
            if not C or C[0][0] > 9: lost.append((e['name'] or e['cls'], e['ways'][:3], q.round(1).tolist(), round(C[0][0], 1) if C else None)); continue
            d, _, node, f, m = C[0]; to = f['p'][m]; p = dense(e['p']); sc = cum(p); sc = sc if k == 0 else sc[-1] - sc; t = np.clip(1 - sc / min(REACH, sc.max()), 0, 1); p = p + (t * t * (3 - 2 * t))[:, None] * (to - q)
            u = to - f['p'][1 if m == 0 else -2]; line = to + u / np.hypot(*u) * sc[:, None]; w = np.clip(1 - (sc - 2) / 22, 0, 1) * (np.hypot(*(line - p).T) < 3.5); w = (w * w * (3 - 2 * w))[:, None]
            p = line * w + p * (1 - w); p[k] = to; e['p'], e[key], pos[node] = p, node, to.copy(); edge_nodes.add(node); taken.add(node); far.append(d); e.setdefault('seam', {})[key] = f
    idle = [(L[0][0]['name'] or L[0][0]['cls'], L[0][0]['p'][L[0][1]].round(1).tolist()) for n, L in near.items() if n not in taken and PZ0 < L[0][0]['p'][L[0][1]][1] < PZ1]
    c(f'border to {s.area}: {len(far)} roads joined, moved by up to {max(far, default=0):.2f} m; ours without a partner: {lost}; its without one: {idle}')

def dense(p):
    import shapely
    return shapely.get_coordinates(LineString(p).segmentize(4.))

def fix(E, pos, edge_nodes, c):
    for e in E:
        e['given'] = None; r = next((facts.WAYS[w] for w in e['ways'] if w in facts.WAYS), {}); e.update(r)
        if 'w' in r: e['w0'] = r['w']
    s = seam.side(); G, near = seam.edges(s)
    E[:] = [e for e in E if not (e['out'] and s.beyond(e['p'][:, 0].mean()))]
    _ends(E, pos, edge_nodes, s, near, c)
    for g in G:
        for key, k in (('a', 0), ('b', -1)): pos.setdefault(g[key], g['p'][k].copy())
    E += G; c(s.area, len(G), 'edges taken over'); return E
