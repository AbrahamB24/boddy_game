"""Plant starter hedgehog (names still open), built 1:1 from the Gemini blueprints.

blender --background --factory-startup --python tool/blender/hedgehog.py -- OUTDIR [stages, e.g. 1,2] [check]
All measures are pixels of docs/reference/hedgehog/s<N>_plan.jpg: front view u/v, side view s/v, top view du/s.
Voxel grid, mesh, light rig and comparison sheets come from kindlet.py.
"""
import copy
import math
import os
import sys

import bmesh
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kindlet as K  # noqa: E402

h = K.hexc
TAN, TAN_D, FACE, CHEST = h('c49a6a'), h('ab8055'), h('dcb98a'), h('e8cda2')
TOE, EAR_IN, NOSE = h('e6caa0'), h('7c502e'), h('4a2a1e')
BREAST = h('dcb07a')
EYE, EYE_RIM, WHITE = h('1d1510'), h('3d2517'), h('fffdf6')
COAT, COAT_D, HOOD = h('49702c'), h('385820'), h('6fa33e')
LEAF, LEAF_L, VEIN, SPIKE = h('669438'), h('75a344'), h('3f6e35'), h('5e8b36')
BERRY, BERRY_D = h('cc2a28'), h('a01e20')
TWIG, TWIG_D = h('8a5533'), h('663c23')
CLAW = h('433a31')

K.REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'reference', 'hedgehog')
# leaf texture as on the sheets: dark at the root, light towards the tip, a two-texel midrib
SHADES = [h('476a2c'), h('588532'), h('6b993b'), h('7ead46')]
EDGE_L, RIB, RIB_L = h('8ebd51'), h('467a3f'), h('568949')
LEAF_SHAPE = ((0.0, 0.34), (0.18, 0.74), (0.38, 1.0), (0.56, 0.93), (0.76, 0.6), (0.9, 0.32), (1.0, 0.1))


K.ORANGE, K.ORANGE_D = TAN, TAN_D                   # smooth_fur() calms these tones
K.BROWN, K.BROWN_D = TAN, TAN_D
K.EYE_AMBER = h('a0602a')                           # the one narrow colour row of the eyes


def leaf_paint(t, off, half):
    if 0.14 < t < 0.76 and -0.55 < off < 0.45:
        return RIB if t < 0.55 else RIB_L
    band = min(3, int(t * 4.4))
    if abs(off) > half - 0.55 and t > 0.4:
        return EDGE_L
    return SHADES[band]


class Hog(K.Model):
    def __init__(self, pitch, front_cx, ground, nose):
        super().__init__(pitch, front_cx, ground, nose)
        x, y, z = np.arange(-38, 38) + 0.5, np.arange(-6, 94) + 0.5, np.arange(0, 90) + 0.5
        self.X, self.Y, self.Z = np.meshgrid(x, y, z, indexing='ij')
        self.u, self.s, self.v = front_cx + self.X * pitch, nose + self.Y * pitch, ground - self.Z * pitch
        self.V = np.zeros(self.X.shape, bool)
        self.C = np.zeros(self.X.shape + (3,), np.float32)
        self.G = np.zeros(self.X.shape, np.int8)
        self.domes = []
        self.plates = []
        self.sticks = set()                  # branches: half-size voxel cells
        self.berries = []                    # (centre, radius) in voxel coords
        self.blooms = []                     # flowers, seated last on whatever is outermost
        self.anchors = []
        self.coat = np.zeros(self.X.shape, bool)

    # ── solids ──
    def rod(self, a, b, ra, rb, colour, only=None):
        """Tapered round limb through two (u, s, v) points, radii in blueprint pixels."""
        m = self.seg(self.pt(*a), self.pt(*b), ra / self.p, rb / self.p)[0]
        if only is not None:
            m &= only
        self.add(m, colour)
        return m

    def chain(self, u, joints, colour):
        m = np.zeros(self.V.shape, bool)
        for (s0, v0, r0), (s1, v1, r1) in zip(joints, joints[1:]):
            m |= self.rod((u, s0, v0), (u, s1, v1), r0, r1, colour)
        return m

    # ── the leaf coat ──
    def dome(self, s, v, ru, rs, rv, cut):
        """One rounded mass of the coat. `cut` = list of (s, lowest v): nothing below that line."""
        self.domes.append((np.array((256.0, s, v)), np.array((ru, rs, rv), float)))
        low = np.interp(self.s, *zip(*cut))
        m = (np.abs((self.u - 256) / ru) ** 2.4 + np.abs((self.s - s) / rs) ** 2.4
             + np.abs((self.v - v) / rv) ** 2.4 <= 1) & (self.v <= low)
        self.add(m, COAT)
        self.coat |= m
        self.paint(m & (self.v > low - 3 * self.p), COAT_D)

    def on_coat(self, u, s, v):
        """Nearest coat surface to a point: (surface point, outward normal), blueprint pixels."""
        best = None
        for c, r in self.domes:
            d = np.array((u, s, v), float) - c
            k = float((np.abs(d / r) ** 2.4).sum()) ** (1 / 2.4)
            if best is None or k < best[0]:
                q = d / max(k, 1e-6)
                n = np.sign(q) * np.abs(q / r) ** 1.4 / r
                best = (k, c + q, n / np.linalg.norm(n))
        return best[1], best[2]

    # ── leaves: rigid flat voxel plates, each in its own tilted frame ──
    def voxel_dir(self, d):
        d = np.array((d[0], d[1], -d[2]), float)
        return d / np.linalg.norm(d)

    def plate(self, root, along, normal, length, width, shape=LEAF_SHAPE, paint=leaf_paint, cell=0.5):
        """Flat leaf of half-size voxels: root (voxel coords), along = towards the tip, normal = its face.
        length/width in body voxels; the outline steps every two cells, as drawn on the sheets."""
        f = along / np.linalg.norm(along)
        n = normal - f * (normal @ f)
        n /= np.linalg.norm(n)
        w = np.cross(n, f)
        L, W = max(5, round(length / cell)), max(3, round(width / cell))
        cells = {}
        for i in range(L):
            t = (i + 0.5) / L
            step = min(1.0, (i // 2 * 2 + 1) / L)
            half = max(1.0, round(W / 2 * float(np.interp(step, *zip(*shape))))) * cell
            for j in range(W):
                off = (j + 0.5 - W / 2) * cell
                if abs(off) <= half:
                    cells[(i, j)] = paint(t, off, half)
        self.plates.append((root, f, w, n, W, cells, cell, 0.8))

    def blossom(self, at, facing, petal):
        """Five-petal flower as a flat voxel plate on the outermost voxel towards `facing` (u, s, v)."""
        n = self.voxel_dir(facing)
        here = self.pt(*at)
        P = np.stack((self.X, self.Y, self.Z), -1)[self.V]
        rel = P - here
        out = rel @ n
        near = np.linalg.norm(rel - out[:, None] * n, axis=1) < 2.5
        if near.any():
            here = here + n * (out[near].max() + 1.0)
        side = np.cross(n, (0, 0, 1.0))
        if np.linalg.norm(side) < 0.3:
            side = np.array((1.0, 0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(side, n)
        art = ('...DPPP...',
               '...PPPPP..',
               '..DPPPPPD.',
               'DPPDPPPDPP',
               'PPPPYYYPPP',
               'PPPPYYYPPP',
               'PPDDYYYDPP',
               '.DPPPPPPPD',
               '..PPPPPD..',
               '...PPPD...')
        dim = PINK_D if petal == PINK_F else h('ddd2b4')
        cells = {(9 - r, c): {'P': petal, 'D': dim, 'Y': YELLOW}[ch]
                 for r, line in enumerate(art) for c, ch in enumerate(line) if ch != '.'}
        self.blooms.append((here, n, up, cells))

    def surface(self, view, a, b):
        """The coat point shown at (a, b) of a view: 'top' (u, s), 'side' (s, v), 'back' (u, v)."""
        filled = np.argwhere(self.coat)
        cols = {'top': (self.u, self.s), 'side': (self.s, self.v), 'back': (self.u, self.v)}[view]
        ga, gb = cols[0][self.coat], cols[1][self.coat]
        d = np.hypot(ga - a, gb - b)
        near = np.nonzero(d <= max(d.min(), 0.75 * self.p))[0]
        height = {'top': -self.v, 'side': np.abs(self.u - 256), 'back': self.s}[view][self.coat]
        k = tuple(filled[near[height[near].argmax()]])
        return np.array((self.u[k], self.s[k], self.v[k]))

    def leaf(self, view, a, b, length, width, way):
        """A leaf lying on the coat where the blueprint view shows it, its tip lifted a little."""
        for sign in ((-1, 1) if view == 'side' else (1,)):
            at = self.surface(view, a, b)
            if view == 'side':
                at[0] = 256 + sign * abs(at[0] - 256)
            if any(np.linalg.norm(at - other) < 0.55 * length for other in self.anchors):
                continue                                                # no two leaves on one spot
            self.anchors.append(at.copy())
            n = self.voxel_dir(self.on_coat(*at)[1] * (1, 1, 1))
            f = np.array((0.0, 1.0, -0.55))          # one direction for the whole coat (voxel coords)
            f -= n * (f @ n)
            if np.linalg.norm(f) < 0.35:             # the rear end: straight down
                f = np.array((0.0, 0.0, -1.0))
                f -= n * (f @ n)
            f /= np.linalg.norm(f)
            lift = 0.9 + 0.2 * (len(self.plates) % 3)               # neighbours never lie in one plane
            self.lay(at, f, n, length * 1.24, width * 1.08, lift - 0.35)

    def lay(self, at, f, n, length, width, lift):
        root = self.pt(*at) - f * (length / self.p / 2) + n * lift
        self.plate(root, f + n * 0.13, n, length / self.p, width / self.p)

    def fill(self, length, width, reach=0.44):
        """Under-leaves wherever the coat would still show bare: same direction, lying a little deeper."""
        open_ = np.zeros(self.V.shape, bool)
        for axis in range(3):
            for step in (1, -1):
                open_ |= ~np.roll(self.V, step, axis)
        P = np.argwhere(self.coat & self.V & open_)
        for k in sorted(map(tuple, P), key=lambda k: (-k[2], k[1], abs(k[0] - self.V.shape[0] / 2 + 0.5), k[0])):
            at = np.array((self.u[k], self.s[k], self.v[k]))
            if any(np.linalg.norm(at - other) < reach * length for other in self.anchors):
                continue
            out = self.on_coat(*at)[1]
            if out[2] > 0.45:                                       # the underside stays open
                continue
            self.anchors.append(at.copy())
            n = self.voxel_dir(out)
            f = np.array((0.0, 1.0, -0.55))
            f -= n * (f @ n)
            if np.linalg.norm(f) < 0.35:
                f = np.array((0.0, 0.0, -1.0))
                f -= n * (f @ n)
            self.lay(at, f / np.linalg.norm(f), n, length, width, 0.3)

    def shingle(self, length, width, start, crest):
        """The back's foliage as on a real hedgehog: offset rows laid like roof tiles, every leaf flowing from
        the head to the tail along the body's curve. Rows before `crest` (blueprint s) stand up as a mane."""
        coat = self.coat & self.V
        field = self.V.astype(np.float32)
        for _ in range(3):                                          # smoothed body -> surface normals
            for axis in range(3):
                field = (np.roll(field, 1, axis) + field + np.roll(field, -1, axis)) / 3
        grad = np.stack(np.gradient(field), -1)
        origin = np.array((self.X[0, 0, 0] - 0.5, self.Y[0, 0, 0] - 0.5, 0))
        filled = np.argwhere(coat) + origin + 0.5
        L, W = length / self.p, width / self.p
        first, last = start / self.p - self.nose / self.p, filled[:, 1].max()

        def cast(at, d):
            """Outermost coat voxel along a ray: (point, normal) or None."""
            found = None
            for step in np.arange(0.0, 90.0, 0.4):
                k = tuple(np.floor(at + d * step - origin).astype(int))
                if not all(0 <= k[i] < coat.shape[i] for i in range(3)):
                    break
                if coat[k]:
                    found = k
            if found is None:
                return None
            n = -grad[found]
            if np.linalg.norm(n) < 1e-4:
                n = d
            return np.array(found) + origin + 0.5, n / np.linalg.norm(n)

        def axis_at(y):
            slab = filled[np.abs(filled[:, 1] - y) <= 1.5]
            return np.array((0.0, y, slab[:, 2].mean())) if len(slab) else None

        def tile(hit, grow=1.0, lift=1.5):
            at, n = hit
            flow = np.array((0.0, 1.0, -0.45))
            flow -= n * (flow @ n)
            if np.linalg.norm(flow) < 0.25:
                flow = np.array((0.0, 0.0, -1.0))
                flow -= n * (flow @ n)
            flow /= np.linalg.norm(flow)
            long = L * grow
            root = at - flow * (L * 0.5) + n * (0.9 + 0.55 * odd[0])                  # root low, tip raised: tiles, no crossing
            self.plate(root, flow + n * (lift / long), n, long, W)

        odd = [0]                              # neighbours in a row lie on two levels

        def ring(at, radius, offset, make):
            count = max(3, int(radius * math.radians(260) / (W * 0.9)))
            gap = math.radians(260) / count
            for j in range(-(count // 2 + 1), count // 2 + 2):
                phi = (j + offset) * gap
                if abs(phi) <= math.radians(132):
                    odd[0] = j % 2
                    make(math.sin(phi), math.cos(phi))

        step, row, y = L * 0.5, 0, first
        while y <= last - L * 0.45:
            at = axis_at(y)
            if at is not None:
                top = cast(at, np.array((0.0, 0.0, 1.0)))
                radius = (top[0][2] - at[2]) if top else 6.0
                mane = (self.nose + y * self.p) < crest

                def make(sx, cz, at=at, mane=mane):
                    hit = cast(at, np.array((sx, 0.0, cz)))
                    if hit:
                        high = mane and cz > 0.55
                        tile(hit, 1.5 if high else 1.0, 8.0 if high else 1.5)

                ring(at, max(radius, 5.0), 0.5 * (row % 2), make)
            y += step
            row += 1
        # the rounded rear end: rings closing round the body axis
        rump = max(c[1] + r[1] for c, r in self.domes) / self.p - self.nose / self.p      # not the tail tip
        at = axis_at(rump - L)
        if at is not None:
            for k, tilt in enumerate((66, 48, 31, 15, 0)):
                c, s_ = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))

                def make(sx, cz, c=c, s_=s_):
                    hit = cast(at, np.array((sx * s_, c, cz * s_)))
                    if hit:
                        tile(hit)

                ring(at, L * 1.1 * s_ + 1.0, 0.5 * (k % 2), make)

    def blade(self, a, b, width=17, tone=SPIKE, thick=0.62):
        """Narrow leaf standing out of the coat from a to b (both (u, s, v)); its root is pulled into the body."""
        A, B = np.array(a, float), np.array(b, float)
        k = tuple(int(round(c)) for c in (self.pt(*A) - (self.X[0, 0, 0], self.Y[0, 0, 0], self.Z[0, 0, 0])))
        if not all(0 <= k[i] < self.V.shape[i] for i in range(3)) or not self.V[k]:
            c, n = self.on_coat(*A)
            A = c - n * 1.5 * self.p
        root, tip = self.pt(*A), self.pt(*B)
        along = tip - root
        up = np.array((0, 0, 1.0))
        if abs(along[2]) / np.linalg.norm(along) > 0.85:
            up = np.array((0, -1.0, 0))
        self.plate(root, along, up, np.linalg.norm(along), width * 1.85 / self.p)

    def berry(self, u, s, v, r=19.5):
        """Rounded red cube with a short neck into the coat."""
        c, n = self.on_coat(u, s, v)
        at = c + n * r * 0.55
        self.rod(tuple(c - n * 14), tuple(at), self.p, self.p, TWIG)
        m = sum(np.abs((g - at[i]) / r) ** 3.2 for i, g in enumerate((self.u, self.s, self.v))) <= 1.05
        self.add(m, BERRY)
        self.berries.append((self.pt(*at), r / self.p))
        self.paint(m & (self.v > at[2] + r * 0.55), BERRY_D)

    def branch(self, pts, thin_from=0.7):
        """A clean branch through voxel-coordinate points: one voxel thick, the last part half a voxel."""
        pts = [np.asarray(q, float) for q in pts]
        lengths = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
        total, done, last = sum(lengths), 0.0, None
        for a, b, length in zip(pts, pts[1:], lengths):
            steps = max(2, int(length * 8))
            for i in range(steps + 1):
                q = a + (b - a) * i / steps
                for centre, radius in self.berries:          # round the berry, never through it
                    off = q - centre
                    dist = np.linalg.norm(off)
                    if 1e-3 < dist < radius + 0.8:
                        q = centre + off / dist * (radius + 0.8)
                thick = 2 if (done + length * i / steps) / total < thin_from else 1
                cell = [int(math.floor(c * 2 - (thick - 1) * 0.5)) for c in q]
                walk = [cell]
                if last is not None:                        # step one axis at a time: no corner-only joints
                    walk, at = [], list(last)
                    for axis in range(3):
                        while at[axis] != cell[axis]:
                            at[axis] += 1 if cell[axis] > at[axis] else -1
                            walk.append(list(at))
                for x, y, z in walk:
                    for dx in range(thick):
                        for dy in range(thick):
                            for dz in range(thick):
                                self.sticks.add((x + dx, y + dy, z + dz))
                last = cell
            done += length

    def twig(self, pts, stand=2.4):
        """A forked branch lying over the leaves along side-view points (s, v), on both flanks."""
        for sign in (-1, 1):
            way, out = [], []
            for k, (s, v) in enumerate(pts):
                c, n = self.on_coat(256 + sign * 90, s, v)
                n = self.voxel_dir(n)
                lift = 0.4 if k == 0 else stand + (0.8 if k == len(pts) - 1 else 0.0)
                way.append(self.pt(*c) + n * lift)
                out.append(n)
            self.branch(way, 0.72)
            for k in range(1, len(way) - 1):                 # short side shoots, up and down in turn
                along = way[k + 1] - way[k - 1]
                along /= np.linalg.norm(along)
                side = np.cross(out[k], along)
                side *= 1 if (side[2] >= 0) == (k % 2 == 1) else -1
                knee = way[k] + along * 1.2 + side * 1.6 + out[k] * 0.5
                self.branch((way[k], knee, knee + along * 0.4 + side * 1.4 + out[k] * 0.3), 0.55)

    # ── paws ──
    def toes(self, u, front, count, wide, tall, claw=None):
        """Separate pale toes (`wide` voxels, 1 gap); `claw` adds a stepped voxel claw to each, as on the sheet."""
        ix = int(round(self.pt(u, 0, 0)[0] - self.X[0, 0, 0] + 0.5))
        iy = int(round(self.pt(0, front, 0)[1] - self.Y[0, 0, 0] + 0.5))
        width = count * wide + count - 1
        x0 = ix - width // 2
        self.V[x0 - 1:x0 + width + 1, iy - 4:iy, 0:tall + 1] = False
        for k in range(count):
            x = x0 + k * (wide + 1)
            sel = np.zeros(self.V.shape, bool)
            sel[x:x + wide, iy - 2:iy + 2, 0:tall] = True
            self.add(sel, TOE)
            if claw is not None:
                for y, z0 in ((iy - 3, 1), (iy - 4, 0)):
                    nail = np.zeros(self.V.shape, bool)
                    nail[x:x + wide - 1, y, z0:z0 + 2] = True
                    self.add(nail, claw)

    # ── face ──
    def eye_pair(self, u, v, rows, near=0, limit=640):
        """The eye family of the line (kindlet's bitmaps) on the front-most face voxels."""
        self.eyes(self.front_skin(1) & (self.s < limit) & (self.s >= near), u, v, rows)

    def box(self, u0, v0, u1, v1):
        return (self.u >= u0) & (self.u < u1) & (self.v >= v0) & (self.v < v1)

    def dots(self, boxes, colour, limit, mirror=True, near=0):
        """Pixel features on the front-most voxels (front-view rectangles), no deeper than s = limit."""
        skin = self.front_skin(1) & (self.s < limit) & (self.s >= near)     # near: keeps the muzzle clean
        for b in boxes:
            m = self.box(*b)
            if mirror:
                m = m | m[::-1]
            self.paint(skin & m, colour)

    def relief_form(self, outline, front, back, colour):
        """A rounded face part: `outline` = (v, half width) from the front view, `front(du, v)` = how far forward
        (s) the surface reaches there, as read off the side and top views."""
        du = np.abs(self.u - 256)
        v, hw = zip(*outline)
        m = (self.v >= v[0]) & (self.v <= v[-1]) & (du <= np.interp(self.v, v, hw))
        depth = front(du, self.v)
        m &= (self.s >= depth) & (self.s <= back)
        self.add(m, colour)
        return m

    def clear_before(self, front, v0, v1, hw, back):
        """Nothing (hood, skull) may stick out in front of the face."""
        du = np.abs(self.u - 256)
        self.V[(self.v >= v0) & (self.v <= v1) & (du <= hw) & (self.s < np.minimum(front(du, self.v), back))] = False

    def ear(self, u, v, r, s0, s1):
        """Thick cupped ear: a raised rim standing forward round a deep brown hollow."""
        for sign in (-1, 1):
            cu = 256 + sign * (256 - u)
            d = np.hypot(self.u - cu, self.v - v)
            disc = (d <= r) & (np.abs(self.u - cu) + np.abs(self.v - v) <= r * 1.32)
            back = disc & (self.s >= s0 + self.p) & (self.s <= s1)
            self.add(back, TAN)
            rim = disc & (d > r * 0.6) & (self.s >= s0 - self.p) & (self.s <= s0 + self.p) & (self.v < v + r * 0.6)
            self.add(rim, FACE)
            self.paint(back & (d <= r * 0.68), EAR_IN)


# leaf positions as they appear in the zoomed (3x) quarter views
def top_leaf(x, y, nose_line):
    """Zoomed top view -> (u, s)."""
    return x / 3, nose_line - y / 3


def side_px(x, y):
    """Zoomed side view -> (s, v)."""
    return 512 + x / 3, y / 3


# ─────────────────────────── stage 1 ───────────────────────────
EYE_S1 = ('.KKKK.', 'KWKKKK', 'KKKKKK', 'KKKKKK', 'KKKKKK', 'KAAAAK', '.KKKK.')   # same build, big and round


def stage1():
    m = Hog(pitch=8.4, front_cx=256, ground=489, nose=550)
    for sign in (-1, 1):
        u = 256 + sign * 63
        for s, hind in ((668, False), (858, True)):
            m.chain(u, [(s + 8, 395, 34), (s, 440, 29), (s - 6, 472, 27)], TAN)
            paw = m.ell(u, s - 14, 476, 30, 36, 14, 3.6) & (m.v <= 489)
            m.add(paw, TAN)
            m.toes(u, s - 44, 3, 2, 2)
        pad = m.ell(256 + sign * 82, 680, 405, 24, 34, 40, 2.6)        # shoulder
        m.add(pad, TAN)
    m.mark('legs')
    body = m.ell(256, 750, 370, 100, 135, 76, 2.8)
    chest = m.ell(256, 668, 368, 92, 56, 70, 2.8)
    m.add(body | chest, TAN)
    for du, v, ru, rv, tone in ((0, 366, 73, 49, CHEST), (0, 358, 40, 30, FACE)):   # heart-shaped breast fur
        ring = (body | chest) & (m.s < 700) & (((m.u - 256 - du) / ru) ** 2 + ((m.v - v) / rv) ** 2 <= 1)
        front = m.front_skin(1) & ring
        m.raise_(front)
        m.paint(np.roll(front, -1, 1) | front, tone)
    m.mark('body')

    m.dome(778, 258, 128, 145, 150, [(600, 280), (670, 325), (740, 392), (820, 412), (960, 418)])
    m.shingle(64, 48, 668, 0)
    # leaves fanning out beside the face, as the front view shows them
    for a, b, w in (((128, 190), (70, 178), 20), ((132, 215), (80, 208), 34), ((136, 250), (84, 292), 44),
                    ((140, 280), (68, 305), 40), ((150, 305), (86, 372), 46), ((150, 345), (112, 395), 38)):
        for sign in (-1, 1):
            m.blade((256 + sign * (256 - a[0]), 700, a[1]), (256 + sign * (256 - b[0]), 690, b[1]), w, LEAF, 0.9)
    for du, s, v in ((118, 790, 168), (148, 735, 262), (140, 846, 300), (78, 925, 255), (150, 815, 228)):
        for sign in (-1, 1):
            m.berry(256 + sign * du, s, v)
    m.mark('tail')

    # head
    head = m.ell(256, 660, 240, 120, 72, 100, 2.6)
    m.add(head, HOOD)
    def skin_depth(du, v):
        deep = (586 + 52 * (du / 120) ** 6 + np.maximum(0, 180 - v) * 0.75 + np.maximum(0, v - 278) * 1.0
                - 7 * ((((du - 82) / 36) ** 2 + ((v - 268) / 20) ** 2) <= 1))
        return np.where((v >= 182) & (v < 256) & (du < 100), 590.0, deep)

    def muzzle_depth(du, v):
        return 556 + 12 * (du / 42) ** 4 + 14 * (np.abs(v - 264) / 34) ** 3

    m.clear_before(skin_depth, 100, 322, 124, 640)
    face = m.relief_form([(138, 62), (152, 94), (168, 110), (188, 119), (258, 119), (280, 112), (296, 97),
                          (308, 78), (318, 52)], skin_depth, 668, FACE)
    m.paint(face & (m.v < 160 + np.clip(30 - np.abs(m.u - 256), 0, 30) * 0.6), HOOD)
    m.paint(face & (m.v > 298), TAN)
    for sign in (-1, 1):                                             # cheek puffs standing out sideways
        m.add(m.ell(256 + sign * 110, 642, 262, 17, 34, 28, 3.0), FACE)
    muzzle = m.relief_form([(236, 26), (244, 40), (284, 42), (298, 28)], muzzle_depth, 600, FACE)
    m.add(m.box(235, 240, 271, 250) & (m.s >= 548) & (m.s < 566), NOSE)
    m.eye_pair(193, 224, EYE_S1, limit=628)
    m.dots([(235, 240, 271, 250), (246, 250, 263, 258)], NOSE, 575)
    m.dots([(222, 266, 231, 275), (231, 274, 250, 283), (250, 266, 257, 275)], EYE_RIM, 575)
    m.ear(146, 138, 38, 660, 690)
    for a, b, w in (((250, 640, 105), (182, 630, 84), 40), ((250, 640, 112), (215, 668, 76), 40),
                    ((256, 620, 112), (256, 668, 80), 46)):
        for sign in (-1, 1):
            m.blade((256 + sign * (256 - a[0]), a[1], a[2]), (256 + sign * (256 - b[0]), b[1], b[2]), w, LEAF, 1.0)
    tuft = m.both(lambda: m.poly([(233, 100), (256, 88), (258, 185), (248, 172), (233, 150)]))
    m.add(tuft & (m.s >= 582) & (m.s < 600), LEAF)
    m.paint(tuft & (m.s < 600) & (np.abs(m.u - 256) < 5) & (m.v > 105), VEIN)
    # the sprout on top: stem and two leaves
    stem = (np.abs(m.u - 256) < 9) & (np.abs(m.s - 676) < 8.4) & (m.v > 66) & (m.v < 135)
    m.add(stem, VEIN)
    sprout = m.both(lambda: m.poly([(191, 46), (222, 46), (240, 62), (256, 74), (256, 92), (228, 88), (206, 70)]))
    sprout &= np.abs(m.s - 676) < 8.4
    m.add(sprout, LEAF)
    m.paint(sprout & (m.v > 72), VEIN)
    m.mark('head')
    return m


# ─────────────────────────── stage 2 ───────────────────────────
def stage2():
    m = Hog(pitch=6.0, front_cx=256, ground=493, nose=537)
    for sign in (-1, 1):
        u = 256 + sign * 62
        fore = m.chain(u, [(698, 300, 26), (699, 350, 19), (692, 400, 15), (680, 455, 14), (672, 478, 14)], TAN)
        m.add(m.ell(256 + sign * 60, 698, 300, 24, 30, 42, 2.6), TAN)                      # shoulder
        m.add(m.ell(256 + sign * 56, 884, 328, 26, 40, 46, 2.4), TAN)                      # thigh
        m.chain(u, [(878, 335, 30), (900, 385, 20), (938, 420, 15), (934, 452, 12), (916, 478, 13)], TAN)
        for s in (668, 915):                                                                # paws
            paw = m.ell(u, s, 483, 23, 29, 13, 3.6) & (m.v <= 493)
            m.add(paw, TAN)
            m.toes(u, s - 26, 3, 2, 2)
        # thorny vine wound round each front leg
        grown = fore.copy()
        for axis in (0, 1):
            grown |= np.roll(fore, 1, axis) | np.roll(fore, -1, axis)
        axis_s = np.interp(m.v, (300, 350, 400, 455, 478), (698, 699, 692, 680, 672))
        turn = np.arctan2(m.s - axis_s, (m.u - u) * sign) / (2 * math.pi)
        coil = grown & ~fore & (m.v > 372) & (m.v < 452) & (((m.v / 31 + turn) % 1) < 0.27)
        m.add(coil, TWIG)
        for du, s, v in ((24, 690, 378), (-22, 676, 396), (20, 668, 420), (-20, 694, 438), (14, 700, 448),
                         (-6, 660, 405), (8, 712, 410)):
            out = 1 if du >= 0 else -1
            mid = (u + sign * du * 0.6, s, v)
            m.rod(mid, (u + sign * (du + out * 5), s, v - 7), 6, 4, LEAF)
    m.mark('legs')
    body = m.ell(256, 790, 290, 72, 130, 56, 2.6)
    belly = m.ell(256, 728, 300, 76, 70, 52, 2.6)
    chest = m.ell(256, 682, 278, 84, 58, 70, 2.5)
    neck = m.seg(m.pt(256, 690, 262), m.pt(256, 648, 190), 46 / m.p, 40 / m.p)[0]
    hips = m.ell(256, 878, 305, 66, 54, 52, 2.4)
    torso = body | belly | chest | neck | hips
    m.add(torso, TAN)
    for v, ru, rv, tone in ((268, 70, 74, BREAST), (264, 56, 58, TAN), (260, 45, 46, BREAST),
                            (252, 32, 34, TAN), (246, 22, 24, BREAST)):                 # layered breast fur
        ring = torso & (m.s < 720) & (((m.u - 256) / ru) ** 2 + ((m.v - v) / rv) ** 2 <= 1)
        m.paint(ring & (m.s < 690), tone)
    m.mark('body')

    m.dome(748, 188, 92, 108, 98, [(600, 180), (660, 215), (700, 252), (760, 288), (830, 305), (980, 330)])
    m.dome(868, 222, 96, 108, 98, [(700, 260), (760, 290), (830, 305), (900, 315), (980, 345)])
    m.shingle(60, 42, 668, 700)
    m.twig([(700, 172), (725, 188), (742, 224), (766, 240), (790, 246), (806, 264)])
    m.twig([(770, 172), (780, 200), (796, 220)])
    m.twig([(765, 172), (800, 156), (818, 140), (826, 112)])
    m.twig([(833, 224), (862, 218), (874, 196)])
    m.twig([(955, 268), (978, 300), (992, 308)], 1.8)
    for a, b, w in (((182, 150), (142, 140), 34), ((178, 175), (138, 176), 14), ((180, 190), (143, 205), 34),
                    ((188, 215), (148, 245), 36), ((190, 235), (150, 285), 34), ((195, 250), (166, 308), 30)):
        for sign in (-1, 1):
            m.blade((256 + sign * (256 - a[0]), 690, a[1]), (256 + sign * (256 - b[0]), 700, b[1]), w, LEAF, 0.9)
    for du, s, v in ((104, 782, 142), (108, 752, 203), (104, 866, 255), (70, 940, 215)):
        for sign in (-1, 1):
            m.berry(256 + sign * du, s, v, 17.5)
    m.berry(292, 797, 70, 17.5)
    m.berry(318, 904, 90, 17.5)
    for a, b in (((300, 830, 140), (318, 850, 70)), ((214, 872, 160), (196, 900, 92))):
        m.branch((m.pt(*a), m.pt(*b)), 0.6)
    m.mark('tail')

    # head
    head = m.ell(256, 632, 166, 78, 56, 66, 2.6)
    m.add(head, HOOD)
    def skin_depth(du, v):
        deep = 589 + 40 * (du / 80) ** 5 + np.maximum(0, 132 - v) * 0.7 + np.maximum(0, v - 202) * 1.1
        deep = deep - 7 * ((v >= 126) & (v < 143) & (du > 12) & (du < 68))        # brow ridge
        deep = deep + 3 * ((v >= 143) & (v < 172) & (du > 18) & (du < 64))        # eyes sit back under it
        deep = deep - 7 * ((((du - 60) / 24) ** 2 + ((v - 196) / 15) ** 2) <= 1)  # cheek puffs
        return np.where((v >= 141) & (v < 173) & (du > 16) & (du < 64), 593.0, deep)

    def muzzle_depth(du, v):
        ridge = np.interp(v, (146, 156, 164, 171, 199, 207, 216), (590, 579, 563, 545, 546, 558, 578))
        return ridge + 9 * (du / 38) ** 4

    m.clear_before(skin_depth, 90, 232, 86, 640)
    face = m.relief_form([(106, 38), (118, 62), (134, 75), (168, 80), (196, 80), (210, 68), (221, 50),
                          (230, 28)], skin_depth, 648, FACE)
    m.paint(face & (m.v < 116 + np.clip(26 - np.abs(m.u - 256), 0, 26) * 0.7), HOOD)
    m.paint(face & (m.v > 212), TAN)
    muzzle = m.relief_form([(146, 11), (160, 17), (170, 31), (180, 37), (200, 37), (216, 24)],
                           muzzle_depth, 604, FACE)
    m.add((np.abs(m.u - 256) < 14) & (m.v >= 170) & (m.v < 188) & (m.s >= 538) & (m.s < 552), NOSE)
    mouth = 208 - 13 * (np.abs(m.u - 256) / 36) ** 2                  # smile running round the muzzle
    m.paint(muzzle & (np.abs(m.v - mouth) < 3.4) & (m.s < 582), EYE_RIM)
    m.dots([(196, 134, 214, 141), (214, 141, 232, 148)], TAN_D, 616)                     # brow
    m.eye_pair(214, 155, K.EYE_S2, limit=616)
    m.ear(180, 101, 31, 638, 662)
    for du, a, b, w in ((0, (640, 110), (610, 40), 30), (26, (642, 110), (652, 46), 28), (50, (645, 108), (668, 58), 24),
                        (16, (620, 108), (590, 58), 26), (40, (622, 110), (622, 52), 24), (0, (662, 108), (690, 44), 30)):
        for sign in ((-1, 1) if du else (1,)):
            m.blade((256 + sign * du * 0.7, a[0], a[1]), (256 + sign * du, b[0], b[1]), w, LEAF, 1.0)
    tuft = m.both(lambda: m.poly([(236, 92), (256, 80), (258, 133), (248, 124), (234, 108)]))
    m.add(tuft & (m.s >= 582) & (m.s < 598), LEAF)
    m.paint(tuft & (m.s < 598) & (np.abs(m.u - 256) < 4) & (m.v > 90), VEIN)
    m.mark('head')
    return m


# ─────────────────────────── stage 3 ───────────────────────────
BARK, BARK_D, BARK_L = h('835535'), h('5e3a21'), h('a47143')
THORN, THORN_L = h('a8825a'), h('cbab80')
VINE, SPRIG = h('a0703f'), h('8fbc4e')
IRIS = h('8a4a22')
PINK_F, PINK_D, WHITE_F, YELLOW = h('e2666e'), h('b9444f'), h('f4eeda'), h('ecb83a')


EYE_S3 = ('KKKK..', 'KWKKKK', 'KAAAKK', '..KKK.')       # same build, narrower and sterner


def stage3():
    m = Hog(pitch=5.8, front_cx=256, ground=487, nose=526)
    for sign in (-1, 1):
        u = 256 + sign * 98                                          # massive fore legs
        arm = m.chain(u, [(690, 268, 40), (706, 318, 34), (686, 385, 30), (668, 438, 28), (655, 466, 28)], TAN)
        m.add(m.ell(256 + sign * 90, 692, 302, 34, 46, 60, 2.0), TAN)
        hu = 256 + sign * 84                                         # hind legs
        m.add(m.ell(256 + sign * 74, 852, 340, 38, 54, 66, 2.4), TAN)
        m.chain(hu, [(844, 345, 42), (868, 392, 33), (900, 434, 23), (886, 466, 22)], TAN)
        for cu, cs in ((u, 652), (hu, 872)):                         # paws with four toes and claws
            paw = m.ell(cu, cs, 471, 44, 44, 20, 3.4) & (m.v <= 487)
            m.add(paw, TAN)
            m.toes(cu, cs - 46, 4, 3, 4, CLAW)
        # bark gauntlet round the fore arm, standing open towards the inside
        guard = np.zeros(m.V.shape, bool)
        for a, b, ra, rb in (((u + sign * 8, 692, 350), (u + sign * 8, 668, 400), 37, 41),
                             ((u + sign * 8, 668, 400), (u + sign * 6, 660, 440), 41, 37)):
            guard |= m.seg(m.pt(*a), m.pt(*b), ra / m.p, rb / m.p)[0]
        guard &= (m.v >= 346) & (m.v <= 444) & (((m.u - u) * sign > 2) | (m.s < 660))
        m.add(guard, BARK)
        strip = (np.floor((m.u * sign + m.s * 0.55) / 12) % 3 == 0)
        m.paint(guard & strip, BARK_D)
        m.paint(guard & (m.v < 358), BARK_L)
        # vines crossing the gauntlet
        grown = guard.copy()
        for axis in (0, 1):
            grown |= np.roll(guard, 1, axis) | np.roll(guard, -1, axis)
        rel = (m.u - u) * sign + (m.s - 670)
        cross = (np.abs(m.v - 394 - rel * 0.6) < 3.4) | (np.abs(m.v - 404 + rel * 0.6) < 3.4)
        vine = grown & ~guard & cross
        m.add(vine, VINE)
        spots = []
        for k in np.argwhere(vine):
            k = tuple(k)
            if all(sum((a - b) ** 2 for a, b in zip(k, other)) >= 14 for other in spots):
                spots.append(k)
        for i, (x, y, z) in enumerate(spots):                        # one or two voxels of leaf per spot
            m.V[x, y, z + 1], m.C[x, y, z + 1] = True, SPRIG
            if i % 2:
                m.V[x, y - 1, z + 1], m.C[x, y - 1, z + 1] = True, SPRIG
    m.mark('legs')
    body = m.ell(256, 792, 296, 80, 118, 62, 2.6)
    chest = m.ell(256, 692, 300, 86, 62, 78, 2.8)
    neck = m.seg(m.pt(256, 700, 270), m.pt(256, 648, 215), 52 / m.p, 46 / m.p)[0]
    hips = m.ell(256, 862, 304, 74, 56, 62, 2.4)
    torso = body | chest | neck | hips
    m.add(torso, TAN)
    profile = np.interp(m.v, (205, 240, 268, 295, 318, 338, 356, 380), (690, 668, 648, 632, 634, 648, 672, 706))
    m.V[torso & (m.G == 0) & (m.s < profile + 24 * (np.abs(m.u - 256) / 84) ** 2)] = False
    torso &= m.V
    # two bark breast plates with a seam between them
    du = np.abs(m.u - 256)
    top = 268 + np.clip(46 - du, 0, 46) * 0.66                               # dips under the chin
    plate = torso & (m.s < 724) & (m.v >= top) & (((du / 76) ** 2.6 + (np.abs(m.v - 320) / 52) ** 2.6) <= 1)
    front = m.front_skin(2) & plate
    pec = front & (du > 7) & (((du - 40) / 34) ** 2 + ((m.v - 316) / 34) ** 2 <= 1)
    m.raise_(front, 1)
    m.raise_(np.roll(pec, -1, 1) & m.V, 1)
    shell = front | np.roll(front, -1, 1) | np.roll(front, 1, 1)
    m.paint(shell, BARK_D)
    m.paint(np.roll(pec, -2, 1) | np.roll(pec, -1, 1) | pec, h('6e442a'))
    m.paint(shell & (du > 10) & (du < 62) & (m.v < top + 9), BARK_L)
    m.paint(shell & (du <= 6), h('3f2615'))
    m.paint(shell & (m.v > 346) & (np.abs(m.v - 357) < 3), h('3f2615'))
    for v, hw, fwd in ((246, 46, 640), (256, 38, 638), (266, 28, 636), (276, 16, 634)):   # neck fur in steps
        tier = (np.abs(m.u - 256) <= hw) & (np.abs(m.v - v) <= 6) & (m.s >= fwd) & (m.s < 690)
        m.add(tier, FACE if (v // 10) % 2 else TAN)
    m.paint(body & (m.v > 262) & (m.v < 336) & (m.s > 724) & (m.s < 790) & (du > 40), BARK_D)
    m.mark('body')

    m.dome(722, 180, 88, 98, 80, [(600, 190), (660, 215), (700, 255), (780, 290), (990, 340)])
    m.dome(804, 224, 112, 100, 88, [(700, 255), (760, 285), (840, 300), (900, 335), (990, 360)])
    m.dome(866, 276, 80, 74, 62, [(780, 300), (860, 310), (920, 345), (990, 370)])
    tail = m.chain(256, [(930, 300, 46), (966, 350, 32), (996, 372, 18)], COAT)
    m.coat |= tail
    m.shingle(70, 46, 660, 705)
    for a, b, du in (((1150, 900), (1335, 945), 30), ((1160, 960), (1520, 1062), 6), ((1180, 1000), (1470, 1170), 20),
                     ((1185, 1050), (1385, 1160), 36), ((1220, 950), (1505, 1130), 0), ((1250, 1000), (1440, 1010), 16),
                     ((1150, 990), (1300, 1110), 46), ((1300, 1040), (1500, 1070), 14)):
        for sign in ((-1, 1) if du else (1,)):
            sa, va = side_px(*a)
            sb, vb = side_px(*b)
            m.blade((256 + sign * du * 0.6, sa, va), (256 + sign * du, sb, vb), 15)
    for i, (s0, v0) in enumerate(((904, 300), (922, 316), (938, 330), (952, 340), (966, 350), (980, 362))):
        for du, rise in ((-30, -6), (-12, 14), (10, -16), (28, 8), (0, 30)):
            m.blade((256 + du * 0.5, s0, v0), (256 + du * (1.1 - i * 0.1), s0 + 46, v0 + 20 + rise), 12)
    for du in (-22, 0, 22):                                           # tuft under the belly
        m.blade((256 + du * 0.5, 858, 345), (256 + du, 866, 396), 22, LEAF)
    for a, b, w in (((182, 165), (125, 152), 34), ((180, 195), (128, 198), 32), ((184, 225), (140, 250), 34),
                    ((190, 150), (150, 112), 30)):
        for sign in (-1, 1):
            m.blade((256 + sign * (256 - a[0]), 686, a[1]), (256 + sign * (256 - b[0]), 700, b[1]), w, LEAF)

    # shoulder guards: three bark lames with thorns and a trailing shoot
    for sign in (-1, 1):
        cu = 256 + sign * 112
        def cap(a, b):                                    # along (down and out), across (out and up) -> du, v
            return 108 + 0.52 * a + 0.85 * b, 248 + 0.85 * a - 0.52 * b

        du, dv = (m.u - 256) * sign - 108, m.v - 248
        along, across = 0.52 * du + 0.85 * dv, 0.85 * du - 0.52 * dv
        form = np.abs(along / 62) ** 2.1 + np.abs(across / 36) ** 2.1 + np.abs((m.s - 694) / 52) ** 2.1
        for lo, hi in ((-70, -18), (-18, 22), (22, 70)):   # each lame's lower rim stands proud
            lame = (along >= lo) & (along < hi) & (form <= np.where(along > hi - 11, 1.13, 1.0)) & (m.s < 746)
            m.add(lame, BARK)
            m.paint(lame & (along > hi - 11), BARK_L)
            m.paint(lame & (along < lo + 9) & (lo > -60), BARK_D)
            m.paint(lame & (np.abs(m.s - 694) < 4) & (along <= hi - 11), BARK_D)
        for a, s0 in ((-26, 668), (8, 690), (40, 676)):    # three short thorns curving up
            (d0, v0), (d1, v1), (d2, v2) = cap(a, 30), cap(a, 52), cap(a - 12, 66)
            m.rod((256 + sign * d0, s0, v0), (256 + sign * d1, s0, v1), 9, 6, THORN)
            m.rod((256 + sign * d1, s0, v1), (256 + sign * d2, s0, v2), 5.5, 3.2, THORN_L)

        for du, v in ((26, 222), (34, 250)):
            for s in (650, 700):
                m.rod((cu + sign * du, s + du, v), (cu + sign * (du + 8), s + du + 6, v + 8), 7, 4, LEAF)
    for du, s, v, straw in ((88, 785, 150, False), (114, 760, 208, True), (110, 840, 256, True),
                            (90, 900, 224, False)):
        for sign in (-1, 1):
            m.berry(256 + sign * du, s, v, 18.5)
            if straw:                                                 # tapering lower half
                c, n = m.on_coat(256 + sign * du, s, v)
                at = c + n * 14
                m.berry(at[0], at[1], at[2] + 19, 12.5)
    m.twig([(762, 182), (800, 196), (838, 222)], 2.6)
    for sign in (-1, 1):
        for base, knee, tip, fork in (((52, 668, 140), (80, 658, 96), (84, 660, 68), (108, 652, 90)),
                                      ((80, 756, 180), (116, 764, 142), (128, 776, 112), (142, 756, 144)),
                                      ((56, 838, 176), (86, 862, 132), (90, 890, 108), (112, 850, 128)),
                                      ((66, 906, 262), (104, 932, 238), (124, 962, 232), (112, 918, 212))):
            B, K_, T, F = [(256 + sign * q[0], q[1], q[2]) for q in (base, knee, tip, fork)]
            root = m.pt(*m.on_coat(*B)[0])
            m.branch((root, m.pt(*K_), m.pt(*T)), 0.75)
            m.branch((m.pt(*K_), m.pt(*F)), 0.45)
    m.mark('tail')

    # head
    head = m.ell(256, 656, 168, 80, 60, 66, 2.6)
    m.add(head, HOOD)

    def skin_depth(du, v):
        deep = 590 + 46 * (du / 82) ** 5 + np.maximum(0, 150 - v) * 0.7 + np.maximum(0, v - 228) * 0.9
        deep = deep - 5 * ((v >= 148) & (v < 162) & (du > 10) & (du < 66))        # heavy brow
        deep = deep - 7 * ((((du - 62) / 26) ** 2 + ((v - 218) / 18) ** 2) <= 1)
        return np.where((v >= 166) & (v < 194) & (du > 14) & (du < 68), 594.0, deep)

    def muzzle_depth(du, v):
        return np.interp(v, (172, 182, 189, 214, 222, 240), (592, 566, 534, 534, 544, 570)) + 8 * (du / 36) ** 4

    m.clear_before(skin_depth, 100, 250, 88, 646)
    face = m.relief_form([(132, 48), (142, 64), (160, 72), (188, 74), (198, 81), (226, 80), (242, 66),
                          (256, 46), (278, 24)], skin_depth, 650, FACE)
    m.paint(face & (m.v < 140 + np.clip(28 - np.abs(m.u - 256), 0, 28) * 0.5), HOOD)
    m.paint(face & (m.v > 240), TAN)
    muzzle = m.relief_form([(174, 10), (186, 17), (194, 22), (204, 33), (226, 35), (240, 27)], muzzle_depth, 604, FACE)
    m.add((np.abs(m.u - 256) < 17) & (m.v >= 188) & (m.v < 207) & (m.s >= 527) & (m.s < 540), NOSE)
    m.paint(muzzle & (np.abs(m.u - 256) < 4) & (m.v >= 205) & (m.v < 220) & (m.s < 560), EYE_RIM)
    m.paint(muzzle & (np.abs(m.v - 223) < 3.2) & (m.s < 580), EYE_RIM)
    m.dots([(194, 159, 214, 166), (214, 165, 234, 172), (234, 171, 246, 178)], TAN_D, 622)
    m.eye_pair(217, 177, EYE_S3, near=590, limit=622)
    m.ear(182, 123, 28, 632, 656)
    for du, a, b, w in ((0, (650, 130), (628, 45), 32), (30, (652, 132), (664, 54), 30), (58, (655, 130), (684, 66), 26),
                        (18, (628, 126), (598, 62), 28), (46, (634, 130), (628, 58), 26), (0, (676, 120), (712, 46), 30)):
        for sign in ((-1, 1) if du else (1,)):
            m.blade((256 + sign * du * 0.7, a[0], a[1]), (256 + sign * du, b[0], b[1]), w, LEAF)
    tuft = m.both(lambda: m.poly([(234, 112), (256, 98), (258, 154), (246, 144), (232, 128)]))
    m.add(tuft & (m.s >= 584) & (m.s < 600), LEAF)
    m.paint(tuft & (m.s < 600) & (np.abs(m.u - 256) < 4) & (m.v > 108), VEIN)
    # blossoms
    for u, s, v, petal, face_to in ((233, 610, 82, PINK_F, (0, -0.8, -0.6)), (298, 616, 94, WHITE_F, (0.2, -0.8, -0.6)),
                                    (372, 692, 236, WHITE_F, (0.6, -0.7, -0.4)), (140, 692, 236, WHITE_F, (-0.6, -0.7, -0.4)),
                                    (363, 837, 168, WHITE_F, (1, 0, -0.3)), (149, 837, 168, WHITE_F, (-1, 0, -0.3)),
                                    (318, 759, 105, PINK_F, (0.6, 0, -0.8)), (194, 759, 105, PINK_F, (-0.6, 0, -0.8)),
                                    (356, 905, 265, PINK_F, (1, 0.2, -0.2)), (156, 905, 265, PINK_F, (-1, 0.2, -0.2)),
                                    (192, 809, 100, PINK_F, (-0.3, 0, -1)), (320, 811, 100, WHITE_F, (0.3, 0, -1)),
                                    (262, 930, 215, PINK_F, (0, 0.8, -0.6))):
        m.blossom((u, s, v), face_to, petal)
    m.mark('head')
    return m


def stamped(m):
    """The model with the plates written into the grid, for the outline check only."""
    c = copy.copy(m)
    c.V, c.C = m.V.copy(), m.C.copy()
    origin = np.array((m.X[0, 0, 0] - 0.5, m.Y[0, 0, 0] - 0.5, 0))
    for root, f, w, n, W, cells, size, _thick in m.plates:
        for (i, j), tone in cells.items():
            k = np.floor(root + (f * (i + 0.5) + w * (j + 0.5 - W / 2)) * size - origin).astype(int)
            if (k >= 0).all() and (k < c.V.shape).all():
                c.V[tuple(k)] = True
                c.C[tuple(k)] = tone
    return c


_iou, _sheet, _mesh, _drop = K.iou, K.form_sheet, K.mesh, K.drop_floating
K.iou = lambda views, m: _iou(views, stamped(m))
K.form_sheet = lambda stage, views, m: _sheet(stage, views, stamped(m))
CURRENT = []


def in_plate(plate, P, margin=0.0):
    """Which of the points P lie inside a flat plate (voxel coords)."""
    root, f, w, n, W, cells, size, thick = plate
    rel = P - root
    a = np.floor((rel @ f) / size).astype(int)
    b = np.floor((rel @ w) / size + W / 2).astype(int)
    near = np.abs(rel @ n) <= thick / 2 + margin
    return np.array([bool(z) and (i, j) in cells for i, j, z in zip(a, b, near)], bool)


def centres(plate):
    root, f, w, n, W, cells, size, thick = plate
    keys = list(cells)
    ij = np.array(keys, float)
    return keys, root + (np.outer(ij[:, 0] + 0.5, f) + np.outer(ij[:, 1] + 0.5 - W / 2, w)) * size


def in_body(m, P):
    k = np.floor(P - (m.X[0, 0, 0] - 0.5, m.Y[0, 0, 0] - 0.5, 0)).astype(int)
    ok = ((k >= 0) & (k < m.V.shape)).all(1)
    out = np.zeros(len(P), bool)
    out[ok] = m.V[tuple(k[ok].T)]
    return out


def settle(m):
    """Nothing clips: leaves stop at the body, berries, branches and each other; flowers sit on top."""
    wood = {(x + dx, y + dy, z + dz) for x, y, z in m.sticks for dx in (-1, 0, 1) for dy in (-1, 0, 1)
            for dz in (-1, 0, 1)}
    kept, balls, trimmed = [], [], 0
    for plate in m.plates:
        keys, P = centres(plate)
        cells, size = plate[5], plate[6]
        hit = in_body(m, P) | np.array([tuple(np.floor(p * 2).astype(int)) in wood for p in P], bool)
        for centre, radius in m.berries:
            hit |= np.abs(P - centre).max(1) <= radius + 0.35
        mid, reach = P.mean(0), np.linalg.norm(P - P.mean(0), axis=1).max()
        for other, (mid2, reach2) in zip(kept, balls):
            if np.linalg.norm(mid - mid2) < reach + reach2:
                hit |= in_plate(other, P, 0.3)
        free = {k for k, h_ in zip(keys, hit) if not h_}
        best = set()                                            # one piece per leaf, no crumbs
        while free:
            todo = [free.pop()]
            piece = set(todo)
            while todo:
                i, j = todo.pop()
                for k in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                    if k in free:
                        free.remove(k)
                        piece.add(k)
                        todo.append(k)
            if len(piece) > len(best):
                best = piece
        trimmed += len(cells) - len(best)
        if len(best) >= 8:
            kept.append(plate[:5] + ({k: cells[k] for k in best},) + plate[6:])
            balls.append((mid, reach))
    flowers = []
    for here, n, up, cells in m.blooms:
        side = np.cross(n, up)
        def seat(depth):
            return (here - up * 2.5 + n * depth, up, side, n, 10, cells, 0.5, 0.8)

        def clear(flower):
            keys, P = centres(flower)
            Q = np.concatenate([P + n * d for d in (-0.4, 0.0, 0.4)])
            return (not in_body(m, Q).any() and not any(tuple(np.floor(q * 2).astype(int)) in m.sticks for q in Q)
                    and not any(in_plate(p, Q).any() for p in flowers))

        low = next((d * 0.25 for d in range(2, 60) if clear(seat(d * 0.25))), 0.4)
        flower = seat(low + 1.4)                                # just in the leaf layer, not on a single tip
        flowers.append(flower)
        for index, plate in enumerate(kept):                    # leaves make room for the flower
            keys, P = centres(plate)
            hit = np.logical_or.reduce([in_plate(flower, P - n * d, 0.3) for d in (0.0, 1.0, 2.0, 3.0, 4.0)])
            if hit.any():
                cells = {k: plate[5][k] for k, h_ in zip(keys, hit) if not h_}
                kept[index] = plate[:5] + (cells,) + plate[6:]
        m.branch((here - n * 1.0, here + n * (low + 1.2)), 0.0)  # its short stem, hidden under the petals
    kept = [p for p in kept if len(p[5]) >= 8]
    m.plates = kept + flowers
    print(f'settled: {len(kept)} leaves ({trimmed} cells trimmed), {len(flowers)} flowers')


def tie(m):
    """A neck of voxels (in the part's colour) from every loose part to the nearest connected voxel."""
    K.smooth_fur(m)
    seen = np.zeros(m.V.shape, bool)
    z = int(m.V.sum((0, 1)).argmax())
    seen[:, :, z] = m.V[:, :, z]
    while True:
        while True:
            grown = seen.copy()
            for d in range(3):
                grown |= np.roll(grown, 1, d) | np.roll(grown, -1, d)
            grown &= m.V
            if grown.sum() == seen.sum():
                break
            seen = grown
        loose = np.argwhere(m.V & ~seen)
        if not len(loose):
            return
        main = np.argwhere(seen)
        d2 = ((main - loose[0]) ** 2).sum(1)
        a, b = loose[0], main[d2.argmin()]
        steps = int(np.abs(b - a).max())
        for i in range(1, steps + 1):
            k = tuple(np.rint(a + (b - a) * i / steps).astype(int))
            if not m.V[k]:
                m.V[k], m.C[k], m.G[k] = True, m.C[tuple(a)], m.G[tuple(a)]
            seen[k] = True
        seen[tuple(a)] = True


def drop_floating(m):
    tie(m)
    CURRENT[:] = [m]
    _drop(m)
    settle(m)


def mesh(m, V=None, col=None, mid=None, claws=None):
    if mid is None:
        mid = [(a.min() + a.max() + 1) / 2 for a in np.nonzero(m.V)[:2]]
    me, span, height = _mesh(m, V, col, mid, claws)
    origin = np.array((m.X[0, 0, 0] - 0.5 + mid[0], m.Y[0, 0, 0] - 0.5 + mid[1], 0))
    bm = bmesh.new()
    bm.from_mesh(me)
    layer = bm.loops.layers.float_color['c']
    top = height
    wood = np.array(TWIG)
    wood = (*np.where(wood <= 0.04045, wood / 12.92, ((wood + 0.055) / 1.055) ** 2.4), 1.0)
    for cell in m.sticks:
        for (dx, dy, dz), quad in K.FACES:
            if (cell[0] + dx, cell[1] + dy, cell[2] + dz) in m.sticks:
                continue
            verts = []
            for corner in quad:
                q = np.array([(cell[i] + corner[i]) * 0.5 for i in range(3)]) - origin
                top = max(top, q[2])
                verts.append(bm.verts.new((q[0], q[1], max(q[2], 0.02))))
            for loop in bm.faces.new(verts).loops:
                loop[layer] = wood
    for root, f, w, n, W, cells, size, thick in m.plates:
        for (i, j), colour in cells.items():
            c = np.array(colour)
            tone = (*np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), 1.0)
            for (dx, dy, dz), quad in K.FACES:
                if not dz and (i + dx, j + dy) in cells:
                    continue
                verts = []
                for x, y, z in quad:
                    q = root + (f * (i + x) + w * (j + y - W / 2)) * size + n * ((z - 0.5) * thick) - origin
                    top = max(top, q[2])
                    verts.append(bm.verts.new((q[0], q[1], max(q[2], 0.02))))
                for loop in bm.faces.new(verts).loops:
                    loop[layer] = tone
    bm.to_mesh(me)
    bm.free()
    return me, span, int(math.ceil(top))


K.mesh, K.drop_floating = mesh, drop_floating


# camera looks down a little less than kindlet's 28 degrees, as the three-quarter pictures do
_render = K.render


class _Tilt:
    def __init__(self, el):
        self.el = el

    def radians(self, deg):
        return math.radians(self.el if deg == 28 else deg)

    def __getattr__(self, name):
        return getattr(math, name)


def render(me, span, height, path, size, views, scale, lift):
    stage = int(os.path.basename(path)[1])                    # each picture has its own camera
    for view, turn in zip(views, {1: (-44, -131), 2: (-42, -133), 3: (-42, -128)}[stage]):
        view[0] = turn
    K.math = _Tilt({1: 23.0, 2: 17.0, 3: 18.0}[stage])
    try:
        _render(me, span, height, path, size, views, scale, lift)
    finally:
        K.math = math


K.render = render

if __name__ == '__main__':
    stages = {1: stage1, 2: stage2, 3: stage3}
    for n in (int(a) for a in (K.ARGS[1] if len(K.ARGS) > 1 else '1,2,3').split(',')):
        K.run(n, stages[n])
