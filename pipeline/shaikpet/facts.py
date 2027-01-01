"""What is known of Shaikpet's roads beyond OpenStreetMap's own tags (docs/research/areas/shaikpet-ground.md). `guess:` marks what has no source."""
_FLY = dict(lanes=3, w=9.17, fix=True)      # each half as wide as HITEC City's bake has it up to the border; 2 x three lanes and 24 m in all are published
WAYS = {w: _FLY for w in (1050171867, 1090376037, 1090376038, 1090376039)}      # Shaikpet Flyover
SIGNALS = []      # none beyond those that OpenStreetMap has
