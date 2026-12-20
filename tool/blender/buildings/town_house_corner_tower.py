"""The Large House: a half-timbered TOWN HOUSE, tier B (4 x 3 tiles).

Concept 1 "Eckturmhaus", chosen 2026-12-12 from ten mock-ups, from the user's
reference picture: two steep gables meeting at a corner, a hexagonal stair tower
with a needle roof in the notch between them, a stone ground floor under an
overhanging half-timbered upper part, dormers, shutters, stone chimneys.

Reads as: a well-off family lives here (a dwelling in a medieval town, replacing
the stable of the earlier 2 x 5 model). A TOWN house: it fills its plot, only a
strip of yard (user 2026-12-12). Two entrances: the main door in the west
wing's stone floor and a side door on the east wing; a cellar bulkhead
outside against the east wing; windows on every side, attic windows in the
gables and in dormers on every slope. The crest flag on the tower is the
settlement's monster.

Layout (x east, y north; the camera looks from +x/-y):

    west wing  (ridge along y, gable south; main door, x = -0.5)
    east wing  (ridge along x, gable east, set back to the north; cellar bulkhead)
    tower      in the notch between them (door x = 0.5)
    yard       a strip in front: ONE straight path to each entrance point
"""
import random

import civic_kit as C
import fw_kit as F
from fw_kit import G, base_materials
import town_kit as T

ID = 'town_house_corner_tower'   # archived 2026-12-18 for Era II/III; not registered in the game
W, H = 4, 3
ENTRANCE = [('s', 1), ('e', 2)]         # main door south (x = -0.5); side door on the east wing
HEADROOM = 1.0
CHIMNEY = (-0.7, 0.4, G + 3.0)          # z fixed in build()
WX0, WX1, WY0, WY1 = -1.5, 0.1, -1.0, 1.0       # west wing
EX0, EX1, EY0, EY1 = -0.5, 1.7, 0.2, 1.4  # east wing
TOWER = (0.25, 0.0, 0.42)                       # x, y, radius: half inside both wings


def build():
    global CHIMNEY
    random.seed(23)
    M = C.vivid(base_materials())
    C.lamp_mats(M)
    C.reset_lamps()
    M['banner'] = F.plain('banner', '#5b3f9e', rough=0.9, bump=0.2, bump_scale=120, vary=0.04)

    rw = T.wing(M, WX0, WX1, WY0, WY1, 'y', doors=[('s', -0.5, 0.26, 0.44)], tall=1.3,
                skip=[('e', 0.0, 0.6)], over=('s', 'w'), dormers=[(-0.3, 'w'), (0.55, 'w')])
    xc = (WX0 + WX1) / 2
    F.chimney(M, xc, 0.3, rw - 0.12, 0.6)
    CHIMNEY = (xc, 0.3, rw - 0.12 + 0.6 + 0.13)
    re_ = T.wing(M, EX0, EX1, EY0, EY1, 'x', tall=1.3, doors=[('e', 1.0, 0.26, 0.44)], over=('e',), stone_skip=[('s', 1.25, 0.5)],
                 skip=[('w', 0.6, 0.5), ('s', -0.05, 0.75)], dormers=[(1.1, 's'), (1.1, 'n')])
    F.chimney(M, 1.35, (EY0 + EY1) / 2, re_ - 0.12, 0.6)
    T.hex_tower(M, TOWER[0], TOWER[1], TOWER[2], G, 1.9, 1.1, flag=True,
                inside=[(WX0, WX1 + 0.05, WY0, WY1), (EX0, EX1, EY0, EY1)])   # no door: it is part of the house
    T.cellar_bulkhead(M, 1.25, 0.12)

    # climbers on the timber storey, between the windows
    z0 = G + T.BASE_H + 0.08
    for (face, fixed, a, hgt) in (('s', WY0, -1.25, 0.8), ('w', WX0, -0.4, 0.8), ('w', WX0, 0.7, 0.9),
                                  ('e', EX1, 0.5, 0.8), ('n', EY1, 1.1, 0.8)):
        C.climber(M, face, fixed, a, hgt, int(a * 100) + 5, z0=z0)

    # the yard is only a strip: one straight path to each entrance point
    _, ey = F.entrance_point(W, H, 's', 1)
    F.cobble_path(M, [(-0.5, -0.97), (-0.5, ey - 0.02)], seed=4)
    ex2, ey2 = F.entrance_point(W, H, 'e', 2)
    F.cobble_path(M, [(EX1 - 0.07, ey2), (ex2 - 0.02, ey2)], seed=5)
    F.barrel(M, -1.65, 0.3, r=0.07, h=0.17)
    F.barrel(M, -1.65, 0.5, r=0.07, h=0.17)
    C.herb_bed(M, -1.3, -0.5, 1.15, 1.4, 11)
    for (x, y, s, cols) in ((1.8, -0.9, 0.14, ['fl_white', 'fl_pink']), (-1.85, -1.2, 0.13, ['fl_yel']),
                            (1.85, 1.3, 0.15, ['fl_white']), (-1.85, 1.3, 0.15, None)):
        F.bush(M, x, y, s, int(abs(x) * 10 + y), cols)
    F.flower_patch(M, -1.0, -1.25, 6, ['fl_red', 'fl_yel'], 5, rx=0.25)
    F.flower_patch(M, 1.2, -0.45, 5, ['fl_blue', 'fl_white'], 6)
    F.flower_patch(M, 0.4, -1.3, 4, ['fl_pink', 'fl_yel'], 7)
