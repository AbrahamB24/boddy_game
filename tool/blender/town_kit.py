"""Parts for medieval TOWN houses (2026-12-12, from the user's reference picture):
a stone ground floor, a half-timbered upper part that overhangs it, steep roofs,
St-Andrew's-cross braces, a hexagonal stair tower with a needle roof, dormers.

    wing(M, x0, x1, y0, y1, axis, doors, skip, dormers, tall, chimney) -> ridge z
    hex_tower(M, x, y, r, z0, h, cone)
    banner(M, x, y, z0, h, w)            a crest flag on a pole, only the cloth moves
    arch_door / xbrace / jetty / dormer / auto_wins

All dimensions follow docs/building_standard.md (grid-aligned timber via
fw_kit.timber_off, a window on every side from auto_wins, flower boxes and beds
from civic_kit.hall).
"""
import math
from mathutils import Vector

import fw_kit as F
import civic_kit as C
from fw_kit import G, anim

COLS = ['teal', 'red', 'mustard']
BASE_H = 0.72                     # the stone ground floor, like a full storey
PITCH = 58.0                      # steep, like the reference
DORMER_PITCH = None               # a flatter dormer roof (set per building): keeps the dormer below the ridge
DORMER_OE = None                  # the dormer roof overhang at the front (None = the kit default 0.05)


def arch_door(M, face, fixed, a, w=0.26, h=0.44, lamps=False):
    """A double plank door in a deep stone surround with a stepped arch top, iron straps
    and a ring, two stone steps, lanterns on both sides and a small tiled hood on
    corbels - the house's face, so it has to look looked-after."""
    P, D = F.P, F.D
    # surround: jambs, a stepped arch, a keystone
    for s in (-1, 1):
        F.rbox(P(face, fixed, a + s * (w / 2 + 0.035), G + h / 2, 0.022), D(face, 0.07, 0.05, h + 0.02), (0, 0, 0), M['stone_dk'], bevel=0.003)
    for i, (ww, hh) in enumerate(((w + 0.14, 0.05), (w + 0.04, 0.045), (w - 0.1, 0.04))):
        F.rbox(P(face, fixed, a, G + h + 0.02 + i * 0.045 - (0.0 if i else 0.0), 0.022 + 0.004 * i), D(face, ww, 0.05, hh), (0, 0, 0), M['stone_dk'], bevel=0.003)
    F.rbox(P(face, fixed, a, G + h + 0.08, 0.04), D(face, 0.07, 0.05, 0.09), (0, 0, 0), M['stone'], bevel=0.003)
    # double leaf, dark wood with battens
    for s in (-1, 1):
        F.rbox(P(face, fixed, a + s * (w / 4 + 0.003), G + h / 2, 0.034), D(face, w / 2 - 0.006, 0.03, h), (0, 0, 0), M['planks'], bevel=0.003)
    F.rbox(P(face, fixed, a, G + h / 2, 0.052), D(face, 0.02, 0.02, h), (0, 0, 0), M['timber'], bevel=0)
    for z in (0.28, 0.72):
        F.rbox(P(face, fixed, a, G + h * z, 0.056), D(face, w - 0.03, 0.02, 0.022), (0, 0, 0), M['iron'], bevel=0)
    # steps
    F.rbox(P(face, fixed, a, G + 0.015, 0.07), D(face, w + 0.2, 0.14, 0.03), (0, 0, 0), M['stone'], bevel=0.004)
    F.rbox(P(face, fixed, a, G + 0.015, 0.15), D(face, w + 0.32, 0.10, 0.03), (0, 0, 0), M['stone'], bevel=0.004)
    if lamps:                             # a lantern each side (user 2026-12-23)
        for s in (-1, 1):
            F.wall_lamp(M, face, fixed, a + s * (w / 2 + 0.15), G + h * 0.9)



def xbrace(M, face, fixed, a0, a1, z0, z1, t=0.04):
    """A St Andrew's cross in a panel; both beams on the grid-aligned outer plane."""
    off, _ = F.timber_off(face, fixed, t)
    for (p, q) in (((a0, z0), (a1, z1)), ((a0, z1), (a1, z0))):
        F.beam(F.P(face, fixed, p[0], p[1], off), F.P(face, fixed, q[0], q[1], off), t, M['timber'])


def auto_wins(x0, x1, y0, y1, skip=(), step=0.62, snap=False):
    """A window on every side, evenly spaced, two floors. `skip` = (face, a, half-width)
    places where something stands (a tower, another wing)."""
    w, wu, k = [], [], 0
    for face, (a0, a1) in (('s', (x0, x1)), ('n', (x0, x1)), ('e', (y0, y1)), ('w', (y0, y1))):
        n = max(1, int((a1 - a0 - 0.3) / step))
        for i in range(n):
            a = a0 + (a1 - a0) * (i + 0.5) / n
            if snap:                       # centre the window between two timber posts
                nb = max(2, round((a1 - a0) / 0.3))
                sp = (a1 - a0) / nb
                a = a0 + (min(nb - 1, max(0, int((a - a0) / sp))) + 0.5) * sp
            if any(f == face and abs(a - s) < hw for f, s, hw in skip):
                continue
            w.append((face, a, COLS[k % 3], k % 2 == 0))
            k += 1
            wu.append((face, a, COLS[(k + 1) % 3], k % 3 == 0))
    return w, wu


def jetty(M, x0, x1, y0, y1, z, out=0.1, step=0.14, skip_e=(), skip_s=(), skip_w=()):
    """A timber sill and joist ends under the overhanging upper storey (south and east,
    the sides the camera sees, and the other two as well so it can turn)."""
    F.box((x0 + x1) / 2, (y0 + y1) / 2, z - 0.05, x1 - x0 + 0.02, y1 - y0 + 0.02, 0.05, M['timber'], bevel=0.004)
    n = max(2, round((x1 - x0) / step))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        if not any(a <= x <= b for a, b in skip_s):
            F.rbox((x, y0 - out / 2 + 0.01, z - 0.07), (0.04, out + 0.02, 0.05), (0, 0, 0), M['timber'], bevel=0.003)
        F.rbox((x, y1 + out / 2 - 0.01, z - 0.07), (0.04, out + 0.02, 0.05), (0, 0, 0), M['timber'], bevel=0.003)
    m = max(2, round((y1 - y0) / step))
    for i in range(m + 1):
        y = y0 + (y1 - y0) * i / m
        if not any(a <= y <= b for a, b in skip_e):
            F.rbox((x1 + out / 2 - 0.01, y, z - 0.07), (out + 0.02, 0.04, 0.05), (0, 0, 0), M['timber'], bevel=0.003)
        if not any(a <= y <= b for a, b in skip_w):
            F.rbox((x0 - out / 2 + 0.01, y, z - 0.07), (out + 0.02, 0.04, 0.05), (0, 0, 0), M['timber'], bevel=0.003)


def dormer(M, x, y, z, face='s', w=0.38, hgt=0.4, depth=0.32, oe=0.10, oh=0.09, back=0.0, pitch=None, main_pitch=None, reach=None):
    """A dormer built like a tiny house (user 2026-12-12: the small bays must be worked
    out): plaster front with a timber frame and a real window with shutters, a gable
    triangle with its king post, a tiled gable roof of its own, side cheeks. (x, y) =
    where the dormer meets the roof slope, z = the bottom of its FRONT wall, which
    stands `depth` out from the slope on the side `face` (s, n, e, w)."""
    if pitch is None:
        pitch = DORMER_PITCH
    if DORMER_OE is not None and oe == 0.10:
        oe = DORMER_OE
    # the dormer roof must run so far back that it MERGES into the main roof (user 2026-12-18,
    # for ALL dormers): its ridge is reached by the main slope after (hgt + rise) / tan(main pitch)
    mp = math.radians(main_pitch if main_pitch else PITCH)
    rise_d = (w / 2) * math.tan(math.radians(pitch if pitch else F.PITCH))
    back = max(back, (hgt + rise_d) / math.tan(mp) + 0.06 - (depth + 0.1))
    if reach is not None:                      # never past the main ridge axis: it must not come out the far side
        back = min(back, reach - 0.04 - (depth + 0.1))
    sg = {'s': -1, 'n': 1, 'e': 1, 'w': -1}[face]
    ns_ = face in 'sn'
    if ns_:
        fixed = y + sg * depth
        a, a0, a1 = x, x - w / 2, x + w / 2
        cx, cy, ln, sp = x, y + sg * (depth - 0.08) / 2 - sg * 0.04, depth + 0.1, w
        cy -= sg * back / 2; ln += back          # the roof runs on up into the main roof
        if oe > 0.05:                            # a deep front overhang must not poke out behind: trim the back end
            tr = oe - 0.05; cy += sg * tr / 2; ln -= tr
        F.box(cx, (y + fixed) / 2 - sg * 0.04, z - 0.1, w, depth + 0.08, hgt + 0.1, M['plaster'], bevel=0.005)
    else:
        fixed = x + sg * depth
        a, a0, a1 = y, y - w / 2, y + w / 2
        cx, cy, ln, sp = x + sg * (depth - 0.08) / 2 - sg * 0.04, y, depth + 0.1, w
        cx -= sg * back / 2; ln += back          # the roof runs on up into the main roof
        if oe > 0.05:
            tr = oe - 0.05; cx += sg * tr / 2; ln -= tr
        F.box((x + fixed) / 2 - sg * 0.04, cy, z - 0.1, depth + 0.08, w, hgt + 0.1, M['plaster'], bevel=0.005)
    wd = F.DIM['window_small']
    ww = F.window_w(wd[0])
    F.wall_frame(M, face, fixed, a0, a1, z + 0.01, z + hgt, 2, holes=[(a, wd[0])] if ww < w else [])
    F.window(M, face, fixed, a, z + hgt * 0.52, *wd, 'teal', True)
    pk = {} if pitch is None else {'pitch': pitch}
    F.gable_wall(M, face, fixed, a0, a1, z + hgt, **pk)
    F.gable_roof(M, cx, cy, z + hgt, ln, sp, 'y' if ns_ else 'x', M['roof'], oh=oh, oe=oe, **pk)



def banner(M, x, y, z0, h, w=0.3, mat='banner'):
    """A crest flag on a pole; the pole is still, only the cloth waves (two bands)."""
    F.beam((x, y, z0), (x, y, z0 + h), 0.016, M['timber'])
    F.ellipsoid(x, y, z0 + h + 0.015, 0.02, 0.02, 0.025, M['gold'])
    import flag_fountain_kit as FK
    FK.wave_flag(M, f'banner_{x:.2f}_{y:.2f}', x, y, z0 + h - 0.02, L=0.46, h=0.28, mat=mat)



def tower_window(M, x, y, ang, dist, z, w=0.16, h=0.30):
    """A window on a slanted hexagon face. The face is 30 degrees off the voxel grid, so the
    pane edge is a staircase: the pane sits BEHIND a bold dark frame (four bars + a cross, all
    proud of it) that covers every ragged edge (user 2026-12-18: tower windows were not clean)."""
    ca, sa = math.cos(ang), math.sin(ang)
    rot = (0, 0, ang + math.pi / 2)
    tg = (-sa, ca)                                       # along the face

    def at(d, u=0.0, dz=0.0):
        return (x + ca * (dist + d) + tg[0] * u, y + sa * (dist + d) + tg[1] * u, z + dz)
    F.rbox(at(0.012), (w + 0.12, 0.05, h + 0.12), rot, M['timber'], bevel=0.002)       # dark backing
    F.rbox(at(0.040), (w, 0.04, h), rot, M['pane_glow'], bevel=0)                   # the lit pane
    b = 0.05
    for sgn in (-1, 1):
        F.rbox(at(0.062, sgn * (w / 2 + b / 2 - 0.02)), (b, 0.045, h + 0.08), rot, M['timber'], bevel=0)
        F.rbox(at(0.062, 0.0, sgn * (h / 2 + b / 2 - 0.02)), (w + 0.08, 0.045, b), rot, M['timber'], bevel=0)
    F.rbox(at(0.062), (0.04, 0.045, h), rot, M['timber'], bevel=0)                  # cross, upright
    F.rbox(at(0.062), (w, 0.045, 0.04), rot, M['timber'], bevel=0)                  # cross, bar
    F.rbox(at(0.07, 0.0, -h / 2 - 0.075), (w + 0.16, 0.08, 0.05), rot, M['stone'], bevel=0.002)   # sill


def hex_tower(M, x, y, r, z0, h, cone=1.0, base=BASE_H, flag=False, door=False, door_ang=-math.pi / 2, inside=()):
    """A hexagonal stair tower: a stone foot with a door (and a few steps up to it), a
    plaster upper part with corner posts, rings and framed windows on every face, a
    needle roof with a spire. NO X braces (user 2026-12-12). z0 = ground."""
    h, cone = h + 0.3, cone * 1.6
    F.cyl(x, y, z0, r + 0.03, r + 0.03, base, M['stone'], seg=6)
    F.cyl(x, y, z0 + base, r + 0.07, r + 0.07, 0.05, M['timber'], seg=6)
    F.cyl(x, y, z0 + base + 0.05, r, r, h - base - 0.05, M['plaster'], seg=6)
    zl, zh = z0 + base + 0.06, z0 + h
    zm = (zl + zh) / 2
    rv = r + 0.03                                       # beams stand proud of the plaster faces
    verts = [(x + rv * math.cos(math.pi / 3 * k), y + rv * math.sin(math.pi / 3 * k)) for k in range(6)]
    for (vx, vy) in verts:
        F.beam((vx, vy, zl), (vx, vy, zh), 0.06, M['timber'])
    for k in range(6):
        (ax, ay), (bx, by) = verts[k], verts[(k + 1) % 6]
        for z in (zl + 0.02, zm, zh - 0.03):
            F.beam((ax, ay, z), (bx, by, z), 0.05, M['timber'])
        ang = math.pi / 3 * (k + 0.5)
        px, py = x + math.cos(ang) * (r * 0.87 + 0.08), y + math.sin(ang) * (r * 0.87 + 0.08)
        if any(a0 - 0.02 < px < a1 + 0.02 and b0 - 0.02 < py < b1 + 0.02 for a0, a1, b0, b1 in inside):
            continue                                    # this face is inside a wing: no windows
        for zc in (zl + (zm - zl) * 0.5, zm + (zh - zm) * 0.5):
            if k in (1, 4):                                 # faces square to the grid: a real window
                fc = 'n' if k == 1 else 's'
                F.window(M, fc, y + (1 if k == 1 else -1) * (r + 0.03) * 0.866 * 0.97, x, zc, *F.DIM['window_small'], 'teal', True)
            else:
                tower_window(M, x, y, ang, r * 0.87, zc)
    # the foot: slits on every face but the door's, and the door with its stoop
    for k in range(6):
        ang = math.pi / 3 * (k + 0.5)
        if door and abs(math.atan2(math.sin(ang - door_ang), math.cos(ang - door_ang))) < 0.2:
            continue
        ca, sa = math.cos(ang), math.sin(ang)
        d = (r + 0.03) * 0.866 + 0.012
        F.rbox((x + ca * d, y + sa * d, z0 + base * 0.55), (0.06, 0.03, 0.15), (0, 0, ang + math.pi / 2),
               M['iron'], bevel=0)
    if door:
        ca, sa = math.cos(door_ang), math.sin(door_ang)
        d = (r + 0.03) * 0.866
        rot = (0, 0, door_ang + math.pi / 2)
        lift = 0.12                                     # the door sits on a landing
        F.rbox((x + ca * (d + 0.01), y + sa * (d + 0.01), z0 + lift + 0.23), (0.3, 0.03, 0.46), rot, M['stone_dk'], bevel=0.003)
        F.rbox((x + ca * (d + 0.03), y + sa * (d + 0.03), z0 + lift + 0.21), (0.24, 0.03, 0.42), rot, M['planks'], bevel=0.004)
        for fz in (0.3, 0.72):
            F.rbox((x + ca * (d + 0.05), y + sa * (d + 0.05), z0 + lift + 0.42 * fz), (0.24, 0.02, 0.03), rot, M['iron'], bevel=0)
        for i, (dd, hh, ww) in enumerate(((0.07, 0.12, 0.40), (0.15, 0.08, 0.36), (0.22, 0.04, 0.32))):
            F.rbox((x + ca * (d + dd), y + sa * (d + dd), z0 + hh / 2), (ww, 0.08, hh), rot, M['stone'], bevel=0.004)
    F.cyl(x, y, zh, r * 1.3, 0.02, cone, M['roof'], seg=6, uv=True)
    F.cyl(x, y, zh + cone - 0.02, 0.012, 0.006, 0.28, M['iron'], seg=6)
    if flag:
        banner(M, x, y, zh + cone + 0.1, 0.3)
    else:
        F.ellipsoid(x, y, zh + cone + 0.28, 0.02, 0.02, 0.025, M['gold'])
    return zh + cone


def stone_window(M, face, fixed, a, zc):
    """A small cellar/ground-floor window that belongs to a stone wall: a deep dark stone
    surround (jambs, a heavy lintel, a sill), a lit pane behind one iron bar - all in whole
    voxels."""
    V = F.VOX
    pw, ph = 4 * V, 7 * V                                   # the opening
    f = 2 * V                                               # the surround
    a = round(a / V) * V
    zc = G + round((zc - G) / V) * V
    def part(u, v, w, h, mat, d=1.0, t=2.0):
        F.rbox(F.P(face, fixed, a + u, zc + v, d * V), F.D(face, w, t * V, h), (0, 0, 0), M[mat], bevel=0)
    part(0, 0, pw, ph, 'pane_glow', 0.7, 1.4)
    part(-(pw + f) / 2, V / 2, f, ph + V, 'stone_dk')
    part((pw + f) / 2, V / 2, f, ph + V, 'stone_dk')
    part(0, (ph + f) / 2 + V / 2, pw + 4 * f, f + 2 * V, 'stone_dk', 1.1, 3.0)    # lintel: deeper, wider than the jambs, sits on both (user review)
    part(0, -(ph + f) / 2, pw + 3 * f, f, 'stone_dk', 1.4, 2.8)           # sill, juts out
    part(0, 0, 2 * V, ph, 'iron', 1.1, 2.2)


def cellar_bulkhead(M, x, y, face='s', w=0.42):
    """A cellar entrance from outside, against the wall (y = its middle; the wall is on
    the +y side): stone cheeks that fall in steps with the slope, a pair of sloped plank
    doors lying on them, a stone step in front. Nothing floats: everything rests on a
    cheek or on the ground."""
    V = F.VOX
    n = 5
    ln = 0.40
    for s in (-1, 1):
        for i in range(n):                                  # stepped wedge, tall at the wall
            hh = 0.26 * (n - i) / n
            F.box(x + s * (w / 2 + 0.04), y + ln / 2 - (i + 0.5) * ln / n, G, 0.08, ln / n + 0.002, hh, M['stone'], bevel=0.003)
    for i in range(n):                                      # closed underbody: no gap, no view through to the grass
        hh = 0.26 * (n - i) / n - 0.03
        F.box(x, y + ln / 2 - (i + 0.5) * ln / n, G, w + 0.02, ln / n + 0.002, max(hh, 0.03), M['stone_dk'], bevel=0.002)
    ang = math.atan2(0.26 - 0.05, ln)
    sl = math.hypot(0.21, ln)
    for s in (-1, 1):                                       # two door leaves with a gap
        F.rbox((x + s * (w / 4 + 0.005), y, G + 0.165), (w / 2 - 0.01, sl, 0.035), (ang, 0, 0), M['planks'], bevel=0.003)
        for fx in (-0.34, 0.0, 0.34):                       # battens across the boards, well visible
            F.rbox((x + s * (w / 4 + 0.005), y + fx * ln, G + 0.165 + 0.03 + 0.34 * 0 + fx * ln * 0.0 + (fx * ln) * math.tan(ang)), (w / 2 + 0.01, 0.05, 0.03), (ang, 0, 0), M['timber'], bevel=0.002)
    F.box(x, y - ln / 2 - 0.05, G, w + 0.16, 0.1, 0.04, M['stone'], bevel=0.003)


def wing(M, x0, x1, y0, y1, axis='y', doors=(), skip=(), dormers=(), tall=1.5, x_panels=(), over=(), stone_skip=(), extra_holes=(), skip_up=(), passage=None, passage_y=None, oh=0.14, oe=0.14, win_dz=None, wstep=0.62, jstep=0.14, base_only=False, jskip_e=(), jskip_s=(), dormer_drop=0.0, dormer_back=0.0, dormer_oe=0.05, dormer_oh=0.05, jskip_w=(), snap_wins=False, dormer_h=0.4, plinth_pad=0.04, wins_custom=None, stone_wins=None, gable_windows=True, beds=True, braces=True, door_lamps=False):
    """Stone ground floor (inset by the jetty), the overhanging timber upper part with a
    steep roof, a window on every side, attic windows (gable windows + dormers on every
    slope). Returns the ridge height.
    dormers = [(a, 's'|'n'|'e'|'w')]; a runs along the wall that carries the slope."""
    inset = 0.1
    x0, x1, y0, y1 = (F.on_grid(v) for v in (x0, x1, y0, y1))
    bx0, bx1, by0, by1 = x0 + inset, x1 - inset, y0 + inset, y1 - inset
    F.box((bx0 + bx1) / 2, (by0 + by1) / 2, G, bx1 - bx0 + plinth_pad, by1 - by0 + plinth_pad, 0.08, M['stone_dk'], bevel=0.01)
    if passage is None and passage_y is not None:
        # a round-arched passage along y (through the south and north wall): (centre x, width, height)
        pc, pw, ph = passage_y
        xa, xb, ym_ = pc - pw / 2, pc + pw / 2, (by0 + by1) / 2
        F.box((bx0 + xa) / 2, ym_, G + 0.08, xa - bx0, by1 - by0, BASE_H - 0.08, M['stone'], bevel=0.01)
        F.box((xb + bx1) / 2, ym_, G + 0.08, bx1 - xb, by1 - by0, BASE_H - 0.08, M['stone'], bevel=0.01)
        F.box(pc, ym_, G + ph, pw, by1 - by0, BASE_H - ph, M['stone'], bevel=0.008)
        for st in range(4):
            sd = 0.035 * (st + 1)
            for sg in (-1, 1):
                F.box(pc + sg * (pw / 2 - sd / 2), ym_, G + ph - 0.24 + 0.06 * st, sd, by1 - by0, 0.06, M['stone'], bevel=0.004)
    elif passage is None:
        F.box((bx0 + bx1) / 2, (by0 + by1) / 2, G + 0.08, bx1 - bx0, by1 - by0, BASE_H - 0.08, M["stone"], bevel=0.01)
    else:
        # a round-arched passage through the stone ground floor, along x: (centre y, width, height)
        pc, pw, ph = passage
        ya, yb, xm_ = pc - pw / 2, pc + pw / 2, (bx0 + bx1) / 2
        F.box(xm_, (by0 + ya) / 2, G + 0.08, bx1 - bx0, ya - by0, BASE_H - 0.08, M["stone"], bevel=0.01)
        F.box(xm_, (yb + by1) / 2, G + 0.08, bx1 - bx0, by1 - yb, BASE_H - 0.08, M["stone"], bevel=0.01)
        F.box(xm_, pc, G + ph, bx1 - bx0, pw, BASE_H - ph, M["stone"], bevel=0.008)
        for st in range(4):
            sd = 0.035 * (st + 1)
            for sg in (-1, 1):
                F.box(xm_, pc + sg * (pw / 2 - sd / 2), G + ph - 0.24 + 0.06 * st, bx1 - bx0, sd, 0.06, M["stone"], bevel=0.004)
    for (face, a, w, h) in doors:
        arch_door(M, face, {'s': by0, 'n': by1, 'e': bx1, 'w': bx0}[face], a, w, h, lamps=door_lamps)
    for face, fixed, a0, a1 in (('s', by0, bx0, bx1), ('n', by1, bx0, bx1), ('e', bx1, by0, by1), ('w', bx0, by0, by1)):
        if stone_wins is not None:
            for (sf, sa) in stone_wins:
                if sf == face:
                    stone_window(M, face, fixed, sa, G + 0.36)
            continue
        n = max(1, int((a1 - a0) / 0.9))
        for i in range(n):
            a = a0 + (a1 - a0) * (i + 0.5) / n
            if any(d[0] == face and abs(d[1] - a) < 0.3 for d in doors):
                continue
            if any(f == face and abs(a - s) < hw for f, s, hw in tuple(skip) + tuple(stone_skip)):
                continue
            stone_window(M, face, fixed, a, G + 0.36)
    z0 = G + BASE_H
    if base_only:                       # a gate link: just the stone body with its passage, a flat top and a low parapet
        F.box((bx0 + bx1) / 2, (by0 + by1) / 2, z0, bx1 - bx0 + 0.04, by1 - by0 + 0.04, 0.04, M["stone_dk"], bevel=0.004)
        for (cx, cy, sx_, sy_) in (((bx0 + bx1) / 2, by0 + 0.03, bx1 - bx0 + 0.04, 0.06), ((bx0 + bx1) / 2, by1 - 0.03, bx1 - bx0 + 0.04, 0.06),
                                   (bx0 + 0.03, (by0 + by1) / 2, 0.06, by1 - by0 - 0.1), (bx1 - 0.03, (by0 + by1) / 2, 0.06, by1 - by0 - 0.1)):
            F.box(cx, cy, z0 + 0.04, sx_, sy_, 0.08, M["stone"], bevel=0.004)
        return z0 + 0.12
    jetty(M, x0, x1, y0, y1, z0, step=jstep, skip_e=jskip_e, skip_s=jskip_s, skip_w=jskip_w)
    w, wu = auto_wins(x0, x1, y0, y1, skip, step=wstep, snap=snap_wins)
    if wins_custom is not None:
        w, wu = wins_custom
    wu = [u for u in wu if not any(f == u[0] and abs(u[1] - s) < hw for f, s, hw in skip_up)]
    eave = z0 + tall
    # no stone plinth ring on the upper part: it would put stone on the timber sill
    r = C.hall(M, x0, x1, y0, y1, eave, axis=axis, mid=True, z_base=z0, pitch=PITCH,
               wins=w, wins_up=wu, doors=[], oh=oh, oe=oe, win_dz=win_dz, plinth=False, over=over, extra_holes=extra_holes, beds=beds, braces=braces)
    eave = z0 + F.on_grid(tall)
    for (face, fixed, a0, a1, zl, zh) in x_panels:
        xbrace(M, face, fixed, a0, a1, zl, zh)
    # attic windows: a small one in each gable end ...
    gabs = (('s', y0, (x0 + x1) / 2), ('n', y1, (x0 + x1) / 2)) if axis == 'y' \
        else (('e', x1, (y0 + y1) / 2), ('w', x0, (y0 + y1) / 2))
    gsp = (x1 - x0) if axis == "y" else (y1 - y0)
    rise_ = (gsp / 2) * math.tan(math.radians(PITCH))
    zwin = eave + rise_ * 0.45 - 0.09 - F.DIM["window_small"][1] / 2      # clear UNDER the collar beam
    if gable_windows and zwin >= eave + 0.10:        # ONE attic window, centred, touching no beam
        for face, fixed, a in gabs:
            if gable_windows is not True and face not in gable_windows:
                continue
            F.window(M, face, fixed, a, zwin, *F.DIM["window_small"], None, True)
    # ... and dormers on the slopes
    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
    span = (x1 - x0) if axis == 'y' else (y1 - y0)
    d = 0.18 * span
    zd = r - (d + 0.32) * math.tan(math.radians(PITCH)) - 0.02
    d += dormer_drop / math.tan(math.radians(PITCH))        # slide the dormer down the slope
    zd -= dormer_drop
    for (a, side) in dormers:
        if side in 'sn':
            dormer(M, a, yc + (-d if side == 's' else d), zd, side, hgt=dormer_h, back=dormer_back, oe=dormer_oe, oh=dormer_oh, reach=d + 0.32)
        else:
            dormer(M, xc + (d if side == 'e' else -d), a, zd, side, hgt=dormer_h, back=dormer_back, oe=dormer_oe, oh=dormer_oh, reach=d + 0.32)
    return r


def _spin(ob, x, y, ang):
    """Turn a mesh made around (x, y) by `ang` about the vertical axis through (x, y)."""
    import mathutils
    m = (mathutils.Matrix.Translation((x, y, 0)) @ mathutils.Matrix.Rotation(ang, 4, 'Z')
         @ mathutils.Matrix.Translation((-x, -y, 0)))
    ob.data.transform(m)
    return ob


def round_tower(M, x, y, r, z0, h, cone=0.45, base=BASE_H, inside=(), seg=12, flag=False, win_shift=None):
    """A ROUND (12-sided) stair tower (user 2026-12-18: the hex tower was not round enough and
    its beams did not follow the curve). Prism turned so four faces (e, n, w, s) are square to
    the grid: those get real windows. The vertical posts stand on every other corner and the
    ring beams are chords between ALL corners, so they follow the curve. z0 = ground."""
    h, cone = h + 0.3, cone * 1.6
    rot = math.pi / seg                               # corner at 15 deg: face centres at 0, 30, 60 ...
    cs = math.cos(math.pi / seg)                      # face distance = r * cs
    _spin(F.cyl(x, y, z0, r + 0.03, r + 0.03, base, M['stone'], seg=seg), x, y, rot)
    _spin(F.cyl(x, y, z0 + base, r + 0.07, r + 0.07, 0.05, M['timber'], seg=seg), x, y, rot)
    _spin(F.cyl(x, y, z0 + base + 0.05, r, r, h - base - 0.05, M['plaster'], seg=seg), x, y, rot)
    zl, zh = z0 + base + 0.06, z0 + h
    zm = (zl + zh) / 2
    rv = r + 0.035                                    # beams stand proud of the plaster
    verts = [(x + rv * math.cos(rot + 2 * math.pi * k / seg), y + rv * math.sin(rot + 2 * math.pi * k / seg))
             for k in range(seg)]
    for k, (vx, vy) in enumerate(verts):
        if k in (1, 4, 7, 10):                        # posts only on the diagonal corners: the windows stand clear
            F.beam((vx, vy, zl), (vx, vy, zh), 0.055, M['timber'])
    for k in range(seg):
        (ax, ay), (bx, by) = verts[k], verts[(k + 1) % seg]
        for z in (zl + 0.02, zm, zh - 0.03):          # the rings: chords that follow the curve
            F.beam((ax, ay, z), (bx, by, z), 0.05, M['timber'])
    for k in range(seg):                              # windows: a real one on each square face, bold ones on the others
        ang = 2 * math.pi * k / seg
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = x + ca * (r * cs + 0.08), y + sa * (r * cs + 0.08)
        if any(a0 - 0.02 < px < a1 + 0.02 and b0 - 0.02 < py < b1 + 0.02 for a0, a1, b0, b1 in inside):
            continue
        for zc in (zl + (zm - zl) * 0.5, zm + (zh - zm) * 0.5):
            if k in (0, 3, 6, 9):                     # square to the grid: e, n, w, s
                fc = {0: 'e', 3: 'n', 6: 'w', 9: 's'}[k]
                fixed = (x + (r * cs) if fc == 'e' else x - (r * cs)) if fc in 'ew' else (y + (r * cs) if fc == 'n' else y - (r * cs))
                a = (y if fc in "ew" else x) - (0.03 if fc in "es" else 0.0)   # a touch to the left on the faces the camera sees
                a += (win_shift or {}).get(fc, 0.0)
                F.window(M, fc, fixed, a, zc, *F.DIM['window_small'], None, True)
    _spin(F.cyl(x, y, zh, r * 1.3, 0.02, cone, M['roof'], seg=seg, uv=True), x, y, rot)
    F.cyl(x, y, zh + cone - 0.02, 0.012, 0.006, 0.28, M['iron'], seg=6)
    F.ellipsoid(x, y, zh + cone + 0.28, 0.02, 0.02, 0.025, M['gold'])
    return zh + cone


def cut_cylinder(M_CUT, x, y, r, z0=G + 0.02, z1=G + 6.0, seg=12):
    """Trim everything built so far where a tower will stand, so roofs, beams and windows of the
    house end AT the tower wall instead of poking into it (user review 2026-12-23)."""
    import bpy
    bpy.context.view_layer.update()
    old = [o for o in bpy.data.objects if o.type == 'MESH']
    cutter = F.cyl(x, y, z0, r, r, z1 - z0, M_CUT, seg=seg)
    _spin(cutter, x, y, math.pi / seg)
    bpy.context.view_layer.update()
    for o in old:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if (max(p.x for p in pts) < x - r or min(p.x for p in pts) > x + r or
                max(p.y for p in pts) < y - r or min(p.y for p in pts) > y + r or
                max(p.z for p in pts) < z0):
            continue
        if o.data.users > 1:
            o.data = o.data.copy()
        md = o.modifiers.new('cut', 'BOOLEAN')
        md.operation, md.object, md.solver = 'DIFFERENCE', cutter, 'EXACT'
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cutter)


def cut_box(M_CUT, x0, x1, y0, y1, z0, z1):
    """Hollow a room or doorway out of everything built so far (a real interior, not a painted hole)."""
    import bpy
    bpy.context.view_layer.update()
    old = [o for o in bpy.data.objects if o.type == 'MESH']
    cutter = F.box((x0 + x1) / 2, (y0 + y1) / 2, z0, x1 - x0, y1 - y0, z1 - z0, M_CUT, bevel=0)
    bpy.context.view_layer.update()
    for o in old:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if (max(p.x for p in pts) <= x0 or min(p.x for p in pts) >= x1 or max(p.y for p in pts) <= y0
                or min(p.y for p in pts) >= y1 or max(p.z for p in pts) <= z0 or min(p.z for p in pts) >= z1):
            continue
        if o.data.users > 1:
            o.data = o.data.copy()
        md = o.modifiers.new('cut', 'BOOLEAN')
        md.operation, md.object, md.solver = 'DIFFERENCE', cutter, 'EXACT'
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cutter)
