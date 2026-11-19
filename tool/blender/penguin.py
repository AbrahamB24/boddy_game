"""Ice penguin line (3 stages) from the user's voxel sheets (2026-11-17): a round blue chick that grows ice crystals and ends as an
upright crystal-winged penguin. Sheet 'Stage 3' = our Stufe 2, sheet 'Stage 4' = our Stufe 3, whose big back wings are the normal SIDE wings.

    blender --background --python tool/blender/penguin.py -- --out docs/renders/monsters/penguin_vN [--stages 0,1,2] [--views front,q,side,back] --samples 12 --size 360

Axes: x = forward, y = sideways, z = up. Groups: body, head, eye_p/n, wing_p/n (flippers), foot_p/n, tail. Eyes: owl.eyes() = phoenix recipe.
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import griffin as gr  # noqa: E402
import leafwing as lw  # noqa: E402
import owl as ow  # noqa: E402

V = Vector
SE = gr.SE


def cry(b, p, d, ln, r, m='crys'):
    b.crystal(V(p), V(d), ln, r, m)


def paddle(b, sg, root, d, ln, wd, thick=.035, m='wing', m2='wing2', n=11):
    """Flat penguin flipper: broad in the middle, tapering to a rounded point, built from overlapping plates along d."""
    d = V((d[0], sg * d[1], d[2])).normalized()
    root = V((root[0], sg * root[1], root[2]))
    eul = gr.ph.mr.basis_euler(d, V((1, 0, 0)))
    b.grp = 'wing_' + ('p' if sg > 0 else 'n')
    for i in range(n):
        t = (i + .5) / n
        w = wd * max(.22, math.sin(math.pi * (.10 + .80 * t)) ** .6)
        c = root + d * ln * t
        b.E(c.x, c.y, c.z, ln / n * 1.15, w, thick * (1 - .35 * t), m2 if i >= n - 2 else m, eul)


def torso(b, kb, kh, kz=1.0, cute=False):
    """Pear-shaped penguin body, white front up to the chin, head sitting right on the shoulders (no neck)."""
    b.grp = 'body'
    SE(b, -.01 * kb, 0, .46 * kb * kz, .36 * kb, .35 * kb, .46 * kb * kz, 'body', e=1.0)          # ONE egg-shaped torso (no stacked spheres)
    SE(b, .13 * kb, 0, .45 * kb * kz, .25 * kb, .29 * kb, .40 * kb * kz, 'belly', e=1.0)          # ONE white front, up to the chin
    b.grp = 'head'
    c, r = (.05 * kb, 0, .89 * kb * kz), (.30 * kh, .31 * kh, .26 * kh)
    SE(b, *c, *r, 'head', e=.92)
    # face: darker mask round the eyes, small eyes on the sides of the face, pointed beak
    SE(b, c[0] + r[0] * .60, 0, c[2] + r[2] * .08, r[0] * .40, r[1] * .80, r[2] * .44, 'mask', e=.6)
    ek = kh * (1.08 if cute else 1.0)
    ow.eyes(b, (c[0] + r[0] * .84, r[1] * (.58 if cute else .52), c[2] + r[2] * (.0 if cute else .10)), ek, tilt=(.12 if cute else -.02), bk=(.3 if cute else .5))
    b.grp = 'head'
    bx, bz = c[0] + r[0] * .92, c[2] - r[2] * .12
    b.L((bx - .02, 0, bz), (bx + (.10 if cute else .17) * kh, 0, bz - .03 * kh), .075 * kh, .012 * kh, 'beak', seg=8)
    b.L((bx - .02, 0, bz - .05 * kh), (bx + (.06 if cute else .11) * kh, 0, bz - .05 * kh), .05 * kh, .012 * kh, 'beak2', seg=8)
    for sg in (-1, 1):                                   # webbed feet + toes
        b.grp = 'foot_' + ('p' if sg > 0 else 'n')
        SE(b, .13 * kb, sg * .15 * kb, .03 * kb, .14 * kb, .095 * kb, .03 * kb, 'feet', e=.6)
        for j in (-1, 0, 1):
            b.E(.25 * kb, sg * .15 * kb + j * .06 * kb, .025 * kb, .04 * kb, .03 * kb, .02 * kb, 'feet')
    b.grp = 'tail'
    SE(b, -.37 * kb, 0, .13 * kb, .13 * kb, .07 * kb, .05 * kb, 'body', e=.7)
    return c, r



def crown(b, c, r, n, ln):
    """War-bonnet crown of ice feathers: a band across the head top from ear to ear, every feather sweeping BACK and rising a little,
    then curving down in a soft arc (longest in the middle, trailing over the back). Two staggered rows, light crystal tips."""
    b.grp = 'head'
    for row, (cnt, k, off) in enumerate(((n, 1.0, 0.0), (n - 1, .78, .5))):
        for i in range(cnt):
            u = (i + .5 + off * 0) / cnt * 2 - 1 if row == 0 else (i + 1) / cnt * 2 - 1
            a = u * math.radians(78)
            p = V((c[0] + r[0] * (.22 - .30 * abs(u)) - .03 * row, math.sin(a) * r[1] * .72, c[2] + r[2] * (.80 * math.cos(a) + .04)))
            d0 = V((-1.0, math.sin(a) * .62, .62 * math.cos(a) + .20))
            L = ln * k * (1.0 - .30 * abs(u) ** 1.5)
            pos = p
            segs = 5
            for s in range(segs):
                t = s / (segs - 1)
                d = (d0 + V((0, 0, -1.55 * t * t))).normalized()
                m = ('crys', 'crys2', 'crys2') if (i + row) % 2 == 0 else ('crys2', 'crys', 'crys2')
                gr.feather(b, pos, d, L / segs * 1.18, .060 * (1 - .45 * t) * (1.0 if row == 0 else .9), .03, (m[0] if s < 2 else m[1] if s < 4 else m[2],) * 3, (0, 0, 1), taper=(1, .95, .8))
                pos = pos + d * L / segs


def cheeks(b, c, r, n, ln):
    """Fan of ice shards on each side of the head (the sheet's stage 3/4 face frame)."""
    b.grp = 'head'
    for sg in (-1, 1):
        for i in range(n):
            a = math.radians(-10 + 32 * i)
            cry(b, (c[0] - r[0] * .1, sg * r[1] * .92, c[2] + r[2] * (.05 + .30 * i / max(1, n - 1))), (-.15, sg * math.cos(a), math.sin(a) + .35 * i), ln * (1 - .14 * i), .055, 'crys2' if i % 2 else 'crys')

WITH_FOLDED = bool(os.environ.get('PG_FOLDED'))       # penguin_anim.py sets this: stage 3 then also carries the FOLDED wing (groups wingf_p/n) next to the spread one


def body_y(kb, kz, x, z):
    """Half width of the stage's egg-shaped torso at (x, z) - lets the folded wing lie ON the surface."""
    cx, cz = -.01 * kb, .46 * kb * kz
    rx, ry, rz = .36 * kb, .35 * kb, .46 * kb * kz
    t = 1 - ((x - cx) / rx) ** 2 - ((z - cz) / rz) ** 2
    return ry * math.sqrt(max(t, .02))


def folded_wing(b, sg, kb, kz):
    """Stage-3 wing folded like a perched bird's (user 2026-11-18): hangs at the side of the body, the leading edge runs from the shoulder
    down-back, three overlapping rows of feathers lie flat on the flank and point BACK (primaries longest, coverts short on top)."""
    pn = 'p' if sg > 0 else 'n'
    b.grp = 'wingf_' + pn
    x0, z0 = .10, .76 * kb * kz - .03
    arm = (.34, .50)                                      # (back, down) of the wrist from the shoulder

    def pt(u, v, off):
        x, z = x0 - u, z0 - v
        return V((x, sg * (body_y(kb, kz, x, z) + off), z))
    b.L(tuple(pt(0, 0, .045)), tuple(pt(arm[0], arm[1], .045)), .05, .04, 'wing', seg=8)
    SE(b, x0, sg * (body_y(kb, kz, x0, z0) + .01), z0, .10, .08, .12, 'wing', e=.9)
    rows = (                                              # n, length, width, offset, mats, angle at the wrist, angle at the shoulder, t0
        (9, .60, .115, .060, ("wing2", "wing2", "crys2"), 62, 78, .30),
        (10, .50, .125, .048, ("wing", "wing2", "wing2"), 68, 82, .10),
        (8, .30, .120, .036, ("wing", "wing", "wing2"), 76, 86, .04),
    )
    for n, ln, wd, off, mats, a_w, a_s, t0 in rows:
        for i in range(n):
            t = t0 + (1.0 - t0) * i / (n - 1)
            u, v = arm[0] * t, arm[1] * t
            a = math.radians(a_w + (a_s - a_w) * (1 - t))
            p0 = pt(u, v, off)
            p1 = pt(u + ln * math.cos(a), v + ln * math.sin(a), off)
            d = p1 - p0
            mm = mats if i % 2 == 0 else ('wing' if mats[0] == 'wing2' else 'wing2', 'wing' if mats[1] == 'wing2' else 'wing2', mats[2])    # neighbours alternate light/dark so single feathers read
            gr.feather(b, p0, d.normalized(), d.length, wd * .86, .03, mm, (0, sg, 0), taper=(1, .9, .5))


def feather_wing(b, sg, kb, kz):
    """Stage-3 side wing: arm from the shoulder up and out to a wrist, two rows of long flat ice feathers fanned along it
    (long outer row, shorter inner row behind it, light crystal tips). No crystals on top of the wing (user)."""
    b.grp = 'wing_' + ('p' if sg > 0 else 'n')
    S = V((-.02, sg * .28 * kb, .76 * kb * kz))
    W = V((-.10, sg * (.28 * kb + .70), .76 * kb * kz + .34))
    pn = 'p' if sg > 0 else 'n'
    E = S + (W - S) * .5                                 # elbow: the wing folds here (inner = wing_, outer = wingo_)
    b.L(tuple(S), tuple(E), .055, .045, 'wing', seg=8)
    b.grp = 'wingo_' + pn
    b.L(tuple(E), tuple(W), .045, .035, 'wing', seg=8)
    b.grp = 'wing_' + pn
    for k in range(6):                                   # shoulder -> upper arm: ONE tapering sleeve, no step
        t = k / 5 * .5
        P = S + (W - S) * t
        f_ = 1 - k / 5
        SE(b, P.x, P.y, P.z - .01, .06 + .07 * f_, .065 + .075 * f_, .08 + .09 * f_, 'wing', e=.9)
    for i in range(4):                                   # covert feathers: short rounded feathers lying over the joint, hiding the seam
        t = .06 + .13 * i
        P = S + (W - S) * t + V((.03, 0, .0))
        th = math.radians(-30 - 22 * i)
        gr.feather(b, P, V((-.02, sg * math.cos(th), math.sin(th))), .30 - .02 * i, .075, .035, ('wing', 'wing', 'wing2'), (1, 0, 0), taper=(1, .95, .6))
    for row, (n, base_len, nx, mats) in enumerate(((10, .98, -.05, ('wing', 'wing2', 'crys2')), (9, .70, -.12, ('wing2', 'wing', 'crys')))):
        for i in range(n):
            u = 1.0 - .80 * i / (n - 1)                  # root: wrist -> shoulder
            root = S + (W - S) * u + V((nx, 0, 0))
            b.grp = ('wingo_' if u >= .55 else 'wing_') + pn
            th = math.radians(6 - 88 * (1 - u) / .8 - (0 if row == 0 else 6))   # wrist feathers point out/up, shoulder ones hang down
            ln = base_len * (.80 + .35 * math.sin(math.pi * (.2 + .6 * i / (n - 1))))
            d = V((-.05, sg * math.cos(th), math.sin(th)))
            gr.feather(b, root, d, ln, .088 if row == 0 else .08, .035, mats, (1, 0, 0), taper=(1, .92, .45))


def stage0(b):
    c, r = torso(b, .92, 1.38, .95, cute=True)
    for sg in (-1, 1):
        paddle(b, sg, (.0, .28, .66), (.02, .55, -1), .50, .11)


def stage1(b):
    kb, kz = 1.18, 1.26
    c, r = torso(b, kb, 1.05, kz)
    cheeks(b, c, r, 2, .28)
    crown(b, c, r, 7, .62)
    for sg in (-1, 1):
        b.grp = 'body'
        paddle(b, sg, (.0, .30 * kb, .76 * kb * kz), (.02, .42, -1), 1.02, .18)
    b.grp = 'tail'
    for k, (dy, dz) in enumerate(((-.4, .7), (0, 1), (.4, .7))):
        cry(b, (-.42 * kb, 0, .15 * kb), (-.8, dy, dz), .20, .04, 'crys' if k != 1 else 'crys2')


def stage2(b):
    kb, kz = 1.40, 1.36
    c, r = torso(b, kb, 1.0, kz)
    cheeks(b, c, r, 3, .46)
    crown(b, c, r, 11, 1.0)
    for sg in (-1, 1):                                   # swept-back horn crystals above the eyes
        cry(b, (c[0] - .06, sg * r[1] * .72, c[2] + r[2] * .50), (-.7, sg * .9, .7), .30, .045, 'crys2')
    b.grp = 'body'
    for k in range(7):                                   # crystal necklace round the base of the head
        a = math.radians(-64 + k * 21.3)
        p = V((c[0] + r[0] * .70 * math.cos(a), r[1] * .92 * math.sin(a), c[2] - r[2] * .86))
        cry(b, p, (.45 * math.cos(a), .45 * math.sin(a), -.9), .12 + .06 * (k == 3), .028, 'crys2' if k % 2 else 'crys')
    root = V((-.04, .30 * kb, .76 * kb))
    wd = V((-.05, 1, -.30)).normalized()
    for sg in (-1, 1):
        b.grp = 'body'
        if not os.environ.get('PG_ONLY_FOLDED'):
            feather_wing(b, sg, kb, kz)
        if WITH_FOLDED:
            folded_wing(b, sg, kb, kz)
    b.grp = 'tail'
    for k, (dy, dz) in enumerate(((-.55, .6), (-.2, .9), (.2, .9), (.55, .6))):
        cry(b, (-.44 * kb, 0, .16 * kb), (-.8, dy, dz), .28 - .04 * (k in (0, 3)), .045, 'crys' if k % 2 == 0 else 'crys2')


STAGES = {0: stage0, 1: stage1, 2: stage2}
BASE = dict(blush='#f7a8b8', body='#7cbbea', head='#a4d6f6', body2='#d2eefc', belly='#f3fbff', belly2='#ffffff', mask='#4f9bd6', beak='#5eaee2', beak2='#4a95cc', feet='#5aa4dc',            wing='#6fb6e8', wing2='#b6e6fa', crys='#8ff4f2', crys2='#e2fffe', dark='#0e2234', white='#ffffff', eyewhite='#eaf8ff', brow='#9fd4f4')


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stages', default='0,1,2')
    ap.add_argument('--views', default='front')
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--size', type=int, default=560)
    ap.add_argument('--fast', action='store_true')
    ap.add_argument('--cached', action='store_true')
    a = ap.parse_args(argv)
    lw.FAST = a.fast
    lw.STAGES, lw.BASE = STAGES, BASE
    os.makedirs(a.out, exist_ok=True)
    import traceback
    for st in [int(s) for s in a.stages.split(',')]:
        try:
            lw.render_all(st, a.out, a.views.split(','), a.samples, a.size, a.cached)
        except Exception:
            print('FAILED', st)
            traceback.print_exc()


if __name__ == '__main__':
    main()
