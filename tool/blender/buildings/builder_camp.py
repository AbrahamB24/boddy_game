"""The Builders Hall (id builder_camp), 1:1 after the user's concept picture (2026-12-16).
A masons' and carpenters' yard on a long plot, 5 x 7 tiles. The picture is the measure:
every position below was read off the picture with a ground grid laid over it
(plot corners left (78,770) / bottom (445,954) / right (943,700) in the 1024 px image).

Layout (x east, y north; the camera looks from +x/-y). Screen: left corner = (-2.5,-3.5),
bottom corner = (2.5,-3.5), right corner = (2.5,3.5), the tower stands at the back.

  tower + crane (NW, back)           timber-roofed plan shed (NE corner)
  long half-timbered hall (W edge, ridge along y), cross wing + scaffold facing the yard
  landing + stair at the SW corner, the stair foot over the gate cell (x = -1.0)
  yard: squared timbers, blocks on pallets, mortar trough, hand cart, trestle, tool shelf

Moving parts: the crane's load rides up and down, the flag waves, plants sway, lit windows
and lanterns glow by themselves.
"""
import math
import random

from fw_kit import *  # noqa: F401,F403
from camp_kit import *  # noqa: F401,F403
import fw_kit as F
import civic_kit as C
import era1_common as E
import flag_fountain_kit as FK
import town_kit as T

ID = 'builder_camp'
W, H = 5, 7
ENTRANCE = [('e', 3), ('s', 2)]      # road 1 from the east edge (y = 0) to the main door, road 2 from the front (x = 0) to the barn gate
CHIMNEY = (-1.6, 1.0, G + 3.0)      # z set by build() from the real ridge
HEADROOM = 1.0                       # minimum only: the frame grows to hold the model; higher values only shipped an empty band (2026-12-25)
# cells the monsters may walk (grid x from the west, y from the NORTH): the gate row and the yard in front of the hall
WALKWAY_TO = [(1, 6), (2, 6), (2, 5), (2, 4)]

# the hall
HX0, HX1, HY0, HY1 = -2.4, -1.15, -2.4, 2.0
MAIN_Y = 0.0                          # the main door, ground floor, east gable of the cross wing
GATE_Y = 1.72                         # the barn gate, ground floor, east face, north end
BASE = 0.85                           # the stone ground floor
TALL = 1.05                           # the timber upper floor
# the cross wing, its gable towards the yard
CX0, CX1, CY0, CY1 = -1.4, -0.45, -1.0, 0.95
# the tower
TX0, TX1, TY0, TY1 = -1.95, -0.9, 2.0, 3.1
TH = 3.95                             # the tower's wall height above the ground
# the plan shed with a plank roof (the north-east corner)
SX0, SX1, SY0, SY1 = 0.6, 2.15, 2.15, 3.25
SEAVE = G + 1.0
DOOR_A = -2.05                        # the upper door, on the hall's south gable
LAND_Y0 = HY0 - 0.6                   # the landing's outer edge
STAIR_Y = HY0 - 0.3                   # the stair runs along the south wall, rising to the west
STAIR_X0 = -1.7                       # its top
STAIR_X1 = -0.95                      # its foot, over the gate cell
FOOT_Y = -2.9                         # the path ends at the foot's south side


# ── small parts ──────────────────────────────────────────────────────────────────────────
def bucket(M, x, y, z=None, r=0.09):
    z0 = G if z is None else z
    cyl(x, y, z0, r * 0.82, r, r * 1.5, M['planks'], seg=14)
    cyl(x, y, z0 + r * 1.5 - 0.01, r * 0.9, r * 0.9, 0.012, M['water'], seg=14)
    cyl(x, y, z0 + r * 0.5, r * 1.06, r * 1.06, 0.03, M['iron'], seg=16)
    cyl(x, y, z0 + r * 1.1, r * 1.04, r * 1.04, 0.03, M['iron'], seg=16)


def arched_window(M, face, fixed, a, zc, w=0.2, h=0.34, lit=False):
    """A round-arched window of the picture: a stone frame, a dark opening with a round top
    and a cross bar; every part stands proud of the wall."""
    pane = M['pane_glow'] if lit else M['pane']
    F.rbox(F.P(face, fixed, a, zc, 0.012), F.D(face, w + 0.1, 0.04, h + 0.1), (0, 0, 0), M['stone_dk'], bevel=0.004)
    F.rbox(F.P(face, fixed, a, zc + h / 2 + 0.05, 0.012), F.D(face, w + 0.1, 0.04, 0.04), (0, 0, 0), M['stone_dk'], bevel=0.004)
    F.rbox(F.P(face, fixed, a, zc - 0.03, 0.04), F.D(face, w, 0.04, h - 0.06), (0, 0, 0), pane, bevel=0)
    c = F.P(face, fixed, a, zc + h / 2 - 0.09, 0.04)
    sx, sy = (w, 0.04) if face in 'sn' else (0.04, w)
    F.ellipsoid(c.x, c.y, c.z, sx / 2, sy / 2, w / 2, pane, seg=14, rings=8)
    F.rbox(F.P(face, fixed, a, zc - 0.03, 0.065), F.D(face, 0.03, 0.03, h - 0.06), (0, 0, 0), M['timber'], bevel=0)
    F.rbox(F.P(face, fixed, a, zc - 0.03, 0.065), F.D(face, w, 0.03, 0.03), (0, 0, 0), M['timber'], bevel=0)
    F.rbox(F.P(face, fixed, a, zc - h / 2 - 0.08, 0.05), F.D(face, w + 0.18, 0.1, 0.04), (0, 0, 0), M['stone'], bevel=0.004)


def swallow_flag(M, x, y, z, w=0.5, hh=0.26):
    """The picture's swallow-tail flag with the gold lion: cloth in vertical strips that get
    shorter and notched at the tail (one sway group, the pole stays still)."""
    n = 8
    for i in range(n):
        u = (i + 0.5) / n
        notch = max(0.0, (u - 0.62) / 0.38) * hh * 0.42
        sag = u * 0.04
        h_i = hh * (1.0 - 0.18 * u) - notch
        F.rbox((x + u * w, y, z - sag - (notch / 2 if u > 0.62 else 0) - 0.0), (w / n + 0.004, 0.015, h_i), (0, 0, 0), M['banner'], bevel=0.002)
    for (dx, dz, sx, sz) in ((0.14, 0.0, 0.09, 0.09), (0.19, 0.045, 0.07, 0.05), (0.10, 0.06, 0.05, 0.05), (0.19, -0.04, 0.06, 0.05), (0.12, -0.06, 0.05, 0.04)):
        F.rbox((x + dx, y - 0.012, z + dz), (sx, 0.015, sz), (0, 0, 0), M['gold'], bevel=0)


def hand_cart(M, x, y, rot=0.0, s=2.0):
    """The picture's two-wheeled hand cart: a plank box with a frame, one big spoked wheel on
    each side, two long straight shafts, a heap of straw in it. s scales everything."""
    c, sn = math.cos(rot), math.sin(rot)

    def at(dx, dy):
        return (x + (c * dx - sn * dy) * s, y + (sn * dx + c * dy) * s)
    F.rbox((x, y, G + 0.17 * s), (0.34 * s, 0.22 * s, 0.035 * s), (0, 0, rot), M['planks'], bevel=0.004)
    for sy in (-1, 1):
        px, py = at(0, sy * 0.115)
        F.rbox((px, py, G + 0.235 * s), (0.34 * s, 0.025 * s, 0.13 * s), (0, 0, rot), M['planks'], bevel=0.004)
        F.rbox((px, py, G + 0.305 * s), (0.36 * s, 0.035 * s, 0.025 * s), (0, 0, rot), M['timber'], bevel=0.003)
    for sx in (-1, 1):
        px, py = at(sx * 0.17, 0)
        F.rbox((px, py, G + 0.235 * s), (0.025 * s, 0.24 * s, 0.13 * s), (0, 0, rot), M['planks'], bevel=0.004)
    for sy in (-1, 1):
        wv, wr, wz = sy * 0.15, 0.13, G + 0.13 * s
        n = 18
        for k in range(n):                                              # the rim: 18 short beams, iron-banded
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            p0, p1 = at(wr * math.cos(a0), wv), at(wr * math.cos(a1), wv)
            F.beam((*p0, wz + wr * s * math.sin(a0)), (*p1, wz + wr * s * math.sin(a1)), 0.03 * s * 0.9, M['timber'], bevel=0.003)
        for k in range(8):                                              # eight spokes
            a = math.pi * k / 4
            p0, p1 = at(-wr * 0.95 * math.cos(a), wv), at(wr * 0.95 * math.cos(a), wv)
            F.beam((*p0, wz - wr * s * 0.95 * math.sin(a)), (*p1, wz + wr * s * 0.95 * math.sin(a)), 0.018 * s, M['timber'], bevel=0.002)
        hx, hy = at(0.0, wv)
        F.ellipsoid(hx, hy, wz, 0.03 * s, 0.03 * s, 0.03 * s, M['iron'], seg=8, rings=5)
        p0 = at(0.17, sy * 0.095)
        p1 = at(-0.42, sy * 0.095)
        F.beam((*p0, G + 0.19 * s), (*p1, G + 0.2 * s), 0.025 * s, M['timber'], bevel=0.003)   # straight shafts
    p0, p1 = at(-0.42, -0.095), at(-0.42, 0.095)
    F.beam((*p0, G + 0.2 * s), (*p1, G + 0.2 * s), 0.03 * s, M['timber'], bevel=0.003)          # the grip
    for i in range(6):                                                  # the straw heap
        a = 2 * math.pi * i / 6
        px, py = at(0.02 + 0.07 * math.cos(a), 0.05 * math.sin(a))
        F.ellipsoid(px, py, G + 0.3 * s, 0.07 * s, 0.06 * s, 0.05 * s, M['straw'], seg=8, rings=6)


def beam_stack(M, x, y, length, rows, t=0.17, axis='x'):
    """A stack of squared timbers, every layer crossed by thin spacers."""
    rnd = random.Random(4)
    for i in range(rows):
        n = max(2, rows - i // 2 + 1)
        for k in range(n):
            o = (k - (n - 1) / 2) * t * 1.04
            z = G + t * 0.5 + i * t * 1.04
            ln = length * rnd.uniform(0.9, 1.0)
            sh = rnd.uniform(-0.05, 0.05)
            if axis == 'x':
                F.rbox((x + sh, y + o, z), (ln, t, t), (0, 0, 0), M['planks'], bevel=0.008)
                F.rbox((x + sh + ln / 2 + 0.004, y + o, z), (0.02, t * 0.9, t * 0.9), (0, 0, 0), M['log_end'], bevel=0)
            else:
                F.rbox((x + o, y + sh, z), (t, ln, t), (0, 0, 0), M['timber'], bevel=0.008)


def pallet_blocks(M, x, y, nx, ny, nz, seed=0):
    """Cut stone blocks stacked on a wooden pallet (the picture's blocks are big)."""
    s = (0.3, 0.25, 0.2)
    w, d = nx * s[0] * 1.04 + 0.06, ny * s[1] * 1.04 + 0.06
    for k in (-1, 0, 1):
        F.box(x + k * (w / 2 - 0.04), y, G, 0.07, d, 0.07, M['timber'], bevel=0.004)
    for k in range(5):
        F.box(x, y - d / 2 + 0.04 + k * (d - 0.08) / 4, G + 0.07, w, 0.07, 0.035, M['planks'], bevel=0.004)
    rnd = random.Random(seed)
    for k in range(nz):
        for i in range(nx):
            for j in range(ny):
                px = x + (i - (nx - 1) / 2) * s[0] * 1.04
                py = y + (j - (ny - 1) / 2) * s[1] * 1.04
                stone_block(M, px, py, G + 0.105 + k * s[2] * 1.02, s, rnd.uniform(-0.03, 0.03), mat='block')


def mortar_trough(M, x, y, rot=0.0):
    """A long stone trough with a lid slab half pushed aside, a trowel lying on it."""
    c, s = math.cos(rot), math.sin(rot)
    L, Wd, h = 1.0, 0.5, 0.2
    F.rbox((x, y, G + h / 2), (L, Wd, h), (0, 0, rot), M['stone'], bevel=0.012)
    F.rbox((x, y, G + h * 0.5), (L + 0.06, Wd + 0.06, h * 0.45), (0, 0, rot), M['stone_dk'], bevel=0.012)
    F.rbox((x + c * 0.1, y + s * 0.1, G + h + 0.01), (L - 0.2, Wd - 0.14, 0.03), (0, 0, rot), M['rock_cut'], bevel=0.006)
    F.rbox((x - c * 0.05, y - s * 0.05, G + h + 0.07), (0.16, 0.1, 0.1), (0, 0.2, rot + 0.3), M['iron'], bevel=0.004)


def trestle(M, x, y, rot=0.0, L=0.9, h=0.42):
    """A sawhorse bench: a thick plank on two splayed trestles, a little block on it."""
    c, s = math.cos(rot), math.sin(rot)
    for f in (-L * 0.32, L * 0.32):
        px, py = x + c * f, y + s * f
        for g in (-1, 1):
            F.beam((px - s * 0.17 * g, py + c * 0.17 * g, G), (px + s * 0.03 * g, py - c * 0.03 * g, G + h), 0.085, M['timber'])
    F.rbox((x, y, G + h + 0.025), (L, 0.2, 0.05), (0, 0, rot), M['planks'], bevel=0.005)
    F.rbox((x - c * L * 0.3, y - s * L * 0.3, G + h + 0.08), (0.12, 0.09, 0.06), (0, 0, rot), M['crate'], bevel=0.004)


def store_room(M, x, y, w=0.52, h=0.6):
    """An open, lit store room in the cross wing's east face (user review 2026-12-23: a REAL
    interior, not a shelf against the wall). x = the wall plane."""
    T.cut_box(M['timber'], x - 0.4, x + 0.03, y - w / 2, y + w / 2, G + 0.03, G + h)
    F.box(x - 0.2, y, G, 0.4, w, 0.035, M['planks'], bevel=0.003)
    F.box(x - 0.392, y, G + 0.03, 0.015, w, h - 0.03, M['pane_glow'], bevel=0)
    for g in (-1, 1):
        F.box(x + 0.01, y + g * (w / 2 + 0.025), G, 0.07, 0.07, h, M['timber'], bevel=0.004)
    F.box(x + 0.01, y, G + h, 0.08, w + 0.14, 0.07, M['timber'], bevel=0.004)
    F.box(x - 0.27, y, G + 0.24, 0.16, w - 0.06, 0.035, M['planks'], bevel=0.003)          # a shelf board at the back
    cyl(x - 0.27, y - 0.13, G + 0.315, 0.05, 0.05, 0.12, M['teal'], seg=10)
    cyl(x - 0.27, y + 0.05, G + 0.31, 0.055, 0.055, 0.1, M['clay'], seg=10)
    F.crate(M, x - 0.17, y - 0.12, 0.14, 0.2)
    F.sack(M, x - 0.14, y + 0.13, 0.9)


def scaffold(M, x0, x1, y0, y1, levels, lad=None, wall='w', items=(), t=0.06):
    """A timber scaffold against a wall: outer posts, putlogs to the wall, plank decks,
    a rail and cross braces; a ladder up to the first deck. wall = the side the wall is on."""
    ys = [y0 + (y1 - y0) * i / 3 for i in range(4)]
    xo = x1 if wall == 'w' else x0                       # the outer post line
    xi = x0 if wall == 'w' else x1
    ztop = G + levels[-1] + 0.5
    for y in ys:
        F.beam((xo, y, G), (xo, y, ztop), t, M['timber'])
    for z in levels:
        zz = G + z
        for y in ys:
            F.beam((xi, y, zz - 0.07), (xo, y, zz - 0.07), 0.045, M['timber'])
        F.beam((xo, y0, zz - 0.04), (xo, y1, zz - 0.04), 0.045, M['timber'])
        F.box((x0 + x1) / 2, (y0 + y1) / 2, zz - 0.04, x1 - x0, y1 - y0 + 0.08, 0.05, M['planks'], bevel=0.004)
        F.beam((xo, y0, zz + 0.38), (xo, y1, zz + 0.38), 0.035, M['timber'])
    if lad:
        xl = (x0 + x1) / 2                                   # leans on the south edge, from the ground to the top deck
        ladder(M, (xl, y0 - 0.3, G), (xl, y0 - 0.03, G + levels[-1] + 0.3), w=0.22)
    for (kind, ix, iy, lvl) in items:
        z = G + levels[lvl]
        if kind == 'bucket':
            bucket(M, ix, iy, z)
        elif kind == 'crate':
            F.crate(M, ix, iy, 0.2, 0.2, z=z)
        elif kind == 'sack':
            F.ellipsoid(ix, iy, z + 0.09, 0.11, 0.09, 0.13, M['sack'], egg=0.35)


def thatch_roof(M, cx, cy, z0, length, span, oh=0.16, oe=0.12, pitch=30.0, thick=0.24, k=0.68):
    """A thick thatched roof, ridge along x, like the picture's: the ridge sits at k of the
    depth from the front, so the front slope (pitch) is long and shallow and the back slope
    short and steeper. Straw slabs, a straw ridge roll, a rolled fringe along the eaves."""
    y_front, y_back = cy - span / 2, cy + span / 2
    yr = y_front + k * span
    rise = k * span * math.tan(math.radians(pitch))
    zr = z0 + rise + thick / math.cos(math.radians(pitch))
    for sg, sp in ((-1, k * span), (1, (1 - k) * span)):
        p = math.atan2(rise, sp)
        reach = sp + oh
        slope = reach / math.cos(p)
        d = reach / 2.0
        top_c = zr - d * math.tan(p)
        cz = top_c - thick / 2 * math.cos(p)
        off = d * sg - thick / 2 * math.sin(p) * sg
        F.rbox((cx, yr + off, cz), (length + 2 * oe, slope + 0.02, thick), (-p * sg, 0, 0), M['thatch'], bevel=0.02)
        ey = yr + sg * (sp + oh - 0.03)
        ez = z0 + 0.04 - oh * math.tan(p) + thick * 0.2
        F.rbox((cx, ey, ez), (length + 2 * oe, 0.11, 0.11), (0, 0, 0), M['straw_dk'], bevel=0.03)
    F.rbox((cx, yr, zr + 0.03), (length + 2 * oe + 0.03, 0.18, 0.15), (math.radians(45), 0, 0), M['straw_dk'], bevel=0.03)
    return zr


def plan_table(M, x, y, w=0.85, d=0.5, h=0.38):
    """A drawing table with a blueprint sheet, a rolled plan and an ink pot."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            F.beam((x + sx * (w / 2 - 0.05), y + sy * (d / 2 - 0.05), G), (x + sx * (w / 2 - 0.05), y + sy * (d / 2 - 0.05), G + h), 0.06, M['timber'])
    F.beam((x - w / 2 + 0.05, y, G + 0.12), (x + w / 2 - 0.05, y, G + 0.12), 0.05, M['timber'])
    F.box(x, y, G + h, w + 0.06, d + 0.06, 0.05, M['planks'], bevel=0.004)
    F.box(x - 0.04, y, G + h + 0.05, w - 0.2, d - 0.14, 0.02, M['blueprint'], bevel=0.002)
    for k in range(4):                                           # the drawn lines
        F.box(x - 0.04, y - 0.15 + k * 0.1, G + h + 0.072, w - 0.34, 0.02, 0.01, M['linen'], bevel=0)
    F.box(x - 0.2, y, G + h + 0.072, 0.02, d - 0.26, 0.01, M['linen'], bevel=0)
    cyl(x + w / 2 - 0.12, y + 0.1, G + h + 0.05, 0.035, 0.035, 0.08, M['iron'], seg=10)
    F.rbox((x + w / 2 - 0.16, y - 0.1, G + h + 0.09), (0.17, 0.05, 0.05), (0, 0, 0.3), M['linen'], bevel=0.006)


def barn_gate(M):
    """The barn gate worked into the hall's stone ground floor (east face, north end): a stepped
    stone arch with a dark opening and both plank leaves swung open against the wall."""
    P, D = F.P, F.D
    face, fixed, a = 'e', HX1 - 0.1, GATE_Y
    w, h = 0.5, 0.58
    for sg in (-1, 1):
        F.rbox(P(face, fixed, a + sg * (w / 2 + 0.04), G + h / 2, 0.025), D(face, 0.08, 0.05, h + 0.02), (0, 0, 0), M['stone_dk'], bevel=0.003)
    for i, (ww, hh) in enumerate(((w + 0.16, 0.05), (w + 0.05, 0.05), (w - 0.08, 0.05))):
        F.rbox(P(face, fixed, a, G + h + 0.02 + i * 0.045, 0.025 + 0.004 * i), D(face, ww, 0.05, hh), (0, 0, 0), M['stone_dk'], bevel=0.003)
    F.rbox(P(face, fixed, a, G + h + 0.1, 0.045), D(face, 0.08, 0.05, 0.1), (0, 0, 0), M['stone'], bevel=0.003)
    # a REAL, lit store room behind the gate (user review 2026-12-23)
    T.cut_box(M['timber'], fixed - 0.36, fixed + 0.03, a - w / 2, a + w / 2, G + 0.03, G + h)
    F.box(fixed - 0.18, a, G, 0.36, w, 0.035, M['planks'], bevel=0.003)
    F.box(fixed - 0.352, a, G + 0.03, 0.015, w, h - 0.03, M['pane_glow'], bevel=0)
    F.crate(M, fixed - 0.24, a - 0.13, 0.15, 0.2)
    F.crate(M, fixed - 0.26, a + 0.1, 0.12, -0.3)
    F.sack(M, fixed - 0.13, a + 0.14, 0.9)
    F.rbox(P(face, fixed, a, G + 0.015, 0.06), D(face, w + 0.2, 0.14, 0.03), (0, 0, 0), M['stone'], bevel=0.004)      # threshold
    th = math.radians(78)                                                    # both leaves open, hinged at the jambs
    l = w / 2
    for sg in (-1, 1):
        hy = a + sg * w / 2
        cx = fixed + 0.05 + math.sin(th) * l / 2
        cy = hy - sg * math.cos(th) * l / 2
        F.rbox((cx, cy, G + h / 2), (0.03, l, h - 0.02), (0, 0, sg * th), M['planks'], bevel=0.003)
        F.rbox((cx + 0.02 * math.sin(th), cy, G + h * 0.3), (0.034, l * 0.9, 0.025), (0, 0, sg * th), M['iron'], bevel=0)
        F.rbox((cx + 0.02 * math.sin(th), cy, G + h * 0.75), (0.034, l * 0.9, 0.025), (0, 0, sg * th), M['iron'], bevel=0)
    F.lantern(M, 'e', fixed, a + 0.42, G + 0.62)


def shed(M):
    """The plan pavilion (north-east): a light open timber frame on a plank floor with a small
    tiled gable roof like the hall's, a pinned plan on the back rail, two drawing tables."""
    x0, x1, y0, y1 = SX0, SX1, SY0, SY1
    zf = G + 0.1                                                  # the plank floor
    ze = G + 0.92                                                 # eave height
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    F.box(xm, ym, G, x1 - x0, y1 - y0, 0.1, M['planks'], bevel=0.004)
    F.box(xm, ym, G, x1 - x0 + 0.06, y1 - y0 + 0.06, 0.04, M['stone_dk'], bevel=0.004)
    xs = [x0 + 0.08, xm, x1 - 0.08]
    for x in xs:
        for y in (y0 + 0.08, y1 - 0.08):
            F.beam((x, y, zf), (x, y, ze), 0.09, M['timber'])
    for y in (y0 + 0.08, y1 - 0.08):                              # eave plates
        F.beam((x0 + 0.02, y, ze - 0.03), (x1 - 0.02, y, ze - 0.03), 0.09, M['timber'])
    for x in (x0 + 0.08, x1 - 0.08):                              # side plates and tie beams
        F.beam((x, y0 + 0.02, ze - 0.03), (x, y1 - 0.02, ze - 0.03), 0.09, M['timber'])
    F.beam((xm, y0 + 0.08, ze - 0.03), (xm, y1 - 0.08, ze - 0.03), 0.07, M['timber'])
    for x in (x0 + 0.08, xm, x1 - 0.08):                          # knee braces at the front
        F.beam((x + (0.0 if x < xm else 0.0), y0 + 0.08, ze - 0.3), (x + (0.2 if x < x1 - 0.1 else -0.2), y0 + 0.08, ze - 0.04), 0.045, M['timber'])
    F.box(xm, y1 - 0.08, zf, x1 - x0 - 0.1, 0.04, 0.28, M['planks'], bevel=0.003)          # the back board under the rail
    ridge = F.gable_roof(M, xm, ym, ze, x1 - x0, y1 - y0, 'x', M['roof'], oh=0.1, oe=0.1, thick=0.06, pitch=36.0)
    F.beam((xm - (x1 - x0) / 2 - 0.05, ym, ze + 0.03), (xm + (x1 - x0) / 2 + 0.05, ym, ze + 0.03), 0.05, M['timber'])
    plan_table(M, x0 + 0.42, ym - 0.02, w=0.62, d=0.38, h=0.34)
    plan_table(M, x1 - 0.42, ym - 0.02, w=0.62, d=0.38, h=0.34)
    F.box(xm, y1 - 0.12, zf + 0.5, 0.5, 0.02, 0.34, M['blueprint'], bevel=0.002)             # a plan pinned to the back
    F.lantern(M, 's', y0 + 0.08, xm, ze - 0.1)
    return ridge


def tower(M):
    """The tall square stone tower: a dark plinth, courses of stone, quoins, arched windows,
    a stone arch with a door, corbels under a timber crown with a railing, the crane on top."""
    x0, x1, y0, y1 = TX0, TX1, TY0, TY1
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    F.box(xm, ym, G, x1 - x0 + 0.1, y1 - y0 + 0.1, 0.22, M['stone_dk'], bevel=0.012)
    F.box(xm, ym, G + 0.22, x1 - x0, y1 - y0, TH - 0.22, M['stone'], bevel=0.012)
    for face, fixed, a0, a1 in (('s', y0, x0, x1), ('n', y1, x0, x1), ('e', x1, y0, y1), ('w', x0, y0, y1)):
        am = (a0 + a1) / 2
        arched_window(M, face, fixed, am - 0.27, G + 2.85, w=0.2, h=0.38, lit=True)
        arched_window(M, face, fixed, am + 0.27, G + 2.85, w=0.2, h=0.38, lit=True)
        arched_window(M, face, fixed, am, G + 1.25, w=0.16, h=0.3, lit=True)
    # the arched door in the south face
    dx = xm
    F.box(dx, y0 - 0.01, G + 0.22, 0.5, 0.06, 0.62, M['stone_dk'], bevel=0.006)
    F.box(dx, y0 - 0.03, G + 0.22, 0.38, 0.06, 0.55, M['planks'], bevel=0.005)
    F.ellipsoid(dx, y0 - 0.03, G + 0.77, 0.19, 0.04, 0.1, M['planks'])
    F.beam((dx - 0.17, y0 - 0.07, G + 0.45), (dx + 0.17, y0 - 0.07, G + 0.45), 0.035, M['iron'], bevel=0)
    F.box(dx, y0 - 0.16, G, 0.62, 0.14, 0.05, M['stone'], bevel=0.006)
    # the timber crown: a deck wider than the tower on corbels, a railing, mast
    zc = G + TH
    for x in (x0 + 0.22, x1 - 0.22):                             # corbels: they stand on the wall and run up into the deck's underside
        for face_y, sg in ((y0, -1), (y1, 1)):
            F.beam((x, face_y + sg * 0.045, zc - 0.5), (x, face_y + sg * 0.12, zc + 0.04), 0.09, M['timber'])
    for y in (y0 + 0.22, y1 - 0.22):
        for face_x, sg in ((x0, -1), (x1, 1)):
            F.beam((face_x + sg * 0.045, y, zc - 0.5), (face_x + sg * 0.12, y, zc + 0.04), 0.09, M['timber'])
    ox = 0.14
    F.box(xm, ym, zc, x1 - x0 + 2 * ox, y1 - y0 + 2 * ox, 0.1, M['planks'], bevel=0.006)
    for (a, b) in (((x0 - ox, y0 - ox), (x1 + ox, y0 - ox)), ((x1 + ox, y0 - ox), (x1 + ox, y1 + ox)),
                   ((x1 + ox, y1 + ox), (x0 - ox, y1 + ox)), ((x0 - ox, y1 + ox), (x0 - ox, y0 - ox))):
        ux, uy = (b[0] - a[0]), (b[1] - a[1])
        ln = math.hypot(ux, uy)
        ux, uy = ux / ln * 0.045, uy / ln * 0.045               # each rim beam runs half a beam past the corner: the corners close flush
        F.beam((a[0] - ux, a[1] - uy, zc + 0.05), (b[0] + ux, b[1] + uy, zc + 0.05), 0.09, M['timber'])
    rx0, rx1, ry0, ry1 = x0 - ox + 0.03, x1 + ox - 0.03, y0 - ox + 0.03, y1 + ox - 0.03
    px = [rx0 + (rx1 - rx0) * i / 5 for i in range(6)]
    py = [ry0 + (ry1 - ry0) * i / 5 for i in range(6)]
    for x in px:
        for y in (ry0, ry1):
            F.beam((x, y, zc + 0.1), (x, y, zc + 0.55), 0.06, M['timber'])
    for y in py[1:-1]:
        for x in (rx0, rx1):
            F.beam((x, y, zc + 0.1), (x, y, zc + 0.55), 0.06, M['timber'])
    for z in (zc + 0.36, zc + 0.56):
        for (a, b) in (((rx0, ry0), (rx1, ry0)), ((rx1, ry0), (rx1, ry1)), ((rx1, ry1), (rx0, ry1)), ((rx0, ry1), (rx0, ry0))):
            ux, uy = (b[0] - a[0]), (b[1] - a[1])
            ln = math.hypot(ux, uy)
            ux, uy = ux / ln * 0.03, uy / ln * 0.03
            F.beam((a[0] - ux, a[1] - uy, z), (b[0] + ux, b[1] + uy, z), 0.06, M['timber'])
    crane_top(M, xm, ym, zc + 0.1)
    # the roof hatch up to the platform: a timber frame, a dark opening, the lid propped open
    hx, hy, zh = xm - 0.28, ym + 0.3, zc + 0.1
    F.box(hx, hy, zh, 0.42, 0.42, 0.03, M['timber'], bevel=0.004)
    F.box(hx, hy, zh, 0.3, 0.3, 0.04, M['void'], bevel=0)
    hz = math.radians(78)
    F.rbox((hx, hy - 0.15 - math.cos(hz) * 0.16, zh + math.sin(hz) * 0.16 + 0.02), (0.3, 0.32, 0.035), (hz, 0, 0), M['planks'], bevel=0.004)
    F.beam((hx - 0.1, hy - 0.15, zh + 0.02), (hx + 0.1, hy - 0.15, zh + 0.02), 0.03, M['iron'], bevel=0)
    F.lantern(M, 's', y0, dx + 0.4, G + 0.7)


def crane_top(M, x, y, z0):
    """The mast crane on the tower: a post with a back brace, a jib to the east with a
    counter weight at its west end, a pulley at the tip; one group carries rope, hook,
    slings and the crate and rides up and down."""
    h = 1.3
    F.beam((x, y, z0), (x, y, z0 + h), 0.16, M['timber'])
    F.box(x, y, z0, 0.34, 0.34, 0.08, M['timber'], bevel=0.005)
    tipx, tipz = x + 1.6, z0 + h - 0.08
    F.beam((x - 0.5, y, z0 + h - 0.2), (tipx, y, tipz + 0.1), 0.11, M['timber'])
    F.beam((x, y, z0 + 0.4), (x + 0.95, y, z0 + h - 0.1), 0.07, M['timber'])         # the strut under the jib
    F.beam((x - 0.5, y, z0 + 0.5), (x, y, z0 + h - 0.35), 0.07, M['timber'])
    F.box(x - 0.55, y, z0 + h - 0.5, 0.28, 0.24, 0.28, M['iron'], bevel=0.01)           # the counter weight
    for sy_ in (-0.08, 0.08):                                                          # the weight HANGS on two straps
        F.beam((x - 0.55, y + sy_, z0 + h - 0.24), (x - 0.5, y + sy_ * 0.3, z0 + h - 0.16), 0.025, M['iron'], bevel=0)
    F.beam((x, y, z0 + h + 0.2), (x - 0.5, y, z0 + h - 0.16), 0.025, M['iron'], bevel=0)    # the rope that holds the back arm
    F.beam((x, y, z0 + h + 0.2), (tipx, y, tipz + 0.15), 0.03, M['iron'], bevel=0)     # the back stay
    F.beam((x, y, z0 + h - 0.02), (x, y, z0 + h + 0.22), 0.04, M['iron'], bevel=0)
    F.cyl(tipx, y, tipz - 0.03, 0.1, 0.1, 0.1, M['iron'], seg=16)                      # the pulley
    zl = z0 - 0.2                                                                      # the load's top
    with F.anim('hoist_rope', 'frameRope', pivot=(tipx, y, tipz), amp=0.12, period=9.0, extra=(0, 1)):   # top fixed, the rope pays out
        F.beam((tipx, y, tipz), (tipx, y, zl + 0.3), 0.025, M['iron'], bevel=0)
    with F.anim('hoist', 'frameLoad', pivot=(tipx, y, tipz), amp=0.12, period=9.0, extra=(0, 1)):         # only the load moves
        F.ellipsoid(tipx, y, zl + 0.28, 0.05, 0.05, 0.05, M['iron'], seg=8, rings=6)
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):                          # slings to the crate's corners
            F.beam((tipx, y, zl + 0.28), (tipx + sx * 0.17, y + sy * 0.13, zl + 0.04), 0.02, M['iron'], bevel=0)
        zc_ = zl - 0.1                                   # a bundle of squared timbers, two layers, two iron straps
        for off in (-0.1, 0.0, 0.1):
            F.rbox((tipx, y + off, zc_ - 0.05), (0.52, 0.095, 0.095), (0, 0, 0), M['planks'], bevel=0.008)
            F.rbox((tipx + 0.262, y + off, zc_ - 0.05), (0.02, 0.085, 0.085), (0, 0, 0), M['log_end'], bevel=0)
        for off in (-0.05, 0.05):
            F.rbox((tipx - 0.02, y + off, zc_ + 0.045), (0.5, 0.095, 0.095), (0, 0, 0), M['planks'], bevel=0.008)
            F.rbox((tipx + 0.24, y + off, zc_ + 0.045), (0.02, 0.085, 0.085), (0, 0, 0), M['log_end'], bevel=0)
        for dx_ in (-0.14, 0.14):
            F.box(tipx + dx_, y, zc_ - 0.105, 0.035, 0.33, 0.25, M['iron'], bevel=0.003)


def turret(M, x, y, zb, s=0.62, h=0.95):
    """The bell turret on the ridge: a plaster box with timber corners, an arched window
    on every side, a pyramid roof and a purple flag."""
    hs = s / 2
    F.box(x, y, zb, s, s, h, M['plaster'], bevel=0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            F.beam((x + sx * hs, y + sy * hs, zb), (x + sx * hs, y + sy * hs, zb + h), 0.1, M['timber'])
    for z in (zb + 0.03, zb + h * 0.5, zb + h - 0.05):
        for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            F.beam((x + a[0] * hs, y + a[1] * hs, z), (x + b[0] * hs, y + b[1] * hs, z), 0.08, M['timber'])
    for face, fixed, a in (('s', y - hs, x), ('n', y + hs, x), ('e', x + hs, y), ('w', x - hs, y)):
        arched_window(M, face, fixed, a, zb + h * 0.72, w=0.17, h=0.28, lit=True)
    # the pyramid roof
    rh = 0.75
    ob = F.cyl(0, 0, zb + h, (hs + 0.12) * math.sqrt(2), 0.01, rh, M['roof'], seg=4, uv=True)
    ob.rotation_euler = (0, 0, math.pi / 4)
    ob.location = (x, y, 0)
    zt = zb + h + rh
    F.beam((x, y, zt - 0.02), (x, y, zt + 0.7), 0.03, M['timber'], bevel=0)
    F.ellipsoid(x, y, zt + 0.72, 0.04, 0.04, 0.05, M['gold'])
    FK.wave_flag(M, 'turretflag', x, y, zt + 0.66, L=0.46, h=0.28)


def landing_and_stair(M, zdoor):
    """The upper door's wooden landing at the south-west corner of the hall and the stair that
    runs ALONG the south wall (rising to the west) down to its foot over the gate cell: solid
    steps, two stringers with a handrail, a post frame with braces under the landing."""
    xa, xb = DOOR_A - 0.4, STAIR_X0 + 0.02
    ya, yb = LAND_Y0, HY0 + 0.02
    zt = zdoor - 0.02                                   # the landing's top
    F.box((xa + xb) / 2, (ya + yb) / 2, zt - 0.1, xb - xa, yb - ya, 0.1, M['planks'], bevel=0.005)
    for y in (ya + 0.045, yb - 0.045):                   # frame beams: outer faces on the deck's edge, corners flush
        F.beam((xa, y, zt - 0.16), (xb, y, zt - 0.16), 0.09, M['timber'])
    for x in (xa + 0.045, xb - 0.045):
        F.beam((x, ya, zt - 0.16), (x, yb, zt - 0.16), 0.09, M['timber'])
    # support posts and cross braces (the picture's open lattice)
    for x in (xa + 0.07, xb - 0.07):
        for y in (ya + 0.07, yb - 0.12):
            F.beam((x, y, G), (x, y, zt - 0.16), 0.11, M['timber'])
    for x in (xa + 0.07, xb - 0.07):
        F.beam((x, ya + 0.07, G + 0.08), (x, yb - 0.12, zt - 0.2), 0.05, M['timber'])
        F.beam((x, yb - 0.12, G + 0.08), (x, ya + 0.07, zt - 0.2), 0.05, M['timber'])
    F.beam((xa + 0.07, ya + 0.07, G + 0.08), (xb - 0.07, ya + 0.07, zt - 0.2), 0.05, M['timber'])
    F.beam((xb - 0.07, ya + 0.07, G + 0.08), (xa + 0.07, ya + 0.07, zt - 0.2), 0.05, M['timber'])
    # the railing: west side, south side; the east side stays open where the stair leaves
    rz = zt + 0.4
    c = 0.035                                            # rail centre line: the rails' outer faces lie on the deck's edge
    for (x0_, y0_, x1_, y1_) in ((xa + c, ya + c, xa + c, yb - 0.05), (xa + c, ya + c, xb - 0.04, ya + c)):
        n = 5
        for k in range(n + 1):
            px, py = x0_ + (x1_ - x0_) * k / n, y0_ + (y1_ - y0_) * k / n
            F.beam((px, py, zt), (px, py, rz), 0.06, M['timber'])
        sx_, sy_ = (xa, ya) if x0_ == x1_ else (xa, ya)
        # the corner end runs out to the deck's corner, so the two handrails meet as one solid square
        bx0, by0 = (x0_, ya) if x0_ == x1_ else (xa, y0_)
        F.beam((bx0, by0, rz), (x1_, y1_, rz), 0.07, M['timber'])
        F.beam((bx0, by0, zt + 0.17), (x1_, y1_, zt + 0.17), 0.05, M['timber'])
    # the steps along x, from the landing's east edge down to the foot
    n = 9
    run = (STAIR_X0 - STAIR_X1) / n
    rise = (zt - G) / (n + 1)
    sw = 0.17                                           # half the stair width
    for i in range(n):                                  # open treads: nothing under them but the stringers
        xc = STAIR_X0 + 0.02 - (i + 0.5) * run
        F.box(xc, STAIR_Y, zt - (i + 1) * rise - 0.05, run + 0.004, 2 * sw, 0.05, M['planks'], bevel=0.004)
    for g in (-1, 1):
        y = STAIR_Y + g * (sw + 0.04)
        F.beam((STAIR_X0 + 0.02, y, zt - 0.02), (STAIR_X1, y, G + 0.02), 0.08, M['timber'])
        F.beam((STAIR_X0, y, zt + 0.4), (STAIR_X1 + 0.04, y, G + 0.4), 0.06, M['timber'])
        for k in (0, 2, 4, 6, 8):
            xk = STAIR_X0 - (STAIR_X0 - STAIR_X1) * (k + 0.5) / n
            zk = zt - (zt - G) * (k + 1) / (n + 1)
            F.beam((xk, y, zk), (xk, y, zk + 0.4), 0.06, M['timber'])


def build():
    random.seed(11)
    M = mats()
    C.vivid(M)
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    M['blueprint'] = F.plain('blueprint', '#6fa3d6', rough=0.8, bump=0.05, vary=0.05)
    M['block'] = F.plain('block', '#c9cdd1', rough=0.8, bump=0.45, bump_scale=45, vary=0.07, speck='#aeb3b8')
    M['timber'] = F.tex_mat('timber', 'weathered_planks', 0.7, tint=(1.45, 0.92, 0.58), sat=1.15, val=0.95, nstr=0.9, vary=0.12)
    M['thatch'] = F.plain('thatch', '#a9803f', rough=0.95, bump=0.8, bump_scale=60, vary=0.25)
    M['water'] = F.plain('water', '#2fa6cc', rough=0.1, bump=0.0, vary=0.0)
    M['void'] = F.plain('void', '#140d0a', rough=0.9, bump=0.0, vary=0.02)

    global CHIMNEY
    T.PITCH = 42.0
    T.BASE_H = BASE
    zdoor = G + BASE

    # ── the long hall (west edge), ridge along y; the upper door at the south-west corner ─────
    ridge = T.wing(M, HX0, HX1, HY0, HY1, 'y', tall=TALL, wstep=2.2, jstep=0.2, oh=0.12, oe=0.06,
                   win_dz=0.5, dormers=[(-1.75, 'e'), (1.3, 'e')], dormer_drop=0.3, dormer_h=0.34,
                   jskip_e=[(CY0 - 0.1, CY1 + 0.1)], jskip_s=[(DOOR_A - 0.45, DOOR_A + 0.45)],
                   skip=[('e', (CY0 + CY1) / 2, 1.4), ('s', DOOR_A, 0.6), ('n', (HX0 + HX1) / 2, 1.0)],
                   skip_up=[('s', DOOR_A, 0.3), ('e', (CY0 + CY1) / 2, 1.4), ('n', (HX0 + HX1) / 2, 1.0)],
                   extra_holes=[('s', DOOR_A, 0.46)], stone_skip=[('s', DOOR_A, 0.6), ('e', GATE_Y, 0.5), ('n', (HX0 + HX1) / 2, 1.0)])
    # the dormers overhang the eave: two diagonal struts each, from the wall up under the dormer's front
    tp_ = math.tan(math.radians(42.0))
    d_ = 0.18 * (HX1 - HX0)
    drop_ = 0.3
    xf_ = (HX0 + HX1) / 2 + d_ + drop_ / tp_ + 0.32                              # the dormer's front plane
    zb_ = ridge - (d_ + 0.32) * tp_ - 0.02 - drop_ - 0.1                          # the underside of its front wall
    for a_ in (-1.75, 1.3):
        for g_ in (-1, 1):
            ya_ = a_ + g_ * 0.09                                                # a little inside the dormer's edges
            F.beam((HX1 + 0.035, ya_, zb_ - 0.52), (xf_ - 0.17, ya_, zb_ + 0.03), 0.05, M['timber'])   # steep, standing clear of the wall
        F.beam((xf_ - 0.03, a_ - 0.14, zb_ - 0.01), (xf_ - 0.03, a_ + 0.14, zb_ - 0.01), 0.05, M['timber'])
    # the upper door, big like the picture's
    F.door(M, 's', HY0, DOOR_A, 0.34, 0.66, zdoor, step='planks')
    F.lantern(M, 's', HY0, DOOR_A + 0.3, zdoor + 0.5)
    F.lantern(M, 's', HY0, DOOR_A - 0.3, zdoor + 0.5)
    landing_and_stair(M, zdoor)

    # ── the cross wing, lower, its gable to the yard ──────────────────────────────────────
    T.PITCH = 50.0
    F.WALL_EXTRA['e'] = {'ext': 0.3, 'nomid': True, 'center': (CY0 + CY1) / 2, 'half': (CY1 - CY0) / 2, 'tan': math.tan(math.radians(50.0))}
    T.wing(M, CX0, CX1, CY0, CY1, 'x', tall=0.35, wstep=0.9, jstep=0.2, oh=0.12,
           dormers=[], win_dz=0.27, doors=[('e', MAIN_Y, 0.38, 0.62)], jskip_w=[(CY0 - 0.1, CY1 + 0.1)], jskip_s=[(CX0 - 0.1, CX1 + 0.1)],
           skip=[('w', (CY0 + CY1) / 2, 9), ('s', -0.9, 0.45), ('n', -0.9, 0.45)],
           skip_up=[('w', (CY0 + CY1) / 2, 9), ('e', (CY0 + CY1) / 2, 9), ('s', -0.9, 0.45), ('n', -0.9, 0.45)])
    F.WALL_EXTRA.clear()
    T.PITCH = 42.0

    # ── the bell turret and the chimney ───────────────────────────────────────────────────
    turret(M, (HX0 + HX1) / 2 - 0.37, HY0 + 0.8, ridge - 0.55, h=1.3)
    F.chimney(M, (HX0 + HX1) / 2, HY1 - 0.7, ridge - 0.25, 0.55)
    CHIMNEY = ((HX0 + HX1) / 2, HY1 - 0.7, ridge - 0.25 + 0.55 + 0.13)

    # ── the tower with the crane ──────────────────────────────────────────────────────────
    tower(M)
    scaffold(M, TX1, TX1 + 0.5, TY0 + 0.25, TY1 - 0.15, [0.9, 1.8, 2.7], lad=(TX1 + 0.36, TY0 + 0.1, 0.0),
             wall='w', items=[('bucket', TX1 + 0.3, TY0 + 0.5, 0), ('crate', TX1 + 0.3, TY1 - 0.4, 1),
                              ('bucket', TX1 + 0.3, TY0 + 0.8, 2)])
    # ── the thatched plan shed ────────────────────────────────────────────────────────────
    shed(M)
    barn_gate(M)

    # ── the path: gate to the foot of the stair ───────────────────────────────────────────
    ex, ey = F.entrance_point(W, H, *ENTRANCE[0])             # road 1: from the east edge straight to the main door
    sx, sy = F.entrance_point(W, H, *ENTRANCE[1])             # road 2: from the front, meets road 1, runs on to the barn gate
    F.cobble_path(M, [(ex, ey), (CX1 + 0.08, MAIN_Y)], seed=6)
    F.cobble_path(M, [(sx, sy), (sx, MAIN_Y)], seed=7)
    F.cobble_path(M, [(sx, MAIN_Y), (sx, GATE_Y), (HX1, GATE_Y)], seed=8)
    F.cobble_path(M, [(sx, STAIR_Y), (STAIR_X1 + 0.1, STAIR_Y)], seed=9)          # the branch to the stair foot

    # ── the yard (positions read off the picture) ─────────────────────────────────────────
    beam_stack(M, 1.0, 0.75, 1.2, 5, t=0.11, axis='x')
    pallet_blocks(M, 1.0, -2.9, 2, 2, 2, seed=3)
    pallet_blocks(M, 1.9, -2.85, 2, 2, 2, seed=4)
    pallet_blocks(M, 2.0, 1.2, 2, 2, 1, seed=5)
    hand_cart(M, -0.6, -1.65, 3.89, s=2.1)
    stone_block(M, 2.1, 0.5, s=(0.4, 0.3, 0.3), rot=0.5, mat='rock')
    trestle(M, 0.8, -2.0, 0.35)
    trestle(M, 0.95, -0.8, 1.2)
    store_room(M, CX1 - 0.09, 0.68)
    F.barrel(M, 1.9, -0.5, r=0.14, h=0.34)
    F.barrel(M, 2.12, -0.72, r=0.14, h=0.34)
    bucket(M, 0.38, 0.3)
    bucket(M, 0.7, 0.35)
    F.crate(M, 2.2, -2.1, 0.22, 0.3)
    F.bush(M, -2.3, -3.2, 0.14, 3, ['fl_white'])
    F.bush(M, 0.4, -2.6, 0.12, 6, ['fl_yel'])
    F.flower_patch(M, -2.0, -3.4, 5, ['fl_white', 'fl_pink'], 6)
    F.flower_patch(M, 0.7, -3.3, 5, ['fl_yel', 'fl_red'], 7)
    F.flower_patch(M, 2.1, -3.3, 4, ['fl_yel', 'fl_white'], 8)
    C.climber(M, 'w', HX0, 0.0, 0.9, 1)
    C.climber(M, 'w', HX0, 1.2, 0.8, 4)
    C.climber(M, 'w', TX0, 2.6, 1.4, 3)
    import os
    if os.environ.get("BC_GUIDES"):                    # corner markers for the overlay check, never shipped
        M["guide"] = F.plain("guide", "#ff00ff", rough=0.5, bump=0.0, vary=0.0)
        for gx in (-W / 2, W / 2):
            for gy in (-H / 2, H / 2):
                F.box(gx, gy, G, 0.12, 0.12, 0.5, M["guide"], bevel=0)
    return M
