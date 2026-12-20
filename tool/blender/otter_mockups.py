"""Ten OTTER arrangements for the Brood Farm fountain (user 2026-12-16): the real fountain with the
game's frost otter (otter.py) carved in stone, rendered as in the building (voxel + Cycles).

    blender --background --python tool/blender/otter_mockups.py -- <out_dir> [n ...]
"""
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fw_kit as F  # noqa: E402
import pro_kit as K  # noqa: E402
import civic_kit as C  # noqa: E402
import render_building as rb  # noqa: E402
from buildings import breeding_hut as BH  # noqa: E402

NAMES_X = ['','','','','','','','','','','Junges sitzt auf dem Ruecken','Junges steigt hoch','Junges purzelt','Nase an Nase', 'Im Wasser und auf der Insel', 'Auf dem Rand ueber dem Strahl',
         'Mutter und Junges', 'Auf dem Felsen', 'Ball zwischen ihnen', 'Fangen um die Insel',
         'Ruecken an Ruecken auf der Saeule', 'Ringkampf', 'Auf Trittsteinen']


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    out = argv[0]
    which = [int(a) for a in argv[1:]] or list(range(1, 11))
    os.makedirs(out, exist_ok=True)
    for n in which:
        rb.clear()
        K._mats.clear()
        F.reset_anims()
        C.reset_lamps()
        random.seed(n)
        M = BH.materials()
        BH.fountain(M, 0.0, 0.0, n)
        if not os.environ.get('CLOSE'):
            F.person(M, 0.85, -0.85)
        for o in bpy.data.objects:
            if o.parent is None:
                o.location.z -= BH.G
        K.lighting()
        K.setup_render(32, 24, 1.0, 1.0, headroom=1.2) if os.environ.get('CLOSE') else K.setup_render(24, 10, 1.7, 1.7, headroom=1.2)
        K.render(os.path.join(out, (f'close_{n:02d}.png' if os.environ.get('CLOSE') else f'otter_{n:02d}.png')))


main()
