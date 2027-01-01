# Jubilee Hills Checkpost and Metro Station (`jubilee-checkpost`)

Id `jubilee-checkpost`. Facts: `jubilee-checkpost.json`. 2026-12-29.
**Source policy: OpenStreetMap only** (data © OpenStreetMap contributors, ODbL; queried across `17.4245..17.4320, 78.4085..78.4185`). No heights, floor counts, bays, colours, facades, or non-OSM sources were added or estimated.
Local metres (`x` east, `z` south) from the project origin `17.4380, 78.3830` (`MX = 106212`, `MZ = 110668`, as in `tools/accuracy.mjs`). This site lies ~3.2–3.6 km east and ~1.0–1.3 km south of the origin, outside the current play box (`78.362–78.404`).
Evidence: **M** measured directly from OpenStreetMap geometry or tags. Every element links to its OSM URL.

## 1. Layout (OSM plan)
```
  Jubilee Hills Road No 36 (3+3 lanes, primary)
        \  crossover way/722502341 (49.1 m, along -64..-15)
         \===========================================
          | METRO STATION way/635428043 (136.0 x 21.9 m, brg 134.4°) |  (centre [3250.4, 1066.3])
          ===========================================\
         /  Road No 36 continues SE (~279 m to jn)    \  metro tracks curve E -> NE
                                                       \  (44–48 m N of junction signals)
                                                        \____  Road No 10 (NE, secondary)
                                                             /  slip way/309354115 + park way/250707222
  [Bharat Petroleum way/356234372]   +--- 4 SIGNALS ---+
         Road No 1 (SW, 2+2 lanes) /  [3452.8, 1258.8]  ====== Road No 2 (E, primary)
         slip way/1288250555      /                     \
                                                         [landuse=construction way/1523267640]
                                                         [KBR National Park way/28268610 + footway]
```

## 2. Metro station (`Jubilee Hills Checkpost`)
| Item | OSM value | Source |
|---|---|---|
| Building outline | [way/635428043](https://www.openstreetmap.org/way/635428043), tags `building=yes`, `layer=1` (no `name`, `height`, or `building:levels`) | M, OSM |
| Corners (local x, z) | W `(3194.1, 1026.6)`, S `(3291.3, 1121.7)`, E `(3306.7, 1106.1)`, N `(3209.5, 1011.0)` | M, [way/635428043](https://www.openstreetmap.org/way/635428043) |
| Corners (lat, lon) | `(17.428724, 78.413073)`, `(17.427864, 78.413988)`, `(17.428005, 78.414133)`, `(17.428865, 78.413218)` | M, [way/635428043](https://www.openstreetmap.org/way/635428043) |
| Size & orientation | **136.0 × 21.9 m**, area **2,981 m²**, long axis NW→SE at **134.4°** (NW mid `[3201.8, 1018.8]` to SE mid `[3299.0, 1113.9]`, centroid `[3250.4, 1066.3]`) | M, [way/635428043](https://www.openstreetmap.org/way/635428043) |
| Station node | [node/6777782858](https://www.openstreetmap.org/node/6777782858) at `[3262.2, 1084.9]` (`17.428197, 78.413714`), inside the box (~21 m SE of centroid) | M, OSM |
| Names on node | `Jubilee Hills Checkpost` · Telugu `జూబ్లీ హిల్స్ చెక్‌పోస్ట్` · Malayalam `ജൂബിലി ഹിൽസ് ചെക്ക്പോസ്റ്റ്` · Persian `ایست بازرسی جوبیلی هیلز` | M, [node/6777782858](https://www.openstreetmap.org/node/6777782858) |
| Station attributes | `railway=station`, `station=subway`, `subway=yes`, `platforms=2`, `layer=1`, `lit=yes`, `shelter=yes`, `wheelchair=yes`, `network=Hyderabad Metro`, `operator=Hyderabad Metro Rail Limited`, `wikidata=Q64038090` | M, [node/6777782858](https://www.openstreetmap.org/node/6777782858) |
| Stop positions | [node/6777782857](https://www.openstreetmap.org/node/6777782857) `[3261.3, 1080.7]` (NE track) and [node/2422173139](https://www.openstreetmap.org/node/2422173139) `[3258.9, 1083.5]` (SW track); both `platforms=2`, `wheelchair=yes` | M, OSM |
| Alignment vs road | Road No. 36 SE-bound carriageway runs ~7 m NE of station axis; NW-bound runs ~4–7 m SW of axis; box sits over the dual carriageway | M, OSM |
| Entrances, stairs, escalators, lifts | **None mapped in OSM** (0 `entrance=*`, 0 `highway=steps`, 0 `highway=elevator`) | M, OSM |

## 3. Metro viaduct and tracks (Blue Line)
All mapped track ways carry `railway=subway`, `subway=yes`, `bridge=yes`, `layer=2`, `network=Hyderabad Metro`, `operator=Hyderabad Metro Rail Limited`. No viaduct piers, widths, or clearances are mapped in OSM.

| Element | Role & tags | Notes (M, OSM) |
|---|---|---|
| [way/611277269](https://www.openstreetmap.org/way/611277269) | NE track (`Hyderabad Metro Line 3 (blue)`), `electrified=rail`, `opening_date=2019-03-20` | Passes through stop `node/6777782857`, then curves east and NE; closest to Checkpost junction is **48.1 m north** at `[3453.0, 1210.7]` |
| [way/687489421](https://www.openstreetmap.org/way/687489421) | SW track NW of station, `electrified=rail`, `opening_date=2017-08-15` | Joins `way/687489425` at stop `node/2422173139` |
| [way/687489425](https://www.openstreetmap.org/way/687489425) | SW track SE of station, `electrified=rail`, `opening_date=2017-08-15` | Curves east and NE past the junction; closest to junction is **44.1 m north** at `[3453.5, 1214.7]` |
| [way/722502341](https://www.openstreetmap.org/way/722502341) | Diagonal crossover NW of station (`[3191.4, 1007.4]` → `[3154.6, 974.9]`), **49.1 m** long | Tagged `gauge=1435`, `electrified=contact_line`, `voltage=25000`, `frequency=50` |

- **Track spacing:** **3.7 m** centreline-to-centreline both NW and SE of the station (M).
- **OSM tag contradictions (noted verbatim):**
  1. Main tracks carry `electrified=rail`, while crossover `way/722502341` carries `electrified=contact_line`, `voltage=25000`, `frequency=50`.
  2. NE track `way/611277269` carries `opening_date=2019-03-20`, while SW tracks `way/687489421` and `way/687489425` carry `opening_date=2017-08-15`.

## 4. Checkpost Junction, roads, lanes, and signals
- **Position:** Centred at **`[3452.8, 1258.8]`** (`17.426625, 78.415509`), **279.0 m SE** of the metro station polygon centroid (257.8 m from station node `node/6777782858`).
- **Grade separation:** **None in OSM** — zero road `bridge=*`, zero `tunnel=*`, and zero road `layer=*` tags on any highway around the station or junction.
- **Traffic signals:** 4 `highway=traffic_signals` nodes forming a ~20 × 14 m signalised box linked by 4 short one-way segments ([way/312021834](https://www.openstreetmap.org/way/312021834), [way/312021835](https://www.openstreetmap.org/way/312021835), [way/312021836](https://www.openstreetmap.org/way/312021836), [way/312021837](https://www.openstreetmap.org/way/312021837)) plus [way/312022075](https://www.openstreetmap.org/way/312022075):
  - NW: [node/3178328694](https://www.openstreetmap.org/node/3178328694) `[3445.9, 1252.8]` (`Jubilee Hills Checkpost`)
  - NE: [node/3146873008](https://www.openstreetmap.org/node/3146873008) `[3470.7, 1251.8]` (`Jubilee Hills Checkpost`)
  - SE: [node/3167945963](https://www.openstreetmap.org/node/3167945963) `[3457.3, 1266.6]` (`junction=yes`, `Jubilee Check Post Jn;Jubilee Hills Checkpost`)
  - SW: [node/3178328693](https://www.openstreetmap.org/node/3178328693) `[3437.5, 1264.1]` (`Jubilee Hills Checkpost`)

| Arm | OSM ways | Class, lanes, speed, surface | Centreline spacing | Direction / links in OSM |
|---|---|---|---|---|
| **NW — Jubilee Hills Road No 36** | SE-bound: [way/28655149](https://www.openstreetmap.org/way/28655149), [way/1117044535](https://www.openstreetmap.org/way/1117044535); NW-bound: [way/1102862173](https://www.openstreetmap.org/way/1102862173), [way/309354679](https://www.openstreetmap.org/way/309354679) | `primary`, **3 + 3 lanes (6 total)**, `maxspeed=60`, `surface=asphalt`, `foot=yes` | **11.1–11.4 m** | Dual carriageway (`oneway=yes` opposite ways); median openings [way/1376431898](https://www.openstreetmap.org/way/1376431898) (NW end of station) and [way/686849060](https://www.openstreetmap.org/way/686849060) |
| **NE — Road No 10** | NE-bound: [way/250635602](https://www.openstreetmap.org/way/250635602); SW-bound: [way/314222936](https://www.openstreetmap.org/way/314222936), [way/1558818692](https://www.openstreetmap.org/way/1558818692) | `secondary`, **lanes untagged**, `maxspeed=60` (NE-bound & outer SW-bound) | **16.8 m** | Dual carriageway (`oneway=yes` opposite ways); free-left slip [way/309354115](https://www.openstreetmap.org/way/309354115) (`primary_link`, `asphalt`) onto Road No. 2 |
| **E — Road No 2 / Road No. 2** (`రోడ్డు నెంబర్ 2`) | S: [way/1550517137](https://www.openstreetmap.org/way/1550517137); N: [way/312022075](https://www.openstreetmap.org/way/312022075), [way/1550517139](https://www.openstreetmap.org/way/1550517139), [way/1550517141](https://www.openstreetmap.org/way/1550517141) | `primary`, **lanes untagged**, `maxspeed=60` | **14.4 m** | **OSM quirk:** *both* carriageways are tagged `oneway=yes` eastbound (away from junction) |
| **SW — Road No 1** | NW: [way/314369696](https://www.openstreetmap.org/way/314369696); SE: [way/184390781](https://www.openstreetmap.org/way/184390781) (unnamed) | `secondary`, **2 + 2 lanes (4 total)**, `maxspeed=60`, `surface=asphalt` (`foot=yes` on SE) | **16.7 m** | **OSM quirk:** *both* carriageways are tagged `oneway=yes` NE-bound (into junction); left-turn slip [way/1288250555](https://www.openstreetmap.org/way/1288250555) onto Road No. 36 NW-bound |

- **Bus stops in OSM:** [node/3384147270](https://www.openstreetmap.org/node/3384147270) `[3437.6, 1302.7]` (unnamed, S of junction), [node/3384148486](https://www.openstreetmap.org/node/3384148486) `[3480.0, 1211.0]` (unnamed, NE arm), and [node/11770993387](https://www.openstreetmap.org/node/11770993387) `[3566.7, 1285.7]` (`Jubilee Hills - Checkpost`, S side of Road No. 2).

## 5. Buildings, shops, and open spaces around the station and junction
- **Height & levels audit across all 415 mapped buildings in the queried area (`17.4245..17.4320, 78.4085..78.4185`):**
  - `building:levels`: **0 of 415** (0%)
  - `height`: **0 of 415** (0%)
  - `jubilee-checkpost.json` records the **47 core building outlines** (the metro station plus 46 surrounding buildings fronting the station, the Road No. 36 corridor, the Checkpost junction corners, and named nearby landmarks) with exact local-metre rings, areas, edge lengths, and OSM URLs.

### Named buildings and buildings containing OSM POI nodes
| OSM building | Name / POI inside (OSM node) | Area (m²) | Approx. footprint (m) | Location |
|---|---|---|---|---|
| [way/356234372](https://www.openstreetmap.org/way/356234372) | **Bharat petroleum** (`amenity=fuel`, `check_date=2024-03-29`) | 988 | 23 × 39 × 31 × 35 | SW corner of junction, 82 m SW |
| [way/356234515](https://www.openstreetmap.org/way/356234515) | **Reliance Trends** ([node/3159028265](https://www.openstreetmap.org/node/3159028265), `shop=clothes`) & **cult.fit** ([node/7113998286](https://www.openstreetmap.org/node/7113998286), `leisure=fitness_centre`) | 385 | 23.0 × 16.8 | W/NW of junction, 57 m W |
| [way/356234182](https://www.openstreetmap.org/way/356234182) | **Inspire Infosol Pvt. Ltd.** ([node/2626674688](https://www.openstreetmap.org/node/2626674688)); **cafe nandini** ([node/3384147271](https://www.openstreetmap.org/node/3384147271), `amenity=restaurant`) sits 16 m S | 460 | 16.1 × 28.5 | NW wedge of junction, 38 m N (just S of curved metro tracks) |
| [way/356234130](https://www.openstreetmap.org/way/356234130) | **Andhra Bank** ([node/6263414585](https://www.openstreetmap.org/node/6263414585), `amenity=bank`) | 503 | 18.2 × 27.6 | NE of junction along Road No. 10, 78 m NNE |
| [way/356234522](https://www.openstreetmap.org/way/356234522) | **State Bank of India** ([node/13531380468](https://www.openstreetmap.org/node/13531380468), `check_date=2026-02-07`) | 331 | 14.0 × 23.6 | N of junction, 109 m N |
| [way/356234050](https://www.openstreetmap.org/way/356234050) | **ICICI Bank** ([node/7113998088](https://www.openstreetmap.org/node/7113998088)) | 355 | 15.8 × 22.5 | SW side of Road No. 36, 105 m WNW of junction |
| [way/356234536](https://www.openstreetmap.org/way/356234536) | **Reebok** ([node/817353817](https://www.openstreetmap.org/node/817353817), `shop=clothes`) | 599 | ~18 × 34 | NE side of Road No. 36, midway between station and junction |
| [way/358470748](https://www.openstreetmap.org/way/358470748) | **MAA E.N.T. Hospitals** ([node/8760246825](https://www.openstreetmap.org/node/8760246825), `amenity=hospital`) | 343 | 18.9 × 18.2 | SW side of Road No. 36, ~146 m NW of junction |
| [way/358470757](https://www.openstreetmap.org/way/358470757) | **Ten 10TV** ([node/11770988848](https://www.openstreetmap.org/node/11770988848), `amenity=studio`, `studio=television`, `check_date=2024-03-29`) | 607 | 21.9 × 27.8 | SW side of Road No. 36, ~117 m SE of station |
| [way/356234320](https://www.openstreetmap.org/way/356234320) | **HDFC Bank ATM** ([node/6241052755](https://www.openstreetmap.org/node/6241052755), `amenity=atm`, `24/7`) | 305 | 20.0 × 15.3 | Directly SW of metro station |
| [way/356233946](https://www.openstreetmap.org/way/356233946) | **HDFC Bank** ([node/6241052084](https://www.openstreetmap.org/node/6241052084), `branch=Jubilee Hills, Check Post`) | 401 | 23.7 × 16.8 | Directly SW of NW end of station |
| [way/356233720](https://www.openstreetmap.org/way/356233720) | **Sachdev sports** ([node/7113998089](https://www.openstreetmap.org/node/7113998089), `shop=sports`) | 371 | 20.4 × 18.2 | SW side of Road No. 36, just NW of station |
| [way/356234232](https://www.openstreetmap.org/way/356234232) | **Kotak Mahindra Bank** ([node/11770988847](https://www.openstreetmap.org/node/11770988847), `check_date=2024-03-29`) | 250 | 15.9 × 15.7 | NE side of Road No. 36, ~118 m NW of station |
| [way/356233803](https://www.openstreetmap.org/way/356233803) | **Bank of Baroda** ([node/13531380469](https://www.openstreetmap.org/node/13531380469), `check_date=2026-02-07`) | 236 | 17.0 × 13.9 | ~98 m N of station |
| [way/356234412](https://www.openstreetmap.org/way/356234412) | **Urban Primary Health Centre, Jubilee Hills** ([node/10989320886](https://www.openstreetmap.org/node/10989320886), `amenity=clinic`) | 253 | 17.1 × 14.8 | ~140 m NNW of station |
| [way/356233926](https://www.openstreetmap.org/way/356233926) | **Beyond Coffee** (`amenity=cafe`, `internet_access=wlan`) | 328 | 15.7 × 20.9 | NE side of Road No. 36, ~168 m NW of station |
| [way/356245703](https://www.openstreetmap.org/way/356245703) | **State Bank of India** ([node/6263387687](https://www.openstreetmap.org/node/6263387687)); SBI ATM ([node/1883398390](https://www.openstreetmap.org/node/1883398390)) 33 m W | 912 | 69.7 × 13.1 | N side of Road No. 2, ~204 m E of junction |
| [way/250951951](https://www.openstreetmap.org/way/250951951) | **Jubilee Hills International Centre** (`alt_name=Jubilee Hills Club`, `building=yes`, `landuse=club`) | 32,118 | compound polygon | NE of station / N of junction (~130 m NE of station; tennis courts & pool inside) |
| [way/356234404](https://www.openstreetmap.org/way/356234404) | **Chiranjeevi Blood Bank** (`healthcare=blood_bank`, `24/7`) | 467 | 34.4 × 13.5 | ~205 m NE of junction |
| [way/364851785](https://www.openstreetmap.org/way/364851785) | **TV5 Office** (`building=commercial`) | 982 | ~24 × 43 | ~269 m ENE of junction |

### Key unnamed flanking buildings and open-space parcels
- **Directly fronting the metro station** (all tagged only `building=yes`): NE side — [way/356233637](https://www.openstreetmap.org/way/356233637) (large 57.8 × 28.7 m, 1,661 m²), [way/1059327342](https://www.openstreetmap.org/way/1059327342) (582 m²), [way/356234423](https://www.openstreetmap.org/way/356234423) (565 m²), [way/356233874](https://www.openstreetmap.org/way/356233874) (546 m²); SW side — [way/356233761](https://www.openstreetmap.org/way/356233761) (325 m²), [way/356233996](https://www.openstreetmap.org/way/356233996) (558 m²), [way/356234240](https://www.openstreetmap.org/way/356234240) (574 m²).
- **NE corner of junction (beyond free-left slip):** [way/1059327345](https://www.openstreetmap.org/way/1059327345) (366 m²) and [way/1059327346](https://www.openstreetmap.org/way/1059327346) (320 m²); inside the slip sits a 132 m² triangular `leisure=park` ([way/250707222](https://www.openstreetmap.org/way/250707222)).
- **SE quadrant of junction (0 mapped buildings):** immediately on the corner (32 m SE of the signal centre) lies a 21,617 m² `landuse=construction` polygon ([way/1523267640](https://www.openstreetmap.org/way/1523267640)), bordering **Kasu Brahmananda Reddy National Park (KBR Park)** ([way/28268610](https://www.openstreetmap.org/way/28268610), `boundary=national_park`, `leisure=nature_reserve`, `name:te=కాసు బ్రహ్మానంద రెడ్డి నేషనల్ పార్క్`, 1,537,450 m²) and its perimeter walking path ([way/354531186](https://www.openstreetmap.org/way/354531186), `highway=footway`, `bicycle=no`, `motor_vehicle=no`).

## 6. Not known (absent from OpenStreetMap)
- **Heights and floors:** zero of the 415 mapped buildings (including the metro station `way/635428043`) carry a `height` or `building:levels` tag.
- **Metro station architecture:** internal deck/concourse layout, platform height above road, roof shape and crown height, side/end wall openings, colours, materials, signage, and sponsor branding.
- **Station access:** entrances, gate letters, stairs, escalators, lifts, and footbridges (none mapped in OSM).
- **Viaduct structure:** pier count, pier coordinates, pier shapes, span lengths, girder depth, and vertical clearance over Road No. 36 and the curve north of the junction.
- **Building facades and appearance:** storeys, window bays, glazing, daylight colours, materials, shopfronts, signage, and whether older POI nodes (e.g. Andhra Bank, Cafe Nandini, Reliance Trends, Reebok) remain current.
- **Road and street detail:** lane counts on Road No. 2 and Road No. 10; exact carriageway, median, and footpath widths; kerb colours, crosswalks, trees, street lighting, compound walls, KBR Park gate geometry, and street vendors/soundscape.
- **OSM anomalies needing verification:** dual same-direction `oneway=yes` tags on both Road No. 2 (both eastbound) and Road No. 1 (both NE-bound); conflicting track tags (`electrified=rail` vs `contact_line`, `opening_date=2019-03-20` vs `2017-08-15`); what is under construction on `way/1523267640`.
