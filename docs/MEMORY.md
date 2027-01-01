# Memory: what the game holds, and how it stays small

The goal is all of Hyderabad in one browser page. Speed is not what stands in the way, for only the surroundings are drawn; memory is. A phone or a small laptop closes a page that takes too much.
All figures were measured on a MacBook (M4, 16 GB) in Chromium, at 1512 x 893 and pixel ratio 1.5, on 29 and 30 December 2026.

## Where it stands

What macOS counts for the two processes of the page after 40 s, with jumps from the start to Kondapur and Miyapur, and no collection forced. This is what a player's computer has to find.

| MB | before | now |
|---|---|---|
| page and its helpers | 2140 | 1280 |
| process that draws | 2180 | 1430 to 1520 |
| **together** | **4320** | **2710 to 2800** |

The time for a picture did not change beyond what two runs of the same build differ by (0.3 to 0.9 ms). Three runs each in mirrored order, medians before and now: start 11.9 and 12.0 ms, flyover 10.6 and 10.8 ms;
drawn flat out: 11.5 and 11.2, 10.6 and 10.2.

## What was done

| what | how | gain | off with |
|---|---|---|---|
| Dead arrays | An array whose maker knows that nobody will read it again is ended at once (`src/core/free.ts`) instead of waiting for a collection that never comes | with the next two lines about 900 MB in the page | |
| Near houses | Each square of 256 m is a small packet (`src/build/squares.ts`); one helper opens the squares round the rider. All 4,390 parts are the same byte for byte | see above | `?packets=0` |
| Bridges | Made in a helper that is closed afterwards | see above | |
| Rails, cables, lamps of bridges | Folded until the rider is within 450 m, drawn within 150 m (`src/core/fold.ts`) | 20.7 to 3.8 MB | |
| Pictures | Packed on the graphics chip while the game runs (`src/core/squeeze.ts`), nothing more to download | 257 MB | `?squeeze=0` |
| Shader modules | Let go five seconds after their last use (`src/core/shaders.ts`) | 266 MB, once collected | `?modules=1` |
| Collection after the start | The page asks how much memory it uses; Chrome collects first, in small steps between pictures (`src/core/tidy.ts`) | brings back what the line above lets go | `?tidy=0` |
| Heights | One shared table instead of a copy in each helper | 8 MB a copy | |

The last two need a page that is isolated from others: two `Cross-Origin` lines in `public/_headers` and `vite.config.ts`. The game must therefore load everything from its own address.
Without them, and in browsers that lack a part, the game runs as before. Firefox draws through WebGL 2 and gets neither the packing nor the collection; Safari's engine gets the packing.

**Quality of the packed pictures**, compared pixel by pixel on the chip (`node tools/squeeze-proof.mjs`): plants 38 to 43 dB, far ground 44 to 50, signs 41 to 42, street furniture 44. In frozen pictures of eleven
places at least 97 % of the pixels lie within 4 of 255. The tables of the plants whose four channels have nothing to do with each other came to 33 to 37 dB only, so they are not packed.

## What did not work

- **Asking for large empty blocks to provoke a collection**: four sizes from 64 MB to 2 GB, nothing was collected.
- **Leaving out house blocks beyond 2.6 km**: visible from 4 of 38 places on the road.
- **Reading the chip's time stamps to compare builds**: they run from the first pass to the last and count the waiting for other programs. Let both versions take turns in one page, or compare pictures drawn flat out.

## The limit

`tests/memory.test.ts` runs with every pull request. It adds up what stays in memory for every area, wherever the rider is, and fails above these limits for each square kilometre:

| kB for each km² | three areas | limit |
|---|---|---|
| heights | 236 | 315 |
| near houses, packed | 273 | 365 |
| bridge details, folded | 112 | 150 |
| bridge decks | 416 | 555 |

It also fails when a real shop name has no room on the sheet of signs. It cannot see textures, shaders or what a browser adds. For those: `node tools/memory.mjs --plain 1`, `--gpu 1`, `--who 1`.

## What comes next

1. **The sheet of signs is nearly full**: 7,696 of 8,192 rows in the count of the test. It has to hold only the names round the rider before a fourth area comes.
2. **Loading and dropping whole areas during the ride.** The four tables above take 1 MB for each km²; for some 650 km² of city that would be 670 MB, and one more area costs about 100 MB with everything else that belongs to it.
3. **Phones** read another packed format (ASTC). There the pictures still lie unpacked.
4. Not explained yet: about 260 MB that macOS calls unmapped and 120 to 160 MB without a name in the process that draws.
