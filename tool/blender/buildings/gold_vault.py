"""The Gold Vault, 1:1 after the user's concept picture (2026-12-17): a walled stone treasury.

A crenellated curtain wall round a sandy court, a crenellated corner tower at SW and NE, a tall
keep tower with the purple banner at NW, and at the west back of the court the two-storey stone
hall (its north wall is part of the curtain wall) under a dark red tile roof: its south gable carries the arched door on a landing that a
stone stair with a balustrade climbs to, a barred cellar gate under the landing, barred arched
windows, a chimney. In the court a big heap of gold bars, open chests of coins; a
wooden wall walk on the inside of the west wall; by the east gate two chests, a lean-to
shed and a wall-walk deck, the open iron gate leaf; a guard with a spear outside the south wall.

Footprint 4 x 5 (x east, y north, centred). The gate is on the EAST side (cell 2); ONE straight
sandy path leads from it to the foot of the stair.
"""
import math

import fw_kit as F
import civic_kit as C
import era1_common as E
import flag_fountain_kit as FK
from buildings import gold_wagon as WAGON

G = F.G
V = F.VOX
ID = 'gold_vault'
W, H = 4, 5
ENTRANCE = ('e', 2)                       # the gate: y = 0
HEADROOM = 1.0
CHIMNEY = (-0.2, 1.95, G + 2.85)
# court cells the monsters may walk (grid x from the west, y from the NORTH): the gate row to the stair foot
WALKWAY_TO = [(3, 2), (2, 2)]

M = {}


def g(v):
    return F.on_grid(v)


def bx(x0, x1, y0, y1, z0, z1, mat, bevel=0.006):
    """A box by bounds; z relative to the ground."""
    F.box((x0 + x1) / 2, (y0 + y1) / 2, G + z0, x1 - x0, y1 - y0, z1 - z0, M[mat], bevel=bevel)


# ── openings (stone ring, dark pane, iron lattice) on the voxel grid ──────────────────────
def arch_rows(w, hr, steps=4):
    R = w / 2
    dz = R / steps
    rows = [(R, 0.0, hr)]
    for i in range(steps):
        zc = (i + 0.5) * dz
        rows.append((math.sqrt(max(R * R - zc * zc, 0.0)), hr + i * dz, dz))
    return rows


def opening(face, fixed, a, zb, w, h, arch=True, bars=True, fr=3):
    """A barred window: pane sunk one voxel, stone ring two voxels proud, iron lattice."""
    w = max(4, round(w / V / 2)) * 2 * V
    a = round(a / V) * V
    zb = round(zb / V) * V
    h = round(h / V) * V
    hr = h - (w / 2 if arch else 0.0)
    rows = arch_rows(w, hr) if arch else [(w / 2, 0.0, h)]
    z0 = G + zb
    for hw, zo, dz in rows:
        F.rbox(F.P(face, fixed, a, z0 + zo + dz / 2, 0.5 * V), F.D(face, 2 * hw, V, dz), (0, 0, 0), M['pane_glow'], bevel=0)
        for s in (-1, 1):
            F.rbox(F.P(face, fixed, a + s * (hw + fr * V / 2), z0 + zo + dz / 2, V), F.D(face, fr * V, 2 * V, dz),
                   (0, 0, 0), M['stone_lt'], bevel=0)
    top = z0 + h
    hw_top = rows[-1][0]
    F.rbox(F.P(face, fixed, a, top + fr * V / 2, V), F.D(face, 2 * (hw_top + fr * V), 2 * V, fr * V), (0, 0, 0), M['stone_lt'], bevel=0)
    F.rbox(F.P(face, fixed, a, z0 - V, 1.5 * V), F.D(face, w + 2 * fr * V + 2 * V, 3 * V, 2 * V), (0, 0, 0), M['stone_lt'], bevel=0)
    if bars:
        nb = 0 if w < 0.14 else (1 if w < 0.3 else 2)
        for i in range(-nb, nb + 1):
            u = i * w / (2 * nb + 1) * 1.0 if nb else 0.0
            u = i * (w - 4 * V) / (2 * nb) if nb else 0.0
            ht = hr + (math.sqrt(max((w / 2) ** 2 - u * u, 0.0)) if arch else 0.0)
            F.rbox(F.P(face, fixed, a + u, z0 + ht / 2, 1.6 * V), F.D(face, 2 * V, 1.6 * V, ht), (0, 0, 0), M['bar_black'], bevel=0)
        for fz in ((0.35, 0.7) if hr > 0.2 else (0.5,)):
            F.rbox(F.P(face, fixed, a, z0 + hr * fz, 1.6 * V), F.D(face, w, 1.6 * V, 2 * V), (0, 0, 0), M['bar_black'], bevel=0)


def arch_door(face, fixed, a, zb, w, h):
    """The arched double door in a stone ring, iron straps; planks leaf recessed a voxel."""
    w = max(6, round(w / V / 2)) * 2 * V
    a = round(a / V) * V
    zb = round(zb / V) * V
    h = round(h / V) * V
    hr = h - w / 2
    rows = arch_rows(w, hr, steps=5)
    z0 = G + zb
    for hw, zo, dz in rows:
        F.rbox(F.P(face, fixed, a, z0 + zo + dz / 2, 0.6 * V), F.D(face, 2 * hw, 1.2 * V, dz), (0, 0, 0), M['planks'], bevel=0)
        for s in (-1, 1):
            F.rbox(F.P(face, fixed, a + s * (hw + 2.5 * V), z0 + zo + dz / 2, 1.2 * V), F.D(face, 5 * V, 2.4 * V, dz),
                   (0, 0, 0), M['stone_lt'], bevel=0)
    F.rbox(F.P(face, fixed, a, z0 + h + 2 * V, 1.2 * V), F.D(face, 2 * (rows[-1][0] + 5 * V), 2.4 * V, 4 * V), (0, 0, 0), M['stone_lt'], bevel=0)
    F.rbox(F.P(face, fixed, a, z0 + 0.5 * hr, 1.0 * V + 0.5 * V), F.D(face, 2 * V, 2 * V, hr), (0, 0, 0), M['timber'], bevel=0)   # the leaf split
    for fz in (0.22, 0.7):
        F.rbox(F.P(face, fixed, a, z0 + hr * fz, 1.8 * V), F.D(face, w, 1.2 * V, 2 * V), (0, 0, 0), M['iron'], bevel=0)
    for s in (-1, 1):
        c = F.P(face, fixed, a + s * w * 0.22, z0 + hr * 0.5, 2.4 * V)
        F.ellipsoid(c.x, c.y, c.z, 0.013, 0.013, 0.013, M['iron'], seg=8, rings=6)
    F.rbox(F.P(face, fixed, a, z0 - 0.012, 0.09), F.D(face, w + 0.22, 0.2, 0.045), (0, 0, 0), M['stone'])      # the sill


# ── walls, pillars, towers ───────────────────────────────────────────────────────────────
def merl(axis, a0, a1, c0, c1, z, mh=0.17, mw=0.2, gap=0.13):
    """Merlons along a wall top (axis = the wall's direction), starting and ending with one."""
    n = max(1, round(((a1 - a0) + gap) / (mw + gap)))
    w = ((a1 - a0) - (n - 1) * gap) / n
    for i in range(n):
        s0 = a0 + i * (w + gap)
        if axis == 'x':
            bx(s0, s0 + w, c0, c1, z, z + mh, 'stone')
            bx(s0 - 0.008, s0 + w + 0.008, c0 - 0.008, c1 + 0.008, z + mh, z + mh + 0.03, 'stone_lt', bevel=0.004)
        else:
            bx(c0, c1, s0, s0 + w, z, z + mh, 'stone')
            bx(c0 - 0.008, c1 + 0.008, s0 - 0.008, s0 + w + 0.008, z + mh, z + mh + 0.03, 'stone_lt', bevel=0.004)


def wall(axis, a0, a1, c0, c1, h=0.64, merlons=True, pad=0.03):
    """A thin curtain wall: dark plinth, stone body, merlons. axis 'x': runs along x at y in [c0, c1]."""
    if axis == 'x':
        bx(a0, a1, c0 - pad, c1 + pad, 0, 0.1, 'stone_dk')
        bx(a0, a1, c0, c1, 0.1, h, 'stone')
        if merlons:
            merl('x', a0, a1, c0, c1, h)
    else:
        bx(c0 - pad, c1 + pad, a0, a1, 0, 0.1, 'stone_dk')
        bx(c0, c1, a0, a1, 0.1, h, 'stone')
        if merlons:
            merl('y', a0, a1, c0, c1, h)


def pillar(cx, cy, s=0.32, h=1.0):
    h0 = s / 2
    bx(cx - h0 - 0.03, cx + h0 + 0.03, cy - h0 - 0.03, cy + h0 + 0.03, 0, 0.1, 'stone_dk')
    bx(cx - h0, cx + h0, cy - h0, cy + h0, 0.1, h, 'stone_lt')
    bx(cx - h0 - 0.025, cx + h0 + 0.025, cy - h0 - 0.025, cy + h0 + 0.025, h, h + 0.05, 'stone_lt')
    bx(cx - h0 - 0.015, cx + h0 + 0.015, cy - h0 - 0.015, cy + h0 + 0.015, h - 0.045, h, 'stone_dk')


def tower(x0, x1, y0, y1, h, slit_z, crates=True, tag='t', skip=()):
    """A square crenellated tower: plinth, body, corbels under a projecting parapet with merlons."""
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    bx(x0 - 0.03, x1 + 0.03, y0 - 0.03, y1 + 0.03, 0, 0.12, 'stone_dk')
    zb = h - 0.24
    bx(x0, x1, y0, y1, 0.12, zb, 'stone')
    # corbels
    for f, fx, a0, a1 in (('s', y0, x0, x1), ('n', y1, x0, x1), ('e', x1, y0, y1), ('w', x0, y0, y1)):
        n = max(2, int((a1 - a0) / 0.12))
        for i in range(n):
            a = a0 + (i + 0.5) * (a1 - a0) / n
            p = F.P(f, fx, a, G + h - 0.31, 0.03)
            F.rbox(p, F.D(f, 0.05, 0.06, 0.15), (0, 0, 0), M['stone_dk'], bevel=0.004)
    bx(x0 - 0.055, x1 + 0.055, y0 - 0.055, y1 + 0.055, zb, h - 0.08, 'stone')
    bx(x0 - 0.06, x1 + 0.06, y0 - 0.06, y1 + 0.06, zb, zb + 0.025, 'stone_dk')
    # the floor inside the parapet
    bx(x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, h - 0.08, h - 0.02, 'stone_dk')
    pt = 0.075
    ox0, ox1, oy0, oy1 = x0 - 0.055, x1 + 0.055, y0 - 0.055, y1 + 0.055
    bx(ox0, ox1, oy0, oy0 + pt, h - 0.02, h + 0.04, 'stone')
    bx(ox0, ox1, oy1 - pt, oy1, h - 0.02, h + 0.04, 'stone')
    bx(ox0, ox0 + pt, oy0 + pt, oy1 - pt, h - 0.02, h + 0.04, 'stone')
    bx(ox1 - pt, ox1, oy0 + pt, oy1 - pt, h - 0.02, h + 0.04, 'stone')
    mz = h + 0.04
    merl('x', ox0, ox1, oy0, oy0 + pt, mz, mh=0.14, mw=0.17, gap=0.1)
    merl('x', ox0, ox1, oy1 - pt, oy1, mz, mh=0.14, mw=0.17, gap=0.1)
    merl('y', oy0 + 0.27, oy1 - 0.27, ox0, ox0 + pt, mz, mh=0.14, mw=0.17, gap=0.1)
    merl('y', oy0 + 0.27, oy1 - 0.27, ox1 - pt, ox1, mz, mh=0.14, mw=0.17, gap=0.1)
    for f, fx, a in (('s', y0, xm), ('n', y1, xm), ('e', x1, ym), ('w', x0, ym)):
        if f in skip:
            continue
        opening(f, fx, a, slit_z, 0.1, 0.26, arch=True, bars=True, fr=2)
    if crates:
        F.crate(M, xm - 0.07, ym + 0.03, 0.12, 0.3, z=G + h - 0.02, kind=1)
        F.crate(M, xm + 0.09, ym - 0.04, 0.09, 0.9, z=G + h - 0.02, kind=2)


# ── the hall ─────────────────────────────────────────────────────────────────────────────
HX0, HX1, HY0, HY1 = g(-1.0), g(0.6), g(0.45), g(2.1)       # the north wall of the hall IS the curtain wall (outer face y = 2.1)
EAVE = F.on_grid(1.5)
PITCH = 42.0
FLOOR = F.on_grid(0.72)                         # the upper floor / landing height


def quoins(x0, x1, y0, y1, h):
    for (cx, cy, sx, sy) in ((x0, y0, -1, -1), (x1, y0, 1, -1), (x0, y1, -1, 1), (x1, y1, 1, 1)):
        z, j = 0.1, 0
        while z < h - 0.05:
            lx, ly = (0.15, 0.09) if j % 2 == 0 else (0.09, 0.15)
            xa, xb = sorted((cx, cx - sx * lx))
            ya, yb = (cy - 0.015, cy) if sy < 0 else (cy, cy + 0.015)
            bx(xa, xb, ya, yb, z, z + 0.095, 'stone_lt', bevel=0.004)
            xa, xb = (cx - 0.015, cx) if sx < 0 else (cx, cx + 0.015)
            ya, yb = sorted((cy, cy - sy * ly))
            bx(xa, xb, ya, yb, z, z + 0.095, 'stone_lt', bevel=0.004)
            z += 0.105
            j += 1


def hall():
    x0, x1, y0, y1 = HX0, HX1, HY0, HY1
    xm = (x0 + x1) / 2
    bx(x0 - 0.03, x1 + 0.03, y0 - 0.0, y1 + 0.03, 0, 0.1, 'stone_dk')
    bx(x0, x1, y0, y1, 0.1, EAVE, 'stone')
    quoins(x0, x1, y0, y1, EAVE)
    # the string course between the storeys, all round
    zs = FLOOR - 0.03
    bx(x0 - 0.0, x1 + 0.03, y1, y1 + 0.03, zs, zs + 0.06, 'stone_lt')
    bx(x1, x1 + 0.03, y0, y1, zs, zs + 0.06, 'stone_lt')
    bx(x0 - 0.03, x0, y0, y1, zs, zs + 0.06, 'stone_lt')
    # roof
    zr = F.gable_roof(M, xm, (y0 + y1) / 2 - 0.03, G + EAVE, y1 - y0 - 0.06, x1 - x0, 'y', M['roof_br'], oh=0.08, oe=0.0, pitch=PITCH)
    for face, fixed in (('s', y0), ('n', y1)):
        F.gable_fill(M, face, fixed, x0, x1, G + EAVE, pitch=PITCH, depth=0.07, mat='stone')
        # the stone coping along the rake
        half = (x1 - x0) / 2
        apex = G + EAVE + half * math.tan(math.radians(PITCH))
        off = 0.035
        for sg in (-1, 1):
            F.beam(F.P(face, fixed, xm + sg * (half + 0.02), G + EAVE - 0.01, off),
                   F.P(face, fixed, xm, apex + 0.025, off), 0.085, M['stone_lt'], bevel=0.006)
        c = F.P(face, fixed, xm, apex + 0.04, off)
        F.box(c.x, c.y, c.z - 0.06, 0.16, 0.14, 0.24, M['stone_lt'], bevel=0.006)
        for sg in (-1, 1):                                   # kneeler blocks at the eave corners
            c = F.P(face, fixed, xm + sg * (half + 0.05), G + EAVE - 0.02, off)
            F.box(c.x, c.y, c.z - 0.04, 0.12 if face in 'sn' else 0.1, 0.12 if face in 'ew' else 0.1, 0.1, M['stone_lt'], bevel=0.006)
    # rafter tails under the eaves, east and west
    n = int((y1 - y0) / 0.17)
    for i in range(n + 1):
        yy = y0 + 0.06 + (y1 - y0 - 0.12) * i / n
        for xx, sg in ((x1, 1), (x0, -1)):
            F.box(xx + sg * 0.035, yy, G + EAVE - 0.075, 0.07, 0.05, 0.075, M['timber'], bevel=0.003)
    # chimney: a stack rising out of the north gable wall (its face a little proud of the gable), through the roof
    cx_ = xm
    cy0, cy1 = y1 - 0.26, y1 + 0.02
    bx(cx_ - 0.13, cx_ + 0.13, cy0, cy1, EAVE + 0.3, zr - G + 0.36, 'stone_lt')
    zc0 = zr - G + 0.36                                          # the cap: a proud frame, the flue sunk in it, two clay pots
    for (a0, a1, b0, b1) in ((cx_ - 0.16, cx_ + 0.16, cy0 - 0.03, cy0 + 0.03), (cx_ - 0.16, cx_ + 0.16, cy1 - 0.03, cy1 + 0.03),
                             (cx_ - 0.16, cx_ - 0.10, cy0 + 0.03, cy1 - 0.03), (cx_ + 0.10, cx_ + 0.16, cy0 + 0.03, cy1 - 0.03)):
        bx(a0, a1, b0, b1, zc0, zc0 + 0.07, 'stone_lt')
    bx(cx_ - 0.10, cx_ + 0.10, cy0 + 0.03, cy1 - 0.03, zc0, zc0 + 0.03, 'iron')
    for dx in (-0.055, 0.055):
        F.cyl(cx_ + dx, (cy0 + cy1) / 2, G + zc0 + 0.03, 0.045, 0.04, 0.12, M['clay'], seg=12)
        F.cyl(cx_ + dx, (cy0 + cy1) / 2, G + zc0 + 0.15, 0.052, 0.052, 0.025, M['clay'], seg=12)
        F.ellipsoid(cx_ + dx, (cy0 + cy1) / 2, G + zc0 + 0.172, 0.03, 0.03, 0.008, M['iron'], seg=10, rings=4)
    # windows: upper arched, lower square, both barred; the gable windows
    for fy in (1.0, 1.7):
        for f, fx in (('e', x1), ('w', x0)):
            if f == 'w' and fy > 1.1:
                continue                                     # the keep stands against this wall
            opening(f, fx, fy, FLOOR + 0.2, 0.2, 0.36, arch=True)
            opening(f, fx, fy, 0.3, 0.2, 0.26, arch=False)
    opening('n', y1, -0.65, FLOOR + 0.2, 0.2, 0.36, arch=True)
    opening('n', y1, 0.15, FLOOR + 0.2, 0.2, 0.36, arch=True)
    opening('n', y1, -0.25, 0.3, 0.2, 0.26, arch=False)
    opening('s', y0, 0.25, FLOOR + 0.2, 0.2, 0.36, arch=True)
    opening('s', y0, 0.25, 0.3, 0.2, 0.26, arch=False)
    opening('s', y0, -0.45, EAVE + 0.06, 0.12, 0.24, arch=True, fr=2)       # the gable window
    opening('n', y1, -0.25, EAVE + 0.06, 0.12, 0.24, arch=True, fr=2)
    return zr


def porch_and_stair():
    """The landing on its stone block (barred cellar gate below), the stair climbing east to west
    along the south gable, a balustrade; the arched door with its penthouse roof and lantern."""
    x0, x1 = HX0, g(-0.53)
    y0, y1 = g(0.08), HY0
    bx(x0 - 0.03, x1, y0 - 0.03, y1, 0, 0.1, 'stone_dk')
    bx(x0, x1, y0, y1, 0.1, FLOOR - 0.04, 'stone')
    bx(x0 - 0.015, x1 + 0.0, y0 - 0.015, y1, FLOOR - 0.04, FLOOR + 0.02, 'stone_lt')
    quoins(x0, x1, y0, y1, FLOOR - 0.04)
    # the stair: solid steps running east, down from the landing
    n = 11
    rise = FLOOR / n
    tread = 0.115
    for j in range(n - 1):
        xa = x1 + j * tread
        top = FLOOR - (j + 1) * rise
        bx(xa, xa + tread, y0, y1, 0.0, top, 'stone')
        bx(xa - 0.006, xa + tread + 0.006, y0 - 0.006, y1, top - 0.025, top, 'stone_lt', bevel=0.004)
    xf = x1 + (n - 1) * tread                              # the foot
    zl = lambda x: FLOOR - (FLOOR / (n * tread)) * (x - x1)
    yb = y0 + 0.035
    # balustrade along the stair and the landing
    k = int((xf - x1) / 0.1)
    for i in range(k + 1):
        x = x1 + 0.03 + (xf - x1 - 0.06) * i / k
        F.box(x, yb, G + zl(x) - 0.0 - (FLOOR / (n * tread)) * 0.0 - 0.015, 0.032, 0.032, 0.24, M['stone_lt'], bevel=0.004)
    F.beam((x1, yb, G + FLOOR + 0.22), (xf, yb, G + zl(xf) + 0.22), 0.05, M['stone_lt'], bevel=0.005)
    kk = int((x1 - x0) / 0.1)
    for i in range(1, kk):
        x = x0 + (x1 - x0) * i / kk
        F.box(x, yb, G + FLOOR + 0.02, 0.032, 0.032, 0.2, M['stone_lt'], bevel=0.004)
    F.beam((x0 + 0.035, yb, G + FLOOR + 0.22), (x1, yb, G + FLOOR + 0.22), 0.05, M['stone_lt'], bevel=0.005)
    kw = int((y1 - y0) / 0.1)
    for i in range(1, kw):
        y = y0 + (y1 - y0) * i / kw
        F.box(x0 + 0.035, y, G + FLOOR + 0.02, 0.032, 0.032, 0.2, M['stone_lt'], bevel=0.004)
    F.beam((x0 + 0.035, y0 + 0.035, G + FLOOR + 0.22), (x0 + 0.035, y1 - 0.01, G + FLOOR + 0.22), 0.05, M['stone_lt'], bevel=0.005)
    for (nx, ny, nz) in ((x0 + 0.035, y0 + 0.035, FLOOR), (x1, yb, FLOOR), (xf - 0.02, yb, zl(xf))):
        F.box(nx, ny, G + nz, 0.07, 0.07, 0.3, M['stone_lt'], bevel=0.006)
        F.box(nx, ny, G + nz + 0.3, 0.09, 0.09, 0.035, M['stone'], bevel=0.005)
    # the door and its penthouse roof, the lantern
    da = (x0 + x1) / 2 + 0.0
    arch_door('s', HY0, da, FLOOR + 0.02, 0.24, 0.46)
    zt = FLOOR + 0.02 + 0.46 + 0.14
    th = 0.3
    F.rbox((da, HY0 - 0.095, G + zt), (0.5, 0.2 / math.cos(th), 0.035), (th, 0, 0), M['roof_dk'], bevel=0.006)
    for s in (-1, 1):
        F.beam((da + s * 0.2, HY0 - 0.01, G + zt - 0.12), (da + s * 0.2, HY0 - 0.16, G + zt - 0.04), 0.022, M['timber'], bevel=0.003)
    F.lantern(M, 's', HY0, x1 + 0.07, G + FLOOR + 0.3)


# ── the court ────────────────────────────────────────────────────────────────────────────
def coin_emblem(face, fixed, a, z, r, depth=0.012):
    """The big coin of the UI icon, built from small cells: dark outline, gold rim, face split on the diagonal
    (bright gold top-left, brown bottom-right), square hole with a dark frame. Faces s, n or e."""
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
            h = depth if mat != 'coin_dark' else depth / 3
            lo = a - r + i * c
            zb = z + r - (j + 1) * c
            if face == 'e':
                F.box(fixed + 0.004, lo, zb, h, c, c, M[mat], bevel=0)
            elif face == 'w':
                F.box(fixed - 0.004 - h, lo, zb, h, c, c, M[mat], bevel=0)
            elif face == 'n':
                F.box(lo, fixed + 0.004, zb, c, h, c, M[mat], bevel=0)
            else:
                F.box(lo, fixed - 0.004 - h, zb, c, h, c, M[mat], bevel=0)


def vault_door(face, fixed, a, zc, r):
    """The round steel vault door in a stone frame: gold rim, locking bolts, a spoked wheel, a gold hub."""
    for (da, dz, wd, ht) in ((0, r + 0.05, 2 * r + 0.14, 0.05), (0, -r - 0.05, 2 * r + 0.14, 0.05), (-r - 0.05, 0, 0.05, 2 * r + 0.05), (r + 0.05, 0, 0.05, 2 * r + 0.05)):
        F.rbox(F.P(face, fixed, a + da, G + zc + dz, 0.025), F.D(face, wd, 0.05, ht), (0, 0, 0), M['stone_lt'], bevel=0.004)
    F.rbox(F.P(face, fixed, a, G + zc, 0.01), F.D(face, 2 * r + 0.05, 0.02, 2 * r + 0.05), (0, 0, 0), M['stone_dk'], bevel=0.004)

    def disc(rad, depth, off, mat):
        p = F.P(face, fixed, a, G + zc, off)
        if face in 'sn':
            F.ellipsoid(p.x, p.y, p.z, rad, depth, rad, M[mat], seg=24, rings=10)
        else:
            F.ellipsoid(p.x, p.y, p.z, depth, rad, rad, M[mat], seg=24, rings=10)
    disc(r + 0.015, 0.03, 0.03, 'gold')
    disc(r - 0.01, 0.03, 0.045, 'steel')
    for k in range(8):
        ang = k * math.pi / 4
        p = F.P(face, fixed, a + math.cos(ang) * (r - 0.035), G + zc + math.sin(ang) * (r - 0.035), 0.07)
        F.ellipsoid(p.x, p.y, p.z, 0.014, 0.014, 0.014, M['gold2'], seg=8, rings=6)
    for k in range(3):
        ang = k * math.pi / 3 + 0.3
        da, dz = math.cos(ang) * (r * 0.7), math.sin(ang) * (r * 0.7)
        F.beam(F.P(face, fixed, a - da, G + zc - dz, 0.075), F.P(face, fixed, a + da, G + zc + dz, 0.075), 0.022, M['iron'], bevel=0)
    disc(0.045, 0.03, 0.085, 'gold2')


def gate_sign(x, y, z):
    """The coin sign over the gate: a plank board with a gold rim hung from the beam on the gate pillars."""
    F.rbox((x + 0.03, y, z), (0.04, 0.62, 0.3), (0, 0, 0), M['planks'], bevel=0.004)
    F.rbox((x + 0.05, y, z + 0.155), (0.05, 0.64, 0.03), (0, 0, 0), M['gold2'], bevel=0.003)
    F.rbox((x + 0.05, y, z - 0.155), (0.05, 0.64, 0.03), (0, 0, 0), M['gold2'], bevel=0.003)
    for sg in (-1, 1):
        F.rbox((x + 0.05, y + sg * 0.315, z), (0.05, 0.03, 0.3), (0, 0, 0), M['gold2'], bevel=0.003)
    coin_emblem('e', x + 0.055, y, z, 0.12)


def banner(face, fixed, a, z, tag):
    """A purple banner with the big coin hung on a tower wall."""
    sg = -1 if face == "s" else 1
    zt = z + 0.25
    if face in "sn":
        F.beam((a - 0.17, fixed + sg * 0.035, zt), (a + 0.17, fixed + sg * 0.035, zt), 0.02, M["timber"])
        FK.wave_hang(M, "banner_" + tag, face, fixed, a, zt, 0.3, 0.5, deco=lambda d: coin_emblem(face, fixed + sg * (d + 0.012), a, z, 0.115))
    else:
        sx = 1 if face == "e" else -1
        F.beam((fixed + sx * 0.035, a - 0.17, zt), (fixed + sx * 0.035, a + 0.17, zt), 0.02, M["timber"])
        FK.wave_hang(M, "banner_" + tag, face, fixed, a, zt, 0.3, 0.5, deco=lambda d: coin_emblem(face, fixed + sx * (d + 0.012), a, z, 0.115))


def gold_stack(x, y, k=1.0):
    """A pallet with a pyramid of gold bars."""
    F.box(x, y, G, 0.42 * k, 0.3 * k, 0.035, M['timber'], bevel=0.003)
    for i in range(3):
        F.box(x + (-0.15 + i * 0.15) * k, y, G + 0.035, 0.07 * k, 0.3 * k, 0.03, M['planks'], bevel=0.003)
    z = G + 0.065
    for row, n in enumerate((4, 3, 2, 1)):
        for i in range(n):
            bxx = x + (-(n - 1) * 0.055 + i * 0.11) * k
            for dy in (-0.075, 0.075):
                F.rbox((bxx, y + dy * k, z + 0.03 * k), (0.1 * k, 0.13 * k, 0.06 * k), (0, 0, 0), M['gold2'], bevel=0.012)
        z += 0.06 * k


def chest(x, y, s=1.6, rot=0.0):
    F.rbox((x, y, G + 0.05 * s), (0.2 * s, 0.12 * s, 0.1 * s), (0, 0, rot), M['planks'], bevel=0.004)
    F.rbox((x, y, G + 0.115 * s), (0.2 * s, 0.12 * s, 0.05 * s), (0, 0, rot), M['timber'], bevel=0.012 * s)
    for k in (-1, 1):
        c, sn = math.cos(rot), math.sin(rot)
        F.rbox((x + c * k * 0.07 * s, y + sn * k * 0.07 * s, G + 0.075 * s), (0.026 * s, 0.13 * s, 0.17 * s), (0, 0, rot), M['iron'], bevel=0.002)
    F.rbox((x, y, G + 0.07 * s), (0.036 * s, 0.14 * s, 0.05 * s), (0, 0, rot), M['gold2'], bevel=0.002)


def chest_open(x, y, s=1.6):
    """An open chest (lid thrown back to the north) heaped with gold coins and a bar."""
    F.rbox((x, y, G + 0.05 * s), (0.2 * s, 0.12 * s, 0.1 * s), (0, 0, 0), M['planks'], bevel=0.004)
    for k in (-1, 1):
        F.rbox((x + k * 0.07 * s, y, G + 0.05 * s), (0.026 * s, 0.13 * s, 0.11 * s), (0, 0, 0), M['iron'], bevel=0.002)
    F.rbox((x, y + 0.075 * s, G + 0.17 * s), (0.2 * s, 0.1 * s, 0.025 * s), (math.radians(-80), 0, 0), M['timber'], bevel=0.004)
    for k in (-1, 1):
        F.rbox((x + k * 0.07 * s, y + 0.078 * s, G + 0.17 * s), (0.026 * s, 0.1 * s, 0.03 * s), (math.radians(-80), 0, 0), M['iron'], bevel=0.002)
    for (dx, dy, r) in ((0, 0, 0.075), (0.06, 0.01, 0.06), (-0.06, -0.005, 0.06), (0.02, -0.03, 0.05), (-0.02, 0.03, 0.05)):
        F.ellipsoid(x + dx * s, y + dy * s, G + 0.1 * s, r * s, r * s * 0.8, r * s * 0.7, M['gold2'], seg=10, rings=6)
    for k, (dx, dy) in enumerate(((0.0, -0.045), (0.07, -0.02), (-0.07, -0.03), (0.03, 0.02))):
        E.coin(M, x + dx * s, y + dy * s, G + (0.12 + 0.012 * (k % 2)) * s, 0.034 * s)



def iron_leaf(x0, x1, y, h=0.8):
    """The open gate leaf, swung back along the wall: iron bars with spear tips, two rails."""
    n = int((x1 - x0) / 0.07)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        F.beam((x, y, G), (x, y, G + h), 0.034, M['iron'], bevel=0)
        F.cyl(x, y, G + h, 0.026, 0.0, 0.07, M['iron'], seg=6)
    for z in (0.14, h - 0.16):
        F.beam((x0, y, G + z), (x1, y, G + z), 0.04, M['iron'], bevel=0)
    for z in (0.14, h - 0.16):
        F.box(x1 + 0.01, y, G + z - 0.03, 0.05, 0.06, 0.06, M['iron'], bevel=0.003)


def shed(x0, x1, y0, y1):
    """The lean-to shed: four timber posts, a plank roof slanting down to the east, a lattice, crates inside."""
    zh, zl_ = 0.62, 0.46
    for (px, py, ztop) in ((x0, y0, zh), (x0, y1, zh), (x1, y0, zl_), (x1, y1, zl_)):
        F.beam((px, py, G), (px, py, G + ztop), 0.045, M['timber'])
    for yy in (y0, y1):
        F.beam((x0, yy, G + zh), (x1, yy, G + zl_), 0.04, M['timber'])
    ang = math.atan2(zh - zl_, x1 - x0)
    ln = math.hypot(x1 - x0, zh - zl_)
    F.rbox(((x0 + x1) / 2, (y0 + y1) / 2, G + (zh + zl_) / 2 + 0.03), (ln + 0.06, y1 - y0 + 0.08, 0.035), (0, ang, 0), M['planks'], bevel=0.004)
    for i in range(4):                                                       # the plank seams
        yy = y0 + (y1 - y0) * (i + 0.5) / 4
        F.rbox(((x0 + x1) / 2, yy, G + (zh + zl_) / 2 + 0.052), (ln + 0.06, 0.01, 0.012), (0, ang, 0), M['timber'], bevel=0)
    for k in range(4):                                                       # a lattice on the south side
        xk = x0 + (x1 - x0) * (k + 0.5) / 4
        F.beam((xk, y0, G + 0.04), (xk, y0, G + (zh + zl_) / 2 - 0.05), 0.016, M['timber'], bevel=0)
    F.crate(M, (x0 + x1) / 2, (y0 + y1) / 2, 0.15, 0.2, z=G)
    F.crate(M, (x0 + x1) / 2 + 0.08, (y0 + y1) / 2 - 0.06, 0.12, 0.8, z=G + 0.15)


def flag(x, y, z0):
    """The purple swallow-tail banner with a gold coin, on a pole with a gold ball."""
    F.beam((x, y, z0), (x, y, z0 + 0.85), 0.028, M['timber'], bevel=0.002)
    F.ellipsoid(x, y, z0 + 0.88, 0.026, 0.026, 0.026, M['gold2'], seg=8, rings=6)
    zt = z0 + 0.8
    F.beam((x, y, zt), (x + 0.1, y, zt), 0.016, M["timber"], bevel=0)
    FK.wave_flag(M, "flag_keep", x + 0.08, y, zt, L=0.40, h=0.26)


# ── build ────────────────────────────────────────────────────────────────────────────────
def walk_stair():
    """A small stone stair up to the south wall walk (user review 2026-12-23, gold_vault_r1: "kleine Treppe als
    Aufgang"): along the inside of the walk, a landing at deck height against the walk, five solid steps down
    to the east, a stone balustrade on the open (court) side ending in newels at both ends."""
    y0, y1 = -1.74, -1.56                                  # against the deck's inner edge (deck y -1.96..-1.74)
    xl0, xl1 = 0.78, 0.88                                  # the landing, flush with the deck top (0.48)
    top = 0.48
    bx(xl0, xl1, y0, y1, 0.0, top, 'stone')
    bx(xl0 - 0.006, xl1, y0, y1 + 0.006, top - 0.025, top, 'stone_lt', bevel=0.004)
    n, tread = 5, 0.1
    rise = top / (n + 1)
    for j in range(n):
        xa = xl1 + j * tread
        zt = top - (j + 1) * rise
        bx(xa, xa + tread, y0, y1, 0.0, zt, 'stone')
        bx(xa - 0.006, xa + tread + 0.006, y0, y1 + 0.006, zt - 0.025, zt, 'stone_lt', bevel=0.004)
    xf = xl1 + n * tread                                   # 1.38, the foot
    yb = y1 - 0.03
    zl = lambda x: top if x <= xl1 else top - (x - xl1) / (xf - xl1) * (top - rise)
    for x in (xl1 + 0.12, xl1 + 0.24, xl1 + 0.36):
        F.box(x, yb, G + zl(x) - 0.015, 0.032, 0.032, 0.22, M['stone_lt'], bevel=0.004)
    F.beam((xl0 + 0.035, yb, G + top + 0.2), (xl1, yb, G + top + 0.2), 0.05, M['stone_lt'], bevel=0.005)
    F.beam((xl1, yb, G + top + 0.2), (xf - 0.035, yb, G + zl(xf - 0.035) + 0.2), 0.05, M['stone_lt'], bevel=0.005)
    for (nx, nz) in ((xl0 + 0.035, top), (xl1, top), (xf - 0.035, zl(xf - 0.035))):
        F.box(nx, yb, G + nz - 0.01, 0.07, 0.07, 0.24, M['stone_lt'], bevel=0.006)
        F.box(nx, yb, G + nz + 0.23, 0.09, 0.09, 0.035, M['stone'], bevel=0.005)


def build():
    global M
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    M['stone_lt'] = F.tex_mat('stone_lt', 'old_stone_wall', 1.2, tint=(1.25, 1.15, 1.0), sat=0.85, val=1.55, nstr=1.0, vary=0.05)
    M['roof_br'] = F.tex_mat('roof_br', 'clay_roof_tiles_02', 1.55, tint=(1.0, 0.52, 0.4), sat=1.15, val=0.95, nstr=1.5, vary=0.14)
    M['bar_black'] = F.tex_mat('bar_black', 'old_stone_wall', 1.2, tint=(0.05, 0.05, 0.05), sat=0.0, val=0.12, nstr=0.2, vary=0.0)
    M['pane_gv'] = F.plain('pane_gv', '#7d8d96', rough=0.4, bump=0)
    M['lattice'] = F.plain('lattice', '#8a9299', rough=0.5, metal=0.6, bump=0)
    for k, c in (('coin_hole', '#4a2a10'), ('coin_y', '#ffd23a'), ('coin_br', '#8b4a0c'), ('coin_dark', '#20120a')):
        M.setdefault(k, F.plain(k, c, rough=0.5, bump=0))
    M['roof_dk'] = F.tex_mat('roof_dk', 'clay_roof_tiles_02', 1.55, tint=(0.62, 0.4, 0.34), sat=0.9, val=0.7, nstr=1.5, vary=0.1)

    # ground of the court and under the gate

    # corner towers, the keep
    tower(g(-1.83), g(-1.21), g(-2.16), g(-1.54), 1.3, 0.62, tag='sw', skip='en')
    tower(g(1.38), g(2.0), g(1.48), g(2.1), 1.3, 0.62, tag='ne', skip='ws')
    kx0, kx1, ky0, ky1 = g(-2.0), g(-1.08), g(1.2), g(2.1)        # the eave (0.08 overhang) ends exactly at the keep's wall
    tower(kx0, kx1, ky0, ky1, 2.3, 1.0, crates=False, tag='keep', skip='se')
    bx(kx1, HX0, ky0, ky1, 0.1, EAVE - 0.06, 'stone')                   # the stone between keep and hall, up to the eave
    flag((kx0 + kx1) / 2, (ky0 + ky1) / 2, G + 2.3 - 0.02)
    banner('s', ky0, (kx0 + kx1) / 2, G + 1.66, 'keep_s')
    banner('w', kx0, (ky0 + ky1) / 2, G + 1.66, 'keep_w')

    # curtain walls
    wall('x', g(-1.21), g(1.6), g(-2.16), g(-2.0))                       # south
    wall('y', g(-1.54), g(1.2), g(-1.83), g(-1.63))                      # west
    wall('x', HX1, g(1.38), g(1.9), g(2.1))                              # north: the hall's own north wall is the wall between
    wall('y', g(-1.84), g(-0.72), g(1.66), g(1.86))                      # east, south stub
    wall('y', g(0.72), g(1.48), g(1.66), g(1.86))                        # east, north of the gate
    for (px, py) in ((1.76, -2.0), (1.76, -0.55), (1.76, 0.55)):
        pillar(g(px), g(py))

    # the gate: two half-width leaves, each hung at its pillar and swung back inside along the wall
    iron_leaf(g(1.2), g(1.58), 0.42)
    iron_leaf(g(1.2), g(1.58), -0.42)
    # the gate: a stone arch between the pillars, an attic above it with the coin
    steps = ((0.39, 0.72, 0.80), (0.30, 0.80, 0.86), (0.2, 0.86, 0.91), (0.1, 0.91, 0.95))
    for hw, za, zb in steps:
        for sg in (-1, 1):
            a, b = sorted((sg * hw, sg * 0.39))
            bx(1.66, 1.86, a, b, za, zb, 'stone_lt', bevel=0.004)
    bx(1.66, 1.86, -0.39, 0.39, 0.95, 1.05, 'stone_lt', bevel=0.004)
    bx(1.64, 1.88, -0.05, 0.05, 0.86, 0.97, 'stone', bevel=0.004)                # keystone
    bx(1.66, 1.86, -0.71, 0.71, 1.05, 1.36, 'stone', bevel=0.004)                # attic over the pillars
    bx(1.64, 1.88, -0.74, 0.74, 1.36, 1.41, 'stone_lt', bevel=0.004)             # cornice
    coin_emblem('e', 1.86, 0.0, G + 1.205, 0.12, depth=0.026)
    coin_emblem('w', 1.66, 0.0, G + 1.205, 0.12, depth=0.026)
    F.lantern(M, 'w', g(1.6), g(0.55), G + 0.62)
    F.lantern(M, 'w', g(1.6), g(-0.55), G + 0.62)

    # the hall with the landing, the stair and the door
    hall()
    porch_and_stair()

    # the court
    WAGON.place(M, g(-0.35), g(-1.15))                 # the gold transport stands in the middle of the forecourt
    chest_open(0.52, -1.42, 1.8)                       # moved west: the wall-walk stair stands at x 0.78..1.38
    chest(-1.45, -1.1, 1.7, 0.2)
    chest(1.35, -0.85, 1.5, 0.35)
    chest(1.3, -1.12, 1.3, -0.2)
    F.crate(M, 1.38, -0.88, 0.12, 0.5, z=G + 0.17)
    shed(g(0.85), g(1.38), g(0.85), g(1.4))
    # wall walks (Wehrgaenge) on the inside of EVERY wall, with brackets; doors lead from them into the towers
    def deck(x0, x1, y0, y1, side):
        bx(x0, x1, y0, y1, 0.44, 0.48, 'planks', bevel=0.003)
        if side in 'we':
            n = max(2, int((y1 - y0) / 0.4))
            for i in range(n + 1):
                yy = y0 + 0.04 + (y1 - y0 - 0.08) * i / n
                xa, xb = (x0, x1 - 0.02) if side == 'w' else (x1, x0 + 0.02)
                F.beam((xa, yy, G + 0.28), (xb, yy, G + 0.44), 0.03, M['timber'], bevel=0.003)
        else:
            n = max(2, int((x1 - x0) / 0.4))
            for i in range(n + 1):
                xx = x0 + 0.04 + (x1 - x0 - 0.08) * i / n
                ya, yb = (y0, y1 - 0.02) if side == 's' else (y1, y0 + 0.02)
                F.beam((xx, ya, G + 0.28), (xx, yb, G + 0.44), 0.03, M['timber'], bevel=0.003)
    deck(-1.63, -1.41, -1.54, 1.2, 'w')
    deck(-1.21, 1.6, -1.96, -1.74, 's')
    deck(1.44, 1.66, -1.84, -0.72, 'e')
    deck(1.44, 1.66, 0.72, 1.48, 'e')
    deck(0.6, 1.38, 1.68, 1.9, 'n')
    walk_stair()
    # doors into the towers: one on the court side at ground level, one from each wall walk (z = deck)
    arch_door('n', g(-1.54), g(-1.3), 0.02, 0.2, 0.38)        # SW tower, court
    arch_door('n', g(-1.54), g(-1.52), 0.46, 0.18, 0.34)      # SW tower, from the west walk
    arch_door('e', g(-1.21), g(-1.82), 0.46, 0.18, 0.34)      # SW tower, from the south walk
    arch_door('w', g(1.38), g(1.56), 0.02, 0.2, 0.38)         # NE tower, court
    arch_door('w', g(1.38), g(1.79), 0.46, 0.18, 0.34)        # NE tower, from the north walk
    arch_door('s', g(1.48), g(1.55), 0.46, 0.18, 0.34)        # NE tower, from the east walk
    arch_door('s', ky0, g(-1.3), 0.02, 0.2, 0.38)             # keep, court
    arch_door('s', ky0, g(-1.52), 0.46, 0.18, 0.34)           # keep, from the west walk
    # the path: gate -> stair foot
    xf = g(-0.53) + 10 * 0.115
    F.cobble_path(M, [(2.0, 0.0), (xf + 0.03, 0.0)], seed=7)
    return M
