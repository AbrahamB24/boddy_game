"""Crop the same region from several PNGs and put them side by side (nearest-neighbour upscaled).

    blender --background --python tool/blender/side_by_side.py -- <out.png> <x0> <y0> <w> <h> <zoom> <a.png> <b.png> ...
"""
import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
out = a[0]
x0, y0, w, h, z = map(int, a[1:6])
tiles = []
for p in a[6:]:
    im = bpy.data.images.load(p)
    W, H = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1]
    bpy.data.images.remove(im)
    t = px[y0:y0 + h, x0:x0 + w]
    t = t[..., :3] * t[..., 3:4]
    t = np.kron(t, np.ones((z, z, 1), dtype=np.float32))
    tiles.append(np.pad(t, ((0, 0), (0, 8), (0, 0)), constant_values=1))
row = np.concatenate(tiles, axis=1)
o = bpy.data.images.new('o', row.shape[1], row.shape[0], alpha=True)
o.pixels = np.dstack([row, np.ones(row.shape[:2], dtype=np.float32)])[::-1].ravel().tolist()
o.filepath_raw = out
o.file_format = 'PNG'
o.save()
