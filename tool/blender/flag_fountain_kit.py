"""Standard waving flag and fountain spray for EVERY building (user 2026-12-23, picks: flag 1 'Klassisch',
fountain 2 'Zwei Schalen'). Both are flip-books: the app plays the poses round in one direction (AnimKind.frameCycle),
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
        ph = math.tau * p / poses
        def off(i, ph=ph):
            f = i / n
            a = ph - i * 0.42
            return math.cos(a) * 0.03 * f, math.sin(a) * amp * f
        with F.anim(f'{name}_{p}', 'frameCycle', pivot=(x, y, G), period=period, extra=(p, poses)):
            for i in range(n):
                dy, dz = off(i)
                F.box(x + 0.02 + i * SW + SW / 2, y + dy, z_top - h + dz, SW, 0.02, h, M[mat], bevel=0)
        if not emblem:
            continue
        # The EMBLEM is its own layer (kind frameCycleEmblem): a plain white plate on both faces that
        # the game fills with the player's guild crest or avatar at run time (user 2026-12-25).
        if 'emblem' not in M:
            M['emblem'] = F.plain('emblem', '#f4f4f4', rough=0.6, bump=0.0, vary=0.0)
        with F.anim(f'{name}_e{p}', 'frameCycleEmblem', pivot=(x, y, G), period=period, extra=(p, poses)):
            for c in range(5):
                dy, dz = off(e0 + c)
                for r in range(5):
                    for sd in (-1, 1):
                        F.box(x + 0.02 + (e0 + c) * SW + SW / 2, y + dy + sd * 0.018,
                              z_top - h / 2 + (r - 2.5) * SW + dz, SW, 0.016, SW, M['emblem'], bevel=0)


def spray(M, x, y, z_land, emitters, name='spray', poses=8, period=2.6, mat='water', size=0.032):
    for p in range(poses):
        if ONLY is not None and p != int(ONLY) % poses:
            continue
        ph = p / poses
        with F.anim(f'{name}_{p}', 'frameCycle', pivot=(x, y, G), period=period, extra=(p, poses)):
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


def ripple_water(M, shape, name, cx, cy, z, sx, sy, poses=6, period=16.0, seed=1, n=9):
    """Animated water surface like the map's: the caller builds the water body; this adds pale ripple
    strips on top (z = water top) that drift in `poses` flip-book frames, crossfaded smoothly.
    shape 'rect' (sx, sy = size) or 'round' (sx = radius)."""
    import random as _r
    if 'ripple' not in M:
        M['ripple'] = F.plain('ripple', '#6cc4de', rough=0.1, bump=0.0, vary=0.0)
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
        with F.anim(f'{name}_{p}', 'frameCycle', pivot=(cx, cy, z), period=period, extra=(p, poses)):
            for (px, py, ln) in base:
                d = 0.03 * math.sin(math.tau * p / poses + px * 7)
                x = px + d
                if shape == 'round':
                    if math.hypot(x - cx, py - cy) > sx * 0.92:
                        continue
                elif abs(x - cx) > sx / 2 - 0.03:
                    continue
                F.box(x, py, z + F.VOX * 0.7, ln, 0.018, F.VOX, M['ripple'], bevel=0)      # ON the water, never inside it


def cycle(name, fn, pivot, poses=10, period=3.4):
    """Run fn(ph) once per pose (ph = 0..tau, evenly round the cycle) as frameCycle layers."""
    for p in range(poses):
        if ONLY is not None and p != int(ONLY) % poses:
            continue
        with F.anim(f'{name}_{p}', 'frameCycle', pivot=pivot, period=period, extra=(p, poses)):
            fn(math.tau * p / poses)


def wave_hang(M, name, face, fixed, a, z_top, w, h, mat='banner', deco=None, amp=0.05,
              poses=10, period=3.6):
    """A banner hanging from a rod on a wall (face s/n/e/w, wall plane `fixed`, centred at `a` along
    the wall). A ripple runs DOWN the cloth and the cloth only bulges away from the wall.
    deco(d) draws the emblem, d = outward shift at the emblem (centre)."""
    sg = -1 if face in 'sw' else 1
    n = max(6, round(h / SW))
    rh = h / n

    def d_at(ph, j):
        f = (j + 0.5) / n
        return 0.012 + amp * f * (0.5 + 0.5 * math.sin(ph - j * 0.45))

    def body(ph):
        for j in range(n):
            d = d_at(ph, j)
            z = z_top - (j + 0.5) * rh
            if face in 'sn':
                F.box(a, fixed + sg * d, z, w, 0.02, rh + 0.002, M[mat], bevel=0)
            else:
                F.box(fixed + sg * d, a, z, 0.02, w, rh + 0.002, M[mat], bevel=0)
        if deco:
            deco(d_at(ph, n // 2) + 0.012)
    pv = (a, fixed, z_top) if face in 'sn' else (fixed, a, z_top)
    cycle(name, body, pv, poses, period)


def flow(M, name, pts, th, poses=6, period=1.6, mat='flowbead', base=None):
    """Pale beads running along a water stream (pts = the stream's polyline in building coordinates):
    every third segment is lit, and the lit ones move on by one per pose, so the water seems to run."""
    if 'flowbead' not in M:
        M['flowbead'] = F.plain('flowbead', '#74c8e0', rough=0.55, bump=0.0, vary=0.0)
    n = len(pts) - 1
    step = 3

    def body(ph):
        k = round(ph / math.tau * poses) % poses
        for j in range(n):
            if (j - k) % step == 0:
                F.beam(pts[j], pts[j + 1], th * 1.0, M[mat], bevel=0.002)
            elif base is not None:                   # the whole stream lives in the layer: nothing overlaps
                F.beam(pts[j], pts[j + 1], th, M[base(j)], bevel=0.002)
    cycle(name, body, pts[0], poses, period)


STD_WATER = '#2fa6cc'          # the Guild Hall fountain's water: the colour of every fountain's water (user 2026-12-25)


def std_water(M):
    if 'water_std' not in M:
        M['water_std'] = F.plain('water_std', STD_WATER, rough=0.1, bump=0.0, vary=0.0)
    return M['water_std']
