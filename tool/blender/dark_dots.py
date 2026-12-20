"""Where do single-frame DARK (or bright) blobs appear in baked sheets (any size, not only isolated pixels)?

    blender --background --python tool/blender/dark_dots.py -- <dir with meta_*.json> [--thr 0.08] [--only front]
Per clip: the frames with the most pixels that are darker than BOTH temporal neighbours by more than thr, and where.
"""
import json
import os
import sys

import bpy
import numpy as np


def frames_of(path, n, cols, fw, fh):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    k = w / (cols * fw)
    cw, ch = int(round(fw * k)), int(round(fh * k))
    return [a[(i // cols) * ch:(i // cols + 1) * ch, (i % cols) * cw:(i % cols + 1) * cw] for i in range(n)]


def interior(alpha):
    o = alpha > .98
    m = o.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            m &= np.roll(np.roll(o, dy, 0), dx, 1)
    return m


argv = sys.argv[sys.argv.index('--') + 1:]
d = os.path.abspath(argv[0])
thr = float(argv[argv.index('--thr') + 1]) if '--thr' in argv else .08
only = argv[argv.index('--only') + 1] if '--only' in argv else ''
for mf in sorted(f for f in os.listdir(d) if f.startswith('meta_') and f.endswith('.json')):
    if only and only not in mf:
        continue
    meta = json.load(open(os.path.join(d, mf)))
    cols, fw, fh = meta['cols'], meta['frame_w'], meta['frame_h']
    groups = meta['anims']
    if meta.get('view') == 'map':
        continue
    for name, an in groups.items():
        n = an['frames']
        fr = frames_of(os.path.join(d, an['sheet']), n, cols, fw, fh)
        lum = [f[..., 0] * .3 + f[..., 1] * .59 + f[..., 2] * .11 for f in fr]
        rows = []
        for i in range(n):
            if not an.get('loop') and i in (0, n - 1):
                continue
            p, q = (i - 1) % n, (i + 1) % n
            m = interior(fr[i][..., 3]) & interior(fr[p][..., 3]) & interior(fr[q][..., 3])
            dk = m & (lum[i] < np.minimum(lum[p], lum[q]) - thr)
            if dk.sum():
                ys, xs = np.nonzero(dk)
                rows.append((int(dk.sum()), i, int(xs.mean()), int(ys.mean())))
        rows.sort(reverse=True)
        print('DARK %-6s %-8s' % (mf[5:-5], name), ' '.join('f%d:%dpx@(%d,%d)' % (i, c, x, y) for c, i, x, y in rows[:6]), flush=True)
