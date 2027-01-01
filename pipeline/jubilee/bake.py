"""Puts Jubilee Hills on the map: everything from the raw data to the tests. HITEC City's ground must have been baked before (data/build).
  python pipeline/jubilee/bake.py              all steps
  python pipeline/jubilee/bake.py from far     goes on with a step after a repair
  python pipeline/jubilee/bake.py ground far   only these"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW, BUILD, LIST = ROOT / 'data/raw', ROOT / 'data/build', ROOT / 'src/core/areas.json'
ENTRY = '    { "id": "jubilee", "name": "Jubilee Hills", "box": [2230, -300, 3900, 1900], "fetch": [17.4195, 78.402, 17.442, 78.4215] }'


def run(*cmd, area='jubilee'):
    env = {k: v for k, v in os.environ.items() if k not in ('HYD_WORLD', 'HYD_BUILD')}
    cmd = [sys.executable, *cmd] if cmd[0].endswith('.py') else list(cmd)
    print('  $', *cmd[1:], f'[{area}]', flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True, env={**env, 'HYD_AREA': area, 'PYTHONUTF8': '1'})


def area():
    """Adds Jubilee Hills to the list of areas: from here on the game and the tests look for its files."""
    s = LIST.read_text(encoding='utf-8')
    if '"id": "jubilee"' not in s:
        at = s.rindex('}', 0, s.rindex(']')) + 1
        LIST.write_text(s[:at] + ',\n' + ENTRY + s[at:], encoding='utf-8', newline='\n')


def fetch():
    """Only what is missing."""
    mine = RAW / 'jubilee'
    (mine / 'chm').mkdir(parents=True, exist_ok=True)
    run('node', 'tools/fetch-osm.mjs', '--area=jubilee')
    for layer in ('building', 'place'):
        if not (mine / f'ov_{layer}.json').exists():
            run('tools/fetch-overture.py', layer, '--area=jubilee')
    for script, out in [('pipeline/terrain_sat.py', 'sat/s2_2026-12-13.npz'),
                        ('pipeline/buildings_fetch_heights.py', 'open_buildings/height_2023.npz')]:
        if not (mine / out).exists():
            run(script)
    if not (mine / 'chm/chm_v2.npz').exists():
        run('tools/assets-veg-chm.py', 'v2')
    if not (RAW / 'dem_cop30.npz').exists():
        run('pipeline/terrain_fetch.py', area='hitec')


def ground():
    lost = [n for n in ('level', 'polys', 'paint') if not (BUILD / f'{n}.pkl').exists()]
    if lost:
        sys.exit(f'data/build has no {", ".join(lost)} of HITEC City: run pipeline/bake_ground.py without HYD_AREA first')
    (BUILD / 'jubilee/mesh_stats.pkl').unlink(missing_ok=True)      # else the tiles are not cut again when git has taken them away
    run('pipeline/bake_ground.py')


def town():
    for script in ('buildings', 'streets', 'maps'):
        run(f'pipeline/jubilee/{script}.py')
    run('node', 'src/people/bake/places.mjs')
    run('tools/assets-audio/places.py')


def hitec():
    """Takes HITEC City's deck ends out of our box, and its plants off our roads. Its other tables stay as they are published."""
    x0, z0, x1, z1 = json.loads(ENTRY)['box']
    table = ROOT / 'public/world/decks.json'
    decks = json.loads(table.read_text(encoding='utf-8'))
    middle = [d['pts'][len(d['pts']) // 2] for d in decks]
    keep = [d for d, (x, _, z) in zip(decks, middle) if d['kind'] == 'metro' or not (x0 < x < x1 and z0 < z < z1)]
    print('  decks taken out:', [d['id'] for d in decks if d not in keep])
    table.write_text(json.dumps(keep, separators=(',', ':'), ensure_ascii=False), encoding='utf-8')
    run('pipeline/scatter_plants.py', '--patch', area='hitec')


def far():
    """The distant view: the map has a larger frame now."""
    index = 'open_buildings/manifest_2023.json'
    if not (RAW / index).exists():
        (RAW / index).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RAW / 'jubilee' / index, RAW / index)
    for layer in ('osm', 'overture', 'heights'):
        run('src/ground/bake/ring_fetch.py', layer)
    run('src/ground/bake/far_bake.py')


def manifest():
    for name in ('hitec', 'jubilee'):
        run('pipeline/bake_ground.py', 'manifest', area=name)


def test():
    run('node', '--test', *(f'tests/{n}.test.ts' for n in ('ahead', 'bike-edge', 'ground-far', 'landmark-walls', 'veg-models', 'veg-weeds')))


STEPS = {f.__name__: f for f in (area, fetch, ground, town, hitec, far, manifest, test)}

if __name__ == '__main__':
    todo = sys.argv[1:] or list(STEPS)
    if todo[0] == 'from':
        todo = list(STEPS)[list(STEPS).index(todo[1]):]
    if set(todo) - set(STEPS):
        sys.exit(f'steps: {" ".join(STEPS)}')
    for name in todo:
        print('==', name, flush=True)
        STEPS[name]()
