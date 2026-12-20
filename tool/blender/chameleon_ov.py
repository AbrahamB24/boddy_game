"""Chameleon silhouette overlay: sheet (red) vs render (cyan), overlap grey. Rows = stages, cols = front/side.

    blender --background --python tool/blender/tiger_ov.py -- <render dir> <out.png> [stages 0,1,2] [views front,side]
"""
import os
import sys

import bpy
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]
rdir, outp = args[0], args[1]
stages = [int(s) for s in (args[2] if len(args) > 2 else '0,1,2').split(',')]
views = (args[3] if len(args) > 3 else 'front,side').split(',')
HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, '..', '..', 'docs', 'reference', 'chameleon_sheet.jpg')
BANDS = {0: (45, 205), 1: (262, 465), 2: (505, 725)}
COLS = {'front': (55, 290), 'q': (375, 650), 'side': (680, 1050), 'back': (1090, 1335)}
S = 400


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    return np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1] * 255.0, w, h


sheet, W, H = load(SHEET)


def bbox(m):
    ys, xs = np.where(m)
    return ys.min(), ys.max() + 1, xs.min(), xs.max() + 1


def fit(m):
    """Mask cropped to bbox, pasted into SxS canvas scaled to fit, bottom-centre aligned. Returns canvas, scale."""
    y0, y1, x0, x1 = bbox(m)
    c = m[y0:y1, x0:x1]
    sc = (S - 20) / max(c.shape)
    nh, nw = int(c.shape[0] * sc), int(c.shape[1] * sc)
    yi = (np.arange(nh) / sc).astype(int).clip(0, c.shape[0] - 1)
    xi = (np.arange(nw) / sc).astype(int).clip(0, c.shape[1] - 1)
    r = c[yi][:, xi]
    cv = np.zeros((S, S), bool)
    oy, ox = S - 10 - nh, (S - nw) // 2
    cv[oy:oy + nh, ox:ox + nw] = r
    return cv


def shift_scale(m, sc, dx, dy):
    """Scale mask m (SxS) about its bottom-centre by sc, then shift by dx, dy."""
    yy, xx = np.mgrid[0:S, 0:S]
    cx, cy = S / 2, S - 10
    sx = ((xx - dx - cx) / sc + cx).round().astype(int)
    sy = ((yy - dy - cy) / sc + cy).round().astype(int)
    ok = (sx >= 0) & (sx < S) & (sy >= 0) & (sy < S)
    out = np.zeros((S, S), bool)
    out[ok] = m[sy[ok], sx[ok]]
    return out


def best_align(A, B):
    """Search scale/shift of B that maximises IoU with A (coarse on a 4x downsample, then refined)."""
    best = (-1, 1, 0, 0)
    As = A[::4, ::4]
    for sc in np.arange(.6, 1.5, .05):
        for dx in range(-80, 81, 8):
            for dy in range(-80, 81, 8):
                m = shift_scale_small(B, sc, dx, dy)
                i = (As & m).sum() / max(1, (As | m).sum())
                if i > best[0]:
                    best = (i, sc, dx, dy)
    print('IoU %.3f scale %.2f dx %d dy %d' % best)
    return shift_scale(B, best[1], best[2], best[3])


def shift_scale_small(B, sc, dx, dy):
    n = S // 4
    yy, xx = np.mgrid[0:n, 0:n]
    cx, cy = n / 2, n - 2.5
    sx = ((xx - dx / 4 - cx) / sc + cx).round().astype(int)
    sy = ((yy - dy / 4 - cy) / sc + cy).round().astype(int)
    ok = (sx >= 0) & (sx < n) & (sy >= 0) & (sy < n)
    out = np.zeros((n, n), bool)
    out[ok] = B[::4, ::4][sy[ok], sx[ok]]
    return out


rows = []
for st in stages:
    row = []
    for v in views:
        y0, y1 = BANDS[st]
        x0, x1 = COLS[v]
        reg = sheet[y0:y1, x0:x1, :3]
        mx, mn = reg.max(axis=2), reg.min(axis=2)
        lum = reg @ np.array([.3, .59, .11])
        a = ((mx - mn) > 38) | (lum > 110)
        rp = os.path.join(rdir, 'chameleon_s%d_%s.png' % (st, v))
        if not os.path.exists(rp):
            row.append(np.zeros((S, S, 3), np.uint8))
            continue
        rend, rw, rh = load(rp)
        b = rend[:, :, 3] > 128
        if v in ('side', 'q') and st < 2:
            b = b[:, ::-1]
        A = fit(a)
        B0 = fit(b)
        B = best_align(A, B0)
        img = np.zeros((S, S, 3), np.uint8) + 30
        img[A & B] = (150, 150, 150)
        img[A & ~B] = (230, 60, 60)
        img[~A & B] = (60, 200, 230)
        row.append(img)
    rows.append(np.concatenate(row, axis=1))
out = np.concatenate(rows, axis=0)
im = bpy.data.images.new('ov', out.shape[1], out.shape[0])
buf = np.ones((out.shape[0], out.shape[1], 4), np.float32)
buf[:, :, :3] = out[::-1] / 255.0
im.pixels = buf.ravel().tolist()
im.filepath_raw = outp
im.file_format = 'PNG'
im.save()
print('wrote', outp)
