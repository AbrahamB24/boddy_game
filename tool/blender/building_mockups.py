"""Ten concepts per building, quick smooth renders for choosing one.

    blender --background --python tool/blender/building_mockups.py -- <id> <out_dir> [n ...]

User 2026-12-12: all buildings are redone to the Castle's rules
(docs/building_standard.md); for each one, 10 possibilities to pick from.
Each concept differs in BODY, ROOF and LANDMARK, not just colour. Built from the
shared kit (civic_kit.hall, fw_kit) so the chosen one carries over unchanged.
Smooth (not voxelised), low samples, same camera as the real render, no ground.
Add a building by writing 10 functions and registering them in CONCEPTS.
"""
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fw_kit as F  # noqa: E402
import pro_kit as K  # noqa: E402
import civic_kit as C  # noqa: E402
import render_building as rb  # noqa: E402

G = K.G
DOOR = F.DIM['door']
E1 = G + 0.80       # one storey + loft
E2 = G + 1.42       # two storeys


def mats():
    M = C.vivid(F.base_materials())
    C.lamp_mats(M)
    M['cat'] = F.plain('cat', '#d9822b', rough=0.9, bump=0.3, bump_scale=90)
    M['bed'] = F.tex_mat('bed', 'park_dirt', 0.8, tint=(0.62, 0.45, 0.32), val=0.6)
    M['glass'] = F.plain('glass', '#a8d8e8', rough=0.05, emit='#bfe8f5',
                         emit_strength=0.6, bump=0)
    M['slate'] = F.plain('slate', '#4a5560', rough=0.7, bump=0.4, bump_scale=60)
    M['straw'] = F.plain('straw', '#d7b25a', rough=0.9, bump=0.3, bump_scale=60, vary=0.1)
    M['bread'] = F.plain('bread', '#c98a3c', rough=0.8, bump=0.2)
    M['honey'] = F.plain('honey', '#e8b030', rough=0.6, bump=0.2)
    M['fire'] = F.plain('fire', '#ffb347', emit='#ff7a1a', emit_strength=14, bump=0)
    M['banner'] = F.plain('banner', '#5b3f9e', rough=0.9, bump=0.2, bump_scale=120, vary=0.04)
    M['water'] = F.plain('water', '#3d7fa6', rough=0.1, bump=0.0, vary=0.0)
    M['gold2'] = F.plain('gold2', '#e0b13a', rough=0.35, metal=1.0, bump=0)
    return M


# ── shared yard pieces ─────────────────────────────────────
def yard(M, seed=1, path=True, bushes=True):
    """Cobbled path from the east door to the road cell, bushes, flowers."""
    if path:
        F.cobble_path(M, [(0.45, -0.28), (0.7, -0.5), (0.98, -0.5)], seed=seed)
    if bushes:
        F.bush(M, 0.85, 0.80, 0.17, 1, ['fl_white', 'fl_pink'])
        F.bush(M, -0.9, -0.85, 0.12, 2)
        F.flower_patch(M, 0.1, -0.7, 6, ['fl_red', 'fl_yel'], 5)
        F.flower_patch(M, 0.7, 0.4, 5, ['fl_blue', 'fl_white'], 6)


def fence(M, pts, h=0.16, step=0.06):
    C.fence_line(M, pts, h=h, step=step)


def flag(M, x, y, z0, h=0.5, w=0.28):
    F.beam((x, y, z0), (x, y, z0 + h), 0.012, M['timber'])
    with F.anim(f'flag_{x:.2f}_{y:.2f}', 'sway', pivot=(x, y, z0 + h), amp=0.3, period=2.4):
        F.rbox((x + w / 2, y, z0 + h - 0.09), (w, 0.012, 0.16), (0, 0, 0), M['banner'], bevel=0.002)


def cone_tower(M, x, y, r, h, cone, mat='roof', win=True):
    F.cyl(x, y, G, r + 0.04, r + 0.02, 0.16, M['stone_dk'], seg=20)
    F.cyl(x, y, G + 0.16, r, r * 0.96, h - 0.16, M['plaster'], seg=20)
    for k in range(8):
        a = 2 * math.pi * k / 8
        F.beam((x + math.cos(a) * r * 0.98, y + math.sin(a) * r * 0.98, G + 0.2),
               (x + math.cos(a) * r * 0.98, y + math.sin(a) * r * 0.98, G + h), 0.035, M['timber'])
    if win:
        for k, z in enumerate((0.45, 0.95)):
            a = math.radians(-40 + 70 * k)
            F.rbox((x + math.cos(a) * r, y + math.sin(a) * r, G + z), (0.05, 0.1, 0.18),
                   (0, 0, a), M['pane_glow'], bevel=0)
    F.cyl(x, y, G + h, r * 1.18, 0.015, cone, M[mat], seg=20, uv=True)
    F.ellipsoid(x, y, G + h + cone + 0.03, 0.03, 0.03, 0.04, M['gold'])


def house(M, x0, x1, y0, y1, eave=E2, axis='y', wins=(), wins_up=(), doors=(), roof='roof',
          mid=True, **kw):
    return C.hall(M, x0, x1, y0, y1, eave, axis=axis, roof=roof, doors=list(doors),
                  wins=list(wins), wins_up=list(wins_up), mid=mid, **kw)


def chim(M, x, y, ridge, h=0.55):
    F.chimney(M, x, y, ridge - 0.12, h)


STD_WINS = [('s', -0.2, 'teal', True), ('s', 0.2, 'teal', False),
            ('w', -0.1, 'red', False), ('w', 0.3, 'red', True)]
STD_UP = [('s', 0.0, 'red', True), ('w', 0.0, 'teal', False), ('e', 0.0, 'mustard', True)]


# ── the ten Small House concepts ───────────────────────────
def sh1_giebelhaus(M):
    """Classic: two storeys, gable to the camera, jettied loft, washing line."""
    r = house(M, -0.8, 0.3, -0.45, 0.85, wins=[('s', -0.55, 'teal', True), ('s', -0.05, 'teal', False),
                                                 ('e', 0.32, 'mustard', True), ('w', -0.1, 'red', False)],
              wins_up=[('s', -0.25, 'red', True), ('e', 0.1, 'teal', False), ('w', 0.1, 'mustard', True)],
              doors=[('e', -0.28, *DOOR)])
    chim(M, -0.25, 0.5, r)
    yard(M, 1)
    fence(M, [(-0.97, -0.58), (-0.27, -0.58), (-0.27, -0.98)])
    F.barrel(M, 0.4, 0.07, r=0.07, h=0.17)


def sh2_winkelhaus(M):
    """L-shaped: a long wing and a cross wing, a sheltered corner yard."""
    r = house(M, -0.85, 0.35, 0.0, 0.7, eave=E1 + 0.2, axis='x', mid=False,
              wins=[('s', -0.4, 'red', True), ('s', 0.0, 'teal', False), ('n', -0.3, 'teal', False)],
              doors=[('s', 0.15, *DOOR)])
    r2 = house(M, -0.85, -0.2, -0.75, 0.0, eave=E1 + 0.2, axis='y', mid=False,
               wins=[('w', -0.4, 'mustard', True), ('s', -0.52, 'teal', False)])
    chim(M, 0.1, 0.35, r)
    F.flower_patch(M, 0.2, -0.45, 8, ['fl_red', 'fl_yel', 'fl_pink'], 3, rx=0.25, ry=0.2)
    F.cobble_path(M, [(0.15, -0.1), (0.15, -0.5), (0.98, -0.5)], seed=2)
    F.bush(M, 0.8, 0.8, 0.17, 1, ['fl_white'])
    F.bush(M, -0.9, 0.9, 0.12, 2)
    F.barrel(M, 0.55, -0.05, r=0.07, h=0.17)


def sh3_turmhaus(M):
    """A round stair tower with a cone roof at the corner, like a manor in small."""
    r = house(M, -0.75, 0.25, -0.35, 0.75, wins=[('s', -0.5, 'teal', True), ('s', -0.05, 'red', False),
                                                  ('e', 0.3, 'mustard', False)],
              wins_up=[('s', -0.25, 'teal', True), ('e', 0.2, 'red', True)],
              doors=[('e', -0.1, *DOOR)])
    cone_tower(M, 0.38, -0.42, 0.24, 1.55, 0.78)
    chim(M, -0.35, 0.45, r)
    F.cobble_path(M, [(0.4, -0.05), (0.7, -0.05), (0.98, -0.05)], seed=3)
    yard(M, 3, path=False)
    flag(M, 0.38, -0.42, G + 2.33, 0.4)


def sh4_baeckerhaus(M):
    """Low and long, a big bread-oven dome at the back, loaves on a shelf."""
    r = house(M, -0.9, 0.35, -0.3, 0.45, eave=E1, axis='x', mid=False,
              wins=[('s', -0.55, 'red', True), ('s', 0.0, 'red', True), ('n', -0.3, 'teal', False)],
              doors=[('s', 0.2, *DOOR)])
    # oven annex: dome of stone with a chimney
    F.box(-0.55, 0.75, G, 0.55, 0.4, 0.4, M['stone'], bevel=0.01)
    F.ellipsoid(-0.55, 0.75, G + 0.4, 0.28, 0.2, 0.2, M['stone_dk'])
    F.rbox((-0.55, 0.54, G + 0.2), (0.14, 0.03, 0.14), (0, 0, 0), M['fire'], bevel=0)
    F.cyl(-0.4, 0.8, G + 0.5, 0.07, 0.06, 0.45, M['stone_dk'], seg=10)
    chim(M, 0.1, 0.1, r, 0.5)
    # shelf with loaves in front of the window
    F.rbox((0.0, -0.35, G + 0.26), (0.5, 0.1, 0.03), (0, 0, 0), M['planks'])
    for i in range(5):
        F.ellipsoid(-0.2 + i * 0.1, -0.35, G + 0.31, 0.04, 0.03, 0.025, M['bread'])
    F.cobble_path(M, [(0.2, -0.35), (0.2, -0.7), (0.98, -0.7)], seed=4)
    F.sack(M, 0.55, -0.45)
    F.sack(M, 0.62, -0.5, rot=0.7)
    yard(M, 4, path=False)


def sh5_scheunenhaus(M):
    """House with a barn wing and a hay loft: wagon, hay bales, a few hens."""
    r = house(M, -0.85, -0.15, -0.4, 0.55, wins=[('s', -0.5, 'teal', True)],
              wins_up=[('s', -0.5, 'red', True), ('w', 0.1, 'teal', False)],
              doors=[('e', 0.0, *DOOR)])
    r2 = house(M, -0.15, 0.7, -0.4, 0.6, eave=E1 + 0.3, axis='y', mid=False,
               doors=[('s', 0.27, *F.DIM['gate'])], wins=[('e', 0.1, 'teal', False)])
    chim(M, -0.55, 0.3, r)
    F.hay_bale(M, 0.85, 0.2, G, 0.2, 0.14, 0.12)
    F.hay_bale(M, 0.85, 0.42, G, 0.2, 0.14, 0.12, rot=0.2)
    F.hay_scatter(M, 0.4, -0.6, 0.25, 12)
    F.crate(M, 0.1, -0.55)
    F.cobble_path(M, [(0.27, -0.45), (0.27, -0.8), (0.98, -0.8)], seed=5)
    F.bush(M, -0.9, 0.85, 0.15, 3, ['fl_yel'])


def sh6_imkerhaus(M):
    """A cottage with a thatch-like low roof, bee hives and a flower pergola."""
    r = house(M, -0.7, 0.25, -0.3, 0.55, eave=E1 + 0.1, axis='x', mid=False,
              wins=[('s', -0.4, 'mustard', True), ('s', 0.0, 'mustard', False), ('n', -0.2, 'teal', False)],
              doors=[('s', 0.12, *DOOR)])
    chim(M, -0.4, 0.25, r)
    for i, (x, y) in enumerate(((0.55, 0.2), (0.7, 0.4), (0.45, 0.55), (0.75, 0.0))):
        F.ellipsoid(x, y, G + 0.14, 0.08, 0.08, 0.1, M['honey'])
        F.box(x, y, G, 0.13, 0.13, 0.05, M['planks'])
        F.ellipsoid(x, y, G + 0.26, 0.09, 0.09, 0.03, M['straw'])
    for sx in (-1, 1):                                   # pergola with flowers
        for sy in (-0.8, -0.3):
            F.beam((0.1 + sx * 0.3, sy, G), (0.1 + sx * 0.3, sy, G + 0.5), 0.03, M['timber'])
    for sy in (-0.8, -0.3):
        F.beam((-0.2, sy, G + 0.5), (0.4, sy, G + 0.5), 0.03, M['timber'])
    for k in range(6):
        F.beam((-0.2 + 0.12 * k, -0.8, G + 0.52), (-0.2 + 0.12 * k, -0.3, G + 0.52), 0.015, M['timber'])
        F.ellipsoid(-0.2 + 0.12 * k, -0.55, G + 0.55, 0.05, 0.05, 0.03, M['fl_pink'] if k % 2 else M['fl_yel'])
    F.cobble_path(M, [(0.12, -0.35), (0.12, -0.95)], seed=6)
    F.flower_patch(M, 0.8, -0.6, 8, ['fl_yel', 'fl_white', 'fl_pink'], 8, rx=0.2, ry=0.2)


def sh7_taubenhaus(M):
    """Narrow house with a dovecote tower on the gable: doves, a rope ladder-look."""
    r = house(M, -0.7, 0.1, -0.4, 0.7, wins=[('s', -0.3, 'teal', True), ('e', 0.2, 'red', False)],
              wins_up=[('s', -0.3, 'red', True), ('e', 0.0, 'teal', True)],
              doors=[('e', -0.2, *DOOR)])
    # dovecote: a square timber tower with a pyramid roof and doves
    x, y = -0.35, -0.85
    F.box(x, y, G, 0.4, 0.4, 0.5, M['stone'], bevel=0.01)
    F.box(x, y, G + 0.5, 0.36, 0.36, 0.9, M['plaster'], bevel=0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            F.beam((x + sx * 0.18, y + sy * 0.18, G + 0.5), (x + sx * 0.18, y + sy * 0.18, G + 1.4), 0.035, M['timber'])
    for k in range(3):
        F.rbox((x, y - 0.19, G + 0.95 + k * 0.18), (0.08, 0.03, 0.08), (0, 0, 0), M['dark'] if 'dark' in M else M['iron'], bevel=0)
    F.cyl(x, y, G + 1.4, 0.34, 0.015, 0.5, M['roof'], seg=4, uv=True)
    F.ellipsoid(x, y, G + 1.92, 0.03, 0.03, 0.04, M['gold'])
    for dx in (-0.12, 0.1):
        F.ellipsoid(x + dx, y - 0.1, G + 1.43, 0.035, 0.025, 0.03, M['linen'])
    chim(M, -0.3, 0.2, r)
    yard(M, 7)


def sh8_schmalhaus(M):
    """Tall and narrow, THREE storeys, each jettying out: a town house."""
    r = house(M, -0.55, 0.1, -0.45, 0.6, eave=G + 2.0, mid=True, mid_through=True,
              wins=[('s', -0.2, 'red', True), ('e', 0.0, 'teal', False)],
              wins_up=[('s', -0.2, 'teal', True), ('e', 0.0, 'mustard', True), ('w', 0.0, 'red', False)],
              doors=[('e', -0.25, *DOOR)])
    for z in (0.78, 1.38):
        F.beam((-0.57, -0.47, G + z), (0.12, -0.47, G + z), 0.06, M['timber'])
    chim(M, -0.2, 0.3, r, 0.5)
    F.rbox((0.2, -0.1, G + 0.3), (0.06, 0.45, 0.02), (0, 0, 0), M['planks'])        # bench
    F.cobble_path(M, [(0.12, -0.25), (0.98, -0.25)], seed=8)
    F.bush(M, 0.7, 0.7, 0.17, 1, ['fl_white', 'fl_pink'])
    F.bush(M, -0.85, -0.8, 0.12, 2)
    F.flower_patch(M, 0.6, -0.7, 7, ['fl_red', 'fl_yel'], 5)


def sh9_vordachhaus(M):
    """A long low house with a deep porch on posts, a bench, firewood."""
    r = house(M, -0.85, 0.2, -0.3, 0.5, eave=E1 + 0.2, axis='x', mid=False,
              wins=[('s', -0.5, 'teal', True), ('s', -0.1, 'red', False), ('n', -0.3, 'teal', False)],
              doors=[('s', 0.0, *DOOR)])
    # porch roof on posts, reaching to the south
    for x in (-0.3, 0.3):
        F.beam((x, -0.65, G), (x, -0.65, G + 0.55), 0.04, M['timber'])
    F.rbox((0.0, -0.5, G + 0.62), (0.8, 0.5, 0.04), (math.radians(14), 0, 0), M['roof'], bevel=0.005)
    F.rbox((0.0, -0.5, G + 0.27), (0.5, 0.1, 0.02), (0, 0, 0), M['planks'])
    chim(M, -0.5, 0.2, r)
    for i in range(3):
        F.beam((0.55, 0.0 + i * 0.07, G + 0.04), (0.55, 0.0 + i * 0.07, G + 0.04), 0.04, M['planks'])
    F.cobble_path(M, [(0.0, -0.4), (0.0, -0.85), (0.98, -0.85)], seed=9)
    yard(M, 9, path=False)
    F.hay_bale(M, 0.6, 0.2, G, 0.15, 0.1, 0.1)


def sh10_gewaechshaus(M):
    """House with a glass lean-to conservatory on the sunny side and herb beds."""
    r = house(M, -0.85, 0.05, -0.2, 0.7, wins=[('w', 0.2, 'teal', True), ('n', -0.4, 'red', False)],
              wins_up=[('s', -0.4, 'mustard', True), ('w', 0.2, 'red', True)],
              doors=[('s', 0.0, *DOOR)])
    # conservatory: frame + glass roof/wall on the east side
    x0, x1, y0, y1 = 0.05, 0.75, -0.2, 0.55
    for x in (x0, x1):
        for y in (y0, y1):
            F.beam((x, y, G), (x, y, G + 0.55), 0.035, M['timber'])
    F.rbox(((x0 + x1) / 2, (y0 + y1) / 2, G + 0.58), (x1 - x0 + 0.06, y1 - y0 + 0.06, 0.03),
           (0, math.radians(-12), 0), M['glass'], bevel=0.002)
    F.box((x0 + x1) / 2, y0, G, x1 - x0, 0.03, 0.5, M['glass'], bevel=0)
    F.box(x1, (y0 + y1) / 2, G, 0.03, y1 - y0, 0.5, M['glass'], bevel=0)
    for i in range(4):
        F.ellipsoid(0.2 + i * 0.15, 0.2, G + 0.12, 0.05, 0.05, 0.08, M['leaf'])
    chim(M, -0.5, 0.45, r)
    for i in range(3):
        C.herb_bed(M, -0.9 + i * 0.35, -0.6 + i * 0.35, -0.95, -0.6, 10 + i)
    F.cobble_path(M, [(0.0, -0.25), (0.0, -0.5), (0.98, -0.5)], seed=10)
    F.bush(M, 0.85, 0.8, 0.17, 1, ['fl_white'])


CONCEPTS = {
    'small_house': [
        ('Giebelhaus', sh1_giebelhaus), ('Winkelhaus', sh2_winkelhaus),
        ('Turmhaus', sh3_turmhaus), ('Bäckerhaus', sh4_baeckerhaus),
        ('Scheunenhaus', sh5_scheunenhaus), ('Imkerhaus', sh6_imkerhaus),
        ('Taubenhaus', sh7_taubenhaus), ('Schmalhaus (3 Geschosse)', sh8_schmalhaus),
        ('Vordachhaus', sh9_vordachhaus), ('Gewächshaus', sh10_gewaechshaus),
    ],
}
SIZES = {'small_house': (2, 2)}


from building_mockups_stable import register as _register_stable  # noqa: E402
_register_stable(CONCEPTS, SIZES, sys.modules[__name__])
from building_mockups_townhouse import register as _register_town  # noqa: E402
_register_town(CONCEPTS, SIZES, sys.modules[__name__])
from building_mockups_townhouse2 import register as _register_town2  # noqa: E402
_register_town2(CONCEPTS, SIZES, sys.modules[__name__])
for _m in ('building_mockups_era1_a', 'building_mockups_era1_b', 'building_mockups_era1_c', 'building_mockups_era1_d', 'building_mockups_townhouse3', 'building_mockups_crates', 'building_mockups_crates2', 'building_mockups_statues'):
    try:
        __import__(_m).register(CONCEPTS, SIZES, sys.modules[__name__])
    except ImportError as _e:
        print('skip', _m, _e)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    bid, out = argv[0], argv[1]
    which = [int(a) for a in argv[2:]] or list(range(1, 11))
    os.makedirs(out, exist_ok=True)
    for n in which:
        entry = CONCEPTS[bid][n - 1]
        w, h = entry[2] if len(entry) > 2 else SIZES[bid]
        rb.clear()
        K._mats.clear()
        F.reset_anims()
        C.reset_lamps()
        random.seed(n)
        M = mats()
        try:
            entry[1](M)
        except Exception as e:  # keep going: one broken concept must not stop the rest
            import traceback; traceback.print_exc(); print('FAILED', n)
        F.person(M, w / 2 + 0.12, -h / 2 - 0.12)
        for o in bpy.data.objects:
            if o.parent is None:
                o.location.z -= G
        K.lighting()
        K.setup_render(24, 4, w, h, headroom=1.2)
        K.render(os.path.join(out, f'{bid}_{n:02d}.png'))


main()
