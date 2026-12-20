"""Single-frame pops in a baked sheet: how far frame i is from the mean of its two neighbours, relative to how far the
neighbours are from each other (a smooth motion gives ~0.5, a one-frame pop gives >> 1).

    blender --background --python tool/blender/sheet_pop.py -- <sheet.webp> <frames> <loop 0|1> [cols 8] [fw 560] [fh 448]
"""
import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
path, n, loop = a[0], int(a[1]), int(a[2])
cols, fw, fh = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (8, 560, 448)
im = bpy.data.images.load(path)
W, H = im.size
px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1]
fr = []
for i in range(n):
    x, y = (i % cols) * fw, (i // cols) * fh
    t = px[y:y + fh, x:x + fw]
    fr.append(t[..., :3] * t[..., 3:4])
rows = []
for i in range(n):
    if not loop and i in (0, n - 1):
        continue
    p, c, q = fr[(i - 1) % n], fr[i], fr[(i + 1) % n]
    mid = (p + q) / 2
    pop = np.abs(c - mid).mean()
    span = np.abs(p - q).mean() + 1e-5
    rows.append((pop, pop / span, i))
rows.sort(reverse=True)
print('POP top:', ' '.join('%d:%.4f(x%.1f)' % (i, p, r) for p, r, i in rows[:8]))
