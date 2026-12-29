"""Flicker gate for the hedgehog sheets: writes the meta files flicker_check.py wants and runs it.

blender --background --factory-startup --python tool/blender/hedgehog_flicker.py -- <anim dir> [--thr 0.10]
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ARGS = sys.argv[sys.argv.index('--') + 1:]
ROOT = os.path.abspath(ARGS[0])
for st in (0, 1, 2):
    d = f'{ROOT}/s{st}'
    for kind, fw, fh in (('battle', 560, 448), ('map', 544, 435)):
        anims = {}
        for path in glob.glob(f'{d}/*.webp'):
            name = os.path.basename(path)[:-5]
            view, clip = name.split('_')
            if (view in ('se', 'ne', 'nw', 'sw')) != (kind == 'map'):
                continue
            n = {'calm': 40, 'idle': 40, 'attack': 26, 'hurt': 10, 'flee': 8, 'walk': 8}[clip]
            anims[name] = dict(sheet=name + '.webp', frames=n, loop=clip in ('calm', 'walk', 'flee'))
        with open(f'{d}/meta_{kind}.json', 'w') as f:
            json.dump(dict(frame_w=fw, frame_h=fh, cols=8, anims=anims), f)
