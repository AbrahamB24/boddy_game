"""Flicker finder for a LOOP of separate PNG frames (the still/mockup renders), with a where-is-it heat grid.

    blender --background --python tool/blender/flicker_frames.py -- <dir> <prefix> <count> [--thr 0.10]

Frames are <dir>/<prefix>_<i/count with 4 decimals>.png, i = 0..count-1, treated as a loop. Same rule as flicker_check.py:
a pixel flickers when its luminance lies outside [min, max] of its two neighbours in time by more than thr, it is opaque
inside the silhouette in all three frames and ISOLATED (at most one of its 8 neighbours also jumps).
Prints the share per frame and the hottest 8x8 grid cells (x, y in image fractions) so a hot spot such as the neck can be located.
"""
import os
import sys

import bpy
import numpy as np


def load(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    return a


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    d, prefix, n = argv[0], argv[1], int(argv[2])
    thr = float(argv[argv.index('--thr') + 1]) if '--thr' in argv else .10
    fr = [load(os.path.join(d, '%s_%.4f.png' % (prefix, i / n))) for i in range(n)]
    lum = [.2126 * f[..., 0] + .7152 * f[..., 1] + .0722 * f[..., 2] for f in fr]
    al = [f[..., 3] > .98 for f in fr]
    h, w = lum[0].shape
    heat = np.zeros((8, 8))
    shares = []
    isos = []
    for i in range(n):
        a, b, c = lum[(i - 1) % n], lum[i], lum[(i + 1) % n]
        lo, hi = np.minimum(a, c), np.maximum(a, c)
        jump = (b < lo - thr) | (b > hi + thr)
        op = al[i] & al[(i - 1) % n] & al[(i + 1) % n]
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                op &= np.roll(np.roll(al[i], dy, 0), dx, 1)
        jump &= op
        cnt = np.zeros_like(jump, dtype=np.int32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy or dx:
                    cnt += np.roll(np.roll(jump, dy, 0), dx, 1)
        iso = jump & (cnt <= 1)
        shares.append(100.0 * iso.sum() / max(1, op.sum()))
        isos.append(iso)
        ys, xs = np.nonzero(iso)
        for y, x in zip(ys, xs):
            heat[min(7, y * 8 // h), min(7, x * 8 // w)] += 1
    print('FLICKER %s share per frame (%%): max %.2f mean %.2f' % (prefix, max(shares), sum(shares) / n))
    order = np.dstack(np.unravel_index(np.argsort(-heat.ravel()), heat.shape))[0][:4]
    print('HOT cells (x%%, y%%, count):', [(int(c * 12.5), int(r * 12.5), int(heat[r, c])) for r, c in order])
    print('PER FRAME', ' '.join('%d:%.2f' % (i, v) for i, v in enumerate(shares)))
    print('WORST frame', int(np.argmax(shares)))
    if '--map' in argv:                                        # worst frame with the flickering pixels painted magenta, 4x
        k = int(np.argmax(shares))
        img = fr[k][..., :3].copy()
        img[isos[k]] = (1, 0, 1)
        img = np.kron(img, np.ones((4, 4, 1), dtype=np.float32))
        out = bpy.data.images.new('m', img.shape[1], img.shape[0], alpha=True)
        rgba = np.dstack([img, np.ones(img.shape[:2], dtype=np.float32)])[::-1]
        out.pixels = rgba.ravel().tolist()
        out.filepath_raw = os.path.join(d, 'flicker_map.png')
        out.file_format = 'PNG'
        out.save()


main()
