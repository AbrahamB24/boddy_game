"""Contact sheet of baked jelly clips: blender --background --python tool/blender/jelly_anim_sheet.py -- <anim dir> <out.png>
One row per stage (s0, s1, s2): 5 idle frames + 4 attack frames + 1 hurt frame."""
import json
import os
import sys

import bpy
import numpy as np

root, out = [os.path.abspath(x) for x in sys.argv[sys.argv.index('--') + 1:][:2]]
rows = []
for s in (0, 1, 2):
    d = os.path.join(root, 's%d' % s)
    meta = json.load(open(os.path.join(d, 'meta_front.json')))
    cols, fw, fh = meta['cols'], meta['frame_w'], meta['frame_h']
    tiles = []
    for clip, picks in (('idle', (0, 12, 24, 36, 48)), ('attack', (3, 7, 9, 13)), ('hurt', (3,))):
        info = meta['anims'][clip]
        n = info['frames'] if isinstance(info, dict) else info[0]
        im = bpy.data.images.load(os.path.join(d, 'front_%s.webp' % clip))
        w, h = im.size
        a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
        k = w / (cols * fw)
        cw, ch = int(round(fw * k)), int(round(fh * k))
        for p in picks:
            r, c = divmod(min(p, n - 1), cols)
            t = a[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
            bg = np.ones_like(t[..., :3]) * .96
            al = t[..., 3:4]
            tiles.append(t[..., :3] * al + bg * (1 - al))
        bpy.data.images.remove(im)
    h0 = min(t.shape[0] for t in tiles)
    w0 = min(t.shape[1] for t in tiles)
    rows.append(np.concatenate([t[:h0, :w0] for t in tiles], axis=1))
W = min(r.shape[1] for r in rows)
sheet = np.concatenate([r[:, :W] for r in rows], axis=0)
H, Wd = sheet.shape[:2]
img = bpy.data.images.new('sheet', Wd, Hd := H, alpha=False)
rgba = np.concatenate([sheet, np.ones((H, Wd, 1), np.float32)], axis=2)[::-1]
img.pixels = rgba.ravel().tolist()
img.filepath_raw = os.path.abspath(out)
img.file_format = 'PNG'
img.save()
print('wrote', out, Wd, H)
