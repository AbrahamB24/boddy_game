"""Nightblade line (species 'nightblade', 3 stages): shadow cat -> lynx -> lion, near-black fur, violet eyes + violet flames.

    blender --background --python tool/blender/shadowcat.py -- --out docs/renders/monsters/shadowcat_vN [--stages 0,1,2] [--views front,q,side,back] --samples 12 --size 360
    --views none  voxelises + saves <out>/vox_sN.blend ;  --cached  renders from it (fast)

Sheet: stage 1 kitten (the 'horn' in the sheet is its tail seen from behind), stage 2 lynx (tall pointed ears, flames on tail/back/paws), stage 3 lion (violet mane,
crystals on the shoulders, big tail flame). Axes: x forward, y sideways, z up. Eyes = the full phoenix recipe owl.eyes() (dark eye,
ONE highlight voxel, pure white outer patch (pk = patch size, kitten .55), brow). Lion tail flame + lynx back/tail flames = poly_flame() outlines
traced 1:1 from the sheet side crops (docs/refs/nightblade_sheet.jpg).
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

_UNION = tw._union_shells


def _safe_union(bm):
    """The exact boolean union sometimes silently DROPS whole parts (kitten tail + sparks v171, lion flame/crystals earlier).
    Check the bounding box after the union; if it shrank, retry with a tiny vertex jitter, else keep the un-unioned shells."""
    def box(m):
        cs = [v.co for v in m.verts]
        return [min(c[i] for c in cs) for i in range(3)] + [max(c[i] for c in cs) for i in range(3)]
    b0 = box(bm)
    keep = bm.copy()
    for tr in range(4):
        if tr:
            bm.clear()
            src = keep.copy()
            for v in src.verts:
                h = math.sin(v.index * 12.9898 + tr * 78.233) * 43758.5453
                v.co += V(((h % 1) - .5, ((h * 7) % 1) - .5, ((h * 13) % 1) - .5)) * 2e-4 * tr
            tmp = bpy.data.meshes.new('tmpu')
            src.to_mesh(tmp)
            bm.from_mesh(tmp)
            bpy.data.meshes.remove(tmp)
            src.free()
        _UNION(bm)
        if bm.verts and max(abs(a - c) for a, c in zip(box(bm), b0)) < .01:
            keep.free()
            return
        print('UNION LOST PARTS, retry', tr + 1)
    print('UNION FAILED 4x: keeping the plain shells')
    bm.clear()
    tmp = bpy.data.meshes.new('tmpu')
    keep.to_mesh(tmp)
    bm.from_mesh(tmp)
    bpy.data.meshes.remove(tmp)
    keep.free()


tw._union_shells = _safe_union
VIEWS = dict(front=Vector((6.0, 0.01, 1.0)), side=Vector((0.01, -6.0, 1.0)), back=Vector((-6.0, 0.01, 1.0)), q=Vector((3.9, 5.0, 1.6)))
SCALE = {0: 1.6, 1: 1.3, 2: 1.0}
Q_Z = {0: 1.4, 1: 1.6, 2: 1.4}
Q_XY = {0: (4.7, 4.1), 1: (4.3, 4.6), 2: (3.9, 5.0)}   # sheet q: kitten seen more from the front

BASE = dict(ear='#3d2c60', mane1='#552a88', mane2='#7438b0', mane3='#965ad0', fur='#291e42', fur2='#36295a', fur3='#1b1330', belly='#231a38', paw='#a77bd0', nose='#9a74c4',
            vio='#b266ff', vio2='#d690ff', vio3='#7a3fd0', glow='#efb4ff', crystal='#b57cff',
            dark='#0e0e1c', white='#ffffff', eyewhite='#ffffff', brow='#241d30',
            beak='#6a2fc0', beak2='#6a2fc0', foot='#4a3d63', claw='#c880ff',
            cream='#3a3050', cream2='#4a3d63', cream3='#2b2338', brown='#2b2338', brown2='#3a3050',
            wing='#3a3050', wing2='#4a3d63', wing3='#2b2338', tip='#9a4dff', gold='#c880ff')


def _recolor(pal, dh, ds, dv, fur_only_v=1.0, keep=('dark', 'white', 'eyewhite')):
    """Mockup variants (2026-11-30): rotate hue / scale saturation + value of every palette colour except the eyes."""
    import colorsys
    out = {}
    for k, hx in pal.items():
        if k in keep:
            out[k] = hx
            continue
        r, gg, bb = (int(hx[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
        h, s, v = colorsys.rgb_to_hsv(r, gg, bb)
        h = (h + dh) % 1.0
        s = min(1.0, s * ds)
        v = min(1.0, v * dv)
        r, gg, bb = colorsys.hsv_to_rgb(h, s, v)
        out[k] = '#%02x%02x%02x' % (round(r * 255), round(gg * 255), round(bb * 255))
    return out


if os.environ.get('SC_PAL'):
    BASE = _recolor(BASE, *[float(x) for x in os.environ['SC_PAL'].split(',')])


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


def flame(b, spine, w, y=0.0, ry=.05, tip=.5, yaw=0.0, base=False, nl=4, mats=('vio3', 'vio', 'vio2', 'glow')):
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
    for lay, (k, th, mat) in enumerate(((1.0, ry, mats[0]), (.72, ry * 1.4, mats[1]), (.44, ry * 1.8, mats[2]), (.18, ry * 2.1, mats[3]))[:nl]):
        wl, wr = [], []
        for i in range(n):
            t = i / (n - 1.0)
            prof = (math.sin(math.pi * min(1.0, t ** .75 * .96 + .02))) ** .75 * (1 - tip * .5 * t) + .10 * (1 - t)
            if base:                                               # tail-tip flame: broadest right at the base, tapering to a hooked point
                prof = min(1.0, (t + .04) / .16) ** .5 * (1 - t) ** .9
            serr = 1 + .24 * math.sin(t * 23 + lay * 1.7)
            if lay >= 2 and t < .12:
                prof *= t / .12
            wl.append(max(.004, w * k * prof * 1.25 * serr))            # fuller outer edge
            wr.append(max(.004, w * k * prof * .65 * serr))
        ribbon(b, [tuple(p) for p in pts], wl, wr, y, th, mat, yaw)


def poly_flame(b, outline, y, th, cen, piv, yaw=0.0, bend=0.0, layers=((1.0, 1.0, 'vio3'), (.78, 1.5, 'vio'), (.52, 2.0, 'vio2'), (.26, 2.4, 'glow'))):
    """Flame traced 1:1 from the sheet as a closed 2-D outline [(x, z)] (x-z plane at y), extruded +-th in y. Nested copies scaled
    towards `cen` give the dark rim -> violet -> light -> glow core; the whole flame is yawed about the vertical through `piv`."""
    for k, tk, mat in layers:
        bm = bmesh.new()
        pts = [(cen[0] + (x - cen[0]) * k, cen[1] + (z - cen[1]) * k) for x, z in outline]

        def Y(px, py, pz):
            dx = px - piv
            yaw_ = yaw - bend * dx                       # bend: the yaw grows with the distance from the pivot (curled sheet)
            return V((piv + dx * math.cos(yaw_) - (py - y) * math.sin(yaw_), y + dx * math.sin(yaw_) + (py - y) * math.cos(yaw_), pz))
        a = [bm.verts.new(Y(x, y - th * tk, z)) for x, z in pts]
        c = [bm.verts.new(Y(x, y + th * tk, z)) for x, z in pts]
        bm.faces.new(a[::-1])
        bm.faces.new(c)
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], c[j], c[i]))
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = K._mesh('pflame', bm)
        ob = K._put(ob, b.M[mat], 0, True)
        gp = str(getattr(b, 'grp', ''))
        ob['grp'] = gp if (gp.startswith('leg') or gp in ('flame', 'tailf', 'mane')) else 'tail'     # leg licks stay on the legs (not lifted with the body)
        b.objs.append(ob)


def flick(b, x, y, z0, h, w, lean=-.06, wob=1.0, yaw=0.0):
    """Small natural flame tongue licking up a leg (paw / hock): one tongue_outline sheet, dark rim -> violet -> light core."""
    ol = tongue_outline(x, z0, h, w, lean, wob=wob, n=7)
    poly_flame(b, ol, y, .022, (x + lean * .3, z0 + h * .40), x, yaw=yaw, layers=((1.0, 1.0, 'vio3'), (.74, 1.3, 'vio'), (.46, 1.6, 'vio2')))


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
    if fl:                                              # violet flame tongues licking up the lower leg (sheet stage 2/3)
        t = min(s, 1.5)                                  # (the lion's legs are long: keep the licks lynx-sized)
        sg = 1 if y >= 0 else -1
        flick(b, x - .01 * s, y + sg * .03 * t, .10 * s, .13 * t, .032 * t, lean=-.04 * t)          # outer side, up the back of the lower leg
        flick(b, x + .02 * s, y - sg * .02 * t, .10 * s, .075 * t, .028 * t, lean=-.04 * t, wob=-1.0)   # smaller one beside it


def leg(b, sg, top, ank, y, r, s, front=True, fl=False, bulge=None, mid=None, wr=None):
    b.grp = ('legf_' if front else 'legh_') + ('p' if sg > 0 else 'n')
    if bulge:                                           # muscle: elbow / thigh
        b.E(bulge[0], sg * y, bulge[1], bulge[2], bulge[3] * .9, bulge[4], 'fur')
    if mid and wr:                                      # cat front leg: shoulder -> elbow (back) -> wrist -> short pastern angled forward to the paw
        b.L((top[0], sg * y, top[2]), (mid[0], sg * y, mid[1]), r * 1.08, r * .95, 'fur', seg=8)
        b.L((mid[0], sg * y, mid[1]), (wr[0], sg * y, wr[1]), r * .95, r * .80, 'fur', seg=8)
        b.L((wr[0], sg * y, wr[1]), (ank, sg * y, .06 * s), r * .80, r * .76, 'fur', seg=8)
        b.E(wr[0], sg * y, wr[1], r * .84, r * .84, r * .84, 'fur')
        b.E(mid[0], sg * y, mid[1], r * 1.0, r * .95, r * 1.0, 'fur')
    elif mid:                                             # bent leg: elbow/knee at mid = (x, z)
        b.L((top[0], sg * y, top[2]), (mid[0], sg * y, mid[1]), r, r * .92, 'fur', seg=8)
        b.L((mid[0], sg * y, mid[1]), (ank, sg * y, .06 * s), r * .92, r * .80, 'fur', seg=8)
    else:
        b.L((top[0], sg * y, top[2]), (ank, sg * y, .06 * s), r, r * .85, 'fur', seg=8)
    paw(b, ank, sg * y, s, fl)


def ear(b, c, r, sg, h, w, tuft=False, lat=.62, rnd=False, inner='vio3'):
    """Cat ear: ROUND (user 2026-11-25: all stages round, rnd=True) - a rounded lobe, taller with h, darker/violet inner; or the old pointed prism."""
    base = V((c[0] - r[0] * .10, sg * r[1] * lat, c[2] + r[2] * .70))
    if rnd:
        rz = max(w * .30, h * .45)
        SE(b, base.x - .02, base.y + sg * .03, base.z + .02 + (rz - w * .30) * .6, w * .17, w * .25, rz, 'fur', e=.85)
        b.E(base.x + .025, base.y + sg * .02, base.z + .02 + (rz - w * .30) * .6, w * .10, w * .16, rz * .66, 'fur3' if inner == 'ear' else inner)   # inner: kitten dark, lynx violet
        return
    base = base + V((.03, 0, -.045))                                 # sink the ear into the skull, a little forward (cat: ears mid-top)
    SE(b, base.x - .01, base.y - sg * w * .05, base.z + .035, w * .30, w * .40, w * .26, 'fur', e=.85)   # rounded root: joins the ear to the head (between kitten round and lynx pointed ear)
    g.prism(b, base + V((-w * .22, -sg * w * .45, 0)), base + V((w * .22, sg * w * .45, 0)),
            base + V((-w * .1, sg * w * .40, h)), w * .07, 'fur')              # wide triangle from the front AND a triangle from the side (sheet)
    g.prism(b, base + V((-w * .079, -sg * w * .228, h * .127)), base + V((w * .194, sg * w * .330, h * .127)),
            base + V((-w * .005, sg * w * .299, h * .746)), w * .04, inner)   # inner ear: the outer triangle shrunk .62 and set in front of it
    if tuft:
        g.prism(b, base + V((-w * .1, sg * w * .15, h * .9)), base + V((w * .1, sg * w * .15, h * .9)),
                base + V((-w * .15, sg * w * .20, h * 1.45)), w * .08, 'fur')


def head(b, c, r, k, ears=None, rnd=False, ek=None, he=1.0, mz=1.0, eyf=.44, exf=.74, pk=1.0, inner='vio3'):
    b.grp = 'head'
    SE(b, *c, *r, 'fur', e=he, ez=he, ex=he)
    SE(b, c[0] + r[0] * (.72 + .10 * (mz - 1)), 0, c[2] - r[2] * (.30 + .06 * (mz - 1)), r[0] * .40 * mz, r[1] * .52 * (.8 + .2 * mz), r[2] * .38 * mz, 'fur2', e=.7 if mz > 1 else .8)   # muzzle
    b.E(c[0] + r[0] * (1.08 + .17 * (mz - 1)), 0, c[2] - r[2] * (.12 + .10 * (mz - 1)), .030 * k, .045 * k, .030 * k, 'nose')
    ex, ey, ez = c[0] + r[0] * exf, r[1] * eyf, c[2] + r[2] * .06
    kk = ek or k
    ow.eyes(b, (ex, ey, ez), kk, patch=True, bz=.08, pk=pk)          # full phoenix recipe (user rule: every monster; patch + brow stay)
    b.grp = 'head'
    if ears:
        for sg in (-1, 1):
            ear(b, c, r, sg, *ears[:2], tuft=ears[2], rnd=rnd, lat=ears[3] if len(ears) > 3 else .62, inner=inner)


def tail(b, pts, yend=0.0):
    b.grp = 'tail'
    n = len(pts)
    b.chain([(x, yend * (i / (n - 1.0)) ** 1.5, z, r) for i, (x, z, r) in enumerate(pts)], 'fur')


def sparks(b, pts, smin=.03):
    if not SPARKS:                                        # user 2026-11-25: nothing may float free in the air
        return
    """Floating violet cubes round the monster (the sheet has them on every stage): (x, y, z, size, light?)."""
    b.grp = 'spark'                                       # own rig part (floats, does not swing with the tail)
    for x, y, z, r, lt in pts:
        s = max(r * .6, smin)                              # (>= 2 voxels: the rig voxelises the sparks on their own)
        b.E(x, y, z, s, s, s, 'vio2' if lt else 'vio3')


# ── stage 1: kitten (sheet "Stage 1") ───────────────────────────────────────────────────────────
def stage0(b):
    b.grp = 'body'
    SE(b, -.10, 0, .41, .38, .19, .17, 'fur', e=.9)                          # v214: slimmer, more cat-like (was plump/plush)
    b.E(-.26, 0, .42, .15, .17, .16, 'fur')                                 # rump: hips a little fuller than the waist
    b.E(.09, 0, .43, .17, .18, .18, 'fur2')
    b.E(.225, 0, .36, .05, .10, .09, 'ear')
    b.E(.258, 0, .355, .025, .035, .032, 'vio3')                                # violet chest glow (small core in a dim halo)
    b.E(-.355, 0, .45, .04, .07, .08, 'ear')                                 # dim violet glow round the tail root (sheet back view)
    b.E(-.375, 0, .45, .02, .035, .045, 'vio3')
    for sg in (-1, 1):
        leg(b, sg, (.10, 0, .36), .14, .115, .084, 1.05, bulge=(.10, .32, .09, .085, .10), mid=(.06, .24), wr=(.11, .11))
        leg_h(b, sg, (-.24, .34), (-.36, .17), -.25, .12, .094, 1.05, (-.26, .32, .11, .10, .12), lick=False)
    b.grp = 'body'
    b.E(.20, 0, .56, .11, .12, .14, 'fur')                                 # neck: the head sits forward on it, not on top of the body
    head(b, (.31, 0, .68), (.24, .25, .20), 1.0, ears=(.24, .40, False, .58), rnd=True, ek=1.02, he=.82, mz=1.15, exf=.82, eyf=.50, pk=.55, inner='ear')   # sheet: kitten ears all dark
    sparks(b, smin=.019, pts=[(-.56, .30, 1.02, .03, 1), (-.64, -.28, .70, .025, 0), (.40, .36, .92, .028, 1), (.34, -.34, 1.02, .022, 0), (-.30, .34, .82, .02, 1), (-.48, -.20, .40, .02, 0)])
    tail(b, [(-.34, .46, .070), (-.46, .56, .066), (-.52, .70, .062), (-.50, .86, .058), (-.44, .96, .055), (-.36, .98, .053), (-.31, .92, .051)])   # thick S-tail, tip curls forward
    for o in b.objs:                                      # kitten stands a little higher (sheet: legs about a third of the height)
        if True:                                          # 2026-11-25: lift EVERYTHING (legs + leg flames too): the legs' b.E/b.L parts were
                                                          # untagged and always rose with the body, only the paw flames stayed down = flames under the paws
            o.location.z += .05


# ── stage 2: lynx ────────────────────────────────────────────────────────────────────────────────
def stage1(b):
    b.grp = 'body'
    SE(b, -.36, 0, .55, .44, .20, .24, 'fur', e=.95)                         # rump: a little lower (body longer than v195: sheet lynx is long) ...
    SE(b, .04, 0, .59, .48, .19, .26, 'fur', e=.95)                          # ... lean tucked waist, back rising to high shoulders (sheet side)
    b.E(.32, 0, .60, .24, .18, .29, 'fur2')
    for sg in (-1, 1):
        b.E(.38, sg * .10, .74, .17, .08, .15, 'fur')                       # shoulder blades
    b.E(.32, 0, .44, .21, .13, .19, 'fur')                         # deep chest between the front legs
    b.E(.50, 0, .58, .045, .06, .07, 'vio3')                                 # chest glow
    for sg in (-1, 1):
        leg(b, sg, (.34, 0, .64), .37, .195, .105, 1.35, fl=True, bulge=(.32, .52, .12, .085, .15), mid=(.29, .36), wr=(.34, .15))
        leg_h(b, sg, (-.54, .66), (-.70, .34), -.58, .195, .115, 1.35, (-.54, .58, .17, .11, .19))
    head(b, (.64, 0, 1.05), (.30, .33, .27), 1.0, ears=(.46, .52, False, .72), rnd=True, ek=.95, he=.9, mz=1.15, exf=.84, eyf=.40)
    b.E(.44, 0, .78, .16, .15, .21, 'fur')       # neck
    b.E(.55, 0, .93, .15, .15, .19, 'fur')       # neck rising to the head (sheet: head carried high)
    sparks(b, smin=.023, pts=[(-.42, .05, 1.10, .04, 1), (-.06, -.04, 1.16, .035, 0), (.12, .03, 1.06, .03, 1), (.74, .34, .98, .03, 1), (.66, -.40, .62, .024, 0), (-.20, .38, 1.02, .026, 1), (-.60, -.30, .84, .022, 0), (-1.22, .34, .92, .03, 1), (.10, -.34, .96, .02, 1), (-.90, .30, .30, .024, 0)])
    b.grp = 'body'
    b.grp = 'flame'                                       # rig part: back flames (ride on the torso, lick in the idle)
    # back flames (sheet side): a low licking band along the rising back with three soft tongues leaning back
    BACK = [(-.56, .62), (-.58, .74), (-.52, .80), (-.48, .86), (-.50, .96), (-.44, 1.00), (-.40, .94), (-.34, .88), (-.27, .90), (-.20, .92), (-.14, .96),
            (-.12, 1.04), (-.16, 1.11), (-.08, 1.07), (-.02, 1.00), (.04, .96), (.10, .97), (.16, .92), (.22, .86), (.22, .80), (.10, .74),
            (-.10, .70), (-.30, .66), (-.48, .60)]
    VL = ((1.0, 1.0, 'vio3'), (.80, 1.25, 'vio'), (.52, 1.5, 'vio2'))
    LTOP = [(-.70, .66), (-.40, .76), (-.10, .80), (.15, .83), (.35, .87), (.50, .93)]          # lynx back line (pre-lift)

    def ltop(x):
        for (x0, z0), (x1, z1) in zip(LTOP, LTOP[1:]):
            if x <= x1:
                return z0 + (z1 - z0) * max(0.0, (x - x0) / (x1 - x0))
        return LTOP[-1][1]
    if LYNX_BAND:                                         # same natural tongue band as the lion (2026-11-24), lynx-sized
        poly_flame(b, band_outline(-.58, .30, ltop, .85, seed=3), 0.0, .035, (-.10, ltop(-.10) + .08), 0.0, layers=VL + ((.26, 1.8, "glow"),))
        for yy, sd in ((.07, 11), (-.07, 17)):
            poly_flame(b, band_outline(-.40, .20, ltop, .50, seed=sd, base=.02, depth=.09), yy, .025, (-.10, ltop(-.10) + .05), 0.0, layers=VL[:2])
    else:
        for yy, kz, ddx in ((-.06, .66, .04), (0.0, 1.0, 0.0), (.06, .70, -.04)):      # three thin staggered sheets: a fringe, not a slab
            poly_flame(b, [(-.23 + (x + ddx + .18) * 1.35, .66 + (z - .66) * kz * 1.2) for x, z in BACK], yy, .03, (-.23, .98), 0.0, layers=VL if yy == 0 else VL[:2])   # flames taller (sheet)
    tail(b, [(-.72, .62, .065), (-.86, .44, .06), (-1.00, .30, .055), (-1.14, .24, .05), (-1.26, .26, .045), (-1.32, .34, .04), (-1.30, .42, .035)])   # droops low, tip curls up (sheet)
    b.grp = 'tailf'
    # tail flame: a curled tongue wrapping the curled tail tip, hooked point leaning back + a small second tongue (sheet side crop)
    TAILF = [(-1.18, .20), (-1.30, .26), (-1.36, .38), (-1.35, .50), (-1.31, .60), (-1.34, .70), (-1.40, .78), (-1.45, .84), (-1.36, .82), (-1.28, .76),
             (-1.23, .68), (-1.20, .60), (-1.15, .56), (-1.09, .60), (-1.11, .50), (-1.10, .40), (-1.12, .28)]
    TF = [(x - .08, .20 + (z - .20) * 1.15) for x, z in TAILF]
    ca, sa = math.cos(.55), math.sin(.55)                 # tip leans back: the sheet's wisp curls backwards off the tail tip
    TF = [(-1.26 + (x + 1.26) * ca - (z - .30) * sa, .30 + (x + 1.26) * sa + (z - .30) * ca) for x, z in TF]
    poly_flame(b, TF, 0.0, .04, (-1.45, .48), -1.24, yaw=.40, layers=VL + ((.26, 1.8, "glow"),))   # yawed: width from behind too
    for o in b.objs:                                      # lynx stands higher on its legs (sheet); 2026-11-25: EVERYTHING is lifted (legs + leg flames:
        if True:                                          # the legs' b.E/b.L parts were untagged and always rose, only the paw flames stayed = flames under the paws)
            o.location.z += .26


# ── stage 3: lion ────────────────────────────────────────────────────────────────────────────────
def head_lion(b, c, a=.27, w=.29, h=.23):
    """Panther head rebuilt from the sheet (front/3-4/side crops): broad flat-domed skull, widest at the jowls, short BLUNT muzzle
    with a big rounded violet nose pad, rounded chin, small round dark ears at the top corners (set outward), slanted angular
    violet eyes (outer corner high) under a dark brow, dark cheek fur."""
    b.grp = 'head'
    cx, cz = c[0], c[2]
    SE(b, cx, 0, cz, a, w, h, "fur", e=.78, ez=.85)                                    # skull: broad, flat-domed
    for sg in (-1, 1):                                                                  # jowls: widest part of the face, below the eyes
        SE(b, cx + a * .10, sg * w * .66, cz - h * .38, a * .62, w * .40, h * .58, 'fur', e=.8)
    SE(b, cx + a * 1.00, 0, cz - h * .30, a * .38, w * .50, h * .42, "fur2", e=.7)      # muzzle: a panther muzzle, longer than a cub's
    SE(b, cx + a * .70, 0, cz + h * .02, a * .45, w * .32, h * .36, "fur", e=.8)        # nose bridge: forehead runs straight into the nose (panther profile)
    SE(b, cx + a * .80, 0, cz - h * .70, a * .42, w * .42, h * .27, "fur", e=.8)       # rounded chin / lower jaw
    b.E(cx + a * 1.36, 0, cz - h * .14, .024, .064, .034, "nose")                       # nose pad: wide on top ...
    b.E(cx + a * 1.34, 0, cz - h * .30, .020, .038, .034, "nose")                       # ... tapering down (sheet: rounded triangle)
    ow.eyes(b, (cx + a * .90, w * .40, cz + h * .16), 1.65, patch=True, bz=.07, bk=.7)     # full phoenix recipe (user rule); above the muzzle so it is not buried
    b.grp = 'head'
    for sg in (-1, 1):
        SE(b, cx - a * .22, sg * w * .62, cz + h * .95, .045, .09, .11, "fur", e=.85)            # small rounded ear at the top corner (sheet)
        b.E(cx - a * .17, sg * w * .62, cz + h * .95, .02, .055, .07, "ear")


SPARKS = False
NO_MANE = False
MANE_ON = True              # 2026-11-19 switched off by the user, 2026-11-24 back ON (rebuilt, v110-v150) for the sheet match
MANE_PIVOT = (.52, 0, 1.28)
MZ = [1.32]
MANE_K = (.72, .95, .78)      # mane scale (x, y, z) about the pivot behind the head


def _h(k):
    return (math.sin(k * 12.9898) * 43758.5453) % 1


def mane(b):
    """Mane v110 (sheet): ONE connected rounded mid-violet mass. (1) a collar ring round the head (halo in the front view,
    slanted band in the side view: top behind the ears, bottom behind the jaw), (2) a smooth core along a spine from the
    collar back over the withers, (3) blocky dark/mid/light clumps over core + collar, (4) ragged tongues trailing back/up at
    the rear, (5) a crest of three spikes (centre tallest), (6) a shingled V bib down the chest."""
    if NO_MANE or not MANE_ON:
        return
    b.grp = 'head'
    hz = MZ[0]
    spine = [V(p) for p in ((.74, 0, hz + .0), (.54, 0, hz + .04), (.32, 0, hz + .02), (.12, 0, hz - .05), (-.06, 0, hz - .12))]
    Ry = (.32, .34, .32, .28, .21)
    Rz = (.28, .28, .26, .23, .17)

    def at(t):
        u = min(3.999, t * 4)
        i = int(u)
        f = u - i
        return spine[i].lerp(spine[i + 1], f), Ry[i] + (Ry[i + 1] - Ry[i]) * f, Rz[i] + (Rz[i + 1] - Rz[i]) * f
    for j in range(9):                                                    # (2) smooth core
        c, ry, rz = at(j / 8.0)
        SE(b, c.x, 0, c.z, .14, ry * .92, rz * .92, 'mane2', e=.85)
    TONES = ('mane2', 'mane3', 'mane2', 'mane1', 'mane3', 'mane2', 'mane1', 'mane3')
    # (1)+(3) collar ring of clumps round the head: angle th from the top, slanted (top back, bottom forward)
    n = 26
    for i in range(n):
        th = 2 * math.pi * i / n
        if math.cos(th) < -.30 or math.cos(th) > .85:                                   # lower third: the shoulder drapes + chest V take over
            continue
        R = .88 + .22 * _h(i)
        x = .80 - .10 * math.cos(th)
        y, z = (.35 - .05 * max(0.0, math.cos(th))) * R * math.sin(th), hz + (.33 + .02 * max(0.0, math.cos(th))) * R * math.cos(th)
        tone = TONES[(i * 3) % 8] if math.cos(th) < .5 else ('mane3', 'mane2', 'mane3')[i % 3]
        SE(b, x, y, z, .12, .10, .085, tone, e=.55, rot=(-th, 0, 0))
        if _h(i + 7) > .25 and abs(math.sin(th)) > .45:                                      # flame-like tufts licking out, up and back (jagged halo edge)
            out = V((-.4, math.sin(th) * .9, math.cos(th) * .7 + .6)).normalized()
            g.tri_feather(b, V((x - .02, y * .9, hz + (z - hz) * .9)), out, V((1, 0, 0)), .08 + .07 * _h(i + 40), .07, .03,
                          ('mane3', 'mane2', 'mane1')[i % 3])
    for sg in (-1, 1):                                            # shoulder drapes: the collar flows down beside the neck
        for k in range(6):
            f = k / 5.0
            for col in (0, 1):
                SE(b, .82 - .18 * f - .17 * col, sg * (.30 - .03 * f - .02 * col), hz - .12 - .40 * f + .06 * col, .14, .10, .12, TONES[(k * 3 + col * 5 + (sg > 0)) % 8], e=.6)
            if k % 2 == 0 and False:
                g.tri_feather(b, V((.74 - .14 * f, sg * (.36 - .03 * f), hz - .18 - .30 * f)), V((-.5, sg * .5, -.7)).normalized(), V((1, 0, 0)),
                              .14 + .06 * _h(k + 3), .06, .03, ('mane3', 'mane1', 'mane2')[k % 3])
    for i in range(7):                                            # mantle: the rear lower edge lies flat on the withers (back view: no gap under the dome)
        y = -.30 + .60 * i / 6.0
        SE(b, .02 - .06 * _h(i + 90), y, hz - .17 - .04 * (y / .30) ** 2, .18, .09, .10, TONES[(i * 3 + 1) % 8], e=.6)
    # (3) clumps over the core: long flat strands along the flow, light on top, darker low sides
    for j in range(1, 9):
        t = j / 8.0
        c, ry, rz = at(t)
        m = int(9 - 3 * t)
        for i in range(m):
            th = math.radians(-100 + 200 * (i + .5 * (j % 2)) / (m - .5))
            sy, cz = math.sin(th), math.cos(th)
            h1 = _h(i * 7 + j * 3)
            P = c + V((0, ry * sy * (1.0 + .12 * h1), rz * cz * (.92 + .10 * h1)))
            tone = TONES[(i * 5 + j * 3) % 8]
            if cz > .75:
                tone = ('mane3', 'mane2', 'mane3', 'mane1')[(i + j) % 4]
            SE(b, P.x, P.y, P.z, .20 + .06 * h1, .09, .06, tone, e=.5, rot=(-th, 0, 0))
    # (4) ragged tongues trailing back and up from the rear half (sheet side view: 5-6 tips, the top ones longest)
    for k in range(10):
        t = .55 + .45 * _h(k + 50)
        c, ry, rz = at(t)
        a = (-1.35 + 2.7 * (k + .5) / 10.0) + .15 * (_h(k + 60) - .5)              # spread left-right round the spine (0 = top)
        y = ry * .92 * math.sin(a)
        z = c.z + rz * .92 * math.cos(a)
        d = V((-.85, .45 * math.sin(a), .14 + .10 * math.cos(a))).normalized()
        if abs(a) < .45:                                                           # top ones: flat and far back (else they crown the head in the front view)
            c, ry, rz = at(.85 + .15 * _h(k + 70))
            y, z = ry * .9 * math.sin(a), c.z + rz * .80 * math.cos(a)
            d = V((-1.0, .3 * math.sin(a), -.02)).normalized()
        tan = V((0, math.cos(a), -math.sin(a)))                                    # plate lies flat on the mane surface (shingle)
        g.tri_feather(b, V((c.x + .06, y, z)), d, tan, (.42 + .18 * _h(k + 20)) * (1.15 - .30 * abs(math.sin(a))), .12, .035, ('mane3', 'mane2', 'mane1', 'mane3')[k % 4])
    for k, (a, t) in enumerate(((-.70, .55), (-.50, .80), (.48, .62), (.68, .88))):   # upper tongues rising back-up (sheet side: layered tips along the top)
        c, ry, rz = at(t)
        P = V((c.x, ry * .9 * math.sin(a), c.z + rz * .9 * math.cos(a)))
        d = V((-.80, .25 * math.sin(a), .45)).normalized()
        g.tri_feather(b, P, d, V((0, math.cos(a), -math.sin(a))), .30 + .10 * _h(k + 33), .10, .035, ('mane3', 'mane2', 'mane3', 'mane1')[k])
    # (5) crest: three spikes over the crown, centre tallest
    for y, ln, hw in ((0.0, .32, .15), (-.13, .22, .12), (.13, .22, .12)):
        g.tri_feather(b, V((.72, y, hz + .26)), V((-.30, y * 2.8, 1.0)).normalized(), V((1, 0, 0)), ln, hw * 1.2, .045, 'mane3')
        g.tri_feather(b, V((.72, y, hz + .26)), V((-.30, y * 2.8, 1.0)).normalized(), V((0, 1, 0)), ln * .95, hw * 1.3, .06, ("mane3" if y == 0 else "mane2"))

    # (6) chest V bib: solid rows of clumps + down-pointing plates on the chest surface, narrowing to a tip low on the chest
    def chest_x(z):
        return max(.50 + .30 * math.sqrt(max(0.0, 1 - ((z - .84) / .36) ** 2)), .74 + .26 * math.sqrt(max(0.0, 1 - ((z - 1.10) / .32) ** 2)))
    for r_ in range(6):                                        # (v199: 6 rows, the sheet's V ends mid-chest)
        zz = 1.10 - r_ * .065
        W = .30 * max(0.0, (zz - .58) / .52)
        nr = max(1, int(2 * W / .10) + 1)
        for i in range(nr):
            y = 0.0 if nr == 1 else -W + 2 * W * i / (nr - 1.0)
            xs = chest_x(zz) - .30 * (y / .36) ** 2
            tone = ('mane3', 'mane2', 'mane3', 'mane1', 'mane2')[(i * 2 + r_) % 5]
            SE(b, xs, y, zz, .07, .075, .07, tone, e=.6)
            if (i + r_) % 2 == 0:
                g.tri_feather(b, V((xs + .03, y, zz + .02)), V((.15, y * .3, -1)).normalized(), V((0, 1, 0)), .14 + .05 * _h(i + r_ * 9), .08, .03, tone)


MANE_FROM = (.80, 0, 1.32)    # mane() was built round this point (v150 head) ...
MANE_TO = (.96, 0, 1.28)      # ... moved/scaled onto the bigger lion head of v196
MANE_S = (.98, 1.06, 1.04)   # (x, y, z): wide enough to frame the bigger head, not deeper
MANE_STYLE = 'soft'        # v214: soft broad locks (v203 strands read as a crystal ball, the cap as a dome)


def mane_strands(b):
    """Stage 3 mane v203 (sheet side crop): NOT blobs - long flat strands stacked in rows like shingles, all streaming back
    (and a little up/out) from a dark core behind the head; mid-violet, lighter on top, darker low; a fringe of short
    tongues frames the head from the front, a crest of three spikes behind the ears, a V of down-pointing tongues on the
    chest. Built in lion coordinates (head centre (1.08, 1.25), pre-LIFT)."""
    b.grp = 'mane'
    SE(b, .62, 0, 1.24, .38, .44, .42, 'mane1', e=.9)                   # core: neck + withers under the strands
    SE(b, .86, 0, 1.00, .22, .30, .26, 'mane1', e=.9)                   # chest fill below the head
    SE(b, .10, 0, 1.22, .28, .48, .44, 'mane2', e=.9)                   # rear cap: the back view shows a closed patchwork dome
    for i in range(46):                                                  # blocky tone patches over its rear half (sheet back view)
        a = 2 * math.pi * _h(i + 300)
        q = math.sqrt(_h(i + 400)) * .92
        P = V((.10 - .28 * math.sqrt(1 - q * q), .48 * q * math.sin(a), 1.22 + .44 * q * math.cos(a)))
        if P.z < 1.0:
            continue
        SE(b, P.x, P.y, P.z, .08, .13, .11, ('mane2', 'mane3', 'mane1', 'mane3', 'mane2')[i % 5], e=.55)
    rows = ((.96, .40, .40, .60), (.80, .45, .46, .62), (.62, .44, .45, .66), (.44, .38, .38, .64), (.28, .30, .29, .55))
    for ri, (x, ry, rz, ln) in enumerate(rows):                       # (x of the ring, ring radii, strand length)
        n = 13 - ri
        zc = 1.29 - .03 * ri                                           # (v209: higher, the sheet mane towers over the head)
        for i in range(n):
            th = math.radians(-118 + 236 * (i + .5 * (ri % 2)) / (n - .5))
            s, c = math.sin(th), math.cos(th)
            h1 = _h(ri * 31 + i * 7)
            P = V((x + .03 * h1, ry * s, zc + rz * c))
            if ri == 0 and abs(s) < .55 and c > 0:                       # front ring: no strand over the forehead
                continue
            d = V((-1.0, .10 * s, .10 * c + .10)).normalized()       # streams back, lies close (v203 flared = hedgehog)
            if ri == 0:
                d = V((-.80, .40 * s, .40 * c + .05)).normalized()      # front fringe: tips frame the face
            across = V((0, c, -s))
            if ri == 0:                                                   # front fringe darker (light angular plates round the face read as crystals)
                tone = ('mane1', 'mane2')[i % 2]
            elif c > .45:
                tone = ('mane3', 'mane2', 'mane3')[i % 3]
            else:
                tone = ('mane2', 'mane1', 'mane2')[i % 3] if c > -.2 else ('mane1', 'mane2')[i % 2]
            g.tri_feather(b, P, d, across, ln * (.8 + .4 * h1) * (.75 if ri == 0 else 1.0), .14 + .03 * h1, .032, tone)   # broad plates (sheet), not needles
    for y, ln in ((0.0, .30), (-.13, .22), (.13, .22)):                # crest behind the ears, centre tallest
        g.tri_feather(b, V((.82, y, 1.64)), V((-.45, y * 2.0, 1.0)).normalized(), V((1, 0, 0)), ln, .08, .04, 'mane3')
        g.tri_feather(b, V((.82, y, 1.64)), V((-.45, y * 2.0, 1.0)).normalized(), V((0, 1, 0)), ln * .9, .07, .04, 'mane2')
    for r_ in range(5):                                                  # chest V: tongues hanging down the chest
        zz = 1.00 - r_ * .07
        W = .26 * (1 - r_ / 5.0)
        nr = max(1, int(2 * W / .09) + 1)
        for i in range(nr):
            y = 0.0 if nr == 1 else -W + 2 * W * i / (nr - 1.0)
            g.tri_feather(b, V((1.08 - .10 * r_ - .5 * y * y, y, zz)), V((.15, y * .4, -1)).normalized(), V((0, 1, 0)),
                          .20 + .06 * _h(i + r_ * 5), .065, .03, ('mane2', 'mane3', 'mane1')[(i + r_) % 3])


def lock(b, P, d, across, ln, w, t, m, e=.75):
    """Soft mane lock: a rounded, flattened lozenge from P along d (length ln), width 2w along `across`, thickness 2t."""
    from mathutils import Matrix
    d = V(d).normalized()
    n = d.cross(V(across)).normalized()
    a = n.cross(d).normalized()
    R = Matrix((d, a, n)).transposed().to_euler()
    c = V(P) + d * ln * .5
    SE(b, c.x, c.y, c.z, ln * .5, w, t, m, e=e, rot=R)


def mane_soft(b):
    """Stage 3 mane v214 (user 2026-11-25: 'weich und breit', no crystal ball, no round dome): a broad dark core over neck
    and withers covered by SOFT rounded locks (flattened lozenges, not triangles) that stream back and fall down the sides,
    a ragged soft rear edge over the shoulders, a dark fringe framing the face, three soft crest locks, a chest V of locks."""
    b.grp = 'mane'
    SE(b, .60, 0, 1.26, .38, .40, .40, 'mane1', e=.95)                  # core (v215: smaller, v214 was a puff ball)
    SE(b, .86, 0, 1.00, .24, .34, .28, 'mane1', e=.95)                  # chest fill
    rows = ((.96, .40, .40, .40), (.80, .44, .44, .58), (.62, .44, .43, .66), (.44, .40, .37, .66), (.28, .33, .30, .60), (.14, .26, .22, .50))
    for ri, (x, ry, rz, ln) in enumerate(rows):
        n = 14 - ri
        zc = 1.27 - .04 * ri
        for i in range(n):
            th = math.radians(-125 + 250 * (i + .5 * (ri % 2)) / (n - .5))
            s, c = math.sin(th), math.cos(th)
            h1 = _h(ri * 31 + i * 7)
            if ri == 0 and ((abs(s) < .55 and c > 0) or c < -.25):         # face stays free; no fringe under the jaw (puff ball)
                continue
            P = V((x + .03 * h1, ry * s, zc + rz * c))
            d = V((-1.0, .18 * s, .12 * c - .10 - .25 * max(0.0, -c))).normalized()   # back, the low ones fall down the sides
            if ri == 0:
                d = V((-.90, .35 * s, .40 * c + .10)).normalized()       # face fringe (v216: less flare = no lollipop ring)
            if ri == 0:
                tone = ('mane1', 'mane2')[i % 2]
            elif c > .45:
                tone = ('mane3', 'mane2', 'mane3', 'mane2')[(i + ri) % 4]
            else:
                tone = ('mane2', 'mane1', 'mane2')[(i + ri) % 3]
            lock(b, P, d, V((0, c, -s)), ln * (.8 + .4 * h1), .085 + .025 * h1, .042, tone)
    for y, ln in ((0.0, .34), (-.14, .26), (.14, .26)):                # crest behind the ears, centre tallest
        lock(b, V((.84, y, 1.56)), V((-.45, y * 1.8, 1.0)), V((0, 1, 0)), ln * 1.35, .07, .045, 'mane3', e=.7)   # taller peaked crest (sheet front)
    for r_ in range(5):                                                  # chest V of locks hanging down
        zz = 1.00 - r_ * .07
        W = .28 * (1 - r_ / 5.0)
        nr = max(1, int(2 * W / .10) + 1)
        for i in range(nr):
            y = 0.0 if nr == 1 else -W + 2 * W * i / (nr - 1.0)
            lock(b, V((1.08 - .10 * r_ - .5 * y * y, y, zz)), V((.18, y * .4, -1)), V((0, 1, 0)), .22 + .06 * _h(i + r_ * 5), .065, .04,
                 ('mane2', 'mane3', 'mane1')[(i + r_) % 3])


LION_NEW = os.environ.get('LION_NEW', '0') == '1'     # 2026-11-30 user: lion "passt so nicht" -> new proposal (shaggy tufts), old one stays default


def tuft(b, P, d, ln, hw, m):
    """One pointed mane tuft: a flattened pointed shard from P along d."""
    d = V(d).normalized()
    eul = d.to_track_quat('Z', 'Y').to_euler()
    c = V(P) + d * ln * .5
    SE(b, c.x, c.y, c.z, hw, hw * .45, ln * .5, m, e=1.0, rot=eul)


def mane_shaggy(b):
    """New lion mane: ragged, pointed tufts (sheet: shaggy windswept mass, dark low / light on top, spiky crest, V on the chest)."""
    b.grp = 'mane'
    SE(b, .66, 0, 1.22, .36, .33, .34, 'mane1', e=.9)                  # small dark core, tufts do the volume
    SE(b, .90, 0, 1.00, .20, .28, .24, 'mane1', e=.9)
    xs = (.98, .84, .70, .56, .42, .28)
    for ri, x in enumerate(xs):
        n = 14 - ri // 2
        zc = 1.25 - .035 * ri
        ry, rz = .36 - .01 * ri, .36 - .01 * ri
        for i in range(n):
            h1 = _h(ri * 17 + i * 5 + 3)
            h2 = _h(ri * 29 + i * 11 + 1)
            th = math.radians(-140 + 280 * (i + .5 * (ri % 2)) / (n - .5)) + (h1 - .5) * .12
            s, c = math.sin(th), math.cos(th)
            if ri == 0 and ((abs(s) < .5 and c > 0) or c < -.2):
                continue                                                 # face stays free
            P = V((x + .04 * h2, ry * s, zc + rz * c))
            sweep = .85 - .15 * (ri == 0)
            d = V((-sweep, .28 * s + (h1 - .5) * .18, .12 * c - .24 - .30 * max(0.0, -c) + (h2 - .5) * .2))
            ln = (.22 + .12 * h1 + .03 * ri) * (1.2 if c < 0 else 1.0)
            tone = 'mane3' if (c > .45 and h2 > .35) else ('mane1' if (c < -.1 or h2 < .22) else 'mane2')
            tuft(b, P, d, ln, .115 + .035 * h2, tone)
    for k, (x, ln) in enumerate(((.92, .30), (.82, .40), (.72, .50), (.62, .40), (.50, .32))):   # crest: tallest in the middle
        for y in (-.07, .07) if k in (1, 2, 3) else (0.0,):
            tuft(b, V((x, y, 1.50)), V((-.30, y * 2.2, 1.0)), ln, .07, 'mane3')
    for r_ in range(4):                                                  # chest: down-pointing tufts in a V
        W = .26 * (1 - r_ / 4.0)
        nr = max(1, int(2 * W / .09) + 1)
        for i in range(nr):
            y = 0.0 if nr == 1 else -W + 2 * W * i / (nr - 1.0)
            tuft(b, V((1.10 - .09 * r_ - .5 * y * y, y, .98 - .06 * r_)), V((.15, y * .5, -1)), .26 + .08 * _h(i + r_ * 7), .07, ('mane2', 'mane3', 'mane1')[(i + r_) % 3])


def mane_lion(b):
    """Stage 3 mane (user 2026-11-24: mane back, the flame replacement is gone): mane() of v150 fitted onto the current head."""
    from mathutils import Matrix
    n0 = len(b.objs)
    if LION_NEW:
        mane_shaggy(b)
        return
    if MANE_STYLE == 'soft':
        mane_soft(b)
        return
    if MANE_STYLE == 'strands':
        mane_strands(b)
        return
    mane(b)
    bpy.context.view_layer.update()
    M = Matrix.Translation(V(MANE_TO)) @ Matrix.Diagonal((*MANE_S, 1.0)) @ Matrix.Translation(-V(MANE_FROM))
    for o in b.objs[n0:]:
        o.matrix_world = M @ o.matrix_world
        o['grp'] = 'mane'                                 # own rig part (rides on the torso; the head turns inside it)


LYNX_BACK = [(-.56, .62), (-.58, .74), (-.52, .80), (-.48, .86), (-.50, .96), (-.44, 1.00), (-.40, .94), (-.34, .88), (-.27, .90), (-.20, .92), (-.14, .96),
             (-.12, 1.04), (-.16, 1.11), (-.08, 1.07), (-.02, 1.00), (.04, .96), (.10, .97), (.16, .92), (.22, .86), (.22, .80), (.10, .74),
             (-.10, .70), (-.30, .66), (-.48, .60)]      # same outline as the lynx back flame (stage 2)


def tongue_outline(x0, z0, h, w, lean, wob=1.0, n=9):
    """One natural flame tongue as a closed (x, z) outline: wide root, S-curved centre line bending back, hooked fine tip."""
    L, R = [], []
    for i in range(n + 1):
        t = i / float(n)
        cx = x0 + lean * t * t + wob * w * .55 * math.sin(t * 2.6) * (1 - t * .3) + lean * .5 * max(0.0, t - .78) * 4 * (t - .78)
        hw = w * (math.sin(math.pi * (.12 + .88 * t)) ** .9) * (1 - t) ** .30 + .004
        L.append((cx - hw * (1.1 if wob > 0 else .9), z0 + h * t))
        R.append((cx + hw * (.9 if wob > 0 else 1.1), z0 + h * t))
    return L + R[::-1][1:]


def lion_back_flame(b):
    """Stage 3 (user 2026-11-24): flames instead of a mane, 'a bit more natural': many separate tongues (different heights, S-curves,
    fine hooked tips, a few small licks) along back and neck, same colours as the lynx back flame, in two staggered rows."""
    VL = ((1.0, 1.0, 'vio3'), (.80, 1.25, 'vio'), (.52, 1.5, 'vio2'), (.26, 1.8, 'glow'))
    TOP = [(-.80, 1.00), (-.56, 1.13), (-.30, 1.10), (0.0, 1.09), (.20, 1.14), (.40, 1.23), (.60, 1.29), (.76, 1.33)]   # back line (pre-LIFT)

    def topz(x):
        for (x0, z0), (x1, z1) in zip(TOP, TOP[1:]):
            if x <= x1:
                return z0 + (z1 - z0) * max(0.0, (x - x0) / (x1 - x0))
        return TOP[-1][1]
    ol = band_outline(-.70, .48, topz, 1.0, seed=0)                                  # main band: one sheet along the spine
    band_layers(b, ol, topz, 0.0, .04, VL[:3], .08)
    from mathutils import Matrix
    for yy, sh, sd in ((.12, .04, 5), (-.12, -.03, 9)):                             # side licks over shoulders/flanks, rolled outward
        n0 = len(b.objs)                                                            # (they follow the round back in the front/back view)
        ol = band_outline(-.55 + sh, .45 + sh, topz, .62, seed=sd, base=.02, depth=.12)
        band_layers(b, ol, topz, yy, .03, VL[:2], .12)
        piv = V((0, yy, topz(0.0) - .06))
        M = Matrix.Translation(piv) @ Matrix.Rotation(-.30 if yy > 0 else .30, 4, "X") @ Matrix.Translation(-piv)
        for o in b.objs[n0:]:
            o.matrix_world = M @ o.matrix_world


def band_layers(b, ol, topz, y, th, layers, depth):
    """Nested colour layers of a flame band, each shrunk towards the BACK LINE (not towards one centre point: on a long low
    band that gave a flat light stripe), so every tongue keeps its root and gets its own light core near the tip."""
    for k, tk, mat in layers:
        pts = [(x, topz(x) - depth + (z - topz(x) + depth) * (.35 + .65 * k) + (1 - k) * depth * 1.1) for x, z in ol]
        poly_flame(b, pts, y, th, (0.0, 0.0), 0.0, layers=((1.0, tk, mat),))


def band_outline(xr, xf, topz, kh=1.0, seed=0, base=.05, depth=.08):
    """Lynx-style flame band hugging the back line: a low continuous base with wide-rooted tongues (big and small alternating,
    tallest over the withers) whose tips hook backwards. Returns a closed (x, z) outline."""
    n = 6
    span = (xf - xr) / n
    top = []
    for i in range(n):
        xa = xr + span * i
        xc = xa + span / 2
        r = _h(i * 7 + seed + 1)
        peak = max(.35, 1.0 - abs(xc - .05) * .75) * (.6 if xc > .35 else 1.0)                       # withers tallest, rump and neck lower
        h = ((.13 + .12 * r) * peak * (1.0 if i % 2 else .58) + .04) * kh
        lean = -(.24 + .12 * r) * (h / .25)
        for k in range(11):
            u = -1 + 2 * k / 10.0
            if i > 0 and k == 0:
                continue
            f = math.cos(math.pi / 2 * u) ** 1.4 * (1 - .25 * abs(u))
            zb = base * kh + h * f
            x = xc + u * span / 2 + lean * f ** 2
            top.append((x, topz(x - lean * f ** 2) + zb))
    bot = []
    for k in range(13):
        x = xf - (xf - xr) * k / 12.0
        bot.append((x, topz(x) - depth))
    return top + bot


def mane_flames(b):
    """Stage 3 (user 2026-11-24): instead of a mane, tongues of flame in the mane's violet round the neck, withers, head sides and chest."""
    b.grp = 'head'
    MM = ('mane1', 'mane2', 'mane3', 'vio3')

    def tongue(x, y, z, h, w, lean=-.20, yaw=0.0, down=False, s=1.0):
        sg = -1 if down else 1
        sp = [(x, z), (x + lean * .05 - .03 * s, z + sg * h * .30), (x + lean * .45 + .05 * s, z + sg * h * .62), (x + lean * 1.1, z + sg * h * .86), (x + lean * 1.5, z + sg * h)]
        flame(b, sp, w, y=y, ry=.05, tip=.8, yaw=yaw, nl=4, mats=MM)
    for i, x in enumerate((.80, .64, .48, .32)):                    # rows over neck and withers, leaning back, staggered
        zs = (1.40, 1.36, 1.34, 1.26)[i]
        for j, y in enumerate((-.22, -.07, .08, .22)):
            r = _h(i * 7 + j * 3)
            yy = y + (.04 if i % 2 else -.03)
            tongue(x + .03 * (j % 2), yy, zs - 1.4 * yy * yy, .38 + .26 * r, .11 + .03 * _h(i + j * 2), lean=-.20 - .14 * r, yaw=(r - .5) * .5, s=1 if j % 2 else -1)
    for sg in (-1, 1):                                              # halo at the head sides (visible from the front)
        for k, (x, y, z, h) in enumerate(((1.00, .34, 1.28, .46), (.88, .42, 1.18, .42), (.78, .48, 1.06, .36))):
            tongue(x, sg * y, z, h, .11, lean=-.05, yaw=1.45, s=sg)
    for j, y in enumerate((-.22, -.11, 0.0, .11, .22)):             # chest drape: tongues hanging down the front
        tongue(.82, y, 1.14 - abs(y) * .5, .40 - abs(y) * .5, .10, lean=.10, yaw=1.45, down=True)
    for y, h in ((0.0, .46), (-.12, .34), (.12, .34)):             # three crest tongues over the crown, centre tallest
        tongue(.92, y, 1.58, h, .09, lean=-.12, s=1 if y >= 0 else -1)


def mane_v51(b):
    """Mane (sheet): ONE closed, rounded mass over neck and withers - a smooth core with a domed rear end - covered by overlapping
    clumps (flow-elongated blobs) in blocky dark/mid/light patches (the sheet's back view is exactly such a patchwork dome),
    a ragged trailing edge of pointed plates at the rear/lower boundary, a crest of three spikes over the crown and a shingled V
    on the chest. Wider than the head at the front (halo)."""
    if NO_MANE or not MANE_ON:
        return
    n0 = len(b.objs)
    b.grp = 'head'
    spine = [V(p) for p in ((.50, 0, 1.31), (.30, 0, 1.25), (.08, 0, 1.14), (-.12, 0, 1.06))]
    Ry = (.36, .38, .32, .22)
    Rz = (.30, .32, .26, .17)

    def at(t):
        u = min(2.999, t * 3)
        i = int(u)
        f = u - i
        return spine[i].lerp(spine[i + 1], f), (spine[i + 1] - spine[i]).normalized(), Ry[i] + (Ry[i + 1] - Ry[i]) * f, Rz[i] + (Rz[i + 1] - Rz[i]) * f
    for t in (0.0, .2, .4, .6, .8, 1.0):                                  # smooth core, full size
        c, _, ry, rz = at(t)
        SE(b, c.x, 0, c.z, .15, ry * .96, rz * .96, 'mane2', e=.85)
    c, T, ry, rz = at(1.0)
    SE(b, c.x - .05, 0, c.z - .01, .14, ry * .92, rz * .92, 'mane1', e=.9)  # domed rear cap
    tones = ('mane2', 'mane2', 'mane3', 'mane2', 'mane1', 'mane3', 'mane2', 'mane3')
    J = 7
    for j in range(J + 1):
        t = j / float(J)
        c, T, ry, rz = at(t)
        n = int(10 - 3 * t)
        for i in range(n):
            th = math.radians(-35 + 250 * (i + .5 * (j % 2)) / (n - 1.0))
            cy, sz = math.cos(th), math.sin(th)
            h1 = math.sin(i * 2.3 + j * 3.1) * .5 + .5
            h2 = math.sin(i * 5.7 + j * 1.3) * .5 + .5
            P = c + V((0, ry * cy * (1.0 + .22 * h1 * (1 - t * .5) - .06 * h2), rz * sz * (1.0 + .22 * h1 * (1 - t * .5) - .06 * h2)))
            circ = 2 * math.pi * (ry + rz) / 2 * (250 / 360.0)
            wy = circ / n * .62                                      # clump half width around
            L = (.20 + .05 * h1) * (1 + .6 * t) * (1.2 if j < 2 else 1.0)                      # half length along the flow
            hsh = ((i // 3) * 5 + (j // 2) * 3) % 8
            tone = tones[hsh]
            if sz > .5:
                tone = ('mane3', 'mane2', 'mane3')[hsh % 3]          # light on top
            elif sz < .1:
                tone = ('mane2', 'mane1', 'mane2')[hsh % 3]          # a bit darker at the low sides
            # blob elongated along the flow (x), flattened along the surface normal; tilted so it lies on the surface
            nrm = V((0, rz * cy, ry * sz)).normalized()
            eul = (math.atan2(nrm.y, nrm.z) * 0 + (0 if abs(sz) < .01 else 0), 0, 0)
            SE(b, P.x, P.y, P.z, L, wy, .065 + .02 * h1, tone, e=.55, rot=(th - math.pi / 2, 0, 0))             # boxy patch, like the sheet's blocky clumps
    for sg in (-1, 1):                                                    # ragged trailing edge: pointed plates at the rear/lower boundary
        pass
    rng = [(math.sin(k * 12.9898) * 43758.5453) % 1 for k in range(60)]
    for k in range(8):                                                   # windswept crest: ragged tongues pointing back and up along the top
        t = k / 7.0
        c, T, ry, rz = at(t * .85)
        y = ((k * 0.37) % 1 - .5) * ry * (.9 if k < 8 else .5)
        P = c + V((0, y, rz * math.sqrt(max(0.0, 1 - (y / ry) ** 2)) * .98))
        d = V((-.85, y * .3, .45 + .25 * (1 - t))).normalized()
        g.tri_feather(b, P, d, V((0, 1, 0)), .20 + .16 * ((k * .618) % 1) + .10 * (1 - t), .06, .03, ('mane3', 'mane2', 'mane3')[k % 3])
    for k, (y, ln) in enumerate(((0.0, .30), (-.12, .22), (.12, .22))):      # three crest spikes over the crown, centre tallest
        d = V((-.40, y * .8, 1.0)).normalized()
        g.tri_feather(b, V((.46, y, 1.50)), d, V((1, 0, 0)), ln, .075, .04, 'mane3')
    n_v = len(b.objs)
    rows = 5                                                                # chest drape: big shingled V, ragged, tips down
    for r_ in range(rows):
        zz = 1.12 - r_ * .075
        W = .36 * max(0.0, (zz - .66) / .46)
        nr = max(1, int(2 * W / .15) + 1)
        xs = .38 + .34 * math.sqrt(max(.05, 1 - ((zz - .88) / .40) ** 2)) + .02
        for i in range(nr):
            y = 0.0 if nr == 1 else -W + 2 * W * i / (nr - 1.0)
            h = (math.sin(i * 4.1 + r_ * 2.3) * .5 + .5)
            tone = ('mane3', 'mane2', 'mane3', 'mane3', 'mane2')[(i + r_) % 5]
            g.tri_feather(b, V((xs, y, zz)), V((.22, y * .35, -1)).normalized(), V((0, 1, 0)), .22 + .10 * h, .10, .035, tone)
    # user: "sie ist noch zu gross" -> shrink the whole mane about its attachment behind the head
    from mathutils import Matrix
    bpy.context.view_layer.update()
    piv = V(MANE_PIVOT)
    S = Matrix.Translation(piv) @ Matrix.Diagonal((MANE_K[0], MANE_K[1], MANE_K[2], 1.0)) @ Matrix.Translation(-piv)
    for o in b.objs[n0:n_v]:                                  # (the chest V keeps its full size)
        o.matrix_world = S @ o.matrix_world


def leg_h(b, sg, top, hock, ank, y, r, s, bulge, lick=True, knee=None):
    """Cat hind leg: big thigh, shin angled back to the hock, then the paw forward (sheet side view)."""
    b.grp = 'legh_' + ('p' if sg > 0 else 'n')
    b.E(bulge[0], sg * y, bulge[1], bulge[2], bulge[3], bulge[4], 'fur')
    if knee:                                            # hip -> knee (forward) -> hock (back): the cat Z-leg
        b.L((top[0], sg * y, top[1]), (knee[0], sg * y, knee[1]), r * 1.15, r * .95, "fur", seg=8)
        b.L((knee[0], sg * y, knee[1]), (hock[0], sg * y, hock[1]), r * .95, r * .80, "fur", seg=8)
        b.E(knee[0], sg * y, knee[1], r * 1.0, r * .95, r * 1.0, "fur")
    else:
        b.L((top[0], sg * y, top[1]), (hock[0], sg * y, hock[1]), r, r * .80, "fur", seg=8)
    b.L((hock[0], sg * y, hock[1]), (ank, sg * y, .06 * s), r * .80, r * .72, 'fur', seg=8)
    if lick:                                                                       # one clean flame tongue rising behind the heel to the hock
        t = min(s, 1.5)
        flick(b, ank - .03, sg * (y + r * .25), .10 * s, (hock[1] - .10 * s) * .85, .040 * t, lean=-.09 * t, yaw=-sg * .3)   # up the back of the shin
        flick(b, ank + .01, sg * (y + r * .25), .10 * s, .10 * t, .035 * t, lean=-.05 * t, wob=-1.0, yaw=-sg * .3)
    paw(b, ank, sg * y, s, False)


FORM = int(os.environ.get('LION_FORM', '2'))      # 2026-11-30: five stage-3 concepts for the mockup (1 halo, 2 flame mane, 3 crystal crown, 4 long streaming strands, 5 fluffy puffs)
HC = (1.08, 1.25)                                  # head centre (x, z), pre-lift


def _tang(d):
    return V((0, -d.z, d.y)).normalized()


def mane_halo(b):
    """1: a full ring of big rounded locks framing the FACE (two staggered rings), dark core behind, bib of locks under the chin."""
    b.grp = 'mane'
    SE(b, HC[0] - .22, 0, HC[1] - .02, .26, .38, .38, 'mane1', e=.9)
    SE(b, .84, 0, 1.00, .30, .36, .30, 'mane1', e=.9)
    for ring, (rad, ln, w, n, tones) in enumerate(((.30, .34, .115, 16, ('mane2', 'mane3')), (.46, .30, .13, 20, ('mane1', 'mane2')))):
        for i in range(n):
            th = 2 * math.pi * (i + .5 * ring) / n
            s, c = math.sin(th), math.cos(th)
            if c < -.55 and ring == 0:
                continue
            h1 = _h(ring * 40 + i)
            P = V((HC[0] - .16 - .10 * ring, rad * s * 1.12, HC[1] + rad * c))
            d = V((-.35 - .2 * ring, s * .95, c * .95)).normalized()
            lock(b, P, d, _tang(d), ln * (.85 + .35 * h1), w, .055, tones[i % 2], e=.8)
    for r_ in range(5):
        W = .30 * (1 - r_ / 6.0)
        nr = max(1, int(2 * W / .11) + 1)
        for i in range(nr):
            y = 0.0 if nr == 1 else -W + 2 * W * i / (nr - 1.0)
            lock(b, V((1.04 - .08 * r_, y, .98 - .05 * r_)), V((.2, y * .4, -1)), V((0, 1, 0)), .30, .08, .05, ('mane2', 'mane3', 'mane1')[(i + r_) % 3])


def jag(ol, amp, seed=0):
    """Ragged flame edge: push the outline points alternately out / in (sawtooth), stronger towards the tip, so the tongue gets
    little hooked side licks instead of a smooth leaf edge."""
    n = len(ol)
    cx = sum(p[0] for p in ol) / n
    zs = [p[1] for p in ol]
    z0, z1 = min(zs), max(zs)
    out = []
    for i, (x, z) in enumerate(ol):
        t = (z - z0) / max(1e-6, z1 - z0)
        if i == 0 or t > .97:
            out.append((x, z))
            continue
        a = amp * (.35 + .9 * t) * (.6 + .8 * _h(seed * 13 + i))
        s = 1.0 if i % 2 == 0 else -.55
        dx = x - cx
        side = 1.0 if dx >= 0 else -1.0
        out.append((x + side * a * s * .9, z + a * (.9 if i % 2 == 0 else -.3) * .7 + (a * .8 if (i % 4 == 0) else 0)))
    return out


def mane_flame(b):
    """2 (v2, more flames): no hair - a dense mane of broad S-curved flame tongues, 5 staggered rows across the neck, shoulders and back,
    tall at the head and shrinking towards the rump, big cheek flames and a flame beard on the chest."""
    b.grp = 'mane'
    SE(b, .72, 0, 1.16, .32, .28, .24, 'fur', e=.9)
    VL = ((1.0, 1.0, 'vio3'), (.80, 1.25, 'vio'), (.52, 1.5, 'vio2'), (.26, 1.8, 'glow'))
    k = 0
    xs = (1.00, .90, .80, .70, .60, .50, .40, .30, .20, .10, 0.0, -.12, -.24)
    for xi, x0 in enumerate(xs):
        z0 = 1.44 - .15 * max(0.0, (.9 - x0)) * 1.0 - (.08 if x0 < .3 else 0)
        base_h = max(.30, .62 - .030 * xi)
        for y, yaw, sc in ((0.0, 0.0, 1.0), (.13, .30, .82), (-.13, -.30, .82), (.26, .60, .60), (-.26, -.60, .60)):
            if y == 0 and xi < 4:
                continue                                        # no single centre spike at the head end (front/back view)
            if xi % 2 == 1 and abs(y) > .2:
                continue
            h1 = _h(k * 3 + xi)
            hh = base_h * sc * (.75 + .5 * h1)
            yaw = yaw + (h1 - .5) * .7                        # no straight rows: every tongue is turned a little differently
            zz = z0 - .10 - .07 * (abs(y) / .13)
            ol = tongue_outline(x0 - .03 * (abs(y) > .1), zz, hh, .20 * (.9 + .25 * h1) * (1.0 if y == 0 else .85), -.80 * hh, wob=(1.7 if k % 2 == 0 else -1.7), n=16)
            ol = jag(ol, .045 * (.7 + hh), k)
            cx = sum(p[0] for p in ol) / len(ol)
            cz = sum(p[1] for p in ol) / len(ol)
            poly_flame(b, ol, y, .045, (cx, cz), x0, yaw=yaw, layers=VL)
            k += 1
    for sg in (-1, 1):                                      # big cheek flames + a lower pair swept back beside the jaw
        for dz, hh, ww, yy in ((-.18, .62, .13, .34), (-.40, .46, .11, .30)):
            ol = jag(tongue_outline(HC[0] - .04, HC[1] + dz, hh, ww, -.34, wob=sg, n=14), .04, dz * 10)
            poly_flame(b, ol, sg * yy, .04, (HC[0] - .12, HC[1] + dz + hh * .4), HC[0] - .04, yaw=sg * .55, layers=VL)
    for i in range(5):                                      # flame beard down the chest (tongues pointing down/forward)
        y = -.16 + .08 * i
        ol = [(x, .98 - (z - .56)) for x, z in tongue_outline(1.02 - .04 * abs(y) * 4, .56, .42 - .05 * abs(i - 2), .08, .10, wob=1.0 if i % 2 else -1.0, n=8)]
        poly_flame(b, ol, y, .035, (1.02, .80), 1.02, yaw=0.0, layers=VL)


def mane_crystal(b):
    """3: a crown of faceted crystal shards radiating round the head + a ridge of shards down the spine."""
    b.grp = 'mane'
    SE(b, HC[0] - .22, 0, HC[1] - .04, .24, .34, .34, 'fur2', e=.9)
    SE(b, .70, 0, 1.12, .34, .28, .26, 'fur2', e=.9)

    def shard(P, d, ln, hw, m):
        d = V(d).normalized()
        eul = d.to_track_quat('Z', 'Y').to_euler()
        c = V(P) + d * ln * .5
        SE(b, c.x, c.y, c.z, hw, hw * .7, ln * .5, m, e=1.8, rot=eul)
    for ring, (rad, ln, hw, n, mats) in enumerate(((.26, .50, .085, 14, ('crystal', 'vio2')), (.34, .34, .07, 18, ('vio', 'mane3')))):
        for i in range(n):
            th = 2 * math.pi * (i + .5 * ring) / n
            s, c = math.sin(th), math.cos(th)
            if c < -.7:
                continue
            h1 = _h(ring * 23 + i * 3)
            P = V((HC[0] - .20 - .08 * ring, rad * s * 1.1, HC[1] + rad * c))
            shard(P, V((-.30, s, c)), ln * (.8 + .5 * h1), hw, mats[i % 2])
    for i in range(7):                                     # spine ridge, tallest at the withers
        x = .74 - .24 * i
        shard(V((x, 0, 1.28 - .045 * i)), V((-.35, 0, 1.0)), .42 * (1 - i / 9.0), .075, 'crystal' if i % 2 else 'vio2')
        for sg in (-1, 1):
            shard(V((x - .02, sg * .10, 1.22 - .05 * i)), V((-.35, sg * .5, 1.0)), .26 * (1 - i / 9.0), .06, 'vio')
    for sg in (-1, 1):                                     # two big shoulder shards
        shard(V((.52, sg * .30, 1.04)), V((-.15, sg * .55, 1.0)), .55, .10, 'crystal')


def mane_strands(b2):
    """4: very long wind-swept strands (hair, not tufts): bent ribbons of locks that stream far behind the neck and shoulders."""
    b = b2
    b.grp = 'mane'
    SE(b, .72, 0, 1.20, .34, .30, .30, 'mane1', e=.9)
    n = 26
    for i in range(n):
        th = math.radians(-150 + 300 * (i + .5) / n)
        s, c = math.sin(th), math.cos(th)
        if abs(s) < .45 and c > .1 and False:
            continue
        h1 = _h(i * 7 + 2)
        P = V((.98 - .12 * h1, .30 * s, 1.24 + .30 * c))
        d = V((-1.0, .35 * s, .35 * c + .05)).normalized()
        L = .85 + .55 * h1
        tone = ('mane3', 'mane2', 'mane1')[i % 3] if c > -.2 else 'mane1'
        for seg in range(4):                               # each strand sags a little more every segment (a flowing curve)
            lock(b, P, d, _tang(d) if abs(d.x) < .9 else V((0, 0, 1)), L * .26, .06 - .008 * seg, .035, tone, e=.8)
            P = P + d * L * .26
            d = (d + V((0, .08 * s, -.30 - .12 * seg))).normalized()
    for r_ in range(3):                                    # short fringe under the jaw
        for i in range(5):
            lock(b, V((1.08 - .08 * r_, -.18 + .09 * i, .98 - .06 * r_)), V((.1, 0, -1)), V((0, 1, 0)), .24, .06, .04, 'mane2')


def mane_puff(b):
    """5: cute and chunky - the mane is a cloud of round fluffy puffs (stacked spheres) round a big head."""
    b.grp = 'mane'
    SE(b, HC[0] - .24, 0, HC[1] - .04, .26, .40, .40, 'mane1', e=.95)
    SE(b, .90, 0, 1.00, .26, .34, .30, 'mane1', e=.95)
    for ring, (rad, rr, n, tones) in enumerate(((.34, .17, 11, ('mane2', 'mane3')), (.52, .20, 14, ('mane1', 'mane2')), (.20, .15, 7, ('mane3', 'mane2')))):
        for i in range(n):
            th = 2 * math.pi * (i + .5 * (ring % 2)) / n
            s, c = math.sin(th), math.cos(th)
            if ring == 0 and (abs(s) < .62 and c > 0 or c < -.4):
                continue
            h1 = _h(ring * 31 + i)
            x = HC[0] - .24 - .13 * ring - (.10 if ring == 2 else 0)
            SE(b, x, rad * s * 1.15 + (0 if ring else 0), HC[1] - .02 + rad * c, rr * (.9 + .25 * h1), rr * (.9 + .25 * h1), rr * (.9 + .25 * h1), tones[i % 2], e=1.0)
    for i in range(6):                                     # chest cloud
        SE(b, 1.02 - .04 * (i // 3), -.20 + .20 * (i % 3), .96 - .10 * (i // 3), .15, .15, .15, ('mane2', 'mane3', 'mane1')[i % 3], e=1.0)


MANES = {1: mane_halo, 2: mane_flame, 3: mane_crystal, 4: mane_strands, 5: mane_puff}
LIFT = .20
LYNX_BAND = False         # tried 2026-11-24 v179: the tongue band reads spiky on the small lynx; the traced sheet outline stays


def stage2(b):
    """Panther-lion side profile (sheet): withers high, back sloping down to a lower rump, tucked-up waist, head carried high
    on a thick neck, front legs straight, hind legs angled (thigh forward, hock back, paw forward), tail drooping to a low flame."""
    b.grp = 'body'
    SE(b, -.02, 0, .84, .76, .30, .34, 'fur', e=.85)              # long lean barrel with a tucked waist (panther)
    b.E(.40, 0, .90, .38, .34, .42, 'fur')                         # deep chest
    for sg in (-1, 1):                                              # shoulder blades: muscular bumps either side of the withers
        b.E(.50, sg * .19, 1.02, .23, .11, .21, 'fur')
    b.E(-.50, 0, .86, .32, .30, .34, 'fur')                        # rounded rump
    b.E(.52, 0, .84, .30, .25, .35, 'fur2')
    b.E(.76, 0, 1.08, .28, .23, .29, 'fur2')                       # neck: thick, carried low and forward
    for sg in (-1, 1):
        leg(b, sg, (.58, 0, .86), .64, .18, .165, 2.0, fl=True, bulge=(.57, .84, .16, .13, .16), mid=(.50, .54), wr=(.57, .24))
        leg_h(b, sg, (-.52, .84), (-.82, .42), -.62, .19, .145, 2.0, (-.52, .80, .24, .15, .24), knee=(-.40, .58))
    HK = 1.28 if FORM == 5 else 1.0
    if FORM == 5:
        b.E(.40, 0, .86, .44, .40, .46, "fur")                    # chunky belly
    if FORM == 2:
        b.E(.58, 0, .96, .34, .34, .40, "fur")                    # fuller chest + shoulders under the flame mane
        b.E(.02, 0, .86, .50, .33, .33, "fur")                    # deeper barrel
    if FORM == 1:
        b.E(.58, 0, .96, .36, .36, .42, "fur")                    # massive chest under the halo
    head_lion(b, (1.08, 0, 1.25), a=.48 * HK, w=.42 * HK, h=.33 * HK)
    b.grp = 'head'
    b.grp = 'body'                                        # shoulder crystals ride on the body
    (MANES[FORM] if FORM else mane_lion)(b)
    for sg in ((-1, 1) if FORM in (0, 1, 2, 4) else ()):          # shoulder crystals (sheet: big pale shards, up and outward, beside the head)
        for k, (d, ln, hw, off) in enumerate((((-.45, sg * .34, 1.0), .44, .09, (0, 0, 0)), ((-.25, sg * .46, .8), .22, .065, (.10, .02, -.14)))):
            p = V((.40 + off[0], sg * (.28 + off[1]), 1.02 + off[2]))       # root inside the chest (nothing floats)       # big shard + a small one below it (sheet)
            d = V(d).normalized()
            eul = d.to_track_quat('Z', 'Y').to_euler()
            c = p + d * ln * .45
            SE(b, c.x, c.y, c.z, hw, hw * .8, ln * .55, 'crystal', e=1.7, rot=eul)    # faceted, pointed both ends
            c2 = c + V((.02, sg * .03, .01))
            SE(b, c2.x, c2.y, c2.z, hw * .55, hw * .5, ln * .40, 'vio2', e=1.7, rot=eul)
    b.grp = 'body'
    if not NO_MANE:
        sparks(b, [(-1.60, .50, 1.50, .035, 1), (-1.76, .10, 1.10, .03, 1), (-1.20, .70, 1.62, .03, 0), (.20, .56, 1.66, .03, 1), (.90, -.50, 1.62, .03, 0), (-.30, -.62, 1.50, .028, 1), (.50, .60, .70, .024, 0)])
    tail(b, [(-.80, .86, .09), (-.94, .70, .082), (-1.10, .46, .072), (-1.26, .30, .064), (-1.40, .24, .058), (-1.52, .27, .05), (-1.60, .35, .045)], yend=-.10)   # tip curls up inside the flame (sheet)
    FY = -.14
    # ONE crescent flame growing out of the tail tip (sheet): broad at the base, sweeping back and up to a hooked point
    LION_FLAME = [(-1.98, 1.70), (-2.08, 1.56), (-2.06, 1.48), (-2.14, 1.36), (-2.15, 1.12), (-2.12, 1.02), (-2.19, .90), (-2.18, .70), (-2.16, .58), (-2.05, .45), (-1.84, .39), (-1.58, .37),
                  (-1.37, .41), (-1.36, .50), (-1.47, .53), (-1.58, .63), (-1.68, .80), (-1.75, 1.02), (-1.82, 1.26), (-1.90, 1.48)]   # sheet side crop, traced (serrated outer edge, hooked tip)
    if FORM == 2:
        LION_FLAME = jag(LION_FLAME, .05, 3)                    # ragged tail flame to match the ragged mane
    b.grp = 'tailf'
    TS = .95 if LION_NEW else 1.05                            # tail flame broader again (2026-11-24 v196: sheet crescent; scaled about its root)
    poly_flame(b, [(-1.37 + (x + 1.37) * TS * 1.15, .37 + (z - .37) * .92 * TS - LIFT) for x, z in LION_FLAME], FY, .06, (-1.37 + (-1.90 + 1.37) * TS * 1.15, .37 + (.80 - .37) * TS - LIFT), -1.37, yaw=.42, layers=((1.0, 1.0, 'vio3'), (.90, 1.4, 'vio'), (.74, 1.9, 'vio2'), (.48, 2.4, 'glow')))   # sheet: mostly light pink-violet, thin dark rim
    # second sheet of the same flame turned towards the back camera (sheet back view: a BROAD crescent on the right half);
    # from the side it is foreshortened behind the main sheet
    poly_flame(b, [(-1.37 + (x + 1.37) * TS * 1.10, .37 + (z - .37) * .80 * TS - LIFT) for x, z in LION_FLAME], FY - .12, .05, (-1.37 + (-1.90 + 1.37) * TS * .95, .37 + (.70 - .37) * TS - LIFT), -1.72, yaw=1.20, layers=((1.0, 1.0, 'vio3'), (.88, 1.4, 'vio'), (.70, 1.9, 'vio2'), (.44, 2.4, 'glow')))
    for o in b.objs:                                      # lift EVERYTHING (2026-11-25, see stage1): legs + leg flames rise with the body
        if True:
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
        me = ob.data                                      # gate (user 2026-11-25): no flame below the paws / the floor
        mw = ob.matrix_world
        zall = min((mw @ v.co).z for v in me.vertices)
        fl = [i for i, m in enumerate(me.materials) if m and m.name.startswith(('vio', 'glow'))]
        zfl = min(((mw @ me.vertices[p.vertices[0]].co).z for p in me.polygons if p.material_index in fl), default=9.0)
        print('ZMIN all %.4f  flames %.4f  (flames - floor %.4f)' % (zall, zfl, zfl - zall))
        for i in fl:
            print('  ZMIN mat', me.materials[i].name, round(min(((mw @ me.vertices[p.vertices[0]].co).z for p in me.polygons if p.material_index == i), default=9.0) - zall, 4))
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
        off = VIEWS[v] if v != 'q' else Vector((Q_XY[st][0], -Q_XY[st][1], Q_Z[st]))   # sheet 3/4 = front-RIGHT (-y): no mirroring, the asymmetric tail flame stays right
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
