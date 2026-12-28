"""Ten animated looks for the map's WATER (user 2026-12-19: "das Wasser gefaellt mir noch
nicht auf der ganzen Karte"), as real voxel renders in the map's own world (same block size,
sun, camera as terrain_voxel.py): a small pond with a sand bank, grass, reeds, stones and a
jetty, so the water is judged in context. Each look is a loop of NF frames.

    blender -b -P tool/blender/water_mockups.py -- <out_dir> <n> [<n> ...]

Writes <out_dir>/w<n>_<frame>.png. The water is a height field of voxel columns (0, 1 or 2
blocks above the calm level) with a colour per column, rebuilt every frame; the bank,
decor and jetty are built once. Every look is periodic in the frame phase p = frame / NF.
"""
import math
import os
import random
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pro_kit as K  # noqa: E402
import render_building as rb  # noqa: E402
import terrain_voxel as TV  # noqa: E402

GU = TV.GU
NF = int(os.environ.get('WATER_NF', 12))
HALF = 124                     # the patch is 2*HALF blocks wide (~4 tiles)
LAKE_R = 74                    # mean lake radius, blocks
SAND_W = 14                    # width of the sand bank around the lake
BANK_TOP = 4                   # bank columns are 4 blocks, the water surface sits at 2 + h
TAU = 2 * math.pi


def lake_r(th):
    return LAKE_R + 11 * math.sin(3 * th + 0.6) + 7 * math.sin(5 * th + 2.0) + 4 * math.sin(2 * th)


def depth_at(x, y):
    """Blocks of water between this column and the nearest bank (>0 inside the lake)."""
    return lake_r(math.atan2(y, x)) - math.hypot(x, y)


def hsh(a, b=0, c=0):
    a, b, c = int(a), int(b), int(c)
    n = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791)
    n = (n ^ (n >> 13)) * 1274126177
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


# ── the bank, built once ─────────────────────────────────────────────────
G_PAL = ['#548e26', '#487f22', '#639529', '#e6d3a4', '#decb98', '#d6c08c',
         '#8d8f93', '#6f7176', '#4f8a2a', '#8a5a2e', '#6e4522', '#b09a6c', '#3d7a2a']


def bank():
    v = TV.Vox(G_PAL, GU)
    r = random.Random(7)
    for x in range(-HALF, HALF):
        for y in range(-HALF, HALF):
            d = depth_at(x + 0.5, y + 0.5)
            if d > 0:
                continue                             # water: built per frame
            if d > -SAND_W:
                n = hsh(x // 3, y // 3)
                c = 3 if n < 0.4 else (4 if n < 0.8 else 5)
                if r.random() < 0.05:
                    c = 11
            else:
                n = hsh(x // 4, y // 4, 9)
                c = 0 if n < 0.45 else (1 if n < 0.7 else 2)
                if r.random() < 0.15:
                    c = r.choice([0, 1, 2])
            top = BANK_TOP
            if d > -3:
                top = BANK_TOP - 1                   # the wet rim slopes down into the water
            v.box(x, y, 0, x + 1, y + 1, top, c) if top > 0 else None
    # reeds: clusters of thin green stalks on the sand rim
    for k in range(9):
        th = r.uniform(0, TAU)
        rr = lake_r(th) + r.uniform(-1, 5)
        cx, cy = rr * math.cos(th), rr * math.sin(th)
        for _ in range(7):
            sx, sy = int(cx + r.uniform(-4, 4)), int(cy + r.uniform(-4, 4))
            if depth_at(sx, sy) < -2:
                for z in range(BANK_TOP, BANK_TOP + r.randint(5, 9)):
                    v.put(sx, sy, z, 8 if z % 3 else 12)
    # stones on the bank
    for th, rad in ((0.9, 5), (3.3, 6), (5.2, 4)):
        rr = lake_r(th) + 6
        cx, cy = rr * math.cos(th), rr * math.sin(th)
        v.ball(int(cx), int(cy), BANK_TOP + 1, rad, rad * 0.8, rad * 0.6,
               lambda x, y, z: 6 if hsh(x, y, z) < 0.6 else 7, rng=r, jitter=0.15)
    # a jetty: planks on posts running from the south-east bank out over the water
    th = -0.75
    for s in range(-6, 46):
        px, py = int(math.cos(th) * (lake_r(th) + 4) - s * math.cos(th)), int(math.sin(th) * (lake_r(th) + 4) - s * math.sin(th))
        for w in (-3, -2, -1, 0, 1, 2):
            qx, qy = px - int(math.sin(th) * w), py + int(math.cos(th) * w)
            v.put(qx, qy, 5, 9 if (s // 3) % 2 else 10)
        if s % 12 == 0:
            for w in (-3, 2):
                qx, qy = px - int(math.sin(th) * w), py + int(math.cos(th) * w)
                v.box(qx, qy, 0, qx + 2, qy + 2, 5, 10)
    return v


# ── the ten looks: each returns (palette, column(x, y, d, p) -> (colour, h), overlay(p) -> [(x,y,z,c)]) ──
def look1():                    # Wellen: a real height field, two crossing swells, foam crests
    pal = ['#1f86ad', '#2fa6cc', '#5cc4e0', '#d8f4fa', '#78d4de']

    def col(x, y, d, p):
        wx = 0.22 * math.sin(TAU * (y / 61 + p)) + 0.15 * math.sin(TAU * (x / 37 - 2 * p))      # warp: no egg-carton
        v = math.sin(TAU * ((x + 0.55 * y) / 44 + wx - p)) + 0.6 * math.sin(TAU * ((x - 0.35 * y) / 29 - wx - 2 * p) + 1.0)
        if d < 10:
            return 4, 1
        h = 0 if v < -0.55 else (1 if v < 0.75 else 2)
        return (3 if v > 1.25 else [0, 1, 2][h]), h
    return pal, col, lambda p: []


def look2():                    # Glitzern: calm flat water, drifting tones, twinkling sparkles
    pal = ['#2fa6cc', '#279cc4', '#3bb4d6', '#2092b8', '#f4fbff', '#bfeaf6']

    def col(x, y, d, p):
        t = math.sin(TAU * (x / 53 + p)) + math.sin(TAU * (y / 41 - p)) + math.sin(TAU * ((x + y) / 67 + 2 * p))
        c = 3 if t < -0.9 else (0 if t < 0.2 else (2 if t < 1.4 else 1))
        ph = hsh(x // 2, y // 2, 5)
        if hsh(x // 2, y // 2, 1) < 0.045:
            f = (p + ph) % 1.0
            if f < 0.18:
                return 4, 1
            if f < 0.3:
                return 5, 1
        return c, 1
    return pal, col, lambda p: []


def look3():                    # Ringe: raindrop rings spreading over flat water
    pal = ['#2d9fc6', '#2693bb', '#3bb0d3', '#bfeaf6', '#e9f9fd']
    rnd = random.Random(3)
    drops = [(rnd.uniform(-45, 45), rnd.uniform(-45, 45), rnd.random()) for _ in range(7)]

    def col(x, y, d, p):
        n = math.sin(TAU * (x / 70 + y / 90)) + math.sin(TAU * (y / 55 - x / 80))
        c = 1 if n < -0.5 else (0 if n < 0.8 else 2)
        for (dx, dy, ph) in drops:
            f = (p + ph) % 1.0
            rad = f * 26
            dist = math.hypot(x - dx, y - dy)
            if abs(dist - rad) < 1.7 and f < 0.85:
                return (4 if f < 0.35 else 3), (2 if f < 0.5 else 1)
        return c, 1
    return pal, col, lambda p: []


def look4():                    # Fluss: dashes of current streaming along the diagonal, foam at the bank
    pal = ['#2a9dc4', '#2390b9', '#3cb2d6', '#9fe0ee', '#eaf9fd']

    def col(x, y, d, p):
        u, w = (x + y), (x - y)
        k = int(w // 4)
        f = (u / 40.0 + hsh(k, 3) * 3 - 2 * p) % 1.0
        if d < 5:
            return (4 if hsh(x // 2, y // 2, int(p * 6)) < 0.5 else 3), 1
        if f < 0.2:
            return 3, 2 if f < 0.1 else 1
        return (1 if hsh(k, 9) < 0.5 else 0), 1
    return pal, col, lambda p: []


def look5():                    # Tiefe + Schaum: turquoise shallows to deep blue, foam lapping at the bank
    pal = ['#7fd8d0', '#3bb4d6', '#2092b8', '#1a73a0', '#f2fcfd', '#bfeaf0']

    def col(x, y, d, p):
        a = math.atan2(y, x)
        lap = 5 + 4 * math.sin(TAU * p + 3 * a) + 1.5 * math.sin(TAU * 2 * p + 7 * a)
        if abs(d - lap) < 1.4:
            return 4, 2
        if d < lap - 1.4:
            return 5, 1
        c = 0 if d < 18 else (1 if d < 34 else (2 if d < 52 else 3))
        if hsh(x // 3, y // 3, 4) < 0.12 and c < 3:
            c += 1
        return c, 1
    return pal, col, lambda p: []


def look6():                    # Seerosen-Teich: calm green-blue pond, pads and blossoms bobbing
    pal = ['#2a8296', '#237489', '#318fa3', '#5aa63a', '#3f8a2a', '#f4a6c0', '#f7e7a8', '#a8dcd4']
    pads = [(-30, 18, 8, 0.0), (-12, -26, 7, 0.3), (24, 22, 9, 0.55), (34, -12, 6, 0.8), (6, 8, 6, 0.15),
            (-40, -14, 6, 0.65)]

    def col(x, y, d, p):
        t = math.sin(TAU * (x / 60 + p)) + math.sin(TAU * (y / 48 - p))
        c = 1 if t < -0.7 else (0 if t < 0.8 else 2)
        for (cx, cy, r, ph) in pads:                       # ripple ring round each pad
            dd = math.hypot(x - cx, y - cy)
            if abs(dd - (r + 3 + 3 * ((p + ph) % 1.0))) < 1.0 and ((p + ph) % 1.0) < 0.7:
                return 7, 1
        return c, 1

    def over(p):
        o = []
        for i, (cx, cy, r, ph) in enumerate(pads):
            dz = 1 if math.sin(TAU * (p + ph)) > 0 else 0
            ox, oy = cx + 1.5 * math.sin(TAU * (p + ph)), cy + 1.5 * math.cos(TAU * (p + ph))
            for x in range(int(ox - r), int(ox + r) + 1):
                for y in range(int(oy - r), int(oy + r) + 1):
                    dd = math.hypot(x - ox, y - oy)
                    ang = math.atan2(y - oy, x - ox)
                    if dd <= r and not (abs(ang - (ph * 5 % 6 - 3)) < 0.22):
                        o.append((x, y, 3 + dz, 3 if (x + y) % 5 else 4))
            if i % 2 == 0:
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    o.append((int(ox) + dx, int(oy) + dy, 4 + dz, 5))
                o.append((int(ox), int(oy), 5 + dz, 6))
        return o
    return pal, col, over


def look7():                    # Kaustik: a bright pool with a moving net of light
    pal = ['#35bfd8', '#2eb2cf', '#4cc9e0', '#b4f2f6', '#e8fbfc']

    def col(x, y, d, p):
        c = (math.sin(TAU * (x / 19 + p + 0.15 * math.sin(TAU * y / 37))) +
             math.sin(TAU * (y / 21 - p + 0.15 * math.sin(TAU * x / 41))) +
             math.sin(TAU * ((x + y) / 27 + 2 * p)))
        if abs(c) < 0.28:
            return 3, 1
        if abs(c) < 0.45:
            return 2, 1
        return (1 if c < 0 else 0), 1
    return pal, col, lambda p: []


def look8():                    # Schaumkronen: long swells rolling in, broken foam crests, foam lapping the bank
    pal = ['#1c78a2', '#2590b8', '#37a9cd', '#f2fcfd', '#8fdcea', '#175f88']

    def col(x, y, d, p):
        lap = 2.5 + 2.0 * math.sin(TAU * p + 0.05 * (x + y))
        if d < lap:
            return 3, 2
        s = ((x + 0.5 * y) / 36.0 + 0.25 * math.sin(TAU * (y / 70.0 + p)) - p) % 1.0
        if s < 0.09:
            return (3 if hsh(x // 7, y // 7, 4) < 0.7 else 4), 2
        if s < 0.2:
            return 4, 1
        if s < 0.55:
            return 2, 1
        return (5 if s > 0.8 else 1), (0 if s > 0.8 else 1)
    return pal, col, lambda p: []


def look9():                    # Leuchten: dark mystic water with glowing motes drifting up
    pal = ['#14708f', '#115f80', '#1a82a0', '#2fb8c8', '#7ef5e8']
    motes = [(hsh(i, 1) * 120 - 60, hsh(i, 2) * 120 - 60, hsh(i, 3)) for i in range(40)]

    def col(x, y, d, p):
        t = math.sin(TAU * (x / 64 - p)) + math.sin(TAU * (y / 50 + p)) + math.sin(TAU * ((x - y) / 80 + 2 * p))
        c = 1 if t < -0.8 else (0 if t < 0.7 else 2)
        if d < 8:
            c = 3 if hsh(x, y, int(p * 6)) < 0.07 else 2
        return c, 1

    def over(p):
        o = []
        for (mx, my, ph) in motes:
            if depth_at(mx, my) < 6:
                continue
            f = (p + ph) % 1.0
            z = 3 + int(f * 11)
            gx, gy = int(mx + 3 * math.sin(TAU * (f + ph))), int(my + 3 * math.cos(TAU * (f + ph)))
            if 0.08 < f < 0.92:
                o.append((gx, gy, z, 4))
                if f > 0.4 and f < 0.6:
                    o += [(gx + 1, gy, z, 3), (gx - 1, gy, z, 3), (gx, gy + 1, z, 3), (gx, gy - 1, z, 3)]
            if f < 0.3:                                     # a glow spot on the surface under it
                o.append((gx, gy, 3, 3))
        return o
    return pal, col, over


def look10():                   # Tinte: large soft swirls, low contrast, minimal
    pal = ['#2b9fc6', '#36aad0', '#45b6d8', '#58c2de', '#a8e6f0']

    def col(x, y, d, p):
        a = math.sin(TAU * (x / 44 + 0.35 * math.sin(TAU * (y / 58 + p))))
        b = math.sin(TAU * (y / 47 + 0.35 * math.sin(TAU * (x / 63 - p))))
        v = a + b
        c = 0 if v < -0.9 else (1 if v < 0.0 else (2 if v < 0.9 else 3))
        if v > 1.75:
            c = 4
        return c, 1
    return pal, col, lambda p: []


LOOKS = [look1, look2, look3, look4, look5, look6, look7, look8, look9, look10]
EMISSIVE = {9: {3: 3.0, 4: 8.0}}           # look number -> palette index -> glow strength


def build(vox, name, emissive=None, mat=None):
    emissive = emissive or {}
    kw = dict(rough=0.9, bump=0.0, vary=0.0)
    kw.update(mat or {})                                   # glossy water for the realistic looks
    mats = []
    for i, h in enumerate(vox.palette):
        if i in emissive:
            mats.append(K.plain(f'{name}_{i}', h, emit=h, emit_strength=emissive[i], **kw))
        else:
            mats.append(K.plain(f'{name}_{i}', h, **kw))
    bm = bmesh.new()
    u = vox.u
    dirs = [((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))),
            ((-1, 0, 0), ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1))),
            ((0, 1, 0), ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1))),
            ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
            ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
            ((0, 0, -1), ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)))]
    cache = {}
    for (x, y, z), c in vox.v.items():
        for d, quad in dirs:
            if (x + d[0], y + d[1], z + d[2]) in vox.v:
                continue
            vs = []
            for o in quad:
                k = (x + o[0], y + o[1], z + o[2])
                if k not in cache:
                    cache[k] = bm.verts.new((k[0] * u, k[1] * u, k[2] * u))
                vs.append(cache[k])
            f = bm.faces.new(vs)
            f.material_index = c
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def water_vox(pal, col, over, p, soft=False):
    v = TV.Vox(pal, GU)
    for x in range(-HALF, HALF):
        for y in range(-HALF, HALF):
            d = depth_at(x + 0.5, y + 0.5)
            if d <= 0:
                continue
            if soft:                               # the realistic looks: an uneven lake bed, not a clover of rings
                d = (d + 20 * math.sin(TAU * x / 130 + 0.7) * math.sin(TAU * y / 105) + 11 * math.sin(TAU * (x - y) / 77 + 1.3)
                     + 8 * math.sin(TAU * (x + 0.5 * y) / 53 + 2.1) + 14)
            c, h = col(x + 0.5, y + 0.5, d, p)
            v.box(x, y, 0, x + 1, y + 1, 2 + h, c)
    for (x, y, z, c) in over(p):
        if depth_at(x, y) > 0:
            v.put(x, y, z, c)
    return v


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    out = os.path.abspath(argv[0])
    which = [int(a) for a in argv[1:]] or list(range(1, 11))
    os.makedirs(out, exist_ok=True)
    for n in which:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        ground = build(bank(), 'bank')
        K.lighting()
        scene = bpy.context.scene
        rb.frame(HALF * 2 * GU, HALF * 2 * GU, TV.TILE_SCALE, 0.62, fit=False)
        TV.setup_cycles(scene, 10, transparent=True)
        scene.view_settings.exposure = -0.2
        pal, col, over = LOOKS[n - 1]()
        for f in range(NF):
            p = f / NF
            wob = build(water_vox(pal, col, over, p, soft=n >= 11), f'water{n}_{f}', EMISSIVE.get(n), GLOSS.get(n))
            scene.render.filepath = os.path.join(out, f'w{n:02d}_{f:02d}.png')
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(wob, do_unlink=True)
        print('look', n, 'done')




# ═══ the REALISTIC set (looks 11-20, user 2026-12-19: "10 mehr, realistischer") ═══════════
# Glossy water (it mirrors the sky), the bottom shows through the shallows (sand, pebbles,
# caustic light), depth darkens the colour, sun glints sit on the wave facets.
GLOSS_MAT = dict(rough=0.10, bump=0.35, bump_scale=220.0)
GLOSS = {n: GLOSS_MAT for n in range(11, 21)}
GLOSS[20] = dict(rough=0.22, bump=0.35, bump_scale=220.0)


class PB:
    """A palette that grows as colours are asked for (quantised mixes keep it small)."""
    def __init__(self):
        self.l, self.m = [], {}

    def __call__(self, h):
        if h not in self.m:
            self.m[h] = len(self.l)
            self.l.append(h)
        return self.m[h]


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t, steps=7):
    t = round(max(0.0, min(1.0, t)) * steps) / steps
    ra, rb_ = _rgb(a), _rgb(b)
    return '#%02x%02x%02x' % tuple(int(ra[i] + (rb_[i] - ra[i]) * t) for i in range(3))


def far(x, y):
    """0 at the near corner of the screen (camera side), 1 far away (for sky reflection)."""
    return max(0.0, min(1.0, (y - x) / 170.0 + 0.5))


SANDS = ['#cdb98a', '#d6c597', '#c2ad7c', '#b79f72']
PEBBLES = ['#8a8d90', '#a39a8c', '#6f7377', '#b3a58e']


def bottom(x, y):
    """What lies under the water: sand with pebbles and a few big stones."""
    n = hsh(x // 4, y // 4, 2)
    if n < 0.16:
        return PEBBLES[int(hsh(x // 4, y // 4, 3) * 4)]
    return SANDS[int(hsh(x // 2, y // 2, 4) * 4)]


def caustic(x, y, p):
    c = (math.sin(TAU * (x / 17 + p + 0.15 * math.sin(TAU * y / 33))) +
         math.sin(TAU * (y / 19 - p + 0.15 * math.sin(TAU * x / 37))) +
         math.sin(TAU * ((x + y) / 25 + 2 * p)))
    return abs(c) < 0.32


def look11():                   # Spiegelsee: glossy mirror, the sky gradient, soft long reflections, a few glints
    pb = PB()

    def col(x, y, d, p):
        deep = mix('#2f7f8a', '#1b5472', d / 60.0)
        wx = 0.35 * math.sin(TAU * (y / 57.0 + p)) + 0.2 * math.sin(TAU * (x / 43.0 - p))
        v = math.sin(TAU * ((0.9 * x + 0.25 * y) / 47.0 + wx)) + 0.6 * math.sin(TAU * ((0.3 * x - y) / 71.0 - wx + 0.5))
        base = mix(deep, '#b9dcec', 0.12 + 0.34 * far(x, y) + 0.10 * v)
        if v > 1.25 and hsh(x // 3, y // 3, 3) < 0.35:
            return pb(mix(base, '#f6fcff', 0.6)), 2
        return pb(base), 1
    return pb.l, col, lambda p: []


def look12():                   # Bergsee: crystal clear, pebbles + caustics down to the deeps
    pb = PB()

    def col(x, y, d, p):
        tint = mix('#2f9aa6', '#144f6e', d / 75.0)
        b = bottom(x, y)
        if caustic(x, y, p) and d < 55:
            b = mix(b, '#fff6d0', 0.55)
        alpha = min(1.0, 0.18 + d / 62.0)                           # how much of the water colour covers the bottom
        c = mix(b, tint, alpha)
        c = mix(c, '#cfe8f2', 0.06 + 0.16 * far(x, y))
        return pb(c), 1
    return pb.l, col, lambda p: []


def look13():                   # Windwellen: fine ripple trains inside gusts, soft shading
    pb = PB()

    def col(x, y, d, p):
        gust = math.sin(TAU * ((x - 0.6 * y) / 85 + p)) + 0.6 * math.sin(TAU * ((y + 0.4 * x) / 60 - 2 * p))
        g = 0.5 + 0.5 * math.tanh(1.6 * gust)                      # 0 calm, 1 gusty
        base = mix('#2a7f9c', '#1d5f80', g * 0.6)
        base = mix(base, '#bcdcea', 0.10 + 0.24 * far(x, y) - 0.08 * g)
        v = math.sin(TAU * ((0.9 * x + 0.45 * y) / 8.0 - 3 * p + 0.35 * math.sin(TAU * (y / 31.0 + p))))
        w = v * g
        if w > 0.55 and hsh(x // 2, y // 2, 3) < 0.8:
            return pb(mix(base, '#eef9fd', 0.5)), 2
        return pb(mix(base, '#143f58', 0.25 * max(0.0, -w))), 1
    return pb.l, col, lambda p: []


def look14():                   # Flussbett: current over stones, foam round the boulders
    pb = PB()
    rocks = [(-34, -20, 9), (6, 24, 10), (30, -8, 8), (-8, 2, 7), (-44, 22, 6), (44, 20, 7)]

    def col(x, y, d, p):
        for (cx, cy, r) in rocks:
            dd = math.hypot(x - cx, y - cy)
            if dd < r:
                return pb('#8a8d92' if hsh(x // 2, y // 2) < 0.6 else '#6f7378'), 3
            if abs(dd - (r + 3 + 2 * math.sin(TAU * p + cx))) < 1.6:
                return pb('#f4fbfd'), 2
        b = bottom(x, y)
        alpha = min(1.0, 0.35 + d / 80.0)
        c = mix(b, mix('#4aa6a2', '#1d6a86', d / 70.0), alpha)
        f = ((x + y) / 34.0 + hsh((x - y) // 4, 7) * 2 - 2 * p) % 1.0          # the current's light streaks
        if f < 0.16:
            return pb(mix(c, '#e9f7f8', 0.5)), 2 if f < 0.07 else 1
        return pb(c), 1
    return pb.l, col, lambda p: []


def look15():                   # Algenteich: murky green, algae mats, duckweed, mirrored sky
    pb = PB()

    def col(x, y, d, p):
        base = mix('#3d6f4a', '#27503f', d / 60.0)
        base = mix(base, '#b8d2cc', 0.05 + 0.20 * far(x, y))
        a = math.sin(TAU * (x / 47 + 0.3 * math.sin(TAU * (y / 63 + p)))) + math.sin(TAU * (y / 39 - 0.3 * math.sin(TAU * (x / 51 - p))))
        if a > 0.85:
            return pb(mix('#6c8f3a', '#86a844', hsh(x // 2, y // 2, 5))), 1
        if hsh(x, y, 6) < 0.012:
            return pb('#9bd44a'), 1
        v = math.sin(TAU * ((x + 0.6 * y) / 21 - p)) * math.sin(TAU * ((0.5 * x - y) / 31 + p))
        return pb(mix(base, '#e1f0ea', 0.28) if v > 0.7 else base), 1
    return pb.l, col, lambda p: []


def look16():                   # Lagune: turquoise over rippled sand, deep azure beyond
    pb = PB()

    def col(x, y, d, p):
        bar = math.sin(TAU * x / 90 + 1) + math.sin(TAU * y / 70)                   # sandbars: shallower stretches
        dd = d - 7 * bar
        ripple = math.sin(TAU * ((x + 0.5 * y) / 9.0 + 0.3 * math.sin(TAU * y / 45)))
        b = mix('#e8d9a8', '#d2c08c', 0.5 + 0.5 * ripple)
        if caustic(x, y, p) and dd < 48:
            b = mix(b, '#fffbe0', 0.5)
        tint = mix('#4fd4c8', '#176fa8', (dd - 6) / 80.0)
        alpha = max(0.0, min(1.0, 0.12 + dd / 60.0))
        c = mix(b, tint, alpha)
        c = mix(c, '#d6f1f6', 0.05 + 0.14 * far(x, y))
        return pb(c), 1
    return pb.l, col, lambda p: []


def look17():                   # Sonnenglitzer: irregular chop, facets throw the sun back along a glitter road
    pb = PB()

    def col(x, y, d, p):
        wx = 0.3 * math.sin(TAU * (y / 29.0 + p)) + 0.2 * math.sin(TAU * (x / 37.0 - 2 * p))
        a = math.sin(TAU * ((x + 0.7 * y) / 31.0 - p + wx))
        b = math.sin(TAU * ((0.6 * x - y) / 19.0 - 2 * p + 1.3 - wx))
        c = math.sin(TAU * ((x - 0.3 * y) / 13.0 + 3 * p + 0.4 + 0.5 * wx))
        v = a + 0.7 * b + 0.45 * c
        base = mix('#1e6a92', '#174f78', 0.5 - 0.22 * v)
        base = mix(base, '#9fcbe0', 0.06 + 0.20 * far(x, y))
        road = max(0.0, 1.0 - abs((x - y) / 120.0 - 0.15) * 3.0)
        if v > 1.15:
            if hsh(x // 2, y // 2, int(p * 12)) * road > 0.30:
                return pb('#fffbea'), 2
            return pb(mix(base, '#e6f6fb', 0.5)), 2
        return pb(base), (0 if v < -1.25 else 1)
    return pb.l, col, lambda p: []


def look18():                   # Brandung: swell, then white lace foam running up the bank and back
    pb = PB()

    def col(x, y, d, p):
        lap = 3 + 11 * (0.5 + 0.5 * math.sin(TAU * p + 0.04 * (x + y))) ** 1.5
        if d < lap:
            lace = hsh(x // 2, y // 2, 8) + 0.3 * math.sin(TAU * (d / 5.0 - p))
            if d < lap - 3 or lace > 0.35:
                return pb(mix('#f6fcfd', '#cfe9ee', hsh(x, y, 2))), 2
            return pb('#6fc9cf'), 1
        s = ((x + 0.5 * y) / 40.0 + 0.2 * math.sin(TAU * (y / 80.0 + p)) - p) % 1.0
        base = mix('#58bfc9', '#1f7fa8', d / 55.0)
        if s < 0.07:
            return pb('#f2fbfd' if hsh(x // 5, y // 5, 1) < 0.7 else '#bfe6ee'), 2
        if s < 0.16:
            return pb(mix(base, '#d5eff4', 0.45)), 1
        return pb(mix(base, '#175f86', 0.35) if s > 0.82 else base), (0 if s > 0.82 else 1)
    return pb.l, col, lambda p: []


def look19():                   # Dämmerung: low sun, orange sky mirrored in violet-blue water, a broken glitter road
    pb = PB()

    def col(x, y, d, p):
        f = far(x, y)
        wx = 0.3 * math.sin(TAU * (y / 47.0 + p)) + 0.2 * math.sin(TAU * (x / 61.0 - p))
        v = math.sin(TAU * ((x + 0.3 * y) / 53.0 + wx)) + 0.7 * math.sin(TAU * ((0.4 * x - y) / 37.0 - wx))
        base = mix('#2c3f78', '#e0905a', max(0.0, f - 0.20) * 1.2 + 0.06 * v)
        base = mix(base, '#18284f', d / 120.0 * 0.4)
        road = max(0.0, 1.0 - abs((x + y) / 110.0) * 2.6) * f
        if v > 1.0 and hsh(x // 3, y // 2, int(p * 12)) < 0.55 * road + 0.05:
            return pb('#ffe2b0'), 2
        return pb(base), 1
    return pb.l, col, lambda p: []


def look20():                   # Regen: dimpled grey-blue surface, rings and splash crowns, falling drops
    pb = PB()
    rnd = random.Random(11)
    drops = [(rnd.uniform(-60, 60), rnd.uniform(-60, 60), rnd.random()) for _ in range(34)]

    def col(x, y, d, p):
        base = mix('#4d7f95', '#38687f', 0.5 + 0.5 * math.sin(TAU * (x / 61 + y / 83)))
        base = mix(base, '#a8bfca', 0.08 + 0.16 * far(x, y))
        for (dx, dy, ph) in drops:
            f = (p * 2 + ph) % 1.0 if False else (p + ph) % 1.0
            rad = f * 15
            dist = math.hypot(x - dx, y - dy)
            if abs(dist - rad) < 1.3 and f < 0.8:
                return pb(mix(base, '#e4eff4', 0.7 - f * 0.6)), (2 if f < 0.3 else 1)
        return pb(base), 1

    def over(p):
        o = []
        for (dx, dy, ph) in drops:
            f = (p + ph) % 1.0
            if f < 0.12:                                    # the splash crown
                for ax in range(4):
                    a = ax * math.pi / 2 + ph * 6
                    o.append((int(dx + 2 * math.cos(a)), int(dy + 2 * math.sin(a)), 4, 0))
            if 0.9 < f:                                      # the drop falling in
                z = 4 + int((1.0 - f) * 60)
                o.append((int(dx), int(dy), z, 0))
                o.append((int(dx), int(dy), z + 1, 0))
        return o
    pal = pb.l
    pb('#e8f2f6')                                            # colour 0 = white for the splashes
    pb.l.insert(0, pb.l.pop())                               # keep index 0 white
    pb.m = {h: i for i, h in enumerate(pb.l)}
    return pal, col, over


LOOKS += [look11, look12, look13, look14, look15, look16, look17, look18, look19, look20]


if __name__ == "__main__":
    main()
