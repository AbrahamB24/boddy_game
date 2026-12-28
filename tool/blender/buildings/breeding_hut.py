"""The Brood Farm (id breeding_hut), after the user's concept picture (2026-12-16). 5 x 5 tiles.

An L-shaped half-timbered farmhouse (stone ground floor, plaster + timber upper floor, red tile
roofs) in the north-west corner. The tall west wing has an arched barn door to the yard and an
outside timber stair up to a balcony and the upper door on its south gable; the north wing
carries the chimney and the house door. At the east end of the north wing a thatched stall
open to the yard holds straw nests with eggs. The yard is grass, fenced along the south and east
edges with an open gate in the east fence; in the middle a round fountain with two stone otters playing on a rock island; a woodpile under the stair, crates and a barrel.

Layout (x east, y north; the camera looks from +x/-y):

      west wing (tall, ridge y) | north wing (ridge x)  | thatched stall (NE)
      stair + balcony (SW)      |   round fountain with two otters
      fence ........ south ........ fence ... open gate in the east fence (cell 2)

Moving: plants and smoke sway; the fountain water shimmers; windows and lanterns glow.
"""
import math
import flag_fountain_kit as FK
import os
import random

from mathutils import Vector

from fw_kit import *  # noqa: F401,F403
from camp_kit import *  # noqa: F401,F403
import fw_kit as F
import civic_kit as C
import town_kit as T
from buildings import hatchery as Hy
from buildings.small_wood_camp import fence, gate_leaf

ID = 'breeding_hut'
W, H = 5, 5
ENTRANCE = ('e', 2)                 # the open gate in the east fence, y = 0.0
CHIMNEY = (0.0, 1.65, G + 2.0)      # z set by build() from the real ridge
HEADROOM = 1.0                       # minimum only: the frame grows to hold the model; higher values only shipped an empty band (2026-12-25)
# cells the monsters may walk (grid x from the west, y from the NORTH): the path from the gate
WALKWAY_TO = [(4, 2), (3, 2), (2, 2), (1, 2)]
GLOW = {
    'pane_glow': ('glow', 0.45, 6.0),
    'lamp': ('flicker', 0.7, 1.0),
    'arc': ('glow', 0.5, 3.2),               # the fountain's water shimmers
}

# west wing (tall), north wing, the stall
MX0, MX1, MY0, MY1 = -2.4, -0.9, -1.3, 2.4
NX0, NX1, NY0, NY1 = -0.9, 1.3, 0.9, 2.4
SX0, SX1, SY0, SY1 = 1.45, 2.4, 0.45, 2.35
FX, FY = 2.4, -2.4                  # fence lines: east x, south y
GATE_Y = 0.0
DOOR_N = 0.4                        # house door (north wing, south face)


def materials():
    M = Hy.materials()
    for k, (a, b) in {'mon_orange': ('#e8962c', '#fff1d0'), 'mon_grey': ('#8a8f9c', '#f4f4f4'),
                      'mon_purple': ('#7d55b8', '#d9c4f2'), 'mon_cream': ('#f6efe0', '#ffffff')}.items():
        M[k] = plain(k, a, rough=0.85, bump=0.3, bump_scale=70, vary=0.06)
        M[k + '_b'] = plain(k + '_b', b, rough=0.85, bump=0.2, bump_scale=70, vary=0.04)
    M['eye'] = plain('eye', '#17120f', rough=0.3, bump=0.0, vary=0.0)
    M['eye_hi'] = plain('eye_hi', '#ffffff', rough=0.3, bump=0.0, vary=0.0)
    M['egg_teal'] = plain('egg_teal', '#a9d8d4', rough=0.28, bump=0.12, bump_scale=120, vary=0.09,
                          speck='#5f9d9b', emit='#bff1ea', emit_strength=0.9)
    M['egg_glow'] = plain('egg_glow', '#d8fff4', rough=0.25, bump=0.0, emit='#9ff0dc',
                          emit_strength=1.6, vary=0.0)
    M['arc'] = plain('arc', '#9fd8f5', rough=0.1, bump=0.0, emit='#7cc4ee', emit_strength=0.9, vary=0.0)
    M['heart_glow'] = plain('heart_glow', '#ff9db8', rough=0.3, bump=0.0, emit='#ff5f8f',
                            emit_strength=2.6, vary=0.0)
    M['thatch'] = M['hay']
    return M


# ── stall, stair, yard ───────────────────────────────────────
def stall(M):
    """Open timber stall with a thick thatch lean-to roof, straw floor, half walls, nests."""
    tm = M['timber']
    zh, zl = G + 0.84, G + 0.77                         # high on the house side (west), low in the east
    for x, y in ((SX0 + 0.04, SY0 + 0.04), (SX0 + 0.04, SY1 - 0.04), (SX1 - 0.04, SY0 + 0.04), (SX1 - 0.04, SY1 - 0.04),
                 ((SX0 + SX1) / 2, SY0 + 0.04)):
        top = zh if x < (SX0 + SX1) / 2 else zl
        if x == (SX0 + SX1) / 2:
            top = (zh + zl) / 2
        F.box(x, y, G, 0.07, 0.07, top - G, tm, bevel=0.004)
    # half walls: north + east closed, south partly (a gap for the monsters)
    for (cx, cy, sx, sy) in (((SX0 + SX1) / 2, SY1 - 0.03, SX1 - SX0, 0.05), (SX1 - 0.03, (SY0 + SY1) / 2, 0.05, SY1 - SY0),
                             (SX0 + 0.32, SY0 + 0.03, 0.55, 0.05)):
        F.box(cx, cy, G, sx, sy, 0.2, M['planks'], bevel=0.004)
        F.box(cx, cy, G + 0.2, sx + 0.015, sy + 0.015, 0.025, tm, bevel=0.003)
    # the thatch: thick sloped slab with a ragged lower edge
    span = SX1 - SX0 + 0.2
    ang = math.atan2(zh - zl, span)
    L = math.hypot(span, zh - zl)
    xm, ym = (SX0 + SX1) / 2 + 0.05, (SY0 + SY1) / 2
    F.rbox((xm, ym, (zh + zl) / 2 + 0.03), (L, SY1 - SY0 + 0.06, 0.05), (0, ang, 0), M['straw_dk'], bevel=0.01)
    rng = random.Random(11)                             # real thatch: overlapping bundles in courses, ragged eaves
    ca, sa = math.cos(ang), math.sin(ang)
    zc = (zh + zl) / 2 + 0.06
    ncourse, nb = 12, 17
    cw = L / ncourse
    for ci in range(ncourse):
        s_ = -L / 2 + cw * (ci + 0.5)
        for bi in range(nb):
            by = SY0 - 0.04 + (SY1 - SY0 + 0.08) * (bi + 0.5 + rng.uniform(-0.15, 0.15)) / nb
            ln_ = cw * rng.uniform(1.5, 1.9) + (0.07 if ci == ncourse - 1 else 0.0)
            sj = s_ + (ln_ - cw) / 2 * 0.6 + rng.uniform(-0.01, 0.01)
            lift = rng.uniform(-0.006, 0.014)
            px, pz = xm + sj * ca - lift * sa, zc - sj * sa + lift * ca
            F.rbox((px, by, pz), (ln_, (SY1 - SY0 + 0.08) / nb * 1.18, 0.05),
                   (0, ang + rng.uniform(-0.05, 0.05), rng.uniform(-0.06, 0.06)),
                   M['thatch'] if rng.random() < 0.6 else M['straw_dk'], bevel=0.012)
    F.hay_scatter(M, (SX0 + SX1) / 2, (SY0 + SY1) / 2, 0.4, 36, seed=4)
    F.box((SX0 + SX1) / 2, (SY0 + SY1) / 2, G, SX1 - SX0 - 0.1, SY1 - SY0 - 0.1, 0.014, M['straw_dk'], bevel=0.003)
    cols = ['blue', 'rose', 'cream', 'green']
    for i, (x, y) in enumerate(((1.75, 1.85), (2.1, 1.5), (1.75, 1.15), (2.1, 0.8))):
        Hy.nest(M, x, y, r=0.17, eggs=(cols[i],), seed=i + 5, z=G + 0.02, er=0.115)
    F.hay_bale(M, 2.18, 2.05, G, 0.26, 0.17, 0.17, 0.2)


def stair_and_balcony(M, z0):
    """The outside stair along the south gable of the west wing and the balcony in front of
    the upper door. One continuous rail on the yard side only (the wall side needs none), at
    real rail height (0.2 tile = 1 m): it runs round the balcony and on down the stair."""
    tm, pl = M['timber'], M['planks']
    RH = 0.2                                              # rail height above the walking surface
    by0, by1 = MY0 - 0.5, MY0 - 0.05                      # balcony deck, in front of the gable
    bx0, bx1 = MX0 + 0.2, MX0 + 0.9                       # clear of the west fence line (x = MX0 + 0.07)
    yf = by0 + 0.04                                       # the yard-side rail line (balcony + stair)
    F.box((bx0 + bx1) / 2, (by0 + by1) / 2, z0 - 0.05, bx1 - bx0, by1 - by0, 0.05, pl, bevel=0.004)
    for y in (yf, by1 - 0.04):
        F.beam((bx0, y, z0 - 0.07), (bx1, y, z0 - 0.07), 0.055, tm)
    for x in (bx0 + 0.05, bx1 - 0.05):                    # stilts to the ground, up to the rail
        F.beam((x, yf, G), (x, yf, z0 + RH), 0.06, tm)
    # balcony rail: front (x) and west end (y), balusters between the posts
    F.beam((bx0 + 0.05, yf, z0 + RH), (bx1 - 0.05, yf, z0 + RH), 0.04, tm)
    F.beam((bx0 + 0.05, yf, z0 + RH), (bx0 + 0.05, by1 - 0.03, z0 + RH), 0.04, tm)
    F.beam((bx0 + 0.05, by1 - 0.03, G), (bx0 + 0.05, by1 - 0.03, z0 + RH), 0.05, tm)
    for k in range(1, 4):
        x = bx0 + 0.05 + (bx1 - bx0 - 0.1) * k / 4
        F.beam((x, yf, z0), (x, yf, z0 + RH), 0.026, tm)
    for k in range(1, 3):
        y = yf + (by1 - 0.03 - yf) * k / 3
        F.beam((bx0 + 0.05, y, z0), (bx0 + 0.05, y, z0 + RH), 0.026, tm)
    # the stair: from the yard (east, low) up to the balcony (west, high), flush with the deck
    sx_lo, sx_hi = MX1 + 0.05, bx1
    n = 10
    ya, yb = yf - 0.02, by1 - 0.1
    dz = z0 - G

    def zs(t):                                           # walking surface along the stair, t = 0 low .. 1 high
        return G + 0.03 + (dz - 0.06) * t

    def xs(t):
        return sx_lo + (sx_hi - sx_lo) * t
    for i in range(n):
        t = (i + 0.5) / n
        F.box(xs(t), (ya + yb) / 2, zs(t) - 0.035, abs(sx_hi - sx_lo) / n + 0.01, yb - ya, 0.035, pl, bevel=0.003)
    for y in (ya + 0.02, yb - 0.02):                      # stringers under the treads
        F.beam((sx_lo, y, G + 0.01), (sx_hi, y, z0 - 0.08), 0.045, tm)
    # rail on the yard side only, parallel to the treads, newel posts at both ends
    yr = yf
    F.beam((sx_lo, yr, zs(0) + RH), (sx_hi, yr, zs(1) + RH), 0.04, tm)
    F.beam((sx_lo, yr, G), (sx_lo, yr, zs(0) + RH + 0.02), 0.055, tm)
    for k in range(1, 6):
        t = k / 6
        F.beam((xs(t), yr, zs(t) - 0.02), (xs(t), yr, zs(t) + RH), 0.026, tm)
    yw = yb - 0.03                                        # the wall side: the stair stands 0.15 off the wall, so it gets a rail too
    F.beam((sx_lo, yw, zs(0) + RH), (sx_hi, yw, zs(1) + RH), 0.04, tm)
    F.beam((sx_lo, yw, G), (sx_lo, yw, zs(0) + RH + 0.02), 0.055, tm)
    for k in range(1, 6):
        t = k / 6
        F.beam((xs(t), yw, zs(t) - 0.02), (xs(t), yw, zs(t) + RH), 0.026, tm)
    for y in (yr, yw):                                    # top newels: the rails end on a post standing on the deck edge
        F.beam((bx1 - 0.04, y, z0 - 0.05), (bx1 - 0.04, y, z0 + RH + 0.03), 0.05, tm)
    F.box(sx_lo, ya + 0.02, G, 0.1, 0.1, 0.02, M['stone'], bevel=0.003)
    F.box(sx_lo, yb - 0.02, G, 0.1, 0.1, 0.02, M['stone'], bevel=0.003)


def stone_otter(x, y, z, rot, height, pitch=0.0, roll=0.0, stage=0, fur=False):
    """The game's own frost otter (stage 1, otter.py), carved in stone: the otter's palette is mapped to
    warm greys, the body is scaled to `height` and stands on (x, y, z), facing `rot` (radians)."""
    import bpy
    import otter as OT
    import phoenix as ph
    import thunderwake_voxel as tw
    from mathutils import Matrix, Vector
    tw.SMOOTH_MATS = True
    pal = OT.pal_for(stage)
    for k, v in ([] if fur else list(pal.items())):
        h = v.lstrip('#')
        r, g, bl = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        lum = 0.299 * r + 0.587 * g + 0.114 * bl
        tt = min(1.0, max(0.0, (lum - 0.5) * 1.7 + 0.5))
        pal[k] = '#%02x%02x%02x' % (int(80 + tt * 150), int(76 + tt * 146), int(68 + tt * 136))
        if k in ('dark', 'nose', 'claw'):                 # eyes, nose and claws: clearly dark stone
            pal[k] = '#2b2824'
    b = ph.P(pal, 1.0)
    OT.CR.clear()
    OT.CLAWS.clear()
    OT.build(b, stage)
    objs = list(b.objs)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    f = height / (hi.z - lo.z)
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    xf = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'X') @ Matrix.Rotation(roll, 4, 'Y') @ Matrix.Scale(f, 4)
          @ Matrix.Translation((-cx, -cy, -lo.z)))
    for o in objs:
        o.matrix_world = xf @ o.matrix_world


def fountain(M, x, y, variant=1):
    """A round fountain: a stone ring wall round a water disc and a low rock island in the middle;
    two stone otters (the game's frost otter, carved in stone) play there. `variant` picks how
    (1 = nose to nose on the island, the default). Water arcs fall from the island into the
    basin (the water shimmers: live element)."""
    FK.std_water(M)
    R = 0.66
    F.cyl(x, y, G, R + 0.04, R + 0.04, 0.04, M['stone_dk'], seg=48)
    F.cyl(x, y, G + 0.03, R - 0.04, R - 0.04, 0.07, M['water_std'], seg=48)
    FK.ripple_water(M, 'round', 'basinrip', x, y, G + 0.1, R - 0.04, R - 0.04, seed=5, n=16)
    n = 48
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        am = (a0 + a1) / 2
        ln = 2 * R * math.sin(math.pi / n) * 1.12
        mx, my = x + R * math.cos(am), y + R * math.sin(am)
        F.rbox((mx, my, G + 0.08), (0.08, ln, 0.16), (0, 0, am), M['stone'], bevel=0)
        F.rbox((mx, my, G + 0.17), (0.12, ln, 0.025), (0, 0, am), M['rock_cut'], bevel=0)
    iz = G + 0.19                                         # top of the island (variants may change it)
    ir = 0.36
    if variant in (3, 10, 14):
        ir = 0.0
    if ir:
        F.cyl(x, y, G, ir, ir - 0.06, 0.14, M['stone_dk'], seg=28)
        F.cyl(x, y, G + 0.12, ir - 0.05, ir - 0.09, 0.07, M['rock_cut'], seg=28)
    if variant == 14:                                     # a tall stone pedestal: the otters stand clear of the beige ground
        F.cyl(x, y, G, 0.34, 0.3, 0.15, M['stone_dk'], seg=24)
        F.cyl(x, y, G + 0.15, 0.22, 0.2, 0.29, M['stone'], seg=20)
        F.cyl(x, y, G + 0.44, 0.44, 0.4, 0.07, M['rock_cut'], seg=28)
        iz = G + 0.51
    if variant == 8:                                      # a pillar on the island
        F.cyl(x, y, G + 0.19, 0.2, 0.17, 0.2, M['stone'], seg=24)
        iz = G + 0.39
    for kk in range(6):                                   # water arcs from the island into the basin
        a = kk * math.pi / 3 + 0.3
        r0 = 0.28 if ir else (0.42 if variant == 14 else 0.06)
        p0 = (x + math.cos(a) * r0, y + math.sin(a) * r0, G + (0.17 if ir else (0.46 if variant == 14 else 0.1)))
        p1 = (x + math.cos(a) * (0.58 if variant == 14 else 0.5), y + math.sin(a) * (0.58 if variant == 14 else 0.5), G + 0.09)
        prev = p0
        spts = [p0]
        for i in range(1, 9):
            tq = i / 8
            pt = (p0[0] + (p1[0] - p0[0]) * tq, p0[1] + (p1[1] - p0[1]) * tq,
                  p0[2] + (p1[2] - p0[2]) * tq + 0.07 * math.sin(math.pi * tq))
            prev = pt
            spts.append(pt)
        FK.flow(M, f'bhflow{kk}_{round(x*10)}_{round(y*10)}', spts, 0.016, poses=6, period=1.5, base=lambda j: 'water_std')
    s45, d = math.radians, 0.1
    zz = iz - G                                           # island height above the ground

    def ot(dx, dy, z, rot, h, pitch=0.0, roll=0.0, st=0):
        stone_otter(x + dx, y + dy, G + z, s45(rot), h, pitch=s45(pitch), roll=s45(roll), stage=st, fur=(variant == 14))
    # screen directions on the ground: right = 45 deg, toward the camera = -45, left = 225, away = 135
    if variant == 1:                                      # nose to nose, one rearing a little
        ot(-d, -d, zz, 45, 0.36, pitch=-14)
        ot(d, d, zz, 225, 0.36)
    elif variant == 2:                                    # one lies in the water, one sits on the island
        ot(0.0, 0.0, zz, 135, 0.34)
        ot(0.34, -0.2, 0.05, -45, 0.32, roll=8)
    elif variant == 3:                                    # both sit on the rim, facing each other over a jet
        ot(-0.5, 0.45, 0.19, 45, 0.3)
        ot(0.4, -0.38, 0.19, 225, 0.3)
        F.cyl(x, y, G + 0.1, 0.05, 0.03, 0.2, M['arc'], seg=12)
    elif variant == 4:                                    # mother and pup
        ot(-0.12, -0.12, zz, 45, 0.44)
        ot(0.12, 0.12, zz, 225, 0.22, pitch=-10)
    elif variant == 5:                                    # one on a boulder looks down at the other
        F.cyl(x + 0.12, y + 0.12, G + 0.12, 0.19, 0.15, 0.2, M['stone'], seg=14)
        ot(0.12, 0.12, 0.32, 225, 0.3, pitch=-8)
        ot(-0.12, -0.12, zz, 45, 0.3)
    elif variant in (11, 12, 13):                         # mother lies, the pup plays on her back
        ot(0.0, 0.0, zz, 45, 0.5)
        pz = zz + 0.2
        if variant == 11:                                 # pup sits up, looking at the camera
            ot(-0.07, -0.07, pz, -45, 0.22)
        elif variant == 12:                               # pup rears up toward her head, paws in the air
            ot(-0.12, -0.12, pz + 0.03, 45, 0.22, pitch=-35)
        else:                                             # pup tumbles over, head toward her tail
            ot(-0.12, -0.12, pz + 0.04, 225, 0.22, roll=28)
    elif variant == 14:                                   # mother lies on the pedestal, the pup tumbles on her back
        ot(0.0, 0.0, zz, 45, 0.7)
        ot(-0.17, -0.17, zz + 0.34, 225, 0.31, roll=28)
    elif variant == 6:                                    # a ball between them
        F.ellipsoid(x, y, iz + 0.05, 0.055, 0.055, 0.055, M['stone_dk'], seg=14, rings=10)
        ot(-0.19, -0.19, zz, 45, 0.34, pitch=-10)
        ot(0.19, 0.19, zz, 225, 0.34, pitch=-10)
    elif variant == 7:                                    # chasing each other round the island
        ot(-0.2, 0.18, zz, -45, 0.32, roll=5)
        ot(0.2, -0.18, zz, 135, 0.32)
    elif variant == 8:                                    # back to back on the pillar, looking out
        ot(-0.05, -0.05, iz - G, -45, 0.3)
        ot(0.05, 0.05, iz - G, 135, 0.3)
    elif variant == 9:                                    # wrestling: one lies, the other leans over
        ot(0.0, 0.0, zz, 45, 0.36)
        ot(0.0, 0.0, zz + 0.1, 225, 0.3, pitch=-40)
    elif variant == 10:                                   # on stepping stones in the water
        for sx, sy in ((-0.28, 0.1), (0.3, -0.12)):
            F.cyl(x + sx, y + sy, G, 0.17, 0.15, 0.1, M['stone'], seg=16)
        ot(-0.28, 0.1, 0.1, 45, 0.3, pitch=-12)
        ot(0.3, -0.12, 0.1, 225, 0.3)


def build():
    random.seed(61)
    M = materials()
    global CHIMNEY
    T.PITCH = 46.0
    BH = T.BASE_H
    z0 = G + BH
    SU = [(f, 0.0, 99.0) for f in 'nsew']

    # ── west wing: tall, ridge along y, gable to the south with the upper door ───────────
    orig_aw = T.auto_wins

    def shifted(adjust):
        def f(*a, **k):
            w, wu = orig_aw(*a, **k)
            return adjust(w), adjust(wu)
        return f

    def adj_west(lst):                  # east wall: nothing inside the north wing, nothing on its corner
        out = []
        for (face, a, col, glow) in lst:
            if face == 'e' and a > 0.55:
                if abs(a - 1.01) > 0.1:
                    continue
                a = 0.394
            if face == 's' and abs(a - (MX0 + MX1) / 2) < 0.05:     # the gable window: away from the door
                a += 0.3
            out.append((face, a, col, glow))
        return out

    def adj_north(lst):                 # south/north wall: one post bay away from the west wing
        return [(f_, a + 0.314 if f_ in ('s', 'n') and a < NX0 + 0.6 else a, c_, g_) for (f_, a, c_, g_) in lst]
    T.auto_wins = shifted(adj_west)
    ridge_w = T.wing(M, MX0, MX1, MY0, MY1, 'y', door_lamps=True, doors=[('e', 0.0, 0.36, 0.42)], tall=1.0, wstep=0.8,
                     jstep=0.2, oh=0.12, win_dz=0.4, snap_wins=True, dormers=[],
                     skip=[('e', 0.0, 0.4)], skip_up=[('s', MX0 + 0.55, 0.35)], stone_skip=[('e', 1.7, 0.6)],
                     extra_holes=[('s', MX0 + 0.55, F.DIM['door'][0])])               # the upper door: no timber post across it
    # the timber post between the upper door and the window beside it (the door has cleared the grid post)
    tp = 3 * F.VOX
    p_off, _ = F.timber_off('s', MY0, tp)
    ww = F.window_w(F.DIM['window_up'][0])
    wx = (MX0 + MX1) / 2 + 0.3
    pa = ((MX0 + 0.55 + F.DIM['door'][0] / 2) + (wx - (ww / 2 + 0.36 * ww))) / 2
    pa = (round(pa / F.VOX - 0.5) + 0.5) * F.VOX
    F.beam(F.P('s', MY0, pa, z0 + tp / 2, p_off), F.P('s', MY0, pa, z0 + F.on_grid(1.0) - tp / 2, p_off), tp, M['timber'])
    # ── north wing: a little lower, ridge along x, runs into the west wing's roof ────────
    T.auto_wins = shifted(adj_north)
    ridge_n = T.wing(M, NX0, NX1, NY0, NY1, 'x', door_lamps=True, doors=[('s', DOOR_N, 0.26, 0.44)], tall=0.9, wstep=0.8,
                     jstep=0.2, oh=0.12, win_dz=0.4, snap_wins=True, dormers=[],
                     skip=[('s', DOOR_N, 0.4)], skip_up=[('w', 0.0, 99.0)], stone_skip=[('w', 1.65, 0.9)])
    T.auto_wins = orig_aw
    # the north roof runs on until it beds into the west roof (user review 2026-12-23): the extension ends
    # under the west slope, inside the building, so nothing of it shows in the facade
    xa_, xb_ = -1.6, NX0 - 0.12
    F.gable_roof(M, (xa_ + xb_) / 2, (NY0 + NY1) / 2, z0 + F.on_grid(0.9), xb_ - xa_, F.on_grid(NY1) - F.on_grid(NY0), 'x', M['roof'],
                 oh=0.12, oe=0.0, pitch=46.0)
    # close the gap in the foundation where the two wings meet (the stone bases are inset)
    F.box(-0.9, 1.65, G, 0.28, 1.38, 0.08, M['stone_dk'], bevel=0.004)
    F.box(-0.9, 1.65, G + 0.08, 0.2, 1.3, BH - 0.08, M['stone'], bevel=0.004)
    F.chimney(M, 0.0, 1.65, ridge_n - 0.45, 0.8)
    chim_top = ridge_n - 0.45 + 0.8 + 0.13
    F.chimney(M, -1.65, -0.1, ridge_w - 0.45, 0.8)

    # the upper door on the south gable, reached from the balcony
    F.door(M, 's', MY0, MX0 + 0.55, *F.DIM['door'], z0, step='planks')
    zc = z0 + F.DIM['door'][1] + 0.16
    F.rbox((MX0 + 0.55, MY0 - 0.23, zc), (0.4, 0.3, 0.03), (0.25, 0, 0), M['roof2'], bevel=0.005)
    for dx in (-0.17, 0.17):            # a small timber strut from each low front corner back to the wall
        F.beam((MX0 + 0.55 + dx, MY0 - 0.36, zc - 0.045), (MX0 + 0.55 + dx, MY0 - 0.02, zc - 0.24), 0.028, M['timber'])
    stair_and_balcony(M, z0)
    # a lamp at every door (user 2026-12-16): beside the lintel, never on a corner
    F.lantern(M, 's', MY0, MX0 + 0.83, z0 + 0.38)                 # upper door on the balcony

    stall(M)
    for i, (nx, ny, cs) in enumerate(((1.6, -0.8, 'blue'), (2.0, -1.1, 'rose'), (1.55, -1.5, 'green'), (2.05, -1.8, 'cream'))):
        Hy.nest(M, nx, ny, r=0.15, eggs=(cs,), seed=20 + i, z=G, er=0.095)          # egg baskets on the forecourt
    wx, wy, wz = NX1 - 0.14, 1.65, ridge_n                                      # egg weathervane on the ridge
    F.beam((wx, wy, wz - 0.02), (wx, wy, wz + 0.3), 0.018, M['timber'])
    F.ellipsoid(wx, wy, wz + 0.37, 0.05, 0.05, 0.07, M['egg_teal'], egg=0.2)
    # the vane turns a little in the wind (user review 2026-12-23, pin 2): arm + heart as flip-book poses
    # swinging +-25 degrees about the pole; pole and egg stay fixed (befestigt).
    vposes = 8
    for p in range(vposes):
        if FK.ONLY is not None and p != int(FK.ONLY) % vposes:
            continue
        a = math.radians(25) * math.sin(math.tau * p / vposes)
        ca, sa = math.cos(a), math.sin(a)
        with F.anim(f'vane_{p}', 'frameCycle', pivot=(wx, wy, G), period=7.0, extra=(p, vposes)):
            F.beam((wx - 0.14 * ca, wy - 0.14 * sa, wz + 0.2), (wx + 0.14 * ca, wy + 0.14 * sa, wz + 0.2), 0.012, M['timber'])
            F.rbox((wx + 0.15 * ca, wy + 0.15 * sa, wz + 0.2), (0.06, 0.024, 0.06), (0, 0, a), M['heart_glow'], bevel=0)

    # ── the yard ────────────────────────────────────────────────────────────────────────
    gy = GATE_Y
    F.cobble_path(M, [(FX + 0.1, gy), (NX0 - 0.02, gy)], seed=5)                       # gate to the barn arch
    F.cobble_path(M, [(DOOR_N, gy), (DOOR_N, NY0 - 0.02)], seed=6)                    # to the house door
    # fence: south edge and east edge, the gate gap at y = 0 (leaves swung back along the fence)
    g = 0.28
    fence(M, [(MX1 + 0.1, FY), (FX, FY), (FX, gy - g)], h=0.3)
    fence(M, [(FX, gy + g), (FX, SY0 + 0.03)], h=0.3)
    fence(M, [(MX0 + 0.07, FY), (MX1 + 0.1, FY)], h=0.3)
    fence(M, [(MX0 + 0.07, FY), (MX0 + 0.07, MY0 + 0.08)], h=0.3)         # west side: only straight up to the building
    for yy in (gy - g, gy + g):                         # gate posts: stout, capped, a stone foot
        F.box(FX, yy, G, 0.1, 0.1, 0.5, M['timber'], bevel=0.005)
        F.box(FX, yy, G + 0.5, 0.14, 0.14, 0.035, M['planks'], bevel=0.004)
        F.box(FX, yy, G, 0.16, 0.16, 0.05, M['stone'], bevel=0.004)
    gate_leaf(M, FX - 0.2, gy - g, 0.3, 0.3, 0.0)        # both leaves stand open, swung into the yard
    gate_leaf(M, FX - 0.2, gy + g, 0.3, 0.3, 0.0)
    # dirt yard
    fountain(M, 0.5, -1.0, int(os.environ.get('BH_VARIANT', '14')))
    # woodpile under the stair, crates, barrel, trough, sacks
    # a proper firewood stack (user review 2026-12-23 pin 3, building_standard 9): split billets between end
    # posts against the wing's east wall, under a lean-to of planks on two posts on the yard side
    M.setdefault('log_end', plain('log_end', '#dcb47c', rough=0.9, bump=0.3, bump_scale=80, vary=0.15))
    wx0, wy0_, wy1_, wh = MX1, -0.95, -0.49, 0.24
    xs = wx0 + 0.085
    billets(M, xs, (wy0_ + wy1_) / 2, wy1_ - wy0_, wh, depth=0.14, axis='y')
    xo = wx0 + 0.2
    for yy in (wy0_ - 0.03, wy1_ + 0.03):
        F.beam((xo, yy, G), (xo, yy, G + wh + 0.07), 0.03, M['timber'], bevel=0.003)
    rt = math.radians(14)
    F.rbox(((wx0 + xo + 0.04) / 2, (wy0_ + wy1_) / 2, G + wh + 0.1), ((xo + 0.04 - wx0) / math.cos(rt), wy1_ - wy0_ + 0.14, 0.024),
           (0, rt, 0), M['planks'], bevel=0.004)
    F.crate(M, -2.15, -1.05, 0.14, rot=0.2)
    F.crate(M, -2.15, -0.8, 0.12, rot=-0.2)
    F.barrel(M, -0.65, 0.55, r=0.075, h=0.18)
    F.sack(M, -0.55, 0.3)
    # trees, bushes, flowers
    F.bush(M, -2.15, -0.2, 0.13, 3, ['fl_white'])
    F.bush(M, -0.75, 2.2, 0.12, 5, ['fl_pink'])
    F.bush(M, 0.9, 0.6, 0.11, 6, ['fl_yel'])
    F.flower_patch(M, 0.0, 0.55, 5, ['fl_yel', 'fl_pink'], 7)
    C.climber(M, 'e', MX1, 1.3, 0.5, 1)
    C.climber(M, 's', NY0, 0.9, 0.5, 2)
    CHIMNEY = (0.0, 1.65, chim_top)
    return M
