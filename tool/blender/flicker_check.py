"""Flicker gate for baked monster sheets (feedback-animation-principles: a frame must lie between its neighbours).

    blender --background --python tool/blender/flicker_check.py -- <dir with meta_*.json> [--thr 0.10]

For every sheet listed in the meta files, every frame i (with neighbours i-1, i+1; looping clips wrap) is compared with
its neighbours: a pixel 'flickers' when its luminance lies outside [min, max] of the two neighbours by more than thr
while the pixel is opaque in all three frames and not on the silhouette (3x3 alpha neighbourhood fully opaque), and it is
ISOLATED (at most one of its 8 neighbours also jumps) - shading flicker is speckle, real motion comes in connected runs.
Prints the flicker share per clip; a clip fails when any frame has more isolated jumping interior pixels than --limit
(default 1.2 %: the shipped, user-approved griffin sheets measure 0.3-1.55 % with this tool, voxel steps sliding past each other
make some speckle; this is a calibration against approved art, not a proof of zero flicker - look at the sheets too).
"""
import json
import os
import sys

import bpy
import numpy as np


def frames_of(path, n, cols, fw, fh):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]      # top row first
    bpy.data.images.remove(im)
    k = w / (cols * fw)                                                       # sheets may be stored downscaled
    cw, ch = int(round(fw * k)), int(round(fh * k))
    out = []
    for i in range(n):
        r, c = divmod(i, cols)
        out.append(a[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw])
    return out


def interior(alpha):
    o = alpha > .98
    m = o.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            m &= np.roll(np.roll(o, dy, 0), dx, 1)
    return m


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    d = os.path.abspath(argv[0])
    thr = float(argv[argv.index('--thr') + 1]) if '--thr' in argv else .10
    lim = float(argv[argv.index('--limit') + 1]) if '--limit' in argv else .012
    bad = 0
    for mf in sorted(f for f in os.listdir(d) if f.startswith('meta_') and f.endswith('.json')):
        meta = json.load(open(os.path.join(d, mf)))
        cols, fw, fh = meta['cols'], meta['frame_w'], meta['frame_h']
        groups = meta['anims']
        if meta.get('view') == 'map':
            groups = {h + '_' + k: v for h, g in meta['anims'].items() for k, v in g.items()}
        for name, an in groups.items():
            n = an['frames']
            if n < 3:
                continue
            fr = frames_of(os.path.join(d, an['sheet']), n, cols, fw, fh)
            lum = [f[..., 0] * .3 + f[..., 1] * .59 + f[..., 2] * .11 for f in fr]
            worst = 0.0
            for i in range(n):
                if not an.get('loop') and (i == 0 or i == n - 1):
                    continue
                p, q = (i - 1) % n, (i + 1) % n
                m = interior(fr[i][..., 3]) & interior(fr[p][..., 3]) & interior(fr[q][..., 3])
                lo, hi = np.minimum(lum[p], lum[q]), np.maximum(lum[p], lum[q])
                fl = m & ((lum[i] < lo - thr) | (lum[i] > hi + thr))
                nb = sum(np.roll(np.roll(fl, dy, 0), dx, 1).astype(np.int8) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - fl
                fl = fl & (nb <= 1)                    # ISOLATED speckles only: motion edges (a paw crossing the body) come in connected runs
                share = fl.sum() / max(1, m.sum())
                worst = max(worst, share)
            ok = worst <= lim
            bad += 0 if ok else 1
            print('FLICKER %-28s worst %.4f %s' % (mf[5:-5] + ':' + name, worst, '' if ok else '  <-- FLICKER'), flush=True)
    print('FLICKER CLIPS FAILED', bad)


if __name__ == '__main__':
    main()
