"""Fit the lion mane to the sheet: visual hull from the sheet's side + front silhouettes.

    blender --background --python tool/blender/shadowcat_mane_fit.py -- <sheet jpg> <out json>

Calibration: the model (built WITHOUT mane/sparks) gives the world x extent and z = 0 ground; the sheet side silhouette
gives the pixel extent -> one uniform scale. The front view scale follows from the shared crest-top-to-paw height.
Output: points (x, y, z) in the model's PRE-lift coordinates where mane plates should start (inside side purple silhouette
AND inside the front silhouette), minus the head volume.
"""
import json
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shadowcat as sc  # noqa: E402
import phoenix as ph  # noqa: E402

LIFT = sc.LIFT
SIDE = (690, 520, 1050, 742)
FRONT = (135, 520, 300, 742)


def load(p):
    im = bpy.data.images.load(p)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    return a[..., :3] * 255


def masks(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lum = rgb.max(axis=2)
    notgreen = (b > g + 4) | (r > g + 6)
    sil = notgreen & ((lum < 100) | (b > 165))
    purple = (b > 150) & (r > 90) & (g < b - 40)
    return sil, purple


def ext(m):
    ys, xs = np.nonzero(m)
    x0, x1 = np.percentile(xs, (0.3, 99.7))
    y0, y1 = np.percentile(ys, (0.3, 99.7))
    return x0, x1, y0, y1


def model_extent():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc.NO_MANE = True
    b = ph.P(dict(sc.BASE), 1.0)
    sc.stage2(b)
    bpy.context.view_layer.update()
    xs = []
    for o in b.objs:
        for c in o.bound_box:
            v = o.matrix_world @ __import__('mathutils').Vector(c)
            xs.append((v.x, v.z))
    xs = np.array(xs)
    return xs[:, 0].min(), xs[:, 0].max()


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    sheet, out = argv[0], argv[1]
    rgb = load(sheet)
    x0, y0, x1, y1 = SIDE
    sil_s, pur_s = masks(rgb[y0:y1, x0:x1])
    f0, g0, f1, g1 = FRONT
    sil_f, pur_f = masks(rgb[g0:g1, f0:f1])
    sx0, sx1, sy0, sy1 = ext(sil_s)
    dx0, dx1, _, _ = ext(sil_s & ~pur_s)               # dark body only: tail end .. nose
    fx0, fx1, fy0, fy1 = ext(sil_f)
    xmin, xmax = model_extent()
    s_side = (sx1 - sx0) / (xmax - xmin)
    s_front = s_side * ((fy1 - fy0) / (sy1 - sy0))
    pxc = (fx0 + fx1) / 2
    print('sheet side sil', sx0, sx1, sy0, sy1, 'dark', dx0, dx1, 'front', fx0, fx1, fy0, fy1)
    print('model x', xmin, xmax, 'scale side', s_side, 'front', s_front)

    def side_ok(x, z):
        px = sx0 + (x - xmin) * s_side
        py = sy1 - (z) * s_side
        i, j = int(round(py)), int(round(px))
        return 0 <= i < pur_s.shape[0] and 0 <= j < pur_s.shape[1] and bool(nonlocal_ps[i, j])

    def front_ok(y, z):
        px = pxc + y * s_front
        py = fy1 - z * s_front
        i, j = int(round(py)), int(round(px))
        return 0 <= i < sil_f.shape[0] and 0 <= j < sil_f.shape[1] and bool(nonlocal_sf[i, j])

    pts = []
    rng = np.random.default_rng(7)
    step = .04
    from numpy import ones
    k = 5                                                # dilate the sheet masks a little: thin hull -> solid mane
    def dil(m):
        o = m.copy()
        for dy in range(-k, k + 1):
            for dx in range(-k, k + 1):
                o |= np.roll(np.roll(m, dy, 0), dx, 1)
        return o
    nonlocal_ps = dil(pur_s)
    nonlocal_sf = dil(sil_f)
    for z in np.arange(.80, 2.0, step):
        for x in np.arange(-.60, 1.15, step):
            if not side_ok(x, z):
                continue
            for y in np.arange(-.46, .47, step):
                if not front_ok(y, z):
                    continue
                zp = z - LIFT
                # head volume (pre-lift: centre (.80, 0, 1.28), half sizes ~ .27 x .29 x .23 + muzzle)
                if x > .52 and abs(y) < .33 and 1.02 < zp < 1.54:
                    continue
                pts.append((round(float(x + rng.uniform(-.02, .02)), 3), round(float(y + rng.uniform(-.02, .02)), 3), round(float(zp + rng.uniform(-.015, .015)), 3)))
    print('points', len(pts), 'purple side px', int(pur_s.sum()), 'sil front px', int(sil_f.sum()))
    import collections
    cz = collections.Counter(round(p[2] + LIFT, 1) for p in pts)
    print(sorted(cz.items()))
    zs = [p[2] for p in pts]
    xs = [p[0] for p in pts]
    print('z', min(zs), max(zs), 'x', min(xs), max(xs))
    json.dump(pts, open(out, 'w'))


main()
