"""Fire bull line (working name `bull`), built 1:1 from the Gemini blueprints.

blender --background --factory-startup --python tool/blender/bull.py -- OUTDIR [stages, e.g. 1,2,3] [check] [tag=v1]
All sizes are voxel cells read off docs/reference/bull/s<N-1>_plan.jpg: x = 0 is the symmetry plane (cell x and
-1-x mirror each other), y counts backwards from the nose, z counts up from the ground. Mesh, light and renderer
come from kindlet.py (one light for every monster). Writes s<N>_form_<tag>.png (blueprint | model | difference)
and s<N>_vergleich_<tag>.png (reference picture above, render below).
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kindlet as K  # noqa: E402

REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'reference', 'bull')
h = K.hexc

# colours measured on the blueprints (medians per class), one voxel = one colour
BODY, DARK, DEEP = h('822f28'), h('62241e'), h('4e1c17')
CREAM, CREAM_D = h('e6ca9c'), h('c29c68')
CREAM_W3 = h('ffdc98')                    # stage 3: the big head shades the bib even more
CREAM_W = h('eeca8a')                     # chest and belly sit in the head's shade: warmer, so they do not read grey                     # no blush on any monster
BLACK, WHITE = h('1c0c0a'), h('fbf7ee')
IVORY = h('fff2d0')                                            # fangs of the grown bull
ROCK, ROCK_D, ROCK_L = h('50332b'), h('3b2521'), h('634138')
HOOF, HOOF_D, NOSE = h('3a2620'), h('1d1210'), h('4c2a22')
ORANGE, YELLOW, RED, AMBER = h('f46a12'), h('ffbb2a'), h('d2300f'), h('fa8a12')
MOUTH, TONGUE = h('3c0e0c'), h('9a2620')
GOLD, EMBER = h('ffd23a'), h('e8480c')                     # light and dark flecks of the lava
TONES = {'B': BODY, 'D': DARK, 'd': DEEP, 'C': CREAM, 'c': CREAM_D, 'K': BLACK, 'W': WHITE, 'G': ROCK, 'g': ROCK_D,
         'L': ROCK_L, 'e': h('45201a'), 'O': ORANGE, 'Y': YELLOW, 'R': RED, 'A': AMBER, 'N': NOSE, 'h': HOOF, 'k': HOOF_D}

GROUPS = ('body', 'head', 'jaw', 'tail', 'lf', 'rf', 'lh', 'rh')

# pitch / centre / ground row / nose column of each blueprint; side view may be drawn at its own scale (stage 3)
PLAN = {1: dict(p=9.48, cx=256, g=484, ps=9.48, gs=484, nose=540),
        2: dict(p=5.9, cx=256, g=468, ps=5.9, gs=468, nose=531),
        3: dict(p=6.1, cx=256, g=488, ps=5.15, gs=463, nose=524)}


class Bull:
    def __init__(self, stage):
        self.stage, self.plan = stage, PLAN[stage]
        self.p = self.plan['p']
        x = np.arange(-30, 30) + .5
        y = np.arange(-4, 104) + .5
        z = np.arange(0, 82) + .5
        self.X, self.Y, self.Z = np.meshgrid(x, y, z, indexing='ij')
        self.x0, self.y0 = -30, -4
        self.V = np.zeros(self.X.shape, bool)
        self.C = np.zeros(self.X.shape + (3,), np.float32)
        self.G = np.zeros(self.X.shape, np.int8)
        self.group = 'body'
        self.info = {}

    # ── basics ──
    def add(self, mask, colour):
        self.V |= mask
        self.C[mask] = colour
        self.G[mask] = GROUPS.index(self.group) + 1

    def paint(self, mask, colour):
        self.C[mask & self.V] = colour

    def cut(self, mask):
        self.V[mask] = False
        self.G[mask] = 0

    def is_group(self, *names):
        return np.isin(self.G, [GROUPS.index(n) + 1 for n in names])

    def box(self, x0, x1, y0, y1, z0, z1):
        """Inclusive cell ranges."""
        X, Y, Z = self.X - .5, self.Y - .5, self.Z - .5
        return (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1) & (Z >= z0) & (Z <= z1)

    def mirror(self, mask):
        return mask[::-1]

    def loft(self, rows, colour, n=2.5, nf=None, mirror=False):
        """Solid from horizontal slices (z, y0, y1, x0, x1) (inclusive cells), interpolated between the listed
        heights; each slice is a superellipse with exponent n (nf for its front half). Its side outline is
        (y0, y1) and its front outline (x0, x1) exactly as read off the blueprint."""
        rows = sorted(rows)
        zs = [r[0] for r in rows]
        out = np.zeros(self.V.shape, bool)
        iz = {int(v - .5): i for i, v in enumerate(self.Z[0, 0, :])}
        X, Y = self.X[:, :, 0], self.Y[:, :, 0]
        for z in range(zs[0], zs[-1] + 1):
            y0, y1, x0, x1 = (np.interp(z, zs, [r[k] for r in rows]) for k in (1, 2, 3, 4))
            y0, y1, x0, x1 = math.floor(y0 + .5), math.floor(y1 + .5), math.floor(x0 + .5), math.floor(x1 + .5)
            cx, rx = (x0 + x1 + 1) / 2, (x1 + 1 - x0) / 2 + .02
            cy, ry = (y0 + y1 + 1) / 2, (y1 + 1 - y0) / 2 + .02
            dx = np.abs((X - cx) / rx)
            dy = np.abs((Y - cy) / ry)
            e = np.where(Y < cy, nf or n, n)
            # a cell counts when its centre is inside, judged half a cell in from the outline on each axis
            ix = np.clip((np.abs(X - cx) - .5) / np.maximum(rx - .5, .5), 0, None)
            iy = np.clip((np.abs(Y - cy) - .5) / np.maximum(ry - .5, .5), 0, None)
            out[:, :, iz[z]] = (ix ** e + iy ** e <= 1.0) & (dx <= 1) & (dy <= 1)
        if mirror:
            out |= out[::-1]
        self.add(out, colour)
        return out

    def body(self, rows, colour, n=2.5, nf=None):
        """Loft symmetric around the middle: rows (z, y0, y1, half width)."""
        return self.loft([(z, a, b, -w, w - 1) for z, a, b, w in rows], colour, n, nf)

    # ── surface painting ──
    def surface(self, view, mask=None):
        """The voxels seen from 'front', 'back', 'side' (both), or 'top'; `mask` limits which voxels may be hit."""
        V = self.V
        if view == 'front':
            s = V & (np.cumsum(V, 1) == 1)
        elif view == 'back':
            s = V & (np.cumsum(V[:, ::-1], 1)[:, ::-1] == 1)
        elif view == 'side':
            s = V & ((np.cumsum(V, 0) == 1) | (np.cumsum(V[::-1], 0)[::-1] == 1))
        else:
            s = V & (np.cumsum(V[:, :, ::-1], 2)[:, :, ::-1] == 1)
        return s if mask is None else s & mask

    def front(self, z, x0, x1, colour, mirror=False, mask=None, lift=0):
        """One row of a front-view bitmap, painted on the front-most voxels; lift = relief in voxels."""
        sel = self.surface('front', self.is_group('head') if mask is None else mask) & self.box(x0, x1, -99, 999, z, z)
        if mirror:
            sel |= (self.surface('front', self.is_group('head') if mask is None else mask)
                    & self.box(-1 - x1, -1 - x0, -99, 999, z, z))
        self.paint(sel, colour)
        for k in range(1, lift + 1):
            m = np.roll(sel, -k, 1)
            self.V |= m
            self.C[m] = np.roll(self.C, -k, 1)[m]
            self.G[m] = np.roll(self.G, -k, 1)[m]
        return sel

    def art(self, rows, mirror=False, **kw):
        """rows: (z, x, string) - one char per cell from x to the right, '.' = leave."""
        for z, x, text in rows:
            for i, ch in enumerate(text):
                if ch != '.':
                    self.front(z, x + i, x + i, TONES[ch], **kw)
                    if mirror:
                        self.front(z, -1 - (x + i), -1 - (x + i), TONES[ch], **kw)

    def px(self, view, origin, scale, pts):
        """Points read off an enlarged crop of the blueprint -> cell coordinates (a, z) of that view."""
        P = self.plan
        out = []
        for X, Y in pts:
            u, v = origin[0] + X / scale, origin[1] + Y / scale
            if view == 'side':
                out.append(((u - P['nose']) / P['ps'], (P['gs'] - v) / P['ps']))
            elif view == 'front':
                out.append(((u - P['cx']) / P['p'], (P['g'] - v) / P['p']))
            else:                                   # back view: image left is +x
                out.append(((origin[2] - u) / P['p'], (origin[3] - v) / P['p']))
        return out

    def near(self, a, b, pts):
        best = np.full(self.V.shape, 1e9)
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            da, db = a1 - a0, b1 - b0
            t = np.clip(((a - a0) * da + (b - b0) * db) / max(da * da + db * db, 1e-6), 0, 1)
            best = np.minimum(best, np.hypot(a - a0 - t * da, b - b0 - t * db))
        return best

    def crack(self, view, pts, width=1.0, mask=None):
        """Glowing lava vein along a polyline (cells), painted on the voxels seen from `view`."""
        a = self.Y if view == 'side' else self.X
        d = self.near(a, self.Z, pts)
        V = self.V
        if view == 'side':
            skin = V & ((np.cumsum(V, 0) <= 2) | (np.cumsum(V[::-1], 0)[::-1] <= 2))
        else:
            skin = V & (np.cumsum(V[:, ::-1], 1)[:, ::-1] <= 2)
        exposed = V & ~(np.roll(V, 1, 0) & np.roll(V, -1, 0) & np.roll(V, 1, 1) & np.roll(V, -1, 1)
                        & np.roll(V, -1, 2))
        sel = skin & exposed & (d <= max(.72, width * .45))
        if mask is not None:
            sel &= mask
        self.paint(sel, ORANGE)
        self.paint(sel & (d <= max(.4, width * .16)) & (np.floor((self.Z + a) / 4.0).astype(int) % 2 == 0), YELLOW)

    def vein(self, view, pts, mask=None, wide=False):
        """A lava line one voxel wide, traced on the blueprint view: cells along the polyline, painted on the
        outermost voxel seen from 'side' (both flanks), 'back' or 'top'. pts: (y, z), (x, z) or (x, y) cells."""
        cells = set()
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            n = int(max(abs(a1 - a0), abs(b1 - b0)) * 4) + 1
            for t in np.linspace(0, 1, n):
                cells.add((math.floor(a0 + (a1 - a0) * t), math.floor(b0 + (b1 - b0) * t)))
        if wide:
            cells |= {(a + 1, b) for a, b in cells}
        V = self.V if mask is None else self.V & mask
        nx, ny, nz = self.V.shape
        axis = {'side': 0, 'back': 1, 'top': 2}[view]
        keep = self.info.setdefault('keep', np.zeros(self.V.shape, bool))

        def outer(i, j, far):
            """Outermost cell of the column (i, j) of the two other axes, -1 if empty."""
            col = V[:, i, j] if axis == 0 else V[i, :, j] if axis == 1 else V[i, j, :]
            hit = np.nonzero(col)[0]
            return (int(hit.max() if far else hit.min())) if len(hit) else -1

        size = (ny, nz) if axis == 0 else (nx, nz) if axis == 1 else (nx, ny)
        for a, b in cells:
            i = a - (self.y0 if view == 'side' else self.x0)
            j = b - (self.y0 if view == 'top' else 0)
            if not (0 < i < size[0] - 1 and 0 <= j < size[1] - 1):
                continue
            for far in ((False, True) if view == 'side' else (True,)):
                top = outer(i, j, far)
                if top < 0:
                    continue
                near_ = [outer(i + di, j + dj, far) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)) if j + dj >= 0]
                near_ = [n for n in near_ if n >= 0] or [top]
                # fill the riser of a step down to the neighbour, so the line stays unbroken in 3/4 views
                step = 0 if far else 0
                d = max(0, top - min(near_)) if far else max(0, max(near_) - top)
                v = (b // 2 + a // 3) % 5                       # mostly orange, a bright run now and then
                tone = AMBER if v in (0, 2) else EMBER if v == 3 else ORANGE
                for k in range(min(d, 1) + 1):
                    n = top - k if far else top + k
                    c = (n, i, j) if axis == 0 else (i, n, j) if axis == 1 else (i, j, n)
                    if V[c]:
                        self.C[c] = tone
                        keep[c] = True

    def mottle(self):
        """One colour per voxel, but not one per part: the calm fleck of the reference (fur, rock, hide) and the
        flicker of yellow and orange inside flames. Symmetric left/right."""
        ax = np.floor(np.abs(self.X)).astype(np.int64)
        ay = np.floor(self.Y).astype(np.int64)
        az = np.floor(self.Z).astype(np.int64)

        def noise(size, seed):
            v = np.sin((ax // size) * 12.9898 + (ay // size) * 78.233 + (az // size) * 37.719 + seed) * 43758.5453
            return v - np.floor(v)

        fine, coarse = noise(1, 1.0), noise(2, 5.0)
        mix = fine * .55 + coarse * .45
        src = self.C.copy()

        def of(colour):
            return self.V & (np.abs(src - np.array(colour, np.float32)).sum(-1) < .004)

        for colour, amp in ((BODY, .07), (DARK, .08), (DEEP, .08), (ROCK, .11), (ROCK_D, .12), (ROCK_L, .09),
                            (CREAM, .035), (CREAM_W, .035), (CREAM_W3, .035), (CREAM_D, .05), (HOOF, .07)):
            m = of(colour)
            step = np.where(mix < .3, -1.0, np.where(mix > .72, 1.0, 0.0))
            self.C[m] = np.clip(np.array(colour, np.float32) * (1 + amp * step[m, None]), 0, 1)
        glow = ~self.info.get('keep', np.zeros(self.V.shape, bool))
        for colour, low, high in ((ORANGE, EMBER, AMBER), (YELLOW, AMBER, GOLD), (AMBER, ORANGE, YELLOW)):
            m = of(colour) & glow
            self.C[m & (fine < .2)] = low
            self.C[m & (fine > .8)] = high

    def poly(self, a, b, pts):
        inside = np.zeros(self.V.shape, bool)
        j = len(pts) - 1
        for i in range(len(pts)):
            (xi, yi), (xj, yj) = pts[i], pts[j]
            if yi != yj:
                cross = ((yi > b) != (yj > b)) & (a < (xj - xi) * (b - yi) / (yj - yi) + xi)
                inside ^= cross
            j = i
        return inside

    def bump(self, y, z, ry, rz, base, amp, colour, light):
        """Muscle on both flanks, domed: |x| reaches base + amp in the middle and steps down to the rim."""
        q = np.abs((self.Y - y) / ry) ** 2.2 + np.abs((self.Z - z) / rz) ** 2.2
        reach = base + amp * np.sqrt(np.clip(1 - q, 0, 1))
        m = (q <= 1) & (np.abs(self.X) > base - 3) & (np.abs(self.X) <= reach)
        self.add(m, colour)
        inner = (np.abs((self.Y - y) / (ry * .5)) ** 2 + np.abs((self.Z - z - 1) / (rz * .5)) ** 2 <= 1)
        self.paint(self.surface('side', m) & inner, light)

    def thigh(self, y, z, ry, rz, base, amp):
        """Muscle on both flanks as on the sheets: a dome in voxel rings, no flat plate, with a ragged lighter patch."""
        r2 = ((self.Y - y) / ry) ** 2 + ((self.Z - z) / rz) ** 2
        ax = np.abs(self.X)
        self.add((r2 <= 1) & (ax > base - 3) & (ax <= base + amp * (1 - r2)), BODY)
        fleck = np.sin(np.floor(self.Y) * 12.9898 + np.floor(self.Z) * 78.233) * 43758.5453 % 1
        ragged = ((self.Y - y) / (ry * .55)) ** 2 + ((self.Z - z - 1) / (rz * .55)) ** 2 <= .55 + fleck
        side = self.surface('side', self.is_group('body', 'lf', 'rf', 'lh', 'rh')) & ragged & (ax > base - 2)
        self.paint(side & (fleck > .35), h('8a3128'))
        self.paint(side & (fleck > .88), h('963a2e'))

    def blocks(self, size=3, seed=0):
        """Calm patch noise: one value per block of voxels (rock faces), symmetric left/right."""
        ax = np.floor(np.abs(self.X) / size)
        ay = np.floor((self.Y + seed) / size)
        az = np.floor((self.Z + np.floor(self.Y / size)) / 2)
        return np.abs(np.sin(ax * 12.9898 + ay * 78.233 + az * 37.719 + seed) * 43758.5453) % 1

    def rock(self, mask, seed=0):
        r = self.blocks(3, seed)
        self.paint(mask, ROCK)
        self.paint(mask & (r < .42), ROCK_D)
        self.paint(mask & (r > .92), ROCK_L)

    # ── parts ──
    def hoof(self, sign_group, rows, top):
        """Leg slices; everything up to height `top` is hoof. Cloven: a dark notch in the front face."""
        self.group = sign_group
        m = self.loft(rows, BODY, n=2.0)
        hoof = m & (self.Z - .5 <= top)
        self.paint(hoof, HOOF)
        self.paint(hoof & (self.Z < 1), HOOF_D)
        return m

    def legs(self, front, hind, top):
        out = []
        for name, rows in (('lf', front), ('lh', hind)):
            out.append(self.hoof(name, rows, top))
            out.append(self.hoof('r' + name[1], [(z, a, b, -1 - x1, -1 - x0) for z, a, b, x0, x1 in rows], top))
        return out

    def notch(self, x0, x1, top):
        """Three toes as on the sheet: grooves cut one voxel deep into the hoof front (x0..x1 = left hoof), the
        groove floor dark."""
        legs = self.is_group('lf', 'rf', 'lh', 'rh')
        cols = (x0 + 1, x1 - 1) if x1 - x0 < 6 else (x0 + 2, x1 - 2)
        for x in cols:
            for xx in (x, -1 - x):
                for z in range(0, top + 1):
                    sel = self.surface('front', legs) & self.box(xx, xx, -99, 999, z, z)
                    self.cut(sel)
                    self.paint(self.surface('front', legs) & self.box(xx, xx, -99, 999, z, z), HOOF_D)

    def horn(self, rows):
        """Flame horn from (z, x, y0, y1, 'colours') - x = first cell of the left horn; the right one mirrors.
        The section is rounded (corners of the depth are clipped)."""
        for z, x, y0, y1, text in rows:
            n = len(text)
            for i, ch in enumerate(text):
                edge = (i in (0, n - 1)) and y1 - y0 >= 3
                m = self.box(x + i, x + i, y0 + edge, y1 - edge, z, z)
                m |= self.mirror(m)
                self.add(m, TONES[ch])
                if not edge and y1 - y0 >= 3:                   # hotter core shows on front and back
                    core = self.box(x + i, x + i, y0 + 1, y1 - 1, z, z)
                    if ch == 'O':
                        self.paint(core | self.mirror(core), YELLOW)

    def ear(self, rows, inner, y0, y1):
        for z, a, b in rows:
            m = self.box(a, b, y0, y1, z, z)
            self.add(m | self.mirror(m), DARK)
            front = self.box(a, b, y0, y0, z, z)
            self.paint(front | self.mirror(front), BODY)
        for z, a, b in inner:
            hole = self.box(a, b, y0, y0, z, z)
            self.cut(hole | self.mirror(hole))
            back = self.box(a, b, y0 + 1, y0 + 1, z, z)
            self.paint(back | self.mirror(back), CREAM)
            shade = self.box(a, a, y0 + 1, y0 + 1, z, z)
            self.paint(shade | self.mirror(shade), CREAM_D)

    def tube(self, path, colour, half=1):
        """Tail: square-ish tube (2*half voxels wide) through (y, z) cells."""
        d = np.full(self.V.shape, 1e9)
        for (y0, z0), (y1, z1) in zip(path, path[1:]):
            dy, dz = y1 - y0, z1 - z0
            t = np.clip(((self.Y - y0) * dy + (self.Z - z0) * dz) / max(dy * dy + dz * dz, 1e-6), 0, 1)
            d = np.minimum(d, np.hypot(self.Y - y0 - t * dy, self.Z - z0 - t * dz))
        m = (d <= half + .15) & (np.abs(self.X) <= half)
        self.add(m, colour)
        return m

    def flame(self, rows, cy_top=None):
        """Tail flame from (z, y0, y1, half width): red foot, orange body, yellow towards the upper heart."""
        zs = [r[0] for r in rows]
        lo, hi = min(zs), max(zs)
        for z, a, b, w in rows:
            cy, ry = (a + b + 1) / 2, (b + 1 - a) / 2
            m = self.box(-w, w - 1, a, b, z, z) & ((np.abs(self.X / (w + .1)) ** 2.4
                                                    + np.abs((self.Y - cy) / (ry + .1)) ** 2.4) <= 1.25)
            self.add(m, ORANGE)
            f = (z - lo) / max(hi - lo, 1)
            if f < .12:
                self.paint(m, RED)
            elif f > .55:
                core = m & (np.abs(self.Y - cy) <= max(ry - 1, .6))
                self.paint(core, YELLOW)
            else:
                self.paint(m & (np.abs(self.Y - cy) <= max(ry - 2, 0)), AMBER)

    def crater(self, cy, z_rim, r, depth=2, lip=2):
        """Hollow the summit: thick orange rim with darker runs, the glowing pool just below it."""
        ax, ay = np.abs(self.X), np.abs(self.Y - cy)          # an eight-sided rim as on the sheets
        d = np.maximum(np.maximum(ax, ay), (ax + ay) * .74)
        top = self.box(-30, 29, 0, 99, z_rim - depth, z_rim + 6)
        rim = self.V & self.box(-30, 29, 0, 99, z_rim - lip, z_rim + 3) & (d < r + 1.6) & self.is_group('body')
        self.paint(rim, ORANGE)
        self.paint(rim & (self.Z - .5 <= z_rim - lip) & ((np.floor(np.abs(self.X)) + np.floor(self.Y)) % 3 == 0), RED)
        self.cut(top & (d < r - 1.2) & (self.Z - .5 > z_rim - depth))
        pool = self.V & (d < r - .6) & self.box(-30, 29, 0, 99, z_rim - depth, z_rim - depth)
        self.paint(pool, ORANGE)
        self.paint(pool & (d < r * .72), YELLOW)
        self.paint(pool & (d < r * .36), GOLD)


def mirrored(rows):
    return [(z, -1 - b, -1 - a) for z, a, b in rows]


# ───────────────────────────── stage 1: calf ─────────────────────────────
def stage1():
    m = Bull(1)
    # legs: short columns, hoof y 10..16 / 29..35
    front = [(0, 10, 15, -9, -4), (1, 10, 16, -9, -4), (2, 11, 16, -9, -4), (3, 12, 17, -9, -4),
             (6, 12, 18, -9, -4), (10, 12, 18, -9, -4)]
    hind = [(0, 29, 34, -9, -4), (1, 29, 35, -9, -4), (2, 30, 35, -9, -4), (3, 31, 36, -9, -4),
            (6, 29, 36, -9, -4), (10, 28, 36, -9, -4)]
    m.legs(front, hind, 1)

    m.group = 'body'
    torso = m.body([(5, 15, 33, 7), (6, 13, 35, 8), (7, 10, 36, 9), (9, 9, 38, 9), (12, 9, 38, 9), (15, 9, 38, 9),
                    (16, 9, 37, 9), (17, 10, 36, 8), (18, 11, 36, 7), (19, 22, 34, 6)], BODY, n=2.8)
    m.info['torso'] = torso
    m.body([(15, 10, 17, 6), (18, 10, 18, 7), (21, 9, 17, 6)], DARK)                      # neck
    m.paint(torso & (m.Z < 7), DARK)
    m.paint(torso & (m.Y < 12), DARK)                                                   # darker chest
    m.paint(torso & (m.Z > 14) & (m.Y > 16) & (m.Y < 27), DARK)                         # saddle on the back
    for y, z, ry, rz in ((15.5, 9.0, 4.3, 5.6), (31.8, 10.0, 6.2, 7.6)):               # thighs
        m.thigh(y, z, ry, rz, 9.0, 2.2)
    # belly: a shallow cream bulge between the legs
    belly = m.box(-5, 4, 19, 25, 5, 5)
    m.add(belly, CREAM_W)
    m.paint(m.box(-7, 6, 19, 25, 5, 7) & torso, CREAM_W)
    # cream chest oval
    # the chest front is round: the corners fall back so the cream oval stands out on its own
    rho = np.sqrt((m.X / 8.0) ** 2 + ((m.Z - 11.5) / 7.5) ** 2)
    m.cut(m.is_group('body') & (m.Y < 9.0 + 6.0 * np.clip(rho - .80, 0, 1)) & (m.Y < 15) & (m.Z > 8))
    torso &= m.V
    # octagon as on the sheet's front view (z 8..16), a narrow belly strip below it
    chest = ((15, -3, 2), (14, -5, 4), (13, -6, 5), (12, -6, 5), (11, -6, 5), (10, -6, 5),
             (9, -5, 4), (8, -3, 2), (7, -3, 2), (6, -3, 2))
    for z, a, b in chest:
        sel = m.surface('front', m.is_group('body')) & m.box(a, b, 0, 14, z, z)
        m.paint(sel, CREAM_W)
    # the bib bulges one voxel forward in its middle (side view), so it catches the light
    dome = np.zeros(m.V.shape, bool)
    for z, a, b in ((14, -3, 2), (13, -4, 3), (12, -5, 4), (11, -5, 4), (10, -4, 3), (9, -3, 2)):
        dome |= np.roll(m.surface('front', m.is_group('body')) & m.box(a, b, 0, 14, z, z), -1, 1)
    m.add(dome & ~m.V, CREAM_W)
    m.notch(-9, -4, 1)

    # tail with flame tip
    m.group = 'tail'
    for y, z in ((36, 14), (37, 14), (38, 14), (38, 15), (39, 15), (40, 15), (40, 16), (41, 16), (42, 16), (42, 17),
                 (43, 17), (43, 18), (44, 18), (44, 19), (45, 19)):
        m.add(m.box(-1, 0, y, y, z, z), DARK)
    m.flame([(18, 45, 46, 1), (19, 44, 47, 1), (20, 44, 48, 2), (21, 45, 48, 2), (22, 45, 48, 1), (23, 46, 48, 1),
             (24, 47, 48, 1), (25, 48, 48, 1)])

    # head: big rounded box, face flat at y = 3
    m.group = 'head'
    head = m.body([(19, 5, 18, 7), (20, 4, 19, 9), (21, 3, 20, 10), (22, 3, 21, 11), (24, 3, 23, 11), (25, 3, 23, 12), (26, 3, 23, 12), (27, 3, 23, 13),
                   (33, 3, 23, 13), (34, 3, 22, 13), (35, 3, 22, 12), (36, 3, 21, 11), (37, 3, 21, 11),
                   (38, 4, 20, 10), (39, 6, 18, 8), (40, 8, 16, 5)], BODY, n=2.3, nf=3.3)
    # the sheet's head is round in three directions: take the corners off (the outlines stay)
    q = np.abs(m.X / 14.0) ** 2.6 + np.abs((m.Y - 13.0) / 10.8) ** 2.6 + np.abs((m.Z - 29.5) / 12.0) ** 2.6
    m.cut(head & (q > 1.0))
    head &= m.V
    m.paint(head & (m.Z < 24) & (m.Y > 6), DARK)
    m.paint(head & (m.Z < 21), DEEP)
    cheek = (np.abs((m.Y - 15) / 3.4) ** 2.4 + np.abs((m.Z - 28) / 5.6) ** 2.4 <= 1) & (np.abs(m.X) > 11) \
        & (np.abs(m.X) < 13)
    m.add(cheek, BODY)
    # the face is one flat plate on the sheet: fill the front so eyes and cheeks stay in one plane
    plate = (np.abs(m.X / 11.4) ** 4 + np.abs((m.Z - 28.0) / 6.8) ** 4 <= 1) & (m.Y >= 3 + np.maximum(0, np.abs(m.X) - 8.5)) \
        & (m.Y < 9)
    plate &= ~m.V
    m.add(plate, BODY)
    head |= plate
    # back of the head: the lighter patch of the sheet
    m.paint(m.surface('back', m.is_group('head')) & (np.abs(m.X / 6) ** 2 + np.abs((m.Z - 29) / 4) ** 2 < 1), h('98382e'))

    # the lighter disc on the crown (the sheet's top view)
    crown = m.surface('top', m.is_group('head')) & (np.abs(m.X / 5.0) ** 2.6 + np.abs((m.Y - 13) / 4.5) ** 2.6 < 1) \
        & (m.Z > 36)
    m.paint(crown, h('98382e'))

    # cream face
    for z, a, b in ((25, -11, 10), (24, -11, 10), (23, -10, 9), (22, -10, 9), (21, -9, 8)):
        m.front(z, a, b, CREAM)
    m.front(26, -11, -9, CREAM, mirror=True)
    for z, w in ((25, 11), (24, 11), (23, 10), (22, 10), (21, 9)):
        m.paint(head & m.box(-w, w - 1, 0, 6, z, z), CREAM)
    # muzzle block, 3 voxels proud
    muzzle = np.zeros(m.V.shape, bool)
    for z, a, b, y in ((27, -3, 2, 1), (26, -5, 4, 0), (25, -5, 4, 0), (24, -5, 4, 0), (23, -5, 4, 0),
                       (22, -5, 4, 1), (21, -5, 4, 1), (20, -5, 4, 2)):
        muzzle |= m.box(a, b, y, 4, z, z)
    m.add(muzzle, CREAM)
    m.paint(muzzle & (m.Z < 21), CREAM_D)
    # nose and smile
    m.front(26, -2, 1, NOSE, lift=1)
    m.front(25, -1, 0, NOSE)
    m.front(24, -4, -4, NOSE, mirror=True)
    m.front(24, -1, 0, NOSE)
    m.front(23, -3, -2, NOSE, mirror=True)
    # eyes: the family shape of the line, one glint, upper middle
    eye = ((31, '.KKK.'), (30, 'KWKKK'), (29, 'KWKKK'), (28, 'KKKKK'), (27, 'KKKKK'), (26, '.KKK.'))
    for z, text in eye:
        m.art([(z, -9, text), (z, 4, text)])
    # forehead tuft in a darker brown
    for z, x, text in ((37, -4, 'DDDDDDDD'), (36, -4, 'DDDDDDDD'), (35, -4, 'DD.DD.DD'), (34, -4, '.DD.D.D.'),
                       (33, -2, '.DD.'), (32, -1, 'D.')):
        m.art([(z, x, text)])

    # ears
    m.ear([(37, -17, -14), (36, -18, -13), (35, -19, -12), (34, -19, -12), (33, -18, -13), (32, -16, -13),
           (31, -14, -13)], [(35, -17, -14), (34, -18, -14), (33, -16, -14)], 12, 14)
    # little flame horns
    m.horn([(45, -10, 13, 13, 'Y'), (44, -11, 12, 13, 'OY'), (43, -12, 12, 13, 'OYO'), (42, -12, 11, 14, 'OYO'),
            (41, -12, 11, 14, 'OYO'), (40, -12, 11, 14, 'OOYO'), (39, -12, 11, 14, 'ROYOR'),
            (38, -11, 12, 14, 'RRR'), (37, -11, 12, 14, 'RR')])

    # the nape: fur between head, back and volcano (no hole from behind)
    m.group = 'body'
    m.add(m.body([(16, 14, 23, 7), (19, 14, 23, 7), (21, 13, 21, 6), (22, 13, 20, 6)], BODY) & ~m.V, BODY)

    # volcano on the hind back
    m.group = 'body'
    vol = m.body([(17, 24, 33, 6), (19, 23, 34, 7), (20, 22, 34, 8), (21, 23, 34, 8), (22, 23, 33, 7),
                  (23, 23, 32, 7), (24, 23, 31, 6), (25, 24, 31, 5), (26, 25, 31, 4), (27, 25, 31, 4)], ROCK, n=2.2)
    vol = vol & m.is_group('body')
    m.rock(vol & (m.Z > 18), 1)
    m.crater(28.5, 27, 4.0, depth=1, lip=1)
    # diamond of lava seen from above, veins down the sides and the back
    top = m.surface('top', vol)
    d = np.abs(m.X) * 1.0 + np.abs(m.Y - 29) * 1.15
    m.paint(top & (d < 5.2) & (m.Z > 22), ORANGE)
    m.paint(top & (d < 3.2) & (m.Z > 22), YELLOW)
    m.paint(m.surface('side', vol) & m.box(-30, 29, 28, 28, 22, 27), ORANGE)
    m.paint(m.surface('side', vol) & m.box(-30, 29, 28, 28, 24, 25), YELLOW)
    back = m.surface('back', vol)
    m.paint(back & m.box(-1, 0, 0, 99, 18, 27), ORANGE)
    m.paint(back & m.box(-1, 0, 0, 99, 23, 25), YELLOW)
    # the drips also run over the steps, so they read from above and in 3/4 views
    for sel in (m.box(-1, 0, 30, 36, 19, 27), m.box(-9, 8, 28, 29, 20, 27)):
        lane = (m.surface('top', vol) | m.surface('back', vol)) & sel
        m.paint(lane, ORANGE)
        m.paint(lane & (m.Z > 25), YELLOW)
    m.mottle()
    return m


# ───────────────────────────── stage 2: young bull ─────────────────────────────
def stage2():
    m = Bull(2)
    front = [(0, 20, 25, -12, -7), (1, 20, 25, -13, -7), (2, 20, 26, -13, -7), (3, 21, 26, -12, -7),
             (4, 22, 27, -12, -7), (6, 22, 27, -12, -7), (7, 23, 26, -11, -8), (11, 23, 26, -11, -8),
             (12, 22, 27, -12, -7), (16, 22, 27, -12, -7), (19, 23, 28, -12, -7), (22, 22, 30, -12, -7),
             (28, 21, 31, -12, -6)]
    hind = [(0, 52, 56, -12, -7), (1, 52, 56, -13, -7), (2, 52, 57, -13, -7), (3, 53, 57, -12, -7),
            (5, 54, 58, -12, -7), (6, 55, 58, -12, -7), (7, 56, 59, -11, -8), (11, 56, 59, -11, -8),
            (13, 56, 60, -12, -7), (15, 55, 61, -12, -7), (16, 53, 60, -12, -7), (18, 51, 58, -13, -7),
            (20, 48, 56, -13, -7), (28, 46, 56, -13, -7)]
    m.legs(front, hind, 2)

    m.group = 'body'
    torso = m.body([(19, 23, 30, 5), (20, 22, 34, 6), (21, 21, 39, 8), (22, 20, 42, 9), (23, 19, 46, 10),
                    (24, 18, 55, 10), (26, 16, 57, 11), (28, 15, 59, 12), (30, 14, 60, 12), (34, 13, 61, 12),
                    (36, 13, 60, 12), (38, 14, 59, 11), (39, 16, 57, 10), (40, 18, 56, 9), (42, 21, 52, 8),
                    (43, 23, 50, 7)], BODY, n=2.4)
    neck = m.body([(30, 15, 30, 9), (36, 13, 31, 9), (40, 11, 31, 9), (44, 11, 29, 8), (47, 12, 27, 8),
                   (50, 13, 24, 8), (52, 13, 22, 7), (55, 11, 21, 6)], DARK, n=2.6)
    m.info['torso'], m.info['neck'] = torso, neck
    m.paint((torso | neck) & (m.Y < 24) & (m.Z > 24), DEEP)                             # dark bib
    m.paint(torso & (m.Z < 27) & (m.Y > 24), DARK)
    for y, z, ry, rz in ((27.0, 30.0, 8.0, 10.5), (51.0, 29.0, 10.0, 11.5)):          # shoulder and haunch
        m.thigh(y, z, ry, rz, 11.5, 2.3)
    # cream chest with the dark V, and the belly band
    chest = [(32, 5, 6), (31, 3, 7), (30, 2, 7), (29, 1, 7), (28, 0, 7)]
    for z, a, b in chest:
        sel = m.surface('front', m.is_group('body')) & m.box(a, b, 0, 30, z, z)
        m.paint(sel | m.mirror(sel), CREAM_W)
    for z, a, b in ((27, -8, 7), (26, -8, 7), (25, -8, 7), (24, -8, 7), (23, -7, 6), (22, -7, 6), (21, -6, 5),
                    (20, -5, 4), (19, -4, 3)):
        row = m.box(a, b, 0, 26, z, z)
        m.paint(m.surface('front', m.is_group('body')) & row, CREAM_W)
        if z >= 23:
            k = np.roll(m.surface('front', m.is_group('body')) & row, -1, 1)
            m.add(k, CREAM_W)
    under = m.V & ~np.roll(m.V, 1, 2) & m.is_group('body')
    belly = (m.Y > 17) & (m.Y < 47) & (m.Z < 22 + np.maximum(0, m.Y - 30) * .34 + 4 * (m.Y < 24))
    low = m.is_group('body') & belly & (np.abs(m.X) < 11) & (m.Z - .5 < 24 + np.maximum(0, m.Y - 30) * .25)
    wide = np.where(m.Y < 28, 7.0, 11.0)                    # from the front the bib stays a round shield
    m.paint((under | low) & belly & (np.abs(m.X) < wide), CREAM_W)
    # the thigh reaches a little further forward under the belly (side view)
    thigh = m.poly(m.Y, m.Z, m.px('side', (0, 0), 1, [(771, 336), (846, 336), (841, 372), (800, 354)]))
    m.add(thigh & (np.abs(m.X) > 7) & (np.abs(m.X) < 11) & ~m.V, BODY)
    m.notch(-13, -7, 2)

    # tail
    m.group = 'tail'
    m.tube([(57, 37.5), (61, 35), (63.5, 30.5), (66, 27), (69, 24.5), (72, 24), (75, 26)], DARK, 1)
    m.flame([(24, 76, 78, 1), (25, 75, 79, 2), (26, 75, 80, 3), (27, 75, 81, 3), (28, 75, 81, 3), (29, 76, 81, 3),
             (30, 76, 81, 2), (31, 76, 81, 2), (32, 76, 80, 2), (33, 76, 77, 1), (33, 79, 81, 1), (34, 76, 76, 1),
             (34, 80, 81, 1), (35, 80, 80, 1), (36, 80, 80, 1)])

    # head
    m.group = 'head'
    head = m.body([(40, 9, 18, 7), (42, 8, 19, 9), (44, 7, 20, 10), (46, 6, 21, 10), (48, 6, 21, 10),
                   (49, 6, 22, 9), (52, 6, 22, 9), (54, 6, 22, 8), (56, 6, 21, 8), (57, 7, 20, 8), (58, 8, 18, 7),
                   (59, 9, 16, 6), (60, 10, 15, 4)], BODY, n=2.3, nf=3.6)
    m.paint(head & (m.Z < 45) & (m.Y > 8), DARK)
    m.paint(head & (m.Y > 17), DARK)
    muzzle = np.zeros(m.V.shape, bool)
    for z, a, b, y in ((47, -4, 3, 2), (46, -5, 4, 0), (45, -6, 5, 0), (44, -6, 5, 0), (43, -6, 5, 0),
                       (42, -5, 4, 1), (41, -5, 4, 1), (40, -4, 3, 2)):
        muzzle |= m.box(a, b, y, 8, z, z)
    corner = (np.abs(m.X) > 4.9) & (m.Y < 2)
    m.add(muzzle & ~corner, CREAM)
    m.paint(muzzle & (m.Z < 41), CREAM_D)
    # nose plate, nostrils, mouth line
    m.front(46, -4, 3, NOSE)
    m.front(45, -4, 3, NOSE)
    m.front(45, -4, -3, BLACK, mirror=True)
    m.front(44, -3, 2, NOSE)
    m.front(44, -3, -3, BLACK, mirror=True)
    m.front(43, -2, 1, NOSE)
    m.front(42, -5, 4, BLACK)
    # eyes: white outer corner, black iris with one glint, heavy brow
    for z, left, right in ((51, 'WKKKK', 'KKKKW'), (50, 'WKKWK', 'KWKKW'), (49, 'WKKKK', 'KKKKW')):
        m.art([(z, -8, left), (z, 3, right)])
    m.front(52, -8, -4, BLACK, mirror=True, lift=1)
    m.front(51, -4, -3, BLACK, mirror=True, lift=1)
    m.front(53, -8, -6, DEEP, mirror=True, lift=1)
    # forehead curl
    for z, x, text in ((60, -1, 'DD'), (59, -2, 'DddD'), (58, -2, 'DddD'), (57, -2, 'DDdD'), (56, -1, 'dd'),
                       (55, -1, 'dd'), (54, -1, 'DD')):
        m.art([(z, x, text)])
    m.front(58, -1, 0, DEEP, lift=1)

    m.ear([(54, -14, -10), (53, -18, -9), (52, -19, -9), (51, -17, -9), (50, -16, -9), (49, -13, -9)],
          [(52, -17, -11), (51, -16, -11), (50, -14, -11)], 13, 15)
    # curved flame horns (front view bitmap, rounded depth)
    m.horn([(69, -14, 12, 12, 'Y'), (68, -14, 12, 13, 'YY'), (67, -14, 12, 13, 'YY'), (66, -15, 11, 13, 'OYY'),
            (65, -16, 11, 13, 'OYYY'), (64, -17, 11, 14, 'YYYY'), (63, -18, 11, 14, 'OYYYO'),
            (62, -18, 11, 14, 'OOOO'), (61, -18, 11, 14, 'OYYO'), (60, -18, 11, 14, 'OOYOR'),
            (59, -17, 11, 14, 'RYYOOO'), (58, -17, 11, 14, 'ROOYOOORRR'), (57, -16, 11, 14, 'ROOYYOORR'),
            (56, -15, 11, 14, 'RROOOORR'), (55, -13, 12, 14, 'RRRRR')])

    # volcano
    m.group = 'body'
    vol = m.body([(36, 29, 55, 11), (38, 28, 56, 12), (42, 28, 53, 12), (44, 28, 50, 11), (46, 29, 48, 10),
                  (48, 30, 47, 9), (50, 31, 46, 8), (52, 32, 45, 7), (54, 33, 44, 6), (56, 33, 44, 6)], ROCK, n=2.4)
    vol &= m.is_group('body')
    # rock skirt over the flanks
    skirt = m.poly(m.Y, m.Z, m.px('side', (520, 40), 3, [(540, 480), (580, 370), (640, 270), (830, 270), (860, 420),
                                                        (910, 500), (1000, 540), (880, 590), (800, 640), (690, 620),
                                                        (640, 580), (560, 590)]))
    rocky = (vol & (m.Z > 36)) | (m.surface('side', m.is_group('body')) & skirt) | (
        m.surface('top', m.is_group('body')) & skirt)
    m.rock(rocky, 2)
    m.crater(38.5, 56, 5.6, depth=1)
    # lava veins, traced 1:1 from 5x crops of the side, back and top view
    S = lambda pts: m.px('side', (640, 100), 5, pts)  # noqa: E731
    skin = m.is_group('body')
    for pts in ([(475, 175), (475, 300), (470, 380), (465, 470), (490, 525)],
                [(605, 200), (600, 270), (575, 330), (545, 420), (505, 480), (480, 525)],
                [(590, 200), (575, 300)],
                [(480, 525), (430, 545), (380, 595), (300, 650), (240, 670), (210, 700), (180, 750), (150, 790)],
                [(300, 650), (305, 720), (345, 790), (345, 835)],
                [(500, 520), (540, 550), (570, 600), (570, 700), (520, 745), (480, 780), (470, 860)],
                [(570, 700), (620, 760), (650, 820), (690, 860), (720, 890), (720, 920)],
                [(510, 880), (510, 920)],
                [(715, 180), (715, 260), (740, 340), (740, 450), (790, 490), (810, 560), (835, 625), (865, 650),
                 (890, 690), (925, 720), (940, 770), (975, 810), (975, 870), (945, 900), (920, 935), (915, 1010)],
                [(975, 810), (1045, 835), (1085, 870)],
                [(975, 870), (1000, 930), (1020, 955), (1020, 1010)]):
        m.vein('side', S(pts), skin)
    for pts in ([(475, 175), (475, 285)], [(595, 200), (585, 290)], [(715, 180), (715, 265)]):   # broad collar drips
        m.vein('side', S(pts), skin, wide=True)
    K2 = lambda pts: m.px('back', (160, 590, 255.5, 980), 5, pts)  # noqa: E731
    for pts in ([(335, 345), (335, 420), (300, 520), (295, 620), (265, 690), (230, 720), (225, 790), (200, 815)],
                [(445, 345), (450, 460), (475, 520), (490, 620), (525, 670), (560, 695)],
                [(465, 345), (465, 440)],
                [(650, 480), (655, 610), (690, 700), (720, 750), (720, 800)],
                [(140, 870), (110, 960), (105, 1000)], [(775, 820), (835, 885), (840, 975)]):
        m.vein('back', K2(pts), skin)
    T = lambda pts: [((672 + X / 5 - 767.5) / 5.9, (993 - (640 + Y / 5)) / 5.9) for X, Y in pts]  # noqa: E731
    for pts in ([(100, 270), (140, 300), (200, 360), (240, 430), (310, 500), (370, 545)],
                [(400, 260), (420, 310), (470, 360), (510, 440), (500, 490)],
                [(830, 270), (800, 380), (730, 420), (690, 500), (620, 560)],
                [(130, 660), (200, 620), (270, 565), (330, 570)],
                [(130, 980), (200, 900), (260, 830), (330, 760), (375, 715)],
                [(450, 790), (460, 860), (430, 940)],
                [(620, 750), (700, 780), (780, 840), (790, 920), (840, 965)],
                [(640, 700), (730, 720), (790, 700), (830, 640), (860, 600)]):
        m.vein('top', T(pts), skin & (np.abs(m.X) < 7.5))          # the flanks have their own traced veins
    m.mottle()
    return m


# ───────────────────────────── stage 3: mighty bull ─────────────────────────────
def stage3():
    m = Bull(3)
    front = [(0, 23, 30, -15, -8), (1, 23, 30, -15, -8), (2, 24, 31, -15, -8), (4, 24, 32, -15, -8),
             (5, 25, 32, -15, -8), (6, 26, 33, -15, -8), (8, 26, 32, -15, -8), (9, 27, 32, -14, -9),
             (12, 27, 33, -14, -9), (13, 25, 33, -15, -8), (16, 25, 33, -15, -8), (18, 26, 35, -16, -8),
             (22, 25, 36, -16, -8), (30, 23, 37, -16, -8)]
    hind = [(0, 60, 66, -15, -8), (2, 60, 67, -15, -8), (3, 60, 66, -15, -8), (4, 61, 68, -15, -8),
            (6, 63, 68, -15, -8), (8, 64, 68, -15, -8), (9, 64, 68, -14, -9), (12, 64, 68, -14, -9),
            (13, 65, 69, -15, -8), (15, 63, 70, -15, -8), (17, 61, 69, -15, -8), (19, 59, 68, -16, -8),
            (21, 58, 68, -16, -8), (30, 55, 68, -16, -8)]
    m.legs(front, hind, 3)

    m.group = 'body'
    torso = m.body([(19, 27, 37, 8), (20, 26, 43, 9), (21, 24, 47, 10), (22, 23, 50, 11), (23, 23, 52, 12),
                    (24, 22, 62, 13), (26, 21, 67, 14), (29, 20, 68, 15), (32, 19, 69, 15), (35, 18, 71, 15),
                    (38, 18, 72, 14), (40, 20, 70, 13), (42, 22, 68, 12), (44, 24, 64, 11), (46, 26, 58, 10)],
                   BODY, n=2.4)
    neck = m.body([(30, 18, 34, 11), (34, 15, 36, 12), (38, 16, 36, 12), (42, 17, 36, 12), (46, 17, 34, 11),
                   (50, 18, 32, 9), (52, 18, 31, 8), (54, 19, 30, 7), (55, 20, 28, 6)], DARK, n=2.6)
    m.info['torso'], m.info['neck'] = torso, neck
    m.paint((torso | neck) & (m.Y < 26) & (m.Z > 24), DEEP)
    m.paint(torso & (m.Z < 27) & (m.Y > 26), DARK)
    m.bump(60.0, 30.0, 11.0, 13.0, 12.5, 3.6, BODY, h('96382e'))                        # haunches
    # cream chest with the dark V
    for z, a, b in ((33, 5, 7), (32, 4, 9), (31, 3, 9), (30, 2, 9), (29, 1, 9), (28, 0, 9)):
        sel = m.surface('front', m.is_group('body')) & m.box(a, b, 0, 32, z, z)
        m.paint(sel | m.mirror(sel), CREAM_W3)
    for z, a, b in ((27, -10, 9), (26, -10, 9), (25, -10, 9), (24, -9, 8), (23, -9, 8), (22, -8, 7), (21, -7, 6),
                    (20, -6, 5), (19, -5, 4), (18, -3, 2)):
        row = m.box(a, b, 0, 31, z, z)
        m.paint(m.surface('front', m.is_group('body')) & row, CREAM_W3)
        if z >= 21:
            k = np.roll(m.surface('front', m.is_group('body')) & row, -1, 1)
            m.add(k, CREAM_W3)
            m.add(np.roll(k & (np.abs(m.X) < 8), -1, 1), CREAM_W3)
    under = m.V & ~np.roll(m.V, 1, 2) & m.is_group('body')
    belly = (m.Y > 19) & (m.Y < 54) & (np.abs(m.X) < 13)
    low = m.is_group('body') & belly & (m.Z - .5 < 21 + np.maximum(0, m.Y - 34) * .2) & (m.Y > 24)
    m.paint((under | low) & belly & (m.Z < 28), CREAM_W3)
    m.notch(-15, -8, 3)

    # lava-rock knee guards on the front legs
    for name, x0 in (('lf', -16), ('rf', 8)):
        m.group = name
        knee = (np.abs((m.X - x0 - 4) / 4.4) ** 2.0 + np.abs((m.Y - 28.5) / 4.8) ** 2.0
                + np.abs((m.Z - 15.5) / 4.8) ** 2.0 <= 1)
        m.add(knee, ROCK)
        m.rock(knee, 5)
        m.paint(knee & (m.Z < 15), ROCK_D)

    # tail: thick, rock scutes on top, spiked lava ball
    m.group = 'tail'
    path = [(69, 40), (72, 36), (73.5, 31.5), (76, 28), (80, 26), (85, 26)]
    tail = m.tube(path, DARK, 1.6)
    top = m.surface('top', tail)
    m.paint(top, ROCK_D)
    m.paint(top & ((m.Y // 3).astype(int) % 2 == 0), ROCK)
    cy, cz = 89.5, 25.0
    ball = np.sqrt(m.X ** 2 + (m.Y - cy) ** 2 + (m.Z - cz) ** 2) <= 4.1
    m.add(ball, ORANGE)
    r = m.blocks(2, 7)
    m.info.setdefault('keep', np.zeros(m.V.shape, bool))
    m.paint(ball & (np.abs(m.Y - cy) < .6) & (np.abs(m.Z - cz) > 1.5), RED)
    m.paint(ball & (r > .8), AMBER)

    def stud(dx, dy, dz, k, half, tone):
        ax, ay, az = dx * k, cy + dy * k, cz + dz * k
        m.add((np.abs(m.X - ax) <= half) & (np.abs(m.Y - ay) <= half) & (np.abs(m.Z - az) <= half), tone)

    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1), (0, .71, .71), (0, .71, -.71),
              (0, -.71, .71), (0, -.71, -.71)):                              # pyramid studs
        stud(*d, 4.4, 1.1, ORANGE)
        stud(*d, 5.4, .55, AMBER)
        stud(*d, 6.2, .55, GOLD)
    for d in ((.71, .71, 0), (-.71, .71, 0), (.71, 0, .71), (-.71, 0, .71), (.71, 0, -.71), (-.71, 0, -.71)):
        stud(*d, 4.9, .55, ORANGE)
    m.info['keep'] |= m.V & (np.sqrt(m.X ** 2 + (m.Y - cy) ** 2 + (m.Z - cz) ** 2) <= 7.5) & m.is_group('tail')

    # head
    m.group = 'head'
    head = m.body([(38, 6, 22, 7), (40, 6, 23, 8), (42, 6, 23, 9), (44, 6, 23, 10), (46, 7, 23, 10),
                   (48, 8, 23, 10), (50, 8, 23, 10), (52, 9, 23, 9), (54, 9, 22, 9), (55, 10, 22, 8),
                   (56, 11, 21, 7), (57, 12, 19, 5)], BODY, n=2.3, nf=3.4)
    m.paint(head & (m.Y > 17), DARK)
    m.paint(head & (m.Z < 42) & (m.Y > 9), DEEP)
    # nose bridge: smooth, stepping back from the muzzle to the brows (side profile of the sheet)
    m.add(m.box(-2, 1, 3, 9, 44, 44) | m.box(-2, 1, 4, 9, 45, 45) | m.box(-2, 1, 5, 9, 46, 46)
          | m.box(-2, 1, 6, 9, 47, 50), BODY)
    # upper muzzle, traced voxel for voxel: (z, x0, x1, front y, last cream y)
    for z, a, b, y, back in ((44, -4, 3, 1, 3), (43, -5, 4, 1, 4), (42, -5, 4, 1, 5), (41, -5, 4, 1, 6),
                             (40, -5, 4, 0, 6), (39, -5, 4, 0, 7)):
        m.add(m.box(a, b, y, 9, z, z), BODY)
        m.paint(m.box(a, b, y, back, z, z), CREAM)
        m.cut(m.box(a, a, y, y, z, z) | m.box(b, b, y, y, z, z))        # rounded corners
    m.paint(m.box(-5, 4, 0, 6, 39, 39), CREAM_D)
    # nose: broad plate, two dark nostrils, narrowing to the middle
    m.add(m.box(-3, 2, 0, 0, 42, 43), NOSE)
    for z, a, b in ((43, -4, 3), (42, -4, 3), (41, -2, 1), (40, -2, 1)):
        m.front(z, a, b, NOSE)
    m.front(42, -4, -3, BLACK, mirror=True)
    # open mouth: empty cavity with a dark back wall
    m.cut(m.box(-4, 3, -4, 8, 35, 38))
    m.add(m.box(-4, 3, 9, 10, 35, 38), MOUTH)
    m.group = 'jaw'
    jaw = m.box(-5, 4, 3, 9, 33, 34) | m.box(-4, 3, 4, 8, 32, 32)
    jaw |= m.box(-5, -5, 6, 8, 35, 38) | m.box(4, 4, 6, 8, 35, 38)            # hinge frame, seen from the front
    jaw |= m.box(-5, -5, 4, 5, 35, 35) | m.box(4, 4, 4, 5, 35, 35)
    jaw |= m.box(-5, -5, 10, 11, 34, 38) | m.box(4, 4, 10, 11, 34, 38)
    m.add(jaw, CREAM)
    m.paint(jaw & (m.Y > 9), DEEP)
    m.paint(jaw & (m.Z < 33), CREAM_D)
    m.paint(m.surface('front', jaw) & m.box(-4, 3, 0, 9, 34, 34), NOSE)      # dark lip line
    m.paint(jaw & m.box(-4, 3, 4, 9, 34, 34), MOUTH)
    m.add(m.box(-3, 2, 4, 8, 35, 35) | m.box(-2, 1, 4, 8, 36, 36), h('a0221a'))             # tongue
    for x in (-3, 2):                                                        # lower fangs
        m.add(m.box(x, x, 3, 3, 35, 35), IVORY)
    m.add(m.box(-1, 0, 3, 3, 35, 35), IVORY)                                 # small teeth, a gap to each fang
    m.group = 'head'
    for x in (-3, 2):                                                        # upper fangs
        m.add(m.box(x, x, 1, 1, 37, 38), IVORY)
    m.add(m.box(-1, 0, 2, 2, 38, 38), IVORY)
    # glowing eyes as on the sheet: orange outer edge, gold wedge running down towards the nose
    keep = m.info.setdefault('keep', np.zeros(m.V.shape, bool))
    socket = h('5a1410')
    for z, cells in ((48, ((-8, socket), (-7, ORANGE), (-6, GOLD))),
                     (47, ((-8, socket), (-7, ORANGE), (-6, GOLD), (-5, GOLD), (-4, ORANGE))),
                     (46, ((-7, socket), (-6, socket), (-5, socket), (-4, socket)))):
        for x, tone in cells:
            keep |= m.front(z, x, x, tone, mirror=True)
    # stone brows: heavy, raised, high outside and low towards the nose
    for z, a, b, tone in ((55, -5, -4, ROCK), (54, -5, -4, ROCK_L), (53, -9, -5, ROCK), (52, -10, -5, ROCK_L),
                          (51, -8, -4, ROCK), (50, -6, -3, ROCK), (49, -5, -3, ROCK_D), (48, -4, -3, ROCK_D)):
        m.front(z, a, b, tone, mirror=True, lift=1)

    m.ear([(52, -16, -12), (51, -18, -11), (50, -19, -10), (49, -19, -10), (48, -16, -10), (47, -15, -10)],
          [(49, -17, -12), (48, -16, -12), (47, -14, -12)], 14, 17)
    m.horn([(73, -14, 13, 13, 'Y'), (72, -14, 13, 13, 'Y'), (71, -14, 12, 14, 'YY'), (70, -14, 12, 14, 'YY'),
            (69, -15, 12, 14, 'YYY'), (68, -15, 12, 14, 'YYY'), (67, -16, 12, 15, 'YYYY'),
            (66, -17, 12, 15, 'OYYYY'), (65, -18, 12, 15, 'OYYYY'), (64, -19, 12, 15, 'OYYYY'),
            (63, -19, 12, 15, 'YOYYO'), (62, -20, 11, 16, 'OOYYO'), (61, -20, 11, 16, 'OYYYO'),
            (60, -20, 11, 16, 'OYYOO'), (59, -20, 11, 16, 'OYYYO'), (58, -20, 11, 16, 'OOYYOR'),
            (57, -19, 11, 16, 'ROYYOOOR'), (56, -19, 11, 16, 'ROOYYYOOORR'), (55, -18, 11, 16, 'ROOOYYYORRR'),
            (54, -17, 12, 16, 'RRROOOORRR'), (53, -15, 12, 15, 'ROOORRR')])

    # volcano
    m.group = 'body'
    vol = m.body([(38, 27, 66, 13), (40, 27, 66, 14), (44, 28, 62, 14), (48, 30, 59, 13), (52, 31, 55, 11),
                  (56, 33, 52, 9), (58, 34, 51, 8), (60, 34, 50, 8), (62, 35, 49, 7), (65, 35, 48, 7)], ROCK, n=2.4)
    vol &= m.is_group('body')
    skirt = m.poly(m.Y, m.Z, m.px('side', (510, 70), 3, [(470, 520), (520, 340), (600, 160), (820, 160), (860, 330),
                                                        (920, 440), (1060, 500), (930, 520), (850, 590), (720, 560),
                                                        (640, 590), (560, 620)]))
    rocky = (vol & (m.Z > 39)) | (m.surface('side', m.is_group('body')) & skirt) | (
        m.surface('top', m.is_group('body')) & skirt)
    m.rock(rocky, 3)
    # shoulder armour: domed lava rock over each shoulder
    u = (m.Y - 31) * .6 + (m.Z - 36.5) * .8                             # along the slope of the shoulder
    v = (m.Y - 31) * .8 - (m.Z - 36.5) * .6
    r = np.sqrt(np.abs(u / 12.5) ** 2.2 + np.abs(v / 8.5) ** 2.2)
    dome = 12.0 + 6.0 * np.clip(1 - r ** 2, 0, 1)
    pauld = (r <= 1) & (np.abs(m.X) > 11) & (np.abs(m.X) < dome)
    m.add(pauld, ROCK)
    m.rock(pauld, 4)
    lip = pauld & (r > .72) & (m.Z < 33)
    m.paint(lip, ROCK_D)
    m.crater(41.5, 65, 7.0, depth=1)
    S = lambda pts: m.px('side', (610, 100), 5, pts)  # noqa: E731
    skin = m.is_group('body')
    for pts in ([(515, 190), (505, 350), (500, 400)],
                [(650, 185), (640, 300), (620, 380), (600, 430), (540, 480), (470, 520), (400, 560), (340, 640),
                 (300, 730), (290, 800), (250, 820), (170, 920)],
                [(630, 185), (622, 290)],
                [(300, 800), (370, 815), (430, 795)], [(310, 800), (330, 880), (330, 940), (305, 970), (305, 1010)],
                [(520, 520), (540, 580), (535, 650), (515, 710)],
                [(600, 430), (660, 460), (710, 520), (735, 590), (750, 650), (750, 790), (720, 800), (680, 840),
                 (655, 870), (655, 940), (690, 960), (690, 1000)],
                [(750, 790), (800, 830), (830, 880), (860, 930), (885, 950), (885, 1000)],
                [(800, 310), (815, 430), (860, 460), (900, 540), (940, 600), (960, 670), (1000, 720), (1040, 780),
                 (1070, 840), (1110, 880), (1100, 940), (1070, 990), (1050, 1000), (1050, 1080)],
                [(1110, 880), (1170, 900), (1210, 940)], [(1100, 940), (1130, 990), (1150, 1030), (1150, 1080)]):
        m.vein('side', S(pts), skin)
    for pts in ([(650, 300), (620, 380), (600, 430), (540, 480), (470, 520), (400, 560), (340, 640)],
                [(800, 420), (815, 430), (860, 460), (900, 540), (940, 600), (960, 670), (1000, 720)]):
        m.vein('side', S(pts), skin, wide=True)
    for pts in ([(515, 190), (508, 320)], [(645, 185), (640, 300)], [(800, 310), (812, 420)]):   # broad collar drips
        m.vein('side', S(pts), skin, wide=True)
    K2 = lambda pts: m.px('back', (160, 590, 255.5, 1000), 5, pts)  # noqa: E731
    for pts in ([(310, 180), (290, 400), (270, 450), (250, 560), (230, 650), (200, 690), (190, 790)],
                [(470, 180), (480, 300), (500, 350), (520, 440), (560, 500), (610, 560), (640, 640), (680, 680),
                 (720, 700), (760, 790)],
                [(490, 190), (505, 300)],
                [(120, 560), (90, 700), (80, 860), (50, 900), (50, 1000)],
                [(790, 480), (850, 600), (860, 720), (880, 870), (900, 1000)]):
        m.vein('back', K2(pts), skin)
    T = lambda pts: [((672 + X / 5 - 767.5) / 6.1, (1009 - (640 + Y / 5)) / 6.1) for X, Y in pts]  # noqa: E731
    for pts in ([(90, 200), (100, 290), (145, 290), (210, 330), (260, 400), (270, 480), (320, 540)],
                [(70, 640), (130, 570), (180, 540), (290, 510)],
                [(310, 660), (210, 730), (120, 730)], [(210, 730), (160, 840), (110, 920), (70, 990), (10, 1030)],
                [(870, 210), (840, 290), (890, 320)],
                [(840, 290), (780, 340), (720, 420), (690, 500), (630, 545)],
                [(890, 520), (810, 510), (730, 510), (680, 530), (630, 580)],
                [(630, 720), (670, 780), (760, 760), (830, 800)], [(760, 860), (830, 960), (940, 1030)],
                [(470, 760), (480, 860)]):
        m.vein('top', T(pts), vol & (np.abs(m.X) < 9.5))            # flanks and armour have their traced veins
    m.mottle()
    return m


STAGES = {1: stage1, 2: stage2, 3: stage3}


def drop_floating(m, quiet=False):
    """Nothing may hang in the air: keep what connects (faces or edges) to the main body."""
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
    loose = m.V & ~seen
    if not quiet:
        print(f'floating voxels removed: {int(loose.sum())}', flush=True)
        if loose.any():
            i, j, k = np.nonzero(loose)
            print('  loose x', i.min() + m.x0, i.max() + m.x0, 'y', j.min() + m.y0, j.max() + m.y0, 'z', k.min(),
                  k.max(), 'groups', {GROUPS[g - 1]: int(((m.G == g) & loose).sum()) for g in np.unique(m.G[loose])})
    m.V = seen
    m.G[~seen] = 0


# ───────────────────── shape check against the blueprint ─────────────────────
def form_sheet(m, path):
    """Per view: blueprint | model (flat colours, same pixel place) | difference (red = missing, cyan = too much)."""
    P = m.plan
    a = K.pixels(f'{REF}/s{m.stage - 1}_plan.jpg')[..., :3]
    fg = ~((a[..., 0] > .7) & (a[..., 2] > .7) & (a[..., 1] < .35))
    vv, uu = np.mgrid[0:512, 0:512] + .5
    ious, panels = {}, []
    for name, qx, qy in (('front', 0, 0), ('side', 1, 0), ('back', 0, 1), ('top', 1, 1)):
        ox, oy = qx * 512, qy * 512
        sub = fg[oy:oy + 512, ox:ox + 512]
        ys, xs = np.nonzero(sub)
        L, R, Bt = xs.min() + ox, xs.max() + ox + 1, ys.max() + oy + 1
        u, v = uu + ox, vv + oy
        p, ps = P['p'], P['ps']
        V, C = m.V, m.C
        if name == 'front':
            i, j, axis = np.floor((u - P['cx']) / p) - m.x0, np.floor((P['g'] - v) / p), 1
        elif name == 'side':
            i, j, axis = np.floor((u - P['nose']) / ps) - m.y0, np.floor((P['gs'] - v) / ps), 0
            V, C = V[::-1], C[::-1]
            V, C = m.V, m.C
        elif name == 'back':
            i, j, axis = np.floor(((L + R) / 2 - u) / p) - m.x0, np.floor((Bt - v) / p), 1
            V, C = V[:, ::-1], C[:, ::-1]
        else:
            i, j, axis = np.floor((u - (L + R) / 2) / ps) - m.x0, np.floor((Bt - v) / ps) - m.y0, 2
            V, C = V[:, :, ::-1], C[:, :, ::-1]
        first = V.argmax(axis)
        col = np.take_along_axis(C, np.expand_dims(first, axis)[..., None], axis).squeeze(axis)
        any_ = V.any(axis)
        i, j = i.astype(int), j.astype(int)
        ok = (i >= 0) & (i < any_.shape[0]) & (j >= 0) & (j < any_.shape[1])
        mask = np.zeros(sub.shape, bool)
        img = np.full(sub.shape + (3,), .14, np.float32)
        mask[ok] = any_[i[ok], j[ok]]
        img[ok] = np.where(mask[ok][:, None], col[i[ok], j[ok]], .14)
        ious[name] = round(float((mask & sub).sum() / (mask | sub).sum()), 3)
        ref = np.full(sub.shape + (3,), .14, np.float32)
        ref[sub] = a[oy:oy + 512, ox:ox + 512][sub]
        diff = np.full(sub.shape + (3,), .14, np.float32)
        diff[sub & mask] = (.5, .5, .5)
        diff[sub & ~mask] = (.95, .2, .2)
        diff[~sub & mask] = (.15, .85, .95)
        bar = np.ones((512, 6, 3), np.float32)
        panels.append(np.hstack([ref, bar, img, bar, diff]))
    gap = np.ones((6, panels[0].shape[1], 3), np.float32)
    K.save(path, np.vstack([panels[0], gap, panels[1], gap, panels[2], gap, panels[3]]))
    return ious


def gpu():
    try:
        pref = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
            try:
                pref.compute_device_type = kind
            except TypeError:
                continue
            pref.get_devices()
            if any(d.type == kind for d in pref.devices):
                for d in pref.devices:
                    d.use = d.type == kind
                bpy.context.scene.cycles.device = 'GPU'
                print('GPU', kind, flush=True)
                return
    except Exception as e:                                   # noqa: BLE001
        print('CPU render', e)


# the two cameras of each reference picture, fitted on horn tips, crater, tail tip and hooves (error 5-11 px):
# (turn, elevation, pixels per voxel, screen x of model x=0, screen y of model z=0) in picture pixels
STIL_CAM = {1: ((-50, 20, 10.351, 189.1, 649.5), (-130, 24, 10.440, 786.6, 541.5)),
            2: ((-50, 19, 7.749, 145.9, 683.6), (-126, 18, 7.431, 759.3, 578.9)),
            3: ((-49, 18, 7.222, 129.3, 682.9), (-127, 16, 6.916, 739.2, 576.6))}


def scene(W, H):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('c')
    cam.type, cam.clip_end = 'ORTHO', 4000
    co = bpy.data.objects.new('c', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    for energy, rot, tint in K.SUNS:                                  # the one monster light
        sun = bpy.data.lights.new('s', 'SUN')
        sun.energy, sun.angle, sun.color = energy, math.radians(10), tint
        ob = bpy.data.objects.new('s', sun)
        ob.rotation_euler = tuple(math.radians(r) for r in rot)
        sc.collection.objects.link(ob)
    world = bpy.data.worlds.new('w')
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.75, .76, .8, 1)
    bg.inputs['Strength'].default_value = K.WORLD
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 40
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = W, H
    gpu()
    return co


def vergleich(m, me, path):
    """The reference picture above, our render below, seen through the picture's own two cameras."""
    stil = K.pixels(f'{REF}/s{m.stage - 1}_stil.jpg')[..., :3]
    H, W = stil.shape[:2]
    bg = stil[5, 5]
    filled = np.nonzero(m.V)
    mid = [(a.min() + a.max() + 1) / 2 for a in filled[:2]]
    off = Matrix.Translation((m.x0 + mid[0], m.y0 + mid[1], 0))      # mesh coordinates -> model cells
    out = np.empty_like(stil)
    out[:] = bg
    tmp = path + '.tmp.png'
    for half, (turn, el, s, tx, ty) in enumerate(STIL_CAM[m.stage]):
        co = scene(W, H)
        o = bpy.data.objects.new('v', me)
        o.matrix_world = Matrix.Rotation(math.radians(turn), 4, 'Z') @ off
        bpy.context.scene.collection.objects.link(o)
        e = math.radians(el)
        co.data.ortho_scale = W / s
        up, fwd = Vector((0, math.sin(e), math.cos(e))), Vector((0, math.cos(e), -math.sin(e)))
        co.location = Vector(((W / 2 - tx) / s, 0, 0)) + up * ((ty - H / 2) / s) - fwd * 900
        co.rotation_euler = (math.radians(90) - e, 0, 0)
        bpy.context.scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        r = K.pixels(tmp)
        cols = slice(0, W // 2) if half == 0 else slice(W // 2, W)
        out[:, cols] = r[:, cols, :3] * r[:, cols, 3:] + bg * (1 - r[:, cols, 3:])
    K.save(path, np.vstack([stil, np.ones((6, W, 3), np.float32), out]))
    os.remove(tmp)


def run(stage, out, tag, check):
    m = STAGES[stage]()
    drop_floating(m)
    ious = form_sheet(m, f'{out}/s{stage}_form_{tag}.png')
    print(f'STAGE {stage} shape: {ious}', flush=True)
    if check:
        return
    me, _, height = K.mesh(m, claws=[])
    vergleich(m, me, f'{out}/s{stage}_vergleich_{tag}.png')
    print(f'STAGE {stage}: {int(m.V.sum())} voxels, height {int(height)}', flush=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    out = os.path.abspath(args[0])
    os.makedirs(out, exist_ok=True)
    stages = [int(a) for a in (args[1] if len(args) > 1 else '1,2,3').split(',')]
    tag = next((a[4:] for a in args if a.startswith('tag=')), 'now')
    for n in stages:
        run(n, out, tag, 'check' in args)


if __name__ == '__main__':
    main()
