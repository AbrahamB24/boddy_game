"""Ten crate designs (user 2026-12-13: 'Die Kisten gefallen mir noch immer nicht'). Registered as
'crates'; each concept shows ONE big crate (to judge the design) and a small stack at the
size they have in the game, so both reads can be compared."""
import math


def register(CONCEPTS, SIZES, ns):
    F, G = ns.F, ns.G

    def mats(M):
        M.setdefault('crate', F.plain('crate', '#c9a062', rough=0.85, bump=0.3, bump_scale=90))
        M['crate_dk'] = F.plain('crate_dk', '#7a4a26', rough=0.85, bump=0.3, bump_scale=90)
        M['crate_blue'] = F.plain('crate_blue', '#3d6fa8', rough=0.8, bump=0.2)
        M['crate_wh'] = F.plain('crate_wh', '#f1ead8', rough=0.8, bump=0.1)
        M['crate_red'] = F.plain('crate_red', '#b8402a', rough=0.8, bump=0.2)
        M['rope'] = F.plain('rope', '#c8aa6a', rough=0.95, bump=0.5, bump_scale=200)
        M['sack'] = F.plain('sack', '#bda27a', rough=0.95, bump=0.5, bump_scale=120)
        M['apple'] = F.plain('apple', '#c8352a', rough=0.5, bump=0.1)
        M['coin_y'] = F.plain('coin_y', '#ffd23a', rough=0.4, metal=0.5, bump=0)

    def rb_(M, c, size, mat, rot=0.0, bevel=0.003):
        F.rbox(c, size, (0, 0, rot), M[mat], bevel=bevel)

    # 1 classic: light planks, dark frame, X braces
    def c1(M, x, y, s, z):
        F.crate(M, x, y, s, 0.0, z=z)

    # 2 slatted: horizontal slats with dark gaps, four posts
    def c2(M, x, y, s, z):
        h = s / 2
        rb_(M, (x, y, z + s / 2), (s - 0.02, s - 0.02, s - 0.02), 'crate_dk')
        n = 5
        for i in range(n):
            zz = z + s * (i + 0.5) / n
            for sg in (-1, 1):
                rb_(M, (x + sg * (h - 0.005), y, zz), (0.014, s, s / n * 0.72), 'crate')
                rb_(M, (x, y + sg * (h - 0.005), zz), (s, 0.014, s / n * 0.72), 'crate')
        pw = max(0.022, s * 0.14)
        for su in (-1, 1):
            for sv in (-1, 1):
                rb_(M, (x + su * (h - pw / 2), y + sv * (h - pw / 2), z + s / 2), (pw, pw, s), 'timber')

    # 3 low open apple crate, vertical slats, filled with apples
    def c3(M, x, y, s, z):
        hh = s * 0.62
        h = s / 2
        for sg in (-1, 1):
            n = 6
            for i in range(n):
                u = -h + s * (i + 0.5) / n
                rb_(M, (x + sg * (h - 0.005), y + u, z + hh / 2), (0.012, s / n * 0.78, hh), 'crate')
                rb_(M, (x + u, y + sg * (h - 0.005), z + hh / 2), (s / n * 0.78, 0.012, hh), 'crate')
        rb_(M, (x, y, z + 0.01), (s - 0.01, s - 0.01, 0.02), 'crate_dk')
        for (u, v) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            rb_(M, (x + u * (h - 0.012), y + v * (h - 0.012), z + hh / 2), (0.026, 0.026, hh), 'timber')
        for i in range(3):
            for j in range(3):
                F.ellipsoid(x - h * 0.55 + i * h * 0.55, y - h * 0.55 + j * h * 0.55, z + hh - 0.005, s * 0.15, s * 0.15, s * 0.13, M['apple'], seg=10, rings=6)

    # 4 chest: arched lid, iron bands, lock
    def c4(M, x, y, s, z):
        bh = s * 0.62
        rb_(M, (x, y, z + bh / 2), (s, s * 0.78, bh), 'crate_dk', bevel=0.004)
        F.cyl(x, y, z + bh, s * 0.39, s * 0.39, s * 0.3, M['crate_dk'], seg=24) if False else None
        F.ellipsoid(x, y, z + bh, s / 2, s * 0.39, s * 0.32, M['crate_dk'], seg=20, rings=8)
        for u in (-0.3, 0.3):
            rb_(M, (x + u * s, y, z + bh / 2), (s * 0.09, s * 0.8, bh + 0.004), 'iron', bevel=0.001)
            F.ellipsoid(x + u * s, y, z + bh, s * 0.05, s * 0.4, s * 0.33, M['iron'], seg=16, rings=6)
        rb_(M, (x, y - s * 0.4, z + bh * 0.85), (s * 0.1, 0.012, s * 0.14), 'gold2', bevel=0.001)

    # 5 lidded crate with rope handles and a coin stamp
    def c5(M, x, y, s, z):
        h = s / 2
        rb_(M, (x, y, z + s * 0.45), (s - 0.01, s - 0.01, s * 0.9), 'crate')
        rb_(M, (x, y, z + s * 0.93), (s + 0.025, s + 0.025, s * 0.14), 'crate_dk')
        for sg in (-1, 1):
            F.ellipsoid(x + sg * (h + 0.002), y, z + s * 0.62, 0.008, s * 0.2, s * 0.05, M['rope'], seg=10, rings=6)
        F.ellipsoid(x, y - h - 0.001, z + s * 0.45, s * 0.2, 0.006, s * 0.2, M['coin_y'], seg=18, rings=6)
        F.box(x - s * 0.04, y - h - 0.004, z + s * 0.45 - s * 0.04, s * 0.08, 0.004, s * 0.08, M['crate_dk'], bevel=0)

    # 6 iron-bound dark crate with corner brackets
    def c6(M, x, y, s, z):
        h = s / 2
        rb_(M, (x, y, z + s / 2), (s, s, s), 'crate_dk')
        for sg in (-1, 1):
            rb_(M, (x + sg * (h + 0.001), y, z + s / 2), (0.008, s * 1.0, s * 0.12), 'iron', bevel=0)
            rb_(M, (x, y + sg * (h + 0.001), z + s / 2), (s * 1.0, 0.008, s * 0.12), 'iron', bevel=0)
            for zz in (z + s * 0.08, z + s * 0.92):
                rb_(M, (x + sg * (h + 0.001), y, zz), (0.008, s, s * 0.07), 'iron', bevel=0)
                rb_(M, (x, y + sg * (h + 0.001), zz), (s, 0.008, s * 0.07), 'iron', bevel=0)
        for (u, v) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            for zz in (z + s * 0.06, z + s * 0.94):
                F.ellipsoid(x + u * (h - 0.01), y + v * (h - 0.01), zz, 0.012, 0.012, 0.012, M['gold2'], seg=8, rings=5)

    # 7 painted crate: blue with a white stripe and a red band
    def c7(M, x, y, s, z):
        h = s / 2
        rb_(M, (x, y, z + s / 2), (s, s, s), 'crate_blue')
        for sg in (-1, 1):
            rb_(M, (x + sg * (h + 0.001), y, z + s / 2), (0.006, s * 0.98, s * 0.2), 'crate_wh', bevel=0)
            rb_(M, (x, y + sg * (h + 0.001), z + s / 2), (s * 0.98, 0.006, s * 0.2), 'crate_wh', bevel=0)
            rb_(M, (x + sg * (h + 0.002), y, z + s / 2), (0.006, s * 0.98, s * 0.06), 'crate_red', bevel=0)
            rb_(M, (x, y + sg * (h + 0.002), z + s / 2), (s * 0.98, 0.006, s * 0.06), 'crate_red', bevel=0)
        for (u, v) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            rb_(M, (x + u * (h - 0.01), y + v * (h - 0.01), z + s / 2), (0.022, 0.022, s), 'timber')

    # 8 shallow wide fish/wine crate: vertical slats, straw sticking out
    def c8(M, x, y, s, z):
        hh = s * 0.5
        W = s * 1.3
        h = W / 2
        rb_(M, (x, y, z + 0.01), (W - 0.01, s - 0.01, 0.02), 'crate_dk')
        n = 7
        for i in range(n):
            u = -h + W * (i + 0.5) / n
            rb_(M, (x + u, y - s / 2 + 0.005, z + hh / 2), (W / n * 0.8, 0.012, hh), 'crate')
            rb_(M, (x + u, y + s / 2 - 0.005, z + hh / 2), (W / n * 0.8, 0.012, hh), 'crate')
        for sg in (-1, 1):
            rb_(M, (x + sg * (h - 0.005), y, z + hh / 2), (0.014, s, hh), 'crate')
        rb_(M, (x, y, z + hh * 0.9), (W - 0.03, s - 0.03, hh * 0.35), 'straw', bevel=0.01)
        for sg in (-1, 1):
            rb_(M, (x + sg * h * 0.5, y - s / 2 - 0.002, z + hh), (W * 0.46, 0.012, 0.016), 'timber')

    # 9 heavy timber crate with recessed panels and an overhanging lid
    def c9(M, x, y, s, z):
        h = s / 2
        pw = s * 0.2
        rb_(M, (x, y, z + s * 0.42), (s - 0.02, s - 0.02, s * 0.84), 'crate_dk')
        for sg in (-1, 1):
            rb_(M, (x + sg * (h - 0.007), y, z + s * 0.42), (0.012, s - pw * 1.1, s * 0.84 - pw * 1.1), 'crate')
            rb_(M, (x, y + sg * (h - 0.007), z + s * 0.42), (s - pw * 1.1, 0.012, s * 0.84 - pw * 1.1), 'crate')
        for (u, v) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            rb_(M, (x + u * (h - pw / 2), y + v * (h - pw / 2), z + s * 0.42), (pw, pw, s * 0.84), 'timber')
        rb_(M, (x, y, z + s * 0.92), (s + 0.04, s + 0.04, s * 0.16), 'timber', bevel=0.004)
        rb_(M, (x, y, z + s * 1.0), (s * 0.5, s * 0.1, s * 0.05), 'crate_dk')

    # 10 sack-cloth cover lashed with rope over an open crate
    def c10(M, x, y, s, z):
        h = s / 2
        rb_(M, (x, y, z + s * 0.4), (s, s, s * 0.8), 'crate')
        for (u, v) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            rb_(M, (x + u * (h - 0.012), y + v * (h - 0.012), z + s * 0.4), (0.026, 0.026, s * 0.8), 'timber')
        F.ellipsoid(x, y, z + s * 0.78, s * 0.54, s * 0.54, s * 0.26, M['sack'], seg=18, rings=8)
        for sg in (-1, 1):
            rb_(M, (x + sg * s * 0.18, y, z + s * 0.8), (0.014, s * 1.0, s * 0.5), 'rope', bevel=0.004)
        for sg in (-1, 1):
            rb_(M, (x + sg * (h + 0.004), y, z + s * 0.5), (0.008, s * 0.98, 0.016), 'rope', bevel=0)
            rb_(M, (x, y + sg * (h + 0.004), z + s * 0.5), (s * 0.98, 0.008, 0.016), 'rope', bevel=0)

    designs = [
        ('Klassisch Plankenkiste mit Kreuzstreben', c1), ('Lattenkiste', c2), ('Offene Apfelkiste', c3),
        ('Truhe mit Eisenbändern', c4), ('Deckelkiste mit Seilgriffen und Münze', c5),
        ('Eisenbeschlagene Kiste', c6), ('Bemalte Kiste blau-weiss', c7),
        ('Flache Fischkiste mit Stroh', c8), ('Schwere Balkenkiste mit Füllungen', c9),
        ('Kiste mit Sack-Abdeckung', c10),
    ]

    def make(fn):
        def run(M):
            mats(M)
            F.box(0, 0, G - 0.01, 1.6, 1.0, 0.01, M['stone_dk'] if 'stone_dk' in M else M['planks'], bevel=0)
            fn(M, -0.35, 0.0, 0.42, G)                                   # one big crate to judge the design
            for (dx, dy, k) in ((0.35, 0.12, 0.2), (0.62, 0.12, 0.2), (0.35, -0.12, 0.2), (0.62, -0.12, 0.2)):
                fn(M, dx, dy, k, G)                                      # the size they have in the game
            fn(M, 0.485, 0.0, 0.17, G + 0.2)
        return run

    CONCEPTS['crates'] = [(name, make(fn), (2, 2)) for name, fn in designs]
    SIZES['crates'] = (2, 2)
