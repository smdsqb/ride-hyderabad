"""Jubilee Hills furniture and plants on the baked ground."""
import os
import sys
from pathlib import Path

os.environ.setdefault('HYD_AREA', 'jubilee')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shapely import Polygon

import geo
from jubilee.maps import STREETS
from town import Town


class Plan(Town):
    def ours(self, x, z):
        return geo.PX0 < x < geo.PX1 and geo.PZ0 < z < geo.PZ1 and super().ours(x, z)

    def add(self, kind, *args, **kwargs):
        if kind.startswith('sign_sp'):
            return False
        return super().add(kind, *args, **kwargs)

    def name_of(self, edge, x, z):
        name = edge.get('name')
        if name in STREETS:
            return self.board(STREETS[name], name)

    def clear_yards(self):
        self.clear.append(self.decks)
        for group in ('land', 'lines'):
            for e in geo.load_osm(group):
                tags = e.get('tags', {})
                if e['type'] != 'way' or len(e.get('geometry') or []) < 4:
                    continue
                if tags.get('landuse') == 'religious' or tags.get('amenity') in (
                        'school', 'college', 'place_of_worship', 'hospital', 'grave_yard'):
                    self.clear.append(Polygon(geo.way_xz(e)).buffer(0))

    def run(self):
        self.clear_yards()
        self.transit()
        # guess: street dressing, planting positions, sizes and species follow Town's seeded rules.
        self.streets(self.name_of)
        self.write_props()
        self.curbs()
        self.shores()
        self.wild(20261213)
        self.write_plants()


def main():
    Plan(230036).run()


if __name__ == '__main__':
    main()
