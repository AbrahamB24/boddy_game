"""Shared helpers for the Era-I mock-up sets (building_mockups_era1_*.py).

Medieval town with a little fantasy, mostly real; what the building DOES must read
at a glance (user 2026-12-12). Everything here builds on civic_kit.hall, town_kit and
fw_kit, so a chosen concept carries over into the real building module unchanged.
"""
import math

import fw_kit as F
import civic_kit as C
import pro_kit as K
import town_kit as T

G = K.G
E1 = G + 0.72       # a one-storey wall top
E2 = G + 1.34       # two storeys


def extra_mats(M):
    M.setdefault('canvas', F.plain('canvas', '#e6dbbd', rough=0.95, bump=0.3, bump_scale=140, vary=0.05))
    M.setdefault('cloth_red', F.plain('cloth_red', '#b5342c', rough=0.9, bump=0.2, bump_scale=120, vary=0.04))
    M.setdefault('cloth_blue', F.plain('cloth_blue', '#2f5fa8', rough=0.9, bump=0.2, bump_scale=120, vary=0.04))
    M.setdefault('eggshell', F.plain('eggshell', '#f3e7c8', rough=0.5, bump=0.1, bump_scale=200, vary=0.03))
    M.setdefault('egg_spot', F.plain('egg_spot', '#6aa0c8', rough=0.5, bump=0.1))
    M.setdefault('fire', F.plain('fire', '#ffb347', emit='#ff7a1a', emit_strength=14, bump=0))
    M.setdefault('gold2', F.plain('gold2', '#e0b13a', rough=0.35, metal=1.0, bump=0))
    M.setdefault('steel', F.plain('steel', '#aab2ba', rough=0.35, metal=1.0, bump=0))
    M.setdefault('straw', F.plain('straw', '#d7b25a', rough=0.9, bump=0.3, bump_scale=60, vary=0.1))
    M.setdefault('banner', F.plain('banner', '#5b3f9e', rough=0.9, bump=0.2, bump_scale=120, vary=0.04))
    M.setdefault('water', F.plain('water', '#2fa6cc', rough=0.1, bump=0.0, vary=0.0))
    M.setdefault('crate', F.plain('crate', '#c9a062', rough=0.85, bump=0.3, bump_scale=90, vary=0.06))
    M.setdefault('clay', F.plain('clay', '#b4693b', rough=0.8, bump=0.3, bump_scale=70, vary=0.06))
    M.setdefault('sand', F.plain('sand', '#d9c08a', rough=0.95, bump=0.3, bump_scale=90, vary=0.06))


def blk(M, x0, x1, y0, y1, eave=E1, axis='y', doors=(), skip=(), two=False, roof='roof', wins=True, **kw):
    """A hall with a window on every side (auto-placed), one or two storeys."""
    w, wu = T.auto_wins(x0, x1, y0, y1, skip)
    return C.hall(M, x0, x1, y0, y1, eave, axis=axis, roof=roof, doors=list(doors),
                  wins=w if wins else [], wins_up=wu if (two and wins) else [], mid=two, **kw)


def to_entrance(M, W, H, face, k, start, seed=3):
    ex, ey = F.entrance_point(W, H, face, k)
    F.cobble_path(M, [start, (ex, ey)], seed=seed)


def flag(M, x, y, z0, h=0.5, w=0.28, mat='banner'):
    """The standard flag (user 2026-12-23, flag 1): pole still, cloth waves (flip-book), guild emblem placeholder."""
    import flag_fountain_kit as FK
    F.beam((x, y, z0), (x, y, z0 + h), 0.02, M['timber'])
    F.ellipsoid(x, y, z0 + h + 0.02, 0.025, 0.025, 0.03, M['gold'], seg=8, rings=6)
    FK.wave_flag(M, f'flag_{x:.2f}_{y:.2f}', x, y, z0 + h - 0.02, L=0.46, h=0.28, mat=mat)


def posts(M, x0, x1, y0, y1, z0, z1, t=0.05, mid_x=(), mid_y=()):
    """Corner posts (and extra posts) of an open frame."""
    for x in (x0, x1, *mid_x):
        for y in (y0, y1):
            F.beam((x, y, z0), (x, y, z1), t, M['timber'])
    for y in mid_y:
        for x in (x0, x1):
            F.beam((x, y, z0), (x, y, z1), t, M['timber'])


def rails(M, x0, x1, y0, y1, z, t=0.035):
    for (a, b) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        F.beam((a[0], a[1], z), (b[0], b[1], z), t, M['timber'])


def deck(M, x0, x1, y0, y1, z, th=0.05, mat='planks'):
    F.box((x0 + x1) / 2, (y0 + y1) / 2, z, x1 - x0, y1 - y0, th, M[mat], bevel=0.004)


def tilted(M, c, dims, rx, ry, mat, bevel=0.004):
    F.rbox(c, dims, (math.radians(rx), math.radians(ry), 0), M[mat], bevel=bevel)


def awning(M, x, y, w, d, z, mat='cloth_red', stripe='canvas', face='s'):
    """A striped awning that slopes down toward the front (south) - market stalls, doors."""
    n = max(2, int(w / 0.1))
    for i in range(n):
        xx = x - w / 2 + (i + 0.5) * w / n
        tilted(M, (xx, y - d * 0.05, z), (w / n + 0.002, d, 0.025), -22, 0, mat if i % 2 == 0 else stripe, 0.002)


def stall(M, x, y, w=0.55, d=0.3, goods='crate', col='cloth_red'):
    """An open market stall: four posts, a striped awning, a counter with goods."""
    posts(M, x - w / 2, x + w / 2, y - d / 2, y + d / 2, G, G + 0.34, 0.03)
    F.box(x, y - d / 2 + 0.03, G + 0.12, w - 0.04, 0.08, 0.04, M['planks'], bevel=0.003)
    F.box(x, y - d / 2 + 0.03, G, w - 0.04, 0.07, 0.12, M['timber'], bevel=0.003)
    awning(M, x, y, w + 0.06, d + 0.1, G + 0.4, col)
    for i in range(3):
        if goods == 'crate':
            F.crate(M, x - 0.15 + i * 0.15, y - d / 2 + 0.03, 0.06, z=G + 0.16)
        elif goods == 'sack':
            F.sack(M, x - 0.15 + i * 0.15, y - d / 2 + 0.03, 0.5)
        else:
            F.ellipsoid(x - 0.15 + i * 0.15, y - d / 2 + 0.03, G + 0.19, 0.035, 0.035, 0.03, M['fl_red'])


def wagon(M, x, y, rot=0.0, load=True):
    c, s = math.cos(rot), math.sin(rot)
    def at(dx, dy):
        return (x + c * dx - s * dy, y + s * dx + c * dy)
    F.rbox((x, y, G + 0.1), (0.5, 0.22, 0.05), (0, 0, rot), M['planks'], bevel=0.004)
    for dx in (-0.17, 0.17):
        for sy in (-1, 1):
            px, py = at(dx, sy * 0.125)
            F.rbox((px, py, G + 0.075), (0.13, 0.025, 0.13), (0, 0, rot), M['timber'], bevel=0.004)
    if load:
        for i in range(3):
            px, py = at(-0.14 + i * 0.14, 0)
            F.sack(M, px, py, 0.7, z=G + 0.125) if False else F.crate(M, px, py, 0.1, z=G + 0.125)
    px, py = at(0.36, 0)
    F.beam((x, y, G + 0.1), (px, py, G + 0.1), 0.03, M['timber'])


def tent(M, x, y, w=0.5, h=0.34, mat='canvas', axis='x'):
    """A ridge tent: two cloth slabs meeting at a ridge, closed gables."""
    ang = math.degrees(math.atan2(h, w / 2))
    L = 0.55
    for s in (-1, 1):
        if axis == 'x':
            F.rbox((x, y + s * w / 4, G + h / 2), (L, math.hypot(w / 2, h), 0.02), (math.radians(s * ang), 0, 0), M[mat], bevel=0.002)
        else:
            F.rbox((x + s * w / 4, y, G + h / 2), (math.hypot(w / 2, h), L, 0.02), (0, math.radians(-s * ang), 0), M[mat], bevel=0.002)
    F.box(x, y, G, 0.4 if axis == 'x' else w - 0.1, w - 0.1 if axis == 'x' else 0.4, 0.015, M['plaster'], bevel=0.002)


def egg(M, x, y, z, s=0.09, glow=False, spot=True):
    F.ellipsoid(x, y, z + s * 1.2, s, s, s * 1.3, M['pane_glow'] if glow else M['eggshell'], egg=0.22)
    if spot and not glow:
        for dx, dz in ((0.4, 0.5), (-0.5, 0.9), (0.1, 1.5)):
            F.ellipsoid(x + dx * s * 0.8, y - s * 0.75, z + s * dz, s * 0.2, s * 0.08, s * 0.2, M['egg_spot'], seg=8, rings=6)


def dummy(M, x, y, rot=0.0):
    """A training dummy: post, cross arm, sack body, helmet."""
    F.beam((x, y, G), (x, y, G + 0.36), 0.035, M['timber'])
    F.rbox((x, y, G + 0.27), (0.2, 0.03, 0.03), (0, 0, rot), M['timber'], bevel=0.002)
    F.ellipsoid(x, y, G + 0.22, 0.06, 0.05, 0.1, M['straw'])
    F.ellipsoid(x, y, G + 0.36, 0.045, 0.045, 0.05, M['sack'] if 'sack' in M else M['straw'])
    F.cyl(x, y, G + 0.38, 0.05, 0.03, 0.04, M['steel'], seg=10)


def rack(M, x, y, rot=0.0, n=4):
    """A weapon rack: two uprights, a rail, swords and spears leaning in it."""
    c, s = math.cos(rot), math.sin(rot)
    for dx in (-0.2, 0.2):
        F.beam((x + c * dx, y + s * dx, G), (x + c * dx, y + s * dx, G + 0.24), 0.035, M['timber'])
    F.rbox((x, y, G + 0.2), (0.44, 0.035, 0.035), (0, 0, rot), M['timber'], bevel=0.002)
    for i in range(n):
        dx = -0.16 + i * 0.107
        F.beam((x + c * dx, y + s * dx, G + 0.04), (x + c * dx, y + s * dx, G + 0.3), 0.02, M['steel'], bevel=0.001)
        F.rbox((x + c * dx, y + s * dx, G + 0.075), (0.07 * abs(s) + 0.012, 0.07 * abs(c) + 0.012, 0.015), (0, 0, 0), M['gold'], bevel=0.001)


def shield(M, face, fixed, a, z, mat='cloth_red', r=0.07):
    p = F.P(face, fixed, a, z, 0.02)
    F.rbox(p, F.D(face, r * 2, 0.03, r * 2.2), (0, 0, 0), M[mat], bevel=0.004)
    F.rbox(F.P(face, fixed, a, z, 0.04), F.D(face, 0.03, 0.02, r * 2.2), (0, 0, 0), M['steel'], bevel=0)
    F.rbox(F.P(face, fixed, a, z, 0.04), F.D(face, r * 2, 0.02, 0.03), (0, 0, 0), M['steel'], bevel=0)


def scaffold(M, x0, x1, y0, y1, z0, z1, levels=2):
    posts(M, x0, x1, y0, y1, z0, z1, 0.04, mid_x=((x0 + x1) / 2,))
    for i in range(1, levels + 1):
        z = z0 + (z1 - z0) * i / (levels + 1)
        rails(M, x0, x1, y0, y1, z, 0.03)
        deck(M, x0, x1, y0 - 0.0, y0 + 0.13, z, 0.03)
    for (a, b) in (((x0, y0, z0), (x1, y0, z1)), ((x1, y0, z0), (x0, y0, z1))):
        F.beam(a, b, 0.025, M['timber'])


def crane(M, x, y, h=1.1, jib=0.7, rot=0.0):
    """A medieval timber crane: A-frame mast, a jib, a rope and a hook with a load."""
    c, s = math.cos(rot), math.sin(rot)
    F.beam((x - 0.1 * s, y + 0.1 * c, G), (x, y, G + h), 0.045, M['timber'])
    F.beam((x + 0.1 * s, y - 0.1 * c, G), (x, y, G + h), 0.045, M['timber'])
    tip = (x + c * jib, y + s * jib, G + h - 0.08)
    F.beam((x, y, G + h), (tip[0], tip[1], tip[2] + 0.04), 0.04, M['timber'])
    F.beam((x - c * 0.2, y - s * 0.2, G + h - 0.3), (x, y, G + h * 0.62), 0.03, M['timber'])
    F.beam((tip[0], tip[1], tip[2]), (tip[0], tip[1], G + 0.3), 0.012, M['iron'], bevel=0)
    F.crate(M, tip[0], tip[1], 0.1, z=G + 0.2)


def barrels(M, pts, r=0.075, h=0.18):
    for (x, y) in pts:
        F.barrel(M, x, y, r=r, h=h)


def stone_wall_block(M, x0, x1, y0, y1, h, mat='stone', bevel=0.01):
    F.box((x0 + x1) / 2, (y0 + y1) / 2, G, x1 - x0, y1 - y0, h, M[mat], bevel=bevel)


def crenels(M, x0, x1, y0, y1, z, step=0.2, hh=0.07):
    """Battlement merlons along a rectangle edge."""
    nx = max(2, int((x1 - x0) / step)); ny = max(2, int((y1 - y0) / step))
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        for y in (y0, y1):
            F.box(x, y, z, 0.09, 0.07, hh, M['stone'], bevel=0.004)
    for j in range(1, ny):
        y = y0 + (y1 - y0) * j / ny
        for x in (x0, x1):
            F.box(x, y, z, 0.07, 0.09, hh, M['stone'], bevel=0.004)


def ladder(M, x, y, z0, z1, face='s'):
    for dx in (-0.05, 0.05):
        F.beam((x + dx, y, z0), (x + dx, y, z1), 0.025, M['timber'])
    n = int((z1 - z0) / 0.07)
    for i in range(1, n):
        z = z0 + i * 0.07
        F.beam((x - 0.05, y, z), (x + 0.05, y, z), 0.018, M['timber'])


def yard_bits(M, W, H, seed=2):
    """A few bushes and flower patches in the corners of the footprint."""
    F.bush(M, W / 2 - 0.15, H / 2 - 0.15, 0.15, seed, ['fl_white', 'fl_pink'])
    F.bush(M, -W / 2 + 0.15, H / 2 - 0.15, 0.12, seed + 1)
    F.flower_patch(M, -W / 2 + 0.25, -H / 2 + 0.2, 5, ['fl_red', 'fl_yel'], seed + 2)
    F.flower_patch(M, W / 2 - 0.25, -H / 2 + 0.2, 5, ['fl_blue', 'fl_white'], seed + 3)


# ── props shared by the Era-I building modules ────────────────
def coin(M, x, y, z, r=0.1):
    F.ellipsoid(x, y, z, r, 0.018, r, M['gold2'], seg=20, rings=8)


def gold_pile(M, x, y, s=1.0):
    for dx, dy, r in ((0, 0, 0.1), (0.09, 0.03, 0.07), (-0.08, 0.04, 0.07), (0.02, -0.07, 0.06), (0.0, 0.01, 0.07)):
        F.ellipsoid(x + dx * s, y + dy * s, G + (0.0 if r > 0.07 else 0.07) * s, r * s, r * s, r * 0.7 * s, M['gold2'], seg=10, rings=6)


def chest(M, x, y, s=1.0, rot=0.0):
    F.rbox((x, y, G + 0.05 * s), (0.2 * s, 0.12 * s, 0.1 * s), (0, 0, rot), M['planks'], bevel=0.004)
    F.rbox((x, y, G + 0.12 * s), (0.2 * s, 0.12 * s, 0.05 * s), (0, 0, rot), M['timber'], bevel=0.01)
    F.rbox((x, y, G + 0.07 * s), (0.04 * s, 0.125 * s, 0.14 * s), (0, 0, rot), M['gold2'], bevel=0.002)


def iron_door(M, face, fixed, a, w=0.32, h=0.5):
    F.rbox(F.P(face, fixed, a, G + h / 2, 0.02), F.D(face, w + 0.1, 0.06, h + 0.06), (0, 0, 0), M['stone_dk'], bevel=0.005)
    F.rbox(F.P(face, fixed, a, G + h / 2, 0.05), F.D(face, w, 0.04, h), (0, 0, 0), M['iron'], bevel=0.004)
    for z in (0.2, 0.5, 0.8):
        F.rbox(F.P(face, fixed, a, G + h * z, 0.075), F.D(face, w, 0.02, 0.04), (0, 0, 0), M['steel'], bevel=0.002)
    F.rbox(F.P(face, fixed, a, G + h / 2, 0.075), F.D(face, 0.04, 0.02, h), (0, 0, 0), M['steel'], bevel=0.002)


def bars(M, face, fixed, a, z, w=0.16, h=0.2):
    F.rbox(F.P(face, fixed, a, z, 0.02), F.D(face, w + 0.05, 0.04, h + 0.05), (0, 0, 0), M['stone_dk'], bevel=0.003)
    F.rbox(F.P(face, fixed, a, z, 0.03), F.D(face, w, 0.02, h), (0, 0, 0), M['pane_glow'], bevel=0)
    for dx in (-w / 3, 0.0, w / 3):
        F.rbox(F.P(face, fixed, a + dx, z, 0.045), F.D(face, 0.02, 0.02, h), (0, 0, 0), M['iron'], bevel=0)


def stone_box(M, x0, x1, y0, y1, h, door=True, slits=True, merlons=True, z0=None):
    """A stone block: dark plinth, barred glowing slits on every side, optional iron door
    (south) and a battlement of merlons on top."""
    zb = G if z0 is None else z0
    F.box((x0 + x1) / 2, (y0 + y1) / 2, zb, x1 - x0 + 0.06, y1 - y0 + 0.06, 0.08, M['stone_dk'], bevel=0.006)
    F.box((x0 + x1) / 2, (y0 + y1) / 2, zb + 0.08, x1 - x0, y1 - y0, h - 0.08, M['stone'], bevel=0.01)
    if slits:
        for f, fx, a0, a1 in (('s', y0, x0, x1), ('n', y1, x0, x1), ('e', x1, y0, y1), ('w', x0, y0, y1)):
            n = max(1, int((a1 - a0) / 0.8))
            for i in range(n):
                a = a0 + (a1 - a0) * (i + 0.5) / n
                if door and f == 's' and abs(a - (x0 + x1) / 2) < 0.3:
                    continue
                bars(M, f, fx, a, zb + h * 0.55, 0.12, 0.2)
    if door:
        iron_door(M, 's', y0, (x0 + x1) / 2)
    if merlons:
        crenels(M, x0, x1, y0, y1, zb + h, 0.2, 0.09)


def crenel_tower(M, x, y, r, h, ring=12, flag_h=0.0, slits=4, z0=None):
    """A round stone tower with a battlement - NO roof (user 2026-12-13: towers with
    crenellations, not roofs): wider parapet ring, merlons, glowing slits."""
    zb = G if z0 is None else z0
    F.cyl(x, y, zb, r + 0.04, r + 0.03, 0.1, M['stone_dk'], seg=24)
    F.cyl(x, y, zb + 0.1, r, r * 0.96, h - 0.1, M['stone'], seg=24)
    F.cyl(x, y, zb + h - 0.06, r + 0.06, r + 0.06, 0.1, M['stone_dk'], seg=24)
    for k in range(ring):
        a = (k + 0.5) * 2 * math.pi / ring
        F.rbox((x + math.cos(a) * (r + 0.045), y + math.sin(a) * (r + 0.045), zb + h + 0.04),
               (0.09, 0.07, 0.12), (0, 0, a), M['stone'], bevel=0.004)
    for k in range(slits):
        a = math.radians(-90 + k * 360 / slits + 25)
        for z in (0.45, 0.78):
            F.rbox((x + math.cos(a) * r * 0.97, y + math.sin(a) * r * 0.97, zb + h * z),
                   (0.07, 0.12, 0.2), (0, 0, a), M['stone_dk'], bevel=0.003)
            F.rbox((x + math.cos(a) * r * 0.985, y + math.sin(a) * r * 0.985, zb + h * z),
                   (0.045, 0.1, 0.16), (0, 0, a), M['pane_glow'], bevel=0)
    if flag_h:
        flag(M, x, y, zb + h, flag_h)


def ivy_round(M, x, y, r, ang, height, seed=1):
    """Climbing leaves up a round wall."""
    import random as _r
    rnd = _r.Random(seed)
    for i in range(int(height / 0.05)):
        a = ang + math.sin(i * 0.7) * 0.12
        z = G + 0.05 + i * 0.05
        F.ellipsoid(x + math.cos(a) * (r + 0.01), y + math.sin(a) * (r + 0.01), z,
                    0.032, 0.032, 0.026, M['leaf'] if 'leaf' in M else M['fl_green'] if 'fl_green' in M else M['straw'], seg=8, rings=6)
        if rnd.random() < 0.25:
            F.ellipsoid(x + math.cos(a) * (r + 0.03), y + math.sin(a) * (r + 0.03), z + 0.02, 0.016, 0.016, 0.016, M['fl_pink'], seg=6, rings=4)


def horse(M, x, y, rot=0.0, mat='planks'):
    c, s = math.cos(rot), math.sin(rot)
    def at(dx, dy=0.0):
        return (x + c * dx - s * dy, y + s * dx + c * dy)
    F.ellipsoid(x, y, G + 0.13, 0.12, 0.055, 0.06, M[mat])
    for dx, dy in ((-0.08, -0.03), (-0.08, 0.03), (0.08, -0.03), (0.08, 0.03)):
        p = at(dx, dy)
        F.beam((p[0], p[1], G), (p[0], p[1], G + 0.12), 0.02, M[mat], bevel=0.001)
    p = at(0.14)
    F.beam((p[0], p[1], G + 0.15), (at(0.2)[0], at(0.2)[1], G + 0.26), 0.035, M[mat], bevel=0.002)
    q = at(0.23)
    F.ellipsoid(q[0], q[1], G + 0.26, 0.04, 0.025, 0.025, M[mat])


def swords(M, face, fixed, a, z, s=1.0):
    for sg in (-1, 1):
        F.beam(F.P(face, fixed, a - sg * 0.1 * s, z - 0.1 * s, 0.03), F.P(face, fixed, a + sg * 0.1 * s, z + 0.1 * s, 0.03), 0.02 * s, M['steel'], bevel=0.001)


def target(M, x, y, rot=0.0, r=0.13):
    F.beam((x - 0.05, y, G), (x - 0.02, y, G + r * 1.6), 0.025, M['timber'])
    F.beam((x + 0.05, y, G), (x + 0.02, y, G + r * 1.6), 0.025, M['timber'])
    for i, (rr, m) in enumerate(((r, 'canvas'), (r * 0.7, 'cloth_red'), (r * 0.4, 'canvas'), (r * 0.15, 'cloth_red'))):
        F.ellipsoid(x, y - 0.02 - 0.004 * i, G + r * 1.5, rr, 0.012, rr, M[m], seg=16, rings=6)


def sand_ring(M, cx, cy, r, posts_n=28):
    """A fenced round fighting ring on sand."""
    F.cyl(cx, cy, G, r, r, 0.025, M['sand'], seg=32)
    for k in range(posts_n):
        a = k * 2 * math.pi / posts_n
        F.beam((cx + math.cos(a) * r, cy + math.sin(a) * r, G), (cx + math.cos(a) * r, cy + math.sin(a) * r, G + 0.2), 0.04, M['timber'])
    for z in (0.08, 0.17):
        for k in range(posts_n):
            a, b = k * 2 * math.pi / posts_n, (k + 1) * 2 * math.pi / posts_n
            F.beam((cx + math.cos(a) * r, cy + math.sin(a) * r, G + z), (cx + math.cos(b) * r, cy + math.sin(b) * r, G + z), 0.025, M['timber'])


def passage_roof(M, cx, cy, length, span, z0, pitch=35):
    return F.gable_roof(M, cx, cy, z0, length, span, 'x', M['roof'], oh=0.04, oe=0.03, pitch=pitch)


# ── market props (2026-12-13): shared by every merchant building ──────────────────────────
def market_fountain(M, x, y, r=0.5):
    """An eight-sided stone basin with a water surface, a fluted column and a gold
    balance scale on top: the Trade Center's landmark in the middle of the square."""
    F.cyl(x, y, G, r + 0.06, r + 0.06, 0.05, M['stone_dk'], seg=8)
    F.cyl(x, y, G + 0.05, r, r, 0.16, M['stone'], seg=8)
    F.cyl(x, y, G + 0.21, r + 0.03, r + 0.03, 0.04, M['stone_dk'], seg=8)
    F.cyl(x, y, G + 0.19, r - 0.06, r - 0.06, 0.012, M['water'], seg=8)
    F.cyl(x, y, G + 0.2, 0.09, 0.07, 0.38, M['stone'], seg=8)
    F.cyl(x, y, G + 0.56, 0.13, 0.1, 0.05, M['stone_dk'], seg=8)
    F.cyl(x, y, G + 0.58, 0.03, 0.02, 0.22, M['timber'], seg=6)
    z = G + 0.8
    F.beam((x - 0.2, y, z), (x + 0.2, y, z), 0.022, M['gold2'])
    for s in (-1, 1):
        F.beam((x + s * 0.2, y, z), (x + s * 0.2, y, z - 0.07), 0.006, M['iron'], bevel=0)
        F.cyl(x + s * 0.2, y, z - 0.1, 0.07, 0.05, 0.03, M['gold2'], seg=12)
    for k in range(4):                                  # four spouts into the basin
        a = k * math.pi / 2 + math.pi / 4
        F.ellipsoid(x + math.cos(a) * (r - 0.1), y + math.sin(a) * (r - 0.1), G + 0.2, 0.018, 0.018, 0.03, M['water'])


def handcart(M, x, y, rot=0.0, load='crates'):
    """A two-wheeled hand cart with shafts, a box and a load."""
    c, s = math.cos(rot), math.sin(rot)
    def at(dx, dy):
        return (x + c * dx - s * dy, y + s * dx + c * dy)
    F.rbox((x, y, G + 0.12), (0.32, 0.2, 0.04), (0, 0, rot), M['planks'], bevel=0.003)
    for sy in (-1, 1):
        px, py = at(0, sy * 0.108)
        F.rbox((px, py, G + 0.16), (0.32, 0.02, 0.08), (0, 0, rot), M['planks'], bevel=0.003)
        wv, wr, wz = sy * 0.13, 0.075, G + 0.075
        n = 16                                                          # a round wheel: a rim of 16 short beams, 6 spokes, a hub
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            p0, p1 = at(wr * math.cos(a0), wv), at(wr * math.cos(a1), wv)
            F.beam((*p0, wz + wr * math.sin(a0)), (*p1, wz + wr * math.sin(a1)), 0.02, M['timber'], bevel=0.002)
        for k in range(6):
            a = math.pi * k / 3
            p0, p1 = at(-wr * 0.95 * math.cos(a), wv), at(wr * 0.95 * math.cos(a), wv)
            F.beam((*p0, wz - wr * 0.95 * math.sin(a)), (*p1, wz + wr * 0.95 * math.sin(a)), 0.012, M['timber'], bevel=0.001)
        hx, hy = at(0.0, wv)
        F.ellipsoid(hx, hy, wz, 0.016, 0.016, 0.016, M['iron'], seg=8, rings=5)
        F.beam((*at(0.12, sy * 0.07), G + 0.13), (*at(-0.3, sy * 0.07), G + 0.13), 0.016, M['timber'])   # straight shafts
    F.beam((*at(-0.3, -0.07), G + 0.13), (*at(-0.3, 0.07), G + 0.13), 0.02, M['timber'])                  # the straight grip
    if load == 'crates':
        for i in range(2):
            px, py = at(-0.06 + i * 0.12, 0)
            F.crate(M, px, py, 0.1, rot, z=G + 0.14)
    else:
        for i in range(3):
            px, py = at(-0.08 + i * 0.09, 0)
            F.sack(M, px, py, 0.8)


def cloth_rack(M, x, y, rot=0.0, n=4):
    """A drying/display rack with hanging cloth in the merchants' colours."""
    c, s = math.cos(rot), math.sin(rot)
    for sx in (-1, 1):
        F.beam((x + c * sx * 0.3, y + s * sx * 0.3, G), (x + c * sx * 0.3, y + s * sx * 0.3, G + 0.42), 0.025, M['timber'])
    F.beam((x - c * 0.3, y - s * 0.3, G + 0.42), (x + c * 0.3, y + s * 0.3, G + 0.42), 0.022, M['timber'])
    cols = ('cloth_red', 'cloth_blue', 'banner', 'gold2')
    for i in range(n):
        t = -0.22 + 0.44 * i / max(1, n - 1)
        F.rbox((x + c * t, y + s * t, G + 0.27), (0.08, 0.012, 0.28), (0, 0, rot), M[cols[i % 4]], bevel=0.002)


def winch(M, x, y, z, dx=1.0, dy=0.0, drop=0.38):
    """A hoist arm out of a gable: a beam, a brace, a pulley, a rope and a hook with a crate."""
    ex, ey = x + dx * 0.4, y + dy * 0.4
    F.beam((x, y, z), (ex, ey, z), 0.04, M['timber'])
    F.beam((x, y, z - 0.22), (x + dx * 0.28, y + dy * 0.28, z - 0.02), 0.025, M['timber'])
    F.cyl(ex, ey, z - 0.03, 0.04, 0.04, 0.025, M['iron'], seg=10)
    F.beam((ex, ey, z - 0.03), (ex, ey, z - drop), 0.008, M['straw'], bevel=0)
    F.beam((ex, ey, z - drop), (ex, ey, z - drop - 0.05), 0.014, M['iron'], bevel=0)
    F.crate(M, ex, ey, 0.1, z=z - drop - 0.12)


def scale_post(M, x, y, s=1.0):
    """A merchant's post: a pole with a gold balance, a coin sign below."""
    F.beam((x, y, G), (x, y, G + 0.55 * s), 0.03 * s, M['timber'])
    F.beam((x - 0.14 * s, y, G + 0.55 * s), (x + 0.14 * s, y, G + 0.55 * s), 0.02 * s, M['gold2'])
    for sg in (-1, 1):
        F.cyl(x + sg * 0.14 * s, y, G + 0.46 * s, 0.05 * s, 0.04 * s, 0.025 * s, M['gold2'], seg=10)
    coin(M, x, y - 0.02, G + 0.3 * s, 0.07 * s)


def jar(M, x, y, s=1.0):
    """A clay storage jar: round belly, narrow neck, a lip."""
    F.ellipsoid(x, y, G + 0.07 * s, 0.055 * s, 0.055 * s, 0.07 * s, M['clay'], seg=12, rings=8)
    F.cyl(x, y, G + 0.12 * s, 0.025 * s, 0.03 * s, 0.05 * s, M['clay'], seg=10)
    F.cyl(x, y, G + 0.165 * s, 0.036 * s, 0.036 * s, 0.014 * s, M['clay'], seg=10)


def basket(M, x, y, s=1.0, goods='fl_red'):
    """A woven basket heaped with produce."""
    F.cyl(x, y, G, 0.075 * s, 0.09 * s, 0.09 * s, M['straw'], seg=12)
    for k in range(5):
        a = k * 1.26
        F.ellipsoid(x + math.cos(a) * 0.035 * s, y + math.sin(a) * 0.035 * s, G + 0.1 * s, 0.03 * s, 0.03 * s, 0.025 * s, M[goods])
    F.ellipsoid(x, y, G + 0.115 * s, 0.03 * s, 0.03 * s, 0.025 * s, M[goods])


def carpet(M, x, y, w=0.5, d=0.3, rot=0.0, col='cloth_red'):
    """A woven rug laid out on the ground, with a contrasting border."""
    F.rbox((x, y, G + 0.006), (w, d, 0.012), (0, 0, rot), M[col], bevel=0.001)
    F.rbox((x, y, G + 0.011), (w - 0.07, d - 0.07, 0.008), (0, 0, rot), M['gold2'], bevel=0.001)
    F.rbox((x, y, G + 0.014), (w - 0.13, d - 0.13, 0.008), (0, 0, rot), M['cloth_blue' if col != 'cloth_blue' else 'cloth_red'], bevel=0.001)


def big_scale(M, x, y, s=1.8):
    """The merchant's balance on a stout stone-footed post, a crate of weights below."""
    F.box(x, y, G, 0.26 * s / 1.8 * 1.0 + 0.1, 0.26 * s / 1.8 * 1.0 + 0.1, 0.08, M['stone'], bevel=0.008)
    F.beam((x, y, G + 0.08), (x, y, G + 0.5 * s), 0.035, M['timber'])
    zt = G + 0.5 * s
    F.beam((x - 0.25 * s / 1.8 * 1.0, y, zt), (x + 0.25 * s / 1.8 * 1.0, y, zt), 0.022, M['gold2'])
    for sg in (-1, 1):
        px = x + sg * 0.25 * s / 1.8
        for k in (-1, 1):
            F.beam((px, y, zt), (px + k * 0.07, y, zt - 0.2 * s / 1.8), 0.005, M['iron'], bevel=0)
        F.cyl(px, y, zt - 0.22 * s / 1.8, 0.1, 0.08, 0.03, M['gold2'], seg=14)
    F.sack(M, x - 0.25 * s / 1.8, y, 0.5)
    F.ellipsoid(x + 0.25 * s / 1.8, y, zt - 0.17 * s / 1.8, 0.035, 0.035, 0.03, M['gold2'])


def market_awning(M, face, fixed, a, w=1.1, d=0.55, z=None, stripe_w=0.09, mats=('canvas', 'timber')):
    """A broad striped market awning pitched from a house/wall face (s, n, e or w) down to its
    front edge, with a valance and two front posts. Built as a clean staircase of whole-voxel
    boxes (no rotated slabs): every stripe is 6 voxels wide, edges are straight and crisp."""
    z = G + 0.55 if z is None else z
    V = F.VOX
    sw, st, dz, th = 6 * V, 4 * V, 2 * V, 3 * V
    n = max(2, int(round(w / sw)))
    t0 = F.on_grid(a - n * sw / 2)
    ns = max(2, int(round(d * 0.91 / st)))
    sgn = {'s': -1, 'n': 1, 'e': 1, 'w': -1}[face]
    along_x = face in ('s', 'n')
    f0, z0 = F.on_grid(fixed), F.on_grid(z)
    zf = z0 - (ns - 1) * dz - th - 0.05                    # bottom of the valance
    for i in range(n):
        t = t0 + (i + 0.5) * sw
        m = mats[i % 2]
        for k in range(ns):
            off = f0 + sgn * (k + 0.5) * st
            zb = z0 - k * dz - th
            if along_x:
                F.box(t, off, zb, sw, st, th, M[m], bevel=0)
            else:
                F.box(off, t, zb, st, sw, th, M[m], bevel=0)
        fo = f0 + sgn * (ns * st + 0.006)
        if along_x:
            F.box(t, fo, zf, sw, 0.02, 0.06, M[m], bevel=0)
        else:
            F.box(fo, t, zf, 0.02, sw, 0.06, M[m], bevel=0)
    for s in (-1, 1):
        tp = t0 + (n * sw) / 2 + s * (n * sw / 2 - 0.03)
        fp = f0 + sgn * ns * st
        if along_x:
            F.beam((tp, fp, G), (tp, fp, zf + 0.02), 0.025, M['timber'])
        else:
            F.beam((fp, tp, G), (fp, tp, zf + 0.02), 0.025, M['timber'])


def spice_table(M, x, y, rot=0.0):
    """A table with bowls of spices and powders."""
    F.rbox((x, y, G + 0.1), (0.5, 0.22, 0.03), (0, 0, rot), M['planks'], bevel=0.003)
    for sg in (-1, 1):
        F.rbox((x + math.cos(rot) * sg * 0.22, y + math.sin(rot) * sg * 0.22, G + 0.05), (0.03, 0.18, 0.1), (0, 0, rot), M['timber'], bevel=0.002)
    cols = ('fl_red', 'fl_yel', 'straw', 'banner')
    for i in range(4):
        t = -0.18 + i * 0.12
        px, py = x + math.cos(rot) * t, y + math.sin(rot) * t
        F.cyl(px, py, G + 0.115, 0.045, 0.035, 0.03, M['clay'], seg=10)
        F.ellipsoid(px, py, G + 0.15, 0.04, 0.04, 0.02, M[cols[i]])


def arched_gate_leaf(M, x, y, w=0.45, h=0.8, rot=0.0):
    """One open gate leaf of planks with iron straps and a rounded top, standing at angle rot."""
    c, s = math.cos(rot), math.sin(rot)
    F.rbox((x, y, G + h / 2 - 0.04), (w, 0.05, h - 0.08), (0, 0, rot), M['planks'], bevel=0.004)
    F.rbox((x, y, G + h - 0.04), (w * 0.8, 0.05, 0.08), (0, 0, rot), M['planks'], bevel=0.004)
    for fz in (0.22, 0.55):
        F.rbox((x, y, G + fz), (w + 0.02, 0.06, 0.035), (0, 0, rot), M['iron'], bevel=0.001)
    for k in (-1, 1):
        F.rbox((x + c * k * w * 0.4, y + s * k * w * 0.4, G + h / 2 - 0.04), (0.04, 0.06, h - 0.1), (0, 0, rot), M['timber'], bevel=0.003)


def crenel(M, axis, a0, a1, c0, c1, z, mh=0.17, mw=0.2, gap=0.13):
    """The standard battlement (the Gold Vault's, user 2026-12-25): merlons the FULL depth of the wall they stand on,
    each with a lighter cap, the row starting and ending with a merlon. axis 'x': the wall runs along x, depth c0..c1."""
    n = max(1, round(((a1 - a0) + gap) / (mw + gap)))
    w = ((a1 - a0) - (n - 1) * gap) / n
    for i in range(n):
        s0 = a0 + i * (w + gap)
        sm = s0 + w / 2
        if axis == 'x':
            F.box(sm, (c0 + c1) / 2, z, w, c1 - c0, mh, M['stone'], bevel=0.003)
            F.box(sm, (c0 + c1) / 2, z + mh, w + 0.016, c1 - c0 + 0.016, 0.03, M['stone_lt'] if 'stone_lt' in M else M['stone'], bevel=0.004)
        else:
            F.box((c0 + c1) / 2, sm, z, c1 - c0, w, mh, M['stone'], bevel=0.003)
            F.box((c0 + c1) / 2, sm, z + mh, c1 - c0 + 0.016, w + 0.016, 0.03, M['stone_lt'] if 'stone_lt' in M else M['stone'], bevel=0.004)
