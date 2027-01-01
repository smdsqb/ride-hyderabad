"""Street furniture and plants of Shaikpet. HYD_AREA=shaikpet data/.venv/bin/python pipeline/shaikpet/streets.py

guess: the whole street dressing of this area.
guess: place, number and kind of the ~120 trees among the tombs."""
import os
import sys
os.environ['HYD_AREA'] = 'shaikpet'; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shapely import Polygon, Point
from geo import load_osm, way_xz
from town import Town
from shaikpet import maps


def main():
    t = Town(330020)
    # Shaikpet Flyover's pillars are drawn by the game; clear the whole strip under the bridges.
    t.clear.append(t.decks)

    # Keep the grounds of schools, temples, hospitals, cemeteries and historic places as mapped.
    clear_tags = {'amenity': ('school', 'college', 'university', 'place_of_worship', 'hospital', 'grave_yard'), 'landuse': ('cemetery', 'cementry', 'religious')}
    for name in ('land', 'lines'):
        for w in load_osm(name):
            tags = w.get('tags', {})
            if any(tags.get(k) in vs for k, vs in clear_tags.items()) or tags.get('historic'):
                p = Polygon(way_xz(w)).buffer(0)
                if not p.is_empty: t.clear.append(p)

    t.transit(); t.streets(lambda e, x, z: t.board(maps.STREETS[e['name']], e['name']) if e['name'] in maps.STREETS else None); t.write_props(); t.curbs(); t.shores()

    # The tombs (way 253509394, Qutub Shahi Tombs, landuse=cementry) get about 120 trees by hand, placed at least 9 m from each other and 6 m from any historic=tomb building.
    tombs = [e for e in load_osm('land') if e.get('tags', {}).get('name') == 'Qutub Shahi Tombs']
    if tombs:
        poly = Polygon(way_xz(tombs[0]))
        historic = [e for e in load_osm('buildings') if e.get('tags', {}).get('historic') == 'tomb']
        hpoly = [Polygon(way_xz(e)) for e in historic if e.get('geometry')]
        placed = []
        attempts = 0
        refused = 0
        xmin, zmin, xmax, zmax = poly.bounds
        while len(placed) < 120 and attempts < 6000:
            attempts += 1
            x = t.rng.uniform(xmin, xmax)
            z = t.rng.uniform(zmin, zmax)
            if not poly.contains(Point(x, z)): continue
            if any((x - px)**2 + (z - pz)**2 < 81 for px, pz in placed): continue
            if any(h.distance(Point(x, z)) < 6 for h in hpoly): continue
            kind = t.rng.choice(['neem', 'peepal', 'banyan'])
            if t.plant(kind, x, z, 1., hand=True):
                placed.append((x, z))
            else:
                refused += 1
        print(f'placed {len(placed)} trees among the tombs in {attempts} attempts, refused {refused}')

    t.wild(20261213); t.write_plants()


if __name__ == '__main__': main()