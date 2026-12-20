"""Box-filter downscale of PNG frames by an integer factor (supersampling test).

    blender --background --python tool/blender/ss_down.py -- <in dir> <out dir> <factor>
"""
import os
import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
src, dst, k = a[0], a[1], int(a[2])
os.makedirs(dst, exist_ok=True)
for f in sorted(os.listdir(src)):
    if not f.endswith('.png'):
        continue
    im = bpy.data.images.load(os.path.join(src, f))
    w, h = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(im)
    px[..., :3] *= px[..., 3:4]                                   # premultiply so transparent edges do not bleed
    px = px.reshape(h // k, k, w // k, k, 4).mean(axis=(1, 3))
    px[..., :3] /= np.maximum(px[..., 3:4], 1e-6)
    out = bpy.data.images.new('o', w // k, h // k, alpha=True)
    out.pixels = px.ravel().tolist()
    out.filepath_raw = os.path.join(dst, f)
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)
