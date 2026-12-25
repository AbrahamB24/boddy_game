"""Grove owl built on the GRIFFIN construction (tool/blender/griffin.py): same proportions, stance, wing frame, hind legs, tail root,
but with an owl head (round face veil, phoenix-recipe eyes, small beak, ear tufts), olive plumage, cream chest, teal wing tips and tail,
lotus, leaf crest, antlers (stage 3), moss, sprout (chick). Reuses griffin.py (not modified) and owlplant.py helpers.

    blender --background --python tool/blender/owlgriffin.py -- --out <dir> [--stages 0,1,2] [--views front,q,side,back] --samples 12 --size 640 [--cached]
    --views none   voxelise only and save <out>/vox_sN.blend;  --cached renders from that file (about 1 s per view)
Stages: 0 = chick (user: Stufe 1), 1 = owl-griffin (Stufe 2), 2 = adult with antlers (Stufe 3).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import griffin as G  # noqa: E402
import owl as ow  # noqa: E402
import owlplant as op  # noqa: E402
import phoenix as ph  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

V = Vector
SE = G.SE
MID = '--mid' in sys.argv
FAST = '--fast' in sys.argv or MID

PAL = dict(
    # owl names
    body='#82a040', head='#8cac46', belly='#e6dba8', belly2='#cfc088', disc='#f0e6bc', disc2='#d8cc98', moss='#5c8a30',
    leaf='#6aa83a', leaf2='#3e9a4e', teal='#3e9c88', teal2='#2a8a82', wood='#7a5a3c', wood2='#8a6a3a',
    lotus='#f2a8c6', lotus2='#e478a8', lotus3='#f6d27a', fern='#5aa83a', fern2='#44963e', wing_e='#3d5524', teal_e='#1f6a66', rach='#d4e68c',
    # griffin names (used by griffin.py helpers): cream chest, olive body, olive-green wings with teal tips
    cream='#e6dba8', cream2='#efe6bc', cream3='#cfc088', brown='#7f9c3c', brown2='#6d8a34',
    wing='#78a038', wing2='#a6c650', wing3='#5a8030', tip='#38aa90', gold='#d4e68c',
    legc='#8c6a42', pink='#e8a0a0', beak='#6e6a5e', beak2='#4a463c', rim='#a89458', dkg='#3c6428', foot='#dcc28e', claw='#6a5236', dark='#2a2418', white='#ffffff', eyewhite='#e8b440', brow='#4a2f1a',
)
PALS = {0: dict(eyewhite='#f2d070', brow='#4a2f1a', body='#7f9a3a', head='#86a23e', brown='#7a9638', brown2='#6a8830'),
        1: dict(brow='#4a2f1a'), 2: dict(brow='#4a2f1a', brown='#789640', body='#789640', head='#84a446', belly='#e2d8a4')}


def pal_for(st):
    p = dict(PAL)
    p.update(PALS[st])
    return p


# â”€â”€ owl pieces â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def foot_owl(b, x, y, s):
    ow.foot(b, x, y, s, toes=3, claw=True, mat='foot')


def hind_leg(b, sg, hip, thigh, x_ank, y, r, fs):
    """Bird hind leg in the griffin stance: feathered thigh, knee backwards, brown tarsus forward to a big talon foot."""
    b.grp = 'legh_' + ('p' if sg > 0 else 'n')
    hx, hz = hip
    b.E(hx, sg * y, hz, *thigh, 'brown')
    kx, kz = hx - thigh[0] * .75, hz - thigh[2] * .85
    b.E(kx, sg * y, kz + thigh[2] * .15, thigh[0] * .55, thigh[1] * .75, thigh[2] * .45, 'brown')                    # knee feathers
    b.L((hx - thigh[0] * .1, sg * y, hz - thigh[2] * .2), (kx, sg * y, kz), r * 1.35, r * 1.05, 'brown', seg=8)
    b.L((kx, sg * y, kz), (x_ank + .06, sg * y, .10 * fs), r * 1.0, r * .75, 'legc', seg=8)
    ax = x_ank + .06
    b.L((ax, sg * y, .10 * fs), (ax + .01, sg * y, .02), r * .62, r * .62, 'foot', seg=8)
    foot_owl(b, ax + .01, sg * y, fs)


def hind_leg_grif(b, sg, hip, y, fs=2.2):
    """Griffin hind leg: strong lion thigh (elongated, lying against the body) forward/down to the knee, thin shin sharply back to the hock, tarsus forward/down to the foot."""
    b.grp = 'legh_' + ('p' if sg > 0 else 'n')
    hx, hz = hip
    kx, kz = hx + .24, hz - .22                                  # knee: forward + down
    ox, oz = kx - .34, kz - .10                                  # hock: well back
    ax_, az_ = ox + .10, .10 * fs                                # ankle: forward again, foot ankle height
    dth = V((kx - hx, 0, kz - hz)); dth.normalize()
    nn = V((0, sg, 0))
    eul = op.mr.basis_euler(dth, nn)
    op.E_lo(b, (hx + kx) / 2 - .02, sg * y * .92, (hz + kz) / 2 + .03, .26, .15, .115, 'brown', eul)      # thigh: long muscle
    b.L((hx, sg * y, hz), (kx, sg * y, kz), .105, .085, 'brown', seg=9)
    b.E(kx, sg * y, kz, .095, .09, .095, 'brown')                # knee
    b.L((kx, sg * y, kz), (ox, sg * y, oz), .066, .055, 'brown', seg=9)
    b.E(ox, sg * y, oz, .068, .064, .068, 'brown')               # hock
    b.L((ox, sg * y, oz), (ax_, sg * y, az_), .056, .048, 'legc', seg=8)
    b.L((ax_, sg * y, az_), (ax_ + .01, sg * y, .02), .048, .048, 'foot', seg=8)
    foot_owl(b, ax_ + .01, sg * y, fs)


def front_leg_owl(b, sg, top, x_ank, y, r, fs, rr=None, upper=None):
    """Bird foreleg: feathered olive upper part, BROWN scaly lower leg, light talon foot."""
    b.grp = 'legf_' + ('p' if sg > 0 else 'n')
    if upper:
        b.E(top[0], sg * y, top[2], *upper, 'brown2')
    zy = .10 * fs
    zm = top[2] * .55 + zy * .45
    b.L((top[0], sg * y, top[2]), (top[0] + (x_ank - top[0]) * .5, sg * y, zm), r * 1.1, r, 'brown2', seg=8)
    b.L((top[0] + (x_ank - top[0]) * .5, sg * y, zm), (x_ank, sg * y, zy), r * .95, (rr or r * .85) * .85, 'legc', seg=8)
    b.L((x_ank, sg * y, zy + .01), (x_ank + .01, sg * y, .02), r * .62, r * .62, 'foot', seg=8)
    ow.foot(b, x_ank + .01, sg * y, fs, toes=3, claw=True, mat='foot')


def tail_owl(b, root, n, ln, spread, w, droop=1.0):
    """Owl tail: broad olive base + 2 layers of long feathers (olive -> light green -> teal tip) hanging low behind the rump."""
    b.grp = 'tail'
    b.E(root[0] + .03, 0, root[2] - .01, .12 * ln / .8, .10 * ln / .8, .07 * ln / .8, 'brown')
    for layer in range(2):
        m = n - layer
        for i in range(m):
            u = (i - (m - 1) / 2) / max(1, (m - 1) / 2)
            d = V((-1, u * spread, -.20 * droop - .12 * abs(u) + .05 * layer))
            mats = ('wing3', 'wing', 'tip') if (i + layer) % 2 == 0 else ('wing3', 'wing3', 'teal2')
            b.gfeather2(V((root[0], u * .03, root[2] + .012 * layer)), d.normalized(), ln * (1 - .12 * abs(u)) * (1 - .1 * layer), w * (1 - .15 * layer),
                        mats, V((0, 0, 1)), (.5, .78))


def ears_owl(b, c, r, tip_z, lat=1.12):
    """Short TRIANGULAR feather ears on the top corners of the head: one front-facing triangle + one side-facing triangle per ear."""
    b.grp = 'head'
    h = (tip_z - c[2] - r[2] * .70)
    for sg in (-1, 1):
        p = V((c[0] - r[0] * .12, sg * r[1] * .56 * lat, c[2] + r[2] * .66))
        d = V((-.18, sg * .30, .93))
        G.tri_feather(b, p, d, V((0, 1, 0)), h * 1.0, r[1] * .34, r[2] * .10, 'head')
        G.tri_feather(b, p + V((0, 0, -.01)), d, V((1, 0, 0)), h * .95, r[0] * .20, r[2] * .09, 'wing')
        G.tri_feather(b, p + V((-r[0] * .12, sg * r[1] * .05, -.01)), V((-.55, sg * .25, .80)), V((0, 1, 0)), h * .80, r[1] * .22, r[2] * .09, 'wing3')


def head_scales(b, c, r, nx=6, k=.6):
    """Overlapping feather scales over the BACK and top of the head (not the face) so it does not read as a smooth frog/mask dome."""
    for ix in range(nx):
        s_ = -.88 + .98 * ix / max(1, nx - 1)
        for ia in range(5):
            ang = math.radians(15 + 150 / 5 * ia + (9 if ix % 2 else 0))
            for sg in (-1, 1):
                rr = math.sqrt(max(.02, 1 - s_ * s_))
                u = (s_, sg * rr * math.sin(ang), rr * math.cos(ang))
                op.surf_scale(b, c, r, u, (-1.0, 0, -.35), .115 * k, .046 * k / .6, ('head', 'brown')[(ix + ia) % 2], th=.018)


def collar_owl(b, c, r, lk=1.0, rm=1.0):
    """Leaf-feather collar round the neck (olive/leaf greens, shingled triangles) - soft transition head -> chest."""
    b.grp = 'head'
    zc = c[2] - r[2] * .86
    cx = c[0] - r[0] * .12
    SE(b, cx, 0, zc + r[2] * .06, r[0] * .56, r[1] * .70, r[2] * .34, 'brown', e=.8)
    rows = ((12, .72, .46, 59, .01, 0.0, 'leaf2'), (12, .78, .54, 63, -.08, .5, 'leaf'), (12, .84, .62, 67, -.17, 0.0, 'leaf2'))
    for row, (n, rad, ln, drop, dz, off, mt) in enumerate(rows):
        for i in range(n):
            th = 2 * math.pi * (i + off) / n
            ux, uy = math.cos(th), math.sin(th)
            if ux < 0.0:
                continue                                                      # collar only front/sides: back flows into the mantle
            rx, ry = r[0] * rad * rm, r[1] * rad * .84 * rm
            p = V((cx + ux * rx, uy * ry, zc + r[2] * dz))
            al = math.radians(drop)
            d = V((ux * math.cos(al), uy * math.cos(al), -math.sin(al))).normalized()
            across = V((-uy, ux, 0))
            circ = 2 * math.pi * (rx + ry) / 2
            L = r[1] * ln * .95 * lk * (1 - (.45 if lk >= 1 else .95) * max(0.0, ux))
            G.tri_feather(b, p, d, across, L, circ / n * .56, r[2] * .08, ('leaf2', 'leaf', 'leaf')[(i + row) % 3] if row != 1 else ('leaf', 'leaf2', 'leaf')[i % 3])


def owl_head(b, c, r, tip_z, st, ek=1.0):
    """Owl head: round broad GREEN-feathered head (forehead, crown, rim, back scales); the face veil is only a cream HEART made of two flat
    discs (darker rim) with big round phoenix-recipe eyes centred in them, small grey hooked beak between the discs; brown brows (stage 2+3),
    short triangular ears, leaf collar."""
    b.grp = 'head'
    cx, cy, cz = c
    rx, ry, rz = r
    k = rz / .22
    b.E(cx, 0, cz, rx * .95, ry * 1.0, rz * .92, 'head')
    b.E(cx + rx * .12, 0, cz - rz * .22, rx * .80, ry * .92, rz * .66, 'head')
    # ONE large cream face plate (rounded heart, like the sheet) filling the head front: dark thin rim + cream plate
    for (dy, ry_, dz, rz_, ex) in ((0.0, .55, -.10, .78, 0), (.42, .45, -.06, .70, 0)):
        for sg in ((-1, 1) if dy else (1,)):
            b.E(cx + rx * (.69 + ex), sg * ry * dy, cz + rz * (dz - .005), rx * .28, ry * (ry_ + .03), rz * (rz_ + .03), 'rim')
    for (dy, ry_, dz, rz_, ex) in ((0.0, .55, -.10, .78, 0), (.42, .45, -.06, .70, 0)):
        for sg in ((-1, 1) if dy else (1,)):
            b.E(cx + rx * (.72 + ex), sg * ry * dy, cz + rz * dz, rx * .28, ry * ry_, rz * rz_, 'disc')
    for sg in (-1, 1):
        if st <= 1:
            b.E(cx + rx * .93, sg * ry * .64, cz - rz * .36, rx * .08, ry * .17, rz * .13, 'pink')                   # clear pink cheeks (stage 1 + 2)
        else:
            b.E(cx + rx * .93, sg * ry * .64, cz - rz * .36, rx * .06, ry * .13, rz * .09, 'pink')                   # subtle on stage 3
    if st >= 1:                                                                                                  # thick brown branch brows hugging the eye edge: nose root -> over the eye -> up into the crown
        if st == 1:
            bp = ((.10, .38), (.30, .43), (.52, .52), (.76, .68), (.88, .88))
        else:
            bp = ((.10, .46), (.30, .50), (.52, .58), (.76, .70), (.88, .88))
        def fx(yy, fz):
            hx = .95 * math.sqrt(max(.0, 1 - yy * yy - fz * fz))
            pl = .72 + .28 * math.sqrt(max(.0, 1 - (yy / .78) ** 2 - ((fz + .10) / .78) ** 2))
            return max(hx, pl if (fz < .70 and yy < .85) else 0.0) + .035
        for sg in (-1, 1):
            pts_ = [(cx + rx * fx(yy, fz), sg * ry * yy, cz + rz * fz) for yy, fz in bp]
            for a_, b_ in zip(pts_, pts_[1:]):
                b.L(a_, b_, .021, .018, 'brow', seg=6)
            b.E(pts_[-1][0], pts_[-1][1], pts_[-1][2], .02, .02, .02, 'brow')
    body_rows(b, c, (rx * .97, ry * 1.01, rz * .97), (.62 if st else .58), tones=('head', 'head', 'moss'), zlo=-.52, zhi=.86, front_t=.70 if st else .55, accent=False, ll=(.7 if st == 0 else .8), wr=1.5, spine=False, golden=False, **({'pref': (-.55, 0, -1.0)} if st == 2 else {}))
    # eyes: small dark round eyes (about a quarter of the face width), thin ochre ring, 1 highlight voxel
    ow.eyes(b, (cx + rx * 1.05, ry * .40, cz - rz * .04), (2.9, 2.5, 2.3)[st] * ry * ek, wy=.0, tilt=.0, bk=.0, bz=.13, pk=1.25, hl=.026)
    b.grp = 'head'
    # clearly visible grey beak: pointed cone sticking out of the plate, tip down
    b.E(cx + rx * 1.03, 0, cz - rz * .22, rx * .10, ry * .11, rz * .17, 'beak')
    b.L((cx + rx * 1.04, 0, cz - rz * .22), (cx + rx * 1.12, 0, cz - rz * .50), ry * .12, ry * .02, 'beak', seg=8)
    b.L((cx + rx * 1.10, 0, cz - rz * .42), (cx + rx * 1.12, 0, cz - rz * .52), ry * .045, ry * .015, 'beak2', seg=6)
    ears_owl(b, c, r, tip_z, lat=1.12)
    collar_owl(b, c, r, (.6, 1.0, 1.35)[st], (1.0, 1.2, 1.55)[st])


def lotus_crest(b, c, r, kk=1.0, crest_k=1.6):
    cx, cy, cz = c
    k = r[2] / .22
    op.lotus(b, (cx - r[0] * .03, 0, cz + r[2] * .98), 1.15 * k * kk)
    op.crest(b, cx - r[0] * .06, cz + r[2] * .78, crest_k * k * .8)


def sprout_at(b, x, z):
    b.grp = 'head'
    b.L((x, 0, z), (x, 0, z + .09), .014, .011, 'leaf2', seg=5)
    for sg in (-1, 1):
        op.leaf(b, (x, 0, z + .09), (-.1, .8, .45), .15, .06, sg)


def leaf_shell(b, p, d, n, ln, w, m, m2=None):
    """Broad lanceolate leaf made of two flat ellipsoid shells (wide base, tapering tip), facing n."""
    d = V(d).normalized()
    n = (V(n) - d * V(n).dot(d)).normalized()
    eul = op.mr.basis_euler(d, n)
    for (cc, la, wa) in ((.30, .34, 1.0), (.64, .36, .60), (.86, .20, .26)):
        q = p + d * ln * cc
        op.E_lo(b, q.x, q.y, q.z, ln * la, w * wa, .020, m, eul)
    if m2:
        q = p + d * ln * .42 + n * .012
        op.E_lo(b, q.x, q.y, q.z, ln * .40, w * .26, .018, m2, eul)


def crown_leaves(b, c, r, k=1.0):
    """Stage 2+3: 3 broad pointed leaves per side around the lotus (like the sheet crown), pointing up/out."""
    b.grp = 'head'
    cx, cy, cz = c
    rx, ry, rz = r
    for sg in (-1, 1):
        for j, (yy, ln, sx, zz) in enumerate(((.20, .20, .28, .86), (.44, .25, .62, .80), (.66, .20, 1.05, .70))):
            p = V((cx - rx * .06, sg * ry * yy, cz + rz * zz))
            d = V((-.10, sg * sx, 1.0))
            leaf_shell(b, p, d, (1, 0, 0), ln * k, .052 * k, ('leaf', 'leaf2', 'leaf')[j], 'wing2')


def antlers(b, c, r, ak=1.35, bk=1.7):
    """Stage 3: strong main beam arching out/up/back from the crown, tip curving inward, 4 side branches of different length with inward-bent tips, small leaves."""
    b.grp = 'head'
    cx, cy, cz = c
    ks = r[2] / .22 * .62
    for sg in (-1, 1):
        base = V((cx - .10 * ks, .13 * ks, cz + .20 * ks))
        offs = [(0, 0, 0), (-.03, .07, .14), (-.07, .16, .25), (-.11, .26, .32), (-.15, .35, .36), (-.19, .41, .39), (-.22, .43, .44)]
        pts = [V((base.x + o[0] * bk * ks, (base.y / ks + o[1] * ak) * ks, base.z + o[2] * ak * ks)) for o in offs]
        b.E(base.x, sg * base.y, base.z - .02, .09 * ks, .085 * ks, .075 * ks, 'wood')
        for k_, (a0_, a1_) in enumerate(zip(pts, pts[1:])):
            b.L((a0_.x, sg * a0_.y, a0_.z), (a1_.x, sg * a1_.y, a1_.z), (.074 - .008 * k_) * ks, (.066 - .008 * k_) * ks, 'wood', seg=7)
        for ps, d1, d2 in ((1, (.04, .05, .10), (0, -.01, .04)), (2, (-.02, .08, .21), (0, -.03, .10)), (3, (-.04, .09, .16), (-.01, -.03, .08)), (4, (-.05, .06, .11), (0, -.02, .05)), (5, (-.04, .04, .07), (0, -.02, .04))):
            q = pts[ps]
            t1 = q + V((d1[0] * ak * ks, d1[1] * ak * ks, d1[2] * ak * ks))
            t2 = t1 + V((d2[0] * ak * ks, d2[1] * ak * ks, d2[2] * ak * ks))
            b.L((q.x, sg * q.y, q.z), (t1.x, sg * t1.y, t1.z), .046 * ks, .030 * ks, 'wood2', seg=6)
            b.L((t1.x, sg * t1.y, t1.z), (t2.x, sg * t2.y, t2.z), .030 * ks, .012 * ks, 'wood2', seg=5)
        for ps in (3, 5):
            q = pts[ps]
            op.leaf(b, (q.x - .02, q.y + .02, q.z + .03), (-.2, .5, .6), .12, .05, sg, ('leaf', 'leaf', 'leaf2'), V((0, 0, 1)))
        for ps_, ln_ in ((6, .18), (4, .13), (2, .10)):
            q = pts[ps_]
            op.moss_drip(b, (q.x + .01, q.y + .01, q.z - .02), ln_ * ks, sg)


def body_scales(b, c, r, nx, k=1.0, rows=6, tones=('brown', 'head', 'brown2', 'head')):
    """Flat overlapping body feathers (single shell each) in rows over an ellipsoid (c, r); mixed olive / yellow-green / brown-green / dark seam tones."""
    for ix in range(nx):
        s_ = -.84 + 1.68 * ix / max(1, nx - 1)
        for ia in range(rows):
            ang = math.radians(22 + (150 / rows) * ia + (9 if ix % 2 else 0))
            for sg in (-1, 1):
                rr = math.sqrt(max(.02, 1 - s_ * s_))
                u = (s_, sg * rr * math.sin(ang), rr * math.cos(ang))
                op.surf_scale(b, c, r, u, (-1.0, 0, -.35), .130 * k, .056, tones[(ix + ia) % len(tones)], th=.022)


def body_rows(b, c, r, k=1.0, tones=('head', 'wing3'), zlo=-.50, zhi=.92, front_t=.55, wr=1.0, accent=True, spine=False, ll=1.0, brown=False, pref=(-1.0, 0, -.40), golden=False, grad=None, sagk=1.0):
    """ORDERED shingle: horizontal rows of overlapping feather scales (each row staggered, pointing down and a little back), top rows shortest."""
    L0 = .16 * k
    L, w = L0 * ll, .066 * k * wr
    sag = min(.06, (L * .80) ** 2 / (2 * (r[0] + r[1] + r[2]) / 3) * .9) * sagk                # flat feather on a curved surface: sink the middle so the tip does not stand off
    dt = L0 * ((.5 if MID else .66) if FAST else .44) / r[2]
    t = zlo
    row = 0
    while t <= zhi:
        rr = math.sqrt(max(.02, 1 - t * t))
        perim = 2 * math.pi * (r[0] + r[1]) / 2 * rr
        n = max(6, int(perim / (2 * w * ((1.05 if MID else 1.3) if FAST else .90))))
        for j in range(n):
            az = 2 * math.pi * (j + ((.381 * row) % 1.0 if golden else .5 * (row % 2))) / n
            if math.cos(az) > .45 and t < front_t:
                continue
            u = (rr * math.cos(az), rr * math.sin(az), t)
            tn = tones[row % len(tones)]
            if grad is not None:                                              # dark olive on top -> light green below
                gi = 0 if t > .30 else (1 if t > -.20 else 2)
                tn = grad[gi][(j + row) % len(grad[gi])]
            if accent and (j * 7 + row * 3) % 9 == 0:
                tn = 'wing2'                                                   # yellow-green accent feathers
            elif accent and (j * 5 + row * 7) % 17 == 3:
                tn = 'teal'                                                    # teal flecks
            if brown and (j * 3 + row * 5) % 23 == 4:
                tn = 'wood2'                                                   # rare brown accents
            if spine and math.cos(az) < -.55 and abs(math.sin(az)) < .14:
                tn = 'wood2' if row % 2 == 0 else 'brown2'                     # dark centre line of the back
            if isinstance(tn, tuple):                                          # lanceolate feather: dark rim + light core
                op.surf_scale(b, c, r, u, pref, L, w, tn[0], th=.022, inset=sag)
                op.surf_scale(b, c, r, u, pref, L * .86, w * .74, tn[1], th=.022, inset=sag - .010)
            else:
                op.surf_scale(b, c, r, u, pref, L, w, tn, th=.022, inset=sag)
        t += dt
        row += 1


def wing_teeth(b, sg, roots, tips, n, half, ln=.12, dz=0.0, yf=.86, body=None, pad=0.0):
    """Closed trailing edge: two overlapping rows of rounded flat feathers (outer teal, inner light green) lying on the flank."""
    b.grp = 'wing_' + ('p' if sg > 0 else 'n')
    def pol(pts, u):
        k = u * (len(pts) - 1)
        i = min(int(k), len(pts) - 2)
        a, c_ = V(pts[i]), V(pts[i + 1])
        return a + (c_ - a) * (k - i)
    d = V((-.55, 0, -.84)).normalized()
    nn = V((0, sg, .10))
    nn = (nn - d * nn.dot(d)).normalized()
    eul = op.mr.basis_euler(d, nn)
    for row, (off, lr, mat) in enumerate(((0.0, 1.0, 'tip'), (.5, .85, 'wing2'))):
        for i in range(n + (0 if row == 0 else -1)):
            u = (i + off) / (n - 1)
            pt = pol(tips, u)
            yy_ = pt.y * yf
            if body is not None:
                yy_ = min(yy_, body[1] * math.sqrt(max(.0, 1 - ((pt.z - body[0]) / body[2]) ** 2)) * .97 + .01 + pad)
            p = V((pt.x, yy_ * sg, pt.z)) - d * (.05 + (.55 * ln if row else 0))
            lng = ln * lr
            c_ = p + d * lng * .45 + nn * (.004 + .006 * row)
            m = ('tip', 'teal2', 'tip')[i % 3] if row == 0 else ('wing2', 'wing')[i % 2]
            op.E_lo(b, c_.x, c_.y, c_.z, lng * .55, half * 1.25, .016, m, eul)


def wing_layers(b, sg, roots, tips, n, half, ln, body, pad=0.0, nrows=6, mats=('wood2', 'wing3', 'wing', 'wing2', 'wing', 'tip', 'teal2')):
    """Closed wing: rows of rounded flat feathers from the shoulder edge (dark olive/brown band, coverts) to the flight-feather row (teal), top rows overlapping the lower ones."""
    b.grp = 'wing_' + ('p' if sg > 0 else 'n')
    def pol(pts, u):
        k = u * (len(pts) - 1)
        i = min(int(k), len(pts) - 2)
        a, c_ = V(pts[i]), V(pts[i + 1])
        return a + (c_ - a) * (k - i)
    d = V((-.50, 0, -.87)).normalized()
    nn = V((0, sg, .10))
    nn = (nn - d * nn.dot(d)).normalized()
    eul = op.mr.basis_euler(d, nn)
    for rw in range(nrows):
        f = rw / (nrows - 1.0)
        lr = ln * (.55 + .45 * f)
        for i in range(n - (rw % 2)):
            u = (i + (.5 if rw % 2 else 0.0)) / (n - 1.0)
            pr, pt = pol(roots, u), pol(tips, u)
            p = pr + (pt - pr) * f
            yb = body[1] * math.sqrt(max(.0, 1 - ((p.z - body[0]) / body[2]) ** 2)) * .97 + .012 + pad * (1.0 - .6 * f)
            yy_ = min(abs(p.y), yb)
            q = V((p.x, yy_ * sg, p.z)) - d * .02
            c_ = q + d * lr * .45 + nn * (.003 + .004 * (1 - f))
            m = mats[min(len(mats) - 1, int(f * len(mats) * .999))]
            if m == 'tip' and (i % 3 == 1):
                m = 'teal2'
            op.E_lo(b, c_.x, c_.y, c_.z, lr * .55, half * 1.25, .016, m, eul)


def wing_owl(b, sg, bc, br, ctr, ax, az, nrow=4, step=.085, cl=.17, ch=.052, flt=(.34, .66), nflt=8, pad=.14, out=0.0):
    """Folded wing as on the sheet: compact drop-shaped shoulder body of rounded overlapping coverts (brown top edge only here), plus single long flight feathers sticking out of its lower edge, back/down, staggered, teal/light green."""
    b.grp = 'wing_' + ('p' if sg > 0 else 'n')
    d = V((-.60, 0, -.80)).normalized()
    def ysurf(x, z):
        q = 1 - ((x - bc[0]) / br[0]) ** 2 - ((z - bc[2]) / br[2]) ** 2
        return br[1] * math.sqrt(max(.0, q)) + pad
    def lay(x, z, ln, hw, mat, lift=.004, dd=d, rnd=False):
        y = ysurf(x, z)
        nn = V((0, sg, .10)); nn = (nn - dd * nn.dot(dd)).normalized()
        eul = op.mr.basis_euler(dd, nn)
        c_ = V((x, sg * y, z)) + dd * ln * .45 + nn * lift
        op.E_lo(b, c_.x, c_.y, c_.z, ln * (.62 if rnd else .55), hw, .022, mat, eul)
    zb = ctr[1] - az                                                    # lower edge of the covert body
    # flight feathers first (underneath), from the lower edge, fanned back/down
    for k in range(nflt):
        u = k / (nflt - 1.0)
        x = ctr[0] + ax * (.85 - 1.55 * u)
        ang = math.radians(48 - 36 * u)                                 # front ones steep, rear ones flatter
        dd = V((-math.cos(ang), sg * out * (.4 + .6 * u), -math.sin(ang))).normalized()
        ln = flt[0] + (flt[1] - flt[0]) * (.25 + .75 * u) * (1 - .12 * abs(u - .6))
        mat = ('tip', 'wing2', 'teal2', 'wing')[k % 4]
        lay(x, zb + .10, ln, ch * 1.05, mat, .002, dd)
        if k < nflt - 1:
            lay(x - ax * .10, zb + .12, ln * .72, ch * .95, ('wing', 'tip', 'wing2')[k % 3], .008, dd)
    # covert body: rows of round feathers, widest at the top, drop-shaped
    for r in range(nrow):
        f = r / max(1.0, nrow - 1.0)
        z = ctr[1] + az * (1 - 2 * f) * .95
        w = ax * math.sqrt(max(.04, 1 - ((z - ctr[1]) / az) ** 2)) * (1 - .18 * f)
        n = max(2, int(2 * w / step) + 1)
        mats = (('wood2', 'wing3'), ('wing3', 'wood2', 'wing3'), ('wing', 'wing2'), ('wing2', 'wing2', 'wing'))[min(r, 3)]
        for i in range(n):
            x = ctr[0] + w * (1 - 2 * (i + .5 * (r % 2)) / n) + .0 - .04 * f
            lay(x, z, cl * (.85 + .25 * f), ch, mats[(i + r) % len(mats)], .006 + .018 * (nrow - r), rnd=True)


def torso(b, c, r, scales=True, nx=11, rows=6, k=1.0, grad=None):
    b.grp = 'body'
    b.E(c[0], 0, c[2], *r, 'brown')
    if scales:
        if grad is not None:
            body_rows(b, c, r, k * 1.0, tones=('head',), front_t=.90, wr=1.45, spine=False, ll=1.25, accent=False, brown=False, grad=grad, sagk=.25)
        else:
            body_rows(b, c, r, k * .95, tones=(('moss', 'head'), ('moss', 'head'), ('moss', 'wing2'), ('moss', 'head')), front_t=.90, wr=1.0, spine=False, ll=1.35, accent=True, brown=False)


def fern_back(b, x0, z0, n, sg_spread=.17, ln=.36, fe=1.3):
    for sg in (-1, 1):
        b.grp = 'body'
        for i in range(n):
            b.E(x0 - .09 * i, sg * sg_spread, z0 - .035 - .01 * i, .045, .04, .03, 'leaf2')
            op.fern(b, (x0 - .09 * i, sg_spread, z0 - .01 * i), (-.2 - .08 * i, 1.0, (.6 - .08 * i) * fe), ln, sg, 9)


def vines(b, c, r, sgs=(-1, 1)):
    """Small leaves and hanging moss/vines at the sides of the head (stage 2 + 3)."""
    b.grp = 'head'
    cx, cy, cz = c
    for sg in sgs:
        for j in range(2):
            op.leaf(b, (cx - r[0] * (.15 + .25 * j), r[1] * .92, cz + r[2] * (.35 - .3 * j)), (-.1, .9, .35 - .4 * j), .10, .045, sg, ('leaf', 'leaf', 'leaf2'), V((0, 0, 1)))
        op.moss_drip(b, (cx - r[0] * .30, r[1] * .95, cz + r[2] * .05), .20, sg)


def chest_feathers(b, c, r, kc=1.0):
    """Rows of drop/V-shaped cream breast feathers (dark-cream rim, light core), brick-staggered."""
    for ri in range(5):
        el = math.radians(40 - ri * 17)
        nc = 6 if ri % 2 == 0 else 5
        for ci in range(nc):
            az = math.radians((ci - (nc - 1) / 2) * 21)
            u = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
            op.surf_scale(b, c, r, u, (0, 0, -1), .27 * kc, .066 * kc, 'belly2', th=.022, inset=.022)
            op.surf_scale(b, c, r, u, (0, 0, -1), .19 * kc, .034 * kc, 'disc', th=.024, inset=.008)


def chest(b, c, r, st, rowsbase=0):
    """Big cream chest: cream ellipsoid + overlapping staggered feather rows (single shells)."""
    b.grp = 'body'
    b.E(c[0], 0, c[2], *r, 'belly')
    op.set_cfg(max(st, 1))
    op.CF['scl'] = 1.0
    chest_feathers(b, c, r, 1.0 if st == 0 else (1.1 if st == 1 else 1.25))


# â”€â”€ stages (proportions = griffin.py stage0/1/2) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def neck(b, c, r, z_lo, body_top=None, bx=None, nk=1.0):
    """Strong short neck + mantle: fills the hollow behind the neck so head -> collar -> chest -> back run in one mass (no ball on a stalk)."""
    b.grp = 'body'
    b.L((c[0] - r[0] * .20, 0, z_lo), (c[0] - r[0] * .06, 0, c[2] - r[2] * .62), r[1] * .92 * nk, r[1] * .84 * nk, 'brown', seg=12)
    b.E(c[0] - r[0] * .02, 0, c[2] - r[2] * .86, r[0] * .70, r[1] * .86, r[2] * .40, 'brown')              # jowl/shoulder mass under the head
    if body_top is not None:
        z1 = c[2] - r[2] * .45
        zc = (body_top + z1) / 2 - .03
        rz_ = max(.12, (z1 - body_top) / 2 + .13)
        mc, mr = (c[0] - r[0] * .62 if bx is None else bx, 0, zc), (r[0] * .95, r[1] * .98, rz_)
        b.E(mc[0], 0, mc[2], *mr, 'brown')                                                                    # mantle behind the neck (closes the dip in the back)
        body_rows(b, mc, mr, 1.0, tones=(('moss', 'head'), ('moss', 'head'), ('moss', 'wing2'), ('moss', 'head')), zlo=-.2, zhi=.9, front_t=-1.0, wr=1.0, ll=1.0, accent=False, spine=False)


def stage0(b):
    """NEW stage 1: sweet little owl on TWO legs, upright (baby scheme): round egg body (deep, one silhouette with the head), big round head, huge eyes, pink cheeks, tiny beak, stub wings, small tail up/back."""
    b.grp = 'body'
    bc, br = (-.07, 0, .38), (.34, .29, .31)
    b.E(bc[0], 0, bc[2], *br, 'brown')
    b.E(bc[0], 0, bc[2] - .06, br[0] * .96, br[1] * .96, br[2] * .82, 'brown')
    body_rows(b, bc, br, .72, tones=(('moss', 'head'), ('moss', 'head'), ('moss', 'wing2'), ('moss', 'head')), front_t=.90, wr=1.4, accent=False, spine=False, ll=1.1, grad=(('head', 'moss'), ('head',), ('head', 'wing2')), sagk=1.0)
    chest(b, (.08, 0, .36), (.20, .25, .27), 0)                    # cream belly with feather rows
    c, r = (.08, 0, .78), (.22, .34, .235)                         # round head, lower, flowing into the back
    owl_head(b, c, r, 1.08, 0, ek=1.0)
    neck(b, c, r, .60, body_top=.66, bx=-.10)
    sprout_at(b, c[0] - .02, c[2] + r[2] * .92)
    for sg in (-1, 1):
        front_leg_owl(b, sg, (-.04, 0, .26), -.05, .13, .085, 1.3)   # ONE pair of short stubby bird legs with small feet
        wing_layers(b, sg, [(.08, .27, .58), (-.16, .29, .58), (-.34, .27, .50)], [(-.04, .27, .31), (-.28, .29, .33), (-.42, .26, .46)], 6, .034, .13, (.38, .29, .31), .05, nrows=4, mats=('wing3', 'wing', 'wing2', 'tip', 'teal2'))
    tail_owl(b, (-.38, 0, .32), 4, .36, .22, .06, -.8)


def stage1_young(b):
    """NEW stage 2: compact round owl (old chick body + head), matured: leaf collar, lotus, V brows, bigger laid wings; keeps 4 legs of the base."""
    b.grp = 'body'
    b.E(-.04, 0, .49, .34, .30, .33, 'brown')
    b.E(-.04, 0, .42, .33, .29, .28, 'brown')
    body_rows(b, (-.04, 0, .49), (.34, .30, .33), .76, tones=(('moss', 'head'), ('moss', 'head'), ('moss', 'wing2'), ('moss', 'head')), front_t=.90, wr=1.25, accent=False, spine=False, ll=1.25, brown=False, grad=(('moss', 'head'), ('head', 'moss'), ('head', 'wing2')), sagk=.5)
    chest(b, (.07, 0, .50), (.21, .27, .29), 1)
    c, r = (.19, 0, .93), (.22, .35, .26)
    owl_head(b, c, r, 1.22, 1, ek=1.0)
    neck(b, c, r, .70, body_top=.84, nk=.8)
    lotus_crest(b, c, r, kk=.95, crest_k=.6)
    crown_leaves(b, c, r, .85)
    for sg in (-1, 1):
        front_leg_owl(b, sg, (-.01, 0, .43), -.01, .15, .095, 1.5)
        hind_leg(b, sg, (-.30, .47), (.12, .09, .14), -.34, .15, .08, 1.5)
        wing_layers(b, sg, [(.06, .28, .71), (-.14, .29, .73), (-.32, .28, .69)], [(-.14, .28, .31), (-.42, .30, .29), (-.78, .28, .42)], 9, .036, .22, (.49, .30, .33), .045, nrows=5, mats=('wood2', 'wing3', 'wing', 'wing2', 'wing2'))
    tail_owl(b, (-.32, 0, .48), 13, .78, .60, .09, 1.2)


def tilt_head(b, objs, pivot, deg):
    """Pitch the head parts (nose down) around the skull base: bakes the rotation into the meshes."""
    from mathutils import Matrix
    bpy.context.view_layer.update()
    M = Matrix.Translation(V(pivot)) @ Matrix.Rotation(math.radians(deg), 4, 'Y') @ Matrix.Translation(-V(pivot))
    for o in objs:
        if o.data.users > 1:
            o.data = o.data.copy()
        o.data.transform(M @ o.matrix_world)
        o.matrix_world = Matrix.Identity(4)


def stage2(b):
    dz = .12
    torso(b, (-.02, 0, .71 + dz), (.53, .33, .31), nx=13, rows=6, k=1.1, grad=(('dkg', 'moss', 'dkg'), ('moss', 'head', 'moss'), ('head', 'wing2', 'wing')))
    b.E(.34, 0, .70 + dz, .27, .30, .33, 'brown2')
    tc, tr = (-.02, 0, .71 + dz), (.53, .33, .31)
    for i in range(15):                                         # dorsal ridge: one row of feathers along the spine (back is not a barrel)
        ux = .78 - 1.75 * i / 14.0
        uz = math.sqrt(max(.04, 1 - ux * ux))
        op.surf_scale(b, tc, tr, (ux, 0, uz), (-1.0, 0, -.30), .30, .085, ('dkg', 'moss')[i % 2], th=.024, inset=.0)
    chest(b, (.42, 0, .74 + dz), (.25, .35, .34), 2)
    n_h0 = len(b.objs)
    c, r = (.56, 0, 1.24), (.31, .46, .38)                          # bigger head, forward and low, into the shoulders
    owl_head(b, c, r, 1.84, 2)
    n_h1 = len(b.objs)
    neck(b, c, r, .90 + dz, body_top=1.01 + dz, nk=1.35)
    n_h2 = len(b.objs)
    lotus_crest(b, c, r, kk=.9, crest_k=.65)
    crown_leaves(b, c, r, 1.0)
    antlers(b, c, r)
    vines(b, c, r)
    n_h3 = len(b.objs)
    for sg in (-1, 1):
        front_leg_owl(b, sg, (.32, 0, .66), .34, .29, .23, 3.0, upper=(.33, .29, .36))      # feathered trousers down to the lower third + big talons
        hind_leg_grif(b, sg, (-.40, .66), .32, 2.2)                                      # griffin leg: bent hock
        wing_owl(b, sg, (-.02, .33, .83), (.53, .33, .31), (-.04, .84), .48, .25, nrow=5, step=.090, cl=.17, ch=.086, flt=(.42, .80), nflt=10, out=.30, pad=.11)
    tail_owl(b, (-.58, 0, .66 + dz), 11, 1.10, .36, .085, 1.3)
    tail_owl(b, (-.58, 0, .66 + dz), 5, 1.36, .14, .08, 1.5)      # longer central feathers = tassel
    fern_back(b, .10, .95 + dz, 4, ln=.42)
    tilt_head(b, list(b.objs[n_h0:n_h1]) + list(b.objs[n_h2:n_h3]), (c[0] - .15, 0, c[2] - .22), 9.0)


import os as _os
_SK = set(_os.environ.get("OG_SKIP", "").split(","))                                    # debug: skip parts
for _n in ("collar_owl", "ears_owl", "tail_owl", "lotus_crest", "wing_teeth", "neck", "chest", "vines", "fern_back", "sprout_at"):
    if _n in _SK:
        globals()[_n] = (lambda *a, **k: None)
if "wing" in _SK:
    G.edge_wing = (lambda *a, **k: None)

STAGES = {0: stage0, 1: stage1_young, 2: stage2}   # 0/1/2 = user stages 1/2/3


def render_all(st, out, views, samples, size, cached=False):
    blend = os.path.abspath(os.path.join(out, 'vox_s%d.blend' % st))
    if cached:
        bpy.ops.wm.open_mainfile(filepath=blend)
        ob = bpy.data.objects['voxels']
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        tw.SMOOTH_MATS = True
        tw.DEPTH = 8 if (MID or not FAST) else 7
        b = ph.P(pal_for(st), 1.0)
        op.REC = True                                      # ferns -> nature layer, not voxels
        op.NAT.clear()
        STAGES[st](b)
        op.REC = False
        ob = tw.voxelise(b.objs)
        K.lighting(sky=0.9, sun=4.5)
        K.rim_light(Vector((-0.6, 0.5, 0.7)))
        if views == ['none']:
            import json
            json.dump(op.NAT, open(os.path.join(out, 'nat_s%d.json' % st), 'w'))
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
    nat = {} if cached else None
    if cached and os.path.exists(os.path.join(out, 'nat_s%d.json' % st)):
        import json
        op.NAT[:] = json.load(open(os.path.join(out, 'nat_s%d.json' % st)))
        nat = {}
    for v in views:
        cam = bpy.data.cameras.new('cam_' + v)
        cam.type = 'ORTHO'
        co = bpy.data.objects.new('cam_' + v, cam)
        sc.collection.objects.link(co)
        off = G.VIEWS[v] if v != 'q' else Vector((G.VIEWS[v].x, G.VIEWS[v].y, G.Q_Z[st]))
        co.location = c + off
        co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        cam.ortho_scale = G.tight(co, corners)
        sc.camera = co
        bpy.context.view_layer.update()
        if nat is not None:
            nat[v] = op.export_nature(sc, co, cam, c, ob)
        K.render(os.path.join(out, 'owlplant_s%d_%s.png' % (st, v)))
    if nat:
        import json
        json.dump(dict(stage=st, size=size, views=nat), open(os.path.join(out, 'owlplant_s%d_nature.json' % st), 'w'))


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stages', default='0,1,2')
    ap.add_argument('--views', default='front')
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--size', type=int, default=560)
    ap.add_argument('--cached', action='store_true')
    ap.add_argument('--fast', action='store_true')
    ap.add_argument('--mid', action='store_true')
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    import traceback
    for st in [int(s) for s in a.stages.split(',')]:
        try:
            render_all(st, a.out, a.views.split(','), a.samples, a.size, a.cached)
        except Exception:
            print('FAILED', st)
            traceback.print_exc()


if __name__ == '__main__':
    main()
