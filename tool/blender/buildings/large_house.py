"""The Large House: a stone-and-timber TOWN HOUSE, tier B (3 x 3 tiles).

Rebuilt 2026-12-18 from the user's new reference picture (replaces the Eckturmhaus):
ONE steep gable roof, a stone ground floor with a round-arched plank door and small
slit windows, an overhanging half-timbered upper storey with window boxes, a stone
chimney, two wall lanterns and a stone water trough beside the house.

Layout (x east, y north; the camera looks from +x/-y): ridge along y, the gable and
the door face south. ONE straight path from the door to the entrance cell's edge.
"""
import math
import flag_fountain_kit as FK
import random

from mathutils import Vector

import civic_kit as C
import fw_kit as F
from fw_kit import G, base_materials
import town_kit as T

ID = 'large_house'
W, H = 3, 3
ENTRANCE = ("s", 1)                      # door x = 0.0, in the middle of the front
HEADROOM = 1.0
CHIMNEY = (-0.4, 0.5, G + 3.0)           # z fixed in build()
X0, X1, Y0, Y1 = -0.65, 0.65, -0.90, 0.60   # the house; the stair tower stands at its back right corner
TOWER = (0.40, Y1 + 0.24, 0.38)             # against the north gable wall, clear of the house windows and the back door
XD = 0.0


def trough(M, x, y0, y1):
    """A stone water trough along the east wall: hollow, the water lies well
    below the rim and has the map's standing-water look (teal over a sandy bed)."""
    ym, ln, wd, h, t = (y0 + y1) / 2, y1 - y0, 0.22, 0.14, 0.03
    F.box(x, ym, G, wd, ln, 0.03, M['stone_dk'], bevel=0.008)                    # floor
    for sx in (-1, 1):                                                           # long walls
        F.box(x + sx * (wd / 2 - t / 2), ym, G, t, ln, h, M['stone_dk'], bevel=0.008)
    for sy in (-1, 1):                                                           # end walls
        F.box(x, ym + sy * (ln / 2 - t / 2), G, wd, t, h, M['stone_dk'], bevel=0.008)
    F.box(x, ym, G + 0.03, wd - 2 * t, ln - 2 * t, 0.035, M['pond_bed'], bevel=0.0)   # the bed
    F.box(x, ym, G + 0.065, wd - 2 * t, ln - 2 * t, 0.028, M['water'], bevel=0.0)      # water, 5 cm under the rim
    FK.ripple_water(M, 'rect', 'pondrip', x, ym, G + 0.093, wd - 2 * t, ln - 2 * t, seed=3, n=10)

def picket(M, pts, h=0.17, step=0.07):
    """A picket fence along a polyline at yard level (like the Small House's)."""
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i] + (G,)), Vector(pts[i + 1] + (G,))
        n = max(1, int((b - a).length / step))
        for k in range(n + 1):
            p = a + (b - a) * (k / n)
            F.beam(p, p + Vector((0, 0, h)), 0.022, M['planks'], bevel=0.003)
        for z in (h * 0.35, h * 0.8):
            F.beam(a + Vector((0, 0, z)), b + Vector((0, 0, z)), 0.016, M['timber'], bevel=0.002)


def veg_rows(M, x0, x1, y0, y1, seed):
    """A raised vegetable bed: soil, rows of cabbages."""
    rnd = random.Random(seed)
    F.box((x0 + x1) / 2, (y0 + y1) / 2, G, x1 - x0, y1 - y0, 0.05, M['planks'], bevel=0.006)
    F.box((x0 + x1) / 2, (y0 + y1) / 2, G + 0.03, x1 - x0 - 0.05, y1 - y0 - 0.05, 0.03, M['soil'], bevel=0.004)
    rows = 3
    for r in range(rows):
        y = y0 + (y1 - y0) * (r + 0.5) / rows
        for k in range(int((x1 - x0) / 0.09)):
            x = x0 + 0.06 + k * 0.09
            rr = rnd.uniform(0.026, 0.034)
            F.ellipsoid(x, y, G + 0.07 + rr * 0.6, rr, rr, rr * 0.8, M['leaf' if r != 1 else 'leaf2'], seg=8, rings=6)


def build():
    global CHIMNEY
    random.seed(23)
    M = C.vivid(base_materials())
    M['water'] = F.plain('water', '#2fa6cc', rough=0.08, bump=0.0, vary=0.0)
    M['pond_bed'] = F.plain('pond_bed', '#b9aa8a', rough=0.8, bump=0.0, vary=0.1)
    C.lamp_mats(M)
    C.reset_lamps()
    T.PITCH = 44.0                       # flatter roof (user 2026-12-18)
    T.DORMER_PITCH = 32.0                # flat dormer roofs: always below the main ridge (user rule)
    T.DORMER_OE = 0.15                   # the dormer roofs overhang at the front (user 2026-12-18)
    # every facade its own rhythm (user 2026-12-18): windows sit ON a post position so the
    # shutters are centred between the neighbouring posts; X-braces in other panels
    def post(f, k):
        a0, a1 = (X0, X1) if f in "sn" else (Y0, Y1)
        a0, a1 = F.on_grid(a0), F.on_grid(a1)
        nb = max(2, round((a1 - a0) / 0.3))
        return a0 + (a1 - a0) * k / nb
    wins = [("s", post("s", 1), "red", True), ("s", post("s", 3), "teal", True),
            ("e", post("e", 2), "teal", True),
            ("n", post("n", 1), "mustard", True),
            ("w", post("w", 1), "mustard", True), ("w", post("w", 3), "red", True)]
    # the SECOND floor: a row between the first row and the roof (user 2026-12-18)
    wins_up = [("s", post("s", 1), "teal", True), ("s", post("s", 3), "mustard", False),
               ("e", post("e", 2), "red", True),
               ("n", post("n", 1), "teal", False),
               ("w", post("w", 1), "red", True), ("w", post("w", 3), "teal", True)]
    TALL = 1.45
    zb = G + T.BASE_H
    zl, zh, zmid = zb + 0.08, zb + TALL - 0.08, zb + TALL / 2
    xp = []
    for (f, fx, ka, kb) in (("e", X1, 0, 1), ("w", X0, 4, 5)):          # ONE cross per facade (user 2026-12-18)
        a0, a1 = post(f, ka), post(f, kb)
        fx = F.on_grid(fx)
        pass                                                   # X-braces removed (user review 2026-12-23)
    rw = T.wing(M, X0, X1, Y0, Y1, "y", doors=[("s", XD, 0.26, 0.44), ("n", post("n", 1), 0.26, 0.44)], tall=TALL,
                over=("s", "e", "w"), dormers=[(0.0, "w"), (-0.3, "e")], dormer_h=0.28, dormer_drop=0.05, x_panels=xp,
                wins_custom=(wins, wins_up), win_dz=0.26,
                braces=False, door_lamps=True, gable_windows="s")
    xc = (X0 + X1) / 2
    F.chimney(M, xc, 0.1, rw - 0.12, 0.6)
    T.cut_cylinder(M['timber'], TOWER[0], TOWER[1], TOWER[2] + 0.06)
    # the hexagonal stair tower at the back, a FLAT-ish roof (user 2026-12-18: not so pointed)
    T.round_tower(M, TOWER[0], TOWER[1], TOWER[2], G, TALL + T.BASE_H - 0.3 + 0.27, 0.45, inside=[(X0, X1, Y0, Y1)], win_shift={'w': 0.05})
    CHIMNEY = (xc, 0.1, rw - 0.12 + 0.6 + 0.13)

    # ivy between the windows, a different amount per side
    z0 = G + T.BASE_H + 0.08
    for (face, fixed, a, hgt) in (("e", X1, -0.05, 0.8), ("w", X0, 0.45, 0.7)):
        C.climber(M, face, fixed, a, hgt, int(abs(a) * 100) + 5, z0=z0)

    # path: straight from the door through the gate to the entrance cell's edge
    _, ey = F.entrance_point(W, H, *ENTRANCE)
    F.cobble_path(M, [(XD, Y0 - 0.12), (XD, ey - 0.02)], seed=4)

    # the fenced garden: a picket fence inside the plot edge, a gate gap where the path runs
    f = 1.42
    bx = post("n", 1)                                         # the back door's x
    picket(M, [(-0.17, -f), (-f, -f), (-f, f), (f, f), (f, -f), (0.17, -f)])      # closed at the back: NO street access there
    for gx, gy in ((-0.17, -f), (0.17, -f)):                                     # the front gate posts
        F.beam((gx, gy, G), (gx, gy, G + 0.26), 0.04, M["timber"], bevel=0.004)
    F.cobble_path(M, [(bx, Y1 + 0.06), (bx, 1.0)], seed=7)                      # the back door leads into the garden only
    C.herb_bed(M, bx - 0.45, bx + 0.28, 1.05, 1.3, 13)
    # front garden: herb beds either side of the path, flowers along the fence
    C.herb_bed(M, -1.25, -0.32, -1.28, -0.95, 11)
    C.herb_bed(M, 0.32, 1.25, -1.28, -0.95, 12)
    F.flower_patch(M, -0.75, -1.12, 5, ['fl_red', 'fl_yel'], 5, rx=0.3)
    F.flower_patch(M, 0.75, -0.78, 5, ['fl_blue', 'fl_white'], 6, rx=0.3)
    # west side: vegetable beds and a rain barrel; east side: water trough, bench, hedge-like bushes
    veg_rows(M, -1.3, -0.97, -0.5, 0.5, 3)
    F.barrel(M, -0.9, 0.7, r=0.07, h=0.17)
    F.barrel(M, -0.9, 0.9, r=0.07, h=0.17)
    trough(M, X1 + 0.38, -0.4, 0.1)      # clear of the overhanging upper floor (jetty reaches X1 + 0.1)
    # every bush well INSIDE the fence (fence at 1.42): centre + 1.2 * radius < 1.36, clear of the trough and tower
    for (x, y, s, cols) in ((1.1, -0.9, 0.14, ["fl_white", "fl_pink"]), (1.1, 0.5, 0.17, ["fl_yel"]),
                            (1.1, 1.08, 0.15, None), (-1.1, 1.1, 0.17, None)):
        F.bush(M, x, y, s, int(abs(x) * 10 + y), cols)
