"""The sixteen road tiles, in the Fachwerk buildings' world.

    blender --background --python tool/blender/make_roads.py -- [--samples 96] [--only N]

Writes docs/renders/roads/road_NN.png and ships assets/images/roads/road_NN.webp.

Same world as make_building.py (user 2026-11-03: "nun mache die Strassen"):
rounded cobbles like the buildings' own paths, on a dirt bed, edged with dark
kerb stones, voxelised, lit by the same golden-hour sun. The SHAPE rules are
the old ones (render_building._road_covers): a lone patch, dead ends, straights,
an ARC for every corner, tees and a crossroads — sixteen from the four
neighbour bits, in road_tiles.dart's order.

── Seamless ──
A tile is only ever drawn next to other tiles, so three things are exact:
  * the frame: the cell's own diamond, 2:1, with fit=False — a road reaching
    the tile edge must not grow the picture, or no junction lines up;
  * the voxel grid: 1/60 tile (fw_kit.VOX is 1/60.6), so both tile edges at
    +-0.5 fall on block boundaries and neighbours meet block to block;
  * the stones: every cobble lies wholly inside its own tile, on a grid with
    the same phase in every tile, so two tiles meet at an ordinary joint.
"""
import argparse
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import anim_pass as ap  # noqa: E402
import fw_kit  # noqa: E402
import make_building as mb  # noqa: E402
import pro_kit as K  # noqa: E402
import render_building as rb  # noqa: E402
import voxelizer  # noqa: E402

G = K.G
V_ROAD = 1 / 60
HALF_W = 0.28            # carriageway 0.56 tiles = 2.8 m; kerbs outside it
STEP = 1 / 18            # cobble pitch, ~28 cm
SCALE = 5                # 320 x 160 px per tile, shipped as rendered
# game +x, +y, -x, -y — the game's +y is Blender's -y (road_tiles.dart)
DIRS = ((1, 0), (0, -1), (-1, 0), (0, 1))


def covers(px, py, mask, hw=HALF_W):
    """Is (px, py), tile coordinates -0.5..0.5, on the road? A corner is the
    ARC joining the two edge midpoints; everything else is arms + a pad."""
    dirs = [d for i, d in enumerate(DIRS) if mask >> i & 1]
    if len(dirs) == 2 and dirs[0][0] * dirs[1][0] + dirs[0][1] * dirs[1][1] == 0:
        (ax, ay), (bx, by) = dirs
        ox, oy = px - (ax + bx) / 2, py - (ay + by) / 2
        if ox * ax + oy * ay > 0 or ox * bx + oy * by > 0:
            return False
        return abs(math.hypot(ox, oy) - 0.5) <= hw
    if max(abs(px), abs(py)) <= hw:
        return True
    for dx, dy in dirs:
        along, across = px * dx + py * dy, px * -dy + py * dx
        if 0 <= along <= 0.5 + 1e-9 and abs(across) <= hw:
            return True
    return False


def materials():
    M = fw_kit.base_materials()
    M['bed'] = fw_kit.tex_mat('road_bed', 'park_dirt', 1.0, tint=(0.85, 0.70, 0.52),
                              sat=1.0, val=0.75, nstr=1.0, vary=0.05)
    M['cobble2'] = fw_kit.plain('cobble2', '#bfae8e', rough=0.85, bump=0.55,
                                bump_scale=40, vary=0.14, speck='#988a70')
    for k, c in (('slab1', '#cfc2a4'), ('slab2', '#b9ad96'), ('slab3', '#d9ceb6')):
        M[k] = fw_kit.plain(k, c, rough=0.85, bump=0.35, bump_scale=30, vary=0.10, speck='#a89a7c')
    M['mortar'] = fw_kit.plain('mortar', '#6d5f4e', rough=0.95, bump=0.2, vary=0.06)
    return M


def tile(mask):
    """Flagstone slabs (user pick 2, 2026-12-17): 4 x 4 cells of 1/20 tile (~1.1 m), each slab its
    own height and tone, a voxel of mortar between. 20 cells = 5 blocks, so the block grid has
    the same phase in every tile and slabs meet at an ordinary joint. No kerb: the grass is the edge.
    (Every layer is >= 1 voxel; slab tops 2-3 voxels over a 1-voxel mortar bed, or they merge.)"""
    M = materials()
    n = 20
    S = 1.0 / n
    VOX = V_ROAD
    B = 4

    on = {(ix, iy) for iy in range(n) for ix in range(n)
          if covers(-0.5 + S * (ix + 0.5), -0.5 + S * (iy + 0.5), mask)}
    for ix, iy in on:
        fw_kit.box(-0.5 + S * (ix + 0.5), -0.5 + S * (iy + 0.5), G, S, S, 0.0167, M['mortar'], bevel=0)
    blocks = {}
    for ix, iy in on:
        blocks.setdefault((ix // B, iy // B), []).append((ix, iy))
    for (bx, by), cells in blocks.items():
        r = random.Random(bx * 131 + by * 71 + mask * 7)
        h = r.choice((0.033, 0.05, 0.05))
        mat = M[r.choice(('slab1', 'slab2', 'slab3', 'slab1'))]
        for ix, iy in cells:
            gx = 1 if ix % B == B - 1 or (ix + 1, iy) not in on else 0
            gy = 1 if iy % B == B - 1 or (ix, iy + 1) not in on else 0
            sx, sy = S - gx * VOX, S - gy * VOX
            fw_kit.box(-0.5 + S * ix + sx / 2, -0.5 + S * iy + sy / 2, G, sx, sy, h, mat, bevel=0)


def render_tile(mask, samples, out_png):
    rb.clear()
    K._mats.clear()
    tile(mask)
    mb.lower_to_yard()
    voxelizer.voxelize(V_ROAD, f'road_{mask:02d}')
    K.lighting()
    K.setup_render(samples, SCALE, 1, 1, headroom=0.5)
    # EXACTLY the cell's diamond: rebuilt with fit=False
    for o in list(bpy.data.objects):
        if o.type == 'CAMERA':
            bpy.data.objects.remove(o)
    rb.frame(1, 1, SCALE, 0.5, 0.0, fit=False)
    K.render(out_png)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap_ = argparse.ArgumentParser()
    ap_.add_argument('--samples', type=int, default=96)
    ap_.add_argument('--only', type=int)
    args = ap_.parse_args(argv)
    docs = os.path.join(ROOT, 'docs', 'renders', 'roads')
    assets = os.path.join(ROOT, 'assets', 'images', 'roads')
    os.makedirs(docs, exist_ok=True)
    for mask in ([args.only] if args.only is not None else range(16)):
        png = os.path.join(docs, f'road_{mask:02d}.png')
        render_tile(mask, args.samples, png)
        ap.save_webp(ap.load_rgba(png), os.path.join(assets, f'road_{mask:02d}.webp'),
                     90)


main()
