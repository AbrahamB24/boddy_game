"""The Storehouse: two DIFFERENT warehouses joined by a roofed loading passage
(concept 3, chosen 2026-12-13, with more goods: user wants to SEE the wares).

Footprint 4 x 3. West: a tall narrow two-storey warehouse with a hoist and a hay-loft
hatch. East: a long low one-storey store with a lean-to. Between them a covered bay
full of crates, barrels, sacks, bales, planks and a loaded wagon; more goods stand
in front. ONE straight path runs through the bay to the entrance cell.
"""
import math
import random

import fw_kit as F
import civic_kit as C
import town_kit as T
import era1_common as E

G = F.G
ID = 'storehouse'
W, H = 4, 3
ENTRANCE = ('s', 1)                 # x = -0.5, the middle of the loading bay
HEADROOM = 1.0
CHIMNEY = (1.2, 0.0, G + 1.1)


def goods_stack(M, x, y, kind, n=3, rot=0.0):
    if kind == 'crates':
        for j in range(n):
            for i in range(n - j):
                F.crate(M, x + (i - (n - j - 1) / 2) * 0.13, y, 0.12, rot, z=G + j * 0.12)
    elif kind == 'sacks':
        for j in range(n):
            for i in range(n - j):
                F.sack(M, x + (i - (n - j - 1) / 2) * 0.12, y, 1.0 + 0.0 * j)
    elif kind == 'barrels':
        for i in range(n):
            F.barrel(M, x + i * 0.17, y, r=0.075, h=0.17)
        F.barrel(M, x + 0.085, y + 0.02, r=0.07, h=0.15, z=G + 0.17) if n > 1 else None
    elif kind == 'planks':
        for j in range(n + 2):
            F.rbox((x, y, G + 0.025 + j * 0.05), (0.5, 0.2, 0.045), (0, 0, rot), M['planks'], bevel=0.003)
    elif kind == 'bales':
        for j in range(n):
            for i in range(n - j):
                F.hay_bale(M, x + (i - (n - j - 1) / 2) * 0.2, y, G + j * 0.12, 0.19, 0.14, 0.12)


def build():
    random.seed(37)
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    door_w, door_h = F.DIM['door']
    # west warehouse: tall, narrow, two storeys, gable to the road
    w_ = E.blk(M, -1.95, -1.1, -0.7, 0.7, E.E2 + 0.1, 'y', two=True, doors=[('s', -1.52, door_w, door_h)],
               skip=[('e', 0.0, 0.3)], plinth=True)
    F.rbox((-1.52, -0.73, G + 1.02), (0.3, 0.04, 0.34), (0, 0, 0), M['planks'], bevel=0.004)        # loft hatch
    F.beam((-1.52, -0.7, G + 1.36), (-1.52, -1.0, G + 1.36), 0.05, M['timber'])                    # hoist beam
    F.beam((-1.52, -1.0, G + 1.36), (-1.52, -1.0, G + 0.62), 0.012, M['iron'], bevel=0)
    F.crate(M, -1.52, -1.0, 0.12, z=G + 0.5)
    # east warehouse: long, low, a different roof and a lean-to on its back
    e_ = E.blk(M, 0.1, 1.95, -0.55, 0.55, E.E1 + 0.12, 'x', two=False, doors=[('w', 0.0, door_w, door_h)],
               skip=[('w', 0.0, 0.3)])
    # an open lean-to shed along the front of the east house, full of goods
    for x in (0.3, 0.8, 1.3, 1.8):
        F.beam((x, -1.18, G), (x, -1.18, G + 0.5), 0.06, M['timber'])
    F.rbox((1.05, -0.88, G + 0.62), (1.75, 0.72, 0.04), (math.radians(17), 0, 0), M['roof'], bevel=0.004)
    F.chimney(M, 1.35, 0.0, e_ - 0.12, 0.5)
    # the roofed loading bay between them
    E.posts(M, -1.08, 0.08, -0.62, 0.62, G, G + 0.8, 0.07)
    E.passage_roof(M, -0.5, 0.0, 1.3, 1.46, G + 0.8, 34)
    # goods in the bay (and a wagon)
    goods_stack(M, -0.85, 0.35, 'crates', 4)
    goods_stack(M, -0.15, 0.4, 'sacks', 4)
    goods_stack(M, -0.9, -0.3, 'barrels', 2)
    goods_stack(M, -0.12, -0.3, 'barrels', 2)
    goods_stack(M, -0.5, 0.45, 'bales', 3)
    E.wagon(M, -0.5, 0.38, math.pi / 2, load=True) if False else None
    # goods in front and beside
    goods_stack(M, -1.9, -1.05, 'barrels', 3)
    goods_stack(M, -1.3, -1.0, 'crates', 3)
    goods_stack(M, 0.5, -0.9, 'sacks', 4)
    goods_stack(M, 1.15, -0.85, 'bales', 3)
    goods_stack(M, 1.75, -0.9, 'crates', 3)
    goods_stack(M, 0.7, -0.62, 'planks', 2, 0.0)
    goods_stack(M, 1.5, -0.62, 'barrels', 2)
    E.wagon(M, 1.1, -1.38, 0.1)
    goods_stack(M, 2.05, 0.2, 'crates', 3, 0.3)
    goods_stack(M, -2.05, 0.6, 'planks', 3, 1.57)
    F.hanging_sign(M, 's', -0.7, -1.1, G + 0.7, lambda c, s: F.ellipsoid(c.x, c.y - 0.02, c.z, s * 0.22, 0.01, s * 0.2, M['gold2']))
    # climbers, flowers
    C.climber(M, 'w', -1.95, -0.2, 0.8, 1)
    C.climber(M, 's', -0.55, 1.5, 0.7, 2)
    F.bush(M, -1.9, 1.2, 0.15, 1, ['fl_white', 'fl_pink'])
    F.bush(M, 1.9, 1.2, 0.15, 2)
    F.flower_patch(M, -0.7, -1.3, 5, ['fl_red', 'fl_yel'], 5)
    F.flower_patch(M, 0.5, -1.3, 5, ['fl_blue', 'fl_white'], 6)
    _, ey = F.entrance_point(W, H, 's', 1)
    F.cobble_path(M, [(-0.5, -0.62), (-0.5, ey - 0.02)], seed=7)
    return M
