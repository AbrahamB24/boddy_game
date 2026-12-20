"""Ten silhouettes for the Large House as a realistic TOWN HOUSE (user 2026-12-18, after
the new reference picture: stone ground floor, jettied half-timbered upper floors, steep
tiled gable roof). Every concept is built from the real kit (town_kit.wing), has a fenced
garden or yard and ONE straight path from the arched door to the entrance point.
Registered as building_mockups.CONCEPTS['large_house_v3'].
"""
import math


def register(CONCEPTS, SIZES, ns):
    import town_kit as T
    F, C, G = ns.F, ns.C, ns.G

    def chim(M, x, y, r):
        F.chimney(M, x, y, r - 0.12, 0.6)

    def path(M, W, H, k, x, y0):
        ex, ey = F.entrance_point(W, H, 's', k)
        F.cobble_path(M, [(x, y0), (ex, ey - 0.02)], seed=4)

    def ring(M, W, H, gate_x=None, inset=0.08, gate=0.17):
        """A picket fence round the plot with a gap for the path."""
        x, y = W / 2 - inset, H / 2 - inset
        gx = gate_x
        C.fence_line(M, [(gx - gate, -y), (-x, -y), (-x, y), (x, y), (x, -y), (gx + gate, -y)], h=0.18, step=0.08)
        for d in (-gate, gate):
            F.beam((gx + d, -y, G), (gx + d, -y, G + 0.26), 0.04, M['timber'], bevel=0.004)

    def garden(M, W, H, gx, front=0.4):
        """Herb beds either side of the path, bushes and flowers in the corners."""
        y = -H / 2 + 0.1
        C.herb_bed(M, gx - 0.95, gx - 0.32, y + 0.05, y + 0.3, 11)
        C.herb_bed(M, gx + 0.32, gx + 0.95, y + 0.05, y + 0.3, 12)
        F.bush(M, W / 2 - 0.2, H / 2 - 0.2, 0.17, 1, ['fl_white', 'fl_pink'])
        F.bush(M, -W / 2 + 0.2, H / 2 - 0.2, 0.15, 2)
        F.bush(M, W / 2 - 0.2, -H / 2 + 0.3, 0.13, 3, ['fl_yel'])
        F.flower_patch(M, gx - 0.6, y + 0.4, 5, ['fl_red', 'fl_yel'], 5, rx=0.25)

    def trough(M, x, y):
        F.box(x, y, G, 0.4, 0.2, 0.14, M['stone_dk'], bevel=0.012)
        F.box(x, y, G + 0.12, 0.32, 0.12, 0.04, M['water'], bevel=0.0)

    def wing(M, *a, pitch=50.0, **k):
        T.PITCH = pitch
        k.setdefault('snap_wins', True)
        return T.wing(M, *a, **k)

    # 1 ── Schmales Stadthaus, 3 Geschosse, Giebel zur Strasse (3x3) ─
    def h1(M):
        r = wing(M, -0.6, 0.6, -0.9, 0.9, 'y', doors=[('s', 0.0, 0.26, 0.44)], tall=2.0, pitch=54,
                 dormers=[(-0.3, 'e'), (0.4, 'e')])
        chim(M, 0.0, 0.5, r)
        ring(M, 3, 3, 0.0); garden(M, 3, 3, 0.0); path(M, 3, 3, 1, 0.0, -0.95)

    # 2 ── Breites Traufenhaus, 3 Gauben (4x3) ─
    def h2(M):
        r = wing(M, -1.6, 1.6, -0.55, 0.55, 'x', doors=[('s', 0.5, 0.26, 0.44)], tall=1.3,
                 dormers=[(-1.0, 's'), (0.0, 's'), (1.0, 's'), (-0.5, 'n'), (0.5, 'n')])
        chim(M, -1.0, 0.0, r); chim(M, 1.2, 0.0, r)
        ring(M, 4, 3, 0.5); garden(M, 4, 3, 0.5); path(M, 4, 3, 2, 0.5, -0.6)

    # 3 ── Haus mit Eckerker (3x3) ─
    def h3(M):
        r = wing(M, -0.65, 0.65, -0.8, 0.8, 'y', doors=[('s', 0.0, 0.26, 0.44)], tall=1.5)
        chim(M, 0.0, 0.4, r)
        T.dormer(M, -0.45, -0.8, G + T.BASE_H + 0.35, 's', w=0.5, hgt=0.75, depth=0.3)    # two-floor bay
        ring(M, 3, 3, 0.0); garden(M, 3, 3, 0.0); path(M, 3, 3, 1, 0.0, -0.85)

    # 4 ── Winkelhaus mit Innenhof und Brunnen (4x4) ─
    def h4(M):
        ra = wing(M, -1.6, 0.6, -1.0, -0.2, 'x', doors=[('s', -0.5, 0.26, 0.44)], tall=1.3,
                  skip=[('n', -1.1, 0.7)], dormers=[(-0.9, 's')])
        rb = wing(M, -1.6, -0.6, -0.2, 1.4, 'y', skip=[('s', -1.1, 0.7)], tall=1.3, dormers=[(0.6, 'e')])
        chim(M, 0.0, -0.6, ra); chim(M, -1.1, 0.9, rb)
        C.well(M, 0.2, 0.7)
        ring(M, 4, 4, -0.5); path(M, 4, 4, 1, -0.5, -1.05)
        F.bush(M, 1.4, -1.5, 0.15, 1, ['fl_white']); F.bush(M, 1.4, 1.5, 0.17, 2)
        C.herb_bed(M, 0.6, 1.5, -0.3, 0.1, 11)

    # 5 ── Haus mit Treppenturm hinten (3x3) ─
    def h5(M):
        r = wing(M, -0.65, 0.65, -0.9, 0.6, 'y', doors=[('s', 0.0, 0.26, 0.44)], tall=1.5, dormers=[(-0.2, 'w')])
        chim(M, 0.0, 0.1, r)
        T.hex_tower(M, 0.6, 0.65, 0.38, G, 2.1, 1.0, inside=[(-0.65, 0.65, -0.9, 0.6)])
        ring(M, 3, 3, 0.0); garden(M, 3, 3, 0.0); path(M, 3, 3, 1, 0.0, -0.95)

    # 6 ── Doppelhaus: zwei Häuser, verschieden hoch (4x3) ─
    def h6(M):
        ra = wing(M, -1.8, -0.15, -0.9, 0.9, 'y', doors=[('s', -1.5, 0.26, 0.44)], tall=1.1, dormers=[(0.2, 'w')])
        rb = wing(M, -0.1, 1.8, -0.7, 0.9, 'y', tall=1.7, pitch=54, dormers=[(0.3, 'e')],
                  doors=[('s', 1.2, 0.26, 0.44)])
        chim(M, -1.0, 0.4, ra); chim(M, 0.9, 0.4, rb)
        ring(M, 4, 3, -1.5); garden(M, 4, 3, -1.5); path(M, 4, 3, 0, -1.5, -0.95)

    # 7 ── Eckhaus mit Turm an der Ecke (3x3) ─
    def h7(M):
        r = wing(M, -0.9, 0.9, -0.6, 0.6, 'x', doors=[('s', 0.0, 0.26, 0.44)], tall=1.4, skip=[('s', 0.85, 0.5)],
                 dormers=[(-0.5, 's'), (-0.5, 'n')])
        chim(M, -0.4, 0.0, r)
        T.hex_tower(M, 0.85, -0.55, 0.4, G, 2.0, 1.0, inside=[(-0.9, 0.9, -0.6, 0.6)])
        ring(M, 3, 3, 0.0); garden(M, 3, 3, 0.0); path(M, 3, 3, 1, 0.0, -0.65)

    # 8 ── Kaufmannshaus: hoch, Vordach, Fässer (4x3) ─
    def h8(M):
        r = wing(M, -1.0, 1.0, -1.0, 0.9, 'y', doors=[('s', -0.5, 0.26, 0.44)], tall=2.3, pitch=52,
                 dormers=[(-0.3, 'e'), (0.4, 'e'), (-0.3, 'w'), (0.4, 'w')])
        chim(M, 0.0, 0.5, r)
        F.rbox((-0.5, -1.15, G + 0.62), (0.7, 0.4, 0.03), (math.radians(14), 0, 0), M['awning'], bevel=0.004)
        for x in (-0.82, -0.18):
            F.beam((x, -1.3, G), (x, -1.3, G + 0.6), 0.03, M['timber'])
        for i, (x, y) in enumerate(((0.9, -1.2), (1.1, -1.1), (1.0, -1.35))):
            F.barrel(M, x, y, r=0.07, h=0.17)
        ring(M, 4, 3, -0.5); path(M, 4, 3, 1, -0.5, -1.25)
        F.bush(M, -1.7, 1.2, 0.17, 1, ['fl_white']); F.bush(M, 1.7, 1.2, 0.17, 2)

    # 9 ── Haus am Hof: Mauer, Tor, Brunnen (4x4) ─
    def h9(M):
        r = wing(M, -1.2, 1.2, 0.0, 1.5, 'x', doors=[('s', -0.5, 0.26, 0.44)], tall=1.4, dormers=[(-0.8, 's'), (0.7, 's')])
        chim(M, -0.6, 0.75, r); chim(M, 0.9, 0.75, r)
        for (x0, x1, y0, y1) in ((-1.9, -0.8, -1.75, -1.75), (0.2, 1.9, -1.75, -1.75), (-1.9, -1.9, -1.75, 0.2), (1.9, 1.9, -1.75, 0.2)):
            F.box((x0 + x1) / 2, (y0 + y1) / 2, G, max(0.12, abs(x1 - x0)), max(0.12, abs(y1 - y0)), 0.3, M['stone'], bevel=0.01)
        for x in (-0.8, 0.2):                       # gate piers
            F.box(x, -1.75, G, 0.18, 0.18, 0.46, M['stone_dk'], bevel=0.01)
        C.well(M, 0.8, -0.7)
        path(M, 4, 4, 1, -0.5, -0.05)
        C.herb_bed(M, -1.7, -0.9, -1.5, -1.1, 11); F.bush(M, 1.6, -1.4, 0.17, 1, ['fl_pink'])

    # 10 ── Haupthaus mit niedrigem Anbau (4x3) ─
    def h10(M):
        r = wing(M, -1.4, 0.4, -0.8, 0.8, 'y', doors=[('s', -0.5, 0.26, 0.44)], tall=1.5, dormers=[(0.0, 'w')],
                 skip=[('e', 0.0, 0.6)])
        r2 = wing(M, 0.3, 1.7, -0.5, 0.5, 'x', tall=0.7, skip=[('w', 0.0, 0.6)], dormers=[])
        chim(M, -0.5, 0.4, r); chim(M, 1.2, 0.0, r2)
        trough(M, 0.9, -0.75)
        ring(M, 4, 3, -0.5); garden(M, 4, 3, -0.5); path(M, 4, 3, 1, -0.5, -0.85)

    CONCEPTS['large_house_v3'] = [
        ('Schmales 3-Geschoss-Haus', h1, (3, 3)), ('Breites Traufenhaus', h2, (4, 3)),
        ('Eckerker-Haus', h3, (3, 3)), ('Winkelhaus + Hof', h4, (4, 4)),
        ('Haus + Treppenturm', h5, (3, 3)), ('Doppelhaus', h6, (4, 3)),
        ('Eckhaus mit Turm', h7, (3, 3)), ('Kaufmannshaus', h8, (4, 3)),
        ('Haus am Hof', h9, (4, 4)), ('Haus mit Anbau', h10, (4, 3)),
    ]
