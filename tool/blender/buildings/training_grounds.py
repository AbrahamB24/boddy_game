"""The Training Grounds, 1:1 after the user's concept picture (2026-12-20): a walled drill yard
behind a half-timbered L-shaped hall with a round tower.

Two wings meet at a round stone tower in the NW corner (the picture's back corner): the WEST wing
runs south (shorter, ends at the yard), the NORTH wing runs east. Stone ground floor, one
overhanging timber storey, a steep red tile roof with two dormers on the yard side. In the inner
corner: a stone terrace (an arcade with arched doors under a balustrade) along both wings, a short
landing with a chamfered corner (arched door under it), the tower's arched door above, and one
long stone flight down to the yard along the north wing. The tower: stone shaft, corbelled cornice,
an octagonal plaster belfry with lit windows, an octagonal tile roof, a finial and a flag.

Attached: a lean-to (open front, tile roof) at the east end of the north wing, an open plank shed in
the SW corner, a wooden balcony on the west wing's south gable.

The yard (walled on the south, east and west sides, gate in the south wall): dirt, a fenced sparring
ring with a pell, an agility ramp, a training stone, a gantry with a hanging sand bag, a work table
with an anvil, water troughs, a hand cart, a weapon rack, crates, barrels, sacks, hay.

Footprint 5 x 5 (x east, y north, centred; the camera looks from +x / -y). The path starts on the
SOUTH edge (cell 2), runs through the gate and straight north to the terrace.
No monsters are modelled (user: "Monster bitte nicht bauen").
"""
import math
import random

import fw_kit as F
import civic_kit as C
import town_kit as T
import era1_common as E

G = F.G
V = F.VOX
ID = 'training_grounds'
W, H = 5, 7
ENTRANCE = ('s', 2)                          # the south edge, x = 0
HEADROOM = 1.7
CHIMNEY = (1.65, 1.85 + round(1.0 / F.VOX) * F.VOX, G + 2.3)
# yard cells monsters may walk (grid x from the west, y from the NORTH)
WALKWAY_TO = [(2, 2), (2, 3), (2, 4), (2, 5), (3, 2), (3, 3), (3, 4), (3, 5), (1, 4), (1, 5), (4, 4), (4, 5)]

M = {}

# ── key measures (tiles) ─────────────────────────────────────────────────────────────────
STONE_H = T.BASE_H            # the stone ground floor (0.72)
TALL = 0.95                   # the timber storey
EAVE = STONE_H + F.on_grid(TALL)
LAND = F.on_grid(0.6)         # terrace / landing top
BH = 0.2                      # balustrade height
TCX, TCY, TR = -1.8, 1.8, 0.64
TZ = 2.85                     # its stone top
YS = F.on_grid(-0.9)          # the west wing's south gable wall plane
STAIR_X1 = 1.4                # the stair's foot
WALL_C = 2.4                  # centre line of the yard walls (0.15 thick -> ends on the plot border)
WALL_H = 0.30
SOUTH_C = -4.4                # the south wall (the plot is 7 deep; everything is built with the north edge at y = 2.5 and shifted at the end)
SHIFT = round(1.0 / V) * V    # whole voxels, so the voxel grid still lines up


def g(v):
    return F.on_grid(v)


def bx(x0, x1, y0, y1, z0, z1, mat, bevel=0.006):
    """A box by bounds (z relative to the ground)."""
    F.box((x0 + x1) / 2, (y0 + y1) / 2, G + z0, x1 - x0, y1 - y0, z1 - z0, M[mat], bevel=bevel)


def disc(x, y, z, r, thick, axis, mat, seg=14):
    """A round disc whose axis is x or y (wheels)."""
    ob = F.cyl(0, 0, -thick / 2, r, r, thick, M[mat], seg=seg, smooth=False)
    ob.rotation_euler = (0, math.pi / 2, 0) if axis == 'x' else (math.pi / 2, 0, 0)
    ob.location = (x, y, z)
    return ob


def oct_prism(x, y, z0, app, app_top, h, mat, uv=False):
    """An octagonal prism / frustum, FLATS facing n, e, s, w (apothem `app`)."""
    k = 1.0 / math.cos(math.pi / 8)
    ob = F.cyl(x, y, z0, app * k, max(app_top * k, 0.006), h, M[mat], seg=8, smooth=False, uv=uv)
    return T._spin(ob, x, y, math.pi / 8)


# ── an arched opening in a wall face (stone ring, pane, bars) ─────────────────────────────
def arch_rows(w, hr, steps=4):
    R = w / 2
    dz = R / steps
    rows = [(R, 0.0, hr)]
    for i in range(steps):
        zc = (i + 0.5) * dz
        rows.append((math.sqrt(max(R * R - zc * zc, 0.0)), hr + i * dz, dz))
    return rows


def arch_window(face, fixed, a, zb, w, h, pane='pane_glow', fr=3, cross=True):
    w = max(4, round(w / V / 2)) * 2 * V
    a = round(a / V) * V
    zb = round(zb / V) * V
    h = round(h / V) * V
    hr = h - w / 2
    rows = arch_rows(w, hr)
    z0 = G + zb
    for hw, zo, dz in rows:
        F.rbox(F.P(face, fixed, a, z0 + zo + dz / 2, 0.5 * V), F.D(face, 2 * hw, V, dz), (0, 0, 0),
               M[pane], bevel=0)
        for s in (-1, 1):
            F.rbox(F.P(face, fixed, a + s * (hw + fr * V / 2), z0 + zo + dz / 2, V),
                   F.D(face, fr * V, 2 * V, dz), (0, 0, 0), M['stone_lt'], bevel=0)
    F.rbox(F.P(face, fixed, a, z0 + h + fr * V / 2, V), F.D(face, 2 * (rows[-1][0] + fr * V), 2 * V, fr * V),
           (0, 0, 0), M['stone_lt'], bevel=0)
    F.rbox(F.P(face, fixed, a, z0 - V, 1.5 * V), F.D(face, w + 2 * fr * V + 2 * V, 3 * V, 2 * V), (0, 0, 0),
           M['stone_lt'], bevel=0)
    if cross:
        F.rbox(F.P(face, fixed, a, z0 + hr / 2, 1.5 * V), F.D(face, 2 * V, 1.5 * V, hr), (0, 0, 0), M['timber'], bevel=0)
        F.rbox(F.P(face, fixed, a, z0 + hr * 0.55, 1.5 * V), F.D(face, w, 1.5 * V, 2 * V), (0, 0, 0), M['timber'], bevel=0)


class Diag:
    """A frame on a 45-degree face looking to the SE yard (normal (1, -1)/sqrt2, tangent (1, 1)/sqrt2)."""
    def __init__(self, cx, cy):
        self.cx, self.cy = cx, cy
        self.n = (math.sqrt(0.5), -math.sqrt(0.5))
        self.t = (math.sqrt(0.5), math.sqrt(0.5))

    def pos(self, a, off, z):
        return (self.cx + self.t[0] * a + self.n[0] * off, self.cy + self.t[1] * a + self.n[1] * off, z)

    def rb(self, a, off, z, along, depth, hgt, mat, bevel=0):
        F.rbox(self.pos(a, off, z), (along, depth, hgt), (0, 0, math.pi / 4), M[mat], bevel=bevel)

    def arch_door(self, zb, w, h, fr=0.05):
        """Arched double door in a stone ring with iron straps."""
        zb = G + zb
        hr = h - w / 2
        rows = arch_rows(w, hr, steps=5)
        for hw, zo, dz in rows:
            self.rb(0, 0.012, zb + zo + dz / 2, 2 * hw, 0.03, dz, 'planks')
            for s in (-1, 1):
                self.rb(s * (hw + fr / 2), 0.02, zb + zo + dz / 2, fr, 0.05, dz, 'stone_lt')
        self.rb(0, 0.02, zb + h + fr / 2, 2 * (rows[-1][0] + fr), 0.05, fr, 'stone_lt')
        self.rb(0, 0.025, zb + hr / 2, 0.034, 0.03, hr, 'timber')
        for fz in (0.25, 0.7):
            self.rb(0, 0.03, zb + hr * fz, w, 0.03, 0.034, 'iron')
        self.rb(0, 0.06, zb - 0.012, w + 0.14, 0.12, 0.03, 'stone')       # the sill


# ── materials ────────────────────────────────────────────────────────────────────────────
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
    M['boulder'] = F.plain('boulder', '#9a9a94', rough=0.9, bump=0.5, bump_scale=50, vary=0.1)
    M['trough'] = F.plain('trough', '#5b7fa8', rough=0.8, bump=0.2, bump_scale=90, vary=0.05)


# ── the wings (built with T.wing, written once in the WEST wing's frame, mirrored for the north) ─
FM = {'s': 'e', 'e': 's', 'n': 'w', 'w': 'n'}


def mp(x, y, m):
    return (-y, -x) if m else (x, y)


def tw(m, x0, x1, y0, y1, axis, skip=(), dormers=(), stone_skip=(), extra_holes=(), jskip_e=(), **kw):
    if m:
        x0, x1, y0, y1 = -y1, -y0, -x1, -x0
        axis = 'x' if axis == 'y' else 'y'
        skip = [(FM[f], -a, hw) for f, a, hw in skip]
        stone_skip = [(FM[f], -a, hw) for f, a, hw in stone_skip]
        dormers = [(-a, FM[s]) for a, s in dormers]
        extra_holes = [(FM[f], -a, w) for f, a, w in extra_holes]
        kw['jskip_s'] = [(-b, -a_) for a_, b in jskip_e]
    else:
        kw['jskip_e'] = list(jskip_e)
    oe = kw.pop('oe', 0.07)
    return T.wing(M, x0, x1, y0, y1, axis, doors=(), skip=skip, dormers=dormers, stone_skip=stone_skip,
                  extra_holes=extra_holes, tall=TALL, wstep=0.62, jstep=0.14, oh=0.14, oe=oe, skip_up=(), **kw)


def wing(m, ya, yb, dormers, skip, stone_skip, jskip_e):
    """`ya`..`yb` = the wing's extent in the west wing's frame; the north wing is the same wing mirrored."""
    drop, back = 0.22, 0.0
    r = tw(m, -2.4, -1.3, ya, yb, 'y', snap_wins=True, skip=skip, stone_skip=stone_skip, jskip_e=jskip_e,
           dormers=dormers, dormer_drop=drop, dormer_h=0.34, dormer_back=back, dormer_oe=0.15, dormer_oh=0.1)
    # the dormers stand out over the wall: two slanting struts under each carry them
    span = F.on_grid(-1.3) - F.on_grid(-2.4)
    xc = (F.on_grid(-2.4) + F.on_grid(-1.3)) / 2
    d = 0.18 * span + drop / math.tan(math.radians(T.PITCH))
    zd = r - (0.18 * span + 0.32) * math.tan(math.radians(T.PITCH)) - 0.02 - drop
    xf = xc + d + 0.32
    xw = F.on_grid(-1.3) + 0.045
    for a, _ in dormers:
        for s in (-1, 1):
            ya_ = a + s * 0.12
            zb = zd - 0.1
            p0, p1 = mp(xw, ya_, m), mp(xf - 0.02, ya_, m)
            F.beam((p0[0], p0[1], zb - 0.24), (p1[0], p1[1], zb - 0.02), 0.04, M['timber'], bevel=0.002)
            F.beam((p1[0], p1[1], zb - 0.02), (p0[0], p0[1], zb - 0.02), 0.04, M['timber'], bevel=0)
    return r


def balcony():
    """A timber balcony on the west wing's south gable (upper storey): a plank floor on two knees,
    posts, a top rail and balusters on three sides."""
    x0, x1 = g(-2.15), g(-1.55)
    y1 = YS
    y0 = YS - g(0.3)
    zf = STONE_H + 0.02
    F.box((x0 + x1) / 2, (y0 + y1) / 2, G + zf - 0.05, x1 - x0, y1 - y0, 0.05, M['planks'], bevel=0.003)
    for x in (x0 + 0.08, x1 - 0.08):
        F.beam((x, YS + 0.1, G + zf - 0.34), (x, y0 + 0.03, G + zf - 0.06), 0.04, M['timber'], bevel=0.002)
        F.beam((x, y0 + 0.03, G + zf - 0.06), (x, YS + 0.02, G + zf - 0.06), 0.04, M['timber'], bevel=0)
    top = G + zf + 0.2
    for (x, y) in ((x0 + 0.02, y0 + 0.02), (x1 - 0.02, y0 + 0.02), (x0 + 0.02, y1 - 0.02), (x1 - 0.02, y1 - 0.02)):
        F.beam((x, y, G + zf), (x, y, top + 0.02), 0.045, M['timber'], bevel=0.002)
    for (a, b) in (((x0 + 0.02, y0 + 0.02), (x1 - 0.02, y0 + 0.02)),
                   ((x0 + 0.02, y0 + 0.02), (x0 + 0.02, y1 - 0.02)),
                   ((x1 - 0.02, y0 + 0.02), (x1 - 0.02, y1 - 0.02))):
        F.beam((a[0], a[1], top), (b[0], b[1], top), 0.04, M['timber'], bevel=0.002)
        F.beam((a[0], a[1], G + zf + 0.03), (b[0], b[1], G + zf + 0.03), 0.034, M['timber'], bevel=0)
        n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.075))
        for i in range(1, n):
            t = i / n
            px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            F.beam((px, py, G + zf + 0.03), (px, py, top), 0.034, M['timber'], bevel=0)


# ── the terrace, the landing, the stair ──────────────────────────────────────────────────
def rail(p0, p1, z, newel_ends=True):
    """A stone balustrade between two points: base rail, top rail, balusters, newels at the ends."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    a = math.atan2(dy, dx)
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    zc = G + z
    F.rbox((mx, my, zc + BH - 0.015), (L, 0.06, 0.034), (0, 0, a), M['stone_lt'], bevel=0.003)
    F.rbox((mx, my, zc + 0.025), (L, 0.06, 0.05), (0, 0, a), M['stone_lt'], bevel=0.003)
    n = max(2, int(L / 0.075))
    for i in range(1, n):
        t = i / n
        F.rbox((p0[0] + dx * t, p0[1] + dy * t, zc + BH / 2), (0.034, 0.034, BH - 0.04), (0, 0, a), M['stone_lt'], bevel=0)
    if newel_ends:
        for p in (p0, p1):
            F.rbox((p[0], p[1], zc + 0.13), (0.075, 0.075, 0.26), (0, 0, a), M['stone'], bevel=0.004)
            F.rbox((p[0], p[1], zc + 0.275), (0.1, 0.1, 0.03), (0, 0, a), M['stone_lt'], bevel=0.004)


def terrace():
    # the body: west strip along the west wing, north strip along the north wing, a diamond bulge at the corner
    bx(-1.4, -0.92, -0.75, 1.4, 0, LAND - 0.025, 'stone', 0.004)
    bx(-0.92, 0.0, 0.92, 1.4, 0, LAND - 0.025, 'stone', 0.004)
    F.rbox((-0.92, 0.92, G + (LAND - 0.025) / 2), (0.55, 0.55, LAND - 0.025), (0, 0, math.pi / 4), M['stone'], bevel=0.004)
    # the coping slabs
    bx(-1.4, -0.89, -0.78, 1.4, LAND - 0.025, LAND, 'stone_lt', 0.003)
    bx(-0.89, 0.0, 0.89, 1.4, LAND - 0.025, LAND, 'stone_lt', 0.003)
    F.rbox((-0.92, 0.92, G + LAND - 0.0125), (0.58, 0.58, 0.025), (0, 0, math.pi / 4), M['stone_lt'], bevel=0.003)
    # a dark base course along the free faces
    bx(-0.95, -0.9, -0.78, 0.52, 0, 0.08, 'stone_dk', 0.003)
    bx(-1.4, -0.9, -0.8, -0.75, 0, 0.08, 'stone_dk', 0.003)
    bx(-0.52, 0.0, 0.89, 0.95, 0, 0.08, 'stone_dk', 0.003)
    # the arcade: arched dark openings in the yard faces (the first one a plank door)
    for i, a in enumerate((-0.55, -0.17, 0.21)):
        arch_window('e', -0.92, a, 0, 0.24, 0.42, pane='planks' if i == 0 else 'iron', fr=3, cross=(i == 0))
    arch_window('s', 0.92, -0.27, 0, 0.24, 0.42, pane='iron', fr=3, cross=False)
    # the balustrade on the free edges
    z = LAND
    rail((-0.95, -0.72), (-0.95, 0.5), z)
    rail((-0.95, 0.5), (-0.55, 0.94), z, newel_ends=False)
    rail((-0.55, 0.95), (0.0, 0.95), z)
    rail((-1.37, -0.72), (-0.95, -0.72), z)
    # the chamfer's door: a big arched plank door under the landing
    d = Diag(-0.725, 0.725)
    d.arch_door(0.0, 0.30, 0.44)
    for s_ in (-1, 1):
        x, y, _ = d.pos(s_ * 0.27, 0.03, 0)
        F.ellipsoid(x, y, G + 0.5, 0.03, 0.03, 0.04, M['lamp'], seg=8, rings=6)


def stair():
    """The long stone flight down the north wing's yard face, east of the terrace."""
    n = 8
    x0 = 0.0
    run = (STAIR_X1 - x0) / n
    for i in range(n):
        h = LAND * (n - i) / (n + 1)
        xa, xb = x0 + run * i, x0 + run * (i + 1) + 0.004
        bx(xa, xb, 1.0, 1.4, 0, h, 'stone', 0.003)
        bx(xb - 0.02, xb, 1.0, 1.4, h - 0.02, h, 'stone_lt', 0)                              # the nosing
        bx(xa, xb, 0.92, 1.0, 0, h + BH, 'stone', 0.003)                                      # the outer parapet
        bx(xa, xb, 0.905, 1.015, h + BH, h + BH + 0.025, 'stone_lt', 0.003)
    # the newel at the foot
    bx(STAIR_X1 - 0.04, STAIR_X1 + 0.1, 0.89, 1.03, 0, 0.3, 'stone', 0.004)
    bx(STAIR_X1 - 0.055, STAIR_X1 + 0.115, 0.875, 1.045, 0.3, 0.33, 'stone_lt', 0.004)
    F.ellipsoid(STAIR_X1 + 0.03, 0.96, G + 0.37, 0.035, 0.035, 0.04, M['stone_lt'], seg=10, rings=7)


def corner_bay():
    """The tower's door bay in the inner corner: a diamond of stone over the landing with an arched door."""
    hs = 0.36
    top = LAND + 0.62
    cx, cy = -1.4, 1.4
    F.rbox((cx, cy, G + LAND + (top - LAND) / 2), (2 * hs, 2 * hs, top - LAND), (0, 0, math.pi / 4), M['stone'], bevel=0.004)
    F.rbox((cx, cy, G + LAND + 0.03), (2 * hs + 0.06, 2 * hs + 0.06, 0.06), (0, 0, math.pi / 4), M['stone_dk'], bevel=0.004)
    F.rbox((cx, cy, G + top + 0.015), (2 * hs + 0.06, 2 * hs + 0.06, 0.04), (0, 0, math.pi / 4), M['stone_dk'], bevel=0.004)
    d2 = Diag(cx + hs * math.sqrt(0.5), cy - hs * math.sqrt(0.5))
    d2.arch_door(LAND, 0.34, 0.5)
    for s_ in (-1, 1):
        x, y, _ = d2.pos(s_ * 0.31, 0.02, 0)
        F.ellipsoid(x, y, G + LAND + 0.4, 0.03, 0.03, 0.04, M['lamp'], seg=8, rings=6)


# ── the tower ────────────────────────────────────────────────────────────────────────────
def flag(x, y, ztop, w=0.34, h=0.19):
    """The flag flying from the finial: a cloth hanging off the pole, waving."""
    with F.anim(f'tflag{x:+.2f}{y:+.2f}', 'sway', pivot=(x, y, ztop - h / 2), amp=0.4, period=2.0):
        F.rbox((x + w / 2, y, ztop - h / 2), (w, 0.014, h), (0, 0, 0), M['banner'], bevel=0)
        F.rbox((x + w / 2, y - 0.01, ztop - h / 2), (h * 0.42, 0.014, h * 0.42), (0, 0, 0.785), M['mustard'], bevel=0)
        F.rbox((x + w / 2, y - 0.01, ztop - h + 0.014), (w, 0.014, 0.02), (0, 0, 0), M['mustard'], bevel=0)


def tower():
    cx, cy = TCX, TCY
    F.cyl(cx, cy, G, TR + 0.04, TR + 0.04, 0.1, M['stone_dk'], seg=24, smooth=False)         # plinth
    F.cyl(cx, cy, G + 0.1, TR, TR, TZ - 0.1, M['stone'], seg=24, smooth=False)               # the shaft
    # cornice with corbels
    F.cyl(cx, cy, G + TZ - 0.12, TR + 0.06, TR + 0.06, 0.12, M['stone_dk'], seg=24, smooth=False)
    for k in range(16):
        a = 2 * math.pi * k / 16
        F.rbox((cx + (TR + 0.0) * math.cos(a), cy + (TR + 0.0) * math.sin(a), G + TZ - 0.19), (0.07, 0.07, 0.1),
               (0, 0, a), M['stone_lt'], bevel=0.004)
    # slit windows in the shaft, above the wing roofs
    for k, a in enumerate((-math.pi / 4, math.pi / 4, 3 * math.pi / 4, -3 * math.pi / 4, 0.0, -math.pi / 2)):
        for zc, mat in ((2.55, 'pane_glow'), (2.85, 'iron')):
            F.rbox((cx + (TR + 0.004) * math.cos(a), cy + (TR + 0.004) * math.sin(a), G + zc), (0.07, 0.05, 0.26),
                   (0, 0, a + math.pi / 2), M[mat], bevel=0)
    # the belfry: an octagon of plaster with timber posts, a lit framed window on every face
    app = 0.4
    b0 = TZ
    bh = 0.56
    oct_prism(cx, cy, G + b0 - 0.02, app + 0.08, app + 0.08, 0.08, 'stone_dk')
    oct_prism(cx, cy, G + b0 + 0.06, app, app, bh, 'plaster')
    k8 = 1.0 / math.cos(math.pi / 8)
    rv = app * k8 + 0.02
    verts = [(cx + rv * math.cos(math.pi / 8 + k * math.pi / 4), cy + rv * math.sin(math.pi / 8 + k * math.pi / 4))
             for k in range(8)]
    zl, zh = G + b0 + 0.06, G + b0 + 0.06 + bh
    for (vx, vy) in verts:
        F.beam((vx, vy, zl), (vx, vy, zh), 0.055, M['timber'])
    for k in range(8):
        (ax, ay), (bx_, by_) = verts[k], verts[(k + 1) % 8]
        for z in (zl + 0.02, zh - 0.025):
            F.beam((ax, ay, z), (bx_, by_, z), 0.05, M['timber'])
    for k in range(8):
        T.tower_window(M, cx, cy, k * math.pi / 4, app, (zl + zh) / 2, w=0.13, h=0.25)
    # the roof: a flared skirt and a pointed octagon, a ring, a finial and the flag
    oct_prism(cx, cy, zh - 0.02, 0.58, 0.44, 0.15, 'roof', uv=True)
    oct_prism(cx, cy, zh + 0.12, 0.44, 0.0, 0.62, 'roof', uv=True)
    F.beam((cx, cy, zh + 0.7), (cx, cy, zh + 1.16), 0.02, M['iron'], bevel=0)
    F.ellipsoid(cx, cy, zh + 0.5, 0.03, 0.03, 0.022, M['gold'], seg=8, rings=6)
    F.ellipsoid(cx, cy, zh + 1.19, 0.026, 0.026, 0.032, M['gold'], seg=8, rings=6)
    flag(cx, cy, zh + 1.14)


# ── the lean-to at the east end of the north wing ────────────────────────────────────────
AX0, AX1 = 1.62, 2.30
AY0, AY1 = 0.55, 1.4
A_LOW, A_HIGH = 0.80, 1.27          # roof height at the front / at the wing wall


def annex():
    xm = (AX0 + AX1) / 2
    F.box(xm, (AY0 + AY1) / 2, G, AX1 - AX0, AY1 - AY0, 0.03, M['stone_dk'], bevel=0.003)        # floor
    # the east wall: stone knee wall, plaster, a sloped top, a timber frame and a window
    bx(AX1 - 0.06, AX1, AY0, AY1, 0, 0.3, 'stone')
    bx(AX1 - 0.06, AX1, AY0, AY1, 0.3, A_LOW, 'plaster')
    F.tri_prism((AY0, G + A_LOW), (AY1, G + A_LOW), (AY1, G + A_HIGH), AX1 - 0.06, AX1, M['plaster'], axis='y', bevel=0)
    xo = AX1 + 0.012
    for y in (AY0 + 0.03, 0.97):
        F.beam((xo, y, G + 0.3), (xo, y, G + (A_LOW if y < 0.9 else A_LOW + 0.2)), 0.045, M['timber'], bevel=0.002)
    F.beam((xo, AY1 - 0.03, G + 0.3), (xo, AY1 - 0.03, G + A_HIGH - 0.02), 0.045, M['timber'], bevel=0.002)
    F.beam((xo, AY0, G + 0.31), (xo, AY1, G + 0.31), 0.045, M['timber'], bevel=0.002)
    F.beam((xo, AY0, G + A_LOW - 0.01), (xo, AY1, G + A_HIGH - 0.01), 0.045, M['timber'], bevel=0.002)
    F.window(M, 'e', AX1, 0.76, G + 0.56, *F.DIM['window_small'], 'teal', True)
    # the open front (south): three posts, a header beam, a low stone sill at the corners
    for x in (AX0 + 0.03, xm, AX1 - 0.03):
        F.beam((x, AY0 + 0.03, G), (x, AY0 + 0.03, G + A_LOW), 0.06, M['timber'])
    F.beam((AX0, AY0 + 0.03, G + A_LOW - 0.03), (AX1, AY0 + 0.03, G + A_LOW - 0.03), 0.06, M['timber'])
    F.beam((AX0 + 0.03, AY0 + 0.03, G + 0.28), (AX0 + 0.03, AY1, G + 0.28), 0.045, M['timber'], bevel=0.002)   # west rail
    F.beam((AX0 + 0.03, AY1 - 0.03, G), (AX0 + 0.03, AY1 - 0.03, G + A_HIGH - 0.06), 0.06, M['timber'])
    F.beam((AX0 + 0.03, AY0 + 0.03, G + A_LOW - 0.03), (AX0 + 0.03, AY1 - 0.03, G + A_HIGH - 0.09), 0.05, M['timber'], bevel=0.002)
    # the shed roof, rising to the wing wall
    dy = (AY1 - 0.08) - (AY0 - 0.06)
    dz = A_HIGH - A_LOW
    phi = math.atan2(dz, 0.82)
    L = math.hypot(0.82, dz) + 0.12
    cyc = (AY0 - 0.06 + AY1 - 0.08) / 2
    F.rbox((xm, cyc - 0.015, G + (A_LOW + A_HIGH) / 2 + 0.035), (AX1 - AX0 + 0.2, L, 0.06), (phi, 0, 0), M['roof'], bevel=0.008)
    # what the lean-to shelters
    F.barrel(M, 2.08, 0.82, r=0.07, h=0.17)
    F.barrel(M, 1.9, 0.78, r=0.06, h=0.15)
    F.crate(M, 1.78, 1.1, 0.14, 0.2)
    F.crate(M, 2.12, 1.14, 0.12, -0.1)
    F.sack(M, 1.95, 1.2, 1.0, 0.3)
    F.hay_bale(M, 1.78, 0.82, G, 0.2, 0.14, 0.14, 0.1)


# ── the open plank shed in the SW corner ─────────────────────────────────────────────────
def shed():
    xw, xe = -2.3, -1.5
    ys, yn = -2.28, -1.5
    hw, he = 0.72, 0.42
    for (x, y, h) in ((xw, ys, hw), (xw, yn, hw), (xe, ys, he), (xe, yn, he)):
        F.beam((x, y, G), (x, y, G + h), 0.06, M['timber'])
    bx(xw - 0.04, xw, ys, yn, 0.3, hw, 'planks', 0.003)                                          # back wall above the stone wall
    bx(xw, xe, yn - 0.02, yn + 0.02, 0, he, 'planks', 0.003)                                     # north side wall
    F.tri_prism((xw, G + he), (xe, G + he), (xw, G + hw), yn - 0.02, yn + 0.02, M['planks'], axis='x', bevel=0)
    # the roof, high at the back (west), sloping down to the open east front
    th = math.atan2(hw - he, xe - xw)
    L = math.hypot(xe - xw, hw - he) + 0.16
    F.rbox(((xw + xe) / 2, (ys + yn) / 2, G + (hw + he) / 2 + 0.04), (L, (yn - ys) + 0.2, 0.05), (0, th, 0), M['planks'], bevel=0.005)
    for y in (ys - 0.06, (ys + yn) / 2, yn + 0.06):
        F.rbox(((xw + xe) / 2, y, G + (hw + he) / 2 + 0.075), (L, 0.04, 0.03), (0, th, 0), M['timber'], bevel=0)
    # inside: hay and a crate
    F.hay_bale(M, -2.1, -1.75, G, 0.22, 0.16, 0.14, 0.0)
    F.hay_bale(M, -2.1, -2.05, G, 0.22, 0.16, 0.14, 0.15)
    F.hay_bale(M, -2.08, -1.9, G + 0.14, 0.2, 0.15, 0.12, 0.4)
    F.crate(M, -1.75, -2.1, 0.12, 0.2)
    F.barrel(M, -1.75, -1.72, r=0.06, h=0.14)


# ── the yard walls and the gate ──────────────────────────────────────────────────────────
def wall(axis, fixed, a0, a1):
    th = 0.15
    if a1 - a0 < 0.02:
        return
    if axis == 'x':
        F.box((a0 + a1) / 2, fixed, G, a1 - a0, th, WALL_H, M['stone'], bevel=0.006)
        F.box((a0 + a1) / 2, fixed, G + WALL_H, a1 - a0, th + 0.04, 0.04, M['stone_lt'], bevel=0.004)
    else:
        F.box(fixed, (a0 + a1) / 2, G, th, a1 - a0, WALL_H, M['stone'], bevel=0.006)
        F.box(fixed, (a0 + a1) / 2, G + WALL_H, th + 0.04, a1 - a0, 0.04, M['stone_lt'], bevel=0.004)


def pier(x, y, h=0.44, lamp=False):
    F.box(x, y, G, 0.2, 0.2, h, M['stone'], bevel=0.006)
    F.box(x, y, G + h, 0.26, 0.26, 0.05, M['stone_dk'], bevel=0.004)
    if lamp:
        F.cyl(x, y, G + h + 0.05, 0.05, 0.04, 0.03, M['iron'], seg=8)
        F.ellipsoid(x, y, G + h + 0.1, 0.04, 0.04, 0.05, M['lamp'], seg=8, rings=6)


def gate_leaf(x, y0, y1):
    """An open gate leaf, swung back inside along the pillar."""
    ym = (y0 + y1) / 2
    F.box(x, ym, G, 0.05, y1 - y0, 0.36, M['planks'], bevel=0.003)
    for z in (0.08, 0.27):
        F.box(x + (0.03 if x > 0 else -0.03), ym, G + z, 0.03, y1 - y0 - 0.02, 0.04, M['timber'], bevel=0.002)
        F.box(x + (0.045 if x > 0 else -0.045), ym, G + z, 0.02, 0.1, 0.04, M['iron'], bevel=0)


def walls():
    c = WALL_C
    o = c + 0.075
    s = SOUTH_C
    so = s - 0.075
    # south wall with the gate gap (pillars at x = +-0.5)
    wall('x', s, -o, -0.5)
    wall('x', s, 0.5, o)
    # east wall up to the lean-to, west wall up to the west wing
    wall('y', c, so, AY0)
    wall('y', -c, so, YS + 0.1)
    # corner piers and mid piers
    pier(-c, s)
    pier(c, s)
    pier(c, AY0 - 0.02)
    pier(-c, YS + 0.12)
    pier(-1.45, s)
    pier(1.45, s)
    for yy in (-1.2, -2.6, -3.6):
        pier(c, yy)
    for yy in (-2.0, -3.2):
        pier(-c, yy)
    # the gate: two pillars with lamps and two open leaves
    pier(-0.5, s, 0.62, lamp=True)
    pier(0.5, s, 0.62, lamp=True)
    gate_leaf(-0.36, s + 0.02, s + 0.4)
    gate_leaf(0.36, s + 0.02, s + 0.4)


# ── the yard ─────────────────────────────────────────────────────────────────────────────
def ground():
    """Beaten earth in irregular patches; the green plot shows round the edges."""
    for (x, y, r) in ((0.0, -1.0, 1.25), (-1.0, -1.55, 0.9), (1.2, -1.65, 0.95), (0.7, 0.05, 0.85), (-0.2, -2.0, 0.75),
                      (1.8, -0.5, 0.65), (-0.5, 0.2, 0.55), (-1.6, -1.2, 0.5), (0.3, -0.3, 0.9),
                      (0.0, -2.9, 1.4), (-1.2, -3.3, 1.0), (1.3, -3.4, 1.05), (0.1, -3.9, 0.8), (-1.6, -2.3, 0.6),
                      (1.9, -2.2, 0.7)):
        F.cyl(x, y, G, r, r, 0.016, M['dirt'], seg=30, smooth=False)


def path():
    ex, ey = F.entrance_point(W, H, *ENTRANCE)
    F.cobble_path(M, [(ex, ey - SHIFT + 0.02), (0.0, 0.62)], seed=4)


def sparring_ring(cx, cy):
    F.cyl(cx, cy, G + 0.016, 0.42, 0.42, 0.02, M['sand'], seg=28, smooth=False)
    n = 14
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = cx + 0.41 * math.cos(a), cy + 0.41 * math.sin(a)
        pts.append((x, y))
        F.beam((x, y, G), (x, y, G + 0.17), 0.045, M['timber'])
    for k in range(n):
        if k == 9:
            continue                                  # the gap to walk in
        p, q = pts[k], pts[(k + 1) % n]
        for z in (0.08, 0.145):
            F.beam((p[0], p[1], G + z), (q[0], q[1], G + z), 0.036, M['timber'], bevel=0)
    # the pell in the middle: a post with two arms, a sack head and a red tabard
    F.cyl(cx, cy, G + 0.03, 0.1, 0.11, 0.03, M['stone_dk'], seg=12, smooth=False)
    F.beam((cx, cy, G + 0.03), (cx, cy, G + 0.5), 0.07, M['timber'])
    F.beam((cx - 0.17, cy, G + 0.36), (cx + 0.17, cy, G + 0.36), 0.045, M['timber'])
    F.ellipsoid(cx, cy, G + 0.3, 0.075, 0.07, 0.1, M['straw'], seg=10, rings=8)
    F.ellipsoid(cx, cy, G + 0.56, 0.06, 0.06, 0.065, M['sack'], seg=10, rings=8)
    F.rbox((cx, cy - 0.075, G + 0.3), (0.14, 0.03, 0.12), (0, 0, 0), M['red'], bevel=0.003)


def ramp(x, y):
    """An agility ramp: planks on an incline with cleats, side rails and two legs at the high end."""
    lo, hi = 0.0, 0.26
    half = 0.4
    phi = math.atan2(hi - lo, 2 * half)
    L = math.hypot(2 * half, hi - lo)
    zc = G + (lo + hi) / 2 + 0.03
    F.rbox((x, y, zc), (0.42, L, 0.05), (phi, 0, 0), M['planks'], bevel=0.004)
    nrm = (-math.sin(phi), math.cos(phi))             # (dy, dz) of the surface normal
    for i in range(-3, 4):
        t = i * 0.115
        F.rbox((x, y + t * math.cos(phi) + nrm[0] * 0.032, zc + t * math.sin(phi) + nrm[1] * 0.032),
               (0.4, 0.034, 0.02), (phi, 0, 0), M['timber'], bevel=0)
    for s in (-1, 1):
        F.rbox((x + s * 0.215, y + nrm[0] * 0.04, zc + nrm[1] * 0.04), (0.04, L, 0.06), (phi, 0, 0), M['timber'], bevel=0.003)
        F.beam((x + s * 0.17, y + half - 0.04, G), (x + s * 0.17, y + half - 0.04, G + hi - 0.02), 0.05, M['timber'])
    F.beam((x - 0.17, y + half - 0.04, G + 0.12), (x + 0.17, y + half - 0.04, G + 0.12), 0.04, M['timber'], bevel=0.002)


def boulder(x, y):
    F.ellipsoid(x, y, G + 0.1, 0.17, 0.15, 0.12, M['boulder'], seg=14, rings=10, tilt=(0, 0, 0.5))
    F.ellipsoid(x + 0.04, y - 0.02, G + 0.2, 0.1, 0.09, 0.05, M['boulder'], seg=12, rings=8)
    F.cyl(x, y, G + 0.12, 0.172, 0.172, 0.03, M['linen'], seg=14, smooth=False)                   # the rope wrap
    F.ellipsoid(x - 0.24, y + 0.1, G + 0.045, 0.07, 0.06, 0.05, M['boulder'], seg=10, rings=8)
    F.ellipsoid(x + 0.22, y + 0.12, G + 0.04, 0.05, 0.045, 0.04, M['boulder'], seg=10, rings=8)


def workbench(x, y):
    """A work table with an anvil, a hammer and a sword."""
    F.box(x, y, G + 0.13, 0.36, 0.22, 0.04, M['planks'], bevel=0.004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            F.beam((x + sx * 0.15, y + sy * 0.08, G), (x + sx * 0.15, y + sy * 0.08, G + 0.13), 0.04, M['timber'])
    F.box(x - 0.08, y, G + 0.17, 0.1, 0.07, 0.04, M['iron'], bevel=0.003)                      # anvil
    F.box(x - 0.08, y, G + 0.21, 0.15, 0.05, 0.03, M['iron'], bevel=0.003)
    F.rbox((x + 0.08, y + 0.04, G + 0.18), (0.16, 0.034, 0.02), (0, 0, 0.5), M['steel'], bevel=0)   # sword
    F.rbox((x + 0.1, y - 0.05, G + 0.19), (0.06, 0.04, 0.034), (0, 0, 0.3), M['timber'], bevel=0)    # hammer head


def gantry(x, y):
    """A timber gantry with a hanging sand bag (only the bag sways)."""
    for s in (-1, 1):
        yy = y + s * 0.3
        F.beam((x, yy, G), (x, yy, G + 0.92), 0.07, M['timber'])
        F.box(x, yy, G, 0.14, 0.14, 0.04, M['stone_dk'], bevel=0.004)
        F.beam((x, yy - s * 0.04, G + 0.6), (x, yy - s * 0.2, G + 0.88), 0.045, M['timber'], bevel=0.002)
    F.beam((x, y - 0.35, G + 0.9), (x, y + 0.35, G + 0.9), 0.065, M['timber'])
    with F.anim('gantry_bag', 'sway', pivot=(x, y, G + 0.88), amp=0.25, period=2.6):
        F.beam((x, y, G + 0.88), (x, y, G + 0.58), 0.034, M['linen'], bevel=0)
        F.ellipsoid(x, y, G + 0.42, 0.1, 0.1, 0.16, M['sack'], seg=12, rings=9)
        F.rbox((x, y, G + 0.46), (0.22, 0.22, 0.035), (0, 0, 0), M['iron'], bevel=0)


def trough(x, y, axis='x'):
    lx, ly = (0.5, 0.2) if axis == 'x' else (0.2, 0.5)
    F.box(x, y, G, lx, ly, 0.13, M['wood_pl'], bevel=0.005)
    F.box(x, y, G + 0.115, lx - 0.06, ly - 0.06, 0.025, M['water'], bevel=0)
    for k in (-1, 1):
        if axis == 'x':
            F.box(x + k * (lx / 2 - 0.03), y, G + 0.03, 0.04, ly + 0.03, 0.04, M['timber'], bevel=0.003)
        else:
            F.box(x, y + k * (ly / 2 - 0.03), G + 0.03, lx + 0.03, 0.04, 0.04, M['timber'], bevel=0.003)


def cart(x, y):
    """A hand cart: bed, boards, two round wheels, two shafts, a load of hay."""
    F.box(x, y, G + 0.1, 0.3, 0.46, 0.04, M['planks'], bevel=0.004)
    for s in (-1, 1):
        F.box(x + s * 0.145, y, G + 0.14, 0.04, 0.46, 0.09, M['planks'], bevel=0.003)
    F.box(x, y + 0.22, G + 0.14, 0.3, 0.04, 0.09, M['planks'], bevel=0.003)
    for s in (-1, 1):
        disc(x + s * 0.19, y + 0.04, G + 0.1, 0.1, 0.04, 'x', 'timber')
        disc(x + s * 0.205, y + 0.04, G + 0.1, 0.04, 0.03, 'x', 'iron')
        F.beam((x + s * 0.1, y - 0.2, G + 0.12), (x + s * 0.1, y - 0.5, G + 0.05), 0.04, M['timber'], bevel=0.002)
    F.beam((x - 0.1, y - 0.5, G + 0.05), (x + 0.1, y - 0.5, G + 0.05), 0.04, M['timber'], bevel=0.002)
    F.ellipsoid(x, y + 0.02, G + 0.2, 0.12, 0.17, 0.07, M['straw'], seg=10, rings=7)


def weapon_rack(x, y):
    for s in (-1, 1):
        F.beam((x + s * 0.18, y, G), (x + s * 0.18, y, G + 0.28), 0.04, M['timber'])
    F.beam((x - 0.18, y, G + 0.2), (x + 0.18, y, G + 0.2), 0.035, M['timber'], bevel=0.002)
    for dx in (-0.1, -0.03, 0.04):
        F.rbox((x + dx, y - 0.02, G + 0.22), (0.034, 0.034, 0.2), (0, 0.15, 0.2), M['steel'], bevel=0)
    F.rbox((x + 0.12, y - 0.04, G + 0.13), (0.07, 0.03, 0.1), (0, 0, 0), M['red'], bevel=0.004)


def pell(x, y):
    """A free-standing training dummy: post, arms, straw body, sack head."""
    F.cyl(x, y, G, 0.08, 0.09, 0.03, M['stone_dk'], seg=10, smooth=False)
    F.beam((x, y, G + 0.03), (x, y, G + 0.46), 0.06, M['timber'])
    F.beam((x - 0.15, y, G + 0.34), (x + 0.15, y, G + 0.34), 0.042, M['timber'])
    F.ellipsoid(x, y, G + 0.28, 0.07, 0.065, 0.09, M['straw'], seg=10, rings=8)
    F.ellipsoid(x, y, G + 0.52, 0.055, 0.055, 0.06, M['sack'], seg=10, rings=8)
    F.rbox((x, y - 0.07, G + 0.28), (0.12, 0.03, 0.1), (0, 0, 0), M['red'], bevel=0.003)


def target(x, y):
    """An archery butt: a straw disc on a tripod, rings in red and white."""
    for dx in (-0.1, 0.1):
        F.beam((x + dx, y + 0.06, G), (x + dx * 0.2, y, G + 0.42), 0.04, M['timber'], bevel=0.002)
    F.beam((x, y - 0.1, G), (x, y, G + 0.4), 0.04, M['timber'], bevel=0.002)
    for r, mat, dz in ((0.19, 'straw_dk', 0.0), (0.145, 'linen', 0.014), (0.1, 'red', 0.028), (0.05, 'mustard', 0.042)):
        c = disc(x, y - 0.03 - dz, G + 0.4, r, 0.03, 'y', mat, seg=18)


def log_pile(x, y):
    for i, (dx, z) in enumerate(((-0.07, 0.0), (0.07, 0.0), (0.0, 0.11))):
        F.beam((x + dx - 0.2, y, G + 0.06 + z), (x + dx + 0.2, y, G + 0.06 + z), 0.11, M['timber'])


def yard_props():
    # the middle of the yard: ramp, stone, gantry, anvil table
    boulder(-0.1, -0.7)
    ramp(0.75, -1.15)
    workbench(1.65, -1.0)
    gantry(1.85, 0.05)
    trough(2.0, 0.3, 'x')
    weapon_rack(-0.95, -1.7)
    # the drill ground further south: a sparring ring, a row of pells, an archery butt
    sparring_ring(0.95, -2.75)
    for i, px in enumerate((-1.7, -1.2, -0.7)):
        pell(px, -3.0 - 0.07 * (i % 2))
    target(-1.6, -3.7)
    target(-0.9, -3.85)
    cart(2.0, -2.0)
    log_pile(1.8, -3.3)
    trough(0.9, -4.12, 'x')
    # crates, barrels and sacks along the south wall, left of the gate
    F.crate(M, -1.85, -4.15, 0.14, 0.2)
    F.crate(M, -1.6, -4.2, 0.12, -0.2)
    F.crate(M, -1.82, -4.12, 0.11, 0.4, z=G + 0.14)
    F.barrel(M, -1.3, -4.18, r=0.07, h=0.17)
    F.barrel(M, -1.15, -4.05, r=0.06, h=0.15)
    F.sack(M, -1.45, -4.0, 1.0, 0.3)
    F.crate(M, 1.6, -4.2, 0.14, 0.1)
    F.barrel(M, 1.95, -4.1, r=0.065, h=0.16)
    F.barrel(M, 0.2, 0.72, r=0.065, h=0.16)
    # hay and a bush at the west wing's south end
    F.hay_bale(M, -1.18, -1.08, G, 0.22, 0.15, 0.14, 0.0)
    F.hay_bale(M, -0.98, -1.1, G, 0.2, 0.14, 0.14, 0.2)
    F.bush(M, -0.8, -0.95, 0.12, 3, ['fl_white'])
    F.flower_patch(M, 1.3, -3.6, 4, ['fl_yel', 'fl_red'], 5)
    F.flower_patch(M, -1.7, -0.95, 4, ['fl_white', 'fl_pink'], 6)
    F.bush(M, 1.55, 0.3, 0.11, 5, ['fl_pink'])
    F.bush(M, -2.1, -3.3, 0.12, 4, ['fl_pink'])


def lights():
    F.lantern(M, 's', YS, -2.3, G + 1.0)                    # on the west wing's gable
    F.lantern(M, 'e', 2.4, 1.5, G + 1.05)                   # on the north wing's gable


def build():
    random.seed(21)
    T.PITCH = 44.0
    materials()
    ground()
    # the west wing (south end at the yard) and the north wing (its mirror, longer)
    wing(False, YS, 1.45, [(-0.12, 'e'), (0.67, 'e')],
         skip=[('e', 1.06, 0.35)], stone_skip=[('e', 0.3, 2.0)], jskip_e=[(-1.0, 1.5)])
    wing(True, -2.4, 1.45, [(-0.1, 'e'), (-1.65, 'e')],
         skip=[('e', 1.06, 0.35), ('e', -2.02, 0.4)], stone_skip=[('e', -0.5, 3.0)], jskip_e=[(-1.45, 1.5)])
    balcony()
    terrace()
    stair()
    corner_bay()
    tower()
    annex()
    shed()
    walls()
    path()
    yard_props()
    lights()
    F.chimney(M, -1.85, -0.45, G + 2.0, 0.5)
    F.chimney(M, 1.65, 1.85, G + 2.0, 0.5)
    # the building was authored with its north edge at y = 2.5 on a plot 7 deep: move it all up
    # to the centred plot by whole voxels (animation pivots go with it)
    import bpy
    for ob in list(bpy.data.objects):
        if ob.parent is None:
            ob.location.y += SHIFT
    for spec in F.ANIMS:
        p = spec['pivot']
        spec['pivot'] = (p[0], p[1] + SHIFT, p[2])
    return M
