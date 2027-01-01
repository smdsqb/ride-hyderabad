# Jubilee Hills buildings, streets and map

Run `pipeline/jubilee/buildings.py`, then `streets.py` and `maps.py` with
`HYD_AREA=jubilee` and `PYTHONUTF8=1` after the ground, roads, decks and surface
tiles are ready. The recipes use the shared map origin. No street pictures,
Kondapur readings or hand-drawn boards were used.

## Evidence

- © OpenStreetMap contributors, ODbL. The Jubilee extracts in
  `data/raw/jubilee/osm_*.json` supply outlines, names, uses, storeys,
  heights, parks, transit and road geometry. Overture Maps building records
  supplement OSM after duplicate removal. Overture places supply use clues,
  never shop lettering. Existing HITEC City buildings take precedence at the seam.
- The mid-2023 Open Buildings 2.5D Temporal raster supplies roof estimates.
  The city's ICESat-2 calibration is applied to the 90th percentile inside
  the outline. There are no individual Jubilee laser readings in this recipe.
  Explicit OSM storeys and heights take priority. On slopes the game measures
  from the lowest ground around the building.
- The Checkpost junction is the mean of OSM signal nodes 3178328694,
  3146873008, 3167945963 and 3178328693. The metro pin uses station node
  6777782858. [Way 635428043](https://www.openstreetmap.org/way/635428043)
  is elevated above Road No 36. A solid building there would block traffic.
  [Way 250951951](https://www.openstreetmap.org/way/250951951) outlines
  the International Centre grounds including sports courts and a pool.
  Both are excluded from ground-level buildings. No dedicated station or
  tower models are supplied.
- [Peddamma Temple](https://www.openstreetmap.org/node/11278911369)
  falls inside way 692916541. Its name and use go on that building.
  Peddamma Gudi station is node 7052069774. Metro labels add “Metro Station”
  to distinguish them from the junction and temple. The map follows OSM
  subway ways and the road graph supplies the position of Jubilee Hills
  Road No 36, including [way 28655149](https://www.openstreetmap.org/way/28655149).
- Town uses OSM bus stops and road signals. Sentinel-2 red and near-infrared
  bands from 13 December 2026 guide vegetation density.

## Counts

On the baked ground of 30 December 2026, 2,290
OSM and 778 Overture outlines survived. Of 3,068 buildings, 2,910 used
raster estimates, eight used OSM storeys (two also had heights), and 150
used fallback guesses. All 45 retained outlines in the 47-part Checkpost
dossier had at least 90% intersection over union. The shared shop fitter
placed 37 named fronts and 18 board entries. Unnamed spans are discarded.
The metro viaduct crosses four old outlines on the map; its strip is cut out of them.

## Unknowns

- guess: untagged uses, kit selection, colours, materials, windows, roofs,
  floor spacing and unmeasured storeys. A raster estimate does not establish
  an exact height or floor count. The temple uses the generic kit.
- guess: which nearby building and wall a business occupies, sign dimensions,
  entrances and whether an OSM business is still open. Only OSM names are written.
- guess: kerb clearance, furniture, sign and shelter placement, stalls, lamps,
  wires, plant positions, sizes and species. The deck footprint is kept clear
  in lieu of individual pillar coordinates.
- guess: map label radii, area label position and Telugu rendering of Road No 36.
