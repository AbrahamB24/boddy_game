"""Standard waving flag and fountain spray for EVERY building (user 2026-12-23, picks: flag 1 'Klassisch',
fountain 2 'Zwei Schalen'). Both are flip-books: the app plays the poses back and forth (AnimKind.frame),
so the cloth really waves and the water really arcs instead of shearing.

    wave_flag(M, name, x, y, z_top, ...)   pole NOT included (the building owns it): only the cloth, hanging
                                           from z_top, streaming toward +x. Pole stays still, cloth waves.
    spray(M, x, y, z_land, emitters, ...)  droplets on gravity parabolas; emitter = (x, y, z, az, vh, vz, n)
                                           relative to (x, y), z in absolute authoring coordinates.
"""
import math
import os

import fw_kit as F
from pro_kit import G

ONLY = os.environ.get('KIT_POSE')     # preview: build just this pose (the sheet bake separates them itself)
SW = 0.03                      # one cloth strip / one emblem cell, in tiles
GRAV = 3.2                     # tiles per second squared


def wave_flag(M, name, x, y, z_top, L=0.5, h=0.3, mat='banner', poses=10, period=3.4,
              amp=0.05, emblem=True):
    n = max(4, round(L / SW))
    e0 = max(1, round(n * 0.22))
    for p in range(poses):
        if ONLY is not None and p != int(ONLY) % poses:
            continue
        ph = math.tau * p / (poses - 1)
        with F.anim(f'{name}_{p}', 'frame', pivot=(x, y, G), period=period, extra=(p, poses)):
            def off(i):
                f = i / n
                a = ph - i * 0.42
                return math.cos(a) * 0.03 * f, math.sin(a) * amp * f
            for i in range(n):
                dy, dz = off(i)
                F.box(x + 0.02 + i * SW + SW / 2, y + dy, z_top - h + dz, SW, 0.02, h, M[mat], bevel=0)
            if not emblem:
                continue
            for c in range(5):
                dy, dz = off(e0 + c)
                for r in range(5):
                    edge = c in (0, 4) or r in (0, 4)
                    cross = c == 2 or r == 2
                    mt = M['timber'] if (edge or cross) else M['gold']
                    F.box(x + 0.02 + (e0 + c) * SW + SW / 2, y + dy - 0.018,
                          z_top - h / 2 + (r - 2.5) * SW + dz, SW, 0.016, SW, mt, bevel=0)


def spray(M, x, y, z_land, emitters, name='spray', poses=8, period=2.6, mat='water', size=0.032):
    for p in range(poses):
        if ONLY is not None and p != int(ONLY) % poses:
            continue
        ph = p / poses
        with F.anim(f'{name}_{p}', 'frame', pivot=(x, y, G), period=period, extra=(p, poses)):
            for (ex, ey, ez, az, vh, vz, n) in emitters:
                T = (vz + math.sqrt(vz * vz + 2 * GRAV * max(0.0, ez - z_land))) / GRAV
                for j in range(n):
                    tau = ((ph + j / n) % 1.0) * T
                    px_ = ex + math.cos(az) * vh * tau
                    py_ = ey + math.sin(az) * vh * tau
                    pz = ez + vz * tau - 0.5 * GRAV * tau * tau
                    if pz < z_land:
                        continue
                    s = size * (1.25 if j % 2 else 1.0)
                    F.box(x + px_, y + py_, pz, s, s, s, M[mat], bevel=0)


def ripple_water(M, shape, name, cx, cy, z, sx, sy, poses=4, period=6.0, seed=1, n=9):
    """Animated water surface like the map's: the caller builds the water body; this adds pale ripple
    strips on top (z = water top) that drift in `poses` flip-book frames, crossfaded smoothly.
    shape 'rect' (sx, sy = size) or 'round' (sx = radius)."""
    import random as _r
    if 'ripple' not in M:
        M['ripple'] = F.plain('ripple', '#d8f1f5', rough=0.1, bump=0.0, vary=0.0)
    rnd = _r.Random(seed)
    base = []
    for _ in range(n):
        if shape == 'round':
            a = rnd.uniform(0, math.tau); r = rnd.uniform(0.15, 0.85) * sx
            px, py = cx + r * math.cos(a), cy + r * math.sin(a)
            ln = rnd.uniform(0.07, 0.14) * sx
        else:
            px = cx + rnd.uniform(-0.42, 0.42) * sx
            py = cy + rnd.uniform(-0.42, 0.42) * sy
            ln = rnd.uniform(0.1, 0.22) * min(sx, 0.7)
        base.append((px, py, ln))
    for p in range(poses):
        if ONLY is not None and p != int(ONLY) % poses:
            continue
        with F.anim(f'{name}_{p}', 'frame', pivot=(cx, cy, z), period=period, extra=(p, poses)):
            for (px, py, ln) in base:
                d = 0.03 * math.sin(math.tau * p / poses + px * 7)
                x = px + d
                if shape == 'round':
                    if math.hypot(x - cx, py - cy) > sx * 0.92:
                        continue
                elif abs(x - cx) > sx / 2 - 0.03:
                    continue
                F.box(x, py, z - 0.004, ln, 0.018, 0.012, M['ripple'], bevel=0)
