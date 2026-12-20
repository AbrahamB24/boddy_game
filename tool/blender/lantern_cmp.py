"""Sheet-vs-render comparison for the lantern golem: side-by-side (cmp), silhouette overlay (ov) and IoU per tile.

    blender --background --python tool/blender/lantern_cmp.py -- <render dir> <out prefix> [stages 0,1,2] [views front,q,side,back] [H 220]
    -> <prefix>_cmp.png  (sheet | render, same height)   <prefix>_ov.png (red = sheet only, green = render only, yellow = both)
       <prefix>_iou.txt  (IoU per stage/view, shift-optimised +-8 px)
ABSOLUTE paths. The side view of the render is mirrored (sheet golem looks left).
"""
import os
import sys

import bpy
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]
rdir, outp = args[0], args[1]
stages = [int(s) for s in (args[2] if len(args) > 2 else '0,1,2').split(',')]
views = (args[3] if len(args) > 3 else 'front,q,side,back').split(',')
H = int(args[4]) if len(args) > 4 else 220
HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, '..', '..', 'docs', 'reference', 'lantern_sheet.jpg')
BANDS = {0: (45, 232), 1: (284, 482), 2: (522, 728)}
COLS = {'front': (30, 300), 'q': (395, 655), 'side': (745, 965), 'back': (1045, 1295)}
FLIP = {'side': True}


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    return np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1], w, h


def fit(im, hh, interp_nearest=True):
    sc = hh / im.shape[0]
    nh, nw = hh, max(1, int(im.shape[1] * sc))
    yi = (np.arange(nh) / sc).astype(int).clip(0, im.shape[0] - 1)
    xi = (np.arange(nw) / sc).astype(int).clip(0, im.shape[1] - 1)
    return im[yi][:, xi]


def sheet_tile(st, v):
    y0, y1 = BANDS[st]
    x0, x1 = COLS[v]
    reg = sheet[y0:y1, x0:x1, :3] * 255
    mx, mn = reg.max(axis=2), reg.min(axis=2)
    lum = reg @ np.array([.3, .59, .11])
    m = ((mx - mn) > 30) | (lum > 72)
    # drop isolated noise: keep rows/cols with >=2 px
    ys, xs = np.where(m)
    a = reg[ys.min():ys.max() + 1, xs.min():xs.max() + 1] / 255
    am = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return a, am


def render_tile(st, v):
    rp = os.path.join(rdir, 'lantern_s%d_%s.png' % (st, v))
    rend, rw, rh = load(rp)
    al = rend[:, :, 3] > .5
    ys, xs = np.where(al)
    r = rend[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if FLIP.get(v):
        r = r[:, ::-1]
    return r[..., :3], r[..., 3] > .5


def iou_shift(A, B):
    """A, B bool masks of equal height, widths differ. Pad to common canvas, try shifts."""
    w = max(A.shape[1], B.shape[1]) + 24
    def canvas(M):
        c = np.zeros((M.shape[0], w), bool)
        x = (w - M.shape[1]) // 2
        c[:, x:x + M.shape[1]] = M
        return c
    a, b = canvas(A), canvas(B)
    best = (0, 0, 0)
    for dy in range(-6, 7, 2):
        for dx in range(-8, 9, 2):
            bb = np.roll(np.roll(b, dx, axis=1), dy, axis=0)
            i = (a & bb).sum() / max(1, (a | bb).sum())
            if i > best[0]:
                best = (i, dx, dy)
    i, dx, dy = best
    bb = np.roll(np.roll(b, dx, axis=1), dy, axis=0)
    return i, a, bb


sheet, W, Hs = load(SHEET)
rows_cmp, rows_ov, lines = [], [], []
for st in stages:
    rc, ro = [], []
    for v in views:
        a, am = sheet_tile(st, v)
        r, rm = render_tile(st, v)
        A = fit(np.where(am[..., None], a, .16), H)
        Am = fit(am, H)
        B = fit(np.where(rm[..., None], r, .16), H)
        Bm = fit(rm, H)
        i, ca, cb = iou_shift(Am, Bm)
        lines.append('s%d %-5s IoU %.3f (shift %d,%d)  sheetAR %.2f renderAR %.2f' % (st + 1, v, i, 0, 0, Am.shape[1] / H, Bm.shape[1] / H))
        pad = np.full((H, 8, 3), .1)
        rc += [A, pad, B, np.full((H, 20, 3), .1)]
        ov = np.full((H, ca.shape[1], 3), .1)
        ov[ca & ~cb] = (.9, .15, .15)
        ov[cb & ~ca] = (.15, .85, .2)
        ov[ca & cb] = (.9, .85, .2)
        ro += [ov, np.full((H, 20, 3), .1)]
    rows_cmp.append(np.concatenate(rc, axis=1))
    rows_ov.append(np.concatenate(ro, axis=1))


def save(rows, path):
    mw = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 6), (0, mw - r.shape[1]), (0, 0)), constant_values=.1) for r in rows]
    out = np.concatenate(rows, axis=0)
    im = bpy.data.images.new(os.path.basename(path), out.shape[1], out.shape[0])
    buf = np.ones((out.shape[0], out.shape[1], 4), np.float32)
    buf[:, :, :3] = out[::-1]
    im.pixels = buf.ravel().tolist()
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()


save(rows_cmp, outp + '_cmp.png')
save(rows_ov, outp + '_ov.png')
open(outp + '_iou.txt', 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
