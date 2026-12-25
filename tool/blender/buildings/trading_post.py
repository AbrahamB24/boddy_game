"""The Trade Center, after the user's concept picture (2026-12-13): a cosy merchants' compound
round a cobbled yard. The big half-timbered house stands at the back (north) with a stone
arcade beside it that carries a wall walk with a hoist up to the crenellated corner tower
(NE) with its timber lookout and banner. The long house with a cross wing is in the SW
corner, striped awnings and goods in front of it, a small open shed beside it. A tile-roofed
shop (carpets, spices) stands on the east side, the gate with its big hanging scales sign
beside it and a crenellated wall stub with ivy at the SE corner. The merchant's balance
stands in the middle of the yard. South and west are open.

Footprint 6 x 6. The gate is on the east side, ONE straight cobbled path runs from it into
the yard.
"""
import math
import random

import bpy
from mathutils import Matrix

import fw_kit as F
import civic_kit as C
import town_kit as T
import era1_common as E

G = F.G
ID = 'trading_post'
W, H = 6, 6
SHIP_MAX_W = 1500
ENTRANCE = ('w', 2)                  # the arched passage in the west: y = -0.5 (the east gate is a second entrance)
HEADROOM = 0.9
CHIMNEY = (-2.1, 2.05, G + 2.2)
# The courtyard the monsters may walk (grid cells, x from the west, y from the NORTH like entrance_grid): the whole
# row of the west passage (cy 3) through the yard to the east gate, and the side path to the arcade stalls.
WALKWAY_TO = [(1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (3, 2), (3, 1)]

GY = -0.5                            # the gate's y
NO_UP = [(f, 0.0, 99.0) for f in 'nsew']          # no upper window row on any wing


def scales(M, x, y, z, s=1.0):
    F.beam((x, y, z), (x, y, z + 0.3 * s), 0.03 * s, M['timber'])
    F.beam((x - 0.17 * s, y, z + 0.3 * s), (x + 0.17 * s, y, z + 0.3 * s), 0.025 * s, M['gold2'])
    for dx in (-0.17, 0.17):
        F.beam((x + dx * s, y, z + 0.3 * s), (x + dx * s, y, z + 0.16 * s), 0.008 * s, M['iron'], bevel=0)
        F.cyl(x + dx * s, y, z + 0.13 * s, 0.07 * s, 0.05 * s, 0.03 * s, M['gold2'], seg=12)


def sign_board(M, x, y, z):
    with F.anim('gate_sign', 'sway', pivot=(x + 0.03, y, z + 0.28), amp=0.05, period=4.2):
        _sign_board_body(M, x, y, z)


def _sign_board_body(M, x, y, z):
    """The big hanging sign over the gate (faces east): a plank board with the big coin of
    the UI icon, on chains from the gate beam."""
    F.rbox((x + 0.03, y, z), (0.04, 0.9, 0.5), (0, 0, 0), M['planks'], bevel=0.004)
    for sg in (-1, 1):
        F.box(x + 0.03, y + sg * 0.44, z - 0.25, 0.05, 0.03, 0.5, M['timber'], bevel=0.003)
        F.beam((x + 0.02, y + sg * 0.4, z + 0.25), (x + 0.02, y + sg * 0.4, z + 0.41), 0.006, M['iron'], bevel=0)
    F.rbox((x + 0.03, y, z + 0.26), (0.05, 0.92, 0.03), (0, 0, 0), M['timber'], bevel=0.003)
    F.rbox((x + 0.03, y, z - 0.26), (0.05, 0.92, 0.03), (0, 0, 0), M['timber'], bevel=0.003)
    coin_emblem(M, 'e', x + 0.05, y, z, 0.2)


def open_shed(M, x0, x1, y0, y1):
    """A small open shed: timber posts, a tiled gable roof, a plank platform with steps,
    barrels and crates under it."""
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    zp = G + 0.62
    F.box(xm, ym, G, x1 - x0, y1 - y0, 0.07, M['planks'], bevel=0.004)
    for st in range(2):                                  # steps on the yard (north) side
        F.box(xm - 0.25, y1 + 0.06 + st * 0.07, G, 0.3, 0.07, 0.035 * (2 - st), M['planks'], bevel=0.003)
    for x in (x0 + 0.04, x1 - 0.04):
        for y in (y0 + 0.04, y1 - 0.04):
            F.beam((x, y, G + 0.07), (x, y, zp), 0.045, M['timber'])
    for x in (x0 + 0.04, x1 - 0.04):
        F.beam((x, y0 + 0.04, zp - 0.03), (x, y1 - 0.04, zp - 0.03), 0.045, M['timber'])
    for y in (y0 + 0.04, y1 - 0.04):
        F.beam((x0 + 0.04, y, zp - 0.03), (x1 - 0.04, y, zp - 0.03), 0.045, M['timber'])
    F.gable_wall(M, 'e', x1, y0, y1, zp, pitch=38)
    F.gable_wall(M, 'w', x0, y0, y1, zp, pitch=38)
    F.gable_roof(M, xm, ym, zp, x1 - x0, y1 - y0, 'x', M['roof'], oh=0.12, oe=0.14, pitch=38)
    zf = G + 0.07
    for (bx, by, br) in ((x0 + 0.2, y0 + 0.2, 0.08), (x0 + 0.2, y0 + 0.42, 0.08), (x0 + 0.42, y0 + 0.25, 0.075), (x0 + 0.42, y0 + 0.5, 0.07), (x0 + 0.2, y0 + 0.66, 0.08)):
        F.barrel(M, bx, by, r=br, h=br * 2.3, z=zf)
    F.barrel(M, x0 + 0.31, y0 + 0.37, r=0.07, h=0.16, z=zf + 0.19)
    for (cx, cy, cs, cr) in ((x1 - 0.22, y0 + 0.2, 0.15, 0.1), (x1 - 0.22, y0 + 0.2, 0.12, 0.5), (x1 - 0.22, y0 + 0.5, 0.15, 0.3), (xm + 0.12, y0 + 0.22, 0.14, 0.2), (xm + 0.12, y0 + 0.5, 0.14, 0.6)):
        zc = zf + (0.15 if cs == 0.12 else 0.0)
        F.crate(M, cx, cy, cs, cr, z=zc)
    F.crate(M, xm + 0.12, y0 + 0.22, 0.11, 0.4, z=zf + 0.14)
    F.crate(M, xm + 0.12, y0 + 0.5, 0.11, 0.8, z=zf + 0.14)
    for k in range(3):                                                                # a stack of planks
        F.box(xm - 0.05, y1 - 0.14, zf + k * 0.03, 0.5, 0.1, 0.03, M['planks'], bevel=0.002)
    F.box(xm - 0.3, y1 - 0.14, zf, 0.04, 0.1, 0.09, M['timber'], bevel=0.002)


def turn_about(objs, cx, cy, quarter):
    """Turn freshly built objects about the point (cx, cy) by quarter x 90 degrees."""
    bpy.context.view_layer.update()
    R = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.radians(90 * quarter), 4, 'Z') @ Matrix.Translation((-cx, -cy, 0))
    for o in objs:
        o.matrix_world = R @ o.matrix_world


def arch_stall(M, a, y, i):
    """A market stall inside one arch of the arcade, at the front of the opening: a tall
    counter with goods, a cloth skirt, a shelf behind with more goods. i picks the goods."""
    ct = 0.24
    F.box(a, y, G + ct, 0.5, 0.2, 0.04, M['planks'], bevel=0.003)
    F.box(a, y, G, 0.46, 0.18, ct, M['timber'], bevel=0.003)
    F.box(a, y - 0.1, G + 0.02, 0.46, 0.012, ct - 0.04, M['cloth_red' if i != 1 else 'cloth_blue'], bevel=0.002)
    F.box(a, y + 0.2, G + 0.34, 0.5, 0.12, 0.03, M['planks'], bevel=0.003)           # shelf behind
    for sx in (-1, 1):
        F.beam((a + sx * 0.23, y + 0.2, G), (a + sx * 0.23, y + 0.2, G + 0.34), 0.025, M['timber'])
    zt = G + ct + 0.04
    if i == 0:
        for k in range(3):
            E.basket(M, a - 0.16 + k * 0.16, y, 0.6, ('fl_red', 'fl_yel', 'fl_red')[k])
        for k in range(3):
            E.jar(M, a - 0.16 + k * 0.16, y + 0.2, 0.55)
    elif i == 1:
        for k in range(3):
            F.rbox((a - 0.14 + k * 0.14, y, zt + 0.04), (0.07, 0.15, 0.07), (0, 0, 0), M[('cloth_red', 'canvas', 'banner')[k]], bevel=0.004)
        F.rbox((a - 0.07, y, zt + 0.11), (0.07, 0.15, 0.07), (0, 0, 0), M['cloth_blue'], bevel=0.004)
        F.sack(M, a + 0.3, y + 0.1, 0.9)
        for k in range(2):
            F.rbox((a - 0.1 + k * 0.2, y + 0.2, G + 0.38), (0.08, 0.12, 0.07), (0, 0, 0), M[('cloth_red', 'banner')[k]], bevel=0.004)
    else:
        for k in range(4):
            px = a - 0.18 + k * 0.12
            F.cyl(px, y, zt, 0.045, 0.04, 0.045, M['clay'], seg=10)
            F.ellipsoid(px, y, zt + 0.05, 0.04, 0.04, 0.025, M[('fl_red', 'fl_yel', 'straw', 'banner')[k]])
        F.barrel(M, a + 0.3, y + 0.12, r=0.07, h=0.18)
        for k in range(2):
            F.crate(M, a - 0.1 + k * 0.2, y + 0.2, 0.05, k * 0.4, z=G + 0.37)


def crane(M, x, y, h, yfront):
    """The crane stands still; only the load rides up and down on its rope."""
    _crane_body(M, x, y, h, yfront)          # the crane itself never moves; only the load rides (user review)


def _crane_body(M, x, y, h, yfront):
    """The hoist on the wall walk: a stout post with feet and a brace, a long jib reaching
    over the front of the arcade into the yard with a pulley, rope and a crate hanging in
    the yard; a stone counterweight at the back end of the jib and a winch on the post."""
    zt = G + h + 0.85
    F.box(x, y, G + h, 0.2, 0.2, 0.05, M['timber'], bevel=0.004)
    F.beam((x, y, G + h), (x, y, zt), 0.07, M['timber'])
    for sx in (-1, 1):
        F.beam((x + sx * 0.16, y, G + h), (x, y, G + h + 0.3), 0.03, M['timber'])
        F.beam((x, y + sx * 0.16, G + h), (x, y, G + h + 0.3), 0.03, M['timber'])
    ytip, yback = yfront - 0.6, y + 0.14
    F.beam((x, yback, zt), (x, ytip, zt), 0.055, M['timber'])
    F.beam((x, y, zt - 0.5), (x, ytip + 0.35, zt - 0.03), 0.035, M['timber'])      # brace under the jib
    F.beam((x, y, zt - 0.55), (x, yback, zt - 0.03), 0.025, M['timber'])
    F.box(x, yback, zt - 0.2, 0.12, 0.12, 0.12, M['stone_dk'], bevel=0.006)        # counterweight
    F.beam((x, yback, zt), (x, yback, zt - 0.14), 0.012, M['iron'], bevel=0)
    F.cyl(x + 0.07, y, G + h + 0.5, 0.05, 0.05, 0.08, M['planks'], seg=10)         # winch drum
    F.beam((x + 0.07, y, G + h + 0.54), (x + 0.07, y + 0.12, G + h + 0.54), 0.015, M['timber'])
    F.ellipsoid(x, ytip, zt - 0.045, 0.02, 0.045, 0.045, M['iron'])               # pulley at the tip
    zc = G + 0.42                                                                  # crate hangs in the yard
    zh = zc + 0.14 + 0.1                                                           # the hook sits above the crate
    with F.anim('crane_rope', 'frameRope', pivot=(x, ytip, zt), amp=0.1, period=9.0, extra=(0, 1)):
        F.beam((x, ytip, zt - 0.06), (x, ytip, zh + 0.04), 0.01, M['straw'], bevel=0)
    with F.anim('crane_load', 'frameLoad', pivot=(x, ytip, zt), amp=0.1, period=9.0, extra=(0, 1)):
        F.box(x - 0.025, ytip - 0.025, zh, 0.05, 0.05, 0.05, M['iron'], bevel=0.003)
        for sx in (-1, 1):                                                             # slings down to the four top corners of the crate
            for sy_ in (-1, 1):
                F.beam((x, ytip, zh), (x + sx * 0.055, ytip + sy_ * 0.055, zc + 0.14), 0.007, M['straw'], bevel=0)
        F.crate(M, x, ytip, 0.14, 0.0, z=zc, kind=1)
    F.beam((x, ytip + 0.12, zt - 0.06), (x, y, zt - 0.06), 0.008, M['straw'], bevel=0)


def arcade(M, x0, x1, y0, y1):
    """A stone arcade with three deep, dark round arches to the yard (barrels and crates
    inside), carrying a wall walk: merlons at the back, a timber rail at the front, a plank
    ramp, and a gallows hoist."""
    h = 0.86
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    n, pw = 3, 0.28
    pitch = (x1 - x0 - pw) / n
    ow = pitch - pw
    zs = G + 0.40
    u0 = x0 + 0.1                                                                     # above the house base the upper floor overhangs: stop at its wall
    ub = u0
    F.box((x0 + x1) / 2 + 0.025, ym, G, x1 - x0, y1 - y0 + 0.05, 0.06, M['stone_dk'], bevel=0.01)
    F.box((u0 + x1) / 2, y1 - 0.1, G, x1 - u0, 0.2, h, M['stone'], bevel=0.01)                   # back wall
    F.box((ub + x1) / 2, ym, G + 0.66, x1 - ub, y1 - y0, h - 0.66, M['stone'], bevel=0.01)       # lintel band
    F.box((ub + x1) / 2, y0 - 0.01, G + h - 0.05, x1 - ub + 0.02, 0.04, 0.05, M['stone_dk'], bevel=0.004)
    for k in range(n + 1):
        cx = x0 + pw / 2 + k * pitch
        F.box(cx, ym, G, pw, y1 - y0, 0.66, M['stone'], bevel=0.008)
    for i in range(n):
        a = x0 + pw + pitch * i + ow / 2
        F.box(a, y1 - 0.205, G + 0.01, ow + 0.02, 0.02, 0.66, M['iron'], bevel=0)     # the dark depth
        for st in range(4):                                                           # the round arch, stepped
            wd = 0.07 * (st + 1)
            for sg in (-1, 1):
                F.box(a + sg * (ow / 2 - wd / 2), ym, zs + 0.065 * st, wd, y1 - y0, 0.07, M['stone'], bevel=0.003)
        arch_stall(M, a, y0 + 0.13, i)
    sw_ = 0.24                                                                        # the stone floor strip along the merlons
    F.box((u0 + x1) / 2, (y0 + 0.02 + y1 - sw_) / 2, G + h - 0.012, x1 - u0 - 0.02, y1 - sw_ - y0 - 0.02, 0.025, M['planks'], bevel=0)
    F.box((u0 + x1) / 2, y1 - 0.02 - sw_ / 2 + 0.0, G + h - 0.012, x1 - u0 - 0.02, sw_ - 0.0, 0.025, M['stone'], bevel=0)
    xs0 = max(x0 + 0.05, -1.02)
    xr0 = max(x0 + 0.05, -1.18)                                                       # the rail runs right up to the house wall
    nm = int((x1 - xs0) / 0.2)
    for i in range(nm + 1):                                                           # merlons, back only
        F.box(xs0 + (x1 - xs0) * i / nm, y1 - 0.04, G + h, 0.1, 0.08, 0.16, M['stone'], bevel=0.004)
    for i in range(17):                                                               # timber rail, front
        xx = xr0 + (x1 - xr0 - 0.05) * i / 16
        F.beam((xx, y0 + 0.04, G + h), (xx, y0 + 0.04, G + h + 0.17), 0.016, M['timber'])
    F.beam((xr0, y0 + 0.04, G + h + 0.17), (x1 - 0.05, y0 + 0.04, G + h + 0.17), 0.024, M['timber'])
    F.beam((xr0, y0 + 0.04, G + h + 0.08), (x1 - 0.05, y0 + 0.04, G + h + 0.08), 0.014, M['timber'])
    for k in (1, 2):
        torch(M, 's', y0, x0 + pw / 2 + k * pitch, G + 0.5)
    crane(M, xm + 0.35, ym - 0.05, h, y0)
    F.crate(M, xm + 1.1, ym, 0.14, z=G + h)
    F.crate(M, xm + 0.9, ym + 0.05, 0.11, 0.4, z=G + h)
    F.barrel(M, xm - 0.4, ym, r=0.09, h=0.22, z=G + h)


def corner_tower(M, x0, x1, y0, y1):
    """The crenellated stone tower with a timber lookout under a small tiled pyramid roof."""
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    h = 2.0
    E.stone_box(M, x0, x1, y0, y1, h, door=False, slits=False, merlons=False)
    zt = G + h
    # a solid parapet all round, the merlons stand ON it (nothing floats)
    pt, ph = 0.1, 0.1
    F.box(xm, y0 + pt / 2, zt, x1 - x0, pt, ph, M['stone'], bevel=0.004)
    F.box(xm, y1 - pt / 2, zt, x1 - x0, pt, ph, M['stone'], bevel=0.004)
    F.box(x0 + pt / 2, ym, zt, pt, y1 - y0 - 2 * pt, ph, M['stone'], bevel=0.004)
    F.box(x1 - pt / 2, ym, zt, pt, y1 - y0 - 2 * pt, ph, M['stone'], bevel=0.004)
    # merlons all round, but none on the four corners: the lookout posts stand there, on the parapet
    cx0, cx1, cy0, cy1 = x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05
    nx = max(2, int((cx1 - cx0) / 0.2)); ny = max(2, int((cy1 - cy0) / 0.2))
    for i in range(1, nx):
        for yy in (cy0, cy1):
            F.box(cx0 + (cx1 - cx0) * i / nx, yy, zt + ph, 0.09, 0.07, 0.07, M['stone'], bevel=0.004)
    for j in range(1, ny):
        for xx in (cx0, cx1):
            F.box(xx, cy0 + (cy1 - cy0) * j / ny, zt + ph, 0.07, 0.09, 0.07, M['stone'], bevel=0.004)
    for (f, fx, a) in (('s', y0, xm), ('e', x1, ym), ('n', y1, xm), ('w', x0, ym)):
        F.window(M, f, fx, a, G + 1.62, *F.DIM['window_small'], 'teal', True)         # real small windows
    # the lookout: four posts standing straight on the corner merlons, no cross beams
    zr = zt + 0.5
    for (px, py) in ((x0 + 0.05, y0 + 0.05), (x1 - 0.05, y0 + 0.05), (x0 + 0.05, y1 - 0.05), (x1 - 0.05, y1 - 0.05)):
        F.beam((px, py, zt + ph), (px, py, zr), 0.04, M['timber'])
    before = set(bpy.data.objects)
    F.cyl(xm, ym, zr, (x1 - x0) * 0.8, 0.02, 0.66, M['roof'], seg=4, uv=True)
    turn_about([o for o in bpy.data.objects if o not in before], xm, ym, 0.5)   # edges parallel to the tower
    E.flag(M, xm, ym, zr + 0.6, 0.45, 0.3)
    # purple banners with the big coin, on the south and east faces
    zb = G + 1.05
    with F.anim('banner_s', 'sway', pivot=(xm, y0 - 0.03, zb + 0.27), amp=0.07, period=3.4):
        F.rbox((xm, y0 - 0.025, zb), (0.3, 0.02, 0.5), (0, 0, 0), M['banner'], bevel=0.002)
        F.beam((xm - 0.17, y0 - 0.03, zb + 0.26), (xm + 0.17, y0 - 0.03, zb + 0.26), 0.02, M['timber'])
        coin_emblem(M, 's', y0 - 0.034, xm, zb, 0.115)
    with F.anim('banner_n', 'sway', pivot=(xm, y1 + 0.03, zb + 0.27), amp=0.07, period=3.8):      # a banner on the north face too
        F.rbox((xm, y1 + 0.025, zb), (0.3, 0.02, 0.5), (0, 0, 0), M['banner'], bevel=0.002)
        F.beam((xm - 0.17, y1 + 0.03, zb + 0.26), (xm + 0.17, y1 + 0.03, zb + 0.26), 0.02, M['timber'])
        coin_emblem(M, 'n', y1 + 0.034, xm, zb, 0.115)
    F.door(M, 'w', x0, ym, 0.26, 0.42, G + 0.86, step='planks')                  # from the wall walk into the tower
    F.lantern(M, 'w', x0, ym + 0.2, G + 1.36)
    with F.anim('banner_e', 'sway', pivot=(x1 + 0.03, ym, zb + 0.27), amp=0.07, period=3.0):
        F.rbox((x1 + 0.025, ym, zb), (0.02, 0.3, 0.5), (0, 0, 0), M['banner'], bevel=0.002)
        F.beam((x1 + 0.03, ym - 0.17, zb + 0.26), (x1 + 0.03, ym + 0.17, zb + 0.26), 0.02, M['timber'])
        coin_emblem(M, 'e', x1 + 0.034, ym, zb, 0.115)
    C.climber(M, 'e', x1, ym + 0.38, 0.9, 5)


def counter(M, x, y, goods, face='s', fixed=None, w=1.1):
    """A market counter in front of a house wall under a broad striped awning: a table with
    a raised back tier, both with goods on display. face = the side the counter looks to
    (s, n, e); the wall is behind it."""
    along_x = face in ('s', 'n')
    dx, dy = {'s': (0, 1), 'n': (0, -1), 'e': (-1, 0)}[face]          # toward the wall
    E.market_awning(M, face, fixed, x if along_x else y, w, 0.5, G + 0.74)
    L = w - 0.15

    def pos(u, v):
        return (x + u, y + dy * v) if along_x else (x + dx * v, y + u)

    def blk(v, dep, h, z, mat, ln):
        px, py = pos(0, v)
        F.box(px, py, z, ln if along_x else dep, dep if along_x else ln, h, M[mat], bevel=0.003)

    blk(0, 0.22, 0.2, G, 'timber', L - 0.02)                          # table
    blk(0, 0.24, 0.04, G + 0.2, 'planks', L)
    blk(0, 0.2, 0.2, G, 'timber', L - 0.06)                          # the dark core of the table
    blk(0, 0.24, 0.04, G + 0.2, 'planks', L)
    # a framed body instead of a plain block: inset plank panels on the ends and the front, corner posts, rails
    def blk2(u, v, ln, dep, h, z, mat):
        px, py = pos(u, v)
        F.box(px, py, z, ln if along_x else dep, dep if along_x else ln, h, M[mat], bevel=0.002)
    for su in (-1, 1):
        blk2(su * (L / 2 - 0.012), 0, 0.012, 0.17, 0.13, G + 0.03, 'planks')          # end panels
        for sv in (-1, 1):
            blk2(su * (L / 2 - 0.02), sv * 0.1, 0.034, 0.034, 0.2, G, 'timber')       # corner posts
        blk2(su * (L / 2 - 0.012), 0, 0.02, 0.24, 0.024, G + 0.16, 'timber')          # top rail across the end
        blk2(su * (L / 2 - 0.012), 0, 0.02, 0.24, 0.024, G, 'timber')                 # bottom rail across the end
    blk2(0, -0.1, L - 0.1, 0.012, 0.13, G + 0.03, 'planks')                             # front panel
    blk2(0, -0.1, L - 0.04, 0.02, 0.024, G + 0.16, 'timber')
    blk2(0, -0.1, L - 0.04, 0.02, 0.024, G, 'timber')

    def item(px, py, zz, i):
        if goods == 'crate':
            F.crate(M, px, py, 0.07, i * 0.35, z=zz)
            if i % 2 == 0:
                F.crate(M, px, py, 0.05, i * 0.6 + 0.2, z=zz + 0.14)
        else:
            F.cyl(px, py, zz, 0.055, 0.045, 0.04, M['clay'], seg=10)
            F.ellipsoid(px, py, zz + 0.045, 0.05, 0.05, 0.035, M[('fl_red', 'fl_yel', 'straw')[i % 3]])

    for i in range(5):
        px, py = pos(-L / 2 + 0.07 + i * (L - 0.14) / 4, -0.03)
        item(px, py, G + 0.24, i)


def toll_house(M, x0, x1, y0, y1):
    """A small timber toll booth beside the gate: plank walls, a serving window to the gate
    path, a door to the yard, a tiled gable roof and a coin sign."""
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    zw = G + 0.5
    F.box(xm, ym, G, x1 - x0 + 0.04, y1 - y0 + 0.04, 0.05, M['stone_dk'], bevel=0.006)
    F.box(xm, ym, G + 0.05, x1 - x0, y1 - y0, zw - G - 0.05, M['plaster'], bevel=0.006)
    for (px, py) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        F.beam((px, py, G + 0.05), (px, py, zw), 0.04, M['timber'])
    for z in (G + 0.05, zw - 0.02):
        for yy in (y0, y1):
            F.beam((x0, yy, z), (x1, yy, z), 0.03, M['timber'])
        for xx in (x0, x1):
            F.beam((xx, y0, z), (xx, y1, z), 0.03, M['timber'])
    F.window(M, 's', y0, xm, G + 0.22, *F.DIM['window_small'], 'red', True)
    F.box(xm, y0 - 0.05, G + 0.18, 0.2, 0.08, 0.03, M['planks'], bevel=0.003)             # serving ledge
    F.door(M, 'w', x0, ym, 0.2, 0.34, G + 0.05, step='planks')
    F.lantern(M, 'w', x0, ym + 0.17, G + 0.47)
    F.gable_wall(M, 'e', x1, y0, y1, zw, pitch=38)
    F.gable_wall(M, 'w', x0, y0, y1, zw, pitch=38)
    rr = F.gable_roof(M, xm, ym, zw, x1 - x0, y1 - y0, 'x', M['roof'], oh=0.06, oe=0.1, thick=0.05, pitch=38)
    F.box(x1 - 0.1, ym, rr - 0.16, 0.1, 0.1, 0.34, M['stone'], bevel=0.005)                 # the chimney on the ridge
    F.box(x1 - 0.1, ym, rr + 0.16, 0.13, 0.13, 0.03, M['stone_dk'], bevel=0.004)
    E.coin(M, xm, y0 - 0.1, zw - 0.1, 0.05)                                                 # a coin over the ledge


def xform_about(objs, cx, cy, quarter, scale=1.0):
    """Turn (quarter x 90 degrees) and scale freshly built objects about (cx, cy) at ground level."""
    bpy.context.view_layer.update()
    c = Matrix.Translation((cx, cy, G))
    R = Matrix.Rotation(math.radians(90 * quarter), 4, 'Z') @ Matrix.Diagonal((scale, scale, scale, 1.0))
    T = c @ R @ c.inverted()
    for o in objs:
        o.matrix_world = T @ o.matrix_world


def cart(M, x, y, k=1.5):
    """A big two-wheeled hand cart (pulled toward the south) with spoked wheels, shafts and a
    load of sacks, crates and a barrel - like the one in front of the picture. k = size."""
    zc = G + 0.17 * k
    F.box(x, y, G + 0.19 * k, 0.36 * k, 0.62 * k, 0.035 * k, M['planks'], bevel=0.003)
    for sx in (-1, 1):
        F.rbox((x + sx * 0.17 * k, y, G + 0.25 * k), (0.03, 0.62 * k, 0.1 * k), (0, 0, 0), M['planks'], bevel=0.003)
        F.rbox((x + sx * 0.19 * k, y, G + 0.12 * k), (0.03, 0.1 * k, 0.1 * k), (0, 0, 0), M['timber'], bevel=0.003)
        wx = x + sx * 0.23 * k
        rr = 0.15 * k
        for j in range(14):
            a = j * 2 * math.pi / 14
            F.rbox((wx, y + math.cos(a) * rr, zc + math.sin(a) * rr), (0.04, 0.09 * k, 0.045), (a + math.pi / 2, 0, 0), M['timber'], bevel=0.002)
        for j in range(4):
            a = j * math.pi / 4
            F.beam((wx, y - math.cos(a) * rr, zc - math.sin(a) * rr), (wx, y + math.cos(a) * rr, zc + math.sin(a) * rr), 0.016, M['timber'], bevel=0)
        F.cyl(wx, y, zc - 0.02, 0.03, 0.03, 0.04, M['iron'], seg=8)
        F.beam((x + sx * 0.12 * k, y - 0.3 * k, G + 0.2 * k), (x + sx * 0.12 * k, y - 0.5 * k, G + 0.02), 0.022, M['timber'])
        F.beam((x + sx * 0.12 * k, y + 0.3 * k, G + 0.2 * k), (x + sx * 0.12 * k, y + 0.38 * k, G + 0.32 * k), 0.022, M['timber'])
    zb = G + 0.21 * k
    F.crate(M, x + 0.07 * k, y + 0.17 * k, 0.15 * k, 0.2, z=zb)
    F.crate(M, x - 0.06 * k, y - 0.06 * k, 0.15 * k, 0.5, z=zb)
    F.crate(M, x - 0.06 * k, y - 0.06 * k, 0.12 * k, 0.2, z=zb + 0.15 * k)
    F.barrel(M, x + 0.08 * k, y - 0.22 * k, r=0.09 * k, h=0.22 * k, z=zb)


def torch(M, face, fixed, a, z):
    """A wall torch: an iron bracket, a short stick and a warm flame."""
    F.beam(F.P(face, fixed, a, z, 0.012), F.P(face, fixed, a, z + 0.1, 0.05), 0.016, M['timber'], bevel=0)
    c = F.P(face, fixed, a, z + 0.12, 0.055)
    F.ellipsoid(c.x, c.y, c.z, 0.026, 0.026, 0.045, M['lamp'], seg=10, rings=8)


def corner_post(M, x, y):
    """A small tall corner post of the wall, capped with a stone ball and a gold finial."""
    F.box(x, y, G, 0.16, 0.16, 0.06, M['stone_dk'], bevel=0.006)
    F.box(x, y, G + 0.06, 0.12, 0.12, 0.66, M['stone'], bevel=0.006)
    F.box(x, y, G + 0.72, 0.17, 0.17, 0.04, M['stone_dk'], bevel=0.005)
    F.ellipsoid(x, y, G + 0.82, 0.055, 0.055, 0.06, M['stone'], seg=14, rings=8)
    F.cyl(x, y, G + 0.88, 0.014, 0.01, 0.1, M['gold'], seg=10)
    F.ellipsoid(x, y, G + 1.0, 0.03, 0.03, 0.04, M['gold'], seg=10, rings=8)


def coin_emblem(M, face, fixed, a, z, r):
    """The big coin of the UI icon, built from small cells like the pixel icon: dark outline,
    gold rim, face split on the diagonal (bright gold top-left, brown bottom-right) and a
    square hole with a dark frame. Faces s or e."""
    N = 18
    c = 2 * r / N
    for i in range(N):
        for j in range(N):
            u = (i + 0.5) / N * 2 - 1
            v = (j + 0.5) / N * 2 - 1
            d = (u * u + v * v) ** 0.5
            if d > 1.0:
                continue
            if d > 0.9:
                mat = 'coin_hole'
            elif d > 0.74:
                mat = 'gold'
            elif max(abs(u), abs(v)) < 0.2:
                mat = 'coin_dark'
            elif max(abs(u), abs(v)) < 0.34:
                mat = 'coin_hole'
            else:
                mat = 'coin_y' if v < -0.8 * u - 0.12 else 'coin_br'
            h = 0.012 if mat != 'coin_dark' else 0.004
            lo = a - r + i * c
            zb = z + r - (j + 1) * c
            if face == 'e':
                F.box(fixed + 0.004, lo, zb, h, c, c, M[mat], bevel=0)
            elif face == 'n':
                F.box(lo, fixed + 0.004, zb, c, h, c, M[mat], bevel=0)
            else:
                F.box(lo, fixed - 0.004 - h, zb, c, h, c, M[mat], bevel=0)


def trade_scale(M, x, y):
    """The merchant's balance, clearly a balance: stone plinth, a timber post with a gold ball
    on top, a gold beam with a plumb pointer and finials, three chains to each of two broad
    gold pans - gold coins heaped in one, a stone weight in the other."""
    F.box(x, y, G, 0.34, 0.34, 0.1, M['stone_dk'], bevel=0.008)
    F.box(x, y, G + 0.1, 0.26, 0.26, 0.14, M['stone'], bevel=0.008)
    zt = G + 0.95
    F.beam((x, y, G + 0.24), (x, y, zt), 0.07, M['timber'])
    F.ellipsoid(x, y, zt + 0.1, 0.05, 0.05, 0.05, M['gold2'])
    F.box(x, y, zt - 0.02, 0.1, 0.1, 0.05, M['gold2'], bevel=0.004)
    F.beam((x - 0.38, y, zt + 0.03), (x + 0.38, y, zt + 0.03), 0.04, M['gold2'])
    F.beam((x, y, zt + 0.03), (x, y, zt - 0.2), 0.012, M['iron'], bevel=0)           # the pointer
    for sg in (-1, 1):
        px = x + sg * 0.38
        F.ellipsoid(px + sg * 0.03, y, zt + 0.03, 0.03, 0.03, 0.03, M['gold2'])
        zp = zt - 0.36
        for k in range(3):
            ang = k * 2 * math.pi / 3 + 0.5
            F.beam((px, y, zt + 0.03), (px + math.cos(ang) * 0.15, y + math.sin(ang) * 0.15, zp + 0.03), 0.009, M['iron'], bevel=0)
        F.cyl(px, y, zp, 0.17, 0.12, 0.035, M['gold2'], seg=20)                      # the pan
        F.cyl(px, y, zp + 0.035, 0.17, 0.17, 0.014, M['gold'], seg=20)               # its rim
    for k, (dx, dy) in enumerate(((0, 0), (0.07, 0.03), (-0.06, 0.05), (0.02, -0.07), (-0.05, -0.04))):
        E.coin(M, x - 0.38 + dx, y + dy, G + 0.95 - 0.36 + 0.06 + 0.018 * (k % 3), 0.05)   # heaped coins (left pan)
    F.box(x + 0.38, y, G + 0.95 - 0.36 + 0.05, 0.14, 0.14, 0.12, M['stone_dk'], bevel=0.01)   # the weight (right pan)
    F.crate(M, x + 0.3, y - 0.3, 0.14, 0.3)


def shop(M):
    """The small stone shop east of the gate: rough stone walls, a steep tiled roof (ridge
    east-west), rugs and cloth on the south wall, a spice counter in front, sacks, bowls,
    barrels and a red rug on the ground."""
    x0, x1, y0, y1 = 1.95, 2.92, 0.3, 1.3
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    zw = G + 0.58
    F.box(xm, ym, G, x1 - x0 + 0.05, y1 - y0 + 0.05, 0.06, M['stone_dk'], bevel=0.008)
    F.box(xm, ym, G + 0.06, x1 - x0, y1 - y0, zw - G - 0.06, M['stone'], bevel=0.01)
    F.door(M, 'w', x0, 1.0, 0.26, 0.42, G + 0.06)
    F.lantern(M, 'w', x0, 1.22, G + 0.56)
    F.window(M, 'e', x1, ym, G + 0.34, *F.DIM['window_small'], 'teal', True)
    F.window(M, 'n', y1, xm, G + 0.34, *F.DIM['window_small'], 'red', True)
    # a clean change from stone to plaster: a stone cornice band round the top of the walls and a timber sill under each gable
    F.box(xm, ym, zw - 0.04, x1 - x0 + 0.05, y1 - y0 + 0.05, 0.04, M['stone_dk'], bevel=0.004)
    for xx, sg in ((x1, 1), (x0, -1)):
        F.box(xx + sg * 0.012, ym, zw, 0.03, y1 - y0 + 0.05, 0.035, M['timber'], bevel=0.003)
    F.gable_wall(M, 'e', x1, y0, y1, zw, pitch=38)
    F.gable_wall(M, 'w', x0, y0, y1, zw, pitch=38)
    F.gable_roof(M, xm, ym, zw, x1 - x0, y1 - y0, 'x', M['roof'], oh=0.14, oe=0.14, pitch=38)
    F.window(M, 'w', x0, 0.55, G + 0.34, *F.DIM['window_small'], 'teal', True)         # a window on the yard wall
    toll_house(M, 2.12, 2.6, 0.04, 0.3)                          # the toll booth beside the gate
    E.basket(M, 1.75, 0.12, 1.4, 'fl_yel')
    F.barrel(M, 1.95, 1.8, r=0.09, h=0.22)


def build():
    random.seed(23)
    T.PITCH = 40.0                         # calmer roofs, like the picture
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    M.setdefault('coin_in', F.plain('coin_in', '#e08a1c', rough=0.4, metal=0.6, bump=0))
    M.setdefault('coin_hole', F.plain('coin_hole', '#4a2a10', rough=0.7, bump=0))
    M.setdefault('coin_y', F.plain('coin_y', '#ffd23a', rough=0.4, metal=0.5, bump=0))
    M.setdefault('coin_br', F.plain('coin_br', '#8b4a0c', rough=0.6, bump=0))
    M.setdefault('coin_dark', F.plain('coin_dark', '#20120a', rough=0.8, bump=0))
    ex, _ = F.entrance_point(W, H, 'e', 2)
    # --- the big half-timbered house (west, behind the left house): ridge north-south, its
    # gable to the south, the long side with the door to the yard --------------------------------
    r = T.wing(M, -2.8, -1.2, 0.05, 2.85, 'y', doors=[('e', 0.7, 0.26, 0.44)], tall=1.3, win_dz=0.46, wstep=0.8, jstep=0.2, jskip_e=[(2.0, 2.95)],
               skip=[('e', 2.55, 0.3), ('s', -2.0, 0.5)], extra_holes=[('e', 2.55, 0.3)], skip_up=NO_UP,
               stone_skip=[('e', 0.7, 0.45), ('e', 1.5, 0.5)])
    F.chimney(M, -2.0, 1.9, r - 0.12, 0.6)
    F.box(-2.0, 2.825, G, 1.4, 0.15, T.BASE_H, M['stone'], bevel=0.008)             # the foundation of the house reaches the arcade wall
    off_, _ = F.timber_off('e', F.on_grid(-1.2), 0.04)                      # a horizontal beam above the windows
    F.beam(F.P('e', F.on_grid(-1.2), 0.07, G + 1.64, off_), F.P('e', F.on_grid(-1.2), 2.83, G + 1.64, off_), 0.04, M['timber'])
    # market counters along its east wall, striped awnings pitched from the wall
    counter(M, -0.82, 1.55, 'crate', 'e', fixed=-1.2)
    for (x, y, rr) in ((-0.45, 0.2, 0.1), (-0.62, 0.15, 0.09), (-0.35, 0.3, 0.1)):
        F.barrel(M, x, y, r=rr, h=rr * 2.5)
    F.crate(M, -0.5, 1.9, 0.18, 0.2)
    F.crate(M, -0.5, 1.9, 0.14, 0.7, z=G + 0.18)
    F.crate(M, -0.35, 1.55, 0.16, 0.4)
    E.flag(M, -2.05, 0.3, r - 0.08, 0.5, 0.3)
    F.lantern(M, 'e', -1.3, 0.92, G + 0.55)                                  # light by the yard door
    # --- the left house with its cross wing (SW) -------------------------------------------------
    T.wing(M, -2.8, -0.95, -2.4, -0.95, 'x', doors=[('s', -1.5, 0.26, 0.44), ('e', -1.575, 0.26, 0.44)], tall=0.85,
           skip=[('s', -1.5, 0.45), ('e', -1.575, 0.45), ('n', -1.875, 0.6)], skip_up=NO_UP, wstep=0.8, jstep=0.2, oh=0.1)
    # the link between the two houses: a low timber storey under its own roof whose ridge ends inside the left house's roof
    # and whose north end stands against the big house wall; no windows, no extra beams, no overhang
    T.wing(M, -2.55, -1.85, -1.05, 0.05, 'y', tall=0.55, passage=(GY, 0.34, 0.54), skip=[('e', -0.5, 9), ('w', -0.5, 9)],
           skip_up=NO_UP, oh=0.1, oe=0.0, wstep=0.8, jstep=0.2,
           stone_skip=[('e', GY, 0.4), ('w', GY, 0.4)])
    zl0 = G + T.BASE_H                                  # a corner post where the link meets each house, like on the east side
    for cy in (-0.95 + 0.03, 0.05 - 0.03):
        for cx in (F.on_grid(-2.55) - 0.012, F.on_grid(-1.85) + 0.012):      # proud of the plaster, like the frame posts, both ends of the link
            F.box(cx, cy, zl0, 0.05, 0.05, 0.55, M['timber'], bevel=0.003)
    # the gate of the passage (the official entrance for the road): both leaves open outward, hung on the arch jambs
    for sg in (-1, 1):
        E.arched_gate_leaf(M, -2.54, GY + sg * 0.2, 0.17, 0.5, 0.0)
        F.lantern(M, 'w', -2.45, GY + sg * 0.3, G + 0.66)
    counter(M, -2.2, -2.74, 'fruit', 's', fixed=-2.4)
    F.barrel(M, -1.0, -2.85, r=0.1, h=0.26)
    F.crate(M, -2.95, -2.0, 0.2, 0.2)
    F.crate(M, -2.95, -2.0, 0.17, 0.6, z=G + 0.2)
    F.crate(M, -2.95, -2.0, 0.14, 0.1, z=G + 0.37)
    F.crate(M, -2.95, -1.7, 0.17, 0.3)
    F.barrel(M, -2.75, -2.1, r=0.1, h=0.26)
    F.barrel(M, -2.9, -1.4, r=0.1, h=0.26)
    E.basket(M, -2.95, -1.1, 1.5, 'fl_red')
    F.lantern(M, 's', -2.3, -1.28, G + 0.55)                                 # light by the doors of the left house
    F.lantern(M, 'e', -1.05, -1.35, G + 0.55)
    # --- the arcade (north) with the wall walk and hoist, up to the tower ------------------------
    arcade(M, -1.3, 2.1, 2.05, 2.9)
    corner_tower(M, 2.1, 3.0, 1.95, 2.9)
    shop(M)
    # --- the gate (east): stone piers, a timber beam, the big sign, an open leaf; the ivy wall stub
    gx = 2.9
    for dy in (-0.5, 0.5):
        F.box(gx, GY + dy, G, 0.16, 0.16, 1.25, M['stone'], bevel=0.008)
        F.box(gx, GY + dy, G, 0.2, 0.2, 0.06, M['stone_dk'], bevel=0.008)
    F.box(gx, GY, G + 1.18, 0.18, 1.2, 0.1, M['timber'], bevel=0.005)
    F.lantern(M, 'w', gx - 0.08, GY + 0.5, G + 0.5)
    sign_board(M, gx + 0.1, GY, G + 0.9)
    E.arched_gate_leaf(M, 2.56, GY - 0.38, 0.5, 0.82, 0.0)
    E.arched_gate_leaf(M, 2.56, GY + 0.385, 0.5, 0.82, 0.0)
    # --- thin stone wall: tower -> shop -> gate -> south -> left house; and the west gap ------------
    def thin(x0, x1, y0, y1):
        F.box((x0 + x1) / 2, (y0 + y1) / 2, G, x1 - x0, y1 - y0, 0.5, M['stone'], bevel=0.008)
        F.box((x0 + x1) / 2, (y0 + y1) / 2, G + 0.5, x1 - x0 + 0.03, y1 - y0 + 0.03, 0.04, M['stone_dk'], bevel=0.004)
    wt = 0.12
    wx = 2.68                                                   # the east wall line: the shop stands out
    thin(wx - wt / 2, wx + wt / 2, 1.2, 2.0)                    # tower <-> shop (into both)
    thin(wx - wt / 2, wx + wt / 2, -0.02, 0.4)                  # shop <-> gate pier (same thin wall)
    thin(wx - wt / 2, gx, 0.0 - 0.08, 0.0 + 0.08)               # a stub into the pier
    thin(wx - wt / 2, wx + wt / 2, -2.3, GY - 0.5 + 0.04)         # gate pier -> south corner (same thin wall)
    thin(wx - wt / 2, gx, GY - 0.5 - 0.08, GY - 0.5 + 0.08)     # a stub into the pier
    thin(-1.07, wx + wt / 2, -2.3, -2.3 + wt)                    # south side, flush with the base of the left house
    corner_post(M, wx, -2.3 + wt / 2)
    C.climber(M, 'w', wx - wt / 2, -2.0, 0.5, 2)
    C.climber(M, 'e', wx + wt / 2, 1.6, 0.5, 3)
    C.climber(M, 's', -2.3, 2.35, 0.5, 4)
    for (fc, fx, aa, hh, sd) in (('s', -2.3, -0.55, 0.5, 6), ('s', -2.3, 2.0, 0.45, 7), ('n', -2.3 + wt, 0.1, 0.5, 8), ('n', -2.3 + wt, 2.2, 0.45, 9),
                                 ('e', wx + wt / 2, -2.1, 0.5, 10), ('e', wx + wt / 2, -1.6, 0.4, 11), ('e', wx + wt / 2, 0.2, 0.45, 12),
                                 ('w', wx - wt / 2, -1.5, 0.5, 13), ('w', wx - wt / 2, 1.65, 0.5, 14), ('s', 1.95, 2.85, 1.3, 15)):
        C.climber(M, fc, fx, aa, hh, sd)
    F.door(M, 'e', F.on_grid(-1.2), 2.55, 0.26, 0.42, G + 0.86, step='planks')     # from the wall walk into the main house
    F.lantern(M, 'e', F.on_grid(-1.2), 2.3, G + 1.36)                              # light at the wall-walk door
    # --- the open shed beside it, goods under it --------------------------------------------------
    open_shed(M, 0.7, 2.1, -1.75, -0.85)
    # --- the yard: the merchant's balance, a loaded cart, barrels, crates, baskets, jars ----------
    # --- the paths of the courtyard: passage <-> gate, to the arch stalls and to the shed -----------
    F.cobble_path(M, [(-3.0, GY), (-1.8, GY), (0.5, GY), (2.8, GY)], seed=7)
    F.cobble_path(M, [(0.5, GY), (0.5, 1.8)], seed=8)
    F.cobble_path(M, [(1.4, GY), (1.4, -0.85)], seed=9)
    F.cobble_path(M, [(-1.0, 0.7), (0.5, 0.7)], seed=10)
    before = set(bpy.data.objects)                         # the big cart stands OUTSIDE the south wall
    cart(M, -0.1, -1.6, k=1.2)
    turn_about([o for o in bpy.data.objects if o not in before], -0.1, -1.6, 1)
    F.barrel(M, 2.15, -2.62, r=0.1, h=0.25)
    E.handcart(M, 0.8, -2.72, 0.0)
    E.cloth_rack(M, 1.2, -0.1, 0.0) if False else None
    E.basket(M, 1.2, 1.4, 1.5, 'fl_red')
    F.bush(M, -0.4, -2.75, 0.15, 31)
    F.flower_patch(M, -0.4, 0.1, 4, ['fl_red', 'fl_yel'], 5)
    return M
