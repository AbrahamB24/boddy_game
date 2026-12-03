"""One neutral egg in the monsters' voxel style. Shell is near-white so the app can tint it per type
(multiply). Spots/band are slightly darker, base shaded, so the tint keeps structure.

    blender --background --python tool/blender/egg.py -- --out docs/renders/egg [--samples 48] [--size 480]
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import griffin as g  # noqa: E402
import phoenix as ph  # noqa: E402
import phoenix3 as p3  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

V = Vector
SE = g.SE
PAL = dict(shell='#f4f1ea', shell2='#e6e1d6', spot='#cfc6b2', spot2='#bdb29a', base='#d8d2c4', cap='#fbf9f4',
           dark='#2e2540', white='#ffffff')


# the app's CreatureElement colours (creature_enums.dart): one egg per type
TYPES = dict(fire='#E25822', ice='#8ED8F0', plant='#3BAE78', lightning='#6C63FF', water='#018ABE',
             stone='#9B8365', light='#E9B44C', shadow='#6B5B95', neutral='#8B95A5')


def _mix(h, to, t):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(round((v + (to - v) * t) * 255) for v in c)


def type_pal(col):
    """Shell = the type colour lifted towards white; speckles = deeper tones of the same hue."""
    return dict(shell=_mix(col, 1, .42), shell2=_mix(col, 1, .36), spot=_mix(col, 0, .22), spot2=_mix(col, 0, .38),
                base=_mix(col, 1, .30), cap=_mix(col, 1, .60), dark='#2e2540', white='#ffffff')


K_SC = 1.7


def prof(t):
    """Egg radius at height t in 0..1 (fat low, narrow top)."""
    u = 2 * t - 1
    return max(0.0, 1 - u * u) ** 0.40 * (1 - 0.10 * u) * 0.52


def surf(a, t):
    r = prof(t) * K_SC
    return V((math.cos(a) * r, math.sin(a) * r, (0.04 + t * 0.92) * K_SC * 1.65))


def build(b):
    """One smooth lathe shell; the speckles are only a different colour on its faces (nothing sits on top)."""
    import bmesh
    import random
    rnd = random.Random(11)
    spots = []                                           # (centre point, radius)
    for r, cnt in ((.17, 8), (.10, 14), (.05, 34)):
        for _ in range(cnt):
            for _try in range(200):
                c = surf(rnd.uniform(0, 6.283), rnd.uniform(.2, .8))
                if all((c - c2).length > (r + r2) * 1.45 for c2, r2 in spots):
                    spots.append((c, r))
                    break
    NA, NT = 220, 150
    bm = bmesh.new()
    ring = []
    for i in range(NT + 1):
        t = .003 + .994 * i / NT
        ring.append([bm.verts.new(surf(2 * math.pi * j / NA, t)) for j in range(NA)])
    bm.verts.ensure_lookup_table()
    mats = ['shell', 'spot', 'spot2']
    for i in range(NT):
        for j in range(NA):
            fv = [ring[i][j], ring[i][(j + 1) % NA], ring[i + 1][(j + 1) % NA], ring[i + 1][j]]
            f = bm.faces.new(fv)
            c = sum((v.co for v in fv), V()) / 4
            f.material_index = 0
            for k, (sc_, r) in enumerate(spots):
                # wobbly edge so the blots are organic, not perfect discs
                w = 1 + .12 * math.sin(2.3 * math.atan2(c.y - sc_.y, c.x - sc_.x) + k * 1.7)
                if (c - sc_).length < r * w:
                    f.material_index = 1 + (k % 2)
                    break
    for cap in (ring[0], ring[NT]):
        f = bm.faces.new(cap if cap is ring[NT] else cap[::-1])
        f.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = K._mesh('egg_shell', bm)
    for m in mats:
        ob.data.materials.append(b.M[m])
    ob['grp'] = 'egg'
    b.objs.append(ob)


def render(out, samples, size, name='egg', pal=PAL):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    b = ph.P(pal, 1.0)
    build(b)
    ob = tw.voxelise(b.objs)
    K.lighting(sky=0.9, sun=4.5)
    K.rim_light(Vector((-0.6, 0.5, 0.7)))
    sc = bpy.context.scene
    corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    c = sum(corners, Vector()) / 8
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    ortho = 2.05 * max((q - c).length for q in corners)
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    co = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(co)
    co.location = c + p3.VIEWS['q'] * Vector((1, 1, .35))
    co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
    cam.ortho_scale = ortho * .85
    sc.camera = co
    K.render(os.path.join(out, name + '.png'))


def ship(png, name, px=320):
    """Crop to the egg, pad square, write assets/images/icons/<name>.webp."""
    import numpy as np
    root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    img = bpy.data.images.load(os.path.abspath(png))
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    ys, xs = np.where(a[..., 3] > 0.02)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    side = int(max(y1 - y0, x1 - x0) * 1.06)
    out = np.zeros((side, side, 4), np.float32)
    oy, ox = (side - (y1 - y0)) // 2, (side - (x1 - x0)) // 2
    out[oy:oy + y1 - y0, ox:ox + x1 - x0] = a[y0:y1, x0:x1]
    im = bpy.data.images.new('egg_out', side, side, alpha=True)
    im.pixels = out.ravel()
    im.scale(px, px)
    sc = bpy.context.scene
    sc.view_settings.view_transform = 'Standard'
    st = sc.render.image_settings
    st.file_format, st.color_mode, st.quality = 'WEBP', 'RGBA', 90
    dst = os.path.join(root, 'assets', 'images', 'icons', name + '.webp')
    im.save_render(dst, scene=sc)
    print('shipped', dst)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=48)
    ap.add_argument('--size', type=int, default=480)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    for el, col in TYPES.items():
        render(a.out, a.samples, a.size, 'egg_' + el, type_pal(col))
        ship(os.path.join(a.out, 'egg_' + el + '.png'), 'egg_' + el)


if __name__ == '__main__':
    main()
