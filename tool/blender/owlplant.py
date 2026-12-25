"""Grove owl line (plant starter, 3 stages), voxel style, from the user's sheet docs/reference/owl_plant_sheet.png (2026-12-18).

    blender --background --python tool/blender/owlplant.py -- --out docs/renders/monsters/owlplant_vN [--stages 0,1,2] [--views front,q,side,back] --samples 12 --size 330

Stage 1 (s0): round olive chick, cream face disc, pink cheeks, sprout on the head, scalloped cream belly, teal tail feather.
Stage 2 (s1): owl-griffin, four legs, pink lotus on the head, fern shoulders, teal wing feathers, long teal tail.
Stage 3 (s2): bigger, brown antlers with hanging moss, wide wings (--spread = sheet pose, default folded-ish), fern back.
Axes: x = forward, y = sideways, z = up. Groups: body, head, eye_p/n, wing_p/n, leg_*, tail, leaf (live nature layer later).
Eyes: owl.eyes() = phoenix recipe (user rule).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import owl as ow  # noqa: E402
import phoenix as ph  # noqa: E402
import phoenix3 as p3  # noqa: E402
import monsters_real as mr  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

V = Vector
OVER = {}


def foot(b, x, y, s, toes=3):
    ow.foot(b, x, y, s, toes=toes, claw=True, mat='foot')


def leaf(b, base, d, ln, w, sg=1, mats=('leaf', 'leaf', 'leaf2'), norm=V((0, 0, 1))):
    b.gfeather2(V((base[0], sg * base[1], base[2])), V((d[0], sg * d[1], d[2])), ln, w, mats, norm, (.5, .78))


REC = False          # --noflora: ferns are not built as voxels, only recorded (anchors for the live Flutter nature layer)
NAT = []


def fern(b, base, d, ln, sg=1, n=7):
    """Fern frond: central stem with paired leaflets, growing shorter to the tip."""
    p0 = V((base[0], sg * base[1], base[2]))
    dd = V((d[0], sg * d[1], d[2])).normalized()
    side = dd.cross(V((0, 0, 1))).normalized()
    if REC:
        NAT.append(dict(p0=tuple(p0), d=tuple(dd), ln=ln, side=tuple(side), n=n, grp=getattr(b, 'grp', 'body'), sg=sg))
        return
    b.L(tuple(p0), tuple(p0 + dd * ln), .012, .006, 'fern2', seg=5)
    for i in range(n):
        t = (i + 1) / (n + 1)
        c = p0 + dd * ln * t
        k = (1 - t * .8)
        for s2 in (-1, 1):
            tip = c + (side * s2 * .7 + dd * .5).normalized() * ln * .28 * k
            b.L(tuple(c), tuple(tip), .011, .005, 'fern' if i % 2 else 'fern2', seg=5)


def moss_drip(b, p, ln, sg=1):
    p = V((p[0], sg * p[1], p[2]))
    b.L(tuple(p), tuple(p + V((0, 0, -ln))), .024, .012, 'moss', seg=5)
    b.E(p.x, p.y, p.z - ln, .03, .03, .036, 'moss')


def sprout(b, z):
    b.grp = 'head'
    b.L((0, 0, z), (0, 0, z + .09), .014, .011, 'leaf2', seg=5)
    for sg in (-1, 1):
        leaf(b, (0, .0, z + .09), (-.1, .8, .45), .15, .06, sg)


def crest(b, x, z, k):
    """Leaf crest framing the lotus (the sheet's tall green tuft on the head)."""
    b.grp = 'head'
    for sg in (-1, 1):
        for j in range(3):
            leaf(b, (x - .03 * j, .03 + .03 * j, z - .04 * k), (-.15 - .1 * j, .5 + .25 * j, 1.0 - .15 * j), (.20 - .02 * j) * k, .05 * k, sg, ('leaf', 'leaf', 'leaf2'), V((1, 0, 0)))


def lotus(b, c, k=1.0):
    """Pink lotus: two rings of pointed petals, yellow-pink centre."""
    b.grp = 'head'
    x, y, z = c
    for ring, (n, el, ln, w, m) in enumerate(((8, 32, .095, .036, ('lotus2', 'lotus', 'lotus')), (6, 62, .08, .03, ('lotus', 'lotus', 'lotus3')))):
        for i in range(n):
            a = 2 * math.pi * i / n + .3 * ring
            e = math.radians(el)
            d = V((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
            b.gfeather2(V((x, y, z)), d, ln * k, w * k, m, V((-math.sin(a), math.cos(a), 0)), (.4, .8))
    b.E(x, y, z + .03 * k, .022 * k, .022 * k, .02 * k, 'lotus3')


def tail_fan(b, root, n, ln, spread, w, mats, droop=1.0, vz=.15, tl=0.0):
    b.grp = 'tail'
    for i in range(n):
        u = (i - (n - 1) / 2) / max(1, (n - 1) / 2)
        b.gfeather2(V(root), V((-1, u * spread, -.25 * droop - vz * abs(u) + tl * (i / max(1, n - 1)))), ln * (1 - .12 * abs(u)), w, mats, V((0, 0, 1)), (.45, .75))


def cream_scallops(b, x0, z0, rows, wmax, dz, grow=.0):
    """Scalloped belly rows: short cream arcs, each row slightly wider."""
    b.grp = 'body'
    for r in range(rows):
        z = z0 - r * dz
        wd = wmax * (1 - .1 * r)
        for sg in (-1, 1):
            b.E(x0 - .006 * r, sg * wd * .5, z, .016, wd * .55, .03, 'belly2' if r % 2 else 'belly', (sg * -.45, 0, 0))


def head_bits(b, hx, hz, k, tilt=.05, bk=.2, bz=.14, ey=.125, ex=.25):
    for sg in (-1, 1):
        b.grp = 'head'
        b.E(hx + .12 * k, sg * .13 * k, hz - .01, .15 * k, .155 * k, .19 * k, 'disc')
    b.E(hx + .19 * k, 0, hz - .01, .08 * k, .05 * k, .12 * k, 'disc')
    ow.eyes(b, (hx + ex * k, ey * k, hz), .92 * k, tilt=tilt, bk=bk, bz=bz)
    b.L((hx + .26 * k, 0, hz - .05 * k), (hx + .33 * k, 0, hz - .09 * k), .04 * k, .012 * k, 'beak', seg=8)


# ── parameters (fitted by owlplant_fit.py; CF = config of the stage being built) ─────────────────
D0 = dict(bx=-.10, bz=.27, brx=.26, bry=.31, brz=.26, hx=0.0, hz=.66, hrx=.27, hry=.31, hrz=.25, fk=1.0, ear_y=.20, ear_z=.88, ear_h=1.0, ear_o=1.0,
          wx=-.04, wy=.29, wz=.30, wl=.22, wdz=-.5, fx=.06, fy=.12, fs=1.4,
          tx=-.32, tz=.22, tn=5, tln=.55, tsp=.30, tw=.085, tdr=.12, tup=0.0, tvz=.15)
DG = dict(big=1.12, blen=1.15, tox=-.24, toz=.50, trx=.44, try_=.21, trz=.19, hqx=-.44, hqz=.47, hqrx=.26, hqry=.19, hqrz=.17, cx=.14, cz=.55, crx=.20, cry=.20, crz=.22,
          lfx=.20, lfy=.13, lhx=-.52, lhy=.16, lh=1.4, lfs=1.4, lft=1.0, lht=1.0,
          hx=.31, hz=.93, hk=1.0, hw=.92, hh=1.0, hl=1.0, lot_dx=-.01, lot_dz=.26, lot_k=1.15, crest_dx=-.02, crest_dz=.23, crest_k=1.6, ear_k=1.0, ear_up=1.0,
          wsx=.02, wsy=.20, wsz=.68, wax=-.05, way=.40, waz=.22, wda_x=-.9, wda_z=-.45, wdb_x=-.25, wdb_y=.55, wdb_z=-.9, wl1=.50, wl2=.32, ww1=.07, ww2=.062, wnx=.7, wny=.7, wnz=.15, wn1=8, w_back=1.0,
          fl=1.15, fe=1.5, fz=.12, fyy=0.0, sl=1.0, se=1.0,
          tx=-.66, tz=.50, tn=7, tln=.9, tsp=.22, tw=.04, tdr=.9, tup=0.0, tvz=.15,
          ak=1.0, ay=1.4, az=0.0, ax=0.0, scl=1.0)
D2 = dict(DG, big=1.25, hx=.34, hz=1.05, hk=1.05, lot_k=1.25, crest_k=2.0, way=.60, waz=.35, wdb_y=.6, wdb_z=-.9, wl1=.62, wl2=.38, wn1=9, fl=1.3, tx=-.70, tz=.62, tn=8, tln=1.1, tsp=.26, tw=.045, tdr=1.0, ak=1.15)
DEF = {0: D0, 1: DG, 2: D2}
CF = dict(D0)


def g(k):
    return CF[k]


def set_cfg(st, over=None):
    CF.clear()
    CF.update(DEF[st])
    if over:
        CF.update({k: v for k, v in over.items() if k in CF})


# ── stage 1 (s0): round chick ──────────────────────────────────────────────────────────────────
def stage0(b):
    E, L = b.E, b.L
    bx, bz = g('bx'), g('bz')
    sx, sy, sz = g('brx') / .26, g('bry') / .31, g('brz') / .26
    b.grp = 'body'
    E(bx, 0, bz, g('brx'), g('bry'), g('brz'), 'body')
    E(bx + .10 * sx, 0, bz - .04 * sz, .20 * sx, .185 * sy, .21 * sz, 'belly')
    cream_scallops(b, bx + .295 * sx, bz + .11 * sz, 4, .14 * sy, .055 * sz)
    for sg in (-1, 1):                                          # moss patch on the back
        E(bx - .165 * sx, sg * .03, bz + .03 * sz, .02, .08, .09, 'moss', (0, 0, sg * .4))
    b.grp = 'head'
    hx, hz = g('hx'), g('hz')
    E(hx, 0, hz, g('hrx'), g('hry'), g('hrz'), 'head')
    head_bits(b, hx, hz, g('fk'), tilt=.05, bk=.08, bz=.15, ex=.26)
    for sg in (-1, 1):
        E(hx + .22 * g('fk'), sg * .205 * g('fk'), hz - .075 * g('fk'), .02, .05, .035, 'pink')         # cheek blush
        eh, eo, ez, ey = g('ear_h'), g('ear_o'), g('ear_z'), g('ear_y')
        ow.horn(b, (hx, ey, ez), (hx - .01, ey + .02 * eo, ez + .07 * eh), (hx - .03, ey + .05 * eo, ez + .16 * eh), .05, ('head', 'head', 'tuft'), sg)
    sprout(b, hz + .25)
    for sg in (-1, 1):
        b.grp = 'wing_' + ('p' if sg > 0 else 'n')
        wx, wy, wz = g('wx'), g('wy'), g('wz')
        E(wx, sg * wy, wz, .12, .045, .15, 'wing', (0, .2, sg * .1))
        for i in range(3):
            pfeather(b, V((wx - .05 - .02 * i, sg * (wy - .005), wz + .04 - .04 * i)), V((-.9, sg * .08, g('wdz') - .1 * i)), g('wl') - .02 * i, .034, ('wing', 'wing', 'teal'), V((0, 1, 0)))
        b.grp = 'leg_' + ('p' if sg > 0 else 'n')
        foot(b, g('fx'), sg * g('fy'), g('fs'))
        L((g('fx') - .02, sg * g('fy'), .08), (g('fx') - .01, sg * g('fy'), .03), .045, .035, 'foot', seg=6)
    tail_fan(b, (g('tx'), 0, g('tz')), int(g('tn')), g('tln'), g('tsp'), g('tw'), ('body', 'teal', 'teal2'), g('tdr'), g('tvz'))


# ── stage 2 (s1): owl-griffin with fern shoulders and a lotus ───────────────────────────────────
def griffin_body(b, mane=True):
    E, L = b.E, b.L
    big, bl = g('big'), g('blen')
    b.grp = 'body'
    tox, cx = g('tox') * bl, g('cx')
    E(tox, 0, g('toz') * big / 1.0 if False else g('toz') * big, g('trx') * bl, g('try_') * big, g('trz') * big, 'body')             # torso
    E(g('hqx') * bl, 0, g('hqz') * big, g('hqrx') * bl, g('hqry') * big, g('hqrz') * big, 'body')             # hind quarters
    E(cx, 0, g('cz') * big, g('crx'), g('cry') * big, g('crz') * big, 'body')              # chest/shoulder
    E(cx - .06, 0, (g('cz') + .07) * big, g('crx') * .85, g('cry') * big * .92, g('crz') * big * .8, 'body')              # raised shoulder / withers
    for sg in (-1, 1):                                                                                         # round haunch (thigh) on each side of the hind quarters
        E(g('hqx') * bl + .02, sg * g('hqry') * big * .95, (g('hqz') - .03) * big, g('hqrx') * bl * .78, g('hqry') * big * .62, g('hqrz') * big * 1.05, 'body')
    xf = max(cx + .09, tox + g('trx') * bl - .09)
    E(xf, 0, (g('cz') - .06) * big, .17, g('cry') * big * .85, g('crz') * big * .95, 'belly')           # cream chest
    E(tox + .08 * bl, 0, g('toz') * big - .05 * big, g('trx') * .86 * bl, g('try_') * big * .76, g('trz') * big * .63, 'belly2')           # cream underside
    chest_scales(b, (xf, 0, (g('cz') - .06) * big), (.17, g('cry') * big * .85, g('crz') * big * .95))
    dx = cx - .14
    dzz = (g('cz') - .43) * big
    for i in range(2):                                          # leafy V collar on the chest, outer edge only
        for sg in (-1, 1):
            leaf(b, (.30 + dx - .01 * i, .09 + .05 * i, .54 * big - .07 * i + dzz), (.2, .85, -.5), .11, .045, sg, ('leaf', 'leaf', 'leaf2'), V((1, 0, 0)))
    if mane:
        for i in range(5):                                      # green leaf ruff on neck
            for sg in (-1, 1):
                leaf(b, (.12 + dx, .10 + .03 * i, .56 * big - .045 * i + dzz), (.3, .9, -.3), .12, .045, sg, ('leaf', 'leaf', 'leaf2'), V((0, 0, 1)))


def surf_scale(b, c, r, u, pref, L, w, m, th=.012, inset=0.0):
    """One flat feather scale lying on the ellipsoid (centre c, radii r) at unit direction u, pointing along pref projected onto the surface (single shell)."""
    u = V(u).normalized()
    p = V((c[0] + r[0] * u.x, c[1] + r[1] * u.y, c[2] + r[2] * u.z))
    n = V((u.x / r[0], u.y / r[1], u.z / r[2])).normalized()
    d = V(pref) - n * V(pref).dot(n)
    if d.length < 1e-4:
        return
    d = d.normalized()
    eul = mr.basis_euler(d, n)
    q = p + d * L * .42 + n * (th * .6 - inset)
    E_lo(b, q.x, q.y, q.z, L * .55, w, th, m, eul)


def chest_scales(b, c, r):
    """Overlapping cream breast feathers in staggered rows (sheet: scalloped cream breast)."""
    k = g('scl')
    if k <= 0:
        return
    tones = ('belly', 'belly2', 'belly', 'disc2')
    rows = 7
    for ri in range(rows):
        el = math.radians(40 - ri * 14)
        nc = 7 if ri % 2 == 0 else 6
        for ci in range(nc):
            az = math.radians((ci - (nc - 1) / 2) * 20)
            u = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
            surf_scale(b, c, r, u, (0, 0, -1), .10 * k, .042, tones[(ri + ci) % 4], th=.018)


def body_feathers(b):
    """Flat overlapping body feathers (one shell each) in rows over torso, shoulder and hind quarters (sheet: layered olive scallops, light accents)."""
    k = g('scl')
    if k <= 0:
        return
    big, bl = g('big'), g('blen')
    tones = ('body', 'head', 'wing', 'leaf')
    parts = ((g('tox') * bl, g('toz') * big, g('trx') * bl, g('try_') * big, g('trz') * big, 13, 1.0),
             (g('hqx') * bl, g('hqz') * big, g('hqrx') * bl, g('hqry') * big, g('hqrz') * big, 5, .9))
    for pi, (cx_, cz_, rx, ry, rz, nx, amax) in enumerate(parts):
        for ix in range(nx):
            s_ = -.82 + 1.64 * ix / (nx - 1)
            for ia in range(7):
                ang = math.radians(15 + 20 * ia + (10 if ix % 2 else 0))
                for sg in (-1, 1):
                    u = (s_, sg * math.sqrt(max(.02, 1 - s_ * s_)) * math.sin(ang), math.sqrt(max(.02, 1 - s_ * s_)) * math.cos(ang))
                    surf_scale(b, (cx_, 0, cz_), (rx, ry, rz), u, (-1.0, 0, -.35), .105 * k, .046, tones[(ix * 3 + ia * 2 + (1 if sg > 0 else 0)) % 4], th=.02)


def griffin_legs(b):
    E, L = b.E, b.L
    big, lh = g('big'), g('lh')
    for sg in (-1, 1):
        sd = 'p' if sg > 0 else 'n'
        b.grp = 'leg_f' + sd
        fx, fy = g('lfx'), g('lfy')
        E(fx, sg * fy, .32 * big * lh, .10 * g('lft'), .09 * g('lft'), .17 * big * lh, 'body')                      # front: strong feathered upper leg
        E(fx + .01, sg * fy, .20 * big * lh, .075 * g('lft'), .07 * g('lft'), .09 * big * lh, 'body')
        L((fx, sg * (fy - .005), .15 * big * lh), (fx + .035, sg * (fy - .005), .045), .075, .055, 'foot', seg=7)   # brown lower leg
        foot(b, fx + .06, sg * fy, g('lfs') * 1.2)
        b.grp = 'leg_h' + sd
        hx, hy = g('lhx'), g('lhy')
        E(hx + .03, sg * hy, .36 * big * lh, .16 * g('lht'), .125 * g('lht'), .17 * big * lh, 'body', (0, -.35, 0))                 # hind: real thigh, leaning forward
        kx = hx - .13
        E(kx + .02, sg * hy, .20 * big * lh, .085 * g('lht'), .08 * g('lht'), .09 * big * lh, 'body')                              # knee feathers
        L((hx + .01, sg * hy, .33 * big * lh), (kx, sg * hy, .20 * big * lh), .12, .085, 'body', seg=8)                            # thigh to the knee (backwards)
        L((kx, sg * hy, .20 * big * lh), (hx + .10, sg * hy, .05), .085, .052, 'foot', seg=8)                                     # brown lower leg, curved forward
        foot(b, hx + .12, sg * hy, g('lfs') * 1.35)

def owl_head(b, brow_leaf=True):
    E = b.E
    hx, hz, k = g('hx'), g('hz'), g('hk')
    hw, hh, hl = g('hw'), g('hh'), g('hl')
    b.grp = 'head'
    E(hx, 0, hz, .21 * k * hl, .25 * k * hw, .21 * k * hh, 'head')
    E(hx + .04, 0, hz - .06 * k, .20 * k * hl, .22 * k * hw, .14 * k * hh, 'head')
    for sg in (-1, 1):
        E(hx + .15 * k, sg * .12 * k, hz - .02, .09 * k, .125 * k, .14 * k, 'disc', (sg * .25, 0, 0))
        E(hx + .12 * k, sg * .17 * k, hz - .02, .05 * k, .06 * k, .09 * k, 'disc2')
    E(hx + .17 * k, 0, hz - .04 * k, .07 * k, .10 * k, .12 * k, 'disc')
    ow.eyes(b, (hx + .24 * k, .105 * k, hz + .01), .58 * k, tilt=.5, bk=.9, bz=.10)
    b.L((hx + .22 * k, 0, hz - .05 * k), (hx + .30 * k, 0, hz - .10 * k), .034 * k, .009 * k, 'beak', seg=8)
    ek, eu = g('ear_k'), g('ear_up')
    for sg in (-1, 1):                                          # leaf brow + ear leaves
        if brow_leaf:
            for j in range(3):
                leaf(b, (hx + .11 * k - .03 * j, .05 + .05 * j, hz + .10 * k * hh), (.3, .9, .5), .10 * k, .04 * k, sg, ('wood2', 'leaf', 'leaf'), V((0, 0, 1)))
        for j in range(3):
            leaf(b, (hx - .02 * k - .02 * j, (.13 + .02 * j) * k * hw, hz + .14 * k * hh), (-.15 - .1 * j, .45 + .25 * j, (1.0 - .2 * j) * eu), (.24 - .04 * j) * k * ek, .06 * k, sg, ('head', 'leaf', 'leaf2'), V((1, 0, 0)))


def wing_dirs(sg, u):
    da = V((g('wda_x'), 0, g('wda_z')))
    db = V((g('wdb_x'), g('wdb_y'), g('wdb_z')))
    d = da * (1 - u) + db * u
    return V((d.x, sg * d.y, d.z)).normalized()


def E_lo(b, x, y, z, rx, ry, rz, m, tilt=None):
    """Low-poly ellipsoid for the many small feather shells (the voxeliser cost scales with the vertex count)."""
    b.objs.append(K.ellipsoid(x, y, z, rx, ry, rz, b.M[m], seg=12, rings=8, tilt=tilt))


def pfeather(b, p, d, L, w, mats, norm, edge='wing_e', rach='rach', both=True):
    """One readable feather: lanceolate body in 3 colour zones, darker rim (wider, thinner shell underneath), light central quill (rachis) on the faces."""
    d = V(d).normalized()
    p = V(p)
    th = max(.014, L * .026)
    eul = mr.basis_euler(d, norm)
    nn = V(norm) - d * V(norm).dot(d)
    nn = nn.normalized() if nn.length > 1e-4 else V((0, 0, 1))
    for k, (t0, t1, m) in enumerate(((0, .40, mats[0]), (.34, .70, mats[1]), (.64, 1.0, mats[2]))):
        tc, half = (t0 + t1) / 2, (t1 - t0) / 2
        wf = math.sqrt(max(.06, 1 - ((tc - .40) / .60) ** 2)) * (.8 if k == 2 else 1.0)
        c = p + d * L * tc
        E_lo(b, c.x, c.y, c.z, L * half * 1.02, w * wf + .006, th + .008, m, eul)
    if rach:
        for sgn in ((1, -1) if both else (1,)):
            c = p + d * L * .50 + nn * sgn * (th + .011)
            E_lo(b, c.x, c.y, c.z, L * .44, .0075, .0075, rach, eul)


def scale_feather(b, c, d, L, w, mats, norm, edge='wing_e'):
    """Round covert feather (small scale)."""
    d = V(d).normalized()
    eul = mr.basis_euler(d, norm)
    c = V(c) + d * L * .5
    th = max(.014, L * .05)
    E_lo(b, c.x, c.y, c.z, L * .52, w + .006, th + .008, mats[0], eul)


def wings_open(b):
    """Wing v3: olive-brown leading-edge band (arm), rows of round covert feathers under it, two rows of lanceolate flight feathers (light green / teal) with rim + quill."""
    big = g('big')
    for sg in (-1, 1):
        sd = 'p' if sg > 0 else 'n'
        b.grp = 'wing_' + sd
        S = V((g('wsx'), sg * g('wsy'), g('wsz') * big))
        arm = V((g('wax'), sg * g('way'), g('waz')))
        nrm = V((g('wnx'), sg * g('wny'), g('wnz')))
        al = arm.length
        for row, (w0, ln0, mats, edge) in enumerate(((g('ww1'), g('wl1'), ('wing', 'teal', 'teal2'), 'teal_e'), (g('ww2'), g('wl2'), ('wing', 'leaf', 'leaf'), 'wing_e'))):
            n = int(g('wn1')) - row
            for i in range(n):
                u = i / (n - 1)
                t = .12 + .88 * u
                d = wing_dirs(sg, u)
                ln = ln0 * big * (1 - .22 * u) * (1.0 if row == 0 else (.85 + .3 * math.sin(math.pi * u)))
                root = S + arm * t + V((-.015 * row, 0, -.02 + .02 * row)) + nrm * .012 * row
                pfeather(b, root, d, ln, w0 * (1.0 - .15 * u), (mats[0], mats[1], mats[2]) if i % 2 == 0 else (mats[0], mats[2], mats[1]), nrm, edge)
        dmid = wing_dirs(sg, .5)
        for r in range(2):                                      # covert scales under the band
            nc = max(4, int(al / (.075 + .01 * r)))
            for i in range(nc):
                u = (i + .5) / nc
                root = S + arm * (.10 + .86 * u) + dmid * (.045 + .075 * r)
                scale_feather(b, root, wing_dirs(sg, u * .6), .12 - .02 * r, .042, (('leaf', 'wing') if (i + r) % 2 == 0 else ('leaf2', 'wing')), nrm)


def wing_backing(b):
    """Leading-edge band only (olive with a brown streak): narrow, so the feathers stay separate."""
    big = g('big')
    if g('w_back') <= 0:
        return
    for sg in (-1, 1):
        b.grp = 'wing_' + ('p' if sg > 0 else 'n')
        S = V((g('wsx'), sg * g('wsy'), g('wsz') * big))
        arm = V((g('wax'), sg * g('way'), g('waz')))
        for k in range(9):
            t = k / 8
            c = S + arm * t
            r = g('w_back') * (.075 - .025 * t) * big
            b.E(c.x - .02, c.y, c.z + .01, r * 1.25, r, r * .85, 'wing')
            if k % 2 == 0:
                b.E(c.x - .02, c.y, c.z - .02 * big, r * 1.0, r * .7, .016, 'wood2')


def tail_g(b):
    """Tail = broad feathered base + two layers of long single feathers (olive at the root, light green, teal tips) with quills, drooping low."""
    b.grp = 'tail'
    root = V((g('tx'), 0, g('tz')))
    b.E(root.x + .06, 0, root.z - .01, .14, .11, .075, 'body')
    n, ln, sp, dr, vz = int(g('tn')), g('tln'), g('tsp'), g('tdr'), g('tvz')
    for layer in range(2):
        m = n - layer
        for i in range(m):
            u = (i - (m - 1) / 2) / max(1, (m - 1) / 2)
            d = V((-1, u * sp, -.25 * dr - vz * abs(u) + .05 * layer))
            mats = ('wing', 'leaf', 'teal') if (i + layer) % 2 == 0 else ('wing', 'wing', 'teal2')
            L = ln * (1 - .12 * abs(u)) * (1 - .12 * layer)
            pfeather(b, root + V((0, u * .03, .015 * layer)), d, L, .05 - .008 * layer, mats, V((0, 0, 1)), 'teal_e')



def stage1(b):
    big = g('big')
    griffin_body(b)
    body_feathers(b)
    griffin_legs(b)
    owl_head(b)
    hx, hz = g('hx'), g('hz')
    lotus(b, (hx + g('lot_dx'), 0, hz + g('lot_dz')), g('lot_k'))
    crest(b, hx + g('crest_dx'), hz + g('crest_dz'), g('crest_k'))
    wings_open(b)
    wing_backing(b)
    fl, fe = g('fl'), g('fe')
    for sg in (-1, 1):                                          # fern shoulders
        b.grp = 'body'
        z0 = .66 + g('fz')
        y0 = g('fyy')
        fern(b, (.05, .18 + y0, z0), (-.2, .7, 1.0 * fe), .40 * fl, sg, 8)
        fern(b, (-.08, .17 + y0, z0), (-.4, .8, 1.0 * fe), .36 * fl, sg, 8)
        fern(b, (-.22, .16 + y0, z0 - .02), (-.6, .8, .9 * fe), .32 * fl, sg, 7)
    tail_g(b)


def stage2(b):
    big = g('big')
    griffin_body(b)
    body_feathers(b)
    griffin_legs(b)
    owl_head(b)
    hx, hz = g('hx'), g('hz')
    lotus(b, (hx + g('lot_dx'), 0, hz + g('lot_dz')), g('lot_k'))
    crest(b, hx + g('crest_dx'), hz + g('crest_dz'), g('crest_k'))
    b.grp = 'head'
    ak, ay = g('ak'), g('ay')
    for sg in (-1, 1):                                          # antlers: curved main beam, 3 forks, hanging moss
        base = V((hx - .08 + g('ax'), .15, hz + .24 + g('az')))
        pts = [base, base + V((-.01, .08, .13)) * ak, base + V((-.04, .15, .27)) * ak, base + V((-.08, .20, .40)) * ak, base + V((-.13, .22, .52)) * ak]
        pts = [V((p.x, p.y * ay, p.z)) for p in pts]
        for k, (a0, a1) in enumerate(zip(pts, pts[1:])):
            b.L((a0.x, sg * a0.y, a0.z), (a1.x, sg * a1.y, a1.z), .05 - .006 * k, .044 - .006 * k, 'wood', seg=6)
        for ps, dv in ((1, V((.07, .11, .10))), (2, V((.08, .12, .09))), (3, V((.07, .10, .08))), (2, V((-.09, .09, .12)))):
            q = pts[ps]
            dv = V((dv.x * ak, dv.y * ay * ak, dv.z * ak))
            t = q + dv
            b.L((q.x, sg * q.y, q.z), (t.x, sg * t.y, t.z), .034, .02, 'wood2', seg=5)
            b.L((t.x, sg * t.y, t.z), (t.x + dv.x * .5, sg * (t.y + dv.y * .4), t.z + dv.z * .6), .016, .009, 'wood2', seg=5)
        for q in (pts[2], pts[3], pts[4]):
            moss_drip(b, (q.x + .01, q.y + .01, q.z), .28, sg)
        leaf(b, (pts[3].x, pts[3].y, pts[3].z), (-.2, .7, .6), .09, .035, sg)
    wings_open(b)
    wing_backing(b)
    fl, fe = g('fl'), g('fe')
    for sg in (-1, 1):
        b.grp = 'body'
        for i in range(5):
            fern(b, (.12 - .09 * i, .17 + g('fyy'), (.66 + g('fz')) * big / 1.0 - .01 * i if False else .66 * big + g('fz') - .01 * i), (-.2 - .08 * i, 1.0, (.6 - .08 * i) * fe), .36 * fl, sg, 9)
        moss_drip(b, (.0, .20, .52 * big + g('fz')), .14, sg)
    for i in range(6):                                          # fern spine on the back
        b.grp = 'body'
        fern(b, (.05 - .10 * i, 0, .58 * big - .02 * i + g('fz')), (-.4, 0, 1.0 * g('se')), .26 * g('sl'), 1, 5)
    tail_g(b)


STAGES = {0: stage0, 1: stage1, 2: stage2}

BASE = dict(wing_e='#3d5524', teal_e='#1f6a66', rach='#d4e68c', brow='#5e7a2c', foot='#c9a46a', beak='#6c6a62', claw='#5a4630', dark='#2a2418', white='#ffffff', eyewhite='#f0e8c0')
PALS = {
    0: dict(body='#7f9a3a', head='#86a23e', belly='#eadfae', belly2='#d6c88c', disc='#f2e8bc', disc2='#e0d49c', pink='#e8a0a0', moss='#5c8a30',
            tuft='#6a9a30', leaf='#6fa83a', leaf2='#4a9a4a', wing='#6c8a30', teal='#3a9a8a', teal2='#2e8a86'),
    1: dict(body='#82a040', head='#8cac46', belly='#e6dba8', belly2='#cfc088', disc='#f0e6bc', disc2='#d8cc98', moss='#5c8a30',
            leaf='#6aa83a', leaf2='#3e9a4e', wing='#6a8c34', teal='#3e9c88', teal2='#2a8a82', wood='#7a5a3c', wood2='#8a6a3a',
            eyewhite='#e8b440', lotus='#f2a8c6', lotus2='#e478a8', lotus3='#f6d27a', fern='#5aa83a', fern2='#44963e'),
    2: dict(foot='#7d5a3e', body='#789640', head='#84a446', belly='#e2d8a4', belly2='#c8ba84', disc='#eee4b8', disc2='#d4c894', moss='#5a8a2e',
            leaf='#68a638', leaf2='#3e9a4e', wing='#668a34', teal='#3aa088', teal2='#2a8e84', wood='#80583a', wood2='#7a5a34',
            eyewhite='#e8b440', lotus='#f2a8c6', lotus2='#e478a8', lotus3='#f6d27a', fern='#58a838', fern2='#3f963c'),
}


def pal_for(st):
    pl = dict(BASE)
    pl.update(PALS[st])
    return pl


def export_nature(sc, co, cam, c, ob):
    """Project the recorded fern fronds into this camera: 6 midrib points (with gravity droop), projected side vector, depth, per-point visibility (ray vs the body)."""
    from bpy_extras.object_utils import world_to_camera_view as w2c
    dg = bpy.context.evaluated_depsgraph_get()
    tocam = (co.location - c).normalized()

    def pr(p):
        q = w2c(sc, co, V(p))
        return (q.x, 1 - q.y, q.z)

    out = []
    for e in NAT:
        p0, d, side, ln = V(e['p0']), V(e['d']), V(e['side']), e['ln']
        pts, vis = [], []
        for i in range(6):
            t = i / 5
            p = p0 + d * ln * t + V((0, 0, -.22 * ln * t * t))
            pts.append(pr(p))
            o = p + tocam * .02
            hit, *_ = sc.ray_cast(dg, o, tocam, distance=10.0)
            vis.append(0 if hit else 1)
        a = pr(p0)
        b2 = pr(p0 + side * ln * .3)
        out.append(dict(k='fern', pts=[[q[0], q[1]] for q in pts], sv=[b2[0] - a[0], b2[1] - a[1]], z=a[2], v=vis, ln=ln, g=e['grp'], n=e['n']))
    return out


def render_all(st, out, views, samples, size, noflora=False):
    global REC
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    set_cfg(st, OVER.get(str(st)) or OVER.get(st))
    b = ph.P(pal_for(st), 1.0)
    REC = noflora
    NAT.clear()
    STAGES[st](b)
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
            nat[v] = export_nature(sc, co, cam, c, ob)
        K.render(os.path.join(out, 'owlplant_s%d_%s.png' % (st, v)))
    if noflora:
        import json
        with open(os.path.join(out, 'owlplant_s%d_nature.json' % st), 'w') as fh:
            json.dump(dict(stage=st, size=size, views=nat), fh)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stages', default='0,1,2')
    ap.add_argument('--views', default='front')
    ap.add_argument('--out', required=True)
    ap.add_argument('--cfg', default='')
    ap.add_argument('--noflora', action='store_true', help='body without voxel ferns + owlplant_sN_nature.json anchors')
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--size', type=int, default=560)
    a = ap.parse_args(argv)
    if a.cfg and os.path.exists(a.cfg):
        import json
        OVER.update(json.load(open(a.cfg)))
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
