"""Verdigris lantern golem line (3 stages, user 1-3 = code s0-s2), from docs/reference/lantern_sheet.jpg.

    blender --background --python tool/blender/lantern.py -- --out <ABS>/docs/renders/monsters/lantern_vN [--stages 0,1,2] [--views front,q,side,back] [--nolight]

All numbers are fractions of the figure height (measured on the sheet, see CFG), scaled by CFG[st]['s'].
Axes: x forward, y sideways, z up, feet on z=0.  Body = wide flat lantern box (glow window in a bronze frame), flared
bronze eave + stepped teal roof + ring, slim glyph-armour arms, golden wings from stage 2, stepped tail.
Live element (docs/monster_standard.md): the lantern glow.  --nolight bakes the window dark (material group 'glow*' -> 'nolight*')
for the live Flutter glow overlay; anchors: see LIGHT_ANCHORS (window rect per stage/view).
Phoenix eyes (owl.eyes), nothing floats: every group touches the body.
"""
import math
import os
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
BOX = .20          # box exponent (boxy voxel look)
NOLIGHT = False
PAINT = False
GAME = False
VIEWS = dict(front=Vector((6.0, 0.01, .30)), side=Vector((0.01, -6.0, .30)), back=Vector((-6.0, 0.01, .30)), q=Vector((4.9, 3.5, .55)))

# fractions of figure height, measured on docs/reference/lantern_sheet.jpg
CFG = {
    0: dict(s=.85, zl=.14, zp=.19, zb=.25, zt=.56, hw=.234, bw=.250, pw=.163, ew=.281, ez0=.565, ez1=.640, rz1=.822, rw0=.262, rw1=.085, nroof=7,
            ringz=.93, ringr=.062, lw=.056, wing=0),
    1: dict(s=.97, zl=.18, zp=.25, zb=.326, zt=.607, hw=.21, bw=.227, pw=.15, ew=.270, ez0=.607, ez1=.660, rz1=.850, rw0=.225, rw1=.07, nroof=8,
            ringz=.935, ringr=.060, lw=.052, wing=1),
    2: dict(s=1.12, zl=.185, zp=.262, zb=.326, zt=.569, hw=.19, bw=.218, pw=.13, ew=.256, ez0=.582, ez1=.646, rz1=.745, rw0=.225, rw1=.135, nroof=5,
            ringz=.945, ringr=.057, lw=.052, wing=2),
}


class Ctx:
    S = 1.0
    st = 0
    c = None


def box(b, x, y, z, rx, ry, rz, m, rot=None, e=None):
    S = Ctx.S
    ee = BOX if e is None else e
    SE(b, x * S, y * S, z * S, rx * S, ry * S, rz * S, m, e=ee, rot=rot, ez=ee, ex=ee)


def bar(b, p0, p1, hw, hh, m, up=(0, 0, 1)):
    """Box from p0 to p1 (fractions), half width hw across, hh up."""
    p0, p1 = V(p0), V(p1)
    d = p1 - p0
    ln = d.length
    if ln < 1e-5:
        return
    x = d / ln
    u = V(up) - x * V(up).dot(x)
    if u.length < 1e-4:
        u = V((0, 1, 0)) - x * x.y
    u.normalize()
    w = u.cross(x)
    eul = tuple(Matrix((x, w, u)).transposed().to_euler())
    c = (p0 + p1) / 2
    box(b, c.x, c.y, c.z, ln / 2, hw, hh, m, rot=eul)


def lin(b, p0, p1, r0, r1, m):
    S = Ctx.S
    b.L(tuple(V(p0) * S), tuple(V(p1) * S), r0 * S, r1 * S, m, seg=6)


# ── body ──────────────────────────────────────────────────────────────────────────────────────────
def body(b, c, st):
    hw, zb, zt = c['hw'], c['zb'], c['zt']
    zc, hh = (zb + zt) / 2, (zt - zb) / 2
    gm = ('nolight', 'nolight2', 'nolight3') if NOLIGHT else ('glow', 'glow2', 'glow3')
    b.grp = 'body'
    box(b, 0, 0, zc, hw * .95, hw * .95, hh * .97, gm[0])
    gmid = 'nolight2' if NOLIGHT else 'glowmid'
    if st < 2:                                                                        # soft glow gradient (cream centre) front/back/sides
        box(b, hw * .90, 0, zc, .010, hw * .78, hh * .80, gmid, e=.55)
        box(b, hw * .91, 0, zc, .010, hw * .52, hh * .55, gm[1], e=.55)
        box(b, hw * .92, 0, zc, .010, hw * .26, hh * .34, gm[2], e=.6)
        for sy in (-1, 1):
            box(b, 0, sy * hw * .90, zc, hw * .70, .010, hh * .78, gmid, e=.55)
            box(b, 0, sy * hw * .91, zc, hw * .40, .010, hh * .50, gm[1], e=.55)
    else:
        box(b, hw * .90, 0, zc, .010, hw * .80, hh * .82, gmid, e=.55)
        for sy in (-1, 1):
            box(b, 0, sy * hw * .90, zc, hw * .72, .010, hh * .80, gmid, e=.55)
    pw = .022
    b.grp = 'frame'
    for sx in (-1, 1):
        for sy in (-1, 1):                                                            # corner posts
            box(b, sx * (hw - pw), sy * (hw - pw), zc, pw, pw, hh * 1.0, 'bronze')
    for z, hz in ((zt - .014, .020), (zb + .014, .020)):                              # top / bottom frame bars all round
        box(b, hw - .008, 0, z, .010, hw, hz, 'bronze2')
        box(b, -hw + .008, 0, z, .010, hw, hz, 'bronze2')
        box(b, 0, hw - .008, z, hw, .010, hz, 'bronze2')
        box(b, 0, -hw + .008, z, hw, .010, hz, 'bronze2')
    for sy in (-1, 1):                                                                # side posts mid
        box(b, 0, sy * (hw - .006), zc, .020, .010, hh * .98, 'bronze')
    # orange corner brackets (sheet: small bright squares in the 4 front corners)
    for sy in (-1, 1):
        for sz in (-1, 1):
            box(b, hw - .002, sy * (hw - .055), zc + sz * (hh - .045), .008, .016, .016, gm[1])
    # back: ALWAYS a lit lantern window with bronze mullions (all stages); only a clean bronze frame around it
    box(b, -hw * .90, 0, zc, .010, hw * .78, hh * .80, gmid, e=.55)
    box(b, -hw * .91, 0, zc, .010, hw * .52, hh * .55, gm[1], e=.55)
    box(b, -hw + .004, 0, zc, .008, hw * .90, .008, 'bronze')
    for yy in (-hw * .34, hw * .34):
        box(b, -hw + .004, yy, zc, .008, .008, hh * .92, 'bronze')
    if st >= 1:
        for sy in (-1, 1):
            box(b, -hw + .004, sy * hw * .90, zc, .008, hw * .06, hh * .94, 'bronze2')
        box(b, -hw + .004, 0, zc + hh * .90, .008, hw * .90, hh * .06, 'bronze2')
        box(b, -hw + .004, 0, zc - hh * .90, .008, hw * .90, hh * .06, 'bronze2')
    if st == 2:
        # glowing diamond (stepped) on front and sides
        for k, (w, h) in enumerate(((.115, .018), (.095, .036), (.07, .054), (.045, .072), (.02, .088))):
            pass
        rows = [(.026, 0), (.052, .020), (.078, .040), (.104, .060), (.078, .080), (.052, .100)]
        for ax in ('f', 's'):
            for wd, dz in ((.100, 0), (.085, .020), (.065, .040), (.045, .060), (.025, .078)):
                for sg in (-1, 1):
                    zz = zc + sg * dz
                    if ax == 'f':
                        box(b, hw + .002, 0, zz, .006, wd, .012, gm[2] if dz < .045 else gm[1])
                    else:
                        for sy in (-1, 1):
                            box(b, 0, sy * (hw + .002), zz, wd * .85, .006, .012, gm[2] if dz < .045 else gm[1])
        for sg_ in (-1, 1):                                                           # bronze diamond outline (front): stepped, reads even when lit
            for k, (wd, dz) in enumerate(((.100, 0), (.085, .020), (.065, .040), (.045, .060), (.025, .078), (.006, .094))):
                for sx_ in (-1, 1):
                    box(b, hw + .004, sx_ * (wd + .014), zc + sg_ * dz, .007, .012, .013, 'bronze')
            box(b, hw + .004, 0, zc + sg_ * .104, .007, .026, .012, 'bronze')
        for sy in (-1, 1):                                                            # orange stepped border squares
            box(b, hw + .001, sy * (hw * .70), zc + hh * .62, .006, .016, .016, gm[1])
            box(b, hw + .001, sy * (hw * .70), zc - hh * .62, .006, .016, .016, gm[1])
    b.grp = 'waist'
    zbc = (c['zp'] + zb) / 2
    bh = (zb - c['zp']) / 2
    bw = c['bw']
    if st == 0:
        box(b, 0, 0, zbc, bw, bw, bh, 'bronze')
        box(b, 0, 0, zbc + bh * .75, bw * 1.0, bw * 1.0, bh * .25, 'bronze2')
    else:
        box(b, 0, 0, zbc, bw, bw, bh, 'bronze')                                       # gold belt
        box(b, bw * .08, 0, zbc, bw * .96, bw * .86, bh * .45, 'teal2')                # teal inlay band
        box(b, bw, 0, zbc, .008, .034, bh * .98, 'bronze2')                            # buckle
        box(b, bw + .006, 0, zbc, .006, .016, bh * .5, 'teal3')
        box(b, -bw, 0, zbc, .008, .034, bh * .98, 'bronze2')
    box(b, 0, 0, (c['zl'] + c['zp']) / 2, c['pw'], c['pw'], (c['zp'] - c['zl']) / 2 + .004, 'bronzedark')     # pelvis
    if st == 2:
        box(b, 0, 0, c['zl'] + .01, c['pw'] * .55, c['pw'] * .55, .016, 'teal3')
        box(b, c['pw'] + .004, 0, (c['zl'] + c['zp']) / 2 + .012, .010, c['pw'] * .85, (c['zp'] - c['zl']) / 2 * .8, 'bronze2')      # hip plate
        box(b, c['pw'] + .010, 0, (c['zl'] + c['zp']) / 2 + .012, .008, c['pw'] * .55, (c['zp'] - c['zl']) / 2 * .5, 'teal3')
        box(b, c['pw'] + .016, 0, (c['zl'] + c['zp']) / 2 + .012, .008, c['pw'] * .22, (c['zp'] - c['zl']) / 2 * .24, 'bronze2')
        box(b, bw + .004, 0, zbc, .010, bw * .90, bh * 1.04, 'bronze2')                    # gold belt front plate
        box(b, bw + .010, 0, zbc, .008, bw * .60, bh * .60, 'teal3')
    return zc, hh


def roof(b, c, st):
    hw, ew, ez0, ez1 = c['hw'], c['ew'], c['ez0'], c['ez1']
    b.grp = 'roof'
    em = 'bronze' if st == 0 else 'bronze2'
    box(b, 0, 0, (ez0 + ez1) / 2, ew, ew, (ez1 - ez0) / 2, em)                       # eave slab
    box(b, 0, 0, ez0 + .004, ew * 1.0, ew * 1.0, .008, 'bronze' if st == 0 else 'bronzedark')
    if st >= 1:
        for sx in (-1, 1):                                                           # upswept horn tips (all 4 corners)
            for sy in (-1, 1):
                box(b, sx * (ew - .014), sy * (ew - .014), ez1 + .026, .016, .016, .030, 'bronze2')
                box(b, sx * (ew - .014), sy * (ew - .014), ez1 + .058, .012, .012, .012, 'bronze2')
        for sy in (-1, 1):                                                           # eave rim ridge along the edge
            box(b, 0, sy * (ew - .006), ez1 + .006, ew, .008, .010, 'bronze')
        for sx in (-1, 1):
            box(b, sx * (ew - .006), 0, ez1 + .006, .008, ew, .010, 'bronze')
    n = c['nroof']
    th = (c['rz1'] - ez1) / n / 2
    z = ez1
    for i in range(n):
        w = c['rw0'] + (c['rw1'] - c['rw0']) * i / max(1, n - 1)
        m = ('teal', 'teal2', 'bronze')[i % 3]
        if i == 0:
            m = 'bronze'
        elif i == 1:
            m = 'bronze2'
        if st == 2 and i >= 2:
            m = ('teal', 'teal2', 'bronze2')[i % 3]
        box(b, 0, 0, z + th, w, w, th, m)
        z += th * 2
    zt = z
    if st >= 1:                                                                      # roof medallion on the front slope
        zz = ez1 + .035
        xm = c['rw0'] + .006
        box(b, xm, 0, zz, .010, .040, .040, 'bronze2')
        box(b, xm + .006, 0, zz, .008, .026, .026, 'teal3')
        box(b, xm + .012, 0, zz, .008, .012, .012, 'bronze2')
        box(b, -xm, 0, zz, .010, .040, .040, 'bronze2')
        box(b, -xm - .006, 0, zz, .008, .022, .022, 'teal3')
    if st == 2:                                                                      # upper tier: small gold eave with horns
        z2 = zt + .002
        box(b, 0, 0, z2 + .012, .175, .175, .014, 'bronze2')
        box(b, 0, 0, z2 + .004, .175, .175, .004, 'bronzedark')
        for sx in (-1, 1):
            for sy in (-1, 1):
                box(b, sx * .163, sy * .163, z2 + .042, .014, .014, .024, 'bronze2')
        zz = z2 + .024
        for i in range(5):
            w = .140 - .022 * i
            box(b, 0, 0, zz + .012, w, w, .012, 'teal' if i % 2 == 0 else 'bronze')
            zz += .024
        zt = zz
    b.grp = 'ring'
    zr = c['ringz']
    JOINTS['ring'] = (0, 0, c['ringz'] - c['ringr'])
    box(b, 0, 0, (zt + zr - c['ringr']) / 2 + .002, .018, .018, abs(zr - c['ringr'] - zt) / 2 + .006, 'bronze')       # stalk / neck
    box(b, 0, 0, zt + .006, .036, .036, .008, 'bronze')
    r = c['ringr']
    a = r * .62
    for (yy, zz, hy, hz) in ((0, r - a * .0, a * 1.2, .014), (0, -r, a * 1.2, .014), (r, 0, .014, a * 1.2), (-r, 0, .014, a * 1.2),
                             (r * .75, r * .75, .014, .014), (-r * .75, r * .75, .014, .014), (r * .75, -r * .75, .014, .014), (-r * .75, -r * .75, .014, .014)):
        box(b, 0, yy, zr + zz, .016, hy, hz, 'bronze')


def face(b, c, st):
    hw, zb, zt = c['hw'], c['zb'], c['zt']
    zc = (zb + zt) / 2 + (0.0, 0.0, .036)[st]
    k = (.60, .60, .56)[st] * Ctx.S
    ey = (.108, .108, .142)[st]
    ezo = (0.0, 0.0, -.030)[st]
    JOINTS['eye_p'] = (hw + .004, ey, zc + .002)
    JOINTS['eye_n'] = (hw + .004, -ey, zc + .002)
    JOINTS['body'] = (0, 0, .30)
    b.grp = 'head'
    if NOLIGHT:                                                                      # dark window: gold ring + bigger patch keep the pupils readable
        Eb = b.E
        for sg in (-1, 1):
            b.grp = 'head'
            b.grp = 'eye_' + ('p' if sg > 0 else 'n')
            Eb((hw + .0) * Ctx.S, sg * ey * Ctx.S, (zc + .002) * Ctx.S, .050 * k, .085 * k, .098 * k, 'eyering')
    n0 = len(b.objs)
    ow.eyes(b, ((hw + .004) * Ctx.S, ey * Ctx.S, (zc + .002) * Ctx.S), k, wy=.14 * Ctx.S / k * k, tilt=.0, bk=(.30, .20, .18)[st], bz=(.095, .125, .105)[st], hl=.030, patch=True, pk=1.15 if NOLIGHT else .80)
    for o in b.objs[n0:]:
        if o.get('grp') is None or str(o.get('grp')) in ('head', 'body'):
            o['grp'] = 'eye_p' if o.location.y > 0 else 'eye_n'


# ── limbs ─────────────────────────────────────────────────────────────────────────────────────────
def glyph(b, x, y, z, h, face, m1='bronze2', m2='teal3', e=.10):
    """Square spiral plate (concentric bronze rim + inner teal + bar), face = 'x' (front/back) or 'y' (outer side)."""
    t = h * .18
    def bx(cx, cy, cz, hx, hy, hz, m):
        box(b, cx, cy, cz, hx, hy, hz, m)
    if face == 'x':
        bx(x, y, z, .006, h, h, m1)
        bx(x + .004, y, z, .006, h * .72, h * .72, m2)
        bx(x + .008, y, z, .006, h * .50, h * .50, m1)
        bx(x + .012, y, z, .006, h * .27, h * .27, m2)
        bx(x + .006, y + h * .45, z - h * .1, .006, t * .8, h * .25, m1)
    else:
        sg = 1 if y > 0 else -1
        bx(x, y, z, h, .006, h, m1)
        bx(x, y + sg * .004, z, h * .72, .006, h * .72, m2)
        bx(x, y + sg * .008, z, h * .50, .006, h * .50, m1)
        bx(x, y + sg * .012, z, h * .27, .006, h * .27, m2)


FW = {0: .04, 1: .06, 2: .06}
FRONT = {0: .08, 1: -.02, 2: -.01}
REAR = {0: -.32, 1: -.27, 2: -.27}
ARM = {  # per stage: pauldron (yc, zc, hw, hz), forearm (yc, zc, hw, hz), hand z range
    0: dict(p=(.290, .385, .050, .060), f=(.340, .224, .056, .080), hz=(.157, .083)),
    1: dict(p=(.268, .460, .066, .068), f=(.326, .267, .060, .085), hz=(.190, .070)),
    2: dict(p=(.282, .470, .090, .092), f=(.344, .270, .078, .090), hz=(.200, .040)),
}


def arm(b, c, sg, st):
    A = ARM[st]
    gp = 'arm_' + ('p' if sg > 0 else 'n')
    b.grp = gp
    py, pz, pw, ph_ = A['p']
    fy, fz, fw, fh = A['f']
    hw = c['hw']
    big = st >= 1
    # shoulder pauldron (tilted outward a little)
    box(b, .010, sg * py, pz, pw * 1.05, pw, ph_, 'bronze' if st == 0 else 'bronze2', rot=(-sg * .16, 0, 0))
    if big:
        box(b, .010 + pw * .98, sg * py, pz, .012, pw * .86, ph_ * .86, 'teal2', rot=(-sg * .16, 0, 0))
        glyph(b, .010 + pw * 1.0, sg * (py + .004), pz, min(pw, ph_) * .62, 'x')
        box(b, .010, sg * (py + pw * .30), pz + ph_ * 1.0, pw * 1.0, pw * .72, .014, 'bronze2', rot=(-sg * .16, 0, 0))
        if st == 2:
            box(b, .010, sg * (py + pw * .45), pz + ph_ * 1.0 + .026, pw * .80, pw * .56, .014, 'bronze', rot=(-sg * .16, 0, 0))
            glyph(b, .010 + pw * .02, sg * (py + pw * 1.02), pz, min(pw, ph_) * .70, 'y', 'bronze2', 'teal3')
    # strap (dark) from the body side down to the forearm = attaches the arm to the body
    box(b, .006, sg * (py + .006), (pz - ph_ + fz + fh) / 2 + .004, .030 if big else .024, .032 if big else .024, (pz - ph_ - fz - fh) / 2 + .014, 'dark2')
    xf = .014 + FW[st] * .7
    b.grp = gp + '_low'
    box(b, xf, sg * fy, fz, fw, fw * .95, fh, 'bronzedark' if st == 2 else 'bronze', rot=(sg * .08, -.30, 0))
    if big:
        box(b, xf + fw * .98, sg * fy, fz, .014, fw * .92, fh * .94, 'bronze2', rot=(sg * .08, -.30, 0))
        glyph(b, xf + fw * 1.0, sg * fy, fz, min(fw, fh) * .78, 'x', 'bronze2', 'teal3')
        box(b, xf, sg * (fy + fw * .98), fz, fw * .92, .012, fh * .94, 'bronze', rot=(sg * .08, -.30, 0))
        glyph(b, xf, sg * (fy + fw * 1.02), fz, min(fw, fh) * .74, 'y', 'bronze2', 'teal3')
        box(b, xf, sg * fy, fz + fh * .96, fw * 1.04, fw * 1.0, .012, 'bronze2')
    else:
        box(b, xf, sg * fy, fz + fh * .9, fw * 1.04, fw * 1.04, .012, 'bronze')
    # hand
    z1, z0 = A['hz']
    hz_c, hh_ = (z1 + z0) / 2, (z1 - z0) / 2
    hy = sg * (fy + .008)
    xh = FW[st] + .010
    JOINTS[gp] = (.010, sg * py, pz + ph_ * .6)
    JOINTS[gp + '_low'] = (xf, sg * fy, fz + fh * .9)
    if st == 0:
        box(b, xh + .012, hy, hz_c, .036, .036, hh_, 'dark2')
    else:
        hwd = fw * .78
        box(b, xh, hy, z1 - hh_ * .38, hwd, hwd, hh_ * .38, 'teal3')                  # palm
        box(b, xh + hwd * .55, hy, hz_c - hh_ * .2, hwd * .62, hwd * .55, hh_ * .22, 'teal')    # claw finger forward
        box(b, xh + hwd * .80, hy, z0 + hh_ * .15, hwd * .45, hwd * .40, hh_ * .15, 'teal')
        box(b, xh - hwd * .45, hy, z0 + hh_ * .5, hwd * .40, hwd * .55, hh_ * .50, 'teal3')      # claw thumb back


def foot(b, lx, y, w):
    box(b, lx + .004, y, .040, w * 1.04, w * 1.02, .036, 'teal')                    # foot block
    box(b, lx + .035, y, .012, w * 1.15, w * 1.06, .012, 'bronze')                   # toe comb
    box(b, lx + .004, y, .078, w * 1.05, w * 1.03, .010, 'bronze')                   # ankle ring


JOINTS = {}       # rig pivots in figure-height fractions (multiply by CFG[st]['s']); filled while building
FEATHERS = []     # stage 3 wing: one rig part per fan feather (name, side, alpha, axis) so the wing folds like a fan; filled while building


def leg(b, c, sg, st):
    """Front leg (thigh, shin, foot) + hind leg (thigh, shin, foot) per side. Sheet side view: lunge pose, the hind leg stands far behind.
    Hind thigh angles back from the pelvis -> knee block -> shin -> foot; everything touches the pelvis/body."""
    zl = c['zl']
    w = c['lw']
    y = sg * .130
    sx = 'p' if sg > 0 else 'n'
    thc = 'dark2' if st == 0 else ('bronzedark' if st == 2 else 'bronze')
    lx = FRONT[st]
    # front leg
    b.grp = 'legf_%s_0' % sx
    if st == 0:
        box(b, lx, y, zl * .80, .038, .038, zl * .28, 'dark2')
    else:
        box(b, lx, y, zl * .83, w, w * .98, zl * .19, thc)
    b.grp = 'legf_%s_1' % sx
    if st >= 1:
        box(b, lx, y, zl * .45, w, w * .98, zl * .19, thc)
        box(b, lx + w * .98, y, zl * .52, .010, w * .45, w * .45, 'bronze')
        box(b, lx + w * .98 + .006, y, zl * .52, .008, w * .24, w * .24, 'rust')
    else:
        box(b, lx, y, zl * .30, .034, .034, zl * .12, 'dark2')
    b.grp = 'legf_%s_2' % sx
    foot(b, lx, y, w)
    JOINTS['legf_%s_0' % sx] = (lx, y, zl)
    JOINTS['legf_%s_1' % sx] = (lx, y, zl * .64)
    JOINTS['legf_%s_2' % sx] = (lx, y, .082)
    # hind leg
    fx = REAR[st]
    th = .032 if st == 0 else w * .85
    kx, kz = (fx * .6 - .02, .125)
    hip = (-.02, y, zl + .03)
    b.grp = 'legh_%s_0' % sx
    bar(b, hip, (kx, y, kz + th * .6), th, th, thc)                                    # thigh
    b.grp = 'legh_%s_1' % sx
    box(b, kx, y, kz, th * 1.1, th * 1.05, th * 1.05, 'bronze2' if st else 'dark2')     # knee joint block
    bar(b, (kx, y, kz), (fx + .004, y, .075), th * .92, th * .92, 'bronze' if st else 'dark2')   # shin
    if st >= 1:
        box(b, kx * .98, y + sg * (th * 1.0), kz + .02, .040, .008, .040, 'bronze')     # side knee plate
        box(b, kx * .98, y + sg * (th * 1.0 + .006), kz + .02, .022, .008, .022, 'rust')
    b.grp = 'legh_%s_2' % sx
    foot(b, fx, y, w)
    JOINTS['legh_%s_0' % sx] = hip
    JOINTS['legh_%s_1' % sx] = (kx, y, kz)
    JOINTS['legh_%s_2' % sx] = (fx, y, .078)


def tail(b, c, st):
    """Stepped wedge tail: root on the back wall at belt level, stairs down and far back (sheet side view)."""
    b.grp = 'tail'
    hw = c['hw']
    n = 5 if st == 0 else 8
    x0, x1 = (-hw - .02, -.46) if st == 0 else (-hw - .02, -.56 - .02 * (st == 1))
    z0, z1 = ((c['zp'] + .01, c['zp'] - .02) if st == 0 else (.375, .25))
    for i in range(n):
        t = i / (n - 1)
        x = x0 + (x1 - x0) * t
        top = z0 + (z1 - z0) * t
        hz = (.05 - .028 * t) if st else (.030 - .010 * t)
        hy = (.050 - .022 * t) if st else (.040 - .015 * t)
        dx = abs(x1 - x0) / n / 2 + .008
        b.grp = 'tail' if i < (2 if st == 0 else 4) else 'tail_1'
        box(b, x, 0, top - hz, dx, hy, hz, ('bronze' if i % 2 == 0 else 'bronzedark') if True else None)
        if st >= 1:
            box(b, x, 0, top + .004, dx, hy * .55, .007, 'bronze2')
    b.grp = 'tail'
    box(b, -c['pw'] * .5 - .04, 0, (c['zl'] + c['zp']) / 2 + .01, c['pw'] * .7, c['pw'] * .8, (c['zp'] - c['zl']) / 2, 'bronzedark')
    JOINTS['tail'] = (-hw, 0, z0 - .03)
    JOINTS['tail_1'] = (x0 + (x1 - x0) * ((2 if st == 0 else 4) - .5) / (n - 1), 0, z0 + (z1 - z0) * ((2 if st == 0 else 4) - .5) / (n - 1) - .03)


# Wing: feathers in clean fanned rows.  tier = (root z offset, size factor, n primaries); rows light -> dark: primaries (long, light gold),
# secondaries/coverts (half length, mid gold), lesser coverts (short, bronze); leading edge = carpal bar.
WING = {
    1: dict(tiers=((0.0, 1.0, 6),), L=.34, a_hi=.62, a_lo=-.50, sweep=.42, rz=.50, th=.012),
    2: dict(tiers=((0.04, 1.0, 12), (-.12, .74, 10)), L=.73, a_hi=.58, a_lo=-.55, sweep=.40, rz=.49, th=.014),
}


def wing(b, c, sg, st):
    '''Wing: a bronze strut from the body side wall out to a root rosette (clearly attached, below the roof eave), then fanned feather rows:
    primaries (long, alternating light/mid gold, dark tip), coverts (half length, darker), lesser coverts (short, bronze); carpal bar on top.'''
    hw = c['hw']
    gp = 'wing_' + ('p' if sg > 0 else 'n')
    b.grp = gp
    W = WING[st]
    rx = -hw * .80
    ry = sg * (hw + .040)
    rz0 = W['rz']
    JOINTS[gp] = (rx, sg * hw * .98, rz0 - .02)
    bar(b, (rx, sg * (hw - .02), rz0 - .015), (rx - .004, sg * (hw + .052), rz0 - .015), .034, .070 if st == 1 else .085, 'bronzedark', up=(0, 0, 1))   # strut into the body
    box(b, rx - .012, sg * (hw + .050), rz0 - .015, .016, .046, .060 if st == 1 else .072, 'bronze2')                                                   # root rosette
    box(b, rx - .020, sg * (hw + .050), rz0 - .015, .008, .026, .034 if st == 1 else .040, 'teal3')
    fan = (st == 2)
    for ti, (dz, size, n) in enumerate(W['tiers']):
        rz = rz0 + dz
        L0 = W['L'] * size
        R = V((rx, ry, rz))
        wd = L0 * 1.05 / n * .5 * .86
        for i in range(n):
            t = i / (n - 1)
            if fan:
                b.grp = '%s_f%d_%d' % (gp, ti, i)
            a = W['a_hi'] + (W['a_lo'] - W['a_hi']) * t
            d = V((-W['sweep'] * math.cos(a), sg * math.cos(a), math.sin(a)))
            d.normalize()
            Ln = L0 * (1.0 - .42 * t)
            B = R + V((-.05 * t, sg * .012 * t, -.02 * t))
            if fan:
                JOINTS[b.grp] = (R.x, R.y, R.z)
                u_ = V((-W['sweep'], sg, 0)).normalized()
                FEATHERS.append(dict(name=b.grp, side=gp[-1], tier=ti, i=i, n=n, t=t, alpha=math.atan2(d.z, d.dot(u_)),
                                     axis=(sg, W['sweep'], 0.0)))
            bar(b, B, B + d * Ln, wd, W['th'], 'wing2' if i % 2 == 0 else 'wing3', up=(1, 0, 0))                          # primaries, alternating tones
            bar(b, B + d * Ln * .84, B + d * Ln, wd * .78, W['th'] * 1.2, 'bronze', up=(1, 0, 0))                          # dark feather tip
            o = V((.005, 0, 0))
            bar(b, B + o, B + o + d * Ln * .54, wd * .96, W['th'], 'wing', up=(1, 0, 0))                                   # coverts
            o2 = V((.010, 0, 0))
            bar(b, B + o2, B + o2 + d * Ln * .24, wd * .92, W['th'], 'bronzedark' if i % 2 else 'bronze', up=(1, 0, 0))    # lesser coverts
        if fan:
            b.grp = '%s_f%d_0' % (gp, ti)
        a = W['a_hi']
        d = V((-W['sweep'] * math.cos(a), sg * math.cos(a), math.sin(a)))
        d.normalize()
        bar(b, R + V((.014, 0, .002)), R + V((.014, 0, .002)) + d * L0 * .98, .016, .016, 'bronze', up=(1, 0, 0))     # carpal bar
        box(b, (R + d * L0 * 1.0).x + .014, (R + d * L0).y, (R + d * L0).z, .016, .016, .016, 'bronze2')
    b.grp = gp
    rz = W['rz']
    gx, gy, gz = rx - .015, sg * (hw + .095), rz - .005
    box(b, gx, gy, gz, .008, .046, .046, 'bronze')
    box(b, gx - .005, gy, gz, .008, .030, .030, 'teal3')
    box(b, gx - .010, gy, gz, .008, .014, .014, 'bronze2')


def build(b, st):
    FEATHERS.clear()
    c = dict(CFG[st])
    c['st'] = st
    Ctx.S, Ctx.st, Ctx.c = c['s'], st, c
    body(b, c, st)
    roof(b, c, st)
    face(b, c, st)
    for sg in (-1, 1):
        arm(b, c, sg, st)
        leg(b, c, sg, st)
        if c['wing']:
            wing(b, c, sg, st)
    tail(b, c, st)


_P = dict(glow='#f09a28', glow2='#ffc050', glow3='#fff0b0', glowmid='#fdb642', nolight='#3a2a14', nolight2='#4a361a', nolight3='#5a4220',
          bronze='#7c4f22', bronze2='#b9833a', bronzedark='#3a2512',
          teal='#68a090', teal2='#86b8a4', teal3='#4a8074', dark2='#4a3a2c', wing='#8c602c', wing2='#cf9f50', wing3='#a8783a', rust='#b5683a', eyering='#d9b45a')
PALS = {0: dict(_P), 1: dict(_P), 2: dict(_P)}


def pal_for(st):
    pl = dict(PALS[st])
    pl.update(dark='#2a1a12', white='#ffffff', eyewhite='#f0d9a4', brow='#8a6a38')
    return pl


GLOW = {}


def glow_quads(st, view, sc, co, size):
    """Window quads in render pixels (origin top-left): glow.json format = {sN: {view: {faces:[[[x,y]*4]], center:[x,y], radius, size}}}.
    Corners go TL, TR, BR, BL as seen in the image; faces are the lit window faces visible from the camera."""
    from bpy_extras.object_utils import world_to_camera_view
    c = CFG[st]
    S = c['s']
    hw, zb, zt = c['hw'] - .044, c['zb'] + .03, c['zt'] - .03
    faces = []
    if view in ('front', 'q'):
        faces.append([(c['hw'] * S, y * hw * S, z * S) for (y, z) in ((-1, zt), (1, zt), (1, zb), (-1, zb))])
    if view == 'q':
        faces.append([(x * hw * S, c['hw'] * S, z * S) for (x, z) in ((1, zt), (-1, zt), (-1, zb), (1, zb))])
    if view == 'side':
        faces.append([(x * hw * S, -c['hw'] * S, z * S) for (x, z) in ((-1, zt), (1, zt), (1, zb), (-1, zb))])
    if view == 'back' and st == 0:
        faces.append([(-c['hw'] * S, y * hw * S, z * S) for (y, z) in ((1, zt), (-1, zt), (-1, zb), (1, zb))])
    out = []
    for f in faces:
        q = []
        for p in f:
            u = world_to_camera_view(sc, co, V(p))
            q.append([round(u.x * size, 1), round((1 - u.y) * size, 1)])
        out.append(q)
    if not out:
        return dict(faces=[], center=None, radius=0, size=size)
    pts = [p for f in out for p in f]
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    r = max(max(p[0] for p in pts) - min(p[0] for p in pts), max(p[1] for p in pts) - min(p[1] for p in pts)) * .6
    q = out[0]
    k = 448.0 / size                                                              # render square -> 560x448 frame cell (centred)
    P = [[(p[0] * k + 56), p[1] * k] for p in q]
    hwid = ((P[1][0] - P[0][0]) ** 2 + (P[1][1] - P[0][1]) ** 2) ** .5 / 2
    ccx = sum(p[0] for p in P) / 4
    ccy = sum(p[1] for p in P) / 4
    row = [round(v, 1) for p in P for v in p] + [round(ccx, 1), round(ccy, 1), round(hwid * 1.4, 1)]
    return dict(faces=out, center=[round(cx, 1), round(cy, 1)], radius=round(r, 1), size=size, lamp=row)


GAME_VIEWS = {'front': (0.80, 1.0, 0.38), 'back': (-0.90, 0.55, 0.45)}    # = glimmergnaw_bake.VIEWS (the player's battle cameras)


def game_camera(ob, direction, sc, fw=560, fh_=448, pad=.24):
    """Same framing as glimmergnaw_bake.battle_camera, for the static pose only (the bake frames the union of all poses)."""
    d = V(direction).normalized()
    R = (-d).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    inv = R.inverted()
    pts = [inv @ (ob.matrix_world @ v.co) for v in ob.data.vertices]
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    w, h = (maxx - minx) * (1 + 2 * pad), (maxy - miny) * (1 + pad)
    scale = max(w, h * fw / fh_)
    fh = scale * fh_ / fw
    cx = (minx + maxx) / 2
    cy = miny + fh / 2 - .05 * fh
    cam = bpy.data.cameras.new('gcam')
    cam.type = 'ORTHO'
    cam.ortho_scale = scale
    co = bpy.data.objects.new('gcam', cam)
    sc.collection.objects.link(co)
    co.matrix_world = R
    co.location = R @ V((cx, cy, 30.0))
    sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = fw, fh_
    return co


def order_quad(P):
    """Corners clockwise from top-left."""
    P = sorted(P, key=lambda p: p[1])
    top = sorted(P[:2], key=lambda p: p[0])
    bot = sorted(P[2:], key=lambda p: -p[0])
    return top + bot


def lamp_game(st, view, sc, co, direction):
    """Window quad for the real bake camera: the lit face that carries the glow (front: +x face; back: biggest visible lit face)."""
    from bpy_extras.object_utils import world_to_camera_view
    c = CFG[st]
    S = c['s']
    hw, zb, zt = (c['hw'] - .044) * S, (c['zb'] + .03) * S, (c['zt'] - .03) * S
    H = c['hw'] * S
    d = V(direction).normalized()
    faces = {'+x': [(H, y * hw, z) for y in (-1, 1) for z in (zt, zb)], '+y': [(x * hw, H, z) for x in (-1, 1) for z in (zt, zb)],
             '-x': [(-H, y * hw, z) for y in (-1, 1) for z in (zt, zb)], '-y': [(x * hw, -H, z) for x in (-1, 1) for z in (zt, zb)]}
    normal = {'+x': V((1, 0, 0)), '+y': V((0, 1, 0)), '-x': V((-1, 0, 0)), '-y': V((0, -1, 0))}
    cand = [k for k in faces if normal[k].dot(d) > .15 and (k != '-x' or st == 0)]
    if view == 'front':
        cand = [k for k in cand if k == '+x'] or cand
    if not cand:
        return None
    best = None
    for k in cand:
        P = [[world_to_camera_view(sc, co, V(p)).x * 560, (1 - world_to_camera_view(sc, co, V(p)).y) * 448] for p in faces[k]]
        P = order_quad(P)
        area = abs(sum(P[i][0] * P[(i + 1) % 4][1] - P[(i + 1) % 4][0] * P[i][1] for i in range(4))) / 2
        if best is None or area > best[0]:
            best = (area, k, P)
    area, k, P = best
    cx = sum(p[0] for p in P) / 4
    cy = sum(p[1] for p in P) / 4
    hwid = ((P[1][0] - P[0][0]) ** 2 + (P[1][1] - P[0][1]) ** 2) ** .5 / 2
    return [round(v, 1) for p in P for v in p] + [round(cx, 1), round(cy, 1), round(hwid * 1.4, 1)], k


def render_all(st, out, views, samples, size):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    b = ph.P(pal_for(st), 1.0)
    build(b, st)
    ob = tw.voxelise(b.objs)
    for mt in ob.data.materials:
        if mt is not None and mt.name.split('.')[0] in ('glow', 'glow2', 'glow3', 'glowmid'):
            bs = mt.node_tree.nodes['Principled BSDF']
            bs.inputs['Emission Color'].default_value = bs.inputs['Base Color'].default_value
            bs.inputs['Emission Strength'].default_value = .35
    if PAINT:
        import lantern_paint as lp
        lp.paint(ob, st, NOLIGHT)
    K.lighting(sky=1.25, sun=3.0)
    K.rim_light(Vector((-0.6, 0.5, 0.7)))
    sc = bpy.context.scene
    corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    c = sum(corners, Vector()) / 8
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = os.environ.get('LANTERN_DENOISE', '0') == '1'
    sc.render.filter_size = .8
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    ortho = 2.05 * max((q - c).length for q in corners)
    for v in views:
        cam = bpy.data.cameras.new('cam_' + v)
        cam.type = 'ORTHO'
        co = bpy.data.objects.new('cam_' + v, cam)
        sc.collection.objects.link(co)
        co.location = c + VIEWS[v]
        co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        cam.ortho_scale = ortho * .85
        sc.camera = co
        K.render(os.path.join(out, 'lantern_s%d_%s.png' % (st, v)))
        gl = glow_quads(st, v, sc, co, size)
        GLOW.setdefault('s%d' % st, {})[v] = gl
    if GAME:
        import json
        lamp = {}
        for v, dirn in GAME_VIEWS.items():
            co = game_camera(ob, dirn, sc)
            K.render(os.path.join(out, 'lantern_s%d_g%s.png' % (st, v)))
            r = lamp_game(st, v, sc, co, dirn)
            if r:
                lamp[v] = {'calm': [r[0]]}
                print('lamp', st, v, 'face', r[1])
        json.dump({'views': lamp}, open(os.path.join(out, 'lamp_s%d.json' % st), 'w'))


def main():
    global NOLIGHT, PAINT, GAME
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stages', default='0,1,2')
    ap.add_argument('--views', default='front,q,side,back')
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=16)
    ap.add_argument('--size', type=int, default=330)
    ap.add_argument('--nolight', action='store_true')
    ap.add_argument('--paint', action='store_true')
    ap.add_argument('--game', action='store_true')
    a = ap.parse_args(argv)
    NOLIGHT = a.nolight
    PAINT = a.paint
    GAME = a.game
    os.makedirs(a.out, exist_ok=True)
    import traceback
    for st in [int(s) for s in a.stages.split(',')]:
        try:
            render_all(st, a.out, a.views.split(','), a.samples, a.size)
        except Exception:
            print('FAILED', st)
            traceback.print_exc()
    import json
    for sk, dv in GLOW.items():
        lamp = {'views': {vn: {'calm': [vd['lamp']]} for vn, vd in dv.items() if vd.get('lamp')}}
        json.dump(lamp, open(os.path.join(a.out, 'lampcmp_%s.json' % sk), 'w'))
        json.dump({sk: dv}, open(os.path.join(a.out, 'glow_%s.json' % sk), 'w'), indent=1)


if __name__ == '__main__':
    main()
