"""Era-I mock-ups, set C: Gold Vault (4x4), Builder Camp (5x5), Combat School (5x4),
Caravanserai (4x3)."""
import math

import era1_common as E
from era1_common import G, E1, E2, blk, to_entrance, flag, posts, rails, deck, stall, barrels


def register(CONCEPTS, SIZES, ns):
    F, C, T = E.F, E.C, E.T
    DOOR = F.DIM['door']

    def wrap(fn):
        def run(M):
            E.extra_mats(M)
            fn(M)
        return run

    def coin(M, x, y, z, r=0.1):
        F.ellipsoid(x, y, z, r, 0.018, r, M['gold2'], seg=20, rings=8)

    def gold_pile(M, x, y, s=1.0):
        for dx, dy, r in ((0, 0, 0.1), (0.09, 0.03, 0.07), (-0.08, 0.04, 0.07), (0.02, -0.07, 0.06), (0.0, 0.01, 0.07)):
            F.ellipsoid(x + dx * s, y + dy * s, G + (0.0 if r > 0.07 else 0.07) * s, r * s, r * s, r * 0.7 * s, M['gold2'], seg=10, rings=6)

    def chest(M, x, y, s=1.0, rot=0.0):
        F.rbox((x, y, G + 0.05 * s), (0.2 * s, 0.12 * s, 0.1 * s), (0, 0, rot), M['planks'], bevel=0.004)
        F.rbox((x, y, G + 0.12 * s), (0.2 * s, 0.12 * s, 0.05 * s), (0, 0, rot), M['timber'], bevel=0.01)
        F.rbox((x, y, G + 0.07 * s), (0.04 * s, 0.125 * s, 0.14 * s), (0, 0, rot), M['gold2'], bevel=0.002)

    def iron_door(M, face, fixed, a, w=0.32, h=0.5):
        F.rbox(F.P(face, fixed, a, G + h / 2, 0.02), F.D(face, w + 0.1, 0.06, h + 0.06), (0, 0, 0), M['stone_dk'], bevel=0.005)
        F.rbox(F.P(face, fixed, a, G + h / 2, 0.05), F.D(face, w, 0.04, h), (0, 0, 0), M['iron'], bevel=0.004)
        for z in (0.2, 0.5, 0.8):
            F.rbox(F.P(face, fixed, a, G + h * z, 0.075), F.D(face, w, 0.02, 0.04), (0, 0, 0), M['steel'], bevel=0.002)
        F.rbox(F.P(face, fixed, a, G + h / 2, 0.075), F.D(face, 0.04, 0.02, h), (0, 0, 0), M['steel'], bevel=0.002)
        F.ellipsoid(*tuple(F.P(face, fixed, a + w * 0.3, G + h * 0.45, 0.09)), 0.025, 0.02, 0.025, M['gold2'], seg=8, rings=6)

    def bars(M, face, fixed, a, z, w=0.16, h=0.2):
        F.rbox(F.P(face, fixed, a, z, 0.02), F.D(face, w + 0.05, 0.04, h + 0.05), (0, 0, 0), M['stone_dk'], bevel=0.003)
        F.rbox(F.P(face, fixed, a, z, 0.03), F.D(face, w, 0.02, h), (0, 0, 0), M['pane_glow'], bevel=0)
        for dx in (-w / 3, 0.0, w / 3):
            F.rbox(F.P(face, fixed, a + dx, z, 0.045), F.D(face, 0.02, 0.02, h), (0, 0, 0), M['iron'], bevel=0)

    def stone_box(M, x0, x1, y0, y1, h, roof=True, doors=True):
        """A windowless stone block with iron door (south), barred slits and a flat parapet."""
        F.box((x0 + x1) / 2, (y0 + y1) / 2, G, x1 - x0 + 0.06, y1 - y0 + 0.06, 0.08, M['stone_dk'], bevel=0.006)
        F.box((x0 + x1) / 2, (y0 + y1) / 2, G + 0.08, x1 - x0, y1 - y0, h - 0.08, M['stone'], bevel=0.01)
        for f, fx, a0, a1 in (('s', y0, x0, x1), ('n', y1, x0, x1), ('e', x1, y0, y1), ('w', x0, y0, y1)):
            n = max(1, int((a1 - a0) / 0.8))
            for i in range(n):
                a = a0 + (a1 - a0) * (i + 0.5) / n
                if doors and f == 's' and abs(a - (x0 + x1) / 2) < 0.3:
                    continue
                bars(M, f, fx, a, G + h * 0.55, 0.12, 0.2)
        if doors:
            iron_door(M, 's', y0, (x0 + x1) / 2)

    def horse(M, x, y, rot=0.0, mat='planks'):
        c, s = math.cos(rot), math.sin(rot)
        def at(dx, dy=0.0):
            return (x + c * dx - s * dy, y + s * dx + c * dy)
        F.ellipsoid(x, y, G + 0.13, 0.12, 0.055, 0.06, M[mat])
        for dx, dy in ((-0.08, -0.03), (-0.08, 0.03), (0.08, -0.03), (0.08, 0.03)):
            p = at(dx, dy)
            F.beam((p[0], p[1], G), (p[0], p[1], G + 0.12), 0.02, M[mat], bevel=0.001)
        p = at(0.14)
        F.beam((p[0], p[1], G + 0.15), (at(0.2)[0], at(0.2)[1], G + 0.26), 0.035, M[mat], bevel=0.002)
        q = at(0.23)
        F.ellipsoid(q[0], q[1], G + 0.26, 0.04, 0.025, 0.025, M[mat])

    def swords(M, face, fixed, a, z, s=1.0):
        for sg in (-1, 1):
            F.beam(F.P(face, fixed, a - sg * 0.1 * s, z - 0.1 * s, 0.03), F.P(face, fixed, a + sg * 0.1 * s, z + 0.1 * s, 0.03), 0.02 * s, M['steel'], bevel=0.001)
            F.beam(F.P(face, fixed, a + sg * 0.05 * s, z + 0.05 * s, 0.03), F.P(face, fixed, a + sg * 0.05 * s + sg * 0.0, z + 0.05 * s, 0.03), 0.01, M['gold2'], bevel=0.001)

    def target(M, x, y, rot=0.0, r=0.13):
        F.beam((x - 0.05, y, G), (x - 0.02, y, G + r * 1.6), 0.025, M['timber'])
        F.beam((x + 0.05, y, G), (x + 0.02, y, G + r * 1.6), 0.025, M['timber'])
        for i, (rr, m) in enumerate(((r, 'canvas'), (r * 0.7, 'cloth_red'), (r * 0.4, 'canvas'), (r * 0.15, 'cloth_red'))):
            F.ellipsoid(x, y - 0.02 - 0.004 * i, G + r * 1.5, rr, 0.012, rr, M[m], seg=16, rings=6)

    # ════════════════ GOLD VAULT (4 x 4) ════════════════
    def gv1(M):      # Stein-Bunker mit Eisentür und Münzschild
        stone_box(M, -1.3, 1.3, -1.0, 1.0, 0.95)
        E.crenels(M, -1.3, 1.3, -1.0, 1.0, G + 0.95, 0.26, 0.09)
        coin(M, 0.0, -1.04, G + 0.78, 0.14)
        flag(M, 1.0, 0.7, G + 1.04, 0.4)
        to_entrance(M, 4, 4, 's', 1, (0.0, -1.05))

    def gv2(M):      # Bergfried-Tresor: hoher Steinturm mit Goldglanz im Fenster
        stone_box(M, -0.7, 0.7, -0.7, 0.7, 1.45)
        E.crenels(M, -0.7, 0.7, -0.7, 0.7, G + 1.45, 0.3, 0.1)
        F.rbox((0.0, -0.73, G + 1.0), (0.2, 0.05, 0.3), (0, 0, 0), M['pane_glow'], bevel=0)
        flag(M, 0.0, 0.0, G + 1.55, 0.45)
        gold_pile(M, -1.3, -0.8)
        chest(M, 1.2, -0.7, 1.2, 0.3)
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.75))

    def gv3(M):      # Bank mit Säulenvorbau und Giebel
        r = blk(M, -1.4, 1.4, -0.2, 1.1, E2 - 0.2, 'x', two=True, doors=[], skip=[('s', 0.0, 0.5)], plinth=True)
        for x in (-0.55, -0.18, 0.18, 0.55):
            F.cyl(x, -0.55, G, 0.06, 0.06, 0.95, M['plaster'], seg=12)
        F.box(0.0, -0.55, G + 0.95, 1.4, 0.4, 0.08, M['stone'], bevel=0.006)
        F.gable_roof(M, 0.0, -0.45, G + 1.03, 1.4, 0.6, 'x', M['roof'], oh=0.02, oe=0.05)
        iron_door(M, 's', -0.2, 0.0)
        coin(M, 0.0, -0.78, G + 1.25, 0.12)
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.78))

    def gv4(M):      # Hügeltresor: Eisentür im Steinbogen, Truhen und Wache
        F.ellipsoid(0.0, 0.3, G, 1.7, 1.2, 1.0, M['stone_dk'], seg=32, rings=14)
        F.ellipsoid(0.0, 0.25, G, 1.65, 1.15, 0.95, M['stone'], seg=32, rings=14)
        for x in (-0.4, 0.4):
            F.box(x, -0.85, G, 0.14, 0.2, 0.6, M['stone'], bevel=0.008)
        F.box(0.0, -0.85, G + 0.6, 1.0, 0.2, 0.12, M['stone'], bevel=0.008)
        iron_door(M, 's', -0.8, 0.0, 0.6, 0.55)
        chest(M, -1.2, -0.9, 1.3, 0.3)
        chest(M, 1.1, -0.9, 1.1, -0.2)
        E.flag(M, 1.4, -0.6, G, 0.6)
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.95))

    def gv5(M):      # Rundturm mit goldener Kuppel
        F.cyl(0.0, 0.0, G, 0.95, 0.9, 1.1, M['stone'], seg=28)
        F.cyl(0.0, 0.0, G, 0.98, 0.98, 0.1, M['stone_dk'], seg=28)
        F.ellipsoid(0.0, 0.0, G + 1.1, 1.0, 1.0, 0.7, M['gold2'], seg=28, rings=14)
        for k in range(6):
            a = k * math.pi / 3 + 0.3
            bars(M, 's' if False else 's', -0.9, math.cos(a) * 0.5, G + 0.65, 0.12, 0.2) if False else None
            F.rbox((math.cos(a) * 0.93, math.sin(a) * 0.93, G + 0.6), (0.06, 0.12, 0.22), (0, 0, a), M['pane_glow'], bevel=0)
        iron_door(M, 's', -0.9, 0.0, 0.34, 0.52)
        F.ellipsoid(0.0, 0.0, G + 1.82, 0.05, 0.05, 0.1, M['gold2'])
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.95))

    def gv6(M):      # Torburg-Tresor: zwei Türme + Fallgitter
        stone_box(M, -1.4, -0.5, -0.7, 0.7, 1.2, doors=False)
        stone_box(M, 0.5, 1.4, -0.7, 0.7, 1.2, doors=False)
        F.box(0.0, 0.0, G + 0.9, 1.0, 1.4, 0.3, M['stone'], bevel=0.01)
        for x in (-0.4, -0.2, 0.0, 0.2, 0.4):
            F.beam((x, -0.68, G), (x, -0.68, G + 0.9), 0.03, M['iron'], bevel=0)
        for z in (0.2, 0.45, 0.7):
            F.beam((-0.45, -0.68, G + z), (0.45, -0.68, G + z), 0.03, M['iron'], bevel=0)
        E.crenels(M, -1.4, -0.5, -0.7, 0.7, G + 1.2, 0.25, 0.09)
        E.crenels(M, 0.5, 1.4, -0.7, 0.7, G + 1.2, 0.25, 0.09)
        coin(M, 0.0, -0.7, G + 1.05, 0.12)
        gold_pile(M, 0.0, 0.2, 1.4)
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.75))

    def gv7(M):      # Schatzhaus mit riesiger Truhe auf dem Dach
        stone_box(M, -1.1, 1.1, -0.8, 0.8, 0.8)
        F.gable_roof(M, 0.0, 0.0, G + 0.8, 2.3, 1.7, 'x', M['slate'] if 'slate' in M else M['roof'], oh=0.05, oe=0.08, pitch=30)
        chest(M, 0.0, 0.0, 3.5, 0.0) if False else None
        F.rbox((0.0, 0.0, G + 1.2), (0.55, 0.36, 0.28), (0, 0, 0), M['planks'], bevel=0.01)
        F.rbox((0.0, 0.0, G + 1.4), (0.55, 0.36, 0.14), (0, 0, 0), M['timber'], bevel=0.04)
        F.rbox((0.0, -0.19, G + 1.28), (0.1, 0.03, 0.3), (0, 0, 0), M['gold2'], bevel=0.002)
        coin(M, 0.0, -0.86, G + 0.6, 0.1)
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.85))

    def gv8(M):      # Ummauerter Hof mit Eisentor und kleinem Tresorhaus
        C.fence_line(M, [(-1.8, -1.6), (1.8, -1.6), (1.8, 1.7), (-1.8, 1.7), (-1.8, -1.6)], h=0.3, step=0.1) if False else None
        for (a, b) in (((-1.8, -1.6), (-0.3, -1.6)), ((0.3, -1.6), (1.8, -1.6)), ((1.8, -1.6), (1.8, 1.7)), ((1.8, 1.7), (-1.8, 1.7)), ((-1.8, 1.7), (-1.8, -1.6))):
            F.box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, G, abs(b[0] - a[0]) + 0.14, abs(b[1] - a[1]) + 0.14, 0.4, M['stone'], bevel=0.008)
        for x in (-0.3, 0.3):
            F.box(x, -1.6, G, 0.18, 0.18, 0.6, M['stone_dk'], bevel=0.008)
        for x in (-0.18, 0.0, 0.18):
            F.beam((x, -1.6, G), (x, -1.6, G + 0.4), 0.02, M['iron'], bevel=0)
        stone_box(M, -0.8, 0.8, -0.2, 1.1, 0.75)
        F.gable_roof(M, 0.0, 0.45, G + 0.75, 1.7, 1.4, 'x', M['roof'], oh=0.05, oe=0.08)
        coin(M, 0.0, -0.24, G + 0.62, 0.09)
        to_entrance(M, 4, 4, 's', 1, (0.0, -1.62))
        F.cobble_path(M, [(0.0, -1.6), (0.0, -0.25)], seed=8)

    def gv9(M):      # Steinsockel mit vergittertem EG, Fachwerk-Kontor darüber
        T.wing(M, -1.3, 1.3, -0.9, 0.9, 'x', doors=[('s', 0.0, 0.3, 0.46)], tall=1.2, dormers=[(-0.7, 's'), (0.7, 's')], stone_skip=[('s', 0.0, 0.3)])
        coin(M, 0.9, -1.0, G + 0.5, 0.09)
        gold_pile(M, 1.55, -0.5, 0.8)
        to_entrance(M, 4, 4, 's', 1, (0.0, -1.0))

    def gv10(M):     # Drachenhort-Tresor: Felsmund, Goldhaufen, Eisentor
        F.ellipsoid(0.0, 0.5, G, 1.8, 1.3, 1.1, M['stone_dk'], seg=30, rings=14)
        F.ellipsoid(-0.9, 0.4, G, 0.8, 0.7, 1.3, M['stone'], seg=20, rings=12)
        F.ellipsoid(1.0, 0.6, G, 0.7, 0.6, 0.9, M['stone'], seg=20, rings=12)
        for x in (-0.5, 0.5):
            F.box(x, -0.7, G, 0.16, 0.2, 0.7, M['stone'], bevel=0.01)
        F.box(0.0, -0.7, G + 0.7, 1.16, 0.2, 0.14, M['stone'], bevel=0.01)
        for x in (-0.36, -0.18, 0.0, 0.18, 0.36):
            F.beam((x, -0.72, G), (x, -0.72, G + 0.68), 0.04, M['iron'], bevel=0)
        F.rbox((0.0, -0.6, G + 0.35), (0.7, 0.2, 0.7), (0, 0, 0), M['pane_glow'], bevel=0.02)
        gold_pile(M, -0.3, -0.95, 1.6)
        gold_pile(M, 0.5, -1.0, 1.2)
        chest(M, 1.3, -0.9, 1.3, -0.3)
        to_entrance(M, 4, 4, 's', 1, (0.0, -1.2))

    CONCEPTS['gold_vault'] = [
        ('Stein-Bunker', wrap(gv1)), ('Bergfried-Tresor', wrap(gv2)), ('Bank mit Säulen', wrap(gv3)),
        ('Hügeltresor', wrap(gv4)), ('Rundturm, Goldkuppel', wrap(gv5)), ('Torburg-Tresor', wrap(gv6)),
        ('Schatzhaus, Riesentruhe', wrap(gv7)), ('Mauerhof mit Tor', wrap(gv8)),
        ('Steinsockel + Fachwerk-Kontor', wrap(gv9)), ('Drachenhort', wrap(gv10))]
    SIZES['gold_vault'] = (4, 4)

    # ════════════════ BUILDER CAMP (5 x 5) ════════════════
    def planks_stack(M, x, y, rot=0.0, n=4):
        for j in range(n):
            F.rbox((x, y, G + 0.025 + j * 0.05), (0.5, 0.2, 0.045), (0, 0, rot), M['planks'], bevel=0.003)

    def block_stack(M, x, y, n=3, mat='stone'):
        for j in range(n):
            for i in range(n - j):
                F.box(x + (i - (n - j - 1) / 2) * 0.2, y, G + j * 0.13, 0.19, 0.19, 0.12, M[mat], bevel=0.008)

    def wheelbarrow(M, x, y, rot=0.0):
        F.rbox((x, y, G + 0.07), (0.2, 0.12, 0.05), (0, 0, rot), M['planks'], bevel=0.004)
        F.ellipsoid(x + math.cos(rot) * 0.12, y + math.sin(rot) * 0.12, G + 0.05, 0.05, 0.015, 0.05, M['timber'])

    def bc1(M):      # Baustelle: unfertiger Fachwerk-Rohbau im Gerüst + Kran
        T.wing(M, -0.8, 0.8, -0.2, 1.4, 'x', tall=1.0, dormers=[], skip=[]) if False else None
        posts(M, -1.0, 1.0, -0.2, 1.2, G, G + 0.9, 0.07, mid_x=(0.0,))
        rails(M, -1.0, 1.0, -0.2, 1.2, G + 0.9, 0.06)
        rails(M, -1.0, 1.0, -0.2, 1.2, G + 0.45, 0.05)
        E.scaffold(M, -1.2, 1.2, -0.4, 1.4, G, G + 1.2, 2)
        E.crane(M, 1.8, 1.0, 1.4, 0.9, math.pi)
        planks_stack(M, -1.8, -0.5)
        block_stack(M, 1.3, -1.5, 3)
        E.tent(M, -1.6, 1.6, 0.6, 0.4, 'canvas', 'y')
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.45))

    def bc2(M):      # Werkhalle mit Holzstapeln und Sägebock
        blk(M, -1.6, 0.6, -0.1, 1.5, E1 + 0.2, 'x', doors=[('s', -0.5, *DOOR)])
        planks_stack(M, 1.5, 0.2, 0.0, 6)
        planks_stack(M, 1.5, 0.5, 0.0, 5)
        F.beam((-1.0, -0.6, G + 0.15), (-0.3, -0.6, G + 0.15), 0.04, M['timber'])
        for x in (-1.0, -0.3):
            F.beam((x, -0.6, G), (x, -0.6, G + 0.2), 0.04, M['timber'])
        F.rbox((-0.65, -0.6, G + 0.2), (0.7, 0.1, 0.05), (0, 0, 0), M['planks'], bevel=0.003)
        wheelbarrow(M, 0.9, -0.5)
        E.barrels(M, [(-1.9, -0.3)])
        to_entrance(M, 5, 5, 's', 2, (-0.5, -0.12))

    def bc3(M):      # Zeltlager mit Steinmetz-Block und Kran
        E.tent(M, -1.7, -0.3, 0.6, 0.4, 'canvas', 'x')
        E.tent(M, -1.7, 0.6, 0.6, 0.4, 'cloth_red', 'x')
        E.tent(M, 1.7, 0.2, 0.6, 0.4, 'canvas', 'x')
        F.box(0.2, 0.3, G, 0.6, 0.5, 0.35, M['stone'], bevel=0.015)
        F.rbox((0.0, 0.2, G + 0.38), (0.05, 0.05, 0.12), (0, math.radians(20), 0), M['timber'], bevel=0.003)
        block_stack(M, 1.0, -1.2, 3)
        block_stack(M, -0.6, -1.4, 2)
        E.crane(M, 0.2, 1.4, 1.2, 0.8, -math.pi / 2)
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.55))

    def bc4(M):      # Ziegelbrennerei: Ofen mit Rauch + Ziegelstapel
        F.box(0.0, 0.5, G, 0.9, 0.8, 0.5, M['brick'] if 'brick' in M else M['stone_dk'], bevel=0.02)
        F.cyl(0.0, 0.5, G + 0.5, 0.3, 0.2, 0.5, M['stone_dk'], seg=14)
        F.rbox((0.0, 0.08, G + 0.2), (0.3, 0.06, 0.3), (0, 0, 0), M['fire'], bevel=0.02)
        for i in range(3):
            F.ellipsoid(0.0, 0.5, G + 1.15 + 0.17 * i, 0.1 + 0.03 * i, 0.1 + 0.03 * i, 0.07, M['plaster'])
        blk(M, -1.9, -0.9, 0.0, 1.2, E1, 'y', doors=[('e', 0.6, *DOOR)])
        block_stack(M, 1.3, 0.3, 3, 'stone_dk')
        block_stack(M, 1.5, -0.5, 2, 'stone_dk')
        wheelbarrow(M, 0.7, -0.6)
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.3))

    def bc5(M):      # Tretradkran-Turm mit Steinblöcken
        blk(M, -0.7, 0.7, 0.0, 1.2, E2 - 0.15, 'x', two=True, doors=[('s', 0.0, *DOOR)])
        F.cyl(1.2, 0.6, G + 0.3, 0.42, 0.42, 0.06, M['timber'], seg=20)
        for k in range(8):
            a = k * math.pi / 4
            F.beam((1.2, 0.6, G + 0.33), (1.2 + math.cos(a) * 0.42, 0.6 + math.sin(a) * 0.42, G + 0.33), 0.03, M['timber'])
        F.beam((1.2, 0.6, G), (1.2, 0.6, G + 0.9), 0.05, M['timber'])
        F.beam((1.2, 0.6, G + 0.9), (0.4, 0.6, G + 1.2), 0.04, M['timber'])
        block_stack(M, -1.4, -0.5, 3)
        block_stack(M, 1.5, -0.8, 2)
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.05))

    def bc6(M):      # Sägegrube: grosser Schuppen auf Pfosten + Stämme
        posts(M, -1.5, 1.5, -0.2, 1.2, G, G + 0.7, 0.08, mid_x=(0.0,))
        F.gable_roof(M, 0.0, 0.5, G + 0.7, 3.2, 1.8, 'x', M['roof'], oh=0.06, oe=0.1)
        for i in range(5):
            F.cyl(-1.4 + i * 0.0, -0.6 - i * 0.0, G, 0.0, 0.0, 0.0, M['timber']) if False else None
        for j in range(3):
            for i in range(4 - j):
                F.rbox((1.0 + (i - (3 - j) / 2) * 0.17, -0.8, G + 0.06 + j * 0.13), (0.1, 0.9, 0.12), (0, 0, 0), M['timber'], bevel=0.03)
        planks_stack(M, -0.7, 0.4)
        planks_stack(M, 0.7, 0.6, 1.57)
        F.rbox((0.0, 0.4, G + 0.2), (1.4, 0.16, 0.12), (0, 0, 0), M['timber'], bevel=0.003)
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.3))

    def bc7(M):      # Bauhütte: Pavillon mit Plantisch + Gerüste
        posts(M, -1.1, 1.1, 0.0, 1.4, G, G + 0.7, 0.07)
        F.gable_roof(M, 0.0, 0.7, G + 0.7, 2.4, 1.7, 'x', M['roof'], oh=0.05, oe=0.1)
        F.box(0.0, 0.7, G, 1.4, 0.6, 0.3, M['planks'], bevel=0.005)
        F.rbox((0.0, 0.7, G + 0.32), (0.7, 0.4, 0.015), (0, 0, 0), M['canvas'], bevel=0.002)
        E.scaffold(M, -1.8, -1.3, -0.9, 0.0, G, G + 0.9, 2)
        block_stack(M, 1.8, -0.4, 3)
        planks_stack(M, 1.6, 1.2)
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.05))

    def bc8(M):      # Halb gebauter Turm im Gerüst
        F.cyl(0.0, 0.6, G, 0.55, 0.5, 1.0, M['stone'], seg=16)
        F.cyl(0.0, 0.6, G + 1.0, 0.5, 0.5, 0.0001, M['stone']) if False else None
        for k in range(10):
            a = k * math.pi / 5
            F.box(math.cos(a) * 0.5, 0.6 + math.sin(a) * 0.5, G + 1.0, 0.12, 0.12, 0.1 if k % 2 == 0 else 0.0001, M['stone'], bevel=0.003)
        E.scaffold(M, -0.85, 0.85, -0.25, 1.45, G, G + 1.3, 3)
        block_stack(M, 1.5, -0.6, 3)
        E.crane(M, -1.6, 0.6, 1.5, 1.0, 0.0)
        E.tent(M, 1.7, 1.2, 0.6, 0.4, 'canvas', 'y')
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.3))

    def bc9(M):      # Zunfthaus mit Hammer-Kelle-Schild + Wagen mit Ladung
        blk(M, -1.2, 1.2, 0.1, 1.5, E2 - 0.15, 'x', two=True, doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.4)])
        F.hanging_sign(M, 's', 0.1, 0.7, G + 0.62, lambda c, s: (F.beam((c.x - 0.1, c.y - 0.02, c.z - 0.1), (c.x + 0.1, c.y - 0.02, c.z + 0.1), 0.03, M['steel'], bevel=0.001),
                                                                   F.beam((c.x - 0.1, c.y - 0.02, c.z + 0.1), (c.x + 0.1, c.y - 0.02, c.z - 0.1), 0.03, M['timber'], bevel=0.001)))
        E.wagon(M, -0.9, -0.7)
        planks_stack(M, 1.7, -0.3)
        block_stack(M, 1.5, -1.2, 2)
        to_entrance(M, 5, 5, 's', 2, (0.0, 0.08))

    def bc10(M):     # Zimmerei: Halle + grosser A-Rahmen mit Seil und Stammhaufen
        blk(M, -1.6, 0.3, 0.0, 1.5, E1 + 0.25, 'x', doors=[('s', -0.6, *DOOR)])
        for s in (-1, 1):
            F.beam((1.2 + s * 0.4, 0.6, G), (1.2, 0.6, G + 1.4), 0.07, M['timber'])
            F.beam((1.2, 0.6 + s * 0.4, G), (1.2, 0.6, G + 1.4), 0.07, M['timber']) if False else None
        F.beam((1.2, 0.6, G + 1.4), (1.2, 0.6, G + 0.5), 0.012, M['iron'], bevel=0)
        F.rbox((1.2, 0.6, G + 0.45), (0.5, 0.08, 0.08), (0, 0, 0), M['timber'], bevel=0.03)
        for j in range(3):
            for i in range(4 - j):
                F.rbox((-0.3 + (i - (3 - j) / 2) * 0.17, -0.8, G + 0.06 + j * 0.13), (0.1, 0.9, 0.12), (0, 0, 0), M['timber'], bevel=0.03)
        planks_stack(M, 1.5, -0.7)
        to_entrance(M, 5, 5, 's', 2, (-0.6, -0.05))

    CONCEPTS['builder_camp'] = [
        ('Baustelle im Gerüst', wrap(bc1)), ('Werkhalle + Holzstapel', wrap(bc2)), ('Zeltlager + Steinmetz', wrap(bc3)),
        ('Ziegelbrennerei', wrap(bc4)), ('Tretradkran-Turm', wrap(bc5)), ('Sägegrube', wrap(bc6)),
        ('Bauhütte mit Plantisch', wrap(bc7)), ('Halber Turm im Gerüst', wrap(bc8)),
        ('Zunfthaus der Baumeister', wrap(bc9)), ('Zimmerei mit A-Rahmen', wrap(bc10))]
    SIZES['builder_camp'] = (5, 5)

    # ════════════════ COMBAT SCHOOL (5 x 4) ════════════════
    def cs1(M):      # Halle + Hof: Puppen, Waffenständer, Schiessstand
        blk(M, -1.9, 0.0, 0.0, 1.6, E1 + 0.2, 'x', doors=[('s', -1.0, *DOOR)])
        swords(M, 's', 0.0, -1.0, G + 0.62, 1.2)
        for x in (0.6, 1.2, 1.8):
            E.dummy(M, x, 0.6)
        E.rack(M, 1.2, 1.4, 0.0)
        target(M, 1.0, -0.7)
        target(M, 1.8, -0.7)
        to_entrance(M, 5, 4, 's', 2, (-1.0, -0.05))

    def cs2(M):      # Arena: Sandring mit Zaun + Halle
        F.cyl(0.9, 0.2, G, 1.15, 1.15, 0.025, M['sand'], seg=28)
        for k in range(24):
            a = k * math.pi / 12
            F.beam((0.9 + math.cos(a) * 1.15, 0.2 + math.sin(a) * 1.15, G), (0.9 + math.cos(a) * 1.15, 0.2 + math.sin(a) * 1.15, G + 0.2), 0.04, M['timber'])
        for z in (0.08, 0.17):
            for k in range(24):
                a, b = k * math.pi / 12, (k + 1) * math.pi / 12
                F.beam((0.9 + math.cos(a) * 1.15, 0.2 + math.sin(a) * 1.15, G + z), (0.9 + math.cos(b) * 1.15, 0.2 + math.sin(b) * 1.15, G + z), 0.025, M['timber'])
        blk(M, -2.2, -0.7, -0.3, 1.1, E1 + 0.2, 'y', doors=[('s', -1.5, *DOOR)])
        E.dummy(M, 0.6, 0.2)
        E.dummy(M, 1.2, 0.5)
        swords(M, 's', -0.3, -1.5, G + 0.62, 1.2)
        to_entrance(M, 5, 4, 's', 1, (-1.5, -0.35))

    def cs3(M):      # Kasernen-Schule mit Eckturm und Bannern
        blk(M, -2.0, 1.6, -0.2, 1.2, E2 - 0.2, 'x', two=True, doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.4)])
        T.hex_tower(M, 1.6, -0.2, 0.38, G, 1.3, 1.0, flag=True)
        swords(M, 's', -0.2, 0.0, G + 0.9, 1.4)
        E.shield(M, 's', -0.2, -1.1, G + 0.62)
        E.shield(M, 's', -0.2, 1.1, G + 0.62, 'cloth_blue')
        E.dummy(M, -1.4, -0.7)
        E.rack(M, -0.5, -0.8)
        to_entrance(M, 5, 4, 's', 2, (0.0, -0.25))

    def cs4(M):      # Offener Trainingspavillon mit Sandboden + Ständerreihe
        posts(M, -2.0, 2.0, -0.6, 0.6, G, G + 0.65, 0.08, mid_x=(-1.0, 0.0, 1.0))
        F.gable_roof(M, 0.0, 0.0, G + 0.65, 4.2, 1.5, 'x', M['roof'], oh=0.06, oe=0.1)
        F.box(0.0, 0.0, G, 3.9, 1.1, 0.03, M['sand'], bevel=0.003)
        for i, x in enumerate((-1.5, -0.5, 0.5, 1.5)):
            E.rack(M, x, 0.45, 0.0) if i % 2 == 0 else E.dummy(M, x, 0.2)
        E.shield(M, 'n', 0.6, -1.0, G + 0.35) if False else None
        to_entrance(M, 5, 4, 's', 2, (0.0, -0.62))

    def cs5(M):      # Zweigeschossige Halle mit Balkon und Schildreihe
        blk(M, -1.8, 1.8, -0.1, 1.3, E2, 'x', two=True, doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.4)])
        deck(M, -0.8, 0.8, -0.5, -0.1, G + 0.72, 0.05)
        posts(M, -0.75, 0.75, -0.48, -0.48, G, G + 0.72, 0.05)
        rails(M, -0.78, 0.78, -0.5, -0.5, G + 0.95, 0.03)
        for i, x in enumerate((-1.4, -1.1, 1.1, 1.4)):
            E.shield(M, 's', -0.1, x, G + 0.45, ('cloth_red', 'cloth_blue')[i % 2])
        swords(M, 's', -0.1, 0.0, G + 1.1, 1.5)
        E.dummy(M, -1.7, -0.7)
        E.dummy(M, 1.7, -0.7)
        to_entrance(M, 5, 4, 's', 2, (0.0, -0.5))

    def cs6(M):      # Palisadenhof mit Wachtor und Zelten
        for x in [i * 0.16 - 2.3 for i in range(29)]:
            if abs(x) < 0.35:
                continue
            F.cyl(x, -1.2, G, 0.05, 0.03, 0.42, M['timber'], seg=6)
        for y in [i * 0.16 - 1.2 for i in range(16)]:
            F.cyl(-2.3, y, G, 0.05, 0.03, 0.42, M['timber'], seg=6)
            F.cyl(2.3, y, G, 0.05, 0.03, 0.42, M['timber'], seg=6)
        for x in (-0.35, 0.35):
            F.box(x, -1.2, G, 0.14, 0.14, 0.75, M['timber'], bevel=0.005)
        F.beam((-0.4, -1.2, G + 0.72), (0.4, -1.2, G + 0.72), 0.06, M['timber'])
        swords(M, 's', -1.2, 0.0, G + 0.5, 1.0)
        blk(M, -1.4, 0.2, 0.2, 1.5, E1, 'x', doors=[('s', -0.6, *DOOR)])
        E.tent(M, 1.2, 0.4, 0.6, 0.4, 'canvas', 'x')
        E.tent(M, 1.2, 1.2, 0.6, 0.4, 'cloth_red', 'x')
        E.dummy(M, 0.7, -0.5)
        E.dummy(M, 1.4, -0.5)
        to_entrance(M, 5, 4, 's', 2, (0.0, -1.2))

    def cs7(M):      # Fechthalle mit riesigem Schwerter-Wappen
        blk(M, -1.5, 1.5, 0.0, 1.5, E2 - 0.1, 'x', two=True, doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.4)])
        swords(M, 's', 0.0, 0.0, G + 1.05, 2.4)
        E.shield(M, 's', 0.0, 0.0, G + 1.05, 'cloth_red', 0.1)
        E.dummy(M, -1.2, -0.5)
        E.dummy(M, 1.2, -0.5)
        E.rack(M, 0.0, -0.6)
        to_entrance(M, 5, 4, 's', 2, (0.0, -0.05))

    def cs8(M):      # Bogenschiess-Anlage: Langschuppen + Zielreihe
        blk(M, -2.1, 2.1, 0.7, 1.5, E1 + 0.1, 'x', doors=[('s', 0.0, *DOOR)])
        for i, x in enumerate((-1.6, -0.8, 0.0, 0.8, 1.6)):
            target(M, x, -1.1)
            F.beam((x, 0.3, G), (x, 0.3, G + 0.09), 0.03, M['timber'])
        F.hay_bale(M, 0.0, -1.15, G, 3.5, 0.15, 0.2) if False else None
        E.rack(M, -1.9, 0.4, 0.0, 3)
        to_entrance(M, 5, 4, 's', 2, (0.0, 0.68))

    def cs9(M):      # Steinburg-Schule mit Fahnentürmen
        E.stone_wall_block(M, -1.9, 1.9, -0.3, 1.3, 0.8)
        blk(M, -1.95, 1.95, -0.35, 1.35, E1 + 0.1, 'x', doors=[('s', 0.0, *DOOR)], plinth=True, skip=[('s', 0.0, 0.4)])
        for x in (-2.1, 2.1):
            F.cyl(x, -0.3, G, 0.34, 0.3, 1.3, M['stone'], seg=14)
            F.cyl(x, -0.3, G + 1.3, 0.42, 0.02, 0.6, M['roof'], seg=14, uv=True)
            flag(M, x, -0.3, G + 1.88, 0.3)
        swords(M, 's', -0.35, 0.0, G + 0.62, 1.3)
        E.dummy(M, -0.9, -0.8)
        E.dummy(M, 0.9, -0.8)
        to_entrance(M, 5, 4, 's', 2, (0.0, -0.4))

    def cs10(M):     # Dojo: weites Holzhaus + Sandring + Steinlaternen (Fantasy)
        blk(M, -2.0, -0.2, 0.1, 1.5, E1 + 0.1, 'x', doors=[('s', -1.1, *DOOR)], roof='roof', oh=0.2, oe=0.2)
        F.cyl(1.1, 0.5, G, 0.9, 0.9, 0.025, M['sand'], seg=26)
        for ang in (0, 120, 240):
            a = math.radians(ang + 30)
            F.cyl(1.1 + math.cos(a) * 0.95, 0.5 + math.sin(a) * 0.95, G, 0.05, 0.04, 0.2, M['stone'], seg=8)
            F.ellipsoid(1.1 + math.cos(a) * 0.95, 0.5 + math.sin(a) * 0.95, G + 0.26, 0.06, 0.06, 0.06, M['fire'])
        E.dummy(M, 0.8, 0.5)
        E.dummy(M, 1.4, 0.5)
        E.shield(M, 's', 0.1, -1.1, G + 0.62, 'cloth_blue')
        to_entrance(M, 5, 4, 's', 1, (-1.1, 0.05))

    CONCEPTS['combat_school'] = [
        ('Halle + Übungshof', wrap(cs1)), ('Arena mit Sandring', wrap(cs2)), ('Kasernen-Schule + Turm', wrap(cs3)),
        ('Trainingspavillon', wrap(cs4)), ('Halle mit Balkon + Schilden', wrap(cs5)), ('Palisadenhof', wrap(cs6)),
        ('Fechthalle', wrap(cs7)), ('Bogenschiess-Anlage', wrap(cs8)), ('Steinburg-Schule', wrap(cs9)),
        ('Dojo mit Steinlaternen', wrap(cs10))]
    SIZES['combat_school'] = (5, 4)

    # ════════════════ CARAVANSERAI (4 x 3) ════════════════
    def cv1(M):      # Karawanserei-Hof: Zimmer rundum, Arkaden, Wagen + Brunnen
        for (x0, x1, y0, y1, ax) in ((-1.8, 1.8, 0.7, 1.4, 'x'), (-1.8, -1.2, -0.6, 0.7, 'y'), (1.2, 1.8, -0.6, 0.7, 'y')):
            blk(M, x0, x1, y0, y1, E1 + 0.1, ax, doors=[])
        for x in (-0.9, -0.3, 0.3, 0.9):
            F.cyl(x, 0.62, G, 0.045, 0.045, 0.55, M['stone'], seg=8)
        C.well(M, 0.0, -0.1) if False else None
        E.wagon(M, -0.3, -0.2, 0.3)
        horse(M, 0.6, -0.1, 1.2)
        for x in (-0.6, 0.6):
            F.beam((x, -0.75, G), (x, -0.75, G + 0.5), 0.07, M['stone'], bevel=0.01)
        F.beam((-0.75, -0.75, G + 0.5), (0.75, -0.75, G + 0.5), 0.07, M['stone'], bevel=0.01)
        flag(M, 0.0, 1.05, G + 1.1, 0.4)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.8))

    def cv2(M):      # Gasthaus + Stallflügel + Wagen + Tränke
        blk(M, -1.8, -0.2, 0.0, 1.3, E2 - 0.1, 'x', two=True, doors=[('s', -1.0, *DOOR)])
        blk(M, 0.0, 1.8, 0.1, 1.2, E1, 'x', doors=[('s', 0.9, *DOOR)])
        F.hanging_sign(M, 's', 0.0, -0.4, G + 0.62, lambda c, s: F.ellipsoid(c.x, c.y - 0.02, c.z, s * 0.22, 0.01, s * 0.15, M['cloth_red']))
        E.wagon(M, 1.0, -0.6, 0.2)
        C.trough(M, 0.2, -0.5, 0.5)
        horse(M, 1.7, -0.5, 1.7)
        to_entrance(M, 4, 3, 's', 1, (-1.0, -0.05))

    def cv3(M):      # Orient-Stil: Flachdach, Kuppel, Zelte vor dem Haus
        F.box(-0.6, 0.4, G, 2.4, 1.2, 0.8, M['plaster'], bevel=0.01)
        F.ellipsoid(-1.2, 0.4, G + 0.8, 0.5, 0.5, 0.5, M['roof'], seg=20, rings=12)
        F.rbox((-0.3, -0.21, G + 0.25), (0.3, 0.05, 0.5), (0, 0, 0), M['planks'], bevel=0.01)
        for x in (-0.9, 0.0, 0.5):
            F.rbox((x, -0.22, G + 0.45), (0.16, 0.03, 0.22), (0, 0, 0), M['pane_glow'], bevel=0) if x != 0.0 else None
        E.tent(M, 1.3, -0.2, 0.6, 0.4, 'canvas', 'x')
        E.tent(M, 1.3, 0.8, 0.6, 0.4, 'cloth_red', 'x')
        horse(M, 0.5, -0.7, 0.2)
        E.barrels(M, [(0.9, -0.2)])
        to_entrance(M, 4, 3, 's', 1, (-0.3, -0.25))

    def cv4(M):      # Torhaus-Gasthaus: grosser Torbogen, Zimmer obendrauf
        blk(M, -1.5, -0.4, -0.2, 1.1, E2, 'y', two=True, doors=[])
        blk(M, 0.4, 1.5, -0.2, 1.1, E2, 'y', two=True, doors=[])
        F.box(0.0, 0.45, G + 0.55, 0.8, 1.3, 0.8, M['plaster'], bevel=0.01)
        F.gable_roof(M, 0.0, 0.45, G + 1.35, 1.5, 1.0, 'y', M['roof']) if False else None
        F.rbox((0.0, -0.22, G + 0.3), (0.6, 0.04, 0.6), (0, 0, 0), M['cloth_red'], bevel=0.003) if False else None
        E.wagon(M, 0.0, -0.8, math.pi / 2)
        horse(M, 1.6, -0.6, 0.4)
        flag(M, 0.0, 0.45, G + 1.35, 0.4)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.85))

    def cv5(M):      # Langer Gasthof mit Arkadenvorbau und Anbindepfosten
        blk(M, -1.7, 1.7, 0.2, 1.3, E2 - 0.2, 'x', two=True, doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.4)])
        for x in (-1.5, -0.75, 0.0, 0.75, 1.5):
            F.cyl(x, -0.2, G, 0.05, 0.05, 0.6, M['stone'], seg=8)
        F.box(0.0, -0.2, G + 0.6, 3.1, 0.2, 0.08, M['timber'], bevel=0.005)
        for x in (-1.2, 1.2):
            F.beam((x, -0.6, G), (x, -0.6, G + 0.25), 0.05, M['timber'])
        E.wagon(M, -0.6, -0.7, 0.1)
        horse(M, 1.1, -0.65, 1.6)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.4))

    def cv6(M):      # Zeltlager um einen Brunnen + Wirtshaus
        blk(M, -0.7, 0.7, 0.3, 1.3, E1 + 0.15, 'x', doors=[('s', 0.0, *DOOR)])
        C.well(M, 0.0, -0.3)
        for (x, y, m) in ((-1.4, -0.2, 'canvas'), (-1.4, 0.7, 'cloth_red'), (1.4, -0.2, 'cloth_blue'), (1.4, 0.7, 'canvas')):
            E.tent(M, x, y, 0.55, 0.38, m, 'x')
        E.wagon(M, -0.9, -0.85) if False else None
        horse(M, 0.8, -0.6, 0.9)
        to_entrance(M, 4, 3, 's', 1, (0.0, 0.28))

    def cv7(M):      # Gasthaus mit umlaufender Galerie
        blk(M, -1.3, 1.3, 0.0, 1.3, E2, 'x', two=True, doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.4)])
        deck(M, -1.4, 1.4, -0.4, 0.0, G + 0.66, 0.05)
        for x in (-1.35, -0.45, 0.45, 1.35):
            F.beam((x, -0.38, G), (x, -0.38, G + 0.95), 0.05, M['timber'])
        rails(M, -1.38, 1.38, -0.38, -0.38, G + 0.9, 0.03)
        F.beam((-1.38, -0.38, G + 0.9), (1.38, -0.38, G + 0.9), 0.035, M['timber'])
        E.wagon(M, 1.0, -0.9, 0.1)
        horse(M, -0.8, -0.8, 1.5)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.4))

    def cv8(M):      # Stall-Gasthaus mit vielen Boxentüren + Heuboden
        blk(M, -1.8, 1.8, 0.2, 1.3, E2 - 0.3, 'x', two=True, doors=[('s', -1.2, *DOOR), ('s', 0.0, *DOOR), ('s', 1.2, *DOOR)], skip=[('s', -1.2, 0.3), ('s', 0.0, 0.3), ('s', 1.2, 0.3)])
        F.rbox((0.0, 0.17, G + 1.0), (0.4, 0.04, 0.34), (0, 0, 0), M['planks'], bevel=0.004)
        F.beam((0.0, 0.15, G + 1.33), (0.0, -0.3, G + 1.33), 0.05, M['timber'])
        for x in (-1.2, 1.2):
            F.hay_scatter(M, x, -0.1, 0.25, 6, 3)
        C.trough(M, 0.7, -0.5, 0.5)
        horse(M, -0.4, -0.5, 0.0)
        to_entrance(M, 4, 3, 's', 1, (0.0, 0.15))

    def cv9(M):      # Turm-Gasthaus mit Leuchtfeuer + Zaunhof
        blk(M, -1.5, 0.3, 0.0, 1.3, E1 + 0.25, 'x', doors=[('s', -0.6, *DOOR)])
        T.hex_tower(M, 0.9, 0.7, 0.4, G, 1.3, 1.0, flag=False)
        F.cyl(0.9, 0.7, G + 1.95, 0.12, 0.1, 0.08, M['iron'], seg=10)
        F.ellipsoid(0.9, 0.7, G + 2.12, 0.08, 0.08, 0.11, M['fire'])
        C.fence_line(M, [(-1.9, -0.5), (1.9, -0.5)], h=0.18, step=0.08)
        E.wagon(M, -0.5, -0.1, 0.2)
        horse(M, 1.3, -0.2, 1.4)
        to_entrance(M, 4, 3, 's', 1, (-0.6, -0.05))

    def cv10(M):     # Rundhof-Festung-Gasthaus
        F.cyl(0.0, 0.2, G, 1.45, 1.4, 0.7, M['stone'], seg=32)
        F.cyl(0.0, 0.2, G + 0.12, 1.1, 1.1, 0.6, M['sand'], seg=32)
        F.cyl(0.0, 0.2, G + 0.7, 1.55, 1.55, 0.05, M['timber'], seg=32) if False else None
        F.rbox((0.0, -1.2, G + 0.2), (0.5, 0.12, 0.4), (0, 0, 0), M['planks'], bevel=0.01)
        for k in range(16):
            a = k * math.pi / 8
            F.box(math.cos(a) * 1.42, 0.2 + math.sin(a) * 1.37, G + 0.7, 0.14, 0.14, 0.1, M['stone'], bevel=0.004)
        blk(M, -0.5, 0.5, 0.4, 1.2, E1 + 0.2, 'x', doors=[('s', 0.0, *DOOR)])
        E.wagon(M, -0.5, -0.4, 0.3)
        horse(M, 0.6, -0.3, 1.0)
        E.tent(M, 0.8, 0.6, 0.5, 0.34, 'canvas', 'y') if False else None
        flag(M, 0.0, 0.8, G + 1.0, 0.4)
        to_entrance(M, 4, 3, 's', 1, (0.0, -1.25))

    CONCEPTS['caravanserai'] = [
        ('Hof mit Arkaden', wrap(cv1)), ('Gasthaus + Stallflügel', wrap(cv2)), ('Orient-Stil mit Kuppel', wrap(cv3)),
        ('Torhaus-Gasthaus', wrap(cv4)), ('Langer Gasthof mit Arkaden', wrap(cv5)), ('Zeltlager mit Brunnen', wrap(cv6)),
        ('Gasthaus mit Galerie', wrap(cv7)), ('Stall-Gasthaus', wrap(cv8)), ('Turm-Gasthaus mit Leuchtfeuer', wrap(cv9)),
        ('Rundhof-Festung', wrap(cv10))]
    SIZES['caravanserai'] = (4, 3)
