"""The gold transport (Geldtransporter): a medieval armoured treasure wagon standing by itself on its prop stand (no horses, no people).

A closed, iron-banded timber body on four spoked iron-tyred wheels, barred slit windows, a
side door with a big padlock and the coin emblem, a gold-trimmed roof with two strapped
chests and a swallow-tail guild banner, a coachman's bench in front (empty: no people),
a pole with a prop stand. Faces +x (east), the long side with the
door faces south, so view 0 of the review sheet shows the door.

PREVIEW ONLY (not a game building): it uses the building pipeline just to get the review
sheet:  blender -b -P make_building.py -- gold_wagon --sheet --samples 24
"""
import math

import fw_kit as F
import civic_kit as C
import era1_common as E

G = F.G
ID = 'gold_wagon'
W, H = 3, 2
ENTRANCE = ('s', 0)
HEADROOM = 0.5
CHIMNEY = (0.0, 0.0, G + 0.8)
WALKWAY_TO = []

M = {}

BX0, BX1 = -0.6, 0.3           # the body, along x
BY = 0.2                       # half width
ZF = 0.2                       # floor (top of the chassis)
ZT = 0.64                      # wall top


def bx(x0, x1, y0, y1, z0, z1, mat, bevel=0.005):
    F.box((x0 + x1) / 2, (y0 + y1) / 2, G + z0, x1 - x0, y1 - y0, z1 - z0, M[mat], bevel=bevel)


def coin_emblem_s(a, z, r, fixed):
    """The UI coin, cell by cell, on a south face (looking toward -y)."""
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
            F.box(a - r + i * c, fixed - 0.004 - h, z + r - (j + 1) * c, c, h, c, M[mat], bevel=0)


def wheel(wx, wy, r, k=1.0):
    """A spoked wheel in the x-z plane at y = wy: timber felloe, iron tyre, 8 spokes, hub, nut."""
    zc = G + r
    n = 18
    for j in range(n):
        a = j * 2 * math.pi / n
        F.rbox((wx + math.cos(a) * r, wy, zc + math.sin(a) * r), (2 * math.pi * r / n * 1.15, 0.05 * k, 0.045 * k),
               (0, -(a + math.pi / 2), 0), M['timber'], bevel=0.003)
        F.rbox((wx + math.cos(a) * (r + 0.02), wy, zc + math.sin(a) * (r + 0.02)), (2 * math.pi * r / n * 1.15, 0.058 * k, 0.022),
               (0, -(a + math.pi / 2), 0), M['iron'], bevel=0.002)
    for j in range(8):
        a = j * math.pi / 4
        F.beam((wx, wy, zc), (wx + math.cos(a) * r, wy, zc + math.sin(a) * r), 0.036 * k, M['timber'], bevel=0.002)
    F.ellipsoid(wx, wy, zc, 0.05 * k, 0.045 * k, 0.05 * k, M['iron'], seg=12, rings=8)
    F.ellipsoid(wx, wy + (-0.03 if wy < 0 else 0.03) * k, zc, 0.022 * k, 0.014, 0.022 * k, M['gold2'], seg=8, rings=6)


def chassis():
    bx(BX0 - 0.05, BX1 + 0.05, -BY - 0.02, BY + 0.02, ZF - 0.06, ZF, 'timber')
    for sy in (-1, 1):
        bx(BX0 - 0.08, BX1 + 0.08, sy * (BY - 0.02) - 0.02, sy * (BY - 0.02) + 0.02, ZF - 0.12, ZF - 0.06, 'planks')
    # axles
    for ax, r in ((BX0 + 0.14, 0.16), (BX1 - 0.12, 0.125)):
        F.beam((ax, -BY - 0.06, G + r), (ax, BY + 0.06, G + r), 0.04, M['iron'], bevel=0.002)
        for sy in (-1, 1):
            wheel(ax, sy * (BY + 0.05), r, 1.0 if r > 0.14 else 0.9)
    # mudguards over the rear wheels are left off; a step under the door
    bx(-0.28, -0.04, -BY - 0.07, -BY, ZF - 0.04, ZF + 0.0, 'planks')


def pb(x0, x1, z0, z1, sy, depth, mat, y_in=0.0, bevel=0.003):
    """A plate on the side wall (sy = -1 south, +1 north): from the wall out by `depth`."""
    ya, yb = sorted((sy * (BY + y_in), sy * (BY + depth)))
    bx(x0, x1, ya, yb, z0, z1, mat, bevel=bevel)


def coin_side(a, z, r, sy, depth):
    """The UI coin on a side wall (south looks toward -y, north toward +y)."""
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
                mat = 'coin_y' if (v < -0.8 * u - 0.12) == (sy < 0) else 'coin_br'
            h = 0.012 if mat != 'coin_dark' else 0.004
            x = a - r + i * c if sy < 0 else a + r - (i + 1) * c
            y0 = sy * (BY + depth) + (-h if sy < 0 else 0.0)
            F.box(x, y0 + (0.0 if sy < 0 else 0.0), G + z + r - (j + 1) * c, c, h, c, M[mat], bevel=0)


def barred_window(sy, xc, w=0.2, h=0.15, z0=ZF + 0.2):
    """A real barred window: iron frame, glowing pane, vertical bars with gaps between them, one cross rail, a sill."""
    ft = 0.03
    pb(xc - w / 2 - ft, xc + w / 2 + ft, z0 - ft, z0, sy, 0.034, 'iron')               # frame
    pb(xc - w / 2 - ft, xc + w / 2 + ft, z0 + h, z0 + h + ft, sy, 0.034, 'iron')
    pb(xc - w / 2 - ft, xc - w / 2, z0, z0 + h, sy, 0.034, 'iron')
    pb(xc + w / 2, xc + w / 2 + ft, z0, z0 + h, sy, 0.034, 'iron')
    pb(xc - w / 2, xc + w / 2, z0, z0 + h, sy, 0.026, 'pane_glow', bevel=0)           # the glowing pane
    nb = 3
    for i in range(nb):
        x = xc - w / 2 + (i + 0.5) * w / nb
        pb(x - 0.01, x + 0.01, z0, z0 + h, sy, 0.05, 'bar_black', y_in=0.026, bevel=0.001)
    pb(xc - w / 2, xc + w / 2, z0 + h * 0.5 - 0.012, z0 + h * 0.5 + 0.012, sy, 0.05, 'bar_black', y_in=0.026, bevel=0.001)
    pb(xc - w / 2 - 0.04, xc + w / 2 + 0.04, z0 - ft - 0.025, z0 - ft, sy, 0.05, 'gold2')   # sill


def door_side(sy, xc, w=0.2):
    """Double door in an iron frame, big padlock, the coin."""
    z0, z1 = ZF + 0.05, ZT - 0.05
    pb(xc - w / 2 - 0.03, xc + w / 2 + 0.03, z0 - 0.02, z1 + 0.03, sy, 0.03, 'iron')
    for (a0, a1) in ((xc - w / 2, xc - 0.006), (xc + 0.006, xc + w / 2)):
        pb(a0, a1, z0, z1, sy, 0.04, 'planks', y_in=0.0)
    pb(xc - 0.008, xc + 0.008, z0, z1, sy, 0.045, 'iron')
    for z in (z0 + 0.06, z1 - 0.07):                                                  # hinges / straps across both leaves
        pb(xc - w / 2, xc + w / 2, z, z + 0.035, sy, 0.05, 'steel')
    coin_side(xc, (z0 + z1) / 2 + 0.03 - G + G, 0.08, sy, 0.04)
    pb(xc - 0.03, xc + 0.03, z0 + 0.11, z0 + 0.18, sy, 0.075, 'iron', y_in=0.05, bevel=0.005)   # padlock
    pb(xc - 0.012, xc + 0.012, z0 + 0.135, z0 + 0.16, sy, 0.085, 'gold2', y_in=0.075, bevel=0.001)


def body():
    bx(BX0, BX1, -BY, BY, ZF, ZT, 'timber')                                           # the core
    posts = [BX0, -0.3, 0.0, BX1]
    for sy in (-1, 1):
        pb(BX0, BX1, ZF + 0.04, ZT - 0.05, sy, 0.012, 'planks', bevel=0.002)          # plank infill
        for x in posts:                                                               # steel posts frame three bays
            pb(x - 0.022 if x > BX0 else x, x + 0.022 if x < BX1 else x, ZF, ZT, sy, 0.03, 'steel') if False else \
                pb(max(x - 0.022, BX0), min(x + 0.022, BX1), ZF, ZT, sy, 0.03, 'steel')
        pb(BX0, BX1, ZF, ZF + 0.04, sy, 0.04, 'gold2')                                # gold base rail
        pb(BX0, BX1, ZT - 0.05, ZT, sy, 0.04, 'gold2')                                # gold top rail
        pb(BX0, BX1, ZF + 0.17, ZF + 0.19, sy, 0.025, 'steel')                        # a belt rail under the windows
        door_side(sy, (posts[1] + posts[2]) / 2)
        barred_window(sy, (posts[0] + posts[1]) / 2, w=0.2)
        barred_window(sy, (posts[2] + posts[3]) / 2, w=0.2)
    # front (east): plain steel-plated wall; rear (west): small double door with padlock
    bx(BX1, BX1 + 0.025, -BY, BY, ZF, ZT, 'steel', bevel=0.003)
    bx(BX1, BX1 + 0.04, -BY, BY, ZF, ZF + 0.04, 'gold2')
    bx(BX1, BX1 + 0.04, -BY, BY, ZT - 0.05, ZT, 'gold2')
    bx(BX0 - 0.03, BX0, -0.11, 0.11, ZF + 0.05, ZT - 0.05, 'iron', bevel=0.003)
    bx(BX0 - 0.012, BX0, -0.1, 0.1, ZF + 0.07, ZT - 0.07, 'planks', bevel=0.003)
    F.rbox((BX0 - 0.03, 0.0, G + ZF + 0.14), (0.03, 0.05, 0.06), (0, 0, 0), M['iron'], bevel=0.004)


def roof():
    """A clean low gabled steel roof with a gold ridge and gold eave trim, one guild flag at the rear."""
    zr = ZT
    span = 2 * BY + 0.08
    rise = 0.09
    ang = math.atan2(rise, span / 2)
    ln = math.hypot(span / 2, rise)
    for sg in (-1, 1):
        F.rbox(((BX0 + BX1) / 2, sg * span / 4, G + zr + rise / 2 + 0.015), (BX1 - BX0 + 0.08, ln + 0.02, 0.04),
               (-sg * ang, 0, 0), M['planks'], bevel=0.004)
        F.beam((BX0 - 0.04, sg * (span / 2 - 0.004), G + zr + 0.012), (BX1 + 0.04, sg * (span / 2 - 0.004), G + zr + 0.012), 0.032, M['timber'], bevel=0.003)
    F.beam((BX0 - 0.04, 0, G + zr + rise + 0.035), (BX1 + 0.04, 0, G + zr + rise + 0.035), 0.05, M['gold2'], bevel=0.005)
    px, py = BX0 + 0.05, -BY + 0.02
    F.beam((px, py, G + zr + 0.0), (px, py, G + zr + 0.42), 0.022, M['timber'], bevel=0.002)
    F.ellipsoid(px, py, G + zr + 0.44, 0.02, 0.02, 0.02, M['gold2'], seg=8, rings=6)
    with F.anim('wag_flag', 'sway', pivot=(px, py, G + zr + 0.4), amp=0.3, period=2.2):
        F.rbox((px + 0.12, py, G + zr + 0.3), (0.22, 0.012, 0.14), (0, 0, 0), M['banner'], bevel=0.002)
        for dz in (-0.06, 0.02):
            F.rbox((px + 0.255, py, G + zr + 0.3 + dz), (0.09, 0.012, 0.05), (0, 0, 0), M['banner'], bevel=0.002)
        F.ellipsoid(px + 0.1, py, G + zr + 0.3, 0.04, 0.016, 0.04, M['gold2'], seg=12, rings=6)


def bench():
    """The coachman's bench on a frame at the front, empty; a lantern on a post beside it."""
    x0, x1 = BX1 + 0.03, BX1 + 0.15
    yb = BY - 0.06                                                              # a smaller seat: narrower than the body
    bx(x0, x1, -yb, yb, ZF - 0.02, ZF + 0.02, 'planks')
    for sy in (-1, 1):
        for xx in (x0 + 0.02, x1 - 0.02):
            F.beam((xx, sy * (yb - 0.03), G + ZF - 0.02), (xx, sy * (yb - 0.03), G + ZF + 0.2), 0.035, M['timber'])
    bx(x0, x1, -yb + 0.02, yb - 0.02, ZF + 0.2, ZF + 0.235, 'planks')          # the seat
    bx(x0, x0 + 0.03, -yb + 0.02, yb - 0.02, ZF + 0.235, ZF + 0.36, 'planks')   # the back
    F.beam((x1 - 0.03, yb - 0.03, G + ZF + 0.2), (x1 - 0.03, yb - 0.03, G + ZF + 0.5), 0.022, M['iron'], bevel=0)
    F.ellipsoid(x1 - 0.03, yb - 0.03, G + ZF + 0.52, 0.03, 0.03, 0.04, M['lamp'], seg=10, rings=8)


def pole():
    # the pole (no horses): it rests on a little prop stand so the wagon stands by itself
    px1 = BX1 + 0.5
    F.beam((BX1 + 0.12, 0, G + ZF - 0.04), (px1, 0, G + 0.16), 0.045, M['timber'], bevel=0.003)
    F.beam((px1 - 0.05, -0.05, G + 0.2), (px1 + 0.02, 0.05, G + 0.2), 0.035, M['timber'], bevel=0.003)   # the cross-bar handle
    for sy in (-1, 1):
        F.beam((px1 - 0.12, sy * 0.05, G + 0.0), (px1 - 0.12, sy * 0.05, G + 0.17), 0.03, M['timber'], bevel=0.003)   # prop stand
    F.beam((px1 - 0.12, -0.05, G + 0.12), (px1 - 0.12, 0.05, G + 0.12), 0.026, M['timber'], bevel=0.003)


def parts():
    chassis()
    body()
    roof()
    bench()
    pole()


def place(Mv, ox, oy):
    """Build the wagon into another building's scene (its materials Mv), moved by (ox, oy)."""
    import bpy
    global M
    M = Mv
    P = F.plain
    M.setdefault('steel', P('steel', '#7f8991', rough=0.45, metal=0.7, bump=0))
    M.setdefault('bar_black', P('bar_black', '#0c0c0e', rough=0.5, metal=0.3, bump=0))
    for k, c in (('coin_hole', '#4a2a10'), ('coin_y', '#ffd23a'), ('coin_br', '#8b4a0c'), ('coin_dark', '#20120a')):
        M.setdefault(k, P(k, c, rough=0.5, bump=0))
    n0 = len(F.ANIMS)
    before = set(bpy.data.objects)
    parts()
    for o in bpy.data.objects:
        if o not in before:
            o.location.x += ox
            o.location.y += oy
    for s in F.ANIMS[n0:]:
        p = s['pivot']
        s['pivot'] = (p[0] + ox, p[1] + oy, p[2])


def build():
    global M
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    P = F.plain
    M['steel'] = P('steel', '#7f8991', rough=0.45, metal=0.7, bump=0)
    M['bar_black'] = P('bar_black', '#0c0c0e', rough=0.5, metal=0.3, bump=0)
    for k, c in (('coin_hole', '#4a2a10'), ('coin_y', '#ffd23a'), ('coin_br', '#8b4a0c'), ('coin_dark', '#20120a')):
        M.setdefault(k, P(k, c, rough=0.5, bump=0))
    parts()
    return M
