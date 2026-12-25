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
import flag_fountain_kit as FK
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
TZ = 2.7                     # its stone top
YS = F.on_grid(-0.9)          # the west wing's south gable wall plane
STAIR_X1 = 1.0                # the stair's foot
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
    M['room_back'] = F.plain('room_back', '#5a3a24', rough=0.9, bump=0.0, emit='#c06a20', emit_strength=0.45, vary=0.0)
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


def wing(m, ya, yb, dormers, skip, stone_skip, jskip_e, holes=()):
    """`ya`..`yb` = the wing's extent in the west wing's frame; the north wing is the same wing mirrored."""
    drop, back = 0.22, 0.0
    r = tw(m, -2.4, -1.3, ya, yb, 'y', snap_wins=True, skip=skip, stone_skip=stone_skip, jskip_e=jskip_e,
           dormers=dormers, dormer_drop=drop, dormer_h=0.34, dormer_back=back, dormer_oe=0.15, dormer_oh=0.1,
           extra_holes=list(holes))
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
    x0, x1 = g(-2.15), g(-1.65)
    y1 = YS
    y0 = YS - g(0.3)
    zf = STONE_H + 0.02
    F.box((x0 + x1) / 2, (y0 + y1) / 2, G + zf - 0.05, x1 - x0, y1 - y0, 0.05, M['planks'], bevel=0.003)
    for x in (x0 + 0.08, x1 - 0.08):
        F.beam((x, YS + 0.1, G + zf - 0.34), (x, y0 + 0.03, G + zf - 0.06), 0.04, M['timber'], bevel=0.002)
        F.beam((x, y0 + 0.03, G + zf - 0.06), (x, YS + 0.02, G + zf - 0.06), 0.04, M['timber'], bevel=0)
    F.door(M, 's', YS, -1.85, 0.26, 0.5, G + zf, 'planks')          # a door out onto the balcony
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


def arch_door_face(face, fixed, a, open_=False, w=0.24, h=0.42, room=0):
    """An arched door in a terrace face: closed (plank leaves), or ajar - both leaves swung well open
    on their hinges, the room behind lit warmly and furnished (back shelf with jars, a barrel, a sack, a lamp)."""
    if not open_:
        arch_window(face, fixed, a, 0, w, h, pane='planks', fr=3, cross=True)
        return
    arch_window(face, fixed, a, 0, w, h, pane='room_back', fr=3, cross=False)
    wv = max(4, round(w / V / 2)) * 2 * V
    av = round(a / V) * V
    hr = h - wv / 2
    # a small lit window in the back wall (the only bright spot besides the candle) with a timber cross
    wz = G + hr * 0.62
    if room == 0:
        F.rbox(F.P(face, fixed, av, wz, 0.9 * V), F.D(face, 0.07, 1.2 * V, 0.09), (0, 0, 0), M['pane_glow'], bevel=0)
        F.rbox(F.P(face, fixed, av, wz, 1.1 * V), F.D(face, 0.075, 1.4 * V, 0.012), (0, 0, 0), M['timber'], bevel=0)
        F.rbox(F.P(face, fixed, av, wz, 1.1 * V), F.D(face, 0.012, 1.4 * V, 0.095), (0, 0, 0), M['timber'], bevel=0)
    # the room behind: plank floor, shaded side walls, a ceiling beam, a table with a candle, a stool and a bed
    F.rbox(F.P(face, fixed, av, G + 0.012, 1.4 * V), F.D(face, wv * 0.9, 2.4 * V, 0.024), (0, 0, 0), M['planks'], bevel=0)
    # a timber vault rib following the arch (sides + round top), so the room takes the rounding
    rows_ = arch_rows(wv, hr)
    for hw, zo, dz in rows_:
        for s in (-1, 1):
            F.rbox(F.P(face, fixed, av + s * (hw - V / 2), G + zo + dz / 2, 1.3 * V), F.D(face, V, 1.8 * V, dz), (0, 0, 0), M['timber'], bevel=0)
    F.rbox(F.P(face, fixed, av, G + hr + wv / 2 - V / 2, 1.3 * V), F.D(face, 2 * (rows_[-1][0] - V), 1.8 * V, V), (0, 0, 0), M['timber'], bevel=0)
    if room == 0:
        # sleeping room: a table with a candle (left), a stool, a bed with a red blanket (right)
        tx = av - 0.2 * wv
        F.rbox(F.P(face, fixed, tx, G + 0.15, 2.2 * V), F.D(face, 0.09, 3 * V, 0.02), (0, 0, 0), M['wood_pl'], bevel=0)
        for s in (-1, 1):
            F.rbox(F.P(face, fixed, tx + s * 0.04, G + 0.075, 2.2 * V), F.D(face, 0.012, 2 * V, 0.15), (0, 0, 0), M['timber'], bevel=0)
        F.rbox(F.P(face, fixed, tx, G + 0.19, 2.2 * V), F.D(face, 0.016, 2 * V, 0.05), (0, 0, 0), M['lamp'], bevel=0)
        F.rbox(F.P(face, fixed, av + 0.08 * wv, G + 0.06, 3.4 * V), F.D(face, 0.05, 3 * V, 0.02), (0, 0, 0), M['wood_pl'], bevel=0)
        F.rbox(F.P(face, fixed, av + 0.08 * wv, G + 0.03, 3.4 * V), F.D(face, 0.02, 2 * V, 0.06), (0, 0, 0), M['timber'], bevel=0)
        bx_ = av + 0.3 * wv
        F.rbox(F.P(face, fixed, bx_, G + 0.05, 2.0 * V), F.D(face, 0.075, 3.5 * V, 0.05), (0, 0, 0), M['timber'], bevel=0)
        F.rbox(F.P(face, fixed, bx_, G + 0.085, 2.0 * V), F.D(face, 0.07, 3.3 * V, 0.02), (0, 0, 0), M['red'], bevel=0)
    else:
        # common room: a hearth with a glowing fire against the back wall (left), a red rug, an armchair (right)
        hx = av - 0.22 * wv
        F.rbox(F.P(face, fixed, hx, G + 0.09, 1.3 * V), F.D(face, 0.085, 2.4 * V, 0.18), (0, 0, 0), M['stone_dk'], bevel=0)
        F.rbox(F.P(face, fixed, hx, G + 0.07, 2.0 * V), F.D(face, 0.05, 1.2 * V, 0.07), (0, 0, 0), M['lamp'], bevel=0)
        F.rbox(F.P(face, fixed, hx, G + 0.19, 1.3 * V), F.D(face, 0.1, 2.8 * V, 0.02), (0, 0, 0), M['stone_lt'], bevel=0)
        F.rbox(F.P(face, fixed, av + 0.04 * wv, G + 0.028, 3.0 * V), F.D(face, 0.12, 3.2 * V, 0.008), (0, 0, 0), M['red'], bevel=0)
        cx_ = av + 0.28 * wv
        F.rbox(F.P(face, fixed, cx_, G + 0.06, 2.6 * V), F.D(face, 0.06, 3 * V, 0.02), (0, 0, 0), M['wood_pl'], bevel=0)
        F.rbox(F.P(face, fixed, cx_, G + 0.03, 2.6 * V), F.D(face, 0.05, 2 * V, 0.06), (0, 0, 0), M['timber'], bevel=0)
        F.rbox(F.P(face, fixed, cx_, G + 0.13, 1.4 * V), F.D(face, 0.06, 1.2 * V, 0.1), (0, 0, 0), M['wood_pl'], bevel=0)
        F.rbox(F.P(face, fixed, cx_, G + 0.085, 2.6 * V), F.D(face, 0.05, 2.4 * V, 0.02), (0, 0, 0), M['red'], bevel=0)
    # hanging lamp
    F.rbox(F.P(face, fixed, av, G + hr - 0.05, 2.0 * V), F.D(face, 0.03, 2 * V, 0.035), (0, 0, 0), M['lamp'], bevel=0)
    # the two leaves, swung wide open on their jamb hinges; each is cut to the arch (low at the hinge, round at the top)
    th = math.radians(150)
    L = wv / 2 - 0.004
    Rr = wv / 2
    ns = 6
    for s in (-1, 1):
        for i in range(ns):
            u = L * (i + 0.5) / ns
            xd = Rr - u                                  # distance of this slice from the door's centre line
            hs = hr + math.sqrt(max(Rr * Rr - xd * xd, 0.0)) - 0.004
            Hp = F.P(face, fixed, av + s * wv / 2, G + hs / 2 + 0.004, 2.6 * V)
            Fp = F.P(face, fixed, av + s * (wv / 2 - L * math.cos(th)), G + hs / 2 + 0.004, 2.6 * V + L * math.sin(th))
            t = u / L
            C = (Hp[0] + (Fp[0] - Hp[0]) * t, Hp[1] + (Fp[1] - Hp[1]) * t, Hp[2])
            ang = math.atan2(Fp[1] - Hp[1], Fp[0] - Hp[0])
            F.rbox(C, (L / ns + 0.002, 2 * V, hs), (0, 0, ang), M['planks'], bevel=0)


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
    # the arcade: every arch is a real door - closed plank doors and open ones showing a lit room
    arch_door_face('e', -0.92, -0.55, open_=True)
    arch_door_face('e', -0.92, -0.17, open_=True, room=1)
    arch_door_face('e', -0.92, 0.21, open_=False)
    arch_door_face('s', 0.92, -0.27, open_=False)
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
    # the wings' upper storeys meet in a concave corner above the bay: close it with plaster and one clean
    # timber corner post (user 2026-12-21: the old joint was a jumble of beam ends)
    zb = G + top
    zt = G + STONE_H + TALL - 0.02
    F.box(-1.27, 1.27, zb, 0.26, 0.26, zt - zb, M['plaster'], bevel=0.0)
    F.beam((-1.15, 1.15, zb), (-1.15, 1.15, zt), 0.09, M['timber'], bevel=0.003)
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
        for zc, mat in ((2.3, 'pane_glow'),):
            F.rbox((cx + (TR + 0.004) * math.cos(a), cy + (TR + 0.004) * math.sin(a), G + zc), (0.07, 0.05, 0.26),
                   (0, 0, a + math.pi / 2), M[mat], bevel=0)
    # framed windows on the lower storeys, on the faces the wings leave free
    for a in (math.pi / 2, 3 * math.pi / 4, math.pi, -math.pi / 4):
        for zc in (0.95, 1.6):
            T.tower_window(M, cx, cy, a, TR, G + zc, w=0.14, h=0.26)
    # the belfry: an octagon of plaster with timber posts, a lit framed window on every face
    app = 0.46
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
        T.tower_window(M, cx, cy, k * math.pi / 4, app, (zl + zh) / 2, w=0.15, h=0.27)
    # the roof: a flared skirt and a pointed octagon, a ring, a finial and the flag
    oct_prism(cx, cy, zh - 0.02, 0.66, 0.5, 0.15, 'roof', uv=True)
    oct_prism(cx, cy, zh + 0.12, 0.5, 0.0, 0.66, 'roof', uv=True)
    F.beam((cx, cy, zh + 0.7), (cx, cy, zh + 1.16), 0.02, M['iron'], bevel=0)
    F.ellipsoid(cx, cy, zh + 0.5, 0.03, 0.03, 0.022, M['gold'], seg=8, rings=6)
    F.ellipsoid(cx, cy, zh + 1.19, 0.026, 0.026, 0.032, M['gold'], seg=8, rings=6)
    flag(cx, cy, zh + 1.14)


# ── the lean-to at the east end of the north wing ────────────────────────────────────────
AX0, AX1 = 1.62, 2.30
AY0, AY1 = 0.55, 1.3
A_LOW, A_HIGH = 0.80, 1.27          # roof height at the front / at the wing wall


def annex():
    xm = (AX0 + AX1) / 2
    F.box(xm, (AY0 + AY1) / 2, G, AX1 - AX0, AY1 - AY0, 0.03, M['stone_dk'], bevel=0.003)        # floor
    # the east wall: stone knee wall, plaster, a sloped top, a timber frame and a window
    bx(AX1 - 0.06, AX1, AY0, AY1, 0, 0.3, 'stone')
    bx(AX1 - 0.06, AX1, AY0, AY1, 0.3, A_LOW, 'plaster')
    F.tri_prism((AY0, G + A_LOW), (AY1, G + A_LOW), (AY1, G + A_HIGH), AX1 - 0.06, AX1, M['plaster'], axis='y', bevel=0)
    bx(AX0, AX1, AY1, 1.4, 0, 0.5, 'stone')                                                   # fills up to the wing's stone face
    F.wall_frame(M, 'e', AX1, AY0, AY1, G + 0.3, G + A_LOW, 3, braces=(), mid=False, holes=[(0.76, F.window_w(F.DIM['window_small'][0]))])
    F.window(M, 'e', AX1, 0.76, G + 0.56, *F.DIM['window_small'], 'teal', True)
    # the open front (south): three posts, a header beam, a low stone sill at the corners
    for x in (AX0 + 0.03, xm, AX1 - 0.055):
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
    xw, xe = -2.12, -1.45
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
    F.hay_bale(M, -1.93, -1.75, G, 0.22, 0.16, 0.14, 0.0)
    F.hay_bale(M, -1.93, -2.05, G, 0.22, 0.16, 0.14, 0.15)
    F.hay_bale(M, -1.91, -1.9, G + 0.14, 0.2, 0.15, 0.12, 0.4)
    F.crate(M, -1.62, -2.1, 0.12, 0.2)
    F.barrel(M, -1.62, -1.72, r=0.06, h=0.14)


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
    # the side walls stand exactly on the buildings' stone faces (x = +-2.3): their outer face is flush
    # with the lean-to's east wall and the west wing's west wall, and they run INTO the buildings
    ce, cw = 2.3 - 0.075, -2.3 + 0.075
    o = 2.3
    s = SOUTH_C
    so = s - 0.075
    # south wall with the open entrance gap (x = +-0.5)
    wall('x', s, -o, -0.5)
    wall('x', s, 0.5, o)
    # east wall into the lean-to's open front corner, west wall into the west wing's gable
    wall('y', ce, so, 1.45)
    wall('y', cw, so, YS + 0.16)
    # corner piers and evenly spaced mid piers (south: between corner and gate; east/west: equal gaps)
    pier(cw, s)
    pier(ce, s)
    for xx in (-1.36, 1.36):
        pier(xx, s)
    for k in range(1, 5):
        pier(ce, s + k * (1.4 - s) / 5)          # east wall: 5 equal gaps up to the building
    for k in range(1, 4):
        pier(cw, s + k * (YS + 0.16 - s) / 4)    # west wall: 4 equal gaps up to the wing
    gate_arch(s)


def gate_arch(s):
    """The entrance: two stone pillars, a round arch of many small wedge stones with a keystone, two open iron
    grille leaves hinged on the pillars."""
    h = 0.49
    for sx in (-1, 1):
        pier(sx * 0.5, s, h)
    zc = G + h + 0.05
    R = 0.45
    n = 26
    for k in range(n + 1):
        a = math.pi * k / n
        F.rbox((R * math.cos(a), s, zc + R * math.sin(a)), (0.085, 0.2, 0.115), (0, a + math.pi / 2, 0), M['stone_lt' if k % 2 else 'stone'], bevel=0.006)
    F.rbox((0.0, s, zc + R + 0.02), (0.1, 0.22, 0.15), (0, 0, 0), M['stone_dk'], bevel=0.01)          # keystone
    # a lantern on the front (outer, south) face of each pillar, on a bracket
    for sx in (-1, 1):
        F.lantern(M, 's', s - 0.1, sx * 0.5, G + h - 0.12)
    # the open grille leaves: hinge post fixed to the pillar's yard face, two hinge straps reaching into the pillar
    for sx in (-1, 1):
        x = sx * 0.385
        y0, y1 = s + 0.115, s + 0.5
        F.beam((x, y0, G), (x, y0, G + 0.46), 0.034, M['iron'], bevel=0)
        for zh in (0.1, 0.36):
            F.box(sx * 0.41, s + 0.1, G + zh, 0.07, 0.07, 0.03, M['iron'], bevel=0)
        F.beam((x, y0, G + 0.04), (x, y1, G + 0.04), 0.025, M['iron'], bevel=0)
        F.beam((x, y0, G + 0.40), (x, y1, G + 0.40), 0.025, M['iron'], bevel=0)
        n_ = 7
        for i in range(1, n_ + 1):
            yy = y0 + (y1 - y0) * i / n_
            F.beam((x, yy, G + 0.04), (x, yy, G + 0.42), 0.018, M['iron'], bevel=0)
        F.beam((x, y0, G + 0.04), (x, y1, G + 0.40), 0.016, M['iron'], bevel=0)


# ── the yard ─────────────────────────────────────────────────────────────────────────────
def ground():
    """Beaten earth in irregular patches; the green plot shows round the edges."""
    for (x, y, r) in ((0.0, -1.0, 1.25), (-1.0, -1.55, 0.9), (1.2, -1.65, 0.95), (0.7, 0.05, 0.85), (-0.2, -2.0, 0.75),
                      (1.8, -0.5, 0.65), (-0.5, 0.2, 0.55), (-1.6, -1.2, 0.5), (0.3, -0.3, 0.9),
                      (0.0, -2.9, 1.25), (-1.1, -3.3, 0.85), (1.2, -3.4, 0.9), (0.1, -3.8, 0.55), (-1.5, -2.3, 0.45),
                      (1.7, -2.2, 0.5)):
        F.cyl(x, y, G, r, r, 0.016, M['dirt'], seg=30, smooth=False)


def path():
    ex, ey = F.entrance_point(W, H, *ENTRANCE)
    # the stem from the gate, then a branch to each entrance: the arched door under the landing,
    # the plank door in the arcade, the foot of the stair
    F.cobble_path(M, [(ex, ey - SHIFT + 0.02), (0.0, 0.15)], seed=4)
    F.cobble_path(M, [(0.0, 0.15), (-0.5, 0.52)], seed=5)
    F.cobble_path(M, [(0.0, -0.55), (-0.82, -0.55)], seed=6)
    F.cobble_path(M, [(0.0, 0.15), (0.45, 0.02), (0.85, 0.2), (1.15, 0.58), (1.26, 0.95), (1.26, 1.2)], seed=7)


def sparring_ring(cx, cy, R=0.95):
    F.cyl(cx, cy, G + 0.016, R + 0.02, R + 0.02, 0.02, M['sand'], seg=40, smooth=False)
    n = 34
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        pts.append((x, y))
        if k not in (16, 17, 18, 19):
            F.beam((x, y, G), (x, y, G + 0.18), 0.05, M['timber'])
    for k in range(n):
        if k in (15, 16, 17, 18, 19):
            continue                                  # the gap to walk in
        p, q = pts[k], pts[(k + 1) % n]
        for z in (0.09, 0.16):
            F.beam((p[0], p[1], G + z), (q[0], q[1], G + z), 0.036, M['timber'], bevel=0)
    # the pell in the middle: a post with two arms, a sack head and a red tabard
    F.cyl(cx, cy, G + 0.03, 0.13, 0.14, 0.03, M['stone_dk'], seg=14, smooth=False)
    F.beam((cx, cy, G + 0.03), (cx, cy, G + 0.6), 0.08, M['timber'])
    F.beam((cx - 0.2, cy, G + 0.44), (cx + 0.2, cy, G + 0.44), 0.05, M['timber'])
    F.ellipsoid(cx, cy, G + 0.36, 0.09, 0.085, 0.12, M['straw'], seg=10, rings=8)
    F.ellipsoid(cx, cy, G + 0.67, 0.07, 0.07, 0.075, M['sack'], seg=10, rings=8)
    F.rbox((cx, cy - 0.09, G + 0.36), (0.16, 0.03, 0.14), (0, 0, 0), M['red'], bevel=0.003)
    # three more pells on the sand, evenly around the centre one
    for ang in (90, 210, 330):
        pell(cx + 0.58 * math.cos(math.radians(ang)), cy + 0.58 * math.sin(math.radians(ang)))


def ramp(x, y):
    """An agility ramp: a slope up, a flat platform, a slope down the other side. Planks with cleats,
    side rails, four legs under the platform."""
    rise, Ls, Lp, wd = 0.24, 0.38, 0.34, 0.42
    phi = math.atan2(rise, Ls)
    Lsl = math.hypot(Ls, rise)
    # the platform
    F.box(x, y, G + rise - 0.05, wd, Lp, 0.05, M['planks'], bevel=0.004)
    for s in (-1, 1):
        F.box(x + s * (wd / 2 + 0.01), y, G + rise - 0.05, 0.04, Lp + 0.02, 0.1, M['timber'], bevel=0.003)
        for t in (-1, 1):
            F.beam((x + s * 0.17, y + t * (Lp / 2 - 0.04), G), (x + s * 0.17, y + t * (Lp / 2 - 0.04), G + rise - 0.05), 0.05, M['timber'])
    for t in (-1, 1):
        F.beam((x - 0.17, y + t * (Lp / 2 - 0.04), G + 0.1), (x + 0.17, y + t * (Lp / 2 - 0.04), G + 0.1), 0.04, M['timber'], bevel=0.002)
    # the two slopes (south one rises to the north, north one falls)
    for sgn in (-1, 1):
        yc = y + sgn * (Lp / 2 + Ls / 2)
        zc = G + rise / 2 - 0.025
        e = (phi, 0, 0) if sgn < 0 else (-phi, 0, 0)
        F.rbox((x, yc, zc), (wd, Lsl, 0.05), e, M['planks'], bevel=0.004)
        for i in (-2, -1, 0, 1, 2):
            sl = i * 0.075
            F.rbox((x, yc + sl * math.cos(phi), zc + (-sgn) * sl * math.sin(phi) + 0.03),
                   (wd - 0.02, 0.03, 0.02), e, M['timber'], bevel=0)
        for s in (-1, 1):
            F.rbox((x + s * (wd / 2 + 0.01), yc, zc + 0.03), (0.04, Lsl, 0.07), e, M['timber'], bevel=0.003)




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
        # a canvas punching bag: two ropes in a V to a timber cap, a sack body with pale straps, a stitched seam
        for s in (-1, 1):
            F.beam((x, y + s * 0.13, G + 0.88), (x, y, G + 0.67), 0.034, M['linen'], bevel=0)
        F.cyl(x, y, G + 0.62, 0.07, 0.07, 0.05, M['timber'], seg=10, smooth=False)
        F.cyl(x, y, G + 0.30, 0.09, 0.09, 0.32, M['sack'], seg=12, smooth=False)
        F.cyl(x, y, G + 0.27, 0.06, 0.09, 0.03, M['sack'], seg=12, smooth=False)
        for zb in (0.34, 0.54):
            F.cyl(x, y, G + zb, 0.097, 0.097, 0.025, M['linen'], seg=12, smooth=False)
        F.cyl(x, y, G + 0.25, 0.05, 0.05, 0.03, M['timber'], seg=10, smooth=False)


def trough(x, y, axis='x'):
    """A water trough: plank floor, four plank sides standing proud of a sunk blue water surface, two feet."""
    lx, ly = (0.5, 0.22) if axis == 'x' else (0.22, 0.5)
    t, hh = 0.04, 0.14
    F.box(x, y, G, lx, ly, 0.04, M['wood_pl'], bevel=0.003)
    F.box(x, y, G + 0.04, lx - 2 * t, ly - 2 * t, 0.045, M['water'], bevel=0)               # the water, below the rim
    FK.ripple_water(M, 'rect', 'trough%d' % int(x * 100 + y * 10), x, y, G + 0.085, lx - 2 * t, ly - 2 * t, seed=int(abs(x) * 10), n=4)
    F.box(x, y - (ly - t) / 2, G, lx, t, hh, M['wood_pl'], bevel=0.003)
    F.box(x, y + (ly - t) / 2, G, lx, t, hh, M['wood_pl'], bevel=0.003)
    F.box(x - (lx - t) / 2, y, G, t, ly - 2 * t, hh, M['wood_pl'], bevel=0.003)
    F.box(x + (lx - t) / 2, y, G, t, ly - 2 * t, hh, M['wood_pl'], bevel=0.003)
    for k in (-1, 1):                                                                         # a timber band round each end
        if axis == 'x':
            F.box(x + k * (lx / 2 - 0.07), y, G + 0.03, 0.03, ly + 0.02, 0.1, M['timber'], bevel=0.002)
        else:
            F.box(x, y + k * (ly / 2 - 0.07), G + 0.03, lx + 0.02, 0.03, 0.1, M['timber'], bevel=0.002)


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


def pell(x, y, along_y=False):
    """A free-standing training dummy: post, arms, straw body, sack head."""
    F.cyl(x, y, G, 0.08, 0.09, 0.03, M['stone_dk'], seg=10, smooth=False)
    F.beam((x, y, G + 0.03), (x, y, G + 0.46), 0.06, M['timber'])
    if along_y:
        F.beam((x, y - 0.15, G + 0.34), (x, y + 0.15, G + 0.34), 0.042, M['timber'])
    else:
        F.beam((x - 0.15, y, G + 0.34), (x + 0.15, y, G + 0.34), 0.042, M['timber'])
    F.ellipsoid(x, y, G + 0.28, 0.07, 0.065, 0.09, M['straw'], seg=10, rings=8)
    F.ellipsoid(x, y, G + 0.52, 0.055, 0.055, 0.06, M['sack'], seg=10, rings=8)
    if along_y:
        F.rbox((x + 0.07, y, G + 0.28), (0.03, 0.12, 0.1), (0, 0, 0), M['red'], bevel=0.003)
    else:
        F.rbox((x, y - 0.07, G + 0.28), (0.12, 0.03, 0.1), (0, 0, 0), M['red'], bevel=0.003)


def balance_beam(x, y):
    """A log balance beam on three crossed stands with stepping stumps at both ends."""
    for dx in (-0.36, 0.0, 0.36):
        F.beam((x + dx - 0.04, y - 0.07, G), (x + dx + 0.04, y + 0.07, G + 0.15), 0.04, M['timber'], bevel=0.002)
        F.beam((x + dx - 0.04, y + 0.07, G), (x + dx + 0.04, y - 0.07, G + 0.15), 0.04, M['timber'], bevel=0.002)
    F.beam((x - 0.46, y, G + 0.17), (x + 0.46, y, G + 0.17), 0.09, M['timber'])
    for dx, hh in ((-0.62, 0.06), (-0.78, 0.1), (0.62, 0.1), (0.78, 0.06)):
        F.cyl(x + dx, y + 0.02 * (1 if dx > 0 else -1), G, 0.065, 0.065, hh + 0.0, M['wood_pl'], seg=10, smooth=False)


def weight_stand(x, y):
    """A strength post for the heavy ones: two stands, a bar with a big round stone on each end, a block."""
    for s in (-1, 1):
        for t in (-1, 1):
            F.beam((x + s * 0.28 + t * 0.05, y, G), (x + s * 0.28, y, G + 0.22), 0.04, M['timber'], bevel=0.002)
    F.beam((x - 0.4, y, G + 0.22), (x + 0.4, y, G + 0.22), 0.03, M['iron'], bevel=0)
    for s in (-1, 1):
        disc(x + s * 0.36, y, G + 0.22, 0.13, 0.07, 'x', 'boulder', seg=16)
        disc(x + s * 0.42, y, G + 0.22, 0.04, 0.05, 'x', 'iron')
    F.ellipsoid(x + 0.1, y + 0.3, G + 0.09, 0.14, 0.12, 0.1, M['boulder'], seg=12, rings=8)
    F.cyl(x + 0.1, y + 0.3, G + 0.1, 0.145, 0.145, 0.025, M['linen'], seg=12, smooth=False)


def climb_wall(x, y):
    """A climbing wall for monsters: a plank wall on two posts with foot pegs, a rope and a top rail (faces east)."""
    for s in (-1, 1):
        F.beam((x, y + s * 0.3, G), (x, y + s * 0.3, G + 0.72), 0.06, M['timber'])
        F.beam((x + 0.12, y + s * 0.3, G), (x, y + s * 0.3, G + 0.4), 0.04, M['timber'], bevel=0.002)
    F.box(x, y, G + 0.08, 0.05, 0.6, 0.6, M['planks'], bevel=0.003)
    for i in range(5):
        for j in (-1, 1):
            F.beam((x + 0.025, y + j * 0.13 + 0.04 * (i % 2), G + 0.16 + i * 0.11), (x + 0.1, y + j * 0.13 + 0.04 * (i % 2), G + 0.16 + i * 0.11), 0.036, M['timber'], bevel=0)
    F.beam((x, y - 0.33, G + 0.7), (x, y + 0.33, G + 0.7), 0.05, M['timber'])
    with F.anim('climb_rope', 'sway', pivot=(x + 0.08, y + 0.2, G + 0.68), amp=0.2, period=2.8):
        F.beam((x + 0.08, y + 0.2, G + 0.68), (x + 0.08, y + 0.2, G + 0.05), 0.034, M['linen'], bevel=0)
        F.ellipsoid(x + 0.08, y + 0.2, G + 0.05, 0.035, 0.035, 0.035, M['linen'], seg=8, rings=6)


def log_pile(x, y):
    for i, (dx, z) in enumerate(((-0.07, 0.0), (0.07, 0.0), (0.0, 0.11))):
        F.beam((x + dx - 0.2, y, G + 0.06 + z), (x + dx + 0.2, y, G + 0.06 + z), 0.11, M['timber'])

def balance_log(x, y):
    """Only a raised balance beam: a log on three A-stands along y, a stepping stump at each end."""
    for dy in (-0.5, 0.0, 0.5):
        for t in (-1, 1):
            F.beam((x + t * 0.07, y + dy, G), (x, y + dy, G + 0.22), 0.04, M['timber'], bevel=0.002)
    F.beam((x, y - 0.62, G + 0.25), (x, y + 0.62, G + 0.25), 0.09, M['timber'])


def fitness_corner():
    """The south-west corner as a fitness corner: a plank floor with a barbell rack, kettlebells,
    dumbbells, a bench, a pull-up bar."""
    z = G + 0.04
    F.box(-1.29, -3.7, G, 1.54, 1.1, 0.04, M['planks'], bevel=0.003)
    for yy in (-4.23, -3.17):
        F.beam((-2.06, yy, G + 0.04), (-0.52, yy, G + 0.04), 0.04, M['timber'], bevel=0.002)
    # the bench press station: a barbell on a high rack, the weight bench standing right under the bar (head end)
    bx_, by_ = -1.3, -4.0
    zb = z + 0.34
    for s in (-1, 1):
        for t in (-1, 1):
            F.beam((bx_ + s * 0.26 + t * 0.04, by_, z), (bx_ + s * 0.26, by_, zb - 0.01), 0.04, M['timber'], bevel=0.002)
        F.beam((bx_ + s * 0.26 - 0.03, by_, zb - 0.03), (bx_ + s * 0.26 + 0.03, by_, zb - 0.03), 0.03, M['timber'], bevel=0.002)
    F.beam((bx_ - 0.38, by_, zb), (bx_ + 0.38, by_, zb), 0.03, M['steel'], bevel=0)
    for s in (-1, 1):
        disc(bx_ + s * 0.33, by_, zb, 0.12, 0.05, 'x', 'boulder', seg=16)
        disc(bx_ + s * 0.385, by_, zb, 0.08, 0.04, 'x', 'stone_lt', seg=14)
    # the bench: padded seat, inclined back pad (head end under the bar), foot rest at the far end
    bxc, byc = bx_, -3.77
    F.box(bxc, byc + 0.02, z + 0.11, 0.15, 0.3, 0.035, M['wood_pl'], bevel=0.003)              # seat board
    F.box(bxc, byc + 0.02, z + 0.145, 0.13, 0.28, 0.03, M['red'], bevel=0.006)                 # seat pad
    F.rbox((bxc, byc - 0.2, z + 0.17), (0.15, 0.22, 0.035), (-0.35, 0, 0), M['wood_pl'], bevel=0.003)   # back board
    F.rbox((bxc, byc - 0.2, z + 0.195), (0.13, 0.2, 0.03), (-0.35, 0, 0), M['red'], bevel=0.006)        # back pad
    for sx in (-1, 1):
        F.beam((bxc + sx * 0.055, byc + 0.14, z), (bxc + sx * 0.055, byc + 0.14, z + 0.11), 0.03, M['timber'], bevel=0.002)
        F.beam((bxc + sx * 0.055, byc - 0.06, z), (bxc + sx * 0.055, byc - 0.06, z + 0.11), 0.03, M['timber'], bevel=0.002)
    F.beam((bxc - 0.055, byc + 0.14, z + 0.04), (bxc + 0.055, byc + 0.14, z + 0.04), 0.025, M['timber'], bevel=0.002)
    F.beam((bxc, byc + 0.14, z + 0.04), (bxc, byc - 0.06, z + 0.04), 0.025, M['timber'], bevel=0.002)
    F.beam((bxc - 0.055, byc - 0.06, z + 0.04), (bxc + 0.055, byc - 0.06, z + 0.04), 0.025, M['timber'], bevel=0.002)
    F.beam((bxc - 0.09, byc + 0.24, z), (bxc - 0.09, byc + 0.24, z + 0.06), 0.03, M['timber'], bevel=0.002)   # foot rest
    F.beam((bxc + 0.09, byc + 0.24, z), (bxc + 0.09, byc + 0.24, z + 0.06), 0.03, M['timber'], bevel=0.002)
    F.beam((bxc - 0.09, byc + 0.24, z + 0.06), (bxc + 0.09, byc + 0.24, z + 0.06), 0.03, M['timber'], bevel=0.002)
    # a dumbbell rack: two shelves on four posts, five dumbbells on each
    rx = -0.7
    for yy in (-3.97, -3.43):
        for sx in (-1, 1):
            F.beam((rx + sx * 0.08, yy, z), (rx + sx * 0.08, yy, z + 0.27), 0.035, M['timber'], bevel=0.002)
    for zs in (0.09, 0.19):
        F.box(rx, -3.7, z + zs, 0.2, 0.6, 0.025, M['wood_pl'], bevel=0.003)
        for i in range(5):
            yy = -3.88 + i * 0.09
            F.beam((rx - 0.05, yy, z + zs + 0.03), (rx + 0.05, yy, z + zs + 0.03), 0.015, M['steel'], bevel=0)
            for sx in (-1, 1):
                F.cyl(rx + sx * 0.06, yy, z + zs + 0.0125, 0.03, 0.03, 0.04, M['stone_dk'], seg=8, smooth=False)
    # two kettlebells on the floor
    for kx, ky in ((-0.88, -3.3), (-0.72, -3.24)):
        F.ellipsoid(kx, ky, z + 0.045, 0.05, 0.05, 0.05, M['red'], seg=10, rings=8)
        F.beam((kx - 0.03, ky, z + 0.08), (kx - 0.03, ky, z + 0.125), 0.016, M['steel'], bevel=0)
        F.beam((kx + 0.03, ky, z + 0.08), (kx + 0.03, ky, z + 0.125), 0.016, M['steel'], bevel=0)
        F.beam((kx - 0.03, ky, z + 0.125), (kx + 0.03, ky, z + 0.125), 0.016, M['steel'], bevel=0)
    # a pull-up bar
    for yy in (-3.62, -3.2):
        F.beam((-1.98, yy, z), (-1.98, yy, z + 0.66), 0.05, M['timber'])
    F.beam((-1.98, -3.66, z + 0.65), (-1.98, -3.16, z + 0.65), 0.04, M['steel'], bevel=0)


def yard_props():
    # the middle of the yard: ramp, stone, gantry, anvil table

    balance_log(0.75, -0.85)
    gantry(1.85, -0.15)
    # the drill ground further south: a big sparring ring against the east wall
    sparring_ring(1.12, -2.85)
    # a row of pells and apparatus for the monsters on the west side
    for i, py in enumerate((-2.42, -2.06, -1.7)):
        pell(-1.95, py, along_y=True)
    fitness_corner()
    trough(1.85, -1.3, 'y')                                    # water trough (was the cart)
    F.bush(M, 0.9, -4.1, 0.13, 6, ['fl_pink', 'fl_white'])             # a bush behind the ring (was the big box)
    trough(-1.95, -1.2, 'y')                                   # a second trough against the west wall
    # crates, barrels and sacks along the south wall, left of the gate


    F.crate(M, 1.72, -4.1, 0.14, 0.1)
    F.barrel(M, 1.95, -4.1, r=0.065, h=0.16)
    F.barrel(M, 0.2, 0.72, r=0.065, h=0.16)
    # hay and a bush at the west wing's south end
    F.hay_bale(M, -1.18, -1.08, G, 0.22, 0.15, 0.14, 0.0)
    F.hay_bale(M, -0.84, -1.12, G, 0.2, 0.14, 0.14, 0.2)
    F.bush(M, -0.62, -0.8, 0.12, 3, ['fl_white'])
    F.flower_patch(M, 1.75, -4.0, 4, ['fl_yel', 'fl_red'], 5)
    F.flower_patch(M, -1.45, -0.65, 4, ['fl_white', 'fl_pink'], 6)
    F.bush(M, 1.7, 0.75, 0.11, 5, ['fl_pink'])


def lights():
    F.lantern(M, 's', YS, -2.3, G + 1.0)                    # on the west wing's gable
    F.lantern(M, 'e', 2.4, 1.5, G + 1.05)                   # on the north wing's gable


def build():
    random.seed(21)
    T.PITCH = 44.0
    materials()
    pass                                  # no ground texture (user 2026-12-20)
    # the west wing (south end at the yard) and the north wing (its mirror, longer)
    wing(False, YS, 1.45, [(-0.12, 'e'), (0.67, 'e')],
         skip=[('e', 1.06, 0.35), ('s', -1.85, 0.6)], stone_skip=[('e', 0.3, 2.0)], jskip_e=[(-1.0, 1.5)], holes=[('s', -1.85, 0.26)])
    wing(True, -2.4, 1.45, [(-0.1, 'e'), (-1.65, 'e')],
         skip=[('e', 1.06, 0.35), ('e', -2.02, 0.4)], stone_skip=[('e', -0.5, 3.0)], jskip_e=[(-1.45, 1.5)])
    balcony()
    terrace()
    stair()
    corner_bay()
    tower()
    pass  # annex removed (user 2026-12-20)
    pass  # shed removed (user 2026-12-20)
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
