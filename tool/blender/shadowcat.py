"""Nightblade line (species 'nightblade', 3 stages): shadow cat -> lynx -> lion, near-black fur, violet eyes + violet flames.

    blender --background --python tool/blender/shadowcat.py -- --out docs/renders/monsters/shadowcat_vN [--stages 0,1,2] [--views front,q,side,back] --samples 12 --size 360
    --views none  voxelises + saves <out>/vox_sN.blend ;  --cached  renders from it (fast)

Sheet: stage 1 kitten with a tiny horn, stage 2 lynx (tall pointed ears, flames on tail/back/paws), stage 3 lion (violet mane,
crystals on the shoulders, big tail flame). Axes: x forward, y sideways, z up. Eyes = owl.eyes() phoenix recipe (violet iris).
Reuses the helpers of griffin.py (SE, tri_feather, prism, voxel pipeline).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import griffin as g  # noqa: E402
import owl as ow  # noqa: E402
import phoenix as ph  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

V = Vector
SE = g.SE
VIEWS = dict(front=Vector((6.0, 0.01, 1.0)), side=Vector((0.01, -6.0, 1.0)), back=Vector((-6.0, 0.01, 1.0)), q=Vector((3.9, 5.0, 1.6)))
SCALE = {0: 1.6, 1: 1.3, 2: 1.0}
Q_Z = {0: 1.4, 1: 1.6, 2: 1.4}

BASE = dict(ear='#3d2c60', mane1='#4d2a78', mane2='#673a9a', mane3='#8656ba', fur='#2b2338', fur2='#3a3050', fur3='#1d1728', belly='#241d30', paw='#a77bd0', nose='#9a74c4',
            vio='#b266ff', vio2='#d4a0ff', vio3='#7a3fd0', glow='#f6dcff', crystal='#b57cff',
            dark='#a95cff', white='#ffffff', eyewhite='#7a3fd0', brow='#241d30',
            beak='#6a2fc0', beak2='#6a2fc0', foot='#4a3d63', claw='#c880ff',
            cream='#3a3050', cream2='#4a3d63', cream3='#2b2338', brown='#2b2338', brown2='#3a3050',
            wing='#3a3050', wing2='#4a3d63', wing3='#2b2338', tip='#9a4dff', gold='#c880ff')


def ribbon(b, pts, wl, wr, y, t, mat, yaw=0.0):
    """Flat swept ribbon in the x-z plane: centre line pts [(x, z)], left/right half widths wl/wr per point, thickness +-t in y.
    Rectangular cross-section sections joined by quads, ends capped -> one clean flat flame sheet."""
    bm = bmesh.new()
    secs = []
    n = len(pts)
    for i, (x, z) in enumerate(pts):
        nx = pts[min(i + 1, n - 1)][0] - pts[max(i - 1, 0)][0]
        nz = pts[min(i + 1, n - 1)][1] - pts[max(i - 1, 0)][1]
        ln = math.hypot(nx, nz) or 1.0
        sx, sz = -nz / ln, nx / ln
        L = (x + sx * wl[i], z + sz * wl[i])
        R = (x - sx * wr[i], z - sz * wr[i])
        def Y(px, py, pz):                                   # yaw the whole sheet about the vertical axis through its base
            dx = px - pts[0][0]
            return V((pts[0][0] + dx * math.cos(yaw) - (py - y) * math.sin(yaw), y + dx * math.sin(yaw) + (py - y) * math.cos(yaw), pz))
        secs.append([bm.verts.new(Y(L[0], y + t, L[1])), bm.verts.new(Y(R[0], y + t, R[1])),
                     bm.verts.new(Y(R[0], y - t, R[1])), bm.verts.new(Y(L[0], y - t, L[1]))])
    for i in range(n - 1):
        for k in range(4):
            j = (k + 1) % 4
            try:
                bm.faces.new((secs[i][k], secs[i][j], secs[i + 1][j], secs[i + 1][k]))
            except ValueError:
                pass
    bm.faces.new(secs[0][::-1])
    bm.faces.new(secs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = K._mesh('ribbon', bm)
    ob = K._put(ob, b.M[mat], 0, True)
    ob['grp'] = getattr(b, 'grp', 'tail')
    b.objs.append(ob)


def flame(b, spine, w, y=0.0, ry=.05, tip=.5, yaw=0.0):
    """Violet flame sheet (sheet: crescent tongue, wide at the base, hooked point, serrated edge): a smoothed spine from the
    control points, an asymmetric width profile (fuller outer edge) and four nested ribbons (dark -> violet -> light -> glow)."""
    pts = []
    for (x0, z0), (x1, z1) in zip(spine, spine[1:]):
        for k in range(6):
            f = k / 6
            pts.append([x0 + (x1 - x0) * f, z0 + (z1 - z0) * f])
    pts.append(list(spine[-1]))
    for _ in range(3):                                            # smooth the polyline
        pts = [pts[0]] + [[(pts[i - 1][0] + 2 * pts[i][0] + pts[i + 1][0]) / 4, (pts[i - 1][1] + 2 * pts[i][1] + pts[i + 1][1]) / 4]
                          for i in range(1, len(pts) - 1)] + [pts[-1]]
    n = len(pts)
    b.grp = 'tail'
    for lay, (k, th, mat) in enumerate(((1.0, ry, 'vio3'), (.72, ry * 1.4, 'vio'), (.44, ry * 1.8, 'vio2'), (.18, ry * 2.1, 'glow'))):
        wl, wr = [], []
        for i in range(n):
            t = i / (n - 1.0)
            prof = (math.sin(math.pi * min(1.0, t ** .75 * .96 + .02))) ** .75 * (1 - tip * .5 * t) + .10 * (1 - t)
            serr = 1 + .24 * math.sin(t * 23 + lay * 1.7)
            if lay >= 2 and t < .12:
                prof *= t / .12
            wl.append(max(.004, w * k * prof * 1.25 * serr))            # fuller outer edge
            wr.append(max(.004, w * k * prof * .65 * serr))
        ribbon(b, [tuple(p) for p in pts], wl, wr, y, th, mat, yaw)


def wisps(b, pts, y=0.0):
    """Loose little flame tips floating beside a flame (sheet: small detached flickers)."""
    for x, z, h in pts:
        flame(b, [(x, z), (x - .02, z + h * .5), (x + .01, z + h)], h * .22, y=y, ry=.03, tip=.7)


def flames(b, x, z, h, n=4, sp=.10, y=0.0, lean=-.10, ry=.045, w=.36):
    """A cluster of flame tongues (a real flame silhouette: several pointed tips of different heights) rising from (x, z)."""
    for i in range(n):
        u = (i - (n - 1) / 2) / max(1.0, (n - 1) / 2)
        hi = h * (1 - .38 * abs(u)) * (1.0 if i % 2 == 0 else .84)
        bx = x + u * sp * (n - 1) / 2
        lx = lean * (1 + .6 * abs(u)) + u * .02
        flame(b, [(bx, z), (bx + lx * .4, z + hi * .35), (bx + lx * .9 - .02 * u, z + hi * .72), (bx + lx * 1.6, z + hi)], hi * w, y=y, ry=ry, tip=.7)


def paw(b, x, y, s, fl=False):
    b.E(x + .035 * s, y, .035 * s, .075 * s, .06 * s, .035 * s, 'fur2')
    for k in (-1, 0, 1):
        b.E(x + .09 * s, y + k * .035 * s, .014 * s, .017 * s, .014 * s, .012 * s, 'paw')
    if fl:                                              # violet flame lick at the heel (sheet stage 2/3)
        b.E(x - .02 * s, y, .10 * s, .03 * s, .025 * s, .075 * s, 'vio')
        b.E(x - .035 * s, y, .06 * s, .025 * s, .02 * s, .05 * s, 'vio2')


def leg(b, sg, top, ank, y, r, s, front=True, fl=False, bulge=None):
    b.grp = ('legf_' if front else 'legh_') + ('p' if sg > 0 else 'n')
    if bulge:                                           # muscle: elbow / thigh
        b.E(bulge[0], sg * y, bulge[1], bulge[2], bulge[3] * .9, bulge[4], 'fur')
    b.L((top[0], sg * y, top[2]), (ank, sg * y, .06 * s), r, r * .85, 'fur', seg=8)
    paw(b, ank, sg * y, s, fl)


def ear(b, c, r, sg, h, w, tuft=False, lat=.62, rnd=False):
    """Cat ear: pointed prism (violet inner) or, rnd=True, a round bear-like ear (stage 1)."""
    base = V((c[0] - r[0] * .10, sg * r[1] * lat, c[2] + r[2] * .70))
    if rnd:
        SE(b, base.x - .02, base.y + sg * .03, base.z - .03, w * .36, w * .34, w * .38, 'fur', e=1.0)
        b.E(base.x + .015, base.y + sg * .02, base.z - .02, w * .26, w * .22, w * .28, 'vio3')
        return
    g.prism(b, base + V((-w * .5, -sg * w * .3, 0)), base + V((w * .5, sg * w * .3, 0)),
            base + V((-w * .1, sg * w * .15, h)), w * .20, 'fur')
    g.prism(b, base + V((-w * .25, -sg * w * .12, .01)), base + V((w * .25, sg * w * .12, .01)),
            base + V((-w * .08, sg * w * .10, h * .70)), w * .24, 'vio3')
    if tuft:
        g.prism(b, base + V((-w * .1, sg * w * .15, h * .9)), base + V((w * .1, sg * w * .15, h * .9)),
                base + V((-w * .15, sg * w * .20, h * 1.45)), w * .08, 'fur')


def head(b, c, r, k, ears=None, rnd=False, ek=None, he=1.0, mz=1.0, eyf=.44):
    b.grp = 'head'
    SE(b, *c, *r, 'fur', e=he, ez=he, ex=he)
    SE(b, c[0] + r[0] * (.72 + .10 * (mz - 1)), 0, c[2] - r[2] * (.30 + .06 * (mz - 1)), r[0] * .40 * mz, r[1] * .52 * (.8 + .2 * mz), r[2] * .38 * mz, 'fur2', e=.7 if mz > 1 else .8)   # muzzle
    b.E(c[0] + r[0] * (1.08 + .17 * (mz - 1)), 0, c[2] - r[2] * (.12 + .10 * (mz - 1)), .030 * k, .045 * k, .030 * k, 'nose')
    ex, ey, ez = c[0] + r[0] * (.70 if he >= .95 else .93), r[1] * eyf, c[2] + r[2] * .06
    ow.eyes(b, (ex, ey, ez), ek or k, patch=False)
    b.grp = 'head'
    kk = ek or k
    for sg in (-1, 1):                                  # pale violet ring round the iris
        b.grp = 'eye_' + ('p' if sg > 0 else 'n')
        b.E(ex - .012 * kk, sg * ey, ez, .040 * kk, .080 * kk, .090 * kk, 'vio3')
    b.grp = 'head'
    for sg in (-1, 1):                                  # dark pupil inside the violet iris (sheet: dark crescent in a bright disc)
        b.E(ex + .028 * (ek or k), sg * (ey - .006 * (ek or k)), ez - .004, .030 * (ek or k), .030 * (ek or k), .052 * (ek or k), 'fur3')
    if ears:
        for sg in (-1, 1):
            ear(b, c, r, sg, *ears[:2], tuft=ears[2], rnd=rnd, lat=ears[3] if len(ears) > 3 else .62)


def tail(b, pts, yend=0.0):
    b.grp = 'tail'
    n = len(pts)
    b.chain([(x, yend * (i / (n - 1.0)) ** 1.5, z, r) for i, (x, z, r) in enumerate(pts)], 'fur')


def sparks(b, pts):
    """Floating violet cubes round the monster (the sheet has them on every stage): (x, y, z, size, light?)."""
    b.grp = 'tail'
    for x, y, z, r, lt in pts:
        b.E(x, y, z, r * .6, r * .6, r * .6, 'vio2' if lt else 'vio3')


# ── stage 1: kitten (sheet "Stage 1") ───────────────────────────────────────────────────────────
def stage0(b):
    b.grp = 'body'
    SE(b, -.10, 0, .32, .31, .23, .20, 'fur', e=.8)
    b.E(.08, 0, .33, .17, .22, .18, 'fur2')
    b.E(.17, 0, .30, .05, .10, .08, 'vio3')                                  # violet chest glow
    for sg in (-1, 1):
        leg(b, sg, (.09, 0, .26), .10, .13, .075, 1.05, bulge=(.08, .22, .10, .10, .12))
        leg(b, sg, (-.22, 0, .26), -.24, .14, .08, 1.05, front=False, bulge=(-.22, .24, .12, .12, .13))
    head(b, (.16, 0, .64), (.21, .23, .23), .85, ears=(.16, .20, False, .70), rnd=True, ek=1.15)
    sparks(b, [(-.52, .30, .92, .03, 1), (-.60, -.28, .60, .025, 0), (.36, .36, .78, .028, 1), (.30, -.34, .90, .022, 0), (-.30, .34, .72, .02, 1), (-.44, -.20, .36, .02, 0)])
    tail(b, [(-.34, .30, .06), (-.48, .34, .055), (-.56, .50, .05), (-.52, .68, .045), (-.42, .80, .04)])


# ── stage 2: lynx ────────────────────────────────────────────────────────────────────────────────
def stage1(b):
    b.grp = 'body'
    SE(b, -.08, 0, .56, .42, .21, .26, 'fur', e=.8)
    b.E(.28, 0, .58, .22, .18, .27, 'fur2')
    b.E(.34, 0, .56, .07, .10, .11, 'vio3')                                  # chest glow
    for sg in (-1, 1):
        leg(b, sg, (.30, 0, .52), .32, .13, .09, 1.35, fl=True, bulge=(.28, .46, .13, .10, .16))
        leg(b, sg, (-.36, 0, .52), -.40, .14, .095, 1.35, front=False, fl=True, bulge=(-.34, .52, .16, .11, .20))
    head(b, (.52, 0, .98), (.27, .26, .24), 1.0, ears=(.44, .30, False, .62), ek=1.7)
    b.E(.36, 0, .84, .16, .18, .20, 'fur')       # thick neck
    sparks(b, [(.70, .34, .98, .03, 1), (.62, -.40, .62, .024, 0), (-.20, .38, 1.06, .026, 1), (-.60, -.30, .80, .022, 0), (-1.12, .34, .92, .03, 1), (.10, -.34, .96, .02, 1), (-.80, .30, .40, .024, 0)])
    b.grp = 'body'
    for x, h in ((.26, .20), (.04, .28), (-.16, .24), (-.34, .18)):
        flame(b, [(x + .06, .74), (x - .03, .74 + h * .4), (x + .06, .74 + h * .75), (x - .02, .74 + h)], .085, ry=.04, tip=.6)
    tail(b, [(-.54, .66, .05), (-.76, .60, .045), (-.92, .46, .04), (-.98, .52, .035), (-.98, .62, .03)])
    flame(b, [(-.98, .54), (-1.06, .70), (-1.04, .84), (-.96, .94)], .11, ry=.045)


# ── stage 3: lion ────────────────────────────────────────────────────────────────────────────────
def head_lion(b, c, a=.27, w=.29, h=.23):
    """Panther head rebuilt from the sheet (front/3-4/side crops): broad flat-domed skull, widest at the jowls, short BLUNT muzzle
    with a big rounded violet nose pad, rounded chin, small round dark ears at the top corners (set outward), slanted angular
    violet eyes (outer corner high) under a dark brow, dark cheek fur."""
    b.grp = 'head'
    cx, cz = c[0], c[2]
    SE(b, cx, 0, cz, a, w, h, 'fur', e=.78, ez=1.0)                                    # skull: broad, flat-domed
    for sg in (-1, 1):                                                                  # jowls: widest part of the face, below the eyes
        SE(b, cx + a * .10, sg * w * .66, cz - h * .38, a * .62, w * .40, h * .58, 'fur', e=.8)
    SE(b, cx + a * .90, 0, cz - h * .30, a * .34, w * .64, h * .46, 'fur2', e=.7)      # blunt wide muzzle
    SE(b, cx + a * .72, 0, cz - h * .72, a * .40, w * .46, h * .28, 'fur', e=.8)       # rounded chin / lower jaw
    b.E(cx + a * 1.22, 0, cz - h * .12, .028, .068, .034, 'nose')                       # nose pad: wide on top ...
    b.E(cx + a * 1.20, 0, cz - h * .28, .026, .040, .034, 'nose')                       # ... tapering down (sheet: rounded triangle)
    for sg in (-1, 1):
        b.grp = 'eye_' + ('p' if sg > 0 else 'n')
        ex, ey, ez = cx + a * .80, sg * w * .46, cz + h * .10
        b.E(ex, ey, ez, .040, .115, .066, 'vio', (sg * .50, 0, 0))                     # slanted angular eye, outer corner up
        b.E(ex + .024, ey - sg * .026, ez - .012, .024, .060, .036, 'vio2', (sg * .50, 0, 0))
        b.E(ex + .034, ey - sg * .040, ez - .016, .016, .028, .020, 'glow', (sg * .50, 0, 0))   # bright inner patch
        b.grp = 'head'
        b.E(ex - .012, ey + sg * .006, ez + .082, .030, .112, .022, 'fur3', (sg * .50, 0, 0))   # dark brow bar over the eye
        SE(b, cx - a * .26, sg * w * .86, cz + h * .58, .088, .080, .090, 'fur', e=1.0)           # small round ear, top corner, outward
        b.E(cx - a * .14, sg * w * .84, cz + h * .58, .034, .058, .064, 'ear')


NO_MANE = False


def mane(b):
    """Mane as a CAPE that hugs the neck (sheet): rings of flat plates lying TANGENT to a swept tube that runs from just behind
    the head, over the withers, to mid-back; every plate points along the flow (back) and overlaps the next ring like shingles,
    so the outline is smooth with a ragged trailing edge. Wider than the head at the front (halo), thinner towards the back,
    dark/mid/light patches, a crest of spikes over the crown, and a down-pointing shingled V on the chest."""
    if NO_MANE:
        return
    b.grp = 'head'
    spine = [V(p) for p in ((.50, 0, 1.31), (.28, 0, 1.24), (-.02, 0, 1.12), (-.30, 0, 1.02))]
    Ry = (.37, .39, .33, .22)
    Rz = (.31, .33, .28, .16)

    def at(t):
        u = min(2.999, t * 3)
        i = int(u)
        f = u - i
        return spine[i].lerp(spine[i + 1], f), (spine[i + 1] - spine[i]).normalized(), Ry[i] + (Ry[i + 1] - Ry[i]) * f, Rz[i] + (Rz[i + 1] - Rz[i]) * f
    for t in (0.0, .25, .5, .75):                                         # solid core: no see-through gaps
        c, _, ry, rz = at(t)
        SE(b, c.x, 0, c.z, .13, ry * .78, rz * .78, 'mane1', e=.8)
    J = 11
    tones = ('mane1', 'mane2', 'mane2', 'mane3', 'mane2', 'mane1', 'mane2')
    for j in range(J):
        t = j / (J - 1.0)
        c, T, ry, rz = at(t)
        n = int(15 - 5 * t)
        for i in range(n):
            th = math.radians(-40 + 260 * (i + .5 * (j % 2)) / (n - 1.0))      # from low on one side, over the top, to low on the other
            cy, sz = math.cos(th), math.sin(th)
            P = c + V((0, ry * cy, rz * sz))
            nrm = V((0, rz * cy, ry * sz)).normalized()                         # outward surface normal in the y-z plane
            drop = .22 * (1 - abs(sz)) + .10                                   # side plates droop along the body
            d = (T + V((0, 0, -drop)) + nrm * (.05 + .10 * (1 - t) * max(0.0, sz))).normalized()
            across = V((0, -sz, cy)).normalized()
            circ = 2 * math.pi * (ry + rz) / 2 * (260 / 360.0)
            half = circ / n * .62
            h = math.sin(i * 2.7 + j * 1.9) * .5 + .5
            ln = (.30 + .10 * (1 - t) + .12 * t) * (.70 + .55 * h)             # ragged: lengths vary plate to plate
            hsh = ((i // 2) * 5 + (j // 2) * 3) % 7
            tone = tones[hsh]
            if sz > .55 and t < .6:
                tone = 'mane3' if hsh % 2 else 'mane2'
            elif sz < .1:
                tone = 'mane1' if hsh % 2 else 'mane2'
            g.tri_feather(b, P - T * .02, d, across, ln, half, .028, tone)
    for k, (y, ln) in enumerate(((0.0, .30), (-.12, .22), (.12, .22))):      # crest: three spikes, centre tallest
        d = V((-.45, y * .8, 1.0)).normalized()
        g.tri_feather(b, V((.46, y, 1.50)), d, V((1, 0, 0)), ln, .075, .04, 'mane3' if k == 0 else 'mane2')
    for r_, (zz, wmax, ln) in enumerate(((1.02, .20, .20), (.95, .17, .20), (.88, .13, .20), (.81, .08, .18))):   # shingled chest V, tips down
        nr = 4 - r_
        for i in range(nr):
            y = (i - (nr - 1) / 2) * (wmax * 2 / max(1, nr - 1)) * (1 if nr > 1 else 0)
            tone = ('mane2', 'mane1', 'mane3')[(i + r_) % 3]
            g.tri_feather(b, V((.66 - .03 * r_, y, zz)), V((.18, y * .4, -1)).normalized(), V((0, 1, 0)), ln, .085, .032, tone)


def leg_h(b, sg, top, hock, ank, y, r, s, bulge):
    """Cat hind leg: big thigh, shin angled back to the hock, then the paw forward (sheet side view)."""
    b.grp = 'legh_' + ('p' if sg > 0 else 'n')
    b.E(bulge[0], sg * y, bulge[1], bulge[2], bulge[3], bulge[4], 'fur')
    b.L((top[0], sg * y, top[1]), (hock[0], sg * y, hock[1]), r, r * .80, 'fur', seg=8)
    b.L((hock[0], sg * y, hock[1]), (ank, sg * y, .06 * s), r * .80, r * .72, 'fur', seg=8)
    b.E(hock[0] - .03, sg * y, hock[1] + .02, .05, .045, .08, 'vio')           # violet flame lick at the hock
    paw(b, ank, sg * y, s, False)


LIFT = .12


def stage2(b):
    """Panther-lion side profile (sheet): withers high, back sloping down to a lower rump, tucked-up waist, head carried high
    on a thick neck, front legs straight, hind legs angled (thigh forward, hock back, paw forward), tail drooping to a low flame."""
    b.grp = 'body'
    SE(b, -.12, 0, .80, .46, .29, .31, 'fur', e=.8)               # waist
    SE(b, -.56, 0, .74, .30, .29, .30, 'fur', e=.8)               # rump (lower than the withers)
    b.E(.38, 0, .88, .34, .32, .40, 'fur2')                       # deep chest / withers
    b.E(.60, 0, 1.12, .28, .25, .30, 'fur2')                      # thick neck rising to the head
    for sg in (-1, 1):
        leg(b, sg, (.44, 0, .80), .46, .17, .12, 2.0, fl=True, bulge=(.40, .62, .17, .15, .22))
        leg_h(b, sg, (-.50, .70), (-.80, .34), -.64, .20, .12, 2.0, (-.50, .66, .27, .18, .31))
    head_lion(b, (.80, 0, 1.28))
    b.grp = 'head'
    mane(b)
    for sg in (-1, 1):                                    # flat shoulder crystals
        for k, (dy, dz, ln) in enumerate(((.18, .30, .28), (.30, .12, .20))):
            p = V((.36 - .08 * k, sg * (.36 + k * .02), 1.08 - .06 * k))
            d = V((-.15, sg * dy * 2, dz * 3)).normalized()
            g.tri_feather(b, p, d, V((1, 0, 0)), ln, .06, .03, 'crystal')
    b.grp = 'body'
    if not NO_MANE:
        sparks(b, [(-1.60, .50, 1.50, .035, 1), (-1.76, .10, 1.10, .03, 1), (-1.20, .70, 1.62, .03, 0), (.20, .56, 1.66, .03, 1), (.90, -.50, 1.62, .03, 0), (-.30, -.62, 1.50, .028, 1), (.50, .60, .70, .024, 0)])
    tail(b, [(-.80, .92, .07), (-0.89, .72, .06), (-1.05, .46, .05), (-1.19, .30, .045)], yend=.30)
    flame(b, [(-1.19, .30), (-1.31, .52), (-1.36, .82), (-1.31, 1.10), (-1.20, 1.32)], .34, y=.30, ry=.06, yaw=.38)
    flame(b, [(-1.22, .46), (-1.14, .72), (-1.08, .90)], .12, y=.30, ry=.06, yaw=.38)
    wisps(b, [(-1.48, .98, .16), (-1.12, 1.18, .14), (-1.51, .74, .12)], y=.30)
    for o in b.objs:                                      # lift everything but the legs: longer legs, the body stands higher
        if not str(o.get('grp', '')).startswith('leg'):
            o.location.z += LIFT


STAGES = {0: stage0, 1: stage1, 2: stage2}


def render_all(st, out, views, samples, size, cached=False):
    import time
    t0 = time.time()
    blend = os.path.abspath(os.path.join(out, 'vox_s%d.blend' % st))
    if cached:
        bpy.ops.wm.open_mainfile(filepath=blend)
        ob = bpy.data.objects['voxels']
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        tw.SMOOTH_MATS = not g.FAST
        tw.DEPTH = 8
        b = ph.P(dict(BASE), 1.0)
        STAGES[st](b)
        k = SCALE.get(st, 1.0)                           # finer voxels for the small stages: scale up before the fixed-size voxel grid
        if k != 1.0:
            from mathutils import Matrix
            bpy.context.view_layer.update()
            for o in b.objs:
                o.matrix_world = Matrix.Scale(k, 4) @ o.matrix_world
            bpy.context.view_layer.update()
        ob = tw.voxelise(b.objs)
        print('TIME voxelise %.1f' % (time.time() - t0))
        K.lighting(sky=0.9, sun=4.5)
        K.rim_light(Vector((-0.6, 0.5, 0.7)))
        if views == ['none']:
            bpy.ops.wm.save_as_mainfile(filepath=blend)
            return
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
    for v in views:
        cam = bpy.data.cameras.new('cam_' + v)
        cam.type = 'ORTHO'
        co = bpy.data.objects.new('cam_' + v, cam)
        sc.collection.objects.link(co)
        off = VIEWS[v] if v != 'q' else Vector((VIEWS[v].x, VIEWS[v].y, Q_Z[st]))
        co.location = c + off
        co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        cam.ortho_scale = g.tight(co, corners)
        sc.camera = co
        K.render(os.path.join(out, 'shadowcat_s%d_%s.png' % (st, v)))


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    import traceback
    ap = argparse.ArgumentParser()
    ap.add_argument('--stages', default='0,1,2')
    ap.add_argument('--views', default='front')
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--size', type=int, default=560)
    ap.add_argument('--fast', action='store_true')
    ap.add_argument('--cached', action='store_true')
    a = ap.parse_args(argv)
    g.FAST = a.fast
    os.makedirs(a.out, exist_ok=True)
    for st in [int(s) for s in a.stages.split(',')]:
        try:
            render_all(st, a.out, a.views.split(','), a.samples, a.size, a.cached)
        except Exception:
            print('FAILED', st)
            traceback.print_exc()


if __name__ == '__main__':
    main()
