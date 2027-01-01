"""Jubilee Hills ground-level buildings. Run after the roads and level are baked."""
import json
import os
import random
import sys
import zlib
from collections import Counter
from pathlib import Path

os.environ.setdefault('HYD_AREA', 'jubilee')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import shapely
from shapely import LineString, Polygon, STRtree, box

import bake_buildings as city
import buildings_lib as lib
import geo
from miyapur.heights import Heights as Measured

BOX = box(geo.PX0, geo.PZ0, geo.PX1, geo.PZ1)


class Heights(Measured):
    def __init__(self):
        self.raster = lib.Raster()
        self.laser = {}
        self.fix = city.Survey().fix
        self.out = Counter()


def footprints(roads, water):
    raw = lib.load(set(), city.log)
    # The station spans the road. The club outline includes courts and a pool.
    bs = [b for b in raw if b['id'] not in ('w635428043', 'w250951951')
          and b.get('conf', 1) >= .62 and BOX.contains(b['poly'].centroid)]
    bs.sort(key=lambda b: b['id'])
    bs = lib.merge(bs, set(), city.log)
    old = json.loads(Path(geo.ROOT, 'public/world/buildings/all.json').read_text())
    nearby = BOX.buffer(80)
    previous = STRtree([p for b in old if (p := Polygon(b['p'])).intersects(nearby)])
    lanes = STRtree([line.buffer(hw + .4, quad_segs=4) for line, hw, cls, layer, tunnel, *_ in roads
                     if not tunnel and layer >= 0])
    # OpenStreetMap's metro crosses four old outlines: the viaduct stays, the houses give way.
    above = STRtree([LineString([(x, z) for x, _, z in d['pts']]).buffer(d['w'] / 2 + .5, cap_style='flat')
                     for d in json.loads(Path(geo.WORLD, 'decks.json').read_text())])
    wet = shapely.union_all(water)
    for b in bs:
        p = b['poly']
        if wet.contains(p.representative_point()):
            continue
        for tree in (previous, lanes, above):
            hits = tree.query(p, predicate='intersects')
            if len(hits):
                p = lib.biggest(p.difference(shapely.union_all(tree.geometries[hits])))
                if p is None or p.area < (.85 if tree is previous else .5) * b['poly'].area:
                    break
        else:
            q = lib.tidy(p, .15)
            q = lib.on_grid(q) if q is not None else None
            if q is not None and q.is_valid and q.area >= 15 and BOX.contains(q.centroid):
                yield dict(b, poly=q, dos={})


def choose(b, h):
    """guess: kit and untagged use from nearby places, height and plot."""
    area = b['poly'].area
    use, style = city.of_tags(b['tags'], area)
    if style:
        return use, style
    if use is None:
        kind = b['kind']
        if kind in ('worship:hindu', 'worship:muslim'):
            return 'worship', 'temple' if kind == 'worship:hindu' else 'mosque'
        if kind in ('school', 'hospital', 'hotel'):
            return kind, 'institute' if kind == 'school' else kind
        if b['named'] or b['pl']:
            use = 'shop'
        elif area < 36 and h < 6:
            return 'shed', 'tin_shed'
        else:
            use = 'apartments' if h > 12 else 'house'
    if use == 'shop':
        return use, 'mixed_shop'
    if use == 'office':
        return use, 'office_small' if h < 22 else 'it_beige'
    if use == 'apartments':
        return use, 'apt_tower' if h > 25 else 'apt_balcony'
    return use, 'villa' if area > 180 else 'house'


def make(b, styles, sizes, ground):
    seed = zlib.crc32(b['id'].encode()) & 65535
    rng = random.Random(seed)
    city.base(b, ground)
    lv = city.tag_levels(b['tags'])
    h = lib.num(b['tags'].get('height'))
    if lv or h:
        src = 'tag'
    else:
        h, lv, src = sizes.top(b) or (None, None, 'guess')
    use, style = choose(b, h or 3.1 * (lv or 1) + 1)
    kit = styles[style]
    # guess: floor spacing, unmeasured storeys, facade and palette.
    if h is None:
        lv = lv or city.guess_levels(b, use, rng)
        h = city.height_of(lv, kit)
    h, lv = sizes.snap(h, lv, src, style, kit)
    return city.emit(b, styles, style, use, seed, rng, h, lv, src)


def rows(ground, water):
    roads, source = lib.roads()
    city.log('roads from', source)
    sizes = Heights()
    bs = [b for b in footprints(roads, water) if sizes.stands(b)]
    tree = STRtree([b['poly'] for b in bs])
    temple = next(n for n in geo.load_osm('nodes') if n['id'] == 11278911369)
    point = shapely.Point(*geo.ll2xz(temple['lat'], temple['lon']))
    for i in tree.query(point, predicate='within'):
        bs[i]['tags'] = {**bs[i]['tags'], **temple['tags']}
    names, why = city.named_places()
    city.fronts(bs, tree, roads)
    city.attach(bs, tree, city.near_places(names))
    city.attach_names(bs, tree, names, why)
    styles = json.loads(Path(geo.ROOT, 'src/build/styles.json').read_text())
    result = [make(b, styles, sizes, ground) for b in bs]
    city.shops(bs, result, styles, why)
    for row in result:
        named = [s for s in row.pop('shop', []) if s.get('name')]
        if named:
            row['shop'] = named
    city.log(len(result), 'buildings', dict(Counter(o['src'] for o in result)))
    return result


def main():
    level = geo.load('level')
    out = Path(geo.WORLD)
    result = rows(geo.Grid(level['h'] / 100), [w['poly'] for w in level['water']])
    (out / 'buildings').mkdir(parents=True, exist_ok=True)
    (out / 'buildings/all.json').write_text('[' + ','.join(map(city.fmt, result)) + ']')
    (out / 'towers.json').write_text(json.dumps(dict(v=1, towers=[])))


if __name__ == '__main__':
    main()
