"""Ice jellyfish line (3 stages, user numbering 1-3 = code s0-s2). Stage 1 from the user's sheet, stages 2/3 own design (docs/reference/jellyfish_sheet.jpg).

    blender --background --python tool/blender/jellyfish.py -- --out docs/renders/monsters/jelly_v1 [--stages 0,1,2] [--views front,q,side,back]

Axes: x forward, y sideways, z up. Floating monster (no legs). Ice palette: frost-white cap, ice-blue body, pale-cyan crystals; dark-blue brows, smile.
Stage 1 = small bell, 6 short tentacles. Stage 2 = bigger bell, crystal crown, 4 long tentacles + 2 curled arms.
Stage 3 = frost sovereign: double crown, shoulder crystals, icicle fringe, 6 tentacles. No wings, NO floating parts: everything touches the body.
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
ZC = .62          # bell centre height (floating)


def bell(b, R, H, st):
    """Dome: cyan body, lilac cap on top, lilac rim band, cyan frill ring of beads, ring lines on the dome."""
    b.grp = 'bell'
    JOINTS['bell'] = (0, 0, ZC - .5 * H)
    JOINTS['crown'] = (0, 0, ZC + .6 * H)
    SE(b, 0, 0, ZC, R, R, H, 'body', e=.82, ez=.9)
    SE(b, 0, 0, ZC + .10 * H, R * .93, R * .93, H * .95, 'cap', e=.82, ez=.9)
    SE(b, 0, 0, ZC + .62 * H, R * .66, R * .66, H * .45, 'cap2', e=.8)
    SE(b, 0, 0, ZC - .30 * H, R * 1.02, R * 1.02, H * .30, 'band', e=.8)
    n = 22 if st == 0 else 30
    for i in range(n):
        a = 2 * math.pi * i / n
        r = R * 1.02
        b.E(r * math.cos(a), r * math.sin(a), ZC - .52 * H, R * .075, R * .075, R * .075, 'frill')


def face(b, R, H, k):
    """Phoenix eyes + dark eyebrows + small smile, all sitting on the dome surface."""
    b.grp = 'head'
    y, dz = .32 * R, .10 * H
    x = R * 1.0 * math.sqrt(max(.05, 1 - (y / R) ** 2 - (dz / H) ** 2)) - .022 * k
    JOINTS['eye'] = (x, y, ZC + dz)
    ow.eyes(b, (x, y, ZC + dz), k, wy=.2, tilt=.10, bk=.62, bz=.07, patch=True)       # full phoenix recipe; brow is dark now ('brow')
    b.grp = 'mouth'
    zm = ZC - .20 * H
    k = max(k, .95)                                                                   # keep the smile readable on the small bell
    for i in range(-3, 4):                                                            # smile: ends curl up
        yy = i * .016 * k * 1.25
        zz = zm + (abs(i) ** 1.6) * .0045 * k
        xx = R * math.sqrt(max(.05, 1 - (yy / R) ** 2 - ((zz - ZC) / H) ** 2)) + .005
        b.E(xx, yy, zz, .012 * k, .014 * k, .011 * k, 'mouth')


JOINTS = {}          # rig joints filled while building: segment name -> pivot point (model units)
TENTS = []           # (name, number of segments), in build order


def tentacle(b, p0, d, ln, r0, n, sway, wphase, curl=0.0, mats=('t1', 't2', 't3'), beads=False, ice=False, name=None, nseg=3):
    """Hanging tentacle: starts at p0 heading d, wavy, tapering; optional curl at the tip.
    name -> split into nseg rigid segments NAME_0..NAME_k (colour changes exactly at the joints); a ball in the upper segment's
    colour covers every joint so a bent joint never opens a gap (animation)."""
    pts = []
    d = V(d).normalized()
    side = 1 if d[1] >= 0 else -1
    for i in range(n + 1):
        u = i / n
        p = V(p0) + d * ln * u
        p += V((0, 1, 0)) * math.sin(u * math.pi * 1.6 + wphase) * sway * u
        if curl and u > .55:
            t = (u - .55) / .45
            ang = t * math.pi * 2.6
            cr = curl * (1 - .6 * t)
            p += V((0, side, 0)) * (math.sin(ang) * cr) + V((0, 0, 1)) * (1 - math.cos(ang)) * cr
        pts.append(p)
    first = [round(s * n / nseg) for s in range(nseg)] + [n]                   # first line index of each segment
    if name:
        TENTS.append((name, nseg))
        for s in range(1, nseg):
            JOINTS['%s_%d' % (name, s)] = tuple(pts[first[s]])
        JOINTS['%s_0' % name] = tuple(pts[0])
    for i in range(n):
        u = i / n
        seg = max(s for s in range(nseg) if first[s] <= i)
        m = mats[min(2, seg * 3 // nseg)]
        if name:
            b.grp = '%s_%d' % (name, seg)
        ra, rb = r0 * 2.0 * (1 - .55 * u), r0 * 2.0 * (1 - .55 * (u + 1 / n))
        b.L(tuple(pts[i]), tuple(pts[i + 1]), ra, rb, m, seg=8)
        if name and i + 1 in first[1:-1]:
            b.E(pts[i + 1].x, pts[i + 1].y, pts[i + 1].z, rb * 1.02, rb * 1.02, rb * 1.02, m)
        if ice and i % 4 == 2 and 2 < i < n - 2:
            crystal(b, pts[i], V((.0, 1 if i % 8 == 2 else -1, -.5)), .09, .016, 'crys', 'crys2')
        if beads and i % 3 == 1:
            b.E(pts[i].x + .02, pts[i].y, pts[i].z, r0 * .6, r0 * .6, r0 * .6, 'spark')


def wing(b, sg, root, ln, n=15):
    """Closed fin wing: dense overlapping fan of flat triangles (front-facing), leading arm on top, lilac -> cyan toward the tip."""
    b.grp = 'wing_' + ('p' if sg > 0 else 'n')
    rt = V((root[0], sg * root[1], root[2]))
    d0 = V((-.12, sg * .70, .95)).normalized()
    b.L(tuple(rt), tuple(rt + d0 * ln * .98), .035, .018, 'wing', seg=8)
    for i in range(n):
        t = i / (n - 1)
        d = V((-.1 - .1 * t, sg * (.60 + .40 * t), .95 - 1.40 * t)).normalized()
        L = ln * (1.0 - .45 * t ** 1.6)
        g.tri_feather(b, rt + V((0, 0, -.01 * i)), d, V((0, -d.z, d.y)), L, .14, .035, 'wing' if i % 3 != 1 else 'wing2')
        g.tri_feather(b, rt + V((-.01, 0, -.01 * i)) + d * L * .45, d, V((0, -d.z, d.y)), L * .6, .09, .03, 'wing2' if i % 2 else 'crys2')
    for i in range(3):
        b.E(root[0] + .02, sg * (root[1] + ln * (.55 + .12 * i)), root[2] - .02 - .12 * i, .022, .022, .03, 'spark')


def crystal(b, base, d, L, r, m1='crys', m2='crys2'):
    """One ice crystal: hexagonal column (6 sides) with a pointed, lighter tip. base is rooted inside the body."""
    d = V(d).normalized()
    p0 = V(base)
    e = p0 + d * L * .62
    b.L(tuple(p0 - d * .05), tuple(e), r, r * .94, m1, seg=6)
    b.L(tuple(e), tuple(p0 + d * L), r * .94, r * .05, m2, seg=6)


def cluster(b, base, d, L, r, m1='crys', m2='crys2'):
    """Crystal group: a tall main crystal flanked by two shorter ones leaning away from it (like a natural druse)."""
    d = V(d).normalized()
    side = d.cross(V((0, 0, 1)))
    if side.length < .2:
        side = V((1, 0, 0))
    side.normalize()
    crystal(b, base, d, L, r, m1, m2)
    crystal(b, V(base) + side * r * .9, (d + side * .55), L * .62, r * .78, m2 if m1 == 'crys' else m1, m1 if m1 == 'crys' else m2)
    crystal(b, V(base) - side * r * .9, (d - side * .6), L * .46, r * .66, m1, m2)


def crown(b, R, H, n, ln):
    """Ring of crystal clusters on top of the bell, one tall crystal in the middle."""
    b.grp = 'crown'
    zc = ZC + H * .66
    rr = R * .50
    for i in range(n):
        a = 2 * math.pi * i / n
        L = ln * (1.0 if i % 2 == 0 else .68)
        d = V((math.cos(a) * .35, math.sin(a) * .35, 1))
        cluster(b, V((rr * math.cos(a), rr * math.sin(a), zc)), d, L, ln * .11, 'crys' if i % 2 == 0 else 'crys2', 'crys2' if i % 2 == 0 else 'crys')
    crystal(b, V((0, 0, ZC + H * .80)), V((0, 0, 1)), ln * 1.25, ln * .14, 'crys2', 'crys')


def build(b, st):
    JOINTS.clear()
    del TENTS[:]
    if st == 0:
        R, H = .30, .36
        bell(b, R, H, 0)
        face(b, R, H, .62)
        b.grp = 'tent'
        for i in range(6):
            a = 2 * math.pi * i / 6 + .3
            tentacle(b, (.62 * R * math.cos(a), .62 * R * math.sin(a), ZC - .55 * H), (0, 0, -1), .52 + .07 * (i % 2), .019, 10, .05, i, name='t%d' % i)
    elif st == 1:
        R, H = .42, .52
        bell(b, R, H, 1)
        face(b, R, H, 1.0)
        crown(b, R, H, 8, .32)
        b.grp = 'tent'
        for i, a in enumerate([.6, 2.5, 3.8, 5.7]):
            tentacle(b, (.55 * R * math.cos(a), .55 * R * math.sin(a), ZC - .6 * H), (0, 0, -1), 1.25, .028, 16, .08, i * 1.3, beads=True, name='t%d' % i)
        for sg in (-1, 1):
            tentacle(b, (.45 * R, sg * .55 * R, ZC - .6 * H), (.20, sg * .45, -.85), 1.05, .036, 18, .0, 0, curl=.20, mats=('t2', 't3', 't3'), name='c%d' % (sg > 0), nseg=4)
    else:                                                                                  # stage 3: frost sovereign
        R, H = .50, .62
        bell(b, R, H, 2)
        face(b, R, H, 1.1)
        crown(b, R, H, 9, .46)
        b.grp = 'crown'
        zc = ZC + H * .70
        for i in range(7):                                                                 # second, taller inner crown (single big crystals)
            a = 2 * math.pi * i / 7 + .2
            crystal(b, V((R * .26 * math.cos(a), R * .26 * math.sin(a), zc + .06)), V((math.cos(a) * .12, math.sin(a) * .12, 1)), .74 if i % 2 == 0 else .54, .055, 'crys2' if i % 2 else 'crys', 'crys' if i % 2 else 'crys2')
        b.E(R * .87 + .01, 0, ZC + .5 * H, .04, .04, .05, 'crys2')                          # forehead gem
        b.grp = 'mantle'
        for i in range(8):                                                                 # shoulder crystals fanned out around the bell
            a = 2 * math.pi * i / 8
            d = V((math.cos(a), math.sin(a), .9)).normalized()
            cluster(b, V((R * .92 * math.cos(a), R * .92 * math.sin(a), ZC + .22 * H)), d, .20, .035, 'crys' if i % 2 == 0 else 'crys2', 'crys2' if i % 2 == 0 else 'crys')
        for i in range(16):                                                                # icicles hanging from the frill
            a = 2 * math.pi * i / 16 + .1
            crystal(b, V((R * 1.02 * math.cos(a), R * 1.02 * math.sin(a), ZC - .50 * H)), V((math.cos(a) * .12, math.sin(a) * .12, -1)), .20 if i % 2 else .12, .026, 'crys2', 'crys')
        for sg in (-1, 1):                                                                 # crystal pauldrons rooted in the bell sides
            for j, (dy, dzz, ln, ay) in enumerate(((.88, -.10, .42, .55), (.92, -.28, .34, .85), (.80, .12, .34, .35))):
                d = V((-.1, sg * ay, 1 - ay)).normalized() if j != 1 else V((-.1, sg * .9, -.25)).normalized()
                cluster(b, V((0, sg * R * dy, ZC + H * dzz)), d, ln * .62, .045, 'crys' if j % 2 == 0 else 'crys2', 'crys2' if j % 2 == 0 else 'crys')
        b.grp = 'tent'
        for i, a in enumerate([.3, 1.3, 2.5, 3.6, 4.7, 5.6]):
            tentacle(b, (.55 * R * math.cos(a), .55 * R * math.sin(a), ZC - .6 * H), (0, 0, -1), 1.55, .030, 18, .09, i * 1.3, beads=True, ice=True, name='t%d' % i)
        for sg in (-1, 1):
            tentacle(b, (.45 * R, sg * .55 * R, ZC - .6 * H), (.20, sg * .45, -.85), 1.2, .040, 20, .0, 0, curl=.24, mats=('t2', 't3', 't3'), name='c%d' % (sg > 0), nseg=4)


_P = dict(body='#a9d8f2', cap='#e6f6ff', cap2='#ffffff', band='#a9d8f2', frill='#d4f0ff', t1='#6fa8e6', t2='#98cdf2', t3='#d6f2ff',
          spark='#ffffff', crys='#8fdcff', crys2='#e4f6ff', wing='#7fb0e8', wing2='#b8e4fa', brow='#2f5fae', mouth='#141830')
PALS = {0: dict(_P), 1: dict(_P), 2: dict(_P, body='#8fc8f0', band='#8fc8f0', t1='#5a98e2', crys='#7fd6ff', crys2='#eaf8ff')}


def pal_for(st):
    pl = dict(PALS[st])
    pl.update(dark='#141830', white='#ffffff', eyewhite='#f4ece0')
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
        K.render(os.path.join(out, 'jelly_s%d_%s.png' % (st, v)))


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
