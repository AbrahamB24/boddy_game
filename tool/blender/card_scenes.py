"""Voxel scenes for the trading cards: one per element (user 2026-11-19: "alles
in der richtigen Grafik" - the card backgrounds must be built from the game's
own cubes, not painted).

    blender --background --python tool/blender/card_scenes.py -- \
        [fire,fire2,water,plant,lightning,ice,stone,light,shadow|all] \
        [--samples 48] [--out assets/images/cards]

Writes bg_<scene>.webp (640x715). Every scene is made of unit cubes (voxels)
with a per-cube colour and an optional emission (lava, lightning, light), seen
by an orthographic camera pitched 34 degrees, like the monsters' front view.

Layout (x sideways, y depth away from the camera, z up):
  * the monster stands at about x=0, y=0 - keep |x| < 7 and y < 5 clear,
  * props go to the sides (|x| >= 8) and the back,
  * the sky is a one-cube-thick voxel wall at y=22.
"""
import math
import os
import random
import sys

import colorsys

import bmesh
import bpy
from mathutils import Vector

W, H = 640, 715
VAR = 0                   # 0 = the hand-placed scene of a species, 1.. = random layout variants
RV = random.Random(1)


def var(fixed, make):
    return fixed if VAR == 0 else make()


def flip(n):
    return [-1, 1] * n

VIEW_H = 34.0            # world units visible vertically
PITCH = math.radians(34)
SKY_Y = 22
X0, X1, Y0, Y1 = -19, 19, -9, SKY_Y - 1


def lin(h):
    """#rrggbb -> linear rgb tuple."""
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


S = 2                     # sub-voxels per world unit: every cube is 1/S unit


class Vox:
    """Scene authored in world units; stored as fine cubes of size 1/S."""

    def __init__(self, seed=1):
        self.v = {}
        self.r = random.Random(seed)

    def _col(self, color, jit):
        c = lin(color) if isinstance(color, str) else color
        j = 1.0 + (self.r.random() - 0.5) * 2 * jit
        return (min(1, c[0] * j), min(1, c[1] * j), min(1, c[2] * j))

    def add(self, x, y, z, color, emit=0.0, jit=0.10):
        """One fine cube at (x, y, z) in world units."""
        k = (round(x * S), round(y * S), round(z * S))
        self.v[k] = (*self._col(color, jit), emit)

    def cell(self, x, y, z, color, emit=0.0, jit=0.10):
        """A whole unit cell (S^3 fine cubes), each jittered a little."""
        for i in range(S):
            for j in range(S):
                for k in range(S):
                    self.v[(x * S + i, y * S + j, z * S + k)] = (*self._col(color, jit), emit)

    def box(self, x0, y0, z0, x1, y1, z1, color, emit=0.0, jit=0.1):
        """Inclusive unit box."""
        for x in range(round(x0 * S), round((x1 + 1) * S)):
            for y in range(round(y0 * S), round((y1 + 1) * S)):
                for z in range(round(z0 * S), round((z1 + 1) * S)):
                    self.v[(x, y, z)] = (*self._col(color, jit), emit)

    def sphere(self, cx, cy, cz, r, color, emit=0.0, jit=0.1, sy=1.0, sz=1.0):
        R = int(math.ceil(r * S)) + 1
        for i in range(-R, R + 1):
            for j in range(-R, R + 1):
                for k in range(-R, R + 1):
                    if (i / S / r) ** 2 + (j / S / (r * sy)) ** 2 + (k / S / (r * sz)) ** 2 <= 1.0:
                        self.add(cx + i / S, cy + j / S, cz + k / S, color, emit, jit)

    def disc_y(self, cx, cz, y, r, color, emit=0.0, jit=0.05):
        """A disc standing on the sky wall (facing the camera)."""
        R = int(r * S) + 1
        for i in range(-R, R + 1):
            for k in range(-R, R + 1):
                if (i / S) ** 2 + (k / S) ** 2 <= r * r:
                    for dy in range(S):
                        self.add(cx + i / S, y + dy / S, cz + k / S, color, emit, jit)

    def cone(self, cx, cy, z0, r0, h, colors, emit=0.0, jit=0.1):
        for dz in range(int(h * S)):
            t = dz / max(1, h * S - 1)
            r = r0 * (1 - t) + 0.3
            col = colors[min(len(colors) - 1, int(t * len(colors)))] if isinstance(colors, list) else colors
            e = emit[min(len(emit) - 1, int(t * len(emit)))] if isinstance(emit, list) else emit
            R = int(r * S) + 1
            for i in range(-R, R + 1):
                for j in range(-R, R + 1):
                    if (i / S) ** 2 + (j / S) ** 2 <= r * r:
                        self.add(cx + i / S, cy + j / S, z0 + dz / S, col, e, jit)

    def line(self, p0, p1, color, emit=0.0, thick=0, jit=0.05):
        n = int(max(abs(p1[i] - p0[i]) for i in range(3)) * S * 2) + 1
        for i in range(n + 1):
            t = i / n
            x, y, z = (p0[k] + (p1[k] - p0[k]) * t for k in range(3))
            if thick:
                self.sphere(x, y, z, thick, color, emit, jit)
            else:
                self.add(x, y, z, color, emit, jit)


# ── building the mesh ───────────────────────────────────────────────────────
FACES = [((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
         ((-1, 0, 0), [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)]),
         ((0, 1, 0), [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)]),
         ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
         ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),
         ((0, 0, -1), [(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)])]


def build(vox):
    bm = bmesh.new()
    lay = bm.loops.layers.float_color.new('Col')
    for (x, y, z), (r, g, b, e) in vox.v.items():
        for (dx, dy, dz), quad in FACES:
            if (x + dx, y + dy, z + dz) in vox.v:
                continue
            vs = [bm.verts.new(((x + qx - .5) / S, (y + qy - .5) / S, (z + qz - .5) / S)) for qx, qy, qz in quad]
            try:
                f = bm.faces.new(vs)
            except ValueError:
                continue
            for lp in f.loops:
                lp[lay] = (r, g, b, e)
    mesh = bpy.data.meshes.new('vox')
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new('vox', mesh)
    bpy.context.collection.objects.link(ob)
    mat = bpy.data.materials.new('vox')
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    pr = nt.nodes.new('ShaderNodeBsdfPrincipled')
    at = nt.nodes.new('ShaderNodeAttribute')
    at.attribute_name = 'Col'
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 1.4
    nt.links.new(at.outputs['Color'], pr.inputs['Base Color'])
    nt.links.new(at.outputs['Color'], pr.inputs['Emission Color'])
    nt.links.new(at.outputs['Alpha'], mul.inputs[0])
    nt.links.new(mul.outputs[0], pr.inputs['Emission Strength'])
    pr.inputs['Roughness'].default_value = 0.85
    nt.links.new(pr.outputs['BSDF'], out.inputs['Surface'])
    mesh.materials.append(mat)
    return ob


# ── shared pieces ───────────────────────────────────────────────────────────
def lerp_hex(a, b, t):
    ca, cb = lin(a), lin(b)
    return tuple(ca[i] + (cb[i] - ca[i]) * t for i in range(3))


def sky(V, stops, emit=0.55, zmax=26):
    """Voxel wall at SKY_Y; `stops` = [(t, '#hex')], t from the ground (0) up (1)."""
    for z in range(0, zmax):
        t = z / (zmax - 1)
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                u = (t - stops[i][0]) / max(1e-6, stops[i + 1][0] - stops[i][0])
                col = lerp_hex(stops[i][1], stops[i + 1][1], u)
                break
        else:
            col = lin(stops[-1][1])
        for x in range(X0, X1 + 1):
            V.cell(x, SKY_Y, z, col, emit, 0.03)


def noise(x, y, s=1.0):
    return (math.sin(x * 0.45 * s + 1.3) + math.sin(y * 0.38 * s + 0.4)
            + math.sin((x + y) * 0.27 * s) + math.sin((x - y * 1.3) * 0.21 * s)) / 4


def ground(V, top, under, hscale=1.6, flat_front=True, emit=0.0, mix=None):
    """Voxel ground with gentle hills. `top`/`under` are colour hexes."""
    for x in range(X0, X1 + 1):
        for y in range(Y0, Y1 + 1):
            h = 0
            if not (flat_front and (y < 6 and abs(x) < 9)):
                h = max(0, int(round(noise(x, y) * hscale + 0.4)))
            for z in range(-2, h):
                V.cell(x, y, z, under, 0, 0.12)
            c = top
            if mix and V.r.random() < mix[1]:
                c = mix[0]
            V.cell(x, y, h, c, emit, 0.1)


def flame(V, x, y, h, base_w=3, hot=False, seed=0):
    r = random.Random(seed)
    cols = ['#d62a0a', '#ff5a10', '#ff9a1a', '#ffd23a', '#fff1a0']
    em = [1.0, 1.2, 1.4, 1.7, 2.0]
    for zi in range(h * S):
        t = zi / max(1, h * S - 1)
        w = base_w * (1 - t) ** 0.8 + 0.4
        k = min(4, int(t * 5))
        ox = (r.random() - 0.5) * 1.4 * t
        R = int(w * S) + 1
        for i in range(-R, R + 1):
            for j in range(-R, R + 1):
                if (i / S) ** 2 + (j / S) ** 2 <= w * w and r.random() > 0.07 * k:
                    V.add(x + i / S + ox, y + j / S, zi / S, cols[min(4, k + (1 if r.random() < 0.25 else 0))], em[k], 0.06)


def rock(V, x, y, r, c1, c2, seed=0):
    rr = random.Random(seed)
    V.sphere(x, y, r * 0.55, r, c1, 0, 0.14, 1.0, 0.7)
    for _ in range(3):
        V.sphere(x + rr.uniform(-r, r) * .8, y + rr.uniform(-r, r) * .8, r * .4, r * .6, c2, 0, 0.14, 1.0, 0.7)


def tree(V, x, y, h, trunk, leaf1, leaf2, seed=0):
    rr = random.Random(seed)
    V.box(x - 1, y - 1, 0, x + 1, y + 1, h - 3, trunk, 0, 0.12)
    for _ in range(7):
        V.sphere(x + rr.uniform(-4, 4), y + rr.uniform(-3, 3), h - 1 + rr.uniform(-2, 3), rr.uniform(3, 5),
                 leaf1 if rr.random() < 0.6 else leaf2, 0, 0.12)


def floaters(V, n, color, emit, x0, x1, y0, y1, z0, z1, seed=3):
    r = random.Random(seed)
    for _ in range(n):
        V.add(r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(z0, z1), color, emit, 0.15)


# ── the scenes ──────────────────────────────────────────────────────────────
def scene_fire(V):
    r = random.Random(5)
    sky(V, [(0, '#ff7a1a'), (0.5, '#8a1c08'), (1, '#1c0505')], 0.6)
    ground(V, '#33201c', '#1e1210', 1.2)
    # smoke
    for i in range(7):
        V.sphere(r.uniform(-17, 17), SKY_Y - 2, r.uniform(15, 23), r.uniform(3, 5), '#3a2a28', 0, 0.1, 0.6, 0.7)
    # volcano
    V.cone(-4, 19, 0, 10, 15, ['#2a1814', '#3a211b', '#4a2a20'], 0, 0.12)
    V.sphere(-4, 19, 14.5, 2.2, '#ff8a1a', 1.6, 0.05)
    for s in range(5):
        a = -1.4 + s * 0.7
        x, y, z = -4, 19, 14
        for k in range(14):
            V.add(x, y - k * 0.3, z - k, '#ff8a1a', 2.0, 0.08)
            x += math.sin(a + k) * 0.6
    # lava river
    for x in range(X0, X1 + 1):
        yc = 8 + 2.2 * math.sin(x * 0.3)
        for y in range(int(yc) - 1, int(yc) + 2):
            V.cell(x, y, 0, '#ff9a1a' if y == int(yc) else '#e05a10', 2.2 if y == int(yc) else 1.5, 0.06)
    # lava cracks
    for _ in range(14):
        x, y = r.uniform(-17, 17), r.uniform(-8, 6)
        for _k in range(6):
            V.cell(int(x), int(y), 0, '#ff7a14', 1.7, 0.1)
            x += r.uniform(-1.4, 1.4)
            y += r.uniform(-1, 1)
    for x, h, w, sd in var([(-13, 13, 2.6, 1), (-9.5, 9, 2.0, 2), (13, 13, 2.6, 3), (9.5, 9, 2.0, 4), (-17, 10, 2.0, 5), (17, 10, 2.0, 6), (-5.5, 5, 1.5, 7), (6, 5, 1.5, 8)], lambda: [(s * RV.uniform(5, 17), RV.randint(5, 13), RV.uniform(1.6, 2.8), RV.randint(1, 99)) for s in flip(4)]):
        flame(V, x, 4 if abs(x) < 10 else 1, h, w, seed=sd)
    rock(V, -11, 12, 2.6, '#2b1a18', '#3a2420', 1)
    rock(V, 12, 13, 3, '#2b1a18', '#3a2420', 2)
    floaters(V, 50, '#ff9a20', 2.0, -17, 17, -6, 18, 2, 20)


def scene_fire2(V):
    r = random.Random(8)
    sky(V, [(0, '#ffe27a'), (0.35, '#ff8a2a'), (1, '#6a1a2a')], 0.65)
    V.disc_y(0, 12, SKY_Y - 1, 8.5, '#fff1a0', 3.0)
    V.disc_y(0, 12, SKY_Y - 1, 6.5, '#ffffd0', 3.4)
    for i in range(18):
        a = i / 18 * math.tau
        V.line((math.cos(a) * 9, SKY_Y - 2, 12 + math.sin(a) * 9), (math.cos(a) * 13, SKY_Y - 2, 12 + math.sin(a) * 13), '#ff9a1a', 2.4, 1)
    ground(V, '#d9742a', '#8a3a18', 1.4, mix=('#f0a040', 0.15))
    for x, h, w, sd in var([(-13, 12, 3.8, 11), (-9, 8, 3, 12), (13, 12, 3.8, 13), (9, 8, 3, 14), (-16, 7, 2.5, 15), (16, 7, 2.5, 16)], lambda: [(s * RV.uniform(7, 17), RV.randint(6, 13), RV.uniform(2.4, 3.8), RV.randint(1, 99)) for s in flip(3)]):
        flame(V, x, 3 if abs(x) < 12 else 0, h, w, seed=sd)
    for x in (-8, 8):
        for z in range(0, 10):
            V.box(x - 1, 12, z, x + 1, 14, z, '#e8c890', 0, 0.1)
    floaters(V, 100, '#ffd23a', 3.0, -17, 17, -6, 18, 2, 20, 9)


def scene_water(V):
    r = random.Random(7)
    sky(V, [(0, '#e4f6ff'), (0.5, '#6cc0f0'), (1, '#2f86d6')], 0.55)
    for cx, cz, s in var([(-10, 17, 1.0), (8, 19, 1.2), (-2, 13, 0.7), (14, 14, 0.8)], lambda: [(RV.uniform(-14, 14), RV.randint(11, 20), RV.uniform(0.6, 1.3)) for _ in range(4)]):
        for k in range(4):
            V.sphere(cx + k * 3 * s - 5, SKY_Y - 1, cz + (k % 2), 3.4 * s, '#ffffff', 0.5, 0.04, 0.4, 0.7)
    # ocean with waves, sandbank in front
    for x in range(X0, X1 + 1):
        for y in range(Y0, Y1 + 1):
            d = math.hypot(x / 9.0, (y + 1) / 6.0)
            if d < 1.0:
                for z in range(-2, 1):
                    V.cell(x, y, z, '#e8d49a' if z == 0 else '#b89a60', 0, 0.1)
                continue
            wave = 1.2 * math.sin(x * 0.55 + y * 0.3) + 0.8 * math.sin(y * 0.8 - x * 0.2)
            h = int(round(wave * 0.7))
            for z in range(-3, h + 1):
                top = z == h
                col = '#ffffff' if (top and wave > 1.9) else ('#6fd0ff' if top and wave > 0.4 else ('#1f90e8' if top else '#0a5fb8'))
                V.cell(x, y, z, col, 0.0, 0.07)
    # big curling waves left and right
    for side in (-1, 1):
        for xo in range(0, 9):
            hgt = int(11 * (xo / 8.0) ** 1.4) + 1
            for y in range(2, 17):
                for z in range(0, hgt):
                    col = '#ffffff' if z >= hgt - 1 else ('#5ec8ff' if z >= hgt - 3 else '#1c86e0')
                    V.cell(side * (X1 - xo), y, z, col, 0, 0.07)
        for k in range(8):
            for y in range(2, 17):
                V.add(side * (X1 - 8 + k * 0.6), y, 11 + int(math.sin(k * 0.4) * 2), '#ffffff', 0.15, 0.05)
    floaters(V, 14, '#ffffff', 0.2, -14, 14, -6, 16, 1, 6, 2)


def scene_plant(V):
    r = random.Random(2)
    sky(V, [(0, '#f1ffb8'), (0.5, '#8fe08a'), (1, '#2fa86a')], 0.55)
    ground(V, '#4fc24a', '#2e7d32', 1.4, mix=('#7be05a', 0.25))
    for _ in range(60):
        V.add(r.uniform(-18, 18), r.uniform(-8, 20), 1.5, r.choice(['#ff5a8a', '#ffd23a', '#ffffff', '#ff8a3a']), 0.15, 0.05)
    for x, h, sd in var([(-14, 20, 1), (14, 21, 2), (-8, 16, 3), (9, 15, 4)], lambda: [(s * RV.uniform(7, 15), RV.randint(14, 22), RV.randint(1, 99)) for s in flip(2) + [1]]):
        tree(V, x, 8 + (sd % 2) * 4, h, '#6b4a2a', '#2f9a3e', '#46c256', sd)
    for x in (-14, -8, 9, 14):
        for k in range(3):
            xv, yv = x + r.uniform(-3, 3), 8 + r.uniform(-2, 4)
            for z in range(14, 6, -1):
                V.add(xv, yv, z, '#2c8a3e', 0.05, 0.1)
                if z % 3 == 0:
                    V.box(xv - 1, yv, z, xv + 1, yv, z, '#56d46a', 0.1, 0.08)
    for x, y in var([(-12, 2), (12, 3), (-6, 14), (7, 15), (-16, 12), (16, 13)], lambda: [(s * RV.uniform(7, 17), RV.uniform(1, 15)) for s in flip(3)]):
        V.sphere(x, y, 1.5, 2.4, '#2fae48', 0, 0.12, 1.0, 0.7)
    floaters(V, 60, '#f4ff7a', 2.2, -16, 16, -6, 16, 2, 14, 4)


def scene_lightning(V):
    r = random.Random(21)
    sky(V, [(0, '#7a6cff'), (0.5, '#3b2a8a'), (1, '#120a2e')], 0.5)
    for i in range(8):
        V.sphere(r.uniform(-17, 17), SKY_Y - 2, r.uniform(14, 23), r.uniform(3, 5.5), '#2a2060', 0.05, 0.1, 0.6, 0.65)
    ground(V, '#3e2f8a', '#241a56', 1.2)
    for bx in var((-11, 3, 12), lambda: (RV.uniform(-14, -6), RV.uniform(-3, 5), RV.uniform(8, 14))):
        x, y, z = bx, SKY_Y - 3, 24
        while z > 0:
            V.sphere(x, y, z, 1.0, '#fff7a0', 5.0, 0.0)
            V.sphere(x, y, z, 0.5, '#ffffff', 6.0, 0.0)
            z -= 1.2
            x += r.uniform(-1.2, 1.2)
            y -= r.uniform(0.3, 1.2)
            if y < 8:
                y = 8
        V.sphere(x, y, 1, 2.4, '#fff0a0', 4.0, 0.05, 1, 0.5)
    for _ in range(18):
        x, y = r.uniform(-17, 17), r.uniform(-8, 12)
        for _k in range(7):
            V.cell(int(x), int(y), 0, '#ffe45a', 2.8, 0.05)
            x += r.uniform(-1.5, 1.5)
            y += r.uniform(-1, 1)
    for x, h in var([(-13, 10), (14, 12), (-8, 6)], lambda: [(s * RV.uniform(8, 15), RV.randint(6, 12)) for s in flip(1) + [-1]]):
        V.box(x - 1, 9, 0, x + 1, 11, h, '#3a3a6a', 0, 0.1)
        V.box(x - 1, 9, h, x + 1, 11, h + 1, '#ffe45a', 2.0, 0.05)
    floaters(V, 120, '#fff070', 4.0, -17, 17, -6, 18, 1, 18, 6)


def scene_ice(V):
    r = random.Random(14)
    sky(V, [(0, '#e8fbff'), (0.5, '#8fd3f0'), (1, '#2c7fb8')], 0.55)
    for band, col in enumerate(['#6dffd0', '#8ad4ff', '#b48aff']):
        for x in range(X0, X1 + 1):
            z = 14 + band * 3 + int(math.sin(x * 0.25 + band) * 2)
            V.add(x, SKY_Y - 1, z, col, 1.2, 0.05)
            V.add(x, SKY_Y - 1, z + 1, col, 1.2, 0.05)
    ground(V, '#eaf6ff', '#a8d4f0', 1.2, mix=('#ffffff', 0.4))
    for x, y, h, rad in var([(-14, 10, 17, 3.6), (-9.5, 13, 12, 2.8), (14, 9, 18, 3.8), (10, 14, 13, 3), (-17, 5, 9, 2.4), (17, 4, 9, 2.4),
                         (-5, 15, 8, 2.2), (5, 16, 9, 2.4), (-11, 3, 5, 1.8), (12, 2, 5, 1.8)], lambda: [(s * RV.uniform(6, 17), RV.uniform(3, 15), RV.randint(5, 18), RV.uniform(1.8, 3.8)) for s in flip(5)]):
        V.cone(x, y, 0, rad, h, ['#a8e8ff', '#7cd0ff', '#d8f6ff'], [0.4, 0.5, 0.7], 0.06)
    for _ in range(7):
        V.sphere(r.uniform(-15, 15), r.uniform(-6, 14), 0.5, r.uniform(1.4, 2.4), '#ffffff', 0.1, 0.05, 1, 0.5)
    floaters(V, 120, '#ffffff', 0.5, -17, 17, -6, 20, 1, 20, 9)


def scene_stone(V):
    r = random.Random(6)
    sky(V, [(0, '#f0dcb4'), (0.5, '#c8a878'), (1, '#8a7a66')], 0.5)
    ground(V, '#b9915e', '#7a5a38', 1.2, mix=('#caa06a', 0.2))
    strata = ['#7a4a2a', '#b98a58', '#d0a878', '#8a5a34', '#a8784a']
    for x, y, w, h, sd in var([(-14, 10, 5, 16, 1), (15, 8, 5, 18, 2), (-8, 16, 4, 11, 3), (8, 17, 4, 12, 4), (0, 19, 6, 9, 5), (-17, 3, 3, 8, 6), (17, 2, 3, 8, 7)], lambda: [(s * RV.uniform(8, 16), RV.uniform(2, 18), RV.randint(3, 6), RV.randint(8, 18), RV.randint(1, 99)) for s in flip(3) + [1]]):
        for z in range(h):
            V.box(x - w, y - w, z, x + w, y + w, z, strata[(z // 2 + sd) % len(strata)], 0, 0.1)
        V.box(x - w - 1, y - w - 1, h, x + w + 1, y + w + 1, h + 1, '#d9b888', 0, 0.1)
    for x, y, rr, sd in var([(-12, 3, 3, 1), (12, 4, 3.4, 2), (-7, 7, 2.4, 3), (8, 8, 2.2, 4), (-16, 8, 2.8, 5), (16, 10, 2.6, 6)], lambda: [(s * RV.uniform(8, 17), RV.uniform(2, 11), RV.uniform(2, 3.4), i) for i, s in enumerate(flip(3))]):
        rock(V, x, y, rr, '#8a7a68', '#a89880', sd)
    floaters(V, 80, '#e8d0a0', 0.1, -17, 17, -6, 18, 1, 12, 7)


def scene_light(V):
    r = random.Random(17)
    sky(V, [(0, '#fff6c8'), (0.45, '#ffd860'), (1, '#f0a020')], 0.55)
    V.disc_y(0, 15, SKY_Y - 1, 7.5, '#fffbe0', 3.2)
    for i in range(24):
        a = i / 24 * math.tau
        V.line((math.cos(a) * 9, SKY_Y - 2, 15 + math.sin(a) * 9), (math.cos(a) * 19, SKY_Y - 2, 15 + math.sin(a) * 19), '#fff6c0', 2.2, 0)
    for cx, cz, s in var([(-11, 17, 1.0), (10, 20, 1.1), (-4, 11, 0.8), (13, 12, 0.9)], lambda: [(RV.uniform(-14, 14), RV.randint(11, 20), RV.uniform(0.6, 1.3)) for _ in range(4)]):
        for k in range(4):
            V.sphere(cx + k * 3 * s - 5, SKY_Y - 1, cz + (k % 2), 3.2 * s, '#ffffff', 0.9, 0.03, 0.4, 0.7)
    ground(V, '#d49a30', '#8a5a18', 1.0, mix=('#eec060', 0.3))
    for x, y in var([(-13, 8), (-9, 13), (13, 9), (9, 14), (-16, 3), (16, 3)], lambda: [(s * RV.uniform(8, 16), RV.uniform(2, 15)) for s in flip(3)]):
        for z in range(0, 19):
            V.box(x - 1, y - 1, z, x + 1, y + 1, z, '#fffbe0', 1.2 + z * 0.05, 0.04)
        for z in range(0, 5):
            V.box(x - 2, y - 2, z, x + 2, y + 2, z, '#f0e6c0', 0, 0.06)
    for _ in range(80):
        V.add(r.uniform(-18, 18), r.uniform(-8, 20), 1.5, r.choice(['#ffffff', '#fff1a0']), 0.8, 0.05)
    floaters(V, 140, '#fffbd0', 3.0, -17, 17, -6, 20, 1, 20, 5)


def scene_shadow(V):
    r = random.Random(10)
    sky(V, [(0, '#5a2e8c'), (0.5, '#2a1458'), (1, '#07041a')], 0.35)
    for _ in range(80):
        V.add(r.uniform(-18, 18), SKY_Y - 1, r.uniform(8, 25), '#ffffff', 2.0, 0)
    V.disc_y(0, 15, SKY_Y - 1, 6.2, '#e6dcff', 2.4)
    V.disc_y(-2, 17, SKY_Y - 2, 1.6, '#b4a4e0', 1.0)
    V.disc_y(2, 13, SKY_Y - 2, 1.2, '#b4a4e0', 1.0)
    ground(V, '#32205a', '#1a1030', 1.2, mix=('#40286e', 0.3))
    for x, y, h, sd in var([(-14, 8, 20, 1), (14, 9, 21, 2), (-9, 14, 14, 3), (9, 15, 15, 4)], lambda: [(s * RV.uniform(8, 16), RV.uniform(7, 15), RV.randint(14, 21), RV.randint(1, 99)) for s in flip(2)]):
        rr = random.Random(sd)
        V.box(x - 1, y - 1, 0, x + 1, y + 1, h - 6, '#120a26', 0, 0.06)
        for b in range(5):
            sx = rr.choice([-1, 1])
            V.line((x, y, h - 9 + b * 2), (x + sx * rr.uniform(4, 7), y, h - 4 + b * 2), '#120a26', 0, 0, 0.04)
    for _ in range(10):
        x, y = r.uniform(-17, 17), r.uniform(0, 16)
        V.sphere(x, y, 2, 2, '#0e0820', 0, 0.06)
        for dx in (-0.7, 0.7):
            V.add(x + dx, y - 1.6, 2.3, '#d9a7ff', 5.0, 0)
    for i in range(10):
        V.sphere(r.uniform(-16, 16), r.uniform(-7, 14), r.uniform(0.5, 2), r.uniform(2.5, 4), '#6a4aa8', 0.35, 0.06, 1, 0.35)
    floaters(V, 70, '#c9a0ff', 2.5, -17, 17, -6, 18, 1, 14, 8)


def scene_pond(V):
    """Droplet: a forest pond under a waterfall, with rain."""
    r = random.Random(31)
    sky(V, [(0, '#dff3f0'), (0.5, '#8cc8d4'), (1, '#3d7f99')], 0.5)
    for i in range(6):
        V.sphere(r.uniform(-17, 17), SKY_Y - 2, r.uniform(15, 23), r.uniform(3, 5), '#5a7f94', 0.1, 0.08, 0.6, 0.6)
    # cliff with a waterfall at the back
    for x in range(-12, 13):
        h = 15 - abs(x) // 3 + int(2 * math.sin(x * 0.7))
        for z in range(0, h):
            V.cell(x, SKY_Y - 3, z, '#6a7480' if z % 3 else '#7d8894', 0, 0.12)
            V.cell(x, SKY_Y - 4, z, '#59626d', 0, 0.12)
    for z in range(0, 14):
        for x in (-1, 0, 1):
            V.cell(x, SKY_Y - 5, z, '#e8fbff' if (z + x) % 2 else '#a8e4ff', 0.5, 0.05)
    V.sphere(0, SKY_Y - 7, 1, 4, '#ffffff', 0.5, 0.05, 0.8, 0.45)
    # grass and pond
    ground(V, '#4fa860', '#2e6a3c', 1.0, mix=('#6cc878', 0.2))
    for x in range(X0, X1 + 1):
        for y in range(2, 18):
            d = math.hypot(x / 15.0, (y - 9) / 7.0)
            if d < 1.0:
                col = '#1d86b8' if (x + y) % 3 else '#3aa8d8'
                V.cell(x, y, 0, col, 0.0, 0.06)
    for x, y in [(-8, 7), (-4, 11), (5, 8), (9, 12), (1, 14), (-10, 12), (7, 5)]:
        V.sphere(x, y, 0.8, 1.7, '#3fbf5a', 0.0, 0.08, 1, 0.22)
        if (x + y) % 2:
            V.sphere(x, y, 1.4, 0.7, '#ff9ac8', 0.3, 0.05)
    for x, y in [(-15, 4), (-14, 14), (15, 5), (14, 15), (-6, 17), (6, 17)]:
        for k in range(5):
            V.line((x + k * 0.4, y, 0), (x + k * 0.4 + r.uniform(-0.5, 0.5), y, 4 + r.random() * 2), '#5fa05a', 0, 0, 0.1)
    rock(V, -14, 8, 2.8, '#68737f', '#7a8693', 1)
    rock(V, 14, 9, 2.4, '#68737f', '#7a8693', 2)
    for _ in range(120):
        x, y, z = r.uniform(-17, 17), r.uniform(-8, 18), r.uniform(2, 20)
        V.line((x, y, z), (x - 0.3, y, z - 1.6), '#bfe8ff', 0.6, 0, 0.05)
    for _ in range(8):
        V.sphere(r.uniform(-12, 12), r.uniform(9, 17), 0.5, 1.4, '#d8f4ff', 0.25, 0.05, 1, 0.3)


def scene_temple(V):
    """Solarion: a sun temple, white marble and gold, a ring-sun behind it."""
    r = random.Random(41)
    sky(V, [(0, '#fff2c8'), (0.5, '#ffc860'), (1, '#d8761a')], 0.6)
    V.disc_y(0, 14, SKY_Y - 1, 9, '#fff6c8', 3.4)
    V.disc_y(0, 14, SKY_Y - 1, 6, '#ffc860', 0.8)
    for i in range(20):
        a = i / 20 * math.tau
        V.line((math.cos(a) * 10.5, SKY_Y - 2, 14 + math.sin(a) * 10.5), (math.cos(a) * 15, SKY_Y - 2, 14 + math.sin(a) * 15), '#fff0a0', 2.4, 0)
    # checkered marble floor
    for x in range(X0, X1 + 1):
        for y in range(Y0, Y1 + 1):
            col = '#f6ecd0' if (x // 3 + y // 3) % 2 == 0 else '#d9a838'
            V.cell(x, y, -1, col, 0.0, 0.04)
            V.cell(x, y, -2, '#8a6a2a', 0, 0.1)
    # columns with golden caps, arches
    for x, y in [(-13, 4), (13, 4), (-12, 12), (12, 12), (-7, 18), (7, 18)]:
        for z in range(0, 16 if y > 10 else 13):
            V.box(x - 1, y - 1, z, x + 1, y + 1, z, '#f4efe2' if z % 4 else '#e0d6bc', 0, 0.05)
        V.box(x - 2, y - 2, 0, x + 2, y + 2, 1, '#d9a838', 0.1, 0.05)
        top = 16 if y > 10 else 13
        V.box(x - 2, y - 2, top, x + 2, y + 2, top + 1, '#ffd24a', 0.8, 0.05)
    for z in range(15, 18):
        V.box(-13, 12, z, 13, 12, z, '#f4efe2', 0, 0.05)
    V.box(-13, 12, 18, 13, 12, 18, '#ffd24a', 0.8, 0.05)
    # beams of light and dust
    for x in (-8, 0, 8):
        for z in range(0, 20):
            V.add(x + z * 0.15, 8, z, '#fff6c0', 1.0, 0.05)
    for _ in range(120):
        V.add(r.uniform(-17, 17), r.uniform(-8, 20), r.uniform(1, 18), '#fff0a0', 3.0, 0.1)


SCENES = {'fire': (scene_fire, 2.6, '#ffb070', (0.35, 0.2, 0.18)),
          'fire2': (scene_fire2, 2.8, '#ffc890', (0.4, 0.22, 0.18)),
          'water': (scene_water, 3.2, '#fff4e0', (0.40, 0.48, 0.6)),
          'plant': (scene_plant, 3.4, '#fff4d0', (0.5, 0.62, 0.4)),
          'lightning': (scene_lightning, 2.0, '#c0b4ff', (0.2, 0.18, 0.4)),
          'ice': (scene_ice, 3.8, '#e8f4ff', (0.6, 0.7, 0.85)),
          'stone': (scene_stone, 3.4, '#fff0d8', (0.55, 0.5, 0.42)),
          'light': (scene_light, 2.2, '#fff0c0', (0.5, 0.42, 0.25)),
          'pond': (scene_pond, 2.8, '#fff4e0', (0.42, 0.52, 0.55)),
          'temple': (scene_temple, 2.4, '#ffe8b0', (0.5, 0.42, 0.28)),
          'shadow': (scene_shadow, 1.3, '#b8a0ff', (0.12, 0.08, 0.22))}


def setup(sun_energy, sun_color, ambient, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
    except TypeError:
        pass
    cy.max_bounces = 5
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.filter_size = 0.9
    vs = sc.view_settings
    names = vs.bl_rna.properties['view_transform'].enum_items.keys()
    vs.view_transform = 'AgX' if 'AgX' in names else 'Filmic'
    for want in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        if want in vs.bl_rna.properties['look'].enum_items.keys():
            vs.look = want
            break
    vs.exposure = -0.2
    world = bpy.data.worlds.new('w')
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*ambient, 1)
    bg.inputs['Strength'].default_value = 1.0
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = sun_energy
    sun.color = lin(sun_color)
    sun.angle = math.radians(6)
    so = bpy.data.objects.new('sun', sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), math.radians(8), math.radians(-35))
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    cam.ortho_scale = VIEW_H
    co = bpy.data.objects.new('cam', cam)
    bpy.context.collection.objects.link(co)
    tgt = Vector((0, 10, 8))
    d = 70
    co.location = tgt + Vector((0, -d * math.cos(PITCH), d * math.sin(PITCH)))
    co.rotation_euler = (math.pi / 2 - PITCH, 0, 0)
    cam.clip_end = 400
    sc.camera = co
    return sc


def tint(V, hs, ls):
    for k, (r, g, b, e) in list(V.v.items()):
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        r2, g2, b2 = colorsys.hsv_to_rgb((h + hs) % 1.0, s, min(1.0, v * ls))
        V.v[k] = (r2, g2, b2, e)


def render_scene(name, samples, out_dir, variant=0):
    global VAR, RV
    VAR = variant
    RV = random.Random(variant * 1009 + sum(map(ord, name)))
    fn, sun_e, sun_c, amb = SCENES[name]
    sc = setup(sun_e, sun_c, amb, samples)
    V = Vox(seed=hash(name) % 1000)
    fn(V)
    if variant:
        tint(V, RV.uniform(-0.035, 0.035), RV.uniform(0.92, 1.1))
    build(V)
    sc.render.image_settings.file_format = 'WEBP'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.quality = 88
    path = os.path.join(out_dir, f'bg_{name}{'_%d' % variant if variant else ''}.webp')
    sc.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    print('wrote', path, len(V.v), 'voxels')


def main():
    global W, H
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    names = argv[0] if argv else 'all'
    samples = 48
    out = 'assets/images/cards'
    if '--samples' in argv:
        samples = int(argv[argv.index('--samples') + 1])
    if '--out' in argv:
        out = argv[argv.index('--out') + 1]
    if '--small' in argv:
        W, H = 480, 536
    os.makedirs(out, exist_ok=True)
    if '--variants' in argv:
        nv = int(argv[argv.index('--variants') + 1])
        for n in ('fire', 'water', 'plant', 'lightning', 'ice', 'stone', 'light', 'shadow'):
            for v in range(1, nv + 1):
                render_scene(n, samples, out, v)
        return
    for n in (SCENES if names == 'all' else names.split(',')):
        render_scene(n, samples, out)


main()
