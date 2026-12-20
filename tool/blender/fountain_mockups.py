"""Ten FOUNTAIN concepts for the Brood Farm yard (user 2026-12-16). Renders only the fountain
(no monster) as a transparent PNG plus a JSON with the screen positions of the statue slots;
tool/icons/fountain_compose.js then stands the game's real baked monsters on them, turned to stone.

    blender --background --python tool/blender/fountain_mockups.py -- <out_dir> [n ...]

Each concept: a different fountain architecture (round basin, tiers, rectangular trough, wall
niche, heart basin ...) and different monsters. Smooth render, low samples, same camera as the
building mock-ups.
"""
import json
import math
import os
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fw_kit as F  # noqa: E402
import pro_kit as K  # noqa: E402
import civic_kit as C  # noqa: E402
import camp_kit  # noqa: E402
import render_building as rb  # noqa: E402

G = K.G
R45 = math.pi / 4
U = (math.cos(R45), math.sin(R45))          # screen horizontal on the ground
V = (-math.sin(R45), math.cos(R45))         # away from the camera
SLOTS = []


def at(a, b):
    return (U[0] * a + V[0] * b, U[1] * a + V[1] * b)


def mats():
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    for k, v in camp_kit.mats().items():
        M.setdefault(k, v)
    M['water'] = F.plain('water', '#4f9fd0', rough=0.08, bump=0.0, vary=0.0)
    M['arc'] = F.plain('arc', '#9fd8f5', rough=0.1, bump=0.0, emit='#7cc4ee', emit_strength=0.9, vary=0.0)
    M['ice'] = F.plain('ice', '#bfe6f4', rough=0.2, bump=0.1, emit='#a4d8ee', emit_strength=0.5, vary=0.04)
    return M


def slot(a, b, h, mon, view, height):
    """A statue standing at ground position (a along the screen, b away) at height h above the ground;
    `height` = how tall it is drawn, in tiles."""
    x, y = at(a, b)
    SLOTS.append(dict(x=x, y=y, h=h, mon=mon, view=view, height=height))


def pole(M, x, y, r, z0, h, mat='stone'):
    F.cyl(x, y, G + z0, r, r, h, M[mat], seg=24)


def ring_basin(M, r, h=0.2, wall=0.1, water=0.75):
    """A round basin: stone floor, a real ring wall (so the water shows), a rim cap, a flat water disc."""
    F.cyl(0, 0, G, r + 0.06, r + 0.06, 0.05, M['stone_dk'], seg=40)
    F.cyl(0, 0, G + 0.05, r, r, 0.04, M['stone'], seg=40)
    F.cyl(0, 0, G + 0.09, r - wall, r - wall, max(0.02, h * 0.8 - 0.09), M['water'], seg=40)
    n = 56
    for i in range(n):
        a = 2 * math.pi * i / n
        L = 2 * math.pi * r / n * 1.12
        F.rbox((math.cos(a) * (r - wall / 2), math.sin(a) * (r - wall / 2), G + h / 2), (wall, L, h), (0, 0, a), M['stone'], bevel=0.004)
        F.rbox((math.cos(a) * (r - wall / 2 + 0.01), math.sin(a) * (r - wall / 2 + 0.01), G + h + 0.0175), (wall + 0.07, L, 0.035), (0, 0, a), M['rock_cut'], bevel=0.004)


def arc(M, p0, p1, peak, n=14, r=0.014):
    """A water arc from p0 to p1 rising `peak` above the higher end."""
    p0, p1 = Vector(p0), Vector(p1)
    top = max(p0.z, p1.z) + peak
    prev = p0
    for i in range(1, n + 1):
        t = i / n
        z = p0.z * (1 - t) + p1.z * t + 4 * (top - (p0.z + p1.z) / 2) * t * (1 - t)
        pt = Vector((p0.x + (p1.x - p0.x) * t, p0.y + (p1.y - p0.y) * t, z))
        F.beam(tuple(prev), tuple(pt), r, M['arc'], bevel=0)
        prev = pt


def jet(M, x, y, z0, h, r=0.03):
    F.cyl(x, y, G + z0, r, r * 0.6, h, M['arc'], seg=10)
    F.ellipsoid(x, y, G + z0 + h, r * 1.6, r * 1.6, r * 1.3, M['arc'], seg=10, rings=6)


def fall(M, x, y, r, z_top, z_low, mat='arc'):
    """A thin sheet of falling water round a round rim."""
    F.cyl(x, y, G + z_low, r, r, z_top - z_low, M[mat], seg=32)


# ── the ten concepts ────────────────────────────────────────
def f1_dragon(M):
    """Drachen-Becken: round basin, a rock island in the middle, the dragon on it, four arcs fall from the rock."""
    ring_basin(M, 0.8, 0.2)
    for k in range(7):
        a = 2 * math.pi * k / 7
        F.ellipsoid(math.cos(a) * 0.22, math.sin(a) * 0.22, G + 0.2 + 0.1, 0.2, 0.18, 0.17, M['rock'], seg=12, rings=8)
    F.ellipsoid(0, 0, G + 0.38, 0.27, 0.27, 0.2, M['rock'], seg=14, rings=9)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        arc(M, (math.cos(a) * 0.2, math.sin(a) * 0.2, G + 0.36), (math.cos(a) * 0.62, math.sin(a) * 0.62, G + 0.16), 0.12)
    slot(0, 0, 0.5, 'dragon_s2', 'front', 0.85)


def f2_otters(M):
    """Otter-Paar: round basin, two otters sit on the rim facing each other, water arcs between their mouths."""
    ring_basin(M, 0.85, 0.2)
    for sg in (-1, 1):
        x, y = at(sg * 0.7, 0)
        F.cyl(x, y, G + 0.2, 0.2, 0.2, 0.06, M['rock_cut'], seg=16)
        slot(sg * 0.7, 0, 0.26, 'otter_s2', 'se' if sg < 0 else 'sw', 0.62)
    x0, y0 = at(-0.5, 0)
    x1, y1 = at(0.5, 0)
    arc(M, (x0, y0, G + 0.5), (x1, y1, G + 0.5), 0.3, r=0.016)
    jet(M, 0, 0, 0.15, 0.35)


def f3_tiers(M):
    """Phönix-Etagenbrunnen: three tiers, water sheets over the rims, the phoenix on the crown."""
    ring_basin(M, 0.85, 0.18)
    pole(M, 0, 0, 0.16, 0.18, 0.3)
    F.cyl(0, 0, G + 0.48, 0.5, 0.5, 0.07, M['stone'], seg=32)
    F.cyl(0, 0, G + 0.55, 0.46, 0.46, 0.02, M['water'], seg=32)
    fall(M, 0, 0, 0.505, 0.5, 0.2)
    pole(M, 0, 0, 0.1, 0.55, 0.28)
    F.cyl(0, 0, G + 0.83, 0.3, 0.3, 0.06, M['stone'], seg=28)
    F.cyl(0, 0, G + 0.88, 0.27, 0.27, 0.015, M['water'], seg=28)
    fall(M, 0, 0, 0.305, 0.85, 0.55)
    slot(0, 0, 0.89, 'phoenix_s2', 'front', 0.8)


def f4_turtle(M):
    """Schildkröten-Insel: a wide shallow pool with stepping stones, the turtle on a rock island, a spring."""
    ring_basin(M, 0.95, 0.14, wall=0.08, water=0.7)
    F.ellipsoid(0, 0.05, G + 0.12, 0.42, 0.34, 0.13, M['rock'], seg=14, rings=9)
    for k, (a, b) in enumerate(((-0.55, -0.35), (-0.3, -0.55), (0.1, -0.62), (0.45, -0.5))):
        x, y = at(a, b)
        F.cyl(x, y, G + 0.09, 0.1, 0.1, 0.06, M['rock_cut'], seg=12)
    x, y = at(0.18, 0.2)
    jet(M, x, y, 0.2, 0.28, 0.025)
    arc(M, (x, y, G + 0.5), at(0.6, 0.4) + (G + 0.14,), 0.05)
    slot(-0.08, 0.05, 0.24, 'turtle_s2', 'se', 0.55)


def f5_griffin(M):
    """Greifen-Säule: a tall column with the griffin, four lion-mask spouts feed the basin."""
    ring_basin(M, 0.85, 0.22)
    pole(M, 0, 0, 0.2, 0.22, 0.12, 'stone_dk')
    pole(M, 0, 0, 0.13, 0.34, 0.42)
    F.cyl(0, 0, G + 0.76, 0.22, 0.22, 0.05, M['rock_cut'], seg=24)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        x, y = math.cos(a) * 0.8, math.sin(a) * 0.8
        F.box(x, y, G + 0.14, 0.1, 0.1, 0.22, M['stone_dk'], bevel=0.01)
        F.ellipsoid(x, y, G + 0.3, 0.05, 0.05, 0.05, M['rock_cut'], seg=10, rings=7)
        arc(M, (x * 0.95, y * 0.95, G + 0.28), (x * 0.6, y * 0.6, G + 0.14), 0.04)
    slot(0, 0, 0.81, 'griffin_s2', 'front', 0.85)


def f6_owls(M):
    """Vier Eulen: a square basin, an owl on each corner post, a tall jet in the middle."""
    s = 0.75
    F.box(0, 0, G, 2 * s + 0.12, 2 * s + 0.12, 0.05, M['stone_dk'], bevel=0.01)
    F.box(0, 0, G + 0.05, 2 * s, 2 * s, 0.17, M['stone'], bevel=0.01)
    F.box(0, 0, G + 0.22, 2 * s + 0.03, 2 * s + 0.03, 0.035, M['rock_cut'], bevel=0.005)
    F.box(0, 0, G + 0.18, 2 * s - 0.18, 2 * s - 0.18, 0.08, M['water'], bevel=0)
    pole(M, 0, 0, 0.09, 0.2, 0.32)
    jet(M, 0, 0, 0.5, 0.2, 0.035)
    for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        x, y = at(a * 0.78, b * 0.78)
        F.box(x, y, G + 0.2, 0.2, 0.2, 0.13, M['stone_dk'], bevel=0.01)
        arc(M, (0, 0, G + 0.7), (x * 0.5, y * 0.5, G + 0.26), 0.05, r=0.012)
    # slots in screen terms: left, right, near, far corner posts
    slot(-0.78, 0.0, 0.33, 'owl_s2', 'se', 0.5)
    slot(0.78, 0.0, 0.33, 'owl_s2', 'sw', 0.5)
    slot(0.0, 0.78, 0.33, 'owl_s2', 'front', 0.5)
    slot(0.0, -0.78, 0.33, 'owl_s2', 'front', 0.5)


def f7_trough(M):
    """Katzen-Tränke: a wall fountain, a long trough, the tiger and the shadow cat sit at its ends."""
    F.rbox((0, 0.0, G + 0.09), (1.9, 0.5, 0.18), (0, 0, R45), M['stone'], bevel=0.01)
    F.rbox((0, 0.0, G + 0.2), (1.95, 0.55, 0.03), (0, 0, R45), M['rock_cut'], bevel=0.005)
    F.rbox((0, 0.0, G + 0.17), (1.7, 0.3, 0.06), (0, 0, R45), M['water'], bevel=0)
    bx, by = at(0, 0.34)
    F.rbox((bx, by, G + 0.38), (1.5, 0.12, 0.72), (0, 0, R45), M['stone_dk'], bevel=0.01)
    F.rbox((bx, by, G + 0.76), (1.6, 0.18, 0.06), (0, 0, R45), M['rock_cut'], bevel=0.01)
    mx, my = at(0, 0.27)
    F.ellipsoid(mx, my, G + 0.55, 0.09, 0.05, 0.09, M['rock_cut'], seg=12, rings=8)
    ex, ey = at(0, 0.0)
    arc(M, (mx, my, G + 0.5), (ex, ey, G + 0.17), 0.0, r=0.018)
    slot(-0.72, -0.05, 0.24, 'tiger_s2', 'se', 0.55)
    slot(0.72, -0.05, 0.24, 'shadowcat_s2', 'sw', 0.55)


def f8_penguins(M):
    """Pinguin-Eis: a round pool with an ice floe, two penguins, a cascade of ice steps."""
    ring_basin(M, 0.85, 0.18, water=0.8)
    for (a, b, w, d, h) in ((0, 0, 0.55, 0.45, 0.14), (0.1, 0.05, 0.38, 0.3, 0.12), (-0.15, -0.05, 0.28, 0.24, 0.1)):
        x, y = at(a, b)
        F.rbox((x, y, G + 0.17 + h / 2), (w, d, h), (0, 0, R45 + 0.2 * a), M['ice'], bevel=0.02)
    for k in range(5):
        a = 2 * math.pi * k / 5
        F.ellipsoid(math.cos(a) * 0.66, math.sin(a) * 0.66, G + 0.2, 0.1, 0.08, 0.07, M['ice'], seg=8, rings=6)
    slot(-0.12, 0.0, 0.3, 'penguin_s2', 'se', 0.5)
    slot(0.2, -0.04, 0.3, 'penguin_s2', 'sw', 0.45)
    jet(M, *at(0.0, 0.18), 0.28, 0.24, 0.03)


def f9_niche(M):
    """Hirsch-Nische: a half-round wall niche with an arch, the deer stands in it, two spouts feed a bowl and a trough."""
    bx, by = at(0, 0.45)
    F.rbox((0, 0.0, G + 0.05), (1.7, 0.9, 0.1), (0, 0, R45), M['stone_dk'], bevel=0.01)
    for sg in (-1, 1):
        px, py = at(sg * 0.62, 0.42)
        F.rbox((px, py, G + 0.5), (0.22, 0.22, 0.8), (0, 0, R45), M['stone'], bevel=0.01)
    F.rbox((bx, by, G + 0.4), (1.1, 0.14, 0.6), (0, 0, R45), M['stone'], bevel=0.01)
    F.rbox((bx, by, G + 0.93), (1.5, 0.28, 0.12), (0, 0, R45), M['rock_cut'], bevel=0.01)
    cx, cy = at(0, -0.2)
    F.cyl(cx, cy, G + 0.1, 0.38, 0.38, 0.1, M['stone'], seg=28)
    F.cyl(cx, cy, G + 0.19, 0.33, 0.33, 0.02, M['water'], seg=28)
    for sg in (-1, 1):
        sx, sy = at(sg * 0.4, 0.37)
        F.ellipsoid(sx, sy, G + 0.6, 0.05, 0.04, 0.05, M['rock_cut'], seg=10, rings=7)
        arc(M, (sx, sy, G + 0.56), (cx + sg * 0.03, cy, G + 0.2), 0.0, r=0.015)
    slot(0, 0.22, 0.1, 'deer_s2', 'front', 0.8)


def f10_heart(M):
    """Herz-Becken: a heart-shaped basin, a monster on each lobe, a small jet where the lobes meet."""
    k, cell = 0.78, 0.055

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
            x, y = at(xn * k, (yn - 0.25) * k)
            if inside(xn, yn, 0.82):
                F.rbox((x, y, G + 0.045), (cell * 1.03, cell * 1.03, 0.09), (0, 0, R45), M['water'], bevel=0)
            else:
                F.rbox((x, y, G + 0.1), (cell * 1.03, cell * 1.03, 0.2), (0, 0, R45), M['stone'], bevel=0)
                F.rbox((x, y, G + 0.215), (cell * 1.03, cell * 1.03, 0.03), (0, 0, R45), M['rock_cut'], bevel=0)
    jx, jy = at(0, 0.1)
    jet(M, jx, jy, 0.08, 0.3, 0.028)
    slot(-0.5, 0.45, 0.23, 'phoenix_s2', 'se', 0.6)
    slot(0.5, 0.45, 0.23, 'dragon_s2', 'sw', 0.6)


CONCEPTS = [
    ('Drachen-Becken', f1_dragon), ('Otter-Paar', f2_otters), ('Phoenix-Etagenbrunnen', f3_tiers),
    ('Schildkroeten-Insel', f4_turtle), ('Greifen-Saeule', f5_griffin), ('Vier Eulen', f6_owls),
    ('Katzen-Traenke', f7_trough), ('Pinguin-Eis', f8_penguins), ('Hirsch-Nische', f9_niche),
    ('Herz-Becken', f10_heart),
]


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    out = argv[0]
    which = [int(a) for a in argv[1:]] or list(range(1, 11))
    os.makedirs(out, exist_ok=True)
    meta = {}
    for n in which:
        rb.clear()
        K._mats.clear()
        F.reset_anims()
        C.reset_lamps()
        random.seed(n)
        SLOTS.clear()
        M = mats()
        try:
            CONCEPTS[n - 1][1](M)
        except Exception:
            import traceback
            traceback.print_exc()
            print('FAILED', n)
        F.person(M, 0.9, -0.95)
        for o in bpy.data.objects:
            if o.parent is None:
                o.location.z -= G
        K.lighting()
        K.setup_render(24, 6, 1.7, 1.7, headroom=1.25)
        K.render(os.path.join(out, f'base_{n:02d}.png'))
        sc = bpy.context.scene
        cam = sc.camera
        rx, ry = sc.render.resolution_x, sc.render.resolution_y
        pct = sc.render.resolution_percentage / 100.0
        rx, ry = rx * pct, ry * pct

        def proj(x, y, z):
            v = world_to_camera_view(sc, cam, Vector((x, y, z)))
            return [v.x * rx, (1 - v.y) * ry]
        slots = []
        for s in SLOTS:
            foot = proj(s['x'], s['y'], s['h'])
            top = proj(s['x'], s['y'], s['h'] + 1.0)
            slots.append(dict(s, foot=foot, px_per_h=foot[1] - top[1]))
        print('DBG', proj(0.9, -0.95, 0), proj(0, 0, 0))
        meta[n] = dict(name=CONCEPTS[n - 1][0], size=[rx, ry], slots=slots)
        with open(os.path.join(out, 'slots.json'), 'w') as fh:
            json.dump(meta, fh)


main()
