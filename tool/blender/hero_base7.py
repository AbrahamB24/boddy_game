"""Hero base figure, proposal 7 (pear + big nose), worked out, in four views.

    "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --python tool/blender/hero_base7.py -- --out docs/mockups/hero_base7 [--samples 48]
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

PAL = dict(skin='#f0c8a0', skin2='#e2aa88', skin3='#d49878', cheek='#ffb4a0', mouth='#843a34', nail='#f7dcc4')

HEAD = (.05, 0, .82)
HR = (.27, .26, .24)


def hand(b, p, side, curl=.0):
    """Palm, four finger bumps, a thumb: readable at voxel size, relaxed and open."""
    x, y, z = p
    b.E(x, y, z, .062, .058, .07, 'skin')
    for k, dy in enumerate((-.032, -.011, .011, .032)):
        b.E(x + .012, y + side * 0.0 + dy, z - .075 - (.006 if k in (1, 2) else 0), .019, .017, .045, 'skin')
    b.E(x + .045, y - side * .05, z - .015, .022, .02, .04, 'skin', (0, .6, 0))     # thumb


def foot(b, x, y):
    b.E(x + .07, y, .045, .135, .095, .048, 'skin')
    for k, dy in enumerate((-.055, -.018, .018, .055)):
        b.E(x + .185, y + dy, .033, .03, .027, .026, 'skin2')                      # toes


def build(b):
    # pear body: big belly low, narrower chest above
    b.E(0, 0, .33, .30, .28, .30, 'skin')
    b.E(.05, 0, .27, .27, .26, .20, 'skin')
    b.E(0, 0, .57, .23, .22, .15, 'skin')
    b.E(.28, 0, .27, .025, .03, .025, 'skin3')                                      # belly button
    # stubby legs and feet
    for sg in (-1, 1):
        b.L((0, sg * .115, .22), (.01, sg * .12, .06), .105, .09, 'skin')
        foot(b, .0, sg * .125)
    # arms: shoulder -> elbow -> wrist, hanging a little away from the body
    for sg in (-1, 1):
        b.E(0, sg * .25, .60, .095, .09, .09, 'skin')
        b.L((0, sg * .25, .60), (.04, sg * .335, .47), .075, .065, 'skin')
        b.E(.04, sg * .335, .47, .068, .066, .066, 'skin')
        b.L((.04, sg * .335, .47), (.11, sg * .37, .35), .062, .052, 'skin')
        hand(b, (.115, sg * .37, .33), sg)
    # head
    b.E(*HEAD, *HR, 'skin')
    b.E(.19, 0, .70, .13, .21, .10, 'skin')                                         # soft jaw
    for sg in (-1, 1):
        b.E(.21, sg * .15, .75, .09, .085, .075, 'skin')                            # round cheeks
        b.E(.245, sg * .165, .715, .05, .04, .032, 'cheek')
    # ears: human-sized with a small point
    for sg in (-1, 1):
        b.E(.03, sg * .255, .83, .05, .05, .085, 'skin')
        b.L((.02, sg * .27, .86), (-.02, sg * .335, .94), .06, .02, 'skin')
        b.E(.015, sg * .30, .84, .028, .018, .05, 'skin2')                              # inner ear
    # nose: bulb + tip + nostrils
    b.E(.285, 0, .75, .075, .062, .060, 'skin')
    b.E(.335, 0, .74, .045, .045, .042, 'skin2')
    for sg in (-1, 1):
        b.E(.365, sg * .018, .725, .010, .012, .010, 'skin3')
    # eyes: big, round, set low and wide apart = cute (one glint each)
    b.eyes(HEAD, HR, .082, 33, -4)
    for sg in (-1, 1):
        a = math.radians(33)
        bx = HEAD[0] + HR[0] * .93 * math.cos(a)
        by = sg * HR[1] * .93 * math.sin(a)
        b.E(bx - .005, by, .935, .022, .05, .013, 'skin2', (-sg * .30, 0, 0))   # tiny friendly brows
    # no mouth (user 2026-12-22): the big eyes and cheeks carry the face


VIEWS = {
    'a_dreiviertel': Vector((5.2, -4.0, 2.8)),
    'b_vorn': Vector((6.6, 0.0, 2.6)),
    'c_seite': Vector((0.0, -6.6, 2.6)),
    'd_hinten': Vector((-5.2, 4.0, 2.8)),
    'e_gesicht_vorn': Vector((6.6, 0.0, 0.55)),
    'f_gesicht_34': Vector((5.2, -4.0, 0.9)),
}
CLOSE = {'e_gesicht_vorn': (0.0, 0.0, 0.76), 'f_gesicht_34': (0.0, 0.0, 0.76)}
W, H = 320, 420


def render(view, out, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    b = cm.B(PAL)
    build(b)
    tw.voxelise(b.objs)
    K.lighting(sky=0.85, sun=5.5)
    K.rim_light(Vector((-0.6, 0.5, 0.7)))
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    co = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(co)
    ctr = Vector(CLOSE.get(view, (0.0, 0.0, 0.52)))
    co.location = ctr + VIEWS[view]
    co.rotation_euler = (ctr - co.location).to_track_quat('-Z', 'Y').to_euler()
    cam.ortho_scale = 0.78 if view in CLOSE else 1.45
    sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = (400, 400) if view in CLOSE else (W, H)
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.exposure = 0.3
    K.render(os.path.join(out, f'base7_{view}.png'))


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=48)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    for v in VIEWS:
        render(v, a.out, a.samples)


if __name__ == '__main__':
    main()
