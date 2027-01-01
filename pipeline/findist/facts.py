"""What is known of the roads of the Financial District beyond OpenStreetMap's own tags (docs/research/areas/findist-ground.md). `guess:` marks what has no source.
The Outer Ring Road is `motorway` there: roads_graph.py makes `trunk` of it, one way, and `link` of its ramps."""
_BANK = dict(emb=True, layer=1)      # guess: a raised bank. OpenStreetMap marks only the bridges, but the roads below them pass at ground level, so the ring road has to come up to its bridges and go down again
WAYS = {w: _BANK for w in (207842296, 207842301,      # between the bridges at z 1745 and z 2095
                           398206944, 157809619,      # north of them
                           207842306, 393009743)}     # south of them
SIGNALS = []      # none beyond those that OpenStreetMap has
