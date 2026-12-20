"""Plant frog starter line (3 stages): tadpole-tail frog -> moss frog with branch antlers -> grove toad.
From docs/reference/frog_sheet.jpg, voxel style (chameleon.py / tiger.py pattern).

    blender --background --python tool/blender/frog.py -- --out docs/renders/monsters/frog_v1 [--stages 0,1,2] [--views front,q,side,back]

Axes: x forward (head), y sideways, z up. Stage 1: olive frog, spike on the head, flat teal tadpole tail.
Stage 2: no tail, moss ruff round the neck, two wooden antlers with pink flowers, cyan crystals on legs.
Stage 3: bigger toad, moss blanket + flowers over the back, wide antler crowns with hanging moss.
Built at unit scale and scaled per stage (ground stays z = 0). Nothing floats: every part is rooted in the body.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chameleon as ch  # noqa: E402  (fern, flower, coral, drape helpers)
import griffin as g  # noqa: E402
import owl as ow  # noqa: E402
import phoenix as ph  # noqa: E402
import phoenix3 as p3  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

V = Vector
SE = g.SE

# ── nature layer: leaves / moss / flowers / crystals / vines are NOT voxels. In --noflora mode they are only recorded here
#    (position, direction, size) and exported per view as anchors; the app draws them live (realistic, swaying, glowing).
REC = False
NAT = []
LEAF_M, MOSS_M, PET_M, CRYS_M = ('fern', 'fern2'), ('moss', 'moss2'), ('pet', 'pet2', 'cen'), ('crys', 'crys2')


def _rec(b, kind, **kw):
    kw['kind'] = kind
    kw['grp'] = getattr(b, 'grp', 'body')
    NAT.append(kw)


_tri0 = g.tri_feather


def _tri(b, p, d, across, length, half, thick, m):
    if REC and m in LEAF_M:
        _rec(b, 'leaf', p=tuple(V(p)), d=tuple(V(d).normalized()), ac=tuple(V(across).normalized()), ln=length, hw=half, m=m)
        return
    _tri0(b, p, d, across, length, half, thick, m)


g.tri_feather = _tri


def flower(b, c, r, nrm, mats, n=5):
    if REC:
        _rec(b, 'flower', p=tuple(V(c)), r=r, n=tuple(V(nrm).normalized()), m=mats[0], k=n)
        return
    ch.flower(b, c, r, nrm, mats, n)


def install(b):
    """Wrap b.E / b.L so nature materials are recorded instead of built (only while REC)."""
    oE, oL = b.E, b.L

    def E(x, y, z, rx, ry, rz, m, rot=None):
        if REC and m in MOSS_M:
            _rec(b, 'moss', p=(x, y, z), r=(rx + ry + rz) / 3, m=m)
            return
        if REC and m in CRYS_M + PET_M:
            return
        return oE(x, y, z, rx, ry, rz, m) if rot is None else oE(x, y, z, rx, ry, rz, m, rot)

    def L(p0, p1, r0, r1, m, seg=8):
        if REC and m in MOSS_M + LEAF_M:
            _rec(b, 'stem', p0=tuple(V(p0)), p1=tuple(V(p1)), r=r0, m=m)
            return
        return oL(p0, p1, r0, r1, m, seg=seg)

    b.E, b.L = E, L

# ── geometry, measured from docs/reference/frog_sheet.jpg (unit: ~ height of the head top above the ground = .55 on stage 1) ──
# All shape numbers live in CFG[st] (tuples), so tool/blender/frog_fit.py can fit them against the sheet silhouettes.
# Torso = union of smooth ellipsoids (cx, cz, rx, ry, rz).
TORSO = ((-.10, .225, .16, .165, .155), (.05, .30, .24, .170, .170), (.20, .34, .12, .160, .150))
CX, CZ = .05, .30


def prof(x, f=1.0, T=1.0):
    """Envelope of the torso ellipsoids at x: (ry, rz, zc) (used by the nature layer + blotches)."""
    top, bot, ry = -9.0, 9.0, 0.0
    for (cx, cz, rx, ry_, rz) in TORSO:
        u = (x - cx) / rx
        if abs(u) >= 1:
            continue
        s = math.sqrt(1 - u * u)
        top = max(top, cz + rz * s * T)
        bot = min(bot, cz - rz * s * T)
        ry = max(ry, ry_ * s * f)
    if top < bot:
        return .02, .02, CZ
    return ry, (top - bot) / 2, (top + bot) / 2


def sec(x, a, f, T, k=1.0):
    ry, rz, zc = prof(x, f, T)
    return (x, ry * math.sin(a) * k, zc + rz * math.cos(a) * k)


def body_z(x, y, f=1.0, T=1.0):
    ry, rz, zc = prof(x, f, T)
    return zc + rz * math.sqrt(max(1 - (y / max(ry, 1e-3)) ** 2, 0.0))


# ── parts ─────────────────────────────────────────────────────────────────────────────────────
def body(b, st, cfg):
    b.grp = 'body'
    for (cx, cz, rx, ry, rz) in cfg['torso']:
        SE(b, cx, 0, cz, rx, ry, rz, 'body', e=.95, ex=.95)
    bx, bz, brx, bry, brz = cfg['belly']
    SE(b, bx, 0, bz, brx, bry, brz, 'belly', e=.9)                                                    # cream belly


def head(b, st, cfg):
    """Rounded wedge head on the chest: dome, blunt snout pointing forward, sloping cream throat, mouth, eyes on the top corners."""
    hz = cfg['hz']
    b.grp = 'head'
    cx, rx, ry, rz, dz = cfg['sk']
    SE(b, cx, 0, hz + dz, rx, ry, rz, 'head', e=.88)                                                  # skull dome
    sx, srx, sry, srz, sdz = cfg['sn']
    SE(b, sx, 0, hz + sdz, srx, sry, srz, 'head', e=.9)                                               # blunt snout
    SE(b, sx, 0, hz + sdz - .025, srx * .93, sry * .97, .014, 'head2', e=.8)                          # lip band
    b.grp = 'jaw'
    jx, jrx, jry, jrz, jdz = cfg['jw']
    jx = min(jx, sx + srx - jrx)                                                                      # the jaw never sticks out beyond the snout
    SE(b, jx, 0, hz + jdz, jrx, jry, jrz, 'chin', e=.85)                                              # cream lower jaw
    tx, trx, try_, trz, tdz = cfg['thr']
    tx = min(tx, jx + jrx - trx - .01)
    SE(b, tx, 0, hz + tdz, trx, try_, trz, 'chin', e=.85)                                             # throat sloping down to the chest
    b.grp = 'head'
    for sg in (-1, 1):                                                                               # mouth: back to the cheek and round the snout
        b.L((cx - .12, sg * ry * .98, hz - .06), (sx - .07, sg * sry * 1.18, hz + sdz - .04), .013, .013, 'dark', seg=6)
        b.L((sx - .07, sg * sry * 1.18, hz + sdz - .04), (sx + srx * .8, sg * sry * .5, hz + sdz - .045), .013, .013, 'dark', seg=6)
        b.E(sx + srx * .6, sg * .045, hz + sdz + .035, .012, .010, .009, 'nostril')
        b.E(cx - .10, sg * ry * .99, hz - .03, .014, .010, .028, 'chin')                              # pale cheek spot
    b.L((sx + srx * .8, -sry * .5, hz + sdz - .045), (sx + srx * .8, sry * .5, hz + sdz - .045), .013, .013, 'dark', seg=6)
    eyes_fwd(b, cfg, hz)
    b.grp = 'head'
    return hz


def eyes_fwd(b, cfg, hz):
    """Eyes = the PHOENIX recipe (owl.eyes: dark eye, light outer patch, brow, ONE highlight voxel), turned toward the front, on a socket bulb at the top corner."""
    er = cfg['eye']
    ex, ey, edz = cfg['ey']
    ez = hz + edz
    cyy = ey
    for sg in (-1, 1):
        b.grp = 'eye_' + ('p' if sg > 0 else 'n')
        b.E(ex, sg * cyy, ez, er * 1.35, er * 1.3, er * 1.25, 'head2')                                # socket bulb
    oE = b.E
    cx0 = ex + .01
    cy0 = cyy + er * 1.05
    yaw = math.radians(40)

    def E2(x, y, z, rx, ry, rz, m, rot=None):                                                         # same phoenix parts, turned `yaw` toward the front
        sg = 1 if y > 0 else -1
        th = -sg * yaw
        dx, dy = x - cx0, abs(y) - cy0
        nx = cx0 + dx * math.cos(th * sg) - dy * math.sin(th * sg) * sg * sg
        ny = cy0 + dx * math.sin(th * sg) * sg + dy * math.cos(th * sg)
        r0 = rot or (0, 0, 0)
        return oE(nx, sg * ny, z, rx, ry, rz, m, (r0[0], r0[1], r0[2] + th))

    b.E = E2
    ow.eyes(b, (cx0, cyy + er * 1.05, ez), .44 * er / .068 * 1.5, wy=.06, tilt=.0, bk=.5, bz=.075, pk=1.0)
    b.E = oE


def toes(b, x, y, z, sg, n, ln, spread, mat):
    """Long flat splayed toes (outer ones almost sideways) ending in lighter round pads."""
    for k in range(n):
        t = (k - (n - 1) / 2) / ((n - 1) / 2)
        ang = t * spread + .12
        L = ln * (1 - .12 * abs(t) + .10 * (1 - abs(t)))
        p1 = (x + L * math.cos(ang), y + sg * L * math.sin(ang) * 1.0, z)
        b.L((x, y, z + .004), p1, .02, .016, mat, seg=6)
        b.E(p1[0], p1[1], p1[2], .028, .026, .014, 'pad')


def legs(b, st, cfg, rng):
    """Front arms: shoulder under the head side, elbow bowed far out, forearm back in, big splayed hand. Hind: round thigh mass, folded shin, long outward foot."""
    ar0, ar1, ar2 = cfg['ar']
    for sg in (-1, 1):
        sp = 'p' if sg > 0 else 'n'
        b.grp = 'legf_' + sp
        S = (cfg['aS'][0], sg * cfg['aS'][1], cfg['aS'][2])
        Eb = (cfg['aE'][0], sg * cfg['aE'][1], cfg['aE'][2])
        hx, hy, hl = cfg['aH']
        W = (hx - .03, sg * hy, .05)
        b.L(S, Eb, ar0, ar1, 'leg', seg=8)
        b.L(Eb, W, ar1, ar2, 'leg', seg=8)
        SE(b, hx, sg * hy, .02, .06, .05, .02, 'leg', e=.8)
        toes(b, hx + .03, sg * hy, .016, sg, 4, hl, 1.05, 'toe')
        b.grp = 'legh_' + sp
        tx, ty, tz, trx, try_, trz = cfg['hT']
        b.E(tx, sg * ty, tz, trx, try_, trz, 'leg', None)                                             # thigh mass
        K0 = (cfg['hK'][0], sg * cfg['hK'][1], cfg['hK'][2])
        A0 = (cfg['hA'][0], sg * cfg['hA'][1], cfg['hA'][2])
        hr0, hr1, hr2 = cfg['hr']
        b.L((tx, sg * ty * .9, tz + .04), K0, hr0, hr1, 'leg', seg=8)                                  # thigh to knee
        b.L(K0, A0, hr1, hr2, 'leg', seg=8)                                                          # shin folded back
        fx, fy, fl, frx = cfg['hF']
        SE(b, fx, sg * fy, .02, frx, .05, .02, 'leg', e=.8)                                           # long flat foot
        toes(b, fx + frx * .85, sg * fy, .016, sg, 4, fl, .95, 'toe')
        for i in range(4):                                                                           # leg mottling
            x = rng.uniform(tx - .02, tx + .1)
            b.E(x, sg * (ty + try_ * .85), rng.uniform(tz - .02, tz + .08), .035, .012, .03, 'blotch' if i % 2 else 'blotch2')
        if st >= 1:
            for (x, y, z, r) in ((tx + .05, sg * (ty + try_ * .95), tz + .05, .03), (K0[0] - .01, sg * (K0[1] + .05), K0[2] + .01, .024),
                                 (S[0] - .03, sg * (Eb[1] + .01), Eb[2] + .01, .024), (W[0], sg * (W[1] + .01), W[2] + .02, .02)):
                gem(b, (x, y, z), sg, r)


def gem(b, p, sg, r):
    """Cluster of round cyan crystal bubbles (as on the sheet) sitting on the skin."""
    x, y, z = p
    if REC:
        for (dx, dy, dz, k) in ((0, .3, 0, 1.1), (1.1, .1, -.8, .7)):
            _rec(b, 'crystal', p=(x + dx * r, y + sg * dy * r, z + dz * r), r=r * k, sg=sg)
        return
    b.E(x, y + sg * r * .3, z, r * 1.1, r * 1.0, r * 1.1, "crys")
    b.E(x + r * 1.1, y + sg * r * .1, z - r * .8, r * .7, r * .65, r * .7, "crys2")
    b.E(x - r * .9, y + sg * r * .1, z + r * .9, r * .6, r * .55, r * .6, "crys")


def tail(b, st, cfg):
    """Stage 1: leaf-shaped tadpole tail rising from the rump, thick centre rib."""
    b.grp = 'tail'
    n = 18
    x0, x1, z, hm, th = cfg['tl']
    for i in range(n):
        t = i / (n - 1)
        x = x0 + (x1 - x0) * t
        h = hm * math.sin(math.pi * (.10 + .86 * t) ** .85) + .02
        SE(b, x, 0, z, abs(x1 - x0) / n * .75, th, h, 'tail' if t < .9 else 'tail2', e=.7)
    b.L((x0 + .08, 0, z), (x1 + .05, 0, z), .02, .014, 'tail3', seg=6)


def spike(b, st, hz, cfg):
    b.grp = 'head'
    g.tri_feather(b, V((.33, 0, hz + .08)), V((.1, 0, 1)), V((1, 0, 0)), .07, .028, .03, 'tail2')
    g.tri_feather(b, V((.33, 0, hz + .08)), V((.1, 0, 1)), V((0, 1, 0)), .07, .028, .03, 'tail2')


def blotches(b, st, cfg, rng, n):
    f, T = cfg['fat'], cfg['tall']
    b.grp = 'body'
    for i in range(n):
        x = rng.uniform(-.30, .24)
        y = rng.uniform(-.21, .21) * f
        z = body_z(x, y, f, T) - .004
        r = rng.uniform(.03, .06)
        b.E(x, y, z, r * 1.2, r, r * .45, 'blotch' if i % 3 else 'blotch2')
    for sg in (-1, 1):                                                                               # flank mottling
        for i in range(n // 2):
            x = rng.uniform(-.28, .2)
            a = rng.uniform(1.0, 1.8)
            p = sec(x, a, f, T, 1.0)
            b.E(p[0], sg * p[1], p[2], .04, .012, .035, 'blotch' if i % 2 else 'blotch2')


def moss_ruff(b, st, cfg, rng, big):
    """Leafy moss collar: V-shaped over the shoulders down to the chest, overlapping clumps + leaf tips."""
    f, T = cfg['fat'], cfg['tall']
    b.grp = 'body'
    for row, xs in enumerate((.31, .26, .21, .16)):
        lim = 125 - 15 * row
        for k in range(-9, 10):
            a = math.radians(k * lim / 9)
            if abs(a) < .001 and row == 2:
                continue
            p = sec(xs, a, f, T, 1.03 + .02 * row)
            m = 'moss' if (k + row) % 2 == 0 else 'moss2'
            b.E(p[0] - .01 * row, p[1], p[2], .058 * big, .05 * big, .046 * big, m)
            if k % 2 == 0:
                d = V((.15 - .12 * row, math.sin(a), math.cos(a) * .8 - .1)).normalized()
                g.tri_feather(b, V(p), d, V((1, 0, 0)) if k % 4 else V((0, 0, 1)), (.12 - .02 * row) * big, .04 * big, .02,
                              'fern' if (k // 2 + row) % 2 else 'fern2')
            if k % 3 == 0 and row in (0, 1, 2) and abs(k) > 1:                                          # hanging moss tendrils
                q0 = V(p)
                ch.drape(b, tuple(q0), tuple(q0 + V((.02, p[1] * .15, -.05 * big))), tuple(q0 + V((.04, p[1] * .22, -.11 * big))), .012 * big, 'moss', 'moss2', n=6)


def branch(b, p, d, ln, r, depth, rng, st, flow_p):
    """Wooden antler branch: gently curving stem (bends upward), forks with side twigs, flowers at tips/forks."""
    P = V(p)
    D = V(d).normalized()
    pts = [P]
    n = 3
    for i in range(n):
        D = (D + V((0, 0, .16)) + V((rng.uniform(-.06, .06), rng.uniform(-.08, .08), 0))).normalized()
        P = P + D * ln / n
        pts.append(P)
    for i in range(n):
        b.L(tuple(pts[i]), tuple(pts[i + 1]), r * (1 - .18 * i / n), r * (1 - .18 * (i + 1) / n), 'wood' if (i + depth) % 2 == 0 else 'wood2', seg=7)
    b.E(pts[0].x, pts[0].y, pts[0].z, r * 1.05, r * 1.05, r * 1.05, 'wood')
    if depth == 0:
        if rng.random() < flow_p:
            flower(b, tuple(P + V((0, 0, .01))), .036, (0, 0, 1), ('pet', 'pet2', 'cen'))
        else:
            b.E(P.x, P.y, P.z, r * 1.1, r * 1.1, r * 1.1, 'wood2')
        return
    sgy = 1 if D.y >= 0 else -1
    # two forks, spread mostly in the lateral direction + slight depth
    for a, ka in ((-1, .5 if st == 1 else .85), (1, .5 if st == 1 else .85)):
        side = V((rng.uniform(-.25, .25), a * .95, .15))
        D2 = (D * .6 + side * ka).normalized()
        branch(b, P, D2, ln * .72, r * .72, depth - 1, rng, st, flow_p)
    if depth >= 2:                                                                                   # continuing stem
        branch(b, P, D, ln * .6, r * .70, depth - 2, rng, st, flow_p)
    if depth >= 1 and rng.random() < .5:
        flower(b, tuple(P + V((0, 0, .015))), .032, (0, 0, 1), ('pet', 'pet2', 'cen'))
    if depth >= 1:                                                                                   # small leaf at the fork
        g.tri_feather(b, P, V((rng.uniform(-.3, .3), sgy * .6, .8)).normalized(), V((1, 0, 0)), .06, .02, .02, 'fern2')


def antlers(b, st, hz, cfg, rng):
    if os.environ.get('FROG_NOANT'):  # body-only fit mode (frog_fit.py)
        return
    b.grp = 'head'
    f = cfg['sk'][2] / .19
    for sg in (-1, 1):
        base = V((cfg['ab'][0], sg * cfg['ab'][1], hz + cfg['ab'][2]))
        if st == 1:
            branch(b, base, V((cfg['ad'][0], sg * cfg['ad'][1], cfg['ad'][2])), cfg['al'][0], .045, 2, rng, st, .6)
        else:
            branch(b, base, V((cfg['ad'][0], sg * cfg['ad'][1], cfg['ad'][2])), cfg['al'][0], .048, 3, rng, st, .45)
            base2 = V((cfg['ab2'][0], sg * cfg['ab2'][1], hz + cfg['ab2'][2]))  # outer twig
            branch(b, base2, V((cfg['ad2'][0], sg * cfg['ad2'][1], cfg['ad2'][2])), cfg['al'][1], .030, 2, rng, st, .5)
        if st == 2 and sg == 1:
            P0, P1, P2 = V((.14, -.13 * f, hz + .12)), V((.10, 0, hz + .30)), V((.14, .13 * f, hz + .12))
            pts = [(1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2 for t in [i / 12 for i in range(13)]]
            for i in range(12):
                b.L(tuple(pts[i]), tuple(pts[i + 1]), .04, .04, "wood" if i % 2 else "wood2", seg=7)
                if i % 3 == 1:
                    flower(b, tuple(pts[i] + V((0, 0, .03))), .04, (0, 0, 1), ("pet", "pet2", "cen"))


def build(b, st):
    global TORSO
    cfg = CFG[st]
    TORSO = cfg['torso']
    f, T = cfg['fat'], cfg['tall']
    rng = random.Random(11 + st)
    body(b, st, cfg)
    hz = head(b, st, cfg)
    legs(b, st, cfg, rng)
    if st == 0:
        tail(b, st, cfg)
        spike(b, st, hz, cfg)
        blotches(b, st, cfg, rng, 18)
    elif st == 1:
        blotches(b, st, cfg, rng, 16)
        moss_ruff(b, st, cfg, rng, 1.0)
        antlers(b, st, hz, cfg, rng)
        b.grp = 'body'
        for sg in (-1, 1):
            for (x, a) in ((.10, 1.45), (-.02, 1.55), (-.15, 1.4)):
                p = sec(x, a, f, T, 1.0)
                gem(b, (p[0], sg * p[1], p[2]), sg, .028)
    else:
        blotches(b, st, cfg, rng, 12)
        moss_ruff(b, st, cfg, rng, 1.35)
        antlers(b, st, hz, cfg, rng)
        b.grp = 'body'
        for i in range(70):                                                                          # moss blanket over the back
            x = rng.uniform(-.30, .10)
            y = rng.uniform(-.25, .25) * f
            z = body_z(x, y, f, T) + .005
            b.E(x, y, z, rng.uniform(.05, .075), rng.uniform(.045, .065), .04, 'moss' if i % 3 else 'moss2')
        for i in range(14):
            x = rng.uniform(-.28, .10)
            y = rng.uniform(-.22, .22) * f
            flower(b, (x, y, body_z(x, y, f, T) + .025), rng.uniform(.045, .065), (0, y * 3, 1), ('pet', 'pet2', 'cen'))
        for i, (x, sg) in enumerate(((.06, 1), (-.06, -1), (-.18, 1), (-.26, -1), (-.12, 1), (.02, -1))):
            y = sg * .10
            ch.fern(b, (x, y, body_z(x, y, f, T) - .01), (-.3, sg * .6, 1), .24, ('fern', 'fern2'), pairs=5, side_phi=.7 + .2 * i)
        for sg in (-1, 1):                                                                           # flank crystals + moss drapes
            for (x, a) in ((.14, 1.5), (.02, 1.6), (-.10, 1.5), (-.22, 1.35)):
                p = sec(x, a, f, T, 1.0)
                gem(b, (p[0], sg * p[1], p[2]), sg, .034)
            for x in (.10, -.08, -.22):
                p0 = sec(x, .6, f, T, 1.0)
                p2 = sec(x, 1.7, f, T, 1.12)
                ch.drape(b, (p0[0], sg * p0[1], p0[2]), (x - .05, sg * p0[1] * 1.3, (p0[2] + p2[2]) / 2), (p2[0], sg * p2[1], p2[2]), .02, 'moss', 'moss2')
        b.grp = 'head'
        for sg in (-1, 1):                                                                           # moss over the brows + hanging from the antlers
            b.E(.24, sg * .16 * f, hz + .09, .06, .07, .04, 'moss')
            ch.drape(b, (.16, sg * .15 * f, hz + .20), (.10, sg * .30 * f, hz + .10), (.14, sg * .34 * f, hz - .02), .018, 'moss', 'moss2')
    s = cfg['s']
    for o in b.objs:
        o.location = o.location * s
        o.scale = o.scale * s


def default_cfg(s, f, T, eye):
    """Starting geometry (fat f / tall T baked into the tuples); frog_fit.py refines these numbers."""
    return dict(
        s=s, fat=1.0, tall=1.0, eye=eye,
        torso=tuple((cx, cz, rx, ry * f, rz * T) for (cx, cz, rx, ry, rz) in ((-.10, .225, .16, .165, .155), (.05, .30, .24, .170, .170), (.20, .34, .12, .160, .150))),
        belly=(.13, .175, .21, .16 * f, .09),
        hz=.46 + .2 * (T - 1),
        sk=(.37, .14, .19 * f, .09, 0.0), sn=(.49, .07, .14 * f, .06, -.035), jw=(.47, .08, .14 * f, .04, -.085), thr=(.37, .09, .14 * f, .075, -.17),
        ey=(.37, .15 * f, .045),
        aS=(.27, .17 * f, .31), aE=(.24, .29 * f, .20), aH=(.33, .19 * f, .14), ar=(.062, .052, .042),
        hT=(-.10, .20 * f, .16, .18, .10 * f, .15), hK=(.05, .25 * f, .10), hA=(-.12, .25 * f, .04), hr=(.07, .052, .04), hF=(0.0, .26 * f, .21, .14),
        tl=(-.19, -.78, .255, .135, .03),
        ab=(.31, .10 * f, .07), ab2=(.24, .17 * f, .03), al=(.12 if s < 1.1 else .17, .11),
        ad=(-.1, .8, .75) if s < 1.1 else (-.1, .9, .5), ad2=(.0, 1.0, .45),
    )


CFG = {
    0: default_cfg(.9, 1.0, 1.0, .05),
    1: default_cfg(1.05, 1.04, 1.25, .05),
    2: default_cfg(1.2, 1.12, 1.35, .052),
}


def _tup(v):
    return tuple(_tup(e) for e in v) if isinstance(v, list) else v


def load_fit(path):
    """Overlay fitted numbers (json written by frog_fit.py: {stage: cfg}) on the defaults."""
    import json
    with open(path) as fh:
        d = json.load(fh)
    for k, c in d.items():
        for kk, vv in c.items():
            CFG[int(k)][kk] = _tup(vv)


_FIT = os.environ.get('FROG_FIT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frog_fit.json')   # fitted numbers (frog_fit.py), round r5
if os.path.exists(_FIT):
    load_fit(_FIT)

def pal_for(st):
    pl = dict(
        body='#7c9c3c', body2='#68893a', belly='#d8c98a', chin='#dccd8e', chin2='#c9b878', head='#86a640', head2='#8fae48', blotch='#617f30', blotch2='#a6bf56',
        leg='#789a3a', toe='#7a9a3a', pad='#a2b060', eyering='#d4cd8a', dark='#2e2540', white='#ffffff', brow='#5a7d2a', eyewhite='#fdf3c8', nostril='#4d6a2a',
        tail='#8fd0b8', tail2='#6fb8a0', tail3='#5aa890',
        wood='#6b4a2e', wood2='#4e3520', moss='#4d8a2e', moss2='#3f7a28', fern='#53b04e', fern2='#86cf62',
        pet='#e868b8', pet2='#f48cc8', cen='#ffd860', crys='#58bfe0', crys2='#a6e6f4',
    )
    if st >= 1:
        pl.update(body='#7a9a3a', body2='#668636', head='#84a43e', head2='#8dac46', leg='#76983a')
    if st == 2:
        pl.update(body='#789838', body2='#648234', head='#82a23c', head2='#8bab44', belly='#d4c788', blotch='#5a7a2c')
    return pl


def export_nature(sc, co, cam, c, st, size, ob, view, s):
    """Project every recorded nature element into this camera: normalised image coords (y down), depth, visibility (ray test vs the body)."""
    from bpy_extras.object_utils import world_to_camera_view as w2c
    dg = bpy.context.evaluated_depsgraph_get()
    tocam = (co.location - c).normalized()
    sc_n = 1.0 / cam.ortho_scale

    def pr(p):
        q = w2c(sc, co, V(p) * s)
        return (q.x, 1 - q.y, q.z)

    def vis(p):
        o = V(p) * s + tocam * .02
        hit, *_ = sc.ray_cast(dg, o, tocam, distance=10.0)
        return 0 if hit else 1

    out = []
    for e in NAT:
        k = e['kind']
        if k == 'leaf':
            p, d, ac = V(e['p']), V(e['d']), V(e['ac'])
            tip = p + d * e['ln']
            mid = p + d * e['ln'] * .45
            a, t = pr(p), pr(tip)
            w = (V(pr(p + ac * e['hw'])[:2] + (0,)) - V(a[:2] + (0,))).length * 1.0
            out.append(dict(k='leaf', x=a[0], y=a[1], tx=t[0], ty=t[1], w=w, m=e['m'], z=a[2], v=vis(mid), g=e['grp']))
        elif k == 'flower':
            a = pr(e['p'])
            n = V(e['n'])
            nn = pr(V(e['p']) + n * .05)
            out.append(dict(k='flower', x=a[0], y=a[1], r=e['r'] * s * sc_n, nx=(nn[0] - a[0]) / .05 / s * 0 + (nn[0] - a[0]), ny=nn[1] - a[1],
                            f=float(n.dot(tocam)), m=e['m'], z=a[2], v=vis(V(e['p']) + n * .02), g=e['grp']))
        elif k == 'crystal':
            a = pr(e['p'])
            out.append(dict(k='crystal', x=a[0], y=a[1], r=e['r'] * s * sc_n, sg=e['sg'], z=a[2], v=vis(e['p']), g=e['grp']))
        elif k == 'moss':
            a = pr(e['p'])
            out.append(dict(k='moss', x=a[0], y=a[1], r=e['r'] * s * sc_n, m=e['m'], z=a[2], v=vis(e['p']), g=e['grp']))
        elif k == 'stem':
            a, b2 = pr(e['p0']), pr(e['p1'])
            out.append(dict(k='stem', x=a[0], y=a[1], x2=b2[0], y2=b2[1], r=e['r'] * s * sc_n, m=e['m'], z=a[2], v=vis(e['p0']), g=e['grp']))
    return out


def render_all(st, out, views, samples, size, noflora=False):
    global REC
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    b = ph.P(pal_for(st), 1.0)
    REC = noflora
    NAT.clear()
    install(b)
    build(b, st)
    REC = False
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
    nat = {}
    for v in views:
        cam = bpy.data.cameras.new('cam_' + v)
        cam.type = 'ORTHO'
        co = bpy.data.objects.new('cam_' + v, cam)
        sc.collection.objects.link(co)
        co.location = c + p3.VIEWS[v]
        co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        cam.ortho_scale = ortho * .85
        sc.camera = co
        bpy.context.view_layer.update()
        if noflora:
            nat[v] = export_nature(sc, co, cam, c, st, size, ob, v, CFG[st]['s'])
        K.render(os.path.join(out, 'frog_s%d_%s.png' % (st, v)))
    if noflora:
        import json
        with open(os.path.join(out, 'frog_s%d_nature.json' % st), 'w') as fh:
            json.dump(dict(stage=st, size=size, views=nat), fh)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stages', default='0,1,2')
    ap.add_argument('--views', default='q,side')
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=24)
    ap.add_argument('--size', type=int, default=480)
    ap.add_argument('--noflora', action='store_true', help='body only + nature anchors (json)')
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    import traceback
    for st in [int(s) for s in a.stages.split(',')]:
        try:
            render_all(st, a.out, a.views.split(','), a.samples, a.size, a.noflora)
        except Exception:
            print('FAILED', st)
            traceback.print_exc()


if __name__ == '__main__':
    main()
