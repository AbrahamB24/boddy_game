"""Quantitative turtle check: silhouette + colour-class IoU of each render against the matching sheet crop (see griffin_measure.py).

    blender --background --python tool/blender/turtle_measure.py -- <render dir> <sheet png> [stages] [out png]

Each view is cut to its bbox and scaled to height H, centred on the bbox middle, bottom aligned. Overlay: red = sheet only, green = render only, grey = both.
Side views face left in the sheet, the render faces right -> mirrored here. Colour classes: green (skin/moss/fern), brown (shell/bark/skin of the tortoise is olive -> 'olive').
"""
import os
import sys

import bpy
import numpy as np

H = 220
X = [(15, 225), (275, 490), (530, 775), (805, 1015)]
Y = [(30, 155), (215, 342), (378, 548)]
VIEWS = ('front', 'q', 'side', 'back')


def load(p):
    im = bpy.data.images.load(p)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    return a


def classes(rgb, mask):
    r, g, b = rgb[..., 0] * 255, rgb[..., 1] * 255, rgb[..., 2] * 255
    green = mask & (g > r + 14) & (g > b + 24)
    brown = mask & ~green & (r > g + 6) & (r > b + 18)
    return green, brown


def norm(mask, cls):
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return None
    x0, x1 = (int(v) for v in np.percentile(xs, (0.15, 99.85)))
    y0, y1 = (int(v) for v in np.percentile(ys, (0.15, 99.85)))
    x1, y1 = x1 + 1, y1 + 1
    keep = np.zeros_like(mask)
    keep[y0:y1, x0:x1] = True
    mask = mask & keep
    cls = [c & keep for c in cls]
    hh = y1 - y0
    k = H / hh
    W = 3 * H
    out = np.zeros((len(cls) + 1, H, W), bool)
    cx = (x0 + x1) / 2
    oy, ox = np.mgrid[0:H, 0:W]
    sy = (y0 + (oy + .5) / k).astype(int)
    sx = (cx + (ox - W / 2 + .5) / k).astype(int)
    ok = (sy >= 0) & (sy < mask.shape[0]) & (sx >= 0) & (sx < mask.shape[1])
    syc, sxc = np.clip(sy, 0, mask.shape[0] - 1), np.clip(sx, 0, mask.shape[1] - 1)
    for i, m in enumerate([mask] + list(cls)):
        out[i] = m[syc, sxc] & ok
    return out, (x1 - x0) / hh


def iou(a, b):
    u = (a | b).sum()
    return (a & b).sum() / u if u else 1.0


def fill_holes(m):
    flood = np.zeros_like(m)
    flood[0, :], flood[-1, :], flood[:, 0], flood[:, -1] = True, True, True, True
    flood &= ~m
    for _ in range(400):
        n = flood.copy()
        n[1:] |= flood[:-1]
        n[:-1] |= flood[1:]
        n[:, 1:] |= flood[:, :-1]
        n[:, :-1] |= flood[:, 1:]
        n &= ~m
        if (n == flood).all():
            break
        flood = n
    return ~flood


def sheet_mask(rgb):
    """Foreground = anything that differs from the flat dark-grey background (46.5); dark olive/brown pixels count too."""
    d = np.abs(rgb * 255 - 46.5).max(axis=2)
    m = d > 9
    out = np.zeros_like(m)
    for (x0, x1) in X:
        for (y0, y1) in Y:
            out[y0:y1, x0:x1] = fill_holes(m[y0:y1, x0:x1])
    out[368:392, 0:95] = False
    out[8:30, 0:95] = False
    out[190:215, 0:95] = False
    return out


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    d, sheet = argv[0], argv[1]
    stages = [int(s) for s in (argv[2] if len(argv) > 2 else '0,1,2').split(',')]
    outp = argv[3] if len(argv) > 3 else os.path.join(d, 'measure.png')
    sh = load(sheet)
    rgb = sh[..., :3]
    lum = rgb.max(axis=2) * 255
    sat = (rgb.max(axis=2) - rgb.min(axis=2)) * 255
    smask_all = sheet_mask(rgb)
    tiles, tot = [], []
    for st in stages:
        row = []
        for vi, v in enumerate(VIEWS):
            x0, x1 = X[vi]
            y0, y1 = Y[st]
            m = smask_all[y0:y1, x0:x1].copy()
            c = rgb[y0:y1, x0:x1]
            cm_ = m.copy()
            if st == 2:                        # skin of stage 3 is no longer measured against the olive sheet skin: colour classes only on the upper (shell) part
                cm_[int(cm_.shape[0] * .62):] = False
            refn = norm(m, classes(c, cm_))
            rg, rb = classes(c, cm_)
            f = os.path.join(d, 'turtle_s%d_%s.png' % (st, v))
            if not os.path.exists(f) or refn is None:
                row.append(None)
                continue
            r = load(f)
            if v == 'side':
                r = r[:, ::-1]
            rm = r[..., 3] > .5
            rcm = rm.copy()
            if st == 2 and rm.any():
                ys_ = np.nonzero(rm)[0]
                rcm[int(ys_.min() + (ys_.max() - ys_.min()) * .62):] = False
            rn = norm(rm, classes(r[..., :3], rcm))
            qg, qb = classes(r[..., :3], rcm)
            mc = lambda a, k: ('#%02x%02x%02x' % tuple(int(x * 255) for x in a[k].mean(axis=0))) if k.sum() > 20 else '-'
            print('   COL green ref %s ren %s | brown ref %s ren %s' % (mc(c, rg), mc(r[..., :3], qg), mc(c, rb), mc(r[..., :3], qb)))
            (A, ar), (B, br) = refn, rn
            ious = [iou(A[i], B[i]) for i in range(3)]
            score = .6 * ious[0] + .2 * ious[1] + .2 * ious[2]
            tot.append(score)
            print('S%d %-5s aspect ref %.2f ren %.2f | IoU sil %.2f green %.2f brown %.2f | score %.2f' % (st, v, ar, br, *ious, score))
            img = np.zeros((H, 3 * H, 4), np.float32)
            img[..., 3] = 1
            both, ro, rn_ = A[0] & B[0], A[0] & ~B[0], B[0] & ~A[0]
            img[both] = (.55, .55, .55, 1)
            img[ro] = (.9, .15, .15, 1)
            img[rn_] = (.15, .85, .2, 1)
            row.append(img)
        tiles.append(row)
    if tot:
        print('MEAN SCORE %.3f' % (sum(tot) / len(tot)))
    th, tw_ = H, 3 * H
    grid = np.zeros((th * len(tiles), tw_ * 4, 4), np.float32)
    grid[..., 3] = 1
    for i, row in enumerate(tiles):
        for j, t in enumerate(row):
            if t is not None:
                grid[i * th:(i + 1) * th, j * tw_:(j + 1) * tw_] = t
    im = bpy.data.images.new('m', grid.shape[1], grid.shape[0])
    im.pixels[:] = grid[::-1].ravel()
    im.filepath_raw = outp
    im.file_format = 'PNG'
    im.save()


if __name__ == '__main__':
    main()
