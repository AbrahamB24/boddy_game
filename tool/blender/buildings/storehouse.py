"""The Storehouse (id storehouse), 1:1 after the user's concept picture (2026-12-17).
Four half-timbered warehouses with parallel red-tiled gable roofs side by side, a wooden loading
deck with railing along the four barn doors, a ramp down to the yard, a gallows crane in front,
an open lean-to shed along the east side, a bell turret on the ridge, a covered wagon with a horse.
5 x 5 tiles. The picture is the measure: positions were read off it with a ground grid laid over
(plot corners left (125,455) / bottom (640,730) / right (1218,458) in the 1344 px image).

Layout (x east, y north; the camera looks from +x/-y). Screen: left corner = (-2.5,-2.5), bottom
corner = (2.5,-2.5), right corner = (2.5,2.5).

  four halls x = -2.4 .. 1.02, ridges along y, the gables with the barn doors face south
  deck (z 0.26) in front of halls 1-3 with a railing, the ramp runs east from it to the yard
  the crane stands in front of the deck, its boom reaches over the deck
  lean-to (east, x 1.02 .. 1.8) full of goods; wagon + horse east of it; goods scattered in the yard
  bell turret with a banner on the ridge of hall 2, two chimneys

Moving parts: the crane's hook rides up and down, the bell swings, the banner waves, plants sway,
lit windows and lanterns glow by themselves.
"""
import math
import random

from fw_kit import *  # noqa: F401,F403
from camp_kit import wheel, wheelbarrow, dirt  # noqa: F401
import fw_kit as F
import civic_kit as C
import era1_common as E
import town_kit as T

ID = 'storehouse'
W, H = 5, 5
ENTRANCE = [('e', 1), ('n', 0), ('n', 1), ('n', 2), ('n', 3)]   # the ramp to the east edge + every back door, each over its own cell
CHIMNEY = (-0.26, 1.6, G + 2.1)      # z set by build() from the real ridge
HEADROOM = 1.0                       # minimum only: the frame grows to hold the model; higher values only shipped an empty band (2026-12-25)
# cells the monsters may walk (grid x from the west, y from the NORTH): the ramp foot at the east edge
WALKWAY_TO = [(3, 3), (4, 3), (0, 0), (1, 0), (2, 0), (3, 0)]   # the ramp and the four back roads

PITCH = 50.0
EAVE = 1.1                            # wall height of every hall
# the four halls side by side, x edges (all on whole voxels)
XS = [F.on_grid(v) for v in (-2.46, -1.54, -0.62, 0.30, 1.22)]
HY0, HY1 = F.on_grid(-0.575), F.on_grid(1.955)   # the halls, moved south so the ramp is centred on a cell (y = -1.0)
DY = HY0 + 0.35                         # how far everything on the halls moved (-0.225)
DOOR_W, DOOR_H = 0.5, 0.5
DECK_Z = 0.26                         # the loading deck's top
DECK_X0, DECK_X1 = -2.45, XS[4]
DECK_Y0 = -1.425                       # its front edge (0.85 deep: the ramp is exactly as wide)
CRANE_POSES, CRANE_SWING = 1, 0.0    # the crane never turns (user review 2026-12-23): one pose, only the load goes up and down
CRANE_PERIOD, CRANE_LIFT = 18.0, 0.2  # seconds per slew cycle, the load's travel in tiles
RAMP_Y = (DECK_Y0 + HY0) / 2          # ramp centre line = the deck centre
RAMP_W = HY0 - DECK_Y0                # as wide as the deck is deep
RAMP_L = 2.5 - XS[4]                   # the ramp runs to the plot edge: it IS the road connection
CRANE = (-0.85, -2.05)                # the gallows foot, on its turntable, clear of the deck
LEAN = (XS[4], 1.95, -0.15 + DY, 1.9)     # x0 (wall), x1 (posts), y0, y1


def xc(k):
    return (XS[k] + XS[k + 1]) / 2


# ── small parts ──────────────────────────────────────────────────────────────────────────
def pallet(M, x, y, w=0.3, d=0.24, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)

    def at(u, v):
        return (x + c * u - s * v, y + s * u + c * v)
    for v in (-d / 2 + 0.03, 0.0, d / 2 - 0.03):
        p = at(0, v)
        F.rbox((p[0], p[1], G + 0.02), (w, 0.04, 0.04), (0, 0, rot), M['timber'], bevel=0.003)
    for u in (-w / 2 + 0.03, -w / 4, 0.0, w / 4, w / 2 - 0.03):
        p = at(u, 0)
        F.rbox((p[0], p[1], G + 0.055), (0.05, d, 0.03), (0, 0, rot), M['planks'], bevel=0.003)


def sack_at(M, x, y, z, rot=0.0, s=1.0):
    F.ellipsoid(x, y, z + 0.05 * s, 0.095 * s, 0.06 * s, 0.05 * s, M['sack'], egg=0.2, tilt=(0, 0, rot))


def sack_pile(M, x, y, nx=2, ny=2, layers=3, rot=0.0, pal=True):
    """Sacks stacked in layers on a pallet, every layer turned a little."""
    c, s = math.cos(rot), math.sin(rot)
    w, d = nx * 0.2 + 0.04, ny * 0.13 + 0.04
    z0 = G
    if pal:
        pallet(M, x, y, w, d, rot)
        z0 = G + 0.075
    for k in range(layers):
        n_x = max(1, nx - (k // 2))
        for i in range(n_x):
            for j in range(ny):
                u = (i - (n_x - 1) / 2) * 0.2
                v = (j - (ny - 1) / 2) * 0.13
                sack_at(M, x + c * u - s * v, y + s * u + c * v, z0 + k * 0.085, rot + (0.15 if (i + j + k) % 2 else -0.1))


def crate_pyr(M, x, y, n=3, s=0.17, rot=0.0):
    """A pyramid of crates (n on the bottom row)."""
    c, sn = math.cos(rot), math.sin(rot)
    for j in range(n):
        for i in range(n - j):
            u = (i - (n - j - 1) / 2) * s * 1.04
            F.crate(M, x + c * u, y + sn * u, s, rot, z=G + j * s)


def crate_block(M, x, y, nx=2, ny=2, nz=2, s=0.17, rot=0.0):
    c, sn = math.cos(rot), math.sin(rot)
    for k in range(nz):
        for i in range(nx):
            for j in range(ny):
                u = (i - (nx - 1) / 2) * s * 1.04
                v = (j - (ny - 1) / 2) * s * 1.04
                F.crate(M, x + c * u - sn * v, y + sn * u + c * v, s, rot, z=G + k * s)


def coil(M, x, y, r=0.075, layers=3):
    """A coiled rope: rings of short beams, a little smaller on every layer."""
    for k in range(layers):
        n = 14
        rr = r - k * 0.004
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            F.beam((x + rr * math.cos(a0), y + rr * math.sin(a0), G + 0.02 + k * 0.034),
                   (x + rr * math.cos(a1), y + rr * math.sin(a1), G + 0.02 + k * 0.034), 0.04, M['straw'], bevel=0.004)
    F.cyl(x, y, G, r * 0.55, r * 0.55, 0.05, M['straw'], seg=10)


def barrel_group(M, pts, r=0.085, h=0.2):
    for (x, y) in pts:
        F.barrel(M, x, y, r=r, h=h)

# ── hollow halls: a real room behind every barn door ─────────────────────────────────────
def _sub_box(p, c):
    """The box p (x0, x1, y0, y1, z0, z1) minus the box c: up to six boxes."""
    ix0, ix1 = max(p[0], c[0]), min(p[1], c[1])
    iy0, iy1 = max(p[2], c[2]), min(p[3], c[3])
    iz0, iz1 = max(p[4], c[4]), min(p[5], c[5])
    if ix0 >= ix1 or iy0 >= iy1 or iz0 >= iz1:
        return [p]
    out = []
    if p[0] < ix0:
        out.append((p[0], ix0, p[2], p[3], p[4], p[5]))
    if ix1 < p[1]:
        out.append((ix1, p[1], p[2], p[3], p[4], p[5]))
    if p[2] < iy0:
        out.append((ix0, ix1, p[2], iy0, p[4], p[5]))
    if iy1 < p[3]:
        out.append((ix0, ix1, iy1, p[3], p[4], p[5]))
    if p[4] < iz0:
        out.append((ix0, ix1, iy0, iy1, p[4], iz0))
    if iz1 < p[5]:
        out.append((ix0, ix1, iy0, iy1, iz1, p[5]))
    return out


ROOM_IN = 0.07            # side wall thickness of a room
ROOM_FRONT = 0.07         # the front wall is thin: the room starts right behind the door
ROOM_LEN = 1.05           # how deep the room goes behind the front wall


def hollow_hall(M, k, eave):
    """The plaster body of hall k with a room cut out behind its south door and behind its
    north door (a slot through the front wall, then a wider room), and the rooms furnished."""
    x0, x1 = XS[k], XS[k + 1]
    y0, y1 = HY0, HY1
    zpl = G + F.DIM['plinth']
    ze = G + F.on_grid(EAVE)
    xd = xc(k)
    zs, zn = G + DECK_Z, G + 0.105
    rh = DOOR_H + 0.1
    cuts = []
    rooms = []
    for face, zf in (('s', zs), ('n', zn)):
        sgn = 1 if face == 's' else -1                        # which way is INTO the hall
        yf = y0 if face == 's' else y1
        ya, yb = yf + sgn * ROOM_FRONT, yf + sgn * (ROOM_FRONT + ROOM_LEN)
        slot = (xd - DOOR_W / 2, xd + DOOR_W / 2, min(yf - sgn * 0.03, ya), max(yf - sgn * 0.03, ya), zf, zf + DOOR_H)
        room = (x0 + ROOM_IN, x1 - ROOM_IN, min(ya, yb), max(ya, yb), zf, zf + rh)
        cuts += [slot, room]
        rooms.append((face, sgn, yf, zf))
    pieces = [(x0, x1, y0, y1, zpl, ze)]
    for c in cuts:
        nxt = []
        for p in pieces:
            nxt += _sub_box(p, c)
        pieces = nxt
    for p in pieces:
        F.box((p[0] + p[1]) / 2, (p[2] + p[3]) / 2, p[4], p[1] - p[0], p[3] - p[2], p[5] - p[4], M['plaster'], bevel=0)
    for face, sgn, yf, zf in rooms:
        furnish_room(M, x0, x1, xd, yf, sgn, zf, (k + (face == 'n')) % 3)


def furnish_room(M, x0, x1, xd, yf, sgn, zf, kind=0):
    """Plank floor, ceiling beams, hanging lamps, goods along the walls: you can look in."""
    def Y(t):
        return yf + sgn * t
    xm = (x0 + x1) / 2
    ya, yb = Y(ROOM_FRONT), Y(ROOM_FRONT + ROOM_LEN)
    F.box(xm, (Y(0.0) + yb) / 2, zf, x1 - x0 - 2 * ROOM_IN, abs(yb - Y(0.0)), 0.014, M['planks'], bevel=0)
    rh = DOOR_H + 0.1
    wl = x1 - x0 - 2 * ROOM_IN
    ln = abs(yb - ya)
    F.box(x0 + ROOM_IN + 0.007, (ya + yb) / 2, zf, 0.014, ln, rh, M['inside'], bevel=0)      # warm plank lining on the walls
    F.box(x1 - ROOM_IN - 0.007, (ya + yb) / 2, zf, 0.014, ln, rh, M['inside'], bevel=0)
    F.box(xm, yb - sgn * 0.007, zf, wl, 0.014, rh, M['inside'], bevel=0)
    F.box(xm, (ya + yb) / 2, zf + rh - 0.014, wl, ln, 0.014, M['inside'], bevel=0)
    for i in range(1, 6):                                                                  # plank seams on the back wall
        F.box(x0 + ROOM_IN + wl * i / 6, yb - sgn * 0.016, zf, 0.014, 0.012, rh, M['timber'], bevel=0)
    zc = zf + DOOR_H + 0.1                                       # the ceiling
    for t in (0.45, 0.85, 1.2):                                  # ceiling beams
        F.beam((x0 + ROOM_IN, Y(t), zc - 0.025), (x1 - ROOM_IN, Y(t), zc - 0.025), 0.05, M['timber'])
    for t in (0.6, 1.0):                                         # hanging lamps (they light the room warm)
        F.beam((xm, Y(t), zc - 0.05), (xm, Y(t), zc - 0.13), 0.014, M['iron'], bevel=0)
        F.ellipsoid(xm, Y(t), zc - 0.17, 0.055, 0.055, 0.065, M['room_glow'], seg=10, rings=6)
    z1 = zf + 0.014
    if kind == 1:                                    # a grain store: sack stacks and a barrel row
        for j in range(3):
            for i in range(3 - j):
                sack_at(M, xm - 0.17 + 0.02 * j, Y(0.3 + 0.2 * i + 0.1 * j), z1 + j * 0.085, 0.2 * i)
        for i in range(4):
            F.barrel(M, xm + 0.2, Y(0.28 + 0.18 * i), r=0.07, h=0.17, z=z1)
        F.barrel(M, xm + 0.2, Y(0.37), r=0.06, h=0.14, z=z1 + 0.17)
        sack_at(M, xm, Y(1.05), z1, 0.4)
        return
    if kind == 2:                                    # a shelf store: two walls of boards with jars and bales
        for side in (-1, 1):
            sx = xm + side * 0.21
            for t in (0.22, 0.95):
                F.box(sx, Y(t), z1, 0.035, 0.035, 0.52, M['timber'], bevel=0)
            for lvl in range(3):
                zz = z1 + 0.08 + lvl * 0.18
                F.box(sx, Y(0.585), zz, 0.15, 0.76, 0.025, M['planks'], bevel=0)
                for i in range(4):
                    key = ('clay', 'linen', 'sack', 'planks')[(i + lvl + (side > 0)) % 4]
                    F.box(sx, Y(0.32 + 0.18 * i), zz + 0.025, 0.09, 0.1, 0.07 + 0.02 * ((i + lvl) % 2), M[key], bevel=0.006)
        F.barrel(M, xm, Y(1.05), r=0.075, h=0.18, z=z1)
        return
    F.crate(M, xm - 0.13, Y(0.26), 0.17, 0.0, z=z1)              # crates right behind the door, stacked
    F.crate(M, xm - 0.13, Y(0.26), 0.15, 0.2, z=z1 + 0.17)
    F.crate(M, xm - 0.13, Y(0.26), 0.13, 0.1, z=z1 + 0.32)
    F.crate(M, xm - 0.15, Y(0.52), 0.16, 0.3, z=z1)
    F.crate(M, xm - 0.15, Y(0.52), 0.13, 0.0, z=z1 + 0.16)
    for j in range(2):                                           # sacks along the east wall
        for i in range(3):
            sack_at(M, xm + 0.22, Y(0.3 + 0.2 * i), z1 + j * 0.085, 0.3 * i)
    F.barrel(M, xm - 0.05, Y(0.85), r=0.065, h=0.16, z=z1)       # barrels further in
    F.barrel(M, xm + 0.14, Y(0.95), r=0.06, h=0.15, z=z1)
    F.crate(M, xm - 0.2, Y(1.02), 0.15, 0.1, z=z1)               # at the back: a crate and a sack
    sack_at(M, xm + 0.05, Y(1.05), z1, 0.4)



def barn_door(M, xd, fixed, z0, w=DOOR_W, h=DOOR_H, goods=True, face='s'):
    P, D = F.P, F.D
    out = -1 if face == 's' else 1             # which way the door looks (south = -y, north = +y)
    for sg in (-1, 1):
        F.rbox(P(face, fixed, xd + sg * (w / 2 + 0.04), z0 + h / 2 + 0.03, 0.03), D(face, 0.08, 0.06, h + 0.06), (0, 0, 0), M['timber'], bevel=0.003)
    F.rbox(P(face, fixed, xd, z0 + h + 0.04, 0.03), D(face, w + 0.2, 0.06, 0.08), (0, 0, 0), M['timber'], bevel=0.003)
    F.rbox(P(face, fixed, xd, z0 + 0.012, 0.07), D(face, w + 0.16, 0.14, 0.024), (0, 0, 0), M['stone'], bevel=0.003)
    # the folded leaves lie flat against the wall beside the opening (hinged at the jambs), so
    # the room stays open to view; plank leaf with two iron straps and a timber stile
    for sg in (-1, 1):
        a_l = xd + sg * (w / 2 + 0.04 + 0.04 + 0.06)
        F.rbox(P(face, fixed, a_l, z0 + h / 2, 0.034), D(face, 0.12, 0.03, h - 0.02), (0, 0, 0), M['planks'], bevel=0.003)
        for zz in (0.2, 0.78):
            F.rbox(P(face, fixed, a_l, z0 + h * zz, 0.056), D(face, 0.11, 0.02, 0.03), (0, 0, 0), M['iron'], bevel=0)
        F.rbox(P(face, fixed, a_l + sg * 0.054, z0 + h / 2, 0.052), D(face, 0.02, 0.026, h - 0.02), (0, 0, 0), M['timber'], bevel=0)
    F.lantern(M, face, fixed, xd + w / 2 + 0.12, z0 + h + 0.12)


# ── the warehouse windows: small and sturdy, no flower boxes (these are stores, not homes) ──
def store_window(M, face, fixed, a, zc, kind='bars', w=0.13, h=0.16):
    """A storehouse opening: 'bars' = a dark slit behind three iron bars in a timber frame,
    'hatch' = a closed plank hatch with two iron straps. Every part stands proud of the wall."""
    P, D = F.P, F.D
    if kind == 'bars':
        F.rbox(P(face, fixed, a, zc, 0.012), D(face, w, 0.02, h), (0, 0, 0), M['win_glow'], bevel=0)
        for k in (-1, 0, 1):
            F.rbox(P(face, fixed, a + k * w * 0.3, zc, 0.034), D(face, 0.022, 0.022, h), (0, 0, 0), M['iron'], bevel=0)
    else:
        F.rbox(P(face, fixed, a, zc, 0.012), D(face, w, 0.02, h), (0, 0, 0), M['win_glow'], bevel=0)   # lit opening
        F.rbox(P(face, fixed, a, zc + h * 0.25, 0.03), D(face, w, 0.036, h * 0.5), (0, 0, 0), M['planks'], bevel=0.003)  # shutter, upper half
        F.rbox(P(face, fixed, a, zc + h * 0.25, 0.052), D(face, w, 0.02, 0.03), (0, 0, 0), M['iron'], bevel=0)
        for k in (-1, 1):
            F.rbox(P(face, fixed, a + k * w * 0.3, zc - h * 0.25, 0.034), D(face, 0.022, 0.022, h * 0.5), (0, 0, 0), M['iron'], bevel=0)
    for sg in (-1, 1):                                                       # the timber frame
        F.rbox(P(face, fixed, a + sg * (w / 2 + 0.018), zc, 0.026), D(face, 0.036, 0.052, h + 0.07), (0, 0, 0), M['timber'], bevel=0.002)
    for sz in (-1, 1):
        F.rbox(P(face, fixed, a, zc + sz * (h / 2 + 0.018), 0.026), D(face, w + 0.07, 0.052, 0.036), (0, 0, 0), M['timber'], bevel=0.002)


def store_win_hole(w=0.13):
    return w + 0.12


def loft_door(M, fixed, a, z0, w=0.18, h=0.22):
    """The loft hatch in a dormer on an east slope: a dark opening, a timber frame, two plank
    leaves swung open and a hoist beam with a hook above it."""
    P, D = F.P, F.D
    face = 'e'
    F.rbox(P(face, fixed, a, z0 + h / 2, 0.012), D(face, w, 0.02, h), (0, 0, 0), M['void'], bevel=0)
    for sg in (-1, 1):
        F.rbox(P(face, fixed, a + sg * (w / 2 + 0.02), z0 + h / 2 + 0.02, 0.026), D(face, 0.04, 0.052, h + 0.04), (0, 0, 0), M['timber'], bevel=0.002)
    F.rbox(P(face, fixed, a, z0 + h + 0.02, 0.026), D(face, w + 0.08, 0.052, 0.04), (0, 0, 0), M['timber'], bevel=0.002)
    th = math.radians(75)
    l = w / 2
    for sg in (-1, 1):
        hy = a + sg * w / 2
        cx = fixed + 0.05 + math.sin(th) * l / 2
        cy = hy - sg * math.cos(th) * l / 2
        F.rbox((cx, cy, z0 + h / 2), (0.026, l, h - 0.02), (0, 0, sg * th), M['planks'], bevel=0.002)
    F.rbox(P(face, fixed, a, z0 + 0.012, 0.05), D(face, w + 0.04, 0.1, 0.024), (0, 0, 0), M['stone'], bevel=0.002)


def store_dormer(M, x, y, z, w=0.3, hgt=0.34, depth=0.2, oe=0.04):
    """A dormer of the storehouse on an east slope: plaster front, timber frame, a LOFT HATCH
    instead of a window, a tiled gable roof. Same build as town_kit.dormer."""
    fixed = x + depth
    a0, a1 = y - w / 2, y + w / 2
    F.box((x + fixed) / 2 - 0.04, y, z - 0.1, depth + 0.08, w, hgt + 0.1, M['plaster'], bevel=0.005)
    F.wall_frame(M, 'e', fixed, a0, a1, z + 0.01, z + hgt, 2, holes=[(y, 0.22)])
    loft_door(M, fixed, y, z + 0.02)
    F.gable_wall(M, 'e', fixed, a0, a1, z + hgt)
    F.gable_roof(M, x + (depth - 0.08) / 2 - 0.04, y, z + hgt, depth + 0.1, w, 'x', M['roof'], oh=0.05, oe=oe)


# ── the roof hatches and the bell turret ─────────────────────────────────────────────────
def roof_hatch(M, xc_, y, zr, kind='louver'):
    """A little hatch lying on the east slope: a timber frame with louvre slats or a dark slot."""
    p = math.radians(PITCH)
    tp = math.tan(p)
    d = 0.14
    zs = zr - d * tp
    nx, nz = math.sin(p), math.cos(p)
    cx, cz = xc_ + d + nx * 0.03, zs + nz * 0.03
    F.rbox((cx, y, cz), (0.22, 0.28, 0.04), (0, p, 0), M['timber'], bevel=0.004)
    if kind == 'louver':
        for k in range(4):
            u = (k - 1.5) * 0.045
            px = cx + math.cos(p) * u + nx * 0.03
            pz = cz - math.sin(p) * u + nz * 0.03
            F.rbox((px, y, pz), (0.03, 0.22, 0.016), (0, p + 0.45, 0), M['planks'], bevel=0.002)
    else:
        F.rbox((cx + nx * 0.022, y, cz + nz * 0.022), (0.12, 0.2, 0.03), (0, p, 0), M['void'], bevel=0)


def belfry(M, x, y, zr, lift=0.12):
    """The bell turret on the ridge: an open timber frame on a deck with a swinging bell, a
    timber pyramid roof, a flag pole with a purple banner."""
    tp = math.tan(math.radians(PITCH))
    zd = zr + 0.06 + lift                            # the deck's top (lifted on longer legs)
    hs = 0.19
    F.box(x, y, zd - 0.07, 2 * hs + 0.06, 2 * hs + 0.06, 0.07, M['planks'], bevel=0.004)
    for sx in (-1, 1):                               # four legs down to the roof on both slopes
        for sy in (-1, 1):
            F.beam((x + sx * (hs - 0.02), y + sy * (hs - 0.02), zr - (hs - 0.02) * tp - 0.04),
                   (x + sx * (hs - 0.02), y + sy * (hs - 0.02), zd - 0.05), 0.06, M['timber'])
    for sy in (-1, 1):                               # braces from the legs up to the deck
        F.beam((x - hs - 0.02, y + sy * (hs - 0.02), zr - 0.14), (x - 0.02, y + sy * (hs - 0.02), zd - 0.05), 0.04, M['timber'])
        F.beam((x + hs + 0.02, y + sy * (hs - 0.02), zr - 0.14), (x + 0.02, y + sy * (hs - 0.02), zd - 0.05), 0.04, M['timber'])
    hz = 0.36                                        # the open belfry
    for sx in (-1, 1):
        for sy in (-1, 1):
            F.beam((x + sx * hs, y + sy * hs, zd - 0.03), (x + sx * hs, y + sy * hs, zd + hz), 0.055, M['timber'])
    for z in (zd + hz - 0.02, zd + 0.1):
        for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            F.beam((x + a[0] * hs, y + a[1] * hs, z), (x + b[0] * hs, y + b[1] * hs, z), 0.05, M['timber'])
    # the bell hangs from a cross beam and swings
    F.beam((x - hs, y, zd + hz - 0.04), (x + hs, y, zd + hz - 0.04), 0.045, M['timber'])
    with F.anim('bell', 'sway', pivot=(x, y, zd + hz - 0.05), amp=0.22, period=2.6):
        F.beam((x, y, zd + hz - 0.05), (x, y, zd + hz - 0.12), 0.02, M['iron'], bevel=0)
        F.cyl(x, y, zd + 0.1, 0.09, 0.045, 0.17, M['gold2'], seg=14)
        F.ellipsoid(x, y, zd + 0.1, 0.03, 0.03, 0.025, M['iron'], seg=8, rings=5)
    # the pyramid roof
    rh = 0.3
    ob = F.cyl(0, 0, zd + hz, (hs + 0.07) * math.sqrt(2), 0.01, rh, M['shingle'], seg=4, uv=True)
    ob.rotation_euler = (0, 0, math.pi / 4)
    ob.location = (x, y, 0)
    zt = zd + hz + rh
    F.beam((x, y, zt - 0.02), (x, y, zt + 0.09), 0.025, M['timber'], bevel=0)
    F.ellipsoid(x, y, zt + 0.1, 0.028, 0.028, 0.032, M['gold'])


# ── the loading deck, ramp, and the gallows crane ───────────────────────────────────────
def deck(M):
    zD = G + DECK_Z
    x0, x1, yF, yB = DECK_X0, DECK_X1, DECK_Y0, HY0 + 0.01
    F.box((x0 + x1) / 2, (yF + yB) / 2, zD - 0.055, x1 - x0, yB - yF, 0.055, M['planks'], bevel=0.003)
    F.beam((x0 + 0.02, yF + 0.035, zD - 0.1), (x1, yF + 0.035, zD - 0.1), 0.07, M['timber'])          # the fascia beam
    F.beam((x0 + 0.035, yF + 0.02, zD - 0.1), (x0 + 0.035, yB, zD - 0.1), 0.07, M['timber'])
    n = 8
    px = [x0 + 0.06 + (x1 - x0 - 0.12) * i / (n - 1) for i in range(n)]
    for x in px:                                                                                     # the posts under the deck
        F.beam((x, yF + 0.05, G), (x, yF + 0.05, zD - 0.06), 0.075, M['timber'])
    for i in range(n - 1):                                                                           # cross braces
        F.beam((px[i], yF + 0.05, G + 0.06), (px[i + 1], yF + 0.05, zD - 0.12), 0.04, M['timber'])
        F.beam((px[i + 1], yF + 0.05, G + 0.06), (px[i], yF + 0.05, zD - 0.12), 0.04, M['timber'])
    for y in (yF + 0.05, (yF + yB) / 2):
        F.beam((x0 + 0.06, y, G), (x0 + 0.06, y, zD - 0.06), 0.075, M['timber'])


def ramp(M):
    zD = G + DECK_Z
    x1 = DECK_X1
    L = RAMP_L
    al = math.atan2(zD - G, L)
    ls = math.hypot(L, zD - G)
    sa, ca = math.sin(al), math.cos(al)
    y = RAMP_Y

    def surf(s):                                       # a point on the walking surface, s along the slope
        return (x1 + s * ca, zD - s * sa)
    mx, mz = surf(ls / 2)
    F.rbox((mx - sa * 0.03, y, mz - ca * 0.03), (ls + 0.02, RAMP_W, 0.06), (0, al, 0), M['planks'], bevel=0.004)
    n = 11
    for i in range(1, n):                              # cleats across the walking surface
        s = ls * i / n
        px, pz = surf(s)
        F.rbox((px + sa * 0.012, y, pz + ca * 0.012), (0.03, RAMP_W - 0.04, 0.024), (0, al, 0), M['timber'], bevel=0.002)
    for g in (-1, 1):                                  # stringers and handrails along both edges
        yy = y + g * (RAMP_W / 2 - 0.02)
        px0, pz0 = surf(0)
        px1, pz1 = surf(ls)
        F.beam((px0, yy, pz0 - 0.05), (px1, yy, pz1 - 0.05), 0.05, M['timber'])
    for f in (0.35, 0.7):                              # posts under the slab
        sx, sz = surf(ls * f)
        for g in (-1, 1):
            F.beam((sx, y + g * (RAMP_W / 2 - 0.03), G), (sx, y + g * (RAMP_W / 2 - 0.03), sz - 0.05), 0.06, M['timber'])


def deck_goods(M):
    """Goods standing on the loading deck, along its front edge so the lane to the doors stays free."""
    dz = DECK_Z
    G0, F0 = G, F.G
    globals()['G'] = G0 + dz
    F.G = F0 + dz
    try:
        yf = DECK_Y0 + 0.22
        crate_block(M, -2.2, yf, 2, 1, 2, 0.16, 0.05)
        sack_pile(M, -1.55, yf, 2, 1, 3, 0.0)
        barrel_group(M, [(-0.3, yf), (-0.14, yf + 0.04), (-0.22, yf - 0.14)], r=0.08, h=0.19)
        crate_pyr(M, 0.35, yf, 2, 0.17, 0.0)
        sack_pile(M, 0.95, yf, 1, 2, 2, 1.57)
        F.crate(M, -0.55, -0.72, 0.15, 0.2)
        F.crate(M, 1.0, -0.72, 0.15, -0.2)
    finally:
        globals()['G'] = G0
        F.G = F0


def gallows(M):
    """The crane in front of the deck: a post on two splayed feet, a boom reaching north over the
    deck with a diagonal brace, a pulley block and a hook. The hook (rope included) rides up and down."""
    x, y = CRANE
    hp = 1.32
    # the turntable: a stone ring, a round plank deck with spoke boards and an iron hub, so the
    # whole gallows looks as if it swung round on it
    F.cyl(x, y, G, 0.4, 0.4, 0.05, M['stone_dk'], seg=28)
    F.cyl(x, y, G + 0.05, 0.36, 0.36, 0.05, M['planks'], seg=28)
    for k in range(4):                                                       # spoke boards on the deck
        a = math.pi * k / 4
        F.beam((x - 0.35 * math.cos(a), y - 0.35 * math.sin(a), G + 0.105),
               (x + 0.35 * math.cos(a), y + 0.35 * math.sin(a), G + 0.105), 0.045, M['timber'], bevel=0.003)
    for k in range(28):                                                      # an iron rim ring
        a0, a1 = 2 * math.pi * k / 28, 2 * math.pi * (k + 1) / 28
        F.beam((x + 0.37 * math.cos(a0), y + 0.37 * math.sin(a0), G + 0.1),
               (x + 0.37 * math.cos(a1), y + 0.37 * math.sin(a1), G + 0.1), 0.036, M['iron'], bevel=0)
    F.cyl(x, y, G + 0.1, 0.09, 0.09, 0.03, M['iron'], seg=16)
    zg = G + 0.1
    F.beam((x, y, zg), (x, y, G + hp), 0.11, M['timber'])
    F.box(x, y, zg, 0.26, 0.26, 0.06, M['timber'], bevel=0.005)
    for sx in (-1, 1):                                                       # the splayed feet, all on the disc
        F.beam((x + sx * 0.3, y, zg + 0.01), (x, y, zg + 0.5), 0.07, M['timber'])
        F.beam((x + sx * 0.3, y - 0.02, zg + 0.03), (x + sx * 0.3, y + 0.02, zg + 0.03), 0.07, M['timber'])
    F.beam((x - 0.3, y, zg + 0.03), (x + 0.3, y, zg + 0.03), 0.06, M['timber'])
    F.beam((x, y - 0.3, zg + 0.03), (x, y - 0.0, zg + 0.5), 0.065, M['timber'])  # a back strut
    zb = G + hp - 0.06
    # The slewing part (boom, counterweight, pulley, hook, crate, rope) is rendered in CRANE_POSES
    # poses turned about the post; the app plays them back and forth slowly. The load and the rope
    # are separate layers so the app can pay the rope out: its top stays fixed, the crate lowers.
    for i in range(CRANE_POSES):
        a = math.radians(-CRANE_SWING + 2 * CRANE_SWING * i / max(1, CRANE_POSES - 1))
        ca, sa = math.cos(a), math.sin(a)

        def R(v, z, u=0.0):                          # a point v tiles along the boom (u across), turned by a
            return (x + u * ca - v * sa, y + u * sa + v * ca, z)
        ex = (i, CRANE_POSES)
        with F.anim(f'crane_boom_{i}', 'frame', pivot=(x, y, G), period=CRANE_PERIOD, extra=ex):
            F.beam(R(-0.4, zb), R(1.1, zb), 0.09, M['timber'])                      # the boom
            F.beam(R(0.02, zb - 0.5), R(0.55, zb - 0.04), 0.06, M['timber'])        # its diagonal brace
            F.beam(R(-0.18, zb + 0.02), R(-0.18, zb - 0.3), 0.04, M['iron'], bevel=0)
            F.cyl(*R(1.0, zb - 0.05), 0.05, 0.05, 0.07, M['iron'], seg=14)            # the pulley
            # the counterweight: a stone-filled timber box on a chain at the back end
            F.beam(R(-0.4, zb - 0.02), R(-0.4, zb - 0.34), 0.02, M['iron'], bevel=0)
            cw = R(-0.4, zb - 0.46)
            F.rbox(cw, (0.2, 0.2, 0.2), (0, 0, a), M['timber'], bevel=0.006)
            F.rbox(cw, (0.17, 0.17, 0.215), (0, 0, a), M['stone_dk'], bevel=0.008)
            for zz in (-0.06, 0.06):
                F.rbox((cw[0], cw[1], cw[2] + zz), (0.215, 0.215, 0.03), (0, 0, a), M['iron'], bevel=0)
        with F.anim(f'crane_load_{i}', 'frameLoad', pivot=(x, y, G), amp=CRANE_LIFT, period=CRANE_PERIOD, extra=ex):
            hk = R(1.0, 0)
            F.ellipsoid(hk[0], hk[1], zb - 0.32, 0.04, 0.04, 0.04, M['iron'], seg=8, rings=6)
            F.beam(R(1.0, zb - 0.36), R(1.0, zb - 0.44), 0.026, M['iron'], bevel=0)
            F.beam(R(1.0, zb - 0.44), R(1.05, zb - 0.48), 0.026, M['iron'], bevel=0)
            zc0 = zb - 0.72                                                          # the hoisted crate on two slings
            for sg in (-1, 1):
                F.beam(R(1.0, zb - 0.44), R(1.0, zc0 + 0.08, sg * 0.085), 0.014, M['iron'], bevel=0)   # slings end ON the crate top edges
            cr = R(1.0, zc0)
            F.rbox(cr, (0.2, 0.2, 0.16), (0, 0, a), M['planks'], bevel=0.004)
            for sg in (-1, 1):
                F.rbox(R(1.0, zc0, sg * 0.085), (0.03, 0.21, 0.17), (0, 0, a), M['timber'], bevel=0.003)
            F.rbox(R(1.0, zc0 + 0.082), (0.21, 0.04, 0.012), (0, 0, a), M['timber'], bevel=0)
        with F.anim(f'crane_rope_{i}', 'frameRope', pivot=(x, y, G), amp=CRANE_LIFT, period=CRANE_PERIOD, extra=ex):
            F.beam(R(1.0, zb - 0.05), R(1.0, zb - 0.32), 0.022, M['iron'], bevel=0)


# ── the lean-to along the east side ──────────────────────────────────────────────────────
def lean_to(M):
    x0, x1, y0, y1 = LEAN
    zh, zl = G + 0.64, G + 0.46
    n = 5
    for i in range(n):
        y = y0 + 0.04 + (y1 - y0 - 0.08) * i / (n - 1)
        F.beam((x1 - 0.04, y, G), (x1 - 0.04, y, zl - 0.02), 0.065, M['timber'])
        F.beam((x0 + 0.05, y, zh - 0.05), (x1 - 0.04, y, zl - 0.05), 0.04, M['timber'])     # the rafters
    F.beam((x1 - 0.04, y0 + 0.02, zl - 0.04), (x1 - 0.04, y1 - 0.02, zl - 0.04), 0.07, M['timber'])
    F.beam((x0 + 0.05, y0 + 0.02, zh - 0.06), (x0 + 0.05, y1 - 0.02, zh - 0.06), 0.06, M['timber'])
    p = math.atan2(zh - zl, x1 - x0)
    L = math.hypot(x1 - x0, zh - zl)
    F.rbox(((x0 + x1) / 2 + 0.02, (y0 + y1) / 2, (zh + zl) / 2 + 0.035), (L + 0.14, y1 - y0 + 0.1, 0.045), (0, p, 0), M['planks'], bevel=0.006)
    # the shed's goods
    crate_pyr(M, x0 + 0.22, 0.30 + DY, 3, 0.16, 0.0)
    crate_block(M, x0 + 0.24, 1.40 + DY, 2, 2, 2, 0.16, 0.0)
    sack_pile(M, x0 + 0.3, 0.88 + DY, 1, 2, 3, 1.57)
    sack_pile(M, x0 + 0.5, 1.7 + DY, 1, 2, 2, 1.57, pal=False)
    barrel_group(M, [(x0 + 0.6, -0.04 + DY), (x0 + 0.44, -0.04 + DY), (x0 + 0.6, 1.1 + DY)], r=0.08, h=0.19)
    barrel_group(M, [(x0 + 0.58, 0.58 + DY)], r=0.08, h=0.19)
    F.barrel(M, x0 + 0.52, -0.04 + DY, r=0.07, h=0.15, z=G + 0.19)


# ── the horse and the covered wagon ──────────────────────────────────────────────────────
def horse(M, x, y, rot):
    """A brown draught horse with a collar and traces, facing along rot (0 = +x)."""
    c, s = math.cos(rot), math.sin(rot)

    def at(du, dv=0.0):
        return (x + c * du - s * dv, y + s * du + c * dv)
    hm, dk = M['horse'], M['horse_dk']
    bx, by = at(0)
    F.ellipsoid(bx, by, G + 0.22, 0.2, 0.075, 0.09, hm, tilt=(0, 0, rot))
    for du, dv in ((0.13, -0.045), (0.13, 0.045), (-0.13, -0.045), (-0.13, 0.045)):
        px, py = at(du, dv)
        F.beam((px, py, G + 0.03), (px, py, G + 0.2), 0.045, hm, bevel=0.002)
        F.box(px, py, G, 0.05, 0.05, 0.035, dk, bevel=0.002)
    n0, n1 = at(0.15), at(0.27)
    F.beam((n0[0], n0[1], G + 0.26), (n1[0], n1[1], G + 0.4), 0.075, hm, bevel=0.004)
    hx, hy = at(0.33)
    F.ellipsoid(hx, hy, G + 0.4, 0.08, 0.04, 0.045, hm, tilt=(0, 0.35, rot))
    for dv in (-0.025, 0.025):
        ex, ey = at(0.27, dv)
        F.beam((ex, ey, G + 0.43), (ex, ey, G + 0.49), 0.025, dk, bevel=0)
    m0, m1 = at(0.15), at(0.27)
    F.beam((m0[0], m0[1], G + 0.31), (m1[0], m1[1], G + 0.445), 0.04, dk, bevel=0.002)       # the mane
    t0, t1 = at(-0.19), at(-0.25)
    F.beam((t0[0], t0[1], G + 0.26), (t1[0], t1[1], G + 0.1), 0.04, dk, bevel=0.002)           # the tail
    cx, cy = at(0.18)
    F.ellipsoid(cx, cy, G + 0.28, 0.035, 0.085, 0.07, M['timber'], tilt=(0, 0, rot))          # the collar
    for dv in (-0.075, 0.075):                                                                  # traces
        a0, a1 = at(0.18, dv), at(-0.34, dv * 0.9)
        F.beam((a0[0], a0[1], G + 0.24), (a1[0], a1[1], G + 0.19), 0.014, M['iron'], bevel=0)


def cover_wagon(M, x, y, rot):
    """A farm wagon with a rounded canvas hood. rot is the direction the horse pulls it
    (0 = +x). Four spoked wheels, a plank bed with side boards, ribs under the canvas."""
    c, s = math.cos(rot), math.sin(rot)

    def at(du, dv=0.0, z=0.0):
        return (x + c * du - s * dv, y + s * du + c * dv, G + z)
    bw, bl = 0.27, 0.66
    F.rbox(at(0, 0, 0.17), (bl, bw, 0.04), (0, 0, rot), M['planks'], bevel=0.004)
    for g in (-1, 1):                                                  # side boards and rails
        p = at(0, g * (bw / 2 - 0.012), 0.205)
        F.rbox(p, (bl, 0.025, 0.07), (0, 0, rot), M['planks'], bevel=0.003)
    for du in (-bl / 2 + 0.012, bl / 2 - 0.012):
        p = at(du, 0, 0.205)
        F.rbox(p, (0.025, bw, 0.07), (0, 0, rot), M['planks'], bevel=0.003)
    for du, rr in ((-0.2, 0.135), (0.2, 0.105)):                       # wheels, the rear ones bigger
        for g in (-1, 1):
            wx, wy, _ = at(du, g * (bw / 2 + 0.045))
            ax = 'x' if abs(s) > abs(c) else 'y'
            wheel(M, (wx, wy, G + rr), rr, ax, n=14, width=0.03, t=0.024)
        a0, a1 = at(du, -bw / 2 - 0.05, 0.0), at(du, bw / 2 + 0.05, 0.0)
        F.beam((a0[0], a0[1], G + rr), (a1[0], a1[1], G + rr), 0.03, M['iron'], bevel=0)
    # the canvas hood: ribs and canvas strips along the wagon
    rh = 0.135
    zc = 0.225
    nr = 6
    for i in range(nr):
        du = -bl / 2 + 0.03 + (bl - 0.06) * i / (nr - 1)
        for k in range(10):
            a0, a1 = math.pi * k / 10, math.pi * (k + 1) / 10
            p0 = at(du, rh * math.cos(a0), zc + rh * math.sin(a0))
            p1 = at(du, rh * math.cos(a1), zc + rh * math.sin(a1))
            F.beam(p0, p1, 0.026, M['timber'], bevel=0.002)
    ns = 9
    chord = 2 * (rh + 0.012) * math.sin(math.pi / (2 * ns)) + 0.01
    for k in range(ns):
        phi = math.pi * (k + 0.5) / ns
        px, py, pz = at(0, (rh + 0.012) * math.cos(phi), zc + (rh + 0.012) * math.sin(phi))
        # a strip lying along the wagon, tilted to follow the arc
        if abs(s) > abs(c):          # the wagon runs along y: strips long in y, tilt about y
            F.rbox((px, py, pz), (chord, bl - 0.02, 0.02), (0, math.pi / 2 - phi, 0), M['canvas'], bevel=0.002)
        else:                        # the wagon runs along x: strips long in x, tilt about x
            F.rbox((px, py, pz), (bl - 0.02, chord, 0.02), (phi - math.pi / 2, 0, 0), M['canvas'], bevel=0.002)
    ft = at(bl / 2 + 0.2, 0, 0.14)                                     # the draw pole to the horse
    f0 = at(0.1, 0, 0.14)
    F.beam(f0, ft, 0.03, M['timber'])
    # goods in the wagon bed (seen through the open hood end)
    p = at(-bl / 2 + 0.1, 0, 0.19)
    F.crate(M, p[0], p[1], 0.12, rot, z=G + 0.19)
    p = at(bl / 2 - 0.12, 0.04, 0.19)
    sack_at(M, p[0], p[1], G + 0.19, rot)


# ── the build ────────────────────────────────────────────────────────────────────────────
def build():
    random.seed(41)
    M = F.base_materials()
    C.vivid(M)
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    M['void'] = F.plain('void', '#140d0a', rough=0.9, bump=0.0, vary=0.02)
    M['win_glow'] = F.plain('win_glow', '#ffd89a', emit='#ffb050', emit_strength=30, bump=0)
    M['horse'] = F.plain('horse', '#8a4a28', rough=0.8, bump=0.2, bump_scale=140, vary=0.08)
    M['horse_dk'] = F.plain('horse_dk', '#2c1a12', rough=0.8, bump=0.1, vary=0.05)
    M['shingle'] = F.tex_mat('shingle2', 'weathered_planks', 0.45, tint=(1.0, 0.72, 0.5), sat=1.1, val=0.85, nstr=1.2)
    M['inside'] = F.plain('inside', '#c9a066', rough=0.9, bump=0.25, bump_scale=90, vary=0.08)
    M['room_glow'] = F.plain('room_glow', '#ffe0a8', emit='#ffb860', emit_strength=16, bump=0)

    global CHIMNEY
    eave = G + EAVE
    ridges = []
    # warehouse openings (no home windows): [(face, a, zc above G, kind)] per hall
    zhi, zlo = G + 0.93, G + 0.55
    hole_w = store_win_hole()
    openings = []
    for k in range(4):
        x0, x1 = XS[k], XS[k + 1]
        xd = xc(k)
        ops = [('s', xd, zhi, 'bars'), ('n', xd, zhi, 'bars')]
        if k == 0:
            ops += [('w', 0.25 + DY, zhi, 'bars'), ('w', 0.7 + DY, zhi, 'bars'), ('w', 1.15 + DY, zhi, 'bars'),
                    ('w', 1.6 + DY, zhi, 'bars'), ('w', 1.9 + DY, zhi, 'bars')]
        if k == 3:                                    # a row under the lean-to's roof
            for i, y in enumerate((0.12 + DY, 0.6 + DY, 1.08 + DY, 1.56 + DY)):
                ops.append(('e', y, zhi, 'bars'))
        holes = [('s', xd, DOOR_W + 0.16), ('n', xd, DOOR_W + 0.16)] + [(f, a, hole_w) for f, a, _z, _k in ops]
        r = C.hall(M, x0, x1, HY0, HY1, eave, axis='y', doors=(), wins=[], wins_up=(),
                   pitch=PITCH, oh=0.03, oe=0.12, mid=False,
                   extra_holes=holes, plinth=True, beds=False, body=False)
        hollow_hall(M, k, eave)
        ridges.append(r)
        openings += ops
    zr = ridges[0]
    fixes = {'s': HY0, 'n': F.on_grid(HY1), 'e': XS[4], 'w': XS[0]}
    for (f, a, zc, kind) in openings:
        store_window(M, f, fixes[f], a, zc, kind)
    # the barn doors: four on the deck (south), four on the ground (north, the back)
    fixed = HY0
    for k in range(4):
        barn_door(M, xc(k), fixed, G + DECK_Z)
    for k in range(4):
        barn_door(M, xc(k), fixes['n'], G + 0.105, face='n')
        F.box(xc(k), fixes['n'] + 0.1, G, DOOR_W + 0.3, 0.2, 0.06, M['stone'], bevel=0.005)    # the step before the back door

    # one chimney on every hall, each at its own place along the ridge (no dormers, no roof hatches)
    chim_y = (1.55, 0.35, 1.0, 0.1)
    for k in range(4):
        F.chimney(M, xc(k), chim_y[k], zr - 0.27, 0.55)
    CHIMNEY = (xc(2), chim_y[2], zr - 0.27 + 0.55 + 0.13)
    # the bell turret on the ridge of hall 2
    belfry(M, xc(1), 1.25, zr)

    deck(M)
    ramp(M)
    gallows(M)
    deck_goods(M)
    lean_to(M)

    # the ramp reaches the plot edge at y = -1.0: that is the road connection (ENTRANCE)
    # every back door gets its own straight cobble road to the north edge (an entrance over its own cell)
    for k in range(4):
        F.cobble_path(M, [(xc(k), fixes['n'] + 0.22), (xc(k), H / 2)], seed=20 + k)

    # ── the yard (positions read off the picture) ─────────────────────────────────────────
    # west corner: the big crate heaps
    crate_pyr(M, -2.25, -2.2, 3, 0.2, 0.2)
    crate_pyr(M, -1.85, -1.95, 3, 0.2, -0.1)
    crate_block(M, -2.3, -1.65, 2, 2, 2, 0.17, 0.15)
    barrel_group(M, [(-1.55, -1.7), (-1.5, -2.2), (-1.35, -2.1)], r=0.08, h=0.19)
    F.crate(M, -1.55, -2.4, 0.16, 0.4)
    # in front of the crane
    coil(M, 0.1, -2.2)
    coil(M, 0.25, -2.1, r=0.06, layers=2)
    wheelbarrow(M, 0.0, -1.7, 0.5, load='straw', s=1.5)
    # the middle yard
    crate_pyr(M, 0.55, -2.0, 3, 0.18, 0.3)
    sack_pile(M, 1.0, -1.85, 2, 2, 3, 0.1)
    barrel_group(M, [(0.2, -2.35), (0.35, -2.4)], r=0.08, h=0.19)
    sack_pile(M, 1.2, -2.05, 1, 2, 2, 0.4, pal=False)
    barrel_group(M, [(1.55, -2.0), (1.65, -1.82)], r=0.08, h=0.19)
    pallet(M, 2.3, -2.1, 0.34, 0.26, 0.0)
    F.crate(M, 2.3, -2.0, 0.17, 0.2)
    F.crate(M, 2.3, -1.82, 0.15, 0.4)
    E.handcart(M, 1.55, -1.95, 3.5, load='crates')
    # east of the lean-to (the wagon and the horse are gone)
    F.crate(M, 2.15, 1.85, 0.16, 0.1)
    F.crate(M, 2.15, 1.68, 0.13, 0.5)
    wheelbarrow(M, 2.2, 1.0, 1.2, load='straw', s=1.4)
    barrel_group(M, [(2.1, 1.9), (2.25, 1.95)], r=0.08, h=0.19)
    # green: climbers and flower patches at the corners
    C.climber(M, 'w', XS[0], 0.6, 0.9, 1)
    C.climber(M, 'w', XS[0], 1.65, 0.8, 2)
    F.bush(M, -2.3, -2.4, 0.13, 3, ['fl_white'])
    F.bush(M, 0.1, -2.4, 0.12, 6, ['fl_yel'])
    F.flower_patch(M, -1.0, -2.4, 5, ['fl_white', 'fl_pink'], 6)
    F.flower_patch(M, 1.2, -2.4, 4, ['fl_yel', 'fl_red'], 7)
    F.flower_patch(M, 2.3, 2.35, 4, ['fl_yel', 'fl_white'], 8)
    return M
