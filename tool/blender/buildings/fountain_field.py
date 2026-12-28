"""Fountain field: every fountain and well of the buildings, standing on an empty lot, with its water animated.

DEV-ONLY (user 2026-12-25): shows the fountains exactly as the buildings build them (the same functions), so
the water animation can be judged and approved before the buildings are rendered again.

    blender --background --python tool/blender/make_building.py -- fountain_field --preview --out X.png
"""
import math

import bpy

import fw_kit as F
import civic_kit as C
from pro_kit import G

import buildings.castle as CA
import buildings.guild_hall as GH
import buildings.breeding_hut as BH
import buildings.healing_hut as HH

ID = 'fountain_field'
W, H = 8, 4
ROTATE = False
HEADROOM = 1.2
VOX = F.VOX


def at(x, y, fn):
    """Build fn() and move everything it made (and its animation pivots) to (x, y)."""
    before = set(bpy.data.objects)
    n0 = len(F.ANIMS)
    fn()
    for o in bpy.data.objects:
        if o not in before:
            o.location.x += x
            o.location.y += y
    for s in F.ANIMS[n0:]:
        p = s['pivot']
        s['pivot'] = (p[0] + x, p[1] + y, p[2])


def build():
    M = CA.materials()
    for mod in (GH, BH):
        r = mod.materials()
        for k, v in (r if r is not None else mod.M).items():
            M.setdefault(k, v)
    GH.M = M
    F.box(0, 0, G - 0.05, W, H, 0.05, M['grass'], bevel=0)           # the empty field
    xs = [-3.4, -1.7, 0.0, 1.7, 3.4]
    at(xs[0], 0.0, lambda: CA.fountain(M))                            # castle: the assembly square
    at(xs[1], 0.0, lambda: GH.fountain(0.0, 0.0))                     # guild hall: two bowls
    at(xs[2], 0.0, lambda: BH.fountain(M, 0.0, 0.0, 14))              # breeding hut: otters on a pedestal
    at(xs[3], 0.0, lambda: (C.well(M, 0.0, 0.0, name='well'), HH.well_extras(M, 0.0, 0.0)))   # hospital well
    return None
