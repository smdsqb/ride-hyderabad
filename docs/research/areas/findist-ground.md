# Financial District: roads and ground

West of HITEC City: x -5200 to -2230, z 500 to 3000 in metres of the one map (`docs/AREAS.md`), from the Microsoft and Wipro campuses to Prestige High Fields, with the Outer Ring Road between them and HITEC City.
Sources: OpenStreetMap for every line (ODbL), Copernicus GLO-30 for the bare ground, 29 points of NASA's ICESat-2 laser (`data/survey`), and HITEC City's own bake along the border. No street pictures were used.
In code (`pipeline/findist/`): `facts.py`, `seam.py` (the neighbour, along a line from north to south), `roads.py` (plan), `level.py` (heights), `local.py` (ground and paint on shared tiles). What does not depend on the direction of the line is Kondapur's.

## Bake
HITEC City's ground must be baked first: the seam reads its `level`, `polys` and `paint` from `data/build`. Then `HYD_AREA=findist data/.venv/bin/python pipeline/bake_ground.py`.

## Border with HITEC City
The line is x -2230.452, where its roads really end (-2230 in `areas.json`). In the test bake of 30 December 2026 26 roads joined without being moved, without a step in height or width, and none of HITEC City's heights changed. One service road only grazes the line at z 1162. One road at z 2822 crosses it south of HITEC City's tiles, where nobody has the ground yet: it ends there.

## Outer Ring Road
`motorway` in OpenStreetMap; `roads_graph.py` makes `trunk` of it. OpenStreetMap marks only its bridges as raised. The roads below them near (-2745, 1745) and (-2830, 2095) pass at ground level, so the ring road is taken as a raised bank between and beside these bridges (`facts.py`). guess: how far the banks reach, and their height, which is solved from the 5.5 m of room that the roads below need.

## Roads that seem cut off
The area's own network falls into 23 parts, the largest with 87.5 %. Most of the others are streets and campus roads that hang on HITEC City's side of the line. Counted over the border, 99.7 % of 128 km can be reached from HITEC City; one piece of 340 m cannot.

## Streets, plants, map

The area has 68,519 plants of 38 kinds and 5,620 street things of 39 kinds, plus 168 stalls and 28 signals. No bus stops are mapped in this area. Boulder Hills golf course gets 1,200 trees (neem, raintree, copperpod, peepal, gulmohar), 38 of 2,786 attempts refused. The Outer Ring Road has lamps only. The map screen shows 11 places, 30 parks, 6 water bodies, and the area name "Financial District" / "ఫైనాన్షియల్ డిస్ట్రిక్ట్". One street name is known: Outer Ring Road / ఔటర్ రింగు రోడ్డు (OpenStreetMap's own Telugu name).

Guesses: the entire street dressing placement (lamps, poles, wires, stalls, bins at 9–66 m intervals), the lamps along the ring road at one every 35 m, the place, number and kind of the trees on the golf course, and all Telugu spellings except the Outer Ring Road, which is OpenStreetMap's own.

## Open
- North of the box, at (-2382, 425), Shilpa Layout Flyover and the ring road come out at the same height. It is only a stub beyond the edge, but it can be seen from inside.
- A foot bridge at (-4266, 761) begins with a step of 28 cm.
- The lanes, kerbs, medians, signs and plants of the real streets were not looked at.
