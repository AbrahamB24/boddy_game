"""The Castle: the settlement's heart, and the root of its road network.

Footprint 10 x 10 tiles (50 x 50 m) — tier S, the biggest thing on the map.

Reads as: the seat of power. A Wasserburg (concept 1): a moat with a
drawbridge at every gate, a crenellated curtain wall with a round tower at
every corner, gatehouses of stone with a half-timbered storey, banners on
the walls. Inside, round the assembly square with its fountain: the great
hall (Palas), the keep (Bergfried) — and the GARRISON (user 2026-11-03: "mehr
militärische Gebäude im Innenhof und weniger Wohngebäude"): the barracks
with the company's shields, the armory, the weapon smith's forge under the
south wall, a training ground with straw dummies and archery butts, and a
trebuchet with its pile of stones.

FOUR GATES (user 2026-11-03: "mehrere Tore … Punkte, wo die Strassen
ansetzen"): the road network starts in front of them and nowhere else on the
wall. They sit in a pinwheel — the south gate in the cell the guided intro
lays its first road in (kTutorialRoadX/Y: the Castle's x + 5, just below
it), the other three that one turned by 90 degrees — so one side of the wall
is modelled once and placed four times.

Moving: tower pennants, wall banners, bushes and flowers;
lanterns flicker at every gate, windows glow, the hall's chimney smokes.

It turns like every other building (user 2026-11-03: "die Burg sollte
drehbar sein"): the walls are the same on all four sides, the yard is not.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

from fw_kit import *  # noqa: F401,F403
import pro_kit as K  # noqa: F401
import civic_kit as C
import flag_fountain_kit as FK
import bmesh
import fw_kit as _F


def gable_wall(M, face, fixed, a0, a1, z_base, **kw):
    """Every Castle gable gets one lit attic window (user review 2026-12-23: bare gables)."""
    apex = _F.gable_wall(M, face, fixed, a0, a1, z_base, **kw)
    rise = apex - z_base
    wd = DIM["window_small"]
    zc = z_base + rise * 0.45 - 0.09 - wd[1] / 2
    if zc >= z_base + 0.08:
        window(M, face, fixed, (a0 + a1) / 2, zc, *wd, None, True)
    return apex

ID = 'castle'
W, H = 10, 10
# Big enough to keep its detail on the map: the Castle spans 20 tile-widths
# where a house spans 4, so the usual 960 px would halve its sharpness.
SHIP_MAX_W = 2048
# wide and low: no minimum band of empty sky above it
HEADROOM = 0.5
# Monsters walk in through the gates to the square (user 2026-11-03), along
# these walkways: from every gate straight in to the square's four cells. A
# building with walkways also ships a depth map (depth_pass.py), so a monster
# inside is hidden by exactly what stands in front of it.
WALKWAY_TO = [(4, 4), (5, 4), (4, 5), (5, 5)]

WALL = 4.2                  # curtain wall centre line, from the middle
WALL_T = 0.5                # 2.5 m thick
WALL_TOP = on_grid(G + 1.5)    # 7.5 m, on a voxel boundary like every storey that meets it
GATE_A = 0.5                # the south gate's x (one cell in from the middle)
TOWER_R = 0.75

# The south gate in the cell the intro's road goes to; the other three are it
# turned (x, y) -> (-y, x): east at y = +0.5, north at x = -0.5, west y = -0.5.
ENTRANCE = [('s', 5), ('e', 5), ('n', 4), ('w', 4)]

OCEAN = ['#2fa6cc', '#279cc4', '#3bb4d6', '#2092b8', '#8fe0ee', '#1c88b0']

# the hall's chimney (smoke anchor)
PALAS = (-3.44, -1.08, 0.6, 3.95)         # x0, x1, y0, y1
CHIMNEY = (-2.25, 2.9, G + 4.28)


def materials():
    M = C.vivid(base_materials())          # the Hospital's palette (gold standard)
    M['banner'] = plain('banner', '#5b3f9e', rough=0.9, bump=0.2,
                        bump_scale=120, vary=0.04)
    M['banner2'] = plain('banner2', '#a8402c', rough=0.9, bump=0.2,
                         bump_scale=120, vary=0.04)
    M['roofcone'] = tex_mat('roofcone_c', 'clay_roof_tiles_02',
                            tint=(1.0, 0.82, 0.70), sat=1.1, val=1.1, nstr=1.5,
                            vary=0.05, uv_scale=(4.0, 1.4))
    M['water'] = plain('water', '#2fa6cc', rough=0.1, bump=0.0, vary=0.0)
    # the ocean's per-block tones (terrain_voxel.WATER): the moat is the same sea
    for i, c in enumerate(OCEAN):
        M[f'sea{i}'] = plain(f'sea{i}', c, rough=0.35, bump=0.0, vary=0.0)
    M['straw_dummy'] = plain('straw_dummy', '#d7b25a', rough=0.9, bump=0.3,
                             bump_scale=60, vary=0.1)
    M['slate'] = plain('slate', '#4a5560', rough=0.7, bump=0.4, bump_scale=60)
    return M


# ── turning what one side builds into the other three ──
def _turned(objs, quarter):
    """Turn freshly built objects about the castle's centre by quarter x 90
    degrees counter-clockwise (seen from above)."""
    if quarter % 4 == 0:
        return
    bpy.context.view_layer.update()
    R = Matrix.Rotation(math.radians(90 * quarter), 4, 'Z')
    for o in objs:
        o.matrix_world = R @ o.matrix_world


def _rot(p, quarter):
    x, y = p[0], p[1]
    for _ in range(quarter % 4):
        x, y = -y, x
    return (x, y) + tuple(p[2:])


# ── parts ──
def merlons(M, x0, x1, y, z, along='x', step=0.33, w=0.20, t=0.14, h=0.17, skip=None):
    """A row of merlons on a wall top, in the Gold Vault's standard (user 2026-12-25): wide teeth, each with a
    lighter cap, the same depth as the wall course they stand on."""
    cap = M['stone_lt'] if 'stone_lt' in M else M['stone']
    n = int((x1 - x0) / step)
    for i in range(n + 1):
        a = x0 + (x1 - x0) * i / max(n, 1)
        if skip and any(lo < a < hi for lo, hi in ([skip] if isinstance(skip[0], (int, float)) else skip)):
            continue
        if along == 'x':
            box(a, y, z, w, t, h, M['stone'], bevel=0.004)
            box(a, y, z + h, w + 0.016, t + 0.016, 0.03, cap, bevel=0.004)
        else:
            box(y, a, z, t, w, h, M['stone'], bevel=0.004)
            box(y, a, z + h, t + 0.016, w + 0.016, 0.03, cap, bevel=0.004)


def climb(M, x0, x1, y, seed, avoid=()):
    """Moss / ivy that CLIMBS the outer face from the ground up (user
    2026-12-02: "das Moos soll die Wand hochklettern"): thin vines of small
    leaves, each a different height, leaving the banners' places free."""
    rnd = random.Random(seed)
    n = max(2, int((x1 - x0) / 0.40))
    yf = y - WALL_T / 2 - 0.03
    for i in range(n):
        if rnd.random() < 0.3:
            continue
        px = x0 + (x1 - x0) * (i + rnd.uniform(0.15, 0.85)) / n
        if any(abs(px - a) < 0.3 for a in avoid):
            continue
        h = rnd.uniform(0.4, 1.25)
        k = max(3, int(h / 0.085))
        for j in range(k):
            z = G + 0.17 + h * j / (k - 1)
            wob = 0.05 * math.sin(j * 1.3 + i)
            r = rnd.uniform(0.026, 0.04) * (1 - 0.3 * j / k)
            ellipsoid(px + wob, yf, z, r, r * 0.8, r * 0.9, M['leaf2' if j % 2 else 'leaf'],
                      seg=8, rings=6)
            if j % 3 == 1:
                ellipsoid(px + wob + rnd.choice((-1, 1)) * 0.05, yf, z + 0.02, r * 0.8,
                          r * 0.7, r * 0.8, M['leaf'], seg=8, rings=6)


def curtain(M, x0, x1, gap=None, lo=None, hi=None, pad=(0.0, 0.0)):
    """A stretch of the SOUTH curtain wall from x0 to x1 (canonical frame).
    lo/hi bound the merlons: they must stop short of a tower or gate door, or
    a tooth stands in the door's side ("Türe geht in die Mauer")."""
    y = -WALL
    L = x1 - x0
    xm = (x0 + x1) / 2
    box(xm, y, G, L, WALL_T + 0.08, 0.18, M['stone_dk'], bevel=0.01)
    # the wall's faces on whole voxels, so the buildings that stand against it meet it without a gap
    yo_, yi_ = on_grid(y - WALL_T / 2), on_grid(y + WALL_T / 2)
    box(xm, (yo_ + yi_) / 2, G + 0.18, L, yi_ - yo_, WALL_TOP - G - 0.18, M['stone'], bevel=0.01)
    # a string course under the battlement, then the teeth on the outer edge
    box(xm, y - WALL_T / 2 + 0.02, WALL_TOP - 0.10, L, 0.08, 0.06,
        M['stone_dk'], bevel=0.004)
    merlons(M, x0 + 0.1 if lo is None else lo, x1 - 0.1 if hi is None else hi,
            y - WALL_T / 2 + 0.07, WALL_TOP)
    # patchy ivy on both faces, like the Hospital's wall (gold standard)
    top = WALL_TOP - G - 0.05
    C.ivy(M, x0, y + WALL_T / 2 - 0.05, x1, y + WALL_T / 2 - 0.05, (0, 1),
          int(x0 * 100) + 3, top=top, skip=0.28, density=0.15)
    C.ivy(M, x0, y - WALL_T / 2 + 0.05, x1, y - WALL_T / 2 + 0.05, (0, -1),
          int(x1 * 100) + 9, top=top - 0.1, skip=0.38, density=0.15)
    climb(M, x0 + 0.45, x1 - 0.45, y, int(x0 * 100) + 17, avoid=(-2.0, 2.7))
    # a low parapet on the yard side, open where a stair reaches the walk
    spans = [(x0, x1)]
    for g0, g1 in (gap or []):
        nxt = []
        for a, b in spans:
            if g1 <= a or g0 >= b:
                nxt.append((a, b))
                continue
            if g0 > a:
                nxt.append((a, g0))
            if g1 < b:
                nxt.append((g1, b))
        spans = nxt
    for a, b in spans:
        a, b = max(a, x0 + pad[0]), min(b, x1 - pad[1])   # a widened walk takes over
        if b - a > 0.10:                      # no slivers beside a building
            box((a + b) / 2, yi_ - 0.0412, WALL_TOP, b - a, 0.0825, on_grid(0.20),
                M['stone'], bevel=0.006)


# Stairs up to the wall walk, one per side, beside the buildings (user
# 2026-11-30). Per side, in that side's own frame: (start x, end x); the
# stair climbs from the start towards the end and lands on the walk there.
# Each side's yard is different, so each stair has its own place.
# Each stair runs on to the next solid thing (a keep, a gate), so its flat
# landing ends against a wall and not in the air (user 2026-11-30).
STAIRS = {1: ('wood', 1.9, 3.45), 3: ('stone', -2.1, -0.37), 0: ('ladder', -1.75, -1.75)}
PAD_LEN = 0.6                               # the main gate's widened walk
# Where a building stands against the wall, ITS wall is the walk's inner edge
# (user 2026-12-13: the low parapet must not run along a house wall): the
# parapet is left out over the whole building, and stops flush at its corner.
# x in the side's own frame: q=2 is x = -world x, q=3 is x = -world y.
DOORGAP = {2: [(on_grid(1.08), on_grid(3.44)),         # palas
               (-on_grid(2.75), -on_grid(1.85)),        # granary
               (-on_grid(1.6), -on_grid(0.5))],         # armory
           3: [(on_grid(1.5), on_grid(3.0))]}           # barracks

def stairs(M, xa, xb, kind='stone'):
    """A solid stone stair against the SOUTH wall's inner face (canonical
    frame) climbing from xa to xb: the last 0.45 is a landing level with the
    walk, an iron-free timber rail on the open side."""
    yi = -WALL + WALL_T / 2                    # the wall's inner face
    d = 0.5                                    # the stair is 2.5 m wide
    n = 13
    run = (xb - xa - 0.45) / n
    top = WALL_TOP - G
    for i in range(n):
        h = top * (i + 1) / (n + 1)
        box(xa + run * (i + 0.5), yi + d / 2, G, run + 0.004, d, h, M['stone'],
            bevel=0.004)
    if kind == 'wood':
        # A real RAILING (user 2026-12-01: "nicht Holzplanken, sondern
        # Geländer"): posts stand on every second tread (and on the landing),
        # three rails run post to post, the lowest just over the treads.
        yr = yi + d - 0.035
        ph = 0.28
        pts = []
        for i in range(0, n, 2):
            pts.append((xa + run * (i + 0.5), G + top * (i + 1) / (n + 1)))
        # the railing runs on along the landing, right up to the tower
        for dx in (0.46, 0.30, 0.14):
            pts.append((xb - dx, G + top))
        for px, pz in pts:
            beam((px, yr, pz - 0.02), (px, yr, pz + ph), 0.05, M['timber'])
        for (xa_, za), (xb_, zb_) in zip(pts, pts[1:]):
            for fz in (0.04, ph * 0.5, ph):
                beam((xa_, yr, za + fz), (xb_, yr, zb_ + fz), 0.04, M['timber'])
        box(xb - 0.225, yi + d / 2, G, 0.45, d, top, M['stone'], bevel=0.006)   # the flat landing
        box(xb - 0.225, yi + d / 2, G + top, 0.45, d, 0.02, M['stone_dk'], bevel=0.004)
        return
        box(xa + run * (i + 0.5), yi + d - 0.02, G + h, run, 0.04, 0.012,
            M['stone_dk'], bevel=0)           # the step's nosing line
    box(xb - 0.225, yi + d / 2, G, 0.45, d, top, M['stone'], bevel=0.006)
    box(xb - 0.225, yi + d / 2, G + top, 0.45, d, 0.02, M['stone_dk'], bevel=0.004)
    # A masonry balustrade along the open edge, built STEP BY STEP so it
    # follows the treads exactly (nothing slopes against the stair, nothing
    # floats): one block per step, then along the landing, with a cap line.
    yr = yi + d - 0.035
    bh = 0.18                                  # parapet height over a tread
    for i in range(n):
        h = top * (i + 1) / (n + 1)
        box(xa + run * (i + 0.5), yr, G, run + 0.004, 0.07, h + bh, M['stone'],
            bevel=0.004)
        box(xa + run * (i + 0.5), yr, G + h + bh, run + 0.004, 0.09, 0.02,
            M['stone_dk'], bevel=0.003)
    box(xb - 0.225, yr, G, 0.45, 0.07, top + bh, M['stone'], bevel=0.004)
    box(xb - 0.225, yr, G + top + bh, 0.45, 0.09, 0.02, M['stone_dk'], bevel=0.003)
    # a newel block at the foot
    box(xa + 0.02, yr, G, 0.11, 0.11, 0.30, M['stone'], bevel=0.006)
    box(xa + 0.02, yr, G + 0.30, 0.14, 0.14, 0.03, M['stone_dk'], bevel=0.004)


def ladder(M, xc):
    """A plain timber ladder up the wall's inner face to the walk (canonical
    SOUTH frame), on three wall brackets."""
    yi = -WALL + WALL_T / 2
    yl = yi + 0.06
    h = WALL_TOP - G + 0.08                    # ends just over the walk, not far past it
    for sg in (-1, 1):
        beam((xc + sg * 0.11, yl, G), (xc + sg * 0.11, yl, G + h), 0.036, M['timber'])
    for k in range(1, int(h / 0.1)):
        z = G + 0.1 * k
        beam((xc - 0.11, yl, z), (xc + 0.11, yl, z), 0.034, M['timber'])
    for zb in (0.35, 0.85, 1.35):
        for sg in (-1, 1):
            box(xc + sg * 0.11, yi + 0.03, G + zb, 0.04, 0.06, 0.05, M['timber'], bevel=0)


def tower_door(M, x, y, a, R, z0=None):
    """A door in a round tower's shaft at the wall walk's level, facing angle
    `a` (the wall walk reaches the tower there). Frame and leaf are proud of
    the shaft by more than a voxel; a stone sill under it."""
    z0 = WALL_TOP if z0 is None else z0
    ca, sa = math.cos(a), math.sin(a)
    for (dw, dh, dd, mat) in ((0.26, 0.42, 0.05, 'stone_dk'),
                               (0.19, 0.36, 0.08, 'planks')):
        rbox((x + ca * (R + dd / 2 - 0.012), y + sa * (R + dd / 2 - 0.012),
              z0 + dh / 2), (dd, dw, dh), (0, 0, a), M[mat], bevel=0.004)
    rbox((x + ca * (R + 0.05), y + sa * (R + 0.05), z0 + 0.19),
         (0.03, 0.03, 0.03), (0, 0, a), M['gold'], bevel=0)             # knob
    rbox((x + ca * (R + 0.04), y + sa * (R + 0.04), z0 - 0.015),
         (0.12, 0.30, 0.03), (0, 0, a), M['stone'], bevel=0.004)         # sill


def tower_ladder(M, x, y, a, R, z_bot, z_top, w=0.11):
    """A timber ladder up a round tower's shaft at angle `a` (the way up to the
    roof platform; user 2026-11-30: "schauen, ob es Aufgänge gibt"). It stands
    proud of the shaft on wall brackets and ends in a merlon gap."""
    ca, sa = math.cos(a), math.sin(a)
    tx, ty = -sa, ca                              # the tangent
    rr = R + 0.055
    top = z_top + 0.30                            # reaches over the platform
    for sg in (-1, 1):
        px, py = x + ca * rr + tx * sg * w / 2, y + sa * rr + ty * sg * w / 2
        beam((px, py, z_bot), (px, py, top), 0.036, M['timber'])
    k = int((top - z_bot) / 0.1)
    for i in range(1, k):
        z = z_bot + 0.1 * i
        beam((x + ca * rr - tx * w / 2, y + sa * rr - ty * w / 2, z),
             (x + ca * rr + tx * w / 2, y + sa * rr + ty * w / 2, z), 0.034,
             M['timber'])
    for zb in (z_bot + 0.35, (z_bot + z_top) / 2, z_top - 0.3):
        for sg in (-1, 1):
            rbox((x + ca * (R + 0.02) + tx * sg * w / 2,
                  y + sa * (R + 0.02) + ty * sg * w / 2, zb),
                 (0.07, 0.04, 0.05), (0, 0, a), M['timber'], bevel=0)


def round_tower(M, x, y, name, roofed=False, siege=False):
    """A tall round tower WITHOUT a roof (user 2026-11-30: "Rundtürme höher
    machen und ohne Dach"): a crown of merlons, a trapdoor in the platform, a
    flag, and a door onto each of the two wall walks that meet it."""
    r = TOWER_R
    top = G + 3.3
    cyl(x, y, G, r + 0.06, r + 0.04, 0.2, M['stone_dk'], seg=28)
    cyl(x, y, G + 0.2, r, r * 0.95, top - G - 0.2, M['stone'], seg=28)
    cyl(x, y, top - 0.02, r * 0.98, r * 1.08, 0.12, M['stone_dk'], seg=28)
    for i in range(14):                       # crown of merlons
        a = 2 * math.pi * i / 14
        rbox((x + math.cos(a) * r * 1.02, y + math.sin(a) * r * 1.02, top + 0.2),
             (0.12, 0.16, 0.2), (0, 0, a), M['stone'], bevel=0.006)
    # Arrow slits, set from the radius AT THEIR HEIGHT (the shaft tapers) and
    # standing clearly proud of it. Their angles (45, 135, 225, 315 degrees)
    # keep well clear of the two wall-walk doors at 90 and 180 degrees (user
    # 2026-11-30: "Tür clippt in die Schiessscharte").
    for i in range(4):
        a = math.radians(45 + 90 * i)
        for zc in (G + 0.9, G + 1.8, G + 2.7):
            rz = r * (1 - 0.05 * (zc - G - 0.2) / (top - G - 0.2))
            rr = rz + 0.012
            rbox((x + math.cos(a) * rr, y + math.sin(a) * rr, zc),
                 (0.06, 0.07, 0.24), (0, 0, a), M['pane'], bevel=0)
    # both wall walks that meet this tower end in a door
    for a in (math.radians(170), math.radians(100)):   # nearer the yard, away from the teeth
        tower_door(M, x, y, a, r * 0.97)
    # the way down: a trapdoor in the platform, framed, with a ring and two
    # iron hinges
    hz = top + 0.10
    hx, hy = x - 0.30, y + 0.18                 # off centre: the flag, or the Blide, takes the middle
    box(hx, hy, hz, 0.34, 0.34, 0.02, M['stone_dk'], bevel=0.004)
    box(hx, hy, hz + 0.02, 0.26, 0.26, 0.03, M['planks'], bevel=0.004)
    for sg in (-1, 1):
        box(hx + sg * 0.06, hy, hz + 0.05, 0.034, 0.26, 0.017, M['iron'], bevel=0)
    cyl(hx, hy - 0.07, hz + 0.05, 0.04, 0.04, 0.017, M['iron'], seg=10)
    box(hx, hy + 0.11, hz + 0.05, 0.07, 0.034, 0.017, M['iron'], bevel=0)
    # the way up is INSIDE the tower (user 2026-11-30: no stairs or ladders on
    # the round towers): a ground door on the yard side, a little cobble apron
    tower_door(M, x, y, math.radians(135), r * 0.97, z0=G + 0.2)
    cobble_path(M, [(x - 0.62, y + 0.62), (x - 0.95, y + 0.95)], seed=int(abs(x * 7 + y * 3)) + 5,
                width=0.35)
    # a flag on a pole in the middle of the platform, clear of the merlons and
    # of the hatch (user 2026-11-30: never in a corner on a merlon)
    if siege:
        # the Blide stands up here, small, beside the hatch (user 2026-12-01)
        trebuchet(M, x + 0.06, y - 0.26, hz, 0.62, pile=False)
        return None
    # (user 2026-12-12: "auf den Zinnen, nicht auf dem Mauerboden"): the pole
    # is planted in the top of an outward-facing merlon of the crown
    am = 2 * math.pi * 12 / 14
    monster_flag(M, x + math.cos(am) * r * 1.02, y + math.sin(am) * r * 1.02,
                 top + 0.28, 0.62, 0.30, 'phoenix', 'banner2',
                 anim_name=f'banner{name}', period=2.4)
    return None


def pennant(M, x, y, z, along, name, mat='banner'):
    """A cloth hanging from an arm, swaying from its top edge."""
    def pose(ph):
        a = 0.2 * math.sin(ph)                  # an even, endless swing (no ping-pong stop)
        dz, ds = -0.17 * math.cos(a), 0.17 * math.sin(a)
        if along == 'x':
            rbox((x, y + ds, z + dz), (0.22, 0.02, 0.32), (a, 0, 0), M[mat], bevel=0.004)
        else:
            rbox((x + ds, y, z + dz), (0.02, 0.22, 0.32), (0, a, 0), M[mat], bevel=0.004)
    FK.cycle(name, pose, (x, y, z), poses=8, period=3.0)


# The castle's heraldry is its monsters (user 2026-11-30: banners and flags
# show monsters, not the Hospital's cross): 7 x 8 pixel emblems, row 0 on top.
EMBLEMS = {
    'dragon': ['#.....#',
               '##...##',
               '.#####.',
               '##.#.##',
               '#######',
               '.#####.',
               '.#.#.#.',
               '..#.#..'],
    'phoenix': ['...#...',
                '#..#..#',
                '##.#.##',
                '#######',
                '.#####.',
                '..###..',
                '..#.#..',
                '.##.##.'],
    'owl': ['#.....#',
            '###.###',
            '#######',
            '##.#.##',
            '#######',
            '.#####.',
            '.#####.',
            '..#.#..'],
}


def emblem(M, name, cx, y, zc, px, side=-1, mat='gold'):
    """The pixel emblem `name`, centred on (cx, zc), standing on the plane at
    y and proud of it towards `side` (-1 = south). Mirrored for the back so
    it still reads from there. Each pixel >= 2 voxels and proud >= 1.2."""
    rows = EMBLEMS[name]
    nr, nc = len(rows), len(rows[0])
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch != '#':
                continue
            u = (c - (nc - 1) / 2) * px * (1 if side < 0 else -1)
            z = zc + ((nr - 1) / 2 - r) * px - px / 2
            box(cx + u, y + side * 0.012, z, px, 0.024, px, M[mat], bevel=0)


def monster_flag(M, x, y, z0, h, w, name, cloth='banner', anim_name=None,
                 period=2.5):
    """A pole with a cloth that carries a monster, on both faces. Built like
    the Hospital's flag (pole seated in the ridge, cloth hung from a top and a
    bottom rod, sturdy pole) but with the castle's colours."""
    pt = 0.012 + 0.035 * w
    beam((x, y, z0), (x, y, z0 + h), pt, M['timber'], bevel=0.002)
    ellipsoid(x, y, z0 + h + 0.012, pt * 0.8, pt * 0.8, pt * 0.8, M['gold'],
              seg=8, rings=5)
    cw, ch = w, w * 1.15
    ztop = z0 + h - 0.02
    zmid = ztop - ch / 2
    # A flag in a steady wind (user 2026-12-12: "realistischer wehen"): the
    # cloth streams out from the pole, a ripple runs along it and the fly end
    # droops a little, instead of hanging and swinging like a pendulum. Only
    # the CLOTH moves, never the pole (user 2026-11-30); it is two bands, an
    # upper and a lower, that flutter at different speeds, so the folds shift.
    amp_y = min(0.07, 0.13 * cw)

    def warp(u, ph=0.0):
        t = max(0.0, min(1.0, u / cw))
        k = 2 * math.pi * 1.2
        dy = amp_y * t * math.sin(k * t - ph)
        dz = -0.10 * ch * t * t
        sl = (amp_y / cw) * (math.sin(k * t - ph) + t * k * math.cos(k * t - ph))
        return dy, dz, math.atan(sl)

    n = max(7, int(round(cw / 0.034)))
    sw = cw / n
    an = anim_name or f'flag_{x:+.2f}_{y:+.2f}'
    # ONE layer for the whole cloth: two bands moving at different speeds tore
    # the cloth in two (user 2026-12-12: "wie zerschnitten")
    bands = ((an, ztop - ch, ztop, ztop, 0.20, period),)
    px = max(0.033, cw * 0.78 / 7)
    rows = EMBLEMS[name]
    nr, nc = len(rows), len(rows[0])
    for bname, zlo, zhi, zpiv, amp, per in bands:
        def cloth_pose(ph):
            for i in range(n):
                u = 0.004 + (i + 0.5) * sw
                dy, dz, rot = warp(u, ph)
                rbox((x + u, y + dy, (zlo + zhi) / 2 + dz),
                     (sw * 1.25, 0.012, zhi - zlo + 0.004), (0, 0, rot),
                     M[cloth], bevel=0.002)
            # the emblem rides the cloth, on both faces (mirrored on the back)
            for r, line in enumerate(rows):
                for c, ch_ in enumerate(line):
                    if ch_ != '#':
                        continue
                    zc = ztop - ch / 2 + ((nr - 1) / 2 - r) * px - px / 2
                    for side in (-1, 1):
                        cu = (c - (nc - 1) / 2) * px * (1 if side < 0 else -1)
                        u = cw / 2 + cu
                        dy, dz, rot = warp(u, ph)
                        rbox((x + u, y + dy + side * 0.018, zc + dz), (px, 0.024, px),
                             (0, 0, rot), M['gold'], bevel=0)
        # a steady, endlessly repeating ripple (user 2026-12-25), no ping-pong
        FK.cycle(bname, cloth_pose, (x, y, G), poses=8, period=per * 1.4)


def wall_banner(M, x, y, name, mat='banner', mon='dragon'):
    """A long banner hung from the battlement on the wall's OUTER face, with
    a monster on it. It hangs in a breeze (user 2026-12-12: "natuerlich
    wehen"): the cloth is built in rows that bulge out and in down its length,
    and its three bands sway at their own pace, so the folds run."""
    z = WALL_TOP - 0.12
    beam((x - 0.2, y, z), (x + 0.2, y, z), 0.03, M['timber'])
    rowh = 0.0342                              # two voxels
    cw, body, foot = 0.32, 0.66, 0.16
    n = int(round((body + foot) / rowh))

    def bulge(t, ph=0.0):                      # outward (-y) only: never into the wall
        return -0.045 * min(1.0, t * 3.0) * (0.5 + 0.5 * math.sin(2 * math.pi * 1.6 * t - ph))
    rows = EMBLEMS[mon]
    nr, nc = len(rows), len(rows[0])
    px = 0.036
    bands = ((0, n, 0.14, 2.6),)              # ONE layer: separate bands tore the cloth
    for k, (r0, r1, amp, per) in enumerate(bands):
        zp = z - r0 * rowh
        def banner_pose(ph, r0=r0, r1=r1):
            for i in range(r0, r1):
                zc = z - (i + 0.5) * rowh
                t = (i + 0.5) / n
                v = (i + 0.5) * rowh
                w = cw if v < body else cw * max(0.08, 1 - (v - body) / foot)
                rbox((x, y - 0.02 + bulge(t, ph), zc), (w, 0.02, rowh * 1.1), (0, 0, 0),
                     M[mat], bevel=0.002)
            zc0 = z - 0.33
            for r, line in enumerate(rows):
                for c, ch_ in enumerate(line):
                    if ch_ != '#':
                        continue
                    zz = zc0 + ((nr - 1) / 2 - r) * px - px / 2
                    i = int((z - zz - px / 2) / rowh)
                    if not (r0 <= i < r1):
                        continue
                    u = (c - (nc - 1) / 2) * px
                    box(x + u, y - 0.03 + bulge((z - zz - px / 2) / (n * rowh), ph) - 0.012, zz,
                        px, 0.024, px, M['gold'], bevel=0)
        FK.cycle(name, banner_pose, (x, y, G), poses=8, period=per * 1.4)


YO, YI = -WALL - 0.42, -WALL + 0.42       # the gate's outer and inner faces
PW = 0.76                                  # passage 3.8 m wide


def passage(M, side, x0, x1, z_up):
    """What every gate shares (canonical SOUTH frame): stone piers and a lintel
    round the passage up to z_up, voussoirs, the cobbled floor, a threshold,
    open gate leaves, lanterns. The superstructure differs per gate (user
    2026-11-30: "die Torgebäude sollen nicht alle gleich sein")."""
    yo, yi, pw = YO, YI, PW
    pa, pb = GATE_A - pw / 2, GATE_A + pw / 2
    # plinth + piers + lintel
    for a0, a1 in ((x0, pa), (pb, x1)):
        box((a0 + a1) / 2, (yo + yi) / 2, G, a1 - a0 + 0.06, yi - yo + 0.06,
            0.18, M['stone_dk'], bevel=0.01)
        box((a0 + a1) / 2, (yo + yi) / 2, G + 0.18, a1 - a0, yi - yo,
            z_up - G - 0.18, M['stone'], bevel=0.01)
    box(GATE_A, (yo + yi) / 2, G + 0.86, pw, yi - yo, z_up - G - 0.86,
        M['stone'], bevel=0.01)
    # voussoirs: a dark arch ring on both faces
    for yy in (yo - 0.01, yi + 0.01):
        for i in range(9):
            a = math.pi * i / 8
            px = GATE_A - math.cos(a) * (pw / 2 + 0.04)
            pz = G + 0.62 + math.sin(a) * 0.24
            rbox((px, yy, pz), (0.09, 0.05, 0.09), (0, a - math.pi / 2, 0),
                 M['stone_dk'], bevel=0.006)
    # The passage's cobbled floor ends INSIDE the gate (user 2026-11-03: "es
    # hat Gehwegplatten auf dem Holz der Zugbrücke"): a cobble reaches up to
    # 0.11 past its path's end, so the path stops that far in, and a stone
    # threshold fills the rest up to the bridge, which stops at the gate.
    # a stone floor under the whole passage, so no grass shows between the
    # cobbles and the threshold (user 2026-12-02: "was macht das Grüne?")
    box(GATE_A, (yo + yi) / 2, G, pw, yi - yo, 0.02, M['stone_dk'], bevel=0)
    cobble_path(M, [(GATE_A, yi + 0.05), (GATE_A, yo + 0.16)], seed=31 + side)
    box(GATE_A, yo + 0.075, G, pw - 0.02, 0.15, 0.02, M['stone_dk'], bevel=0.004)
    # open gate leaves, swung inward against the passage walls
    for sgn in (-1, 1):
        hx = GATE_A + sgn * (pw / 2 - 0.03)
        rbox((hx, yi - 0.17, G + 0.40), (0.04, 0.32, 0.76), (0, 0, 0),
             M['planks'], bevel=0.004)
        for fz in (0.2, 0.6):
            box(hx - sgn * 0.025, yi - 0.17, G + 0.40 - 0.38 + fz * 0.76, 0.012,
                0.30, 0.03, M['iron'], bevel=0)
    # lanterns either side of the road, outside and in
    for a in (pa - 0.12, pb + 0.12):
        lantern(M, 's', yo, a, G + 0.78)
        lantern(M, 'n', yi, a, G + 0.78)


def gate_timber(M, side):
    """The half-timbered gatehouse: a plaster storey jettied out over the road,
    a gable roof whose ridge runs through the wall, a door on each side onto
    the wall walk."""
    x0, x1 = on_grid(GATE_A - 0.85), on_grid(GATE_A + 0.85)      # 8.5 m along the wall
    yo, yi = YO, YI
    z_up = G + 1.30                            # stone up to here
    z_eave = on_grid(G + 2.05)
    passage(M, side, x0, x1, z_up)
    # half-timbered upper storey, jettied out over the road
    j = DIM['jetty']
    ux0, ux1, uyo, uyi = (on_grid(v) for v in (x0 - 0.02, x1 + 0.02, yo - j, yi + j))
    box((ux0 + ux1) / 2, (uyo + uyi) / 2, z_up, ux1 - ux0, uyi - uyo,
        z_eave - z_up, M['plaster'], bevel=0.008)
    beam((ux0, uyo, z_up + 0.02), (ux1, uyo, z_up + 0.02), 0.07, M['timber'])
    beam((ux0, uyi, z_up + 0.02), (ux1, uyi, z_up + 0.02), 0.07, M['timber'])
    win = DIM['window_up']
    zc = z_up + 0.36
    for face, fixed in (('s', uyo), ('n', uyi)):
        wall_frame(M, face, fixed, ux0, ux1, z_up + 0.045, z_eave - 0.03, 6,
                   braces=(0, 5), holes=[(GATE_A - 0.42, win[0]),
                                         (GATE_A + 0.42, win[0])])
        for a, sh, gl in ((GATE_A - 0.42, 'teal', True), (GATE_A + 0.42, 'red', False)):
            window(M, face, fixed, a, zc, *win, sh, glow=gl)
    # Onto the wall walk (user 2026-11-30: "hier macht eine Türe mehr Sinn als
    # ein Fenster"): each side of the upper storey is a DOOR whose sill is the
    # walk's level, so the garrison steps out along the wall.
    dw, dh = DIM['door']
    for face, fixed in (('w', ux0), ('e', ux1)):
        wall_frame(M, face, fixed, uyo, uyi, z_up + 0.045, z_eave - 0.03, 3,
                   braces=(0, 2), holes=[((uyo + uyi) / 2, dw)])
        door(M, face, fixed, (uyo + uyi) / 2, dw, dh, WALL_TOP)
    # roof, ridge through the wall, gables to the road and to the yard
    gable_wall(M, 's', uyo, ux0, ux1, z_eave)
    gable_wall(M, 'n', uyi, ux0, ux1, z_eave)
    ridge = gable_roof(M, GATE_A, (uyo + uyi) / 2, z_eave, uyi - uyo, ux1 - ux0,
                       'y', M['roof'], oh=0.14, oe=0.15)
    ellipsoid(GATE_A, uyo - 0.15, ridge + 0.03, 0.05, 0.05, 0.07, M['gold'],
              egg=0.2)
    return x0, x1


def _crown(M, x0, x1, y0, y1, zc, sides='snwe'):
    """Merlons round a flat crown."""
    if 's' in sides:
        merlons(M, x0 + 0.08, x1 - 0.08, y0 + 0.07, zc)
    if 'n' in sides:
        merlons(M, x0 + 0.08, x1 - 0.08, y1 - 0.07, zc)
    if 'w' in sides:
        merlons(M, y0 + 0.2, y1 - 0.2, x0 + 0.07, zc, along='y')
    if 'e' in sides:
        merlons(M, y0 + 0.2, y1 - 0.2, x1 - 0.07, zc, along='y')


def gate_tower(M, side):
    """The EAST gate: a fortified gate tower of bare stone, no timber and no
    roof. Corbels (machicolations) carry a crown with merlons; arrow slits;
    a door on each side onto the wall walk; a pennant over the crown."""
    x0, x1 = GATE_A - 0.80, GATE_A + 0.80
    yo, yi = YO, YI
    z_up, z_top = G + 1.30, G + 2.55
    passage(M, side, x0, x1, z_up)
    ym = (yo + yi) / 2
    box(GATE_A, ym, z_up, x1 - x0, yi - yo, z_top - z_up, M['stone'], bevel=0.01)
    for face, fixed in (('s', yo), ('n', yi)):
        for i in range(8):
            a = x0 + 0.08 + (x1 - x0 - 0.16) * i / 7
            rbox(P(face, fixed, a, z_top - 0.10, 0.05), D(face, 0.07, 0.10, 0.14),
                 (0, 0, 0), M['stone_dk'], bevel=0.005)
        for a in (GATE_A - 0.4, GATE_A + 0.4):
            rbox(P(face, fixed, a, G + 1.85, 0.012), D(face, 0.07, 0.05, 0.30),
                 (0, 0, 0), M['pane'], bevel=0)
    box(GATE_A, ym, z_top - 0.02, x1 - x0 + 0.12, yi - yo + 0.12, 0.12,
        M['stone_dk'], bevel=0.008)
    _crown(M, x0 - 0.06, x1 + 0.06, yo - 0.06, yi + 0.06, z_top + 0.10)
    dw, dh = DIM['door']
    for face, fixed in (('w', x0), ('e', x1)):
        door(M, face, fixed, ym, dw, dh, WALL_TOP)
    # on the third merlon of the road-side crenellation (_crown's spacing)
    monster_flag(M, x0 + 0.02 + (x1 - x0 - 0.04) * 2 / 5, yo + 0.01, z_top + 0.28,
                 0.5, 0.3, 'owl',
                 anim_name=f'banner{side}g', period=2.3)
    return x0, x1


def gate_arch(M, side):
    """The NORTH gate: no building at all (user 2026-11-30: "es braucht auch
    nicht immer ein Gebäude") — a plain portal in the wall, the wall walk and
    its crenellation running straight on over the arch."""
    x0, x1 = GATE_A - 0.55, GATE_A + 0.55
    yo, yi = YO, YI
    z_up = G + 1.30
    passage(M, side, x0, x1, z_up)
    ym = (yo + yi) / 2
    box(GATE_A, ym, z_up, x1 - x0, yi - yo, WALL_TOP - z_up, M['stone'], bevel=0.01)
    box(GATE_A, yo + 0.02, WALL_TOP - 0.10, x1 - x0 + 0.02, 0.08, 0.06,
        M['stone_dk'], bevel=0.004)             # the string course
    merlons(M, x0 + 0.05, x1 - 0.05, yo + 0.07, WALL_TOP)
    box(GATE_A, yi - 0.04, WALL_TOP, x1 - x0, 0.08, 0.20, M['stone'], bevel=0.006)
    # the keystone, bold enough to read
    rbox((GATE_A, yo - 0.02, G + 0.96), (0.14, 0.06, 0.16), (0, 0, 0),
         M['stone_dk'], bevel=0.006)
    return x0, x1

def gate_main(M, side):
    """The SOUTH gate, the MAIN gate: two roofed round turrets flank a stone
    block that carries the castle's monster. (The small bastion beside it was
    dropped again, user 2026-11-30.)"""
    x0, x1 = GATE_A - 0.95, GATE_A + 0.95
    yo, yi = YO, YI
    z_up, z_top = G + 1.30, G + 2.15
    passage(M, side, x0, x1, z_up)
    ym = (yo + yi) / 2
    box(GATE_A, ym, z_up, x1 - x0, yi - yo, z_top - z_up, M['stone'], bevel=0.01)
    box(GATE_A, ym, z_top - 0.02, x1 - x0 + 0.10, yi - yo + 0.10, 0.10,
        M['stone_dk'], bevel=0.008)
    # The gate reaches BACK into the yard and the walk widens beside it, so
    # the turrets' doors have room (user 2026-11-30).
    ext = 0.35                                    # the stairs' start
    ye = yi + ext
    extg = ext + 0.5                              # the gate block reaches back to the stairs' back edge
    yeg = yi + extg
    ymg = (yi + yeg) / 2
    pa, pb = GATE_A - PW / 2, GATE_A + PW / 2
    for a0, a1 in ((x0, pa), (pb, x1)):
        box((a0 + a1) / 2, ymg, G, a1 - a0, extg, z_up - G, M['stone'], bevel=0.01)
    box(GATE_A, ymg, G + 0.86, PW, extg, z_up - G - 0.86, M['stone'], bevel=0.01)
    box(GATE_A, ymg, z_up, x1 - x0, extg, z_top - z_up, M['stone'], bevel=0.01)
    box(GATE_A, ymg + 0.02, z_top - 0.02, x1 - x0 + 0.10, extg + 0.06, 0.04,
        M['stone_dk'], bevel=0.008)
    # The crown's yard-side teeth stop where each second flight arrives.
    n2 = 7                                        # flight B: walk level -> gate roof
    flights = []                                  # (side, xs, xe)
    for sg, xbase in ((-1, x0), (1, x1)):
        flights.append((sg, xbase + sg * PAD_LEN, xbase))   # the flight lies OUTSIDE the gate block, ending at its face
    skips = None                                  # the parapet runs on into the crown's teeth: no gap
    merlons(M, x0 + 0.08, x1 - 0.08, yo - 0.05 + 0.07, z_top + 0.08)
    merlons(M, x0 + 0.08, x1 - 0.08, yeg + 0.05 - 0.07, z_top + 0.08, skip=skips)
    # The walk widens beside the gate, on BOTH sides alike, out to y = -2.93.
    # Each widening carries a second flight up to the gate roof (user
    # 2026-12-01); its parapets run on from the wall's yard-side parapet, round
    # the widening and up the flight into the crown's yard-side teeth, so the
    # whole line of teeth is one.
    yw = -WALL + WALL_T / 2
    yin = ye + 0.5
    top0, top1 = WALL_TOP, z_top + 0.08
    yb2, ym2 = yin, ye + 0.25
    for sg, xs, xe in flights:
        xbase = x0 if sg < 0 else x1
        xo = xbase + sg * PAD_LEN                  # the widening's outer end
        xa_, xb_ = min(xo, xbase), max(xo, xbase)
        box((xa_ + xb_) / 2, (yw + yin) / 2, G, xb_ - xa_, yin - yw + 0.05,
            WALL_TOP - G, M['stone'], bevel=0.01)
        box(xo - sg * 0.04, (yw + yin) / 2, WALL_TOP, 0.08, yin - yw, 0.20,
            M['stone'], bevel=0.006)               # the small side, closed
        xp0, xp1 = min(xo, xs), max(xo, xs)
        box((xp0 + xp1) / 2, yin - 0.04, WALL_TOP, xp1 - xp0, 0.08, 0.20, M['stone'],
            bevel=0.006)
        # flight B: solid stone treads, a stepped parapet on the open side
        run2 = (xe - xs) / n2
        for i in range(n2):
            hz = top0 + (top1 - top0) * (i + 1) / n2
            xcn = xs + run2 * (i + 0.5)
            box(xcn, ym2, G, abs(run2) + 0.004, 0.5, hz - G, M['stone'], bevel=0.004)
            box(xcn, yb2 - 0.035, hz, abs(run2) + 0.004, 0.07, 0.20, M['stone'], bevel=0.004)
            box(xcn, yb2 - 0.035, hz + 0.20, abs(run2) + 0.004, 0.09, 0.02, M['stone_dk'],
                bevel=0.003)
    emblem(M, 'dragon', GATE_A, yo, G + 1.75, 0.05, -1)
    # the two turrets, standing out of the wall line towards the road
    r = 0.42
    ty = -WALL                                 # on the wall's own line, so the walk meets the door
    for k, tx in enumerate((x0 + 0.02, x1 - 0.02)):
        th = 2.75                              # tall, and WITHOUT a roof
        cyl(tx, ty, G, r + 0.05, r + 0.04, 0.18, M['stone_dk'], seg=24)
        cyl(tx, ty, G + 0.18, r, r * 0.96, th, M['stone'], seg=24)
        cyl(tx, ty, G + 0.18 + th - 0.02, r * 1.10, r * 1.10, 0.10, M['stone_dk'], seg=24)
        zt = G + 0.18 + th + 0.08
        sgn = 1 if k == 0 else -1
        ph = math.radians(3 * sgn)             # puts a merlon gap at the ladder
        for i in range(10):                    # crown of merlons
            a = 2 * math.pi * i / 10 + ph
            rbox((tx + math.cos(a) * r * 1.04, ty + math.sin(a) * r * 1.04, zt + 0.10),
                 (0.11, 0.15, 0.2), (0, 0, a), M['stone'], bevel=0.006)
        # arrow slits at angles that stay clear of the wall-walk door (0/180)
        for a in (math.radians(-60), math.radians(-120), math.radians(-90)):
            for zc in (G + 0.9, G + 1.7, G + 2.65):     # clear of the crown's teeth
                rz = r * (1 - 0.04 * (zc - G - 0.18) / th) + 0.012
                rbox((tx + math.cos(a) * rz, ty + math.sin(a) * rz, zc),
                     (0.06, 0.07, 0.26), (0, 0, a), M['pane'], bevel=0)
        # the door onto the wall walk faces the wall's own side
        tower_door(M, tx, ty, math.radians(160 if k == 0 else 20), r * 0.98)
        # and a second door, onto the gate's roof (user 2026-12-01)
        tower_door(M, tx, ty, 0.0 if k == 0 else math.pi, r * 0.98, z0=z_top + 0.08)
        # the way up inside: a trapdoor on the platform, the flag beside it
        hzp = G + 0.18 + th + 0.08
        hxx, hyy = tx, ty + 0.17
        box(hxx, hyy, hzp, 0.24, 0.20, 0.02, M['stone_dk'], bevel=0.004)
        box(hxx, hyy, hzp + 0.02, 0.18, 0.14, 0.03, M['planks'], bevel=0.004)
        for sx in (-1, 1):
            box(hxx + sx * 0.05, hyy, hzp + 0.05, 0.03, 0.14, 0.017, M['iron'], bevel=0)
        cyl(hxx, hyy - 0.05, hzp + 0.05, 0.03, 0.03, 0.017, M['iron'], seg=10)
        am = 2 * math.pi * 7 / 10 + ph          # an outward merlon of the crown
        monster_flag(M, tx + math.cos(am) * r * 1.04, ty + math.sin(am) * r * 1.04,
                     zt + 0.18, 0.5, 0.28, 'phoenix', 'banner2',
                     anim_name=f'banner{side}m{k}', period=2.4 + 0.2 * k)
    # murder holes: two small grilles let INTO the stone of the roof, centred
    # over the passage, 20 cm below the floor, no timber (user 2026-12-03). The
    # roof's top layer is built round them, the floor of each is dark, the bars
    # stand in it.
    gw, gd = 0.50, 0.26
    zc0, zcap = z_top + 0.02, 0.06
    ycen = (yo + yeg) / 2
    hy = (ycen - 0.22, ycen + 0.22)
    xl, xr = GATE_A - (x1 - x0 + 0.10) / 2, GATE_A + (x1 - x0 + 0.10) / 2
    yl, yr = yo - 0.05, yeg + 0.05
    hxl, hxr = GATE_A - gw / 2, GATE_A + gw / 2
    for a, b, c, d in ((xl, hxl, yl, yr), (hxr, xr, yl, yr),
                       (hxl, hxr, yl, hy[0] - gd / 2),
                       (hxl, hxr, hy[0] + gd / 2, hy[1] - gd / 2),
                       (hxl, hxr, hy[1] + gd / 2, yr)):
        box((a + b) / 2, (c + d) / 2, zc0, b - a, d - c, zcap, M['stone_dk'], bevel=0.004)
    for my in hy:
        box(GATE_A, my, zc0, gw, gd, 0.02, M['pane'], bevel=0)          # the dark floor
        for i in range(5):                                         # bars along y
            bx = GATE_A - gw / 2 + 0.03 + (gw - 0.06) * i / 4
            box(bx, my, zc0 + 0.02, 0.035, gd, 0.02, M['iron'], bevel=0)
        for sy in (-0.075, 0.075):                                 # bars across
            box(GATE_A, my + sy, zc0 + 0.02, gw, 0.035, 0.02, M['iron'], bevel=0)
    # the big opening on the yard side: a lowered portcullis in it, and a normal
    # door in the stone on each side of it (user 2026-12-03)
    yy = yeg + 0.03
    for i in range(9):
        bx = GATE_A - PW / 2 + 0.05 + (PW - 0.10) * i / 8
        box(bx, yy, G + 0.34, 0.035, 0.04, 0.52, M['iron'], bevel=0)
    for zz in (G + 0.42, G + 0.62, G + 0.80):
        box(GATE_A, yy, zz, PW, 0.04, 0.035, M['iron'], bevel=0)
    # the road's stone floor runs on under the gate's back part too
    box(GATE_A, ymg, G, PW, extg, 0.02, M["stone_dk"], bevel=0)
    return x0, x1

def gatehouse(M, side):
    """Four different gates (canonical SOUTH frame, turned by the caller):
    side 0 the main gate with its bastion, 1 a fortified stone tower, 2 a bare
    portal, 3 the half-timbered gatehouse."""
    return (gate_main, gate_tower, gate_arch, gate_timber)[side % 4](M, side)


def build():
    random.seed(23)
    M = materials()

    # ── one side, four times ──────────────────────────────
    for q in range(4):
        before = set(bpy.data.objects)
        gx0, gx1 = gatehouse(M, q)
        kind, sa, sb = STAIRS.get(q, (None, None, None))
        # exact openings in the yard-side parapet: a stair's landing, a
        # ladder, and every door from a building onto the walk
        gp = list(DOORGAP.get(q, []))
        if kind == 'ladder':
            gp.append((sa - 0.2, sa + 0.2))
        elif kind:
            gp.append((sb - 0.45, sb))
        # merlons keep clear of the doors: at a tower 0.28 beyond its shaft,
        # at a gate by how far its door stands out (main gate's turrets most)
        gm = {0: 0.75, 1: 0.3, 3: 0.3}.get(q, 0.1)
        tl = TOWER_R + 0.3                    # teeth clear of a tower door
        pl = PAD_LEN if q == 0 else 0.0
        curtain(M, -WALL + TOWER_R * 0.6, gx0, gap=gp, lo=-WALL + tl, hi=gx0 - gm,
                pad=(0.38, pl))
        curtain(M, gx1, WALL - TOWER_R * 0.6, gap=gp, lo=gx1 + gm, hi=WALL - tl,
                pad=(pl, 0.38))
        if kind == 'ladder':
            ladder(M, sa)
        elif kind:
            stairs(M, sa, sb, kind)
        # None of the round towers has a roof (user 2026-11-30). The
        # The north-east corner is the KEEP, not a
        # round tower. The flag's anim is named banner<q>t so its pivot is
        # turned with the side.
        if q != 1:
            round_tower(M, WALL, -WALL, f'{q}t')
        # this side's road out of the gate, up to the entrance cell's edge,
        # and in to the yard's plaza
        moat_side(M)
        cobble_path(M, [(GATE_A, -WALL + 0.47), (GATE_A, -1.0)], seed=50 + q)
        # banners either side of the gatehouse on the wall's outer face
        bx = (-2.0, 2.7)
        for i, x in enumerate(bx):
            p = _rot((x, -WALL - WALL_T / 2 - 0.02, 0), q)
            # built in the canonical frame, then turned with the rest — the
            # anim pivot is given already turned
            wall_banner(M, x, -WALL - WALL_T / 2 - 0.02, f'banner{q}{i}',
                        'banner' if i == 0 else 'banner2',
                        ('dragon', 'phoenix', 'owl')[(q + i) % 3])
        new = [o for o in bpy.data.objects if o not in before]
        _turned(new, q)
        # pivots of this side's moving parts, turned the same way
        for spec in ANIMS:
            if spec['name'].startswith((f'banner{q}',)) and not spec.get('_turned'):
                spec['pivot'] = _rot(spec['pivot'], q)
                spec['_turned'] = True

    # ── the yard: the square, the lord's hall and keep, the garrison ──
    plaza(M)
    palas(M)
    keep(M)
    garrison(M)


def _noise(seed):
    g = {}
    r = random.Random(seed)

    def n(a, b):
        if (a, b) not in g:
            g[(a, b)] = r.random()
        return g[(a, b)]

    def noise(x, y, f=16):
        gx, gy = x // f, y // f
        tx, ty = (x % f) / f, (y % f) / f
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a = n(gx, gy) * (1 - tx) + n(gx + 1, gy) * tx
        b = n(gx, gy + 1) * (1 - tx) + n(gx + 1, gy + 1) * tx
        return a * (1 - ty) + b * ty
    return noise


def sea_surface(M, x0, x1, y0, y1, z, seed=41):
    """The moat's top: one quad per voxel block, each in one of the ocean's
    tones (terrain_voxel.water_pick's recipe: noise patches, speckle, short
    crest dashes), so the voxeliser gives the ocean's look."""
    ix0, ix1 = math.floor(x0 / VOX), math.ceil(x1 / VOX)
    iy0, iy1 = math.floor(y0 / VOX), math.ceil(y1 / VOX)
    rnd = random.Random(seed)
    noise = _noise(seed)
    bm = bmesh.new()
    verts = {}

    def vert(i, j):
        if (i, j) not in verts:
            verts[(i, j)] = bm.verts.new((i * VOX, j * VOX, z))
        return verts[(i, j)]
    for i in range(ix0, ix1):
        for j in range(iy0, iy1):
            t = noise(i, j, 16)
            c = 3 if t < 0.3 else (0 if t < 0.6 else 2)
            if (i + j) % 13 == 0 and noise(i + 300, j, 7) > 0.62:
                c = 4
            if rnd.random() < 0.25:
                c = rnd.choice([0, 1, 2, 3])
            if rnd.random() < 0.006:
                c = 4
            f = bm.faces.new((vert(i, j), vert(i + 1, j), vert(i + 1, j + 1),
                              vert(i, j + 1)))
            f.material_index = c
    me = bpy.data.meshes.new('sea')
    bm.to_mesh(me)
    bm.free()
    for k in range(len(OCEAN)):
        me.materials.append(M[f'sea{k}'])
    ob = bpy.data.objects.new('sea', me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ── the moat (user 2026-11-03: the Wasserburg, concept 1) ──
def moat_side(M):
    """The SOUTH stretch of the moat (canonical frame), between the wall and
    the edge of the footprint, and the drawbridge over it at the gate."""
    y0 = -H / 2 + 0.03                                    # the footprint's outer edge
    # The moat is gone (user 2026-12-12: "Wassergraben entfernen"); what is
    # left is the drawbridge, lowered onto the ground.
    # the bridge: planks on two beams, chains up to the gatehouse; it ends
    # at the gate's outer face, where the stone threshold begins
    bw = 0.62
    ye = -WALL - 0.42 - 0.005
    yb = y0 - 0.22                          # longer, and a little over the footprint's edge (user 2026-12-12)
    for sg in (-1, 1):
        beam((GATE_A + sg * bw * 0.38, yb, G - 0.01),
             (GATE_A + sg * bw * 0.38, ye, G - 0.01), 0.05, M['timber'])
    n = max(6, int((ye - yb) / 0.06))
    for i in range(n):
        y = yb + (ye - yb) * (i + 0.5) / n
        rbox((GATE_A, y, G + 0.025), (bw, (ye - yb) / n * 0.92, 0.03), (0, 0, 0),
             M['planks'], bevel=0.003)
    for sg in (-1, 1):
        beam((GATE_A + sg * bw * 0.46, yb + 0.05, G + 0.04),
             (GATE_A + sg * bw * 0.46, -WALL - 0.44, G + 0.95), 0.014, M['iron'],
             bevel=0)
        beam((GATE_A + sg * bw * 0.46, yb + 0.02, G),
             (GATE_A + sg * bw * 0.46, yb + 0.02, G + 0.12), 0.04, M['timber'])


def rim_ring(M, rad, z, h, n, w):
    """A ring of stone blocks round a basin's edge (a hollow rim)."""
    for k in range(n):
        a = 2 * math.pi * k / n
        rbox((math.cos(a) * rad, math.sin(a) * rad, z + h / 2),
             (w, 2 * math.pi * rad / n * 1.12, h), (0, 0, a), M['stone'], bevel=0.004)


def fountain(M):
    """The assembly square's fountain: two bowls, a column, streams that flow (pale beads run along them),
    ripples drifting on both water surfaces. Built at the origin."""
    FK.std_water(M)
    # the fountain, big enough to read from the camera (user 2026-11-30: "den
    # Brunnen sieht man fast nicht"): a wide basin, a tall column, a second
    # bowl and a gold finial with a jet of water
    r = 0.62                                   # smaller (user 2026-11-30)
    # basin: stone body below, a RING of rim blocks round the top, and a real
    # water volume inside it, its surface clearly under the rim (no coplanar tie)
    cyl(0, 0, G, r + 0.05, r + 0.05, 0.06, M['stone_dk'], seg=32)
    cyl(0, 0, G + 0.05, r, r, 0.19, M['stone'], seg=32)               # floor, to G+0.24
    rim_ring(M, r - 0.05, G + 0.24, 0.13, 28, 0.10)                    # rim top G+0.37
    cyl(0, 0, G + 0.23, r - 0.09, r - 0.09, 0.09, M['water_std'], seg=32)   # water to G+0.32
    cyl(0, 0, G + 0.23, 0.32, 0.32, 0.095, M['water_std'], seg=28)          # a deeper tone near the column
    FK.ripple_water(M, 'round', 'cfbasin', 0, 0, G + 0.338, r - 0.09, r - 0.09, seed=11, n=18, period=18.0)
    cyl(0, 0, G + 0.31, 0.15, 0.11, 0.50, M['stone'], seg=20)
    # upper bowl: body, rim ring, water inside
    cyl(0, 0, G + 0.74, 0.34, 0.27, 0.06, M['stone'], seg=26)
    rim_ring(M, 0.285, G + 0.79, 0.09, 20, 0.07)
    cyl(0, 0, G + 0.78, 0.24, 0.24, 0.08, M['water_std'], seg=24)           # water to G+0.86
    FK.ripple_water(M, 'round', 'cfbowl', 0, 0, G + 0.865, 0.24, 0.24, seed=12, n=8, period=14.0)
    cyl(0, 0, G + 0.83, 0.055, 0.04, 0.28, M['stone'], seg=12)
    cyl(0, 0, G + 1.08, 0.04, 0.012, 0.16, M['water_std'], seg=10)     # the jet
    ellipsoid(0, 0, G + 1.26, 0.06, 0.06, 0.06, M['gold'], egg=0.2)
    # Spraying water (user 2026-12-12): CONTINUOUS jets, not droplets ("bitte
    # kontinuierliche Wasserstrahle"): every arc is one unbroken tube of
    # overlapping segments that leaves the jet's tip and lands in the upper
    # bowl, and more leave the bowl's rim and land in the basin. The ends dip
    # under the water, so the stream seems to flow in. The arcs are bobbing
    # layers with their own pace (a gentle pulse along the whole stream).
    def arc(r0, r1, z0, z1, lift, ang, tag, per, amp, th=0.034, m=14):
        pts = []
        for j in range(m + 1):
            t = j / m
            rr = r0 + (r1 - r0) * t
            zz = G + z0 + (z1 - z0) * t + lift * 4 * t * (1 - t)
            pts.append((math.cos(ang) * rr, math.sin(ang) * rr, zz))
        FK.flow(M, f'fountain_{tag}', pts, th, poses=6, period=per * 1.6, base=lambda j: 'water_std')
    for i in range(6):
        arc(0.03, 0.21, 1.23, 0.84, 0.22, math.pi * i / 3 + 0.2, f'a{i}',
            1.3 + 0.11 * i, 0.006 + 0.0015 * (i % 3))
    for i in range(6):
        arc(0.31, 0.50, 0.83, 0.30, 0.14, math.pi * i / 3 + 0.5, f'b{i}',
            1.5 + 0.13 * i, 0.005 + 0.0015 * (i % 2))


def plaza(M):
    """The assembly square where the four gate roads meet, a fountain in it."""
    cobble_path(M, [(-1.2, 0.0), (1.2, 0.0)], seed=61, width=1.5)
    cobble_path(M, [(0.0, -1.0), (0.0, 1.0)], seed=62, width=1.0)
    fountain(M)
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        if i == 1:
            continue                            # the palas stair stands there
        flower_patch(M, math.cos(a) * 1.5, math.sin(a) * 1.5, 4,
                     ['fl_red', 'fl_yel', 'fl_white', 'fl_pink'], 70 + i,
                     rx=0.08, ry=0.08)


# ── the garrison (user 2026-11-03: "mehr militärische Gebäude im Innenhof
# und weniger Wohngebäude") ──
def shield(M, face, fixed, a, z, mat, r=0.08):
    """A round shield hung flat on a wall, a gold boss in its middle."""
    c = P(face, fixed, a, z, 0.03)
    b = P(face, fixed, a, z, 0.06)
    if face in ('s', 'n'):
        ellipsoid(c.x, c.y, c.z, r, 0.018, r, M[mat], seg=18, rings=10)
        ellipsoid(b.x, b.y, b.z, 0.025, 0.016, 0.025, M['gold'], seg=10, rings=6)
    else:
        ellipsoid(c.x, c.y, c.z, 0.018, r, r, M[mat], seg=18, rings=10)
        ellipsoid(b.x, b.y, b.z, 0.016, 0.025, 0.025, M['gold'], seg=10, rings=6)


def weapon_rack(M, x, y, along='x', n=4):
    """Two posts, two rails, spears leaning on the top rail."""
    L = 0.42

    def pt(a, b, z):
        return (x + a, y + b, z) if along == 'x' else (x + b, y + a, z)
    for sg in (-1, 1):
        beam(pt(sg * L / 2, 0, G), pt(sg * L / 2, 0, G + 0.30), 0.028, M['timber'])
    beam(pt(-L / 2, 0, G + 0.27), pt(L / 2, 0, G + 0.27), 0.022, M['timber'])
    beam(pt(-L / 2, 0, G + 0.07), pt(L / 2, 0, G + 0.07), 0.022, M['timber'])
    for i in range(n):
        a = -L / 2 + L * (i + 0.5) / n
        beam(pt(a, -0.07, G + 0.005), pt(a, 0.022, G + 0.52), 0.013, M['timber'])
        tip = pt(a, 0.026, G + 0.56)
        ellipsoid(*tip, 0.013, 0.013, 0.04, M['iron'], seg=8, rings=6)


def barracks(M):
    """The Kaserne, against the west wall: the garrison's quarters — a long stone ground
    floor with a timbered storey on it, two doors onto the west gate's road,
    the company's shields hung between them."""
    x0, x1, y0, y1 = (on_grid(v) for v in (-3.95, -1.3, -3.0, -1.5))   # against the west wall, wall planes on whole voxels
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    z1, z2 = on_grid(G + 0.95), on_grid(G + 1.90)          # eaves above the wall's parapet, on the voxel grid
    box(xm, ym, G, x1 - x0 + 0.06, y1 - y0 + 0.06, 0.14, M['stone_dk'], bevel=0.008)
    box(xm, ym, G + 0.14, x1 - x0, y1 - y0, z1 - G - 0.14, M['stone'], bevel=0.008)
    box(xm, ym, z1, x1 - x0, y1 - y0, z2 - z1, M['plaster'], bevel=0.006)
    win, win_up = DIM['window'], DIM['window_up']
    dw, dh = DIM['door']
    doors = (1, 3)
    for face, fixed, a0, a1, n in (('s', y0, x0, x1, 5), ('n', y1, x0, x1, 5),
                                    ('e', x1, y0, y1, 2), ('w', x0, y0, y1, 2)):
        if face == 'w':
            continue                    # against the wall: nothing to see
        span = a1 - a0
        spots = [a0 + span * (i + 0.5) / n for i in range(n)]
        for i, a in enumerate(spots):
            if face == 'n' and i in doors:
                door(M, face, fixed, a, dw, dh, G + 0.14)
                st = P(face, fixed, a, G + 0.03, 0.09)
                rbox((st.x, st.y, G + 0.035), D(face, dw + 0.12, 0.16, 0.07),
                     (0, 0, 0), M['stone'], bevel=0.006)
                lantern(M, face, fixed, a + dw / 2 + 0.07, G + 0.14 + dh - 0.02)
            else:
                window(M, face, fixed, a, G + 0.50, *win, None, glow=i % 2 == 1)
        if face in ('n', 's'):
            for i in range(n - 1):
                shield(M, face, fixed, (spots[i] + spots[i + 1]) / 2, G + 0.50,
                       'banner' if i % 2 == 0 else 'banner2')
        wall_frame(M, face, fixed, a0, a1, z1 + 0.045, z2 - 0.03, 2 * n,
                   braces=(0, 2 * n - 1), holes=[(a, win_up[0]) for a in spots])
        for i, a in enumerate(spots):
            window(M, face, fixed, a, z1 + 0.36, *win_up,
                   ('red', 'teal')[i % 2], glow=i % 3 == 0)
    # a door from the upper floor onto the wall walk (user 2026-12-01)
    door(M, 'w', x0, ym, *DIM['door'], WALL_TOP)
    gable_wall(M, 'e', x1, y0, y1, z2)
    gable_wall(M, 'w', x0, y0, y1, z2)
    ridge = gable_roof(M, xm, ym, z2, x1 - x0, y1 - y0, 'x', M['roof'],
                       oh=0.12, oe=0.12)
    chimney(M, x0 + 0.55, ym + 0.2, ridge - 0.38, 0.5)
    chimney(M, x1 - 0.55, ym + 0.2, ridge - 0.38, 0.5)
    monster_flag(M, xm, ym, ridge + 0.05, 0.5, 0.34, 'phoenix', 'banner2', anim_name='flag_barracks', period=2.7)
    # the spears for the morning muster, by the east gable
    weapon_rack(M, -1.7, -1.15, 'x')


def armory(M):
    """The Zeughaus, NE quarter beside the keep: two storeys of stone with
    only slits for windows, a timbered gable, an iron-studded double door
    under a shield and two crossed swords."""
    x0, x1, y0, y1 = (on_grid(v) for v in (0.5, 1.6, 2.2, 3.95))
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    z1 = on_grid(G + 1.95)
    box(xm, ym, G, x1 - x0 + 0.06, y1 - y0 + 0.06, 0.12, M['stone_dk'], bevel=0.008)
    box(xm, ym, G + 0.12, x1 - x0, y1 - y0, z1 - G - 0.12, M['stone'], bevel=0.008)
    box(xm, ym, z1 - 0.06, x1 - x0 + 0.04, y1 - y0 + 0.04, 0.06, M['stone_dk'],
        bevel=0.004)
    for face, fixed, a0, a1, n in (('s', y0, x0, x1, 3), ('n', y1, x0, x1, 3),
                                    ('e', x1, y0, y1, 3), ('w', x0, y0, y1, 3)):
        if face == 'n':
            continue                    # that face stands against the wall: nothing to see
        for i in range(n):
            a = a0 + (a1 - a0) * (i + 0.5) / n
            for zc in (G + 0.45, G + 0.95, G + 1.45):
                if face == 's' and i == 1 and zc < G + 0.6:
                    continue
                rbox(P(face, fixed, a, zc, 0.012), D(face, 0.06, 0.05, 0.2),
                     (0, 0, 0), M['pane_glow' if zc > G + 0.6 and i == 1 else 'pane'],
                     bevel=0)
    door(M, 's', y0, xm, *DIM['door_wide'], G + 0.12)
    for sg in (-1, 1):
        lantern(M, 's', y0, xm + sg * 0.22, G + 0.52)
    shield(M, 's', y0, xm, G + 0.80, 'banner', r=0.1)
    for sg in (-1, 1):
        beam(P('s', y0, xm - 0.15 * sg, G + 0.66, 0.058),
             P('s', y0, xm + 0.15 * sg, G + 0.94, 0.058), 0.011, M['iron'], bevel=0)
    door(M, 'n', y1, xm, *DIM['door'], WALL_TOP)       # onto the north wall's walk
    gable_wall(M, 's', y0, x0, x1, z1)
    gable_wall(M, 'n', y1, x0, x1, z1)
    ridge = gable_roof(M, xm, ym, z1, y1 - y0, x1 - x0, 'y', M['roof2'], oh=0.1,
                       oe=0.1)
    chimney(M, xm + 0.22, y1 - 0.4, ridge - 0.38, 0.5)       # one per wing
    monster_flag(M, xm, ym, ridge + 0.05, 0.5, 0.34, 'owl', anim_name='flag_armory', period=2.5)
    cobble_path(M, [(xm, y0 - 0.2), (xm, 0.9)], seed=83)
    weapon_rack(M, 2.25, 2.8, 'y')
    for (x, y) in ((0.7, 1.95), (1.4, 1.97)):
        barrel(M, x, y, r=0.07, h=0.17)


def smithy(M):
    """The Waffenschmiede, SE quarter: an open lean-to against the south wall,
    the forge glowing under a stone hood, an anvil on its stump, a quench
    tub."""
    x0, x1 = 1.6, 3.0
    yb, yf = -WALL + WALL_T / 2, -3.2          # against the wall, open front
    zb, zf = G + 1.05, G + 0.80
    xm = (x0 + x1) / 2
    box(xm, (yb + yf) / 2, G, x1 - x0, yf - yb, 0.015, M['stone_dk'], bevel=0)
    xs = (x0 + 0.04, xm, x1 - 0.04)
    for x in xs:
        beam((x, yf, G), (x, yf, zf), 0.035, M['timber'])
    for x in (xs[0], xs[2]):
        beam((x, yb + 0.04, G), (x, yb + 0.04, zb), 0.035, M['timber'])
    beam((xs[0], yf, zf), (xs[2], yf, zf), 0.03, M['timber'])
    beam((xs[0], yb + 0.04, zb), (xs[2], yb + 0.04, zb), 0.03, M['timber'])
    for x in (xs[0], xs[2]):
        beam((x, yb + 0.04, zb), (x, yf, zf), 0.03, M['timber'])
    # the roof: one tiled slope, down to the yard
    L = math.hypot(yf - yb, zb - zf)
    ang = math.atan2(zb - zf, yf - yb)
    rbox((xm, (yb + yf) / 2 + 0.07, (zb + zf) / 2 + 0.05),
         (x1 - x0 + 0.2, L + 0.14, 0.05), (-ang, 0, 0), M['roof2'], bevel=0.004)
    # forge, coals, hood and its flue up past the wall walk
    fx = 2.62
    box(fx, yb + 0.2, G, 0.44, 0.38, 0.22, M['stone'], bevel=0.008)
    box(fx, yb + 0.2, G + 0.22, 0.32, 0.26, 0.025, M['lamp'], bevel=0)
    box(fx, yb + 0.12, G + 0.45, 0.34, 0.24, 0.12, M['stone_dk'], bevel=0.006)
    box(fx, yb + 0.12, G + 0.57, 0.22, 0.20, 1.05, M['stone'], bevel=0.006)
    # the anvil
    cyl(2.05, -3.5, G, 0.075, 0.08, 0.13, M['planks'], seg=14)
    box(2.05, -3.5, G + 0.13, 0.17, 0.075, 0.07, M['iron'], bevel=0.004)
    ellipsoid(2.155, -3.5, G + 0.175, 0.05, 0.022, 0.022, M['iron'], seg=10, rings=6)
    # the quench tub
    cyl(2.38, -3.38, G, 0.075, 0.08, 0.13, M['planks'], seg=16)
    cyl(2.38, -3.38, G + 0.115, 0.06, 0.06, 0.01, M['water'], seg=16)
    crate(M, 1.8, -3.72, 0.14, 0.2)


def training_ground(M):
    """The Exerzierplatz, SE quarter in front of the smithy: trampled earth,
    straw dummies in a row, two archery butts, a rack of spears."""
    x0, x1, y0, y1 = 1.32, 3.55, -2.75, -0.1
    box((x0 + x1) / 2, (y0 + y1) / 2, G, x1 - x0, y1 - y0, 0.012, M['dirt'], bevel=0)
    for y in (-2.25, -1.6, -0.95):
        dummy(M, 3.2, y)
    for x in (1.75, 2.45):
        target(M, x, -0.42)
    weapon_rack(M, 1.85, -2.45, 'x')


def dummy(M, x, y):
    """A straw man on a post, his arms out along the y axis."""
    box(x, y, G + 0.012, 0.16, 0.035, 0.03, M['timber'], bevel=0.004)
    box(x, y, G + 0.012, 0.035, 0.16, 0.03, M['timber'], bevel=0.004)
    beam((x, y, G + 0.04), (x, y, G + 0.36), 0.02, M['timber'])
    ellipsoid(x, y, G + 0.23, 0.05, 0.065, 0.1, M['straw_dummy'], seg=14, rings=10)
    ellipsoid(x, y, G + 0.27, 0.028, 0.15, 0.028, M['straw_dummy'], seg=12, rings=8)
    ellipsoid(x, y, G + 0.37, 0.042, 0.042, 0.048, M['sack'], seg=14, rings=10)


def target(M, x, y):
    """An archery butt on three legs, its face to the south (to the
    archers' line, and to the camera)."""
    zc = G + 0.30
    ellipsoid(x, y, zc, 0.15, 0.03, 0.15, M['straw_dummy'], seg=24, rings=12)
    ellipsoid(x, y - 0.022, zc, 0.105, 0.03, 0.105, M['banner2'], seg=22, rings=12)
    ellipsoid(x, y - 0.044, zc, 0.062, 0.03, 0.062, M['linen'], seg=18, rings=10)
    ellipsoid(x, y - 0.066, zc, 0.026, 0.03, 0.026, M['gold'], seg=12, rings=8)
    for sg in (-1, 1):
        beam((x + sg * 0.13, y - 0.02, G), (x + sg * 0.07, y + 0.01, zc - 0.09),
             0.016, M['timber'])
    beam((x, y + 0.2, G), (x, y + 0.02, zc + 0.04), 0.016, M['timber'])


def trebuchet(M, xc=-2.3, yc=-3.5, z0=G, s=1.0, pile=True):
    """A Blide: two A-frames on a sill, the arm cocked, its counterweight
    hanging, the sling down. Built at scale s from (xc, yc, z0); the castle
    puts a small one on a round tower (user 2026-12-01)."""
    def bm(a, b, t, mat, bevel=None):
        p = lambda q: (xc + q[0] * s, yc + q[1] * s, z0 + q[2] * s)
        kw = {} if bevel is None else {'bevel': bevel}
        beam(p(a), p(b), max(t * s, 0.03 if t >= 0.025 else t), M[mat], **kw)
    for sg in (-1, 1):
        bm((-0.6, sg * 0.2, 0.035), (0.6, sg * 0.2, 0.035), 0.035, 'timber')
        bm((sg * 0.5, -0.24, 0.035), (sg * 0.5, 0.24, 0.035), 0.035, 'timber')
    for y in (-0.2, 0.2):
        bm((-0.45, y, 0.05), (0, y, 1.0), 0.03, 'timber')
        bm((0.45, y, 0.05), (0, y, 1.0), 0.03, 'timber')
        bm((-0.225, y, 0.52), (0.225, y, 0.52), 0.025, 'timber')
    bm((0, -0.25, 1.0), (0, 0.25, 1.0), 0.028, 'iron', bevel=0)
    longe, short = (-1.0, 0, 1.84), (0.27, 0, 0.78)
    bm(short, longe, 0.035, 'timber')
    bm(short, (0.27, 0, 0.6), 0.012, 'iron', bevel=0)
    box(xc + 0.27 * s, yc, z0 + 0.32 * s, max(0.26 * s, 0.07), max(0.26 * s, 0.07),
        0.29 * s, M['planks'], bevel=0.006)
    bm(longe, (-1.05, 0, 1.42), 0.008, 'linen', bevel=0)
    ellipsoid(xc - 1.05 * s, yc, z0 + 1.39 * s, 0.045 * max(s, 0.6), 0.035 * max(s, 0.6),
              0.035 * max(s, 0.6), M['sack'], seg=12, rings=8)
    if pile:                                   # the stones
        px, py = -1.3, -3.55
        for k in range(3):
            a = 2 * math.pi * k / 3
            ellipsoid(px + math.cos(a) * 0.072, py + math.sin(a) * 0.072,
                      G + 0.06, 0.06, 0.06, 0.06, M['stone_dk'], seg=14, rings=10)
        ellipsoid(px, py, G + 0.16, 0.06, 0.06, 0.06, M['stone_dk'], seg=14, rings=10)


def stables(M):
    """Three open-fronted sheds against the east wall that read as STABLES
    (user 2026-11-30, in place of the archery range): a lean-to roof, timber
    posts, low plank partitions between the stalls, a manger on the wall and a
    heap of hay in each."""
    xw, xf = 3.95, 3.0                           # the wall's face, the front posts
    ys = (-3.1, -2.3, -1.5, -0.7)
    zf, zb = G + 0.85, G + 1.17                  # eave at the front, at the wall
    ang = math.atan2(zb - zf, xw - xf)
    L = math.hypot(xw - xf + 0.2, zb - zf)
    ya, yb = ys[0] - 0.06, ys[-1] + 0.06
    rbox(((xf - 0.08 + xw + 0.02) / 2, (ya + yb) / 2, (zf + zb) / 2 + 0.03),
         (L, yb - ya, 0.05), (0, -ang, 0), M['roof2'], bevel=0.004)
    box((xf + xw) / 2, (ya + yb) / 2, G, xw - xf, yb - ya, 0.012, M['straw_dummy'],
        bevel=0)                                 # the straw floor
    for k, y in enumerate(ys):
        beam((xf, y, G), (xf, y, zf), 0.04, M['timber'])
        beam((xw - 0.03, y, G), (xw - 0.03, y, zb - 0.03), 0.04, M['timber'])
    beam((xf, ya + 0.06, zf - 0.02), (xf, yb - 0.06, zf - 0.02), 0.035, M['timber'])
    for y in ys[1:-1]:                           # the partitions, low plank walls
        box((xf + xw) / 2, y, G, xw - xf - 0.06, 0.03, 0.42, M['planks'], bevel=0.004)
    for k in range(3):
        ym = (ys[k] + ys[k + 1]) / 2
        box(xw - 0.08, ym, G, 0.14, 0.5, 0.22, M['planks'], bevel=0.004)   # manger, on the wall
        hay_bale(M, xw - 0.45, ym + (0.12 if k % 2 else -0.12), G + 0.012, 0.22, 0.2, 0.12)
        ellipsoid(xf + 0.28, ym, G + 0.1, 0.16, 0.2, 0.09, M['straw_dummy'],
                  seg=12, rings=8)               # loose hay
    barrel(M, xf - 0.14, ys[0] - 0.02, r=0.07, h=0.17)   # a water barrel at the end
    # from the SE tower's yard door along the stalls and up to the east road
    cobble_path(M, [(3.45, -3.55), (xf - 0.12, ys[0] - 0.25), (xf - 0.12, 0.5)],
                seed=91, width=0.4)


def granary(M):
    """The granary (Kornspeicher), against the north wall between the armory
    and the keep: a stone base, a timbered store above, a gable roof (an
    extra building so the north wall is not left empty)."""
    x0, x1, y0, y1 = (on_grid(v) for v in (1.85, 2.75, 2.9, 3.95))
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    z1, z2 = on_grid(G + 0.90), on_grid(G + 1.95)                  # eave above the wall's parapet
    box(xm, ym, G, x1 - x0 + 0.06, y1 - y0 + 0.06, 0.12, M['stone_dk'], bevel=0.008)
    box(xm, ym, G + 0.12, x1 - x0, y1 - y0, z1 - G - 0.12, M['stone'], bevel=0.008)
    box(xm, ym, z1, x1 - x0, y1 - y0, z2 - z1, M['plaster'], bevel=0.006)
    win, win_up = DIM['window'], DIM['window_up']
    dw, dh = DIM['door_wide']
    door(M, 's', y0, xm, dw, dh, G + 0.12)
    rbox((xm, y0 - 0.09, G + 0.035), (dw + 0.12, 0.16, 0.07), (0, 0, 0), M['stone'],
         bevel=0.006)                            # the doorstep
    lantern(M, 's', y0, xm + dw / 2 + 0.07, G + 0.12 + dh - 0.02)
    spots = [x0 + 0.25, xm, x1 - 0.25]
    wall_frame(M, 's', y0, x0, x1, z1 + 0.045, z2 - 0.03, 6, braces=(0, 5),
               holes=[(a, win_up[0]) for a in spots])
    for i, a in enumerate(spots):
        window(M, 's', y0, a, z1 + 0.36, *win_up, ('teal', 'red', 'mustard')[i],
               glow=i == 1)
    for a in (x0 + 0.25, x1 - 0.25):
        window(M, 's', y0, a, G + 0.52, *win, None, glow=False)
    for face, fixed in (('e', x1), ('w', x0)):
        wall_frame(M, face, fixed, y0, y1, z1 + 0.045, z2 - 0.03, 3, braces=(0, 2),
                   holes=[(ym, win_up[0])])
        window(M, face, fixed, ym, z1 + 0.36, *win_up, 'red', glow=False)
    door(M, 'n', y1, xm, *DIM['door'], WALL_TOP)       # onto the north wall's walk
    gable_wall(M, 'e', x1, y0, y1, z2)
    gable_wall(M, 'w', x0, y0, y1, z2)
    gable_roof(M, xm, ym, z2, x1 - x0, y1 - y0, 'x', M['roof2'], oh=0.12, oe=0.12)
    sack(M, x0 + 0.2, y0 - 0.2)
    sack(M, x0 + 0.34, y0 - 0.16, rot=0.6)
    barrel(M, x1 - 0.2, y0 - 0.2, r=0.07, h=0.17)
    cobble_path(M, [(xm, y0 - 0.2), (xm, 0.5)], seed=92)       # down to the east gate's road


def garrison(M):
    barracks(M)
    armory(M)
    stables(M)
    granary(M)
    for i, (x, y) in enumerate(((3.72, 1.3),)):     # off every path
        bush(M, x, y, 0.15, 30 + i, ['fl_white', 'fl_pink'] if i % 2 else None)


def palas(M):
    """The great hall, NW quarter, against the north wall: stone ground floor,
    two timbered storeys, its gable to the yard. The MAIN ENTRANCE is on the
    first floor (user 2026-11-30), up a fortified stone stair along the east
    face, with stone parapets and a landing at the door."""
    x0, x1, y0, y1 = (on_grid(v) for v in PALAS)
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    z1, z2, z3 = (on_grid(v) for v in (G + 0.85, G + 1.55, G + 2.25))
    box(xm, ym, G, x1 - x0 + 0.08, y1 - y0 + 0.08, 0.18, M['stone_dk'], bevel=0.01)
    box(xm, ym, G + 0.18, x1 - x0, y1 - y0, z1 - G - 0.18, M['stone'], bevel=0.01)
    box(xm, ym, z1, x1 - x0, y1 - y0, z3 - z1, M['plaster'], bevel=0.008)
    win, win_up = DIM['window'], DIM['window_up']
    door_w, door_h = DIM['door_wide']
    dy = y0 + (y1 - y0) * 1.5 / 4              # the door's place on the east face
    # ground floor: stone, deep windows (none where the stair stands)
    for face, fixed, a0, a1, n in (('s', y0, x0, x1, 3), ('n', y1, x0, x1, 3),
                                    ('e', x1, y0, y1, 4), ('w', x0, y0, y1, 4)):
        span = a1 - a0
        if face == 'n':
            # against the wall, whose walk is level with the upper floor: one
            # door onto it (user 2026-11-30), a step over the wall's edge
            wall_frame(M, 'n', fixed, a0, a1, z2 + 0.045, z3 - 0.03, 2 * n,
                       braces=(0, 2 * n - 1), holes=[(xm, door_w)],
                       sill_gaps=[(xm, door_w)])
            door(M, 'n', fixed, xm, door_w, door_h, z2)
            box(xm, fixed + 0.12, WALL_TOP, door_w + 0.1, 0.24, 0.05, M['stone'], bevel=0.004)
            continue
        for i in range(n):
            a = a0 + span * (i + 0.5) / n
            if face == 'e' and i in (0, 1):
                continue                        # the stair stands in front of these
            window(M, face, fixed, a, G + 0.52, *win, None, glow=i % 2 == 0,
                   planter=[('fl_white', 'fl_pink'), ('fl_red', 'fl_yel')][i % 2])
        for st in (1, 2):
            zlo = z1 if st == 1 else z2
            zhi = z2 if st == 1 else z3
            holes = [(a0 + span * (i + 0.5) / n, win_up[0]) for i in range(n)]
            if face == 'e' and st == 1:
                holes[1] = (holes[1][0], door_w)         # the first-floor door
            wall_frame(M, face, fixed, a0, a1, zlo + 0.045, zhi - 0.03, 2 * n,
                       braces=(0, 2 * n - 1), holes=holes,
                       sill_gaps=[(holes[1][0], door_w)] if face == 'e' and st == 1 else ())
            for i, (a, _w) in enumerate(holes):
                if face == 'e' and st == 1 and i == 1:
                    continue
                window(M, face, fixed, a, zlo + 0.36, *win_up,
                       ('teal', 'red', 'mustard')[(i + st) % 3],
                       glow=(i + st) % 2 == 0,
                       planter=[('fl_red', 'fl_white'), ('fl_yel', 'fl_pink'), ('fl_pink', 'fl_white')][(i + st) % 3])
    # the main door, first floor, and its fortified stair
    door(M, 'e', x1, dy, door_w, door_h, z1)
    lantern(M, 'e', x1, dy + door_w / 2 + 0.12, z1 + door_h - 0.02)
    lantern(M, 'e', x1, dy - door_w / 2 - 0.12, z1 + door_h - 0.02)
    n_st = 7
    run = 0.15
    d = 0.5                                     # the stair's width out from the wall
    ya = dy - 0.42                              # the landing runs from here to dy + 0.42
    y_foot = ya - n_st * run
    top = z1 - G
    for i in range(n_st):                       # steps rising towards +y
        h = top * (i + 1) / (n_st + 1)
        box(x1 + d / 2, y_foot + run * (i + 0.5), G, d, run + 0.004, h, M['stone'],
            bevel=0.004)
    box(x1 + d / 2, (ya + dy + 0.42) / 2, G, d, dy + 0.42 - ya, top, M['stone'],
        bevel=0.006)                             # the landing (level with the sill)
    box(x1 + d / 2, (ya + dy + 0.42) / 2, G + top, d + 0.02, dy + 0.42 - ya + 0.02, 0.02,
        M['stone_dk'], bevel=0.004)
    # stone parapets on the open side, step by step, and round the landing
    xr = x1 + d - 0.035
    bh = 0.2
    for i in range(n_st):
        h = top * (i + 1) / (n_st + 1)
        box(xr, y_foot + run * (i + 0.5), G, 0.07, run + 0.004, h + bh, M['stone'],
            bevel=0.004)
        box(xr, y_foot + run * (i + 0.5), G + h + bh, 0.09, run + 0.004, 0.02,
            M['stone_dk'], bevel=0.003)
    # the landing's edge is STONE too (user 2026-12-01: "alles aus Stein, Zaun
    # ersetzen"): one parapet block with a cap, like the steps'
    yend = dy + 0.42 - 0.035
    box(xr, (ya + yend) / 2, G, 0.07, yend - ya, top + bh, M['stone'], bevel=0.004)
    box(xr, (ya + yend) / 2, G + top + bh, 0.09, yend - ya, 0.02, M['stone_dk'], bevel=0.003)
    box(x1 + d / 2, dy + 0.42 - 0.035, G, d, 0.07, top + bh, M['stone'],
        bevel=0.004)                             # the end of the landing (flush with the stair)
    box(x1 + d - 0.035, y_foot - 0.02, G, 0.11, 0.11, 0.3, M['stone'], bevel=0.006)
    box(x1 + d - 0.035, y_foot - 0.02, G + 0.30, 0.14, 0.14, 0.03, M['stone_dk'],
        bevel=0.004)                             # a newel at the foot
    cobble_path(M, [(x1 + 0.27, y_foot - 0.12), (-0.5, y_foot - 0.12)], seed=81)
    # roof: ridge along y, gables south (to the yard) and north
    gable_wall(M, 's', y0, x0, x1, z3)
    gable_wall(M, 'n', y1, x0, x1, z3)
    ridge = gable_roof(M, xm, ym, z3, y1 - y0, x1 - x0, 'y', M['roof'], oh=0.16,
                       oe=0.17)
    monster_flag(M, xm, y0 + 0.5, ridge + 0.05, 0.62, 0.34, 'dragon', anim_name='flag_palas', period=2.6)
    for cy in (1.4, 2.9):
        chimney(M, xm, cy, G + 3.30, 0.85)      # clears the ridge


def keep(M):
    """The Bergfried, NE quarter: the tallest thing in the settlement — a
    square stone tower, a timbered top storey, a tent roof and a banner."""
    cx, cy, s = on_grid(WALL), on_grid(WALL), 2 * on_grid(0.75)    # the NE CORNER of the wall; planes on whole voxels
    top = on_grid(G + 3.6)
    box(cx, cy, G, s + 0.1, s + 0.1, 0.22, M['stone_dk'], bevel=0.012)
    box(cx, cy, G + 0.22, s, s, top - G - 0.22, M['stone'], bevel=0.012)
    # a ring of corbels under the jettied top
    for face in ('s', 'n', 'e', 'w'):
        fixed = {'s': cy - s / 2, 'n': cy + s / 2, 'e': cx + s / 2, 'w': cx - s / 2}[face]
        mid = cx if face in ('s', 'n') else cy
        for i in range(7):
            a = mid - s / 2 + 0.1 + (s - 0.2) * i / 6
            rbox(P(face, fixed, a, top - 0.06, 0.05), D(face, 0.06, 0.1, 0.1),
                 (0, 0, 0), M['stone_dk'], bevel=0.006)
        # slits up the shaft; the two faces the wall walks reach also get a
        # door at the walk's level (so no slit may sit where the door is)
        zs = (G + 0.8, G + 2.5, G + 3.0) if face in ('s', 'w') else (G + 1.0, G + 2.0, G + 2.9)
        for zc in zs:
            rbox(P(face, fixed, mid, zc, 0.012), D(face, 0.07, 0.05, 0.28),
                 (0, 0, 0), M['pane_glow' if zc > G + 2.5 else 'pane'], bevel=0)
        if face in ('s', 'w'):
            door(M, face, fixed, mid, *DIM['door'], WALL_TOP)
    # timbered top storey
    j = 0.1
    t0, t1 = top, top + on_grid(0.72)
    ts = s + 2 * on_grid(j)                    # a whole number of voxels each side
    box(cx, cy, t0, ts, ts, t1 - t0, M['plaster'], bevel=0.008)
    win = DIM['window_up']
    for face in ('s', 'n', 'e', 'w'):
        fixed = {'s': cy - ts / 2, 'n': cy + ts / 2, 'e': cx + ts / 2, 'w': cx - ts / 2}[face]
        mid = cx if face in ('s', 'n') else cy
        wall_frame(M, face, fixed, mid - ts / 2, mid + ts / 2, t0 + 0.045, t1 - 0.03,
                   4, braces=(0, 3), holes=[(mid, win[0])])
        window(M, face, fixed, mid, t0 + 0.36, *win, 'red', glow=True)
    # tent roof: four tiled faces up to a point
    th = 1.5
    tent = cyl(0, 0, t1, ts * 0.76, 0.02, th, M['roofcone'], seg=4, uv=True,
               smooth=False)
    tent.location = (cx, cy, 0)                # built round the origin,
    tent.rotation_euler = (0, 0, math.radians(45))   # then squared to the tower
    ellipsoid(cx, cy, t1 + th + 0.06, 0.06, 0.06, 0.08, M['gold'], egg=0.2)
    # the castle's flag: the Hospital's pole-and-cloth flag, huge on purpose
    # (gold standard: exaggerate the sign), pole seated in the roof's point
    pz = t1 + th + 0.05
    monster_flag(M, cx, cy, pz, 1.25, 0.8, 'dragon', anim_name='keep_banner', period=2.4)
    # its door, onto the east gate's road
    door(M, 'w', cx - s / 2, cy - 0.35, *DIM['door'], G + 0.22)
    cobble_path(M, [(cx - s / 2 - 0.15, cy - 0.35), (3.2, cy - 0.35), (3.2, 0.5)], seed=82)


