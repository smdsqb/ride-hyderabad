"""Street furniture and plants of the Financial District. HYD_AREA=findist data/.venv/bin/python pipeline/findist/streets.py

The Outer Ring Road is an expressway with no crossings, so no stall, board or sign stands there; it gets lamps of its own.
guess: the whole street dressing of this area. guess: place, number and kind of the trees on the golf course."""
import os
import sys
os.environ['HYD_AREA'] = 'findist'; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import shapely
from shapely import Point, Polygon
from geo import load_osm, way_xz
from town import PLANTS, Town, sample
from findist import maps


def main():
    t = Town(330080)

    # Yards of schools, temples, hospitals and cemeteries, and the grounds of the mapped company campuses, stay as they are mapped.
    clear_tags = {'amenity': ('school', 'college', 'university', 'place_of_worship', 'hospital', 'grave_yard'),
                  'landuse': ('cemetery', 'cementry', 'religious')}
    grounds = []
    for name in ('land', 'lines'):
        for w in load_osm(name):
            tags = w.get('tags', {})
            if len(w.get('geometry') or []) < 4: continue      # a line with no ring cannot make a ground
            p = Polygon(way_xz(w)).buffer(0)
            if p.is_empty: continue
            if any(tags.get(k) in vs for k, vs in clear_tags.items()) or tags.get('historic'): t.clear.append(p)
            if tags.get('landuse') == 'commercial' and p.area > 15000: grounds.append(p)
    t.clear += grounds
    t.transit()

    # The Outer Ring Road is `trunk` in the road data though it is an expressway; taking it out keeps stalls, boards and signs off it.
    low = t.low; t.low = [i for i in low if t.edges[i]['name'] != 'Outer Ring Road']
    t.streets(lambda e, x, z: t.board(maps.STREETS[e['name']], e['name']) if e['name'] in maps.STREETS else None)
    t.low = low

    # Guess: the lamps along the expressway, one every 35 m, 0.75 m outside the left edge, as town.py's streets does it.
    for i in low:
        if t.edges[i]['name'] != 'Outer Ring Road': continue
        line = t.lines[i]
        for at in np.arange(9, line.length - 5, 35):
            x, z, h = sample(line, at, t.edges[i]['w'] / 2 + .75); t.add('lamp_single', x, z, h, .38)

    t.write_props(); t.curbs(); t.shores()

    # The company grounds are kept for the street things only; they come off before t.wild so that trees may grow there.
    for p in grounds: t.clear.remove(p)

    # Boulder Hills golf course (way 96358816, 1.8 km2) is kept out of town.py's wild step, which would put a lawn of scrub on a course
    # that is mown open ground.
    golf = [w for w in load_osm('land') if w['type'] == 'way' and w['id'] == 96358816]
    golf_polys = [Polygon(way_xz(w)).buffer(0) for w in golf]
    if golf:
        poly = golf_polys[0]
        xmin, zmin, xmax, zmax = poly.bounds
        cell = 14.; grid = {}       # a grid of cells keeps the 14 m search quick
        placed = refused = attempts = 0
        kinds = ['neem', 'raintree', 'copperpod', 'peepal', 'gulmohar']
        while placed < 1200 and attempts < 40000:
            attempts += 1
            x = t.rng.uniform(xmin, xmax); z = t.rng.uniform(zmin, zmax)
            if not poly.contains(Point(x, z)): continue
            key = (int(x // cell), int(z // cell))
            if any((x - px)**2 + (z - pz)**2 < 196
                   for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                   for px, pz in grid.get((key[0] + dx, key[1] + dy), ())): continue
            kind = t.rng.choice(kinds)
            if t.plant(kind, x, z, float(t.rng.uniform(.7, 1.15)), hand=True):
                placed += 1; grid.setdefault(key, []).append((x, z))
            else:
                refused += 1
        print(f'placed {placed} trees on Boulder Hills in {attempts} attempts, refused {refused}')

    # The parks and the course are mown open ground, not scrub: the wild step is kept off them.
    lawns = [Polygon(way_xz(w)).buffer(0) for w in load_osm('land')
             if w['type'] == 'way' and len(w.get('geometry') or []) > 3 and w.get('tags', {}).get('leisure') in ('park', 'garden', 'golf_course')] + golf_polys
    n = len(t.plants)
    t.wild(20261213)
    t.plants = [q for i, q in enumerate(t.plants) if i < n or not any(shapely.contains_xy(g, q[0], q[1]) for g in lawns)]
    # The course's own ponds carry a shore of scrub, and a thorny plant that stands on the course is taken out.
    scrub = {v[0] for k, v in PLANTS.items() if k in ('prosopis', 'lantana', 'castor')}
    keep_out = shapely.union_all([g for g in golf_polys]) if golf_polys else Polygon()
    t.plants = [q for q in t.plants if int(q[2]) not in scrub or not shapely.contains_xy(keep_out, q[0], q[1])]
    t.write_plants()


if __name__ == '__main__': main()
