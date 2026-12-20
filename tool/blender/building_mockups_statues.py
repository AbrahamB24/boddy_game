"""Ten statue concepts for the Brood Farm's yard (user 2026-12-16): big stone monster
statues that show LOVE. Registered as 'statues' (2 x 2 tiles) in building_mockups.py:

    blender --background --python tool/blender/building_mockups.py -- statues <out_dir>

Every concept differs in COMPOSITION (pose, number, plinth, landmark), not just colour. All
stone, eyes glow teal, the heart glows pink (live elements in the game). Nothing floats: every
part touches the body or the plinth. The pieces stand on a plinth turned 45 degrees so that,
seen from the camera, a pair sits side by side.
"""
import math

import era1_common as E
from era1_common import G

R45 = math.pi / 4
U = (math.cos(R45), math.sin(R45))          # along the screen's horizontal
V = (-math.sin(R45), math.cos(R45))         # away from the camera


def register(CONCEPTS, SIZES, ns):
    F, C = E.F, E.C
    from buildings import breeding_hut as BH

    # ── helpers ─────────────────────────────────────────────
    def prep(M):
        import camp_kit
        for k_, v_ in camp_kit.mats().items():
            M.setdefault(k_, v_)
        E.extra_mats(M)
        M['egg_glow'] = F.plain('egg_glow', '#d8fff4', rough=0.25, bump=0.0, emit='#9ff0dc',
                                emit_strength=4.5, vary=0.0)
        M['heart_glow'] = F.plain('heart_glow', '#ff9db8', rough=0.3, bump=0.0, emit='#ff5f8f',
                                  emit_strength=2.6, vary=0.0)
        M['water_arc'] = F.plain('water_arc', '#8fd0f0', rough=0.1, bump=0.0, emit='#6ab8e8',
                                 emit_strength=0.8, vary=0.0)
        for k in ('mon_orange', 'mon_purple'):
            M.setdefault(k, M['stone']); M.setdefault(k + '_b', M['rock_cut'])
        M.setdefault('beak', M['stone_dk'])

    def at(x, y, a, b):                      # a along the screen's horizontal, b away from the camera
        return (x + U[0] * a + V[0] * b, y + U[1] * a + V[1] * b)

    def plinth(M, x, y, L=1.6, W=0.64, steps=3):
        z = 0.0
        for (l, w, h, mat) in ((L, W, 0.07, 'stone_dk'), (L - 0.14, W - 0.14, 0.07, 'stone'), (L - 0.08, W - 0.08, 0.035, 'rock_cut'))[:steps]:
            F.rbox((x, y, G + z + h / 2), (l, w, h), (0, 0, R45), M[mat], bevel=0.008)
            z += h
        return z

    def sit(M, x, y, rot, kind, s, z, name='st'):
        BH.hatchling(M, x, y, rot, kind, name, statue=True, s=s, z=z)

    def upright(M, x, y, z, rot, kind, s=2.0, lean=0.0, arms=0.0, open_arms=False):
        """A monster standing on its hind legs (stone), leaning forward by `lean` rad."""
        c, sn = math.cos(rot), math.sin(rot)
        cl, sl = math.cos(lean), math.sin(lean)
        body, belly, eye = M['stone'], M['rock_cut'], M['egg_glow']

        def p(dx, dz, dy=0.0):
            fx = dx * cl + dz * sl
            fz = -dx * sl + dz * cl
            return (x + (fx * c - dy * sn) * s, y + (fx * sn + dy * c) * s, G + z + fz * s)

        def Em(pt, rx, ry, rz, mat, **k):
            return F.ellipsoid(*pt, rx * s, ry * s, rz * s, mat, tilt=(0, lean, rot), **k)
        for sg in (-1, 1):
            Em(p(0.0, 0.07, sg * 0.05), 0.06, 0.04, 0.08, body, seg=10, rings=7)          # legs
            Em(p(0.03, 0.01, sg * 0.05), 0.07, 0.04, 0.02, body, seg=8, rings=5)          # feet
        Em(p(0, 0.26, 0), 0.095, 0.08, 0.16, body, seg=14, rings=9)                       # body
        Em(p(0.045, 0.25, 0), 0.06, 0.06, 0.12, belly, seg=12, rings=8)                   # belly
        Em(p(0.03, 0.47, 0), 0.08, 0.07, 0.07, body, seg=14, rings=9)                     # head
        Em(p(0.105, 0.455, 0), 0.04, 0.035, 0.03, body, seg=10, rings=7)                  # snout
        for sg in (-1, 1):
            Em(p(0.085, 0.49, sg * 0.04), 0.014, 0.012, 0.016, eye, seg=8, rings=6)       # glowing eyes
            if kind == 'orange':
                Em(p(0.0, 0.56, sg * 0.045), 0.02, 0.014, 0.04, body, seg=8, rings=6)     # ears
            else:
                Em(p(0.0, 0.55, sg * 0.04), 0.014, 0.014, 0.04, belly, seg=6, rings=5)    # horns
        Em(p(-0.13, 0.1, 0), 0.09, 0.03, 0.03, body if kind == 'orange' else belly, seg=10, rings=6)   # tail
        for sg in (-1, 1):                                                                # arms
            if open_arms:
                Em(p(0.09, 0.32, sg * 0.15), 0.025, 0.07, 0.025, body, seg=8, rings=6)
            else:
                Em(p(0.1 + arms * 0.05, 0.3 + arms * 0.02, sg * 0.1), 0.07, 0.024, 0.026, body, seg=8, rings=6)
        return p

    def heart(M, x, y, ztip, k=0.14, cell=0.035, mat='heart_glow', thick=0.07, hollow=0.0):
        """A solid (or, with hollow > 0, an outline) heart standing in the plane that faces the camera;
        its tip is at ztip."""
        def inside(xn, yn, sc=1.0):
            xs, ys = xn / sc, (yn - 0.3) / sc + 0.3
            return (xs * xs + ys * ys - 1) ** 3 - xs * xs * ys ** 3 <= 0
        step = cell / k
        n = int(1.3 / step)
        for i in range(-n, n + 1):
            for j in range(-int(1.15 / step), int(1.4 / step) + 1):
                xn, yn = i * step, j * step
                if not inside(xn, yn):
                    continue
                if hollow and inside(xn, yn, 1.0 - hollow):
                    continue
                px, py = at(x, y, xn * k, 0)
                F.rbox((px, py, ztip + (yn + 1.0) * k), (cell, thick, cell), (0, 0, R45), M[mat], bevel=0.004)

    # ── the ten concepts ────────────────────────────────────
    def s1_nuzzle(M):
        """Stirn an Stirn: two big sitting monsters nuzzle, a small glowing heart in the V of their heads."""
        prep(M)
        plinth(M, 0, 0, 1.6, 0.64)
        z = 0.175
        sit(M, *at(0, 0, -0.48, 0), R45, 'orange', 3.0, z)
        sit(M, *at(0, 0, 0.48, 0), R45 + math.pi, 'purple', 3.0, z)
        heart(M, 0, 0, G + z + 0.52, 0.14, 0.035)

    def s2_heartpedestal(M):
        """Herz-Sockel: a big stone heart in the middle (the plinth's centrepiece), a monster leaning on each lobe."""
        prep(M)
        plinth(M, 0, 0, 1.7, 0.64, 2)
        z = 0.14
        heart(M, 0, 0, G + z, 0.26, 0.05, 'stone', 0.2)
        sit(M, *at(0, 0, -0.62, 0.0), R45, 'orange', 2.6, z)
        sit(M, *at(0, 0, 0.62, 0.0), R45 + math.pi, 'purple', 2.6, z)
        heart(M, *at(0, 0, 0, -0.11), G + z + 0.12, 0.11, 0.03, 'heart_glow', 0.03)

    def s3_parent(M):
        """Eltern und Kind: a huge drake sits, bows its head to a small fox kit between its paws."""
        prep(M)
        plinth(M, 0, 0, 1.7, 0.7)
        z = 0.175
        sit(M, *at(0, 0, -0.55, 0), R45, 'purple', 3.8, z)
        sit(M, *at(0, 0, 0.42, 0), R45 + math.pi, 'orange', 1.9, z)
        heart(M, *at(0, 0, 0.42, 0), G + z + 0.5, 0.09, 0.025)

    def s4_arch(M):
        """Liebes-Bogen: two monsters stand on hind legs, lean until their heads meet; a glowing heart is the keystone."""
        prep(M)
        plinth(M, 0, 0, 1.7, 0.55)
        z = 0.175
        for sg, kind in ((-1, 'orange'), (1, 'purple')):
            x, y = at(0, 0, sg * 0.52, 0)
            upright(M, x, y, z, R45 if sg < 0 else R45 + math.pi, kind, s=2.0, lean=0.42, arms=1.0)
        heart(M, 0, 0, G + z + 0.92, 0.12, 0.03)

    def s5_dance(M):
        """Tanzpaar: two monsters on hind legs hold paws and turn; one stands taller, a heart between the paws below."""
        prep(M)
        plinth(M, 0, 0, 1.5, 0.7)
        z = 0.175
        x1, y1 = at(0, 0, -0.34, 0.12)
        x2, y2 = at(0, 0, 0.34, -0.12)
        upright(M, x1, y1, z, R45 - 0.5, 'orange', s=2.1, lean=0.12, arms=1.0)
        upright(M, x2, y2, z, R45 + math.pi - 0.5, 'purple', s=2.3, lean=0.12, arms=1.0)
        heart(M, 0, 0, G + z + 0.5, 0.1, 0.03)

    def s6_nest(M):
        """Nest-Hüter: a low stone heart as a nest wall, a big glowing egg inside, two monsters nestle against the egg."""
        prep(M)
        plinth(M, 0, 0, 1.9, 0.95, 2)
        z = 0.14
        heart(M, 0, 0, G + z, 0.3, 0.05, 'stone', 0.14, hollow=0.45)
        x, y = at(0, 0, 0, -0.05)
        F.ellipsoid(x, y, G + z + 0.3, 0.18, 0.18, 0.26, M['egg_glow'], egg=0.18)
        sit(M, *at(0, 0, -0.62, 0.0), R45, 'orange', 2.5, z)
        sit(M, *at(0, 0, 0.62, 0.0), R45 + math.pi, 'purple', 2.5, z)

    def s7_fountain(M):
        """Brunnen der Liebe: a round basin, the two monsters sit on its rim and shoot water arcs that meet in a heart-shaped drop."""
        prep(M)
        F.cyl(0, 0, G, 0.75, 0.75, 0.1, M['stone_dk'], seg=32)
        F.cyl(0, 0, G + 0.1, 0.7, 0.7, 0.07, M['stone'], seg=32)
        F.cyl(0, 0, G + 0.15, 0.58, 0.58, 0.03, M['water'], seg=32)
        z = 0.17
        for sg, kind in ((-1, 'orange'), (1, 'purple')):
            x, y = at(0, 0, sg * 0.42, 0)
            rot = R45 if sg < 0 else R45 + math.pi
            sit(M, x, y, rot, kind, 2.3, z)
            mx = x + math.cos(rot) * 0.15 * 2.3
            my = y + math.sin(rot) * 0.15 * 2.3
            mz = G + z + 0.14 * 2.3
            ax, ay, az = 0.0, 0.0, G + z + 0.95
            prev = (mx, my, mz)
            for i in range(1, 13):                           # a parabola from the mouth up to the apex above the middle
                t = i / 12
                pt = (mx + (ax - mx) * t, my + (ay - my) * t, mz + (az - mz) * (1 - (1 - t) ** 2))
                F.beam(prev, pt, 0.014, M['water_arc'], bevel=0)
                prev = pt
        F.cyl(0, 0, G + 0.15, 0.04, 0.04, 0.85, M['stone'], seg=12)       # the column carrying the heart
        heart(M, 0, 0, G + z + 0.95, 0.1, 0.03)

    def s8_hug(M):
        """Umarmung: a huge upright drake wraps its arms and wings round a small fox, a heart glows on its chest."""
        prep(M)
        plinth(M, 0, 0, 1.5, 0.75)
        z = 0.175
        bx, by = at(0, 0, -0.2, 0)
        upright(M, bx, by, z, R45, 'purple', s=2.6, lean=0.06, arms=2.0)
        fx, fy = at(0, 0, 0.42, 0)
        upright(M, fx, fy, z, R45 + math.pi, 'orange', s=1.5, lean=0.08, arms=1.0)
        for sg in (-1, 1):                                    # wings folded round the small one
            x, y = at(0, 0, 0.0, sg * 0.3)
            F.ellipsoid(x, y, G + z + 0.55, 0.45, 0.07, 0.5, M['rock_cut'], seg=14, rings=9, tilt=(0, 0, R45 + sg * 0.5))

    def s9_column(M):
        """Denkmal auf Säule: a tall column, the nuzzling pair on top, a glowing heart relief on the column's face."""
        prep(M)
        plinth(M, 0, 0, 1.0, 1.0, 2)
        F.cyl(0, 0, G + 0.14, 0.3, 0.26, 0.66, M['stone'], seg=24)
        F.cyl(0, 0, G + 0.8, 0.36, 0.36, 0.06, M['rock_cut'], seg=24)
        z = 0.86
        sit(M, *at(0, 0, -0.3, 0), R45, 'orange', 2.0, z)
        sit(M, *at(0, 0, 0.3, 0), R45 + math.pi, 'purple', 2.0, z)
        px, py = at(0, 0, 0, -0.27)
        # the relief sits on the camera-facing side of the column
        heart(M, *at(0, 0, 0, -0.27), G + 0.28, 0.12, 0.03, 'heart_glow', 0.04)

    def s10_gate(M):
        """Herz-Tor: a tall hollow stone heart stands like a gate, a monster sits at each side and leans on it."""
        prep(M)
        plinth(M, 0, 0, 1.9, 0.6, 2)
        z = 0.14
        heart(M, 0, 0, G + z, 0.36, 0.05, 'stone', 0.16, hollow=0.42)
        sit(M, *at(0, 0, -0.78, 0.0), R45, 'orange', 2.4, z)
        sit(M, *at(0, 0, 0.78, 0.0), R45 + math.pi, 'purple', 2.4, z)
        heart(M, 0, 0, G + z + 0.34, 0.07, 0.022, 'heart_glow', 0.12)

    CONCEPTS['statues'] = [
        ('Stirn an Stirn', s1_nuzzle), ('Herz-Sockel', s2_heartpedestal), ('Eltern und Kind', s3_parent),
        ('Liebes-Bogen', s4_arch), ('Tanzpaar', s5_dance), ('Nest-Hüter', s6_nest),
        ('Brunnen der Liebe', s7_fountain), ('Umarmung', s8_hug), ('Denkmal auf Säule', s9_column),
        ('Herz-Tor', s10_gate),
    ]
    SIZES['statues'] = (1.5, 1.5)
