# The Nehru Outer Ring Road · ఔటర్ రింగ్ రోడ్

The plan to ride the whole 158 km ring: ten corridor areas fitted to the ORR alignment, one per junction stretch, following [the one-map-of-areas rules](AREAS.md). The proposal lives in the issue tracker; the corridor definitions are [pipeline/orr/areas.json](../pipeline/orr/areas.json).

## The corridor areas

| # | Area | Centre | Size |
| --- | --- | --- | --- |
| 1 | orr-shamshabad — Shamshabad and the airport | [17.2389, 78.4285](https://www.openstreetmap.org/?mlat=17.2389&mlon=78.4285#map=13/17.2389/78.4285) | 36.5 km² |
| 2 | orr-adibatla — Adibatla, Tukkuguda and NFCL | [17.3005, 78.4330](https://www.openstreetmap.org/?mlat=17.3005&mlon=78.4330#map=13/17.3005/78.4330) | 69.9 km² |
| 3 | orr-amberpet — Pedda Amberpet and the Nagarjuna Sagar road | [17.3560, 78.5245](https://www.openstreetmap.org/?mlat=17.3560&mlon=78.5245#map=13/17.3560/78.5245) | 106.2 km² |
| 4 | orr-chengicherla — Chengicherla and the Ghatkesar stretch | [17.4217, 78.5990](https://www.openstreetmap.org/?mlat=17.4217&mlon=78.5990#map=13/17.4217/78.5990) | 64.2 km² |
| 5 | orr-keesara — Keesara, Pocharam and Kandlakoya | [17.4860, 78.5680](https://www.openstreetmap.org/?mlat=17.4860&mlon=78.5680#map=13/17.4860/78.5680) | 109.2 km² |
| 6 | orr-kandlakoya — Kandlakoya and the Medchal road | [17.5522, 78.4385](https://www.openstreetmap.org/?mlat=17.5522&mlon=78.4385#map=13/17.5522/78.4385) | 85.5 km² |
| 7 | orr-gandimaisamma — Gandimaisamma and Dundigal | [17.5360, 78.3600](https://www.openstreetmap.org/?mlat=17.5360&mlon=78.3600#map=13/17.5360/78.3600) | 45.5 km² |
| 8 | orr-patancheru — Bollaram, Patancheru and the Mumbai road | [17.5272, 78.2725](https://www.openstreetmap.org/?mlat=17.5272&mlon=78.2725#map=13/17.5272/78.2725) | 66.2 km² |
| 9 | orr-narsingi — Narsingi, Kokapet and the Gandipet stretch | [17.4180, 78.3400](https://www.openstreetmap.org/?mlat=17.4180&mlon=78.3400#map=13/17.4180/78.3400) | 120.6 km² |
| 10 | orr-bandlaguda — Bandlaguda and the Aramghar junction | [17.3200, 78.3850](https://www.openstreetmap.org/?mlat=17.3200&mlon=78.3850#map=13/17.3200/78.3850) | 91.3 km² |

The axis-aligned boxes cover the diagonal stretches, so the totals run to 795 km² — more than the carriageway needs. Each area's box is fitted to its stretch from the OpenStreetMap alignment when the fetch runs; the boxes above are where to begin. The chords between the junction centres add to about 106 km; the real carriageway is 158 km with curves and interchange loops.

## The bake, stage by stage

1. **Alignment.** The ORR relations and ways from OpenStreetMap become the corridor spine: the centre line the whole bake follows.
2. **Terrain.** Copernicus GLO-30 covers the ring (tiles `N17_E078`); the bare-earth sheet is solved in bands, as the city's own bake does on a small machine.
3. **Roads.** The ORR itself: eight lanes, a spine divider, service roads each side, the interchange loops at Kandlakoya, Patancheru, Shamshabad and the airport. The OSM classes follow the ring: `trunk`, with `trunk_link` on the ramps.
4. **Areas join.** Each corridor area is fitted to its neighbour: the ring roads begin at exactly the point, height and width where the last area ended. The junctions sit between two areas, and the game joins them by [the usual rules](AREAS.md).

## Baking a corridor

The stages are the map's own, which follow `HYD_AREA`:

```sh
HYD_AREA=orr-shamshabad data/.venv/bin/python pipeline/orr_bake.py fetch level tables mesh pack
```

`pipeline/orr_bake.py` chains the generic stages; the runner's docstring says what the corridor still owes (its own ICESat-2 strips for the hills west of Gandimaisamma, the toll plazas and the interchange loops).

## Ride it end to end

The point of the corridor is one continuous 158 km ride: enter at Shamshabad, leave at Kandlakoya, no cuts. The save, the stamps and the map follow [the usual rules](AREAS.md).
