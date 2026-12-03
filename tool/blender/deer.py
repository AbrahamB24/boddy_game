"""Blossom deer line (3 stages): fawn with an antler stump -> young stag -> blossom stag. From the user's voxel sheet (2026-12-01).

    blender --background --python tool/blender/deer.py -- --out docs/renders/monsters/deer_v1 [--stages 0,1,2] [--views front,q,side,back]

Axes: x forward (head), y sideways, z up. Eyes = phoenix recipe (owl.eyes). Stage 1 (code s0) has only a STUMP for antlers (user rule),
stage 2 slim antlers, stage 3 wide antlers; pink blossoms + green leaves grow with the stage (wreath collar on stage 3).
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


def bloom(b, p, r, i=0):
    """Small pink five-petal blossom (petals in the yz plane, facing forward) with a light centre voxel."""
    m = 'bloom' if i % 2 == 0 else 'bloom2'
    for j in range(5):
        a = 2 * math.pi * j / 5 + .3 * i
        b.E(p[0], p[1] + math.cos(a) * r * .72, p[2] + math.sin(a) * r * .72, r * .62, r * .55, r * .55, m)
    b.E(p[0] + r * .35, p[1], p[2], r * .5, r * .5, r * .5, 'bloomc')


def leaf(b, p, d, r, i=0):
    d = V(d).normalized()
    q = V(p) + d * r * .9
    b.E(q.x, q.y, q.z, r * 1.1, r * .55, r * .35, 'leaf' if i % 2 == 0 else 'leaf2', (0, -math.asin(max(-1, min(1, d.z))), math.atan2(d.y, d.x)))


def tube(b, pts, r0, r1, mat):
    n = len(pts) - 1
    for i in range(n):
        ra = r0 + (r1 - r0) * i / n
        rb = r0 + (r1 - r0) * (i + 1) / n
        b.L(tuple(pts[i]), tuple(pts[i + 1]), ra, rb, mat, seg=8)


def antler(b, sg, root, spec, k):
    """Antler: main beam + tines (offsets in head units k, y mirrored by sg), blossoms at the ends, leaves beside them."""
    R = V(root)

    def P(o):
        sc = spec.get('sc', (1, 1, 1))
        return V((R.x + o[0] * k * sc[0], sg * (abs(R.y) + o[1] * k * sc[1]), R.z + o[2] * k * sc[2]))
    main = [P(o) for o in spec['main']]
    tube(b, main, spec['r'] * k, spec['r'] * k * .5, 'antler')
    ends = [main[-1]]
    for (i, pts) in spec.get('tines', ()):
        base = main[i]
        tp = [base] + [P((spec['main'][i][0] + o[0], spec['main'][i][1] + o[1], spec['main'][i][2] + o[2])) for o in pts]
        tube(b, tp, spec['r'] * k * spec.get('tr', (.70, .42))[0], spec['r'] * k * spec.get('tr', (.70, .42))[1], 'antler2')
        ends.append(tp[-1])
    br = spec.get('bloom', .03) * k
    for j, e in enumerate(ends):
        if spec.get('sparse') and j % 2 == 1:
            leaf(b, e, (0, sg * .4, .9), br * 1.1, j)
            leaf(b, e, (.3, -sg * .3, .8), br, j + 1)
            continue
        bloom(b, e + V((0, 0, br * .4)), br, j)
        if spec.get('leaves', True):
            leaf(b, e, (0, sg * .5, .8), br * .9, j)
    if spec.get('mid'):
        for j, (i, pts) in enumerate(spec.get('tines', ())):
            if len(pts) > 1:
                m = main[i].lerp(ends[j + 1], .5)
                bloom(b, m + V((0, 0, br * .3)), br * .85, j)
    for j, i in enumerate(spec.get('along', ())):                # extra blossoms along the beam
        bloom(b, main[i] + V((0, 0, br * .5)), br * .8, j + 1)
    for j, i in enumerate(spec.get('along_leaf', ())):
        leaf(b, main[i], (-.3, sg * .6, .5), br, j)
    for j, (o, d) in enumerate(spec.get('leafpos', ())):          # free-standing leaves as on the sheet
        leaf(b, P(o), (d[0], sg * d[1], d[2]), br * 1.2, j)


STUMP = dict(main=[(0, 0, 0), (-.005, .012, .05)], r=.042, bloom=.024, leaves=False)
# 1:1 from the sheet close-ups (offsets in head units k from the root; x<0 = backwards, y = outwards, z = up)
YOUNG = dict(root=(-.03, .07, .085),
             main=[(0, 0, 0), (-.03, .078, .062), (-.08, .124, .12), (-.07, .130, .18), (-.01, .160, .24)], r=.023, bloom=.024, sc=(1, 1, 1.3),
             tines=[(1, [(-.005, .06, .01), (-.01, .105, .02)]), (1, [(-.005, -.03, .035), (-.01, -.05, .06)]),
                    (3, [(.01, .05, .04)])],
             leafpos=[((-.01, .11, .03), (0, .4, .9)), ((.0, -.02, .06), (0, -.2, .9))], along=(), along_leaf=())
STAG = dict(root=(-.03, .095, .08),
            main=[(0, 0, 0), (-.07, .118, .041), (-.15, .235, .082), (-.22, .294, .118), (-.28, .33, .18)], r=.047, tr=(.64, .34), bloom=.028, sc=(1.15, 1.2, 1.3),
            tines=[(2, [(.0, -.02, .12), (.03, -.09, .21)]),      # A: tall tine curling inwards, big blossom (leans forward)
                   (1, [(.01, -.03, .10), (.04, -.08, .20)]),       # B: inner tine
                   (1, [(-.03, .01, .05), (-.04, .015, .11)]),      # B2: short spike
                   (0, [(.02, -.01, .06), (.03, -.012, .12)]),      # C: spike next to the head
                   (1, [(-.03, .05, -.01), (-.05, .09, -.04)]),     # D: low tine curving down/out
                   (3, [(.03, .02, .10), (.06, .0, .19)]),          # E: forward-leaning tine on the outer beam
                   (4, [(.0, .03, .06), (.0, .04, .11)])],          # H: tip fork
            leafpos=[((-.03, .26, .21), (0, .3, .9)), ((-.02, .17, .10), (0, .3, .9)), ((.0, -.04, .04), (.1, -.3, .8)),
                     ((-.05, .235, -.04), (0, .5, .7))], along=(), along_leaf=(2, 3, 4))


BIRD_SIZE = {0: .20, 1: .21, 2: .23}
BIRD_PAL = dict(bb_cap='#3d78d0', bb_white='#f4ece0', bb_back='#4f93a8', bb_wing='#3562b8', bb_belly='#f3d24a', bb_beak='#2a2830',
                by_cap='#f2cf3a', by_white='#f8efc8', by_back='#d9a626', by_wing='#8a6420', by_belly='#f8e47c', by_beak='#e8892c')


def bird(b, n, base, bs, kind):
    """Small songbird, feet at `base`, facing +x. Parts (b.grp): n body, n_tail, n_head, n_jaw, n_wp, n_wn. kind 'blue' (tit) or 'yellow'."""
    px = 'bb' if kind == 'blue' else 'by'
    X, Y, Z = base

    def e(x, y, z, rx, ry, rz, m, rot=None):
        mat = m if m == 'dark' else px + '_' + m
        if rot:
            b.E(X + x * bs, Y + y * bs, Z + z * bs, rx * bs, ry * bs, rz * bs, mat, rot)
        else:
            b.E(X + x * bs, Y + y * bs, Z + z * bs, rx * bs, ry * bs, rz * bs, mat)
    b.grp = n
    e(0, 0, .40, .46, .30, .34, 'back')
    e(.10, 0, .31, .36, .25, .24, 'belly')
    for sg in (-1, 1):
        e(.06, sg * .10, .05, .07, .04, .07, 'beak')                      # feet
    b.grp = n + '_tail'
    e(-.60, 0, .38, .38, .09, .07, 'wing', (0, .25, 0))
    b.grp = n + '_head'
    e(.46, 0, .76, .27, .25, .25, 'cap')
    for sg in (-1, 1):
        e(.54, sg * .10, .70, .15, .11, .13, 'white')                     # cheek
        e(.65, sg * .15, .80, .055, .05, .06, 'dark')                     # eye
    b.L((X + .68 * bs, Y, Z + .76 * bs), (X + .92 * bs, Y, Z + .73 * bs), .075 * bs, .02 * bs, px + '_beak', seg=6)
    b.grp = n + '_jaw'
    b.L((X + .68 * bs, Y, Z + .72 * bs), (X + .88 * bs, Y, Z + .70 * bs), .050 * bs, .015 * bs, px + '_beak', seg=6)
    for sg in (-1, 1):
        b.grp = n + ('_wp' if sg > 0 else '_wn')
        e(-.04, sg * .29, .46, .30, .06, .26, 'wing')


def bird_joints(base, bs):
    X, Y, Z = base
    return {'body': (X, Y, Z), 'head': (X + .30 * bs, Y, Z + .62 * bs), 'jaw': (X + .68 * bs, Y, Z + .72 * bs), 'tail': (X - .40 * bs, Y, Z + .38 * bs),
            'wp': (X + .08 * bs, Y + .26 * bs, Z + .56 * bs), 'wn': (X + .08 * bs, Y - .26 * bs, Z + .56 * bs)}


def perch_point(st, sg, hd):
    """World point on top of an antler where a bird sits: stage 1 the stump, stage 2 a beam point, stage 3 a beam point on each side."""
    hx, hz, k = hd[0], hd[2], hd[3]
    spec = (STUMP, YOUNG, STAG)[st]
    rt = spec.get('root', (-.035, .055, .10))
    R = V((hx + rt[0] * k, rt[1] * k, hz + rt[2] * k))
    sc = spec.get('sc', (1, 1, 1))
    idx, rad = ((1, .042), (2, .028), (3, .040))[st]
    o = spec['main'][idx]
    return (R.x + o[0] * k * sc[0], sg * (abs(R.y) + o[1] * k * sc[1]), R.z + o[2] * k * sc[2] + rad * k * .8)


JOINTS = {}
BIRDS = []


def head(b, c, k, st):
    """Rounded-box skull, SHORT blunt muzzle with cream chin, big forward eyes, round ears (as the sheet's close-ups)."""
    b.grp = 'head'
    E = b.E
    x, y, z = c
    SE(b, x - .012 * k, 0, z, .122 * k, .132 * k, .108 * k, 'head', e=.80)                                   # skull: broad rounded dome
    SE(b, x + .090 * k, 0, z - .040 * k, .066 * k, .066 * k, .056 * k, 'head', e=.78)             # short tapering snout
    SE(b, x + .128 * k, 0, z - .056 * k, .036 * k, .054 * k, .040 * k, 'muzzle', e=.75)           # cream muzzle tip
    SE(b, x + .085 * k, 0, z - .092 * k, .060 * k, .054 * k, .024 * k, 'muzzle', e=.75)           # cream chin under the face
    E(x + .158 * k, 0, z - .030 * k, .022 * k, .038 * k, .024 * k, 'nose')
    for sg in (-1, 1):
        b.grp = 'ear_' + ('p' if sg > 0 else 'n')
        E(x - .05 * k, sg * .150 * k, z + .060 * k, .030 * k, (.056 if st == 0 else .046) * k, .090 * k, 'ear', (-sg * 1.15, 0, 0))
        E(x - .035 * k, sg * .155 * k, z + .058 * k, .022 * k, (.040 if st == 0 else .032) * k, .068 * k, 'ear2', (-sg * 1.15, 0, 0))
    b.grp = 'head'
    ex, ey, ez, kk = x + .074 * k, .070 * k, z + .016 * k, .58 * k
    for sg in (-1, 1):                                                                            # thin light rim (1-2 voxels) behind the eye
        b.grp = 'eye_' + ('p' if sg > 0 else 'n')
        E(ex - .002 * k, sg * ey, ez, .055 * kk - .006 * k, .072 * kk + .006 * k, .080 * kk + .007 * k, 'eyewhite')
    ow.eyes(b, (ex, ey, ez), kk, patch=False, bk=.02, bz=.05)                                     # phoenix eye recipe (dark eye + ONE highlight)
    for sg in (-1, 1):                                                                            # ONE clear white highlight voxel, upper front of the pupil
        b.grp = 'eye_' + ('p' if sg > 0 else 'n')
        E(ex + .020 * k, sg * (ey + .022 * k), ez + .016 * k, .012 * k, .012 * k, .012 * k, 'white')           # on the pupil surface, front-outer-upper, inside the eye silhouette
    b.grp = 'head'
    b.grp = 'antler'
    spec = (STUMP, YOUNG, STAG)[st]
    rt = spec.get('root', (-.035, .055, .10))
    root = (x + rt[0] * k, rt[1] * k, z + rt[2] * k)
    for sg in (-1, 1):
        antler(b, sg, root, spec, k)
    b.grp = 'head'


def body(b, c, st):
    """Torso. Each stage has its OWN proportions (c): fawn = short/round, young = slim/long-legged, stag = long/deep/heavy."""
    s, H = c['s'], c['H']
    sx, sy, sz = s * c['bl'], s * c['bw'], s * c['bd']
    b.grp = 'body'
    E = b.E
    zb = H * s
    SE(b, 0, 0, zb, .30 * sx, .15 * sy, .15 * sz, 'fur', e=.8)
    SE(b, .17 * sx, 0, zb + .015 * s, .17 * sx, .15 * sy * c['ch'], .15 * sz * c['ch'], 'fur', e=.85)       # chest
    SE(b, -.20 * sx, 0, zb + .005 * s, .15 * sx, .145 * sy, .145 * sz, 'fur', e=.85)                       # hips
    SE(b, .02 * sx, 0, zb - .07 * sz, .28 * sx, .13 * sy, .08 * sz, 'belly', e=.8)                         # cream belly
    SE(b, .27 * sx, 0, zb - .02 * s, .07 * sx, .09 * sy * c['ch'], .12 * sz * c['ch'], 'belly', e=.8)       # cream chest bib
    spots = ((.15, 62), (.02, 70), (-.10, 66), (-.20, 58), (.08, 40), (-.04, 36), (-.15, 34), (.19, 30), (-.25, 44), (-.30, 22),
             (.10, 78), (-.16, 80))
    for sg in (-1, 1):
        for i, (dx, deg) in enumerate(spots):
            t = math.radians(deg + (7 if sg > 0 else -5))
            E(dx * sx + (.02 * s if sg > 0 else 0), sg * .15 * sy * math.cos(t) * .93, zb + .15 * sz * math.sin(t) * .97, .024 * s, .016 * s, .024 * s, 'spot')
    b.grp = 'tail'
    rx = -.33 * sx
    SE(b, rx, 0, zb, .05 * s, .08 * sy, .09 * sz, 'belly', e=.8)
    b.L((rx - .02 * s, 0, zb + .05 * s), (rx - .08 * s, 0, zb + .10 * s), .040 * s, .028 * s, 'fur2', seg=8)
    E(rx - .09 * s, 0, zb + .105 * s, .03 * s, .035 * s, .045 * s, 'belly')
    b.grp = 'body'


def leg(b, sg, top, knee, ank, hx, s, lt=1.0, hind=False):
    side = 'p' if sg > 0 else 'n'
    pre = 'h' if hind else 'f'
    t, k, a = [(p[0], sg * p[1], p[2]) for p in (top, knee, ank)]
    b.grp = 'leg%s_%s' % (pre, side)                                   # thigh (pivot at the hip)
    b.L(t, k, .078 * s * lt * (1.2 if hind else 1.0), .048 * s * lt, 'fur', seg=8)
    b.grp = 'shin%s_%s' % (pre, side)                                  # shin + hoof (pivot at the knee)
    b.L(k, a, .046 * s * lt, .036 * s * lt, 'fur2', seg=8)
    b.E(hx, sg * top[1], .028 * s, .05 * s * lt, .036 * s * lt, .032 * s, 'hoof')


def stage_cfg(st):
    # s overall, H body height (leg length), bl/bw/bd body length/width/depth, ch chest, lt leg thickness, nx/nz neck vector, nr neck radius, hk head scale
    return ({0: dict(s=.80, H=.33, bl=.86, bw=1.14, bd=1.10, ch=1.0, lt=1.12, nx=.09, nz=.36, nr=1.10, hk=1.70),
             1: dict(s=.96, H=.47, bl=1.04, bw=.78, bd=.92, ch=1.08, lt=.78, nx=.11, nz=.31, nr=1.0, hk=1.75),
             2: dict(s=1.08, H=.42, bl=1.16, bw=1.10, bd=1.16, ch=1.15, lt=1.05, nx=.19, nz=.22, nr=1.30, hk=1.45)})[st]


HEAD = None


def build(b, st, birds=False):
    c = stage_cfg(st)
    s, H, hk = c['s'], c['H'], c['hk']
    sx = s * c['bl']
    body(b, c, st)
    zb = H * s
    b.grp = 'neck'
    n0 = (.20 * sx, 0, zb + .05 * s)
    n1 = (n0[0] + c['nx'] * s, 0, n0[2] + c['nz'] * s)
    nr = c['nr']
    b.L((n0[0] - .06 * s, 0, n0[2] - .02 * s), n1, .165 * s * nr, .088 * s * nr, 'fur', seg=12)
    SE(b, n0[0] + .0 * s, 0, n0[2] + .03 * s, .12 * s, .13 * s * c['bw'] ** .5 * nr, .11 * s, 'fur', e=.85)            # withers: neck flows into the back
    fa = (n0[0] + .075 * s * nr, 0, n0[2] - .035 * s)
    fb = (n1[0] + .040 * s * nr, 0, n1[2] - .005 * s)
    tws = 1.40 if st <= 1 else 1.0                                                                 # stages 1+2: wider cream throat
    b.L(fa, fb, .062 * s * nr * tws, .040 * s * nr * tws, 'belly', seg=8)                                     # cream throat stripe
    b.grp = 'body'
    bh = (.30 * sx, 0, zb - .02 * s)                                                                # chest bib centre
    b.L(fa, bh, .058 * s * nr * tws, .075 * s, 'belly', seg=8)                                           # throat -> chest: one connected cream band
    b.L(bh, (.12 * sx, 0, zb - .075 * c['bd'] * s), .075 * s, .06 * s, 'belly', seg=8)             # chest -> belly
    hz = n1[2] + .06 * s
    hx = n1[0] + .03 * s
    global HEAD
    HEAD = (hx, 0, hz, hk * s ** .5)
    head(b, (hx, 0, hz), hk * s ** .5, st)
    lt = c['lt']
    ly = .105 * s * c['bw']
    for sg in (-1, 1):
        leg(b, sg, (.20 * sx, ly, zb - .02 * s), (.22 * sx, ly, zb * .55), (.21 * sx, ly, .06 * s), .22 * sx, s, lt)
        leg(b, sg, (-.22 * sx, ly, zb), (-.30 * sx, ly, zb * .58), (-.26 * sx, ly, .06 * s), -.25 * sx, s, lt, hind=True)
    b.grp = 'vine'
    if st >= 1:                                                      # leaf vine over the shoulder
        for i in range(5 if st == 1 else 8):
            a = (i + .5) / (5 if st == 1 else 8)
            yy = (.115 * s * c['bw'] if i % 2 else -.115 * s * c['bw'])
            leaf(b, (.16 * sx - .26 * sx * a, yy * math.sin(a * 3.0), zb + .125 * s * c['bd']), (-.3, .6 if i % 2 else -.6, .6), .035 * s, i)
    b.grp = 'wreath'
    if st == 1:                                                      # small leaf pair at the throat
        for sg in (-1, 1):
            leaf(b, ((n0[0] + n1[0]) / 2 + .02 * s, sg * .07 * s, (n0[2] + n1[2]) / 2), (.2, sg, -.3), .04 * s, 0)
    if st == 2:                                                      # flower wreath ALL AROUND the neck: front V, sides, and across the nape/shoulders
        nr_ = c['nr']
        ax = (V(n1) - V(n0)).normalized()
        u = V((0, 1, 0))
        w = V((ax.z, 0, -ax.x)).normalized()                         # horizontal-ish direction pointing to the FRONT of the neck
        for (t0, rr, n, drop) in ((.34, .200 * s, 26, .044 * s), (.15, .232 * s, 30, .054 * s)):         # solid green base band so the wreath is covering
            ncx = V(n0) + (V(n1) - V(n0)) * t0
            for i in range(n):
                a = 2 * math.pi * i / n
                front = max(0.0, math.cos(a))
                back = max(0.0, -math.cos(a))
                pos = ncx + (u * math.sin(a) + w * math.cos(a)) * rr + V((0, 0, .075 * s * back - drop * front))
                b.E(pos.x, pos.y, pos.z, (.050 + .012 * (i % 3 == 0)) * s, (.050 + .012 * (i % 2)) * s, (.044 + .010 * (i % 3 == 1)) * s, 'leaf2' if i % 2 else 'leaf')
        for (t0, rr, n, drop, dens, ph) in ((.46, .190 * s, 20, .040 * s, 4, 0.0), (.28, .212 * s, 24, .048 * s, 4, .5), (.10, .238 * s, 28, .055 * s, 4, 0.0)):   # three overlapping rings = covering, but flat
            ncx = V(n0) + (V(n1) - V(n0)) * t0
            for i in range(n):
                a = 2 * math.pi * (i + ph) / n
                front = max(0.0, math.cos(a))
                back = max(0.0, -math.cos(a))
                ring = ncx + (u * math.sin(a) + w * math.cos(a)) * (rr + .048 * s) + V((0, 0, .075 * s * back - drop * front))   # decorations sit ON TOP of the green base band
                tang = (u * math.cos(a) - w * math.sin(a))                                        # leaves lie ALONG the ring like shingles
                if i % dens == 2:
                    bloom(b, ring + V((.012 * s * math.cos(a), .012 * s * math.sin(a), .015 * s)), .028 * s, i)
                else:
                    leaf(b, ring, (tang.x * .9, tang.y * .9, tang.z * .9 - .25), .046 * s, i)
        ncx = V(n0) + (V(n1) - V(n0)) * .30
        for i in range(5):                                           # pendant of the V on the chest
            bloom(b, ncx + V((.21 * s, 0, -.10 * s - .03 * s * i)), .028 * s, i)


    JOINTS.clear()
    ly_ = ly
    rx_ = -.33 * sx
    k_ = hk * s ** .5
    JOINTS.update(torso=(0, 0, zb), neck=n0, head=(n1[0], 0, n1[2]), tail=(rx_ - .02 * s, 0, zb + .05 * s),
                  legf=(.20 * sx, ly_, zb - .02 * s), kneef=(.22 * sx, ly_, zb * .55), legh=(-.22 * sx, ly_, zb), kneeh=(-.30 * sx, ly_, zb * .58),
                  ear=(hx - .05 * k_, .150 * k_, hz + .060 * k_), eye=(hx + .074 * k_, .070 * k_, hz + .016 * k_), zb=zb, s=s, sx=sx, sy=s * c['bw'], sz=s * c['bd'])
    BIRDS.clear()
    if birds:
        bs = BIRD_SIZE[st] * 1.0
        spots_ = [('b1', 1, 'blue')] if st < 2 else [('b1', 1, 'blue'), ('b2', -1, 'yellow')]
        for (n, sg, kind) in spots_:
            base = perch_point(st, sg, HEAD)
            bird(b, n, base, bs, kind)
            BIRDS.append((n, sg, kind, base, bs))


PAL = dict(fur='#9a5630', fur2='#7e4528', head='#a45b2e', muzzle='#e7c79b', belly='#e6c69a', nose='#2e2023', ear='#a65a2c', ear2='#e9b99a',
           spot='#f0dcb8', hoof='#3e2a1c', antler='#6b4423', antler2='#7d5129', bloom='#f2a6c4', bloom2='#ea8fb6', bloomc='#fbd9e6',
           eyering='#d7b48a', leaf='#6faa3e', leaf2='#4f8a30', brow='#b46230')


def pal_for(st):
    pl = dict(PAL)
    pl.update(BIRD_PAL)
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
        tgt, sc_o = c, ortho * .85
        base = v
        if v.startswith('h'):                                  # head close-up: hfront / hq / hside
            base = v[1:]
            tgt, sc_o = V((HEAD[0] + .02, 0, HEAD[2])), HEAD[3] * .50
        co.location = tgt + p3.VIEWS[base].normalized() * 6
        co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
        cam.ortho_scale = sc_o
        sc.camera = co
        K.render(os.path.join(out, 'deer_s%d_%s.png' % (st, v)))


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
