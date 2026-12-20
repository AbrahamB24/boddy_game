"""Ten concepts for the Large House as a big half-timbered TOWN HOUSE (a dwelling
for a medieval town), 2026-12-12: user: "ein grösseres Fachwerkhaus, welches in
eine Mittelalterliche Stadt passen könnte. Es ist ein Wohnhaus".

Own footprint per concept, a window on every side, flower boxes / beds / climbers
(via hall()), ONE straight path from the door to the entrance point.
Registered into building_mockups.CONCEPTS['large_house_town1'].
"""
import math


def register(CONCEPTS, SIZES, ns):
    F, C, G = ns.F, ns.C, ns.G
    DOOR = ns.DOOR
    E1, E2 = ns.E1, ns.E2
    E3 = G + 2.0

    def to_entrance(M, W, H, face, k, start, seed=3):
        ex, ey = F.entrance_point(W, H, face, k)
        F.cobble_path(M, [start, (ex, ey)], seed=seed)

    def jetty(M, x0, x1, y0, y1, z, out=0.07):
        """A storey that overhangs: a plaster slab on a ring of timber, joist ends under it."""
        F.box((x0 + x1) / 2, (y0 + y1) / 2, z, x1 - x0 + 2 * out, y1 - y0 + 2 * out, 0.05,
              M['timber'], bevel=0.004)
        F.box((x0 + x1) / 2, (y0 + y1) / 2, z + 0.05, x1 - x0 + 2 * out - 0.03, y1 - y0 + 2 * out - 0.03,
              0.04, M['plaster'], bevel=0.004)

    def oriel(M, x, y, z, s=0.4, h=0.55, cone=0.5):
        """A corner bay on a corbel, a window on each outer face and a cone roof."""
        F.box(x, y, z, s + 0.06, s + 0.06, 0.05, M['timber'], bevel=0.004)
        F.box(x, y, z + 0.05, s, s, h, M['plaster'], bevel=0.006)
        for sx in (-1, 1):
            for sy in (-1, 1):
                F.beam((x + sx * s / 2, y + sy * s / 2, z + 0.05), (x + sx * s / 2, y + sy * s / 2, z + 0.05 + h), 0.04, M['timber'])
        F.rbox((x + s / 2 + 0.005, y, z + 0.05 + h / 2), (0.02, s * 0.55, h * 0.55), (0, 0, 0), M['pane_glow'], bevel=0)
        F.rbox((x, y - s / 2 - 0.005, z + 0.05 + h / 2), (s * 0.55, 0.02, h * 0.55), (0, 0, 0), M['pane_glow'], bevel=0)
        F.cyl(x, y, z + 0.05 + h, s * 0.85, 0.015, cone, M['roof'], seg=8, uv=True)

    def dormer(M, x, y, z, axis='y', w=0.3):
        """A small gabled dormer on the south roof slope (axis y: facing -y)."""
        F.box(x, y, z, w, 0.22, 0.3, M['plaster'], bevel=0.005)
        F.rbox((x, y - 0.115, z + 0.15), (0.1, 0.02, 0.14), (0, 0, 0), M['pane_glow'], bevel=0)
        F.rbox((x - w / 4 - 0.01, y, z + 0.37), (w * 0.6, 0.28, 0.03), (0, math.radians(-40), 0), M['roof'], bevel=0.004)
        F.rbox((x + w / 4 + 0.01, y, z + 0.37), (w * 0.6, 0.28, 0.03), (0, math.radians(40), 0), M['roof'], bevel=0.004)

    def well(M, x, y):
        C.well(M, x, y)

    # 1 ── Dreigeschossiges Giebelhaus (3 x 3) ───────────────
    def th1(M):
        r = ns.house(M, -0.85, 0.85, -0.9, 0.9, eave=E3, axis='y', mid=True, mid_through=True,
                     wins=[('s', -0.4, 'teal', True), ('s', 0.4, 'red', False), ('n', -0.4, 'red', False),
                           ('n', 0.4, 'teal', True), ('e', -0.4, 'mustard', False), ('e', 0.5, 'red', True),
                           ('w', 0.0, 'teal', False)],
                     wins_up=[('s', -0.4, 'red', True), ('s', 0.0, 'teal', False), ('s', 0.4, 'red', True),
                              ('n', 0.0, 'teal', False), ('e', 0.0, 'red', True), ('w', 0.0, 'mustard', False)],
                     doors=[('s', 0.0, DOOR[0], DOOR[1])])
        jetty(M, -0.85, 0.85, -0.9, 0.9, G + 1.22)
        ns.chim(M, 0.4, 0.5, r)
        to_entrance(M, 3, 3, 's', 1, (0.0, -0.97))

    # 2 ── Traufenhaus mit Gauben (4 x 3) ────────────────────
    def th2(M):
        r = ns.house(M, -1.7, 1.7, -0.6, 0.6, eave=E2 + 0.1, axis='x', mid=True,
                     wins=[('s', -1.2, 'teal', True), ('s', -0.6, 'red', False), ('s', 0.6, 'red', True),
                           ('s', 1.2, 'teal', False), ('n', -1.0, 'red', False), ('n', 0.0, 'teal', True),
                           ('n', 1.0, 'mustard', False), ('e', 0.0, 'red', True), ('w', 0.0, 'teal', False)],
                     wins_up=[('s', -1.2, 'red', True), ('s', -0.6, 'teal', False), ('s', 0.0, 'mustard', True),
                              ('s', 0.6, 'teal', False), ('s', 1.2, 'red', True), ('n', -0.6, 'teal', False),
                              ('n', 0.6, 'red', True), ('e', 0.0, 'teal', False), ('w', 0.0, 'red', True)],
                     doors=[('s', 0.0, DOOR[0], DOOR[1])])
        jetty(M, -1.7, 1.7, -0.6, 0.6, G + 0.76)
        for x in (-0.8, 0.8):
            dormer(M, x, -0.55, G + 1.45)
        ns.chim(M, -1.0, 0.2, r)
        ns.chim(M, 1.0, 0.2, r)
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.68))

    # 3 ── Eckhaus mit Erkerturm (4 x 4) ─────────────────────
    def th3(M):
        r = ns.house(M, -1.6, 0.4, -1.0, 0.7, eave=E2 + 0.1, axis='x', mid=True,
                     wins=[('s', -1.1, 'teal', True), ('s', -0.3, 'red', False), ('n', -1.0, 'red', False),
                           ('n', -0.2, 'teal', True), ('w', -0.15, 'mustard', False)],
                     wins_up=[('s', -1.1, 'red', True), ('s', -0.3, 'teal', False), ('n', -0.6, 'teal', True),
                              ('w', -0.15, 'red', False)],
                     doors=[('s', 0.0, DOOR[0], DOOR[1])])
        ns.house(M, 0.4, 1.7, -1.0, 1.7, eave=E2 + 0.1, axis='y', mid=True,
                 wins=[('s', 0.9, 'teal', True), ('s', 1.4, 'red', False), ('e', -0.4, 'red', True),
                       ('e', 0.6, 'teal', False), ('n', 1.0, 'mustard', False)],
                 wins_up=[('s', 1.0, 'red', False), ('e', -0.4, 'teal', True), ('e', 0.6, 'red', False),
                          ('n', 1.0, 'teal', True), ('w', 0.5, 'red', False)])
        oriel(M, 0.4, -1.05, G + 0.85)
        ns.chim(M, -1.2, 0.3, r)
        to_entrance(M, 4, 4, 's', 1, (0.0, -1.08))

    # 4 ── Hofhaus mit Durchfahrt (4 x 4) ────────────────────
    def th4(M):
        gate = F.DIM['gate']
        r = ns.house(M, -1.7, 1.7, -1.2, -0.3, eave=E2, axis='x', mid=True,
                     wins=[('s', -1.2, 'teal', True), ('s', 1.2, 'red', False), ('e', -0.75, 'red', False),
                           ('w', -0.75, 'teal', True), ('n', -1.2, 'mustard', False), ('n', 1.2, 'teal', False)],
                     wins_up=[('s', -1.2, 'red', True), ('s', -0.4, 'teal', False), ('s', 0.4, 'mustard', True),
                              ('s', 1.2, 'teal', False), ('n', 0.0, 'red', False), ('e', -0.75, 'teal', True),
                              ('w', -0.75, 'red', False)],
                     doors=[('s', 0.5, gate[0], gate[1])])
        ns.house(M, -1.7, -0.9, -0.3, 1.6, eave=E2, axis='y', mid=True,
                 wins=[('w', 0.5, 'teal', False), ('w', 1.1, 'red', True), ('e', 0.5, 'mustard', False),
                       ('n', -1.3, 'red', False), ('s', -1.3, 'teal', True)],
                 wins_up=[('w', 0.5, 'red', True), ('w', 1.1, 'teal', False), ('e', 0.5, 'teal', True),
                          ('n', -1.3, 'teal', False)],
                 doors=[('e', 0.2, DOOR[0], DOOR[1])])
        ns.house(M, 0.9, 1.7, -0.3, 1.6, eave=E1 + 0.3, axis='y', mid=False,
                 wins=[('e', 0.5, 'teal', False), ('e', 1.1, 'red', True), ('w', 0.6, 'mustard', False),
                       ('n', 1.3, 'red', False), ('s', 1.3, 'teal', False)])
        well(M, 0.0, 0.6)
        ns.fence(M, [(-0.9, 1.65), (0.9, 1.65)], h=0.2)
        ns.chim(M, -1.3, -0.7, r)
        to_entrance(M, 4, 4, 's', 2, (0.5, -1.28))

    # 5 ── Patrizierhaus mit Stufengiebel (4 x 3) ────────────
    def th5(M):
        r = ns.house(M, -1.2, 1.2, -0.8, 0.8, eave=E3 - 0.2, axis='y', mid=True,
                     wins=[('s', -0.7, 'teal', True), ('s', 0.7, 'red', False), ('n', -0.7, 'red', False),
                           ('n', 0.5, 'teal', True), ('e', -0.4, 'mustard', False), ('e', 0.4, 'red', True),
                           ('w', 0.0, 'teal', False)],
                     wins_up=[('s', -0.7, 'red', True), ('s', 0.0, 'teal', False), ('s', 0.7, 'mustard', True),
                              ('n', 0.0, 'teal', True), ('e', 0.0, 'red', False), ('w', 0.0, 'mustard', True)],
                     doors=[('s', 0.0, F.DIM['door_wide'][0], F.DIM['door_wide'][1])])
        # a stone ground floor look: a heavy stone band and a stepped brick gable on the street front
        F.box(0, -0.82, G, 2.5, 0.1, 0.36, M['stone'], bevel=0.008)
        for i, (w, h) in enumerate(((1.8, 0.14), (1.3, 0.14), (0.8, 0.14), (0.4, 0.14))):
            F.box(0, -0.82, G + 1.86 + 0.1 + i * 0.14, w, 0.1, h, M['stone_dk'], bevel=0.006)
        ns.chim(M, -0.6, 0.3, r)
        ns.chim(M, 0.6, 0.3, r)
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.9))

    # 6 ── Doppelgiebelhaus (4 x 3) ──────────────────────────
    def th6(M):
        for i, sx in enumerate((-1, 1)):
            x0, x1 = (-1.7, -0.02) if sx < 0 else (0.02, 1.7)
            ns.house(M, x0, x1, -0.9, 0.8, eave=E2 + (0.1 if i else 0.0), axis='y', mid=True,
                     wins=[('s', x0 + 0.5, 'teal' if i else 'red', True), ('s', x1 - 0.5, 'mustard', False),
                           ('n', x0 + 0.8, 'red', False), (('e' if sx < 0 else 'w'), 0.0, 'teal', False),
                           (('w' if sx < 0 else 'e'), 0.0, 'red', True)],
                     wins_up=[('s', x0 + 0.5, 'red', True), ('s', x1 - 0.5, 'teal', False), ('n', x0 + 0.8, 'teal', True),
                              (('e' if sx < 0 else 'w'), 0.0, 'mustard', True), (('w' if sx < 0 else 'e'), 0.0, 'red', False)],
                     doors=[('s', (x0 + x1) / 2, DOOR[0], DOOR[1])] if i == 1 else [('n', (x0 + x1) / 2, DOOR[0], DOOR[1])])
        ns.chim(M, -0.9, 0.2, G + 2.5)
        to_entrance(M, 4, 3, 's', 2, (0.86, -0.98))

    # 7 ── Laubenhaus: arcade on the ground floor (4 x 3) ────
    def th7(M):
        r = ns.house(M, -1.7, 1.7, -0.5, 0.7, eave=E3 - 0.2, axis='x', mid=True, mid_through=True,
                     wins=[('n', -1.0, 'teal', False), ('n', 0.0, 'red', True), ('n', 1.0, 'mustard', False),
                           ('e', 0.1, 'teal', True), ('w', 0.1, 'red', False), ('s', -1.2, 'red', True), ('s', 1.2, 'teal', False)],
                     wins_up=[('s', -1.2, 'red', True), ('s', -0.4, 'teal', False), ('s', 0.4, 'mustard', True),
                              ('s', 1.2, 'teal', False), ('n', -0.5, 'teal', True), ('n', 0.5, 'red', False),
                              ('e', 0.1, 'red', True), ('w', 0.1, 'teal', False)],
                     doors=[('s', 0.0, DOOR[0], DOOR[1])])
        # the arcade: an open walk of posts under the upper floors, out in front
        for i in range(7):
            x = -1.65 + i * 0.55
            F.beam((x, -0.82, G), (x, -0.82, G + 0.75), 0.05, M['timber'])
        F.box(0, -0.66, G + 0.75, 3.5, 0.42, 0.06, M['timber'], bevel=0.005)
        F.box(0, -0.66, G + 0.81, 3.46, 0.4, 0.03, M['plaster'], bevel=0.004)
        ns.chim(M, -1.0, 0.3, r)
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.84))

    # 8 ── Haus mit Erkertürmchen und Treppengiebel (3 x 4) ──
    def th8(M):
        r = ns.house(M, -0.85, 0.85, -1.2, 1.2, eave=E2 + 0.2, axis='y', mid=True,
                     wins=[('s', -0.4, 'red', True), ('s', 0.4, 'teal', False), ('n', 0.0, 'red', False),
                           ('e', -0.7, 'teal', True), ('e', 0.7, 'mustard', False), ('w', -0.7, 'red', False),
                           ('w', 0.7, 'teal', True)],
                     wins_up=[('s', -0.4, 'teal', True), ('s', 0.4, 'red', False), ('n', 0.0, 'teal', True),
                              ('e', 0.0, 'red', True), ('w', 0.0, 'mustard', False)],
                     doors=[('s', 0.0, DOOR[0], DOOR[1])])
        oriel(M, 0.9, -1.2, G + 0.85, s=0.36, h=0.5, cone=0.55)
        oriel(M, -0.9, -1.2, G + 0.85, s=0.36, h=0.5, cone=0.55)
        for i in range(4):
            F.box(0, -1.22, G + 1.7 + i * 0.12, 1.5 - i * 0.35, 0.08, 0.12, M['stone_dk'], bevel=0.005)
        ns.chim(M, 0.4, 0.4, r)
        to_entrance(M, 3, 4, 's', 1, (0.0, -1.28))

    # 9 ── Vorderhaus + Hinterhaus + Garten (4 x 5) ──────────
    def th9(M):
        r = ns.house(M, -1.3, 1.3, -2.0, -0.6, eave=E2 + 0.1, axis='x', mid=True,
                     wins=[('s', -0.8, 'teal', True), ('s', 0.8, 'red', False), ('n', -0.8, 'red', False),
                           ('n', 0.8, 'teal', True), ('e', -1.3, 'mustard', False), ('w', -1.3, 'red', True)],
                     wins_up=[('s', -0.8, 'red', True), ('s', 0.0, 'teal', False), ('s', 0.8, 'mustard', True),
                              ('n', 0.0, 'teal', True), ('e', -1.3, 'red', False), ('w', -1.3, 'teal', True)],
                     doors=[('s', 0.0, DOOR[0], DOOR[1])])
        ns.house(M, -0.8, 0.8, 0.0, 2.2, eave=E1 + 0.4, axis='y', mid=False,
                 wins=[('s', -0.4, 'teal', False), ('s', 0.4, 'red', True), ('n', 0.0, 'teal', False),
                       ('e', 0.6, 'mustard', False), ('e', 1.5, 'red', True), ('w', 0.6, 'teal', True),
                       ('w', 1.5, 'mustard', False)])
        F.cobble_path(M, [(0.0, -0.55), (0.0, 0.0)], seed=4)
        well(M, 1.4, -0.1)
        ns.fence(M, [(-1.5, -0.3), (-1.5, 2.4), (1.5, 2.4), (1.5, -0.3)], h=0.2)
        ns.chim(M, 0.4, -1.3, r)
        to_entrance(M, 4, 5, 's', 2, (0.0, -2.07))

    # 10 ── Grosses Zunfthaus-Wohnhaus mit Dachreiter (4 x 4) ─
    def th10(M):
        r = ns.house(M, -1.5, 1.5, -1.0, 1.0, eave=E3 - 0.2, axis='x', mid=True, mid_through=True,
                     wins=[('s', -1.0, 'teal', True), ('s', -0.4, 'red', False), ('s', 1.0, 'teal', False),
                           ('n', -1.0, 'red', False), ('n', 0.0, 'teal', True), ('n', 1.0, 'mustard', False),
                           ('e', 0.0, 'red', True), ('w', 0.0, 'teal', False)],
                     wins_up=[('s', -1.0, 'red', True), ('s', -0.4, 'teal', False), ('s', 0.4, 'mustard', True),
                              ('s', 1.0, 'teal', False), ('n', -0.5, 'teal', True), ('n', 0.5, 'red', False),
                              ('e', 0.0, 'teal', False), ('w', 0.0, 'red', True)],
                     doors=[('s', 0.5, F.DIM['door_wide'][0], F.DIM['door_wide'][1])])
        jetty(M, -1.5, 1.5, -1.0, 1.0, G + 0.88)
        zt = r - 0.05
        F.box(0.0, 0.0, zt, 0.5, 0.5, 0.5, M['plaster'], bevel=0.008)
        for sx in (-1, 1):
            for sy in (-1, 1):
                F.beam((sx * 0.25, sy * 0.25, zt), (sx * 0.25, sy * 0.25, zt + 0.5), 0.04, M['timber'])
        F.rbox((0.0, -0.26, zt + 0.3), (0.14, 0.03, 0.2), (0, 0, 0), M['pane_glow'], bevel=0)
        F.cyl(0.0, 0.0, zt + 0.5, 0.36, 0.015, 0.6, M['roof'], seg=4, uv=True)
        ns.flag(M, 0.0, 0.0, zt + 1.1, 0.35)
        ns.chim(M, -1.0, 0.3, r)
        to_entrance(M, 4, 4, 's', 2, (0.5, -1.08))

    CONCEPTS['large_house_town1'] = [
        ('Dreigeschossiges Giebelhaus', th1, (3, 3)), ('Traufenhaus mit Gauben', th2, (4, 3)),
        ('Eckhaus mit Erker', th3, (4, 4)), ('Hofhaus mit Durchfahrt', th4, (4, 4)),
        ('Patrizierhaus, Stufengiebel', th5, (4, 3)), ('Doppelgiebelhaus', th6, (4, 3)),
        ('Laubenhaus', th7, (4, 3)), ('Erkertürmchen-Haus', th8, (3, 4)),
        ('Vorder- + Hinterhaus, Garten', th9, (4, 5)), ('Grosses Haus mit Dachreiter', th10, (4, 4)),
    ]
    SIZES['large_house_town1'] = (4, 4)
