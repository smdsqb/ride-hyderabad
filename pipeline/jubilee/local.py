"""HITEC City's part of the tiles that both areas touch; called by ground_polys.py, ground_paint.py, ground_kerbs.py."""
from geo import *
import shapely
from shapely import Point, STRtree
from . import seam

def kerb_zones(): return {}
def surfaces(E, ln, R): return [], []
def footpaths(): return []

def theirs():
    """Polygons of the neighbour beyond the border line, and the area they fill."""
    s = seam.side(); box = s.region(); Q = s('polys')['polys']; g = np.array([p for _, p in Q], object)
    return [(Q[i][0], q) for i in sorted(STRtree(g).query(box, predicate='intersects')) for q in shapely.get_parts(g[i] if shapely.contains(box, g[i]) else shapely.clip_by_rect(g[i], *box.bounds)) if q.geom_type == 'Polygon' and q.area > 1e-6], box

def paint(out, E, lines, hole, c):
    """Strokes and speed breakers beyond the border are the neighbour's; ours end at the line."""
    s = seam.side(); box = s.region(); keys = ('org', 'dir', 'col', 'wear'); q = s('paint'); mine = shapely.difference(out['geom'], box); keep = shapely.area(mine) > .002
    i = np.sort(q['tree'].query(box, predicate='intersects')); g = shapely.intersection(q['geom'][i], box); ok = shapely.area(g) > .0005; r = {k: np.concatenate([out[k][keep], q[k][i][ok]]) for k in keys}
    r['geom'] = np.concatenate([mine[keep], g[ok]]); r['tree'] = STRtree(r['geom']); r['bumps'] = [b for b in out['bumps'] if not box.contains(Point(b[:2]))] + [b for b in q['bumps'] if box.contains(Point(b[:2]))]
    c('paint: strokes of ours', int(keep.sum()), 'of the neighbour', int(ok.sum())); return r
