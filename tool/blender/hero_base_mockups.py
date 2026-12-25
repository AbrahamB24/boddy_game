"""Ten proposals for the hero's bare base figure, same voxel kit and camera as the wizard.

    "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --python tool/blender/hero_base_mockups.py -- --out docs/mockups/hero_base [--only 1,2] [--samples 48]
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

PAL = dict(skin='#f0c8a0', skin2='#e0a888', cheek='#ffb8a0', wood='#c99a62', wood2='#a87a44', mouth='#b4604a')


def face(b, c, r, er=.07, az=27, el=6, nose=.05, cheeks=True, mouth=True):
    b.eyes(c, r, er, az, el)
    if nose:
        b.E(c[0] + r[0] * .97, 0, c[2] - r[2] * .12, nose, nose, nose, 'skin2')
    if cheeks:
        for sg in (-1, 1):
            b.E(c[0] + r[0] * .84, sg * r[1] * .52, c[2] - r[2] * .30, .05, .04, .03, 'cheek')
    if mouth:
        b.E(c[0] + r[0] * .93, 0, c[2] - r[2] * .50, .018, .05, .014, 'mouth')


def limbs(b, hip_z, hip_y, leg_r, foot, shoulder, arm_r, arm_len, hand_r, reach=.10, m='skin'):
    """Legs with feet, arms hanging a little forward. foot = (rx, ry, rz)."""
    for sg in (-1, 1):
        b.L((0, sg * hip_y, hip_z), (.01, sg * hip_y, foot[2] * .9), leg_r, leg_r * .9, m)
        b.E(.06, sg * hip_y, foot[2], *foot, m)
        sx, sy, sz = shoulder
        ex, ey, ez = sx + reach, sy + sg * .0 + (.07 * sg), sz - arm_len
        b.L((sx, sg * sy, sz), (ex, sg * (sy + .07), ez), arm_r, arm_r * .85, m)
        b.E(ex, sg * (sy + .07), ez, hand_r, hand_r, hand_r, m)
        b.E(sx, sg * sy, sz, arm_r * 1.15, arm_r * 1.15, arm_r * 1.15, m)


def p01_chibi(b):
    """Classic chibi: big head, short body — the wizard's proportions."""
    b.E(0, 0, .50, .23, .21, .26, 'skin')
    h, r = (.03, 0, .94), (.30, .29, .28)
    b.E(*h, *r, 'skin'); face(b, h, r, .075)
    for sg in (-1, 1):
        b.E(.0, sg * .29, .94, .05, .04, .07, 'skin2')
    limbs(b, .30, .10, .085, (.13, .09, .05), (.0, .24, .62), .062, .26, .075)


def p02_tall(b):
    """Slim adult, six heads tall: the most 'real' person."""
    b.E(0, 0, 1.06, .17, .17, .32, 'skin'); b.E(0, 0, .78, .17, .16, .10, 'skin')
    h, r = (.02, 0, 1.58), (.17, .16, .20)
    b.E(*h, *r, 'skin'); face(b, h, r, .045, nose=.03, cheeks=False)
    b.L((0, 0, 1.30), (0, 0, 1.42), .06, .06, 'skin')
    for sg in (-1, 1):
        b.E(.0, sg * .16, 1.58, .03, .025, .045, 'skin2')
    limbs(b, .80, .08, .075, (.14, .065, .04), (.0, .22, 1.30), .05, .56, .055, reach=.10)


def p03_dwarf(b):
    """Stocky and broad: short thick limbs, big hands, a big nose."""
    b.E(0, 0, .46, .31, .29, .27, 'skin')
    h, r = (.04, 0, .84), (.27, .28, .25)
    b.E(*h, *r, 'skin'); face(b, h, r, .065, nose=.085)
    for sg in (-1, 1):
        b.E(.0, sg * .28, .84, .05, .04, .065, 'skin2')
    limbs(b, .26, .13, .115, (.16, .12, .06), (.0, .33, .60), .09, .30, .105, reach=.08)


def p04_potato(b):
    """One egg of a body, head sunk into it, tiny stub limbs: very cute, very simple."""
    b.E(0, 0, .46, .34, .32, .46, 'skin')
    h, r = (.07, 0, .90), (.27, .27, .24)
    b.E(*h, *r, 'skin'); face(b, h, r, .07, nose=.04)
    for sg in (-1, 1):
        b.L((0, sg * .30, .62), (.12, sg * .40, .44), .06, .05, 'skin')
        b.E(.13, sg * .41, .43, .07, .07, .07, 'skin')
        b.E(.08, sg * .14, .04, .13, .10, .05, 'skin')


def p05_doll(b):
    """Doll: a head nearly as big as everything else, thin limbs."""
    b.E(0, 0, .40, .16, .15, .20, 'skin')
    h, r = (.02, 0, .98), (.40, .38, .37)
    b.E(*h, *r, 'skin'); face(b, h, r, .095, nose=.05)
    for sg in (-1, 1):
        b.E(.0, sg * .38, .98, .06, .045, .09, 'skin2')
    limbs(b, .24, .08, .05, (.10, .06, .04), (.0, .18, .50), .04, .24, .052, reach=.07)


def p06_hero(b):
    """Heroic: broad chest, narrow waist, long legs, strong arms — the 'serious' one."""
    b.E(0, 0, 1.00, .26, .26, .24, 'skin'); b.E(0, 0, .78, .19, .18, .12, 'skin')
    h, r = (.03, 0, 1.40), (.20, .19, .22)
    b.E(*h, *r, 'skin'); face(b, h, r, .05, nose=.035, cheeks=False)
    b.L((0, 0, 1.18), (0, 0, 1.26), .07, .07, 'skin')
    for sg in (-1, 1):
        b.E(.0, sg * .19, 1.40, .035, .03, .05, 'skin2')
    limbs(b, .78, .09, .09, (.15, .075, .045), (.0, .30, 1.12), .075, .48, .075, reach=.09)


def p07_gnome(b):
    """Pear: small legs, a big belly, small head, a big pointed nose."""
    b.E(0, 0, .36, .30, .28, .34, 'skin')
    h, r = (.05, 0, .80), (.25, .24, .23)
    b.E(*h, *r, 'skin'); face(b, h, r, .06, nose=.0)
    b.E(.28, 0, .76, .08, .06, .065, 'skin2'); b.E(.34, 0, .74, .045, .045, .04, 'skin2')
    for sg in (-1, 1):
        b.E(.0, sg * .24, .80, .05, .04, .06, 'skin2')
    limbs(b, .20, .12, .09, (.14, .10, .05), (.0, .26, .54), .065, .22, .08, reach=.12)


def p08_elf(b):
    """Slender with long pointed ears and a slightly bigger head: graceful."""
    b.E(0, 0, 1.00, .16, .15, .30, 'skin'); b.E(0, 0, .74, .16, .15, .10, 'skin')
    h, r = (.02, 0, 1.52), (.19, .17, .21)
    b.E(*h, *r, 'skin'); face(b, h, r, .05, nose=.03, cheeks=False)
    b.L((0, 0, 1.24), (0, 0, 1.36), .055, .055, 'skin')
    for sg in (-1, 1):
        b.L((.0, sg * .16, 1.54), (-.06, sg * .40, 1.70), .04, .012, 'skin2')
    limbs(b, .75, .075, .07, (.14, .06, .04), (.0, .21, 1.24), .048, .54, .05, reach=.08)


def p09_kid(b):
    """Child, four heads tall: rounder than the adults, longer legs than the chibi."""
    b.E(0, 0, .70, .19, .18, .22, 'skin')
    h, r = (.03, 0, 1.12), (.26, .25, .25)
    b.E(*h, *r, 'skin'); face(b, h, r, .07, nose=.04)
    for sg in (-1, 1):
        b.E(.0, sg * .25, 1.12, .045, .035, .065, 'skin2')
    limbs(b, .46, .09, .07, (.12, .075, .045), (.0, .21, .84), .053, .36, .065, reach=.09)


def p10_mannequin(b):
    """Wooden artist's mannequin: ball joints, no skin at all — the cleanest to dress."""
    w, w2 = 'wood', 'wood2'
    b.E(0, 0, .52, .20, .17, .24, w)
    b.E(0, 0, .28, .17, .15, .09, w2)
    h, r = (.02, 0, .96), (.25, .23, .26)
    b.E(*h, *r, w)
    b.eyes(h, r, .06, 27, 4)
    b.E(0, 0, .74, .08, .08, .06, w2)
    for sg in (-1, 1):
        b.E(0, sg * .24, .66, .075, .075, .075, w2)
        b.L((0, sg * .24, .66), (.05, sg * .29, .46), .06, .055, w)
        b.E(.05, sg * .29, .46, .06, .06, .06, w2)
        b.L((.05, sg * .29, .46), (.12, sg * .31, .28), .055, .05, w)
        b.E(.13, sg * .31, .26, .065, .065, .065, w)
        b.E(0, sg * .09, .24, .075, .075, .075, w2)
        b.L((0, sg * .09, .24), (.02, sg * .09, .12), .07, .06, w)
        b.E(.02, sg * .09, .12, .065, .065, .065, w2)
        b.E(.08, sg * .09, .05, .13, .085, .05, w)


BASES = [
    ('01', 'Chibi klassisch', p01_chibi), ('02', 'Schlank, erwachsen', p02_tall),
    ('03', 'Zwerg, gedrungen', p03_dwarf), ('04', 'Kartoffel', p04_potato),
    ('05', 'Puppe, Riesenkopf', p05_doll), ('06', 'Held, breite Brust', p06_hero),
    ('07', 'Birne mit Nase', p07_gnome), ('08', 'Elf, schlank', p08_elf),
    ('09', 'Kind, vier Köpfe', p09_kid), ('10', 'Holzpuppe', p10_mannequin),
]

W, H = 320, 480


def render(key, fn, out, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    b = cm.B(PAL)
    fn(b)
    tw.voxelise(b.objs)
    K.lighting(sky=0.85, sun=5.5)
    K.rim_light(Vector((-0.6, 0.5, 0.7)))
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    co = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(co)
    ctr = Vector((0.0, 0.0, 0.80))
    co.location = ctr + Vector((5.2, -4.0, 2.8))
    co.rotation_euler = (ctr - co.location).to_track_quat('-Z', 'Y').to_euler()
    cam.ortho_scale = 2.15
    sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.exposure = 0.3
    K.render(os.path.join(out, f'base_{key}.png'))


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=48)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    only = [n for n in a.only.split(',') if n]
    for key, _name, fn in BASES:
        if only and key not in only and key.lstrip('0') not in only:
            continue
        render(key, fn, a.out, a.samples)


if __name__ == '__main__':
    main()
