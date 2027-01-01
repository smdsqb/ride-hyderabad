"""Heights at the border; called by roads_profile.py. Nothing here was read from the street: the area's ground comes from the raw heights and the
neighbour's grid only."""
from geo import *
from . import seam
import kondapur.level
from kondapur.level import ends, known, pins      # these go by nodes and ways, not by the line; decks() fills the list that they read

BLEND = 52.      # metres over which the ground passes from the neighbour's heights to ours (kondapur/level.py)

def _theirs(s):
    """(rows, columns, their heights) of the part of their grid that lies on ours."""
    x0, z0, h = s.grid(); i0, i1 = max(int((x0 - TX0) / STEP), 0), min(int((x0 - TX0) / STEP) + h.shape[1], NX); j0, j1 = max(int((z0 - TZ0) / STEP), 0), min(int((z0 - TZ0) / STEP) + h.shape[0], NZ)
    a, b = int((TX0 - x0) / STEP) + i0, int((TZ0 - z0) / STEP) + j0
    return slice(j0, j1), slice(i0, i1), h[b:b + j1 - j0, a:a + i1 - i0] / 100.

def hold(E, goal, wr, near):
    for s in seam.sides():
        js, is_, h = _theirs(s); x = (TX0 + np.arange(NX) * STEP)[is_]; d = np.maximum((s.col - x) * s.sign, 0)[None, :]      # metres on our side of their first column
        t = np.clip(1 - d / BLEND, 0, 1); w = 400 * t ** 3 * (near[js, is_] > 5.7); own = d == 0
        g, r = goal[js, is_], wr[js, is_]; m = (w > r) & ~own; g[m], r[m] = h[m], w[m]; own = np.broadcast_to(own, h.shape); g[own], r[own] = h[own], 1e7

def force(h):
    h = h.copy()
    for s in seam.sides():
        js, is_, q = _theirs(s); x = (TX0 + np.arange(NX) * STEP)[is_]; own = np.broadcast_to((((s.col - x) * s.sign) <= 0)[None, :], q.shape); v = h[js, is_]
        n = v.copy(); v[own] = q[own]
        print(f'    heights of {s.area} kept; largest change of its columns undone {np.abs(n - v).max():.2f} m')
    return h

def decks(E): kondapur.level._D['d'] = seam.decks(E); return list(kondapur.level._D['d'])
def survey(): return []
def below(under, g): pass      # no railway here
