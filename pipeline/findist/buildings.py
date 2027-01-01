"""Buildings of the Financial District, west of HITEC City: outlines from OpenStreetMap and Overture, heights from the open height map of mid 2023 and NASA's laser.

    HYD_AREA=findist python pipeline/findist/buildings.py      -> public/world/areas/findist/buildings/all.json and towers.json

Most of the code is Kondapur's (`import kondapur.buildings as near`). Financial District's own are the box, the neighbour (HITEC City alone), the two
road files, the centre rule, the grounds left out, the offices, and the kerb the mapped road leaves. Nothing was read from the street: use, style and
wall colour are a guess, a seeded draw of the palettes of `src/build/styles.json`, `guess:` in the count of sources."""
import json
import os
import sys
from collections import Counter
from pathlib import Path

os.environ['HYD_AREA'] = 'findist'
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import geo
import kondapur.buildings as near
import buildings_lib as lib
import shapely
from shapely import LineString, Polygon, box

WORLD = Path(geo.ROOT)/'public/world'
near.BOX = box(*next(a['box'] for a in geo.AREAS['areas'] if a['id'] == 'findist'))
NEAR = near.BOX.buffer(80)                      # what the neighbour's outlines and the roads reach
near.SEEN = {}
# A building whose final outline has its centre in another area's box is not ours to build.
OTHER = [box(*a['box']) for a in geo.AREAS['areas'] if a['id'] != 'findist']
# A centre at most near.BEYOND (40 m) past a free edge still stands, as in Kondapur.
MINE = near.BOX.buffer(near.BEYOND + 1, join_style='mitre')
# One outline of a company or a tech park: the tags, or a name of one of these.
OFFICE = ('tech', 'technolog', 'park', 'tower', 'campus', 'microsoft', 'amazon', 'google', 'wipro', 'infosys', 'cognizant', 'franklin', 'icici', 'waverock')


def neighbours():
    """HITEC City was baked first."""
    f = WORLD/'buildings/all.json'
    return [p for b in json.loads(f.read_text()) if (p := Polygon(b['p'])).intersects(NEAR)] if f.exists() else []


def ways():
    """Roads and bridges: Financial District's own and HITEC City's, as Kondapur reads the three areas that touch it."""
    out = []
    for f in (WORLD/'areas/findist/roads.json', WORLD/'roads.json'):
        if f.exists():
            for e in json.loads(f.read_text())['edges']:
                if e['cls'] == 'foot' or len(e['pts']) < 2 or e.get('tunnel'): continue
                L = LineString([(q[0], q[2]) for q in e['pts']])
                if L.intersects(NEAR): out.append(L.buffer(e['w']/2+(.82 if e['cls'] in ('primary', 'trunk') else .43), quad_segs=3))
    for f in (WORLD/'decks.json', WORLD/'areas/findist/decks.json'):
        if f.exists():
            for d in json.loads(f.read_text()):
                L = LineString([(q[0], q[2]) for q in d['pts']])
                if L.intersects(NEAR): out.append(L.buffer(d['w']/2 + 0.5, quad_segs=2))
    return shapely.STRtree(out)


def stand(bs):
    """A centre in another area's box, or beyond near.BEYOND past a free edge, is not ours to build."""
    out, gone = [], []
    for b in bs:
        if any(o.contains(b['poly'].centroid) for o in OTHER) or not MINE.contains(b['poly'].centroid): gone.append(b['id']); continue
        out.append(b)
    near.city.log(len(gone), 'left out: the centre lies in the box of another area or beyond the edge', sorted(gone)[:12])
    return out


def cut(bs):
    """The kerb of ways() reaches every block here. The mapped road itself is taken from each outline; the curve of the kerb is kept at first, and a
    building whose straightened outline would cover over half a square metre of the road goes back to the finer tolerance."""
    out, n, R = [], 0, ways()
    for b in bs:
        p = b['poly']
        if len(ix := R.query(p, predicate='intersects')):
            roads = shapely.union_all([R.geometries[i] for i in ix]); p = p.difference(roads); n += 1
            q = lib.tidy(p, .18)
            # A curve cut away is straightened by tidy; when the straightened wall comes back over the road, the finer tolerance keeps the curve.
            if roads is not None and q is not None and q.intersection(roads).area > .5: q = lib.tidy(p, .05)
        else:
            q = lib.tidy(p, .18)
        q = lib.on_grid(q) if q is not None and q.area >= 15 else None
        if q is None or not q.is_valid or q.area < 30 and lib.width(q) < 2.75: continue
        b['poly'] = q; out.append(b)
    near.city.log(n, 'cut by a road;', len(out), 'stand')
    return out


_load, RASTER = near.lib.load, near.lib.Raster()


def load(keep, log):
    """Kondapur's load without the grounds: an outline over 3,000 m2 with under half of the height map above 2 m is a yard, not a building.
    One built after mid 2023, or tagged with storeys or a height, is taken for a building."""
    out = []
    for b in _load(keep, log):
        if b['poly'].area > 3000:
            r, t = RASTER.under(b['poly']), b['tags']
            if r is not None and r[3] < .5 and t.get('building') != 'construction' and not t.get('building:levels') and not t.get('height'):
                near.city.log('yard left out', b['id'], round(b['poly'].area), 'm2,', t.get('name') or t.get('leisure') or t.get('amenity') or 'no tag')
                continue
        out.append(b)
    return out


_kondapur_choose = near.choose


def choose(b, rng, h):
    """guess: a campus or a glass tower, drawn by its own tags and name, not by the front on a main road."""
    t, a = b['tags'], b['poly'].area
    if t.get('building') == 'construction' or t.get('amenity') or a <= 400: return _kondapur_choose(b, rng, h)
    if t.get('building') in ('office', 'commercial') or t.get('office') or any(w in str(t.get('name') or '').lower() for w in OFFICE):
        return 'it', 'it_beige' if h < 22 else 'it_acp_ribbon' if h < 45 else rng.choice(['it_glass_blue', 'it_glass_dark'])
    return _kondapur_choose(b, rng, h)


near.choose, near.neighbours, near.corridors, near.lib.load = choose, neighbours, ways, load


def main():
    """Kondapur's main, but for Financial District: no boards, and no towers of its own."""
    level = geo.load('level') if (Path(geo.BUILD)/'level.pkl').exists() else None
    g = geo.Grid(level['h']/100) if level else None
    roads, where = near.lib.roads()
    near.city.log('roads from', where)
    sizes = near.Heights()
    styles = json.loads((Path(geo.ROOT)/'src/build/styles.json').read_text())
    shares = json.loads((HERE.parent/'miyapur/seen.json').read_text())['colours']     # guess: counted in Miyapur
    bs = [b for b in near.footprints([w['poly'] for w in level['water']] if level else []) if sizes.stands(b)]
    near.city.log(len(bs), 'stand; left out', dict(sizes.out))
    bs = cut(stand(bs))
    tree = shapely.STRtree([b['poly'] for b in bs])
    shops, why = near.city.named_places()
    near.city.fronts(bs, tree, roads)
    near.city.attach(bs, tree, near.city.near_places(shops))
    near.city.attach_names(bs, tree, shops, why)
    near.names.attach(bs, tree, why)
    rows = [near.make(b, styles, sizes, g, shares) for b in bs]
    near.names.write(bs, rows)
    near.city.shops(bs, rows, styles, why)
    out = WORLD/'areas/findist'
    (out/'buildings').mkdir(parents=True, exist_ok=True)
    (out/'buildings/all.json').write_text('['+','.join(map(near.city.fmt, rows))+']')
    (out/'towers.json').write_text(json.dumps(dict(v=1, towers=[]), ensure_ascii=False, separators=(',', ':')))
    near.city.log(len(rows), 'buildings', dict(Counter(r['src'] for r in rows)), '0 towers')
    near.city.log('names left out', dict(Counter(why.values()).most_common(8)))
    near.city.log('styles', dict(Counter(r['style'] for r in rows)))


if __name__ == '__main__': main()