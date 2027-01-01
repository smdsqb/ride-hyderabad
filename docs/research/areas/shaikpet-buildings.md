# Shaikpet: buildings

10,008 buildings in `public/world/areas/shaikpet/buildings/all.json`, made by `pipeline/shaikpet/buildings.py`. Outlines come from OpenStreetMap (ODbL) and, where it has none, from Overture Maps; heights come from the open height map of mid 2023 corrected on NASA ICESat-2 laser roofs.

## Heights
| Source | Buildings | Share |
|---|---|---|
| Open height map of mid 2023, corrected with NASA's laser | 9,775 | 97.7 % |
| Height or storeys written on OpenStreetMap | 31 | 0.3 % |
| **Guess** from plot and use: newer than the height map or not on it | 202 | 2.0 % |

Nothing was read from the street here, so every use, style and wall colour is Kondapur's rule or a seeded draw of the palettes of `src/build/styles.json` — `guess:` in the count above.

About eight towers near x 1480 to 1590, z 3170 to 3270 come out at 115 to 123 m, but the height map ends at 100 m, so their height is a `guess:`.

## Qutb Shahi tombs
17 tombs with `historic=tomb` stand in the OpenStreetMap data. 13 are in the result, all `worship/mosque`, each at the height the map measures on its whole outline (w933350838 28.5 m, w253509403 23.2 m, down to w933350840 3.6 m). 4 small tombs (w357318031, w357318074, w357318175, w357318211) have nothing over 3 m on the height map and are left out. A tomb owns its whole outline: what lies more than half inside one goes, and a platform a tomb stands inside (w253509397 around w933350838, 3,558 m2) goes too.

## What is missing
- No street readings were used; nothing here is a building read from the street.
- Galaxy Theatre (cinema node 7243983823 in Shaikpet at about x 2848, z 3804) is only a point on OpenStreetMap. Which building it is is not known yet, so it has no name and no model.
- The 4 small tombs above have no measurement over 3 m and are not built.