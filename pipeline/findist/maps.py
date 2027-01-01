"""What the map screen shows of the Financial District.   HYD_AREA=findist data/.venv/bin/python pipeline/findist/maps.py"""
import json, os, sys
os.environ['HYD_AREA'] = 'findist'; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pathlib import Path
import numpy as np
from shapely import LineString, Polygon
import geo, outlines

# id, name, Telugu (ours where OpenStreetMap has none), kind, x, z, radius in metres, where it stands: OpenStreetMap's number
# guess: the Telugu names are our own spelling; nobody who reads Telugu has checked them yet
PLACES = [
    ('boulder-hills', 'Boulder Hills Golf Course', '', 'park', None, None, 70, 'w96358816'),
    ('wipro-lake', 'Wipro Lake', '', 'lake', None, None, 45, 'w117035111'),
    ('khajaguda-lake', 'Khajaguda Lake', '', 'lake', None, None, 70, 'w661188648'),
    ('microsoft', 'Microsoft', '', 'office', None, None, 70, 'w159299918'),
    ('google', 'Google', '', 'office', None, None, 45, 'w1153101608'),
    ('amazon', 'Amazon', '', 'office', None, None, 55, 'w782009439'),
    ('wipro-campus', 'Wipro Campus', '', 'office', None, None, 65, 'w186440854'),
    ('waverock', 'Waverock', '', 'office', None, None, 45, 'w139444440'),
    ('apollo-hospitals', 'Apollo Hospitals', '', 'hospital', None, None, 40, 'w1212211120'),
    ('ranganadhaswamy-temple', 'Ranganadhaswamy Temple', 'రంగనాథస్వామి ఆలయం', 'temple', None, None, 30, 'n2212440901'),
    ('fairfield-marriott', 'Fairfield by Marriott', '', 'hotel', None, None, 35, 'n3372041137'),
]
# OpenStreetMap's own name:te for the Outer Ring Road.
STREETS = {'Outer Ring Road': 'ఔటర్ రింగు రోడ్డు'}
AREAS = [('Financial District', 'ఫైనాన్షియల్ డిస్ట్రిక్ట్')]  # guess: our own spelling


def main():
    level = geo.load('level'); flat = lambda l, d=1: np.round(np.asarray(l.simplify(d).coords), 1).ravel().tolist(); places = []
    raw = {e['type'][0] + str(e['id']): e for l in ('nodes', 'land', 'buildings', 'lines', 'roads') for e in geo.load_osm(l)}
    for id, name, te, kind, x, z, r, src in PLACES:
        if x is None:  # compute x, z from the OpenStreetMap object
            e = raw.get(src)
            if e is None: print('   no such object:', src); continue
            if e['type'] == 'node': x, z = geo.ll2xz(e['lat'], e['lon'])
            else:
                if src in {k for k, v in raw.items() if k[0] == 'r'}:
                    x, z = LineString(geo.way_xz(e)).interpolate(.5, normalized=True).coords[0]
                else:
                    q = Polygon(geo.way_xz(e)).centroid; x, z = q.x, q.y
        if geo.PX0 < x < geo.PX1 and geo.PZ0 < z < geo.PZ1:
            places.append(dict(id=id, name=name, te=te, kind=kind, x=round(x), z=round(z), r=r, src=src))
    inside = lambda p: geo.PX0 < p.centroid.x < geo.PX1 and geo.PZ0 < p.centroid.y < geo.PZ1
    parks = [Polygon(geo.way_xz(e)).buffer(0) for e in geo.load_osm('land') if e['type'] == 'way' and len(e.get('geometry') or []) > 3
             and e.get('tags', {}).get('leisure') in ('park', 'garden', 'golf_course')]
    # The Financial District is centred in the box.
    cx = (geo.PX0 + geo.PX1) / 2; cz = (geo.PZ0 + geo.PZ1) / 2
    data = dict(places=places, areas=[dict(name=n, te=t, x=round(cx), z=round(cz), pull=0) for n, t in AREAS],
                water=[flat(p.exterior) for w in level['water'] for p in getattr(w['poly'], 'geoms', [w['poly']]) if not p.is_empty and inside(p)],
                parks=[flat(p.exterior) for p in parks if p.geom_type == 'Polygon' and inside(p)], metro=[], streets=STREETS)
    Path(geo.WORLD, 'map.json').write_text(json.dumps(data, separators=(',', ':'), ensure_ascii=False))
    print(len(places), 'places,', len(data['parks']), 'parks,', len(data['water']), 'waters,', outlines.write(), 'outlines')


if __name__ == '__main__': main()
