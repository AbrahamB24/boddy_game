"""Era-I mock-ups, set A: Scout Post (2x2), Storehouse (4x3), Trade Center (4x3).
Ten concepts each; each has its own footprint, a window on every side, a straight path
to the entrance point. What the building does must read at a glance."""
import math

import era1_common as E
from era1_common import G, E1, E2, blk, to_entrance, flag, posts, rails, deck, stall, wagon, crane, barrels, ladder


def register(CONCEPTS, SIZES, ns):
    F, C, T = E.F, E.C, E.T
    DOOR = F.DIM['door']

    def wrap(fn):
        def run(M):
            E.extra_mats(M)
            fn(M)
        return run

    # ════════════════ SCOUT POST (2 x 2) ════════════════
    def sc1(M):      # Wachturm mit Plattform
        blk(M, -0.4, 0.4, -0.4, 0.4, G + 1.25, 'x', doors=[('s', 0.0, *DOOR)], two=True)
        deck(M, -0.56, 0.56, -0.56, 0.56, G + 1.12, 0.05)
        posts(M, -0.54, 0.54, -0.54, 0.54, G + 1.12, G + 1.42, 0.04)
        rails(M, -0.54, 0.54, -0.54, 0.54, G + 1.38)
        flag(M, 0.0, 0.0, G + 1.9, 0.3)
        to_entrance(M, 2, 2, 's', 1, (0.0, -0.42))
        E.yard_bits(M, 2, 2)

    def sc2(M):      # schlanker Sechseckturm mit Spitzdach und Fahne
        T.hex_tower(M, 0.0, 0.1, 0.42, G, 1.5, 1.0, flag=True, door=True, door_ang=-math.pi / 2)
        to_entrance(M, 2, 2, 's', 1, (0.0, -0.45))
        E.yard_bits(M, 2, 2)

    def sc3(M):      # Baumhaus-Plattform auf Stelzen mit Leiter
        F.map_tree(M, 0.5, 0.35, 'broadleaf')
        posts(M, -0.5, 0.5, -0.5, 0.5, G, G + 1.0, 0.07)
        for (a, b) in (((-0.5, -0.5), (0.5, -0.5)), ((-0.5, -0.5), (-0.5, 0.5))):
            F.beam((a[0], a[1], G + 0.4), (b[0], b[1], G + 0.8), 0.03, M['timber'])
        deck(M, -0.6, 0.6, -0.6, 0.6, G + 1.0, 0.06)
        C.hall(M, -0.4, 0.4, -0.4, 0.35, G + 1.5, axis='x', z_base=G + 1.06, plinth=False, doors=[],
               wins=[('s', 0.0, 'teal', True), ('w', 0.0, 'red', True), ('e', 0.0, 'mustard', True), ('n', 0.0, 'teal', True)])
        ladder(M, -0.25, -0.63, G, G + 1.03)
        to_entrance(M, 2, 2, 's', 1, (-0.25, -0.62))

    def sc4(M):      # Wachhaus mit Signalfeuer auf Steinpfeiler
        blk(M, -0.75, 0.2, -0.45, 0.35, E1, 'x', doors=[('s', -0.3, *DOOR)])
        E.stone_wall_block(M, 0.38, 0.72, -0.2, 0.14, 1.0)
        F.cyl(0.55, -0.03, G + 1.0, 0.26, 0.2, 0.1, M['iron'], seg=16)
        F.ellipsoid(0.55, -0.03, G + 1.22, 0.13, 0.13, 0.17, M['fire'])
        for k in range(6):
            a = k * math.pi / 3
            F.beam((0.55 + math.cos(a) * 0.24, -0.03 + math.sin(a) * 0.24, G + 1.08), (0.55 + math.cos(a) * 0.14, -0.03 + math.sin(a) * 0.14, G + 1.4), 0.02, M['iron'], bevel=0)
        to_entrance(M, 2, 2, 's', 0, (-0.3, -0.5))
        E.yard_bits(M, 2, 2)

    def sc5(M):      # Fernrohr-Turm (rund, Balkon, Messingfernrohr)
        ns.cone_tower(M, 0.0, 0.05, 0.4, 1.25, 0.65)
        F.cyl(0.0, 0.05, G + 1.1, 0.52, 0.52, 0.05, M['planks'], seg=20)
        for k in range(12):
            a = k * math.pi / 6
            F.beam((math.cos(a) * 0.5, 0.05 + math.sin(a) * 0.5, G + 1.15), (math.cos(a) * 0.5, 0.05 + math.sin(a) * 0.5, G + 1.3), 0.025, M['timber'])
        F.beam((0.3, -0.35, G + 1.2), (0.62, -0.62, G + 1.42), 0.05, M['gold2'])
        F.beam((0.3, -0.35, G + 1.2), (0.3, -0.35, G + 1.12), 0.03, M['timber'])
        to_entrance(M, 2, 2, 's', 1, (0.0, -0.35))
        C.hall(M, -0.12, 0.12, -0.5, -0.3, G + 0.4, axis='y', doors=[('s', 0.0, *DOOR)], wins=[], plinth=False)

    def sc6(M):      # runder Steinturm mit Zinnen
        F.cyl(0.0, 0.05, G, 0.46, 0.4, 1.4, M['stone'], seg=24)
        F.cyl(0.0, 0.05, G + 1.4, 0.5, 0.5, 0.08, M['stone_dk'], seg=24)
        for k in range(10):
            a = k * 2 * math.pi / 10
            F.box(math.cos(a) * 0.46, 0.05 + math.sin(a) * 0.46, G + 1.48, 0.1, 0.1, 0.12, M['stone'], bevel=0.004)
        F.rbox((0.0, -0.37, G + 0.2), (0.22, 0.06, 0.38), (0, 0, 0), M['planks'], bevel=0.004)
        for z, a in ((0.7, -0.6), (1.05, 0.7)):
            F.rbox((math.cos(a) * 0.42, 0.05 + math.sin(a) * 0.42 - 0.0, G + z), (0.06, 0.1, 0.2), (0, 0, a), M['pane_glow'], bevel=0)
        flag(M, 0.0, 0.05, G + 1.5, 0.45)
        to_entrance(M, 2, 2, 's', 1, (0.0, -0.4))
        E.yard_bits(M, 2, 2)

    def sc7(M):      # Hochsitz mit Dach + Wächterhütte am Fuss
        for (x, y) in ((-0.35, 0.0), (0.35, 0.0), (-0.35, 0.4), (0.35, 0.4)):
            F.beam((x * 1.5, y * 1.2 - 0.05, G), (x * 0.8, y * 0.8 + 0.05, G + 1.15), 0.05, M['timber'])
        deck(M, -0.34, 0.34, -0.1, 0.5, G + 0.85, 0.05)
        posts(M, -0.28, 0.28, -0.04, 0.44, G + 0.9, G + 1.25, 0.035)
        F.gable_roof(M, 0.0, 0.2, G + 1.25, 0.7, 0.8, 'x', M['roof'])
        rails(M, -0.3, 0.3, -0.06, 0.46, G + 1.08, 0.03)
        ladder(M, 0.15, -0.2, G, G + 0.88)
        blk(M, -0.9, -0.35, -0.7, -0.15, E1, 'x', doors=[('e', -0.45, *DOOR)])
        to_entrance(M, 2, 2, 's', 0, (-0.6, -0.72))

    def sc8(M):      # Signalmast mit Flaggen + Hütte
        F.beam((0.35, 0.25, G), (0.35, 0.25, G + 1.8), 0.06, M['timber'])
        F.beam((0.15, 0.25, G + 1.5), (0.55, 0.25, G + 1.5), 0.04, M['timber'])
        for i, mat in enumerate(('banner', 'cloth_red', 'cloth_blue')):
            flag(M, 0.17 + 0.18 * i, 0.25, G + 1.5, 0.0, 0.0) if False else None
        flag(M, 0.35, 0.25, G + 1.85, 0.25, 0.3, 'cloth_red')
        for i, mat in enumerate(('banner', 'cloth_blue')):
            with F.anim(f'sig_{i}', 'sway', pivot=(0.17 + 0.36 * i, 0.25, G + 1.5), amp=0.25, period=2.0 + i):
                F.rbox((0.17 + 0.36 * i, 0.25, G + 1.38), (0.012, 0.012, 0.2), (0, 0, 0), M[mat], bevel=0)
                F.rbox((0.17 + 0.36 * i, 0.25, G + 1.35), (0.14, 0.012, 0.16), (0, 0, 0), M[mat], bevel=0)
        for k in range(3):
            F.beam((0.35, 0.25, G + 0.4 * k), (0.35 + (-0.35 if k % 2 else 0.35), 0.0, G), 0.02, M['iron'], bevel=0)
        blk(M, -0.8, 0.0, -0.4, 0.4, E1, 'y', doors=[('s', -0.4, *DOOR)])
        E.barrels(M, [(0.6, -0.35), (0.72, -0.2)], 0.07, 0.16)
        to_entrance(M, 2, 2, 's', 0, (-0.4, -0.42))

    def sc9(M):      # Fachwerk-Wachturm mit Überhang
        T.wing(M, -0.52, 0.52, -0.52, 0.52, 'x', doors=[('s', 0.0, 0.24, 0.42)], tall=1.0, dormers=[])
        flag(M, 0.0, 0.0, G + 1.85, 0.3)
        to_entrance(M, 2, 2, 's', 1, (0.0, -0.45))
        E.yard_bits(M, 2, 2)

    def sc10(M):     # Leuchtturm-Wache: schlanker Achtkantturm mit Laterne
        F.cyl(0.0, 0.0, G, 0.36, 0.28, 1.3, M['stone'], seg=8)
        F.cyl(0.0, 0.0, G + 1.3, 0.4, 0.4, 0.05, M['timber'], seg=8)
        F.cyl(0.0, 0.0, G + 1.35, 0.22, 0.22, 0.26, M['pane_glow'], seg=8)
        for k in range(8):
            a = k * math.pi / 4
            F.beam((math.cos(a) * 0.22, math.sin(a) * 0.22, G + 1.35), (math.cos(a) * 0.22, math.sin(a) * 0.22, G + 1.6), 0.03, M['iron'], bevel=0)
        F.cyl(0.0, 0.0, G + 1.6, 0.3, 0.02, 0.32, M['roof'], seg=8, uv=True)
        F.rbox((0.0, -0.3, G + 0.17), (0.2, 0.05, 0.34), (0, 0, 0), M['planks'], bevel=0.004)
        for z in (0.65, 0.98):
            F.rbox((0.3 * math.cos(math.radians(-60)), 0.3 * math.sin(math.radians(-60)), G + z), (0.05, 0.08, 0.17), (0, 0, math.radians(-60)), M['pane_glow'], bevel=0)
        to_entrance(M, 2, 2, 's', 1, (0.0, -0.33))
        E.yard_bits(M, 2, 2)

    CONCEPTS['scout_post'] = [
        ('Wachturm mit Plattform', wrap(sc1)), ('Sechseckturm', wrap(sc2)), ('Baumhaus-Plattform', wrap(sc3)),
        ('Signalfeuer-Haus', wrap(sc4)), ('Fernrohr-Turm', wrap(sc5)), ('Steinturm mit Zinnen', wrap(sc6)),
        ('Hochsitz + Hütte', wrap(sc7)), ('Signalmast + Hütte', wrap(sc8)), ('Fachwerk-Wachturm', wrap(sc9)),
        ('Leuchtturm-Wache', wrap(sc10))]
    SIZES['scout_post'] = (2, 2)

    # ════════════════ STOREHOUSE (4 x 3) ════════════════
    def loading_door(M, face, fixed, a):
        """A wide double barn door with a hoist beam above."""
        F.rbox(F.P(face, fixed, a, G + 0.27, 0.02), F.D(face, 0.5, 0.04, 0.54), (0, 0, 0), M['timber'], bevel=0.004)
        F.rbox(F.P(face, fixed, a - 0.12, G + 0.26, 0.045), F.D(face, 0.22, 0.03, 0.5), (0, 0, 0), M['planks'], bevel=0.003)
        F.rbox(F.P(face, fixed, a + 0.12, G + 0.26, 0.045), F.D(face, 0.22, 0.03, 0.5), (0, 0, 0), M['planks'], bevel=0.003)
        for (p, q) in ((-0.2, 0.2), (0.2, -0.2)):
            F.beam(F.P(face, fixed, a + p, G + 0.04, 0.07), F.P(face, fixed, a + q, G + 0.5, 0.07), 0.02, M['iron'], bevel=0)

    def st1(M):      # Langes Lagerhaus mit Ladetür und Kran-Balken
        blk(M, -1.55, 1.55, -0.55, 0.55, E1 + 0.05, 'x', skip=[('s', 0.0, 0.4)])
        loading_door(M, 's', -0.55, 0.0)
        F.beam((0.0, -0.58, G + 0.74), (0.0, -0.92, G + 0.74), 0.045, M['timber'])
        F.beam((0.0, -0.58, G + 0.6), (0.0, -0.85, G + 0.74), 0.03, M['timber'])
        F.crate(M, 0.0, -0.9, 0.1, z=G + 0.45) if False else None
        E.barrels(M, [(-1.2, -0.75), (-1.05, -0.8), (-1.12, -0.62)])
        E.wagon(M, 1.15, -0.85)
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.9))

    def st2(M):      # Speicher mit Hubwinde im Giebel (Lastenaufzug)
        blk(M, -1.0, 1.0, -0.7, 0.7, E2, 'y', two=True, skip=[('s', 0.0, 0.5)], doors=[('s', -0.45, *DOOR)])
        F.rbox((0.4, -0.73, G + 1.0), (0.3, 0.04, 0.4), (0, 0, 0), M['planks'], bevel=0.004)
        F.beam((0.4, -0.73, G + 1.38), (0.4, -1.0, G + 1.38), 0.05, M['timber'])
        F.beam((0.4, -1.0, G + 1.38), (0.4, -1.0, G + 0.6), 0.012, M['iron'], bevel=0)
        F.crate(M, 0.4, -1.0, 0.12, z=G + 0.5)
        stall = None
        E.barrels(M, [(1.3, -0.4), (1.3, -0.1), (1.3, 0.2)], 0.1, 0.22)
        for i in range(3):
            F.sack(M, -1.35 + i * 0.12, -0.3, 1.0)
        to_entrance(M, 4, 3, 's', 1, (-0.45, -0.75))

    def st3(M):      # Zwei Lagerhäuser mit Dach-Verbindung (Torweg)
        blk(M, -1.8, -0.6, -0.65, 0.65, E1 + 0.1, 'y', doors=[('e', 0.0, *DOOR)])
        blk(M, 0.6, 1.8, -0.65, 0.65, E1 + 0.1, 'y', doors=[('w', 0.0, *DOOR)])
        F.gable_roof(M, 0.0, 0.0, G + 0.82, 1.5, 1.3, 'x', M['roof'], oh=0.05, oe=0.02)
        posts(M, -0.58, 0.58, -0.55, 0.55, G, G + 0.82, 0.07)
        for x in (-0.4, 0.4):
            E.barrels(M, [(x, 0.3)], 0.09, 0.2)
        E.wagon(M, 0.0, -0.1, 0.0)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.6))

    def st4(M):      # Speicher aus Stein mit Rampen-Zugang und Sackkarre
        E.stone_wall_block(M, -1.45, 1.45, -0.55, 0.55, 0.62)
        blk(M, -1.5, 1.5, -0.6, 0.6, E1 + 0.2, 'x', plinth=True, doors=[('s', -0.9, *DOOR)])
        F.box(0.9, -0.85, G, 0.9, 0.5, 0.1, M['planks'], bevel=0.004)      # loading ramp
        loading_door(M, 's', -0.6, 0.9)
        E.barrels(M, [(-0.2, -0.8), (-0.05, -0.8)])
        for i in range(4):
            F.sack(M, 0.7 + i * 0.1, -0.9, 1.0)
        to_entrance(M, 4, 3, 's', 0, (-0.9, -0.65))

    def st5(M):      # Kornspeicher auf Stelzen (Staddle barn)
        for x in (-1.2, -0.6, 0.0, 0.6, 1.2):
            for y in (-0.5, 0.5):
                F.cyl(x, y, G, 0.05, 0.04, 0.3, M['stone'], seg=8)
        deck(M, -1.4, 1.4, -0.65, 0.65, G + 0.3, 0.06)
        C.hall(M, -1.4, 1.4, -0.65, 0.65, G + 1.05, axis='x', z_base=G + 0.36, plinth=False, doors=[('s', 0.0, *DOOR)],
               wins=[('s', -0.7, 'teal', True), ('s', 0.7, 'teal', True), ('n', 0.0, 'red', True), ('e', 0.0, 'mustard', True), ('w', 0.0, 'red', True)])
        for i in range(4):
            F.beam((0.0 - 0.3 + i * 0.2, -0.78, G + 0.0), (0.0 - 0.3 + i * 0.2 + 0.0, -0.78, G + 0.0), 0.01, M['timber'])
        F.rbox((0.0, -0.85, G + 0.15), (0.34, 0.5, 0.03), (math.radians(35), 0, 0), M['planks'], bevel=0.003)   # steps up
        E.barrels(M, [(-1.1, -0.9), (1.1, -0.9)])
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.95))

    def st6(M):      # Lagerhaus mit Anbau-Schuppen und Holzstapel
        blk(M, -1.3, 0.7, -0.6, 0.6, E1 + 0.1, 'x', doors=[('s', -0.4, *DOOR)])
        F.box(1.12, 0.0, G, 0.7, 1.0, 0.5, M['plaster'], bevel=0.006)
        F.gable_roof(M, 1.12, 0.0, G + 0.5, 1.0, 0.85, 'y', M['roof'])
        for i in range(5):
            for j in range(3 - i // 2):
                F.beam((-1.6 + j * 0.0, 0.3 + i * 0.06 - 0.0, G + 0.05 + j * 0.06), (-1.6, 0.3 + i * 0.06, G + 0.05 + j * 0.06), 0.05, M['planks']) if False else None
        for j in range(4):
            for k in range(4 - j):
                F.rbox((-1.62 + 0.0, -0.3 + k * 0.1 + j * 0.05, G + 0.05 + j * 0.09), (0.12, 0.08, 0.08), (0, 0, 0), M['planks'], bevel=0.003)
        E.barrels(M, [(-0.9, -0.85), (-0.75, -0.8), (-0.82, -0.68)])
        to_entrance(M, 4, 3, 's', 1, (-0.4, -0.65))

    def st7(M):      # Handelslager mit Vordach-Ladehof
        blk(M, -1.5, 0.9, -0.2, 0.7, E1 + 0.1, 'x', doors=[('s', -0.9, *DOOR)])
        F.gable_roof(M, 0.9, -0.55, G + 0.56, 1.3, 0.8, 'x', M['roof'], oh=0.02, oe=0.0)
        posts(M, 0.35, 1.45, -0.9, -0.3, G, G + 0.55, 0.06)
        F.box(0.9, -0.6, G, 1.0, 0.5, 0.05, M['planks'], bevel=0.004)
        for i in range(4):
            F.crate(M, 0.55 + i * 0.22, -0.5, 0.12)
        crane(M, 1.65, -0.25, 0.9, 0.5, math.pi)
        to_entrance(M, 4, 3, 's', 1, (-0.9, -0.25))

    def st8(M):      # Speicherturm: hohes schmales Lagerhaus mit Seilwinde
        blk(M, -0.6, 0.6, -0.6, 0.6, E2 + 0.35, 'x', two=True, doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.3)])
        F.beam((0.0, -0.65, G + 1.6), (0.0, -1.0, G + 1.6), 0.05, M['timber'])
        F.beam((0.0, -0.65, G + 1.35), (0.0, -0.95, G + 1.6), 0.03, M['timber'])
        F.beam((0.0, -1.0, G + 1.6), (0.0, -1.0, G + 0.4), 0.012, M['iron'], bevel=0)
        F.crate(M, 0.0, -1.0, 0.12, z=G + 0.3)
        E.barrels(M, [(-1.3, -0.4), (-1.3, -0.15), (-1.45, -0.3)], 0.1, 0.22)
        E.wagon(M, 1.3, 0.0, math.pi / 2)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.6))

    def st9(M):      # Lager-Hof: Mauer, Tor, offener Schuppen
        C.plot_wall(M, 0.0, 0.0, 1.0) if False else None
        blk(M, -1.7, -0.3, 0.0, 1.2, E1, 'x', doors=[('s', -1.0, *DOOR)])
        F.gable_roof(M, 1.0, 0.6, G + 0.5, 1.4, 1.0, 'y', M['roof'])
        posts(M, 0.35, 1.65, 0.1, 1.1, G, G + 0.5, 0.06, mid_x=(1.0,))
        for i in range(4):
            F.sack(M, 0.6 + i * 0.25, 0.6, 1.0)
        C.fence_line(M, [(-1.8, -0.5), (1.8, -0.5)], h=0.2, step=0.07)
        E.wagon(M, 0.5, -0.3)
        to_entrance(M, 4, 3, 's', 2, (-1.0, -0.2))

    def st10(M):     # Warenhaus mit Vorbau und Hänge-Schild (Fass+Sack)
        blk(M, -1.4, 1.4, -0.5, 0.65, E2 - 0.15, 'x', two=True, doors=[('s', -0.6, *DOOR)], skip=[('s', 0.5, 0.45)])
        E.stall(M, 0.5, -0.78, 0.8, 0.35, 'sack', 'cloth_blue')
        E.barrels(M, [(1.2, -0.75), (1.35, -0.7)], 0.09, 0.2)
        F.hanging_sign(M, 's', -0.5, -0.9, G + 0.62, lambda c, s: F.ellipsoid(c.x, c.y - 0.02, c.z, s * 0.25, 0.01, s * 0.3, M['gold2']))
        to_entrance(M, 4, 3, 's', 1, (-0.6, -0.55))

    CONCEPTS['storehouse'] = [
        ('Langes Lagerhaus + Kranbalken', wrap(st1)), ('Speicher mit Lastenaufzug', wrap(st2)),
        ('Zwei Häuser, Torweg', wrap(st3)), ('Steinspeicher mit Rampe', wrap(st4)),
        ('Kornspeicher auf Stelzen', wrap(st5)), ('Lagerhaus + Anbau + Holz', wrap(st6)),
        ('Ladehof mit Kran', wrap(st7)), ('Speicherturm', wrap(st8)),
        ('Lagerhof mit Schuppen', wrap(st9)), ('Warenhaus mit Stand', wrap(st10))]
    SIZES['storehouse'] = (4, 3)
