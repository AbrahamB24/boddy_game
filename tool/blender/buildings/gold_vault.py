"""The Gold Vault: a gatehouse-fortress treasury (concept 6, chosen 2026-12-13, but
much bigger): two crenellated towers, a gate hall with a raised portcullis showing
the gold behind it, curtain walls with merlons, a stone keep at the back, gold
piles, chests and a guard. Reads as: a bank you cannot rob.

Footprint 6 x 5. The gate stands over the entrance cell (x = +0.5); ONE straight
path leads from the gate to the road.
"""
import math
import random

import fw_kit as F
import civic_kit as C
import era1_common as E

G = F.G
ID = 'gold_vault'
W, H = 6, 5
ENTRANCE = ('s', 3)                 # x = +0.5
HEADROOM = 1.0
CHIMNEY = (0.5, 0.9, G + 2.2)

GX = 0.5                            # the gate's centre


def build():
    random.seed(43)
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    yg = -1.5                       # the gate front
    # gate hall (stone, two arches deep), towers either side
    E.stone_box(M, GX - 0.95, GX + 0.95, yg, yg + 1.5, 1.45, door=False, slits=False)
    for s in (-1, 1):
        F.box(GX + s * 0.5, yg - 0.01, G, 0.18, 0.18, 0.95, M['stone_dk'], bevel=0.01)
    F.box(GX, yg - 0.01, G + 0.95, 1.2, 0.2, 0.14, M['stone_dk'], bevel=0.01)             # lintel
    F.rbox((GX, yg - 0.02, G + 0.45), (0.8, 0.06, 0.85), (0, 0, 0), M['pane_glow'], bevel=0.01)     # glow of the gold inside
    for x in [GX - 0.34 + 0.17 * i for i in range(5)]:                                       # raised portcullis
        F.beam((x, yg - 0.05, G + 0.3), (x, yg - 0.05, G + 0.95), 0.035, M['iron'], bevel=0)
    for z in (0.5, 0.72, 0.92):
        F.beam((GX - 0.36, yg - 0.05, G + z), (GX + 0.36, yg - 0.05, G + z), 0.03, M['iron'], bevel=0)
    E.coin(M, GX, yg - 0.03, G + 1.25, 0.15)
    for (tx, sgn) in ((GX - 1.85, -1), (GX + 1.85, 1)):
        E.crenel_tower(M, tx, yg + 0.45, 0.55, 1.9, ring=14, flag_h=0.55 if sgn > 0 else 0.0, slits=4)
    # curtain walls with merlons to both sides, a low wall around the sides and back
    def wall(x0, x1, y0, y1, h=0.7):
        F.box((x0 + x1) / 2, (y0 + y1) / 2, G, x1 - x0, y1 - y0, h, M['stone'], bevel=0.01)
        E.crenels(M, x0, x1, y0, y1, G + h, 0.2, 0.08)
    wall(-2.9, GX - 2.4, yg + 0.2, yg + 0.5)
    wall(GX + 2.4, 2.9, yg + 0.2, yg + 0.5)
    wall(-2.9, -2.6, yg + 0.2, 2.4)
    wall(2.6, 2.9, yg + 0.2, 2.4)
    wall(-2.9, 2.9, 2.1, 2.4)
    # the keep at the back, with the iron vault door seen through the court
    E.stone_box(M, -1.3, 1.3, 0.7, 2.0, 1.55, door=False, slits=True, merlons=True)
    F.rbox((0.0, 0.66, G + 0.3), (0.5, 0.08, 0.6), (0, 0, 0), M['stone_dk'], bevel=0.01)
    E.iron_door(M, 's', 0.7, 0.0, 0.4, 0.5)
    E.flag(M, -1.2, 1.8, G + 1.6, 0.5)
    # the court: gold, chests, a guard and a cart
    E.gold_pile(M, -1.3, -0.4, 1.5)
    E.gold_pile(M, 2.0, -0.3, 1.2)
    E.gold_pile(M, 0.0, 0.2, 1.6)
    E.chest(M, -2.1, 0.2, 1.4, 0.3)
    E.chest(M, 1.9, 0.5, 1.3, -0.3)
    E.chest(M, 1.5, -0.4, 1.0, 0.6)
    F.person(M, GX - 0.7, yg - 0.25, 0.0)
    F.person(M, GX + 0.7, yg - 0.25, 0.0)
    E.wagon(M, -1.4, -0.9, 0.3)
    F.bush(M, -2.6, -2.2, 0.15, 1, ['fl_white', 'fl_pink'])
    F.bush(M, 2.6, -2.2, 0.15, 2)
    F.flower_patch(M, -1.2, -2.0, 5, ['fl_red', 'fl_yel'], 5)
    F.flower_patch(M, 2.2, -2.0, 5, ['fl_blue', 'fl_white'], 6)
    _, ey = F.entrance_point(W, H, 's', 3)
    F.cobble_path(M, [(GX, yg - 0.1), (GX, ey - 0.02)], seed=7)
    return M
