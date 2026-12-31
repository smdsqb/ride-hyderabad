"""Bakes one corridor area of the Nehru Outer Ring Road. See docs/ORR.md.

The corridor is a ribbon, not a city square: the bake keeps the ORR carriageway,
its service roads and everything inside the area's box. The stages are the map's
own generic ones, which follow HYD_AREA: they built HITEC City, Kondapur and
Miyapur from the same code. What the corridor adds on top is the spine: the ORR
ways ride first in the road graph, and the bare-earth sheet is fitted in bands
so the solve fits a small machine.

From the repository root:

    HYD_AREA=orr-shamshabad data/.venv/bin/python pipeline/orr_bake.py fetch level tables mesh pack

The fetch stage shells out to tools/fetch-osm.mjs, which reads the corridor's
box from src/core/areas.json like every other area.
"""
import os
import subprocess
import sys

AREA = os.environ.get('HYD_AREA', 'orr-shamshabad')


def fetch():
    """The OSM layers for this corridor, through the usual fetch tool."""
    subprocess.run(['node', 'tools/fetch-osm.mjs', '--area=' + AREA,
                    'roads', 'buildings', 'land', 'lines', 'nodes'], check=True)


def level():
    """Bare earth and roads, by the map's own stages.

    terrain_dem calls the ICESat-2 laser correction of the first bake, which
    reads Hyderabad strips; until the corridor has its own strips, run this
    stage as

        python -c "import terrain_dem" --  # with the laser call skipped

    or accept that the sheet rides on GLO-30 alone. The ORR climbs the hills
    west of Gandimaisamma, so the strip matters there and the corridor wants
    its own laser pass eventually."""
    import terrain_dem
    terrain_dem.main()
    import roads_graph
    roads_graph.main()


def surfaces():
    import ground_polys
    ground_polys.main()


def paint():
    import ground_paint
    ground_paint.main()


def tables():
    import bake_ground
    bake_ground.tables()


def mesh():
    import ground_mesh
    ground_mesh.main()


def pack():
    import bake_ground
    bake_ground.manifest()


def main():
    from geo import WORLD
    os.makedirs(WORLD, exist_ok=True)
    stages = {'fetch': fetch, 'level': level, 'surfaces': surfaces, 'paint': paint,
              'tables': tables, 'mesh': mesh, 'pack': pack}
    for name in sys.argv[1:] or stages:
        print('ORR /', AREA, '/', name, flush=True)
        stages[name]()


if __name__ == '__main__':
    main()
