"""Showcase field: ten flags and ten fountains standing on an empty lot, in the game's voxel style.

    SHOWCASE_PHASE=0.25 blender --background --python tool/blender/make_building.py -- showcase --preview --out X.png

A DEV-ONLY module for the user's pick (2026-12-23). Each render is ONE moment (SHOWCASE_PHASE in 0..1, one
full wind/spray cycle); render several phases and play them. Flags: the pole and plinth never move, the cloth
is a row of one-voxel strips following a travelling wave. Fountains: droplets on gravity parabolas, so the jet
rises, bends and falls back into the basin.
"""
import math
import os

import fw_kit as F
import civic_kit as C
import camp_kit
from pro_kit import G

ID = 'showcase'
W, H = 12, 6
ROTATE = False
HEADROOM = 0.55

VOX = F.VOX
PHASE = float(os.environ.get('SHOWCASE_PHASE', '0'))
EMBLEM = os.environ.get('SHOWCASE_EMBLEM', 'guild')       # 'guild' | 'avatar'
TAU = math.tau


def mats():
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    for k, v in camp_kit.mats().items():
        M.setdefault(k, v)
    M['water'] = F.plain('water', '#4f9fd0', rough=0.08, bump=0.0, vary=0.0)
    M['arc'] = F.plain('arc', '#9fd8f5', rough=0.1, bump=0.0, emit='#7cc4ee', emit_strength=0.9, vary=0.0)
    for name, col in (('c_red', '#b8332b'), ('c_blue', '#2f5fa8'), ('c_green', '#3f8a4a'),
                      ('c_cream', '#efe3c2'), ('c_gold', '#e4b43c'), ('c_dark', '#2a2018'),
                      ('c_skin', '#e8c39a'), ('c_hair', '#5a3b20')):
        M[name] = F.plain(name, col, rough=0.8, bump=0.0, vary=0.02)
    return M


def sn(v):
    return round(v / VOX) * VOX


# ───────────────────────────── flags ─────────────────────────────

def pole(M, x, y, z0, h):
    F.box(x, y, z0, 0.3, 0.3, 0.08, M['stone'], bevel=0)           # plinth
    F.box(x, y, z0 + 0.08, 0.22, 0.22, 0.06, M['stone_dk'], bevel=0)
    F.cyl(x, y, z0 + 0.14, 0.04, 0.04, h, M['timber'], seg=10)
    F.cyl(x, y, z0 + 0.14 + h, 0.05, 0.05, 0.05, M['gold'], seg=10)


def emblem(M, x, y, z, cols, d, kind):
    """A 5x5 voxel emblem on columns [cols], centre height z, following the cloth offset d(col)."""
    for n, i in enumerate(cols):
        dd = d(i)
        for r in range(5):
            zz = z + (r - 2) * VOX + dd[1]
            mat = M['c_gold']
            if kind == 'guild':
                edge = n in (0, 4) or r in (0, 4)
                cross = n == 2 or r == 2
                mat = M['c_dark'] if (edge or cross) else M['c_gold']
            else:
                mat = M['c_hair'] if r == 4 else (M['c_dark'] if (r == 2 and n in (1, 3)) else M['c_skin'])
                if n in (0, 4):
                    mat = M['c_dark']
            F.box(x + i * VOX, y + dd[0] - 0.03, zz, VOX, 0.025, VOX, mat, bevel=0)


def cloth(M, x, y, z_top, L, h, mat, amp=0.1, cyc=1, k=0.3, shape=None, phase_off=0.0,
          emblem_at=None, emb_kind='guild', emb_scale=1.0, tail=None):
    n = max(2, round(L / VOX))
    hv = round(h / VOX)

    def d(i):
        f = i / n
        a = TAU * (PHASE * cyc + phase_off) - i * k
        return (math.cos(a) * 0.06 * f, math.sin(a) * amp * f)      # (dy, dz)

    for i in range(n):
        f = i / n
        rows = hv if shape is None else max(1, round(shape(f, hv)))
        dy, dz = d(i)
        top = z_top - ((hv - rows) // 2) * VOX
        F.box(x + i * VOX + VOX / 2, y + dy, top - rows * VOX + dz, VOX, VOX * 0.6, rows * VOX, M[mat], bevel=0)
    if tail:
        tail(d, n)
    if emblem_at is not None:
        c0 = emblem_at
        emblem(M, x + VOX / 2, y, z_top - h / 2, range(c0, c0 + 5), d, emb_kind)
    return d


def flag_classic(M, x, y, z0, kind):
    pole(M, x, y, z0, 1.4)
    cloth(M, x + 0.04, y, z0 + 1.5, 0.78, 0.5, 'c_red', emblem_at=3, emb_kind=kind)


def flag_swallow(M, x, y, z0, kind):
    pole(M, x, y, z0, 1.4)
    cloth(M, x + 0.04, y, z0 + 1.5, 0.84, 0.5, 'c_blue', emblem_at=2, emb_kind=kind,
          shape=lambda f, h: h - (max(0.0, f - 0.8) * h * 2.5))


def flag_pennant(M, x, y, z0, kind):
    pole(M, x, y, z0, 1.4)
    cloth(M, x + 0.04, y, z0 + 1.5, 0.9, 0.45, 'c_green', amp=0.13, emblem_at=1, emb_kind=kind,
          shape=lambda f, h: max(1, h * (1 - f)))


def flag_streamers(M, x, y, z0, kind):
    pole(M, x, y, z0, 1.4)
    cloth(M, x + 0.04, y, z0 + 1.5, 1.0, 0.17, 'c_red', amp=0.13, cyc=1, k=0.26, emblem_at=1, emb_kind=kind)
    cloth(M, x + 0.04, y, z0 + 1.5 - 0.19, 0.95, 0.17, 'c_gold', amp=0.13, cyc=1, k=0.26, phase_off=0.1)


def hanging(M, x, y, z0, kind, mat, pointed):
    # crossbar on the pole, cloth hangs and swings gently
    F.cyl(x, y, z0 + 0.14, 0.04, 0.04, 1.5, M['timber'], seg=10)
    F.box(x, y, z0, 0.3, 0.3, 0.08, M['stone'], bevel=0)
    F.box(x, y, z0 + 1.52, 0.62, 0.05, 0.05, M['timber'], bevel=0)
    rows = round(0.7 / VOX)
    wv = round(0.42 / VOX)
    for j in range(rows):
        f = j / rows
        sw = math.sin(TAU * PHASE) * 0.05 * f
        w = wv if not pointed or j < rows * 0.7 else max(1, round(wv * (1 - (j - rows * 0.7) / (rows * 0.3))))
        sx = (j % 2) * 0  # no jitter
        stripe = M['c_dark'] if j == 0 else M[mat]
        F.box(x + sw, y - 0.03, z0 + 1.5 - (j + 1) * VOX, w * VOX, VOX * 0.6, VOX, stripe, bevel=0)
    for n, c in enumerate(range(5)):
        for r in range(5):
            edge = c in (0, 4) or r in (0, 4)
            cross = c == 2 or r == 2
            mt = (M['c_dark'] if (edge or cross) else M['c_gold']) if EMBLEM == 'guild' else (
                M['c_hair'] if r == 4 else (M['c_dark'] if (c in (0, 4) or (r == 2 and c in (1, 3))) else M['c_skin']))
            F.box(x + (c - 2) * VOX + math.sin(TAU * PHASE) * 0.05 * 0.3, y - 0.065,
                  z0 + 1.5 - 0.3 - (r - 2) * VOX, VOX, 0.025, VOX, mt, bevel=0)


def flag_hanging(M, x, y, z0, kind):
    hanging(M, x, y, z0, kind, 'c_red', False)


def flag_serrated(M, x, y, z0, kind):
    pole(M, x, y, z0, 1.4)
    cloth(M, x + 0.04, y, z0 + 1.5, 0.78, 0.5, 'c_red', emblem_at=3, emb_kind=kind,
          shape=lambda f, h: h - (2 if (f > 0.75 and int(f * 40) % 2) else 0))


def flag_arch(M, x, y, z0, kind):
    hanging(M, x, y, z0, kind, 'c_blue', True)


def flag_double(M, x, y, z0, kind):
    pole(M, x, y, z0, 1.4)
    cloth(M, x + 0.04, y, z0 + 1.5, 0.78, 0.26, 'c_red', amp=0.1, emblem_at=1, emb_kind=kind,
          shape=lambda f, h: max(1, h * (1 - f)))
    cloth(M, x + 0.04, y, z0 + 1.5 - 0.3, 0.62, 0.24, 'c_gold', amp=0.1, phase_off=0.12,
          shape=lambda f, h: max(1, h * (1 - f)))


def flag_tassel(M, x, y, z0, kind):
    pole(M, x, y, z0, 1.4)

    def tail(d, n):
        for t in range(4):
            dy, dz = d(n - 1)
            F.box(x + 0.04 + n * VOX + VOX / 2, y + dy, z0 + 1.5 - (t * 2 + 1) * VOX + dz, VOX, VOX * 0.6, VOX, M['c_gold'], bevel=0)

    cloth(M, x + 0.04, y, z0 + 1.5, 0.78, 0.5, 'c_blue', emblem_at=3, emb_kind=kind, tail=tail)


def flag_crest(M, x, y, z0, kind):
    pole(M, x, y, z0, 1.5)
    cloth(M, x + 0.04, y, z0 + 1.62, 0.86, 0.66, 'c_cream', amp=0.12, cyc=1, k=0.34)
    # large red crest: 7x7 voxels
    d = lambda i: (0.0, math.sin(TAU * PHASE - i * 0.34) * 0.12 * (i / 10))
    for n in range(7):
        for r in range(7):
            dd = d(n + 2)
            edge = n in (0, 6) or r in (0, 6)
            mt = M['c_dark'] if edge else M['c_red']
            if EMBLEM == 'avatar':
                mt = M['c_dark'] if edge else (M['c_hair'] if r == 6 - 1 else (M['c_dark'] if (r == 3 and n in (2, 4)) else M['c_skin']))
            elif n == 3 or r == 3:
                mt = M['c_dark'] if not edge else mt
            F.box(x + 0.04 + (n + 2) * VOX + VOX / 2, y - 0.03 + dd[0], z0 + 1.62 - 0.33 + (r - 3) * VOX + dd[1],
                  VOX, 0.025, VOX, mt, bevel=0)


FLAGS = [flag_classic, flag_swallow, flag_pennant, flag_streamers, flag_hanging,
         flag_serrated, flag_arch, flag_double, flag_tassel, flag_crest]


# ───────────────────────────── fountains ─────────────────────────────

GRAV = 3.2


def jets(M, ox, oy, z_land, emitters, phase=None):
    """Droplets of every emitter at the current phase. emitter = (x, y, z, az, vh, vz, n)."""
    ph = PHASE if phase is None else phase
    for (ex, ey, ez, az, vh, vz, n) in emitters:
        T = (vz + math.sqrt(vz * vz + 2 * GRAV * max(0.0, ez - z_land))) / GRAV
        for j in range(n * 2):
            n_ = n * 2
            tau = ((ph + j / n_) % 1.0) * T
            px_ = ex + math.cos(az) * vh * tau
            py_ = ey + math.sin(az) * vh * tau
            pz = ez + vz * tau - 0.5 * GRAV * tau * tau
            if pz < z_land:
                continue
            s = VOX * (1.7 if j % 2 else 1.4)
            F.box(ox + px_, oy + py_, pz, s, s, s, M['arc'], bevel=0)
            # splash: a few hops at the landing spot
    # (kept simple: the arrival ring is the basin water itself)


def basin(M, cx, cy, r, h, rim=True):
    F.cyl(cx, cy, G, r, r, h, M['stone_dk'], seg=28)
    if rim:
        F.cyl(cx, cy, G + h - 0.03, r + 0.035, r + 0.035, 0.03, M['stone'], seg=28)   # the lip
    F.cyl(cx, cy, G + h - 0.02, r - 0.06, r - 0.06, 0.045, M['water'], seg=28)
    return G + h


def column(M, cx, cy, z0, z1, r=0.06, mat='stone'):
    F.cyl(cx, cy, z0, r, r, z1 - z0, M[mat], seg=14)


def f1(M, cx, cy):
    top = basin(M, cx, cy, 0.46, 0.2)
    column(M, cx, cy, top, top + 0.3)
    jets(M, cx, cy, top, [(0, 0, 0.3, 0, 0.05, 1.55, 14)])


def f2(M, cx, cy):
    top = basin(M, cx, cy, 0.48, 0.18)
    column(M, cx, cy, top, top + 0.5, 0.07)
    F.cyl(cx, cy, top + 0.5, 0.24, 0.2, 0.08, M['stone'], seg=24)
    F.cyl(cx, cy, top + 0.58, 0.2, 0.2, 0.01, M['water'], seg=24)
    jets(M, cx, cy, top, [(0, 0, 0.62, 0, 0.05, 1.3, 10)])
    jets(M, cx, cy, top, [(0.22 * math.cos(a), 0.22 * math.sin(a), 0.54, a, 0.15, 0.0, 3) for a in
                          [i * TAU / 8 for i in range(8)]])


def f3(M, cx, cy):
    top = basin(M, cx, cy, 0.5, 0.2)
    column(M, cx, cy, top, top + 0.34, 0.08)
    for s in (-1, 1):
        F.box(cx + s * 0.26, cy, top, 0.09, 0.09, 0.18, M['stone'], bevel=0)
    jets(M, cx, cy, top, [(0, 0, 0.34, 0, 0.04, 1.6, 12)])
    jets(M, cx, cy, top, [(-0.26, 0, 0.18, math.pi, 0.4, 0.55, 9), (0.26, 0, 0.18, 0, 0.4, 0.55, 9)])


def f4(M, cx, cy):
    top = basin(M, cx, cy, 0.5, 0.2)
    column(M, cx, cy, top, top + 0.34, 0.1)
    emit = [(0.09 * math.cos(a), 0.09 * math.sin(a), 0.26, a, 0.5, 0.45, 8) for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
    for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        F.box(cx + 0.11 * math.cos(a), cy + 0.11 * math.sin(a), top + 0.22, 0.06, 0.06, 0.06, M['stone_dk'], bevel=0)
    jets(M, cx, cy, top, emit)


def f5(M, cx, cy):
    top = basin(M, cx, cy, 0.46, 0.2)
    column(M, cx, cy, top, top + 0.3, 0.06)
    F.ellipsoid(cx, cy, top + 0.38, 0.14, 0.06, 0.07, M['gold'], seg=10, rings=8)
    F.ellipsoid(cx - 0.15, cy, top + 0.38, 0.05, 0.02, 0.07, M['gold'], seg=8, rings=6)
    jets(M, cx, cy, top, [(0.14, 0, 0.42, 0.2, 0.15, 1.4, 12)])


def f6(M, cx, cy):
    top = basin(M, cx, cy, 0.5, 0.18)
    column(M, cx, cy, top, top + 0.5, 0.05)
    F.cyl(cx, cy, top + 0.5, 0.3, 0.26, 0.05, M['stone'], seg=24)
    F.cyl(cx, cy, top + 0.55, 0.14, 0.1, 0.07, M['stone_dk'], seg=20)
    emit = [(0.3 * math.cos(a), 0.3 * math.sin(a), 0.5, a, 0.06, 0.0, 6) for a in [i * TAU / 12 for i in range(12)]]
    jets(M, cx, cy, top, emit)
    jets(M, cx, cy, top, [(0, 0, 0.62, 0, 0.03, 0.9, 7)])


def f7(M, cx, cy):
    top = basin(M, cx, cy + 0.1, 0.46, 0.14)
    F.box(cx, cy - 0.32, G, 0.78, 0.12, 0.85, M['stone'], bevel=0)
    F.box(cx, cy - 0.32, G + 0.85, 0.86, 0.16, 0.05, M['stone_dk'], bevel=0)
    F.cyl(cx, cy - 0.25, G + 0.5, 0.11, 0.11, 0.05, M['gold'], seg=12)
    F.box(cx, cy - 0.24, G + 0.48, 0.2, 0.1, 0.2, M['gold'], bevel=0)
    jets(M, cx, cy + 0.1, top, [(0, -0.17, 0.5, math.pi / 2, 0.3, 0.1, 12)])


def f8(M, cx, cy):
    top = basin(M, cx, cy, 0.5, 0.18)
    F.cyl(cx, cy, top, 0.14, 0.14, 0.1, M['stone'], seg=16)
    emit = [(0.1 * math.cos(a), 0.1 * math.sin(a), 0.1, a, 0.35, 1.0, 6) for a in [i * TAU / 8 for i in range(8)]]
    jets(M, cx, cy, top, emit)
    jets(M, cx, cy, top, [(0, 0, 0.1, 0, 0.0, 1.3, 8)])


def f9(M, cx, cy):
    top = basin(M, cx, cy + 0.1, 0.46, 0.14)
    F.box(cx, cy - 0.3, G, 0.9, 0.1, 0.9, M['stone'], bevel=0)
    F.box(cx, cy - 0.3, G + 0.9, 0.96, 0.14, 0.05, M['stone_dk'], bevel=0)
    F.box(cx, cy - 0.22, G + 0.62, 0.8, 0.1, 0.06, M['stone_dk'], bevel=0)
    emit = [(-0.3 + k * 0.2, -0.14, 0.62, math.pi / 2, 0.08, 0.0, 6) for k in range(4)]
    for k in range(4):
        F.box(cx - 0.3 + k * 0.2, cy - 0.2, G + 0.58, 0.07, 0.07, 0.05, M['iron'], bevel=0)
    jets(M, cx, cy + 0.1, top, emit)


def f10(M, cx, cy):
    top = basin(M, cx, cy + 0.12, 0.46, 0.12)
    for n, (dx, dz, w) in enumerate(((0.2, 0.62, 0.3), (0.0, 0.4, 0.34), (-0.2, 0.2, 0.38))):
        F.box(cx + dx, cy - 0.05, G + dz - 0.1, w, 0.28, 0.12, M['stone'], bevel=0)
    jets(M, cx, cy + 0.12, top, [(0.06, -0.19, 0.55, math.pi / 2, 0.25, 0.1, 6),
                                 (-0.12, -0.19, 0.33, math.pi / 2, 0.25, 0.1, 6),
                                 (-0.3, -0.19, 0.13, math.pi / 2, 0.25, 0.1, 6)])


FOUNTAINS = [f1, f2, f3, f4, f5, f6, f7, f8, f9, f10]


def build():
    M = mats()
    C.reset_lamps()
    F.box(0, 0, G - 0.05, W, H, 0.05, M['grass'], bevel=0)           # the empty field
    step = 1.12
    x0 = -step * 4.5
    for i, fn in enumerate(FLAGS):
        fn(M, x0 + i * step, 1.45, G, EMBLEM)
    for i, fn in enumerate(FOUNTAINS):
        fn(M, x0 + i * step, -1.1)
