"""Shadow octopus line (shadow, uncommon; replaces Umbros), built from the Gemini blueprints.

blender --background --factory-startup --python tool/blender/octopus.py -- OUTDIR [stages, e.g. 1,2,3] [check]
All measures are pixels of docs/reference/octopus/s<N>_plan.jpg (front view u/v, side view s/v); h = ground - v.
Voxel grid, mesh, light rig and comparison sheets come from kindlet.py, face pixel art from axolotl.py.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axolotl as A  # noqa: E402

K = A.K
h = K.hexc
BODY, BODY_D, BODY_L = h('3c3e6c'), h('2d2e54'), h('484a7e')
PATCH = h('594486')
LILAC, LILAC_L, LILAC_D = h('875aac'), h('a274c6'), h('644092')
EYE_P, EYE_W, PUPIL = h('8e56e0'), h('dccaf8'), h('1c1434')
INK, WHITE, DIM = h('0e0a1c'), h('f6f2fc'), h('2e1c46')                # no blush on any monster
CLAW, CLAW_D = h('cabce0'), h('a090c0')

K.REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'reference', 'octopus')
A.YAW, A.EL = {}, {1: 21.0, 2: 19.0, 3: 19.0}


class Octo(A.Axo):
    def __init__(self, pitch, ground, nose, axis):
        K.Model.__init__(self, pitch, 256, ground, nose)
        self.f, self.axis = 1.0, axis                      # axis = side-view column of the body's middle line
        k = max(6.0 / pitch, 1.0)                          # finer voxels need more cells for the same figure
        x = np.arange(-int(48 * k), int(48 * k)) + 0.5
        y, z = np.arange(-int(8 * k), int(100 * k)) + 0.5, np.arange(0, int(86 * k)) + 0.5
        self.X, self.Y, self.Z = np.meshgrid(x, y, z, indexing='ij')
        self.u, self.s, self.v = 256 + self.X * pitch, nose + self.Y * pitch, ground - self.Z * pitch
        self.V = np.zeros(self.X.shape, bool)
        self.C = np.zeros(self.X.shape + (3,), np.float32)
        self.G = np.zeros(self.X.shape, np.int8)
        self.claw_list, self.claw_paint = [], []
        self.deco = []                                     # (parts it may stick to, corners, colour)
        self.L = np.zeros(self.X.shape, np.int16)          # animation part of every voxel, index into names
        self.names, self.label = ['body'], 'body'
        self.fam, self.fam_m = ('body',), ('body',)
        self.pivot, self.turn = {}, {}                     # joints in blueprint pixels, tentacle headings
        self.eyes = np.zeros(self.X.shape, bool)
        self.third = np.zeros(self.X.shape, bool)

    def part(self, name, *also):
        """Everything added from now on moves with `name`; fine tiles may stick to it or to `also`."""
        self.label, self.fam = name, (name,) + also
        self.fam_m = self.fam

    def lab(self, name):
        if name not in self.names:
            self.names.append(name)
        return self.names.index(name)

    def add(self, mask, colour):
        K.Model.add(self, mask, colour)
        self.L[mask] = self.lab(self.label)

    def mirror(self, mask):
        return mask | mask[::-1]

    def add2(self, mask, colour):
        """Add a part and its mirror image."""
        self.add(self.mirror(mask), colour)

    def cone(self, a, b, ra, rb, colour, mirror=True):
        """Tapered round segment between blueprint points (u, s, v), radii in px."""
        m, t = self.seg(self.pt(*a), self.pt(*b), ra / self.p, rb / self.p)
        if mirror:
            m, t = self.mirror(m), np.where(m, t, t[::-1])
        self.add(m, colour)
        return m, t

    def horn(self, pts, radii, mirror=True):
        """Curved horn through (u, s, v) points: dim root, lilac upper half."""
        n = len(pts) - 1
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            m, t = self.cone(a, b, radii[i], radii[i + 1], h('4c3a78'), mirror)
            at = (i + t) / n
            self.paint(m & (at > 0.34), LILAC_D)
            self.paint(m & (at > 0.62), LILAC)

    def spike(self, pts, r0, mirror=False, rings=3):
        """A curved horn through (u, s, v) points: dark root, smooth taper, light tip. `rings` = colour steps."""
        line = self.spline(pts, 10)
        n = len(line) - 1
        for i, (a, b) in enumerate(zip(line, line[1:])):
            at = (i + 0.5) / n
            ra = max(r0 * (1 - 0.8 * i / n), 3.4)
            rb = max(r0 * (1 - 0.8 * (i + 1) / n), 3.4)
            tone = h('452a70') if at < 0.25 else h('9a70c4') if at > 0.75 else h('6c4296')
            self.cone(tuple(a), tuple(b), ra, rb, tone, mirror)

    def limb(self, pts, r0, r1, colour, mirror=False, tip=None):
        """A smooth tapered curve through (u, s, v) points, radius r0 -> r1; `tip` recolours the last third."""
        line = self.spline(pts, 8)
        n = len(line) - 1
        for i, (a, b) in enumerate(zip(line, line[1:])):
            tone = tip if tip is not None and (i + 0.5) / n > 0.66 else colour
            self.cone(tuple(a), tuple(b), r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n, tone, mirror)

    def scales(self, body, edges, halfwidth, back=False, slope=0.5):
        """Overlapping V plates on the front (or back) of `body`: each plate steps out towards its lower edge,
        which carries one unbroken lilac line. `edges` = the V tips on the middle line, top to bottom."""
        vs, du = self.v[0, 0, :], np.abs(self.u[:, 0, 0] - self.cx)
        for x in range(body.shape[0]):
            for z in range(body.shape[2]):
                v = float(vs[z])
                if du[x] > np.interp(v, *halfwidth):
                    continue
                shift = int(round(float(du[x]) / self.p * slope))           # whole voxels: clean steps
                zz = z - shift
                rows = [int((self.ground - e) // self.p) for e in edges]
                k = next((i for i, r in enumerate(rows) if r <= zz), None)
                line = body[x, :, z]
                if k is None or not line.any():
                    continue
                d = zz - rows[k]                                            # voxels above the lower edge
                out, tone = (1, LILAC) if d == 0 else (1, BODY) if d == 1 else (0, BODY)
                if k and rows[k - 1] - zz == 1:
                    out, tone = 0, BODY_D                                   # shadow under the plate above
                y = line.shape[0] - 1 - int(line[::-1].argmax()) if back else int(line.argmax())
                ys = slice(y, y + out + 1) if back else slice(y - out, y + 1)
                self.V[x, ys, z] = True
                self.C[x, ys, z] = tone

    # ── one tentacle: a curve in (radius from the body axis, height) turned to the angle `az` from the front ──
    def arm_frame(self, az):
        a = math.radians(az)
        du, ds = self.u - self.cx, self.s - self.axis
        return du * -math.sin(a) + ds * -math.cos(a), du * math.cos(a) + ds * -math.sin(a)

    @staticmethod
    def spline(pts, step=8):
        p = [pts[0]] + list(pts) + [pts[-1]]
        out = []
        for i in range(len(p) - 3):
            p0, p1, p2, p3 = (np.array(q, float) for q in p[i:i + 4])
            for k in range(step):
                t = k / step
                out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                  + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
        out.append(np.array(p[-2], float))
        return out

    def ribbon(self, r, lat, up, pts):
        """pts = (r, h, half width, half thickness). Returns mask, t (0 root .. 1 tip), signed normal distance
        (negative = underside, on an upturned tip the outer face) and sideways offset."""
        line = self.spline(pts)
        best, t_at = np.full(self.V.shape, 1e9), np.zeros(self.V.shape)
        normal, inside = np.zeros(self.V.shape), np.zeros(self.V.shape, bool)
        for i, (a, b) in enumerate(zip(line, line[1:])):
            dr, dh = b[0] - a[0], b[1] - a[1]
            length = math.hypot(dr, dh)
            if length < 1e-6:
                continue
            t = np.clip(((r - a[0]) * dr + (up - a[1]) * dh) / length ** 2, 0, 1)
            er, eh = r - a[0] - t * dr, up - a[1] - t * dh
            d = np.hypot(er, eh)
            wide = a[2] + (b[2] - a[2]) * t
            thick = a[3] + (b[3] - a[3]) * t
            hit = (np.abs(lat) / wide) ** 4 + (d / thick) ** 4 <= 1.0
            inside |= hit
            closer = d < best
            best = np.where(closer, d, best)
            t_at = np.where(closer, (i + t) / (len(line) - 1), t_at)
            side = np.sign(-dh * er + dr * eh)
            normal = np.where(closer, d * side / thick, normal)
        return inside, t_at, normal, lat

    # ── fine details (suckers, tentacle eyes): small tiles laid onto an arm, smaller than a body voxel ──
    def along(self, pts):
        """The arm's centre curve sampled: (arclength, point (r, h, w, th), unit tangent (dr, dh), t)."""
        line, run, out = self.spline(pts, 24), 0.0, []
        for i, (a, b) in enumerate(zip(line, line[1:])):
            d = b[:2] - a[:2]
            length = float(np.hypot(*d))
            if length < 1e-6:
                continue
            out.append((run, a, d / length, i / (len(line) - 1)))
            run += length
        return out

    def tile(self, az, s0, mirror, r, up, lat, tan, out, half_l, half_t, n0, n1, colour):
        """One block on the arm: centred at curve point (r, up) with sideways offset lat; it reaches from n0 to
        n1 along `out` (the surface normal in the (r, h) plane) and +-half sizes sideways and along the curve."""
        a = math.radians(az)
        radial = np.array((-math.sin(a), -math.cos(a), 0.0))
        side = np.array((math.cos(a), -math.sin(a), 0.0))
        T = radial * tan[0] + np.array((0, 0, tan[1]))
        N = radial * out[0] + np.array((0, 0, out[1]))
        base = np.array((0.0, s0 - self.nose, 0.0)) + radial * r + np.array((0, 0, up)) + side * lat
        corners = []
        for dl, dt, dn in ((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            q = base + side * dl * half_l + T * dt * half_t + N * (n1 if dn else n0)
            corners.append(q / self.p)                                  # (X, Y, Z) in voxels
        self.deco.append((self.fam, np.array(corners), colour))
        if mirror:
            self.deco.append((self.fam_m, np.array(corners) * (-1, 1, 1), colour))

    def suckers(self, pts, az, tip_from, size, gap, count=3, s0=None, mirror=True):
        """Two columns of square suckers (light ring, dark heart) on the outer face of the upturned tip."""
        s0 = self.axis if s0 is None else s0
        step, rows = size * 1.3, []
        for run, pt, tan, t in self.along(pts):
            if len(rows) >= count or t > 0.94:
                break
            if t < tip_from or tan[1] < 0.3 or pt[1] < size:            # only the rising part of the tip
                continue
            if not rows or run >= rows[-1][0] + step:
                rows.append((run, pt, tan))
        for _run, pt, tan in rows:
            out = (tan[1], -tan[0])                                     # underside = outer face of the tip
            face = pt[3] + 0.7 * self.p                                 # flat pad above the voxel steps
            self.tile(az, s0, mirror, pt[0], pt[1], 0.0, tan, out, gap + size / 2 + 2, step / 2 + 1.5,
                      pt[3] - self.p, face, LILAC)
            edge = (-0.5, -0.21, 0.21, 0.5)                             # a wide hole in the middle
            for side in (-1, 1):
                for i in range(3):
                    for j in range(3):
                        cx, cy = (edge[i] + edge[i + 1]) / 2 * size, (edge[j] + edge[j + 1]) / 2 * size
                        hx, hy = (edge[i + 1] - edge[i]) / 2 * size, (edge[j + 1] - edge[j]) / 2 * size
                        heart = i == 1 and j == 1
                        self.tile(az, s0, mirror, pt[0] + tan[0] * cy, pt[1] + tan[1] * cy, side * gap + cx, tan,
                                  out, hx, hy, face - 1.0, face + (0.3 if heart else 0.45 * self.p),
                                  h('341a58') if heart else h('b488dc'))
    def arm_eye(self, pts, az, r0, cell):
        """Upright diamond eye on the upper face of an arm, where the curve passes radius r0."""
        run0 = next(run for run, pt, _t, _u in self.along(pts) if pt[0] >= r0)
        rows = ('.L.', 'LWL', 'LDL', 'LDL', 'LWL', '.L.')
        tones = {'L': LILAC_L, 'W': h('d2baf4'), 'D': PUPIL}
        samples = self.along(pts)
        for j, row in enumerate(rows):
            run = run0 + (j - (len(rows) - 1) / 2) * cell
            pt, tan = next(((p, d) for r, p, d, _u in samples if r >= run), (samples[-1][1], samples[-1][2]))
            out = (-tan[1], tan[0])
            for i, c in enumerate(row):
                if c != '.':
                    self.tile(az, self.axis, True, pt[0], pt[1], (i - 1) * cell, tan, out, cell / 2, cell / 2 + 0.6,
                              pt[3] - 1.6 * self.p, pt[3] + 0.8 * self.p, tones[c])
    def tentacles(self, pts, tip_from=0.55, eye=None, sucker=(15, 11), angles=(22.5, 67.5, 112.5, 157.5)):
        """Eight arms (four mirrored): navy skin, lilac underside, sucker grid on the upturned tip."""
        up = self.ground - self.v
        for i, az in enumerate(angles):
            r, lat = self.arm_frame(az)
            m, t, n, lat = self.ribbon(r, lat, up, pts)
            m &= (r > 0) & (up > 0)
            self.add(self.mirror(m), BODY)
            under = m & (n < -0.35)
            self.paint(self.mirror(under), LILAC)
            tip = under & (t > tip_from)
            self.paint(self.mirror(tip), LILAC_D)
            line = self.spline(pts, 24)
            a = math.radians(az)
            for side, sign, part, along in (('l', -1, m, t), ('r', 1, m[::-1], t[::-1])):
                for name, sel, at in ((f't{i}{side}', along <= 0.55, line[0]),
                                      (f't{i}{side}_tip', along > 0.55, line[int(0.55 * (len(line) - 1))])):
                    self.L[part & sel] = self.lab(name)
                    self.pivot[name] = (256 + sign * math.sin(a) * at[0], self.axis - math.cos(a) * at[0],
                                        self.ground - at[1])
                    self.turn[name] = (sign * math.sin(a), -math.cos(a))        # outward direction in (x, y)
            self.fam, self.fam_m = (f't{i}l', f't{i}l_tip'), (f't{i}r', f't{i}r_tip')
            self.suckers(pts, az, tip_from, *sucker)
            if eye is not None:
                self.arm_eye(pts, az, *eye)
        self.part('body')

    def patch_blobs(self, part, blobs):
        """The soft lighter-purple mottling of the sheets: (u, s, v, ru, rs, rv), one side only."""
        for u, s, v, ru, rs, rv in blobs:
            self.paint(part & self.ell(u, s, v, ru, rs, rv, 2.0), PATCH)

    def disc(self, u, s, v, ru, rs, rv, part_colour=BODY):
        """Raised round plate (the terraced circles on head sides)."""
        m = self.ell(u, s, v, ru, rs, rv, 2.2)
        self.add2(m, part_colour)

    def front_art(self, top, col, art, tones, sides=(-1, 1), lift=0, plane=None):
        k = 6.0 / self.p                                                    # art is drawn in 6 px cells
        if k > 1:
            art = tuple(''.join(art[int((r + 0.5) / k)][int((c + 0.5) / k)] for c in range(int(round(len(art[0]) * k))))
                        for r in range(int(round(len(art) * k))))
            col, lift = int(round(col * k)), int(round(lift * k))
        self.pix(top, col, art, tones, sides=sides, lift=lift, plane=plane)

    def side_rings(self, s, v, radii, tone):
        """Terraced circles on the head sides: each ring lifts the surface by one voxel, following the curve."""
        for r in radii:
            circle = (self.s - s) ** 2 + (self.v - v) ** 2 < r * r
            out = np.zeros(self.V.shape, bool)
            for k, sign in ((1, 1), (-1, -1)):
                out |= np.roll(self.V, k, axis=0) & (sign * (self.u - self.cx) > 40)
            self.add(out & circle & ~self.V, tone)

    def flat_field(self, top, col, rows, cols, deep=0.6):
        """Level the face under one pair of eyes, so the pixel art is not broken over voxel steps."""
        k_ = 6.0 / self.p                                                   # given in 6 px cells, like the art
        if k_ > 1:
            col, rows, cols = int(round(col * k_)), int(round(rows * k_)), int(round(cols * k_))
        z_top = int((self.ground - top - self.p / 2) // self.p)
        k = np.floor(np.abs(self.u - self.cx) / self.p)
        z = np.floor((self.ground - self.v) / self.p)
        field = (k >= col) & (k < col + cols) & (z <= z_top) & (z > z_top - rows)
        x0 = int(self.X[0, 0, 0] - 0.5)
        line = self.V[col + int(cols * deep) - x0, :, z_top - rows // 2]
        depth = int(line.argmax())
        y = np.arange(self.V.shape[1])[None, :, None]
        self.V[field & (y < depth)] = False
        self.add(field & (y >= depth) & (y < depth + 4), BODY)
        return float(self.s[0, depth, 0])                                    # pixel depth of the flat face

    def back_fin(self, web, rays):
        """Sail on the spine: ribs two voxels thick, between them a thin skin of half-size voxels.
        `web` = side-view outline, `rays` = (s0, v0, s1, v1), drawn as straight voxel stair lines."""
        thin = np.abs(self.u - self.cx) <= 1.0 * self.p
        ys = np.round((self.s - self.nose) / self.p - 0.5)
        zs = np.round((self.ground - self.v) / self.p - 0.5)
        for s0, v0, s1, v1 in rays:
            y0, z0 = round((s0 - self.nose) / self.p - 0.5), round((self.ground - v0) / self.p - 0.5)
            y1, z1 = round((s1 - self.nose) / self.p - 0.5), round((self.ground - v1) / self.p - 0.5)
            rise = zs - (z0 + np.floor((ys - y0) * (z1 - z0) / (y1 - y0) + 0.5))
            line = thin & (ys >= y0) & (ys <= y1) & (rise == 0)
            self.paint(line, BODY_L)
            self.add(line & ~self.V, BODY_L)
        # skin: half voxels, half a voxel wide, only where no whole voxel already sits
        taken = (self.V & thin).any(axis=0)                                   # (y, z) used by body or ribs
        y_at, z_at = ys[0, :, 0].astype(int), zs[0, 0, :].astype(int)
        used = {(y, z) for i, y in enumerate(y_at) for k, z in enumerate(z_at) if taken[i, k]}
        ss, vs = [p[0] for p in web], [p[1] for p in web]
        half = 0.5
        for iy in range(int((min(ss) - self.nose) / self.p / half), int((max(ss) - self.nose) / self.p / half) + 1):
            for iz in range(int((self.ground - max(vs)) / self.p / half), int((self.ground - min(vs)) / self.p / half) + 1):
                yc, zc = (iy + 0.5) * half, (iz + 0.5) * half
                s, v = self.nose + yc * self.p, self.ground - zc * self.p
                inside, j = False, len(web) - 1
                for i in range(len(web)):
                    (xi, yi), (xj, yj) = web[i], web[j]
                    if yi != yj and (yi > v) != (yj > v) and s < (xj - xi) * (v - yi) / (yj - yi) + xi:
                        inside = not inside
                    j = i
                if not inside or (int(math.floor(yc)), int(math.floor(zc))) in used:
                    continue
                corners = [(dx * 0.25, (iy + dy) * half, (iz + dz) * half)
                           for dz in (0, 1) for dx, dy in ((-1, 0), (1, 0), (1, 1), (-1, 1))]
                self.deco.append((self.fam, np.array(corners), h('9a6cc4')))


INKS = {'k': INK, 'd': DIM, 'p': EYE_P, 'w': EYE_W, 'x': PUPIL, 'W': WHITE}


# ─────────────────────────── stage 1 ───────────────────────────
def stage1():
    m = Octo(pitch=8.6, ground=471, nose=549, axis=776)
    m.tentacles([(30, 100, 27, 30), (72, 66, 25, 26), (112, 30, 23, 21), (152, 18, 22, 18), (190, 22, 22, 16),
                 (211, 46, 21, 14), (214, 74, 20, 13), (201, 98, 18, 11), (181, 94, 14, 9)], tip_from=0.6, sucker=(12, 8.5, 4))
    m.mark('legs')
    m.add(m.ell(256, 776, 392, 58, 58, 42, 2.4), BODY)                       # hub
    neck = m.ell(256, 778, 356, 64, 62, 30, 2.6)
    m.add(neck, BODY_D)
    m.mark('body')
    head = m.ell(256, 782, 218, 148, 132, 126, 2.15)
    m.part('head')
    m.pivot['head'] = (256, 778, 345)
    m.add(head, BODY)
    m.side_rings(790, 235, (56, 30), BODY)
    side = head & False
    crown = m.ell(256, 782, 97, 56, 52, 12, 2.6)
    m.add(crown, BODY_L)
    # little snout
    m.cone((256, 672, 252), (256, 644, 262), 31, 22, BODY_L, mirror=False)
    # horns
    for sign in (-1, 1):
        m.horn([(256 + sign * 90, 735, 130), (256 + sign * 112, 724, 102), (256 + sign * 117, 718, 66)],
               [30, 19, 7], mirror=False)
    whole = head | (m.V & (np.abs(m.u - 256) > 120) & (m.v < 330))
    m.patch_blobs(whole, [(352, 800, 160, 66, 90, 46), (362, 760, 200, 42, 60, 30), (162, 850, 150, 30, 60, 30)])
    skin = m.s < 700
    # third eye
    before = m.C.copy()
    m.front_art(143, 0, ('ppp...',                                           # pointed eye: ring round a dark heart
                         'wwpp..',
                         'pwwpp.',
                         'xpwwpp',
                         'pwwpp.',
                         'wwpp..',
                         'ppp...'), INKS)
    m.third = (m.C != before).any(-1)
    # big baby eyes
    m.flat_field(207, 5, 7, 6)
    before = m.C.copy()
    m.front_art(207, 5, ('.kkkk.',
                         'kkkkkk',
                         'kkkkkk',
                         'kkkkkk',
                         'kkkkkk',
                         'dkkkkd',
                         '.dddd.'), INKS)
    m.front_art(216, 8, ('WW', 'WW'), INKS, sides=(-1,))                     # one glint, same side on both
    m.front_art(216, 6, ('WW', 'WW'), INKS, sides=(1,))
    m.eyes = (m.C != before).any(-1)
    m.front_art(284, 0, ('kk', 'k.'), INKS)                                  # tiny open mouth under the snout
    m.front_art(170, 14, ('p',), {'p': LILAC})                               # freckles
    m.mark('head')
    return m


# ─────────────────────────── stage 2 ───────────────────────────
def stage2():
    m = Octo(pitch=6.4, ground=488, nose=565, axis=764)
    m.tentacles([(22, 145, 17, 19), (54, 108, 16, 17), (88, 62, 16, 15), (124, 24, 16, 13), (166, 13, 16, 12),
                 (199, 23, 16, 11), (214, 55, 15, 10), (207, 83, 13, 8.5), (189, 89, 10, 7), (176, 74, 8, 6)],
                tip_from=0.6, eye=(66, 6.5), sucker=(10, 6.8, 4))
    m.mark('legs')
    # torso: hips, slim waist, broad chest
    m.add(m.ell(256, 764, 345, 45, 46, 34, 2.4), BODY)
    waist = m.ell(256, 760, 318, 32, 29, 36, 2.6)
    chest = m.ell(256, 758, 272, 50, 36, 40, 2.3)
    shoulders = m.ell(256, 762, 255, 62, 27, 19, 2.2)
    m.add(waist | chest | shoulders, BODY)
    pec = m.ell(234, 729, 267, 22, 16, 19, 2.0)
    m.add2(pec, BODY)
    front = m.V & (m.s < 742)
    du = np.abs(m.u - 256)
    under = 267 + 19 * np.sqrt(np.clip(1 - ((du - 22) / 23) ** 2, 0, 1))       # curved edge below each swelling
    m.paint(front & (du < 44) & (np.abs(m.v - under) < m.p * 0.7), BODY_D)
    for x in np.nonzero(du[:, 0, 0] < m.p)[0]:                                  # groove down the middle
        for z in np.nonzero((m.v[0, 0, :] > 250) & (m.v[0, 0, :] < 304))[0]:
            line = front[x, :, z]
            if line.any():
                y = int(line.argmax())
                m.V[x, y, z] = False
                m.C[x, y + 1, z] = BODY_D
    m.paint(front & (du > 6) & (du < 40) & (m.v > 250) & (m.v < 264), BODY_L)               # light on top
    m.paint(front & (du < 19) & (m.v > 318) & (m.v < 352), h('48407a'))
    neck = m.seg(m.pt(256, 766, 245), m.pt(256, 772, 205), 24 / m.p, 24 / m.p)[0]
    m.add(neck, BODY_D)
    # arms: two tentacles curling upward, the right one a little higher
    for sign, path in ((-1, [(44, 216), (70, 180), (93, 161), (121, 163), (137, 188), (135, 218), (128, 243),
                             (141, 257), (153, 247)]),
                       (1, [(44, 216), (66, 182), (90, 166), (122, 165), (145, 187), (145, 213), (130, 232),
                            (128, 254), (143, 266), (174, 249)])):
        n = len(path)
        pts = []
        for i, (off, up) in enumerate(path):
            t = i / (n - 1)
            pts.append((off, up, float(np.interp(t, (0, 0.55, 1), (18, 16, 6))),
                        float(np.interp(t, (0, 0.4, 1), (17, 11, 5)))))
        r = (m.u - 256) * sign
        arm, t, nrm, lat = m.ribbon(r, m.s - 760, m.ground - m.v, pts)
        arm &= r > 30
        side = 'l' if sign < 0 else 'r'
        line = m.spline(pts, 8)
        for name, at in ((f'ua_{side}', line[0]), (f'fa_{side}', line[int(0.42 * (len(line) - 1))])):
            m.pivot[name] = (256 + sign * at[0], 760, m.ground - at[1])
        free = arm & ~m.V
        m.add(arm, BODY)
        m.L[arm & ~free] = 0                                                # the root stays with the chest
        m.L[free & (t <= 0.42)] = m.lab(f'ua_{side}')
        m.L[free & (t > 0.42)] = m.lab(f'fa_{side}')
        under = arm & (nrm < -0.2)
        m.paint(under, LILAC)
        m.paint(under & (t > 0.3), LILAC_D)
        m.fam = m.fam_m = (f'ua_{side}', f'fa_{side}')
        m.suckers(pts, -90 * sign, 0.38, 9.5, 6.0, count=5, s0=760, mirror=False)
    m.part('body')
    m.back_fin([(784, 236), (828, 232), (860, 222), (842, 250), (862, 262), (842, 278), (860, 296), (838, 306),
                (850, 328), (826, 324), (822, 354), (802, 340), (780, 300)],
               [(788, 250, 862, 221), (788, 270, 866, 261), (788, 292, 864, 296), (788, 310, 854, 329),
                (788, 322, 824, 354)])
    m.mark('body')
    # head: big back skull, pointed face
    skull = m.ell(256, 802, 140, 78, 88, 72, 1.95)          # round, no flat caps
    face = m.ell(256, 746, 164, 68, 44, 52, 2.0)
    jaw = m.seg(m.pt(256, 742, 170), m.pt(256, 732, 214), 46 / m.p, 17 / m.p)[0]
    head = skull | face | jaw
    m.part('head')
    m.pivot['head'] = (256, 768, 228)
    m.add(head, BODY)
    r2 = ((m.u - 256) / 76) ** 2 + ((m.v - 154) / 64) ** 2                  # gently domed face, never a flat box
    front = 698 + 34 * r2 ** 1.3                                             # centre 698, rim two, three voxels back
    col = np.floor(np.abs(m.u - 256) / m.p)                                  # each eye sits on one flat field
    row = (m.ground - 146 - m.p / 2) // m.p - np.floor((m.ground - m.v) / m.p)
    eye = (col >= 3) & (col < 10) & (row >= 0) & (row < 7)
    flat = 698 + 34 * ((9.0 * m.p / 76) ** 2 + ((146 + 3.5 * m.p - 154) / 64) ** 2) ** 1.3
    front = np.where(eye, flat, front)
    dome = front < 744
    m.V[dome & (m.s < front)] = False
    round_off = m.ell(256, 752, 154, 78, 62, 68, 2.0)                       # sides and top stay round
    m.add(dome & (m.s >= front) & (m.s < 750) & round_off, BODY)
    for r, tone in ((34, BODY_L), (18, BODY_L)):                              # side rings that follow the curve
        circle = (m.s - 815) ** 2 + (m.v - 140) ** 2 < r * r
        out = np.zeros(m.V.shape, bool)
        for k, sign in ((1, 1), (-1, -1)):
            out |= np.roll(m.V, k, axis=0) & (sign * (m.u - 256) > 40)
        m.add(out & circle & ~m.V, tone)
    # hooked nose: one smooth, round, tapering curve
    bare, keep = m.V.copy(), m.L.copy()
    m.part('trunk')
    m.pivot['trunk'] = (256, 712, 168)
    m.limb([(256, 720, 166), (256, 690, 177), (256, 673, 195), (256, 674, 215)], 26.0, 13.0, BODY_L)
    m.L[bare] = keep[bare]
    m.part('head')
    for sign in (-1, 1):
        m.horn([(256 + sign * 40, 766, 92), (256 + sign * 48, 770, 64), (256 + sign * 48, 790, 38),
                (256 + sign * 46, 804, 26)], [15, 11, 7, 4], mirror=False)
        m.horn([(256 + sign * 64, 766, 112), (256 + sign * 80, 752, 90), (256 + sign * 90, 742, 68)],
               [14, 9, 4], mirror=False)
    m.patch_blobs(head, [(317, 800, 105, 40, 60, 40), (322, 830, 145, 34, 50, 26), (192, 790, 100, 24, 40, 24)])
    before = m.C.copy()
    m.front_art(108, 0, ('pp...',                                            # flat in the forehead, not sticking out
                         'wwp..',
                         'pwwp.',
                         'xpwwp',
                         'pwwp.',
                         'wwp..',
                         'pp...'), INKS)
    m.third = (m.C != before).any(-1)
    before = m.C.copy()
    m.front_art(146, 3, ('.....kk',                                          # brow rises outwards
                         '...kkkk',
                         'kkkkkWk',
                         'kkkkWWk',
                         'kWkkWWk',
                         '.kkkkWk',
                         '..dddd.'), INKS)
    m.eyes = (m.C != before).any(-1)
    m.front_art(184, 4, ('...kk', '..kk.', 'kkk..'), INKS)                          # sly smile
    m.mark('head')
    return m


# ─────────────────────────── stage 3 ───────────────────────────
def inside_poly(x, y, pts):
    """Point-in-polygon for voxel coordinates, for outlines traced off the sheet."""
    hit = np.zeros(x.shape, bool)
    j = len(pts) - 1
    for i in range(len(pts)):
        (xi, yi), (xj, yj) = pts[i], pts[j]
        if yi != yj:
            hit ^= ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi) + xi)
        j = i
    return hit


def claw(m, path, radii):
    """One tapering claw built from the model's own voxels: a stair-stepped hook in a single tone, without tiles or
    dark joints. path = (u, s, v) pixel points, radii = half width at each point."""
    pts = [np.array((u, s, v), float) for u, s, v in path]
    pts = [pts[0] + (p - pts[0]) * 0.86 for p in pts]                          # a little shorter than traced
    mask = np.zeros(m.V.shape, bool)
    for p0, p1, r0, r1 in zip(pts, pts[1:], radii, radii[1:]):
        for f in np.linspace(0, 1, 12):
            c, r = p0 + (p1 - p0) * f, max(r0 + (r1 - r0) * f, 3.0)
            mask |= (m.u - c[0]) ** 4 + (m.s - c[1]) ** 4 + (m.v - c[2]) ** 4 <= (r * 0.94) ** 4       # squarish
    tone = CLAW
    m.add(mask, tone)
    m.paint(mask, tone)


def arm(m, sign):
    """One arm from the shoulder to the claws, built in space (off = distance from the middle, s = depth, v = pixel
    height) from the front, side and top views: round upper arm, squared gauntlet running forward and down with two
    long lilac bars on its outer face, a broad flat hand, two curved fingers and a short thumb."""
    off = (m.u - 256) * sign
    pos = np.stack((off, m.s + 0 * off, -m.v + 0 * off), axis=-1)

    def vec(p):
        return np.array((p[0], p[1], -p[2]), float)

    def unit(x):
        return x / np.linalg.norm(x)

    def frame(p0, p1):
        a = unit(vec(p1) - vec(p0))
        o = unit(np.array((1.0, 0, 0)) - a * a[0])                           # outwards
        n = np.cross(a, o)
        n = n if n[2] > 0 else -n                                            # up
        d = pos - vec(p0)
        return a, o, n, d @ a, d @ o, d @ n, np.linalg.norm(vec(p1) - vec(p0))

    def fill(mask, tone):
        m.add(mask, tone)
        m.paint(mask, tone)

    def ball(p, r):
        return ((pos - vec(p)) ** 2).sum(-1) <= r * r

    shoulder, elbow, wrist, knuckle = (102, 773, 244), (137, 787, 290), (170, 725, 320), (171, 699, 340)
    side = 'l' if sign < 0 else 'r'
    m.part(f'ua_{side}')
    m.pivot[f'ua_{side}'] = (256 + sign * shoulder[0], shoulder[1], shoulder[2])
    m.pivot[f'fa_{side}'] = (256 + sign * elbow[0], elbow[1], elbow[2])
    for p0, p1, r0, r1 in (((80, 768, 232), shoulder, 26, 28), (shoulder, elbow, 27, 23)):      # upper arm
        a, o, n, t, q, r, length = frame(p0, p1)
        rad = r0 + (r1 - r0) * np.clip(t / length, 0, 1) + 2.5 * np.sin(np.clip(t / length, 0, 1) * np.pi)
        fill((t >= 0) & (t <= length) & (np.hypot(q, r) <= rad), BODY)
    fill(ball(shoulder, 28), BODY)
    fill(ball(elbow, 24), BODY)

    side = 'l' if sign < 0 else 'r'
    m.part(f'fa_{side}')
    a, o, n, t, q, r, length = frame(elbow, wrist)                            # gauntlet
    rad = 25 + 5 * np.clip(t / length, 0, 1)
    fill((t >= 0) & (t <= length) & ((np.abs(q) / rad) ** 4 + (np.abs(r) / rad) ** 4 <= 1), BODY)
    cuff = (t >= length - 18) & (t <= length - 4) & ((np.abs(q) / (rad + 5)) ** 4 + (np.abs(r) / (rad + 5)) ** 4 <= 1)
    fill(cuff, BODY)
    m.paint(cuff & (t >= length - 15) & (t <= length - 7), LILAC)
    side, up = o, n
    o, n = unit(side + 1.7 * up), unit(up - 1.7 * side)                                  # the shield sits on the upper outer edge
    q, r = (pos - vec(elbow)) @ o, (pos - vec(elbow)) @ n
    face = (q >= rad - 4) & (q <= rad + 6)                                    # one voxel out of the outer face
    plate = face & (r >= 12) & (r <= rad + 4) & (t >= 6) & (t <= length - 13)
    fill(plate, BODY)
    m.paint(plate & (t > length - 20), LILAC)
    ix, iz = m.X[:, 0, 0], m.Z[0, 0, :]
    for lift, t0, t1 in ((8, -16, length - 11), (-17, -10, length - 14)):      # two clean stair bars, 3 x 3 voxels
        ends = [vec(elbow) + a * tt + o * (rad_ + 4) + n * lift for tt, rad_ in ((t0, 25), (t1, 30))]
        p0, p1 = sorted(ends, key=lambda e: e[1])
        for iy, depth in enumerate(m.s[0, :, 0]):
            if not p0[1] <= depth <= p1[1]:
                continue
            f = (depth - p0[1]) / (p1[1] - p0[1])
            c = p0 + (p1 - p0) * f
            half = 1 if min(f, 1 - f) > 0.1 else 0                                # pointed ends
            x = int(np.argmin(np.abs(ix - sign * c[0] / m.p)))
            z = int(np.argmin(np.abs(iz - (m.ground + c[2]) / m.p)))
            bar = np.zeros(m.V.shape, bool)
            bar[x - 1:x + 2, iy, z - half:z + half + 1] = True
            fill(bar, LILAC)

    def at(tt, qq, rr):
        x = vec(elbow) + a * tt + o * qq + n * rr
        return (256 + sign * x[0], x[1], -x[2])
    for tt, rise, rr in ((12, 17, 7), (32, 13, 6)):                           # spikes on the plate's top edge
        m.spike([at(tt, 26, 23), at(tt - 4, 29, 23 + rise * 0.6), at(tt - 11, 30, 23 + rise)], rr, rings=2)

    a, o, n, t, q, r, length = frame(wrist, knuckle)                          # broad flat hand
    wide = 30 + 9 * np.clip(t / length, 0, 1)
    palm = (t >= -4) & (t <= length + 3) & ((np.abs(q) / wide) ** 2.6 + (np.abs(r) / 17) ** 2.6 <= 1)
    fill(palm, BODY)
    m.paint(palm & (r < -5), h('4a2f74'))                                     # violet underside

    def P(p):
        return (256 + sign * p[0], p[1], p[2])
    for path, radii in ((((192, 696, 333), (203, 681, 344), (205, 670, 358), (197, 667, 371)),
                         (8.8, 7.8, 6.0, 3.0)),
                        (((184, 712, 345), (194, 704, 361), (192, 699, 376), (182, 698, 388)),
                         (8.8, 7.8, 6.0, 3.0)),
                        (((143, 701, 339), (138, 691, 351), (146, 684, 360)), (8.4, 6.6, 3.0))):
        fill(ball(path[0], 9.0), BODY)                                       # knuckle
        claw(m, [P(x) for x in path], radii)


def stage3():
    m = Octo(pitch=4.0, ground=498, nose=594, axis=768)          # fine voxels, as on the sheets
    m.tentacles([(24, 150, 22, 23), (56, 112, 21, 22), (92, 66, 20, 18), (130, 32, 18, 14), (172, 20, 18, 13),
                 (206, 34, 18, 11), (222, 66, 17, 9), (215, 93, 14, 7), (196, 98, 11, 6), (182, 82, 8, 5)],
                tip_from=0.6, eye=(68, 7), sucker=(10.5, 7, 4))
    m.mark('legs')
    m.add(m.ell(256, 768, 350, 40, 40, 34, 2.4), BODY)
    waist = m.ell(256, 764, 318, 42, 36, 40, 2.6)
    chest = m.ell(256, 760, 264, 78, 50, 52, 2.6)
    back = m.ell(256, 778, 240, 62, 44, 40, 2.4)
    torso = waist | chest | back
    m.add(torso, BODY)
    pec = m.ell(225, 716, 252, 34, 18, 26, 2.4)
    m.add2(pec, BODY)
    core = m.V & torso                                                      # the plates sit on the torso only
    neck = m.seg(m.pt(256, 766, 225), m.pt(256, 766, 190), 30 / m.p, 28 / m.p)[0]
    m.add(neck, BODY_D)
    for sign in (-1, 1):
        bare, keep = m.V.copy(), m.L.copy()
        arm(m, sign)
        m.L[bare] = keep[bare]                                              # what was torso stays torso
    m.part('body')
    m.back_fin([(796, 222), (844, 218), (882, 208), (864, 240), (884, 256), (862, 274), (884, 294), (860, 304),
                (872, 330), (846, 324), (840, 352), (818, 338), (790, 300)],
               [(800, 238, 884, 208), (800, 262, 888, 255), (800, 288, 888, 295), (800, 308, 876, 331),
                (800, 322, 842, 353)])
    # chest and back armour
    m.scales(core, [306, 332, 358], ([225, 262, 300, 345, 365], [74, 74, 62, 42, 36]))
    m.scales(core, [284, 332], ([215, 262, 300, 345, 365], [70, 72, 60, 42, 36]), back=True,
             slope=0.3)
    # pauldrons traced off the sheet: the front outline, the pointed roof of the side view and the six-sided
    # footprint of the top view cut one solid; a lilac rim, an eye socket in front and behind
    FRONT = [(68, 216), (77, 196), (84, 184), (116, 184), (134, 196), (148, 214), (144, 224), (156, 236),
             (166, 240), (166, 245), (68, 245)]
    for sign in (-1, 1):
        off = (m.u - 256) * sign
        ds = np.abs(m.s - 774)
        roof = np.interp(ds, (0, 18, 33, 44, 52), (180, 188, 197, 209, 222))
        reach = np.interp(ds, (0, 19, 39, 52), (166, 160, 132, 108))
        solid = inside_poly(off, m.v, FRONT) & (ds <= 52) & (off <= reach) & (m.v >= roof)
        m.add(solid, BODY)
        m.paint(solid, BODY)
        top = solid.copy()
        top[:, :, :-1] &= ~solid[:, :, 1:]                                      # uppermost voxel of each column
        face = np.zeros_like(solid)                                            # front and back face of the plate
        face[:, 1:, :] |= solid[:, 1:, :] & ~solid[:, :-1, :]
        face[:, :-1, :] |= solid[:, :-1, :] & ~solid[:, 1:, :]
        below = np.zeros_like(solid)
        below[:, :, :-1] = top[:, :, 1:]
        m.paint(face & (top | below) & (off >= 70), LILAC)                     # the rim along the roof
        brim = (off >= 70) & (off <= reach + 4) & (ds <= 54) & (np.abs(m.v - 242) <= m.p * 0.5)
        m.add(brim, BODY)
        m.paint(brim, BODY)
        m.paint(brim & ((ds > 47) | (off > reach - 3)), LILAC)
        d = np.maximum(np.maximum(np.abs(off - 90), np.abs(m.v - 227)),
                       (np.abs(off - 90) + np.abs(m.v - 227)) * 0.72)
        for lo, hi, face, out in ((714, 744, 714, -1), (804, 832, 832, 1)):     # front and back socket
            sock = (d <= 22) & (m.s >= lo) & (m.s <= hi)
            m.add(sock, h('6c4296'))
            m.paint(sock, h('6c4296'))
            for i in range(-6, 6):                                             # a flat fine-tiled eye on its face
                for j in range(-6, 6):
                    du, dv = (i + 0.5) * 3.0, (j + 0.5) * 3.0
                    rr = max(abs(du), abs(dv), (abs(du) + abs(dv)) * 0.72)
                    if rr > 17:
                        continue
                    tone = PUPIL if rr <= 5 else EYE_W if rr <= 12 else EYE_P
                    x0, x1 = (sign * 90 + du - 1.5) / m.p, (sign * 90 + du + 1.5) / m.p
                    z0, z1 = (m.ground - 227 - dv - 1.5) / m.p, (m.ground - 227 - dv + 1.5) / m.p
                    y0, y1 = sorted(((face - m.nose) / m.p, (face + out * 4.0 - m.nose) / m.p))
                    corners = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
                    m.deco.append((m.fam, np.array(corners), tone))
        for pts, r0 in (([(110, 192), (119, 176), (125, 158), (127, 139)], 11),
                        ([(134, 214), (150, 204), (162, 194), (163, 180)], 9),
                        ([(75, 206), (74, 194), (76, 184), (81, 174)], 7)):
            m.spike([(256 + sign * o, 774, v) for o, v in pts], r0)
    boss = np.hypot(m.u - 256, m.v - 292)                                   # chest eye on its own raised boss
    m.add((boss <= 29) & (m.s >= 696) & (m.s <= 720), LILAC)
    m.add((boss <= 23) & (m.s >= 696) & (m.s <= 720), BODY)
    m.front_art(274, 0, ('pp..', 'wwp.', 'xwwp', 'xwwp', 'wwp.', 'pp..'), INKS)     # chest eye
    m.mark('body')
    skull = m.ell(256, 798, 134, 78, 88, 70, 2.0)
    face = m.ell(256, 740, 160, 72, 44, 54, 2.3)
    jaw = m.seg(m.pt(256, 738, 165), m.pt(256, 734, 205), 50 / m.p, 22 / m.p)[0]
    head = skull | face | jaw
    m.part('head')
    m.pivot['head'] = (256, 768, 214)
    m.add(head, BODY)
    m.side_rings(812, 136, (36, 20), BODY_L)
    bare = m.V.copy()
    # the face has the trunk only: a narrow hooked nose bowing far forward
    TRUNK = [(718, 166), (700, 170), (688, 176), (676, 183), (665, 193), (657, 204), (654, 215), (655, 228),
             (660, 237), (669, 241), (674, 234), (677, 222), (682, 212), (692, 207), (706, 208), (718, 204)]
    half = np.interp(m.v, (166, 190, 218, 230, 241), (13, 15, 15, 11, 8))     # even taper, no notches
    front = np.interp(m.v, (170, 176, 183, 193, 204, 215, 228, 237, 241), (700, 688, 676, 665, 657, 654, 655, 660, 669))
    half = half - np.where(m.s < front + m.p, m.p, 0.0)                      # rounded front edge
    trunk = inside_poly(m.s, m.v, TRUNK) & (np.abs(m.u - 256) <= half)
    keep = m.L.copy()
    m.part('trunk')
    m.pivot['trunk'] = (256, 704, 176)
    m.add(trunk, BODY)
    m.paint(trunk, BODY)
    m.L[bare] = keep[bare]
    m.part('head')
    front_parts = (m.V & ~bare).any(axis=1)                                # the trunk, seen from the front
    halo = front_parts.copy()
    for axis in (0, 1):
        for k in (1, -1):
            halo |= np.roll(front_parts, k, axis=axis)
    behind = halo[:, None, :] & bare & (m.s < 745) & (m.v > 176) & (m.C.max(-1) <= 0.8)
    m.C[behind] *= 0.68                                                    # their shadow on face and chest
    for sign in (-1, 1):
        m.spike([(256 + sign * 40, 752, 96), (256 + sign * 60, 744, 72), (256 + sign * 60, 764, 42),
                 (256 + sign * 46, 796, 10)], 15)
        m.spike([(256 + sign * 62, 752, 116), (256 + sign * 90, 744, 102), (256 + sign * 102, 750, 78),
                 (256 + sign * 100, 764, 52)], 13.5, rings=4)
    m.spike([(256, 724, 86), (256, 708, 68), (256, 714, 44)], 9, rings=3)
    before = m.C.copy()
    m.front_art(106, 0, ('pp..',
                         'wpp.',
                         'wwpp',
                         'xwpp',
                         'wwpp',
                         'wpp.',
                         'pp..'), INKS, plane=126)
    m.third = (m.C != before).any(-1)
    face_s = m.flat_field(146, 3, 7, 8, deep=0.92)
    bridge = (np.abs(m.u - 256) <= 20) & (m.v > 150) & (m.v < 206) & (m.s < face_s - 3) & ~trunk
    m.V[bridge] = False                                                    # no ledge between the eyes, only the nose
    before = m.C.copy()
    m.pix(146, 5, ('........kk',                                             # drawn in 4 px cells: brow rises outwards
                   '.....kkkkk',
                   '..kkkkkkkk',
                   'kkkkkkWWkk',
                   'kkkkkWWWkk',
                   'kkWkkWWWkk',
                   'kkkkkkWWkk',
                   '.kkkkkkkk.',
                   '..dddddd..'), INKS)
    m.eyes = (m.C != before).any(-1)
    m.mark('head')
    return m


def fit_render(me, span, height, path, size, views, scale, lift):
    """Render until both figures have the size and place of the reference's (kindlet's three passes can
    leave a spread figure cut off)."""
    stage = int(os.path.basename(path)[1])
    stil = K.pixels(f'{K.REF}/s{stage}_stil.jpg')
    H, W = stil.shape[:2]
    fg = np.abs(stil[..., :3] - stil[5, 5, :3]).sum(2) > 0.14
    fg[H - 100:, W - 110:] = False
    want = [K.bbox(fg[:, :W // 2]), K.bbox(fg[:, W // 2:])]
    cos = math.cos(math.radians(A.EL[stage]))
    scale, lift, x = 260.0, height * 0.45, [-0.25, 0.25]
    for attempt in range(4):
        A.render(me, span, height, path, size, [[-40, x[0]], [-136, x[1]]], scale, lift)
        a = K.pixels(path)[..., 3] > 0.5
        mine = [K.bbox(a[:, :W // 2]), K.bbox(a[:, W // 2:])]
        if attempt == 3:
            break
        f = sum((w[3] - w[2]) / (m[3] - m[2]) for w, m in zip(want, mine)) / 2
        new = scale / f
        for k in range(2):
            now = (mine[k][0] + mine[k][1]) / 2 + (W // 2 if k else 0)
            aim = (want[k][0] + want[k][1]) / 2 + (W // 2 if k else 0)
            origin = W / 2 + x[k] * W
            x[k] = (aim - (now - origin) * f - W / 2) / W
        q = ((mine[0][2] + mine[0][3]) / 2 - H / 2) * scale / W - lift * cos
        lift = (((want[0][2] + want[0][3]) / 2 - H / 2) * new / W - q) / cos
        scale = new


def tune(c):
    """Colours matched to the sheets under the standard light: its warm key dulls the indigo and the lilac."""
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    light = c.max(-1) > 0.8                                               # eye whites and glints stay
    lilac = (b > g + 0.1) & (r > g + 0.1) & ~light
    navy = (b > r + 0.08) & ~lilac & ~light
    out = c.copy()
    out[lilac] *= np.array((1.1, 1.05, 1.13), np.float32)
    out[navy] *= np.array((1.0, 1.1, 1.06), np.float32)
    return np.clip(out, 0, 1)


def relief(V, C):
    """Readability without touching the light: one shade lighter where a voxel is open to the top, one darker
    where it hangs free, as on the sheets. Each voxel still has a single colour; eyes and claws stay."""
    r, g, b = C[..., 0], C[..., 1], C[..., 2]
    skin = (b > r + 0.08) & (C.max(-1) <= 0.8)                              # navy and lilac
    above = np.zeros_like(V)
    above[:, :, :-1] = V[:, :, 1:]
    below = np.zeros_like(V)
    below[:, :, 1:] = V[:, :, :-1]
    out = C.copy()
    out[V & skin & ~above] *= 1.2
    out[V & skin & above & ~below] *= 0.8
    return np.clip(out, 0, 1)


def mesh(m, V=None, col=None, mid=None, deco=None):
    """kindlet's voxel mesh plus the fine detail tiles."""
    import bpy
    deco = m.deco if deco is None else deco
    if mid is None:
        filled = np.nonzero(m.V)
        mid = [(a.min() + a.max() + 1) / 2 for a in filled[:2]]
    col = tune(relief(m.V, m.C)) if col is None else col
    me, span, height = K.mesh(m, V=V, col=col, mid=mid, claws=[])
    if not deco:
        return me, span, height
    verts = [tuple(v.co) for v in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    old = np.zeros(len(me.loops) * 4, np.float32)
    me.color_attributes['c'].data.foreach_get('color', old)
    cols = list(old)
    for _group, corners, colour in deco:
        n = len(verts)
        off_x, off_y = 0.5 - m.X[0, 0, 0], 0.5 - m.Y[0, 0, 0]              # grid origin, in cells
        verts += [(x + off_x - mid[0], y + off_y - mid[1], max(z, 0.02)) for x, y, z in corners]
        c = tune(np.array([colour], np.float32))[0]
        lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        centre = np.mean(verts[n:], axis=0)
        for quad in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            pts = np.array([verts[n + i] for i in quad])
            normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            if np.dot(normal, pts.mean(0) - centre) < 0:          # face outwards, also for mirrored tiles
                quad = quad[::-1]
            faces.append(tuple(n + i for i in quad))
            cols += [*lin, 1.0] * 4
    new = bpy.data.meshes.new('voxels_deco')
    new.from_pydata(verts, [], faces)
    new.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.array(cols, np.float32))
    new.materials.append(me.materials[0])
    return new, span, height


def run(stage, build):
    m = build()
    views = K.plan_views(stage, m)
    print(f'STAGE {stage} shape: {K.iou(views, m)}')
    K.form_sheet(stage, views, m)
    K.drop_floating(m)
    if 'check' in K.ARGS:
        return
    me, span, height = mesh(m)
    path = f'{K.OUT}/s{stage}_render.png'
    fit_render(me, span, height, path, (1344, 756), None, 0, 0)
    stil = K.pixels(f'{K.REF}/s{stage}_stil.jpg')
    r = K.pixels(path)
    out = r[..., :3] * r[..., 3:] + stil[5, 5, :3] * (1 - r[..., 3:])
    K.save(f'{K.OUT}/s{stage}_vergleich.png', np.vstack([stil[..., :3], np.ones((6, 1344, 3), np.float32), out]))
    print(f'STAGE {stage}: {int(m.V.sum())} voxels, height {int(height)}')


if __name__ == '__main__':
    stages = {1: stage1, 2: stage2, 3: stage3}
    for n in (int(a) for a in (K.ARGS[1] if len(K.ARGS) > 1 else '1,2,3').split(',')):
        run(n, stages[n])
