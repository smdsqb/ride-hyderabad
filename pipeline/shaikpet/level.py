"""Heights at the border; called by roads_profile.py. Nearly all of it is Kondapur's; importing seam gives it our neighbour."""
from geo import *
from . import seam
import kondapur.level
from kondapur.level import decks, ends, force, hold, pins      # pins: its part about Hafeezpet goes by way numbers and does not reach us

def known(E):
    """Heights of the neighbour's roads, and its ground where a road of ours runs along the line (Road No. 79): its last row of heights lies 1.3 m on our side and stays as it is,
    so the road has to know it beforehand."""
    s = seam.sides()[0]; x0, z0, h = s.grid(); g = Grid(h / 100., x0, z0); out = kondapur.level.known(E); x1 = x0 + (h.shape[1] - 1) * STEP
    for i, e in enumerate(E):
        if e.get('given') or e['bridge'] or e['tunnel'] or e['emb']: continue
        p = np.asarray(e['p']); k = np.flatnonzero((p[:, 1] <= s.row) & (p[:, 0] < x1))
        if len(k): d = cum(p); out += [(i, float(d[j]), float(g.at(*p[j])), 60.) for j in k]
    return out

def survey(): return []
def below(under, g): pass      # no railway here
