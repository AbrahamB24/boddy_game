"""Side-by-side proportion check: sheet figure (left) vs my render (right), both cropped to the figure and scaled to the same HEIGHT.

    blender --background --python tool/blender/owlplant_cmp.py -- <render dir> <out.png> [stages 0] [views front,q,side,back]   (ABSOLUTE paths)
"""
import os
import sys

import bpy
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]
rdir, outp = args[0], args[1]
stages = [int(s) for s in (args[2] if len(args) > 2 else '0').split(',')]
views = (args[3] if len(args) > 3 else 'front,q,side,back').split(',')
HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, '..', '..', 'docs', 'reference', 'owl_plant_sheet.png')
BANDS = {0: (50, 232), 1: (288, 482), 2: (518, 728)}
COLS = {'front': (30, 312), 'q': (395, 655), 'side': (715, 1015), 'back': (1030, 1320)}
H = 330


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    return np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1], w, h


sheet, W, Hs = load(SHEET)
tiles = []
for st in stages:
    row = []
    for v in views:
        y0, y1 = BANDS[st]
        x0, x1 = COLS[v]
        reg = sheet[y0:y1, x0:x1, :3] * 255
        mx, mn = reg.max(axis=2), reg.min(axis=2)
        lum = reg @ np.array([.3, .59, .11])
        m = ((mx - mn) > 38) | (lum > 110)
        ys, xs = np.where(m)
        a = reg[ys.min():ys.max() + 1, xs.min():xs.max() + 1] / 255
        am = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        sh = np.where(am[..., None], a, .16)
        rp = os.path.join(rdir, 'owlplant_s%d_%s.png' % (st, v))
        rend, rw, rh = load(rp)
        al = rend[:, :, 3] > .5
        ys, xs = np.where(al)
        r = rend[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        if v == 'side':
            r = r[:, ::-1]
        rr = np.where((r[..., 3:4] > .5), r[..., :3], .16)

        def fit(im):
            sc = H / im.shape[0]
            nh, nw = H, max(1, int(im.shape[1] * sc))
            yi = (np.arange(nh) / sc).astype(int).clip(0, im.shape[0] - 1)
            xi = (np.arange(nw) / sc).astype(int).clip(0, im.shape[1] - 1)
            return im[yi][:, xi]

        A, B = fit(sh), fit(rr)
        pad = np.full((H, 8, 3), .1)
        row += [A, pad, B, np.full((H, 24, 3), .1)]
    tiles.append(row)
rows = []
for row in tiles:
    rows.append(np.concatenate(row, axis=1))
mw = max(r.shape[1] for r in rows)
rows = [np.pad(r, ((0, 6), (0, mw - r.shape[1]), (0, 0)), constant_values=.1) for r in rows]
out = np.concatenate(rows, axis=0)
im = bpy.data.images.new('cmp', out.shape[1], out.shape[0])
buf = np.ones((out.shape[0], out.shape[1], 4), np.float32)
buf[:, :, :3] = out[::-1]
im.pixels = buf.ravel().tolist()
im.filepath_raw = outp
im.file_format = 'PNG'
im.save()
print('wrote', outp)
