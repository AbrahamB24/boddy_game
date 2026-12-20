"""Ten concepts for the Large House as a TOWN HOUSE in the style of the user's
reference picture (2026-12-12): stone ground floor, a half-timbered upper part that
overhangs it (jetty), steep gables, St-Andrew's-cross braces, a hexagonal stair
tower with a pointed roof and a spire, dormers, shutters, a stone chimney.

Registered into building_mockups.CONCEPTS['large_house'] (the earlier set is
kept as 'large_house_town1'). Each concept has its own footprint, a window on
every side (generated per wing), a door in the stone base with ONE straight path
to the entrance point.
"""
import math


def register(CONCEPTS, SIZES, ns):
    F, C, G = ns.F, ns.C, ns.G
    DOOR = ns.DOOR
    COLS = ['teal', 'red', 'mustard']
    BASE_H = 0.72                     # the stone ground floor, like a full storey
    PITCH = 58.0                      # steep, like the picture

    # ── parts ───────────────────────────────────────────────
    def to_entrance(M, W, H, face, k, start, seed=3):
        ex, ey = F.entrance_point(W, H, face, k)
        F.cobble_path(M, [start, (ex, ey)], seed=seed)

    def arch_door(M, face, fixed, a, w=0.24, h=0.42):
        """A plank door in a stone arch on the base's face."""
        F.rbox(F.P(face, fixed, a, G + h / 2, 0.012), F.D(face, w + 0.07, 0.03, h + 0.04), (0, 0, 0),
               M['stone_dk'], bevel=0.003)
        F.rbox(F.P(face, fixed, a, G + h / 2, 0.03), F.D(face, w, 0.03, h), (0, 0, 0), M['planks'], bevel=0.004)
        for z in (0.3, 0.72):
            F.rbox(F.P(face, fixed, a, G + h * z, 0.05), F.D(face, w, 0.02, 0.03), (0, 0, 0), M['iron'], bevel=0)

    def xbrace(M, face, fixed, a0, a1, z0, z1, t=0.04):
        """St Andrew's cross in a panel."""
        off, _ = F.timber_off(face, fixed, t)
        for (p, q) in (((a0, z0), (a1, z1)), ((a0, z1), (a1, z0))):
            F.beam(F.P(face, fixed, p[0], p[1], off), F.P(face, fixed, q[0], q[1], off), t, M['timber'])

    def auto_wins(x0, x1, y0, y1, skip=(), step=0.62):
        """A window on every side: evenly spaced, two floors, no window where `skip`
        (face, a, half-width) says something stands."""
        w, wu, k = [], [], 0
        for face, (a0, a1) in (('s', (x0, x1)), ('n', (x0, x1)), ('e', (y0, y1)), ('w', (y0, y1))):
            n = max(1, int((a1 - a0 - 0.3) / step))
            for i in range(n):
                a = a0 + (a1 - a0) * (i + 0.5) / n
                if any(f == face and abs(a - s) < hw for f, s, hw in skip):
                    continue
                w.append((face, a, COLS[k % 3], k % 2 == 0))
                k += 1
                wu.append((face, a, COLS[(k + 1) % 3], k % 3 == 0))
        return w, wu

    def jetty(M, x0, x1, y0, y1, z, out=0.1):
        """Joist ends and a timber sill ring under an overhanging upper storey."""
        F.box((x0 + x1) / 2, (y0 + y1) / 2, z - 0.045, x1 - x0 + 0.02, y1 - y0 + 0.02, 0.045, M['timber'], bevel=0.004)
        n = int((x1 - x0) / 0.14)
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            F.rbox((x, y0 - out / 2 + 0.01, z - 0.07), (0.04, out + 0.02, 0.05), (0, 0, 0), M['timber'], bevel=0.003)
        m = int((y1 - y0) / 0.14)
        for i in range(m + 1):
            y = y0 + (y1 - y0) * i / m
            F.rbox((x1 + out / 2 - 0.01, y, z - 0.07), (out + 0.02, 0.04, 0.05), (0, 0, 0), M['timber'], bevel=0.003)

    def dormer(M, x, y, z, face='s', w=0.3):
        """A little gabled dormer with a window, on the roof slope facing `face`."""
        sy = -1 if face == 's' else 1
        F.box(x, y, z, w, 0.22, 0.3, M['plaster'], bevel=0.005)
        F.rbox((x, y + sy * 0.115, z + 0.15), (0.1, 0.02, 0.14), (0, 0, 0), M['pane_glow'], bevel=0)
        F.rbox((x - w / 4 - 0.01, y, z + 0.37), (w * 0.62, 0.3, 0.03), (0, math.radians(-42), 0), M['roof'], bevel=0.004)
        F.rbox((x + w / 4 + 0.01, y, z + 0.37), (w * 0.62, 0.3, 0.03), (0, math.radians(42), 0), M['roof'], bevel=0.004)

    def hex_tower(M, x, y, r, z0, h, cone=1.0, base=BASE_H):
        h, cone = h + 0.3, cone * 1.6        # taller, with a needle roof like the reference
        """A hexagonal stair tower: stone foot, a timber upper with X braces, a pointed
        roof with a spire. z0 = ground; the timber part runs from z0+base to z0+h."""
        F.cyl(x, y, z0, r + 0.03, r + 0.03, base, M['stone'], seg=6, bevel=0.0)
        F.cyl(x, y, z0 + base, r + 0.07, r + 0.07, 0.05, M['timber'], seg=6)
        F.cyl(x, y, z0 + base + 0.05, r, r, h - base - 0.05, M['plaster'], seg=6)
        zl, zh = z0 + base + 0.06, z0 + h
        zm = (zl + zh) / 2
        verts = [(x + r * 1.01 * math.cos(math.pi / 3 * k), y + r * 1.01 * math.sin(math.pi / 3 * k)) for k in range(6)]
        for (vx, vy) in verts:
            F.beam((vx, vy, zl), (vx, vy, zh), 0.045, M['timber'])
        for k in range(6):
            (ax, ay), (bx, by) = verts[k], verts[(k + 1) % 6]
            for z in (zl, zm, zh - 0.03):
                F.beam((ax, ay, z), (bx, by, z), 0.04, M['timber'])
            for (z0_, z1_) in ((zl, zm), (zm, zh)):
                F.beam((ax, ay, z0_), (bx, by, z1_), 0.03, M['timber'])
                F.beam((ax, ay, z1_), (bx, by, z0_), 0.03, M['timber'])
            if k in (0, 1, 2, 5):                      # the sides the camera sees
                mx, my = (ax + bx) / 2, (ay + by) / 2
                ang = math.pi / 3 * (k + 0.5)
                F.rbox((mx * 1.0 + 0.012 * math.cos(ang), my * 1.0 + 0.012 * math.sin(ang), zl + (zm - zl) * 0.55),
                       (0.02, 0.1, 0.16), (0, 0, ang), M['pane_glow'], bevel=0)
        F.cyl(x, y, zh, r * 1.3, 0.02, cone, M['roof'], seg=6, uv=True)
        F.cyl(x, y, zh + cone - 0.02, 0.012, 0.006, 0.28, M['iron'], seg=6)
        F.ellipsoid(x, y, zh + cone + 0.28, 0.02, 0.02, 0.025, M['gold'])

    def wing(M, x0, x1, y0, y1, axis='y', doors=(), skip=(), dormers=(), tall=1.5, chimney=None, x_panels=()):
        """Stone ground floor (inset), the jettied timber upper part with a steep roof,
        a window on every side. Returns the ridge height."""
        inset = 0.1
        bx0, bx1, by0, by1 = x0 + inset, x1 - inset, y0 + inset, y1 - inset
        F.box((bx0 + bx1) / 2, (by0 + by1) / 2, G, bx1 - bx0 + 0.04, by1 - by0 + 0.04, 0.08, M['stone_dk'], bevel=0.01)
        F.box((bx0 + bx1) / 2, (by0 + by1) / 2, G + 0.08, bx1 - bx0, by1 - by0, BASE_H - 0.08, M['stone'], bevel=0.01)
        for (face, a, w, h) in doors:
            fixed = {'s': by0, 'n': by1, 'e': bx1, 'w': bx0}[face]
            arch_door(M, face, fixed, a, w, h)
        # small barred window slits in the stone on every side
        for face, fixed, a in (('s', by0, bx0 + 0.3), ('n', by1, bx0 + 0.3), ('e', bx1, by0 + 0.3), ('w', bx0, by0 + 0.3)):
            if not any(d[0] == face and abs(d[1] - a) < 0.3 for d in doors):
                F.rbox(F.P(face, fixed, a, G + 0.27, 0.012), F.D(face, 0.07, 0.03, 0.14), (0, 0, 0), M['dark'] if 'dark' in M else M['iron'], bevel=0)
        z0 = G + BASE_H
        jetty(M, x0, x1, y0, y1, z0)
        w, wu = auto_wins(x0, x1, y0, y1, skip)
        r = ns.house(M, x0, x1, y0, y1, eave=z0 + tall, axis=axis, mid=True, z_base=z0, pitch=PITCH,
                     wins=w, wins_up=wu, doors=[], oh=0.14, oe=0.14)
        for (face, fixed, a0, a1, zl, zh) in x_panels:
            xbrace(M, face, fixed, a0, a1, zl, zh)
        for (x, y, face) in dormers:
            dormer(M, x, y, r - 0.5, face)
        if chimney:
            M_chim(M, chimney[0], chimney[1], r)
        return r

    def M_chim(M, x, y, r):
        ns.chim(M, x, y, r, 0.6)

    # 1 ── Eckturmhaus: two gables and a hexagonal tower in the notch (4 x 4) ─
    def th1(M):
        wing(M, -1.7, 0.1, -1.5, 1.0, 'y', doors=[('s', -0.5, 0.26, 0.44)], skip=[('e', -0.1, 2)],
             dormers=[(-0.8, -0.95, 's')], chimney=(-1.0, 0.5))
        wing(M, 0.1, 1.8, -0.2, 1.2, 'x', skip=[('w', 0.0, 2), ('s', 0.4, 0.45)], chimney=(1.4, 0.8))
        hex_tower(M, 0.4, -0.55, 0.5, G, 2.2, 1.2)
        to_entrance(M, 4, 4, 's', 1, (-0.5, -1.45))

    # 2 ── Turm in der Mitte, zwei Giebel (4 x 3) ───────────────
    def th2(M):
        wing(M, -1.9, -0.2, -0.9, 0.9, 'y', doors=[('s', -1.0, 0.26, 0.44)], skip=[('e', 0, 2)], dormers=[(-1.0, -0.5, 's')],
             chimney=(-1.3, 0.5))
        wing(M, 0.2, 1.9, -0.9, 0.9, 'y', skip=[('w', 0, 2)], dormers=[(1.1, -0.5, 's')], chimney=(1.5, 0.5))
        wing(M, -0.3, 0.3, -0.5, 0.9, 'y', skip=[])
        hex_tower(M, 0.0, -0.75, 0.48, G, 2.3, 1.3)
        to_entrance(M, 4, 3, 's', 1, (-1.0, -0.85))

    # 3 ── Hohes Turmhaus (3 x 3): one steep gable, a round-ish tower beside it ─
    def th3(M):
        wing(M, -1.2, 0.5, -1.0, 1.0, 'y', doors=[('s', -0.5, 0.26, 0.44)], skip=[('e', 0.3, 2)], dormers=[(-0.35, -0.6, 's')],
             tall=1.7, chimney=(-0.5, 0.6))
        hex_tower(M, 0.75, -0.7, 0.45, G, 2.5, 1.2)
        to_entrance(M, 3, 3, 's', 0, (-0.5, -0.95))

    # 4 ── Zwei Giebel mit grossem Erker in der Mitte (4 x 3) ──
    def th4(M):
        wing(M, -1.9, 1.9, -0.8, 0.8, 'x', doors=[('s', -0.5, 0.26, 0.44)], tall=1.4, skip=[('s', 0.0, 0.5)],
             dormers=[(-1.1, -0.62, 's'), (1.1, -0.62, 's')], chimney=(-0.9, 0.3))
        # the bay: a two-storey oriel in the middle of the front, with its own little roof
        F.box(0.0, -0.9, G + 0.5, 0.9, 0.3, 1.1, M['plaster'], bevel=0.008)
        for dx in (-0.45, 0.45):
            F.beam((dx, -1.0, G + 0.5), (dx, -1.0, G + 1.6), 0.05, M['timber'])
        F.rbox((0.0, -1.06, G + 0.95), (0.5, 0.02, 0.3), (0, 0, 0), M['pane_glow'], bevel=0)
        F.rbox((0.0, -1.06, G + 1.35), (0.5, 0.02, 0.2), (0, 0, 0), M['pane_glow'], bevel=0)
        F.rbox((0.0, -0.95, G + 1.68), (1.0, 0.45, 0.04), (math.radians(30), 0, 0), M['roof'], bevel=0.005)
        to_entrance(M, 4, 3, 's', 1, (-0.5, -0.85))

    # 5 ── Schmalhaus mit Dachreiter-Turm (3 x 3) ───────────────
    def th5(M):
        r = wing(M, -0.9, 0.9, -0.9, 0.9, 'y', doors=[('s', 0.0, 0.3, 0.46)], tall=1.7, chimney=(0.5, 0.4),
                 dormers=[(-0.45, -0.55, 's'), (0.45, -0.55, 's')])
        hex_tower(M, 0.0, 0.1, 0.4, G + 1.0, 1.9, 1.1, base=0.15)
        to_entrance(M, 3, 3, 's', 1, (0.0, -0.95))

    # 6 ── Torhaus: a passage through the stone floor (4 x 4) ─
    def th6(M):
        wing(M, -1.8, -0.4, -1.0, 1.4, 'y', doors=[('s', -1.1, 0.26, 0.44)], skip=[('e', 0, 2)], chimney=(-1.2, 0.9),
             dormers=[(-1.1, -0.6, 's')])
        wing(M, 0.6, 1.9, -1.0, 1.4, 'y', skip=[('w', 0, 2)], chimney=(1.4, 0.9), dormers=[(1.25, -0.6, 's')])
        # the bridge house over the passage: timber upper floor on stone piers
        F.box(0.1, -0.2, G + BASE_H, 1.1, 1.4, 0.04, M['timber'], bevel=0.004)
        r = ns.house(M, -0.4, 0.6, -0.9, 0.5, eave=G + BASE_H + 1.4, axis='x', mid=True, z_base=G + BASE_H, pitch=PITCH,
                     wins=[('s', 0.1, 'teal', True), ('n', 0.1, 'red', False), ('e', -0.2, 'mustard', False),
                           ('w', -0.2, 'teal', False)],
                     wins_up=[('s', 0.1, 'red', True), ('n', 0.1, 'teal', True)], doors=[])
        hex_tower(M, 0.1, -1.3, 0.4, G, 2.0, 1.1)
        F.cobble_path(M, [(0.1, -1.0), (0.1, 1.4)], seed=6)
        to_entrance(M, 4, 4, 's', 2, (0.1, -1.7))

    # 7 ── Giebelhaus mit Treppenturm hinten und Balkon (3 x 4) ─
    def th7(M):
        wing(M, -1.1, 0.9, -1.4, 1.0, 'y', doors=[('s', 0.0, 0.28, 0.45)], skip=[('w', 0.9, 0.6)],
             dormers=[(0.0, -1.0, 's')], chimney=(0.5, 0.4), tall=1.6)
        hex_tower(M, -1.1, 0.8, 0.42, G, 2.3, 1.1)
        # a small balcony on the front, over the door
        F.box(0.0, -1.58, G + BASE_H + 0.02, 0.8, 0.26, 0.05, M['timber'], bevel=0.004)
        for x in (-0.38, 0.38):
            F.beam((x, -1.68, G + BASE_H + 0.05), (x, -1.68, G + BASE_H + 0.3), 0.03, M['timber'])
        F.beam((-0.38, -1.68, G + BASE_H + 0.3), (0.38, -1.68, G + BASE_H + 0.3), 0.03, M['timber'])
        to_entrance(M, 3, 4, 's', 1, (0.0, -1.35))

    # 8 ── Handelshaus: two arched doors, wide jetty, three dormers (4 x 3) ─
    def th8(M):
        wing(M, -1.9, 1.9, -0.8, 0.8, 'x', doors=[('s', -1.0, 0.26, 0.44), ('s', 0.5, 0.3, 0.44)],
             dormers=[(-1.2, -0.62, 's'), (0.0, -0.62, 's'), (1.2, -0.62, 's')], chimney=(-0.6, 0.3), tall=1.4)
        to_entrance(M, 4, 3, 's', 2, (0.5, -0.75))

    # 9 ── Zunft-Wohnhaus: L, tower in the corner, garden and well (4 x 5) ─
    def th9(M):
        wing(M, -1.8, 0.2, -2.0, -0.2, 'x', doors=[('s', -0.5, 0.26, 0.44)], skip=[('e', -0.9, 2)], chimney=(-1.2, -1.4),
             dormers=[(-1.0, -1.82, 's')])
        wing(M, 0.2, 1.8, -2.0, 1.2, 'y', skip=[('w', -0.9, 2)], chimney=(1.4, 0.6), dormers=[(1.0, -1.6, 's')])
        hex_tower(M, 0.2, -2.0, 0.45, G, 2.4, 1.2)
        ns.fence(M, [(-1.8, 0.0), (-1.8, 2.3), (1.8, 2.3), (1.8, 1.25)], h=0.2)
        C.well(M, -0.9, 0.9)
        to_entrance(M, 4, 5, 's', 1, (-0.5, -2.0 + 0.1))

    # 10 ── Doppelturm-Haus (4 x 3) ──────────────────────────
    def th10(M):
        wing(M, -1.5, 1.5, -0.8, 0.8, 'y', doors=[('s', 0.5, 0.28, 0.45)], skip=[('s', -1.5, 0.6), ('s', 1.5, 0.6)],
             tall=1.6, dormers=[(0.0, -0.6, 's')], chimney=(-0.4, 0.3))
        hex_tower(M, -1.6, -0.75, 0.42, G, 2.2, 1.1)
        hex_tower(M, 1.6, -0.75, 0.42, G, 2.2, 1.1)
        to_entrance(M, 4, 3, 's', 2, (0.5, -0.75))

    CONCEPTS['large_house'] = [
        ('Eckturmhaus', th1, (4, 4)), ('Turm in der Mitte', th2, (4, 3)), ('Hohes Turmhaus', th3, (3, 3)),
        ('Grosser Erker', th4, (4, 3)), ('Dachreiter-Turmhaus', th5, (3, 3)), ('Torhaus', th6, (4, 4)),
        ('Treppenturm + Balkon', th7, (3, 4)), ('Handelshaus', th8, (4, 3)),
        ('Zunfthaus mit Garten', th9, (4, 5)), ('Doppelturm-Haus', th10, (4, 3)),
    ]
