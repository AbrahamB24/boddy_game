"""The Scout Post, 1:1 after the user's concept picture (2026-12-21): a walled expedition yard.

Camera looks from +x/-y: the picture's LEFT corner is SW, TOP corner NW, RIGHT corner NE, BOTTOM corner SE.

  * SW: the hot-air balloon on a round stone platform with winches, a crane with a hanging crate,
    a rope-ring frame, crates, barrels, a deflated envelope on the ground.
  * N: the half-timbered house (L: west wing + north wing, dormers, chimney), the square stone
    tower in front of its east end with an open timber lookout (telescope) under a pointed roof
    and a flag, a small tile-roofed house with an outside stair beside it.
  * NE/E: the observatory house with an octagonal stone tower carrying a brass armillary sphere;
    a plank lean-to with covered wagons, more wagons and horses, a little stone hut.
  * middle: a stone compass rose; a cartographer's canopy with map table, globe and telescope.
  * S: the stone yard wall with piers and the gate (open leaves), a tent, camp fires, a tool rack.

Footprint 6 x 6, the gate in the south wall (cell 3). ONE straight cobbled path runs from it north.
"""
import math
import random

import bpy

import fw_kit as F
import civic_kit as C
import town_kit as T
import era1_common as E
import flag_fountain_kit as FK

G = F.G
V = F.VOX
ID = 'scout_post'
W, H = 6, 6
SHIP_MAX_W = 1250
ENTRANCE = ('s', 3)                  # x = +0.5
HEADROOM = 1.0                       # minimum only: the frame grows to hold the model; higher values only shipped an empty band (2026-12-25)
CHIMNEY = (-1.9, 1.9, G + 2.1)
WALKWAY_TO = [(3, 5), (3, 4), (3, 3), (3, 2), (2, 3), (4, 3), (2, 4), (4, 4), (4, 2)]   # cy counts from the NORTH

M = {}
GX = 0.5                              # the gate's x
WALL_H = 0.38
WT = 0.15
WS, WN, WW, WE = -2.92, 2.92, -2.92, 2.92     # wall centre lines (south, north, west, east)


def g(v):
    return F.on_grid(v)


def bx(x0, x1, y0, y1, z0, z1, mat, bevel=0.006):
    F.box((x0 + x1) / 2, (y0 + y1) / 2, G + z0, x1 - x0, y1 - y0, z1 - z0, M[mat], bevel=bevel)


def materials():
    global M
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    M['stone_lt'] = F.tex_mat('stone_lt', 'old_stone_wall', 1.2, tint=(1.25, 1.15, 1.0), sat=0.85, val=1.55,
                              nstr=1.0, vary=0.05)
    M['pave'] = F.tex_mat('pave', 'old_stone_wall', 1.2, tint=(1.15, 1.12, 1.06), sat=0.45, val=1.3, nstr=0.6,
                          vary=0.06)
    M['wood_pl'] = F.plain('wood_pl', '#8a5a34', rough=0.85, bump=0.2, bump_scale=90, vary=0.05)
    M['bal_red'] = F.plain('bal_red', '#c8602f', rough=0.85, bump=0.15, bump_scale=120, vary=0.03)
    M['bal_cream'] = F.plain('bal_cream', '#eadcb6', rough=0.85, bump=0.15, bump_scale=120, vary=0.03)
    M['bal_tape'] = F.plain('bal_tape', '#5a3a22', rough=0.85, bump=0.15, bump_scale=120, vary=0.03)
    M['bal_purple'] = F.plain('bal_purple', '#2a8c8a', rough=0.85, bump=0.15, bump_scale=120, vary=0.03)
    M['rose_a'] = F.plain('rose_a', '#c4694a', rough=0.8, bump=0.1, vary=0.05)
    M['rose_b'] = F.plain('rose_b', '#e8d6aa', rough=0.8, bump=0.1, vary=0.05)
    M['rose_c'] = F.plain('rose_c', '#7d5a3c', rough=0.8, bump=0.1, vary=0.05)
    M['rose_n'] = F.plain('rose_n', '#b22a2a', rough=0.8, bump=0.1, vary=0.05)
    M['brass'] = F.plain('brass', '#e0b13a', rough=0.3, metal=1.0, bump=0)
    M['cover'] = F.plain('cover', '#e4dcc6', rough=0.95, bump=0.3, bump_scale=140, vary=0.04)
    M['horse_b'] = F.plain('horse_b', '#8a4a26', rough=0.85, bump=0.1, vary=0.06)
    M['horse_g'] = F.plain('horse_g', '#c8c2b4', rough=0.85, bump=0.1, vary=0.06)
    M['horse_d'] = F.plain('horse_d', '#4a2c1a', rough=0.85, bump=0.1, vary=0.06)


# ── small shared parts ───────────────────────────────────────────────────────────────────
def torus(x, y, z, R, r, rot, mat, major=24, minor=8):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=major, minor_segments=minor,
                                     location=(x, y, z), rotation=rot)
    ob = bpy.context.active_object
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def striped_ellipsoid(x, y, z, rx, ry, rz, gores=12, seg=24, rings=18, egg=0.0, band=None, cap=True, axis_z=True):
    """An envelope: alternating burgundy / cream gores, a purple band, a burgundy crown."""
    ob = F.ellipsoid(x, y, z, rx, ry, rz, M['bal_red'], seg=seg, rings=rings, egg=egg)
    ob.data.materials.append(M['bal_cream'])
    ob.data.materials.append(M['bal_purple'])
    for p in ob.data.polygons:
        c = p.center
        ang = math.atan2(c.y, c.x)
        gi = int(((ang + math.pi) / (2 * math.pi)) * gores) % gores
        idx = gi % 2
        zn = c.z / rz
        if band and band[0] <= zn <= band[1]:
            idx = 2
        elif cap and zn > 0.78:
            idx = 0
        p.material_index = idx
        p.use_smooth = True
    return ob


def ring_flat(x, y, z, R, w, mat, h=0.02):
    """A flat ring (annulus) of width w: a dark disc with a smaller disc of the floor on top is not possible, so segments."""
    n = max(24, int(R * 60))
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        F.rbox((x + R * math.cos(a), y + R * math.sin(a), z + h / 2), (2 * math.pi * R / n + 0.012, w, h), (0, 0, a + math.pi / 2), M[mat], bevel=0)


def horse(x, y, rot, mat='horse_b', s=1.0, head_down=False):
    """A horse about 0.5 tile long (nose along +x before rot)."""
    c, sn = math.cos(rot), math.sin(rot)

    def at(dx, dy=0.0, z=0.0):
        return (x + (c * dx - sn * dy) * s, y + (sn * dx + c * dy) * s, G + z * s)
    F.ellipsoid(*at(0, 0, 0.2), 0.2 * s, 0.085 * s, 0.1 * s, M[mat], tilt=(0, 0, rot))
    for dx in (-0.14, 0.14):
        for dy in (-0.045, 0.045):
            p = at(dx, dy, 0)
            F.beam((p[0], p[1], G), (p[0], p[1], G + 0.17 * s), 0.035 * s, M[mat], bevel=0.002)
            F.box(p[0], p[1], G, 0.04 * s, 0.04 * s, 0.025 * s, M['horse_d'], bevel=0.002)
    p0, p1 = at(0.17, 0, 0.24), at(0.28, 0, 0.38 if not head_down else 0.2)
    F.beam(p0, p1, 0.07 * s, M[mat], bevel=0.004)
    q = at(0.33, 0, 0.38 if not head_down else 0.17)
    F.ellipsoid(*q, 0.07 * s, 0.04 * s, 0.045 * s, M[mat], tilt=(0, 0, rot))
    t0, t1 = at(-0.2, 0, 0.24), at(-0.27, 0, 0.12)
    F.beam(t0, t1, 0.03 * s, M['horse_d'], bevel=0.002)
    m0, m1 = at(0.18, 0, 0.3), at(0.27, 0, 0.42 if not head_down else 0.25)
    F.beam(m0, m1, 0.03 * s, M['horse_d'], bevel=0.002)


def wall(axis, fixed, a0, a1):
    if a1 - a0 < 0.02:
        return
    if axis == 'x':
        bx(a0, a1, fixed - WT / 2, fixed + WT / 2, 0, WALL_H, 'stone')
        bx(a0, a1, fixed - WT / 2 - 0.02, fixed + WT / 2 + 0.02, WALL_H, WALL_H + 0.04, 'stone_lt', 0.004)
    else:
        bx(fixed - WT / 2, fixed + WT / 2, a0, a1, 0, WALL_H, 'stone')
        bx(fixed - WT / 2 - 0.02, fixed + WT / 2 + 0.02, a0, a1, WALL_H, WALL_H + 0.04, 'stone_lt', 0.004)


def pier(x, y, h=0.56, lamp=False):
    bx(x - 0.09, x + 0.09, y - 0.09, y + 0.09, 0, h, 'stone')
    bx(x - 0.12, x + 0.12, y - 0.12, y + 0.12, h, h + 0.05, 'stone_lt', 0.004)
    bx(x - 0.07, x + 0.07, y - 0.07, y + 0.07, h + 0.05, h + 0.09, 'stone', 0.003)
    if lamp:
        F.cyl(x, y, G + h + 0.09, 0.04, 0.03, 0.03, M['iron'], seg=8)
        F.ellipsoid(x, y, G + h + 0.14, 0.035, 0.035, 0.045, M['lamp'], seg=8, rings=6)


def gate():
    """The south gate: two piers, a timber lintel, both leaves swung open INWARD along the wall."""
    for sx in (-1, 1):
        pier(GX + sx * 0.5, WS, h=0.9, lamp=True)
    bx(GX - 0.41, GX + 0.41, WS - 0.06, WS + 0.06, 0.76, 0.84, 'timber', 0.004)
    for sx in (-1, 1):
        # an open leaf, hinged on the pier's inner face with two strap hinges, swung 78 deg into the yard
        hx, hy = GX + sx * 0.38, WS - 0.06
        phi = math.radians(78)
        dx, dy = -sx * math.cos(phi), math.sin(phi)
        ln = 0.4
        rot = math.atan2(dy, dx)
        F.rbox((hx + dx * ln / 2, hy + dy * ln / 2, G + 0.33), (ln, 0.05, 0.62), (0, 0, rot), M['planks'], bevel=0.004)
        for z in (0.1, 0.5):
            F.rbox((hx + dx * 0.15, hy + dy * 0.15, G + z), (0.3, 0.058, 0.05), (0, 0, rot), M['iron'], bevel=0)
            F.cyl(GX + sx * 0.405, hy, G + z - 0.025, 0.026, 0.026, 0.07, M['iron'], seg=8)       # the pintle on the pier
        F.rbox((hx + dx * (ln - 0.03), hy + dy * (ln - 0.03), G + 0.33), (0.05, 0.058, 0.62), (0, 0, rot), M['timber'], bevel=0)
        F.rbox((hx + dx * ln / 2, hy + dy * ln / 2, G + 0.33), (ln - 0.06, 0.062, 0.04), (0, 0, rot), M['timber'], bevel=0)




def walls():
    """South wall with the gate gap, west wall, east wall, north wall (behind the buildings)."""
    wall('x', WS, WW, GX - 0.5)
    wall('x', WS, GX + 0.5, WE)
    wall('y', WW, WS, -0.5)
    wall('y', WE, WS, 1.66)
    for (x, y) in ((WW, WS), (WE, WS), (-1.95, WS), (-0.98, WS), (1.97, WS), (WW, -1.95), (WW, -0.98), (WE, -1.95), (WE, -0.98), (WE, 0.0), (WE, 0.97), (WW, -0.5), (WE, 1.66)):
        pier(x, y)
    for sy in (WE,):
        pass


# ── the balloon ──────────────────────────────────────────────────────────────────────────
BX, BY = 0.5, -0.75
BR = 0.95


def balloon():
    """The balloon HOVERS over the compass rose (its launch pad): the basket floats, four ropes run down to
    four winches on the rose's rim, the envelope above - so the rose stays readable underneath."""
    zb = G + 0.65                                        # the basket's floor
    # the basket
    # hollow basket: floor + four thin walls, open on top, rim and two woven bands
    bw, th, bh = 0.34, 0.04, 0.2
    F.box(BX, BY, zb, bw, bw, 0.04, M['planks'], bevel=0.004)
    for sg in (-1, 1):
        F.box(BX, BY + sg * (bw - th) / 2, zb, bw, th, bh, M['planks'], bevel=0.004)
        F.box(BX + sg * (bw - th) / 2, BY, zb, th, bw - 2 * th, bh, M['planks'], bevel=0.004)
    for z in (0.08, 0.14):
        for sg in (-1, 1):
            F.box(BX, BY + sg * (bw + 0.01) / 2, zb + z, bw + 0.02, 0.02, 0.025, M['timber'], bevel=0)
            F.box(BX + sg * (bw + 0.01) / 2, BY, zb + z, 0.02, bw, 0.025, M['timber'], bevel=0)
    for sg in (-1, 1):
        F.box(BX, BY + sg * (bw - th) / 2, zb + bh, bw + 0.03, th + 0.03, 0.03, M['timber'], bevel=0.003)
        F.box(BX + sg * (bw - th) / 2, BY, zb + bh, th + 0.03, bw - 2 * th, 0.03, M['timber'], bevel=0.003)
    # the rig: four uprights from the basket corners to a timber burner frame, short bridle ropes up to the
    # envelope's brass mouth ring, load tapes over the envelope
    zf = zb + 0.8
    for sx in (-1, 1):
        for sy in (-1, 1):
            F.beam((BX + sx * 0.16, BY + sy * 0.16, zb + 0.2), (BX + sx * 0.14, BY + sy * 0.14, zf), 0.036, M['timber'], bevel=0)
            F.cyl(BX + sx * 0.14, BY + sy * 0.14, zf - 0.01, 0.034, 0.034, 0.04, M['brass'], seg=8)
    for sg in (-1, 1):
        F.beam((BX - 0.14, BY + sg * 0.14, zf + 0.01), (BX + 0.14, BY + sg * 0.14, zf + 0.01), 0.034, M['timber'], bevel=0)
        F.beam((BX + sg * 0.14, BY - 0.14, zf + 0.01), (BX + sg * 0.14, BY + 0.14, zf + 0.01), 0.034, M['timber'], bevel=0)
    F.cyl(BX, BY, zf + 0.01, 0.07, 0.05, 0.1, M['brass'], seg=12)                   # the burner
    F.ellipsoid(BX, BY, zf + 0.15, 0.045, 0.045, 0.06, M['fire'], seg=10, rings=8)
    zc = zb + 1.55
    for sx in (-1, 1):
        for sy in (-1, 1):
            F.beam((BX + sx * 0.14, BY + sy * 0.14, zf + 0.03), (BX + sx * 0.17, BY + sy * 0.17, zb + 0.95), 0.034, M['linen'], bevel=0)
    with F.anim('balloon', 'bob', pivot=(BX, BY, zb), amp=0.025, period=9.0):
        striped_ellipsoid(BX, BY, zc, 0.55, 0.55, 0.65, gores=12, seg=24, rings=20, egg=0.0, band=(-0.55, -0.38))
        F.cyl(BX, BY, zb + 0.93, 0.24, 0.3, 0.18, M['bal_purple'], seg=24)           # the skirt
        F.cyl(BX, BY, zb + 0.91, 0.27, 0.25, 0.04, M['brass'], seg=24)               # the brass mouth ring
        for k in range(4):                                                            # load tapes from the mouth ring over the shoulder
            ph = math.pi / 4 + k * math.pi / 2
            pts = []
            for th in (148, 136, 124, 112, 100, 88, 76, 64, 52, 40, 28):
                t = math.radians(th)
                pts.append((BX + 0.565 * math.sin(t) * math.cos(ph), BY + 0.565 * math.sin(t) * math.sin(ph), zc + 0.665 * math.cos(t)))
            pts.insert(0, (BX + 0.255 * math.cos(ph), BY + 0.255 * math.sin(ph), zb + 0.93))
            for p0, p1 in zip(pts, pts[1:]):
                F.beam(p0, p1, 0.034, M['bal_tape'], bevel=0)
        F.ellipsoid(BX, BY, zc + 0.66, 0.065, 0.065, 0.04, M['brass'], seg=10, rings=6)


def crane(x, y):
    """A wooden gallows crane with a hanging crate (the load moves: rope + crate swing)."""
    F.box(x, y, G, 0.22, 0.22, 0.05, M['stone_dk'], bevel=0.004)
    F.beam((x, y, G + 0.05), (x, y, G + 1.1), 0.075, M['timber'])
    for sg in (-1, 1):
        F.beam((x, y + sg * 0.19, G + 0.05), (x, y, G + 0.5), 0.04, M['timber'], bevel=0.002)
    F.beam((x, y - 0.1, G + 1.08), (x, y + 0.66, G + 1.08), 0.06, M['timber'])
    F.beam((x, y + 0.0, G + 0.78), (x, y + 0.5, G + 1.05), 0.04, M['timber'], bevel=0.002)
    with F.anim('crane_load', 'sway', pivot=(x, y + 0.64, G + 1.06), amp=0.12, period=4.0):
        F.beam((x, y + 0.64, G + 1.06), (x, y + 0.64, G + 0.52), 0.03, M['linen'], bevel=0)
        F.crate(M, x, y + 0.64, 0.17, 0.3, z=G + 0.36)


def ring_frame(x, y):
    """A frame with coiled rope rings and nets."""
    for sx in (-1, 1):
        F.beam((x + sx * 0.3, y, G), (x + sx * 0.3, y, G + 0.55), 0.06, M['timber'])
    F.beam((x - 0.33, y, G + 0.53), (x + 0.33, y, G + 0.53), 0.055, M['timber'])
    for i, dx in enumerate((-0.18, 0.0, 0.18)):
        torus(x + dx, y, G + 0.36, 0.1, 0.022, (math.pi / 2, 0, 0), M['linen'], major=20)
        F.beam((x + dx, y, G + 0.53), (x + dx, y, G + 0.46), 0.02, M['iron'], bevel=0)


def deflated_envelope(x, y):
    """A striped balloon envelope lying on the ground (long axis along x), its mouth and ropes at the east end."""
    ob = striped_ellipsoid(x, y, G + 0.17, 0.17, 0.17, 0.55, gores=10, seg=20, rings=14, cap=False)
    ob.rotation_euler = (0, math.pi / 2, 0)
    F.ellipsoid(x + 0.58, y, G + 0.1, 0.07, 0.1, 0.1, M['bal_purple'], seg=12, rings=8)
    for k in range(3):
        a = (k - 1) * 0.3
        F.beam((x + 0.6, y + a * 0.3, G + 0.05), (x + 0.85, y + a, G + 0.04), 0.03, M['linen'], bevel=0)
    F.box(x + 0.95, y, G, 0.14, 0.14, 0.1, M['planks'], bevel=0.004)


# ── the compass rose and the cartographer's corner ───────────────────────────────────────
RX, RY, RR = BX, BY, BR


def compass_rose():
    F.cyl(RX, RY, G, RR + 0.05, RR + 0.05, 0.03, M['stone_dk'], seg=48, smooth=False)
    F.cyl(RX, RY, G + 0.03, RR, RR, 0.03, M['pave'], seg=48, smooth=False)
    ring_flat(RX, RY, G + 0.06, RR * 0.9, 0.05, 'rose_c', 0.025)
    ring_flat(RX, RY, G + 0.06, RR * 0.72, 0.035, 'rose_a', 0.025)
    ring_flat(RX, RY, G + 0.06, RR * 0.3, 0.04, 'rose_c', 0.025)
    steps = 9
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        card = (ang % 90 == 0)
        Lr = RR * (0.88 if card else 0.62)
        Wd = 0.3 if card else 0.2
        for s in range(steps):
            t0, t1 = s / steps, (s + 1) / steps
            ln = (t1 - t0) * Lr
            d = (t0 + t1) / 2 * Lr
            wd = Wd * (1 - (t0 + t1) / 2) + 0.03
            mat_l = 'rose_n' if ang == 90 else ('rose_a' if card else 'rose_b')
            mat_r = 'rose_c' if card else 'rose_a'
            for side, m2 in ((-1, mat_l), (1, mat_r)):
                cx = RX + d * math.cos(a) - side * wd / 4 * math.sin(a)
                cy = RY + d * math.sin(a) + side * wd / 4 * math.cos(a)
                F.rbox((cx, cy, G + 0.06 + 0.015 + (0.012 if card else 0)), (ln + 0.012, wd / 2 + 0.006, 0.03 + (0.024 if card else 0)), (0, 0, a), M[m2], bevel=0)
    F.cyl(RX, RY, G + 0.06, 0.1, 0.1, 0.05, M['brass'], seg=24, smooth=False)
    F.cyl(RX, RY, G + 0.11, 0.06, 0.06, 0.02, M['rose_b'], seg=20, smooth=False)


def earth(x, y, zc, R):
    """A round earth: a blue ball with green land patches that sit IN the surface (no parts standing off)."""
    F.ellipsoid(x, y, zc, R, R, R, M['water'], seg=24, rings=16)
    for (ux, uy, uz, rr) in ((0.55, -0.7, 0.35, 0.34), (-0.35, -0.8, -0.25, 0.3), (0.85, -0.2, -0.3, 0.3), (0.15, -0.35, 0.9, 0.26),
                             (-0.85, 0.2, 0.3, 0.3), (0.2, 0.85, -0.2, 0.28), (0.5, 0.6, 0.55, 0.24)):
        n = math.sqrt(ux * ux + uy * uy + uz * uz)
        ux, uy, uz = ux / n, uy / n, uz / n
        r2 = R * rr
        d = R - r2 + 0.03
        F.ellipsoid(x + ux * d, y + uy * d, zc + uz * d, r2, r2, r2, M['leaf'], seg=12, rings=8)


def globe(x, y):
    F.cyl(x, y, G, 0.09, 0.06, 0.04, M['timber'], seg=12)
    F.beam((x, y, G + 0.04), (x, y, G + 0.2), 0.03, M['timber'])
    earth(x, y, G + 0.34, 0.15)
    torus(x, y, G + 0.34, 0.19, 0.012, (0.4, 0.3, 0), M['brass'], major=24)


def telescope(x, y, rot=0.0, tall=0.4):
    for k in range(3):
        a = rot + k * 2.1
        F.beam((x + 0.09 * math.cos(a), y + 0.09 * math.sin(a), G), (x, y, G + tall), 0.025, M['timber'], bevel=0)
    F.beam((x - 0.05, y, G + tall), (x + 0.28 * math.cos(rot), y + 0.28 * math.sin(rot), G + tall + 0.17), 0.05, M['brass'], bevel=0.004)
    F.beam((x + 0.2 * math.cos(rot), y + 0.2 * math.sin(rot), G + tall + 0.13),
           (x + 0.32 * math.cos(rot), y + 0.32 * math.sin(rot), G + tall + 0.19), 0.065, M['gold2'], bevel=0.004)


def desert_tent(cx, cy):
    """A desert (bedouin) tent, ridge N-S, open to the south and east on posts: striped cloth roof with a
    hanging valance, a closed back, a rug, and the map table inside."""
    hw, ln = 0.78, 0.62                      # half-width (x), half-length (y)
    ze, zr_ = 0.3, 1.0                     # eave and ridge heights
    th = math.atan2(zr_ - ze, hw)
    sl = math.hypot(hw, zr_ - ze) + 0.1
    # rug and cushions on the floor
    F.box(cx, cy, G, 1.15, 0.8, 0.012, M['rose_a'], bevel=0)
    F.box(cx, cy, G + 0.012, 1.0, 0.65, 0.012, M['bal_cream'], bevel=0)
    F.box(cx, cy, G + 0.024, 0.86, 0.5, 0.012, M['rose_b'], bevel=0)
    # posts: four at the eaves, two taller ridge poles at the front and the back
    for sy in (-1, 1):
        F.beam((cx, cy + sy * (ln - 0.03), G), (cx, cy + sy * (ln - 0.03), G + zr_), 0.05, M['timber'])
    F.beam((cx, cy - ln, G + zr_), (cx, cy + ln, G + zr_), 0.045, M['timber'])
    # the roof: two sloped slabs with stripes across, and a hanging valance along each eave
    for sg in (-1, 1):
        mx, mz = cx + sg * (hw / 2 - 0.02), G + (ze + zr_) / 2 + 0.015
        F.rbox((mx, cy, mz), (sl, 2 * ln + 0.12, 0.035), (0, sg * th, 0), M['bal_cream'], bevel=0.003)
        for k in range(5):
            yy = cy - ln + 0.12 + k * (2 * ln - 0.24) / 4
            F.rbox((mx, yy, mz + 0.012), (sl + 0.004, 0.12, 0.04), (0, sg * th, 0), M['bal_red'], bevel=0)
        F.box(cx + sg * (hw - 0.02), cy, G, 0.04, 2 * ln, ze, M['bal_cream'], bevel=0.003)
        F.box(cx + sg * (hw + 0.0), cy, G + ze - 0.06, 0.05, 2 * ln + 0.1, 0.06, M['bal_red'], bevel=0.002)
    # the closed back: a wall to the eaves and the cloth gable above
    F.box(cx, cy + ln - 0.02, G, 2 * hw - 0.06, 0.035, ze, M['bal_cream'], bevel=0.003)
    F.tri_prism((cx - hw, G + ze), (cx + hw, G + ze), (cx, G + zr_), cy + ln - 0.035, cy + ln - 0.0, M['bal_cream'], axis='x', bevel=0.002)
    F.ellipsoid(cx, cy + ln, G + zr_ + 0.05, 0.035, 0.035, 0.05, M['gold'], seg=8, rings=6)
    F.ellipsoid(cx, cy - ln, G + zr_ + 0.05, 0.035, 0.035, 0.05, M['gold'], seg=8, rings=6)
    # tie-back cords at the front
    for sx in (-1, 1):
        F.beam((cx + sx * hw, cy - ln, G + ze), (cx + sx * 0.18, cy - ln, G + zr_ - 0.1), 0.02, M['bal_red'], bevel=0)


def thatch_y(xm, ym, zc, L, Wd, ang, ncourse, nb, seed):
    """A thatched slab sloping along y (higher to the north): overlapping bundles in courses."""
    rng = random.Random(seed)
    ca, sa = math.cos(ang), math.sin(ang)
    F.rbox((xm, ym, zc - 0.03), (Wd + 0.04, L, 0.05), (ang, 0, 0), M['straw_dk'], bevel=0.01)
    cw = L / ncourse
    for ci in range(ncourse):
        s_ = -L / 2 + cw * (ci + 0.5)
        for bi in range(nb):
            px = xm - Wd / 2 - 0.02 + (Wd + 0.04) * (bi + 0.5 + rng.uniform(-0.15, 0.15)) / nb
            ln_ = cw * rng.uniform(1.5, 1.9) + (0.07 if ci == 0 else 0.0)
            sj = s_ - (ln_ - cw) / 2 * 0.6 + rng.uniform(-0.01, 0.01)
            lift = rng.uniform(-0.006, 0.014)
            F.rbox((px, ym + sj * ca - lift * sa, zc + sj * sa + lift * ca), ((Wd + 0.04) / nb * 1.18, ln_, 0.05),
                   (ang + rng.uniform(-0.05, 0.05), rng.uniform(-0.06, 0.06), 0),
                   M['hay'] if rng.random() < 0.6 else M['straw_dk'], bevel=0.012)


def thatch_x(xm, ym, zc, L, Wd, ang, ncourse, nb, seed):
    """A thatched slab sloping along x (HIGHER to the east, against the wall): overlapping bundles in courses."""
    rng = random.Random(seed)
    th = -ang
    ca, sa = math.cos(th), math.sin(th)
    F.rbox((xm, ym, zc - 0.03), (L, Wd + 0.04, 0.05), (0, th, 0), M['straw_dk'], bevel=0.01)
    cw = L / ncourse
    for ci in range(ncourse):
        s_ = -L / 2 + cw * (ci + 0.5)
        for bi in range(nb):
            by = ym - Wd / 2 - 0.02 + (Wd + 0.04) * (bi + 0.5 + rng.uniform(-0.15, 0.15)) / nb
            ln_ = cw * rng.uniform(1.5, 1.9) + (0.07 if ci == 0 else 0.0)
            sj = s_ - (ln_ - cw) / 2 * 0.6 + rng.uniform(-0.01, 0.01)
            lift = rng.uniform(-0.006, 0.014)
            F.rbox((xm + sj * ca - lift * sa, by, zc - sj * sa + lift * ca), (ln_, (Wd + 0.04) / nb * 1.18, 0.05),
                   (0, th + rng.uniform(-0.05, 0.05), rng.uniform(-0.06, 0.06)),
                   M['hay'] if rng.random() < 0.6 else M['straw_dk'], bevel=0.012)


def cartographer():
    """The cartographer's table and the globe under a small LOW thatched lean-to with its BACK against the east
    wall (where the little hut stood): the roof is highest at the wall and slopes down to the open yard side."""
    cy = -0.95
    xb, xf = 2.8, 2.1                                    # back (wall) posts, front posts
    hb, hf = 0.86, 0.62
    for (x, h) in ((xb, hb), (xf, hf)):
        for dy in (-0.55, 0.55):
            F.beam((x, cy + dy, G), (x, cy + dy, G + h), 0.05, M['timber'])
        F.beam((x, cy - 0.58, G + h - 0.03), (x, cy + 0.58, G + h - 0.03), 0.045, M['timber'])
    ang = math.atan2(hb - hf, xb - xf)
    thatch_x(2.46 - 0.02, cy, G + (hb + hf) / 2 + 0.07, math.hypot(xb - xf, hb - hf) + 0.22, 1.2, ang, 5, 12, 5)
    tx = 2.45
    tcy = cy - 0.14
    F.box(tx, tcy, G + 0.17, 0.34, 0.62, 0.04, M['planks'], bevel=0.004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            F.beam((tx + sx * 0.13, tcy + sy * 0.26, G), (tx + sx * 0.13, tcy + sy * 0.26, G + 0.17), 0.04, M['timber'])
    F.rbox((tx, tcy, G + 0.215), (0.26, 0.5, 0.012), (0, 0, 0.0), M['rose_b'], bevel=0)
    for (dx, dy, mat) in ((0.03, -0.14, 'leaf'), (-0.03, 0.04, 'leaf2'), (0.06, 0.16, 'water')):
        F.rbox((tx + dx, tcy + dy, G + 0.225), (0.08, 0.11, 0.01), (0, 0, 0.3), M[mat], bevel=0)
    globe(tx, cy + 0.4)
    F.box(tx - 0.28, tcy, G, 0.12, 0.12, 0.12, M['timber'], bevel=0.004)









def house():
    """The half-timbered house: west wing (ridge N-S, gable south) + north wing (ridge E-W)."""
    r = T.wing(M, -2.995, -1.6, -0.5, 2.995, 'y', dormers=[(0.9, 'e')], tall=0.95, wstep=0.62, jstep=0.14,
               oh=0.14, oe=0.07, snap_wins=True, dormer_drop=0.22, dormer_h=0.34, dormer_oe=0.15, dormer_oh=0.26,
               skip=[('e', 1.05, 0.35), ('e', 2.35, 0.75)], jskip_e=[(0.7, 1.5)])
    T.wing(M, -1.6, -0.9, 1.6, 2.995, 'x', dormers=[(-1.2, 's')], tall=0.95, wstep=0.62, jstep=0.14,
           oh=0.14, oe=0.14, snap_wins=True, dormer_drop=0.22, dormer_h=0.34, dormer_oe=0.15, dormer_oh=0.14,
           skip=[('s', -1.15, 0.5)])
    F.chimney(M, -2.2, -0.1, r - 0.15, 0.55)
    F.chimney(M, -1.25, 2.3, r - 0.15, 0.55)
    # the W wing's door out onto the stair landing
    F.door(M, 'e', g(-1.6), 1.05, 0.26, 0.44, G + 0.5, step='planks')
    F.lantern(M, 'e', g(-1.6), 0.8, G + 1.0)
    # the pent-roofed porch of the west wing's south gable: two posts, a lean-to roof, a door beneath
    F.door(M, 's', g(-0.5), -2.2, 0.26, 0.44, G + 0.06, step='stone')
    F.lantern(M, 's', g(-0.5), -2.45, G + 0.55)
    # the outside stair beside the west wing, rising north to the landing at its door
    n = 8
    y0, y1 = -0.3, 0.95
    xs0, xs1 = -1.58, -1.18
    for i in range(n):
        hh = 0.5 * (i + 1) / n
        ya, yb = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n + 0.004
        bx(xs0, xs1, ya, yb, 0, hh, 'stone', 0.003)
        bx(xs1 - 0.06, xs1, ya, yb, hh, hh + 0.17, 'stone', 0.003)                  # outer parapet
        bx(xs1 - 0.075, xs1 + 0.015, ya, yb, hh + 0.17, hh + 0.2, 'stone_lt', 0.003)
    bx(xs0, xs1, y1, y1 + 0.5, 0, 0.5, 'stone', 0.003)                              # the landing
    bx(xs1 - 0.06, xs1, y1, y1 + 0.5, 0.5, 0.67, 'stone', 0.003)
    bx(xs1 - 0.075, xs1 + 0.015, y1, y1 + 0.5, 0.67, 0.7, 'stone_lt', 0.003)
    # a pent roof over the landing door
    F.rbox((-1.53, 1.05, G + 1.12), (0.3, 0.7, 0.04), (0, 0.35, 0), M['roof'], bevel=0.006)
    F.beam((-1.38, 0.72, G + 0.2), (-1.38, 0.72, G + 1.03), 0.04, M['timber'])
    F.beam((-1.38, 1.38, G + 0.5), (-1.38, 1.38, G + 1.03), 0.04, M['timber'])


def tower_telescope(xm, ym, zr):
    """A brass telescope on a tripod: slim tube with a hood and an eyepiece, a finder scope on top."""
    px, py, pz = xm, ym, zr + 0.3
    for k in range(3):
        a = 0.6 + k * 2.094
        F.beam((px + 0.2 * math.cos(a), py + 0.2 * math.sin(a), zr), (px, py, pz - 0.03), 0.03, M['timber'], bevel=0)
    F.cyl(px, py, pz - 0.05, 0.04, 0.04, 0.05, M['iron'], seg=8)
    d = (-0.7, -0.35, 0.45)
    n = math.sqrt(sum(v * v for v in d))
    d = tuple(v / n for v in d)

    def at(t, off=0.0):
        return (px + d[0] * t, py + d[1] * t, pz + d[2] * t + off)
    F.beam(at(-0.2), at(0.5), 0.075, M['wood_pl'], bevel=0.004)             # the main tube
    F.beam(at(0.5), at(0.64), 0.1, M['iron'], bevel=0.004)            # the hood
    F.beam(at(0.64), at(0.66), 0.07, M['water'], bevel=0)                # the lens
    F.beam(at(-0.2), at(-0.3), 0.032, M['iron'], bevel=0)                # the eyepiece
    F.beam(at(0.05, 0.07), at(0.36, 0.07), 0.026, M['iron'], bevel=0)   # the finder scope
    F.beam(at(0.1, 0.0), at(0.1, 0.07), 0.015, M['iron'], bevel=0)
    F.beam(at(0.3, 0.0), at(0.3, 0.07), 0.015, M['iron'], bevel=0)




TX, TY, TR = 0.3, 2.2, 0.55          # the round tower: centre and radius


def tower():
    """The ROUND stone tower in the north row: a stone drum with a corbelled crown, a crenellated open top
    (no roof) and the brass telescope on its platform. 16 sides, turned so four faces are square to the grid."""
    h = 3.5
    seg = 16
    rot = math.pi / seg
    cs = math.cos(rot)
    xm, ym = TX, TY
    r = TR
    T._spin(F.cyl(xm, ym, G, r + 0.05, r + 0.05, 0.1, M['stone_dk'], seg=seg, smooth=False), xm, ym, rot)
    T._spin(F.cyl(xm, ym, G + 0.1, r * 0.9, r * 0.9, h - 0.1, M['stone_dk'], seg=seg, smooth=False), xm, ym, rot)
    flen = 2 * r * cs * math.tan(math.pi / seg) + 0.025          # the drum as stone facets: the same stone as the walls
    for k in range(seg):
        ak = 2 * math.pi * k / seg
        rc = r * cs - 0.07
        F.rbox((xm + rc * math.cos(ak), ym + rc * math.sin(ak), G + 0.1 + (h - 0.1) / 2), (0.14, flen, h - 0.1), (0, 0, ak), M['stone'], bevel=0)
    for z0 in (0.95, 1.9):                                 # two stone string courses round the drum
        T._spin(F.cyl(xm, ym, G + z0, r + 0.02, r + 0.02, 0.04, M['stone_lt'], seg=seg, smooth=False), xm, ym, rot)
    # the door and the windows on the four square faces
    ys = ym - r * cs
    F.window(M, 's', ys, xm, G + 1.1, *F.DIM['window_small'], None, True, sill=False)
    F.window(M, 's', ys, xm, G + 3.0, *F.DIM['window_small'], None, True, sill=False)
    F.window(M, 'e', xm + r * cs, ym, G + 1.3, *F.DIM['window_small'], None, True, sill=False)
    tower_balcony(xm, ym, r)
    T._spin(F.cyl(xm, ym, G + h - 0.22, r + 0.03, r + 0.03, 0.05, M['brass'], seg=seg, smooth=False), xm, ym, rot)
    for k in range(16):                                    # the astronomer's band: brass with gold studs
        ak = 2 * math.pi * k / 16
        F.ellipsoid(xm + (r + 0.035) * math.cos(ak), ym + (r + 0.035) * math.sin(ak), G + h - 0.195, 0.03, 0.03, 0.03, M['gold'], seg=8, rings=6)
    disc(xm, ys - 0.01, G + 1.5, 0.105, 0.04, 'brass', 0.0)                  # the round window: brass ring, blue glass, cross bars
    disc(xm, ys - 0.02, G + 1.5, 0.075, 0.05, 'water', 0.0)
    F.beam((xm - 0.075, ys - 0.045, G + 1.5), (xm + 0.075, ys - 0.045, G + 1.5), 0.02, M['brass'], bevel=0)
    F.beam((xm, ys - 0.045, G + 1.425), (xm, ys - 0.045, G + 1.575), 0.02, M['brass'], bevel=0)
    # the crown: a corbel ring, the floor, and a ring of merlons
    zt = G + h
    T._spin(F.cyl(xm, ym, zt - 0.1, r + 0.04, r + 0.09, 0.1, M['stone_dk'], seg=seg, smooth=False), xm, ym, rot)
    T._spin(F.cyl(xm, ym, zt, r + 0.09, r + 0.09, 0.05, M['stone_lt'], seg=seg, smooth=False), xm, ym, rot)
    zf = zt + 0.05
    Rc = r + 0.09                                          # the floor's outer radius: the parapet sits right on its edge
    ap = Rc * cs                                           # apothem of the floor's 16 facets
    fl = 2 * Rc * cs * math.tan(math.pi / seg) + 0.03     # facet length (a little over, so the corners close)
    for k in range(16):
        ak = 2 * math.pi * k / 16                          # facet normals: the same angles as the drum facets
        if k % 2 == 0:                                     # a merlon: a stone block on the facet
            F.rbox((xm + (ap - 0.05) * math.cos(ak), ym + (ap - 0.05) * math.sin(ak), zf + 0.1),
                   (0.1, fl * 0.86, 0.2), (0, 0, ak), M['stone'], bevel=0.004)
        else:                                              # the low wall between two merlons
            F.rbox((xm + (ap - 0.04) * math.cos(ak), ym + (ap - 0.04) * math.sin(ak), zf + 0.04),
                   (0.08, fl, 0.08), (0, 0, ak), M['stone'], bevel=0.003)
    F.cyl(xm, ym, zf, 0.34, 0.34, 0.03, M['stone_dk'], seg=24, smooth=False)          # the turntable: a stone track,
    F.cyl(xm, ym, zf + 0.03, 0.31, 0.31, 0.025, M['brass'], seg=24, smooth=False)     # a brass ring,
    F.cyl(xm, ym, zf + 0.055, 0.29, 0.29, 0.04, M['planks'], seg=24, smooth=False)    # and the plank platform
    for k in range(8):
        ak = 2 * math.pi * k / 8
        F.ellipsoid(xm + 0.325 * math.cos(ak), ym + 0.325 * math.sin(ak), zf + 0.04, 0.03, 0.03, 0.025, M['iron'], seg=8, rings=6)
    tower_telescope(xm, ym, zf + 0.095)


def flag_cloth(x, y, ztop, w=0.4, hgt=0.2):
    FK.wave_flag(M, f"flag{x:+.1f}{y:+.1f}", x, y, ztop, L=w, h=hgt)

def door_arch(face, fixed, a, zb, w, h):
    """An arched plank door in a stone ring (voxel-stepped)."""
    w = max(4, round(w / V / 2)) * 2 * V
    a = round(a / V) * V
    zb = round(zb / V) * V
    h = round(h / V) * V
    hr = h - w / 2
    steps = 4
    R = w / 2
    dz = R / steps
    rows = [(R, 0.0, hr)] + [(math.sqrt(max(R * R - ((i + 0.5) * dz) ** 2, 0.0)), hr + i * dz, dz) for i in range(steps)]
    z0 = G + zb
    fr = 3 * V
    for hw, zo, dh in rows:
        F.rbox(F.P(face, fixed, a, z0 + zo + dh / 2, 0.5 * V), F.D(face, 2 * hw, V, dh), (0, 0, 0), M['planks'], bevel=0)
        for s in (-1, 1):
            F.rbox(F.P(face, fixed, a + s * (hw + fr / 2), z0 + zo + dh / 2, V), F.D(face, fr, 2 * V, dh), (0, 0, 0), M['stone_lt'], bevel=0)
    F.rbox(F.P(face, fixed, a, z0 + h + fr / 2, V), F.D(face, 2 * (rows[-1][0] + fr), 2 * V, fr), (0, 0, 0), M['stone_lt'], bevel=0)
    F.rbox(F.P(face, fixed, a, z0 + hr / 2, 1.5 * V), F.D(face, 2 * V, 1.5 * V, hr), (0, 0, 0), M['timber'], bevel=0)
    for fz in (0.3, 0.7):
        F.rbox(F.P(face, fixed, a, z0 + hr * fz, 1.5 * V), F.D(face, w, 1.5 * V, 2 * V), (0, 0, 0), M['iron'], bevel=0)


def link():
    """The stone house between the timber wing and the observatory: its ridge runs on in line with theirs, so the
    whole north row is ONE building; the astronomy tower springs from its front as a round turret and rises
    through the tiles."""
    x0, x1, y0, y1 = -0.9, 0.95, 1.6, 2.995
    zw = G + 1.5
    E.stone_box(M, x0 - 0.12, x1 + 0.12, y0, y1, 1.5, door=False, slits=False, merlons=False)
    F.gable_roof(M, (x0 + x1) / 2, (y0 + y1) / 2, zw, x1 - x0, y1 - y0, 'x', M['roof'], oh=0.22, oe=0.14, pitch=45)
    # the roof runs on west, over the timber wing, up into its roof (same width as the wing, so it cannot poke out)
    F.gable_roof(M, (-1.6 + x0) / 2, 2.2975, zw, x0 + 1.6 + 0.05, 2.995 - 1.6, 'x', M['roof'], oh=0.0, oe=0.0, pitch=45)
    F.gable_roof(M, -1.95, 2.25, zw, 0.7 + 0.05, 2.9 - 1.6, 'x', M['roof'], oh=0.0, oe=0.0, pitch=45)
    # the house door (the tower no longer shows its own): a plank door under a little pent roof
    F.door(M, 's', y0, TX, 0.28, 0.5, G + 0.02, 'planks')
    F.lantern(M, 's', y0, TX + 0.46, G + 0.42)
    for sx in (-1, 1):
        F.beam((TX + sx * 0.24, y0 - 0.2, G), (TX + sx * 0.24, y0 - 0.2, G + 0.67), 0.04, M['timber'], bevel=0.002)
    F.rbox((TX, y0 - 0.1, G + 0.66), (0.62, 0.3, 0.04), (0.2, 0, 0), M['roof'], bevel=0.006)
    F.beam((TX - 0.24, y0 - 0.2, G + 0.62), (TX - 0.24, y0, G + 0.66), 0.03, M['timber'], bevel=0)
    F.beam((TX + 0.24, y0 - 0.2, G + 0.62), (TX + 0.24, y0, G + 0.66), 0.03, M['timber'], bevel=0)
    F.window(M, 's', y0, 0.78, G + 1.0, *F.DIM['window_small'], 'teal', True)
    F.window(M, 's', y0, -0.62, G + 1.0, *F.DIM['window_small'], 'teal', True)
    F.lantern(M, 's', y0, TX - 0.46, G + 0.42)
    bx(-1.72, -0.99, 2.88, y1, 0, T.BASE_H, 'stone', 0.006)
    bx(-1.72, -1.48, 1.55, y1, 0, T.BASE_H, 'stone', 0.006)               # and closes the notch between the two bases               # the plinth under the timber wing runs flush with the stone house at the back
    T.stone_window(M, 'n', y1, -1.3, G + 0.36)
    for xx in (-0.6, -0.05, 0.5):                      # the back (north) of the stone house: windows too
        F.window(M, 'n', y1, xx, G + 0.9, *F.DIM['window_small'], 'teal', True)




# ── the observatory ──────────────────────────────────────────────────────────────────────
def armillary(x, y, z):
    s = 0.4
    zc = z + 0.1 + s
    F.cyl(x, y, z, 0.1, 0.1, 0.04, M['stone_dk'], seg=8)
    F.beam((x, y, z + 0.04), (x, y, zc - 0.1), 0.06, M['brass'], bevel=0.004)
    earth(x, y, zc, 0.24)
    for rot in ((0.35, 0, 0), (math.pi / 2, 0, 0.5)):
        torus(x, y, zc, s, 0.022, rot, M['brass'], major=32, minor=8)




def wood_door(xm, yf, zb, w=0.26, h=0.5):
    """A plank door that clearly reads as WOOD on the tower's south face: boards, a timber frame, battens, iron."""
    F.rbox((xm, yf - 0.025, zb + h / 2), (w, 0.05, h), (0, 0, 0), M['planks'], bevel=0.003)
    for sx in (-1, 1):
        F.rbox((xm + sx * (w / 2 + 0.03), yf - 0.01, zb + h / 2 + 0.02), (0.06, 0.12, h + 0.04), (0, 0, 0), M['timber'], bevel=0.003)
    F.rbox((xm, yf - 0.01, zb + h + 0.03), (w + 0.12, 0.12, 0.06), (0, 0, 0), M['timber'], bevel=0.003)
    for fz in (0.25, 0.7):
        F.rbox((xm, yf - 0.058, zb + h * fz), (w, 0.02, 0.04), (0, 0, 0), M['timber'], bevel=0)
        F.rbox((xm - w / 2 + 0.05, yf - 0.062, zb + h * fz), (0.1, 0.02, 0.025), (0, 0, 0), M['iron'], bevel=0)
    F.ellipsoid(xm + w / 2 - 0.05, yf - 0.065, zb + h * 0.48, 0.02, 0.02, 0.02, M['iron'], seg=8, rings=6)


def tower_balcony(xm, ym, r):
    """A TIMBER balcony round the tower's south side, built like the Training Grounds one: plank floor on timber
    knees, corner posts, a top rail, a low rail and balusters, a plank door out onto it."""
    zb = G + 2.05
    cs = math.cos(math.pi / 16)
    rr = r + 0.3
    flen = 2 * rr * math.tan(math.pi / 16) + 0.05
    ks = (10, 11, 12, 13, 14)
    for k in ks:
        ak = 2 * math.pi * k / 16
        rc = (r * cs + rr * cs) / 2
        F.rbox((xm + rc * math.cos(ak), ym + rc * math.sin(ak), zb - 0.025), (rr * cs - r * cs + 0.06, flen, 0.05), (0, 0, ak), M['planks'], bevel=0)
    top = zb + 0.2
    pts = []
    for k in range(ks[0], ks[-1] + 2):
        a = 2 * math.pi * (k - 0.5) / 16
        pts.append((a, xm + (rr - 0.02) * math.cos(a), ym + (rr - 0.02) * math.sin(a)))
    for (a, px, py) in pts:                                                     # knees under every corner post, posts above
        wx, wy = xm + (r * cs - 0.02) * math.cos(a), ym + (r * cs - 0.02) * math.sin(a)
        F.beam((wx, wy, zb - 0.34), (px, py, zb - 0.06), 0.04, M['timber'], bevel=0.002)
        F.beam((px, py, zb), (px, py, top + 0.02), 0.045, M['timber'], bevel=0.002)
    for (p0, p1) in zip(pts, pts[1:]):
        (_, x0_, y0_), (_, x1_, y1_) = p0, p1
        F.beam((x0_, y0_, top), (x1_, y1_, top), 0.04, M['timber'], bevel=0.002)
        F.beam((x0_, y0_, zb + 0.03), (x1_, y1_, zb + 0.03), 0.034, M['timber'], bevel=0)
        n = max(2, int(math.hypot(x1_ - x0_, y1_ - y0_) / 0.075))
        for i in range(1, n):
            t = i / n
            F.beam((x0_ + (x1_ - x0_) * t, y0_ + (y1_ - y0_) * t, zb + 0.03), (x0_ + (x1_ - x0_) * t, y0_ + (y1_ - y0_) * t, top), 0.034, M['timber'], bevel=0)
    wood_door(xm, ym - r * cs, zb)
    for (a, px, py) in (pts[0], pts[-1]):                                         # side rails back to the tower wall, with balusters
        wx, wy = xm + (r * cs - 0.02) * math.cos(a), ym + (r * cs - 0.02) * math.sin(a)
        F.beam((wx, wy, top), (px, py, top), 0.04, M['timber'], bevel=0.002)
        F.beam((wx, wy, zb + 0.03), (px, py, zb + 0.03), 0.034, M['timber'], bevel=0)
        nn = max(2, int(math.hypot(px - wx, py - wy) / 0.075))
        for i in range(1, nn):
            t = i / nn
            F.beam((wx + (px - wx) * t, wy + (py - wy) * t, zb + 0.03), (wx + (px - wx) * t, wy + (py - wy) * t, top), 0.034, M['timber'], bevel=0)
    F.lantern(M, 's', ym - r * cs, xm + 0.27, zb + 0.4)
    F.lantern(M, 's', ym - r * cs, xm - 0.27, zb + 0.4)


def tower_oriel(xe, ym):
    """An oriel (Erker) on the tower's east face above the roof: a corbelled plaster bay with a window and a tiled hood."""
    zo = G + 2.55
    d, wd, hh = 0.3, 0.42, 0.42
    for s_ in (-1, 1):
        bx(xe - 0.01, xe + 0.2, ym + s_ * 0.13 - 0.04, ym + s_ * 0.13 + 0.04, zo - 0.14, zo, 'stone_dk', 0.004)
    bx(xe - 0.01, xe + d, ym - wd / 2, ym + wd / 2, zo - 0.04, zo, 'stone_dk', 0.004)
    F.box(xe + d / 2 - 0.005, ym, zo, d, wd, hh, M['plaster'], bevel=0.005)
    for dy in (-wd / 2, wd / 2 - 0.04):
        bx(xe - 0.01, xe + d, ym + dy, ym + dy + 0.04, zo, zo + hh, 'timber', 0.003)
    F.window(M, 'e', xe + d, ym, zo + hh * 0.5 - 0.02, *F.DIM['window_small'], 'teal', True)
    F.gable_roof(M, xe + d / 2 - 0.01, ym, zo + hh, d + 0.1, wd + 0.1, 'x', M['roof'], oh=0.04, oe=0.04, pitch=45)


def observatory():
    """The observatory: a half-timbered house (ridge E-W, same height as the main house) whose east end
    becomes an octagonal stone tower with the armillary sphere; the wagon shed stands in front of it."""
    r = T.wing(M, 0.95, 2.995, 1.65, 2.995, 'x', door_lamps=True, dormers=[(1.6, 's')], doors=[('s', 2.35, 0.3, 0.46)], stone_skip=[('s', 2.35, 0.35)], tall=0.95, wstep=0.62, jstep=0.14,
               oh=0.14, oe=0.07, snap_wins=True, dormer_drop=0.22, dormer_h=0.34, dormer_oe=0.15, dormer_oh=0.26)
    F.chimney(M, 1.3, 2.4, r - 0.15, 0.55)


def armillary_corner():
    """The armillary globe on the south-east corner pier of the wall (a pier like the others)."""
    armillary(WE, WS, G + 0.65)






def armillary_stand(x, y):
    """The brass armillary sphere on a round stone pedestal with two steps."""
    F.cyl(x, y, G, 0.3, 0.3, 0.05, M['stone_dk'], seg=24, smooth=False)
    F.cyl(x, y, G + 0.05, 0.22, 0.22, 0.05, M['stone'], seg=24, smooth=False)
    F.cyl(x, y, G + 0.1, 0.13, 0.15, 0.4, M['stone_lt'], seg=16, smooth=False)
    F.cyl(x, y, G + 0.5, 0.18, 0.18, 0.05, M['stone_dk'], seg=16, smooth=False)
    armillary(x, y, G + 0.55)


def disc(cx, cy, cz, r, th, mat, rot, seg=32):
    """A round disc standing on its edge, its axis along the wagon's lateral direction (rot = wagon heading)."""
    import mathutils
    ob = F.cyl(0, 0, -th / 2, r, r, th, M[mat], seg=seg, smooth=False)
    ob.data.transform(mathutils.Matrix.Translation((cx, cy, cz)) @ mathutils.Matrix.Rotation(rot, 4, 'Z')
                      @ mathutils.Matrix.Rotation(math.pi / 2, 4, 'X'))
    return ob


def wagon(x, y, rot=0.0, covered=False, load='crates'):
    """A cart (long axis along +x before rot): plank bed, ROUND spoked wheels (big rear, small front), a coach
    bench, a drawbar, a load. covered=True adds a round-arched canvas hood."""
    c, sn = math.cos(rot), math.sin(rot)

    def at(du, dv):
        return (x + c * du - sn * dv, y + sn * du + c * dv)

    def part(du, dv, z, L, Wd, Hh, mat, bev=0.003):
        p = at(du, dv)
        F.rbox((p[0], p[1], G + z), (L, Wd, Hh), (0, 0, rot), M[mat], bevel=bev)
    zb = 0.22
    part(0.0, 0.0, zb, 0.74, 0.36, 0.04, 'planks')
    for sg in (-1, 1):
        part(0.0, sg * 0.175, zb + 0.07, 0.74, 0.035, 0.1, 'planks')
        part(0.0, sg * 0.175, zb + 0.125, 0.76, 0.05, 0.03, 'timber', 0.002)
    part(-0.375, 0.0, zb + 0.07, 0.035, 0.36, 0.1, 'planks')
    # wheels: real discs - an iron tyre, a timber body, an iron hub, spokes on the outer face
    for (du, rr) in ((-0.2, 0.18), (0.24, 0.13)):
        zc = G + rr + 0.01
        for sg in (-1, 1):
            dv = sg * 0.215
            p = at(du, dv)
            disc(p[0], p[1], zc, rr + 0.012, 0.04, 'iron', rot)
            disc(p[0], p[1], zc, rr, 0.056, 'timber', rot)
            disc(p[0], p[1], zc, 0.04, 0.085, 'iron', rot, seg=12)
            for j in range(8):
                a = j * math.pi / 4
                q0 = at(du + math.cos(a) * 0.04, dv + sg * 0.032)
                q1 = at(du + math.cos(a) * rr * 0.88, dv + sg * 0.032)
                F.beam((q0[0], q0[1], zc + math.sin(a) * 0.04), (q1[0], q1[1], zc + math.sin(a) * rr * 0.88), 0.022, M['planks'], bevel=0)
    for (du, zz) in ((-0.2, 0.19), (0.24, 0.14)):
        a0, a1 = at(du, -0.215), at(du, 0.215)
        F.beam((a0[0], a0[1], G + zz), (a1[0], a1[1], G + zz), 0.03, M['timber'], bevel=0)
    if covered:
        R, Hh, n = 0.18, 0.27, 8
        z0 = zb + 0.04
        u0, u1 = -0.36, 0.14
        for i in range(n):
            zl, zh = Hh * i / n, Hh * (i + 1) / n
            zm = (zl + zh) / 2
            hw = R * math.sqrt(max(1 - (zm / Hh) ** 2, 0.0))
            part((u0 + u1) / 2, 0.0, z0 + zm, u1 - u0, 2 * hw, zh - zl + 0.002, 'cover', 0.002)
            for ur in (u0 + 0.02, (u0 + u1) / 2 - 0.08, (u0 + u1) / 2 + 0.08, u1 - 0.02):
                part(ur, 0.0, z0 + zm, 0.03, 2 * hw + 0.03, zh - zl + 0.002, 'timber', 0)
    zf = zb + 0.04
    if load == 'crates':
        for k in range(3):
            p = at(-0.2 + k * 0.2, 0)
            F.crate(M, p[0], p[1], 0.14, rot + 0.2 * k, z=G + zf)
    elif load == 'barrels':
        for (du, dv) in ((-0.22, -0.085), (-0.22, 0.085), (-0.04, -0.085), (-0.04, 0.085)):
            p = at(du, dv)
            F.barrel(M, p[0], p[1], r=0.075, h=0.19, z=G + zf)
        p = at(-0.13, 0.0)
        F.barrel(M, p[0], p[1], r=0.075, h=0.19, z=G + zf + 0.19)
    elif load == 'hay':
        for (du, zz) in ((-0.2, 0.0), (0.05, 0.0), (-0.08, 0.16)):
            p = at(du, 0.0)
            F.hay_bale(M, p[0], p[1], G + zf + zz, 0.26, 0.3, 0.16, rot)
    elif load == 'sacks':
        for (du, dv, zz) in ((-0.22, -0.08, 0.0), (-0.22, 0.08, 0.0), (-0.02, -0.08, 0.0), (-0.02, 0.08, 0.0), (-0.12, 0.0, 0.1)):
            p = at(du, dv)
            F.ellipsoid(p[0], p[1], G + zf + 0.06 + zz, 0.11, 0.075, 0.065, M['linen'], seg=10, rings=8, tilt=(0, 0, rot))
    part(0.26, 0.0, zb + 0.14, 0.12, 0.3, 0.03, 'planks')
    part(0.32, 0.0, zb + 0.2, 0.025, 0.3, 0.1, 'planks')
    for sg in (-1, 1):
        a0, a1 = at(0.37, sg * 0.08), at(0.78, sg * 0.1)
        F.beam((a0[0], a0[1], G + 0.18), (a1[0], a1[1], G + 0.1), 0.03, M['timber'], bevel=0.002)


def wall_shed():
    """A thatched lean-to against the HIGHER west wall (the wall is raised here to be the shed's back);
    four carts with different loads stand in it side by side."""
    y0, y1 = -2.85, -0.8
    xw = WW + WT / 2                                      # the wall's inner face
    xp = -2.15                                            # the posts
    # the wall stays at its normal height; the shed is open at the back, the thatch rests on posts along the wall
    zh, zl = G + 0.9, G + 0.74
    th = math.atan2(zh - zl, xp - xw)
    sl = math.hypot(xp - xw, zh - zl)
    xm_, ym_ = (xw + xp) / 2 - 0.02, (y0 + y1) / 2
    L_ = sl + 0.16
    F.rbox((xm_, ym_, (zh + zl) / 2 + 0.03), (L_, y1 - y0 + 0.06, 0.05), (0, th, 0), M['straw_dk'], bevel=0.01)
    rng = random.Random(11)                              # thatch: overlapping bundles in courses, ragged eaves
    ca, sa = math.cos(th), math.sin(th)
    zc = (zh + zl) / 2 + 0.06
    ncourse, nb = 12, 26
    cw = L_ / ncourse
    for ci in range(ncourse):
        s_ = -L_ / 2 + cw * (ci + 0.5)
        for bi in range(nb):
            by = y0 - 0.04 + (y1 - y0 + 0.08) * (bi + 0.5 + rng.uniform(-0.15, 0.15)) / nb
            ln_ = cw * rng.uniform(1.5, 1.9) + (0.07 if ci == ncourse - 1 else 0.0)
            sj = s_ + (ln_ - cw) / 2 * 0.6 + rng.uniform(-0.01, 0.01)
            lift = rng.uniform(-0.006, 0.014)
            F.rbox((xm_ + sj * ca - lift * sa, by, zc - sj * sa + lift * ca), (ln_, (y1 - y0 + 0.08) / nb * 1.18, 0.05),
                   (0, th + rng.uniform(-0.05, 0.05), rng.uniform(-0.06, 0.06)),
                   M['hay'] if rng.random() < 0.6 else M['straw_dk'], bevel=0.012)
    for yy in (y0 + 0.03, -2.31, -1.81, -1.31, y1 - 0.03):
        F.beam((xp, yy, G), (xp, yy, zl), 0.06, M['timber'])
    F.beam((xp, y0, zl), (xp, y1, zl), 0.06, M['timber'])
    xb = xw + 0.04
    for yy in (y0 + 0.03, -2.31, -1.81, -1.31, y1 - 0.03):
        F.beam((xb, yy, G + WALL_H), (xb, yy, zh), 0.06, M['timber'])
    F.beam((xb, y0, zh - 0.02), (xb, y1, zh - 0.02), 0.06, M['timber'])
    for yy, ld in ((-2.56, 'crates'), (-2.06, 'hay'), (-1.56, 'barrels'), (-1.06, 'sacks')):
        wagon(-2.46, yy, 0.0, covered=False, load=ld)
    for yy in (-2.31, -1.31):
        F.lantern(M, 'e', xw, yy, G + 0.62)


def hut():
    """The little stone house at the east wall: steep tile roof, a gable window to the yard."""
    x0, x1, y0, y1 = 2.2, 2.995, -1.3, -0.6
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    zw = G + 0.55
    E.stone_box(M, x0, x1, y0, y1, 0.55, door=False, slits=False, merlons=False)
    F.gable_wall(M, 's', y0, x0, x1, zw, pitch=50)
    F.gable_wall(M, 'n', y1, x0, x1, zw, pitch=50)
    F.gable_roof(M, xm, ym, zw, y1 - y0, x1 - x0, 'y', M['roof'], oh=0.1, oe=0.12, pitch=50)
    F.window(M, 's', y0, xm, G + 0.3, *F.DIM['window_small'], 'teal', True)
    F.door(M, 'w', x0, ym, 0.2, 0.34, G + 0.06, step='planks')


def tent(x, y):
    """A cream ridge tent (ridge N-S): a solid wedge, the open front with a dark door, a bedroll."""
    L, wd, hh = 0.9, 0.7, 0.46
    F.tri_prism((x - wd / 2, G), (x + wd / 2, G), (x, G + hh), y - L / 2, y + L / 2, M['bal_cream'], axis='x', bevel=0.004)
    for yy in (-0.3, 0.0, 0.3):
        F.tri_prism((x - wd / 2 - 0.012, G - 0.0), (x + wd / 2 + 0.012, G), (x, G + hh + 0.012), y + yy - 0.04, y + yy + 0.04, M['bal_red'], axis='x', bevel=0)
    F.tri_prism((x - 0.14, G), (x + 0.14, G), (x, G + 0.3), y - L / 2 - 0.012, y - L / 2 + 0.004, M['timber'], axis='x', bevel=0)
    F.beam((x, y - L / 2, G + hh), (x, y + L / 2, G + hh), 0.04, M['timber'], bevel=0)
    for sx in (-1, 1):
        F.beam((x + sx * wd / 2, y - L / 2 - 0.05, G), (x + sx * wd / 2 + sx * 0.12, y - L / 2 - 0.2, G), 0.025, M['linen'], bevel=0)


def campfire(x, y):
    F.cyl(x, y, G, 0.14, 0.14, 0.04, M['stone_dk'], seg=12, smooth=False)
    for k in range(8):
        a = k * math.pi / 4
        F.ellipsoid(x + 0.15 * math.cos(a), y + 0.15 * math.sin(a), G + 0.04, 0.045, 0.045, 0.035, M['stone'], seg=8, rings=6)
    for a in (0.3, 1.4, 2.5):
        F.beam((x + 0.07 * math.cos(a), y + 0.07 * math.sin(a), G + 0.04), (x - 0.07 * math.cos(a), y - 0.07 * math.sin(a), G + 0.1), 0.04, M['timber'], bevel=0.002)
    with F.anim(f'fire{x:+.1f}{y:+.1f}', 'bob', pivot=(x, y, G + 0.06), amp=0.04, period=0.9):
        F.ellipsoid(x, y, G + 0.12, 0.06, 0.06, 0.1, M['fire'], seg=10, rings=8, egg=0.3)
        F.ellipsoid(x, y, G + 0.12, 0.035, 0.035, 0.06, M['lamp'], seg=8, rings=6, egg=0.3)


def tool_rack(x, y):
    """A timber frame with hanging lanterns, ropes and a net."""
    for sx in (-1, 1):
        F.beam((x + sx * 0.28, y, G), (x + sx * 0.28, y, G + 0.55), 0.05, M['timber'])
    F.beam((x - 0.3, y, G + 0.53), (x + 0.3, y, G + 0.53), 0.05, M['timber'])
    for dx in (-0.16, 0.0, 0.16):
        F.beam((x + dx, y, G + 0.53), (x + dx, y, G + 0.4), 0.016, M['iron'], bevel=0)
    for dx in (-0.16, 0.16):
        F.ellipsoid(x + dx, y, G + 0.36, 0.045, 0.045, 0.06, M['lamp'], seg=8, rings=6)
        F.cyl(x + dx, y, G + 0.4, 0.04, 0.04, 0.012, M['iron'], seg=8)
    torus(x, y, G + 0.33, 0.09, 0.02, (math.pi / 2, 0, 0), M['linen'], major=16)


def yard_goods():
    # SW corner: one neat crate stack, barrels in a row along the south wall, sacks
    for k in range(3):
        F.barrel(M, -1.05 + k * 0.21, -2.73, r=0.09, h=0.22)
    F.sack(M, -2.35, -2.78, 1.0)
    # the east wall: barrels and crates in a tidy row


def ground():
    for (x, y, r) in ((-1.5, -1.1, 1.2), (0.3, -0.6, 1.3), (0.5, -2.0, 0.8), (-1.5, -2.2, 0.6), (1.8, -1.5, 0.9),
                      (-0.3, 0.8, 0.9), (1.0, 0.5, 0.8), (-2.3, 0.3, 0.5), (2.0, 0.1, 0.7), (-0.5, -1.6, 0.8)):
        F.cyl(x, y, G, r, r, 0.016, M['dirt'], seg=30, smooth=False)


def spline(pts, n=10):
    """A smooth curve through the points (Catmull-Rom), as a dense list for the cobble path."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


def path():
    ex, ey = F.entrance_point(W, H, *ENTRANCE)
    #     F.cobble_path(M, [(ex, ey + 0.02), (ex, BY - BR - 0.02)], seed=4)                       # gate -> the rose, straight
    # a ring walkway round the launch pad with a clear gap, and from it the ways to the doors and the stair
    # (user review 2026-12-23)
    R_ = BR + 0.38

    def on(deg):
        return (BX + R_ * math.cos(math.radians(deg)), BY + R_ * math.sin(math.radians(deg)))
    F.cobble_path(M, [on(d) for d in range(0, 361, 10)], seed=5)
    F.cobble_path(M, [(ex, ey + 0.02), (ex, -2.05), on(270)], seed=4)                                     # from the gate
    F.cobble_path(M, [on(160), (-1.38, -0.22)], seed=6)                                                   # to the stair
    F.cobble_path(M, spline([on(100), (TX - 0.05, 1.0), (TX, 1.36)]), seed=7)                              # to the house door
    F.cobble_path(M, [on(20), (1.75, 0.2), (1.75, 1.45), (2.35, 1.45)], seed=8)                            # to the observatory door
    F.cobble_path(M, [on(315), (2.15, -2.05), (2.15, -2.3)], seed=9)                                       # to the armillary


def build():
    random.seed(41)
    T.PITCH = 44.0
    F.reset_anims()
    materials()
    walls()
    gate()
    compass_rose()
    house()
    tower()
    link()
    observatory()
    balloon()
    cartographer()
    armillary_corner()
    wall_shed()
    yard_goods()
    F.bush(M, 0.05, -2.66, 0.13, 7, ['fl_pink'])
    F.bush(M, 1.0, -2.66, 0.13, 8, ['fl_yel'])
    F.bush(M, 2.72, -0.3, 0.13, 9, ['fl_white'])
    C.climber(M, 'n', WS + WT / 2 + 0.01, -2.2, 0.4, 21)
    C.climber(M, 'w', WW + WT / 2 + 0.01, -0.6, 0.4, 22)
    C.climber(M, 'w', WE - WT / 2 - 0.01, -1.5, 0.4, 23)
    F.flower_patch(M, 0.1, -2.2, 4, ['fl_yel', 'fl_red'], 5)
    path()
    return M
