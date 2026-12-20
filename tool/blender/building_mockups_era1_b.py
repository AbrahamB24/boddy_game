"""Era-I mock-ups, set B: Trade Center (4x3), Hatchery (4x3), Breeding Hut (4x4)."""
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

    def scales(M, x, y, z, s=1.0):
        """A balance scale: post, beam, two chained pans - says 'trade' at one glance."""
        F.beam((x, y, z), (x, y, z + 0.3 * s), 0.03 * s, M['timber'])
        F.beam((x - 0.17 * s, y, z + 0.3 * s), (x + 0.17 * s, y, z + 0.3 * s), 0.025 * s, M['gold2'])
        for dx in (-0.17, 0.17):
            F.beam((x + dx * s, y, z + 0.3 * s), (x + dx * s, y, z + 0.16 * s), 0.008 * s, M['iron'], bevel=0)
            F.cyl(x + dx * s, y, z + 0.13 * s, 0.07 * s, 0.05 * s, 0.03 * s, M['gold2'], seg=12)

    def coin(M, x, y, z, r=0.1):
        F.ellipsoid(x, y, z, r, 0.018, r, M['gold2'], seg=20, rings=8)

    def heart(M, face, fixed, a, z, s=0.12, mat='cloth_red'):
        for dx in (-0.35, 0.35):
            F.ellipsoid(*(tuple(F.P(face, fixed, a + dx * s, z + 0.25 * s, 0.03))), s * 0.38, 0.015, s * 0.38, M[mat], seg=12, rings=8)
        F.rbox(F.P(face, fixed, a, z - 0.1 * s, 0.03), F.D(face, s * 0.7, 0.02, s * 0.7), (0, math.radians(0), 0), M[mat], bevel=0.003)

    # ════════════════ TRADE CENTER (4 x 3) ════════════════
    def tr1(M):      # Markthalle auf Pfosten mit Ständen darunter
        posts(M, -1.6, 1.6, -0.7, 0.7, G, G + 0.62, 0.08, mid_x=(-0.55, 0.55))
        F.gable_roof(M, 0.0, 0.0, G + 0.62, 3.4, 1.7, 'x', M['roof'], oh=0.08, oe=0.1)
        deck(M, -1.5, 1.5, -0.6, 0.6, G, 0.03, 'stone')
        for i, (x, g) in enumerate(((-1.0, 'crate'), (0.0, 'sack'), (1.0, 'fruit'))):
            stall(M, x, 0.2, 0.7, 0.3, g, ('cloth_red', 'cloth_blue', 'cloth_red')[i])
        scales(M, 0.0, -0.45, G, 1.0)
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.62))

    def tr2(M):      # Kaufhaus (2 Geschosse) mit Waage-Schild
        blk(M, -1.3, 1.3, -0.1, 0.9, E2, 'x', two=True, doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.4)])
        F.hanging_sign(M, 's', -0.1, 0.5, G + 0.68, lambda c, s: scales(M, c.x, c.y - 0.02, c.z - 0.1, 0.5))
        stall(M, -0.9, -0.55, 0.7, 0.3, 'crate', 'cloth_red')
        stall(M, 0.9, -0.55, 0.7, 0.3, 'sack', 'cloth_blue')
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.15))

    def tr3(M):      # Marktplatz mit Brunnen, vier Ständen, kleines Kontor
        blk(M, -0.6, 0.6, 0.3, 1.1, E1 + 0.15, 'x', doors=[('s', 0.0, *DOOR)])
        C.well(M, 0.0, -0.3)
        for (x, y, g, c) in ((-1.4, -0.3, 'crate', 'cloth_red'), (1.4, -0.3, 'sack', 'cloth_blue'), (-1.3, 0.7, 'fruit', 'cloth_blue'), (1.3, 0.7, 'crate', 'cloth_red')):
            stall(M, x, y, 0.65, 0.3, g, c)
        to_entrance(M, 4, 3, 's', 1, (0.0, 0.28))

    def tr4(M):      # Handelshaus mit riesiger Waage auf dem First
        blk(M, -1.4, 1.4, -0.5, 0.6, E2 - 0.1, 'x', two=True, doors=[('s', -0.5, *DOOR)], skip=[('s', 0.6, 0.4)])
        scales(M, 0.0, 0.05, G + 1.62, 1.7)
        stall(M, 0.75, -0.8, 0.8, 0.3, 'fruit', 'cloth_red')
        E.barrels(M, [(-1.1, -0.8), (-0.95, -0.75)])
        to_entrance(M, 4, 3, 's', 1, (-0.5, -0.55))

    def tr5(M):      # Zollhaus mit Schranke und Torbogen
        blk(M, -1.5, -0.3, -0.5, 0.6, E1 + 0.2, 'y', doors=[('e', 0.0, *DOOR)])
        blk(M, 0.3, 1.5, -0.5, 0.6, E1 + 0.2, 'y', doors=[('w', 0.0, *DOOR)])
        F.box(0.0, 0.05, G + 0.78, 0.8, 1.1, 0.1, M['stone'], bevel=0.008)
        posts(M, -0.3, 0.3, -0.5, 0.6, G, G + 0.78, 0.1)
        F.rbox((0.0, -0.8, G + 0.18), (0.9, 0.04, 0.04), (0, 0, 0), M['cloth_red'], bevel=0.002)
        F.beam((-0.45, -0.8, G), (-0.45, -0.8, G + 0.25), 0.05, M['timber'])
        coin(M, 0.0, -0.55, G + 0.62, 0.1)
        flag(M, 1.1, 0.05, G + 0.95, 0.4)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.45))

    def tr6(M):      # Basar: Zelte um ein Kontor
        blk(M, -0.55, 0.55, 0.0, 0.9, E1, 'x', doors=[('s', 0.0, *DOOR)])
        E.tent(M, -1.3, -0.3, 0.55, 0.36, 'cloth_red', 'x')
        E.tent(M, 1.3, -0.3, 0.55, 0.36, 'cloth_blue', 'x')
        E.tent(M, -1.3, 0.7, 0.55, 0.36, 'canvas', 'x')
        E.tent(M, 1.3, 0.7, 0.55, 0.36, 'cloth_red', 'x')
        for x in (-1.3, 1.3):
            E.barrels(M, [(x, -0.62)], 0.07, 0.16)
        coin(M, 0.0, 0.5, G + 1.18, 0.12)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.05))

    def tr7(M):      # Wechselstube aus Stein mit Gittern und Münzschild
        E.stone_wall_block(M, -1.3, 1.3, -0.45, 0.55, 0.6)
        blk(M, -1.35, 1.35, -0.5, 0.6, E1 + 0.2, 'x', doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.4)])
        coin(M, 0.0, -0.56, G + 0.88, 0.17)
        for x in (-0.8, 0.8):
            for dx in (-0.08, 0.0, 0.08):
                F.beam((x + dx, -0.55, G + 0.2), (x + dx, -0.55, G + 0.5), 0.015, M['iron'], bevel=0)
        F.sack(M, 1.5, -0.4, 0.8)
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.52))

    def tr8(M):      # Tuchhändler: Warenballen, Farbbahnen, Vordach
        blk(M, -1.4, 1.0, -0.1, 0.9, E2 - 0.15, 'x', two=True, doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.4)])
        for i, m in enumerate(('cloth_red', 'cloth_blue', 'banner', 'canvas', 'cloth_red')):
            F.box(-1.15 + i * 0.5 - 0.0, -0.5, G, 0.2, 0.25, 0.18, M[m], bevel=0.01)
            F.box(-1.15 + i * 0.5, -0.5, G + 0.18, 0.2, 0.25, 0.12, M[m], bevel=0.01)
        for i, m in enumerate(('cloth_red', 'cloth_blue', 'banner')):
            with F.anim(f'cl_{i}', 'sway', pivot=(1.0 + 0.0, -0.3 + i * 0.1, G + 0.7), amp=0.2, period=2.0 + i * 0.4):
                F.rbox((1.35, -0.3 + i * 0.25, G + 0.4), (0.02, 0.18, 0.6), (0, 0, 0), M[m], bevel=0.002)
        F.beam((1.3, -0.4, G), (1.3, -0.4, G + 0.78), 0.04, M['timber'])
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.15))

    def tr9(M):      # Kaufmannshaus mit Lagerschuppen, Kran, Wagen
        blk(M, -1.5, 0.2, -0.3, 0.9, E2 - 0.1, 'x', two=True, doors=[('s', -0.6, *DOOR)])
        blk(M, 0.35, 1.6, 0.0, 0.8, E1, 'x', doors=[('s', 1.0, *DOOR)])
        coin(M, -0.6, -0.4, G + 1.0, 0.1) if False else None
        E.wagon(M, 0.5, -0.5)
        E.crane(M, 1.75, 0.3, 0.8, 0.5, math.pi)
        stall(M, -0.5, -0.65, 0.7, 0.3, 'fruit', 'cloth_blue')
        to_entrance(M, 4, 3, 's', 1, (-0.6, -0.35))

    def tr10(M):     # Kolonnaden-Markt: Steinbögen vorne, Stände dahinter
        blk(M, -1.5, 1.5, 0.1, 0.9, E1 + 0.2, 'x', doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.5)])
        for x in (-1.5, -0.75, 0.0, 0.75, 1.5):
            F.cyl(x, -0.45, G, 0.06, 0.06, 0.6, M['stone'], seg=10)
        F.box(0.0, -0.45, G + 0.6, 3.1, 0.18, 0.1, M['stone'], bevel=0.006)
        F.gable_roof(M, 0.0, -0.1, G + 0.7, 3.2, 1.2, 'x', M['roof'], oh=0.04, oe=0.1, pitch=40)
        for i, x in enumerate((-1.1, -0.35, 0.4, 1.1)):
            stall(M, x, -0.2, 0.55, 0.22, ('crate', 'sack', 'fruit', 'crate')[i], ('cloth_red', 'cloth_blue')[i % 2]) if False else None
        scales(M, 0.0, -0.62, G, 0.9)
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.55))

    CONCEPTS['trading_post'] = [
        ('Markthalle auf Pfosten', wrap(tr1)), ('Kaufhaus mit Waage-Schild', wrap(tr2)), ('Marktplatz mit Brunnen', wrap(tr3)),
        ('Handelshaus, Riesenwaage', wrap(tr4)), ('Zollhaus mit Schranke', wrap(tr5)), ('Basar mit Zelten', wrap(tr6)),
        ('Wechselstube aus Stein', wrap(tr7)), ('Tuchhändler', wrap(tr8)), ('Kaufmannshaus mit Kran', wrap(tr9)),
        ('Kolonnaden-Markt', wrap(tr10))]
    SIZES['trading_post'] = (4, 3)

    # ════════════════ HATCHERY (4 x 3) ════════════════
    def hn_eggs_in_front(M, y=-0.78, n=4, x0=-0.5, step=0.34):
        for i in range(n):
            E.egg(M, x0 + i * step, y, G, 0.08, glow=(i % 2 == 0))
        F.hay_scatter(M, x0 + step * (n - 1) / 2, y, 0.6, 14, 4)

    def ha1(M):      # Brutscheune mit grossem Ei-Rundfenster
        blk(M, -1.6, 1.6, -0.6, 0.6, E1 + 0.15, 'x', doors=[('s', 0.0, *DOOR)])
        E.egg(M, 0.0, -0.62, G + 0.62, 0.14, glow=True) if False else F.ellipsoid(0.0, -0.64, G + 0.68, 0.11, 0.02, 0.15, M['pane_glow'], egg=0.22)
        F.ellipsoid(0.0, -0.63, G + 0.68, 0.14, 0.012, 0.18, M['timber'], egg=0.22)
        hn_eggs_in_front(M, -0.85, 3, -0.9, 0.9)
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.45))

    def ha2(M):      # Ei-Kuppel aus Stein + Brutstube
        F.ellipsoid(0.0, 0.0, G, 0.95, 0.85, 0.9, M['stone'], seg=28, rings=16)
        F.ellipsoid(0.0, 0.0, G + 0.02, 0.98, 0.88, 0.2, M['stone_dk'], seg=28, rings=8)
        F.rbox((0.0, -0.84, G + 0.22), (0.3, 0.1, 0.44), (0, 0, 0), M['planks'], bevel=0.01)
        for k in range(8):
            a = math.radians(30 + k * 40)
            F.ellipsoid(math.cos(a) * 0.9, math.sin(a) * 0.8, G + 0.5, 0.08, 0.03, 0.1, M['pane_glow'])
        blk(M, 1.1, 1.8, -0.3, 0.5, E1, 'x', doors=[('s', 1.45, *DOOR)])
        E.egg(M, 0.0, 0.0, G + 0.86, 0.1, glow=True, spot=False)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.9))

    def ha3(M):      # Warmhaus mit grossem Kamin, Dampf, Eier in Körben
        blk(M, -1.3, 1.1, -0.5, 0.6, E1 + 0.2, 'x', doors=[('s', -0.4, *DOOR)])
        F.chimney(M, 0.9, 0.05, G + 1.1, 0.8)
        for i in range(3):
            F.ellipsoid(0.9 + 0.05 * i, 0.05, G + 1.9 + 0.17 * i, 0.1 + 0.03 * i, 0.1 + 0.03 * i, 0.07, M['plaster'])
        hn_eggs_in_front(M, -0.85, 4, 0.0, 0.3)
        F.hay_scatter(M, 1.55, -0.3, 0.3, 10, 6)
        to_entrance(M, 4, 3, 's', 1, (-0.4, -0.55))

    def ha4(M):      # Nestturm mit Nischen, in jeder ein Ei
        F.cyl(0.0, 0.0, G, 0.6, 0.5, 1.5, M['stone'], seg=12)
        for k in range(6):
            a = k * math.pi / 3 + 0.5
            for z in (0.45, 0.95):
                F.ellipsoid(math.cos(a) * 0.54, math.sin(a) * 0.54, G + z, 0.1, 0.05, 0.12, M['pane_glow'] if (k + int(z * 10)) % 2 else M['eggshell'], egg=0.2)
        F.cyl(0.0, 0.0, G + 1.5, 0.76, 0.02, 0.9, M['straw'], seg=12, uv=True)
        F.rbox((0.0, -0.58, G + 0.18), (0.26, 0.08, 0.36), (0, 0, 0), M['planks'], bevel=0.01)
        blk(M, 1.0, 1.8, -0.3, 0.5, E1, 'x', doors=[('s', 1.4, *DOOR)])
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.65))

    def ha5(M):      # Drei Stroh-Kuppeln (Bienenkorb-Nester) mit Brutstube
        blk(M, -0.4, 1.7, -0.3, 0.6, E1, 'x', doors=[('s', 0.4, *DOOR)])
        for i, x in enumerate((-1.45, -0.9, -1.2)):
            y = (-0.3, -0.3, 0.35)[i]
            F.ellipsoid(x, y, G, 0.28, 0.28, 0.38, M['straw'], seg=16, rings=10)
            E.egg(M, x, y - 0.27, G, 0.05, glow=True, spot=False)
        hn_eggs_in_front(M, -0.7, 3, 0.1, 0.45)
        to_entrance(M, 4, 3, 's', 2, (0.4, -0.35))

    def ha6(M):      # Offener Pavillon mit Nest-Tischen
        posts(M, -1.3, 1.3, -0.55, 0.55, G, G + 0.65, 0.07, mid_x=(0.0,))
        F.gable_roof(M, 0.0, 0.0, G + 0.65, 2.8, 1.5, 'x', M['straw'], oh=0.08, oe=0.1)
        for i, x in enumerate((-0.9, 0.0, 0.9)):
            F.box(x, 0.1, G, 0.6, 0.3, 0.2, M['planks'], bevel=0.005)
            for j in range(2):
                E.egg(M, x - 0.12 + j * 0.24, 0.1, G + 0.2, 0.06, glow=(i + j) % 2 == 0)
        F.hay_scatter(M, 0.0, -0.25, 1.0, 20, 3)
        F.hanging_sign if False else None
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.6))

    def ha7(M):      # Fachwerkhalle mit goldenem Ei auf dem First
        r = blk(M, -1.4, 1.4, -0.55, 0.55, E1 + 0.2, 'x', doors=[('s', 0.0, *DOOR)])
        F.ellipsoid(0.0, 0.0, r + 0.02, 0.15, 0.15, 0.2, M['gold2'], egg=0.2)
        F.chimney(M, -1.1, 0.0, r - 0.12, 0.5)
        hn_eggs_in_front(M, -0.85, 3, -0.7, 0.7)
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.45))

    def ha8(M):      # L-förmig: Brutstube + Küken-Gehege
        blk(M, -1.6, 0.2, -0.2, 1.0, E1 + 0.1, 'x', doors=[('s', -0.7, *DOOR)])
        C.fence_line(M, [(0.35, -0.75), (1.75, -0.75), (1.75, 0.95), (0.35, 0.95), (0.35, -0.75)], h=0.17, step=0.08)
        F.hay_scatter(M, 1.05, 0.1, 0.6, 24, 2)
        for (x, y) in ((0.8, 0.0), (1.2, 0.4), (1.4, -0.3), (0.9, 0.6)):
            F.ellipsoid(x, y, G + 0.06, 0.045, 0.045, 0.045, M['straw'])
        to_entrance(M, 4, 3, 's', 1, (-0.7, -0.25))

    def ha9(M):      # Wärme-Höhle: Erdhügel mit Bogenmund, leuchtendes Innere
        F.ellipsoid(0.0, 0.2, G, 1.5, 0.8, 0.8, M['stone_dk'], seg=30, rings=14)
        F.ellipsoid(0.0, 0.1, G, 1.45, 0.75, 0.75, M['sand'] if False else M['stone'], seg=30, rings=14)
        F.rbox((0.0, -0.62, G + 0.3), (0.7, 0.2, 0.6), (0, 0, 0), M['pane_glow'], bevel=0.02)
        F.rbox((0.0, -0.7, G + 0.32), (0.56, 0.05, 0.64), (0, 0, 0), M['stone_dk'], bevel=0.02) if False else None
        for x in (-0.38, 0.38):
            F.beam((x, -0.72, G), (x, -0.72, G + 0.58), 0.08, M['timber'])
        F.beam((-0.42, -0.72, G + 0.62), (0.42, -0.72, G + 0.62), 0.09, M['timber'])
        hn_eggs_in_front(M, -0.95, 4, -0.5, 0.34)
        to_entrance(M, 4, 3, 's', 2, (0.0, -0.8))

    def ha10(M):     # Glashalle: Eier im Gewächshaus-Licht
        posts(M, -1.4, 1.4, -0.55, 0.55, G, G + 0.6, 0.05, mid_x=(-0.7, 0.0, 0.7))
        F.box(0.0, 0.0, G, 2.8, 1.1, 0.12, M['stone_dk'], bevel=0.006)
        F.box(0.0, 0.0, G + 0.12, 2.76, 1.06, 0.5, M['glass'], bevel=0.003)
        F.gable_roof(M, 0.0, 0.0, G + 0.62, 2.9, 1.3, 'x', M['glass'], oh=0.02, oe=0.04, pitch=30)
        for i in range(5):
            E.egg(M, -1.1 + i * 0.55, 0.0, G + 0.12, 0.08, glow=i % 2 == 0)
        F.rbox((0.0, -0.57, G + 0.24), (0.3, 0.04, 0.44), (0, 0, 0), M['planks'], bevel=0.004)
        to_entrance(M, 4, 3, 's', 1, (0.0, -0.6))

    CONCEPTS['hatchery'] = [
        ('Brutscheune mit Ei-Fenster', wrap(ha1)), ('Stein-Eikuppel', wrap(ha2)), ('Warmhaus mit Kamin', wrap(ha3)),
        ('Nestturm', wrap(ha4)), ('Strohkuppel-Nester', wrap(ha5)), ('Pavillon mit Nesttischen', wrap(ha6)),
        ('Halle mit goldenem Ei', wrap(ha7)), ('L-Haus + Küken-Gehege', wrap(ha8)), ('Wärme-Höhle', wrap(ha9)),
        ('Glashalle', wrap(ha10))]
    SIZES['hatchery'] = (4, 3)

    # ════════════════ BREEDING HUT (4 x 4) ════════════════
    def pen(M, x0, x1, y0, y1, hay=True):
        C.fence_line(M, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], h=0.17, step=0.08)
        if hay:
            F.hay_scatter(M, (x0 + x1) / 2, (y0 + y1) / 2, min(x1 - x0, y1 - y0) / 2 - 0.05, 16, 5)

    def bz1(M):      # Zuchtstall mit zwei Boxen und Herz-Schild
        r = blk(M, -1.5, 1.5, 0.0, 1.5, E1 + 0.2, 'x', doors=[('s', 0.0, *DOOR)], skip=[('s', 0.0, 0.4)])
        heart(M, 's', 0.0, 0.0, G + 0.62, 0.22)
        pen(M, -1.8, -0.2, -1.6, -0.2)
        pen(M, 0.2, 1.8, -1.6, -0.2)
        E.barrels(M, [(-0.1, -0.7)], 0.07, 0.15) if False else None
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.02))

    def bz2(M):      # Rundstall mit Strohkegel + Auslauf
        F.cyl(-0.2, 0.3, G, 1.0, 0.95, 0.65, M['plaster'], seg=24)
        for k in range(12):
            a = k * math.pi / 6
            F.beam((-0.2 + math.cos(a) * 1.0, 0.3 + math.sin(a) * 1.0, G), (-0.2 + math.cos(a) * 1.0, 0.3 + math.sin(a) * 1.0, G + 0.65), 0.05, M['timber'])
        F.cyl(-0.2, 0.3, G + 0.65, 1.15, 0.04, 0.85, M['straw'], seg=24, uv=True)
        F.rbox((-0.2, -0.7, G + 0.22), (0.34, 0.06, 0.44), (0, 0, 0), M['planks'], bevel=0.008)
        heart(M, 's', -0.72, -0.2, G + 0.55, 0.16)
        pen(M, 0.9, 1.85, -1.7, 0.2)
        to_entrance(M, 4, 4, 's', 1, (-0.2, -0.75))

    def bz3(M):      # Zwillingshäuser mit überdachtem Durchgang
        blk(M, -1.7, -0.5, 0.0, 1.4, E1 + 0.1, 'y', doors=[('e', 0.7, *DOOR)])
        blk(M, 0.5, 1.7, 0.0, 1.4, E1 + 0.1, 'y', doors=[('w', 0.7, *DOOR)])
        F.gable_roof(M, 0.0, 0.7, G + 0.62, 1.4, 1.0, 'y', M['roof'], oh=0.03, oe=0.04) if False else None
        F.box(0.0, 0.7, G + 0.62, 1.1, 1.4, 0.1, M['timber'], bevel=0.006)
        heart(M, 's', 0.0, 0.0, G + 0.45, 0.2) if False else None
        pen(M, -1.8, -0.4, -1.5, -0.2)
        pen(M, 0.4, 1.8, -1.5, -0.2)
        to_entrance(M, 4, 4, 's', 1, (0.0, -0.1))

    def bz4(M):      # Scheune mit Heuboden-Luke, Heuhaufen, Auslauf
        blk(M, -1.5, 0.6, 0.1, 1.7, E2 - 0.15, 'x', two=True, doors=[('s', -0.4, *DOOR)])
        F.rbox((-0.45, 0.06, G + 1.0), (0.4, 0.04, 0.4), (0, 0, 0), M['planks'], bevel=0.004)
        F.beam((-0.45, 0.04, G + 1.35), (-0.45, -0.4, G + 1.35), 0.05, M['timber'])
        for (x, y) in ((1.25, 0.9), (1.3, 1.4)):
            F.ellipsoid(x, y, G, 0.3, 0.3, 0.4, M['straw'], seg=14, rings=9)
        pen(M, 0.9, 1.9, -1.8, 0.4)
        heart(M, 's', 0.1, 0.0, G + 0.5, 0.16) if False else None
        to_entrance(M, 4, 4, 's', 1, (-0.4, 0.05))

    def bz5(M):      # Mittelhaus mit zwei Nest-Flügeln, Herz-Laternen
        blk(M, -0.7, 0.7, 0.2, 1.5, E2 - 0.1, 'x', two=True, doors=[('s', 0.0, *DOOR)])
        blk(M, -1.8, -0.7, 0.3, 1.2, E1, 'y', doors=[])
        blk(M, 0.7, 1.8, 0.3, 1.2, E1, 'y', doors=[])
        heart(M, 's', 0.2, -0.45, G + 0.62, 0.2)
        for x in (-1.25, 1.25):
            F.hay_scatter(M, x, -0.3, 0.4, 10, 7)
            E.egg(M, x, -0.3, G, 0.07, glow=True, spot=False)
        to_entrance(M, 4, 4, 's', 1, (0.0, 0.18))

    def bz6(M):      # Hufeisen-Gehege um ein Haus
        blk(M, -0.8, 0.8, 0.3, 1.5, E1 + 0.2, 'x', doors=[('s', 0.0, *DOOR)])
        C.fence_line(M, [(-1.8, 1.8), (-1.8, -1.2), (-0.9, -1.2)], h=0.17, step=0.08)
        C.fence_line(M, [(1.8, 1.8), (1.8, -1.2), (0.9, -1.2)], h=0.17, step=0.08)
        C.fence_line(M, [(-1.8, 1.8), (1.8, 1.8)], h=0.17, step=0.08)
        F.hay_scatter(M, -1.3, 0.3, 0.5, 14, 2)
        F.hay_scatter(M, 1.3, 0.3, 0.5, 14, 3)
        C.trough(M, 1.3, -0.5, 0.5)
        heart(M, 's', 0.3, 0.0, G + 0.5, 0.15)
        to_entrance(M, 4, 4, 's', 1, (0.0, 0.28))

    def bz7(M):      # Langhaus mit vier Stallabteilen
        blk(M, -1.7, 1.7, 0.3, 1.3, E1 + 0.05, 'x', doors=[('s', -1.2, *DOOR), ('s', -0.4, *DOOR), ('s', 0.4, *DOOR), ('s', 1.2, *DOOR)], skip=[('s', -1.2, 0.3), ('s', -0.4, 0.3), ('s', 0.4, 0.3), ('s', 1.2, 0.3)])
        for x in (-1.2, -0.4, 0.4, 1.2):
            F.hay_scatter(M, x, 0.0, 0.25, 6, int(x * 10) + 20)
        heart(M, 's', 0.3, 0.0, G + 0.62, 0.16)
        to_entrance(M, 4, 4, 's', 2, (0.4, 0.28))

    def bz8(M):      # Reetgedeckte Langhütte + Tränke
        blk(M, -1.5, 1.2, 0.2, 1.4, E1 + 0.05, 'x', doors=[('s', -0.5, *DOOR)], roof='straw')
        C.trough(M, 1.35, -0.6, 0.6)
        pen(M, -1.8, -0.2, -1.6, -0.2)
        heart(M, 's', 0.2, 0.2, G + 0.5, 0.17)
        to_entrance(M, 4, 4, 's', 1, (-0.5, 0.15))

    def bz9(M):      # Haus mit Taubenschlag-Aufsatz (Paarungs-Turm)
        r = blk(M, -1.3, 1.3, 0.2, 1.4, E1 + 0.2, 'x', doors=[('s', 0.0, *DOOR)])
        F.box(0.0, 0.8, r - 0.05, 0.5, 0.5, 0.5, M['plaster'], bevel=0.006)
        for dx in (-0.12, 0.12):
            F.ellipsoid(dx, 0.54, r + 0.2, 0.05, 0.02, 0.07, M['timber'])
        F.gable_roof(M, 0.0, 0.8, r + 0.45, 0.6, 0.7, 'y', M['roof'])
        pen(M, -1.8, -0.2, -1.6, -0.1)
        pen(M, 0.2, 1.8, -1.6, -0.1)
        heart(M, 's', 0.2, 0.0, G + 0.5, 0.16) if False else None
        to_entrance(M, 4, 4, 's', 1, (0.0, 0.18))

    def bz10(M):     # Fachwerkstall 2 Geschosse mit Heukran + Futtertröge
        blk(M, -1.4, 1.0, 0.1, 1.6, E2, 'x', two=True, doors=[('s', -0.4, *DOOR)])
        F.beam((0.3, 0.05, G + 1.35), (0.3, -0.45, G + 1.35), 0.05, M['timber'])
        F.hay_bale(M, 0.3, -0.45, G + 0.5, 0.2, 0.2, 0.18) if False else None
        C.trough(M, 1.4, 0.7, 0.6, 1.57)
        pen(M, -1.8, -0.1, -1.7, -0.2)
        heart(M, 's', 0.1, 0.4, G + 0.5, 0.15) if False else None
        to_entrance(M, 4, 4, 's', 1, (-0.4, 0.05))

    CONCEPTS['breeding_hut'] = [
        ('Zuchtstall mit Boxen', wrap(bz1)), ('Rundstall mit Strohkegel', wrap(bz2)), ('Zwillingshäuser', wrap(bz3)),
        ('Scheune mit Heuboden', wrap(bz4)), ('Mittelhaus + Nestflügel', wrap(bz5)), ('Hufeisen-Gehege', wrap(bz6)),
        ('Langhaus mit Abteilen', wrap(bz7)), ('Reet-Langhütte', wrap(bz8)), ('Haus mit Taubenturm', wrap(bz9)),
        ('Fachwerkstall mit Heukran', wrap(bz10))]
    SIZES['breeding_hut'] = (4, 4)
