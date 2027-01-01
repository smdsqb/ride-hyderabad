# Financial District: buildings

1,987 buildings in `public/world/areas/findist/buildings/all.json`, made by `pipeline/findist/buildings.py`. Outlines come from OpenStreetMap (ODbL) and Overture Maps; heights come from the open height map of mid 2023 corrected on NASA ICESat-2 laser roofs.

## Heights
| Source | Buildings | Share |
|---|---|---|
| Open height map of mid 2023, corrected with NASA's laser | 1,817 | 91.4 % |
| Height or storeys written on OpenStreetMap | 28 | 1.4 % |
| **Guess** from plot and use: newer than the height map or not on it | 142 | 7.1 % |

## Outlines from OpenStreetMap
993 of 1,017 OpenStreetMap outlines stand in the result. Gulzar Girls Hostel (way 736413329, 4,123 m2) is missing: it is in both HITEC City and Financial District raw OSM data, was baked in HITEC City first (16.1 m, tagged height), and the Financial District neighbour rule drops buildings that overlap HITEC City by more than 15 %. Gulzar overlaps HITEC City buildings by 99.9 %, so it is filtered out. The height map has 11.5 m under Gulzar, so the height map is not the reason; the mapping date is not in the data.

## What is a guess
No building of this area is a model of its own; all are drawn by the building kit. Away from HITEC City's border nothing was read from the street: use, style and wall colour follow rules or a seeded draw of the palettes of `src/build/styles.json`, guess: in the count of sources. The shares counted in Miyapur are reused for the wall colours here.