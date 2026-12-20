"""Plant chameleon starter line (3 stages): sprout chameleon -> bloom chameleon -> grove chameleon.
From docs/reference/chameleon_sheet.jpg, voxel style (goat.py / tiger.py pattern).

    blender --background --python tool/blender/chameleon.py -- --out docs/renders/monsters/chameleon_v1 [--stages 0,1,2] [--views q,front,side,back]

Axes: x forward (head), y sideways, z up. Pastel gradient body (head mint -> rump lilac), turret eyes with a dark pupil and ONE highlight voxel,
spiral tail in the side plane, stage 2 ferns/flowers/vines/spots, stage 3 wooden legs + tail, coral crown, flower on the forehead.
Everything is built at unit scale and scaled per stage at the end (ground stays z = 0). Nothing floats: every part is rooted in the body.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import griffin as g  # noqa: E402
import owl as ow  # noqa: E402
import phoenix as ph  # noqa: E402
import phoenix3 as p3  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

V = Vector
SE = g.SE

TALL = 1.0                              # torso height multiplier per stage
DZ = 0.0                                # body lift offset per stage (negative = lower body, shorter legs)
NS = 12                                 # gradient slices
X0, X1 = -.34, .30                      # torso extent


# ── body profile ─────────────────────────────────────────────────────────────────────────────
def prof(x, fat=1.0):
    u = (x + .04) / .34
    ry = .135 * fat * (1 - .30 * u * u)
    rz = .19 * fat * TALL * (1 - .38 * u * u)
    zc = .36 + DZ + .03 * max(0.0, 1 - u * u)
    return ry, rz, zc


def top(x, fat=1.0):
    ry, rz, zc = prof(x, fat)
    return zc + rz


def helix(b, x0, x1, turns, a0, mat, r, fat=1.0, off=1.06, n=26, mat2=None):
    """A vine winding round the torso: tube through points on the (slightly enlarged) body cross-section."""
    P = []
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        a = a0 + turns * 2 * math.pi * t
        ry, rz, zc = prof(x, fat)
        P.append((x, ry * off * math.sin(a), zc + rz * off * math.cos(a)))
    for i in range(n):
        b.L(P[i], P[i + 1], r, r * .9, mat2 if (mat2 and i % 5 == 4) else mat, seg=6)


def flank_vine(b, sg, z0, amp, waves, ph, mat, r, fat=1.0, x0=.26, x1=-.30, off=1.07, n=30, mat2=None, leaves=True):
    """Wavy vine lying along the flank (horizontal S-curve), hugging the body surface; z0/amp in units of rz around the centre line."""
    P = []
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        ry, rz, zc = prof(x, fat)
        q = max(-.92, min(.92, z0 + amp * math.sin(t * waves * 2 * math.pi + ph)))
        P.append((x, sg * ry * off * math.sqrt(1 - q * q), zc + rz * q * off))
    for i in range(n):
        b.L(P[i], P[i + 1], r, r * .92, mat2 if (mat2 and i % 6 == 5) else mat, seg=6)
        if leaves and i % 5 == 2:
            d = V((-.1, sg * .8, .6 if (i // 5) % 2 else -.1)).normalized()
            g.tri_feather(b, V(P[i]), d, V((1, 0, 0)), .06, .022, .02, 'fern2')


def drape(b, p0, p1, p2, r, mat, mat2=None, n=10, leaves=True):
    """Hanging vine: quadratic Bezier p0 -> p2 pulled through p1 (sag), leaves along it."""
    P0, P1, P2 = V(p0), V(p1), V(p2)
    pts = [(1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2 for t in [i / n for i in range(n + 1)]]
    for i in range(n):
        b.L(tuple(pts[i]), tuple(pts[i + 1]), r, r * .92, mat2 if (mat2 and i % 4 == 3) else mat, seg=6)
        if leaves and i % 3 == 1:
            d = V((-.2, (1 if pts[i].y > 0 else -1) * .9, -.3)).normalized()
            g.tri_feather(b, pts[i], d, V((1, 0, 0)), .07, .026, .02, 'fern2')
    return pts


def wind(b, pts, rad, turns_step, r, mat, mat2=None):
    """Vine winding round a tube that runs through pts (rad = tube radius at the start, shrinks to 40%)."""
    n = len(pts)
    prev = None
    for i in range(1, n - 1):
        t = (pts[i + 1] - pts[i - 1]).normalized()
        nn = V((-t.z, 0, t.x))
        if nn.length < .01:
            nn = V((0, 0, 1))
        nn.normalize()
        a = i * turns_step
        rr = rad * (1 - .6 * i / n) * 1.12
        q = pts[i] + nn * math.cos(a) * rr + V((0, 1, 0)) * math.sin(a) * rr
        if prev is not None:
            b.L(tuple(prev), tuple(q), r, r * .9, mat2 if (mat2 and i % 7 == 6) else mat, seg=6)
        prev = q


def fern(b, base, d, ln, mats, side_phi=.8, pairs=6, tilt=1.0):
    """Fern frond: arched rachis + alternating triangular leaflets, shrinking to the tip."""
    base = V(base)
    D = V(d).normalized()
    arch = V((-.5, D.y * 1.2, -1.0)).normalized() * tilt
    pts = [base + D * ln * (i / (pairs + 1)) + arch * ln * .40 * (i / (pairs + 1)) ** 2 for i in range(pairs + 2)]
    for i in range(len(pts) - 1):
        b.L(tuple(pts[i]), tuple(pts[i + 1]), .014 * ln / .4 + .004, .010, mats[0], seg=6)
    for i in range(1, len(pts)):
        t = i / (len(pts) - 1)
        T = (pts[min(i + 1, len(pts) - 1)] - pts[i - 1]).normalized()
        w = V((math.sin(side_phi), math.cos(side_phi), 0))
        w = (w - T * w.dot(T)).normalized()
        ll = ln * .30 * (1 - .75 * t) + .03
        for sg in (-1, 1):
            dd = (w * sg * .95 + T * .55).normalized()
            g.tri_feather(b, pts[i], dd, T, ll, ll * .30, .012, mats[1] if (i + (sg > 0)) % 2 else mats[0])
    q = pts[-1]
    g.tri_feather(b, q, (q - pts[-2]).normalized(), V((0, 1, 0)), ln * .17, ln * .05, .012, mats[1])


def flower(b, c, r, nrm, mats, n=5):
    """Flower: yellow centre + n petals in the plane perpendicular to nrm, sitting on the surface at c."""
    c = V(c)
    nrm = V(nrm).normalized()
    ref = V((0, 0, 1)) if abs(nrm.z) < .9 else V((1, 0, 0))
    u = nrm.cross(ref).normalized()
    v = nrm.cross(u).normalized()
    for i in range(n):
        a = 2 * math.pi * i / n
        p = c + (u * math.cos(a) + v * math.sin(a)) * r * .82 + nrm * r * .12
        b.E(p.x, p.y, p.z, r * .52, r * .52, r * .52, mats[i % 2 if len(mats) > 2 else 0])
    p = c + nrm * r * .30
    b.E(p.x, p.y, p.z, r * .42, r * .42, r * .42, mats[-1])


def coral(b, p, d, ln, r, depth, mats, rng):
    """Branching coral antler: forks in the yz plane, tapering, bud on every tip."""
    p, d = V(p), V(d).normalized()
    q = p + d * ln
    b.L(tuple(p), tuple(q), r, r * .74, mats[depth % 2], seg=7)
    if depth == 0:
        b.E(q.x, q.y, q.z, r * 1.5, r * 1.5, r * 1.5, mats[2 + int(rng.random() * 2)])
        return
    for a in (-.62, .62):
        d2 = Matrix.Rotation(a + rng.uniform(-.12, .12), 3, 'X') @ Matrix.Rotation(rng.uniform(-.25, .25), 3, 'Y') @ d
        coral(b, q, d2, ln * .70, r * .74, depth - 1, mats, rng)
    if depth >= 2:
        coral(b, q, d, ln * .62, r * .70, depth - 2, mats, rng)


def leaf(b, p, d, ln, wd, mat, mat2):
    """Pointed leaf: two crossed flat triangles (readable from front and side)."""
    p = V(p)
    for ac in (V((0, 1, 0)), V((1, 0, 0))):
        g.tri_feather(b, p, d, ac, ln, wd, .02, mat)
    g.tri_feather(b, p + V(d).normalized() * ln * .1, d, V((0, 1, 0)), ln * .7, wd * .45, .026, mat2)


# ── parts ─────────────────────────────────────────────────────────────────────────────────────
def body(b, st, fat):
    b.grp = 'body'
    n = NS
    dx = (X1 - X0) / n
    for i in range(n):
        x = X0 + (i + .5) * dx
        ry, rz, zc = prof(x, fat)
        gi = min(NS - 1, int(NS * .9999 * (X1 - x) / (X1 - X0)))                 # head end = g0 ... rump = g5
        SE(b, x, 0, zc, dx * .95, ry, rz, 'g%d' % gi, e=.95, ex=.9)
    SE(b, -.02, 0, .22 + DZ, .27, .09 * fat, .06, 'belly', e=.8)                                      # cream belly band
    b.L((.26, 0, .43 + DZ), (.37, 0, .50 + DZ), .115 * fat, .088, 'g0', seg=10)                              # neck


def head(b, st, hk, cfg):
    b.grp = 'head'
    E, L = b.E, b.L
    hc = V((.42, 0, .52 + DZ + .02 * (st == 0)))

    def hp(dx, dy, dz):
        return (hc.x + dx * hk, dy * hk, hc.z + dz * hk)

    def he(dx, dy, dz, rx, ry, rz, m, rot=None):
        p = hp(dx, dy, dz)
        E(p[0], p[1], p[2], rx * hk, ry * hk, rz * hk, m, rot)

    SE(b, *hp(0, 0, -.01), .15 * hk, .098 * hk, .115 * hk, 'head', e=.9)
    SE(b, *hp(.09, 0, -.035), .09 * hk, .085 * hk, .068 * hk, 'head', e=.92)                         # snout
    b.grp = 'jaw'
    SE(b, *hp(.10, 0, -.10), .14 * hk, .088 * hk, .068 * hk, 'chin', e=.8)                         # lighter lower jaw (own group: opens)
    b.grp = 'head'
    cs = cfg['casque']
    SE(b, *hp(-.08, 0, .07 + .02 * cs), (.07 + .04 * cs) * hk, .04 * hk, (.05 + .05 * cs) * hk, 'casque', e=.7)
    for sg in (-1, 1):                                                                              # smile + corner tick
        L(hp(.02, sg * .093, -.045), hp(.19, sg * .066, -.066), .011 * hk, .011 * hk, 'dark', seg=6)
        he(.015, sg * .096, -.03, .014, .012, .02, 'dark')
    L(hp(.225, -.05, -.062), hp(.225, .05, -.062), .010 * hk, .010 * hk, 'dark', seg=6)
    for sg in (-1, 1):
        he(.215, sg * .022, -.016, .012, .012, .012, 'nostril')
    # turret eyes: tinted socket bulb + the PHOENIX eye recipe on its outer face (owl.eyes: dark eye, outer patch, brow, 1 highlight voxel)
    er = cfg['eye']
    for sg in (-1, 1):
        b.grp = 'eye_' + ('p' if sg > 0 else 'n')
        he(.02, sg * .10, .05, er, er, er, 'eyering')
    ex = hp(.075, .0, .055)
    for sg in (-1, 1):                                                                              # concentric ring BEHIND the phoenix eye (eye pokes through it)
        b.grp = 'eye_' + ('p' if sg > 0 else 'n')
        he(.05, sg * .112, .055, .035, .062, .072, 'iris')
    ow.eyes(b, (ex[0], .118 * hk, ex[2]), .44 * hk * er / .068, wy=.10, tilt=.0, bk=.5, bz=.075, pk=.9)
    b.grp = 'head'
    return hp


def legs(b, st, cfg):
    f = cfg['leg_w']
    for sg in (-1, 1):
        for x, hind in ((.20, False), (-.22, True)):
            b.grp = ('legh_' if hind else 'legf_') + ('p' if sg > 0 else 'n')
            S = (x, sg * .10, .33 + DZ)
            Eb = (x + .02, sg * .23 * f, .14 + DZ * .5)
            W = (x + .04, sg * .21 * f, .045)
            m1, m2 = ('leg', 'leg') if st < 2 else ('wood', 'wood')
            b.L(S, Eb, (.076 if st < 2 else .068) * f, .058 if st < 2 else .075, m1, seg=8)
            b.L(Eb, W, .058 if st < 2 else .075, .048 if st < 2 else .068, m2, seg=8)
            if st == 2:
                b.E((S[0] + Eb[0]) / 2, (S[1] + Eb[1]) / 2 + sg * .03, (S[2] + Eb[2]) / 2 + .03, .06, .045, .05, 'moss')
                b.E(Eb[0], Eb[1] + sg * .05, Eb[2] - .02, .05, .04, .045, 'moss')
            SE(b, x + .07, sg * .20 * f, .03, .075, .05, .03, 'foot' if st < 2 else 'wood2', e=.8)
            for dy in (-.035, .035):                                                                 # two forward toes
                b.E(x + .135, sg * .20 * f + dy, .028, .032, .026, .024, 'toe' if st < 2 else 'wood2')
            b.E(x - .02, sg * .20 * f, .028, .03, .03, .024, 'toe' if st < 2 else 'wood2')            # rear toe


def tail(b, st, cfg):
    """Spiral in the xz plane behind the rump, base rooted in the torso."""
    b.grp = 'tail'
    R0, R1, turns = cfg['spiral']
    r0, r1 = cfg['tail_r']
    th0 = math.radians(20)
    rump = V((X0 + .03, 0, .40 + DZ))
    C = rump - V((math.cos(th0), 0, math.sin(th0))) * R0
    pts = []
    n = int(turns * 26)
    for i in range(n + 1):
        t = i / n
        th = th0 - turns * 2 * math.pi * t
        R = R0 + (R1 - R0) * t ** .9
        pts.append(V((C.x + R * math.cos(th), 0, C.z + R * math.sin(th))))
    for i in range(n):
        t = i / n
        m = 'tail' if int(t * turns * 2) % 2 == 0 else 'tail2'
        r = r0 + (r1 - r0) * t
        b.L(tuple(pts[i]), tuple(pts[i + 1]), r, r * .96, m, seg=8)
    b.L((X0 + .10, 0, .41 + DZ), tuple(pts[0]), r0 * 1.1, r0, 'tail', seg=8)                              # root into the rump
    return pts


def dorsal(b, st, fat, mats, ln, half, xs):
    b.grp = 'body'
    for i, x in enumerate(xs):
        z = top(x, fat) - .012
        g.tri_feather(b, V((x, 0, z)), V((-.18, 0, 1)), V((1, 0, 0)), ln * (1 - .15 * (i % 2)), half, .03, mats[i % len(mats)])


def crown_nubs(b, hp, st):
    b.grp = 'head'
    for i, (dx, dy) in enumerate(((-.06, .0), (-.01, .05), (-.01, -.05), (.04, .0))):
        p = hp(dx, dy, .07)
        g.tri_feather(b, V(p), V((-.15, dy * 3.0, 1)), V((1, 0, 0)) if i % 2 == 0 else V((0, 1, 0)), .08 + .01 * (i % 2), .028, .03,
                      'spk' if i % 2 == 0 else 'spk2')


def spots(b, st, fat, rng, n):
    b.grp = 'body'
    for sg in (-1, 1):
        for i in range(n):
            x = rng.uniform(-.28, .22)
            ry, rz, zc = prof(x, fat)
            a = rng.uniform(.3, 2.3)
            y = sg * ry * 1.0 * math.sin(a)
            z = zc + rz * math.cos(a) * 1.0
            r = rng.uniform(.03, .05)
            b.E(x, y, z, r * 1.1, r * .5, r, 'spot' if i % 3 else 'spot2')


# ── stages ────────────────────────────────────────────────────────────────────────────────────
CFG = {
    0: dict(s=.78, hk=1.42, fat=1.0, eye=.072, casque=0, leg_w=.95, spiral=(.19, .035, 1.9), tail_r=(.062, .026)),
    1: dict(s=.95, hk=1.3, fat=1.05, eye=.068, casque=1, leg_w=1.0, spiral=(.22, .04, 1.9), tail_r=(.070, .028)),
    2: dict(s=1.10, hk=1.28, fat=1.25, eye=.070, casque=2, leg_w=1.35, spiral=(.27, .045, 2.1), tail_r=(.10, .036)),
}


def build(b, st):
    global DZ, TALL
    DZ = {0: 0.0, 1: 0.0, 2: -.03}[st]
    TALL = {0: 1.0, 1: 1.08, 2: 1.28}[st]
    cfg = CFG[st]
    fat = cfg['fat']
    rng = random.Random(7 + st)
    body(b, st, fat)
    legs(b, st, cfg)
    hp = head(b, st, cfg['hk'], cfg)
    pts = tail(b, st, cfg)
    xs_back = [.22, .13, .04, -.05, -.14, -.23]

    if st == 0:
        dorsal(b, st, fat, ('spine', 'spine2'), .10, .034, [.20, .12, .04, -.04, -.12, -.20, -.27])
        crown_nubs(b, hp, st)
        b.grp = 'tail'
        e = pts[-1]
        g.tri_feather(b, e, (pts[-1] - pts[-3]).normalized(), V((0, 1, 0)), .06, .02, .02, 'spk')     # little leaf at the tail tip
    elif st == 1:
        dorsal(b, st, fat, ('spine', 'spine2'), .12, .038, [.20, .12, .04, -.04, -.12, -.20, -.27])
        spots(b, st, fat, rng, 16)
        # leaf crest on the forehead + flowers on head/back
        b.grp = 'head'
        p = hp(-.02, 0, .09)
        leaf(b, p, V((-.15, 0, 1)), .2, .045, 'fern', 'fern2')
        for (dx, dy, dz, rr, nrm, mt) in ((-.08, .05, .07, .05, (-.1, .5, 1), ('pet', 'pet', 'cen')), (-.10, -.05, .06, .042, (-.1, -.5, 1), ('pet2', 'pet2', 'cen'))):
            pp = hp(dx, dy, dz)
            flower(b, pp, rr, nrm, mt)
        b.grp = 'body'
        for i, x in enumerate((.20, .09, -.02, -.13, -.23)):
            sg = 1 if i % 2 == 0 else -1
            fern(b, (x, sg * .03, top(x, fat) - .03), (-.35, sg * .22, 1), .40 - .03 * i, ('fern', 'fern2'), pairs=6, side_phi=.5 + .2 * i)
        for (x, y, rr, mt) in ((.27, .0, .065, ('pet2', 'pet2', 'cen')), (.22, .07, .055, ('pet', 'pet', 'cen')), (.22, -.07, .05, ('pet', 'pet2', 'cen')), (.15, .0, .06, ('pet2', 'pet', 'cen'))):
            flower(b, (x, y, top(x, fat) + .0), rr, (0, y * 4, 1), mt)
        flower(b, (.10, .045, top(.10, fat) - .0), .055, (0, .4, 1), ('pet', 'pet', 'cen'))
        flower(b, (-.08, -.05, top(-.08, fat) - .0), .05, (0, -.4, 1), ('pet2', 'pet2', 'cen'))
        flower(b, (-.20, .03, top(-.20, fat) - .0), .045, (0, .3, 1), ('pet', 'pet', 'cen'))
        helix(b, .22, -.30, .8, 2.4, 'vine', .02, fat, mat2='vine2')
        for sg in (-1, 1):
            flank_vine(b, sg, .1, .35, 1.5, 0.0 if sg > 0 else 2.0, 'vine', .018, fat, mat2='vine2')
        # vine climbing the tail
        for i in range(0, len(pts) - 2, 2):
            b.L(tuple(pts[i] + V((0, .045, .0))), tuple(pts[i + 2] + V((0, .045, 0))), .012, .011, 'vine', seg=6)
    else:
        dorsal(b, st, fat, ('spine', 'spine2'), .11, .036, [.22, .13, .04, -.05, -.14, -.23])
        spots(b, st, fat, rng, 5)
        # wooden lower body (rear) with moss
        b.grp = 'body'
        SE(b, -.06, 0, .25 + DZ, .30, .135 * fat, .085, 'wood', e=.85)
        SE(b, -.06, 0, .20 + DZ, .26, .115 * fat, .055, 'wood2', e=.85)
        for (x, y, z) in ((-.20, .13, .34), (-.05, .14, .30), (-.28, -.12, .36), (-.10, -.14, .28), (.20, .12, .18), (.20, -.12, .18)):
            b.E(x, y, z, .05, .035, .035, 'moss')
        # fern comb along the spine + flowers
        for i, x in enumerate((.24, .16, .08, 0.0, -.08, -.16, -.24)):
            sg = 1 if i % 2 == 0 else -1
            fern(b, (x, 0, top(x, fat) - .035), (-.28, sg * .40, 1), .55 - .02 * i, ('fern', 'fern2'), pairs=7, side_phi=.6 + .15 * i)
        for sg in (-1, 1):                                                                           # fans over the rump + tail root, hips
            fern(b, (-.26, sg * .05, top(-.26, fat) - .04), (-1.0, sg * .45, .55), .48, ('fern', 'fern2'), pairs=7, side_phi=1.1)
            fern(b, (-.12, sg * .10, top(-.12, fat) - .05), (-.35, sg * 1.0, .25), .30, ('fern2', 'fern'), pairs=6, side_phi=.9, tilt=1.5)
        for (x, y) in ((.12, .05), (-.02, -.06), (-.16, .05), (-.26, -.04)):
            flower(b, (x, y, top(x, fat) + .005), .06, (0, y * 5, 1), ('pet', 'pet2', 'cen'))
        for (x, y) in ((.22, .06), (.20, -.07), (.10, .0)):
            flower(b, (x, y, top(x, fat) + .005), .075, (0, y * 5, 1), ('pet2', 'pet', 'cen'))
        # flank crystals
        for sg in (-1, 1):
            for i, x in enumerate((.16, .06, -.04, -.14)):
                ry, rz, zc = prof(x, fat)
                g.tri_feather(b, V((x, sg * ry * .93, zc + rz * .3)), V((-.2, sg * 1, .55)).normalized(), V((1, 0, 0)), .10 - .008 * i, .030, .03, 'crys')
        helix(b, .24, -.30, .9, 2.3, 'vine', .026, fat, mat2='vine2')
        for sg in (-1, 1):
            flank_vine(b, sg, .35, .30, 1.6, 0.0 if sg > 0 else 1.7, 'vine', .026, fat, mat2='vine2')
            flank_vine(b, sg, -.25, .28, 1.3, 2.4 if sg > 0 else .6, 'vine2', .022, fat, mat2='vine')
            for (x, q) in ((.12, .0), (-.08, .2), (-.22, -.1)):
                ry, rz, zc = prof(x, fat)
                b.E(x, sg * ry * 1.03, zc + rz * q, .06, .03, .045, 'moss')
        # hanging vines: back -> over the flank -> round the leg
        f = cfg['leg_w']
        for sg in (-1, 1):
            for x, xe in ((.20, .22), (.02, .22), (-.18, -.20)):
                ry, rz, zc = prof(x, fat)
                drape(b, (x, sg * .03, zc + rz * .95), (x - .06, sg * ry * 1.55, zc + rz * .1), (xe, sg * .23 * f, .16 + DZ * .5), .022, 'vine', 'vine2')
        # tail: vines winding round the spiral + moss clumps
        wind(b, pts, cfg['tail_r'][0], .55, .018, 'vine', 'vine2')
        wind(b, pts, cfg['tail_r'][0], .55 + 3.1 / 4, .016, 'vine2', 'vine')
        for i in (3, 11, 19, 27, 35, 43, 51):
            if i < len(pts):
                p = pts[i]
                b.E(p.x, p.y + .06, p.z, .06, .04, .06, 'moss')
                b.E(p.x, p.y - .06, p.z, .05, .035, .05, 'moss')
        # leg vines + moss
        for sg in (-1, 1):
            for x in (.20, -.22):
                b.grp = ('legf_' if x > 0 else 'legh_') + ('p' if sg > 0 else 'n')
                S0 = V((x, sg * .10, .33 + DZ))
                E0 = V((x + .02, sg * .23 * cfg['leg_w'], .14 + DZ * .5))
                lp = [S0 + (E0 - S0) * (i / 8) for i in range(9)]
                wind(b, lp, .085, .9, .016, 'vine', 'vine2')
        # head: coral crown (rooted on the casque), forehead flower
        b.grp = 'head'
        for k, y in enumerate((-.10, -.05, .05, .10)):
            base = hp(-.07 - .01 * (abs(y) > .05), y, .13)
            dd = V((-.25, y * 11.0, .5))
            coral(b, base, dd, .23 - .05 * (k == 2), .034, 2, ('coralA', 'coralB', 'bud', 'bud2'), rng)
        flower(b, hp(.05, 0, .095), .06, (.5, 0, 1), ('pet', 'pet2', 'cen'), n=6)
        # ear-side leaves
        for sg in (-1, 1):
            p = hp(-.12, sg * .06, .03)
            g.tri_feather(b, V(p), V((-.5, sg * .9, .35)).normalized(), V((0, 0, 1)), .14, .045, .028, 'fern2')
        # chin tuft of moss
        b.E(*hp(.0, 0, -.10), .05 * cfg['hk'], .045, .03, 'moss')
    # scale the whole creature for this stage (ground stays at z = 0)
    s = cfg['s']
    for o in b.objs:
        o.location = o.location * s
        o.scale = o.scale * s


def lerp_hex(stops, t):
    f = t * (len(stops) - 1)
    i = min(int(f), len(stops) - 2)
    a, c = stops[i], stops[i + 1]
    u = f - i
    h = lambda q: [int(q[k:k + 2], 16) for k in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(h(a)[k] + (h(c)[k] - h(a)[k]) * u) for k in range(3))


def pal_for(st):
    pl = dict(
        g0='#62d68e', g1='#7ede84', g2='#9ce47a', g3='#b8e878', g4='#8ed888', g5='#74cc98',
        belly='#eaf2b8', head='#6edc94', chin='#bfe9a4', casque='#8ee8a0', leg='#5ccf88', foot='#52c47e', toe='#46b872',
        tail='#a89a5c', tail2='#cbb877', spine='#c4f4a8', spine2='#9ae48c', spk='#f2a463', spk2='#b69be8',
        dark='#2e2540', white='#ffffff', nostril='#5a7d70', brow='#3fae6c', eyewhite='#fdf3c8', eyering='#c6a8ec', iris='#f4b6d8',
        fern='#53b04e', fern2='#86cf62', vine='#4fa844', vine2='#3a8a3a', pet='#f48cc0', pet2='#ffb064', cen='#ffe070',
        spot='#c7a2e8', spot2='#f4a4c6', wood='#7a5a3c', wood2='#5e4430', moss='#4f8a3a', crys='#b890e0',
        coralA='#f4a0b8', coralB='#f7c8a0', bud='#ffe070', bud2='#e888e0',
    )
    if st == 1:
        pl.update(g0='#6ed890', g1='#8ae084', g2='#a8e47c', g3='#c2e67a', g4='#9edc84', g5='#80d094', head='#74dc92',
                  leg='#62d08a', foot='#58c680', toe='#4cba74', tail='#9a9a58', tail2='#7e8a48', eyering='#d4b6f4', iris='#f4a8d0')
    if st == 2:
        pl.update(g0='#66d48c', g1='#7ad684', g2='#72cc86', g3='#68c488', g4='#62bc8c', g5='#68c094', head='#70d88c', belly='#d8eaa8',
                  leg='#5cc080', tail='#7a5a3c', tail2='#5e4430', eyering='#f3a6d2', iris='#ee4a9c', casque='#86e096')
    stops = [pl['g%d' % i] for i in range(6)]
    for i in range(NS):
        pl['g%d' % i] = lerp_hex(stops, i / (NS - 1))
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
        K.render(os.path.join(out, 'chameleon_s%d_%s.png' % (st, v)))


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
