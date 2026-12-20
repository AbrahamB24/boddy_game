"""Fire tiger starter line (3 stages): flame cub -> blaze tiger -> saber inferno tiger. From docs/reference/tiger_sheet.jpg, voxel style.

    blender --background --python tool/blender/tiger.py -- --out docs/renders/monsters/tiger_v1 [--stages 0,1,2] [--views front,q,side,back]

Axes: x forward (head), y sideways, z up. Eyes = phoenix recipe (owl.eyes). Orange fur, dark-red stripes (flush colour bumps, like the
deer spots), cream belly/muzzle/paws, flames licking from head, shoulders, back and tail tip. Stage 3: saber fangs, flame mane, big tail flame.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import griffin as g  # noqa: E402
import owl as ow  # noqa: E402
import phoenix as ph  # noqa: E402
import phoenix3 as p3  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

V = Vector
SE = g.SE


import random


def flame(b, p, lean, h, w, wig=1.0, side=(0, 1, 0), rot=0.0, dirv=None, flat=.6, tall=1.0):
    """Wavy flame tongue: a chain of flattened spheres curving from base p, lean = horizontal lean direction (x,y),
    base pale yellow -> orange -> red-orange tip (sheet look)."""
    p = V(p)
    sd = V(side)
    ln = V((lean[0], lean[1], 0))
    n = max(9, int(7 + h * 14))
    if dirv is not None:
        D = V(dirv).normalized()
        sd = D.cross(V((0, 0, 1)))
        sd = sd.normalized() if sd.length > .05 else V((0, 1, 0))
    for i in range(n + 1):
        t = i / n
        if dirv is not None:
            q = p + D * h * t + V((0, 0, 1)) * h * .3 * t * t + sd * math.sin(t * 6.0 + rot) * w * .9 * wig * t
        else:
            q = p + V((0, 0, 1)) * h * t + ln * h * (t ** 1.7) + sd * math.sin(t * 6.0 + rot) * w * .9 * wig * t
        r = w * .85 * (1 - t) ** .9 * (1 + .2 * math.sin(t * 9 + rot))
        m = 'flame' if t < .8 else 'flame4'                                                          # orange shell, red-orange tip
        rr = max(r, .01)
        b.E(q.x, q.y, q.z, rr, max(r * flat, .01), max(r * tall, .012), m)
        if 0 < t < .62 and rr > .02:                                                                 # yellow core showing on both faces
            core = 'flame3' if t < .25 else 'flame2'
            for fs in (-1, 1):
                b.E(q.x, q.y + fs * r * flat * .75, q.z, rr * .58, max(r * flat * .45, .008), max(r * tall * .62, .01), core)


def fl(b, p, dirh, h, w, a0=0.0, curl=1.0, s=.5, flat=.72, rot=0.0, core=True, hook=1.0, branch=True):
    """Natural flame tongue: strong S-wave in the vertical plane through dirh, tip hooks over, uneven width (bulges),
    slight sideways drift, and a small side lick branching off. Orange shell, yellow core on both faces."""
    if os.environ.get('TIGER_NOFIRE'):
        return
    q = V(p)
    dh = V((dirh[0], dirh[1], 0))
    dh = dh.normalized() if dh.length > .01 else V((-1, 0, 0))
    ax = abs(dh.y) > abs(dh.x)                                                                       # which axis is the thin one
    sdv = dh.cross(V((0, 0, 1)))
    n = max(10, int(h * 24))
    if branch:
        h, w, s, hook = h * 1.1, w * 1.0, s * 1.5, hook * 1.2                                          # taller, slimmer, wavier
    bt = int(n * .42)
    for i in range(n + 1):
        t = i / n
        a = a0 + curl * t ** 1.3 + s * math.sin(t * 5.2 + rot) + .45 * s * t * math.sin(t * 10.5 + rot * 2) + hook * 1.1 * t ** 4
        if i:
            step = (V((0, 0, 1)) * math.cos(a) + dh * math.sin(a)) * (h / n)
            q = q + step + sdv * (math.cos(t * 4.0 + rot) * w * .09 * t)
        r = max(w * (1 - t) ** .82 * (1 + .24 * math.sin(t * 7.3 + rot)) * (1 + .18 * math.sin(t * 17 + rot * 3) * t), .012)
        m = 'flame' if t < .76 else 'flame4'
        rx, ry = (r, r * flat) if not ax else (r * flat, r)
        b.E(q.x, q.y, q.z, rx, ry, r * 1.05, m)
        if core and .03 < t < .64 and r > .022:
            cm = 'flame3' if t < .3 else 'flame2'
            for fs in (-1, 1):
                ox, oy = (0, fs * r * flat * .78) if not ax else (fs * r * flat * .78, 0)
                cx, cy = (r * .62, r * flat * .42) if not ax else (r * flat * .42, r * .62)
                b.E(q.x + ox, q.y + oy, q.z, cx, cy, r * .66, cm)
        if branch and i == bt and h > .5:                                                           # small side lick
            sgn = 1 if int(rot * 3) % 2 == 0 else -1
            fl(b, (q.x, q.y, q.z), (dh.x, dh.y), h * .42, w * .5, a0=a + .85 * sgn, curl=-1.1 * sgn, s=.3, flat=flat,
               rot=rot + 1.7, core=False, hook=.6, branch=False)


def band(b, a, c, r, m='stripe'):
    """Dark ring segment round a limb/tail between points a and c (radius a bit over the limb's)."""
    b.L(a, c, r, r, m, seg=8)


def limb(b, pts, rs, mat='fur', rings=0, ring_mat='stripe', rng=None):
    """Tube through pts with radii rs; optional dark rings."""
    for i in range(len(pts) - 1):
        b.L(pts[i], pts[i + 1], rs[i], rs[i + 1], mat, seg=8)
    for j in range(rings):
        u = (j + .6) / rings
        i = min(len(pts) - 2, int(u * (len(pts) - 1)))
        f = u * (len(pts) - 1) - i
        pa = V(pts[i]).lerp(V(pts[i + 1]), f)
        d = (V(pts[i + 1]) - V(pts[i])).normalized()
        r = rs[i] * (1 - f) + rs[i + 1] * f
        band(b, tuple(pa - d * .012), tuple(pa + d * .012), r * 1.06, ring_mat)


def torso_stripes(b, rng, xs, z0, ry, rz, st):
    b.grp = 'body'
    for x0 in xs:
        for sg in (-1, 1):
            lean = rng.uniform(.04, .1)
            lo = rng.uniform(-.55, -.3)
            hi = rng.uniform(.85, 1.15)
            n = 8
            for j in range(n):
                t = lo + (hi - lo) * j / (n - 1)
                x = x0 - lean * (t - lo) + (.012 if sg > 0 else 0) + rng.uniform(-.006, .006)
                wdt = .013 * (1.0 + .6 * math.sin(math.pi * j / (n - 1)))
                b.E(x, sg * ry * math.cos(t) * .95, z0 + rz * math.sin(t) * .95, wdt, .02, .034, 'stripe')


def head(b, c, k, st):
    """c = skull centre, k = head scale (absolute). Round tiger head, big round ears with pink inside, big eyes, cream muzzle."""
    b.grp = 'head'
    E = b.E
    x, y, z = c
    SE(b, x, 0, z, .135 * k, .125 * k, .104 * k, 'head', e=.8)
    cw = .62 if st == 0 else 1.0                                                                    # cub: slimmer cheeks (user 2026-12-07: face too wide)
    for sg in (-1, 1):                                                                              # cheek fluff (wide, low)
        SE(b, x + .015 * k, sg * .095 * k * cw, z - .04 * k, .09 * k, .06 * k * (.8 if st == 0 else 1.0), .07 * k, 'head', e=.8)
        E(x + .05 * k, sg * .125 * k * cw, z - .065 * k, .05 * k, .03 * k * cw, .035 * k, 'cheek')
    SE(b, x + .095 * k, 0, z - .05 * k, .07 * k, .08 * k, .068 * k, 'muzzle', e=.8)                # cream muzzle
    SE(b, x + .152 * k, 0, z - .02 * k, .022 * k, .04 * k, .03 * k, 'nose', e=.8)                 # pink nose
    b.grp = 'jaw'                                                                                   # lower jaw (opens for the roar)
    SE(b, x + .08 * k, 0, z - .092 * k, .075 * k, .058 * k, .03 * k, 'muzzle', e=.8)
    E(x + .115 * k, 0, z - .105 * k, .05 * k, .05 * k, .02 * k, 'muzzle')                           # chin
    b.grp = 'head'
    for sg in (-1, 1):
        for i in range(3):
            E(x + .13 * k, sg * (.02 + .02 * i) * k, z - (.05 + .012 * i) * k, .008 * k, .008 * k, .004 * k, 'stripe')
        b.grp = 'ear_' + ('p' if sg > 0 else 'n')
        E(x - .04 * k, sg * .105 * k, z + .095 * k, .052 * k, .04 * k, .058 * k, 'head')              # ear
        E(x - .012 * k, sg * .105 * k, z + .095 * k, .036 * k, .03 * k, .042 * k, 'ear')             # pink inside (faces forward)
    b.grp = 'head'
    ow.eyes(b, (x + .112 * k, .056 * k, z + .03 * k), .44 * k, wy=.12, tilt=0, bk=0, bz=0, pk=1.0)
    # forehead: dark centre bar + side stripes; cheek stripes
    E(x + .02 * k, 0, z + .115 * k, .008 * k, .012 * k, .03 * k, 'stripe')
    for sg in (-1, 1):
        for i in range(3):
            E(x + (.045 - .035 * i) * k, sg * (.035 + .035 * i) * k, z + (.112 - .012 * i) * k, .012 * k, .012 * k, .028 * k, 'stripe', (sg * .35, 0, 0))
        for i in range(3):
            E(x + (.03 - .01 * i) * k, sg * .13 * k, z - (.0 + .03 * i) * k, .04 * k, .014 * k, .011 * k, 'stripe')
    if st == 2:                                                                                     # saber fangs
        for sg in (-1, 1):
            b.L((x + .115 * k, sg * .045 * k, z - .07 * k), (x + .14 * k, sg * .05 * k, z - .15 * k), .032 * k, .022 * k, 'fang', seg=6)
            b.L((x + .14 * k, sg * .05 * k, z - .15 * k), (x + .13 * k, sg * .05 * k, z - .27 * k), .022 * k, .004 * k, 'fang', seg=6)


def build(b, st):
    rng = random.Random(7 + st)
    s = (.74, 1.0, 1.12)[st]                    # overall body scale (units fitted to sheet stage 2 side view = 1.0)
    zf = (.86, 1.0, 1.0)[st]
    hk = (1.95, 2.15, 1.75)[st]                  # head scale in absolute units
    E = b.E
    b.grp = 'body'
    z0, ry, rz = .56 * s * zf, .17 * s, .235 * s
    SE(b, 0, 0, z0, .36 * s, ry, rz, 'fur', e=.8)                                                   # barrel
    SE(b, .22 * s, 0, z0 + .0 * s, .2 * s, .185 * s, .25 * s, 'fur', e=.85)                         # chest / shoulders
    SE(b, -.27 * s, 0, z0 - .02 * s, .19 * s, .185 * s, .22 * s, 'fur', e=.85)                        # hips
    SE(b, .0, 0, z0 - .12 * s, .30 * s, .15 * s, .09 * s, 'belly', e=.8)                             # cream belly
    SE(b, .35 * s, 0, z0 - .06 * s, .10 * s, .15 * s, .20 * s, 'belly', e=.8)                         # cream chest bib
    xs = [(.28 - .075 * i) * s for i in range(10)]
    torso_stripes(b, rng, xs, z0, ry, rz, st)
    # neck + head (head sits low and forward, big)
    hx, hz = .60 * s, .70 * s * zf + .02
    b.grp = 'body'                                                                                  # neck belongs to the BODY (user 2026-12-07: flicker at the nape when it rode with the head)
    b.L((.28 * s, 0, z0 + .04 * s), (hx - .08, 0, hz - .06), .19 * s, .17 * s, 'fur', seg=10)
    head(b, (hx, 0, hz), hk, st)
    # legs
    for sg in (-1, 1):
        sn = 'p' if sg > 0 else 'n'
        b.grp = 'legf_' + sn
        fx = .40 * s
        pts = [(fx, sg * .15 * s, z0 - .02 * s), (fx - .02 * s, sg * .15 * s, .24 * s * zf), (fx + .02 * s, sg * .15 * s, .045 * s)]
        limb(b, pts, [.105 * s, .078 * s, .068 * s], 'fur', rings=3, rng=rng)
        E(fx, sg * .14 * s, z0 - .02 * s, .105 * s, .085 * s, .12 * s, 'fur')                      # round shoulder centred on the pivot
        E(fx + .06 * s, sg * .15 * s, .028 * s, .09 * s, .075 * s, .045 * s, 'paw')
        for j in (-1, 0, 1):
            E(fx + .13 * s, sg * .15 * s + j * .028 * s, .02 * s, .015 * s, .012 * s, .012 * s, 'paw2')
        b.grp = 'legh_' + sn
        hp = [(-.30 * s, sg * .17 * s, z0 + .0 * s), (-.20 * s, sg * .17 * s, .30 * s * zf), (-.34 * s, sg * .15 * s, .14 * s * zf), (-.27 * s, sg * .15 * s, .04 * s)]
        limb(b, hp, [.125 * s, .085 * s, .062 * s, .062 * s], 'fur', rings=3, rng=rng)
        E(-.30 * s, sg * .15 * s, z0 + .01 * s, .135 * s, .10 * s, .15 * s, 'fur')                   # round haunch centred on the hip pivot: no ledge when the leg swings
        E(-.22 * s, sg * .15 * s, .028 * s, .09 * s, .06 * s, .04 * s, 'paw')
        for j in (-1, 0, 1):
            E(-.12 * s, sg * .15 * s + j * .028 * s, .02 * s, .015 * s, .012 * s, .012 * s, 'paw2')
    # tail: long, thin, ringed, rising to a flame
    b.grp = 'tail'
    tl = {0: [(-.40, .66), (-.60, .56), (-.74, .50), (-.80, .62), (-.74, .76)],
          1: [(-.40, .64), (-.60, .48), (-.80, .32), (-.96, .24), (-1.04, .34)],
          2: [(-.42, .64), (-.66, .46), (-.92, .34), (-1.12, .30), (-1.26, .40)]}[st]
    P = [(p[0] * s, 0, p[1] * s * zf) for p in tl]
    limb(b, P, [.06 * s, .055 * s, .05 * s, .045 * s, .04 * s], 'fur', rings=9, rng=rng)
    tip = V(P[-1])
    if st == 0:
        E(tip.x, 0, tip.z + .03, .05 * s, .05 * s, .05 * s, 'belly')
    # fire
    b.grp = 'flame'
    if st == 0:
        for sg in (-1, 1):
            fl(b, (hx - .16, sg * .09, hz + .25), (-.3, sg * .7), .40, .09, a0=.1, curl=1.0, rot=sg)
            fl(b, (.20 * s, sg * .10, z0 + rz * .92), (-1, sg * .3), .36, .085, a0=.1, curl=1.0, rot=sg)
    elif st == 1:
        for sg in (-1, 1):
            fl(b, (hx - .20, sg * .10, hz + .26), (-.3, sg * .7), .38, .09, a0=.0, curl=.75, rot=sg)
            fl(b, (.22 * s, sg * .12, z0 + rz * .92), (-1, sg * .3), .34, .09, a0=.0, curl=.75, rot=sg)
        fl(b, (-.06 * s, .0, z0 + rz * .98), (-1, 0), .30, .08, a0=.0, curl=.75)
        fl(b, (tip.x, 0, tip.z + .02), (-1, 0), .50, .095, a0=-.1, curl=1.1, s=.3)
    else:
        # mane: broad flat flame blades fanned back/up from the head sides + over the neck (sheet: layered leaf-shaped flames)
        # mane = halo of broad blades radiating round the head from BEHIND the face: upright fan, leaning back, two staggered layers
        b.grp = 'mane'
        for sg in (-1, 1):
            for layer, (dx, hh, ww, cr) in enumerate(((.30, .52, .14, True), (.46, .46, .13, False))):
                for i, ph_ in enumerate((.35, .95, 1.4)[:3 - layer]):
                    off = .5 * layer * (1 if i % 2 else -1) * .3
                    ang = max(.15, ph_ + off)
                    fl(b, (hx - dx, sg * (.10 + .08 * math.sin(ang)), hz + .02 + .10 * math.cos(ang)), (-.6, sg * .8), hh * (1 - .10 * i), ww,
                       a0=ang, curl=.45, s=.35, flat=.5, rot=layer * 2 + i, branch=False, hook=.3, core=cr)
        for i in range(2):                                                                           # top crest
            fl(b, (hx - .24 - .13 * i, 0, hz + .24 - .02 * i), (-1, 0), .40 - .05 * i, .13, a0=.05, curl=.7, s=.35, flat=.5, rot=i, branch=False, hook=.4)
        b.grp = 'flame'
        for i in range(1):                                                                           # a few back flames
            for sg in (-1, 1):
                fl(b, ((.14 - .2 * i) * s, sg * .12 * s, z0 + rz * .92), (-1, sg * .3), .26, .08, a0=.1, curl=1.0, rot=i + sg, branch=False)
        for sg in (-1, 1):
            for px, gp in ((.42 * s, 'legf_'), (-.26 * s, 'legh_')):
                b.grp = gp + ('p' if sg > 0 else 'n')                                                # paw flames ride with their leg
                fl(b, (px, sg * .17 * s, .06 * s), (-1, sg * .3), .20, .06, a0=.1, curl=.9, branch=False)
        b.grp = 'tailf'
        fl(b, (tip.x, 0, tip.z + .02), (-1, 0), .80, .13, a0=-.25, curl=1.4, s=.55, hook=1.4)


PALS = {
    0: dict(fur='#f09a2a', head='#f4a232', belly='#f6d9a8', muzzle='#f8e2bd', stripe='#8a2c14', paw='#f6d9a8', paw2='#e6c28e', ear='#f0a0a8',
            cheek='#f6d9a8', nose='#e87888', fang='#f6ecd0', flame='#ff8a1e', flame2='#ffc43a', flame3='#ffee9a', flame4='#e8521a', brow='#d88a28'),
    1: dict(fur='#ee9428', head='#f29c30', belly='#f4d6a2', muzzle='#f6dfb8', stripe='#82280f', paw='#f4d6a2', paw2='#e2bc86', ear='#ee9aa2',
            cheek='#f4d6a2', nose='#e07080', fang='#f6ecd0', flame='#ff8418', flame2='#ffc030', flame3='#ffec90', flame4='#e64e16', brow='#d08224'),
    2: dict(fur='#ec8c24', head='#f09430', belly='#f2d29c', muzzle='#f4dcb2', stripe='#7a240c', paw='#f2d29c', paw2='#dfb680', ear='#ec9098',
            cheek='#f2d29c', nose='#d86878', fang='#f8f0d8', flame='#ff7a12', flame2='#ffbc2a', flame3='#ffe888', flame4='#e04a14', brow='#c87c20'),
}


def pal_for(st):
    pl = dict(PALS[st])
    pl.update(dark='#2e1a14', white='#ffffff', eyewhite='#fdf3d8')
    return pl


PAINT = False


def render_all(st, out, views, samples, size):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    b = ph.P(pal_for(st), 1.0)
    if PAINT:                                   # stripes come from the sheet by projection painting: no stripe geometry
        _E, _L = b.E, b.L
        b.E = lambda *a, **k: None if (a[6] if len(a) > 6 else k.get('m')) == 'stripe' else _E(*a, **k)
        b.L = lambda *a, **k: None if (a[4] if len(a) > 4 else k.get('m')) == 'stripe' else _L(*a, **k)
    build(b, st)
    ob = tw.voxelise(b.objs)
    if PAINT:
        import tiger_paint as tp
        tp.paint(ob, st, pal_for(st))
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
    for v in views:
        cam = bpy.data.cameras.new('cam_' + v)
        cam.type = 'ORTHO'
        co = bpy.data.objects.new('cam_' + v, cam)
        sc.collection.objects.link(co)
        co.location = c + p3.VIEWS[v]
        co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        cam.ortho_scale = ortho * .85
        sc.camera = co
        K.render(os.path.join(out, 'tiger_s%d_%s.png' % (st, v)))


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stages', default='0,1,2')
    ap.add_argument('--views', default='q,side')
    ap.add_argument('--out', required=True)
    ap.add_argument('--paint', action='store_true')
    ap.add_argument('--samples', type=int, default=24)
    ap.add_argument('--size', type=int, default=480)
    a = ap.parse_args(argv)
    global PAINT
    PAINT = a.paint
    os.makedirs(a.out, exist_ok=True)
    import traceback
    for st in [int(s) for s in a.stages.split(',')]:
        try:
            render_all(st, a.out, a.views.split(','), a.samples, a.size)
        except Exception:
            print('FAILED', st)
            traceback.print_exc()


if __name__ == '__main__':
    main()

