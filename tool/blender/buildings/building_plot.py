"""The Building Plot: a staked-out lot waiting for a house, tier S-ground (5 x 5 tiles).

Redone to the building standard (2026-12-17). Reads as: this ground is claimed, build here.

  * a low stone footing with timber posts and two rails runs round the whole lot, every
    part on the voxel grid; stone corner pillars carry a flag each (pole still, cloth waves)
    and a hanging lantern on a bracket;
  * the gate stands OPEN in the middle of the south side (entrance cell k = 2): two taller
    pillars, both leaves swung back inside, a lantern on each, one oversize banner;
  * ONE straight flagstone path runs from the gate threshold to the notice board in the lot
    (the road joins at entrance_point), nothing on it;
  * the lot stays readable as empty ground: a staked-out footprint of pegs and cord, a
    surveyor's tripod, a cord reel, barrels, crates and sacks at the south-east corner,
    flower beds, bushes, one big conifer and one big broadleaf in the north corners.

Moving parts: corner flags, the gate banner, stake flags, lanterns, plants.

Layout (x east, y north; the camera looks from +x/-y; south = -y = the road side):

    fence on all four sides, gate in the south side at x = 0, path x = 0 from the gate to the board
"""
import math
import random

from civic_kit import *  # noqa: F401,F403
import fw_kit as F
import camp_kit as CK
import civic_kit as C

ID = 'building_plot'
W, H = 5, 5
ROTATE = False                      # a plot has no front to turn
# ENTRANCE deliberately NOT set: a plot has no road requirement in the game; the gate is decorative.
HEADROOM = 1.0

VOX = F.VOX
E = round(2.42 / VOX) * VOX         # the fence line, just inside the edge


def sn(v):
    """Snap to the voxel grid."""
    return round(v / VOX) * VOX


POST_X = [-2.4 + 0.6 * k for k in range(9)]          # -2.4 .. 2.4, gate pillars at +-0.6
GATE = 0.6


def flag(M, name, x, y, z0, h, mat, w=0.30, amp=(0.34, 0.42), per=(2.3, 1.9)):
    """A pole that stays still; only the cloth (two bands, one hanging end) waves."""
    beam((x, y, z0), (x, y, z0 + h), 0.034, M['timber'], bevel=0)
    ellipsoid(x, y, z0 + h + 0.02, 0.03, 0.03, 0.034, M['gold'], seg=8, rings=6)
    for i, dz in enumerate((0.0, -0.1)):
        with F.anim(f'{name}_{i}', 'sway', pivot=(x, y, z0 + h - 0.05 + dz), amp=amp[i], period=per[i]):
            rbox((x + w / 2 + 0.02, y, z0 + h - 0.06 + dz), (w, 0.022, 0.09), (0, 0, 0), M[mat], bevel=0)


def pillar(M, x, y, s, h):
    """A stone pillar with a plinth, a dark band and a cap."""
    F.box(x, y, G, s + 0.033, s + 0.033, 0.07, M['stone_dk'], bevel=0)
    F.box(x, y, G + 0.07, s, s, h - 0.07, M['stone'], bevel=0.004)
    F.box(x, y, G + h * 0.62, s + 0.033, s + 0.033, 0.033, M['stone_dk'], bevel=0)
    F.box(x, y, G + h, s + 0.067, s + 0.067, 0.05, M['stone_dk'], bevel=0.004)



def fence_run(M, x0, y0, x1, y1):
    """Stone footing + posts + two rails from (x0,y0) to (x1,y1) (axis-aligned)."""
    horiz = abs(y1 - y0) < 1e-6
    t = 0.1
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    L = abs(x1 - x0) if horiz else abs(y1 - y0)
    F.box(cx, cy, G, L if horiz else t, t if horiz else L, 0.1, M['stone'], bevel=0.004)
    F.box(cx, cy, G + 0.1, L if horiz else t + 0.033, t + 0.033 if horiz else L, 0.033, M['stone_dk'], bevel=0)
    for z in (0.2, 0.3):
        beam((x0, y0, G + z), (x1, y1, G + z), 0.034, M['timber'], bevel=0)


def post(M, x, y):
    F.box(sn(x), sn(y), G + 0.1, 0.067, 0.067, 0.27, M['timber'], bevel=0.003)
    F.box(sn(x), sn(y), G + 0.37, 0.083, 0.083, 0.033, M['timber'], bevel=0)


def build():
    random.seed(12)
    M = mats()
    C.lamp_mats(M)
    C.reset_lamps()

    # â”€â”€ the fence on four sides, the south one with the gate gap â”€â”€
    for y in (E, -E):
        xs = [x for x in POST_X]
        segs = [(xs[i], xs[i + 1]) for i in range(len(xs) - 1)]
        for a, b in segs:
            if y < 0 and a >= -GATE - 1e-6 and b <= GATE + 1e-6:
                continue                                   # the gate gap
            fence_run(M, a, y, b, y)
    for x in (E, -E):
        ys = POST_X
        for i in range(len(ys) - 1):
            fence_run(M, x, ys[i], x, ys[i + 1])
    for x in POST_X[1:-1]:
        for y in (E, -E):
            if y < 0 and abs(x) <= GATE + 1e-6:
                continue
            post(M, x, y)
    for y in POST_X[1:-1]:
        for x in (E, -E):
            post(M, x, y)

    # â”€â”€ corner pillars: flag on top, lantern on an arm facing into the lot â”€â”€
    corners = ((-E, E, 'red'), (E, E, 'mustard'), (E, -E, 'teal'), (-E, -E, 'red'))
    for i, (cx, cy, mat) in enumerate(corners):
        pillar(M, cx, cy, 0.1, 0.5)
        flag(M, f'corner{i}', cx, cy, G + 0.55, 0.42, mat)
        sx = -1 if cx > 0 else 1
        sy = -1 if cy > 0 else 1
        beam((cx, cy + sy * 0.05, G + 0.42), (cx, cy + sy * 0.2, G + 0.42), 0.025, M['iron'], bevel=0)
        sway_lamp(M, cx, cy + sy * 0.2, G + 0.42)

    # â”€â”€ the open gate: two tall pillars, a lantern each, leaves swung back inside â”€â”€
    for g in (-1, 1):
        gx = g * GATE
        pillar(M, gx, -E, 0.13, 0.62)
        beam((gx, -E - 0.07, G + 0.52), (gx, -E - 0.22, G + 0.52), 0.025, M['iron'], bevel=0)
        sway_lamp(M, gx, -E - 0.22, G + 0.52)
        # the leaf, hinged at the pillar, standing along the path on the inside
        lx = gx - g * 0.09
        F.box(lx, -E + 0.36, G + 0.04, 0.05, 0.56, 0.32, M['planks'], bevel=0.004)
        for yy in (-E + 0.18, -E + 0.54):
            F.box(lx, yy, G + 0.12, 0.067, 0.05, 0.034, M['iron'], bevel=0)
            F.box(lx, yy, G + 0.28, 0.067, 0.05, 0.034, M['iron'], bevel=0)
        beam((lx, -E + 0.1, G + 0.06), (lx, -E + 0.62, G + 0.34), 0.034, M['timber'], bevel=0)
    # threshold, then the path
    F.box(0, -E, G, 2 * GATE - 0.13, 0.2, 0.016, M['stone_dk'], bevel=0)
    # the straight path (the road's flagstone style, user pick 2): 2 slabs wide, nothing on it
    sl = [F.plain(k, c, rough=0.85, bump=0.35, bump_scale=30, vary=0.10, speck='#a89a7c')
          for k, c in (('pslab1', '#cfc2a4'), ('pslab2', '#b9ad96'), ('pslab3', '#d9ceb6'))]
    mort = F.plain('pmortar', '#6d5f4e', rough=0.95, bump=0.2, vary=0.06)
    y_a, y_b = sn(-E - 0.1), sn(-0.75)
    F.box(0, (y_a + y_b) / 2, G, 0.5, y_b - y_a, 0.0167, mort, bevel=0)
    rows = int(round((y_b - y_a) / 0.2))
    for r in range(rows):
        for c_ in (-1, 0):
            sx = 0.25 - VOX
            sy = (y_b - y_a) / rows - VOX
            F.box(c_ * 0.25 + sx / 2, y_a + r * (y_b - y_a) / rows + sy / 2, G, sx, sy,
                  (0.033, 0.05)[(r + c_) % 2], sl[(r * 2 + c_) % 3], bevel=0)
    # the oversize banner beside the gate
    flag(M, 'gatebanner', 1.0, -E, G + 0.1, 0.95, 'purple' if 'purple' in M else 'mustard', w=0.5, amp=(0.3, 0.38), per=(2.6, 2.1))

    # â”€â”€ the notice board at the end of the path, facing the road â”€â”€
    bx, by = 0.0, -0.45
    for g in (-1, 1):
        F.box(bx + g * 0.2, by, G, 0.05, 0.05, 0.46, M['timber'], bevel=0.003)
    rbox((bx, by, G + 0.33), (0.5, 0.034, 0.3), (0, 0, 0), M['planks'], bevel=0.004)
    emblem(M, 's', 'coin')(F.P('s', by, bx, G + 0.33, 0.02), 0.28)
    rbox((bx, by + 0.01, G + 0.5), (0.6, 0.067, 0.034), (0, 0, 0), M['roof2'], bevel=0.004)

    # â”€â”€ the staked-out footprint: four pegs with a cord, a flag on each peg â”€â”€
    px = (-0.9, 0.9)
    py = (0.2, 1.8)
    for i, (x, y) in enumerate(((px[0], py[0]), (px[1], py[0]), (px[1], py[1]), (px[0], py[1]))):
        F.box(sn(x), sn(y), G, 0.05, 0.05, 0.24, M['timber'], bevel=0.003)
        with F.anim(f'stake{i}', 'sway', pivot=(x, y, G + 0.2), amp=0.5, period=1.4 + 0.1 * i):
            rbox((x + 0.06, y, G + 0.2), (0.1, 0.02, 0.06), (0, 0, 0), M['red'] if i % 2 else M['linen'], bevel=0)
    for (x0, y0), (x1, y1) in (((px[0], py[0]), (px[1], py[0])), ((px[1], py[0]), (px[1], py[1])),
                               ((px[1], py[1]), (px[0], py[1])), ((px[0], py[1]), (px[0], py[0]))):
        beam((x0, y0, G + 0.03), (x1, y1, G + 0.03), 0.025, M['straw_dk'], bevel=0)

    # â”€â”€ tools and goods: the south-west corner has the surveyor, the south-east the stores â”€â”€
    tripod(M, -1.5, -1.6, 0.4)
    rbox((-1.5, -1.6, G + 0.4), (0.07, 0.07, 0.05), (0, 0, 0), M['iron'], bevel=0.004)
    cyl(-1.0, -1.85, G, 0.07, 0.07, 0.08, M['straw_dk'], seg=12)           # the cord reel
    cyl(-1.0, -1.85, G + 0.08, 0.034, 0.034, 0.034, M['timber'], seg=8)
    F.barrel(M, 1.75, -1.75)
    F.barrel(M, 1.95, -1.5)
    F.crate(M, 1.45, -1.95, 0.16, 0.2)
    F.crate(M, 1.7, -1.3, 0.14, -0.3)
    F.sack(M, 1.95, -1.95, 1.0, 0.4)
    for x, y in ((-0.5, -0.4 + 0.0), (0.55, 0.0)):
        stone_block(M, x, y, s=(0.15, 0.12, 0.08), rot=0.3 + x)

    # â”€â”€ green: beds, bushes, two big trees at the back, nothing taller in the lot â”€â”€
    F.flower_patch(M, -1.6, 0.4, 6, ['fl_pink', 'fl_white'], 4, rx=0.45, ry=0.35)
    F.flower_patch(M, 1.6, 0.9, 6, ['fl_yel', 'fl_white'], 3, rx=0.45, ry=0.35)
    F.flower_patch(M, 0.0, -1.4, 5, ['fl_red', 'fl_yel'], 6, rx=0.45, ry=0.2)
    F.bush(M, 1.7, 0.1, 0.14, 3, ['fl_white'])
    F.bush(M, -1.8, -0.5, 0.14, 5, ['fl_yel'])
    F.bush(M, 0.0, 2.2, 0.16, 7, ['fl_pink'])
    fir(M, -1.4, 2.0, 1.25, 'pine2')
    CK.leafy(M, 1.5, 2.0, 1.5, 4)
