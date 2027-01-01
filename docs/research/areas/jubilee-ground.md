# Jubilee Hills: roads and ground

East of HITEC City: x 2230 to 3900, z -300 to 1900 in metres of the one map (`docs/AREAS.md`), from Road No 45 to Jubilee Hills Checkpost.
Sources: OpenStreetMap for every line (ODbL), Copernicus GLO-30 for the bare ground, and HITEC City's own bake along the border. No street pictures were used.
In code (`pipeline/jubilee/`): `facts.py` (names, widths, station), `seam.py` (what is taken over from HITEC City), `roads.py` (plan), `level.py` (heights), `local.py` (ground and paint on shared tiles).

## Bake
Jubilee Hills is not on the map until it is baked: `src/core/areas.json` gets its entry from the first step. With HITEC City's ground baked (`level`, `polys` and `paint` in `data/build`), one command does everything:

    data/.venv/bin/python pipeline/jubilee/bake.py

| Step | What it does |
|---|---|
| `area` | adds Jubilee Hills to `areas.json` |
| `fetch` | downloads the raw data that is missing |
| `ground` | roads, heights, ground, paint |
| `town` | buildings, streets, map screen, crowds, sounds |
| `hitec` | takes HITEC City's two deck ends past the border out of its `decks.json`, and its plants off the new roads |
| `far` | the distant view for the larger map; without it the game draws no ground |
| `manifest`, `test` | the lists of files, and the tests that depend on them |

`bake.py from far` goes on with a step after a repair, `bake.py ground far` does only those.

## Border with HITEC City
The line is x 2230.452, where its roads really end (2230 in `areas.json`). In the test bake of 30 December 2026 all 27 roads joined, moved by up to 0.02 m, without a step in height, and none of HITEC City's heights changed. The ground passes from its heights to ours over 52 m.

## Decks
| What | How known |
|---|---|
| Road No 45 Elevated Corridor, two halves of two lanes, 7 m | lines from OpenStreetMap, which calls it Durgam Cheruvu Bridge; name, width and heights go on from HITEC City's |
| Blue Line, 2.3 km from HITEC City's last metre at x 2333 | lines from OpenStreetMap; the middle between both tracks, smoothed by less than 1.5 m |

## Guesses
- The metro deck lies 15 m above the street, as between HITEC City's stations. With at most 3 % slope it comes out 11 to 26 m above the ground, highest near the eastern edge, where the hill falls away.
- The deck is 9 m wide.
- Widths and lanes that OpenStreetMap does not give follow the rules of `roads_graph.py`.

## Not built
The two metro stations, their stairs and the pillars' true places. `docs/research/landmarks/jubilee-checkpost.md` has what is known of the Checkpost.
