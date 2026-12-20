"""Era-I mock-ups, round 2 (user 2026-12-13: the unchosen ones had too little
recognition value): Hatchery, Breeding Hut, Builder Camp. Bolder landmarks, bigger
props, the function unmistakable. Registered as hatchery2 / breeding_hut2 / builder_camp2."""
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

    def big_egg(M, x, y, z, s=0.3, glow=True):
        F.ellipsoid(x, y, z + s * 1.25, s, s, s * 1.3, M['pane_glow'] if glow else M['eggshell'], egg=0.22)
        F.ellipsoid(x, y, z + 0.02, s * 1.05, s * 1.05, 0.04, M['stone_dk'], seg=20, rings=4)

    def heart(M, face, fixed, a, z, s=0.12, mat='cloth_red'):
        for dx in (-0.35, 0.35):
            F.ellipsoid(*tuple(F.P(face, fixed, a + dx * s, z + 0.25 * s, 0.03)), s * 0.38, 0.015, s * 0.38, M[mat], seg=12, rings=8)
        F.rbox(F.P(face, fixed, a, z - 0.1 * s, 0.03), F.D(face, s * 0.7, 0.02, s * 0.7), (0, 0, 0), M[mat], bevel=0.003)

    def heart_free(M, x, y, z, s=0.2, mat='cloth_red'):
        """A free-standing heart (two lobes + a body), facing south."""
        for dx in (-0.35, 0.35):
            F.ellipsoid(x + dx * s, y, z + 0.25 * s, s * 0.4, s * 0.12, s * 0.4, M[mat], seg=12, rings=8)
        F.rbox((x, y, z - 0.05 * s), (s * 0.7, s * 0.24, s * 0.7), (0, 0, 0), M[mat], bevel=0.01)

    def nest(M, x, y, r=0.3, eggs=4, glow=True):
        F.cyl(x, y, G, r, r * 0.8, 0.07, M['straw'], seg=18)
        F.cyl(x, y, G + 0.05, r * 0.7, r * 0.7, 0.03, M['straw'], seg=18)
        for i in range(eggs):
            a = i * 2 * math.pi / eggs
            E.egg(M, x + math.cos(a) * r * 0.35, y + math.sin(a) * r * 0.35, G + 0.07, 0.07, glow=(i % 2 == 0))

    # ════════════════ HATCHERY v2 (4 x 3) ════════════════
    def hy1(M):      # Riesen-Ei im Pavillon
        posts(M, -1.2, 1.2, -0.8, 0.8, G, G + 0.8, 0.08, mid_x=(0.0,))
        F.gable_roof(M, 0.0, 0.0, G + 0.8, 2.6, 1.9, 'x', M['roof'], oh=0.08, oe=0.1)
        F.cyl(0.0, 0.0, G, 0.6, 0.55, 0.14, M['stone'], seg=20)
        big_egg(M, 0.0, 0.0, G + 0.14, 0.34)
        for k in range(6):
            a = k * math.pi / 3
            E.egg(M, math.cos(a) * 0.9, math.sin(a) * 0.6 - 0.05, G, 0.07, glow=k % 2 == 0)
        F.hay_scatter(M, 0.0, 0.0, 1.0, 26, 3)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.85))

    def hy2(M):      # Eierkuppel-Dach
        F.cyl(0.0, 0.0, G, 1.0, 0.95, 0.55, M['plaster'], seg=24)
        for k in range(12):
            a = k * math.pi / 6
            F.beam((math.cos(a) * 1.0, math.sin(a) * 1.0, G), (math.cos(a) * 1.0, math.sin(a) * 1.0, G + 0.55), 0.05, M['timber'])
        F.ellipsoid(0.0, 0.0, G + 0.5, 1.12, 1.12, 1.35, M['roof'], egg=0.22, seg=28, rings=18)
        F.ellipsoid(0.0, 0.0, G + 1.88, 0.04, 0.04, 0.1, M['gold2'])
        for k in range(6):
            a = math.radians(-150 + k * 20)
            F.ellipsoid(math.cos(a) * 0.99, math.sin(a) * 0.99, G + 0.3, 0.07, 0.03, 0.11, M['pane_glow'], egg=0.2)
        F.rbox((0.0, -0.99, G + 0.2), (0.3, 0.07, 0.4), (0, 0, 0), M['planks'], bevel=0.01)
        blk(M, 1.1, 1.85, -0.3, 0.55, E1, 'x', doors=[('s', 1.45, *DOOR)])
        to_entrance(M, 4, 3, 's', 1, (0.0, -1.05))

    def hy3(M):      # Brutscheune, grosses Ei vorne, Nester
        blk(M, -1.6, 1.0, -0.6, 0.6, E1 + 0.2, 'x', doors=[('s', -0.9, *DOOR)], skip=[('s', 0.3, 0.45)])
        big_egg(M, 0.3, -0.75, G, 0.26)
        nest(M, -0.3, -0.95, 0.28, 3)
        nest(M, 1.4, -0.4, 0.3, 4)
        nest(M, 1.4, 0.45, 0.3, 4, False)
        to_entrance(M, 4, 3, 's', 1, (-0.9, -0.62))

    def hy4(M):      # Nestturm mit Riesennest
        F.cyl(0.0, 0.0, G, 0.55, 0.45, 1.5, M['stone'], seg=12)
        for z in (0.5, 1.0):
            for k in range(5):
                a = k * 2 * math.pi / 5 + z
                F.ellipsoid(math.cos(a) * 0.49, math.sin(a) * 0.49, G + z, 0.07, 0.03, 0.09, M['pane_glow'], egg=0.2)
        F.cyl(0.0, 0.0, G + 1.5, 0.75, 0.55, 0.14, M['straw'], seg=18)
        F.cyl(0.0, 0.0, G + 1.62, 0.55, 0.55, 0.04, M['straw'], seg=18)
        for k in range(3):
            a = k * 2 * math.pi / 3
            big_egg(M, math.cos(a) * 0.25, math.sin(a) * 0.25, G + 1.62, 0.17, glow=(k != 1))
        F.rbox((0.0, -0.5, G + 0.2), (0.28, 0.08, 0.4), (0, 0, 0), M['planks'], bevel=0.01)
        blk(M, 1.1, 1.85, -0.3, 0.55, E1, 'x', doors=[('s', 1.45, *DOOR)])
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.58))

    def hy5(M):      # Regalhalle: offene Front, Eierregale
        F.box(0.0, 0.5, G, 3.0, 0.2, 0.95, M['plaster'], bevel=0.006)
        for x in (-1.5, -0.5, 0.5, 1.5):
            F.box(x, -0.5, G, 0.14, 0.14, 0.95, M['stone'], bevel=0.008)
        F.box(0.0, -0.5, G + 0.95, 3.1, 0.2, 0.1, M['timber'], bevel=0.006)
        F.gable_roof(M, 0.0, 0.0, G + 1.05, 3.2, 1.4, 'x', M['roof'], oh=0.06, oe=0.1, pitch=45)
        for z in (0.2, 0.5, 0.8):
            F.box(0.0, 0.35, G + z - 0.03, 2.8, 0.25, 0.03, M['planks'], bevel=0.003)
            for i in range(8):
                E.egg(M, -1.25 + i * 0.36, 0.35, G + z, 0.055, glow=(i + int(z * 10)) % 2 == 0)
        F.hay_scatter(M, 0.0, -0.1, 1.2, 20, 4)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.55))

    def hy6(M):      # Brut-Hügel
        F.ellipsoid(0.0, 0.3, G, 1.7, 1.1, 0.9, M['leaf'], seg=30, rings=14)
        F.rbox((0.0, -0.74, G + 0.28), (0.5, 0.2, 0.56), (0, 0, 0), M['planks'], bevel=0.04)
        F.ellipsoid(0.7, -0.5, G + 0.55, 0.12, 0.03, 0.17, M['pane_glow'], egg=0.2)
        F.ellipsoid(-0.7, -0.5, G + 0.5, 0.12, 0.03, 0.17, M['pane_glow'], egg=0.2)
        for x in (-0.5, 0.5):
            F.cyl(x * 1.3, 0.6, G + 0.65, 0.08, 0.06, 0.25, M['stone'], seg=8)
            F.ellipsoid(x * 1.3, 0.6, G + 1.0, 0.1, 0.1, 0.07, M['plaster'])
        for k in range(5):
            E.egg(M, -0.9 + k * 0.45, -1.05, G, 0.07, glow=k % 2 == 0)
        F.hay_scatter(M, 0.0, -1.0, 0.9, 22, 8)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.9))

    def hy7(M):      # Brutofen
        F.box(0.0, 0.2, G, 1.8, 1.1, 0.8, M['stone_dk'], bevel=0.02)
        F.rbox((0.0, -0.37, G + 0.3), (0.7, 0.1, 0.5), (0, 0, 0), M['fire'], bevel=0.03)
        for i in range(3):
            E.egg(M, -0.2 + i * 0.2, -0.46, G + 0.1, 0.05, glow=False, spot=False)
        F.cyl(0.0, 0.5, G + 0.8, 0.3, 0.22, 0.9, M['stone_dk'], seg=12)
        for i in range(3):
            F.ellipsoid(0.0, 0.5, G + 1.85 + 0.18 * i, 0.12 + 0.03 * i, 0.12 + 0.03 * i, 0.08, M['plaster'])
        blk(M, 1.3, 1.9, -0.4, 0.5, E1, 'y', doors=[('w', 0.05, *DOOR)])
        for x in (-1.5, -1.2, -0.9):
            E.egg(M, x, -0.7, G, 0.08, glow=True)
        stall_ = E.stall(M, -1.4, 0.2, 0.6, 0.3, 'crate', 'cloth_red')
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.45))

    def hy8(M):      # zwei Eiertürmchen mit Brücke
        for x in (-1.0, 1.0):
            F.cyl(x, 0.0, G, 0.42, 0.38, 1.0, M['plaster'], seg=14)
            F.ellipsoid(x, 0.0, G + 0.95, 0.5, 0.5, 0.75, M['roof'], egg=0.2, seg=20, rings=12)
            F.ellipsoid(x, -0.37, G + 0.5, 0.07, 0.03, 0.12, M['pane_glow'], egg=0.2)
        F.box(0.0, 0.0, G + 0.55, 1.6, 0.34, 0.07, M['timber'], bevel=0.006)
        for i in range(5):
            E.egg(M, -0.6 + i * 0.3, 0.0, G + 0.62, 0.05, glow=i % 2 == 0)
        F.rbox((-1.0, -0.4, G + 0.2), (0.24, 0.07, 0.36), (0, 0, 0), M['planks'], bevel=0.01)
        nest(M, 0.0, -0.8, 0.35, 4)
        to_entrance(M, 4, 3, 's', 1, (0.0, -1.0))

    def hy9(M):      # Gehege mit Grossnest
        C.fence_line(M, [(-1.8, -1.0), (1.8, -1.0), (1.8, 1.0), (-1.8, 1.0), (-1.8, -1.0)], h=0.18, step=0.08)
        nest(M, 0.3, 0.0, 0.7, 6)
        blk(M, -1.7, -0.7, 0.1, 0.9, E1 - 0.1, 'x', doors=[('s', -1.2, *DOOR)], roof='straw')
        for x in (0.9, 1.4):
            F.cyl(x, -0.6, G, 0.05, 0.04, 0.2, M['stone'], seg=8)
            F.ellipsoid(x, -0.6, G + 0.27, 0.07, 0.07, 0.09, M['fire'])
        F.hay_scatter(M, -0.6, -0.4, 0.5, 14, 2)
        to_entrance(M, 4, 3, 's', 1, (0.0, -1.0))

    def hy10(M):     # Eiförmiges Haus
        F.ellipsoid(0.0, 0.1, G, 1.0, 0.8, 1.0, M['plaster'], egg=0.18, seg=30, rings=18)
        F.ellipsoid(0.0, 0.1, G + 0.05, 1.04, 0.84, 0.06, M['stone_dk'], seg=30, rings=4)
        F.rbox((0.0, -0.69, G + 0.22), (0.32, 0.1, 0.44), (0, 0, 0), M['planks'], bevel=0.02)
        F.ellipsoid(0.0, -0.58, G + 0.7, 0.16, 0.05, 0.24, M['pane_glow'], egg=0.2)
        F.ellipsoid(0.0, 0.1, G + 2.0, 0.05, 0.05, 0.08, M['gold2'])
        nest(M, 1.4, -0.3, 0.3, 3)
        nest(M, -1.4, -0.3, 0.3, 3, False)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.72))

    CONCEPTS['hatchery2'] = [
        ('Riesen-Ei im Pavillon', wrap(hy1)), ('Eierkuppel-Dach', wrap(hy2)), ('Scheune mit Riesen-Ei', wrap(hy3)),
        ('Nestturm mit Riesennest', wrap(hy4)), ('Regalhalle mit Eiern', wrap(hy5)), ('Brut-Hügel', wrap(hy6)),
        ('Brutofen', wrap(hy7)), ('Zwei Eiertürmchen + Brücke', wrap(hy8)), ('Gehege mit Grossnest', wrap(hy9)),
        ('Eiförmiges Haus', wrap(hy10))]
    SIZES['hatchery2'] = (4, 3)

    # ════════════════ BREEDING HUT v2 (4 x 4) ════════════════
    def horse_pair(M, x, y, rot=0.0, gap=0.3):
        E.horse(M, x - gap / 2, y, rot)
        E.horse(M, x + gap / 2, y + 0.04, rot + math.pi, 'planks')

    def pen(M, x0, x1, y0, y1):
        C.fence_line(M, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], h=0.17, step=0.08)
        F.hay_scatter(M, (x0 + x1) / 2, (y0 + y1) / 2, min(x1 - x0, y1 - y0) / 2 - 0.05, 14, 5)

    def bh1(M):      # Herz-Torbogen mit Paarställen
        for s in (-1, 1):
            F.box(s * 0.5, -0.9, G, 0.2, 0.2, 0.7, M['stone'], bevel=0.01)
        F.box(0.0, -0.9, G + 0.7, 1.2, 0.2, 0.12, M['timber'], bevel=0.008)
        heart_free(M, 0.0, -0.92, G + 0.9, 0.4)
        blk(M, -1.8, -0.8, -0.4, 1.4, E1 + 0.1, 'y', doors=[('e', 0.5, *DOOR)])
        blk(M, 0.8, 1.8, -0.4, 1.4, E1 + 0.1, 'y', doors=[('w', 0.5, *DOOR)])
        horse_pair(M, 0.0, 0.3, 0.0)
        pen(M, -0.7, 0.7, -0.3, 1.3)
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.95))

    def bh2(M):      # Zwillings-Nesthäuser mit Herz
        for s in (-1, 1):
            blk(M, s * 1.0 - 0.7, s * 1.0 + 0.7, 0.0, 1.4, E1 + 0.1, 'x', doors=[('s', s * 1.0, *DOOR)])
        heart_free(M, 0.0, 0.7, G + 0.9, 0.45)
        horse_pair(M, 0.0, -0.8, 0.0, 0.5)
        pen(M, -1.8, 1.8, -1.6, -0.3)
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.4))

    def bh3(M):      # Rosenlaube + Scheune
        blk(M, -1.4, 1.4, 0.4, 1.7, E2 - 0.2, 'x', two=True, doors=[('s', 0.0, *DOOR)])
        for x in (-0.4, 0.4):
            for y in (-0.2, -0.9):
                F.beam((x, y, G), (x, y, G + 0.7), 0.04, M['timber'])
        for y in (-0.2, -0.55, -0.9):
            F.beam((-0.4, y, G + 0.7), (0.4, y, G + 0.7), 0.04, M['timber'])
        for i in range(14):
            F.ellipsoid((-0.4, 0.4)[i % 2], -0.2 - (i // 2) * 0.1, G + 0.1 + (i // 2) * 0.09, 0.05, 0.05, 0.05, M['fl_red'] if i % 3 else M['leaf'], seg=8, rings=6)
        horse_pair(M, 0.0, -0.6, 0.0)
        pen(M, -1.9, -0.7, -1.5, -0.3)
        pen(M, 0.7, 1.9, -1.5, -0.3)
        to_entrance(M, 4, 4, 's', 1, (0.0, 0.38))

    def bh4(M):      # Scheune mit Herz im Giebel + Paddock
        blk(M, -1.6, 0.8, 0.2, 1.7, E2 - 0.1, 'x', two=True, doors=[('s', -0.4, *DOOR)])
        heart(M, 's', 0.2, -0.4, G + 1.2, 0.3)
        pen(M, 1.0, 1.9, -0.8, 1.5)
        horse_pair(M, 1.45, 0.3, 1.57, 0.4)
        for (x, y) in ((-1.5, -0.4), (-1.1, -0.6)):
            F.ellipsoid(x, y, G, 0.28, 0.28, 0.34, M['straw'], seg=14, rings=9)
        to_entrance(M, 4, 4, 's', 1, (-0.4, 0.18))

    def bh5(M):      # Rundpferch + Herzhaus
        F.cyl(0.9, 0.0, G, 1.0, 1.0, 0.025, M['straw'], seg=26)
        for k in range(24):
            a = k * math.pi / 12
            F.beam((0.9 + math.cos(a), math.sin(a), G), (0.9 + math.cos(a), math.sin(a), G + 0.2), 0.04, M['timber'])
        for z in (0.08, 0.17):
            for k in range(24):
                a, b = k * math.pi / 12, (k + 1) * math.pi / 12
                F.beam((0.9 + math.cos(a), math.sin(a), G + z), (0.9 + math.cos(b), math.sin(b), G + z), 0.025, M['timber'])
        horse_pair(M, 0.9, 0.0, 0.5, 0.5)
        blk(M, -1.9, -0.4, -0.5, 1.0, E1 + 0.2, 'x', doors=[('s', -1.15, *DOOR)])
        heart(M, 's', -0.5, -1.15, G + 0.62, 0.2)
        to_entrance(M, 4, 4, 's', 1, (-1.15, -0.52))

    def bh6(M):      # Zuchtturm mit Taubenlöchern + Ställe
        blk(M, -0.5, 0.5, 0.2, 1.2, E2 + 0.4, 'x', two=True, doors=[('s', 0.0, *DOOR)])
        for i in range(8):
            F.ellipsoid(-0.3 + (i % 4) * 0.2, 0.16, G + 1.55 + (i // 4) * 0.14, 0.04, 0.02, 0.05, M['timber'])
        heart(M, 's', 0.2, 0.0, G + 1.1, 0.2)
        blk(M, -1.9, -0.6, 0.0, 1.1, E1, 'x', doors=[('s', -1.25, *DOOR)])
        blk(M, 0.6, 1.9, 0.0, 1.1, E1, 'x', doors=[('s', 1.25, *DOOR)])
        horse_pair(M, 0.0, -0.8, 0.0)
        to_entrance(M, 4, 4, 's', 1, (0.0, 0.18))

    def bh7(M):      # Langstall mit Herz-Schnitzereien
        blk(M, -1.8, 1.8, 0.3, 1.4, E1 + 0.1, 'x', doors=[('s', -1.2 + i * 0.8, *DOOR) for i in range(4)], skip=[('s', -1.2 + i * 0.8, 0.3) for i in range(4)])
        for i in range(4):
            heart(M, 's', 0.3, -1.2 + i * 0.8, G + 0.62, 0.1)
        pen(M, -1.8, 1.8, -1.6, -0.3)
        horse_pair(M, -0.6, -0.9, 0.0)
        horse_pair(M, 0.8, -0.9, 0.0)
        to_entrance(M, 4, 4, 's', 1, (-0.4, 0.28))

    def bh8(M):      # Nest-Wiese: zwei Strohkuppeln + Unterstand
        for x in (-1.0, 1.0):
            F.ellipsoid(x, 0.4, G, 0.55, 0.55, 0.7, M['straw'], seg=18, rings=12)
            F.rbox((x, -0.15, G + 0.15), (0.24, 0.06, 0.3), (0, 0, 0), M['timber'], bevel=0.02)
        heart_free(M, 0.0, 0.4, G + 0.3, 0.5)
        posts(M, -0.4, 0.4, 1.0, 1.6, G, G + 0.5, 0.05)
        F.gable_roof(M, 0.0, 1.3, G + 0.5, 1.0, 0.8, 'x', M['straw'])
        horse_pair(M, 0.0, -0.7, 0.0, 0.5)
        pen(M, -1.8, 1.8, -1.6, -0.3)
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.2))

    def bh9(M):      # Zwillingstürme mit Herzbrücke
        for x in (-1.0, 1.0):
            F.cyl(x, 0.4, G, 0.45, 0.4, 1.3, M['stone'], seg=14)
            E.crenels(M, x - 0.38, x + 0.38, 0.02, 0.78, G + 1.3, 0.2, 0.08)
        F.box(0.0, 0.4, G + 0.9, 1.6, 0.4, 0.1, M['timber'], bevel=0.008)
        heart_free(M, 0.0, 0.2, G + 1.05, 0.45)
        horse_pair(M, 0.0, -0.4, 0.0, 0.5)
        pen(M, -1.8, 1.8, -1.7, -0.7)
        F.rbox((-1.0, -0.05, G + 0.2), (0.24, 0.07, 0.36), (0, 0, 0), M['planks'], bevel=0.01)
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.1))

    def bh10(M):     # Fachwerkhaus mit Herz-Fenster, Pferch, Futterkrippen
        r = blk(M, -1.5, 0.7, 0.2, 1.6, E2 - 0.2, 'x', two=True, doors=[('s', -0.4, *DOOR)])
        heart(M, 's', 0.2, 0.0, G + 1.08, 0.22)
        pen(M, 0.9, 1.9, -0.3, 1.6)
        horse_pair(M, 1.4, 0.65, 1.57, 0.4)
        C.trough(M, 1.4, 1.4, 0.6)
        F.chimney(M, -1.0, 0.9, r - 0.12, 0.5)
        to_entrance(M, 4, 4, 's', 1, (-0.4, 0.18))

    CONCEPTS['breeding_hut2'] = [
        ('Herz-Torbogen + Paarställe', wrap(bh1)), ('Zwillings-Nesthäuser', wrap(bh2)), ('Rosenlaube + Scheune', wrap(bh3)),
        ('Scheune mit Herz-Giebel', wrap(bh4)), ('Rundpferch + Herzhaus', wrap(bh5)), ('Zuchtturm', wrap(bh6)),
        ('Langstall mit Herzen', wrap(bh7)), ('Nest-Wiese', wrap(bh8)), ('Zwillingstürme', wrap(bh9)),
        ('Fachwerkhaus mit Herz', wrap(bh10))]
    SIZES['breeding_hut2'] = (4, 4)

    # ════════════════ BUILDER CAMP v2 (5 x 5) ════════════════
    def skeleton(M, x0, x1, y0, y1, h, plaster_side=False):
        """A half-built timber house: posts, plates, tie beams, bare rafters (no tiles)."""
        posts(M, x0, x1, y0, y1, G, G + h, 0.07, mid_x=((x0 + x1) / 2,))
        rails(M, x0, x1, y0, y1, G + h, 0.06)
        rails(M, x0, x1, y0, y1, G + h * 0.5, 0.05)
        ym = (y0 + y1) / 2
        rise = 0.55
        for x in [x0 + (x1 - x0) * i / 6 for i in range(7)]:
            F.beam((x, y0, G + h), (x, ym, G + h + rise), 0.04, M['timber'])
            F.beam((x, y1, G + h), (x, ym, G + h + rise), 0.04, M['timber'])
        F.beam((x0, ym, G + h + rise), (x1, ym, G + h + rise), 0.05, M['timber'])
        if plaster_side:
            F.box((x0 + x1) / 2, y0 + 0.02, G + 0.05, (x1 - x0) * 0.5, 0.05, h - 0.05, M['plaster'], bevel=0.004)

    def treadwheel(M, x, y, h=1.5, jib=0.9):
        F.cyl(x + 0.3, y, G + 0.3, 0.44, 0.44, 0.05, M['timber'], seg=22)
        for k in range(8):
            a = k * math.pi / 4
            F.beam((x + 0.3, y, G + 0.33), (x + 0.3 + math.cos(a) * 0.44, y + math.sin(a) * 0.44, G + 0.33), 0.03, M['timber'])
        F.beam((x, y - 0.12, G), (x, y, G + h), 0.06, M['timber'])
        F.beam((x, y + 0.12, G), (x, y, G + h), 0.06, M['timber'])
        F.beam((x, y, G + h), (x - jib, y, G + h - 0.08), 0.05, M['timber'])
        F.beam((x - jib, y, G + h - 0.08), (x - jib, y, G + 0.35), 0.012, M['iron'], bevel=0)
        F.box(x - jib, y, G + 0.2, 0.2, 0.2, 0.15, M['stone'], bevel=0.01)

    def sign_hammer(M, face, fixed, a, z, s=0.3):
        k = s / 0.3
        F.beam(F.P(face, fixed, a - 0.1 * k, z - 0.1 * k, 0.04), F.P(face, fixed, a + 0.1 * k, z + 0.1 * k, 0.04), 0.035, M['timber'], bevel=0.001)
        F.rbox(F.P(face, fixed, a + 0.1 * k, z + 0.1 * k, 0.04), F.D(face, 0.1, 0.05, 0.05), (0, 0, 0), M['steel'], bevel=0.002)
        F.beam(F.P(face, fixed, a + 0.1 * k, z - 0.1 * k, 0.04), F.P(face, fixed, a - 0.1 * k, z + 0.1 * k, 0.04), 0.03, M['gold2'], bevel=0.001)

    def piles(M, specs):
        for (kind, x, y) in specs:
            if kind == 'planks':
                for j in range(6):
                    F.rbox((x, y, G + 0.025 + j * 0.05), (0.5, 0.2, 0.045), (0, 0, 0), M['planks'], bevel=0.003)
            elif kind == 'stone':
                for j in range(3):
                    for i in range(3 - j):
                        F.box(x + (i - (2 - j) / 2) * 0.2, y, G + j * 0.13, 0.19, 0.19, 0.12, M['stone'], bevel=0.008)
            elif kind == 'logs':
                for j in range(3):
                    for i in range(4 - j):
                        F.rbox((x + (i - (3 - j) / 2) * 0.17, y, G + 0.06 + j * 0.13), (0.1, 0.9, 0.12), (0, 0, 0), M['timber'], bevel=0.03)
            elif kind == 'bricks':
                for j in range(4):
                    for i in range(3):
                        F.box(x + (i - 1) * 0.15, y, G + j * 0.07, 0.14, 0.2, 0.065, M['stone_dk'], bevel=0.003)

    def bb1(M):      # Fachwerk-Rohbau im Gerüst + Kran
        skeleton(M, -1.0, 1.0, -0.2, 1.4, 0.8, True)
        E.scaffold(M, -1.3, 1.3, -0.5, 1.7, G, G + 1.3, 3)
        treadwheel(M, 1.9, 1.0, 1.7, 1.0)
        piles(M, [('planks', -2.0, -0.4), ('stone', 1.3, -1.4), ('logs', -1.5, -1.5)])
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.5))

    def bb2(M):      # Tretradkran über Steinbogen
        treadwheel(M, 0.0, 0.5, 2.1, 1.3)
        for s in (-1, 1):
            F.box(s * 0.5, -0.2, G, 0.25, 0.25, 0.7, M['stone'], bevel=0.01)
        for i in range(7):
            a = math.pi * i / 6
            F.rbox((math.cos(a) * 0.5, -0.2, G + 0.7 + math.sin(a) * 0.35), (0.14, 0.25, 0.1), (0, -a + math.pi / 2, 0), M['planks'], bevel=0.01)
        piles(M, [('stone', -1.5, -0.5), ('stone', 1.5, -0.6), ('planks', -1.7, 1.0), ('logs', 1.6, 1.2)])
        E.tent(M, 1.8, -1.5, 0.6, 0.4, 'canvas', 'x')
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.5))

    def bb3(M):      # Maurer-Werkstatt mit Hammer-Schild
        blk(M, -1.4, 1.0, 0.2, 1.7, E2 - 0.2, 'x', two=True, doors=[('s', -0.4, *DOOR)])
        sign_hammer(M, 's', 0.2, 0.5, G + 0.75, 0.5)
        piles(M, [('bricks', -1.7, -0.5), ('bricks', 1.5, 0.0), ('stone', 1.6, -0.9), ('planks', -1.7, -1.3)])
        for x in (-0.3, 0.3):
            F.cyl(x, -0.6, G, 0.1, 0.09, 0.12, M['planks'], seg=14)
        E.wagon(M, 0.0, -1.2, 0.3)
        to_entrance(M, 5, 5, 's', 2, (-0.4, 0.18))

    def bb4(M):      # offene Zimmerei
        posts(M, -2.0, 1.0, 0.0, 1.5, G, G + 0.8, 0.08, mid_x=(-0.5,))
        F.gable_roof(M, -0.5, 0.75, G + 0.8, 3.2, 1.8, 'x', M['roof'], oh=0.05, oe=0.1)
        for y in (0.4, 0.8, 1.1):
            F.beam((-1.7, y, G + 0.12), (0.7, y, G + 0.12), 0.1, M['timber'])
        for x in (-1.5, -0.5, 0.5):
            F.beam((x, 0.3, G), (x, 0.3, G + 0.2), 0.05, M['timber'])
        for s in (-1, 1):
            F.beam((1.7 + s * 0.4, 0.5, G), (1.7, 0.5, G + 1.5), 0.07, M['timber'])
        F.beam((1.7, 0.5, G + 1.5), (1.7, 0.5, G + 0.6), 0.012, M['iron'], bevel=0)
        piles(M, [('planks', -1.0, -0.7), ('logs', 1.0, -0.8), ('logs', 2.0, -1.4)])
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.05))

    def bb5(M):      # Baumeister-Zelt mit Plantisch und Messschnüren
        E.tent(M, 0.0, 0.6, 1.4, 0.7, 'canvas', 'x')
        F.box(0.0, -0.5, G, 0.9, 0.5, 0.3, M['planks'], bevel=0.005)
        F.rbox((0.0, -0.5, G + 0.32), (0.8, 0.4, 0.015), (0, 0, 0), M['canvas'], bevel=0.002)
        for x in (-1.5, 1.5):
            for y in (-1.3, -0.1):
                F.beam((x, y, G), (x, y, G + 0.25), 0.03, M['timber'])
        for (a, b) in (((-1.5, -1.3), (1.5, -1.3)), ((-1.5, -0.1), (1.5, -0.1)), ((-1.5, -1.3), (-1.5, -0.1)), ((1.5, -1.3), (1.5, -0.1))):
            F.beam((a[0], a[1], G + 0.2), (b[0], b[1], G + 0.2), 0.01, M['iron'], bevel=0)
        for j in range(4):
            F.box(-2.0 + j * 0.2, 1.4, G, 0.18, 0.18, 0.1, M['stone'], bevel=0.006)
        piles(M, [('stone', 1.9, 1.2), ('planks', -1.9, 1.4), ('logs', 2.0, -0.9)])
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.1))

    def bb6(M):      # Kapelle im Bau
        for (x0, x1, y0, y1) in ((-1.2, 1.2, 0.1, 0.3), (-1.2, 1.2, 1.5, 1.7), (-1.2, -1.0, 0.1, 1.7), (1.0, 1.2, 0.1, 1.7)):
            F.box((x0 + x1) / 2, (y0 + y1) / 2, G, x1 - x0, y1 - y0, 0.55, M['stone'], bevel=0.01)
        E.scaffold(M, -1.4, 1.4, -0.1, 1.9, G, G + 1.0, 2)
        treadwheel(M, 2.0, 1.0, 1.6, 1.0)
        piles(M, [('stone', -2.0, -0.5), ('stone', 1.6, -0.9), ('planks', -1.7, 2.1)])
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.2))

    def bb7(M):      # Steinmetz-Lager
        F.box(0.0, 0.5, G, 1.4, 0.8, 0.45, M['stone'], bevel=0.02)
        F.box(0.0, 0.5, G + 0.45, 1.0, 0.6, 0.3, M['stone'], bevel=0.02)
        sign_hammer(M, 's', 0.1, 0.0, G + 0.6, 0.4)
        E.crane(M, 1.6, 0.7, 1.4, 1.0, math.pi)
        piles(M, [('stone', -1.6, -0.3), ('stone', -1.5, 0.9), ('stone', 1.4, -0.8), ('bricks', -0.8, -1.0)])
        blk(M, -2.2, -1.2, 1.4, 2.2, E1, 'y', doors=[('e', 1.8, *DOOR)])
        to_entrance(M, 5, 5, 's', 2, (0.0, 0.05))

    def bb8(M):      # Ziegelei
        F.box(0.0, 0.8, G, 1.0, 0.9, 0.55, M['stone_dk'], bevel=0.03)
        F.rbox((0.0, 0.3, G + 0.25), (0.35, 0.08, 0.3), (0, 0, 0), M['fire'], bevel=0.02)
        F.cyl(0.0, 0.8, G + 0.55, 0.28, 0.2, 0.8, M['stone_dk'], seg=12)
        for i in range(3):
            F.ellipsoid(0.0, 0.8, G + 1.45 + 0.17 * i, 0.11 + 0.03 * i, 0.11 + 0.03 * i, 0.08, M['plaster'])
        for r in range(3):
            for i in range(6):
                F.box(-2.0 + i * 0.2, -0.4 - r * 0.35, G, 0.17, 0.28, 0.06, M['stone_dk'], bevel=0.003)
        piles(M, [('bricks', 1.5, -0.5), ('bricks', 1.9, 0.3), ('bricks', 1.5, 1.2)])
        blk(M, -2.2, -1.2, 0.7, 1.7, E1, 'y', doors=[('e', 1.2, *DOOR)])
        E.wagon(M, 0.4, -1.4, 0.2)
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.15))

    def bb9(M):      # zwei Kräne
        treadwheel(M, -1.2, 0.3, 1.9, 1.1)
        treadwheel(M, 1.2, 0.3, 1.9, -1.1)
        F.box(0.0, 0.3, G, 1.0, 0.8, 0.12, M['planks'], bevel=0.004)
        piles(M, [('stone', 0.0, 0.3), ('planks', -1.9, -1.0), ('logs', 1.8, -1.0), ('bricks', 0.0, -1.1)])
        E.tent(M, 0.0, 1.6, 0.8, 0.5, 'cloth_red', 'x')
        to_entrance(M, 5, 5, 's', 2, (0.0, -0.45))

    def bb10(M):     # Bauhof mit Tor, Rohbau in der Mitte
        for (a, b) in (((-2.3, -2.0), (-0.5, -2.0)), ((0.5, -2.0), (2.3, -2.0)), ((-2.3, -2.0), (-2.3, 2.0)), ((2.3, -2.0), (2.3, 2.0)), ((-2.3, 2.0), (2.3, 2.0))):
            C.fence_line(M, [a, b], h=0.28, step=0.1)
        for s in (-1, 1):
            F.box(s * 0.5, -2.0, G, 0.16, 0.16, 0.6, M['timber'], bevel=0.006)
        F.beam((-0.5, -2.0, G + 0.6), (0.5, -2.0, G + 0.6), 0.07, M['timber'])
        sign_hammer(M, 's', -2.0, 0.0, G + 0.78, 0.5)
        skeleton(M, -0.8, 0.8, -0.3, 0.9, 0.7, True)
        treadwheel(M, 1.6, 1.3, 1.5, 0.9)
        piles(M, [('planks', -1.7, -1.3), ('stone', 1.6, -1.2), ('logs', -1.6, 1.4), ('bricks', 1.6, 0.0)])
        to_entrance(M, 5, 5, 's', 2, (0.0, -1.95))

    CONCEPTS['builder_camp2'] = [
        ('Fachwerk-Rohbau im Gerüst', wrap(bb1)), ('Tretradkran + Steinbogen', wrap(bb2)), ('Maurerwerkstatt', wrap(bb3)),
        ('Offene Zimmerei', wrap(bb4)), ('Baumeister-Zelt', wrap(bb5)), ('Kapelle im Bau', wrap(bb6)),
        ('Steinmetz-Lager', wrap(bb7)), ('Ziegelei', wrap(bb8)), ('Zwei Kräne', wrap(bb9)), ('Bauhof mit Tor', wrap(bb10))]
    SIZES['builder_camp2'] = (5, 5)
