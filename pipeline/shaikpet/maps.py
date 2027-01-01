"""What the map screen shows of Shaikpet.   HYD_AREA=shaikpet data/.venv/bin/python pipeline/shaikpet/maps.py"""
import json, os, sys
os.environ['HYD_AREA'] = 'shaikpet'; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pathlib import Path
import numpy as np
from shapely import LineString, Polygon
import geo, outlines

# id, name, Telugu (ours where OpenStreetMap has none), kind, x, z, radius in metres, where it stands: OpenStreetMap's number
# guess: the Telugu names are our own spelling; nobody who reads Telugu has checked them yet
PLACES = [
    ('galaxy-theatre', 'Galaxy Theatre', '', 'culture', None, None, 40, 'n7243983823'),
    ('qutb-shahi-tombs', 'Qutb Shahi Tombs', 'కుతుబ్ షాహీ సమాధులు', 'culture', None, None, 60, 'w253509394'),
    ('deccan-park', 'Deccan Park', 'డెక్కన్ పార్క్', 'park', None, None, 70, 'w545603455'),
    ('shaikpet-cheruvu', 'Shaikpet Cheruvu', 'షేక్‌పేట్ చెరువు', 'lake', None, None, 50, 'w332097134'),
    ('dargah-hussain-shah-wali', 'Dargah Hussain Shah Wali', 'దర్గా హుస్సేన్ షా వలీ', 'seen', None, None, 45, 'n4472294393'),
    ('gnits', 'GNITS', '', 'school', None, None, 70, 'w875058803'),
    ('jbi-hospital', 'JBI Hospital', 'జేబీఐ ఆసుపత్రి', 'hospital', None, None, 45, 'n6811749093'),
    ('shaikpet-flyover', 'Shaikpet Flyover', 'షేక్‌పేట్ ఫ్లైఓవర్', 'bridge', None, None, 50, 'w1050171867'),
]
STREETS = {'Old Bombay Highway': 'ఓల్డ్ బాంబే హైవే'}  # guess: our Telugu spelling
AREAS = [('Shaikpet', 'షేక్‌పేట్', None, None)]  # guess: our spelling


def main():
    level = geo.load('level'); flat = lambda l, d=1: np.round(np.asarray(l.simplify(d).coords), 1).ravel().tolist(); places = []
    for id, name, te, kind, x, z, r, src in PLACES:
        if x is None:  # compute x, z from the OpenStreetMap object
            e = next(e for l in ('nodes', 'land', 'lines', 'roads') for e in geo.load_osm(l) if e['type'][0] + str(e['id']) == src)
            if e['type'] == 'node': x, z = geo.ll2xz(e['lat'], e['lon'])
            else:
                if src in {e['type'][0] + str(e['id']) for e in geo.load_osm('roads')}:
                    x, z = LineString(geo.way_xz(e)).interpolate(.5, normalized=True).coords[0]
                else:
                    q = Polygon(geo.way_xz(e)).centroid; x, z = q.x, q.y
        if geo.PX0 < x < geo.PX1 and geo.PZ0 < z < geo.PZ1:
            places.append(dict(id=id, name=name, te=te, kind=kind, x=round(x), z=round(z), r=r, src=src))
    inside = lambda p: geo.PX0 < p.centroid.x < geo.PX1 and geo.PZ0 < p.centroid.y < geo.PZ1
    parks = [Polygon(geo.way_xz(e)).buffer(0) for e in geo.load_osm('land') if e['type'] == 'way' and len(e.get('geometry') or []) > 3 and e.get('tags', {}).get('leisure') in ('park', 'garden')]
    # Shaikpet is centred in the box
    cx = (geo.PX0 + geo.PX1) / 2; cz = (geo.PZ0 + geo.PZ1) / 2
    data = dict(places=places, areas=[dict(name=n, te=t, x=round(cx), z=round(cz), pull=0) for n, t, _, _ in AREAS],
                water=[flat(p.exterior) for w in level['water'] for p in getattr(w['poly'], 'geoms', [w['poly']]) if not p.is_empty and inside(p)],
                parks=[flat(p.exterior) for p in parks if p.geom_type == 'Polygon' and inside(p)], metro=[], streets=STREETS)
    Path(geo.WORLD, 'map.json').write_text(json.dumps(data, separators=(',', ':'), ensure_ascii=False))
    print(len(places), 'places,', len(data['parks']), 'parks,', len(data['water']), 'waters,', outlines.write(), 'outlines')


if __name__ == '__main__': main()