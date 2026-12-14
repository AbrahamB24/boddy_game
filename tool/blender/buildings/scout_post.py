"""The Scout Post: a round stone watchtower with a battlement (concept 6, chosen
2026-12-13). Reads as: someone watches the land from up here - a parapet with
merlons, a flag, a brazier by the door, glowing slits on every side.

Footprint 2 x 2 (tier D). The tower stands over the entrance cell (x = +0.5): its
door, three steps and ONE straight cobbled path run south to the road.
"""
import math
import random

import fw_kit as F
import civic_kit as C
import era1_common as E

G = F.G
ID = 'scout_post'
W, H = 2, 2
ENTRANCE = ('s', 1)
HEADROOM = 1.0
CHIMNEY = (1.12, -0.35, G + 0.42)      # the brazier by the door

CX, CY, R, TH = 0.5, 0.1, 0.42, 1.45


def build():
    random.seed(31)
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    E.crenel_tower(M, CX, CY, R, TH, ring=12, flag_h=0.5, slits=4)
    # a stone base ring + the door with its surround and steps
    F.cyl(CX, CY, G, R + 0.09, R + 0.07, 0.16, M['stone'], seg=24)
    F.rbox((CX, CY - R - 0.02, G + 0.25), (0.3, 0.07, 0.46), (0, 0, 0), M['stone_dk'], bevel=0.008)
    F.rbox((CX, CY - R - 0.045, G + 0.23), (0.22, 0.05, 0.4), (0, 0, 0), M['planks'], bevel=0.006)
    for z in (0.12, 0.3):
        F.rbox((CX, CY - R - 0.075, G + z), (0.22, 0.02, 0.03), (0, 0, 0), M['iron'], bevel=0)
    F.rbox((CX, CY - R - 0.11, G + 0.02), (0.4, 0.12, 0.05), (0, 0, 0), M['stone'], bevel=0.004)
    F.rbox((CX, CY - R - 0.2, G + 0.0), (0.46, 0.1, 0.03), (0, 0, 0), M['stone'], bevel=0.004)
    F.lantern(M, 's', CY - R - 0.04, CX + 0.22, G + 0.42)
    F.lantern(M, 's', CY - R - 0.04, CX - 0.22, G + 0.42)
    # climbing plants up two sides + a bed by the wall
    E.ivy_round(M, CX, CY, R, math.radians(200), 0.9, 3)
    E.ivy_round(M, CX, CY, R, math.radians(330), 0.6, 5)
    # life around it: brazier, wood, barrel, bench, bushes
    F.cyl(CX + 0.62, CY - 0.45, G, 0.05, 0.04, 0.2, M['stone'], seg=8)
    F.ellipsoid(CX + 0.62, CY - 0.45, G + 0.28, 0.07, 0.07, 0.09, M['fire'])
    F.barrel(M, CX - 0.62, CY - 0.3, r=0.07, h=0.16)
    F.barrel(M, CX - 0.5, CY - 0.5, r=0.07, h=0.16)
    for j in range(3):
        for k in range(3 - j):
            F.rbox((CX - 0.7 + k * 0.07 + j * 0.035, CY + 0.25, G + 0.04 + j * 0.065), (0.06, 0.3, 0.06), (0, 0, 0), M['log_end'] if 'log_end' in M else M['timber'], bevel=0.01)
    F.bush(M, 0.05, 0.75, 0.16, 1, ['fl_white', 'fl_pink'])
    F.bush(M, 0.92, 0.75, 0.13, 2)
    F.flower_patch(M, -0.35, -0.65, 5, ['fl_red', 'fl_yel'], 5)
    F.flower_patch(M, 0.1, -0.35, 5, ['fl_blue', 'fl_white'], 6)
    _, ey = F.entrance_point(W, H, 's', 1)
    F.cobble_path(M, [(CX, CY - R - 0.26), (CX, ey - 0.02)], seed=7)
    return M
