"""Light goat line (3 stages): glow kid -> sun goat -> radiant ibex. Own invention (no reference sheet), voxel style.

    blender --background --python tool/blender/goat.py -- --out docs/renders/monsters/goat_v1 [--stages 0,1,2] [--views front,q,side,back]

Axes: x forward (head), y sideways, z up. Eyes = phoenix recipe (owl.eyes). Light identity: cream-white fur, gold horns/hooves,
a floating halo (kid: tiny ring, 2: ring behind the neck, 3: sun disc with triangular rays), a pale-yellow forehead gem.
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


def leg(b, sg, top, knee, ank, hoof_x, s, hind=False, mat='fur'):
    """Goat leg: thigh -> knee/hock -> thin cannon -> golden cloven hoof."""
    b.grp = ('legh_' if hind else 'legf_') + ('p' if sg > 0 else 'n')         # own rig part per leg (goat_anim.py)
    t, k, a = [(p[0], sg * p[1], p[2]) for p in (top, knee, ank)]
    b.L(t, k, .062 * s * (1.25 if hind else 1.0), .042 * s, mat, seg=8)
    b.L(k, a, .040 * s, .030 * s, 'fur2', seg=8)
    E = b.E
    E(hoof_x, sg * top[1], .035 * s, .062 * s, .042 * s, .036 * s, 'hoof')
    E(hoof_x + .03 * s, sg * (top[1] + .018 * s), .03 * s, .04 * s, .02 * s, .028 * s, 'hoof2')
    E(hoof_x + .03 * s, sg * (top[1] - .018 * s), .03 * s, .04 * s, .02 * s, .028 * s, 'hoof2')


def horn(b, sg, root, pts, r0, rings=0, mats=('horn', 'horn2')):
    """Swept horn: tube through pts (offsets from root), thick -> thin, optional ridge rings, glowing tip."""
    P = [V(root) + V(p) for p in pts]
    n = len(P) - 1
    for i in range(n):
        ra = r0 * (1 - .78 * i / n)
        rb = r0 * (1 - .78 * (i + 1) / n)
        m = mats[0] if i < n - 1 else mats[1]
        b.L((P[i].x, sg * P[i].y, P[i].z), (P[i + 1].x, sg * P[i + 1].y, P[i + 1].z), ra, rb, m, seg=8)
    for j in range(rings):                                       # ridge rings along the lower 2/3
        u = (j + .7) / (rings + .4) * .72
        i = min(n - 1, int(u * n))
        f = u * n - i
        c = P[i].lerp(P[i + 1], f)
        r = r0 * (1 - .78 * u) * 1.18
        b.E(c.x, sg * c.y, c.z, r, r, r, mats[1])


def halo_ring(b, c, r, n, rr, mat, plane='yz', tilt=0.0):
    """Ring of small spheres: floating halo. plane yz = faces front/back."""
    for i in range(n):
        a = 2 * math.pi * i / n
        if plane == 'yz':
            p = (c[0] - math.sin(tilt) * r * math.sin(a), c[1] + r * math.cos(a), c[2] + r * math.sin(a))
        else:
            p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2])
        b.E(p[0], p[1], p[2], rr, rr, rr, mat)


def sun_rays(b, c, r0, ln, n, half, mats, skip=lambda a: False):
    """Triangular light rays fanned in the yz plane (a sun disc seen from front/back), flat in x."""
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        if skip(a):
            continue
        d = V((0, math.cos(a), math.sin(a)))
        p = V(c) + d * r0
        g.tri_feather(b, p, d, V((1, 0, 0)).cross(d), ln * (1.0 if i % 2 == 0 else .72), half, .035, mats[i % len(mats)])


def head(b, c, k, stage, horns_cfg):
    """c = skull centre. k = scale. Goat head: skull, long muzzle, ears sideways, beard, gem, horns."""
    b.grp = 'head'
    E, L = b.E, b.L
    x, y, z = c
    SE(b, x, 0, z, .135 * k, .105 * k, .115 * k, 'head', e=.8)
    SE(b, x + .12 * k, 0, z - .05 * k, .13 * k, .075 * k, .075 * k, 'head', e=.75)             # muzzle
    SE(b, x + .235 * k, 0, z - .075 * k, .05 * k, .068 * k, .058 * k, 'muzzle', e=.7)           # soft lip/nose pad
    for sg in (-1, 1):
        E(x + .275 * k, sg * .028 * k, z - .045 * k, .012 * k, .016 * k, .014 * k, 'nostril')
    E(x + .17 * k, 0, z - .105 * k, .05 * k, .05 * k, .02 * k, 'muzzle')                           # chin
    for sg in (-1, 1):                                                                         # ears: leaf, sideways and slightly down
        b.grp = 'ear_' + ('p' if sg > 0 else 'n')
        E(x - .035 * k, sg * .165 * k, z + .005 * k, .095 * k, .06 * k, .026 * k, 'ear', (sg * .20, 0, sg * -.28))
        E(x - .02 * k, sg * .165 * k, z + .0 * k, .06 * k, .04 * k, .018 * k, 'ear2', (sg * .20, 0, sg * -.28))
    b.grp = 'eye_p'                                                       # both eyes in one part (same height: a z-squash blinks both)
    ow.eyes(b, (x + .075 * k, .078 * k, z + .02 * k), .58 * k, wy=.20, tilt=.0, bk=.12, bz=.08, pk=.9)
    b.grp = 'head'
    # forehead light gem
    E(x + .10 * k, 0, z + .11 * k, .03 * k, .03 * k, .035 * k, 'gem')
    E(x + .12 * k, 0, z + .115 * k, .012 * k, .014 * k, .016 * k, 'gem2')
    # beard
    b.grp = 'beard'
    nb = horns_cfg['beard']
    for i in range(nb):
        t = i / max(1, nb - 1)
        E(x + (.15 - .025 * t) * k, 0, z - (.13 + .045 * i) * k, (.026 - .003 * i) * k, (.03 - .004 * i) * k, .03 * k, 'beard')
    # horns
    b.grp = 'horn'
    hc = horns_cfg
    for sg in (-1, 1):
        horn(b, sg, (x - .02 * k, sg * .055 * k, z + .09 * k), [(p[0] * k, p[1] * k, p[2] * k) for p in hc['pts']], hc['r'] * k, hc['rings'])


def goat_body(b, s, stage):
    """Torso with chest tuft, hips, neck, tail. s = overall scale of limbs/body."""
    b.grp = 'body'
    E = b.E
    SE(b, 0, 0, .50 * s, .36 * s, .17 * s, .18 * s, 'fur', e=.8)                      # barrel
    SE(b, .21 * s, 0, .53 * s, .20 * s, .165 * s, .18 * s, 'fur', e=.85)               # chest
    SE(b, -.24 * s, 0, .50 * s, .17 * s, .15 * s, .17 * s, 'fur', e=.85)               # hips
    SE(b, 0, 0, .40 * s, .30 * s, .15 * s, .10 * s, 'belly', e=.8)                      # belly shade
    # shaggy chest ruff + flank tufts (light fur reads as tufts)
    for i, (dx, dz) in enumerate(((.30, .44), (.28, .50), (.31, .56))):
        E(dx * s, 0, dz * s, .045 * s, .08 * s, .04 * s, 'fur2')
    for sg in (-1, 1):
        for i in range(3):
            g.tri_feather(b, V((-.02 * s - .13 * s * i, sg * .16 * s, .40 * s - .02 * s * i)), V((-.2, sg * .35, -1)).normalized(), V((1, 0, 0)),
                          .13 * s, .045 * s, .025, 'fur2')
    # tail: short upright tuft
    b.grp = 'tail'
    b.L((-.38 * s, 0, .55 * s), (-.47 * s, 0, .66 * s), .045 * s, .03 * s, 'fur', seg=8)
    E(-.49 * s, 0, .69 * s, .045 * s, .04 * s, .06 * s, 'gold')


def stage_cfg(st):
    if st == 0:      # kid: round, short, big head, nubs
        return dict(s=.70, hk=1.30, hcfg=dict(beard=0, r=.026, rings=0, pts=[(0, .0, 0), (-.03, .04, .06), (-.07, .07, .10)]))
    if st == 1:
        return dict(s=.92, hk=1.25, hcfg=dict(beard=2, r=.046, rings=3, pts=[(0, 0, 0), (-.08, .045, .13), (-.20, .08, .23), (-.34, .09, .27), (-.46, .08, .24)]))
    return dict(s=1.05, hk=1.18, hcfg=dict(beard=3, r=.060, rings=5, pts=[(0, 0, 0), (-.05, .05, .13), (-.14, .10, .24), (-.28, .14, .32), (-.44, .17, .32),
                                                                      (-.58, .18, .24), (-.66, .17, .12)]))


def build(b, st):
    c = stage_cfg(st)
    s, hk, hc = c['s'], c['hk'], c['hcfg']
    goat_body(b, s, st)
    # neck: from the shoulders up and forward
    b.grp = 'body'
    neck_top = (.42 * s, 0, .72 * s)
    b.L((.28 * s, 0, .58 * s), neck_top, .15 * s, .11 * s, 'fur', seg=10)
    hz = .77 * s + (.04 if st == 0 else 0)
    hx = .52 * s
    head(b, (hx, 0, hz), hk * s ** .5 if st else hk * .88, st, hc)
    # legs
    for sg in (-1, 1):
        leg(b, sg, (.27 * s, .115 * s, .44 * s), (.30 * s, .115 * s, .24 * s), (.30 * s, .115 * s, .06 * s), .30 * s, s)
        leg(b, sg, (-.26 * s, .12 * s, .48 * s), (-.34 * s, .12 * s, .28 * s), (-.30 * s, .12 * s, .07 * s), -.29 * s, s, hind=True)
        b.grp = 'body'
    # gold markings (stage 2+): shoulder + flank stripes
    if st >= 1:
        for sg in (-1, 1):
            for i, (x, z) in enumerate(((.10, .60), (-.04, .62), (-.18, .60))):
                b.E(x * s, sg * .163 * s, z * s, .035 * s, .012, .075 * s, 'gold', (sg * .12, 0, 0))
    # light: halo / sun  (GOAT_NOHALO=1: not built - the halo is the LIVE light element drawn in the app, docs/monster_standard.md)
    b.grp = 'halo'
    if os.environ.get('GOAT_NOHALO'):
        b.grp = 'body'
    elif st == 0:
        halo_ring(b, (hx - .12 * s, 0, hz + .34 * s), .09, 12, .013, 'halo')
        b.E(hx - .12 * s, 0, hz + .34 * s, .018, .018, .018, 'gem2')
    elif st == 1:
        SE(b, hx - .22 * s, 0, hz + .10 * s, .02, .21, .21, 'halo2', e=.9)
        halo_ring(b, (hx - .20 * s, 0, hz + .10 * s), .24, 26, .022, 'halo')
    else:
        C = (hx - .30 * s, 0, hz + .02 * s)
        SE(b, C[0] - .03, 0, C[2], .02, .30, .30, 'halo2', e=.9)                       # solid light disc behind the neck
        halo_ring(b, C, .35, 36, .026, 'halo')
        sun_rays(b, C, .37, .20, 14, .07, ('ray', 'ray2'), skip=lambda a: math.sin(a) < -.75)
    if st == 2:
        b.grp = 'body'
        for sg in (-1, 1):                                       # golden shoulder plates + mane tufts
            for i in range(4):
                g.tri_feather(b, V((.30 * s - .07 * i, sg * .16 * s, .64 * s + .02 * i)), V((-.5, sg * .4, .3)).normalized(), V((0, 1, 0)),
                              .17 - .015 * i, .055, .03, 'gold' if i % 2 == 0 else 'ray')
        for i in range(5):                                       # neck mane: stacked light tufts
            t = i / 4
            g.tri_feather(b, V(((.30 + .11 * t) * s, 0, (.68 + .06 * t) * s + .05)), V((-.9, 0, -.15 - .1 * t)).normalized(), V((0, 1, 0)),
                          .22 - .02 * i, .09, .035, 'fur2' if i % 2 else 'mane')


PALS = {
    0: dict(fur='#f6f1e0', fur2='#e9e1c4', belly='#eadfbd', head='#f8f4e6', muzzle='#f0d9c4', ear='#e8cfa8', ear2='#f4a9a0', beard='#ece4cc',
            horn='#f2d98c', horn2='#fff2b8', hoof='#e8b840', hoof2='#8a6a2a', gold='#f2c640', gem='#fff8c4', gem2='#ffffff', halo='#ffe58a',
            nostril='#5a4a44', brow='#d8cfae'),
    1: dict(fur='#f8f2de', fur2='#ece2c0', belly='#ecdcb4', head='#faf5e6', muzzle='#f2d8c0', ear='#ecd2a4', ear2='#f6aea0', beard='#f0e8d0',
            horn='#f0cf74', horn2='#ffe9a0', hoof='#f0bc38', hoof2='#8a6a2a', gold='#f4c83a', gem='#fff4b0', gem2='#ffffff', halo='#ffe27a', halo2='#fff0a0',
            nostril='#5a4a44', brow='#dcd2b0'),
    2: dict(fur='#fbf6e6', fur2='#f0e6c4', belly='#efdfb4', head='#fdf9ec', muzzle='#f4dcc2', ear='#f0d6a6', ear2='#f8b4a2', beard='#f6eed6', mane='#fff7da',
            horn='#eebb5a', horn2='#ffe28a', hoof='#f4c030', hoof2='#8a6a2a', gold='#f6c632', gem='#fff2a0', gem2='#ffffff', halo='#ffdd66', halo2='#ffeb8a',
            ray='#ffd860', ray2='#fff3b0', nostril='#5a4a44', brow='#e0d4b0'),
}


def pal_for(st):
    pl = dict(PALS[st])
    pl.update(dark='#2e2540', white='#ffffff', eyewhite='#fdf3c8')
    return pl


def render_all(st, out, views, samples, size):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    b = ph.P(pal_for(st), 1.0)
    build(b, st)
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
    for v in views:
        cam = bpy.data.cameras.new('cam_' + v)
        cam.type = 'ORTHO'
        co = bpy.data.objects.new('cam_' + v, cam)
        sc.collection.objects.link(co)
        co.location = c + p3.VIEWS[v]
        co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        cam.ortho_scale = ortho * .85
        sc.camera = co
        K.render(os.path.join(out, 'goat_s%d_%s.png' % (st, v)))


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stages', default='0,1,2')
    ap.add_argument('--views', default='q,side')
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=24)
    ap.add_argument('--size', type=int, default=480)
    a = ap.parse_args(argv)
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
