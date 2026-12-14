"""The Combat School: a stone-and-timber school (concept 9, chosen 2026-12-13) with
crenellated round towers (no roofs) and a great forecourt: a fenced sand arena with
sparring fighters and dummies on the west, a shooting range with a target row and an
archers' shed on the east. Reads as: this is where monsters and trainers learn to fight.

Footprint 7 x 6. The school stands at the back; ONE straight path from its door to the
entrance cell (x = +0.5) divides the arena from the range.
"""
import math
import random

import fw_kit as F
import civic_kit as C
import era1_common as E
import town_kit as T

G = F.G
ID = 'combat_school'
W, H = 7, 6
ENTRANCE = ('s', 4)                 # x = +0.5
HEADROOM = 1.0
CHIMNEY = (-1.0, 1.9, G + 1.5)


def build():
    random.seed(47)
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    door_w, door_h = F.DIM['door']
    y0, y1 = 0.9, 2.5
    # the school: long hall, stone plinth, a door over the path
    r = T.wing(M, -2.7, 2.7, y0, y1, 'x', doors=[('s', 0.5, 0.26, 0.44)], tall=1.25,
               dormers=[(-1.7, 's'), (-0.5, 's'), (1.7, 's')], skip=[('s', 0.5, 0.5)])
    F.chimney(M, -1.2, (y0 + y1) / 2, r - 0.12, 0.6)
    E.swords(M, 's', y0, 0.5, G + 1.25, 1.5)
    E.shield(M, 's', y0, -1.1, G + 1.0)
    E.shield(M, 's', y0, 2.1, G + 1.0, 'cloth_blue')
    # crenellated towers at both ends (no roofs)
    E.crenel_tower(M, -3.0, y0 + 0.2, 0.5, 1.6, ring=12, flag_h=0.5, slits=4)
    E.crenel_tower(M, 3.0, y0 + 0.2, 0.5, 1.6, ring=12, flag_h=0.5, slits=4)
    # arena (west): sand ring, two sparring fighters, dummies, a rack
    ax, ay, ar = -1.8, -0.8, 1.3
    E.sand_ring(M, ax, ay, ar, 32)
    F.person(M, ax - 0.2, ay, 0.0)
    F.person(M, ax + 0.2, ay, math.pi)
    E.dummy(M, ax - 0.8, ay + 0.5)
    E.dummy(M, ax + 0.8, ay + 0.5)
    E.rack(M, ax, ay - 1.45, 0.0)
    # shooting range (east): archers' shed + a row of targets down the lane
    E.posts(M, 1.5, 2.9, 0.15, 0.75, G, G + 0.4, 0.05)
    F.gable_roof(M, 2.2, 0.45, G + 0.4, 1.5, 0.75, 'x', M['roof'], oh=0.04, oe=0.06, pitch=40)
    E.rack(M, 2.2, 0.55, 0.0, 3)
    for i, y in enumerate((-1.0, -1.7, -2.4)):
        E.target(M, 1.5 + (i % 2) * 1.0, y)
    for x in (1.5, 2.5):
        F.beam((x, 0.0, G), (x, 0.0, G + 0.06), 0.03, M['timber'])
    F.person(M, 2.0, -0.1, 0.0)
    E.dummy(M, 3.0, -1.6)
    C.fence_line(M, [(1.1, -2.9), (3.2, -2.9)], h=0.16, step=0.08)
    # life: banners, barrels, climbers, flowers
    E.barrels(M, [(-2.6, 0.55), (-2.45, 0.6)], 0.07, 0.16)
    C.climber(M, 'w', -2.7, 1.7, 0.9, 1)
    C.climber(M, 's', y0, -2.0, 0.7, 2)
    F.bush(M, -3.2, -2.5, 0.16, 1, ['fl_white', 'fl_pink'])
    F.bush(M, 3.2, -2.5, 0.16, 2)
    F.flower_patch(M, 0.0, -2.6, 5, ['fl_red', 'fl_yel'], 5)
    F.flower_patch(M, 0.9, -1.6, 5, ['fl_blue', 'fl_white'], 6)
    _, ey = F.entrance_point(W, H, 's', 4)
    F.cobble_path(M, [(0.5, y0 - 0.07), (0.5, ey - 0.02)], seed=7)
    return M
