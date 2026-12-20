"""The Hatchery (Brutstätte), after the user's concept picture (2026-12-15). 4 x 4 tiles.

Two half-timbered houses (stone ground floor, plaster + timber upper floor, tile roofs)
joined by a covered timber gallery on the upper floor, with an open passage underneath.
The tall main house stands in the north-west (door in its south gable, on the path), the
lower wing in the north-east (gable to the east). In front of the wing, against it, the
glasshouse: stone knee wall, timber frame, glass roof, full of big coloured eggs on straw
nests and one glowing egg. In the yard: raised stone beds, hay bales, a barrel, nests with
eggs, two hens, a golden egg on the main gable.

Layout (x east, y north; the camera looks from +x/-y):

      main house (NW, tall)  ==gallery==  wing (NE)
      beds, hay, nests            glasshouse (SE) with the eggs
      door ... straight cobbled path ... entrance (south, cell 0)

Moving: plants and the tree sway, the glasshouse lamps swing, the big egg and the golden egg
pulse, windows and lanterns glow and flicker, smoke rises from the main chimney (Flutter).
Glass: a real see-through material (alpha 0.22) on roof, walls and gable, so the eggs show through.

    blender --background --python tool/blender/make_building.py -- hatchery --sheet
"""
import math
import random

from mathutils import Vector

from fw_kit import *  # noqa: F401,F403
from camp_kit import *  # noqa: F401,F403
import fw_kit as F
import civic_kit as C
import era1_common as E
import town_kit as T
from buildings.small_wood_camp import fence, gate_leaf

ID = 'hatchery'
W, H = 6, 5
ENTRANCE = [('s', 2), ('n', 4)]     # the street at the middle of the south edge; a second one behind the wing                 # the cobbled path runs straight north to the door
CHIMNEY = (-2.2, 1.95, G + 2.0)     # z set by build() from the real ridge
HEADROOM = 1.3
# cells the monsters may walk (grid x from the west, y from the NORTH): the path up to the door
WALKWAY_TO = [(2, 4), (2, 3), (1, 3), (1, 2), (0, 2), (4, 0), (3, 3), (3, 2), (3, 1)]
GLOW = {
    'pane_glow': ('glow', 0.45, 6.0),
    'lamp': ('flicker', 0.7, 1.0),
    'egg_glow': ('glow', 0.7, 3.0),
    'egg_gold_glow': ('glow', 0.55, 3.8),          # the golden egg on its pedestal
}

# main house, wing
MX0, MX1, MY0, MY1 = -3.0, -1.4, 0.0, 2.1       # the houses stand a bit in from the north edge: a path runs behind
WX0, WX1, WY0, WY1 = 0.0, 2.4, 0.6, 2.1
DOOR_X = -2.45
# glasshouse
GX0, GX1, GY0, GY1 = 0.4, 2.4, -2.15, 0.2
NW = WX0 + 0.1                  # the glasshouse's north wall stops where the wing's stone base starts
GEAVE = 0.74


def materials():
    M = mats()
    C.vivid(M)
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    M['egg_glow'] = plain('egg_glow', '#fff0b0', rough=0.25, bump=0.0,
                          emit='#ffd24a', emit_strength=5.5, vary=0.0)
    M['egg_gold_glow'] = plain('egg_gold_glow', '#f0bc3e', rough=0.3, bump=0.04, bump_scale=90, vary=0.05,
                               emit='#ffbe2e', emit_strength=3.2)
    M['glass'] = plain('glass', '#b9e4f0', rough=0.04, bump=0.0, vary=0.0)
    for nd in M['glass'].node_tree.nodes:                   # real glass: see-through, a faint blue tint
        if nd.type == 'BSDF_PRINCIPLED':
            nd.inputs['Alpha'].default_value = 0.07
            nd.inputs['Roughness'].default_value = 0.03
    eggs = {'cream': ('#f1e2bc', '#b99a64'), 'gold': ('#f0bc3e', '#a8741c'),
            'blue': ('#5ba3d6', '#2a5f95'), 'green': ('#8fc766', '#456f2d'),
            'rose': ('#e58a84', '#a04440'), 'brown': ('#c58a54', '#6d4423'),
            'violet': ('#a98ae0', '#5d46a0')}
    for k, (a, b) in eggs.items():
        M['egg_' + k] = plain('egg_' + k, a, rough=0.32, bump=0.05,
                              bump_scale=90, vary=0.07, speck=b, emit=a, emit_strength=0.7)
    M['water'] = plain('water', '#5db0e0', rough=0.08, bump=0.0, vary=0.02)
    M['hen_w'] = plain('hen_w', '#f1ead8', rough=0.9, bump=0.5, bump_scale=70)
    M['hen_r'] = plain('hen_r', '#b5622c', rough=0.9, bump=0.5, bump_scale=70)
    M['comb'] = plain('comb', '#cc2a24', rough=0.6, bump=0.0)
    M['beak'] = plain('beak', '#e8a22a', rough=0.5, bump=0.0)
    return M


# ── props ────────────────────────────────────────────────────
def egg(M, key, x, y, z, r, tilt=0.0, glow=False):
    mat = M[glow] if isinstance(glow, str) else (M['egg_glow'] if glow else M['egg_' + key])
    return F.ellipsoid(x, y, z + r * 1.18, r, r, r * 1.3, mat, egg=0.20, tilt=(0, tilt, 0))


def nest(M, x, y, r=0.12, eggs=('cream', 'blue'), seed=0, z=None, er=None, glow_first=False):
    rnd = random.Random(seed)
    z = G if z is None else z
    F.cyl(x, y, z, r * 0.95, r * 0.8, 0.025, M['straw_dk'], seg=14)
    lst = []
    for i in range(46):
        a = 2 * math.pi * i / 46 + rnd.uniform(-0.1, 0.1)
        rr = r * rnd.uniform(0.92, 1.08)
        for layer in range(3):
            aa = a + layer * 0.5
            p0 = Vector((x + math.cos(aa) * rr, y + math.sin(aa) * rr, z + 0.02 + layer * 0.016))
            aa2 = aa + 0.30 + rnd.uniform(-0.05, 0.1)
            p1 = Vector((x + math.cos(aa2) * rr * 1.04, y + math.sin(aa2) * rr * 1.04,
                         z + 0.034 + layer * 0.016 + rnd.uniform(0, 0.01)))
            lst.append((p0, p1, 0.011))
    F.strands(lst, M['straw'], 'nest')
    k = len(eggs)
    er = er or r * 0.52
    for i, e in enumerate(eggs):
        a = 2 * math.pi * i / k + seed
        egg(M, e, x + math.cos(a) * r * 0.32 * (k > 1), y + math.sin(a) * r * 0.32 * (k > 1),
            z + 0.03, er, tilt=rnd.uniform(-0.25, 0.25), glow=(glow_first and i == 0))


def hen(M, x, y, rot, key='hen_w', name='hen'):
    c, s = math.cos(rot), math.sin(rot)

    def at(dx, dz):
        return (x + dx * c, y + dx * s, G + dz)
    with F.anim(name, 'bob', pivot=(x, y, G + 0.08), amp=0.02, period=1.4 + 0.3 * (x % 1)):
        F.ellipsoid(*at(0, 0.075), 0.075, 0.052, 0.058, M[key], tilt=(0, 0, rot))
        F.ellipsoid(*at(0.075, 0.12), 0.03, 0.026, 0.034, M[key], seg=10, rings=8)
        F.ellipsoid(*at(0.098, 0.115), 0.016, 0.01, 0.01, M['beak'], seg=6, rings=4)
        F.ellipsoid(*at(0.072, 0.158), 0.016, 0.008, 0.018, M['comb'], seg=8, rings=6)
        F.ellipsoid(*at(-0.08, 0.115), 0.036, 0.016, 0.05, M[key], seg=10, rings=8,
                    tilt=(0, math.radians(-35), rot))
    for sg in (-1, 1):
        px, py = x + (-s * sg * 0.018), y + (c * sg * 0.018)
        F.beam((px, py, G), (px, py, G + 0.04), 0.008, M['beak'], bevel=0)


def raised_bed(M, x0, x1, y0, y1, kind='flowers', seed=1):
    """A low stone-edged bed filled with soil and plants."""
    t = 0.12
    h = 0.17
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    F.box(xm, ym, G, x1 - x0, y1 - y0, h - 0.03, M['soil'], bevel=0.004)
    for (cx, cy, sx, sy) in ((xm, y0 + t / 2, x1 - x0, t), (xm, y1 - t / 2, x1 - x0, t),
                             (x0 + t / 2, ym, t, y1 - y0), (x1 - t / 2, ym, t, y1 - y0)):
        F.box(cx, cy, G, sx, sy, h, M['stone'], bevel=0.006)
        F.box(cx, cy, G + h, sx + 0.02, sy + 0.02, 0.035, M['rock_cut'], bevel=0.004)
    rnd = random.Random(seed)
    for i in range(7):
        px = rnd.uniform(x0 + 0.18, x1 - 0.18)
        py = rnd.uniform(y0 + 0.18, y1 - 0.18)
        r = rnd.uniform(0.07, 0.11)
        F.ellipsoid(px, py, G + h + r * 0.6, r, r, r * 0.8, M['leaf' if i % 2 else 'leaf2'], seg=12, rings=8)
    F.flower_patch(M, xm, ym, 9, ['fl_red', 'fl_yel', 'fl_pink'] if kind == 'flowers' else ['fl_white', 'fl_yel'],
                   seed, rx=(x1 - x0) / 2 - 0.15, ry=(y1 - y0) / 2 - 0.15)


def pen(M, x0, x1, y0, y1, seed=1, gate='w', extras=False):
    """A monster pen: a tall post-and-rail fence (monster height), an open gate on the side
    `gate` ('w' or 'e') towards the path, a straw floor, a straw bed, a water trough, a hay
    rack, a roofed lean-to and, with extras, a pond, boulders, a stump and a scratching post."""
    h = 0.42
    ym, xm = (y0 + y1) / 2, (x0 + x1) / 2
    g = 0.22
    gx, ox = (x0, x1) if gate == 'w' else (x1, x0)
    sg = 1 if gate == 'w' else -1

    def U(d):
        return gx + sg * d
    fence(M, [(gx, ym - g), (gx, y0), (ox, y0), (ox, y1), (gx, y1), (gx, ym + g)], h=h)
    for yy in (ym - g, ym + g):                                   # the gate posts, taller, capped
        F.box(gx, yy, G, 0.09, 0.09, h + 0.1, M['timber'], bevel=0.005)
        F.box(gx, yy, G + h + 0.1, 0.12, 0.12, 0.03, M['planks'], bevel=0.004)
    gate_leaf(M, U(0.16), ym + g - 0.05, 0.28, h * 0.85, 0.0)      # the leaf stands open, swung inward
    F.box(xm, ym, G, x1 - x0 - 0.1, y1 - y0 - 0.1, 0.014, M['straw_dk'], bevel=0.003)
    F.hay_scatter(M, xm, ym, 0.3, 26, seed=seed)
    rnd = random.Random(seed)
    for i in range(16):                                           # the straw bed: a ring of straw
        a = 2 * math.pi * i / 16
        F.ellipsoid(xm - sg * 0.05 + math.cos(a) * 0.2, ym + math.sin(a) * 0.17, G + 0.04, 0.075, 0.06,
                    0.05 + rnd.uniform(0, 0.02), M['hay'], seg=8, rings=6)
    F.box(U(0.3), y1 - 0.14, G, 0.32, 0.12, 0.09, M['planks'], bevel=0.004)           # trough
    F.box(U(0.3), y1 - 0.14, G + 0.085, 0.27, 0.07, 0.012, M['water'], bevel=0)
    for dx in (-0.12, 0.12):
        F.box(U(0.3) + dx, y1 - 0.14, G, 0.035, 0.12, 0.05, M['timber'], bevel=0.003)
    F.box(U(0.3), y0 + 0.12, G + 0.1, 0.24, 0.07, 0.1, M['hay'], bevel=0.01)          # hay rack
    for dx in (-0.1, 0.1):
        F.beam((U(0.3) + dx, y0 + 0.12, G), (U(0.3) + dx, y0 + 0.12, G + 0.14), 0.03, M['timber'])
    xa, xb = sorted((U(0.5), U(x1 - x0 - 0.1)))
    lean_to(M, xa, xb, y1 - 0.4, y1 - 0.05, G + 0.66, G + 0.5, low='n', mat='roof2')   # a shelter along the back fence
    if extras:
        pxm, pym = U(0.68), ym - 0.45                               # a rock-rimmed pond
        F.ellipsoid(pxm, pym, G + 0.012, 0.25, 0.19, 0.012, M['water'], seg=18, rings=4)
        for i in range(14):
            a = 2 * math.pi * i / 14
            F.ellipsoid(pxm + math.cos(a) * 0.28, pym + math.sin(a) * 0.22, G + 0.035, 0.055, 0.05, 0.04,
                        M['stone'], seg=8, rings=6)
        F.ellipsoid(ox - sg * 0.2, y0 + 0.2, G + 0.07, 0.13, 0.1, 0.09, M['stone'], seg=10, rings=7)   # boulders
        F.ellipsoid(ox - sg * 0.34, y0 + 0.12, G + 0.05, 0.08, 0.07, 0.06, M['stone_dk'], seg=10, rings=7)
        F.cyl(U(0.3), y0 + 0.3, G, 0.09, 0.08, 0.14, M['timber'], seg=10)                   # a tree stump
        F.cyl(U(0.3), y0 + 0.3, G + 0.14, 0.085, 0.085, 0.02, M['planks'], seg=10)
        px, py = U(0.82), ym + 0.15
        F.beam((px, py, G), (px, py, G + 0.34), 0.04, M['timber'])                          # a scratching post
        F.beam((px - 0.05, py, G + 0.3), (px + 0.05, py, G + 0.3), 0.025, M['hay'])
        for dz in (0.1, 0.2):
            F.ellipsoid(px, py, G + dz, 0.05, 0.05, 0.02, M['hay'], seg=8, rings=4)
        F.bush(M, U(0.2), ym + 0.55, 0.1, 5, ['fl_yel'])


def glasshouse(M):
    """The glasshouse, ridge along y, standing free of the wing: a continuous stone knee wall,
    a timber sill on it, posts, REAL glass (alpha) BETWEEN the timbers (no transoms), roof panes
    between rafters and purlins, a glazed south gable. The door is in the middle of the west
    long side, facing the yard."""
    tm = M['timber']
    xm, ym = (GX0 + GX1) / 2, (GY0 + GY1) / 2
    span = GX1 - GX0
    p = math.radians(28)
    tp, sn, cs = math.tan(p), math.sin(p), math.cos(p)
    rise = span / 2 * tp
    ze = G + GEAVE
    zr = ze + rise
    kh = 0.2
    bt = 0.045                                   # post thickness
    F.box(xm, ym, G, span - 0.08, GY1 - GY0 - 0.08, 0.02, M['rock_cut'], bevel=0.003)   # flagstone floor
    nb = 5
    ys = [GY0 + 0.06 + (GY1 - GY0 - 0.06) * i / nb for i in range(nb + 1)]
    xw, xe = GX0 + 0.06, GX1 - 0.06
    # knee walls; the west one is split by the door bay (ys[2]..ys[3])
    def knee(cx, cy, sx, sy):
        F.box(cx, cy, G, sx, sy, kh, M['stone'], bevel=0.006)
        F.box(cx, cy, G + kh, sx + 0.04, sy + 0.04, 0.045, M['rock_cut'], bevel=0.005)
    knee(xe, ym, 0.12, GY1 - GY0)
    knee(xm, GY0 + 0.06, GX1 - GX0, 0.12)
    knee(xw, (GY0 + ys[2]) / 2, 0.12, ys[2] - GY0)
    knee(xw, (ys[3] + GY1) / 2, 0.12, GY1 - ys[3])
    F.box(xw, ym, G, 0.16, ys[3] - ys[2], 0.03, M['rock_cut'], bevel=0.004)           # threshold
    z0 = G + kh + 0.045
    # sills on the walls: the glass stands IN them, so no seam shows on the white cap
    for x in (xw, xe):
        F.beam((x, GY0, z0 + 0.012), (x, ys[2], z0 + 0.012) if x == xw else (x, GY1, z0 + 0.012), 0.05, tm)
    F.beam((xw, ys[3], z0 + 0.012), (xw, GY1, z0 + 0.012), 0.05, tm)
    F.beam((GX0, GY0 + 0.06, z0 + 0.012), (GX1, GY0 + 0.06, z0 + 0.012), 0.05, tm)
    # posts and plates
    for x in (xw, xe):
        for y in ys[:-1]:
            F.beam((x, y, G if (x == xw and ys[2] - 0.01 < y < ys[3] + 0.01) else z0), (x, y, ze), bt, tm)
        F.beam((x, GY0, ze), (x, GY1, ze), 0.05, tm)
    xs = [GX0 + 0.06 + (GX1 - GX0 - 0.12) * i / 4 for i in range(5)]
    for x in xs:
        F.beam((x, GY0 + 0.06, z0), (x, GY0 + 0.06, ze), bt, tm)
    F.beam((GX0, GY0 + 0.06, ze), (GX1, GY0 + 0.06, ze), 0.05, tm)
    # wall panes, one per bay, full height, no transoms
    pz0, pz1 = z0 + 0.012, ze - 0.025
    for x in (xw, xe):
        for k in range(nb):
            ya, yb = ys[k] + bt / 2 + 0.005, ys[k + 1] - bt / 2 - 0.005
            if k == 0:
                ya = ys[0] + 0.03
            if x == xw and k == 2:
                continue
            F.box(x, (ya + yb) / 2, pz0, 0.012, yb - ya, pz1 - pz0, M['glass'], bevel=0)
    for k in range(4):
        a, b = xs[k] + bt / 2 + 0.005, xs[k + 1] - bt / 2 - 0.005
        F.box((a + b) / 2, GY0 + 0.06, pz0, b - a, 0.012, pz1 - pz0, M['glass'], bevel=0)
    # the west door: a house door in its bay, lintel, glass above, a lantern
    ya, yb = ys[2], ys[3]
    F.door(M, 'w', xw, ym, 0.26, 0.44, G, step='stone')
    F.beam((xw, ya, G + 0.47), (xw, yb, G + 0.47), 0.04, tm)
    F.box(xw, ym, G + 0.495, 0.012, yb - ya - bt - 0.01, pz1 - G - 0.495, M['glass'], bevel=0)
    F.lantern(M, 'w', xw, yb + 0.0, G + 0.3)
    # the back wall against the wing: stone foot, then glass between posts and a glazed gable
    yb_ = GY1 - 0.06
    F.box(xm, yb_, G, span, 0.12, kh, M['stone'], bevel=0.006)
    F.box(xm, yb_, G + kh, span + 0.04, 0.16, 0.045, M['rock_cut'], bevel=0.005)
    F.beam((GX0, yb_, z0 + 0.012), (GX1, yb_, z0 + 0.012), 0.05, tm)
    for x in xs:
        F.beam((x, yb_, z0), (x, yb_, ze), bt, tm)
    F.beam((GX0, yb_, ze), (GX1, yb_, ze), 0.05, tm)
    for k in range(4):
        a_, b_ = xs[k] + bt / 2 + 0.005, xs[k + 1] - bt / 2 - 0.005
        F.box((a_ + b_) / 2, yb_, pz0, b_ - a_, 0.012, pz1 - pz0, M['glass'], bevel=0)
    F.beam((xm, yb_, ze), (xm, yb_, zr), 0.04, tm)
    F.beam((GX0, yb_, ze), (xm, yb_, zr), 0.03, tm)
    F.beam((GX1, yb_, ze), (xm, yb_, zr), 0.03, tm)
    for sg in (-1, 1):
        xe_ = xm + sg * (span / 2 - 0.06)
        xk = xm + sg * 0.035
        top = ze + (span / 2 - 0.06 - 0.035) * tp - 0.05
        tri_prism((xe_, ze + 0.025), (xk, ze + 0.025), (xk, top), yb_ - 0.008, yb_ + 0.008, M['glass'], axis='x')
    # roof: rafters, purlins at 0.36 / 0.7 of the slope, panes in the bays
    slope = span / 2 / cs
    cuts = [0.0, 0.36, 0.7, 1.0]
    ry = [GY0 + 0.03 + (GY1 - GY0 - 0.03) * i / 8 for i in range(9)]
    for sg in (-1, 1):
        for y in ry:
            F.beam((xm, y, zr), (xm + sg * (span / 2 + 0.03), y, ze - 0.02), 0.032, tm)
        for f in cuts[1:3]:
            s = slope * f
            F.beam((xm + sg * s * cs, GY0, zr - s * sn), (xm + sg * s * cs, GY1, zr - s * sn), 0.026, tm)
        for i in range(3):
            sa, sb = slope * cuts[i] + (0.02 if i else 0.04), slope * cuts[i + 1] - (0.02 if i < 2 else 0.01)
            sm = (sa + sb) / 2
            for k in range(8):
                ya_, yb_ = ry[k] + 0.021, ry[k + 1] - 0.021
                F.rbox((xm + sg * sm * cs, (ya_ + yb_) / 2, zr - sm * sn), (sb - sa, yb_ - ya_, 0.024),
                       (0, sg * p, 0), M['glass'], bevel=0.002)
    F.beam((xm, GY0, zr + 0.025), (xm, GY1, zr + 0.025), 0.06, tm)
    # south gable: king post, edge rafters, two glass halves
    yg = GY0 + 0.06
    F.beam((xm, yg, ze), (xm, yg, zr), 0.04, tm)
    F.beam((GX0, yg, ze), (xm, yg, zr), 0.03, tm)
    F.beam((GX1, yg, ze), (xm, yg, zr), 0.03, tm)
    for sg in (-1, 1):
        xe_ = xm + sg * (span / 2 - 0.06)
        xk = xm + sg * 0.035
        top = ze + (span / 2 - 0.06 - 0.035) * tp - 0.05
        tri_prism((xe_, ze + 0.025), (xk, ze + 0.025), (xk, top), yg - 0.008, yg + 0.008, M['glass'], axis='x')
    # inside: a ring of nests round the big glowing egg; the door side stays free
    cols = ['rose', 'blue', 'violet', 'green', 'cream', 'gold', 'brown', 'blue', 'rose', 'green', 'violet', 'cream']
    n = 12
    for i in range(n):
        ang = 2 * math.pi * i / n
        if abs(math.cos(ang) + 1) < 0.2:                 # the west side: the door
            continue
        nest(M, xm + 0.58 * math.cos(ang), ym + 0.82 * math.sin(ang), r=0.2, eggs=(cols[i],), seed=i + 3,
             z=G + 0.02, er=0.14)
    for sx_, sy_, c_ in ((xm + 0.3, GY0 + 0.4, 'cream'), (xm - 0.3, GY1 - 0.4, 'rose'), (xm + 0.3, GY1 - 0.4, 'blue')):
        nest(M, sx_, sy_, r=0.17, eggs=(c_,), seed=int(sy_ * 10) % 9 + 20, z=G + 0.02, er=0.115)
    nest(M, xm, ym, r=0.3, eggs=('cream',), seed=11, z=G + 0.02, er=0.22, glow_first=True)
    # hanging lamps on chains from the ridge beam
    for i in range(4):
        ly = GY0 + 0.45 + (GY1 - GY0 - 0.9) * i / 3
        ch = 0.16 + 0.08 * (i % 2)
        with F.anim(f'hlamp{i}', 'sway', pivot=(xm, ly, zr), amp=0.09, period=3.0 + 0.55 * i):   # they swing gently
            F.beam((xm, ly, zr), (xm, ly, zr - ch), 0.012, M['iron'], bevel=0)
            F.ellipsoid(xm, ly, zr - ch - 0.04, 0.03, 0.03, 0.045, M['lamp'], seg=10, rings=8)
            F.cyl(xm, ly, zr - ch + 0.005, 0.034, 0.034, 0.012, M['iron'], seg=8)
    return zr


def gallery(M, z0, ya, yb):
    """The covered timber gallery between the two houses at upper-floor level: floor,
    rails, posts, a tile gable roof; below it an open passage on timber stilts."""
    tm = M['timber']
    xa, xb = MX1, WX0                       # wall to wall
    xm, ym = (xa + xb) / 2, (ya + yb) / 2
    F.box(xm, ym, z0 - 0.05, xb - xa, yb - ya, 0.05, M['planks'], bevel=0.004)
    for y in (ya + 0.03, yb - 0.03):
        F.beam((xa, y, z0 - 0.07), (xb, y, z0 - 0.07), 0.06, tm)
    for x in (xa + 0.1, xm, xb - 0.1):                      # joists + stilts below
        F.beam((x, ya, z0 - 0.07), (x, yb, z0 - 0.07), 0.04, tm)
    for y in (ya + 0.05, yb - 0.05):
        F.beam((xm, y, G), (xm, y, z0 - 0.07), 0.07, tm)
        F.beam((xm, y, z0 - 0.3), (xa + 0.12, y, z0 - 0.07), 0.04, tm)
        F.beam((xm, y, z0 - 0.3), (xb - 0.12, y, z0 - 0.07), 0.04, tm)
    for x in (xm - 0.06, xm + 0.06):
        F.box(x, (ya + yb) / 2, G, 0.1, 0.1, 0.03, M['stone'], bevel=0.004)
    eave = z0 + 0.6
    for y in (ya + 0.04, yb - 0.04):                        # eave posts, plates, rails
        for x in (xa + 0.06, xm, xb - 0.06):
            F.beam((x, y, z0), (x, y, eave), 0.045, tm)
        F.beam((xa, y, eave), (xb, y, eave), 0.05, tm)
        F.beam((xa, y, z0 + 0.17), (xb, y, z0 + 0.17), 0.035, tm)
        F.beam((xa, y, z0 + 0.38), (xb, y, z0 + 0.38), 0.03, tm)
        for x in (xa + 0.26, xa + 0.46, xb - 0.46, xb - 0.26):
            F.beam((x, y, z0), (x, y, z0 + 0.17), 0.022, tm)
    F.gable_roof(M, xm, ym, eave, xb - xa, yb - ya, 'x', M['roof'], oh=0.1, oe=0.0, pitch=36.0)
    # flower boxes on the rails, a lantern
    for x in (xm - 0.25, xm + 0.25):
        F.box(x, ya + 0.04, z0 + 0.17, 0.2, 0.06, 0.05, M['planks'], bevel=0.003)
        F.flower_patch(M, x, ya + 0.04, 3, ['fl_red', 'fl_pink'], int(x * 10) % 7, rx=0.08, ry=0.01)
    F.lantern(M, 's', ya, xm, eave - 0.05)


def chaikin(pts, n=4):
    """Corner cutting: a polyline becomes a smooth, sweeping curve (ends stay put)."""
    for _ in range(n):
        out = [pts[0]]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            out.append((0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by))
            out.append((0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by))
        out.append(pts[-1])
        pts = out
    return pts


def corner_tree(M, x, y, h, seed=11):
    """A broadleaf like the map's, but its crown leans AWAY from the houses (towards +x, +y)."""
    rnd = random.Random(seed)
    cyl(x, y, G, 0.05 * h, 0.035 * h, h * 0.55, M['bark'], seg=8)
    for i in range(7):
        a = rnd.uniform(0.0, math.pi / 2)
        d = rnd.uniform(0.05 * h, 0.18 * h)
        r = rnd.uniform(0.16, 0.24) * h
        F.ellipsoid(x + math.cos(a) * d, y + math.sin(a) * d, G + h * rnd.uniform(0.6, 0.85), r, r, r * 0.85,
                    M['leaf' if i % 2 else 'leaf2'], seg=12, rings=8)


def build():
    random.seed(52)
    M = materials()
    global CHIMNEY
    T.PITCH = 46.0
    BH = T.BASE_H
    SU = [(f, 0.0, 99.0) for f in 'nsew']
    GY = 1.35                                               # the gallery's centre line (y)
    GW = 0.5
    z0 = G + BH
    gz = z0 + 0.12                                           # the gallery floor and its doors a little higher

    # ── main house (tall, ridge along y, gable and door to the south) ───────────────────
    ridge_m = T.wing(M, MX0, MX1, MY0, MY1, 'y', doors=[('s', DOOR_X, 0.26, 0.44)], tall=1.0, wstep=0.8,
                     jstep=0.2, oh=0.12, win_dz=0.4, dormers=[(1.0, 'e')], dormer_drop=0.2, dormer_back=0.0,
                     dormer_h=0.26, snap_wins=True, skip=[('e', GY, 0.35)], skip_up=SU)
    # ── wing (lower, ridge along x, gable to the east) ──────────────────────────────────
    ridge_w = T.wing(M, WX0, WX1, WY0, WY1, 'x', tall=0.7, wstep=0.8, jstep=0.2, oh=0.12, win_dz=0.4,
                     dormers=[], doors=[('n', 1.5, 0.26, 0.44), ('s', 0.75, 0.26, 0.44)], snap_wins=True, skip=[('w', GY, 0.35)], skip_up=SU)
    xc_m = (MX0 + MX1) / 2
    F.chimney(M, xc_m, 1.6, ridge_m - 0.45, 0.8)
    chim_top = ridge_m - 0.45 + 0.8 + 0.13
    F.chimney(M, 1.7, 1.6, ridge_w - 0.45, 0.8)
    # the gallery's doors, one on each house
    F.door(M, 'e', MX1, GY, *F.DIM['door'], gz, step='planks')
    F.door(M, 'w', WX0, GY, *F.DIM['door'], gz, step='planks')
    gallery(M, gz, GY - GW / 2, GY + GW / 2)

    # ── glasshouse in front of the wing and the gallery ─────────────────────────────────
    glasshouse(M)

    # ── the yard: path, beds, hay, nests, hens, barrel, the egg shrine ──────────────────
    ex, ey = F.entrance_point(W, H, *ENTRANCE[0])
    sx, sy, rr = ex, -1.05, 0.7
    ring = [(sx + rr * math.cos(2 * math.pi * i / 14), sy + rr * math.sin(2 * math.pi * i / 14)) for i in range(15)]
    F.cobble_path(M, ring, seed=6)                                         # the ring path round the statue
    F.cobble_path(M, [(ex, ey), (ex, sy - rr)], seed=5)                    # the street (middle cell) -> ring
    F.cobble_path(M, chaikin([(sx - rr * 0.7, sy + rr * 0.7), (-1.6, -0.45), (DOOR_X, -0.4), (DOOR_X, MY0 - 0.02)]), seed=7)   # ring -> main door
    ym_g = (GY0 + GY1) / 2
    F.cobble_path(M, [(sx + rr, sy), (GX0 - 0.05, ym_g)], seed=8)         # ring -> glasshouse door
    pen(M, -3.0, -1.95, -2.5, -0.75, seed=3, gate='e', extras=True)      # the monster pen where the tree stood
    F.cobble_path(M, [(sx - rr, sy), (-1.9, -1.625)], seed=9)               # ring -> pen gate
    # the wing's front door, in the strip between the main house's gallery and the glasshouse
    F.cobble_path(M, chaikin([(sx + rr, sy), (0.18, -0.4), (0.18, 0.4), (0.75, 0.4), (0.75, WY0 - 0.02)]), seed=12)
    F.lantern(M, 's', WY0, 0.75 + 0.2, G + 0.3)
    # the back door of the wing: straight out onto the street behind (the second connection)
    bx, by = F.entrance_point(W, H, *ENTRANCE[1])
    F.cobble_path(M, [(bx, WY1 + 0.02), (bx, by)], seed=11)
    # a small desire path from the back entrance, under the wooden gallery, to the ring path
    F.cobble_path(M, chaikin([(bx, 2.3), (-0.95, 2.3), (-0.95, 0.4), (-0.65, -0.25), (sx - 0.1, sy + rr)]), seed=13, width=0.14)
    tree = F.map_tree(M, 2.95, 2.4, 'broadleaf', s=2.2)
    tree.scale = (2.2, 2.2, 3.2)                                        # taller than wide, like a grown tree
    F.bush(M, -2.85, 0.1, 0.12, 5, ['fl_pink'])
    # feed store right at the foot of the main house: hay and barrels
    F.hay_bale(M, -1.75, -0.13, G, 0.28, 0.18, 0.17, 0.1)
    F.hay_bale(M, -1.75, -0.13, G + 0.17, 0.24, 0.16, 0.15, -0.15)
    F.hay_bale(M, -1.45, -0.12, G, 0.26, 0.17, 0.17, 0.4)
    F.hay_scatter(M, -1.6, -0.15, 0.3, 24, seed=3)
    F.barrel(M, -1.2, -0.12, r=0.07, h=0.16)
    F.barrel(M, -1.05, -0.1, r=0.07, h=0.16)
    # the statue in the middle of the ring
    F.box(sx, sy, G, 0.56, 0.56, 0.16, M['stone'], bevel=0.01)
    F.box(sx, sy, G + 0.16, 0.42, 0.42, 0.16, M['stone_dk'], bevel=0.008)
    F.box(sx, sy, G + 0.32, 0.56, 0.56, 0.05, M['rock_cut'], bevel=0.006)
    egg(M, 'gold', sx, sy, G + 0.38, 0.38, glow='egg_gold_glow')
    F.bush(M, -2.45, 2.4, 0.14, 3, ['fl_white'])
    F.bush(M, 2.25, 2.4, 0.12, 4, ['fl_yel'])
    F.bush(M, 2.95, 0.4, 0.13, 6, ['fl_pink'])
    F.bush(M, 2.95, -0.9, 0.12, 8, ['fl_white'])
    F.flower_patch(M, -1.2, -2.0, 5, ['fl_white', 'fl_pink'], 7)
    F.flower_patch(M, -1.3, -0.25, 4, ['fl_yel', 'fl_red'], 8)
    F.flower_patch(M, 0.1, -1.0, 5, ['fl_yel', 'fl_pink'], 9)
    # lanterns at the gallery doors
    F.lantern(M, 'e', MX1, GY + 0.17, gz + 0.3)
    F.lantern(M, 'w', WX0, GY + 0.17, gz + 0.3)
    F.lantern(M, 'n', WY1, 1.5 + 0.2, G + 0.3)
    C.climber(M, 'w', MX0, 1.1, 0.5, 1)
    C.climber(M, 's', MY0 + 0.1, -2.0, 0.5, 2)
    CHIMNEY = (xc_m, 1.6, chim_top)
    return M
