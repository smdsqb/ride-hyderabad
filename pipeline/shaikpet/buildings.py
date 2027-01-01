"""Buildings of Shaikpet: outlines from OpenStreetMap and Overture, heights from the open height map of mid 2023 and NASA's laser.

    HYD_AREA=shaikpet python pipeline/shaikpet/buildings.py      -> public/world/areas/shaikpet/buildings/all.json and towers.json

Most of the code is Kondapur's (`import kondapur.buildings as near`); only the box, the neighbour (HITEC City alone), the two road files, the
tombs and the centre rule are Shaikpet's own. Nothing was read from the street: use, style and wall colour of every building are a seeded draw
of the palettes of `src/build/styles.json`, guess: in the count of sources."""
import json
import os
import sys
from pathlib import Path

os.environ['HYD_AREA'] = 'shaikpet'
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import geo
import kondapur.buildings as near
import shapely
from shapely import LineString, Polygon, box

WORLD = Path(geo.ROOT)/'public/world'
near.BOX = box(*next(a['box'] for a in geo.AREAS['areas'] if a['id'] == 'shaikpet'))
near.SEEN = {}
# A building whose final outline has its centre in another area's box is not ours to build.
OTHER = [box(*a['box']) for a in geo.AREAS['areas'] if a['id'] != 'shaikpet']
# A centre at most near.BEYOND (40 m) past a free edge still stands, as in Kondapur.
MINE = near.BOX.buffer(near.BEYOND + 1, join_style='mitre')


def neighbours():
    """HITEC City was baked first."""
    f = WORLD/'buildings/all.json'
    return [p for b in json.loads(f.read_text()) if (p := Polygon(b['p'])).intersects(near.BOX.buffer(80))] if f.exists() else []


def corridors():
    """Roads and bridges: Shaikpet's own and HITEC City's, as Kondapur reads the three areas that touch it."""
    out = []
    for f in (WORLD/'areas/shaikpet/roads.json', WORLD/'roads.json'):
        if f.exists():
            for e in json.loads(f.read_text())['edges']:
                if e['cls'] == 'foot' or len(e['pts']) < 2 or e.get('tunnel'): continue
                L = LineString([(q[0], q[2]) for q in e['pts']])
                if L.intersects(near.BOX.buffer(80)): out.append(L.buffer(e['w']/2+(.82 if e['cls'] in ('primary', 'trunk') else .43), quad_segs=3))
    for f in (WORLD/'decks.json', WORLD/'areas/shaikpet/decks.json'):
        if f.exists():
            for d in json.loads(f.read_text()):
                L = LineString([(q[0], q[2]) for q in d['pts']])
                if L.intersects(near.BOX.buffer(80)): out.append(L.buffer(d['w']/2 + 0.5, quad_segs=2))
    return shapely.STRtree(out)


def tombs():
    """{id: outline} of the OpenStreetMap tombs whose centre is in this area."""
    out = {}
    for e in geo.load_osm('buildings'):
        if e.get('tags', {}).get('historic') != 'tomb': continue
        p = Polygon(geo.way_xz(e)).buffer(0)
        if not p.is_empty and near.BOX.contains(p.centroid): out[e['type'][0] + str(e['id'])] = p
    return out


TOMB = tombs()


def stand(bs):
    """Tombs own their whole outline: what lies more than half inside one, and what a tomb stands inside, is a platform and goes."""
    n = len(bs)
    if TOMB:
        out = []
        for b in bs:
            if b['id'] in TOMB:
                b['poly'] = Polygon(b['poly'].exterior)
                out.append(b); continue
            p = b['poly']
            if any(p.intersection(q).area > .5*q.area for q in TOMB.values() if q.intersects(p)): continue
            if any(q.area > p.area and q.contains(p) or p.contains(q) or q.within(p) for q in TOMB.values()): continue
            out.append(b)
        bs = out
    # A centre in another area's box, or beyond near.BEYOND past a free edge, is not ours to build.
    out, gone = [], []
    for b in bs:
        if any(o.contains(b['poly'].centroid) for o in OTHER) or not MINE.contains(b['poly'].centroid): gone.append(b['id']); continue
        out.append(b)
    near.city.log(len(gone), 'left out: the centre of the final outline lies in the box of another area or beyond the edge', sorted(gone)[:12])
    near.city.log(len(out), 'buildings stand; left out', n - len(out), 'by the tomb rules and the boxes of the other areas')
    return out


_kondapur_choose = near.choose


def choose(b, rng, h):
    """Tombs first, then Kondapur's rules."""
    if b['id'] in TOMB:
        return 'worship', 'mosque'
    return _kondapur_choose(b, rng, h)


def make(b, styles, sizes, g, shares):
    """Kondapur's make, with a tomb's finished row (h, lv, src) from the height map read on its whole outline."""
    o = near.make(b, styles, sizes, g, shares)
    if b['id'] in TOMB:
        # The raster was read on the outline with the part holes stand() cut out, so read it again on the whole outline.
        r2 = sizes.raster.under(b['poly'])
        if r2 is not None:
            roof = sizes.fix(r2[2]); seen = r2[3] > .5 and r2[1] > 2.2
        else:
            roof, seen = b['roof'], b['seen']
        if seen and roof:
            o['h'] = round(float(roof), 1); o['lv'] = near.city.storeys(o['h'], styles[o['style']]); o['src'] = 'raster'
        elif b['r'] is not None and b['r'][2] >= 3:
            o['h'] = round(float(sizes.fix(b['r'][2])), 1); o['lv'] = near.city.storeys(o['h'], styles[o['style']]); o['src'] = 'raster'
        o['h'] = round(o['h'] + b['mid'], 1)     # emit adds b['mid'] to the height
    return o


near.choose = choose
near.neighbours = neighbours
near.corridors = corridors


def main():
    """Kondapur's main, but for Shaikpet."""
    from collections import Counter
    level = geo.load('level') if (Path(geo.BUILD)/'level.pkl').exists() else None
    g = geo.Grid(level['h']/100) if level else None
    roads, where = near.lib.roads()
    near.city.log('roads from', where)
    sizes = near.Heights()
    styles = json.loads((Path(geo.ROOT)/'src/build/styles.json').read_text())
    shares = json.loads((HERE.parent/'miyapur/seen.json').read_text())['colours']
    bs = [b for b in near.footprints([w['poly'] for w in level['water']] if level else []) if sizes.stands(b)]
    near.city.log(len(bs), 'stand; left out', dict(sizes.out))
    bs = stand(bs)
    tree = shapely.STRtree([b['poly'] for b in bs])
    shops, why = near.city.named_places()
    near.city.fronts(bs, tree, roads)
    near.city.attach(bs, tree, near.city.near_places(shops))
    near.city.attach_names(bs, tree, shops, why)
    near.names.attach(bs, tree, why)
    rows = [make(b, styles, sizes, g, shares) for b in bs]
    near.names.write(bs, rows)
    near.city.shops(bs, rows, styles, why)
    out = WORLD/'areas/shaikpet'
    (out/'buildings').mkdir(parents=True, exist_ok=True)
    (out/'buildings/all.json').write_text('['+','.join(map(near.city.fmt, rows))+']')
    (out/'towers.json').write_text(json.dumps(dict(v=1, towers=[]), ensure_ascii=False, separators=(',', ':')))
    near.city.log(len(rows), 'buildings', dict(Counter(r['src'] for r in rows)), 'towers')
    near.city.log('names left out', dict(Counter(why.values()).most_common(8)))
    near.city.log('styles', dict(Counter(r['style'] for r in rows)))


if __name__ == '__main__': main()