"""Kindlet -> Blazepaw -> Pyrelord (fire starter, red panda), built 1:1 from the Gemini blueprints.

blender --background --python tool/blender/kindlet.py -- OUTDIR [stages, e.g. 1,2,3]
All measures are taken in pixels of docs/reference/kindlet/s<N>_plan.jpg (front + side view),
so a part can be checked against the sheet directly. Writes s<N>_render.png / s<N>_vergleich.png.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(ARGS[0])
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'reference', 'kindlet')


def hexc(s):
    return tuple(int(s[i:i + 2], 16) / 255 for i in (0, 2, 4))


ORANGE, ORANGE_D, RUST = hexc('c24e22'), hexc('a03a18'), hexc('802713')
CREAM, CREAM_D = hexc('f0d8b6'), hexc('d6b48c')
BROWN, BROWN_D = hexc('45211a'), hexc('2c1410')
BLACK, WHITE, PINK = hexc('1c100d'), hexc('fffaf0'), hexc('e88a80')
F_RED, F_ORANGE, F_GOLD, F_YELLOW = hexc('d8431e'), hexc('ea7c26'), hexc('f2a634'), hexc('f8d456')

# one light setup for stills and animation sheets: hard key from upper left, little fill, deep creases
SUNS = ((4.15, (40, 0, -38), (1.0, 0.93, 0.83)), (0.4, (68, 0, 52), (0.86, 0.9, 1.0)))
WORLD = 0.22
AO_FLOOR = 0.26
EYE_AMBER = hexc('d8701a')


GROUPS = ('body', 'head', 'tail', 'legs')


class Model:
    """Voxel grid addressed in blueprint pixels."""

    def __init__(self, pitch, front_cx, ground, nose):
        self.p, self.cx, self.ground, self.nose = pitch, front_cx, ground, nose
        x = np.arange(-40, 40) + 0.5
        y = np.arange(-4, 76) + 0.5
        z = np.arange(0, 74) + 0.5
        X, Y, Z = np.meshgrid(x, y, z, indexing='ij')
        self.X, self.Y, self.Z = X, Y, Z
        self.u = front_cx + X * pitch          # front view column
        self.s = nose + Y * pitch              # side view column
        self.v = ground - Z * pitch            # row (both views)
        self.V = np.zeros(X.shape, bool)
        self.C = np.zeros(X.shape + (3,), np.float32)
        self.claw_list = []
        self.claw_paint = []                   # (voxels, colour): repainted last, nothing may cover a claw
        self.G = np.zeros(X.shape, np.int8)    # rig group of every voxel (kindlet_anim.py)

    def mark(self, group):
        """Everything built since the last mark belongs to rig group of this name."""
        self.G[self.V & (self.G == 0)] = GROUPS.index(group) + 1

    def add(self, mask, colour):
        self.V |= mask
        self.C[mask] = colour

    def paint(self, mask, colour):
        self.C[mask & self.V] = colour

    # ── solids ──
    def ell(self, u, s, v, ru, rs, rv, n=2.3):
        """Superellipsoid: centre and radii in blueprint pixels."""
        return (np.abs((self.u - u) / ru) ** n + np.abs((self.s - s) / rs) ** n
                + np.abs((self.v - v) / rv) ** n) <= 1.0

    def pt(self, u, s, v):
        """Blueprint pixels -> voxel coordinates."""
        return np.array(((u - self.cx) / self.p, (s - self.nose) / self.p, (self.ground - v) / self.p))

    def seg(self, a, b, ra, rb):
        """Tapered round limb between two voxel points; returns (mask, t along it)."""
        P = np.stack((self.X, self.Y, self.Z), -1)
        d = b - a
        t = np.clip(((P - a) @ d) / (d @ d), 0, 1)
        dist = np.linalg.norm(P - (a + t[..., None] * d), axis=-1)
        return dist <= ra + (rb - ra) * t, t

    def leaf(self, a, b, width, thick=1.0, side=(0, 0, 1), tones=(F_YELLOW, F_GOLD, F_ORANGE, F_RED)):
        """Flat pointed petal / flame tongue from a to b; `side` = direction of its face."""
        P = np.stack((self.X, self.Y, self.Z), -1)
        d = b - a
        L = np.linalg.norm(d)
        d = d / L
        n = np.array(side, float)
        n -= d * (n @ d)
        n /= np.linalg.norm(n)
        w = np.cross(d, n)
        k = int(np.abs(n).argmax())                       # grid axis the petal is seen along
        Q = P.copy()
        Q[..., k] = a[k] - ((P - a) @ n - (P[..., k] - a[k]) * n[k]) / n[k]   # point on the plane
        t = ((Q - a) @ d) / L
        off = np.abs((Q - a) @ w)
        half = width / 2 * np.clip(np.where(t < 0.4, 0.62 + t * 0.95, (1 - t) / 0.6), 0, 1) + 0.3
        m = (t >= 0) & (t <= 1) & (off <= half) & (np.abs(P[..., k] - Q[..., k]) <= thick)
        self.add(m, tones[3])
        edge = half - off                                 # distance from the outline in voxels
        tip = (1 - t) * L
        for depth, tone in ((1.1, tones[2]), (2.2, tones[1]), (3.3, tones[0])):
            self.C[m & (edge > depth) & (tip > depth * 1.6) & (t > 0.06 * depth)] = tone

    def petal(self, a, b, width, view='front', thick=1.1, rim=F_RED):
        """Flame petal drawn flat in one blueprint view, so its bands stay crisp.
        a/b = (u, s, v) of root and tip; view = the plane the pattern is drawn in."""
        i, j, k, D = {'front': (0, 2, 1, self.s), 'top': (0, 1, 2, self.v), 'side': (1, 2, 0, self.u)}[view]
        G = (self.u, self.s, self.v)
        d = np.array((b[i] - a[i], b[j] - a[j]), float)
        L = np.linalg.norm(d)
        d /= L
        t = ((G[i] - a[i]) * d[0] + (G[j] - a[j]) * d[1]) / L
        off = np.abs((G[i] - a[i]) * -d[1] + (G[j] - a[j]) * d[0])
        half = width / 2 * np.clip(np.where(t < 0.4, 0.6 + t, (1 - t) / 0.6), 0, 1) + 0.45 * self.p
        depth = a[k] + (b[k] - a[k]) * np.clip(t, 0, 1)
        m = (t >= 0) & (t <= 1.04) & (off <= half) & (np.abs(D - depth) <= thick * self.p)
        self.add(m, rim)
        e = (half - off) / self.p
        tip = (1 - t) * L / self.p
        for edge, far, tone in ((0.8, 1.5, F_ORANGE), (1.6, 2.5, F_GOLD), (2.4, 3.6, F_YELLOW)):
            self.C[m & (e > edge) & (tip > far) & (t > 0.04 * edge)] = tone
        self.C[m & (tip < 1.6)] = F_RED

    def tongue(self, root, bend, tip, width, x=256, splay=0.0, thick=2.0):
        """Curved flame leaf in the side view: root -> bend -> tip as (s, v). Red outline, orange, gold and a yellow
        heart along the spine; thickest along the spine so it reads as a solid leaf. splay = how far the tip leans out."""
        t = np.linspace(0, 1, 48)[:, None]
        line = (1 - t) ** 2 * np.array(root, float) + 2 * t * (1 - t) * np.array(bend, float) + t ** 2 * np.array(tip, float)
        q = t[:, 0]
        half = width / 2 * np.where(q < 0.34, 0.66 + q, np.clip((1 - q) / 0.66, 0, 1) ** 0.85)
        ys, zs = self.s[0, :, 0], self.v[0, 0, :]
        d = np.hypot(ys[None, :, None] - line[:, 0, None, None], zs[None, None, :] - line[:, 1, None, None])
        inner = half[:, None, None] - d
        best = inner.argmax(0)
        e = np.take_along_axis(inner, best[None], 0)[0] / self.p + 0.45      # voxels inside the outline
        u = q[best]
        deep = np.clip(np.minimum(e, thick) * (1 - 0.35 * u), 0.5, None)
        axis = x + splay * u ** 1.4
        m = (e[None] > 0) & (np.abs(self.u - axis[None]) <= deep[None] * self.p)
        # layered like the reference: red rim and tip so every leaf stands apart from its neighbour, orange,
        # then a calm gold heart with yellow only near the root
        tone = np.zeros(e.shape + (3,), np.float32)
        tone[:] = hexc('ff8a14')
        tone[(e <= 0.95) & (u > 0.38)] = F_RED
        tone[(e > 1.5) & (u < 0.70) & (u > 0.04)] = hexc('ffbc22')
        tone[(e > 2.4) & (u < 0.46) & (u > 0.08)] = hexc('ffe044')
        tone[u > 0.76] = F_RED
        self.add(m, F_RED)
        self.C[m] = np.broadcast_to(tone[None], self.C.shape)[m]

    def pauldron(self, sign, s, v):
        """Shoulder armour: three curved, domed lames like samurai armour, each gold-edged and flaring at its
        lower edge so it visibly overlaps the next one."""
        gold, light = hexc('eda118'), hexc('ffd84a')     # dark plates, bright trim: stands off the orange fur
        side = sign * (self.u - 256)
        ds, dv = (self.s - s) / 58, (self.v - v) / 64
        r = np.hypot(ds, dv)
        dome = np.sqrt(np.clip(1 - (r / 1.13) ** 2, 0, 1))
        curve = dv - 0.45 * ds ** 2
        for top, height, lift, colour in ((0.20, 0.72, 0, hexc('2a0f10')), (-0.32, 0.72, 5, hexc('38141a')),
                                          (-1.15, 0.83, 10, hexc('481a1e'))):
            plate = (r <= 1.04) & (curve >= top) & (curve < top + height)
            low = np.clip((curve - max(top, -0.85)) / (top + height - max(top, -0.85)), 0, 1)
            out = 74 + lift + 34 * dome + 9 * low ** 2                        # domed, flaring towards the lower edge
            self.add(plate & (side >= 66) & (side <= out), colour)
            edge = plate & ((curve >= top + height - 0.14) | ((r > 0.96) & (top < -1)))
            self.add(edge & (side >= 66) & (side <= out + 3), gold)
            self.paint(edge & (curve >= top + height - 0.05) & (side > out - 4) & (side <= out + 4), light)
        cy = v - 30                                            # one red gem on the top lame
        for radius, extra, tone in ((13, 5, hexc('f6b21e')), (8, 9, hexc('e0261a'))):
            d = np.hypot(self.s - s, self.v - cy)
            self.add((d <= radius) & (side >= 74) & (side <= 74 + 34 * dome + 14 + extra), tone)

    def art(self, rows, at, view='front', deep=3, bulb=False):
        """Pixel-art flame: rows top to bottom (R O G Y), centred on at=(u, s), bottom at v.
        Thickness grows one voxel per step in from the outline, so the heart bulges out."""
        u, s, v = at
        tone = {'R': F_RED, 'O': F_ORANGE, 'G': F_GOLD, 'Y': F_YELLOW}
        cx = self.pt(u if view == 'front' else s, 0, 0)[0] if view == 'front' else self.pt(0, s, 0)[1]
        base = round(self.pt(0, 0, v)[2])
        W, H = max(map(len, rows)), len(rows)
        cells = {(c, H - 1 - r): ch for r, line in enumerate(rows) for c, ch in enumerate(line) if ch != '.'}
        dist, left, n = {}, set(cells), 0
        while left:
            edge = {q for q in left if any((q[0] + dx, q[1] + dz) not in left
                                           for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
            for q in edge:
                dist[q] = n
            left -= edge
            n += 1
        x0, y0 = self.X[0, 0, 0] - 0.5, self.Y[0, 0, 0] - 0.5
        mid = round(self.pt(0, s, 0)[1] if view == 'front' else self.pt(u, 0, 0)[0])
        for (c, z), ch in cells.items():
            a = int(round(cx - W / 2)) + c
            th = min(dist[(c, z)], deep) + 1
            if bulb:     # round cross-section: thickness follows the run of cells in this row
                lo = hi = c
                while (lo - 1, z) in cells:
                    lo -= 1
                while (hi + 1, z) in cells:
                    hi += 1
                r = (hi - lo + 1) / 2
                th = max(1, min(deep + 1, round(math.sqrt(max(0, r * r - (c - (lo + hi) / 2) ** 2)))))
            zi = base + z
            if view == 'front':
                sl = (a - int(x0), slice(mid - th - int(y0), mid + th - int(y0)), zi)
            else:
                sl = (slice(mid - th - int(x0), mid + th - int(x0)), a - int(y0), zi)
            self.V[sl] = True
            self.C[sl] = tone[ch]
            if bulb and view == 'side':      # same pattern from the front: pick the column by the
                mc = (lo + hi) / 2           # smaller of the two offsets from the flame's axis
                for xi in range(mid - th - int(x0), mid + th - int(x0)):
                    off = min(abs(c - mc), abs(xi + x0 + 0.5 - mid))
                    near = cells.get((int(round(mc + math.copysign(off, c - mc))), z), ch)
                    self.C[xi, a - int(y0), zi] = tone[near]

    def flame(self, base, height, width, depth):
        """Upright voxel flame: a teardrop with three tips, yellow heart, red tips."""
        bx, by, bz = base
        tongues = ((0.0, 1.0, 1.0), (-0.52, 0.62, 0.55), (0.55, 0.74, 0.55))
        m = np.zeros(self.V.shape, bool)
        rel = np.full(self.V.shape, 9.0)
        for off, h, wf in tongues:
            t = (self.Z - bz) / (height * h)
            half = np.clip(np.where(t < 0.3, 0.7 + t, (1 - t) / 0.7), 0, 1)
            cx = bx + off * width / 2 * (1 - 0.35 * t)
            ax = width / 2 * wf * half + 0.45
            part = (t >= 0) & (t <= 1) & (((self.X - cx) / ax) ** 2
                                          + ((self.Y - by) / (depth / 2 * wf * half + 0.45)) ** 2 <= 1)
            m |= part
            rel = np.where(part, np.minimum(rel, np.abs(self.X - cx) / ax), rel)
        t = (self.Z - bz) / height
        self.add(m, F_ORANGE)
        self.C[m & ((t > 0.82) | (rel > 0.92))] = F_RED
        self.C[m & (rel < 0.7) & (t < 0.68)] = F_GOLD
        self.C[m & (rel < 0.45) & (t < 0.52)] = F_YELLOW

    def tail(self, path, stripe, light=F_GOLD, dark=RUST):
        """Curling tail through (s, v, radius) points, evenly striped."""
        P = np.stack((self.X, self.Y, self.Z), -1)
        best = np.full(self.V.shape, 1e9)
        along = np.zeros(self.V.shape)
        inside = np.zeros(self.V.shape, bool)
        run = 0.0
        for (s0, v0, r0), (s1, v1, r1) in zip(path, path[1:]):
            a, b = self.pt(self.cx, s0, v0), self.pt(self.cx, s1, v1)
            d = b - a
            L = np.linalg.norm(d)
            t = np.clip(((P - a) @ d) / (L * L), 0, 1)
            dist = np.linalg.norm(P - (a + t[..., None] * d), axis=-1)
            inside |= dist <= r0 + (r1 - r0) * t
            closer = dist < best
            best = np.where(closer, dist, best)
            along = np.where(closer, run + t * L, along)
            run += L
        band = np.floor(along / stripe).astype(int) % 2
        self.add(inside, light)
        self.C[inside & (band == 0)] = dark
        self.C[inside & (band == 1) & (np.floor(along / (stripe / 2)).astype(int) % 2 == 0)] = F_ORANGE

    def paw(self, u, s, v, rx, ry, colour=BROWN, claws=False):
        """Foot block on the ground; [claws] adds the toes."""
        self.add(self.ell(u, s, v, rx, ry, 15, 4.0), colour)
    def face(self, skin, brow, cheek, mask, eye, look, blush=None, lid=None):
        """Features painted on the front skin; shapes are given for the left half and mirrored."""
        for pts in brow:
            self.paint(skin & self.both(lambda: self.poly(pts)), CREAM)
        for pts in cheek:
            self.paint(skin & self.both(lambda: self.poly(pts)), CREAM)
        for pts in mask:
            self.paint(skin & self.both(lambda: self.poly(pts)), RUST)
        self.eyes(skin, *eye, look)
        if lid:
            self.paint(skin & self.both(lambda: self.poly(lid)), BROWN_D)
        if blush:
            self.paint(skin & self.both(lambda: self.disc(*blush)), PINK)

    def eyes(self, skin, u, v, rows):
        """The same eye on every stage (only taller when young, lidded when grown): K black, A amber, W light.
        rows = the left eye top to bottom; the right one is mirrored, its light stays on the same side."""
        tone = {'K': BLACK, 'A': EYE_AMBER, 'W': WHITE}
        x0 = int(round((u - self.cx) / self.p - self.X[0, 0, 0]))
        z0 = int(round((self.ground - v) / self.p - 0.5)) + len(rows) // 2
        sel = np.zeros(self.V.shape, bool)
        for right in (False, True):
            for r, line in enumerate(rows):
                flat = line.replace('W', 'K')
                if right:
                    flat = flat[::-1]
                if 'W' in line:                                   # light in the same column on both eyes
                    at = line.index('W')
                    flat = flat[:at] + 'W' + flat[at + 1:]
                for c, ch in enumerate(flat):
                    if ch == '.':
                        continue
                    x = x0 + c - len(line) // 2
                    x = self.V.shape[0] - 1 - (x0 + len(line) // 2 - c) if right else x
                    cell = skin[x, :, z0 - r]
                    self.C[x, cell, z0 - r] = tone[ch]
                    sel[x, cell, z0 - r] = True
        self.raise_(sel & self.V)

    def snout(self, muzzle, nose_v, mouth_v, width):
        front = self.front_skin(1) & muzzle
        c, p = self.cx, self.p
        self.paint(front & self.poly([(c - width, nose_v), (c + width, nose_v),
                                      (c + width * 0.5, nose_v + 2.1 * p), (c - width * 0.5, nose_v + 2.1 * p)]), BLACK)
        self.paint(front & (np.abs(self.u - c) < 0.6 * p) & (self.v > nose_v + 2 * p) & (self.v < mouth_v), BROWN)
        for off, dv, w in ((1.6, 0, 1.3), (3.2, -0.9, 0.6)):
            self.paint(front & self.both(lambda: (np.abs(self.u - (c - off * p)) < w * p)
                                         & (np.abs(self.v - (mouth_v + dv * p)) < 0.6 * p)), BROWN)

    def ear(self, outer, inner, s0, s1):
        """Pointed ear from front-view outlines (left one, mirrored), cream rim."""
        o = self.both(lambda: self.poly(outer))
        i = self.both(lambda: self.poly(inner))
        ear = o & (self.s >= s0) & (self.s <= s1)
        self.add(ear, CREAM)
        self.paint(ear & (self.s > (s0 + s1) / 2), ORANGE_D)
        self.paint(i & ear & (self.s < s0 + (s1 - s0) * 0.5), BROWN)
        self.V[i & ear & (self.s < s0 + self.p)] = False

    # ── flames taken from the blueprint ──
    def stamp(self, view, box, at, half, plan):
        """Extrude the flame pixels of a blueprint view. view 'front' -> box in (u, v), slab across
        depth around s=`at`; view 'side' -> box in (s, v), slab across width around u=`at`.
        Every step inwards from the outline makes the slab one voxel thicker (max `half`)."""
        H, W = plan.shape[:2]
        u0, v0, u1, v1 = box
        axis = self.u[:, 0, 0] if view == 'front' else self.s[0, :, 0]
        v = self.v[0, 0, :]
        ox = 0 if view == 'front' else W // 2
        off = np.arange(-2, 3)
        cu = np.clip((axis[:, None] + off).astype(int), 0, W // 2 - 1) if view == 'front' else \
            np.clip((axis[:, None] + off).astype(int), ox, W - 1)
        cv = np.clip((v[:, None] + off).astype(int), 0, H // 2 - 1)
        px = np.median(plan[cv[None, :, None, :], cu[:, None, :, None]], axis=(2, 3))
        r, g, b = px[..., 0], px[..., 1], px[..., 2]
        flame = (r > 0.48) & (b < 0.5) & ~((g > 0.72) & (b > 0.38))
        flame &= (axis[:, None] >= u0) & (axis[:, None] <= u1) & (v[None, :] >= v0) & (v[None, :] <= v1)
        def near(a):                        # number of set cells in the 3x3 neighbourhood
            return sum(np.roll(np.roll(a, i, 0), j, 1).astype(int) for i in (-1, 0, 1) for j in (-1, 0, 1))
        flame = (flame & (near(flame) >= 4)) | (near(flame) >= 7)          # smooth the outline
        # clean nested bands counted from the outline: red rim, orange, gold, yellow heart
        tone = np.zeros(px.shape, np.float32)
        ring = flame.copy()
        for colour in (F_ORANGE, F_GOLD, F_YELLOW):
            tone[ring] = colour
            ring = (ring & np.roll(ring, 1, 0) & np.roll(ring, -1, 0)
                    & np.roll(ring, 1, 1) & np.roll(ring, -1, 1))
        rows = np.where(flame.any(0))[0]
        if len(rows):                                     # rows count upwards from the ground
            tips = np.arange(flame.shape[1]) > rows.min() + 0.66 * (rows.max() - rows.min())
            rim = flame & ~(np.roll(flame, 1, 0) & np.roll(flame, -1, 0) & np.roll(flame, 1, 1) & np.roll(flame, -1, 1))
            tone[rim & tips[None, :]] = F_RED
        depth = (self.Y[0, :, 0] - self.pt(0, at, 0)[1]) if view == 'front' else \
            (self.X[:, 0, 0] - self.pt(at, 0, 0)[0])
        inner = flame.copy()
        for k in range(int(math.ceil(half))):
            thick = np.abs(depth) <= k + 0.6
            if view == 'front':
                m = inner[:, None, :] & thick[None, :, None]
                self.C[m] = np.broadcast_to(tone[:, None, :, :], self.C.shape)[m]
            else:
                m = thick[:, None, None] & inner[None, :, :]
                self.C[m] = np.broadcast_to(tone[None, :, :, :], self.C.shape)[m]
            self.V |= m
            inner = (inner & np.roll(inner, 1, 0) & np.roll(inner, -1, 0)
                     & np.roll(inner, 1, 1) & np.roll(inner, -1, 1))

    # ── relief and claws ──
    def raise_(self, mask, n=1):
        """Let the voxels in `mask` (front layer) stick out n voxels, keeping their colour."""
        for k in range(1, n + 1):
            m = np.roll(mask, -k, 1)
            self.V |= m
            self.C[m] = np.roll(self.C, -k, 1)[m]

    def claws(self, u, s, count, colour=CREAM, gap=2):
        """Claws as in the reference: plain voxel blocks, one voxel wide and two tall, stepped at the top, standing
        two voxels proud of the paw, with a dark groove in the paw between each pair."""
        cx, fy = round(self.pt(u, 0, 0)[0]), round(self.pt(0, s, 0)[1])
        ix, iy = cx - int(self.X[0, 0, 0] - 0.5), fy - int(self.Y[0, 0, 0] - 0.5)
        width = count + (count - 1) * gap
        x0 = ix - width // 2
        self.V[x0 - 2:x0 + width + 2, iy - 4:iy, 0:4] = False          # a clean, flat paw front
        for (z0, z1, depth) in ((0, 2, 3), (2, 3, 4)):                 # solid toes behind the claws
            self.V[x0:x0 + width, iy:iy + depth, z0:z1] = True
            self.C[x0:x0 + width, iy:iy + depth, z0:z1] = BROWN
        for k in range(count):
            x = x0 + k * (1 + gap)
            self.V[x, iy - 2:iy, 0:2] = True
            self.V[x, iy - 2, 1] = False                               # the step
            self.C[x, iy - 2:iy, 0:2] = colour
            self.claw_paint.append(((x, slice(iy - 2, iy), slice(0, 2)), colour))
            if k:
                self.C[x - gap:x, iy, 0:2] = BROWN_D

    # ── front-face painting ──
    def flat_face(self, v, ru, rv, front, back, head, chin=None):
        """Cut the curved head front off at `front` and close it with a flat face plate."""
        cut = head & (self.s < front)
        self.V[cut] = False
        q = np.abs((self.u - self.cx) / ru) ** 2.6 + np.abs((self.v - v) / rv) ** 2.6
        step = (self.s - front) / self.p                       # rim steps back towards the sides
        limit = np.where(step < 1, 0.55, np.where(step < 2, 0.82, 1.0))
        plate = (q <= limit) & (self.s >= front) & (self.s <= back)
        self.add(plate, ORANGE)
        if chin:
            self.paint(plate & (self.v > chin), CREAM)
        return plate

    def box_muzzle(self, v, ru, rv, front, back):
        m = ((np.abs((self.u - self.cx) / ru) ** 3 + np.abs((self.v - v) / rv) ** 3 <= 1)
             & (self.s >= front) & (self.s <= back))
        # one-voxel bevel on the front edge
        m &= ~((self.s < front + self.p)
               & (np.abs((self.u - self.cx) / ru) ** 3 + np.abs((self.v - v) / rv) ** 3 > 0.62))
        self.add(m, CREAM)
        return m

    def front_skin(self, depth=1):
        first = self.V & (np.cumsum(self.V, axis=1) <= depth)
        return first

    def relief(self, plate, front, shapes, n=1):
        """Raise painted front shapes of a face plate (brows, cheeks)."""
        skin = self.front_skin(1) & plate
        sel = np.zeros(self.V.shape, bool)
        for pts in shapes:
            sel |= self.both(lambda: self.poly(pts))
        self.raise_(skin & sel, n)

    def poly(self, pts):
        """Point-in-polygon on the front view (u, v)."""
        inside = np.zeros(self.V.shape, bool)
        j = len(pts) - 1
        for i in range(len(pts)):
            (xi, yi), (xj, yj) = pts[i], pts[j]
            if yi != yj:
                cross = ((yi > self.v) != (yj > self.v)) & (self.u < (xj - xi) * (self.v - yi) / (yj - yi) + xi)
                inside ^= cross
            j = i
        return inside

    def disc(self, u, v, ru, rv):
        return ((self.u - u) / ru) ** 2 + ((self.v - v) / rv) ** 2 <= 1

    def both(self, fn):
        """Mirror a front shape around the symmetry axis."""
        m = fn()
        return m | m[::-1]


# the eye of the line, top row first
EYE_S1 = ('.KKK.', 'KWKKK', 'KKKKK', 'KKKKK', 'KAAAK', '.KKK.')
EYE_S2 = ('.KKK.', 'KWKKK', 'KKKKK', 'KAAAK', '.KKK.')
EYE_S3 = ('KKK..', 'KWKKK', 'KAAAK', '.KKK.')

# pixel-art flames (top row first)
TUFT1 = ('....R....',
         '....OR...',
         '...OOO...',
         '...OGO.R.',
         '..OGGOOO.',
         '.ROGYGOO.',
         '.OGYYGGOR',
         'ROGYYYGOO',
         '.OGYYYGO.',
         '.OGGYGGO.',
         '..OOGOO..')
TAIL1 = ('....R....',
         '....RO...',
         '...OO....',
         '..OOGO.R.',
         '..OGGOOO.',
         '.OGGYGOO.',
         'ROGYYGGO.',
         'OGGYYYGOR',
         'OGYYYYGGO',
         'OGGYYYGGO',
         '.OGGGGGO.')


TAIL2 = ('......R......',
         '......R......',
         '.....RR......',
         '.....RO...R..',
         '..R..OO...R..',
         '..R..OO..RR..',
         '..OR.OOR.OO..',
         '..OO.OOO.OO..',
         '..OOOOGOOOO..',
         '.ROGOOGGOOOR.',
         '.OOGGGGGGOOO.',
         'ROGGGYGGGGOO.',
         'OOGGYYGGGGGOR',
         'OGGYYYYGGGGOO',
         'OGYYYYYYGGGOO',
         'OGYYYYYYYGGGO',
         'OGYYYYYYYYGGO',
         'OGGYYYYYYGGOO',
         'OOGGYYYYGGOOO',
         '.OOGGGGGGOOO.')
TAIL3 = ('........R........',
         '........R........',
         '.......RR........',
         '.......RO....R...',
         '...R...OO....R...',
         '...R..OOO...RR...',
         '...RR.OOOR..RO...',
         '...OR.OOOO..OO...',
         '.R.OO.OOOO.OOO.R.',
         '.R.OOOOGOOOOOO.R.',
         '.OROOOGGGOOOOORO.',
         '..OOOGGGGGGOOOO..',
         '..OOGGGYGGGGOOO..',
         '.OOGGGYYGGGGGOOO.',
         '.OGGGYYYYGGGGGOO.',
         '.OGGYYYYYYGGGGGO.',
         '.OGYYYYYYYYYGGGO.',
         '.OGYYYYYYYYYYGGO.',
         '.OGGYYYYYYYYGGGO.',
         '..OGGGYYYYGGGOO..',
         '...OOGGGGGGOOO...')
CREST2 = ('........R......',
          '.......RO......',
          '....R..OO......',
          '....OR.OGR..R..',
          '...ROOOGOO.RO..',
          '...OGOOGGOOOO..',
          '..ROGGOGYGOGO..',
          '..OGGGGYYGGGOOR',
          '.ROGYGYYYGGGOO.',
          '.OGYYYYYYGGOO..',
          'ROGYYYYYGGGO...',
          'OGGYYYYGGGO....',
          '.OGGYYGGO......')
EAR2 = ('..R..',
        '..O..',
        '.RGO.',
        '.OGOR',
        'OGYGO',
        'OGYGO',
        '.OGO.')


# ─────────────────────────── stage 1: Kindlet ───────────────────────────
def stage1():
    m = Model(pitch=8.0, front_cx=256, ground=476, nose=543)
    m.plan = pixels(f'{REF}/s1_plan.jpg')[..., :3]
    P = m.pt
    # legs (dark), four stubby columns with a small paw
    for u in (207, 305):
        for s in (664, 822):
            m.add(m.ell(u, s, 446, 27, 33, 48, 3.5), BROWN)
            m.add(m.ell(u, s - (2 if s < 700 else 8), 466, 29, 34, 14, 3.5), BROWN_D if s > 700 else BROWN)
            if s < 700:
                m.claws(u, s - 34, 3, BROWN, gap=1)
    m.mark('legs')
    # torso
    body = m.ell(256, 740, 366, 86, 132, 74, 2.5)
    m.add(body, ORANGE)
    m.paint(body & (m.v > 402), BROWN)
    for u in (190, 322):                                   # shoulder + haunch bumps
        m.add(m.ell(u, 668, 385, 30, 40, 38), ORANGE)
        m.add(m.ell(u, 815, 372, 32, 46, 48), ORANGE)
    m.paint((m.v > 418), BROWN)
    m.paint((m.s < 690) & (m.v > 296), BROWN)              # dark bib over the whole front
    m.mark('body')
    # tail: striped tube that curls up, flame on the tip
    m.tail([(855, 355, 3.0), (910, 355, 3.5), (948, 332, 4.0), (968, 298, 4.3), (968, 264, 3.9)], 2.7)
    m.art(TAIL1, (256, 966, 280), 'side', 3)
    m.mark('tail')
    # head
    head = m.ell(256, 653, 222, 114, 96, 96, 2.35)
    m.add(head, ORANGE)
    cheeks = m.ell(256, 628, 266, 118, 66, 48, 2.6)
    m.add(cheeks & (m.v > 238), ORANGE)
    m.paint((head | cheeks) & (m.s < 648) & (m.v > 252 + np.maximum(0, m.s - 590) * 0.5), CREAM)
    plate = m.flat_face(228, 106, 86, 570, 640, (head | cheeks), chin=282)
    skin = plate & (m.s < 570 + 3 * m.p)
    muzzle = m.box_muzzle(276, 44, 29, 530, 586)
    # face, painted on the flat plate
    m.paint(skin & m.both(lambda: m.poly([(150, 225), (172, 186), (205, 171), (236, 182), (230, 204),
                                          (196, 196), (176, 214), (170, 250)])), CREAM)
    m.paint(skin & m.both(lambda: m.poly([(140, 232), (180, 244), (206, 270), (214, 306), (170, 304),
                                          (142, 270)])), CREAM)
    m.paint(skin & m.both(lambda: m.poly([(176, 214), (202, 197), (228, 208), (232, 252), (206, 262),
                                          (174, 248)])), RUST)
    m.eyes(skin, 204, 225, EYE_S1)
    front = m.front_skin(1) & muzzle
    m.paint(front & (np.abs(m.u - 256) < 14) & (np.abs(m.v - 256) < 5), BLACK)      # nose
    m.paint(front & (np.abs(m.u - 256) < 6) & (np.abs(m.v - 264) < 5), BLACK)
    m.paint(front & (np.abs(m.u - 256) < 5) & (np.abs(m.v - 272) < 5), BROWN)       # mouth, one voxel thin
    m.paint(front & m.both(lambda: (np.abs(m.u - 244) < 9) & (np.abs(m.v - 280) < 4)), BROWN)
    m.paint(front & m.both(lambda: (np.abs(m.u - 228) < 4) & (np.abs(m.v - 272) < 4)), BROWN)
    m.raise_(front & (np.abs(m.u - 256) < 14) & (np.abs(m.v - 256) < 5))
    # ears: flat pointed triangles with a cream rim
    for sign in (-1, 1):
        def mir(u):
            return 256 + sign * (u - 256)
        outer = m.poly([(mir(128), 108), (mir(188), 122), (mir(196), 178), (mir(142), 190)])
        inner = m.poly([(mir(141), 124), (mir(174), 134), (mir(182), 176), (mir(150), 180)])
        ear = outer & (m.s >= 630) & (m.s <= 656)
        m.add(ear, CREAM)
        m.paint(ear & (m.s > 642), ORANGE_D)
        m.paint(inner & (m.s <= 640), BROWN)
        m.V[inner & ear & (m.s < 638)] = False
        m.paint(inner & (np.abs(m.u - mir(166)) < 9) & (m.v > 140) & (m.s <= 644), RUST)
    # flame tuft on the forehead
    m.art(TUFT1, (256, 645, 138), 'front', 2)
    m.mark('head')
    return m


# ─────────────────────────── stage 2: Blazepaw ───────────────────────────
def stage2():
    m = Model(pitch=7.2, front_cx=256, ground=487, nose=535)
    m.plan = pixels(f'{REF}/s2_plan.jpg')[..., :3]
    P = m.pt
    for u in (206, 308):                                   # long slim legs
        for s, knee, foot, hip in ((660, 678, 656, 668), (828, 852, 832, 815)):
            a, b, c = P(u, hip, 350), P(u, knee, 415), P(u, foot, 470)
            m.add(m.seg(a, b, 4.6, 3.3)[0], BROWN if s < 700 else ORANGE)
            m.add(m.seg(b, c, 3.3, 3.0)[0], BROWN)
            m.paw(u, foot - 4, 474, 24, 30)
            m.claws(u, foot - 34, 4, CREAM_D, gap=1)
    m.mark('legs')
    body = m.ell(256, 738, 330, 70, 132, 58, 2.5)
    m.add(body, ORANGE)
    m.add(m.ell(256, 660, 320, 72, 62, 62, 2.4), ORANGE)          # chest
    m.add(m.ell(256, 815, 346, 68, 54, 62, 2.4), ORANGE)          # haunches
    neck = m.seg(P(256, 668, 315), P(256, 640, 256), 6.2, 5.2)[0]
    m.add(neck, ORANGE)
    m.paint((body | neck) & (m.v > 364), BROWN)
    m.paint((m.s < 690) & (m.v > 240), BROWN)              # dark bib over the whole front
    m.paint(neck & (m.s > 632) & (m.v < 305), ORANGE)        # the nape stays fur, or the head looks cut off
    thighs(m, 62, 822, 344, 16, 38, 40)
    m.mark('body')
    m.tail([(852, 325, 3.4), (904, 320, 4.0), (940, 288, 4.8), (948, 242, 5.0), (950, 222, 3.6)], 3.0)
    m.art(TAIL2, (256, 952, 214), 'side', 4, True)
    m.mark('tail')
    drop = 26                                  # the head sits lower than on the blueprint (user 2026-12-27)
    m.v, m.ground = m.v - drop, m.ground - drop
    head = m.ell(256, 628, 182, 80, 72, 72, 2.35)
    m.add(head, ORANGE)
    cheeks = m.ell(256, 604, 216, 92, 46, 38, 2.4)
    m.add(cheeks, ORANGE)
    m.paint((head | cheeks) & (m.s < 632) & (m.v > 205 + np.maximum(0, m.s - 590) * 0.5), CREAM)
    plate = m.flat_face(190, 74, 64, 566, 624, (head | cheeks), chin=236)
    skin = plate & (m.s < 566 + 3 * m.p)
    muzzle = m.box_muzzle(226, 32, 23, 522, 584)
    m.face(skin,
           brow=[[(180, 168), (206, 151), (236, 160), (232, 178), (204, 169), (184, 188)]],
           cheek=[[(168, 196), (196, 206), (222, 228), (228, 250), (190, 246), (168, 224)]],
           mask=[[(196, 176), (228, 180), (240, 214), (220, 222), (196, 206)]],
           eye=(218, 193), look=EYE_S2)
    m.relief(plate, 566, [[(180, 168), (206, 151), (236, 160), (232, 178), (204, 169), (184, 188)],
                          [(168, 196), (196, 206), (222, 228), (228, 250), (190, 246), (168, 224)]])
    m.snout(muzzle, 208, 236, 15)
    m.ear([(150, 84), (196, 110), (212, 160), (168, 176)], [(161, 102), (190, 120), (198, 154), (174, 158)], 616, 642)
    m.art(CREST2, (256, 620, 140), 'side', 3)
    m.mark('head')
    m.v, m.ground = m.v + drop, m.ground + drop
    return m


# ─────────────────────────── stage 3: Pyrelord ───────────────────────────
def stage3():
    m = Model(pitch=6.4, front_cx=256, ground=473, nose=533)
    m.plan = pixels(f'{REF}/s3_plan.jpg')[..., :3]
    P = m.pt
    for u, sign in ((194, -1), (318, 1)):                  # thick pillar legs
        for front, hip, knee, foot in ((True, 656, 668, 646), (False, 810, 848, 830)):
            a, b, c = P(u, hip, 330), P(u, knee, 400), P(u, foot, 452)
            m.add(m.seg(a, b, 6.8, 4.8)[0], BROWN if front else ORANGE)
            m.add(m.seg(b, c, 4.8, 4.3)[0], BROWN)
            m.paw(u, foot - 6, 458, 28, 36)
            m.claws(u, foot - 42, 4)
    m.mark('legs')
    body = m.ell(256, 745, 312, 74, 128, 62, 2.6)
    m.add(body, ORANGE)
    chest = m.ell(256, 662, 312, 78, 62, 74, 2.5)
    m.add(chest, ORANGE)
    m.add(m.ell(256, 815, 330, 73, 56, 64, 2.4), ORANGE)
    for v, ru, s, rv, tone in ((292, 60, 624, 46, BROWN), (306, 46, 616, 42, BROWN_D),
                               (322, 32, 609, 34, BROWN), (338, 18, 603, 24, BROWN_D)):   # stepped breast fur
        m.add(m.ell(256, s, v, ru, 22, rv, 1.6), tone)
    neck = m.seg(P(256, 668, 290), P(256, 628, 218), 9.0, 7.0)[0]
    m.add(neck, ORANGE)
    m.paint((body | chest) & (m.v > 362), BROWN)
    m.paint((m.s < 690) & (m.v > 262), BROWN)              # dark bib over the whole front
    m.paint((chest | neck) & (m.s < 640) & (np.abs(m.u - 256) < 36) & (m.v > 262), BROWN_D)
    thighs(m, 66, 818, 328, 17, 42, 46)
    m.mark('body')
    m.tail([(860, 322, 4.4), (914, 318, 5.6), (950, 290, 6.6), (956, 250, 7.0), (958, 234, 5.0)], 3.4)
    m.art(TAIL3, (256, 956, 228), 'side', 5, True)
    m.mark('tail')
    lift = 22                                  # head and mane sit higher than on the blueprint,
    m.v, m.ground = m.v + lift, m.ground + lift      # as in the three-quarter pictures
    head = m.ell(256, 620, 215, 74, 68, 62, 2.4)
    m.add(head, ORANGE)
    cheeks = m.ell(256, 598, 244, 88, 45, 34, 2.4)
    m.add(cheeks, ORANGE)
    m.paint((head | cheeks) & (m.s < 618) & (m.v > 234 + np.maximum(0, m.s - 580) * 0.5), CREAM)
    plate = m.flat_face(216, 70, 55, 564, 620, (head | cheeks), chin=258)
    skin = plate & (m.s < 566 + 3 * m.p)
    muzzle = m.box_muzzle(251, 31, 23, 527, 586)
    m.face(skin,
           brow=[[(196, 186), (232, 200), (246, 214), (236, 220), (214, 205), (196, 204)]],
           cheek=[[(178, 222), (208, 234), (230, 250), (232, 272), (194, 270), (180, 248)]],
           mask=[[(196, 202), (240, 216), (242, 240), (214, 244), (198, 228)]],
           eye=(221, 220), look=EYE_S3)
    m.paint(skin & m.both(lambda: m.poly([(200, 203), (244, 216), (242, 224), (200, 211)])), BROWN_D)
    m.paint(skin & m.both(lambda: m.poly([(206, 232), (228, 232), (214, 262), (196, 262)])), ORANGE_D)
    m.relief(plate, 566, [[(196, 186), (232, 200), (246, 214), (236, 220), (214, 205), (196, 204)],
                          [(178, 222), (208, 234), (230, 250), (232, 272), (194, 270), (180, 248)]])
    m.snout(muzzle, 232, 262, 14)
    m.ear([(156, 138), (204, 162), (216, 206), (174, 218)], [(167, 156), (197, 173), (205, 201), (182, 205)], 592, 620)
    # mane: curved flame leaves; rear ones first so each outline in front of them stays visible
    for root, bend, tip, w in (((672, 258), (742, 258), (812, 236), 34), ((662, 232), (744, 214), (816, 180), 40),
                               ((644, 208), (728, 160), (792, 130), 44), ((620, 190), (678, 112), (746, 92), 46),
                               ((592, 188), (590, 112), (650, 70), 46)):
        m.tongue(root, bend, tip, w, thick=2.4)
    for sign in (-1, 1):
        for off, lean, root, bend, tip, w in (
                (30, 16, (668, 252), (722, 250), (776, 222), 30), (30, 18, (648, 226), (712, 198), (760, 164), 34),
                (30, 16, (624, 204), (670, 146), (724, 126), 34), (30, 14, (600, 194), (610, 140), (656, 112), 30),
                (56, 26, (652, 262), (694, 266), (740, 246), 27), (56, 30, (636, 232), (684, 218), (722, 184), 30),
                (54, 24, (616, 208), (648, 174), (688, 156), 27)):
            m.tongue(root, bend, tip, w, x=256 + sign * off, splay=sign * lean * 0.3, thick=1.5)
    m.mark('head')
    m.v, m.ground = m.v - lift, m.ground - lift
    for sign in (-1, 1):
        m.pauldron(sign, 664, 278)
    m.mark('body')
    return m


# ───────────────────────────── mesh + render ─────────────────────────────
FACES = [
    ((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
    ((-1, 0, 0), [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)]),
    ((0, 1, 0), [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)]),
    ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
    ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),
    ((0, 0, -1), [(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)]),
]


def mesh(m, V=None, col=None, mid=None, claws=None):
    V, col = m.V if V is None else V, m.C if col is None else col
    claws = m.claw_list if claws is None else claws
    nx, ny, nz = V.shape
    pad = np.pad(V, 1)
    filled = np.nonzero(V)
    if mid is None:
        mid = [(a.min() + a.max() + 1) / 2 for a in filled[:2]]
    lin = np.where(col <= 0.04045, col / 12.92, ((col + 0.055) / 1.055) ** 2.4)
    verts, faces, cols = [], [], []
    for (dx, dy, dz), quad in FACES:
        open_face = V & ~pad[1 + dx:nx + 1 + dx, 1 + dy:ny + 1 + dy, 1 + dz:nz + 1 + dz]
        for x, y, z in zip(*np.nonzero(open_face)):
            n = len(verts)
            verts += [(x + a - mid[0], y + b - mid[1], z + c) for a, b, c in quad]
            faces.append((n, n + 1, n + 2, n + 3))
            cols += [(*lin[x, y, z], 1.0)] * 4
    # small blocks in voxel coordinates, for details finer than the body grid (teeth)
    for lo, hi, colour in getattr(m, 'fine', ()):
        c = np.array(colour)
        tone = (*np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), 1.0)
        for _, quad in FACES:
            n = len(verts)
            verts += [tuple((hi[i] if q[i] else lo[i]) - (mid[i] if i < 2 else 0) for i in range(3)) for q in quad]
            faces.append((n, n + 1, n + 2, n + 3))
            cols += [tone] * 4
    # curved, rounded claws: rings along a path that leaves the toe and hooks down to the floor
    smooth_from = len(faces)
    rings, sides = 4, 6                      # few flat facets: between voxel and round
    for cx, cy, colour in claws:
        base = len(verts)
        c = np.array(colour)
        tone = (*np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), 1.0)
        for k in range(rings):
            t = k / (rings - 1)
            y = cy + 0.8 - 2.2 * t
            z = 1.5 + 0.35 * math.sin(math.pi * min(t * 1.4, 1)) - 1.25 * t * t
            r = 0.95 - 0.42 * t * t                # blunt tip
            for j in range(sides):
                a = 2 * math.pi * (j + 0.5) / sides
                verts.append((cx - mid[0] + r * math.cos(a), y - mid[1], max(z + r * math.sin(a), 0.02)))
        for k in range(rings - 1):
            for j in range(sides):
                a, b = base + k * sides + j, base + k * sides + (j + 1) % sides
                faces.append((a, b, b + sides, a + sides))
                cols += [tone] * 4
        for end, step in ((base, -1), (base + (rings - 1) * sides, 1)):     # close both ends
            faces.append(tuple(end + j for j in range(sides))[::step])
            cols += [tone] * sides
    me = bpy.data.meshes.new('voxels')
    me.from_pydata(verts, [], faces)
    for poly in me.polygons[smooth_from:]:
        poly.use_smooth = False
    me.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER').data.foreach_set(
        'color', np.array(cols, np.float32).ravel())
    mat = bpy.data.materials.new('m')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.6
    bsdf.inputs['Specular IOR Level'].default_value = 0.25
    attr = nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_name = 'c'
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = 3.5
    ao.samples = 8
    soft = nt.nodes.new('ShaderNodeMapRange')                 # keep 45 % even in deep corners
    soft.inputs['To Min'].default_value = AO_FLOOR
    nt.links.new(ao.outputs['AO'], soft.inputs['Value'])
    shade = nt.nodes.new('ShaderNodeVectorMath')
    shade.operation = 'SCALE'
    nt.links.new(attr.outputs['Color'], shade.inputs[0])
    nt.links.new(soft.outputs['Result'], shade.inputs['Scale'])
    nt.links.new(shade.outputs['Vector'], bsdf.inputs['Base Color'])
    bright = nt.nodes.new('ShaderNodeSeparateColor')       # flames keep their glow in shade
    nt.links.new(attr.outputs['Color'], bright.inputs['Color'])
    nt.links.new(attr.outputs['Color'], bsdf.inputs['Emission Color'])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'GREATER_THAN'
    mul.inputs[1].default_value = 0.72
    nt.links.new(bright.outputs['Red'], mul.inputs[0])
    k = nt.nodes.new('ShaderNodeMath')
    k.operation = 'MULTIPLY'
    k.inputs[1].default_value = 0.13
    low = nt.nodes.new('ShaderNodeMath')
    low.operation = 'LESS_THAN'
    low.inputs[1].default_value = 0.2                        # linear blue: cream stays unlit
    nt.links.new(bright.outputs['Blue'], low.inputs[0])
    both = nt.nodes.new('ShaderNodeMath')
    both.operation = 'MULTIPLY'
    nt.links.new(mul.outputs[0], both.inputs[0])
    nt.links.new(low.outputs[0], both.inputs[1])
    nt.links.new(both.outputs[0], k.inputs[0])
    nt.links.new(k.outputs[0], bsdf.inputs['Emission Strength'])
    me.materials.append(mat)
    size = max(filled[0].ptp() if hasattr(filled[0], 'ptp') else np.ptp(filled[0]), np.ptp(filled[1]))
    return me, size + 1, filled[2].max() + 1


def render(me, span, height, path, size, views, scale, lift):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    w, h = size
    for turn, x in views:
        o = bpy.data.objects.new('v', me)
        o.matrix_world = Matrix.Translation((x * scale, 0, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
        sc.collection.objects.link(o)
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', scale, 4000
    co = bpy.data.objects.new('c', cam)
    el = math.radians(28)
    dist = 900
    co.location = (0, -dist * math.cos(el), lift + dist * math.sin(el))
    co.rotation_euler = (math.radians(90) - el, 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    for energy, rot, tint in SUNS:
        sun = bpy.data.lights.new('s', 'SUN')
        sun.energy, sun.angle, sun.color = energy, math.radians(10), tint
        s = bpy.data.objects.new('s', sun)
        s.rotation_euler = tuple(math.radians(r) for r in rot)
        sc.collection.objects.link(s)
    world = bpy.data.worlds.new('w')
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.75, 0.76, 0.8, 1)
    bg.inputs['Strength'].default_value = WORLD
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 40
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def pixels(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1].copy()
    bpy.data.images.remove(im)
    return a


def save(path, a):
    h, w = a.shape[:2]
    im = bpy.data.images.new('o', w, h, alpha=True)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[:, :, :3] = a[::-1, :, :3]
    im.pixels = rgba.ravel()
    im.filepath_raw, im.file_format = path, 'PNG'
    im.save()


def bbox(mask):
    ys, xs = np.nonzero(mask)
    return xs.min(), xs.max(), ys.min(), ys.max()


# ───────────────────── shape check against the blueprint ─────────────────────
def plan_views(stage, m):
    """For front/side/back/top: blueprint figure mask and, per pixel, the voxel indices it shows."""
    a = pixels(f'{REF}/s{stage}_plan.jpg')[..., :3]
    H, W = a.shape[:2]
    fg = ~((a[..., 0] > 0.7) & (a[..., 2] > 0.7) & (a[..., 1] < 0.35))
    x0, y0 = int(m.X[0, 0, 0] - 0.5), int(m.Y[0, 0, 0] - 0.5)
    vv, uu = np.mgrid[0:H // 2, 0:W // 2] + 0.5
    out = []
    for name, qx, qy in (('front', 0, 0), ('side', 1, 0), ('back', 0, 1), ('top', 1, 1)):
        ox, oy = qx * W // 2, qy * H // 2
        sub_fg = fg[oy:oy + H // 2, ox:ox + W // 2]
        left, right, upper, lower = bbox(sub_fg)
        u, v = uu + ox, vv + oy
        if name == 'front':
            i, j, axis = np.floor((u - m.cx) / m.p) - x0, np.floor((m.ground - v) / m.p), 1
        elif name == 'side':
            i, j, axis = np.floor((u - m.nose) / m.p) - y0, np.floor((m.ground - v) / m.p), 0
        elif name == 'back':
            cx = ox + (left + right + 1) / 2
            i, j, axis = np.floor((cx - u) / m.p) - x0, np.floor((oy + lower + 1 - v) / m.p), 1
        else:
            cx = ox + (left + right + 1) / 2
            i, j, axis = np.floor((u - cx) / m.p) - x0, np.floor((oy + lower + 1 - v) / m.p) - y0, 2
        out.append((name, axis, ox, oy, sub_fg, i.astype(int), j.astype(int), a[oy:oy + H // 2, ox:ox + W // 2]))
    return out


def project(view, m):
    """Model seen orthographically in that view: mask and flat-shaded colours in pixel space."""
    name, axis, _, _, fg, i, j, _ = view
    V, C = m.V, m.C
    if name in ('back', 'top'):                 # look from the far end
        V, C = np.flip(V, axis), np.flip(C, axis)
    if name == 'side':                          # seen from +x
        V, C = np.flip(V, axis), np.flip(C, axis)
    depth = V.argmax(axis)
    col = np.take_along_axis(C, np.expand_dims(depth, axis)[..., None], axis).squeeze(axis)
    any_ = V.any(axis)
    ok = (i >= 0) & (i < any_.shape[0]) & (j >= 0) & (j < any_.shape[1])
    mask = np.zeros(fg.shape, bool)
    img = np.zeros(fg.shape + (3,), np.float32)
    mask[ok] = any_[i[ok], j[ok]]
    img[ok] = col[i[ok], j[ok]]
    return mask, img


def iou(views, m):
    res = {}
    for view in views:
        mine = project(view, m)[0]
        ref = view[4]
        res[view[0]] = round(float((mine & ref).sum() / (mine | ref).sum()), 3)
    return res


def form_sheet(stage, views, m):
    """blueprint | model | difference (red = missing in model, cyan = too much)."""
    H, W = views[0][4].shape
    ref, mine, diff = (np.full((H * 2, W * 2, 3), 0.14, np.float32) for _ in range(3))
    for name, axis, ox, oy, fg, i, j, a in views:
        mask, img = project((name, axis, ox, oy, fg, i, j, a), m)
        box = (slice(oy, oy + H), slice(ox, ox + W))
        ref[box][fg] = a[fg]
        mine[box][mask] = img[mask]
        diff[box][fg & mask] = (0.55, 0.55, 0.55)
        diff[box][fg & ~mask] = (0.95, 0.2, 0.2)
        diff[box][~fg & mask] = (0.15, 0.85, 0.95)
    bar = np.ones((H * 2, 8, 3), np.float32)
    save(f'{OUT}/s{stage}_form.png', np.hstack([ref, bar, mine, bar, diff]))


def smooth_fur(m):
    """Calm surfaces like the reference: single bumps of fur go, pinholes in it close. Flames, armour, the face
    and the toes are left alone; every voxel stays the same size."""
    fur = np.zeros(m.V.shape, bool)
    for tone in (ORANGE, ORANGE_D, BROWN, BROWN_D):
        fur |= np.abs(m.C - np.array(tone, np.float32)).sum(-1) < .02
    low = m.Z < 7
    for group in ('body', 'legs'):
        gid = GROUPS.index(group) + 1
        around = sum(np.roll(m.V, (i, j, l), (0, 1, 2)).astype(np.int8)
                     for i in (-1, 0, 1) for j in (-1, 0, 1) for l in (-1, 0, 1)) - m.V
        bump = m.V & fur & (m.G == gid) & (around <= 10) & ~low
        hole = ~m.V & (around >= 17) & ~low
        for axis in range(3):
            for step in (1, -1):
                donor = hole & np.roll(m.V & fur & (m.G == gid), step, axis)
                m.C[donor] = np.roll(m.C, step, axis)[donor]
                m.G[donor] = gid
                m.V |= donor
                hole &= ~donor
        m.V &= ~bump


def thighs(m, u, s, v, ru, rs, rv):
    """The hind leg's thigh as one big raised patch on each flank."""
    for sign in (-1, 1):
        patch = m.ell(256 + sign * u, s, v, ru, rs, rv, 2.2) & (sign * (m.u - 256) > 0)
        m.add(patch, ORANGE_D)


def drop_floating(m):
    """Nothing may hang in the air: keep only what touches the main body (faces or edges)."""
    smooth_fur(m)
    for where, colour in m.claw_paint:
        m.C[where] = colour
    seen = np.zeros(m.V.shape, bool)
    z = int(m.V.sum((0, 1)).argmax())
    seen[:, :, z] = m.V[:, :, z]
    while True:
        grown = seen.copy()
        for d in range(3):
            grown |= np.roll(grown, 1, d) | np.roll(grown, -1, d)
        grown &= m.V
        if grown.sum() == seen.sum():
            break
        seen = grown
    print(f'floating voxels removed: {int(m.V.sum() - seen.sum())}')
    m.V = seen


def run(stage, build):
    m = build()
    views = plan_views(stage, m)
    print(f'STAGE {stage} shape: {iou(views, m)}')
    form_sheet(stage, views, m)
    drop_floating(m)
    if 'check' in ARGS:
        return
    me, span, height = mesh(m)
    stil = pixels(f'{REF}/s{stage}_stil.jpg')
    H, W = stil.shape[:2]
    bg = stil[5, 5, :3]
    fg = np.abs(stil[..., :3] - bg).sum(2) > 0.14
    half = [bbox(fg[:, :W // 2]), bbox(fg[:, W // 2:])]
    centres = [(half[0][0] + half[0][1]) / 2, (half[1][0] + half[1][1]) / 2 + W // 2]
    # first pass measures, second pass matches the size and place of the reference figures
    views = [[-40, -0.25], [-136, 0.25]]
    scale, lift = 190.0, height * 0.45
    tmp = f'{OUT}/s{stage}_render.png'
    for attempt in range(3):
        render(me, span, height, tmp, (W, H), views, scale, lift)
        r = pixels(tmp)
        a = r[..., 3] > 0.5
        mine = [bbox(a[:, :W // 2]), bbox(a[:, W // 2:])]
        if attempt == 2:
            break
        f = ((half[0][3] - half[0][2]) / (mine[0][3] - mine[0][2]))
        px = scale / W                                    # world units per pixel (old scale)
        dy = (half[0][2] + half[0][3]) / 2 - (mine[0][2] + mine[0][3]) / 2
        for k in range(2):
            now = (mine[k][0] + mine[k][1]) / 2 + (W // 2 if k else 0)
            off = (now - W / 2) * px                      # world position on screen now
            want = (centres[k] - W / 2) * px / f          # wanted, after rescale
            views[k][1] = (views[k][1] * scale + want - off) / (scale / f)
        lift += dy * px / math.cos(math.radians(28))
        lift -= (H / 2 - (half[0][2] + half[0][3]) / 2) * px * (1 / f - 1) / math.cos(math.radians(28))
        scale /= f
    out = r[..., :3] * r[..., 3:] + bg * (1 - r[..., 3:])
    save(f'{OUT}/s{stage}_vergleich.png', np.vstack([stil[..., :3], np.ones((6, W, 3), np.float32), out]))
    x0, x1, y0, y1 = {1: (125, 455, 150, 470), 2: (120, 400, 110, 400), 3: (90, 380, 150, 440)}[stage]
    crop = np.hstack([stil[y0:y1, x0:x1, :3], np.ones((y1 - y0, 6, 3), np.float32), out[y0:y1, x0:x1]])
    save(f'{OUT}/s{stage}_gesicht.png', np.repeat(np.repeat(crop, 2, 0), 2, 1))
    print(f'STAGE {stage}: {int(m.V.sum())} voxels, height {int(height)}')


STAGES = {1: stage1, 2: stage2, 3: stage3}
if __name__ == '__main__':
    for n in (int(a) for a in (ARGS[1] if len(ARGS) > 1 else '1').split(',')):
        run(n, STAGES[n])
