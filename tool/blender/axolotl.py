"""Bubbli -> Ripplotl -> Abyssotl (water starter, axolotl), built 1:1 from the Gemini blueprints.

blender --background --factory-startup --python tool/blender/axolotl.py -- OUTDIR [stages, e.g. 1,2,3] [check]
All measures are pixels of docs/reference/axolotl/s<N>_plan.jpg (front view u/v, side view s/v).
Voxel grid, mesh, light rig and comparison sheets come from kindlet.py.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kindlet as K  # noqa: E402

h = K.hexc
AQUA, AQUA_D, AQUA_L = h('5cbcd0'), h('46a2be'), h('78ced8')
FACE, BELLY, BELLY_D = h('a6e0e4'), h('e4eaec'), h('c2ccd2')
PINK, PINK_D, PINK_L = h('f27f95'), h('dc5670'), h('f8b4c4')
NAVY, INK, WHITE = h('143258'), h('0a0e1a'), h('ffffff')            # no blush on any monster
DEEP, DEEP_D, RIM = h('2c6486'), h('1d4966'), h('96d6d4')
SEA, SEA_D, SEA_L = h('55aec8'), h('3d8cab'), h('78c8d8')
HEAD = h('62b8ce')
DEEP_M = h('35708f')
RIM_A = h('b4e2e0')                                   # the pale edge of armour and crest
HEAD3 = h('70c4d8')                                 # the adult's head is lit brighter on the sheet
G_LIGHT, G_BACK, G_BACK_D = h('f7909f'), h('d9546c'), h('c4465e')

K.REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'reference', 'axolotl')
# neutral light: the warm fire-starter key would turn the aqua green
K.SUNS = ((3.85, (38, 0, -36), (1.0, 0.97, 0.95)), (0.7, (68, 0, 52), (0.9, 0.93, 1.0)))
K.WORLD, K.AO_FLOOR = 0.40, 0.36


class Axo(K.Model):
    def __init__(self, pitch, front_cx, ground, nose):
        super().__init__(pitch, front_cx, ground, nose)
        self.f = 1.0                        # voxel-counted sizes are multiplied by this
        if pitch < 5.5:                     # finer voxels, as on the adult's sheet: bigger grid
            self.f = 6.4 / pitch
            x, y, z = np.arange(-56, 56) + 0.5, np.arange(-6, 110) + 0.5, np.arange(0, 100) + 0.5
            self.X, self.Y, self.Z = np.meshgrid(x, y, z, indexing='ij')
            self.u, self.s, self.v = front_cx + self.X * pitch, nose + self.Y * pitch, ground - self.Z * pitch
            self.V = np.zeros(self.X.shape, bool)
            self.C = np.zeros(self.X.shape + (3,), np.float32)
            self.G = np.zeros(self.X.shape, np.int8)

    def side_poly(self, pts):
        """Point-in-polygon on the side view (s, v)."""
        inside = np.zeros(self.V.shape, bool)
        j = len(pts) - 1
        for i in range(len(pts)):
            (xi, yi), (xj, yj) = pts[i], pts[j]
            if yi != yj:
                cross = ((yi > self.v) != (yj > self.v)) & (self.s < (xj - xi) * (self.v - yi) / (yj - yi) + xi)
                inside ^= cross
            j = i
        return inside

    def line_d(self, a, b, pts):
        """Distance (and position 0..1) of every voxel to a polyline in the view plane (a, b)."""
        best, at = np.full(self.V.shape, 1e9), np.zeros(self.V.shape)
        for i, ((a0, b0), (a1, b1)) in enumerate(zip(pts, pts[1:])):
            da, db = a1 - a0, b1 - b0
            t = np.clip(((a - a0) * da + (b - b0) * db) / (da * da + db * db), 0, 1)
            d = np.hypot(a - a0 - t * da, b - b0 - t * db)
            closer = d < best
            best = np.where(closer, d, best)
            at = np.where(closer, (i + t) / (len(pts) - 1), at)
        return best, at

    def fin(self, pts, colour, rim=None, rim_w=1.0, half=1.0, stripes=None):
        """Flat fin on the middle plane from a side-view outline; `rim` runs along the free edge."""
        inside = self.side_poly(pts)
        m = inside & (np.abs(self.u - self.cx) <= half * self.p)
        free = m & ~self.V
        self.add(free, colour)
        if stripes:
            tone, period = stripes
            self.paint(free & (((self.s + self.v) // period).astype(int) % 3 == 0)
                       & (((self.s - self.v) // (period * 1.7)).astype(int) % 2 == 0), tone)
        if rim is not None:
            y = self.s[0, :, 0]
            z = self.v[0, 0, :]
            flat = inside[0]
            core = flat.copy()
            for _ in range(int(round(rim_w))):
                core &= np.roll(core, 1, 0) & np.roll(core, -1, 0) & np.roll(core, 1, 1) & np.roll(core, -1, 1)
            assert flat.shape == (len(y), len(z))
            self.paint(free & ~core[None], rim)

    def gill(self, pts, width, s, core=None, fringe=False, tone=PINK, edge=PINK_D, tip=0.55, thick=1.05, sweep=0.0):
        """Frilly gill drawn in the front view (left one, mirrored), a flat slab at depth s."""
        def one(u):
            d, t = self.line_d(u, self.v, pts)
            half = width / 2 * np.where(t < 0.6, 1.0, 1.0 - (t - 0.6) / 0.4 * (1 - tip))
            if fringe:                                  # ragged outline: every other step sticks out
                half = half + ((t * 14).astype(int) % 2) * self.p * 0.9
            return d, half, t

        for u in (self.u, 2 * self.cx - self.u):
            d, half, t = one(u)
            mid = s + sweep * t ** 1.5
            slab = np.abs(self.s - mid) <= self.p * thick * np.where(d < half * 0.55, 1.5, 1.0)
            m = (d <= half) & slab
            self.add(m, tone)
            self.paint(m & (d < half * 0.3), PINK_L if core is None else tone)          # front and back alike
            self.paint(m & (d > half * 0.62) & (self.v > np.median(self.v[m]) if m.any() else m), edge)
            if core is not None:
                c = (d <= width * 0.19) & (np.abs(self.s - mid) <= self.p * 1.6)
                self.add(c, core)

    def blade_gill(self, pts, width, s, sweep=0.0):
        """Smooth pointed gill blade (left one, mirrored): narrow root, broad middle, sharp tip; light front,
        deep red back and a mid-tone edge, no speckles."""
        for u in (self.u, 2 * self.cx - self.u):
            d, t = self.line_d(u, self.v, pts)
            half = width / 2 * np.interp(t, (0.0, 0.35, 0.72, 1.0), (0.66, 1.0, 0.94, 0.34))
            mid = s + sweep * t ** 1.5
            core = d < half * 0.55
            deep = np.maximum(half * 0.8, self.p)
            m = (d / half) ** 2 + ((self.s - mid) / deep) ** 2 <= 1.0
            self.add(m, PINK)
            barbs = ((t * 13 + d / (1.6 * self.p)).astype(int) % 3 == 0) & (d < half * 0.72) & (d > half * 0.3)
            off = np.abs(self.s - mid) > 0.3 * self.p                  # both faces of the blade alike
            self.paint(m & off & ((d < half * 0.3) | barbs), G_LIGHT)

    def tube(self, path, colour):
        """Tapered round tail through (s, v, radius in blueprint px)."""
        for (s0, v0, r0), (s1, v1, r1) in zip(path, path[1:]):
            m = self.seg(self.pt(self.cx, s0, v0), self.pt(self.cx, s1, v1), r0 / self.p, r1 / self.p)[0]
            self.add(m, colour)

    def limb(self, u, chain, colour):
        """Leg through (s, v, radius px) joints at width position u."""
        for (s0, v0, r0), (s1, v1, r1) in zip(chain, chain[1:]):
            self.add(self.seg(self.pt(u, s0, v0), self.pt(u, s1, v1), r0 / self.p, r1 / self.p)[0], colour)

    def foot(self, u, s0, s1, top, ground, width, colour, tip=None, claws=False):
        """Flat foot with separate toes pointing forward (s0 = toe front)."""
        base = self.ell(u, (s0 + s1) / 2 + 1.6 * self.p, ground, width * 0.47, (s1 - s0) * 0.38, ground - top + 2, 3.0)
        self.add(base & (self.v <= ground), colour)
        cx = round(self.pt(u, 0, 0)[0]) - int(self.X[0, 0, 0] - 0.5)
        iy = round(self.pt(0, s0, 0)[1]) - int(self.Y[0, 0, 0] - 0.5)
        n = 4 if width / self.p > 9 else 3
        for k in range(n):
            off = k - (n - 1) / 2
            x = cx + int(np.floor(off * (3.0 if self.p < 8 else 2.2)))
            for j in range(int((s1 - s0) * 0.72 / self.p) + 1):       # toes fan out towards the front
                xx = x + int(round(off * max(0, 2 - j) * 0.5))
                y = iy + j + int(abs(off) > 1)
                self.V[xx:xx + 2, y, 0:2] = True
                self.C[xx:xx + 2, y, 0:2] = colour
            xx, y = x + int(round(off)), iy + int(abs(off) > 1)
            if claws:
                self.claw_list.append((xx + 1.0, y + 0.4, tip))
            elif tip is not None:
                self.C[xx:xx + 2, y, 0:2] = tip

    def paw_toes(self, u, s0, s1, ground, width, colour, r0, r1, toes=4, tip=None, claw=None):
        """Domed pad with separate rounded toes that fan out and step down towards the front (s0).
        r0/r1 = toe radius at root and tip in voxels; `tip` paints the toe ends, `claw` adds claws."""
        root = s0 + 0.6 * (s1 - s0)
        r0, r1, q = r0 * self.f, r1 * self.f, self.p * self.f
        pad = self.ell(u, root + 0.04 * (s1 - s0), ground, width * 0.3, (s1 - s0) * 0.36, 4.3 * q, 2.3)
        self.add(pad & (self.v <= ground), colour)
        x0, y0 = self.X[0, 0, 0] - 0.5, self.Y[0, 0, 0] - 0.5
        half = width / 2 / self.p - r1
        for k in range(toes):
            f = (k - (toes - 1) / 2) / ((toes - 1) / 2)          # -1 .. 1 across the foot
            a = self.pt(u + f * half * self.p * 0.42, root, ground)
            b = self.pt(u + f * half * self.p, s0 + (r1 + (0.3 + 1.6 * f * f) * self.f) * self.p, ground)
            a[2], b[2] = r0 + 0.5, r1 * 0.8
            m, t = self.seg(a, b, r0, r1)
            m &= self.v <= ground
            self.add(m, colour)
            if tip is not None:
                self.paint(m & (self.Y < b[1] + 0.2), tip)
            if claw is not None:
                self.claw_list.append((b[0] - x0, b[1] - y0 - r1 + 0.95 * self.f, claw))

    def mottle(self, base, light, dark=None):
        """Small flat patches of a second tone, as on the reference hide."""
        X, Y, Z = self.X / self.f, self.Y / self.f, self.Z / self.f
        cell = np.floor(X / 3) * 7 + np.floor(Y / 4) * 13 + np.floor((Z + np.floor(Y / 3)) / 2) * 29
        r = np.abs(np.sin(cell * 12.9898) * 43758.5453) % 1
        own = np.abs(self.C - np.array(base, np.float32)).sum(-1) < 0.01
        self.paint(own & (r < 0.11), light)
        if dark is not None:
            self.paint(own & (r > 0.93), dark)

    def freckle(self, base, light, dark):
        """Single scattered voxels of a near tone, the fine grain of the reference hide."""
        r = np.abs(np.sin(self.X * 12.9898 + self.Y * 78.233 + self.Z * 37.719) * 43758.5453) % 1
        own = np.abs(self.C - np.array(base, np.float32)).sum(-1) < 0.01
        self.paint(own & (r < 0.09), light)
        self.paint(own & (r > 0.93), dark)

    def grade(self, blue, pink, pale):
        """Shift the finished colours towards the reference: per hue one RGB factor."""
        r, g, b = self.C[..., 0].copy(), self.C[..., 1].copy(), self.C[..., 2].copy()
        for sel, f in (((b > r + 0.08) & (g > r + 0.06), blue), (r > g + 0.15, pink),
                       ((self.C.max(-1) - self.C.min(-1) < 0.1) & (g > 0.4), pale)):
            sel &= self.V
            self.C[sel] = np.clip(self.C[sel] * np.array(f, np.float32), 0, 1)

    def box(self, u0, v0, u1, v1):
        return (self.u >= u0) & (self.u < u1) & (self.v >= v0) & (self.v < v1)

    def dots(self, skin, boxes, colour, mirror=True):
        """Pixel-exact face features: rectangles in front-view pixels."""
        for b in boxes:
            m = self.box(*b)
            if mirror:
                m = m | m[::-1]
            self.paint(skin & m, colour)

    def pix(self, top, col, art, tones, sides=(-1, 1), lift=0, plane=None):
        """Face pixel art on the voxel grid: rows top to bottom from front-view row `top`, columns from voxel
        column `col` beside the middle line outwards. Each pixel colours the front-most voxel there
        (`lift` puts it that many voxels in front of it, for a brow ridge). With `plane` (a front-view row) each
        column is instead set at the depth the head has in that row, stepping back towards the side, so the
        shape stays crisp on a curved head. '.' leaves the voxel as it is."""
        x0 = int(self.X[0, 0, 0] - 0.5)
        z_top = int((self.ground - top - self.p / 2) // self.p)
        for sign in sides:
            depth = {}
            if plane is not None:
                back = 0
                for c in range(len(art[0])):
                    x = (col + c if sign > 0 else -(col + c) - 1) - x0
                    back = max(back, int(self.V[x, :, int((self.ground - plane) // self.p)].argmax()))
                    depth[c] = back
            for r, row in enumerate(art):
                for c, ch in enumerate(row):
                    if ch == '.':
                        continue
                    x = (col + c if sign > 0 else -(col + c) - 1) - x0
                    line = self.V[x, :, z_top - r]
                    if not line.any():
                        continue
                    if plane is None:
                        y, thick = int(line.argmax()), 1
                    else:
                        y, thick = depth[c], 3
                        self.V[x, :y - lift, z_top - r] = False
                    self.V[x, y - lift:y + thick, z_top - r] = True
                    self.C[x, y - lift:y + thick, z_top - r] = tones[ch]

    def sculpt(self, off0, off1, v0, v1, n, depth_to=620):
        """Relief on a face: in front view, both sides, columns with off0 <= |u - cx| < off1 and v0 <= v < v1
        come n voxels forward (n > 0) or sink n voxels back (n < 0). Only surfaces in front of s = depth_to."""
        off = np.abs(self.u[:, 0, 0] - self.cx)
        rows = self.v[0, 0, :]
        for x in np.nonzero((off >= off0) & (off < off1))[0]:
            for z in np.nonzero((rows >= v0) & (rows < v1))[0]:
                line = self.V[x, :, z]
                if not line.any():
                    continue
                y = int(line.argmax())
                if self.s[x, y, z] >= depth_to:
                    continue
                tone = self.C[x, y, z].copy()
                if n > 0:
                    self.V[x, y - n:y, z] = True
                    self.C[x, y - n:y, z] = tone
                else:
                    self.V[x, y:y - n, z] = False
                    self.C[x, y - n, z] = tone

    def sheet_face(self, stage, box, palette, ref_cx, to_ref=lambda du, v: (du, v), plane=None, dark=()):
        """Copy the face from the sheet's front view: every front voxel in `box` (u0, v0, u1, v1) takes the
        tone of exactly its own cell there. `palette`: (sheet RGB, model colour or None = keep). Tones in
        `dark` (the eyes) are set on one flat depth per column taken at front-view row `plane`."""
        sheet = K.pixels(f'{K.REF}/s{stage}_plan.jpg')[..., :3] * 255
        keys = np.array([k for k, _ in palette], np.float32)
        u0, v0, u1, v1 = box
        rows = self.v[0, 0, :]
        depth = {}
        for x in np.nonzero((self.u[:, 0, 0] >= u0) & (self.u[:, 0, 0] < u1))[0]:
            du = float(self.u[x, 0, 0]) - self.cx
            for z in np.nonzero((rows >= v0) & (rows < v1))[0]:
                ru, rv = to_ref(du, float(rows[z]))
                cu, cv = int(round(ref_cx + ru)), int(round(rv))
                seen = np.median(sheet[cv - 1:cv + 2, cu - 1:cu + 2].reshape(-1, 3), axis=0)
                tone = palette[int(np.abs(keys - seen).sum(1).argmin())][1]
                line = self.V[x, :, z]
                if tone is None or not line.any():
                    continue
                y = int(line.argmax())
                if plane is not None and any(np.array_equal(tone, d) for d in dark):
                    if x not in depth:
                        pz = int((self.ground - plane) // self.p)
                        depth[x] = int(self.V[x, :, pz].argmax()) if self.V[x, :, pz].any() else y
                    y = depth[x]
                    self.V[x, :y, z] = False
                    self.V[x, y:y + 3, z] = True
                    self.C[x, y:y + 3, z] = tone
                else:
                    self.C[x, y, z] = tone

    # ── the whole body against the four views of the sheet, cell by cell ──
    def smooth(self, tones, floor=6, keep=None):
        """Calm surfaces as on the red panda: single bumps of hide go, pinholes in it close."""
        hide = np.zeros(self.V.shape, bool)
        for tone in tones:
            hide |= np.abs(self.C - np.array(tone, np.float32)).sum(-1) < .02
        for _ in range(2):
            around = sum(np.roll(self.V, (i, j, l), (0, 1, 2)).astype(np.int8)
                         for i in (-1, 0, 1) for j in (-1, 0, 1) for l in (-1, 0, 1)) - self.V
            free = (self.Z > floor) if keep is None else (self.Z > floor) & ~keep      # never over the face
            bump = self.V & hide & (around <= 10) & free
            hole = ~self.V & (around >= 17) & free
            for axis in range(3):
                for step in (1, -1):
                    donor = hole & np.roll(self.V & hide, step, axis)
                    self.C[donor] = np.roll(self.C, step, axis)[donor]
                    self.G[donor] = np.roll(self.G, step, axis)[donor]
                    self.V |= donor
                    hide |= donor
                    hole &= ~donor
            self.V &= ~bump

    def patches(self, base, tone, share=0.13, keep=None):
        """A few broad soft patches of a lighter tone on the hide."""
        X, Y, Z = self.X / self.f, self.Y / self.f, self.Z / self.f
        cell = np.floor((X + np.floor(Z / 2)) / 6) * 7 + np.floor((Y + np.floor(X / 2)) / 7) * 13 + np.floor((Z + np.floor(Y / 3)) / 4) * 29
        r = np.abs(np.sin(cell * 12.9898) * 43758.5453) % 1
        own = np.abs(self.C - np.array(base, np.float32)).sum(-1) < 0.01
        if keep is not None:
            own &= ~keep
        self.paint(own & (r < share), tone)

    def voxel_foot(self, u, s_front, layers, colour, toe):
        """One foot drawn voxel by voxel: `layers` from the floor up, each a list of rows from the toe tips
        backwards ('t' toe, 'f' foot). `u` is the left foot; the right one is its exact mirror."""
        nx = self.V.shape[0]
        width, depth = len(layers[0][0]), len(layers[0])
        def closed(rows):                                       # no peepholes between the toe roots
            g = [list(row) for row in rows]
            for _ in range(3):
                for j in range(depth):
                    for i in range(width):
                        if g[j][i] == '.' and sum(0 <= b < depth and 0 <= a < width and g[b][a] != '.'
                                                  for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1))) >= 3:
                            g[j][i] = 'f'
            return [''.join(row) for row in g]
        layers = [closed(rows) for rows in layers]
        second = [list(row) for row in layers[0]]
        for i in range(width):                                  # like the sole, but each tip stays one voxel low
            first = next((j for j in range(depth) if second[j][i] != '.'), None)
            if first is not None:
                second[first][i] = '.'
        layers = [layers[0], [''.join(row) for row in second]] + layers[1:]
        x0 = int(np.floor(self.pt(u, 0, 0)[0] - (self.X[0, 0, 0] - 0.5))) - width // 2
        y0 = int(round(self.pt(0, s_front, 0)[1] - (self.Y[0, 0, 0] - 0.5)))
        for side in (0, 1):
            for x in range(x0 - 1, x0 + width + 1):                     # clear what stood there before
                gx = x if side == 0 else nx - 1 - x
                self.V[gx, max(y0 - 2, 0):y0 + (depth + 1) // 2, :len(layers)] = False
            for z, rows in enumerate(layers):
                for j, row in enumerate(rows):
                    for i, c in enumerate(row):
                        if c == '.':
                            continue
                        gx = x0 + i if side == 0 else nx - 1 - (x0 + i)
                        self.V[gx, y0 + j, z] = True
                        self.C[gx, y0 + j, z] = toe if c == 't' else colour
                        self.G[gx, y0 + j, z] = 4                        # legs

    def face_plate(self, head, front, v, ru, rv, colour):
        """Flat face: cut the head at `front` and keep a rounded plate there."""
        q = np.abs((self.u - self.cx) / ru) ** 2.8 + np.abs((self.v - v) / rv) ** 2.8
        step = (self.s - front) / self.p
        self.V[head & (self.s < front)] = False
        plate = (q <= np.where(step < 1, 0.72, 1.0)) & (self.s >= front) & (self.s <= front + 6 * self.p)
        self.add(plate, colour)
        return plate




# ─────────────────────────── stage 1: Bubbli ───────────────────────────
def sheet_rows(edges, top, pitch):
    """The sheets' rows are not all equally high: model row number i below `top` reads the sheet's row i."""
    def to_ref(du, v):
        i = int((v - top) // pitch)
        mid = [(a + b) / 2 for a, b in zip(edges, edges[1:])]
        if i < 0:
            return du, mid[0] + i * (edges[1] - edges[0])
        if i >= len(mid):
            return du, mid[-1] + (i - len(mid) + 1) * (edges[-1] - edges[-2])
        return du, mid[i]
    return to_ref


# face rows of the three sheets, top edge of each voxel row (measured)
ROWS_1 = [190, 199, 208, 219, 228, 237, 245, 254, 262, 269, 278]
ROWS_2 = [183, 190, 197, 203, 209, 214, 219, 225, 231, 237, 243, 249]
ROWS_3 = [196, 202, 209, 215, 222, 228.5, 235, 241, 247, 254, 261]
SHEET_YOUNG = [((16, 18, 28), INK), ((24, 46, 76), NAVY), ((226, 234, 240), WHITE), ((170, 214, 221), FACE),
               ((225, 160, 170), FACE), ((228, 214, 218), FACE), ((232, 222, 228), FACE), ((215, 195, 205), FACE), ((100, 192, 208), h('5ebcd0')),
               ((70, 165, 190), None), ((52, 122, 140), None), ((240, 110, 130), None), ((250, 5, 250), None)]


def feet1(m):
    """Baby: three stubby one-voxel toes, a two-step instep, straight into the leg."""
    front = [['...t...', 't..t..t', 'fffffff', 'fffffff', 'fffffff', '.fffff.', '.fffff.'],
             ['.......', '.......', '.......', '.f.f.f.', '.fffff.', '.fffff.', '.fffff.'],
             ['.......', '.......', '.......', '.......', '..fff..', '..fff..', '..fff..'],
             ['.......', '.......', '.......', '.......', '.......', '..fff..', '..fff..']]
    hind = front
    m.voxel_foot(195, 613, front, AQUA, AQUA_L)
    m.voxel_foot(195, 773, hind, AQUA, AQUA_L)


def feet2(m):
    """Youngster: four long splayed toes with gaps, a low wedge running up into the slender ankle."""
    foot = [['...tt.tt...', '...tt.tt...', 'tt.tt.tt.tt', 'tt.ff.ff.tt', '.fffffffff.', '..fffffff..', '..fffffff..', '...fffff...', '...fffff...'],
            ['...........', '...........', '...........', '...ff.ff...', '..fffffff..', '..fffffff..', '..fffffff..', '...fffff...', '...fffff...'],
            ['...........', '...........', '...........', '...........', '...........', '...fffff...', '...fffff...', '...fffff...', '...fffff...'],
            ['...........', '...........', '...........', '...........', '...........', '...........', '...fffff...', '...fffff...', '...fffff...']]
    m.voxel_foot(186, 576, foot, AQUA, AQUA_L)
    m.voxel_foot(200, 752, foot, AQUA, AQUA_L)


def feet3(m):
    """Adult: four two-wide toes stepping down, deep gaps between them, a broad instep; claws stay smooth."""
    bone = h('d6ecee')
    front = [['...tt.....tt...', '...ttt...ttt...', 'tt.ttt...ttt.tt', 'ttt.ttt.ttt.ttt', '.ttt.tt.tt.ttt.', '..fffff.fffff..', '..fffffffffff..', '...fffffffff...', '...fffffffff...', '...fffffffff...', '....fffffff....', '....fffffff....'],
             ['...............', '...............', '...............', '.ff.ff...ff.ff.', '.ff.fff.fff.ff.', '..fff.f.f.fff..', '..fffffffffff..', '...fffffffff...', '...fffffffff...', '...fffffffff...', '....fffffff....', '....fffffff....'],
             ['...............', '...............', '...............', '...............', '...............', '...ff.....ff...', '...fff.f.fff...', '...fffffffff...', '....fffffff....', '....fffffff....', '....fffffff....', '....fffffff....'],
             ['...............', '...............', '...............', '...............', '...............', '...............', '...............', '....fffffff....', '....fffffff....', '....fffffff....', '.....fffff.....', '.....fffff.....'],
             ['...............', '...............', '...............', '...............', '...............', '...............', '...............', '...............', '...............', '.....fffff.....', '.....fffff.....', '.....fffff.....']]
    fs, hs_ = P['fs'], P['hs_leg']
    for u, s_front, layers in ((256 - P['fu'] - 4, 578 + fs, front), (256 - P['hu'] - 4, 766 + hs_, front)):
        m.voxel_foot(u, s_front, layers, SEA, SEA)
        nx = m.V.shape[0]
        x0 = int(np.floor(m.pt(u, 0, 0)[0] - (m.X[0, 0, 0] - 0.5))) - len(layers[0][0]) // 2
        y0 = int(round(m.pt(0, s_front, 0)[1] - (m.Y[0, 0, 0] - 0.5)))
        for i, j in ((0, 2), (3, 0), (11, 0), (14, 2)):                   # one claw on each toe tip
            for gx in (x0 + i, nx - 1 - x0 - i):
                for dy, z in ((-1, 0), (-1, 1), (-2, 0)):
                    m.V[gx, y0 + j + dy, z] = True
                    m.C[gx, y0 + j + dy, z] = bone
                    m.G[gx, y0 + j + dy, z] = 4


def stage1():
    m = Axo(pitch=8.6, front_cx=256, ground=473.8, nose=538)
    # legs
    for u in (195, 317):
        m.limb(u, [(668, 385, 30), (655, 415, 22), (650, 455, 21)], AQUA)
        m.add(m.ell(u, 660, 385, 32, 34, 36, 2.6), AQUA)
        m.limb(u, [(795, 385, 34), (805, 420, 24), (805, 455, 21)], AQUA)
        m.add(m.ell(u, 793, 390, 32, 38, 44, 2.6), AQUA)
    m.mark('legs')
    body = m.ell(256, 725, 372, 84, 108, 66, 2.6)
    m.add(body, AQUA)
    neck = m.ell(256, 668, 322, 54, 46, 46, 2.4)
    m.add(neck, AQUA)
    bib = (body | neck) & (m.s < 668) & (((m.u - 256) / 54) ** 2 + ((m.v - 360) / 47) ** 2 <= 1)
    m.add((np.roll(bib, -1, 1)), BELLY)
    m.paint(bib, BELLY)
    m.paint(body & (m.v > 410) & (np.abs(m.u - 256) < 36), BELLY_D)
    m.mark('body')
    m.tube([(805, 368, 42), (868, 368, 28), (920, 358, 19), (955, 338, 13), (978, 315, 8)], AQUA)
    m.fin([(742, 292), (762, 275), (809, 275), (832, 300), (869, 315), (889, 327), (922, 323), (945, 300),
           (995, 298), (999, 340), (979, 367), (955, 390), (922, 408), (889, 418), (830, 418), (790, 350)],
          FACE, PINK, 1)
    m.mark('tail')
    head = m.ell(256, 649, 210, 119, 96, 96, 2.5)
    m.add(head, AQUA)
    plate = m.face_plate(head, 556, 218, 106, 82, FACE)
    m.paint(head & (m.s < 572) & (((m.u - 256) / 104) ** 2 + ((m.v - 222) / 74) ** 2 <= 1), FACE)
    muzzle = (((np.abs(m.u - 256) / 60) ** 4 + (np.abs(m.v - 251) / 32) ** 4 <= 1) & (m.s >= 538) & (m.s <= 575))
    m.add(muzzle, FACE)
    for off0, v0, v1 in ((86, 150, 300),):                                # edges step back once
        m.sculpt(off0, 130, v0, v1, -1, 600)
    m.sheet_face(1, (168, 150, 344, 272), SHEET_YOUNG, 255.6, to_ref=sheet_rows(ROWS_1, 473.8 - 33 * 8.6, 8.6))
    m.gill([(168, 172), (135, 148), (108, 100)], 36, 651, thick=1.4)
    m.gill([(160, 214), (110, 204), (58, 176)], 36, 651, thick=1.4)
    m.gill([(160, 248), (118, 262), (78, 274)], 34, 651, thick=1.4)
    m.fin([(602, 135), (610, 98), (632, 80), (652, 70), (688, 70), (712, 96), (742, 128), (754, 160), (754, 204),
           (730, 210), (680, 150)], FACE, PINK, 1)
    m.mark('head')
    skin = (m.s < 590) & (np.abs(m.u - 256) < 104) & (m.v > 140) & (m.v < 285)
    m.smooth((AQUA, AQUA_D), keep=skin)
    m.patches(AQUA, AQUA_L, keep=skin)
    feet1(m)
    m.paint((m.s < 550) & (np.abs(m.u - 256) > 40) & (np.abs(m.v - 229) < 5), FACE)
    face = np.abs(m.C - np.array(FACE, np.float32)).sum(-1) < 0.01
    m.grade((0.95, 0.925, 0.885), (0.985, 1.0, 0.925), (1.14, 1.12, 1.09))
    m.C[face] = np.clip(m.C[face] * np.array((1.025, 1.0, 1.04), np.float32), 0, 1)
    return m


# ─────────────────────────── stage 2: Ripplotl ───────────────────────────
def stage2():
    m = Axo(pitch=6.2, front_cx=256, ground=462, nose=539)
    crest = [(589, 140), (602, 117), (619, 105), (640, 108), (657, 96), (680, 97), (684, 121), (712, 123),
             (726, 140), (726, 160), (743, 178), (743, 203), (729, 217), (729, 247), (712, 267), (712, 280),
             (730, 290), (743, 297), (762, 286), (785, 287), (815, 303), (843, 314), (866, 333), (895, 340),
             (925, 336), (934, 300), (927, 253), (935, 232), (960, 217), (977, 218), (962, 243), (975, 277),
             (995, 312), (1000, 353), (990, 388), (960, 418), (919, 434), (879, 434), (844, 416), (800, 385),
             (700, 340), (660, 260), (640, 180)]
    for u, hind_u in ((191, 205), (321, 307)):
        m.add(m.ell(u + (8 if u < 256 else -8), 648, 350, 24, 28, 30), AQUA)
        m.limb(u, [(650, 345, 24), (652, 388, 18), (622, 440, 14), (616, 452, 13)], AQUA)
        m.add(m.ell(hind_u - 6 if u < 256 else hind_u + 6, 775, 376, 30, 36, 38), AQUA)
        m.limb(u, [(778, 378, 28), (766, 405, 18), (800, 440, 13), (790, 455, 12)], AQUA)
    m.mark('legs')
    body = m.ell(256, 722, 357, 58, 118, 50, 2.6)
    m.add(body, AQUA)
    chest = m.ell(256, 652, 340, 54, 46, 66, 2.4) & (m.s >= 606 + m.p)        # no single cube at the tip
    m.add(chest, AQUA)
    neck = m.seg(m.pt(256, 662, 320), m.pt(256, 640, 245), 40 / m.p, 36 / m.p)[0]
    m.add(neck, AQUA)
    m.V[(m.s < 613) & (m.v > 300) & (m.v < 420) & (np.abs(m.u - 256) < 20)] = False   # no single cube on the chest
    bib = (body | neck | chest) & (m.s < 668) & (np.abs(m.u - 256) < 42 - np.clip(290 - m.v, 0, 20))
    m.paint(bib, BELLY)
    m.paint((body | chest) & (m.v > 383) & (np.abs(m.u - 256) < 40), BELLY_D)
    patch = (((m.u - 256) / 31) ** 2 + ((m.v - 345) / 37) ** 2 <= 1) & (m.s >= 607) & (m.s < 620)   # raised round chest plate
    m.add(patch, BELLY)
    m.mark('body')
    m.tube([(815, 370, 36), (875, 385, 27), (925, 378, 21), (953, 352, 17), (963, 318, 14), (951, 285, 11),
            (948, 255, 8), (957, 232, 5)], AQUA)
    m.fin(crest, PINK, PINK, 1, stripes=(PINK_L, 13))
    m.mark('tail')
    head = m.ell(256, 634, 204, 89, 74, 66, 2.5)
    m.add(head, AQUA)
    plate = m.face_plate(head, 560, 208, 80, 56, FACE)
    m.paint(head & (m.s < 574) & (((m.u - 256) / 78) ** 2 + ((m.v - 211) / 50) ** 2 <= 1), FACE)
    muzzle = (((np.abs(m.u - 256) / 54) ** 3 + (np.abs(m.v - 230) / 24) ** 3 <= 1) & (m.s >= 539) & (m.s <= 575))
    m.add(muzzle, FACE)
    for off0, v0, v1 in ((68, 140, 265),):
        m.sculpt(off0, 110, v0, v1, -1, 605)
    m.sheet_face(2, (182, 146, 330, 224), SHEET_YOUNG, 255.8, to_ref=sheet_rows(ROWS_2, 462 - 45 * 6.2, 6.2))
    m.pix(225, 0, ('.......n', 'nnn...n.', '...nnn..'), {'n': NAVY})                    # smile
    m.pix(189.5, 7, ('w',), {'w': WHITE}, sides=(1,))                                 # right glint
    for pts, w in (([(190, 176), (152, 138), (135, 92)], 30), ([(178, 206), (135, 188), (84, 158)], 30),
                   ([(178, 224), (145, 236), (110, 240)], 28)):
        m.gill(pts, w + 3, 650, core=AQUA, fringe=True, thick=1.2)
    m.mark('head')
    skin = (m.s < 590) & (np.abs(m.u - 256) < 76) & (m.v > 144) & (m.v < 250)
    m.smooth((AQUA, AQUA_D), keep=skin)
    m.patches(AQUA, AQUA_L, keep=skin)
    feet2(m)
    m.paint((m.s < 550) & (np.abs(m.u - 256) > 30) & (np.abs(m.v - 211) < 4), FACE)
    face = np.abs(m.C - np.array(FACE, np.float32)).sum(-1) < 0.01
    m.grade((0.97, 0.915, 0.885), (0.97, 1.02, 0.94), (1.08, 1.065, 1.04))
    m.C[face] = np.clip(m.C[face] * np.array((1.025, 1.0, 1.04), np.float32), 0, 1)
    return m


# ─────────────────────────── stage 3: Abyssotl ───────────────────────────


# stage 3 proportions, fitted against the three-quarter picture (all in blueprint pixels)
P = dict(g1u=136.8, g1v=77.2, g2u=72, g2v=162, g3u=96, g3v=254, gw=36, gs=630, gsw=4, hru=59, hrs=63, hrv=47,
         hs=594, hv=238.6, sail_s=-8, sail_h=1, tail_s=10, tail_h=1, tail_r=1, fu=104, hu=71, fs=-10, hs_leg=-10,
         legr=1, foot_w=84, body_ru=68, hump_v=280)


def stage3():
    m = Axo(pitch=4.6, front_cx=256, ground=472, nose=527)
    k = 1.21                                    # the sheet's front view is drawn this much larger

    def F(u, v):
        return 256 + (u - 256) / k, 472 - (488 - v) / k

    def Fbox(u0, v0, u1, v1):
        return (*F(u0, v0), *F(u1, v1))

    for sign in (-1, 1):
        def mir(off):
            return 256 + sign * off
        front_u, hind_u = mir(P['fu']), mir(P['hu'])
        fs, hs_, lr = P['fs'], P['hs_leg'], P['legr']
        m.add(m.ell(mir(P['fu'] - 16), 668 + fs * 0.4, 330, 36 * lr, 42, 46), SEA)
        m.limb(mir(P['fu'] - 8), [(668 + fs * 0.4, 340, 36 * lr), (660 + fs * 0.7, 385, 26 * lr)], SEA)
        m.limb(front_u, [(660 + fs * 0.7, 385, 29 * lr), (632 + fs, 440, 24 * lr), (625 + fs, 455, 22 * lr)], SEA)
        m.add(m.ell(mir(P['hu'] - 8), 795 + hs_, 368, 34 * lr, 46, 52), SEA)
        m.limb(hind_u, [(798 + hs_, 378, 34 * lr), (782 + hs_, 405, 24 * lr), (818 + hs_, 440, 17 * lr), (810 + hs_, 455, 17 * lr)], SEA)
    for sign in (-1, 1):
        arm = (np.abs(m.u - (256 + sign * P['fu'])) < 17) & (m.v > 372) & (m.v < 440) & (m.s < 668)
        guard = arm & ((m.u - 256) * sign > P['fu'] - 9) | arm & (m.s < 650)
        m.paint(guard & (m.v < 432), DEEP_M)
        m.paint(guard & (m.v < 408), DEEP)
    m.mark('legs')
    body = m.ell(256, 725, 330, P['body_ru'], 112, 66, 2.6)
    m.add(body, SEA)
    hump = m.ell(256, 688, P['hump_v'], P['body_ru'] + 4, 80, 80, 2.4)
    m.add(hump, SEA)
    chest = m.ell(256, 660, 320, 62, 54, 66, 3.3)
    m.add(chest, SEA)
    m.add(m.ell(256, 815, 355, 50, 46, 44, 2.4), SEA)
    neck = m.seg(m.pt(256, 668, 300), m.pt(256, 612, 252), 46 / m.p, 38 / m.p)[0]
    m.add(neck, SEA)
    front = np.interp(m.v, [272, 290, 310, 325, 345, 362, 374, 388], [584, 594, 612, 621, 628, 639, 652, 672])
    front = front + ((m.u - 256) / 62) ** 2 * 16                              # rounded across
    m.V &= ~((m.s < front) & (np.abs(m.u - 256) < 64) & (m.v > 272) & (m.v < 395))
    bib = (body | chest | neck) & (m.s < 668) & (np.abs(m.u - 256) < 56) & (m.v > 268)
    m.paint(bib, BELLY)
    m.paint(bib & (np.abs(m.u - 256) < 4) & (m.v > 325) & (m.v < 385), BELLY_D)
    m.paint((body | chest) & (m.v > 374) & (np.abs(m.u - 256) < 44), BELLY_D)
    belly = m.V & (np.abs(m.C - np.array(BELLY, np.float32)).sum(-1) < 0.01)
    row = np.floor((m.v + np.abs(m.u - 256) * 0.35) / 19)       # chevron plates, as on the reference chest
    seam = ((m.v + np.abs(m.u - 256) * 0.35) % 19 < m.p) | (((m.u - 256 + (row % 2) * 13) % 27 < m.p) & (np.abs(m.u - 256) > 6))
    m.paint(belly & seam, h('b9c8d0'))
    m.paint(belly & (np.abs(m.u - 256) < 3) & (m.v > 318), BELLY_D)
    # armour: a raised dark shell inside the outline of the side view, pale U-shaped rims on top
    torso = m.V.copy()

    def grow(a, n):
        for _ in range(n):
            a = a | np.roll(a, 1, 0) | np.roll(a, -1, 0) | np.roll(a, 1, 2)
        return a

    one, two, three = grow(torso, 1), grow(torso, 2), grow(torso, 3)
    flank = np.abs(m.u - 256) >= 1.2 * m.p
    taken = np.zeros(m.V.shape, bool)
    for area, edge in (
            ([(644, 196), (691, 198), (689, 223), (684, 246), (673, 254), (662, 254), (646, 248)],
             [(691, 200), (689, 223), (684, 246), (673, 254), (660, 254)]),
            ([(670, 194), (734, 216), (730, 234), (727, 261), (718, 271), (700, 268), (676, 252)],
             [(732, 218), (730, 234), (727, 261), (718, 271), (700, 268), (691, 261)]),
            ([(700, 204), (773, 244), (769, 268), (764, 290), (756, 301), (747, 307), (727, 304), (718, 294), (714, 268)],
             [(771, 246), (769, 268), (764, 290), (756, 301), (747, 307), (727, 304), (718, 294), (716, 277)]),
            ([(736, 224), (806, 278), (801, 297), (793, 310), (782, 317), (762, 316), (750, 308), (736, 290)],
             [(804, 280), (801, 297), (793, 310), (782, 317), (762, 316), (752, 309)])):
        whole = m.side_poly(area)
        region = whole & ~taken
        d, _t = m.line_d(m.s, m.v, edge)
        rim = region & (d <= 1.25 * m.p)                              # one clean pale line
        m.add(two & region, DEEP)
        m.add(three & rim & flank, DEEP)                              # the edge stands up like a tile
        m.paint(two & region, DEEP)
        m.paint(three & rim, RIM_A)
        m.paint(two & rim, RIM_A)
        m.paint((two | three) & taken & ~whole & (d <= 2.3 * m.p), DEEP_D)   # hard shadow behind the edge
        taken |= whole
    # shoulder guard: three lames, each standing over the next, with a pale lower edge
    for sign in (-1, 1):
        def pad(grow_px):
            return (m.ell(256 + sign * (P['fu'] - 4), 664, 298, 29 + grow_px, 44 + grow_px, 40 + grow_px, 2.6)
                    & ((m.u - 256) * sign > 72))
        m.add(pad(0), DEEP)
        m.paint(pad(0), DEEP)
        for line in ([(628, 270), (652, 279), (691, 279), (716, 268)],
                     [(630, 289), (646, 297), (657, 303), (693, 304), (707, 299), (722, 289)],
                     [(634, 314), (642, 321), (659, 330), (692, 331), (701, 325), (720, 316)]):
            edge = np.interp(m.s, [a for a, _ in line], [b for _, b in line])
            span = (m.s >= line[0][0]) & (m.s <= line[-1][0])
            lame = pad(5) & span & (m.v <= edge) & (m.v > edge - 13)
            m.add(lame, DEEP)
            m.paint(lame, DEEP)
            m.paint(lame & (m.v > edge - 1.15 * m.p), RIM_A)
            m.paint(pad(0) & span & (m.v > edge) & (m.v <= edge + 1.3 * m.p), DEEP_D)
    m.mark('body')
    ts, th, tr = P['tail_s'], P['tail_h'], P['tail_r']

    def tp(a, b):                                   # tail point: stretched from the root at (830, 385)
        w = min(max((a - 830) / 90, 0.0), 1.0)
        return a + ts * w, 385 + (b - 385) * (1 + (th - 1) * w)

    m.tube([(*tp(a, b), r * tr) for a, b, r in [(815, 360, 44), (875, 378, 34), (925, 370, 27), (952, 332, 22), (947, 285, 17), (932, 245, 14),
            (934, 203, 10), (958, 168, 6)]], SEA)
    tail_fin = [(845, 345), (859, 313), (868, 296), (877, 312), (887, 295), (896, 312), (907, 296), (912, 310), (929, 287), (915, 253), (907, 200), (922, 167), (962, 153),
                (984, 158), (959, 180), (955, 213), (979, 240), (1002, 283), (1010, 320), (1002, 362),
                (972, 399), (929, 415), (879, 412), (840, 396)]
    tail_fin = [tp(a, b) for a, b in tail_fin]
    before = m.V.copy()
    m.fin(tail_fin, PINK, PINK_D, 1, half=1.4)
    _d, t = m.line_d(m.s, m.v, [(830, 385), (885, 396), (950, 385), (985, 340), (975, 275), (945, 225),
                                (945, 185), (975, 158)])
    bars = (t * 390 - _d * 0.9) % 23 < 6.5
    m.paint(m.V & ~before & bars & (m.C[..., 0] > 0.9), RIM)
    sail = [(636, 150), (641, 141), (647, 143), (648, 157), (664, 156), (679, 142), (685, 133), (696, 131), (698, 127),
            (712, 127), (712, 134), (707, 143), (714, 152), (721, 160), (739, 161), (750, 154), (763, 152), (781, 153),
            (785, 162), (777, 170), (773, 177), (774, 188), (783, 194), (785, 199), (794, 201), (820, 201), (825, 209),
            (820, 214), (812, 222), (812, 238), (819, 244), (838, 248), (843, 256), (833, 261), (833, 280),
            (853, 283), (859, 291), (850, 296), (856, 308), (866, 330), (850, 350), (800, 330), (700, 270), (640, 222)]
    before = m.V.copy()
    m.fin(sail, PINK, RIM_A, 2, half=1.4)
    web = m.V & ~before & (np.abs(m.C[..., 0] - PINK[0]) < .01) & (np.abs(m.C[..., 1] - PINK[1]) < .01)
    base = np.interp(m.s, [640, 700, 760, 820, 860], [196, 190, 220, 268, 318])
    m.paint(web & (m.v > base - 14), PINK_D)                        # deeper pink where it leaves the back
    for spine_line in ([(640, 200), (637, 172), (642, 150)],
                       [(676, 200), (678, 177), (684, 157), (702, 133)],
                       [(724, 216), (736, 190), (751, 172), (774, 159)],
                       [(768, 242), (780, 223), (794, 213), (820, 207)],
                       [(792, 282), (806, 268), (819, 261), (838, 254)],
                       [(826, 312), (835, 300), (852, 291)]):
        d, f = m.line_d(m.s, m.v, spine_line)
        m.add((d <= 7.5 - 4.5 * f) & (np.abs(m.u - 256) <= 10.5), DEEP_M)
    m.mark('tail')
    hs, hv = P['hs'], P['hv']
    skull = m.ell(256, hs, hv, P['hru'], P['hrs'], P['hrv'], 2.4)
    m.add(skull, HEAD3)
    snout = m.ell(256, hs - 41, hv + 16, 40, 40, 23, 2.6)
    m.add(snout, HEAD3)
    slope = m.seg(m.pt(256, 540, hv + 8), m.pt(256, 590, hv - 24), 17 / m.p, 28 / m.p)[0]
    m.add(slope, HEAD3)
    snout |= slope
    lower = m.ell(256, hs - 28, hv + 32, 39, 44, 12, 2.6)
    m.add(lower, BELLY)
    cheek = np.zeros(m.V.shape, bool)
    for sign in (-1, 1):
        pad = m.ell(256 + sign * 57, 606, 243, 16, 26, 23, 2.4)
        m.add(pad, HEAD3)
        cheek |= pad
    head = skull | snout | lower | cheek
    m.V[head & (m.s < 515)] = False
    ridges = np.zeros(m.V.shape, bool)
    for sign in (-1, 1):
        brow = m.seg(m.pt(256 + sign * 32, 550, hv - 19), m.pt(256 + sign * 52, 606, hv - 28),
                     4.5 / m.p, 8 / m.p)[0]                         # brow ridge running back over the eye
        jowl = m.ell(256 + sign * 50, 596, hv + 20, 17, 27, 17, 2.2)  # jaw muscle
        m.add(brow, HEAD3)
        ridges |= brow
    head |= ridges
    m.sculpt(0, 14, hv - 34, hv + 8, 1)                             # ridge along the nose
    m.sculpt(11, 22, hv + 9, hv + 18, 1)                            # nostril bumps
    core = m.V.copy()
    for axis in (0, 1, 2):
        core &= np.roll(m.V, 1, axis) & np.roll(m.V, -1, axis)
    surf = head & m.V & ~core
    jaw = h('daf0f2')
    col = np.floor(np.abs(m.X))
    # the smile dips beside the snout and curls up at the ends (rows taken from the sheet)
    line = hv + 24.5 + np.where(col < 4, 0.0, np.where(col < 9, m.p, np.where(col < 11, 0.0, -m.p)))
    under = surf & (m.s < 608) & (m.v >= line + m.p / 2)
    m.paint(under, FACE)
    m.paint(under & (m.v >= line + np.where(col < 11, 1.0, 2.0) * m.p), jaw)      # the broad pale chin
    m.paint(surf & (m.s < 606) & (np.abs(m.v - line) < m.p / 2), NAVY)
    ink = {'n': NAVY, 'k': INK, 'w': h('e8f0e4'), 'b': h('86d2de'), 'd': h('559fb8')}
    # eyes: narrow wedges falling towards the nose, a lit brow ridge standing over them
    m.pix(hv + 13, 3, ('n',), ink)                                                   # nostrils
    jawc, lit = h('daf0f2'), h('84d0de')
    m.sheet_face(3, (194, 248, 318, 262), [
        ((12, 15, 22), NAVY), ((24, 48, 64), NAVY), ((225, 232, 232), None), ((195, 214, 218), jawc),
        ((100, 172, 190), HEAD3), ((135, 196, 208), lit), ((72, 138, 158), None), ((240, 110, 130), None),
        ((250, 5, 250), None)], 255.4, to_ref=lambda du, v: sheet_rows(ROWS_3, 472 - 52 * 4.6, 4.6)(du * k, v),
        plane=hv - 1)
    g1, g2, g3, gw = (P['g1u'], P['g1v']), (P['g2u'], P['g2v']), (P['g3u'], P['g3v']), P['gw']
    for pts, w in (([(200, 180), ((200 + g1[0]) / 2 - 4, (180 + g1[1]) / 2 + 10), g1], gw),
                   ([(190, 208), ((190 + g2[0]) / 2 + 3, (208 + g2[1]) / 2 + 16), g2], gw),
                   ([(188, 236), ((188 + g3[0]) / 2 + 3, (236 + g3[1]) / 2 + 5), g3], gw - 4)):
        m.blade_gill([F(*p) for p in pts], w / k, P['gs'], sweep=P['gsw'])
    crest = m.side_poly([(548, 206), (556, 178), (572, 158), (580, 170), (592, 140), (616, 122), (620, 150),
                         (634, 144), (650, 162), (642, 215), (590, 208)])
    before = m.V.copy()
    m.add(crest & (np.abs(m.u - 256) <= 1.4 * m.p) & ~m.V, PINK)
    new = m.V & ~before
    edge = new & ~(np.roll(crest, 1, 2) & np.roll(crest, 1, 1) & np.roll(crest, -1, 1))
    m.paint(edge, RIM)
    for a, b in (((590, 196), (612, 128)),):
        d, t = m.line_d(m.s, m.v, [a, b])
        m.add((d <= 6 - 3 * t) & (np.abs(m.u - 256) <= 10.5) & ~(before & head), DEEP)
    # one eye per side: a wedge laid onto whatever the 3/4 camera sees there, mirrored to the other side
    art = ('....kk',
           '.kkkkk',
           'kkwkk.',
           '.kkk..')
    yaw, el = math.radians(50), math.radians(17)
    ray = np.array((-math.sin(yaw) * math.cos(el), math.cos(yaw) * math.cos(el), -math.sin(el)))
    right = np.array((math.cos(yaw), math.sin(yaw), 0.0))
    up = np.array((-math.sin(yaw) * math.sin(el), math.cos(yaw) * math.sin(el), math.cos(el)))
    nx = m.V.shape[0]
    anchor = np.array((nx / 2 + 8, m.pt(0, 556, 0)[1] - (m.Y[0, 0, 0] - 0.5), (472 - 232) / m.p))
    painted = {}
    for j, row in enumerate(art):
        for i, c in enumerate(row):
            for di, dj in ((0, 0), (0.5, 0), (0, 0.5), (0.5, 0.5)):
                if c == '.':
                    continue
                start = anchor + right * (i + di - 3) + up * (1.5 - j - dj) - ray * 30
                for step in np.arange(0, 60, 0.25):
                    at = tuple(np.floor(start + ray * step).astype(int))
                    if m.V[at]:
                        if painted.get(at) != 'w':
                            painted[at] = c
                        break
    for (x, y, z), c in painted.items():
        for gx in (x, nx - 1 - x):
            m.C[gx, y, z] = INK if c == 'k' else h('e8f0e4')
    m.mark('head')
    skin = (m.s < 606) & (np.abs(m.u - 256) < 70) & (m.v > 190) & (m.v < 272)
    m.smooth((SEA, SEA_L, SEA_D, HEAD3), keep=skin)
    m.patches(SEA, SEA_L, keep=skin)
    m.patches(HEAD3, h('84d0de'), 0.10, keep=skin)
    feet3(m)
    m.grade((0.99, 0.945, 0.91), (1.0, 1.08, 0.97), (1.13, 1.12, 1.09))
    return m


_render = K._plain = K.render
YAW = {3: (-50, -128)}
EL = {1: 21.0, 2: 21.0, 3: 17.0}


class _Tilt:
    def __init__(self, el):
        self.el = el

    def radians(self, deg):
        return math.radians(self.el if deg == 28 else deg)

    def __getattr__(self, name):
        return getattr(math, name)


def render(me, span, height, path, size, views, scale, lift):
    stage = int(os.path.basename(path)[1])
    for view, turn in zip(views, YAW.get(stage, (-40, -136))):
        view[0] = turn
    # kindlet's camera looks down 28 degrees; hand it the fitted elevation instead
    K.math = _Tilt(EL.get(stage, 28.0))
    try:
        _render(me, span, height, path, size, views, scale, lift)
    finally:
        K.math = math


K.render = render

if __name__ == '__main__':
    stages = {1: stage1, 2: stage2, 3: stage3}
    for n in (int(a) for a in (K.ARGS[1] if len(K.ARGS) > 1 else '1,2,3').split(',')):
        K.run(n, stages[n])
