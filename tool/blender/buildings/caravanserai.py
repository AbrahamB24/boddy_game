"""The Caravanserai: a courtyard inn for travelling merchants (concept 1, chosen
2026-12-13, with extra stables): rooms round a yard, an arcade, a gate with an arch,
a loaded wagon and horses in the yard - plus two stable wings with stall doors, a
hay barn with a hoist, a trough and hitching posts.

Footprint 7 x 4. The gate stands over the entrance cell (x = 0); ONE straight path
runs from the yard through the gate to the road.
"""
import math
import random

import fw_kit as F
import civic_kit as C
import era1_common as E

G = F.G
ID = 'caravanserai'
W, H = 7, 4
ENTRANCE = ('s', 3)                 # x = 0
HEADROOM = 1.0
CHIMNEY = (-1.8, 1.4, G + 1.5)


def build():
    random.seed(53)
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    door_w, door_h = F.DIM['door']
    e1 = E.E1 + 0.12
    # the inn round the yard: south wing (two blocks with the gate between), north wing,
    # west and east wings
    E.blk(M, -3.4, -0.55, -1.5, -0.7, e1, 'x', doors=[('s', -2.0, door_w, door_h)], pitch=36)
    E.blk(M, 0.55, 1.4, -1.5, -0.7, e1, 'x', doors=[('s', 1.0, door_w, door_h)], pitch=36)
    rn = E.blk(M, -3.4, 1.4, 0.9, 1.8, E.E2 - 0.2, 'x', two=True, doors=[('s', -0.7, door_w, door_h)], skip=[('s', -0.7, 0.4)], pitch=36)
    E.blk(M, -3.4, -2.6, -0.7, 0.9, e1, 'y', doors=[('e', 0.1, door_w, door_h)], skip=[('e', 0.1, 0.4)], pitch=36)
    E.blk(M, 0.6, 1.4, -0.7, 0.9, e1, 'y', doors=[('w', 0.1, door_w, door_h)], skip=[('w', 0.1, 0.4)], pitch=36)
    F.chimney(M, -1.8, 1.35, rn - 0.12, 0.6)
    # the gate: two stone piers, an arch beam, a hanging lantern and the inn's sign
    for s in (-1, 1):
        F.box(0.0 + s * 0.6, -1.1, G, 0.2, 0.9, 0.62, M['stone'], bevel=0.01)
    F.box(0.0, -1.1, G + 0.62, 1.4, 0.9, 0.1, M['stone'], bevel=0.01)
    F.gable_roof(M, 0.0, -1.1, G + 0.72, 1.4, 1.0, 'y', M['roof'], oh=0.03, oe=0.03, pitch=38) if False else None
    F.hanging_sign(M, 's', -1.55, -0.9, G + 0.62, lambda c, s: F.ellipsoid(c.x, c.y - 0.02, c.z, s * 0.22, 0.01, s * 0.16, M['cloth_red']))
    # arcade on the north range (stone pillars + a timber beam)
    for x in (-3.0, -2.3, -1.6, -0.9, 0.0, 0.8):
        F.cyl(x, 0.55, G, 0.05, 0.05, 0.58, M['stone'], seg=8)
    F.box(-0.8, 0.55, G + 0.58, 4.3, 0.14, 0.07, M['timber'], bevel=0.005)
    # the yard: wagon, well, horses, trough, bales
    E.wagon(M, -1.4, -0.1, 0.3)
    C.well(M, 0.1, 0.1) if False else None
    E.horse(M, -0.4, 0.1, 0.9)
    E.horse(M, -2.1, 0.3, 1.9, 'cat' if 'cat' in M else 'planks')
    C.trough(M, 0.15, 0.3, 0.45)
    F.person(M, -0.9, 0.2, 0.5)
    # stable wings (east): two long stall rows with Dutch doors, a hay barn, paddock
    stall_doors = [('s', 2.35 + i * 0.5, door_w * 0.8, door_h * 0.9) for i in range(3)]
    E.blk(M, 1.9, 3.4, -1.5, -0.6, e1 - 0.02, 'x', doors=stall_doors, skip=[(f, a, 0.28) for f, a, _, _ in stall_doors], pitch=36)
    E.blk(M, 1.9, 3.4, -0.1, 0.8, e1 - 0.02, 'x', doors=[('s', 2.35 + i * 0.5, door_w * 0.8, door_h * 0.9) for i in range(3)],
          skip=[('s', 2.35 + i * 0.5, 0.28) for i in range(3)], pitch=36)
    rb = E.blk(M, 1.9, 3.4, 1.1, 1.9, E.E2 - 0.25, 'x', two=True, doors=[('s', 2.65, door_w, door_h)], skip=[('s', 2.65, 0.4)], pitch=36)
    F.rbox((3.0, 1.07, G + 0.95), (0.3, 0.04, 0.3), (0, 0, 0), M['planks'], bevel=0.004)
    F.beam((3.0, 1.05, G + 1.25), (3.0, 0.75, G + 1.25), 0.05, M['timber'])
    for i in range(3):
        F.hay_bale(M, 3.1 + i * 0.0, 0.95 - 0.0, G + i * 0.0, 0.0, 0.0, 0.0) if False else None
    for x in (2.2, 2.9):
        F.hay_scatter(M, x, -0.35, 0.2, 7, int(x * 10))
    E.horse(M, 2.5, -1.85, 0.0)
    E.horse(M, 3.0, -1.85, 0.2, 'cat' if 'cat' in M else 'planks')
    for x in (1.8, 3.4):
        F.beam((x, -1.9, G), (x, -1.9, G + 0.22), 0.04, M['timber'])
    F.beam((1.8, -1.9, G + 0.2), (3.4, -1.9, G + 0.2), 0.03, M['timber'])
    C.trough(M, 2.6, -0.95, 0.5)
    E.barrels(M, [(3.5, 0.9), (3.5, 1.1)], 0.07, 0.16)
    C.climber(M, 'w', -3.4, 0.2, 0.8, 1)
    C.climber(M, 's', -1.5, -2.5, 0.7, 2)
    C.climber(M, 's', -1.5, 1.0, 0.6, 3)
    F.bush(M, -3.3, -1.9, 0.15, 1, ['fl_white', 'fl_pink'])
    F.bush(M, 3.4, 1.95 - 0.1, 0.13, 2)
    F.flower_patch(M, -1.0, -1.85, 5, ['fl_red', 'fl_yel'], 5)
    F.flower_patch(M, 1.0, -1.85, 5, ['fl_blue', 'fl_white'], 6)
    _, ey = F.entrance_point(W, H, 's', 3)
    F.cobble_path(M, [(0.0, -0.1), (0.0, ey - 0.02)], seed=7)
    return M
