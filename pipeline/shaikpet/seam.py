"""Where Shaikpet touches HITEC City: the line z 2434.696, HITEC City to the north.

Everything works as in kondapur/seam.py. Its functions, and those of kondapur/level.py and kondapur/local.py, ask kondapur.seam for the list of neighbours, so
ours is put into that list here. Every other module of this recipe imports this one, because each stage of the bake is a process of its own."""
from geo import *
import kondapur.seam
from kondapur.seam import QU, Side, decks, edges, sides

kondapur.seam._S[:] = [Side('hitec', PZ0, -1)]      # -1: the neighbour lies at smaller z
