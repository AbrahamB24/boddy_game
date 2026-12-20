"""Per-frame mean colour of a baked sheet (global brightness jumps between single frames).

    blender --background --python tool/blender/sheet_lum.py -- <sheet.webp> <frames> [cols 8] [fw 560] [fh 448]
"""
import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
path, n = a[0], int(a[1])
cols, fw, fh = (int(a[2]), int(a[3]), int(a[4])) if len(a) > 4 else (8, 560, 448)
im = bpy.data.images.load(path)
W, H = im.size
px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1]
out = []
for i in range(n):
    x, y = (i % cols) * fw, (i // cols) * fh
    t = px[y:y + fh, x:x + fw]
    m = t[..., 3] > .98
    out.append(t[..., :3][m].mean(axis=0).sum() / 3 if m.any() else 0)
print('LUM', ' '.join('%d:%.4f' % (i, v) for i, v in enumerate(out)))
d = np.diff(out)
print('STEP', ' '.join('%d:%+.4f' % (i + 1, v) for i, v in enumerate(d)))
