"""Side-by-side crop of three consecutive frames, nearest-neighbour upscaled (flicker forensics).

    blender --background --python tool/blender/crop_trip.py -- <dir> <prefix> <count> <frame i> <x0> <y0> <w> <h> <zoom> <out.png>
"""
import os
import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
d, pre, n, i = a[0], a[1], int(a[2]), int(a[3])
x0, y0, w, h, z = map(int, a[4:9])
out = a[9]
tiles = []
for j in (i - 1, i, i + 1):
    im = bpy.data.images.load(os.path.join(d, '%s_%.4f.png' % (pre, (j % n) / n)))
    W, H = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1]
    bpy.data.images.remove(im)
    t = px[y0:y0 + h, x0:x0 + w, :3]
    t = np.kron(t, np.ones((z, z, 1), dtype=np.float32))
    tiles.append(np.pad(t, ((0, 0), (0, 6), (0, 0)), constant_values=1))
row = np.concatenate(tiles, axis=1)
o = bpy.data.images.new('o', row.shape[1], row.shape[0], alpha=True)
o.pixels = np.dstack([row, np.ones(row.shape[:2], dtype=np.float32)])[::-1].ravel().tolist()
o.filepath_raw = out
o.file_format = 'PNG'
o.save()
