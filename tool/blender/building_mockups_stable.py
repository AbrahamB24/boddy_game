"""Ten concepts for the Large House (the monsters' big stable), 2026-12-12.

Registered into building_mockups.CONCEPTS. Each concept has ITS OWN footprint
(user 2026-12-12: the footprint may change per building and per proposal), at
least one window on every side, flower boxes + beds + climbers (via hall()),
and ONE straight path from the door to the entrance point (fw_kit.entrance_point),
so the road connection is logical.
"""
import math
import random


def register(CONCEPTS, SIZES, ns):
    F, C, G = ns.F, ns.C, ns.G
    DOOR, GATE = ns.DOOR, F.DIM['gate']
    E1, E2 = ns.E1, ns.E2

    def hay(M, x, y, rot=0.0, n=1):
        for i in range(n):
            F.hay_bale(M, x + 0.2 * i, y, G + 0.12 * (i % 2) * 0, 0.2, 0.14, 0.12, rot=rot)

    def trough(M, x, y, length=0.4, rot=0.0):
        C.trough(M, x, y, length=length, rot=rot)

    def to_entrance(M, W, H, face, k, start, seed=3):
        ex, ey = F.entrance_point(W, H, face, k)
        F.cobble_path(M, [start, (ex, ey)], seed=seed)

    def mat_water(M):
        if 'water2' not in M:
            M['water2'] = F.plain('water2', '#4a8fb5', rough=0.05, bump=0.08, bump_scale=30)

    def stall_doors(face, fixed_axis_list):
        return [(face, a, DOOR[0] * 0.9, DOOR[1] * 0.8) for a in fixed_axis_list]

    # 1 ── Langstall, the classic 2 x 5 ───────────────────────
    def ls1(M):
        r = ns.house(M, -0.85, 0.2, -2.1, 2.1, eave=E1 + 0.1, axis='y', mid=False,
                     wins=[('s', 0.0, 'teal', True), ('n', -0.5, 'red', False), ('n', 0.0, 'teal', True),
                           ('w', -1.3, 'mustard', False), ('w', 0.0, 'red', True), ('w', 1.3, 'teal', False),
                           ('e', -0.7, 'red', False), ('e', 0.5, 'mustard', True), ('e', 1.7, 'teal', False)],
                     doors=[('s', -0.5, GATE[0] * 0.85, GATE[1] * 0.95)]
                     + stall_doors('e', [-1.4, -0.1, 1.1]))
        ns.chim(M, -0.5, 1.7, r)
        for y in (-1.4, -0.1, 1.1):
            trough(M, 0.5, y, 0.34, math.pi / 2)
        ns.fence(M, [(0.95, -2.3), (0.95, 2.3)], h=0.2)
        hay(M, 0.55, 1.9, 0.3, 2)
        to_entrance(M, 2, 5, 's', 0, (-0.5, -2.17))

    # 2 ── Hofstall: three wings round a paddock (4 x 4) ──────
    def ls2(M):
        r = ns.house(M, -1.7, 1.7, 0.95, 1.75, eave=E1 + 0.1, axis='x', mid=False,
                     wins=[('s', -1.0, 'teal', True), ('s', 1.0, 'red', False), ('n', -0.9, 'red', False),
                           ('n', 0.9, 'mustard', True), ('e', 1.35, 'teal', False), ('w', 1.35, 'red', True)],
                     doors=[('s', 0.0, GATE[0] * 0.85, GATE[1] * 0.95)])
        ns.house(M, -1.7, -0.95, -1.1, 0.95, eave=E1 + 0.1, axis='y', mid=False,
                 wins=[('s', -1.3, 'teal', True), ('w', -0.4, 'red', False), ('w', 0.4, 'mustard', True),
                       ('n', -1.3, 'red', False), ('e', 0.0, 'teal', False)],
                 doors=stall_doors('e', [-0.6, 0.2]))
        ns.house(M, 0.95, 1.7, -1.1, 0.95, eave=E1 + 0.1, axis='y', mid=False,
                 wins=[('s', 1.3, 'red', True), ('e', -0.4, 'teal', False), ('e', 0.4, 'mustard', True),
                       ('n', 1.3, 'teal', False), ('w', 0.0, 'red', False)],
                 doors=stall_doors('w', [-0.6, 0.2]))
        ns.chim(M, -1.2, 1.4, r)
        ns.fence(M, [(-0.95, -1.75), (0.25, -1.75)], h=0.2)
        ns.fence(M, [(0.75, -1.75), (0.95, -1.75)], h=0.2)
        trough(M, 0.0, 0.3, 0.5)
        hay(M, -0.5, 0.6, 0.2, 2)
        F.cobble_path(M, [(0.5, 0.9), (0.5, -2.0)], seed=2)

    # 3 ── Rundstall: a round stable with a cone roof (4 x 4) ──
    def ls3(M):
        R = 1.25
        F.cyl(0, 0, G, R + 0.05, R + 0.03, 0.12, M['stone_dk'], seg=40)
        F.cyl(0, 0, G + 0.12, R, R, 0.9, M['plaster'], seg=40)
        for k in range(16):
            a = 2 * math.pi * k / 16
            F.beam((math.cos(a) * R * 1.01, math.sin(a) * R * 1.01, G + 0.12),
                   (math.cos(a) * R * 1.01, math.sin(a) * R * 1.01, G + 1.02), 0.045, M['timber'])
        for k, name in enumerate(('teal', 'red', 'mustard', 'teal', 'red', 'mustard', 'teal', 'red')):
            a = 2 * math.pi * k / 8 + 0.2
            if k == 6:
                continue
            F.rbox((math.cos(a) * R * 1.0, math.sin(a) * R * 1.0, G + 0.55), (0.04, 0.2, 0.26),
                   (0, 0, a), M['pane_glow'], bevel=0)
            F.rbox((math.cos(a) * R * 1.02, math.sin(a) * R * 1.02, G + 0.43), (0.05, 0.3, 0.05),
                   (0, 0, a), M['planks'])
        # the door, facing south at x = 0.5
        ang = math.atan2(-math.sqrt(R * R - 0.25), 0.5)
        F.rbox((0.5, -math.sqrt(R * R - 0.25) - 0.01, G + 0.32), (0.26, 0.06, 0.4), (0, 0, ang + math.pi / 2),
               M['planks'], bevel=0.004)
        F.cyl(0, 0, G + 1.02, R * 1.15, 0.02, 1.4, M['roof'], seg=40, uv=True)
        F.cyl(0, 0, G + 2.4, 0.18, 0.18, 0.25, M['plaster'], seg=12)
        F.cyl(0, 0, G + 2.65, 0.26, 0.015, 0.3, M['roof'], seg=12, uv=True)
        ns.flag(M, 0, 0, G + 2.9, 0.4)
        for i in range(6):
            a = 2 * math.pi * i / 6 + 0.4
            hay(M, math.cos(a) * 1.7, math.sin(a) * 1.7, a)
        ns.fence(M, [(-1.9, -1.6), (-0.3, -1.9)], h=0.18)
        to_entrance(M, 4, 4, 's', 2, (0.5, -math.sqrt(R * R - 0.25) - 0.06))

    # 4 ── Heuboden-Stall: a high barn with a hay hoist (3 x 4) ─
    def ls4(M):
        r = ns.house(M, -0.9, 0.9, -1.2, 1.3, eave=E2 + 0.1, axis='y', mid=True,
                     wins=[('s', 0.5, 'teal', True), ('n', -0.4, 'red', False), ('w', -0.6, 'mustard', False),
                           ('w', 0.5, 'teal', True), ('e', -0.6, 'red', False), ('e', 0.6, 'mustard', True)],
                     wins_up=[('s', -0.5, 'red', False), ('n', 0.3, 'teal', True), ('w', 0.0, 'teal', False),
                              ('e', 0.0, 'red', True)],
                     doors=[('s', 0.0, GATE[0] * 0.85, GATE[1] * 0.95)])
        ns.chim(M, 0.55, 0.9, r)
        # the hoist: a beam out of the gable with a bale on its rope
        F.beam((0.0, -1.2, G + 1.9), (0.0, -1.6, G + 1.9), 0.05, M['timber'])
        F.beam((0.0, -1.58, G + 1.9), (0.0, -1.58, G + 1.35), 0.012, M['iron'])
        F.hay_bale(M, 0.0, -1.58, G + 1.2, 0.18, 0.14, 0.12)
        trough(M, 1.05, -0.2, 0.34, math.pi / 2)
        hay(M, 1.1, 0.9, 0.3, 2)
        to_entrance(M, 3, 4, 's', 1, (0.0, -1.27))

    # 5 ── Weidenstall: a small shed and a big paddock (3 x 5) ─
    def ls5(M):
        r = ns.house(M, -0.9, 0.9, 0.3, 1.5, eave=E1 + 0.1, axis='x', mid=False,
                     wins=[('s', -0.55, 'teal', True), ('n', -0.5, 'red', False), ('n', 0.5, 'teal', True),
                           ('w', 0.9, 'mustard', False), ('e', 0.9, 'red', True)],
                     doors=[('s', 0.0, GATE[0] * 0.85, GATE[1] * 0.95)])
        ns.chim(M, -0.5, 0.9, r)
        ns.fence(M, [(-1.4, 0.2), (-1.4, -2.4), (-0.25, -2.4)], h=0.2)
        ns.fence(M, [(0.25, -2.4), (1.4, -2.4), (1.4, 0.2)], h=0.2)
        trough(M, 0.7, -0.4, 0.5)
        hay(M, -1.0, -0.4, 0.2, 2)
        # a shelter in the paddock
        for x in (-0.9, -0.5):
            F.beam((x, -1.5, G), (x, -1.5, G + 0.4), 0.035, M['timber'])
        F.rbox((-0.7, -1.7, G + 0.46), (0.6, 0.5, 0.03), (math.radians(12), 0, 0), M['planks'])
        to_entrance(M, 3, 5, 's', 1, (0.0, 0.23))

    # 6 ── Turmstall: a clock-and-bell tower on the roof (3 x 4) ─
    def ls6(M):
        r = ns.house(M, -1.3, 1.3, -1.2, 0.5, eave=E1 + 0.1, axis='x', mid=False,
                     wins=[('s', -0.9, 'teal', True), ('s', 0.8, 'red', False), ('n', -0.8, 'red', False),
                           ('n', 0.8, 'mustard', True), ('e', -0.35, 'teal', False), ('w', -0.35, 'red', True)],
                     doors=[('s', 0.0, GATE[0] * 0.85, GATE[1] * 0.95)])
        ns.chim(M, -0.9, 0.2, r)
        zt = r - 0.05
        F.box(0.0, -0.35, zt, 0.5, 0.5, 0.6, M['plaster'], bevel=0.008)
        for sx in (-1, 1):
            for sy in (-1, 1):
                F.beam((sx * 0.25, -0.35 + sy * 0.25, zt), (sx * 0.25, -0.35 + sy * 0.25, zt + 0.6), 0.04, M['timber'])
        F.rbox((0.0, -0.61, zt + 0.35), (0.16, 0.03, 0.2), (0, 0, 0), M['pane_glow'], bevel=0)
        F.cyl(0.0, -0.35, zt + 0.6, 0.4, 0.015, 0.7, M['roof'], seg=4, uv=True)
        F.ellipsoid(0.0, -0.35, zt + 1.33, 0.03, 0.03, 0.05, M['gold'])
        for i in range(3):
            trough(M, -0.9 + i * 0.9, -1.5, 0.4)
        hay(M, 1.1, -1.6, 0.3, 2)
        to_entrance(M, 3, 4, 's', 1, (0.0, -1.27))

    # 7 ── Arkaden-Stall: an L with a covered arcade (4 x 3) ──
    def ls7(M):
        r = ns.house(M, -1.8, 1.8, 0.2, 1.2, eave=E1 + 0.1, axis='x', mid=False,
                     wins=[('s', -1.4, 'teal', True), ('n', -1.2, 'red', False), ('n', 0.0, 'teal', True),
                           ('n', 1.2, 'mustard', False), ('w', 0.7, 'red', True), ('e', 0.7, 'teal', False)],
                     doors=stall_doors('s', [-0.6, 0.2, 0.9]))
        ns.house(M, 0.9, 1.8, -1.2, 0.2, eave=E1 + 0.1, axis='y', mid=False,
                 wins=[('s', 1.1, 'red', True), ('w', -0.5, 'teal', False), ('e', -0.5, 'mustard', True),
                       ('n', 1.5, 'teal', False)],
                 doors=[('s', 1.5, DOOR[0], DOOR[1])])
        ns.chim(M, 1.3, -0.3, r)
        # the arcade along the long wing
        for i in range(5):
            x = -1.5 + i * 0.6
            F.beam((x, -0.15, G), (x, -0.15, G + 0.5), 0.04, M['timber'])
        F.rbox((-0.5, 0.02, G + 0.58), (3.0, 0.5, 0.04), (math.radians(14), 0, 0), M['roof'], bevel=0.005)
        trough(M, -0.9, -0.7, 0.5)
        hay(M, -1.5, -0.9, 0.3, 2)
        to_entrance(M, 4, 3, 's', 3, (1.5, -1.27))

    # 8 ── Reithalle: a hall and a sand arena (5 x 4) ─────────
    def ls8(M):
        r = ns.house(M, -2.3, 2.3, 0.4, 1.8, eave=E1 + 0.2, axis='x', mid=False,
                     wins=[('s', -1.6, 'teal', True), ('s', 1.6, 'red', False), ('n', -1.5, 'red', False),
                           ('n', 0.0, 'teal', True), ('n', 1.5, 'mustard', False), ('w', 1.1, 'mustard', False),
                           ('e', 1.1, 'red', True)],
                     doors=[('s', 0.0, GATE[0] * 0.85, GATE[1] * 0.95)])
        ns.chim(M, -1.5, 1.4, r)
        F.box(0.0, -0.8, G, 3.8, 2.2, 0.02, M['straw'], bevel=0.004)
        pts = [(-2.0, 0.3), (-2.0, -1.9), (-0.25, -1.9)]
        ns.fence(M, pts, h=0.2)
        ns.fence(M, [(0.25, -1.9), (2.0, -1.9), (2.0, 0.3)], h=0.2)
        ns.fence(M, [(-2.0, 0.3), (-0.3, 0.3)], h=0.2)
        ns.fence(M, [(0.3, 0.3), (2.0, 0.3)], h=0.2)
        for i in range(3):
            F.rbox((-1.2 + i * 1.2, -0.8, G + 0.09), (0.04, 0.04, 0.18), (0, 0, 0), M['planks'])
            F.rbox((-1.2 + i * 1.2, -0.8, G + 0.19), (0.34, 0.04, 0.03), (0, 0, 0), M['stone'])
        to_entrance(M, 5, 4, 's', 2, (0.0, 0.33))

    # 9 ── Brutstall: nest boxes and a giant egg as sign (3 x 3) ─
    def ls9(M):
        r = ns.house(M, -1.0, 1.0, -0.5, 0.9, eave=E1 + 0.3, axis='y', mid=False,
                     wins=[('s', -0.55, 'teal', True), ('s', 0.6, 'red', False), ('n', 0.0, 'teal', True),
                           ('w', -0.2, 'mustard', False), ('w', 0.5, 'red', True), ('e', 0.5, 'teal', False)],
                     doors=[('s', 0.0, DOOR[0], DOOR[1]), ('e', -0.15, DOOR[0], DOOR[1])])
        ns.chim(M, -0.5, 0.6, r)
        # nest boxes along the west wall: a row of small open boxes with straw
        for i in range(4):
            y = -0.2 + i * 0.28
            F.box(-1.07, y, G + 0.05, 0.12, 0.2, 0.12, M['planks'], bevel=0.004)
            F.ellipsoid(-1.07, y, G + 0.17, 0.05, 0.07, 0.03, M['straw'])
            F.ellipsoid(-1.07, y, G + 0.19, 0.025, 0.03, 0.035, M['egg'] if 'egg' in M else M['linen'])
        # the egg on a post, the guild sign
        F.beam((1.15, -1.2, G), (1.15, -1.2, G + 0.9), 0.04, M['timber'])
        F.ellipsoid(1.15, -1.2, G + 1.12, 0.17, 0.17, 0.24, M['linen'], egg=0.3)
        for k in range(5):
            F.ellipsoid(1.15 + 0.15 * math.cos(k * 1.3), -1.2 + 0.15 * math.sin(k * 1.3), G + 1.1 + 0.05 * k, 0.03, 0.03, 0.03, M['fl_pink'])
        hay(M, 1.0, 1.1, 0.2, 2)
        to_entrance(M, 3, 3, 's', 1, (0.0, -0.57))

    # 10 ── Wasserstall: a stream, a bridge, a mill wheel (4 x 4) ─
    def ls10(M):
        mat_water(M)
        r = ns.house(M, -1.5, 1.2, -0.2, 1.4, eave=E1 + 0.2, axis='x', mid=False,
                     wins=[('s', -1.0, 'teal', True), ('s', 1.0, 'red', False), ('n', -0.9, 'red', False),
                           ('n', 0.9, 'mustard', True), ('w', 0.6, 'teal', False), ('e', 0.6, 'red', True)],
                     doors=[('s', 0.5, GATE[0] * 0.85, GATE[1] * 0.95)])
        ns.chim(M, -1.0, 1.0, r)
        F.box(0.0, -1.1, G - 0.03, 4.0, 0.34, 0.05, M['water2'], bevel=0.004)
        for sg in (-1, 1):
            F.box(0.0, -1.1 + sg * 0.19, G, 4.0, 0.05, 0.07, M['stone'], bevel=0.004)
        # the bridge where the path crosses
        F.rbox((0.5, -1.1, G + 0.07), (0.34, 0.5, 0.03), (0, 0, 0), M['planks'])
        # a small water wheel on the west wall
        F.cyl(-1.62, 0.6, G + 0.2, 0.3, 0.3, 0.05, M['planks'], seg=16)
        for k in range(8):
            a = math.pi * k / 4
            F.rbox((-1.62, 0.6 + math.cos(a) * 0.3, G + 0.45 + math.sin(a) * 0.3), (0.08, 0.1, 0.03),
                   (a, 0, 0), M['timber'])
        trough(M, -0.4, -0.6, 0.5)
        hay(M, 1.4, 0.0, 0.3, 2)
        to_entrance(M, 4, 4, 's', 2, (0.5, -0.27))

    CONCEPTS['large_house_stall'] = [
        ('Langstall', ls1, (2, 5)), ('Hofstall (U-Form)', ls2, (4, 4)), ('Rundstall', ls3, (4, 4)),
        ('Heuboden-Stall', ls4, (3, 4)), ('Weidenstall mit Koppel', ls5, (3, 5)),
        ('Turmstall', ls6, (3, 4)), ('Arkaden-Stall (L)', ls7, (4, 3)), ('Reithalle mit Arena', ls8, (5, 4)),
        ('Brutstall mit Ei-Zeichen', ls9, (3, 3)), ('Wasserstall mit Bach', ls10, (4, 4)),
    ]
    SIZES['large_house_stall'] = (2, 5)
