"""Shamshabad's own planting, until the area gets its recipe: trees in the
green the map shows, palms along the airport approach, no first-bake content.

Run: HYD_AREA=shamshabad data/.venv/bin/python pipeline/shamshabad/plants.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import json
import math
import os
import random
import re
from pathlib import Path

import numpy as np
import shapely
from shapely import LineString, Point, Polygon, STRtree

import geo
from geo import RAW, TILE, TX0, TX1, TZ0, TZ1, Clock, Grid, heading, load_osm, surfaces, tiles
from scatter_pack import plants

OUT = Path(geo.WORLD) / 'scatter'
KINDS = Path(geo.ROOT, 'src/core/kinds.ts').read_text()
K = {m[2]: (int(m[1]), float(m[3])) for m in re.finditer(r"\{ id: (\d+), key: '(\w+)', h: ([\d.]+)", KINDS)}
GREEN = ('neem', 'raintree', 'copperpod', 'alstonia', 'pongamia', 'fig')
PALMS = ('royalpalm', 'coconut', 'bismarck', 'foxtail', 'datepalm')


class Planter:
    def __init__(self):
        self.rng = random.Random(20260701)
        self.ground = Grid(_h_grid())
        self.rows = []
        self.taken = {}
        self.raised = np.zeros(256)
        self.grid = {}
        for i, j in tiles():
            f = Path(geo.TILES, f'surf/t_{i}_{j}.bin')
            if not f.exists(): continue
            data = f.read_bytes()
            if data[:2] == b'\x1f\x8b': data = gzip_module().decompress(data)
            self.grid[i, j] = np.frombuffer(data, dtype=np.uint8).reshape(1024, 1024)
        self.grass_ids = {sid for name, (sid, _) in surfaces().items() if name in ('grass', 'scrub', 'soil')}

    def surface(self, x, z):
        i, j = int(x // TILE), int(z // TILE)
        a = self.grid.get((i, j))
        return 0 if a is None else int(a[int((z - j * TILE) * 4), int((x - i * TILE) * 4)])

    def height(self, x, z):
        return float(self.ground.at(x, z)) + self.raised[self.surface(x, z)]

    def free(self, x, z, r):
        i, j = int(x // 8), int(z // 8)
        return all((px - x) ** 2 + (pz - z) ** 2 > (r + pr) ** 2
                   for a in range(i - 1, i + 2) for b in range(j - 1, j + 2)
                   for px, pz, pr in self.taken.get((a, b), ()))

    def reserve(self, x, z, r):
        self.taken.setdefault((int(x // 8), int(z // 8)), []).append((x, z, r))

    def plant(self, kind, x, z, scale=1, head=0):
        if self.surface(x, z) in (0, 2, 21): return   # none, hole, or water: a tree there would fall through
        if not self.free(x, z, 1.9): return
        self.reserve(x, z, 1.9)
        self.rows.append((x, z, K[kind][0], head, scale, True))

    def write(self):
        if not self.rows: print('no plants to write'); return
        x, z, k, h, s, free = np.array(self.rows).T
        k = k.astype(int)
        y = self.ground.at(x, z) + self.raised[[self.surface(u, v) for u, v in zip(x, z)]]
        u, v = np.meshgrid(np.arange(int((TX1 - TX0) / 16) + 2) * 16 + TX0, np.arange(int((TZ1 - TZ0) / 16) + 2) * 16 + TZ0)
        ids = np.array([self.surface(qx, qz) for qx, qz in zip(u.ravel()[:200000:613], v.ravel()[:200000:613])])
        green = np.isin(ids, list(self.grass_ids)).astype(np.uint8) * 255
        full = np.zeros(u.size, np.uint8); full[::613][:len(green)] = green; full = full.reshape(u.shape)
        thin = np.random.default_rng(20260701).random(len(k)) < .057
        data = plants(K, [], 0, x, z, y, k, h, s, thin, full, False, free.astype(bool))
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'plants_all.bin').write_bytes(data)
        print(len(k), 'plants,', len(set(k)), 'species,', len(data), 'bytes')


def gzip_module():
    import gzip
    return gzip


def _h_grid():
    hm = json.loads(Path(geo.WORLD, 'height.json').read_text())
    return np.fromfile(Path(geo.TILES if False else geo.WORLD, hm.get('file', 'height.bin')), '<i2').reshape(hm['nz'], hm['nx']) * 0.01


def main():
    p = Planter()
    clk = Clock()
    # trees where the map shows green: parks, gardens and the airport's palm rows
    greens = []
    for e in load_osm('land'):
        t = e.get('tags', {})
        if e['type'] != 'way' or len(e.get('geometry', [])) < 4: continue
        if t.get('leisure') in ('park', 'garden', 'pitch', 'golf_course') or t.get('landuse') in ('grass', 'forest', 'recreation_ground'):
            try:
                poly = Polygon(geo.way_xz(e)).buffer(0)
                if poly.is_valid and poly.area > 200: greens.append(poly)
            except Exception: pass
    for poly in greens:
        x0, z0, x1, z1 = poly.bounds
        n = max(1, int(poly.area / 260))
        got = 0
        for _ in range(n * 10):
            if got >= n: break
            x = p.rng.uniform(x0, x1); z = p.rng.uniform(z0, z1)
            if not poly.contains(Point(x, z)): continue
            kind = p.rng.choices(GREEN + PALMS, [1] * 11)[0]
            p.plant(kind, x, z, p.rng.uniform(.8, 1.25), p.rng.uniform(0, 360))
            got += 1
    clk(f'{len(greens)} green areas planted')
    # the airport approach: royal palms in rows along the terminal road
    for e in load_osm('roads'):
        t = e.get('tags', {})
        if 'airport' not in (t.get('name') or '').lower(): continue
        line = LineString([(q['lon'], q['lat']) for q in e['geometry']])
        for s in np.arange(8, line.length, 14):
            a, b = line.interpolate(max(s - .25, 0)), line.interpolate(min(s + .25, line.length))
            dx, dz = b.x - a.x, b.y - a.y
            r = 4.6 / max(.001, math.hypot(dx, dz))
            x, z = line.interpolate(s).x + dz * r, line.interpolate(s).y - dx * r
            p.plant('royalpalm', x, z, p.rng.uniform(.9, 1.2), 0)
    clk('airport palms')
    p.write()


if __name__ == '__main__':
    main()
