"""Gate for a voxel monster's shipped sheets: frame count, figure cut off at a frame edge, flicker.

    blender --background --python tool/blender/monster_check.py -- <name> [--limit 0.012] [--thr 0.10]

Reads assets/images/monsters/<name>_s*/*.webp (battle, flee and map sheets as kindlet_anim.py writes them), no meta
files needed. Soft shadow on an edge is fine; only solid, coloured pixels count as cut off. Prints problem clips and a
summary line; see docs/monster_standard.md section 8.
"""
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flicker_check import frames_of, interior  # noqa: E402

FRAMES = {'calm': 40, 'idle': 40, 'attack': 26, 'hurt': 10, 'flee': 8, 'walk': 8}
LOOPS = ('calm', 'idle', 'flee', 'walk')


def flicker(frames, loop, thr):
    """Worst share of isolated interior pixels that leave the range of both neighbour frames."""
    lum = [f[..., 0] * .3 + f[..., 1] * .59 + f[..., 2] * .11 for f in frames]
    n, worst = len(frames), 0.0
    for i in range(n) if loop else range(1, n - 1):
        p, q = (i - 1) % n, (i + 1) % n
        m = interior(frames[i][..., 3]) & interior(frames[p][..., 3]) & interior(frames[q][..., 3])
        lo, hi = np.minimum(lum[p], lum[q]), np.maximum(lum[p], lum[q])
        jump = m & ((lum[i] < lo - thr) | (lum[i] > hi + thr))
        near = sum(np.roll(np.roll(jump, dy, 0), dx, 1).astype(np.int8)
                   for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - jump
        worst = max(worst, (jump & (near <= 1)).sum() / max(1, m.sum()))
    return worst


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    name = argv[0]
    lim = float(argv[argv.index('--limit') + 1]) if '--limit' in argv else .012
    thr = float(argv[argv.index('--thr') + 1]) if '--thr' in argv else .10
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'images', 'monsters')
    sheets = sorted(glob.glob(os.path.join(root, f'{name}_s*', '*.webp')))
    bad = 0
    for path in sheets:
        who = os.path.basename(os.path.dirname(path)) + '/' + os.path.basename(path)
        head, clip = os.path.basename(path)[:-5].rsplit('_', 1)
        if clip not in FRAMES:
            continue
        fw, fh = (544, 435) if head in ('se', 'ne', 'nw', 'sw') else (560, 448)
        frames = frames_of(path, FRAMES[clip], 8, fw, fh)
        problems = []
        empty = sum(1 for f in frames if (f[..., 3] > .8).sum() < 350)
        if empty:
            problems.append(f'{empty} empty frames')
        cut = 0
        for f in frames:
            solid = (f[..., 3] > .8) & (f[..., :3].sum(-1) > .16)
            cut += int(solid[0].sum() + solid[-1].sum() + solid[:, 0].sum() + solid[:, -1].sum())
        if cut:
            problems.append(f'figure cut off at the edge ({cut} px)')
        share = flicker(frames, clip in LOOPS, thr)
        if share > lim:
            problems.append(f'flicker {share:.4f}')
        if problems:
            bad += 1
            print('CHECK', who, '; '.join(problems), flush=True)
    print(f'CHECK {len(sheets)} sheets, {bad} with problems', flush=True)


main()
