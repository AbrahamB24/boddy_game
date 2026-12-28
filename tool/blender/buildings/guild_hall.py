"""The Guild Hall, 1:1 after the user's concept picture (2026-12-17): a half-timbered
L-shaped hall round a paved court.

Two wings meet at a stone tower in the NW corner (the picture's back corner): the WEST wing runs
south, the NORTH wing runs east. Both: stone ground floor, one overhanging timber storey, a steep
red tile roof with two dormers on the court side, a gable end with an oriel bay, and at the far
end of the court face a square turret with a pointed tile roof. The picture is symmetric about the
diagonal of the court, so the north wing and everything on it is the west wing mirrored
((x, y) -> (-y, -x), faces s<->e, n<->w).

In the inner corner: a chamfered stone door bay (arched door) above a landing with a balustrade,
two long stone flights down to the court along the wing faces, an arched cellar door under the
landing. The tower rises behind: stone shaft, cornice, a flared skirt roof, a plaster belfry with
two arched windows, a pyramid roof with a finial.

In the court: flagstones, a tiered fountain, a black carriage with a brown horse, banners,
planters, barrels, a cypress at the west corner.

Footprint 5 x 5 (x east, y north, centred; the camera looks from +x / -y). The path starts on the
SOUTH edge (cell 2) and runs straight north to the landing.
"""
import math
import random

import fw_kit as F
import civic_kit as C
import town_kit as T
import era1_common as E
import flag_fountain_kit as FK

G = F.G
V = F.VOX
ID = 'guild_hall'
W, H = 5, 5
ENTRANCE = [('s', 2), ('e', 2)]             # south x = 0 and east y = 0 (symmetric about the court diagonal)
HEADROOM = 1.6
CHIMNEY = (1.3, 2.0, G + 2.3)
# court cells monsters may walk (grid x from the west, y from the NORTH)
WALKWAY_TO = [(2, 3), (2, 2), (3, 3), (3, 2), (1, 2), (1, 3), (3, 1), (4, 2)]

M = {}
SIGN_CREST = True            # a placeholder crest on the guild sign (the game paints the real one over the panel)

# ── key measures (tiles) ─────────────────────────────────────────────────────────────────
STONE_H = T.BASE_H            # the stone ground floor (0.72)
TALL = 0.95                   # the timber storey
EAVE = STONE_H + F.on_grid(TALL)
LAND = 0.3                    # the landing / door sill height
BH = 0.17                     # parapet height
CX, CY = -1.4, 1.4            # the inner corner (stone faces of the wings)
TX0, TX1, TY0, TY1 = -2.35, -1.3, 1.3, 2.35      # the tower shaft
TZ = 2.9                      # its stone top


def g(v):
    return F.on_grid(v)


# ── mirror helpers: everything on the west wing is written once and mirrored for the north ─
FM = {'s': 'e', 'e': 's', 'n': 'w', 'w': 'n'}


def mp(x, y, m):
    return (-y, -x) if m else (x, y)


def mf(face, fixed, a, m):
    return (FM[face], -fixed, -a) if m else (face, fixed, a)


def mrz(t, m):
    return -math.pi / 2 - t if m else t


def bxm(x0, x1, y0, y1, z0, z1, mat, m=False, bevel=0.006):
    """A box by bounds (z relative to the ground), optionally mirrored."""
    if m:
        x0, x1, y0, y1 = -y1, -y0, -x1, -x0
    F.box((x0 + x1) / 2, (y0 + y1) / 2, G + z0, x1 - x0, y1 - y0, z1 - z0, M[mat], bevel=bevel)


def bx(x0, x1, y0, y1, z0, z1, mat, bevel=0.006):
    bxm(x0, x1, y0, y1, z0, z1, mat, False, bevel)


def pyramid(x, y, z0, half, h, mat, half_top=0.0):
    """A square pyramid (frustum) with its faces square to the axes."""
    ob = F.cyl(0, 0, z0, half * math.sqrt(2), max(half_top * math.sqrt(2), 0.004), h, M[mat],
               seg=4, smooth=False, uv=True)
    ob.rotation_euler = (0, 0, math.pi / 4)
    ob.location = (x, y, 0)
    return ob


def disc(x, y, z, r, thick, axis, mat, seg=14):
    """A round disc whose axis is x or y (wheels, drums)."""
    ob = F.cyl(0, 0, -thick / 2, r, r, thick, M[mat], seg=seg, smooth=False)
    ob.rotation_euler = (0, math.pi / 2, 0) if axis == 'x' else (math.pi / 2, 0, 0)
    ob.location = (x, y, z)
    return ob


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
    """A frame on the 45-degree chamfer face of the corner: centre (cx, cy), the face looks to
    the SE court (normal (1, -1)/sqrt2), tangent (1, 1)/sqrt2."""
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
        self.rb(0, 0.025, zb + hr / 2, 0.02, 0.03, hr, 'timber')
        for fz in (0.25, 0.7):
            self.rb(0, 0.03, zb + hr * fz, w, 0.03, 0.025, 'iron')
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
    M['pave2'] = F.tex_mat('pave2', 'old_stone_wall', 1.2, tint=(1.1, 1.06, 1.0), sat=0.5, val=1.12, nstr=0.6,
                           vary=0.06)
    M['coach'] = F.plain('coach', '#2c2c32', rough=0.5, bump=0)
    M['horse'] = F.plain('horse', '#7b4a2a', rough=0.7, bump=0)
    M['mane'] = F.plain('mane', '#2a1a10', rough=0.8, bump=0)
    M['cypress'] = F.plain('cypress', '#2f6b34', rough=0.9, bump=0.3, bump_scale=60, vary=0.1)
    M['wood_pl'] = F.plain('wood_pl', '#8a5a34', rough=0.85, bump=0.2, bump_scale=90, vary=0.05)
    M['bin'] = F.plain('bin', '#9aa0a4', rough=0.5, bump=0)
    M['hedge'] = F.plain('hedge', '#3f7d33', rough=0.95, bump=0.5, bump_scale=70, vary=0.14)
    M['hedge_lt'] = F.plain('hedge_lt', '#5fa648', rough=0.95, bump=0.5, bump_scale=70, vary=0.14)
    M['hedge_dk'] = F.plain('hedge_dk', '#2c5a28', rough=0.95, bump=0.5, bump_scale=70, vary=0.1)


# ── the wings (built with T.wing, written once, mirrored for the north wing) ──────────────
def tw(m, x0, x1, y0, y1, axis, doors=(), skip=(), dormers=(), stone_skip=(), extra_holes=(), jskip_e=(), **kw):
    if m:
        x0, x1, y0, y1 = -y1, -y0, -x1, -x0
        axis = 'x' if axis == 'y' else 'y'
        skip = [(FM[f], -a, hw) for f, a, hw in skip]
        stone_skip = [(FM[f], -a, hw) for f, a, hw in stone_skip]
        dormers = [(-a, FM[s]) for a, s in dormers]
        doors = [(FM[f], -a, w, h) for f, a, w, h in doors]
        extra_holes = [(FM[f], -a, w) for f, a, w in extra_holes]
        kw['jskip_s'] = [(-b, -a_) for a_, b in jskip_e]
    else:
        kw['jskip_e'] = list(jskip_e)
    oe = kw.pop('oe', 0.14)
    return T.wing(M, x0, x1, y0, y1, axis, doors=doors, skip=skip, dormers=dormers, stone_skip=stone_skip, extra_holes=extra_holes,
                  tall=TALL, wstep=0.62, jstep=0.14, oh=0.14, oe=oe, skip_up=(),
                  **kw)


def wing(m):
    # west wing: x -2.4..-1.3, y -2.4..1.35 (ends in the tower)
    dormers = [(-0.7, 'e'), (0.25, 'e')]
    # no windows under the dormers (they hang out over the wall and are carried by struts), none by the entrance, none in the turret
    skip = [('e', -2.1, 0.4), ('s', -2.04, 0.5), ('s', -1.3, 0.4), ('e', 0.95, 0.45)] + [('e', a, 0.38) for a, _ in dormers]
    stone_skip = [('e', -0.2, 1.7)]
    drop, back = 0.22, 0.0       # back = 0: the kit computes where the dormer roof meets the main slope (a longer one sticks out behind)
    r = tw(m, -2.4, -1.3, -2.4, 1.45, 'y', snap_wins=True, oe=0.07, skip=skip, stone_skip=stone_skip,
           extra_holes=[('s', -2.04, 0.4), ('s', -1.3, 0.34), ('e', -2.1, 0.4)],
           jskip_e=[(-2.5, -1.7)], dormers=dormers, dormer_drop=drop, dormer_h=0.34, dormer_back=back, dormer_oe=0.15, dormer_oh=0.1)
    # the dormers stand out over the wall: two slanting struts under each carry them
    span = F.on_grid(-1.3) - F.on_grid(-2.4)
    xc = (F.on_grid(-2.4) + F.on_grid(-1.3)) / 2
    d = 0.18 * span + drop / math.tan(math.radians(T.PITCH))
    zd = r - (0.18 * span + 0.32) * math.tan(math.radians(T.PITCH)) - 0.02 - drop    # the dormer's front-wall bottom (d already holds the drop shift)
    xf = xc + d + 0.32
    xw = F.on_grid(-1.3) + 0.045                            # the timber wall plane (beams proud of it)
    for a, _ in dormers:
        for s in (-1, 1):                                    # struts like the oriels': a knee from the wall to the dormer front + a bearer
            ya = a + s * 0.12
            zb = zd - 0.1
            p0, p1 = mp(xw, ya, m), mp(xf - 0.02, ya, m)
            F.beam((p0[0], p0[1], zb - 0.38), (p1[0], p1[1], zb - 0.02), 0.04, M['timber'], bevel=0.002)
            F.beam((p1[0], p1[1], zb - 0.02), (p0[0], p0[1], zb - 0.02), 0.03, M['timber'], bevel=0)
    return r


def oriel(m):
    """A timber bay on the gable end: a plaster box, a framed window band (mullions, transom), a low
    shed roof sitting on plaster cheeks (no gap), and two struts that carry it."""
    face, fixed, a = mf('s', g(-2.4), g(-2.04), m)
    zb = STONE_H + 0.26
    hh = g(0.34)
    w = g(0.5)
    dep = g(0.17)
    rise = 0.09
    zc = G + zb + hh / 2
    top = G + zb + hh
    F.rbox(F.P(face, fixed, a, zc, dep / 2), F.D(face, w, dep, hh), (0, 0, 0), M['plaster'], bevel=0.004)
    # sill and head beam all round the front, posts at both edges
    F.rbox(F.P(face, fixed, a, G + zb - 0.012, dep / 2 + 0.012), F.D(face, w + 0.04, dep + 0.04, 0.036), (0, 0, 0), M['timber'], bevel=0)
    F.rbox(F.P(face, fixed, a, top + 0.006, dep / 2 + 0.012), F.D(face, w + 0.04, dep + 0.04, 0.036), (0, 0, 0), M['timber'], bevel=0)
    for s in (-1, 1):
        F.rbox(F.P(face, fixed, a + s * (w / 2 + 0.006), zc, dep / 2 + 0.012), F.D(face, 0.04, dep + 0.04, hh), (0, 0, 0), M['timber'], bevel=0)
    # the window band: three lit panes in a frame (4 uprights, a transom, a bar on top and below)
    pw = (w - 0.12) / 3
    ph = hh - 0.09
    for k in (-1, 0, 1):
        F.rbox(F.P(face, fixed, a + k * (pw + 0.03), zc, dep + 0.004), F.D(face, pw, 0.012, ph), (0, 0, 0), M['pane_glow'], bevel=0)
    for k in (-1.5, -0.5, 0.5, 1.5):
        F.rbox(F.P(face, fixed, a + k * (pw + 0.03), zc, dep + 0.012), F.D(face, 0.034, 0.026, ph + 0.034), (0, 0, 0), M['timber'], bevel=0)
    for dz in (-ph / 2 - 0.008, 0.0, ph / 2 + 0.008):
        F.rbox(F.P(face, fixed, a, zc + dz, dep + 0.012), F.D(face, w - 0.05, 0.026, 0.034), (0, 0, 0), M['timber'], bevel=0)
    # the struts under the bay
    for s in (-1, 1):
        F.beam(F.P(face, fixed, a + s * w * 0.4, G + zb - 0.2, -0.09), F.P(face, fixed, a + s * w * 0.4, G + zb - 0.02, dep - 0.02), 0.04, M['timber'], bevel=0.002)
        F.beam(F.P(face, fixed, a + s * w * 0.4, G + zb - 0.02, dep - 0.02), F.P(face, fixed, a + s * w * 0.4, G + zb - 0.02, -0.05), 0.03, M['timber'], bevel=0)
    # the shed roof, resting on two plaster cheeks that rise to the wall
    zt = top + 0.024
    tilt = math.atan2(rise, dep)
    for s in (-1, 1):
        lo, hi = sorted((a + s * (w / 2 - 0.02), a + s * (w / 2 + 0.02)))
        if face == 's':
            F.tri_prism((fixed, zt), (fixed - dep, zt), (fixed, zt + rise), lo, hi, M['plaster'], axis='y', bevel=0)
        else:
            F.tri_prism((fixed, zt), (fixed + dep, zt), (fixed, zt + rise), lo, hi, M['plaster'], axis='x', bevel=0)
    ctr = F.P(face, fixed, a, zt + rise / 2 + 0.022 - 0.01, dep / 2 + 0.05)
    if face == 's':
        F.rbox(ctr, (w + 0.2, dep + 0.2, 0.04), (tilt, 0, 0), M['roof'], bevel=0.003)
    else:
        F.rbox(ctr, (dep + 0.2, w + 0.2, 0.04), (0, tilt, 0), M['roof'], bevel=0.003)


def turret(m):
    """A corner turret on the gable end, half sunk into the wing (it straddles the wing's court face):
    a wide stone foot, a timber storey with a mid rail, a lit window on both outer faces, a pointed roof."""
    sx0, sx1, sy0, sy1 = -1.7, -0.9, -2.55, -1.85           # the stone foot is wider than the storey
    ux0, ux1, uy0, uy1 = (g(v) for v in (-1.6, -1.0, -2.5, -1.9))     # timber storey on whole voxels
    xm, ym = (ux0 + ux1) / 2, (uy0 + uy1) / 2
    ET = EAVE + g(0.4)                                     # the turret storey is taller than the wings'
    bxm(sx0 - 0.02, sx1 + 0.02, sy0 - 0.02, sy1 + 0.02, 0, 0.08, 'stone_dk', m, 0.008)
    bxm(sx0, sx1, sy0, sy1, 0.08, STONE_H, 'stone', m, 0.008)
    bxm(sx0 - 0.015, sx1 + 0.015, sy0 - 0.015, sy1 + 0.015, STONE_H - 0.04, STONE_H, 'stone_dk', m, 0.004)    # a course under the storey
    bxm(ux0, ux1, uy0, uy1, STONE_H, ET, 'plaster', m, 0.006)
    zpl = G + STONE_H
    for face, fixed, a0, a1 in (('s', uy0, ux0, ux1), ('e', ux1, uy0, uy1), ('n', uy1, ux0, ux1)):
        f2, fx2, b0 = mf(face, fixed, (a0 + a1) / 2, m)
        lo, hi = (a0, a1) if not m else (-a1, -a0)
        am = (lo + hi) / 2
        nb = 2
        F.wall_frame(M, f2, fx2, lo, hi, zpl, G + ET, nb, braces=(0, nb - 1), mid=True, holes=[(am, F.window_w(F.DIM['window'][0]))])
    # lit windows (high in the storey) and lit arched windows in the stone foot
    for face, fixed, a in (('s', uy0, xm), ('e', ux1, ym)):
        f2, fx2, a2 = mf(face, fixed, a, m)
        for dz in (0.34, 0.95):
            F.window(M, f2, fx2, a2, G + STONE_H + dz, *F.DIM['window'], 'teal', True)
    for face, fixed, a in (('s', sy0, xm), ('e', sx1, ym)):
        f2, fx2, a2 = mf(face, fixed, a, m)
        arch_window(f2, fx2, a2, 0.22, 0.12, 0.3, pane='pane_glow', fr=3, cross=True)
    # the roof: a pyramid with a generous eave, a needle and a ball on top
    px, py = mp(xm, ym, m)
    pyramid(px, py, G + ET - 0.03, 0.43, 0.7, 'roof', half_top=0.012)
    F.beam((px, py, G + ET + 0.68), (px, py, G + ET + 1.16), 0.014, M['iron'], bevel=0)
    F.ellipsoid(px, py, G + ET + 1.18, 0.02, 0.02, 0.026, M['gold'], seg=8, rings=6)
    guild_flag(px, py, G + ET + 1.13)


def guild_flag(x, y, ztop, w=0.5, h=0.3):
    """The guild flag (standard 1, Klassisch): the pole stays, the cloth really waves (flip-book). The cloth is
    the guild colour (the game can tint it); the emblem is a placeholder for the guild crest or the avatar."""
    FK.wave_flag(M, f'gflag{x:+.2f}{y:+.2f}', x, y, ztop, L=w, h=h)


def stair_flight(m):
    """The long stone flight along the wing's court face, climbing north to the landing."""
    n = 7
    y0, y1 = -0.1, 0.55
    run = (y1 - y0) / n
    for i in range(n):
        h = LAND * (i + 1) / (n + 1)
        ya, yb = y0 + run * i, y0 + run * (i + 1) + 0.004
        bxm(CX, -0.85, ya, yb, 0, h, 'stone', m, 0.003)
        bxm(CX, -0.85, ya, ya + 0.012, h - 0.02, h, 'stone_lt', m, 0)               # the nosing
        bxm(-0.93, -0.85, ya, yb, 0, h + BH, 'stone', m, 0.003)                      # the outer parapet
        bxm(-0.945, -0.835, ya, yb, h + BH, h + BH + 0.025, 'stone_lt', m, 0.003)
    # the newel at the foot
    bxm(-0.96, -0.82, y0 - 0.14, y0 + 0.0, 0, 0.3, 'stone', m, 0.004)
    bxm(-0.975, -0.805, y0 - 0.155, y0 + 0.015, 0.3, 0.33, 'stone_lt', m, 0.004)
    ox, oy = mp(-0.89, y0 - 0.07, m)
    F.ellipsoid(ox, oy, G + 0.37, 0.035, 0.035, 0.04, M['stone_lt'], seg=10, rings=7)


# ── the corner: landing, chamfered door bay, lower door ──────────────────────────────────
def corner():
    # the landing: two boxes and the chamfer diamond
    bx(CX, -0.55, 0.85, CY, 0, LAND, 'stone')
    bx(CX, -0.85, 0.55, 0.85, 0, LAND, 'stone')
    F.rbox((-0.85, 0.85, G + LAND / 2), (0.424, 0.424, LAND), (0, 0, math.pi / 4), M['stone'], bevel=0.004)
    # the top slab (flagstone coping)
    bx(CX, -0.55, 0.85, CY, LAND - 0.02, LAND, 'stone_lt', 0.003)
    bx(CX, -0.85, 0.55, 0.85, LAND - 0.02, LAND, 'stone_lt', 0.003)
    F.rbox((-0.85, 0.85, G + LAND - 0.01), (0.434, 0.434, 0.02), (0, 0, math.pi / 4), M['stone_lt'], bevel=0.003)
    # a base course round the landing foot
    # the chamfer face: centre (-0.70, 0.70), 0.42 wide
    d = Diag(-0.70, 0.70)
    # the balustrade along the chamfer: top rail, bottom rail, balusters, newels at both ends
    zc = G + LAND
    d.rb(0, -0.02, zc + BH - 0.012, 0.44, 0.05, 0.026, 'stone_lt', 0.003)
    d.rb(0, -0.02, zc + 0.02, 0.44, 0.05, 0.04, 'stone_lt', 0.003)
    for k in range(-3, 4):
        if k == 0:
            pass
        d.rb(k * 0.065, -0.02, zc + (BH) / 2, 0.026, 0.026, BH - 0.03, 'stone_lt', 0)
    for s in (-1, 1):
        d.rb(s * 0.235, -0.02, zc + 0.12, 0.06, 0.06, 0.24, 'stone', 0.004)
        d.rb(s * 0.235, -0.02, zc + 0.255, 0.08, 0.08, 0.03, 'stone_lt', 0.004)
    # the entrance: the corner is filled with a low diagonal stone chamfer; a big arched double door sits in its face
    hs = 0.36
    top = LAND + 0.6
    F.rbox((CX, CY, G + LAND + (top - LAND) / 2), (2 * hs, 2 * hs, top - LAND), (0, 0, math.pi / 4), M['stone'], bevel=0.004)
    F.rbox((CX, CY, G + LAND + 0.03), (2 * hs + 0.06, 2 * hs + 0.06, 0.06), (0, 0, math.pi / 4), M['stone_dk'], bevel=0.004)
    F.rbox((CX, CY, G + top + 0.015), (2 * hs + 0.06, 2 * hs + 0.06, 0.04), (0, 0, math.pi / 4), M['stone_dk'], bevel=0.004)
    d2 = Diag(CX + hs * math.sqrt(0.5), CY - hs * math.sqrt(0.5))
    d2.arch_door(LAND, 0.34, 0.5)
    for s_ in (-1, 1):
        x, y, _ = d2.pos(s_ * 0.31, 0.02, 0)
        F.ellipsoid(x, y, G + LAND + 0.4, 0.03, 0.03, 0.04, M['lamp'], seg=8, rings=6)
    # the guild sign: a big heater shield on a stone ledge above the door, flush with the corner walls.
    # Its panel is the spot for the guild's crest (the game paints the real crest over it, see guild_crest.dart).
    zl = G + top + 0.035
    d2.rb(0, 0.06, zl + 0.015, 0.40, 0.12, 0.03, 'stone_dk', 0.003)
    zs = zl + 0.03
    Hs, n = 0.64, 26
    Ws = 0.40
    dz = Hs / n
    for j in range(n):
        zc_ = (j + 0.5) * dz
        frac = min(1.0, zc_ / (0.45 * Hs))
        wj = max(0.04, Ws * frac ** 0.6)
        d2.rb(0, 0.045, zs + zc_, wj + 0.05, 0.04, dz + 0.001, 'timber')
        d2.rb(0, 0.063, zs + zc_, wj + 0.015, 0.03, dz + 0.001, 'gold')
        d2.rb(0, 0.075, zs + zc_, max(0.02, wj - 0.025), 0.03, dz + 0.001, 'banner' if SIGN_CREST else 'plaster')
    if SIGN_CREST:                                  # placeholder emblem: a gold sword
        zm = zs + Hs * 0.6
        d2.rb(0, 0.095, zm, 0.036, 0.02, 0.30, 'gold')
        d2.rb(0, 0.095, zm + 0.06, 0.16, 0.02, 0.034, 'gold')
        d2.rb(0, 0.095, zm - 0.17, 0.06, 0.02, 0.04, 'gold')


def portal(face, fixed, a, zb, w, h):
    """A stone arch with a double plank door, iron straps, a keystone and a threshold, in a wall face."""
    w = max(6, round(w / V / 2)) * 2 * V
    a = round(a / V) * V
    h = round(h / V) * V
    hr = h - w / 2
    z0 = G + zb
    rows = arch_rows(w, hr, steps=5)
    for hw, zo, dz in rows:
        F.rbox(F.P(face, fixed, a, z0 + zo + dz / 2, 0.6 * V), F.D(face, 2 * hw, 1.2 * V, dz), (0, 0, 0), M['planks'], bevel=0)
        for s in (-1, 1):
            F.rbox(F.P(face, fixed, a + s * (hw + 2.5 * V), z0 + zo + dz / 2, 1.2 * V), F.D(face, 5 * V, 2.4 * V, dz),
                   (0, 0, 0), M['stone_lt'], bevel=0)
    F.rbox(F.P(face, fixed, a, z0 + h + 2 * V, 1.2 * V), F.D(face, 2 * (rows[-1][0] + 5 * V), 2.4 * V, 4 * V), (0, 0, 0), M['stone_lt'], bevel=0)
    F.rbox(F.P(face, fixed, a, z0 + h + 5 * V, 1.5 * V), F.D(face, 6 * V, 3 * V, 4 * V), (0, 0, 0), M['stone'], bevel=0)     # keystone
    F.rbox(F.P(face, fixed, a, z0 + 0.5 * hr, 1.0 * V + 0.5 * V), F.D(face, 2 * V, 2 * V, hr), (0, 0, 0), M['timber'], bevel=0)
    for fz in (0.22, 0.7):
        F.rbox(F.P(face, fixed, a, z0 + hr * fz, 1.8 * V), F.D(face, w, 1.2 * V, 2 * V), (0, 0, 0), M['iron'], bevel=0)
    for s in (-1, 1):
        c = F.P(face, fixed, a + s * w * 0.22, z0 + hr * 0.5, 2.4 * V)
        F.ellipsoid(c.x, c.y, c.z, 0.013, 0.013, 0.013, M['iron'], seg=8, rings=6)
    F.rbox(F.P(face, fixed, a, z0 - 0.006, 0.07), F.D(face, w + 0.2, 0.14, 0.04), (0, 0, 0), M['stone'])      # the threshold



# ── the tower ────────────────────────────────────────────────────────────────────────────
def tower():
    x0, x1, y0, y1 = g(TX0), g(TX1), g(TY0), g(TY1)
    bx(x0 - 0.03, x1 - 0.12, y0 - 0.1, y1 + 0.03, 0, 0.1, 'stone_dk')       # plinth, joined to both wings' plinths
    bx(x0 - 0.03, x1, y0 + 0.12, y1 + 0.03, 0, 0.1, 'stone_dk')
    bx(x0, x1 - 0.15, y0 - 0.05, y1, 0.1, EAVE, 'stone')              # closes the gap to the west wing
    bx(x0, x1, y0 + 0.15, y1, 0.1, EAVE, 'stone')                      # and to the north wing (the inner corner itself stays free)
    bx(x0, x1, y0, y1, EAVE, TZ - 0.12, 'stone')
    # quoins up ALL four corner edges, alternating long / short (review 2026-12-23)
    for cx, cy, dx, dy in ((x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1), (x0, y0, 1, 1)):
        z, j = EAVE, 0
        while z < TZ - 0.2:
            lx, ly = (0.16, 0.09) if j % 2 == 0 else (0.09, 0.16)
            bx(min(cx - dx * 0.012, cx + dx * lx), max(cx - dx * 0.012, cx + dx * lx),
               min(cy - dy * 0.012, cy), max(cy - dy * 0.012, cy), z, z + 0.095, 'stone_lt', 0.004)
            bx(min(cx - dx * 0.012, cx), max(cx - dx * 0.012, cx),
               min(cy, cy + dy * ly), max(cy, cy + dy * ly), z, z + 0.095, 'stone_lt', 0.004)
            z += 0.105
            j += 1
    # cornice with corbels
    bx(x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, TZ - 0.12, TZ, 'stone_dk')
    for f, fx, a0, a1 in (('s', y0, x0, x1), ('e', x1, y0, y1)):
        n = 8
        for i in range(n):
            a = a0 + (i + 0.5) * (a1 - a0) / n
            F.rbox(F.P(f, fx, a, G + TZ - 0.19, 0.03), F.D(f, 0.05, 0.06, 0.1), (0, 0, 0), M['stone_lt'], bevel=0.004)
    # slit windows (two per face) in the shaft above the wing roofs
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    for f, fx, a in (('n', y1, xm), ('w', x0, ym)):
        arch_window(f, fx, a, 0.9, 0.16, 0.42, pane='pane_glow', fr=3)
        arch_window(f, fx, a, 1.7, 0.16, 0.42, pane='pane_glow', fr=3)
    for f, fx, a in (('s', y0, xm), ('e', x1, ym), ('n', y1, xm), ('w', x0, ym)):
        for s in (-1, 1):
            arch_window(f, fx, a + s * 0.22, 2.4, 0.08, 0.22, pane='iron', fr=2, cross=False)
    # skirt roof
    cx, cy = g((x0 + x1) / 2), g((y0 + y1) / 2)
    pyramid(cx, cy, G + TZ - 0.02, 0.62, 0.26, 'roof', half_top=0.36)
    # the belfry: plaster with a timber frame, stone corner posts, two arched lit windows
    bh0 = TZ + 0.2
    bh = 0.6
    hb = g(0.31)
    bx(cx - hb - 0.03, cx + hb + 0.03, cy - hb - 0.03, cy + hb + 0.03, bh0 - 0.02, bh0 + 0.05, 'stone_dk')
    F.box(cx, cy, G + bh0 + 0.05, 2 * hb, 2 * hb, bh - 0.05, M['plaster'], bevel=0.005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx(cx + sx * hb - 2 * V, cx + sx * hb + 2 * V, cy + sy * hb - 2 * V,
               cy + sy * hb + 2 * V, bh0 + 0.05, bh0 + bh, 'stone_lt', 0.004)
    bf = cy - hb
    ef = cx + hb
    for f, fx, a in (('s', bf, cx), ('e', ef, cy), ('n', cy + hb, cx), ('w', cx - hb, cy)):
        zb = bh0 + 0.2
        arch_window(f, fx, a, zb, 0.17, 0.32, pane='pane_glow', fr=2)
    bx(cx - hb - 0.05, cx + hb + 0.05, cy - hb - 0.05, cy + hb + 0.05, bh0 + bh, bh0 + bh + 0.05, 'stone_dk')
    # the pointed roof, ring and finial
    rz = bh0 + bh + 0.05
    pyramid(cx, cy, G + rz - 0.02, 0.5, 0.76, 'roof', half_top=0.012)
    F.beam((cx, cy, G + rz + 0.68), (cx, cy, G + rz + 1.25), 0.015, M['iron'], bevel=0)
    F.ellipsoid(cx, cy, G + rz + 1.27, 0.022, 0.022, 0.028, M['gold'], seg=8, rings=6)
    F.ellipsoid(cx, cy, G + rz + 0.9, 0.026, 0.026, 0.018, M['gold'], seg=8, rings=6)
    guild_flag(cx, cy, G + rz + 1.22, 0.6, 0.34)


# ── the court ────────────────────────────────────────────────────────────────────────────
def paving():
    rnd = random.Random(5)
    step = 0.3
    nx, ny = 12, 12
    x0, y0 = -1.4, -2.3
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 + (i + 0.5) * step, y0 + (j + 0.5) * step
            if cy > 1.4 or cx > 2.3:
                continue
            mat = 'pave' if (i + j) % 2 == 0 else 'pave2'
            if rnd.random() < 0.15:
                mat = 'stone_lt'
            F.box(cx, cy, G, step - 0.006, step - 0.006, 0.02, M[mat], bevel=0.002)


def fountain(x, y):
    F.cyl(x, y, G, 0.46, 0.46, 0.05, M['stone_dk'], seg=20)
    F.cyl(x, y, G + 0.05, 0.42, 0.42, 0.15, M['stone'], seg=20)
    for k in range(24):
        a = k * math.pi / 12
        F.rbox((x + math.cos(a) * 0.435, y + math.sin(a) * 0.435, G + 0.225), (0.07, 0.125, 0.05), (0, 0, a), M["stone_lt"], bevel=0.004)
    F.cyl(x, y, G + 0.2, 0.4, 0.4, 0.03, M['water'], seg=20)
    FK.ripple_water(M, 'round', f'gfbasin{x:+.1f}', x, y, G + 0.233, 0.4, 0.4, seed=21, n=14, period=18.0)
    F.cyl(x, y, G + 0.2, 0.1, 0.07, 0.30, M['stone'], seg=12)
    F.cyl(x, y, G + 0.46, 0.16, 0.25, 0.06, M['stone_lt'], seg=16)
    F.cyl(x, y, G + 0.52, 0.22, 0.22, 0.026, M['water'], seg=16)
    FK.ripple_water(M, 'round', f'gfbowl{x:+.1f}', x, y, G + 0.548, 0.22, 0.22, seed=22, n=7, period=14.0)
    F.cyl(x, y, G + 0.5, 0.06, 0.05, 0.16, M['stone'], seg=10)
    F.cyl(x, y, G + 0.64, 0.1, 0.07, 0.04, M['stone_lt'], seg=10)
    # the water (standard 2, Zwei Schalen): a jet from the upper bowl, drops spilling over its rim into the lower basin
    FK.spray(M, x, y, G + 0.55, [(0, 0, G + 0.7, 0, 0.0, 1.15, 26)] + [(0.0, 0.0, G + 0.7, a, 0.05, 1.0, 9) for a in (0.0, 1.57, 3.14, 4.71)], name='fjet', poses=10, size=0.04)
    FK.spray(M, x, y, G + 0.23, [(0.22 * math.cos(a), 0.22 * math.sin(a), G + 0.53, a, 0.09, 0.0, 6) for a in [k * math.pi / 8 for k in range(16)]], name='fspill', poses=10, size=0.036)


def horse(x, y, rot=0.0):
    """A brown horse standing, head to the south (-y) at rot = 0."""
    c, s = math.cos(rot), math.sin(rot)

    def at(dx, dy, z):
        return (x + c * dx - s * dy, y + s * dx + c * dy, G + z)
    # local: +y' = forward (south at rot=0 means we flip)
    def P(lat, fwd, z):
        return at(lat, -fwd, z)
    bp = P(0, 0, 0.2)
    F.rbox(bp, (0.1, 0.27, 0.11), (0, 0, rot), M['horse'], bevel=0.02)
    F.rbox(P(0, 0.1, 0.22), (0.095, 0.09, 0.115), (0, 0, rot), M['horse'], bevel=0.02)
    for sl in (-1, 1):
        for fw in (-0.1, 0.09):
            p = P(sl * 0.032, fw, 0.0)
            F.beam(p, (p[0], p[1], p[2] + 0.16), 0.024, M['horse'], bevel=0.002)
            F.beam((p[0], p[1], p[2]), (p[0], p[1], p[2] + 0.03), 0.028, M['mane'], bevel=0.002)
    # neck and head
    n0, n1 = P(0, 0.12, 0.25), P(0, 0.19, 0.36)
    F.beam(n0, n1, 0.05, M['horse'], bevel=0.004)
    F.rbox(P(0, 0.22, 0.375), (0.045, 0.085, 0.05), (0, 0, rot), M['horse'], bevel=0.01)
    F.rbox(P(0, 0.17, 0.4), (0.014, 0.1, 0.06), (0, 0, rot), M['mane'], bevel=0.004)
    for sl in (-1, 1):
        p = P(sl * 0.016, 0.19, 0.42)
        F.beam(p, (p[0], p[1], p[2] + 0.03), 0.014, M['horse'], bevel=0)
    # tail
    F.beam(P(0, -0.13, 0.24), P(0, -0.15, 0.12), 0.028, M['mane'], bevel=0.003)
    # harness
    F.rbox(P(0, 0.03, 0.2), (0.108, 0.03, 0.12), (0, 0, rot), M['iron'], bevel=0.003)


def carriage(x, y):
    """A black closed carriage seen from the court: body, domed roof, box seat, four wheels."""
    F.rbox((x, y, G + 0.17), (0.2, 0.36, 0.17), (0, 0, 0), M['coach'], bevel=0.01)
    F.rbox((x, y, G + 0.3), (0.215, 0.38, 0.025), (0, 0, 0), M['coach'], bevel=0.01)
    F.rbox((x, y, G + 0.325), (0.17, 0.34, 0.03), (0, 0, 0), M['coach'], bevel=0.01)
    F.rbox((x, y - 0.205, G + 0.2), (0.17, 0.05, 0.1), (0, 0, 0), M['timber'], bevel=0.005)      # the box seat (front, south)
    F.rbox((x, y - 0.205, G + 0.26), (0.19, 0.06, 0.02), (0, 0, 0), M['wood_pl'], bevel=0.004)
    for sx in (-1, 1):
        F.rbox((x + sx * 0.1, y, G + 0.19), (0.012, 0.14, 0.1), (0, 0, 0), M['pane_glow'], bevel=0)   # side window
        F.rbox((x + sx * 0.105, y + 0.12, G + 0.19), (0.012, 0.07, 0.1), (0, 0, 0), M['timber'], bevel=0)
        for sy, r in ((-0.1, 0.055), (0.11, 0.075)):
            disc(x + sx * 0.125, y + sy, G + r, r, 0.02, 'x', 'timber')
            disc(x + sx * 0.136, y + sy, G + r, r * 0.35, 0.016, 'x', 'iron')
            disc(x + sx * 0.133, y + sy, G + r, r, 0.006, 'x', 'iron')
    F.beam((x - 0.125, y - 0.1, G + 0.055), (x + 0.125, y - 0.1, G + 0.055), 0.014, M['iron'], bevel=0)
    F.beam((x - 0.125, y + 0.11, G + 0.075), (x + 0.125, y + 0.11, G + 0.075), 0.014, M['iron'], bevel=0)
    for sx in (-1, 1):
        F.beam((x + sx * 0.09, y - 0.215, G + 0.3), (x + sx * 0.09, y - 0.215, G + 0.36), 0.012, M['iron'], bevel=0)
        F.ellipsoid(x + sx * 0.09, y - 0.215, G + 0.37, 0.017, 0.017, 0.02, M['lamp'], seg=8, rings=6)


def banner_pole(x, y, mat='banner'):
    """A tall pole with a cross arm and a hanging purple banner with a gold crest."""
    F.beam((x, y, G), (x, y, G + 0.92), 0.022, M['timber'])
    F.ellipsoid(x, y, G + 0.95, 0.026, 0.026, 0.03, M['gold'], seg=8, rings=6)
    F.beam((x, y, G + 0.86), (x + 0.17, y, G + 0.86), 0.014, M['timber'], bevel=0)
    with F.anim(f'banner{x:+.2f}{y:+.2f}', 'sway', pivot=(x + 0.04, y, G + 0.85), amp=0.35, period=2.2):
        F.rbox((x + 0.1, y, G + 0.62), (0.15, 0.012, 0.46), (0, 0, 0), M[mat], bevel=0)
        F.rbox((x + 0.1, y - 0.011, G + 0.62), (0.07, 0.012, 0.07), (0, 0, 0.785), M['gold'], bevel=0)
        F.rbox((x + 0.1, y - 0.011, G + 0.4), (0.15, 0.012, 0.02), (0, 0, 0), M['gold'], bevel=0)


def planter(x0, x1, y0, y1, cols):
    bxx = (x0 + x1) / 2
    byy = (y0 + y1) / 2
    F.box(bxx, byy, G, x1 - x0, y1 - y0, 0.045, M['wood_pl'], bevel=0.003)
    F.box(bxx, byy, G + 0.045, x1 - x0 - 0.03, y1 - y0 - 0.03, 0.012, M['soil'], bevel=0)
    F.flower_patch(M, bxx, byy, max(10, int(10 + 300 * (x1 - x0) * (y1 - y0))), cols, int(abs(x0 * 17 + y0 * 31)) % 50, rx=max(0.04, (x1 - x0) / 2 - 0.02), ry=max(0.03, (y1 - y0) / 2 - 0.02))


def cypress(x, y):
    for r, z, h in ((0.1, 0.0, 0.22), (0.085, 0.16, 0.2), (0.065, 0.32, 0.18), (0.04, 0.46, 0.14)):
        F.ellipsoid(x, y, G + z + h / 2, r, r, h * 0.62, M['cypress'], seg=10, rings=8)
    F.beam((x, y, G), (x, y, G + 0.06), 0.03, M['timber'], bevel=0)


# ── the hedge on the plot border from turret to turret, with an arched gate per street entrance ─
HEDGE_LINE = 2.425        # centre line: the 0.15 thick hedge ends exactly on the plot border (|2.5|)
HEDGE_H = 0.30
HEDGE_COLS = ['hedge', 'hedge_lt', 'hedge_lt', 'hedge']
HEDGE_FLOWERS = ['fl_white', 'fl_pink', 'fl_yel', 'fl_white']


def hbox(axis, fixed, a0, a1, z0, z1, th, bevel=0.012, leaves=True, core='hedge'):
    """A hedge block (dark core) covered with leaf clumps on both faces and on top."""
    if a1 - a0 < 0.004 or z1 - z0 < 0.004:
        return
    if axis == 'x':
        F.box((a0 + a1) / 2, fixed, G + z0, a1 - a0, th, z1 - z0, M[core], bevel=bevel)
    else:
        F.box(fixed, (a0 + a1) / 2, G + z0, th, a1 - a0, z1 - z0, M[core], bevel=bevel)
    if not leaves:
        return
    rng = random.Random(int(abs(fixed) * 1000 + a0 * 313 + z0 * 77) % 100000)

    def clump(a, z, n_off, s):
        p = (a, fixed + n_off) if axis == 'x' else (fixed + n_off, a)
        dims = (s * rng.uniform(0.9, 1.3), s, s * 0.9) if axis == 'x' else (s, s * rng.uniform(0.9, 1.3), s * 0.9)
        F.rbox((p[0], p[1], G + z), dims, (rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(0, 3.1)),
               M[rng.choice(HEDGE_COLS)], bevel=0.004)
    area = (a1 - a0) * (z1 - z0)
    for side in (-1, 1):
        for _ in range(max(2, int(area / 0.0020))):
            clump(rng.uniform(a0 + 0.01, a1 - 0.01), rng.uniform(z0 + 0.02, z1 - 0.01), side * (th / 2 + rng.uniform(-0.012, 0.012)), rng.uniform(0.045, 0.07))
    for _ in range(max(3, int((a1 - a0) * th / 0.0011))):
        clump(rng.uniform(a0 + 0.01, a1 - 0.01), z1 + rng.uniform(-0.01, 0.03), rng.uniform(-th / 2 + 0.01, th / 2 - 0.01), rng.uniform(0.04, 0.075))
    # a few tiny blossoms on the faces
    for _ in range(int((a1 - a0) * (z1 - z0) / 0.012)):
        side = rng.choice((-1, 1))
        a, z = rng.uniform(a0 + 0.02, a1 - 0.02), rng.uniform(z0 + 0.05, z1 - 0.01)
        off = side * (th / 2 + 0.03)
        p = (a, fixed + off) if axis == 'x' else (fixed + off, a)
        F.rbox((p[0], p[1], G + z), (0.02, 0.02, 0.02), (0, 0, rng.uniform(0, 3)), M[rng.choice(HEDGE_FLOWERS)], bevel=0)


def hedge_run(axis, fixed, a0, a1, th=0.15):
    """A clipped hedge: a leafy core; the top is covered with many small clumps (no flat slabs)."""
    hbox(axis, fixed, a0, a1, 0.0, HEDGE_H - 0.03, th)


def hedge_gate(axis, fixed, a):
    """A round-arched gate through the hedge, taller than the hedge, with topiary balls and stone feet."""
    Ro, th = 0.34, 0.2
    wo = 0.34
    rows = arch_rows(wo, 0.32, steps=5)
    top_open = rows[-1][1] + rows[-1][2]
    for hw, zo, dz in rows:
        hbox(axis, fixed, a - Ro, a - hw, zo, zo + dz, th, 0.006)
        hbox(axis, fixed, a + hw, a + Ro, zo, zo + dz, th, 0.006)
    hbox(axis, fixed, a - Ro, a + Ro, top_open, top_open + 0.13, th, 0.008)
    hbox(axis, fixed, a - Ro + 0.07, a + Ro - 0.07, top_open + 0.13, top_open + 0.2, th, 0.008)
    hbox(axis, fixed, a - 0.08, a + 0.08, top_open + 0.2, top_open + 0.24, th * 0.8, 0.008)
    for s in (-1, 1):
        hbox(axis, fixed, a + s * (wo / 2 + 0.01) - 0.045, a + s * (wo / 2 + 0.01) + 0.045, 0.0, 0.05, th + 0.03, 0.004, leaves=False)
        p = (a + s * Ro, fixed) if axis == 'x' else (fixed, a + s * Ro)                      # a topiary ball on each pier
        F.ellipsoid(p[0], p[1], G + top_open + 0.1 + 0.04, 0.055, 0.055, 0.055, M['hedge_lt'], seg=10, rings=7)
    p = (a, fixed) if axis == 'x' else (fixed, a)                                           # and a gold finial on the crown
    F.ellipsoid(p[0], p[1], G + top_open + 0.27, 0.022, 0.022, 0.026, M['gold'], seg=8, rings=6)


def hedge():
    L = HEDGE_LINE
    gate = 0.34
    # south run, from the west turret's east face to the corner, gate at x = 0
    hedge_run('x', -L, -1.0, -gate, 0.15)
    hedge_run('x', -L, gate, L + 0.075, 0.15)
    hedge_gate('x', -L + 0.025, 0.0)
    # east run, from the corner to the east turret's south face, gate at y = 0
    hedge_run('y', L, -L - 0.075, -gate, 0.15)
    hedge_run('y', L, gate, 1.0, 0.15)
    hedge_gate('y', L - 0.025, 0.0)


def court():
    hedge()
    fountain(0.5, -0.5)


    # bins/barrels by the poles
    F.barrel(M, -0.75, -1.95, r=0.07, h=0.17)
    F.barrel(M, -0.58, -2.05, r=0.06, h=0.15)
    F.crate(M, -0.7, -1.72, 0.1, 0.3)
    # planters along the south gable of the west wing and the front edge
    planter(-2.28, -1.74, -2.45, -2.31, ['fl_red', 'fl_pink'])      # all beds sit right against the stone wall
    planter(-1.38, -1.24, -1.65, -1.12, ['fl_red', 'fl_yel'])
    planter(1.12, 1.65, 1.24, 1.38, ['fl_pink', 'fl_white'])        # its mirror along the north wing
    # the east gable's mirror: beds at the foot of the north wing's east end
    planter(2.31, 2.45, 1.74, 2.28, ['fl_red', 'fl_pink'])
    F.flower_patch(M, 1.5, -1.9, 5, ['fl_yel', 'fl_red'], 5)
    F.flower_patch(M, -0.2, 1.1, 4, ['fl_white', 'fl_pink'], 6)
    F.bush(M, 1.0, 1.2, 0.13, 3, ['fl_white'])
    F.bush(M, 1.5, 1.2, 0.12, 5, ['fl_pink'])
    cypress(-2.52, -2.0)
    # the path from the south edge to the landing
    # paths: a ring round the fountain, the two street entrances (south, east) and one spur to the foot of each stair
    fx, fy, fr = 0.5, -0.5, 0.65
    ring = [(fx + fr * math.cos(k * math.pi / 12), fy + fr * math.sin(k * math.pi / 12)) for k in range(25)]
    F.cobble_path(M, ring, seed=3)
    ex, ey = F.entrance_point(W, H, "s", 2)
    F.cobble_path(M, [(ex, ey + 0.02), (ex, -0.9)], seed=4)
    F.cobble_path(M, [(-ey - 0.02, ex), (0.9, ex)], seed=5)
    def bez(p0, p1, p2, p3, n=12):
        return [tuple((1 - t) ** 3 * p0[i] + 3 * (1 - t) ** 2 * t * p1[i] + 3 * (1 - t) * t * t * p2[i] + t ** 3 * p3[i] for i in (0, 1))
                for t in (k / n for k in range(n + 1))]
    west = bez((-0.15, -0.55), (-0.5, -1.0), (-1.15, -0.95), (-1.15, -0.1), n=16)    # a curve all the way to the first step of each stair
    F.cobble_path(M, west, seed=6)
    F.cobble_path(M, [(-y, -x) for x, y in west], seed=7)


def lights():
    # lanterns at the turret and the oriel
    for m in (False, True):
        f, fx, a = mf('s', -2.3, -1.15, m)
        F.lantern(M, f, fx, a, G + 0.55)


def build():
    random.seed(17)
    T.PITCH = 44.0
    materials()
    for m in (False, True):
        wing(m)
        oriel(m)
        turret(m)
        stair_flight(m)
    corner()
    tower()
    court()
    # chimneys on the back of each wing
    F.chimney(M, 1.3, 2.0, G + 2.0, 0.5)
    F.chimney(M, -2.05, -0.9, G + 2.0, 0.5)
    return M
