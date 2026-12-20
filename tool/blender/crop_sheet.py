"""Three consecutive frames of a baked sheet, cropped and nearest-neighbour upscaled side by side.

    blender --background --python tool/blender/crop_sheet.py -- <sheet.webp> <frames> <i> <x0> <y0> <w> <h> <zoom> <out.png> [cols 8] [fw 560] [fh 448]
"""
import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
path, n, i = a[0], int(a[1]), int(a[2])
x0, y0, w, h, z = map(int, a[3:8])
out = a[8]
cols, fw, fh = (int(a[9]), int(a[10]), int(a[11])) if len(a) > 11 else (8, 560, 448)
im = bpy.data.images.load(path)
W, H = im.size
px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1]
tiles = []
for j in (i - 1, i, i + 1):
    j %= n
    x, y = (j % cols) * fw, (j // cols) * fh
    t = px[y + y0:y + y0 + h, x + x0:x + x0 + w]
    t = t[..., :3] * t[..., 3:4]
    t = np.kron(t, np.ones((z, z, 1), dtype=np.float32))
    tiles.append(np.pad(t, ((0, 0), (0, 6), (0, 0)), constant_values=1))
row = np.concatenate(tiles, axis=1)
o = bpy.data.images.new('o', row.shape[1], row.shape[0], alpha=True)
o.pixels = np.dstack([row, np.ones(row.shape[:2], dtype=np.float32)])[::-1].ravel().tolist()
o.filepath_raw = out
o.file_format = 'PNG'
o.save()
