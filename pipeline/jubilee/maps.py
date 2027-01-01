"""Jubilee Hills map labels, metro tracks, parks and water in shared map metres."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault('HYD_AREA', 'jubilee')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from shapely import LineString, Polygon, box

import buildings_lib as lib
import geo
import outlines

BOX = box(geo.PX0, geo.PZ0, geo.PX1, geo.PZ1)
ROAD = 'Road No. 36, Jubilee Hills'
# guess: Telugu rendering of Road No 36 and map label radii.
STREETS = {ROAD: 'జూబ్లీ హిల్స్ రోడ్ నం. 36'}
SIGNALS = (3178328694, 3146873008, 3167945963, 3178328693)


def places():
    nodes = {n['id']: n for n in geo.load_osm('nodes')}
    def position(i):
        n = nodes[i]
        return geo.ll2xz(n['lat'], n['lon'])

    x, z = np.mean([position(i) for i in SIGNALS], axis=0)
    result = [dict(id='jubilee-checkpost', name=nodes[SIGNALS[0]]['tags']['name'],
                   te=nodes[6777782858]['tags']['name:te'], kind='junction',
                   x=round(x), z=round(z), r=40, src=','.join(f'n{i}' for i in SIGNALS))]
    for i, key, kind in [(6777782858, 'jubilee-checkpost-metro', 'metro'),
                         (11278911369, 'peddamma-temple', 'temple'),
                         (7052069774, 'peddamma-gudi-metro', 'metro')]:
        tags = nodes[i]['tags']
        x, z = position(i)
        name = tags['name'] + (' Metro Station' if kind == 'metro' else '')
        result.append(dict(id=key, name=name, te=tags.get('name:te', ''), kind=kind,
                           x=round(x), z=round(z), r=45, src=f'n{i}'))
    return result


def flat(line):
    return np.round(np.asarray(line.simplify(1).coords), 1).ravel().tolist()


def rings(polygons):
    return [flat(p.exterior) for poly in polygons for p in lib.polys(poly.intersection(BOX))]


def map_data(water):
    parks = [Polygon(geo.way_xz(e)).buffer(0) for e in geo.load_osm('land')
             if e['type'] == 'way' and len(e.get('geometry') or []) > 3
             and e.get('tags', {}).get('leisure') in ('park', 'garden', 'nature_reserve')]
    metro = []
    for e in geo.load_osm('roads'):
        if e.get('tags', {}).get('railway') == 'subway' and len(e.get('geometry') or []) >= 2:
            track = LineString(geo.way_xz(e)).intersection(BOX)
            metro.extend(flat(line) for line in getattr(track, 'geoms', [track])
                         if not line.is_empty and line.geom_type == 'LineString')
    # guess: area label at the centre of the playable box.
    area = dict(name='Jubilee Hills', x=BOX.centroid.x, z=BOX.centroid.y, pull=0)
    return dict(places=places(), areas=[area], water=rings(water), parks=rings(parks),
                metro=metro, streets=STREETS)


def main():
    data = map_data([w['poly'] for w in geo.load('level')['water']])
    Path(geo.WORLD, 'map.json').write_text(json.dumps(data, separators=(',', ':'), ensure_ascii=False))
    print(len(data['places']), 'places,', len(data['parks']), 'parks,', len(data['metro']),
          'metro lines,', len(data['water']), 'waters,', outlines.write(), 'outlines')


if __name__ == '__main__':
    main()
