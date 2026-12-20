"""TEN ROAD concepts, rendered for real (voxelised, same light/camera/pipeline as make_roads.py).

    blender --background --python tool/blender/road_mockups.py -- <out_dir> [n ...] [--samples 48]

Each picture is a 5 x 4 tile patch with the same little network - straight, tee, corner, dead
ends - laid in one pavement style, on grass, with a 1.8 m figure for scale. The tile maths
(`covers`, the 16 neighbour masks, the cell-wise kerb) is make_roads.py's, so a chosen style
can be dropped straight into make_roads.py afterwards.
"""
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fw_kit as F  # noqa: E402
import make_building as mb  # noqa: E402
import pro_kit as K  # noqa: E402
import render_building as rb  # noqa: E402
import voxelizer  # noqa: E402

G = K.G
VOX = 1 / 60
HALF_W = 0.28
W, H = 5, 4
DIRS = ((1, 0), (0, -1), (-1, 0), (0, 1))          # make_roads: game +x,+y,-x,-y in Blender axes
# the network, tile coordinates (cx 0..4, cy 0..3, +y = Blender north)
ROAD = {(0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (2, 2), (2, 3), (3, 3), (4, 3)}


# â”€â”€ geometry (make_roads.covers + a lateral coordinate for the styles) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def covers(px, py, mask, hw=HALF_W):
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


def lateral(px, py, mask):
    """(signed distance from the centre line, travel direction) or None on a junction pad."""
    dirs = [d for i, d in enumerate(DIRS) if mask >> i & 1]
    if len(dirs) == 2 and dirs[0][0] * dirs[1][0] + dirs[0][1] * dirs[1][1] == 0:
        (ax, ay), (bx, by) = dirs
        ox, oy = px - (ax + bx) / 2, py - (ay + by) / 2
        r = math.hypot(ox, oy) or 1e-6
        return r - 0.5, (-oy / r, ox / r)
    best = None
    for dx, dy in dirs:
        along, across = px * dx + py * dy, px * -dy + py * dx
        if 0 <= along <= 0.5 and abs(across) <= HALF_W + 0.01:
            if best is None or abs(across) < abs(best[0]):
                best = (across, (dx, dy))
    if len(dirs) <= 2 and best:
        return best
    if best and max(abs(px), abs(py)) > HALF_W:
        return best
    return None


class Ctx:
    def __init__(self, M, n, mask, ox, oy, rnd):
        self.M, self.n, self.mask, self.ox, self.oy, self.rnd = M, n, mask, ox, oy, rnd
        self.S = 1.0 / n
        self.on = set()
        for iy in range(n):
            for ix in range(n):
                if covers(*self.local(ix, iy), mask):
                    self.on.add((ix, iy))

    def local(self, ix, iy):
        return -0.5 + self.S * (ix + 0.5), -0.5 + self.S * (iy + 0.5)

    def world(self, ix, iy):
        px, py = self.local(ix, iy)
        return self.ox + 0.5 + px, self.oy + 0.5 + py

    def lat(self, ix, iy):
        return lateral(*self.local(ix, iy), self.mask)

    def edge(self, ix, iy):
        return any((ix + dx, iy + dy) not in self.on for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                   if dx or dy)

    def slab(self, ix0, iy0, nx, ny, h, mat, gap=1, z0=0.0):
        """Voxel-aligned slab over cells ix0.. (nx x ny), `gap` voxels left free on the high sides."""
        x0 = self.ox + (ix0 * self.S)
        y0 = self.oy + (iy0 * self.S)
        sx = nx * self.S - gap * VOX
        sy = ny * self.S - gap * VOX
        F.box(x0 + sx / 2, y0 + sy / 2, G + z0, sx, sy, h, mat, bevel=0)

    def kerb(self, mat, h=0.032, frac=0.9, four=False):
        n = self.n
        for iy in range(n):
            for ix in range(n):
                if (ix, iy) in self.on:
                    continue
                nb = [(-1, 0), (1, 0), (0, -1), (0, 1)] if four else \
                    [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
                if not any((ix + dx, iy + dy) in self.on for dx, dy in nb):
                    continue
                wx, wy = self.world(ix, iy)
                F.box(wx, wy, G, self.S * frac, self.S * frac, h, mat, bevel=0)


def stone(wx, wy, r, hz, mat, rot=0.0, z=0.0, ry=1.0):
    F.ellipsoid(wx, wy, G + z, r, r * ry, hz, mat, seg=12, rings=7, tilt=(0, 0, rot))


# â”€â”€ materials â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def materials():
    M = F.base_materials()
    M['bed'] = F.tex_mat('road_bed', 'park_dirt', 1.0, tint=(0.85, 0.70, 0.52), sat=1.0, val=0.75,
                         nstr=1.0, vary=0.05)
    M['cobble2'] = F.plain('cobble2', '#bfae8e', rough=0.85, bump=0.55, bump_scale=40, vary=0.14,
                           speck='#988a70')
    M['brick'] = F.plain('brick', '#b4573a', rough=0.85, bump=0.5, bump_scale=44, vary=0.16, speck='#8e4630')
    M['brick2'] = F.plain('brick2', '#c9714a', rough=0.85, bump=0.5, bump_scale=44, vary=0.16, speck='#9e5a3c')
    M['mortar'] = F.plain('mortar', '#6d5f4e', rough=0.95, bump=0.2, vary=0.06)
    M['slab1'] = F.plain('slab1', '#cfc2a4', rough=0.85, bump=0.35, bump_scale=30, vary=0.10, speck='#a89a7c')
    M['slab2'] = F.plain('slab2', '#b9ad96', rough=0.85, bump=0.35, bump_scale=30, vary=0.10, speck='#968a74')
    M['slab3'] = F.plain('slab3', '#d9ceb6', rough=0.85, bump=0.35, bump_scale=30, vary=0.10, speck='#b0a486')
    M['gran1'] = F.plain('gran1', '#8f8d8a', rough=0.8, bump=0.4, bump_scale=50, vary=0.10, speck='#6e6c69')
    M['gran2'] = F.plain('gran2', '#a6a29b', rough=0.8, bump=0.4, bump_scale=50, vary=0.10, speck='#807c76')
    M['gran3'] = F.plain('gran3', '#7d7b7a', rough=0.8, bump=0.4, bump_scale=50, vary=0.10, speck='#5f5d5c')
    M['gravel'] = F.plain('gravel', '#d8c9a4', rough=0.9, bump=0.6, bump_scale=90, vary=0.14, speck='#a89a78')
    M['rut'] = F.plain('rut', '#7a5f43', rough=0.95, bump=0.3, vary=0.08)
    M['moss'] = F.plain('moss', '#789a45', rough=0.95, bump=0.4, bump_scale=60, vary=0.12)
    M['cream'] = F.plain('cream', '#ddd2b6', rough=0.8, bump=0.3, bump_scale=30, vary=0.07, speck='#b8ac8e')
    M['slate'] = F.plain('slate', '#8b8f94', rough=0.8, bump=0.3, bump_scale=30, vary=0.07, speck='#6a6e73')
    M['kerb_lt'] = F.plain('kerb_lt', '#e3d9c0', rough=0.8, bump=0.3, vary=0.06)
    return M


# â”€â”€ the ten styles â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def s1_rundkiesel(c):
    """The road as it is today: rounded cobbles on a dirt bed, dark kerb."""
    M, S, rnd = c.M, c.S, c.rnd
    for ix, iy in c.on:
        wx, wy = c.world(ix, iy)
        F.box(wx, wy, G, S, S, 0.014, M['bed'], bevel=0)
        r = S * rnd.uniform(0.40, 0.47)
        sl = S / 2 - r
        stone(wx + rnd.uniform(-sl, sl), wy + rnd.uniform(-sl, sl), r, 0.022,
              M['cobble' if rnd.random() < 0.7 else 'cobble2'], rnd.uniform(0, 3.14), 0.016,
              rnd.uniform(0.85, 1.0))
    c.kerb(M['stone_dk'], 0.032)


def s2_platten(c):
    """Irregular flagstone slabs, 4 x 4 cells (~1.1 m), each its own height and tone, mortar between."""
    M, rnd = c.M, c.rnd
    B = 4
    blocks = {}
    for ix, iy in c.on:
        blocks.setdefault((ix // B, iy // B), []).append((ix, iy))
    for (bx, by), cells in blocks.items():
        r = random.Random(bx * 131 + by * 71 + c.mask * 7 + int(c.ox * 10) * 17 + int(c.oy * 10) * 29)
        h = r.choice((0.033, 0.05, 0.05))
        mat = M[r.choice(('slab1', 'slab2', 'slab3', 'slab1'))]
        for ix, iy in cells:
            # shrink on the high sides only at the block's own border -> mortar joints
            nx = 1
            gx = 1 if ix % B == B - 1 or (ix + 1, iy) not in c.on else 0
            gy = 1 if iy % B == B - 1 or (ix, iy + 1) not in c.on else 0
            wx0 = c.ox + ix * c.S
            wy0 = c.oy + iy * c.S
            sx, sy = c.S - gx * VOX, c.S - gy * VOX
            F.box(wx0 + sx / 2, wy0 + sy / 2, G, sx, sy, h, mat, bevel=0)
    for ix, iy in c.on:
        wx, wy = c.world(ix, iy)
        F.box(wx, wy, G, c.S, c.S, 0.0167, M['mortar'], bevel=0)


def s3_ziegel(c):
    """Red brick herringbone, 2 x 1 bricks laid in 2 x 2 blocks, plain stone edge."""
    M = c.M
    for ix, iy in c.on:
        wx, wy = c.world(ix, iy)
        F.box(wx, wy, G, c.S, c.S, 0.0167, M['mortar'], bevel=0)
    done = set()
    for ix, iy in sorted(c.on):
        if (ix, iy) in done:
            continue
        horiz = ((ix // 2) + (iy // 2)) % 2 == 0
        mat = M['brick' if (ix * 7 + iy * 13) % 5 else 'brick2']
        h = (0.033, 0.05)[(ix * 3 + iy) % 2]
        if horiz and ix % 2 == 0 and (ix + 1, iy) in c.on:
            c.slab(ix, iy, 2, 1, h, mat)
            done |= {(ix, iy), (ix + 1, iy)}
        elif not horiz and iy % 2 == 0 and (ix, iy + 1) in c.on:
            c.slab(ix, iy, 1, 2, h, mat)
            done |= {(ix, iy), (ix, iy + 1)}
        else:
            c.slab(ix, iy, 1, 1, h, mat)
            done.add((ix, iy))
    c.kerb(M['stone'], 0.067, 0.95, four=True)


def s4_erdweg(c):
    """Beaten earth with two wheel ruts, pebbles, grass creeping in from the sides, no kerb."""
    M, S, rnd = c.M, c.S, c.rnd
    for ix, iy in c.on:
        if c.edge(ix, iy) and rnd.random() < 0.3:
            continue
        wx, wy = c.world(ix, iy)
        L = c.lat(ix, iy)
        rut = L is not None and abs(abs(L[0]) - 0.13) < 0.04
        F.box(wx, wy, G, S, S, 0.006 if rut else 0.016, M['rut' if rut else 'dirt'], bevel=0)
        if not rut and rnd.random() < 0.10:
            r = S * rnd.uniform(0.18, 0.28)
            stone(wx + rnd.uniform(-S / 3, S / 3), wy + rnd.uniform(-S / 3, S / 3), r, 0.02,
                  M['cobble2'], rnd.uniform(0, 3), 0.014)
        if c.edge(ix, iy) and rnd.random() < 0.5:
            F.ellipsoid(wx, wy, G + 0.014, S * 0.4, S * 0.4, 0.04, M['grass'], seg=8, rings=5)


def s5_kies(c):
    """Pale gravel in a timber edging of upright planks with pegs."""
    M, S, rnd = c.M, c.S, c.rnd
    for ix, iy in c.on:
        wx, wy = c.world(ix, iy)
        F.box(wx, wy, G, S, S, 0.014, M['gravel'], bevel=0)
        for _ in range(2):
            r = S * rnd.uniform(0.14, 0.22)
            stone(wx + rnd.uniform(-S / 2 + r, S / 2 - r), wy + rnd.uniform(-S / 2 + r, S / 2 - r), r, 0.02,
                  M[rnd.choice(('cobble', 'cobble2', 'straw'))], rnd.uniform(0, 3), 0.012)
    n = c.n
    for iy in range(n):
        for ix in range(n):
            if (ix, iy) in c.on:
                continue
            if not any((ix + dx, iy + dy) in c.on for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                continue
            wx, wy = c.world(ix, iy)
            F.box(wx, wy, G, S * 0.9, S * 0.9, 0.05, M['planks'], bevel=0)
            if (ix * 5 + iy * 3) % 4 == 0:
                F.box(wx, wy, G + 0.05, S * 0.55, S * 0.55, 0.014, M['timber'], bevel=0)


def s6_granit(c):
    """Granite setts, square, three greys, light long-stone kerb."""
    M, rnd = c.M, c.rnd
    for ix, iy in c.on:
        wx, wy = c.world(ix, iy)
        F.box(wx, wy, G, c.S, c.S, 0.0167, M['mortar'], bevel=0)
        c.slab(ix, iy, 1, 1, (0.033, 0.05)[rnd.randint(0, 1)], M[rnd.choice(('gran1', 'gran2', 'gran3'))])
    c.kerb(M['kerb_lt'], 0.067, 0.95, four=True)


def s7_trittsteine(c):
    """No bed at all: big flat stepping stones on the grass along the centre line, moss rims."""
    M, rnd = c.M, c.rnd
    mask = c.mask
    dirs = [d for i, d in enumerate(DIRS) if mask >> i & 1]
    pts = []
    if len(dirs) == 2 and dirs[0][0] * dirs[1][0] + dirs[0][1] * dirs[1][1] == 0:
        (ax, ay), (bx, by) = dirs
        cx, cy = (ax + bx) / 2, (ay + by) / 2
        a0 = math.atan2(ay - cy, ax - cx)
        a1 = math.atan2(by - cy, bx - cx)
        d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(4):
            a = a0 + d * (k + 0.5) / 4
            pts.append((cx + 0.5 * math.cos(a), cy + 0.5 * math.sin(a)))
    else:
        pts.append((0, 0))
        for dx, dy in dirs:
            for t in (0.125, 0.375):
                pts.append((dx * t, dy * t))
    for i, (px, py) in enumerate(pts):
        wx, wy = c.ox + 0.5 + px + rnd.uniform(-0.02, 0.02), c.oy + 0.5 + py + rnd.uniform(-0.02, 0.02)
        r = rnd.uniform(0.11, 0.125)
        rot = rnd.uniform(0, 3.14)
        stone(wx, wy, r + 0.016, 0.02, M['moss'], rot, 0.0, 0.8)
        stone(wx, wy, r, 0.026, M[rnd.choice(('slab1', 'slab2', 'slab3'))], rot, 0.004, 0.8)


def s8_pracht(c):
    """Boulevard: light centre stripe of long slabs, cobbles between, dark setts along both edges, stone kerb."""
    M, S, rnd = c.M, c.S, c.rnd
    for ix, iy in c.on:
        wx, wy = c.world(ix, iy)
        L = c.lat(ix, iy)
        a = abs(L[0]) if L else 0.0
        F.box(wx, wy, G, S, S, 0.0167, M['bed'], bevel=0)
        if a < 0.065:
            c.slab(ix, iy, 1, 1, 0.05, M['kerb_lt'], gap=1)
        elif a > 0.20:
            c.slab(ix, iy, 1, 1, 0.05, M['stone_dk'], gap=1)
        else:
            r = S * rnd.uniform(0.40, 0.47)
            sl = S / 2 - r
            stone(wx + rnd.uniform(-sl, sl), wy + rnd.uniform(-sl, sl), r, 0.022,
                  M['cobble' if rnd.random() < 0.7 else 'cobble2'], rnd.uniform(0, 3.14), 0.012)
    c.kerb(M['kerb_lt'], 0.067, 0.95, four=True)


def s9_verwildert(c):
    """Old cobbles gone green: moss on half the stones, gaps, weeds, ragged edge."""
    M, S, rnd = c.M, c.S, c.rnd
    for ix, iy in c.on:
        if c.edge(ix, iy) and rnd.random() < 0.35:
            continue
        wx, wy = c.world(ix, iy)
        F.box(wx, wy, G, S, S, 0.012, M['soil'] if rnd.random() < 0.5 else M['bed'], bevel=0)
        q = rnd.random()
        if q < 0.08:
            continue
        r = S * rnd.uniform(0.38, 0.46)
        sl = S / 2 - r
        mat = M['moss'] if q < 0.40 else M['cobble' if q < 0.75 else 'cobble2']
        stone(wx + rnd.uniform(-sl, sl), wy + rnd.uniform(-sl, sl), r, 0.022, mat,
              rnd.uniform(0, 3.14), 0.014, rnd.uniform(0.85, 1.0))
        if rnd.random() < 0.14:
            F.ellipsoid(wx, wy, G + 0.016, S * 0.32, S * 0.32, 0.05, M['grass'], seg=8, rings=5)
    c.kerb(M['stone_dk'], 0.028, 0.8)


def s10_schach(c):
    """Square slabs, 2 x 2 cells, cream and slate in a chequer; dark kerb."""
    M = c.M
    for ix, iy in c.on:
        wx, wy = c.world(ix, iy)
        F.box(wx, wy, G, c.S, c.S, 0.0167, M['mortar'], bevel=0)
        mat = M['cream' if ((ix // 2) + (iy // 2)) % 2 == 0 else 'slate']
        gx = 1 if ix % 2 == 1 or (ix + 1, iy) not in c.on else 0
        gy = 1 if iy % 2 == 1 or (ix, iy + 1) not in c.on else 0
        x0, y0 = c.ox + ix * c.S, c.oy + iy * c.S
        sx, sy = c.S - gx * VOX, c.S - gy * VOX
        F.box(x0 + sx / 2, y0 + sy / 2, G, sx, sy, 0.05, mat, bevel=0)
    c.kerb(M['stone_dk'], 0.067, 0.95, four=True)


STYLES = [
    ('Rundkiesel (heute)', s1_rundkiesel, 18),
    ('Bruchsteinplatten', s2_platten, 20),
    ('Ziegel Fischgraet', s3_ziegel, 20),
    ('Erdweg mit Spurrillen', s4_erdweg, 20),
    ('Kies mit Holzrand', s5_kies, 20),
    ('Granit-Wuerfel', s6_granit, 12),
    ('Trittsteine im Gras', s7_trittsteine, 20),
    ('Prachtstrasse', s8_pracht, 20),
    ('Verwildert', s9_verwildert, 20),
    ('Schachbrett-Platten', s10_schach, 20),
]


def build(idx):
    name, fn, n = STYLES[idx]
    M = materials()
    # grass under the whole patch (the game lays roads on its grass tiles)
    F.box(0, 0, G - 0.06, W, H, 0.06, M['grass'], bevel=0)
    for cx, cy in sorted(ROAD):
        mask = 0
        for i, (dx, dy) in enumerate(DIRS):
            if (cx + dx, cy + dy) in ROAD:
                mask |= 1 << i
        ox, oy = -W / 2 + cx, -H / 2 + cy
        ctx = Ctx(M, n, mask, ox, oy, random.Random(1000 + cx * 31 + cy * 7 + idx))
        fn(ctx)
    # a little life beside the road so the scale reads
    F.bush(M, -1.9, 1.55, 0.2, 1, ['fl_white', 'fl_pink'])
    F.bush(M, 1.9, -1.5, 0.16, 2, ['fl_yel'])
    F.flower_patch(M, 0.5, 1.4, 6, ['fl_red', 'fl_yel'], 5, rx=0.3, ry=0.2)
    F.person(M, -0.5 + 0.0, -1.0 + 0.0)
    return name


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    out = argv[0]
    samples = 48
    rest = argv[1:]
    if '--samples' in rest:
        i = rest.index('--samples')
        samples = int(rest[i + 1])
        del rest[i:i + 2]
    which = [int(a) for a in rest] or list(range(1, 11))
    os.makedirs(out, exist_ok=True)
    for n in which:
        rb.clear()
        K._mats.clear()
        F.reset_anims()
        name = build(n - 1)
        mb.lower_to_yard()
        voxelizer.voxelize(VOX, f'road_mock_{n}')
        K.lighting()
        K.setup_render(samples, 5, W, H, headroom=0.62)
        K.render(os.path.join(out, f'road_{n:02d}.png'))
        print('DONE', n, name)


main()
