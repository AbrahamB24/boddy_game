"""STRICT proportion overlay: sheet (red) vs render (cyan), overlap grey. Both normalised by figure HEIGHT, bottoms aligned, centred on the bbox centre (no free scale search,
so proportion errors stay visible). Prints width/height ratios. ABSOLUTE paths.

    blender --background --python tool/blender/owlplant_ov.py -- <render dir> <out.png> [stages 0,1,2] [views front,q,side,back]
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
CW, CH, HH = 640, 440, 400


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    return np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1], w, h


def place(m, align_left=False):
    ys, xs = np.where(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    c = m[y0:y1, x0:x1]
    sc = HH / c.shape[0]
    nh, nw = HH, max(1, int(c.shape[1] * sc))
    yi = (np.arange(nh) / sc).astype(int).clip(0, c.shape[0] - 1)
    xi = (np.arange(nw) / sc).astype(int).clip(0, c.shape[1] - 1)
    r = c[yi][:, xi]
    cv = np.zeros((CH, CW), bool)
    oy = CH - 10 - nh
    ox = 10 if align_left else (CW - nw) // 2
    cv[oy:oy + nh, ox:min(CW, ox + nw)] = r[:, :CW - ox]
    return cv, c.shape[1] / c.shape[0]


sheet, W, Hs = load(SHEET)
sheet *= 255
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
        rend, rw, rh = load(os.path.join(rdir, 'owlplant_s%d_%s.png' % (st, v)))
        b = rend[:, :, 3] > .5
        if v == 'side':
            b = b[:, ::-1]
        left = v in ('side', 'q')
        A, ra = place(a, left)
        B, rb = place(b, left)
        i = (A & B).sum() / max(1, (A | B).sum())
        print('stage %d %-5s w/h sheet %.2f mine %.2f  IoU %.3f' % (st, v, ra, rb, i))
        img = np.zeros((CH, CW, 3), np.uint8) + 30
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
