"""Frost otter line (3 stages): grey river otter -> otter with ice crystals on spine/legs/tail -> armoured ice otter. From the user's voxel sheet (2026-12-08).

    blender --background --python tool/blender/otter.py -- --out docs/renders/monsters/otter_v1 [--stages 0,1,2] [--views front,q,side,back]

Axes: x forward (head), y sideways, z up. Eyes = phoenix recipe (owl.eyes). Stage 1 (code s0) = plain otter with white whiskers;
stage 2 = ice spikes along the spine, forehead spike, small leg crystals, crystal fan on the tail tip;
stage 3 = bluer, heavier, crystal crown + cheek spikes, crystal bracers on all four legs, big spine row, large tail fan.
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
JOINTS = {}
HEAD = None
CLAWS = []                                                # every claw (real curved mesh, not voxel)
CR = []                                                   # every crystal (for the live-ice anchors)
CSTYLE = os.environ.get('OTTER_CRYSTAL', 'glass')       # 'cluster' = hexagonal columns with pyramid tips, 'plate' = old flat plates/cones
REALCLAW = not os.environ.get('OTTER_VOXCLAW')
REALWHISK = not os.environ.get('OTTER_VOXWHISK')
G = CSTYLE == 'glass'                                      # glass mode = FEW, larger crystal groups
NOWHISK = bool(os.environ.get('OTTER_NOWHISK'))              # no voxel whiskers (live hair is drawn by the app)
NOICE = bool(os.environ.get('OTTER_NOICE'))               # body without crystals (live ice is drawn in the app)


GRAD = {'ice': ('ice3', 'ice', 'ice2'), 'ice2': ('ice', 'ice2', 'ice2'), 'ice3': ('ice3', 'ice3', 'ice')}


def col(b, base, d, ln, r, mat='ice'):
    """Crystal column: hexagonal prism (dark base -> cyan -> pale) with a pointed pyramid tip."""
    d = V(d).normalized()
    p = V(base)
    m = GRAD.get(mat, GRAD['ice'])
    pts = [p, p + d * ln * .34, p + d * ln * .66, p + d * ln]
    rr = [r, r, r * .95, r * .05]
    for i in range(3):
        b.L(tuple(pts[i]), tuple(pts[i + 1]), rr[i], rr[i + 1], m[i], seg=6)


def frost(b, base, r):
    """Frost crust where a crystal grows out of the fur: flat pale disc + a few rime lumps."""
    p = V(base)
    SE(b, p.x, p.y, p.z - r * .15, r * 1.9, r * 1.9, r * .42, 'frost', e=.7)
    for i in range(3):
        a = i * 2.1 + p.x * 40
        b.E(p.x + math.cos(a) * r * 1.5, p.y + math.sin(a) * r * 1.5, p.z + r * .05, r * .5, r * .5, r * .4, 'frost')


def spike(b, base, d, ln, r, mat='ice'):
    """Tapered crystal spike from `base` along direction d (length ln, base radius r)."""
    d = V(d).normalized()
    p = V(base)
    q = p + d * ln
    CR.append(dict(k='s', p=tuple(p), q=tuple(q), r=r, mat=mat))
    if NOICE:
        return
    if CSTYLE == 'glass':
        return
    if CSTYLE == 'cluster':
        col(b, p, d, ln, r * 1.6, mat)
        if ln > .18:                                                                               # a smaller companion leaning beside it = cluster
            sgn = 1 if int(abs(p.x) * 100) % 2 else -1
            col(b, p + V((0, sgn * r * 1.6, -r * .2)), d + V((0, sgn * .45, 0)), ln * .55, r * .75, mat)
            frost(b, p, r * 1.1)
        return
    b.L(tuple(p), tuple(q), r, r * .10, mat, seg=5)


def plate(b, base, d, ln, half, mat='ice', thick=.012, across=(1, 0, 0)):
    """Broad flat triangular crystal plate in the xz plane (as the sheet's fins)."""
    dd = V(d).normalized()
    ac = V(across).normalized()
    CR.append(dict(k='p', p=tuple(V(base)), q=tuple(V(base) + dd * ln), a=tuple(ac * half), mat=mat))
    if NOICE:
        return
    if CSTYLE == 'glass':
        return
    if CSTYLE == 'cluster':
        r = min(half * .60, .115)
        col(b, base, dd, ln, r, mat)
        if abs(V(base).y) < .01 and ln > .2:
            frost(b, base, r)
        return
    g.tri_feather(b, base, d, across, ln, half, thick, mat)


def _ice_material():
    m = bpy.data.materials.new('iceglass')
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.10, 0.36, 0.70, 1)
    cr.elements[1].position, cr.elements[1].color = 1.0, (0.94, 0.99, 1.0, 1)
    e = cr.elements.new(0.45)
    e.color = (0.45, 0.82, 0.97, 1)
    nt.links.new(ramp.outputs['Color'], bs.inputs['Base Color'])
    for nm, v in (('Transmission Weight', 0.92), ('Roughness', 0.10), ('IOR', 1.31), ('Emission Strength', 0.22)):
        if nm in bs.inputs:
            bs.inputs[nm].default_value = v
    if 'Emission Color' in bs.inputs:
        nt.links.new(ramp.outputs['Color'], bs.inputs['Emission Color'])
    nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])
    return m


def _hex_mesh(name, rr, flat=False, seed=0):
    """Unit-height hexagonal crystal (z 0..1): prism to 0.66, pointed pyramid tip (or flat top for chunky blocks)."""
    import bmesh
    rnd = [(math.sin(seed * 12.9 + i * 4.1) * .5 + .5) for i in range(6)]
    bm = bmesh.new()
    r0 = [bm.verts.new((math.cos(i * math.pi / 3 + .3 * seed) * rr * (.92 + .16 * rnd[i]), math.sin(i * math.pi / 3 + .3 * seed) * rr * (.92 + .16 * rnd[i]), 0)) for i in range(6)]
    zt = .55 if flat else .66
    r1 = [bm.verts.new((v.co.x * .97, v.co.y * .97, zt)) for v in r0]
    bm.faces.new(r0[::-1])
    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if flat:
        r2 = [bm.verts.new((v.co.x * .6, v.co.y * .6, 1.0)) for v in r1]
        for i in range(6):
            j = (i + 1) % 6
            bm.faces.new((r1[i], r1[j], r2[j], r2[i]))
        bm.faces.new(r2)
    else:
        ap = bm.verts.new((rr * .10, rr * .06, 1.0))
        for i in range(6):
            bm.faces.new((r1[i], r1[(i + 1) % 6], ap))
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def whisker_build():
    """Real hair-thin curved whiskers (smooth mesh tubes) from the recorded whisker list."""
    import bmesh
    mat = bpy.data.materials.new('whisker_mat')
    mat.use_nodes = True
    bs = mat.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (.96, .97, 1.0, 1)
    bs.inputs['Roughness'].default_value = .45
    sc = bpy.context.scene
    SEG, RING = 14, 5
    for n, it in enumerate([w for w in CR if w['k'] == 'w']):
        P0, P1, P2 = V(it['p']), V(it['c']), V(it['q'])
        bm = bmesh.new()
        rings = []
        for k in range(SEG + 1):
            u = k / SEG
            pt = (1 - u) ** 2 * P0 + 2 * (1 - u) * u * P1 + u * u * P2
            r = it['th'] * (1 - u) ** .8 + .0004
            ring = [bm.verts.new(pt + V((0, math.cos(2 * math.pi * j / RING) * r, math.sin(2 * math.pi * j / RING) * r))) for j in range(RING)]
            rings.append(ring)
        for k in range(SEG):
            for j in range(RING):
                bm.faces.new((rings[k][j], rings[k][(j + 1) % RING], rings[k + 1][(j + 1) % RING], rings[k + 1][j]))
        me = bpy.data.meshes.new('wh%d' % n)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new('wh%d' % n, me)
        sc.collection.objects.link(ob)
        ob.data.materials.append(mat)
        for pl in me.polygons:
            pl.use_smooth = True

def claw_build():
    """Real curved ivory claws (smooth mesh, not voxels) on every toe."""
    import bmesh
    mat = bpy.data.materials.new('claw_mat')
    mat.use_nodes = True
    bs = mat.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (.93, .88, .76, 1)
    bs.inputs['Roughness'].default_value = .32
    sc = bpy.context.scene
    for n, (x, y, z, s, sg, i) in enumerate(CLAWS):
        L, R0, SEG, RING = .036 * s, .0105 * s, 6, 8
        bm = bmesh.new()
        rings = []
        for k in range(SEG + 1):
            u = k / SEG
            cx, cz = L * u, -L * .30 * u * u                                                       # curves down toward the ground
            ang = math.atan2(-L * .60 * u, L)                                                      # tangent pitch
            r = R0 * (1 - u) ** .85 + .0008 * s
            ring = []
            for j in range(RING):
                a = 2 * math.pi * j / RING
                vy, vz = math.cos(a) * r * 1.15, math.sin(a) * r * .9
                ring.append(bm.verts.new((cx - math.sin(ang) * vz, vy + sg * 0, cz + math.cos(ang) * vz)))
            rings.append(ring)
        for k in range(SEG):
            for j in range(RING):
                bm.faces.new((rings[k][j], rings[k][(j + 1) % RING], rings[k + 1][(j + 1) % RING], rings[k + 1][j]))
        bm.faces.new(rings[0][::-1])
        me = bpy.data.meshes.new('claw%d' % n)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new('claw%d' % n, me)
        sc.collection.objects.link(ob)
        ob.data.materials.append(mat)
        ob.location = (x, y, z)
        ob.rotation_euler = (0, 0, -sg * i * .05)                                                  # side toes splay slightly
        for pl in me.polygons:
            pl.use_smooth = True

def glass_build():
    """Real 3D ice/glass crystals (NOT voxels) from the recorded crystal list."""
    mat = _ice_material()
    sc = bpy.context.scene
    for i, it in enumerate(CR):
        if it['k'] == 'w':
            continue
        if it['k'] == 'b':
            base, d, ln, rr, flat = V(it['p']), V((0, 0, 1)), .09, it['r'] * .9, True
            rad = rr / ln
        else:
            base = V(it['p'])
            tip = V(it['q'])
            d = tip - base
            ln = d.length
            if ln < .03:
                continue
            d = d / ln
            if it['k'] == 'p':
                rr = min(V(it['a']).length * .55, ln * .22)
            else:
                rr = max(it['r'] * 1.5, ln * .08)
            rad = rr / ln
            flat = False
        me = _hex_mesh('ic%d' % i, rad, flat, i)
        ob = bpy.data.objects.new('ic%d' % i, me)
        sc.collection.objects.link(ob)
        ob.data.materials.append(mat)
        ob.location = base
        ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        ob.scale = (ln, ln, ln)
        for pl in me.polygons:
            pl.use_smooth = False


def stage_cfg(st):
    # s overall, H body-centre height, bl/bw/bd body length/width/depth, hk head scale, tl tail length, nr neck radius
    return ({0: dict(s=.92, H=.37, bl=1.20, bw=1.30, bd=1.35, hk=2.35, tl=.50, nr=.95, nz=.20),
             1: dict(s=1.00, H=.39, bl=1.30, bw=1.25, bd=1.20, hk=2.25, tl=.66, nr=.95, nz=.21),
             2: dict(s=1.06, H=.43, bl=1.20, bw=1.40, bd=1.30, hk=2.30, tl=.70, nr=1.25, nz=.27)})[st]


def head(b, c, k, st):
    """Flat-topped skull, short broad muzzle with cream pad, small round ears, small dark eyes, whiskers."""
    b.grp = 'head'
    E = b.E
    x, y, z = c
    SE(b, x - .010 * k, 0, z + .004 * k, .102 * k, .106 * k, .086 * k, 'head', e=1.0, ez=.9)          # smooth rounded skull
    SE(b, x + .075 * k, 0, z - .028 * k, .072 * k, .062 * k, .048 * k, 'head', e=.9)               # snout
    SE(b, x + .040 * k, 0, z + .000 * k, .075 * k, .088 * k, .060 * k, 'mask', e=.9)               # light face mask (eyes + muzzle area)
    for sg in (-1, 1):
        SE(b, x + .020 * k, sg * .070 * k, z - .045 * k, .062 * k, .040 * k, .036 * k, 'cheek', e=.85)      # light cheek
    SE(b, x + .108 * k, 0, z - .040 * k, .052 * k, .052 * k, .038 * k, 'muzzle', e=.85)           # cream muzzle pad
    SE(b, x + .068 * k, 0, z - .076 * k, .056 * k, .056 * k, .024 * k, 'muzzle', e=.8)            # chin
    E(x + .156 * k, 0, z - .008 * k, .019 * k, .031 * k, .020 * k, 'nose')
    for sg in (-1, 1):
        b.grp = 'ear_' + ('p' if sg > 0 else 'n')
        E(x - .036 * k, sg * .080 * k, z + .074 * k, .032 * k, .030 * k, .038 * k, 'head', (0, 0, 0))
        E(x - .026 * k, sg * .080 * k, z + .074 * k, .016 * k, .018 * k, .024 * k, 'cheek', (0, 0, 0))
    b.grp = 'head'
    b.grp = 'head'
    ow.eyes(b, (x + .088 * k, .056 * k, z + .014 * k), .44 * k, wy=.10, tilt=.0, bk=0, bz=0, patch=True, pk=.9)      # phoenix eye recipe (standard)
    # whiskers: thin white lines from the muzzle sides (stage 1 full, later fewer)
    n = 3 if st == 0 else 2
    for sg in (-1, 1):
        for i in range(n):
            a = (i - (n - 1) / 2)
            R0 = (x + .118 * k, sg * .050 * k, z - .026 * k + a * .008 * k)
            C0 = (x + .150 * k, sg * .130 * k, z - .014 * k + a * .020 * k)                       # hair bulges forward/up ...
            T0 = (x + .104 * k, sg * (.240 + .014 * abs(a)) * k, z - .058 * k + a * .034 * k)     # ... and droops at the tip
            wk = (.45, .68, .80)[st]                                                               # whisker length per stage (user: s1 much shorter, s2 a bit, s3 slightly)
            C0 = tuple(R0[m] + (C0[m] - R0[m]) * wk for m in range(3))
            T0 = tuple(R0[m] + (T0[m] - R0[m]) * wk for m in range(3))
            CR.append(dict(k='w', p=R0, c=C0, q=T0, mat='whisker', th=(.0026, .0031, .0036)[st]))                               # LIVE whisker (real hair, drawn by the app)
            if not (NOICE or NOWHISK) and not REALWHISK:                                           # stiff voxel stand-in (only with OTTER_VOXWHISK)
                b.L(R0, (x + .112 * k, sg * (.150 + .008 * abs(a)) * k, z - .026 * k + a * .028 * k), .011 * k, .005 * k, 'whisker', seg=4)
    b.grp = 'ice'
    if st == 1 and not G:                                                                                    # forehead spike
        spike(b, (x - .010 * k, 0, z + .085 * k), (-.30, 0, 1), .130 * k, .026 * k)
    if st == 2:                                                                                    # crown + cheek spikes
        for i, (sy, ang, ln, hf) in enumerate(((0, 0, .17, .055), (1, .45, .15, .050), (-1, .45, .15, .050), (1, .95, .12, .045), (-1, .95, .12, .045),
                                                (1, 1.35, .09, .040), (-1, 1.35, .09, .040))):      # crown of broad blades fanning out (yz plane)
            if G:                                                                                  # glass: no crown on the neck/head (user)
                continue
            plate(b, (x - .030 * k, sy * .03 * k, z + .072 * k), (-.30, sy * math.sin(ang), math.cos(ang)), ln * k * (1.3 if G else 1.0), hf * k,
                  'ice' if i % 2 == 0 else 'ice2', .014 * k, across=(0, 1, 0) if sy or True else (1, 0, 0))
        for sg in (-1, 1):
            if G:                                                                                  # glass: no cheek crystals (user)
                continue
            spike(b, (x - .020 * k, sg * .118 * k, z - .010 * k), (-.65, sg * 1.0, .20), .150 * k, .026 * k, 'ice')
            if not G:
                spike(b, (x - .005 * k, sg * .122 * k, z - .060 * k), (-.45, sg * 1.0, -.10), .110 * k, .022 * k, 'ice2')
    b.grp = 'head'


def body(b, c, st):
    s, H = c['s'], c['H']
    sx, sy, sz = s * c['bl'], s * c['bw'], s * c['bd']
    b.grp = 'body'
    zb = H * s
    SE(b, 0, 0, zb, .30 * sx, .15 * sy, .135 * sz, 'fur', e=.8)
    SE(b, .17 * sx, 0, zb + .06 * s, .17 * sx, .19 * sy, .190 * sz, 'fur', e=.85)                 # chest
    SE(b, -.20 * sx, 0, zb - .02 * s, .16 * sx, .15 * sy, .130 * sz, 'fur', e=.85)                          # hips
    SE(b, .03 * sx, 0, zb - .09 * sz, .27 * sx, .135 * sy, .105 * sz, 'belly', e=.85)              # rounder light belly
    for sg in (-1, 1):                                                                             # strong haunches
        SE(b, -.22 * sx, sg * .10 * sy, zb - .02 * sz, .13 * sx, .075 * sy, .15 * sz, 'fur', e=.85)
        SE(b, .17 * sx, sg * .12 * sy, zb + .01 * sz, .10 * sx, .09 * sy, .16 * sz, 'fur', e=.85)  # shoulders
    SE(b, .02 * sx, 0, zb + .035 * sz, .30 * sx, .125 * sy, .115 * sz, 'back', e=.85)              # darker back saddle
    SE(b, -.26 * sx, 0, zb + .02 * sz, .13 * sx, .12 * sy, .12 * sz, 'back', e=.85)
    SE(b, .22 * sx, 0, zb - .01 * s, .12 * sx, .16 * sy, .160 * sz, 'belly', e=.85)              # light chest bib


def tail(b, c, st):
    s, H = c['s'], c['H']
    zb = H * s
    sx = s * c['bl']
    b.grp = 'tail'
    L = c['tl'] * s
    N = 10
    pz = []
    for i in range(N + 1):                                                                         # smooth thick paddle tail: broad, tapering, dips to the ground, tip lifts
        u = i / N
        x = -.33 * sx - 1.05 * L * u
        zf = 1.0 - .80 * math.sin(min(1.0, u * 1.25) * math.pi / 2) ** 1.4 + (.20 * max(0.0, u - .72) / .28)
        z = max(zb * zf, .04 * s)
        ry = (.150 * (1 - u) ** .85 + .030) * s * c['bw'] ** .5
        SE(b, x, 0, z, 1.05 * L / N * 1.25, ry, ry * .78, 'fur2' if u > .45 else 'fur', e=.9)
        pz.append((x, 0, z))
    tip = V(pz[-1])
    b.grp = 'ice'
    if G and st == 0:                                                                              # stage 1 (glass): one very small crystal at the tail end
        plate(b, tip - V((.01 * s, 0, 0)), (-.75, 0, 1), .13 * s, .042 * s, 'ice', .016 * s)
    if st == 1:                                                                                    # small crystal fan on the tail tip + a few on top
        for i, a in enumerate((-.9, -.45, 0, .45, .9)):
            if G and i in (1, 3):
                continue
            spike(b, tip - V((.04 * s, 0, 0)), (-1, a, .18 + .10 * (i % 2)), .20 * s, .030 * s, 'ice2' if i == 2 else 'ice')
        for i in (1, 2, 3):
            if G and i != 2:
                continue
            p = V(pz[i])
            spike(b, p + V((0, 0, .04 * s)), (-.35, 0, 1), .09 * s, .024 * s)
    if st == 2:                                                                                    # big flowing fan + row on top
        for i, a in enumerate((-1.2, -.85, -.5, -.17, .17, .5, .85, 1.2)):                       # broad swept blades, curling up
            if G and i % 2 == 1:
                continue
            d = V((-1, a, .42 + .30 * (1 - abs(a) / 1.2)))
            across = d.cross(V((0, 0, 1)))
            if across.length < .05:
                across = V((0, 1, 0))
            plate(b, tip - V((.06 * s, 0, 0)), d, (.60 - .10 * abs(a)) * s, .075 * s, 'ice2' if i % 2 else 'ice', .022 * s, across=tuple(across))
        if G:                                                                                      # comb continues along the tail: tiny crystals, shrinking toward the tip
            for i, (hh, yo, lean, m) in enumerate(((.15, .006, -.9, 'ice'), (.11, -.005, -1.0, 'ice3'), (.13, .005, -1.1, 'ice2'), (.08, -.004, -1.2, 'ice'),
                                                   (.095, .004, -1.3, 'ice3'), (.055, -.003, -1.4, 'ice'), (.045, .003, -1.5, 'ice2'))):
                p = V(pz[i])
                ry = (.150 * (1 - i / N) ** .85 + .030) * s * c['bw'] ** .5
                plate(b, p + V((0, yo * s, ry * .70)), (lean, 0, 1), hh * s, .026 * s * (.7 + 4 * hh), m, .012 * s)
        else:
            for i in (1, 2, 3):
                p = V(pz[i])
                spike(b, p + V((0, 0, .05 * s)), (-.30, 0, 1), .15 * s, .032 * s, 'ice')
    JOINTS['tail'] = (-.33 * sx, 0, zb)
    b.grp = 'body'


def leg(b, sg, top, ank, hx, s, st, hind=False, fy=None):
    side = 'p' if sg > 0 else 'n'
    pre = 'h' if hind else 'f'
    t, a = [(p[0], sg * p[1], p[2]) for p in (top, ank)]
    b.grp = 'leg%s_%s' % (pre, side)
    b.L(t, a, (.092 if hind else .082) * s, .062 * s, 'fur2' if st > 0 else 'fur', seg=8)
    b.E(hx, sg * (fy or top[1]), .030 * s, (.088 if hind else .074) * s, .060 * s, .034 * s, 'paw')               # paw
    for i in (-1, 0, 1):                                                                           # toe tips = real claws (mesh, built after voxelise)
        CLAWS.append((hx + (.060 if hind else .050) * s + .006 * s, sg * (fy or top[1]) + i * .028 * s, .022 * s, s, sg, i))
        if not REALCLAW:
          b.E(hx + (.060 if hind else .050) * s, sg * (fy or top[1]) + i * .028 * s, .020 * s, .020 * s, .018 * s, .016 * s, 'claw')
    if G:                                                                                          # glass mode: NO crystals on legs/feet (user)
        b.grp = 'body'
        return
    b.grp = 'ice'
    if st == 1:
        spike(b, (t[0] - .02 * s, t[1] + sg * .03 * s, ank[2] + .08 * s), (-.55, sg * .45, .55), .26 * s, .050 * s)
        if not G:
            spike(b, (t[0] - .01 * s, t[1] + sg * .035 * s, ank[2] + .15 * s), (-.40, sg * .55, .75), .20 * s, .042 * s, 'ice2')
    if st == 2:                                                                                    # crystal bracer + spikes
        zc = ank[2] + .075 * s
        for j, zz in enumerate((zc - .035 * s, zc + .030 * s, zc + .092 * s)):                     # angular crystal blocks hugging the lower leg
            if G and j == 2:
                continue
            CR.append(dict(k='b', p=(a[0] + .008 * s, a[1], zz), r=(.108 - .012 * j) * s, mat='ice3' if j % 2 == 0 else 'ice'))
            if not NOICE and CSTYLE != 'glass':
                SE(b, a[0] + .008 * s, a[1], zz, (.108 - .012 * j) * s, (.098 - .010 * j) * s, .040 * s, 'ice3' if j % 2 == 0 else 'ice', e=.40, rot=(0, 0, .22 * (j - 1)))
        if not G:
            spike(b, (a[0] + .03 * s, a[1] + sg * .06 * s, zc + .02 * s), (.30, sg * 1.0, .30), .14 * s, .040 * s, 'ice2')
        spike(b, (t[0] - .02 * s, t[1] + sg * .05 * s, ank[2] + .12 * s), (-.50, sg * .65, .60), .24 * s, .046 * s, 'ice2')
        if not G:
            spike(b, (t[0] - .02 * s, t[1] + sg * .05 * s, ank[2] + .06 * s), (-.60, sg * .70, .00), .18 * s, .038 * s)
    b.grp = 'body'


def build(b, st):
    c = stage_cfg(st)
    s, H, hk = c['s'], c['H'], c['hk']
    sx = s * c['bl']
    body(b, c, st)
    zb = H * s
    tail(b, c, st)
    b.grp = 'neck'
    n0 = (.20 * sx, 0, zb + .03 * s)
    n1 = (n0[0] + .13 * s, 0, n0[2] + c['nz'] * s)
    b.L((n0[0] - .05 * s, 0, n0[2] - .01 * s), n1, .150 * s * c['nr'], .105 * s * c['nr'], 'fur', seg=12)
    b.grp = 'body'
    b.L((n0[0] + .08 * s, 0, n0[2] - .06 * s), (.30 * sx, 0, zb - .03 * s), .060 * s * c['nr'], .085 * s, 'belly', seg=8)   # throat -> chest bib
    hz = n1[2] + .035 * s
    hx = n1[0] + .030 * s
    global HEAD
    k = hk * s ** .5
    HEAD = (hx, 0, hz, k)
    head(b, (hx, 0, hz), k, st)
    ly = .120 * s * c['bw'] ** .5
    for sg in (-1, 1):
        fy = ly * (1.75 if st == 2 else 1.22)
        leg(b, sg, (.21 * sx, ly, zb - .02 * s), (.22 * sx, fy, .06 * s), .24 * sx, s, st, fy=fy)
        leg(b, sg, (-.22 * sx, ly, zb - .01 * s), (-.26 * sx, ly, .06 * s), -.20 * sx, s, st, hind=True)
    # spine spikes
    b.grp = 'ice'
    if st >= 1:
        n = 3 if G else (7 if st == 1 else 6)
        hmax = (.36 if st == 1 else .50) * ((1.35 if st == 1 else .85) if G else 1.0)
        if G and st == 1:                                                                          # stage 2 (glass): only a hinted comb of small crystals
            for a, yo, hk_, lean, m in ((.20, .006, .55, -.45, 'ice'), (.34, -.006, .80, -.55, 'ice3'), (.48, .006, 1.00, -.65, 'ice'),
                                        (.62, -.006, .85, -.75, 'ice2'), (.76, .005, .65, -.90, 'ice'), (.90, -.005, .45, -1.05, 'ice3')):
                x = .36 * sx - a * .64 * sx
                top = zb + .125 * s * c['bd'] * (1.0 - .25 * a) + max(0.0, x - .16 * sx) * 1.1
                plate(b, (x, yo * s, top - .02 * s), (lean, 0, 1), .36 * s * hk_, .082 * s * (.8 + .3 * hk_), m, .024 * s ** .5)
            n = 0
        if G and st == 2:                                                                          # natural cluster: uneven spacing, sizes, sideways lean
            for a, yo, hk_, lean, sw, m in ((.00, .008, .22, -.30, .10, 'ice'), (.11, -.008, .34, -.40, -.10, 'ice2'), (.22, .010, .56, -.50, .15, 'ice'), (.33, -.010, .82, -.60, -.12, 'ice3'),
                                            (.44, .012, 1.00, -.70, .14, 'ice'), (.55, -.008, .88, -.80, -.12, 'ice2'), (.66, .010, .96, -.90, .12, 'ice3'), (.77, -.008, .66, -1.00, -.10, 'ice'),
                                            (.88, .008, .46, -1.10, .10, 'ice2'), (1.00, -.006, .30, -1.25, -.08, 'ice')):
                x = .36 * sx - a * .64 * sx
                top = zb + .125 * s * c['bd'] * (1.0 - .25 * a) + max(0.0, x - .16 * sx) * 1.1
                plate(b, (x, yo * s, top - .02 * s), (lean, sw, 1), .50 * .85 * s * hk_, .19 * .58 * s * (.8 + .3 * hk_), m, .042 * s ** .5)
            n = 0
        for i in range(n):
            a = i / (n - 1)
            x = .36 * sx - a * .64 * sx
            hh = hmax * s * (.55 + .45 * math.sin(math.pi * (.15 + .75 * a)))
            top = zb + .125 * s * c['bd'] * (1.0 - .25 * a) + max(0.0, x - .16 * sx) * 1.1
            hf = (.120 if st == 1 else .190) * s * ((1.15 if st == 1 else .80) if G else 1.0)
            plate(b, (x, 0, top - .02 * s), (-.55 - (.35 if st == 1 else .95) * a, 0, 1), hh, hf, ('ice3' if i % 3 == 0 else 'ice') if st == 2 else ('ice2' if i % 2 else 'ice'), (.014 if st == 1 else .042) * s ** .5)
            for sg in (((1 if i % 2 == 0 else -1,) if st == 1 else ()) if G else (-1, 1)):                              # side plates give the crest depth (glass: one side only)
                plate(b, (x + .02 * s, sg * .035 * s, top - .035 * s), (-.55 - .25 * a, sg * .55, .85), hh * .70, hf * .75, ('ice3' if i % 2 else 'ice') if st == 2 else ('ice' if i % 2 else 'ice2'), .020 * s ** .5)
        if st == 2 and not G:                                                                      # shoulder side spikes (glass: none, user)
            for sg in (-1, 1):
                for i, x in enumerate((0.0,) if G else (.14 * sx, 0.0, -.16 * sx)):
                    plate(b, (x, sg * .10 * s * c['bw'], zb + .09 * s), (-.45, sg * .9, .75), .30 * s, .075 * s, 'ice' if x else 'ice2', .030 * s)
    b.grp = 'body'
    JOINTS.update(torso=(0, 0, zb), neck=n0, head=(n1[0], 0, n1[2]), zb=zb, s=s, sx=sx)


PALS = {
    0: dict(fur='#4d7bc0', fur2='#38629f', head='#5888ca', muzzle='#dce8f8', belly='#c2d6f0', nose='#1c2438', paw='#38629f', claw='#bcd2ee',
            whisker='#f4f8ff', back='#35599a', cheek='#a9c6ee', mask='#8fb6e6', ear='#6593d2', ice='#7fe0f2', ice2='#d0f6fc', ice3='#3aa6d6'),
    1: dict(fur='#4f80c8', fur2='#3e68ae', head='#5788ce', muzzle='#d6e4f6', belly='#b8cfee', nose='#18203a', paw='#3e68ae', claw='#bcd2ee',
            whisker='#f4f8ff', back='#3a64a8', cheek='#a0bfea', mask='#86aee0', ear='#5788ce', ice='#7fe0f2', ice2='#d0f6fc', ice3='#3aa6d6'),
    2: dict(fur='#4170c4', fur2='#305aaa', head='#4a7acc', muzzle='#cfdff4', belly='#aac4ea', nose='#141c36', paw='#305aaa', claw='#244684',
            whisker='#f4f8ff', back='#2c4f98', cheek='#98b8e6', mask='#7ea6dc', ear='#4a7acc', ice='#86e6f6', ice2='#d8f8fe', ice3='#3aa6d6'),
}


def pal_for(st):
    pl = dict(PALS[st])
    pl.update(frost='#eaf6ff', dark='#141830', white='#ffffff', eyewhite='#f4ece0', brow=pl['mask'])
    return pl


def render_all(st, out, views, samples, size):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    b = ph.P(pal_for(st), 1.0)
    CR.clear()
    CLAWS.clear()
    build(b, st)
    ob = tw.voxelise(b.objs)
    if REALCLAW and not NOICE:
        claw_build()
    if REALWHISK and not NOICE and not NOWHISK:
        whisker_build()
    if CSTYLE == 'glass' and not NOICE:
        glass_build()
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
    sc.cycles.max_bounces = 12
    sc.cycles.transmission_bounces = 10
    sc.cycles.glossy_bounces = 4
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    ortho = 2.05 * max((q - c).length for q in corners)
    import json as _j
    fp = os.path.join(out, '..', 'frame_s%d.json' % st)
    if (NOICE or os.environ.get('OTTER_USEFRAME')) and os.path.exists(fp):                                       # same framing as the full-crystal render
        fr = _j.load(open(fp))
        c, ortho = Vector(fr['c']), fr['ortho']
    elif not NOICE and not os.environ.get('OTTER_USEFRAME'):
        _j.dump(dict(c=list(c), ortho=ortho), open(fp, 'w'))
    for v in views:
        cam = bpy.data.cameras.new('cam_' + v)
        cam.type = 'ORTHO'
        co = bpy.data.objects.new('cam_' + v, cam)
        sc.collection.objects.link(co)
        co.location = c + p3.VIEWS[v].normalized() * 6
        co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        cam.ortho_scale = ortho * 1.0
        sc.camera = co
        K.render(os.path.join(out, 'otter_s%d_%s.png' % (st, v)))
        import json
        from bpy_extras.object_utils import world_to_camera_view as w2c
        inv = co.matrix_world.inverted()

        def pr(P):
            q = w2c(sc, co, Vector(P))
            return [round(q.x * size, 1), round((1 - q.y) * size, 1), round((inv @ Vector(P)).z, 3)]
        items = []
        for it in CR:
            o = dict(k=it['k'], mat=it['mat'], p=pr(it['p']))
            if 'q' in it:
                o['q'] = pr(it['q'])
            if it['k'] == 's':
                o['r'] = round(it['r'] / (cam.ortho_scale) * size, 2)
            if it['k'] == 'w':
                o['c'] = pr(it['c'])
            if it['k'] == 'p':
                a1 = pr(tuple(V(it['p']) + V(it['a'])))
                a2 = pr(tuple(V(it['p']) - V(it['a'])))
                o['a1'], o['a2'] = a1, a2
            if it['k'] == 'b':
                o['r'] = round(it['r'] / (cam.ortho_scale) * size, 2)
            items.append(o)
        cc = pr(tuple(c))
        with open(os.path.join(out, 'otter_s%d_%s_ice.json' % (st, v)), 'w') as fh:
            json.dump(dict(size=size, center=cc, items=items), fh)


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
