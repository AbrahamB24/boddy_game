"""Phoenix line (uncommon fire, species id 'blazeling'): Cinderchick, Flamewing, Solarphoenix, 1:1 from the
Gemini blueprints.

blender --background --factory-startup --python tool/blender/phoenix_fire.py -- OUTDIR [stages, e.g. 1,2,3] [check]
All measures are pixels of docs/reference/phoenix/s<N>_plan.jpg (front view u/v, side view s/v).
Stages 2 and 3 are built twice (stage 1 has folded wings on the sheet already): wings spread as on the sheet (OUTDIR) and wings folded, the resting pose of every
animation (OUTDIR/angelegt). Voxel grid, mesh, light and comparison sheets come from kindlet.py, unchanged.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kindlet as K  # noqa: E402

h = K.hexc
RED_D, RED, ORED = h('b82018'), h('dc3420'), h('f0521e')
ORANGE, GOLD, YELLOW = h('fa7a18'), h('ffa722'), h('ffcd36')
FACE, BEAK, BEAK_D = h('ffc938'), h('e2a224'), h('ac6e16')
CREAM, CREAM_L, CLAW = h('e2bd86'), h('f4e2c0'), h('98968e')
ARM, ARM_D = h('821a16'), h('5c0f10')
EYE, EYE_B, WHITE = h('24100c'), h('542612'), h('fbf6ea')
AMBER = h('d8701a')          # no blush on any monster

# stage 3 only: the same pattern in royal colours, deep crimson with rich gold and white-hot tips
HOT = h('fff0ac')
ROYAL = [(RED, h('a8121e')), (RED_D, h('700a1a')), (ORED, h('cc1c1c')), (ORANGE, h('ea4414')),
         (GOLD, h('ffb414')), (YELLOW, h('ffdc48')), (ARM, h('540a22')), (ARM_D, h('360514'))]

K.REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'reference', 'phoenix')

# stage 3's crown of flames needs headroom on the comparison sheet (camera only, the light stays kindlet's)
_render, _passes = K.render, {}


def _roomy(me, span, height, path, size, views, scale, lift):
    # K.run renders three times and fits the figure to the sheet; widen only the last pass, or the fit undoes it
    _passes[path] = _passes.get(path, 0) + 1
    if os.path.basename(path).startswith('s3_') and _passes[path] % 3 == 0:
        scale *= 1.09
    _render(me, span, height, path, size, views, scale, lift)


K.render = _roomy

# sheet colour -> voxel colour
FLAME = [((204, 40, 28), RED), ((168, 28, 20), RED), ((236, 72, 24), ORED), ((246, 112, 20), ORANGE),
         ((250, 154, 26), GOLD), ((250, 196, 42), YELLOW)]
HEAD = FLAME + [((244, 190, 48), FACE), ((214, 150, 36), BEAK), ((44, 20, 14), EYE), ((92, 46, 24), EYE_B),
                ((238, 236, 232), WHITE), ((240, 130, 140), FACE), ((124, 26, 20), RED_D)]
CHEST = FLAME + [((120, 24, 18), ARM), ((88, 14, 14), ARM_D), ((214, 150, 36), GOLD)]


def mode(img, mask, passes=2):
    """3x3 majority filter on a flat colour picture, the voxel itself counting double."""
    for _ in range(passes):
        tones = np.unique(img[mask], axis=0)
        counts = []
        for t in tones:
            own = (mask & (np.abs(img - t).sum(-1) < .001)).astype(np.int16)
            counts.append(own + sum(np.roll(np.roll(own, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)))
        img = np.where(mask[..., None], tones[np.stack(counts).argmax(0)], img)
    return img


class Canvas:
    """A flat picture of a wing over two voxel axes: colour and height (how many voxels proud) per cell."""

    def __init__(self, a, b, p):
        self.a, self.b, self.p = a, b, p
        self.h = np.zeros(a.shape, np.int8)
        self.pic = np.zeros(a.shape + (3,), np.float32)

    def stroke(self, root, tip, width, colour, height, end=None, end_at=0.66, edge=None, point=0.35):
        """One feather from root to tip; `edge` lines its lower side, so it stands off its neighbour."""
        dx, dy = tip[0] - root[0], tip[1] - root[1]
        length = np.hypot(dx, dy)
        dx, dy = dx / length, dy / length
        t = ((self.a - root[0]) * dx + (self.b - root[1]) * dy) / length
        off = (self.b - root[1]) * dx - (self.a - root[0]) * dy
        if dx < 0:
            off = -off
        half = width / 2 * np.clip((1 - t) / point, 0, 1) ** 0.6 + 0.3 * self.p
        m = (t >= -0.02) & (t <= 1) & (np.abs(off) <= half)
        self.h[m] = height
        self.pic[m] = colour
        if end is not None:
            self.pic[m & (t > end_at)] = end
        if edge is not None:
            self.pic[m & (off > half - 1.05 * self.p) & (t <= (end_at if end is not None else 1))] = edge

    def arm(self, pts, width, colour, height, tip=0.25, end=None, end_at=0.75):
        """A swung band through the points (Catmull-Rom), even in width and pointed over its last `tip` part."""
        q = [pts[0], *pts, pts[-1]]
        line = []
        for p0, p1, p2, p3 in zip(q, q[1:], q[2:], q[3:]):
            p0, p1, p2, p3 = (np.array(v, float) for v in (p0, p1, p2, p3))
            for t in np.linspace(0, 1, 8, endpoint=False):
                line.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                   + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t))
        line.append(np.array(pts[-1], float))
        for i, (a, b) in enumerate(line):
            done = i / (len(line) - 1)
            half = width / 2 * min(1.0, (1 - done) / tip * 0.7 + 0.3) if tip else width / 2
            m = np.hypot(self.a - a, self.b - b) <= half + 0.2 * self.p
            self.h[m] = height
            self.pic[m] = colour if end is None or done <= end_at else end

    def patch(self, mask, colour, height):
        self.h[mask] = height
        self.pic[mask] = colour


class Bird(K.Model):
    def __init__(self, stage, pitch, ground, nose):
        self.p, self.cx, self.ground, self.nose = pitch, 256, ground, nose
        x, y, z = np.arange(-60, 60) + 0.5, np.arange(-8, 108) + 0.5, np.arange(0, 108) + 0.5
        self.X, self.Y, self.Z = np.meshgrid(x, y, z, indexing='ij')
        self.u, self.s, self.v = 256 + self.X * pitch, nose + self.Y * pitch, ground - self.Z * pitch
        self.du = np.abs(self.u - 256)
        self.V = np.zeros(self.X.shape, bool)
        self.C = np.zeros(self.X.shape + (3,), np.float32)
        self.G = np.zeros(self.X.shape, np.int8)
        self.claw_list, self.claw_paint = [], []
        self.sheet = K.pixels(f'{K.REF}/s{stage}_plan.jpg')[..., :3].copy()
        a = self.sheet
        self.fg = ~((a[..., 0] > 0.7) & (a[..., 2] > 0.7) & (a[..., 1] < 0.35))

    # ── reading the sheet ──
    def seen(self, u, v):
        """Median sheet colour and coverage of the cell around every (u, v) pixel."""
        r = max(1, int(self.p * 0.3))
        iu = np.clip(np.round(u).astype(int), r, 1023 - r)
        iv = np.clip(np.round(v).astype(int), r, 1023 - r)
        off = range(-r, r + 1)
        px = np.stack([self.sheet[iv + j, iu + i] for i in off for j in off])
        cover = np.mean([self.fg[iv + j, iu + i] for i in off for j in off], axis=0)
        return np.median(px, axis=0), cover

    def tones(self, rgb, palette):
        keys = np.array([k for k, _ in palette], np.float32) / 255
        out = np.array([c for _, c in palette], np.float32)
        return out[((rgb[..., None, :] - keys) ** 2).sum(-1).argmin(-1)]

    def copy(self, mask, view, palette):
        """Paint the voxels in `mask` with what the front or side view shows at their place."""
        where = np.nonzero(mask & self.V)
        across = self.u[where] if view == 'front' else self.s[where] + 0
        if view == 'side':                       # the side view is the right half of the sheet
            across = self.s[where]
        rgb, cover = self.seen(across, self.v[where])
        keep = cover > 0.6
        self.C[tuple(w[keep] for w in where)] = self.tones(rgb[keep], palette)

    def calm(self, mask, passes=2):
        """Quiet colour areas: a lone voxel takes the tone most of its neighbours in `mask` have."""
        mask = mask & self.V
        for _ in range(passes):
            tones = np.unique(self.C[mask], axis=0)
            counts = []
            for t in tones:
                own = (mask & (np.abs(self.C - t).sum(-1) < .001)).astype(np.int16)
                for axis in range(3):
                    own = own + np.roll(own, 1, axis) + np.roll(own, -1, axis)
                counts.append(own)
            counts = np.stack(counts)
            mine = np.zeros(self.V.shape, np.int16)
            for t, c in zip(tones, counts):
                mine = np.where(np.abs(self.C - t).sum(-1) < .001, c, mine)
            swap = mask & (mine * 2 < counts.max(0))
            self.C[swap] = tones[counts.argmax(0)[swap]]

    # ── solids ──
    def loft(self, rows, du=0.0, n=2.2, colour=RED):
        """Body part from cross sections: (v, s front, s back, half width) rows, round between them.
        du = distance of its middle from the symmetry axis (mirrored)."""
        v = np.array([r[0] for r in rows], float)
        s0, s1, w = (np.interp(self.v, v, [r[i] for r in rows]) for i in (1, 2, 3))
        inside = (self.v >= v[0] - self.p / 2) & (self.v <= v[-1] + self.p / 2)
        q = np.abs((self.s - (s0 + s1) / 2) / ((s1 - s0) / 2)) ** n
        q += np.abs(((self.du - du) if du else (self.u - 256)) / w) ** n
        m = inside & (q <= 1.0)
        self.add(m, colour)
        return m

    def side_poly(self, pts):
        inside = np.zeros(self.V.shape, bool)
        j = len(pts) - 1
        for i in range(len(pts)):
            (xi, yi), (xj, yj) = pts[i], pts[j]
            if yi != yj:
                cross = ((yi > self.v) != (yj > self.v)) & (self.s < (xj - xi) * (self.v - yi) / (yj - yi) + xi)
                inside ^= cross
            j = i
        return inside

    def outline(self, poly, half, palette=FLAME, taper=True):
        """Flat part on the middle plane (crest, small flames): silhouette and colours from the side view."""
        m = self.side_poly(poly)
        rgb, cover = self.seen(self.s[0], self.v[0])
        flat = (cover > 0.5) & m[0]
        core = flat & np.roll(flat, 1, 0) & np.roll(flat, -1, 0) & np.roll(flat, 1, 1) & np.roll(flat, -1, 1)
        slab = (flat[None] & (self.du <= half * self.p)) | (core[None] & (self.du <= (half + 1) * self.p))
        self.add(slab, ORANGE)
        self.C[slab] = np.broadcast_to(self.tones(rgb, palette)[None], self.C.shape)[slab]

    def ribbon(self, pts, thick=1.3):
        """One flame feather of the tail: (s, v, offset from the axis, half width) points; red rim, orange, a gold
        body and a yellow heart along the quill. `offset` mirrors to the other side when not 0."""
        for sign in ((1,) if all(p[2] == 0 for p in pts) else (-1, 1)):
            best = np.full(self.V.shape, 1e9)
            off, half, at = (np.zeros(self.V.shape) for _ in range(3))
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                ds, dv = b[0] - a[0], b[1] - a[1]
                t = np.clip(((self.s - a[0]) * ds + (self.v - a[1]) * dv) / (ds * ds + dv * dv), 0, 1)
                d = np.hypot(self.s - a[0] - t * ds, self.v - a[1] - t * dv)
                near = d < best
                best = np.where(near, d, best)
                off = np.where(near, a[2] + (b[2] - a[2]) * t, off)
                half = np.where(near, a[3] + (b[3] - a[3]) * t, half)
                at = np.where(near, (i + t) / (len(pts) - 1), at)
            side = np.abs(self.u - 256 - sign * off)
            m = (best <= thick * self.p * 0.75) & (side <= half + 0.3 * self.p)
            self.add(m, RED)
            rel = side / np.maximum(half, 1)
            for limit, tone in ((0.72, ORANGE), (0.48, GOLD), (0.24, YELLOW)):
                self.C[m & (rel < limit) & (at < 0.9 - 0.3 * (0.72 - limit))] = tone

    def vane(self, pts, base, eye=False):
        """One tail feather as a flat blade: (s, v, offset from the axis, half width) points from the rump to the
        tip. A thin gold quill, a quiet vane with a dark rim so it lies clearly on its neighbour, a flame tip."""
        length = np.cumsum([0] + [np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])])
        for sign in ((1,) if all(q[2] == 0 for q in pts) else (-1, 1)):
            best = np.full(self.V.shape, 1e9)
            off, half, at = (np.zeros(self.V.shape) for _ in range(3))
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                ds, dv = b[0] - a[0], b[1] - a[1]
                t = np.clip(((self.s - a[0]) * ds + (self.v - a[1]) * dv) / (ds * ds + dv * dv), 0, 1)
                d = np.hypot(self.s - a[0] - t * ds, self.v - a[1] - t * dv)
                near = d < best
                best = np.where(near, d, best)
                off = np.where(near, a[2] + (b[2] - a[2]) * t, off)
                half = np.where(near, a[3] + (b[3] - a[3]) * t, half)
                at = np.where(near, (length[i] + t * (length[i + 1] - length[i])) / length[-1], at)
            side = np.abs(self.u - 256 - sign * off)
            m = (best <= self.p * 0.8) & (side <= half + 0.2 * self.p)
            self.add(m, base)
            flame = at > 0.74 + 0.10 * np.clip(side / np.maximum(half, 1), 0, 1)
            self.C[m & flame] = GOLD
            self.C[m & flame & (side < half * 0.45)] = YELLOW
            self.C[m & (side <= self.p * 0.55) & (at > 0.12)] = GOLD
            self.C[m & (side > half - self.p * 0.75) & ~flame] = RED_D
            if eye:                                           # a golden eye with a dark heart before the tip
                spot = np.hypot((at - 0.68) * length[-1] / 22.0, side / np.maximum(half * 0.75, 1))
                self.C[m & (spot < 1.0)] = YELLOW
                self.C[m & (spot < 0.55)] = ARM

    # ── wings ──
    def spread(self, root_s, sweep, rise, span=1.0, trim=False):
        """Spread wings as on the sheets, in three stepped layers: flight feathers, coverts, red leading edge."""
        cu, cv = self.u[:, 0, :], self.v[:, 0, :]
        du = np.abs(cu - 256)
        c = Canvas(du / span, 250 + (cv - 250) / span, self.p)
        # long flight feathers leaving the arm, the outer (upper) ones drawn last; gaps open towards the tips
        for k, (root, tip) in enumerate((((48, 250), (56, 308)), ((62, 244), (80, 312)), ((76, 238), (104, 313)),
                                         ((88, 230), (127, 306)), ((100, 218), (150, 292)), ((110, 204), (172, 273)),
                                         ((118, 190), (199, 247)), ((126, 176), (224, 210)), ((138, 166), (247, 171)),
                                         ((154, 156), (249, 124)), ((172, 144), (238, 76)))):
            colour = (ORED, ORANGE)[k % 2]
            end = GOLD if k < 3 else YELLOW
            c.stroke(root, tip, 17, colour, 2 + k % 2, end, 0.55 if k > 7 else 0.68, RED, point=0.25)
        # the arm, an S from the shoulder over the elbow to the wrist; orange coverts hug it from below
        arm = ((36, 254), (48, 248), (73, 235), (93, 219), (106, 195), (113, 171), (128, 156), (150, 145),
               (172, 136), (192, 130), (212, 116))
        for k, (x, y) in enumerate(arm[1:-1]):
            c.stroke((x + 6, y + 14), (x + 30, y + 40 - k), 16, ORANGE, 4, GOLD, 0.55, ORED, point=0.5)
        c.arm(tuple((x + 9, y + 15) for x, y in arm[:-1]), 26, ORANGE, 4)
        c.arm(arm, 21, RED, 5, tip=0.2)
        if trim:
            c.arm(tuple((x - 3, y - 8) for x, y in arm[1:]), 8, YELLOW, 5, tip=0.2)
        h = np.where(du >= 30, c.h, 0)
        mid = root_s + sweep * du + rise * (270 - cv)
        d = (self.s - mid[:, None, :]) / self.p                       # < 0 = towards the front
        thick = np.where(h >= 4, 1.6, 1.0)[:, None, :]
        lift = np.where(h >= 3, 1.0, 0.0)[:, None, :] + np.where(h >= 5, 0.8, 0.0)[:, None, :]
        slab = (h[:, None, :] > 0) & (d >= -thick - lift) & (d < thick)
        self.V |= slab
        self.C[slab] = np.broadcast_to(c.pic[:, None], self.C.shape)[slab]
        for sign in (-1, 1):                                   # shoulder joint: joins the wing to the body
            a = self.pt(256 + sign * 22, root_s + 6, 258)
            b = self.pt(256 + sign * 56, root_s + sweep * 56 + rise * 26, 244)
            self.add(self.seg(a, b, 13 / self.p, 9 / self.p)[0] & ~self.V, RED)

    def flank(self):
        """Width of the body (in voxels from the axis) for every (y, z), grown over the gaps behind it."""
        x = np.abs(self.X[:, 0, 0])
        solid = self.V & (self.G != K.GROUPS.index('tail') + 1) & (self.G != K.GROUPS.index('legs') + 1)
        wide = np.where(solid, x[:, None, None], 0).max(0)
        for _ in range(40):
            grown = np.maximum.reduce([wide, np.roll(wide, 1, 0), np.roll(wide, -1, 0),
                                       np.roll(wide, 1, 1), np.roll(wide, -1, 1)])
            wide = np.where(wide > 0, wide, grown)
        return wide

    def folded(self, shoulder, size, width, trim=False):
        """Wings at the sides, the resting pose, closed like a real bird's: one drop shape that is round at the
        front, follows the line of the back and droops with its tip onto the tail. The feathers lie on each other
        like shingles (coverts over secondaries over primaries) and run along that arc, nothing sticks out.
        shoulder = (s, v) of the joint; size scales the wing; width = its furthest reach from the axis in voxels."""
        s0, v0 = shoulder
        c = Canvas(self.s[0], self.v[0], self.p)
        x_, y_ = (c.a - s0) / size, (c.b - v0) / size

        def curve(pts):
            """Smooth v over s through the points."""
            q = [pts[0], *pts, pts[-1]]
            line = []
            for p0, p1, p2, p3 in zip(q, q[1:], q[2:], q[3:]):
                p0, p1, p2, p3 = (np.array(v, float) for v in (p0, p1, p2, p3))
                for t in np.linspace(0, 1, 12, endpoint=False):
                    line.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                       + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t))
            line.append(np.array(pts[-1], float))
            line = np.array(line)
            return np.interp(x_, line[:, 0], line[:, 1])
        top = curve(((-12, 34), (-4, 12), (16, -2), (46, -4), (80, 12), (114, 40), (148, 70), (184, 100),
                     (214, 122), (236, 140)))
        bottom = curve(((-12, 34), (-4, 54), (14, 78), (44, 100), (82, 112), (122, 116), (164, 126), (204, 142),
                        (236, 156)))
        high = np.maximum(bottom - top, 1)
        q = (y_ - top) / high                                    # 0 = upper edge, 1 = lower edge
        t = (x_ + 12) / 248                                      # 0 = front, 1 = tip
        inside = (x_ >= -12) & (x_ <= 236) & (y_ >= top - 2) & (y_ <= bottom + 2)
        seam = self.p * 0.6 / size

        def feather(t0, t1, qc, qh, colour, height, tip, tip_len, line, slope=0.06):
            """One broad feather lying along the arc: rounded end, a light tip, a soft seam along its lower side."""
            mid = qc + slope * (t - t0)
            cap = min(0.07, (t1 - t0) * 0.4)
            half = qh * np.sqrt(np.clip(1 - 0.75 * np.clip((t - t1 + cap) / cap, 0, 1) ** 2, 0, 1))
            f = inside & (t >= t0) & (t <= t1) & (np.abs(q - mid) <= half + 0.01)
            c.patch(f, colour, height)
            c.patch(f & (t > t1 - tip_len), tip, height)
            c.patch(f & (q - mid > half - seam / high) & (t <= t1 - tip_len), line, height)

        c.patch(inside & (t < 0.6), ORED, 1)
        # primaries: three long ones, stepped into the wing tip
        for t1, qc, colour in ((0.83, 0.78, RED_D), (0.93, 0.54, RED), (1.01, 0.28, RED_D)):
            feather(0.38, t1, qc, 0.17, colour, 1, GOLD, 0.11, ARM, slope=0.02)
        # the wing tip as one closed point, so it does not fray into single voxels
        point = inside & (t >= 0.80) & (q >= 0.05) & (q <= 0.92 - 2.0 * (t - 0.80))
        c.patch(point, RED_D, 1)
        c.patch(point & (t > 0.91), GOLD, 1)
        # secondaries with their round ends
        for t1, qc in ((0.64, 0.82), (0.71, 0.57), (0.67, 0.32)):
            feather(0.26, t1, qc, 0.14, ORANGE, 2, GOLD, 0.06, RED)
        # the coverts over their roots
        for t1, qc in ((0.42, 0.80), (0.48, 0.54), (0.45, 0.28)):
            feather(0.14, t1, qc, 0.14, ORED, 3, ORANGE, 0.06, RED_D)
        # small coverts on the shoulder: two scalloped hems following each other
        wave = np.abs(np.sin(q * np.pi * 3.5))
        for reach, hem, height in ((0.25, ORANGE, 2), (0.13, GOLD, 3)):
            cover = reach + 0.04 * wave
            c.patch(inside & (t < cover), hem, height)
            c.patch(inside & (t < cover - 0.045), RED, height)
        c.patch(inside & (q < 0.17 - 0.15 * t) & (t < 0.62), RED, 3)         # the front edge, the bone under it
        c.pic[inside & (np.abs(y_ - bottom) <= self.p * 0.7 / size) & (t < 0.5)] = RED_D
        if trim:                                             # a golden edge along the whole bow of the wing
            c.patch(inside & (q < 0.23 - 0.14 * t) & (t < 0.72), YELLOW, 3)
            c.patch(inside & (q < 0.13 - 0.10 * t) & (t < 0.72), ARM, 3)
        # a thin shell bent around the body like a bracket: the upper edge turns in over the back, the middle
        # stands furthest out, the lower edge turns in again towards the belly; behind, it closes over the tail
        x = np.abs(self.X)
        solid = self.V & (self.G != K.GROUPS.index('tail') + 1) & (self.G != K.GROUPS.index('legs') + 1)
        actual = np.where(solid, x, 0).max(0)
        reach = width * np.interp(c.a, [s0 - 12 * size, s0 + 30 * size, s0 + 90 * size, s0 + 150 * size,
                                        s0 + 236 * size], [0.72, 1.0, 0.95, 0.62, 0.2])
        bend = np.where(q < 0.55, (0.55 - q) / 0.60, (q - 0.55) / 0.62)
        mid = reach * np.sqrt(np.clip(1 - bend ** 2, 0.05, 1))
        mid = np.where(c.b < v0 + 62 * size, np.maximum(mid, actual + 0.3), mid)   # never sunk into the chest
        outer = mid + (c.h - 2) * 0.8
        inner = np.maximum(np.minimum(actual - 1.0, mid - 1.8), mid - 3.0)         # thin, reaching in to the body
        m = (c.h[None] > 0) & (x >= inner[None]) & (x <= outer[None] + 0.5)
        # behind the shoulders the back between the wings is one round dome in the body's red; the wings lie on
        # its sides and only meet at the rump
        deep = np.clip(q / 0.5, 0, 1)
        dome = mid * np.sqrt(np.clip(1 - (1 - deep) ** 2, 0.04, 1))          # closes to a rounded ridge on top
        back = (c.h > 0) & (q < 0.5) & (c.a > s0 + 30 * size)
        outer = np.where(q < 0.3, np.minimum(outer, np.maximum(dome + 0.8, 1.5)), outer)
        m = (c.h[None] > 0) & (x >= inner[None]) & (x <= outer[None] + 0.5)
        fill = back[None] & (x <= np.maximum(dome, 1.0)[None])
        m |= fill
        self.V |= m
        self.C[m] = np.broadcast_to(c.pic[None], self.C.shape)[m]
        saddle = (c.a < s0 + 150 * size) & (q < 0.45)
        self.C[fill & saddle[None] & (x <= (dome * 0.62)[None])] = RED

    def eye(self, head, art, v_top, width=5, du0=17):
        """Pixel-art eye on the front skin: the left eye screen left -> right, the right one mirrored with its one
        light (H) on the same side. K dark, B brown, W white, . leave. One voxel, one colour: seen from the side
        it is the same voxel."""
        tone = {'K': EYE, 'B': EYE_B, 'W': WHITE, 'H': WHITE, 'A': AMBER}
        skin = self.front_skin(3) & head
        for right in (False, True):
            for r, line in enumerate(art):
                flat = line.replace('H', 'K')
                if right:
                    flat = flat[::-1]
                if 'H' in line:
                    at = line.index('H') - (1 if right else 0)
                    flat = flat[:at] + 'H' + flat[at + 1:]
                for k, ch in enumerate(flat):
                    if ch == '.':
                        continue
                    a = 256 + du0 + k * self.p if right else 256 - du0 - (width - k) * self.p
                    cell = skin & (self.u >= a) & (self.u < a + self.p)
                    self.paint(cell & (self.v >= v_top + r * self.p) & (self.v < v_top + (r + 1) * self.p), tone[ch])

    # ── feet ──
    def toes(self, du, s, fan, reach, back, tip, r=1.0):
        """Three front toes fanned around the ankle at (du, s) and one back toe, with their claws."""
        p = self.p
        for sign in (-1, 1):
            ankle = self.pt(256 + sign * du, s, self.ground - p * 2.0)
            ends = [(du + d, s - reach + abs(d) * 0.35) for d in (-fan, 0, fan)] + [(du, s + back)]
            for eu, es in ends:
                end = self.pt(256 + sign * eu, es, self.ground - p * 0.8)
                m, t = self.seg(ankle, end, r * 1.45, r)
                self.add(m, CREAM)
                self.paint(m & (t > 0.8), tip)


# ─────────────────────────── stage 1: Cinderchick ───────────────────────────
def stage1(pose):
    m = Bird(1, pitch=7.0, ground=488, nose=572)
    # feet and short legs
    for sign in (-1, 1):
        u = 256 + sign * 55
        m.add(m.seg(m.pt(u, 752, 420), m.pt(u, 748, 476), 1.6, 1.4)[0], CREAM)
    m.toes(56, 748, 22, 50, 30, CREAM_L, 1.05)
    m.mark('legs')
    body = m.loft([(298, 660, 752, 52), (320, 640, 800, 74), (345, 634, 838, 88), (380, 644, 862, 94),
                   (408, 662, 850, 88), (430, 694, 820, 70), (446, 726, 788, 44)])
    belly = body & (m.s < 735) & (m.du < 66 - np.maximum(0, m.v - 410) * 0.8) & (m.v > 322)
    m.paint(belly, FACE)
    m.paint(belly & (m.v > 418), GOLD)
    m.mark('body')
    wide = m.flank()
    # tail: three feathers
    m.ribbon([(835, 385, 0, 14), (893, 378, 0, 20), (940, 340, 0, 26), (966, 290, 0, 22), (984, 234, 0, 6)], 2.2)
    m.ribbon([(835, 390, 8, 10), (890, 385, 30, 16), (925, 355, 55, 20), (945, 315, 70, 16), (955, 270, 80, 5)], 2.0)
    m.mark('tail')
    # collar: five hanging points over the golden belly, a plain band behind
    ring = m.loft([(296, 645, 760, 62), (310, 630, 785, 80), (324, 640, 778, 74)], colour=ORANGE)
    for off, half, low in ((0, 24, 376), (40, 20, 362), (70, 17, 346)):
        for sign in ((1,) if off == 0 else (-1, 1)):
            du = m.u - 256 - sign * off
            point = (m.v >= 306) & (m.v <= low) & (np.abs(du) <= half * np.clip((low - m.v) / (low - 322), 0, 1) + 2)
            front = m.front_skin(2) & (m.s < 700) & point
            m.raise_(front, 3)
            tooth = m.front_skin(4) & (m.s < 700) & point
            m.paint(tooth, ORANGE)
            m.paint(tooth & (np.abs(du) > half * np.clip((low - m.v) / (low - 322), 0, 1) - 5), ORED)
    m.paint(ring & (((np.arctan2(m.s - 710, m.u - 256) * 7).astype(int) % 2) == 0) & (m.v > 308), ORED)
    m.mark('body')
    # wings: folded on the sheet already (the flap lifts this part). One small closed drop bent around the round
    # body: a soft shoulder, three feathers stepping into the tip
    if pose != 'bare':
        x = np.abs(m.X)
        top = np.interp(m.s, [678, 696, 736, 790, 846, 884], [372, 340, 328, 338, 356, 366])
        bottom = np.interp(m.s, [678, 696, 736, 790, 846, 884], [372, 406, 424, 418, 394, 368])
        high = np.maximum(bottom - top, 1)
        q = (m.v - top) / high
        t = (m.s - 678) / 206
        ends = np.where(q < 0.34, 1.0, np.where(q < 0.67, 0.93, 0.80))         # the upper feather reaches furthest
        wing = (m.s >= 678) & (t <= ends) & (q >= -0.04) & (q <= 1.04)
        swell = np.where((q > 0.18) & (q < 0.82) & (t < 0.6), 1.0, 0.0)
        shell = wing & (x >= wide[None] - 2.0) & (x <= wide[None] + 1.5 + swell)
        m.add(shell, ORANGE)
        m.C[shell & (q >= 0.34) & (q < 0.67)] = ORED
        m.C[shell & (t > ends - 0.14)] = YELLOW
        m.C[shell & ((np.abs(q - 0.34) < 0.06) | (np.abs(q - 0.67) < 0.06)) & (t <= ends - 0.14)] = RED_D
        cover = 0.40 + 0.05 * np.abs(np.sin(q * np.pi * 3))
        m.C[shell & (t < cover)] = GOLD
        m.C[shell & (t < cover - 0.08)] = RED
        m.C[shell & (q > 0.90) & (t < 0.7)] = RED_D
    m.mark('body')
    # head
    head = m.loft([(120, 668, 738, 42), (132, 640, 764, 70), (150, 620, 782, 90), (182, 610, 790, 105),
                   (242, 610, 790, 108), (272, 612, 778, 102), (292, 624, 756, 86), (308, 648, 730, 56)], n=2.35)
    face = m.loft([(172, 606, 660, 62), (200, 603, 660, 90), (270, 603, 660, 92), (300, 614, 660, 62)], n=3.2)
    head |= face
    m.copy(head & (m.du > 80) & (m.s >= 612), 'side', FLAME + [((244, 190, 48), FACE)])
    m.calm(head & (m.du > 80))
    front = m.front_skin(2) & head & (m.s < 660) & (m.du < 100)
    m.copy(front, 'front', HEAD)
    # one highlight voxel, the same side on both eyes
    skin = m.front_skin(1) & head
    m.paint(skin & (np.abs(m.C - np.array(WHITE, np.float32)).sum(-1) < .01), EYE)
    for u in (197, 303):
        hl = skin & (np.abs(m.u - u) <= m.p / 2) & (np.abs(m.v - 210) <= m.p / 2)
        m.paint(hl, WHITE)
    # hooked little beak standing clear of the face, the lower mandible and the open mouth under it
    for v0, v1, s0, half in ((214, 228, 592, 15), (228, 242, 574, 23), (242, 256, 566, 23), (256, 264, 566, 10)):
        m.add((m.v >= v0) & (m.v < v1) & (m.s >= s0) & (m.s < 614) & (m.du <= half), BEAK)
    m.add((m.v >= 256) & (m.v < 264) & (m.s >= 590) & (m.s < 614) & (m.du <= 17), ARM_D)
    m.add((m.v >= 264) & (m.v < 278) & (m.s >= 586) & (m.s < 614) & (m.du <= 15), BEAK_D)
    m.outline([(648, 132), (650, 70), (690, 50), (735, 26), (770, 40), (800, 75), (790, 105), (750, 125),
               (700, 130)], 1.0)
    m.mark('head')
    return m


# ─────────────────────────── stage 2: Flamewing ───────────────────────────
def legs_tall(m, hip_du, thigh, ankle_s, claw, shorter=0, reach=56, back=32):
    """Feathered thighs on thin bare legs."""
    for sign in (-1, 1):
        u = 256 + sign
        a, b = m.pt(256 + sign * 36, ankle_s + 8, 396), m.pt(256 + sign * 49, ankle_s, 470 - shorter)
        m.add(m.seg(a, b, 10.5 / m.p, 9 / m.p)[0], CREAM)
    m.toes(49, ankle_s, 21, reach, back, claw, 6.0 / m.p)
    m.mark('legs')
    t = m.loft(thigh, du=hip_du, colour=RED)
    m.paint(t & (((m.s + m.v * 0.5) // 22).astype(int) % 3 == 0) & (m.v > 372), ORED)


def breast(m, part, widths):
    """Golden front of the bird in stepped chevrons, every other one a voxel proud; widths = (v, half) rows."""
    v, half = zip(*widths)
    at = (m.v >= v[0]) & (m.v <= v[-1]) & (m.du <= np.interp(m.v, v, half))
    row = ((m.v + m.du * 0.6) // 13).astype(int) % 2
    m.raise_(part & at & (row == 0) & m.front_skin(1))
    skin = m.front_skin(2) & at & (m.s < 690)
    m.paint(skin, GOLD)
    m.paint(skin & (row == 0), YELLOW)


def stage2(pose):
    m = Bird(2, pitch=4.7, ground=470, nose=615)
    legs_tall(m, 39, [(322, 706, 760, 14), (345, 694, 768, 19), (375, 700, 766, 19), (400, 708, 758, 14),
                      (418, 716, 748, 9)], 728, CREAM_L, shorter=16, reach=48, back=27)
    m.mark('body')
    body = m.loft([(228, 662, 712, 20), (245, 646, 750, 33), (265, 640, 766, 40), (290, 638, 778, 43),
                   (315, 643, 788, 43), (340, 654, 786, 40), (362, 678, 772, 33), (380, 704, 752, 22)])
    neck = m.loft([(172, 668, 722, 18), (195, 668, 720, 19), (220, 660, 716, 19), (240, 652, 724, 22),
                   (262, 646, 740, 26)])
    breast(m, body | neck, ((176, 15), (240, 17), (262, 34), (300, 39), (335, 35), (358, 27), (382, 12)))
    front = m.front_skin(2) & (body | neck) & (m.s < 690)
    low = np.interp(m.du, [0, 8, 14, 20, 26, 36], [286, 258, 270, 250, 262, 244])
    ruff = front & (m.du <= 36) & (m.v >= 232) & (m.v <= low)
    m.raise_(ruff)
    ruff = m.front_skin(3) & (m.s < 690) & (m.du <= 36) & (m.v >= 232) & (m.v <= low)
    m.paint(ruff, ORANGE)
    m.paint(ruff & (m.v > low - 7), ORED)
    m.paint(ruff & (m.v < 241), GOLD)
    # ruff: a ragged collar of feathers above the chest
    for off, s, low in ((34, 658, 270), (40, 684, 268), (38, 716, 262), (24, 740, 262)):
        for sign in ((1,) if off == 0 else (-1, 1)):
            m.leaf(m.pt(256 + sign * off * 0.6, s + 14, 222), m.pt(256 + sign * off, s, low), 6.0, 1.0,
                   side=(sign * off / 40, -1 if s < 700 else 0.3, 0.3), tones=(GOLD, ORANGE, ORANGE, ORED))
    m.mark('body')                               # neck, breast and collar are not the tail
    # tail: overlapping blades from the rump, the outer ones below, the middle one on top and longest
    m.vane([(762, 356, 10, 7), (812, 392, 28, 12), (860, 424, 48, 16), (902, 444, 62, 15), (938, 440, 70, 3)], RED)
    m.vane([(762, 352, 6, 8), (820, 386, 17, 13), (878, 422, 29, 18), (930, 442, 38, 19), (972, 442, 43, 13),
            (996, 430, 45, 3)], ORED)
    m.vane([(760, 346, 0, 9), (820, 372, 0, 14), (882, 408, 0, 19), (940, 430, 0, 22), (990, 432, 0, 17),
            (1022, 418, 0, 3)], ORANGE)
    for off, s1, v1 in ((0, 838, 374), (16, 824, 368), (-16, 824, 368)):
        m.leaf(m.pt(256 + off * 0.4, 772, 340), m.pt(256 + off, s1, v1), 4.5, 1.2, side=(0, 0.3, 1),
               tones=(YELLOW, YELLOW, GOLD, ORANGE))
    m.mark('tail')
    if pose == 'folded':
        m.folded((678, 248), 1.0, 14.0)
    elif pose == 'spread':                       # 'bare' = no wings (the animation's body)
        m.spread(root_s=712, sweep=0.18, rise=0.30)
    m.mark('body')
    head = m.loft([(108, 674, 720, 22), (118, 660, 732, 31), (132, 652, 738, 37), (152, 646, 738, 39),
                   (168, 646, 732, 38), (178, 652, 726, 32), (188, 664, 718, 22)], n=2.9)
    m.copy(head & (m.du > 24), 'side', HEAD)
    m.calm(head & (m.du > 24), 1)
    m.copy(m.front_skin(2) & head & (m.s < 668), 'front', HEAD)
    brow = head & (m.du > 12) & (m.du <= 40) & (m.s < 680) & (np.abs(m.v - (130 + (24 - m.du) * 0.45)) < 5)
    m.raise_(brow & m.front_skin(1))
    m.paint(brow, YELLOW)
    m.eye(head, ('BBBBB', 'KWKKK', 'KWKHK', 'KWKKK', '.BKK.'), 133)
    beak(m, [(148, 636, 652, 9), (154, 626, 652, 13), (162, 616, 652, 15), (170, 615, 652, 13),
             (178, 615, 627, 8), (182, 615, 623, 5)], [(172, 630, 652, 11), (180, 636, 654, 9)], 170)
    m.outline([(648, 122), (652, 72), (690, 58), (736, 34), (748, 62), (792, 70), (792, 100), (748, 112),
               (736, 128), (700, 118)], 1.0)
    m.mark('head')
    return m


def regal(m):
    old = m.C.copy()
    for a, b in ROYAL:
        m.C[(np.abs(old - np.array(a, np.float32)).sum(-1) < .001) & m.V] = b
    tips = (np.abs(old - np.array(YELLOW, np.float32)).sum(-1) < .001) & m.V
    m.C[tips & ((m.du > 196) | (m.s > 975) | (m.v < 40))] = HOT


def beak(m, upper, lower, mouth_v):
    """Hooked beak from (v, s front, s back, half width) rows: upper mandible, lower mandible, the dark corner."""
    u = m.loft(upper, n=3.0, colour=BEAK)
    low = m.loft(lower, n=3.0, colour=BEAK) & ~u
    m.paint(low, BEAK_D)
    m.paint((u | low) & (np.abs(m.v - mouth_v - np.clip((m.s - 634) * -0.1, -3, 3)) < m.p * 0.6) & (m.du > 5), BEAK_D)


# ─────────────────────────── stage 3: Solarphoenix ───────────────────────────
def stage3(pose):
    m = Bird(3, pitch=4.6, ground=488, nose=585)
    legs_tall(m, 41, [(318, 684, 744, 15), (342, 668, 752, 22), (375, 676, 752, 23), (405, 690, 742, 17),
                      (434, 700, 728, 10)], 712, CLAW)
    m.paint((m.du > 56) & (m.v > 340) & (m.v < 380) & (((m.s - m.v) // 9).astype(int) % 3 == 0) & (m.s > 690), GOLD)
    m.mark('body')
    body = m.loft([(212, 636, 700, 20), (232, 618, 742, 38), (255, 606, 756, 45), (285, 606, 766, 48),
                   (315, 618, 778, 46), (340, 638, 776, 42), (362, 668, 760, 34), (382, 694, 738, 22)])
    neck = m.loft([(160, 648, 700, 17), (185, 646, 696, 16), (208, 632, 694, 17), (235, 620, 712, 24)])
    front = m.front_skin(4) & (body | neck) & (m.du < 48)
    m.copy(front, 'front', CHEST)
    m.calm(front)
    breast(m, body | neck, ((176, 15), (232, 18), (248, 12)))
    breast(m, body, ((318, 30), (345, 30), (366, 22), (382, 10)))
    # breast armour: dark chevrons with gold edges standing proud of the chest
    for k, (v0, half) in enumerate(((262, 40), (290, 33), (318, 24))):
        edge = v0 + 18 - m.du * 0.55
        plate = m.V & (m.s < 668) & (m.du <= half) & (m.v >= edge - 22) & (m.v < edge)
        m.raise_(plate & m.front_skin(1), 2 if k == 0 else 1)
        plate = m.V & (m.s < 668) & (m.du <= half) & (m.v >= edge - 22) & (m.v < edge)
        m.paint(plate, ARM)
        m.paint(plate & (m.v < edge - 14), ARM_D)
        m.paint(plate & (m.v >= edge - 6), GOLD)
    # shoulder guards: dark domes with a gold rim
    for sign in (-1, 1):
        dome = m.ell(256 + sign * 34, 668, 240, 18, 24, 22, 2.3) & (m.du > 20)
        m.add(dome, ARM)
        m.paint(dome & (m.v < 236), ARM_D)
        m.paint(dome & ~m.ell(256 + sign * 32, 668, 245, 18, 36, 22, 2.3), GOLD)     # rim along its upper edge
    # ruff: short points low on the chest, the neck above stays free as on the sheet
    for off, s0, low in ((10, 608, 272), (26, 616, 266), (40, 636, 258)):
        for sign in (-1, 1):
            m.leaf(m.pt(256 + sign * off * 0.7, s0 + 16, 236), m.pt(256 + sign * off, s0, low), 4.0, 0.8,
                   side=(sign * off / 40, -1, 0.3), tones=(GOLD, ORANGE, ORANGE, ORED))
    # collar points lie flat on the chest, the neck above stays free
    zig = np.abs((m.du / 11.0) % 2 - 1)
    collar = m.front_skin(2) & (m.s < 668) & (m.du <= 36) & (m.v >= 232 + m.du * 0.1) & (m.v <= 248 + 18 * zig - m.du * 0.2)
    m.raise_(collar)
    collar = m.front_skin(3) & (m.s < 668) & (m.du <= 36) & (m.v >= 232 + m.du * 0.1) & (m.v <= 248 + 18 * zig - m.du * 0.2)
    m.paint(collar, ORANGE)
    m.paint(collar & (m.v < 240), GOLD)
    m.paint(collar & (m.v > 252), ORED)
    m.mark('body')                               # neck, breast and collar are not the tail
    # seven overlapping blades, the same hanging fan as stage 2, fuller and longer
    m.vane([(764, 366, 16, 8), (812, 404, 40, 12), (860, 440, 66, 15), (903, 462, 86, 14), (940, 458, 96, 3)], ORED, eye=True)
    m.vane([(764, 362, 12, 8), (819, 400, 30, 13), (880, 442, 49, 18), (935, 462, 63, 17), (978, 462, 72, 12),
            (1003, 450, 75, 3)], RED, eye=True)
    m.vane([(764, 356, 7, 9), (828, 394, 18, 15), (896, 434, 30, 20), (962, 458, 40, 21), (1015, 460, 46, 15),
            (1044, 448, 48, 3)], ORED, eye=True)
    m.vane([(762, 346, 0, 10), (830, 376, 0, 16), (905, 418, 0, 22), (976, 446, 0, 25), (1040, 448, 0, 20),
            (1081, 434, 0, 3)], ORANGE, eye=True)
    for off, s1, v1 in ((0, 836, 378), (18, 824, 370), (-18, 824, 370), (32, 806, 366), (-32, 806, 366)):
        m.leaf(m.pt(256 + off * 0.4, 766, 338), m.pt(256 + off, s1, v1), 4.5, 1.2, side=(0, 0.3, 1),
               tones=(YELLOW, YELLOW, GOLD, ORANGE))
    m.mark('tail')
    if pose == 'folded':
        m.folded((654, 238), 1.1, 15.5, trim=True)
    elif pose == 'spread':                       # 'bare' = no wings (the animation's body)
        m.spread(root_s=690, sweep=0.20, rise=0.32, span=1.08, trim=True)
    m.mark('body')
    head = m.loft([(104, 648, 692, 20), (116, 628, 708, 30), (130, 620, 714, 36), (150, 614, 714, 39),
                   (168, 614, 706, 37), (178, 622, 698, 29), (184, 640, 694, 20)], n=2.9)
    m.copy(head & (m.du > 22), 'side', HEAD)
    m.calm(head & (m.du > 22), 1)
    m.copy(m.front_skin(2) & head & (m.s < 636), 'front', HEAD)
    brow = head & (m.du > 8) & (m.du <= 40) & (m.s < 660) & (np.abs(m.v - (132 + (22 - m.du) * 0.75)) < 7)
    m.raise_(brow & m.front_skin(1))
    m.paint(brow, YELLOW)
    m.eye(head, ('KKK..', 'KKKKK', 'KKKKK', 'KWAKK', '.WAKK'), 136)
    m.paint(brow, YELLOW)
    beak(m, [(150, 606, 624, 7), (156, 596, 624, 12), (163, 589, 624, 13), (170, 588, 622, 10),
             (176, 588, 598, 5), (181, 588, 594, 3)], [(172, 604, 624, 9), (179, 610, 626, 7)], 171)
    # golden horns sweeping back from the brows, cheek plumes below them
    for sign in (-1, 1):
        for a, b, r0 in (((30, 640, 128), (38, 668, 110), 9), ((38, 668, 110), (42, 692, 96), 6.5),
                         ((42, 692, 96), (43, 710, 88), 4.5)):
            m.add(m.seg(m.pt(256 + sign * a[0], a[1], a[2]), m.pt(256 + sign * b[0], b[1], b[2]),
                        r0 / m.p, max(r0 - 2.5, 2.5) / m.p)[0], YELLOW)
        for root, tip, w in (((36, 660, 158), (52, 724, 142), 4.5), ((34, 658, 176), (48, 716, 170), 4.0)):
            m.leaf(m.pt(256 + sign * root[0], root[1], root[2]), m.pt(256 + sign * tip[0], tip[1], tip[2]), w, 0.8,
                   side=(1, 0, 0), tones=(YELLOW, YELLOW, GOLD, ORANGE))
    m.outline([(636, 112), (640, 62), (668, 42), (710, 6), (730, 36), (798, 24), (782, 58), (836, 70),
               (806, 98), (762, 106), (724, 124), (690, 112)], 1.0)
    m.mark('head')
    regal(m)
    return m


if __name__ == '__main__':
    stages = {1: stage1, 2: stage2, 3: stage3}
    out = K.OUT
    for n in (int(a) for a in (K.ARGS[1] if len(K.ARGS) > 1 else '1,2,3').split(',')):
        poses = (('spread', out), ('folded', os.path.join(out, 'angelegt')))
        for pose, folder in poses[:1] if n == 1 else poses:
            os.makedirs(folder, exist_ok=True)
            K.OUT = folder
            K.run(n, lambda: stages[n](pose))
    print(f'light: suns {K.SUNS} world {K.WORLD} ao {K.AO_FLOOR}')
