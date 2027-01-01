# Baking on Linux

This document explains how to run the full bake on a Debian or Ubuntu machine. The bake builds HITEC City: ground, roads, buildings, water, and publishes it to `public/world`.

**State:** HITEC City was baked with this script on Debian 12 (4-core Xeon E-2224G, 16 GB RAM) on 30 December 2026, on commit `400e37e`, the first with one map made of areas. It took 49 minutes and 4,892 MB at most, on two of the four cores, and it was paused whenever the processor got hot; a machine with better cooling is faster. The downloads were there already; they had taken three and a half minutes the day before. No GPU is used.

All 182 tests of the bake passed (ground 40, plants 19, street furniture 27, traffic 96). `verify_ground` has 27 checks; 13 of them fail, as they do on the committed world, none new or much worse. In `verify_buildings` all hard checks pass.

| Step | Seconds |
|------|---------|
| ground | 639 |
| check | 382 |
| publish | 2 |
| houses | 36 |
| plants | 391 |
| props | 384 |
| test_ground | 866 |
| test_plants | 27 |
| test_props | 48 |
| test_traffic | 147 |

Memory is sampled once a second, so short stages can be a little higher. Real download sizes: Overture 15.1 MB buildings and 5.0 MB places; OpenStreetMap about 1 MB.

## Quick start

Plan first to see what each stage does:

```sh
tools/bake-linux.sh --plan
```

Build HITEC City:

```sh
tools/bake-linux.sh
```

## Prerequisites

| What | Why | How to get it on Debian |
|------|-----|------------------------|
| Python 3.13 | Runs the pipeline | `apt install python3.13-venv` (Debian 13 has it; Debian 12 has 3.11, so use uv instead) |
| Node 24 (.nvmrc) | Runs .mjs and .ts scripts | Install nvm from https://github.com/nvm-sh/nvm, open a new shell, `nvm install 24` |
| zsh | Runs the bake (zsh syntax in `tools/bake-next.sh`) | `apt install zsh` |
| curl | Downloads data | `apt install curl` |
| git | Worktree management | `apt install git` |
| uv (optional) | Python package manager (needed on Debian 12) | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

No GDAL. No compilers. All pinned Python packages have ready-made Linux wheels. Requires glibc 2.28 or newer.

## Disk and downloads

Measured from the servers' file headers on 29 December 2026:

| | HITEC City |
|---|---|
| Sentinel-2 satellite scenes | 45.4 MB |
| Copernicus heights | 4.7 MB |
| Open Buildings heights | 20.4 MB |
| Python packages | about 98 MB |

**Not measured:** OpenStreetMap, Overture (its script says about 20 MB), canopy heights, npm packages.

The worktree is about 510 MB.

CONTRIBUTING.md says "several gigabytes of downloads"; that comes from scripts that download whole files. This script uses the ones that fetch only the blocks they need.

## Settings

- **DATA_RAW** — where raw data is stored. Default: `../raw` (next to the repo). Set this to a network drive if you want. Example: `DATA_RAW=/mnt/data/raw tools/bake-linux.sh`
- **BAKE_WORK** — where worktrees and state are stored. Default: `../ride-hyderabad-bake`. Must be writable.
- **PYTHON** — path to Python 3.13. Default: `python3.13`. Example: `PYTHON=/usr/bin/python3.13 tools/bake-linux.sh`
- **UV** — path to uv. Default: `uv`. Used only if Python 3.13 is not available.

## Stages

The script runs these stages in order. Each stage leaves a log in `$BAKE_WORK/.state/hitec/<stage>.log`.

| Stage | What it does | Reads | Writes |
|-------|--------------|-------|--------|
| check | Verifies that node, curl, git, Python, and zsh are installed. Checks disk and RAM. | (nothing) | (nothing, just prints a summary) |
| worktree | Creates a git worktree at `$BAKE_WORK/hitec` and symlinks `data/raw` to `$DATA_RAW/hitec`. | (repo HEAD) | `$BAKE_WORK/hitec/`, `$DATA_RAW/hitec` |
| shims | Creates Linux replacements for Mac-only commands in `$BAKE_WORK/hitec/.run/shims/`. | (nothing) | shims: `caffeinate`, `df`, `cp`, `memory_pressure`, `shasum` |
| node | Runs `npm ci` in the worktree. | (package.json, package-lock.json) | `node_modules/` |
| venv | Creates a Python virtual environment at `data/.venv` and installs the pinned packages. | pipeline/requirements.txt | `data/.venv/` |
| osm | Fetches OpenStreetMap data (roads, buildings, land, lines, nodes). | (network) | `data/raw/osm_*.json` |
| overture | Fetches Overture Maps data (building footprints, place names). | (network) | `data/raw/ov_building.json`, `data/raw/ov_place.json` |
| dem | Fetches the digital elevation model (Copernicus GLO-30). | (network) | `data/raw/dem_cop30.npz` |
| sat | Fetches satellite scenes (Sentinel-2). | (network) | `data/raw/sat/s2_2026-12-13.npz` |
| chm | Fetches canopy height maps (Meta/WRI). | (network) | `data/raw/chm/chm_v2.npz` |
| heights | Fetches Open Buildings 2.5D heights. | (network) | `data/raw/open_buildings/height_2023.npz` |
| bake | Bakes the ground, buildings, plants, and props; publishes to `public/world`. | all data/raw/ files | `data/build/`, `public/world/` |
| compare | Compares the worktree's `public/world` with the committed one. | `public/world/` | `$BAKE_WORK/.state/hitec/compare.txt` |

The `bake` stage runs `zsh tools/bake-next.sh from ground`, which runs: ground → check → publish → houses → manifest → plants → props → manifest → tests.

The `compare` stage compares the worktree's `public/world` with the committed one and writes `$BAKE_WORK/.state/hitec/compare.txt`.

## When a stage fails

The script prints the last 20 lines of the log and says which stage failed. For example:

```
[<time>] FAIL bake (exit <n>)
Peak memory: <...>MB
Last 20 lines:
  ...
Log: <BAKE_WORK>/.state/hitec/bake.log
Resume: tools/bake-linux.sh --from bake
```

**Logs** are in `$BAKE_WORK/.state/hitec/<stage>.log`.

**Resume** from the failed stage:

```sh
tools/bake-linux.sh --from bake
```

**Stale** means an earlier stage ran again after this one. For example, if you run `osm` again, all bake stages after it (bake, compare) become stale and will run again, but not the other downloads (overture, dem, sat, chm, heights).

**Start over** (removes the worktree but keeps `$DATA_RAW/hitec`):

```sh
git worktree remove --force $BAKE_WORK/hitec
tools/bake-linux.sh
```

The script always checks the worktree and its commit. It keeps the raw data in `$DATA_RAW/hitec`, and bakes again after `git worktree remove --force`. A new commit needs a new worktree. If you pull changes and try to run again, the script will say the worktree is at the wrong commit. Remove it with `git worktree remove --force` and run again.

## What replaces the Mac parts (the shims)

The bake script was originally written for macOS. On Linux, small replacement scripts ("shims") stand in for Mac-only commands:

- **caffeinate** — macOS keeps the Mac awake; Linux does nothing (the job runs to completion anyway)
- **df** — translates BSD `df -g` (gigabytes) to Linux `df -k` (kilobytes)
- **cp** — removes the `-c` flag (macOS copy-on-write, not available on Linux)
- **memory_pressure** — reads `/proc/meminfo` instead of running the macOS `memory_pressure` command
- **shasum** — calls `sha1sum` (Linux) if `shasum` is not installed

The shims are in `$BAKE_WORK/hitec/.run/shims/` and are added to `$PATH` during the bake.

## Other areas

[AREAS.md](AREAS.md) explains how the map is made of areas. Miyapur has its own recipe: see [MIYAPUR.md](MIYAPUR.md). Kondapur's recipe exists as code only, in `pipeline/kondapur/`; the usage stands at the top of its files.

**The trap at the border:** HITEC City and Kondapur share four tiles, `t_-9_-10` to `t_-6_-10`, in `ground`, `paint` and `surf`, twelve files. They belong to the later area (see [AREAS.md](AREAS.md)). A bake of HITEC City writes them without Kondapur's part. Do not commit these twelve files from a HITEC City bake, or bake Kondapur after it. The `compare` stage lists them under "Changed tiles shared with another area".

## Compare with the committed world

The bake runs a `compare` stage at the end. It compares the worktree's `public/world` with the committed one and writes the results to `$BAKE_WORK/.state/hitec/compare.txt`.

The run of 30 December gave 2,464 files: 1,736 the same as the committed ones, 728 changed, none missing, none new. Byte for byte the same: all roads, decks, towers, water and bumps, all 350 building files, and every file of the other areas. Of the 360 tiles of HITEC City, 88 differ in `ground`, 226 in `paint` and 49 in `surf`; in `scatter` 363 of 364 files differ.

**The bake cannot come out byte for byte the same.** Here is why:

**What changes:**
- **OpenStreetMap** is fetched live from the Overpass API. The map on the server is newer than the committed one, so new buildings, changed roads and new names can show up as differences. In this run they did not: roads and buildings came out the same.
- **The building pit at the Mindspace flyover** (x -736..-424, z -132..216, up to 24 m deeper) and **the cutting of Dallas Centre Road** (x -488..-380, z 972..1364, up to 8.2 m higher). They are the only places where `height.bin` differs. Both rules are in the pipeline already (`pipeline/ground_pits.py`, and the line "cutting of Dallas Centre Road" that the ground step prints), and `docs/handover/pits.md` says the pit is not live yet: the committed world was baked before them.
- **Plants and street furniture** are placed anew on the new ground (148,704 things, none on a carriageway).
- **The tiles on the border with Kondapur,** see "Other areas". Eleven of the twelve files differ.

The report also groups the changes:
- **Changed files by folder** — how many changed files are in each folder (root, buildings, ground, paint, surf, areas, etc.)
- **Changed outside HITEC City** — changed files under `areas/` (other areas like Miyapur or Kondapur)
- **Changed tiles shared with another area** — tiles in `ground`, `paint` or `surf` that lie in more than one area's box (the twelve files of the four border tiles between HITEC City and Kondapur)

**What is fixed:**
- **Overture release** is fixed (2026-12-16.0), so this part stays the same.
- **Satellite scenes** are fixed by date (Sentinel-2, 2026-12-13), so this part stays the same.
- **Python versions** are pinned in `pipeline/requirements.txt`, so the code runs the same way.

**Files to look at first:**

- `public/world/roads.json` — road network; changes show up as new edges or changed geometry
- `public/world/decks.json` — flyovers and bridges; usually stable unless OSM changed
- `public/world/height.bin` — terrain heights; changes show up if the DEM or satellite data changed
- `public/world/buildings/` — building footprints and heights; new buildings appear, outlines may change

**The project's own checks:**

- `pipeline/verify_ground.py` — checks tables, ride physics, slope, and tiles
- `pipeline/verify_buildings.py` — checks building outlines and heights against OSM

**Tests that `bake-next.sh` runs:**

- `tests/ground-*.test.ts`, `tests/core-ground.test.ts` — ground bake
- `tests/ride-roads.test.ts`, `tests/ride-off.test.ts`, `tests/ride-scan.test.ts` — ride physics
- `tests/veg-*.test.ts` — plants
- `tests/props-*.test.ts` — street furniture
- `tests/traffic-*.test.ts` — traffic

## Open gaps

1. **`contourpy` is missing from `pipeline/requirements.txt`** (imported at `pipeline/terrain_dem.py:18`). The bake script installs `contourpy==1.4.0` manually.

2. **CONTRIBUTING.md fetches only `building`,** but the bake also reads `place` (`pipeline/bake_buildings.py:95`). The bake script fetches both.

3. **The canopy script is in `tools/`, not `pipeline/`** (`tools/assets-veg-chm.py`), while CONTRIBUTING.md says the scripts are in `pipeline/`.

4. **`npm run bake` fails on a fresh clone** at its first step (`copy`), because there is no `data/build` to copy. What works on a fresh clone is `tools/bake-next.sh from ground`, which skips the backup copy. `tools/bake-linux.sh` does exactly that.

5. **The raw inputs of `pipeline/survey_make.py`** (`data/raw/survey/grids.npz` and `rasters/`) have no script, but their results are committed in `data/survey`, so the bake doesn't need them.

6. **`src/ground/far` is not made by the bake.** `src/ground/bake/far_bake.py` makes it, but no bake step calls that script.

7. **`pipeline/verify_buildings.py:77` fails when no building touches a road.**

## Data sources and licences

| Source | Licence | Notes |
|--------|---------|-------|
| OpenStreetMap | ODbL 1.0 | Roads, buildings, land use, place names |
| Overture buildings (Google Open Buildings outlines) | CC BY 4.0 | Used only where OSM has no outline |
| Overture buildings (Microsoft footprints) | ODbL 1.0 | Used only where OSM has no outline |
| Overture places | CDLA Permissive 2.0 | Positions and trades of shops; names are invented |
| Copernicus GLO-30 | Free, attribution required, under Copernicus terms | Digital elevation model |
| Sentinel-2 satellite scenes | Free, attribution required, under Copernicus Sentinel terms | 2026-12-13 scene |
| Open Buildings 2.5D | CC BY 4.0 | Building heights; from Google Research, derived map data (not Google Maps imagery) |
| Meta/WRI canopy height | CC BY 4.0 | HITEC City |

Open Buildings 2.5D comes from Google Research under CC BY 4.0. It is derived map data, not Google Maps imagery, which the project bans (CONTRIBUTING.md, "What you may bring in"). The data itself is allowed.