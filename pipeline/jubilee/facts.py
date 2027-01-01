"""What is known of the roads of Jubilee Hills beyond OpenStreetMap's own tags (docs/research/areas/jubilee-ground.md). `guess:` marks what has no source."""
STATION = ((3201.8, 1018.8), (3299.0, 1113.9))      # ends of the axis of Jubilee Hills Checkpost station, OpenStreetMap way 635428043
METRO_W = 9.0
METRO_Y = 15.0      # guess: deck above the street, as between HITEC City's stations
_CORRIDOR = dict(name='Road No. 45 Elevated Corridor', lanes=2, w=7.0, fix=True)      # OpenStreetMap calls it Durgam Cheruvu Bridge; named and measured as in HITEC City
_FOOT = dict(name='Road No. 45, Jubilee Hills', lanes=2)
WAYS = {852586032: _CORRIDOR, 852586035: _CORRIDOR, 852586029: _FOOT, 852586034: _FOOT}
