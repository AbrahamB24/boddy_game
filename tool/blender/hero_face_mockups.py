"""10 face variants for the hero (pear base, no mouth), real 3D render in the game's look.

    "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --python tool/blender/hero_face_mockups.py -- \
        --out docs/mockups/hero_face [--only 1,2] [--samples 48]

Each variant = the bare head + torso in real skin colour, brown hair, a blue tunic top and a face built from
voxel ellipsoids sitting ON the head surface (hero_layers._hs). Nothing is layered, so occlusion is real.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cute_monsters as cm  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
import hero_layers as H  # noqa: E402

SKIN = dict(tint='#f0c19a', tint2='#dca97f', tint3='#bf8a62')
HAIR = dict(tint='#7a4a26', tint2='#5e3719', tint3='#3f2410')
COAT = dict(tint='#3f6bc4', tint2='#34569c', tint3='#27427a')
EXTRA = dict(amber=('#e09a2a',), green=('#2c8a4c',), blue=('#2a6fd0',), lid='#dca97f')


def pal(d):
    p = dict(H.PAL)
    p.update(d)
    p.update(EXTRA)
    return p


hs = H._hs
HEAD, HR = H.HEAD, H.HR
EZ = HEAD[2] - HR[2] * .02


def on(b, y, z, rx, ry, rz, m, push=0.0, tilt=None):
    """An ellipsoid lying on the head surface at (y, z), pressed in a little."""
    b.E(hs(y, z) - rx + .012 + push, y, z, rx, ry, rz, m, tilt)


def cheeks(b):
    for sg in (-1, 1):
        yc, zc = sg * .175, EZ - .095
        b.E(hs(yc, zc) - .035 + .008, yc, zc, .035, .04, .032, 'cheek')


def v1(b):  # current: phoenix, light patch on the outer side
    k = 1.05
    for sg in (-1, 1):
        on(b, sg * HR[1] * .68, EZ + .005, .030, .062 * k, .070 * k, 'eyewhite')
        on(b, sg * HR[1] * .47, EZ, .036 * k, .072 * k, .080 * k, 'dark')
        b.E(hs(sg * (HR[1] * .47 - .018 * k), EZ + .05 * k) + .006, sg * (HR[1] * .47 - .018 * k), EZ + .05 * k,
            .016 * k, .016 * k, .016 * k, 'white')
    cheeks(b)


def v2(b):  # big round glossy eyes, wide apart, no patch
    for sg in (-1, 1):
        y = sg * .11
        on(b, y * 1.5, EZ, .04, .095, .105, 'dark')
        b.E(hs(sg * .125, EZ + .06) + .004, sg * .125, EZ + .06, .02, .02, .02, 'white')
    cheeks(b)


def v3(b):  # tall narrow ovals, close together, friendly
    for sg in (-1, 1):
        on(b, sg * .095, EZ, .034, .050, .105, 'dark')
        b.E(hs(sg * .088, EZ + .06) + .004, sg * .088, EZ + .06, .016, .016, .016, 'white')
    cheeks(b)


def v4(b):  # classic cartoon: white eyeball, dark iris looking at you, one highlight
    for sg in (-1, 1):
        on(b, sg * .12, EZ, .032, .082, .095, 'ivory')
        on(b, sg * .115, EZ - .005, .040, .056, .068, 'dark', push=.012)
        b.E(hs(sg * .105, EZ + .035) + .014, sg * .105, EZ + .035, .014, .014, .014, 'white')
    cheeks(b)


def v5(b):  # small simple dots, far apart, big blush
    for sg in (-1, 1):
        on(b, sg * .15, EZ, .030, .048, .052, 'dark')
        b.E(hs(sg * .145, EZ + .028) + .006, sg * .145, EZ + .028, .012, .012, .012, 'white')
        yc, zc = sg * .19, EZ - .085
        b.E(hs(yc, zc) - .04 + .008, yc, zc, .04, .052, .038, 'cheek')


def v6(b):  # sleepy: big dark eye with a heavy skin lid over its top third
    for sg in (-1, 1):
        on(b, sg * .12, EZ, .036, .085, .085, 'dark')
        b.E(hs(sg * .12, EZ + .05) + .008, sg * .12, EZ + .05, .044, .095, .045, 'tint')
        b.E(hs(sg * .108, EZ - .012) + .010, sg * .108, EZ - .012, .014, .014, .014, 'white')
    cheeks(b)


def v7(b):  # determined: slanted dark eyes, tilted inward
    for sg in (-1, 1):
        on(b, sg * .115, EZ, .036, .078, .066, 'dark', tilt=(sg * .5, 0, 0))
        b.E(hs(sg * .105, EZ + .028) + .006, sg * .105, EZ + .028, .014, .014, .014, 'white')
    cheeks(b)


def v8(b):  # amber iris ring: big eye, amber iris, dark pupil, one highlight
    for sg in (-1, 1):
        y = sg * .115
        on(b, y, EZ, .030, .092, .098, 'ivory')
        on(b, y, EZ, .040, .070, .076, 'amber', push=.010)
        on(b, y, EZ, .048, .040, .044, 'dark', push=.020)
        b.E(hs(sg * .104, EZ + .03) + .022, sg * .104, EZ + .03, .014, .014, .014, 'white')
    cheeks(b)


def v9(b):  # happy closed arcs: ^ ^
    for sg in (-1, 1):
        pts = []
        for k in range(7):
            t = k / 6
            y = sg * (.075 + .095 * t)
            z = EZ + .02 + .06 * math.sin(math.pi * t)
            pts.append((hs(y, z) + .004, y, z, .016))
        b.chain(pts, 'dark')
    cheeks(b)


def v10(b):  # phoenix inner patch + huge eye: tall egg, light patch on the inner side, highlight upper outer
    for sg in (-1, 1):
        on(b, sg * .062, EZ + .01, .028, .040, .085, 'eyewhite')
        on(b, sg * .125, EZ, .040, .068, .098, 'dark')
        b.E(hs(sg * .138, EZ + .05) + .008, sg * .138, EZ + .05, .018, .018, .018, 'white')
    cheeks(b)


VARIANTS = [v1, v2, v3, v4, v5, v6, v7, v8, v9, v10]
NAMES = ['1 aktuell (Phoenix)', '2 gross rund', '3 hoch oval', '4 Cartoon-Augapfel', '5 Punktaugen',
         '6 muede', '7 entschlossen', '8 Amber-Iris', '9 froehlich ^ ^', '10 grosses Ei']

W = Hh = 520


def build(fn):
    b = cm.B(pal(SKIN))
    H.skin(b)
    t = cm.B(pal(COAT))
    t.E(0, 0, .43, .315, .295, .24, 'tint'); t.E(0, 0, .55, .245, .235, .11, 'tint')
    for sg in (-1, 1):
        H.arm(t, sg, 'tint', upto='elbow', r=.088)
    h = cm.B(pal(HAIR))
    H.hair(h, 1)
    f = cm.B(pal(SKIN))
    fn(f)
    tw.voxelise(b.objs + t.objs + h.objs + f.objs)


def render(i, out, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    build(VARIANTS[i - 1])
    K.lighting(sky=0.85, sun=5.5)
    K.rim_light(Vector((-0.6, 0.5, 0.7)))
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    co = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(co)
    ctr = Vector((0.05, 0, 0.80))
    co.location = ctr + Vector((5.2, -4.0, 2.8))
    co.rotation_euler = (ctr - co.location).to_track_quat('-Z', 'Y').to_euler()
    cam.ortho_scale = 0.95
    sc.camera = co
    sc.render.resolution_x = sc.render.resolution_y = W
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.exposure = 0.3
    K.render(os.path.join(out, 'face_%02d.png' % i))


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=48)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    ids = [int(x) for x in a.only.split(',') if x] or list(range(1, 11))
    for i in ids:
        render(i, a.out, a.samples)


if __name__ == '__main__':
    main()
