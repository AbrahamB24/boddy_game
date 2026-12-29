"""Shellip -> Coralback -> Atollon (water rare, sea turtle), traced voxel by voxel from the Gemini sheets.

blender --background --factory-startup --python tool/blender/coralturtle.py -- OUTDIR [stages 1,2,3] [plan,stil,check]

The model grid IS the grid of docs/reference/turtle/s<N-1>_plan.jpg: one sheet cell = one voxel. Cells are
addressed as (i, j, k): i = column from the middle line (front view, +i = image right), j = depth from the
snout tip (side view), k = row from the ground. Voxel mesh, material and light come from kindlet.py.
`plan` renders the four orthographic views pixel-aligned to the sheet, `stil` the two three-quarter views.
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kindlet as K  # noqa: E402

REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'reference', 'turtle')
PARTS = ('body', 'head', 'tail', 'lf', 'rf', 'lh', 'rh')
h = K.hexc


class Turtle:
    """Voxel grid in sheet cells."""

    def __init__(self, pitch, cx, ground, nose, nx, ny, nz, pad=6):
        self.p, self.cx, self.ground, self.nose = pitch, cx, ground, nose
        self.nx, self.pad = nx, pad
        self.i = (np.arange(-nx, nx))[:, None, None]
        self.j = (np.arange(-pad, ny))[None, :, None]
        self.k = (np.arange(0, nz))[None, None, :]
        self.x, self.y, self.z = self.i + .5, self.j + .5, self.k + .5           # cell centres
        shape = (2 * nx, ny + pad, nz)
        self.V = np.zeros(shape, bool)
        self.C = np.zeros(shape + (3,), np.float32)
        self.P = np.zeros(shape, np.int8)
        self.eye = np.zeros(shape, bool)            # voxels of the eyes (closed for blinking)

    # ── solids ──
    def add(self, mask, colour, part='body'):
        mask = np.broadcast_to(mask, self.V.shape)
        self.V |= mask
        self.C[mask] = colour
        self.P[mask] = PARTS.index(part)

    def carve(self, mask):
        self.V &= ~np.broadcast_to(mask, self.V.shape)

    def paint(self, mask, colour, only=None):
        m = self.V & mask
        if only is not None:
            m &= self.like(only)
        self.C[m] = colour

    def like(self, colour):
        return np.abs(self.C - np.array(colour, np.float32)).sum(-1) < .012

    def of(self, *parts):
        return np.isin(self.P, [PARTS.index(p) for p in parts]) & self.V

    def loft(self, rows, colour, part='body', n=2.4, nf=None, cx=0.0, mirror=False):
        """Stack of superellipse slices. rows = (k, half width, j first, j last) from bottom to top, the values
        between listed rows are interpolated. The outline in the front and side view is exactly the table.
        `nf` = exponent of the front half (flatter face), `cx` = middle column, mirrored with `mirror`."""
        rows = sorted(rows)
        ks = np.array([r[0] for r in rows], float)
        k = self.k[0, 0, :].astype(float)
        w = np.interp(k, ks, [r[1] for r in rows])[None, None, :]
        y0 = np.interp(k, ks, [r[2] for r in rows])[None, None, :]
        y1 = np.interp(k, ks, [r[3] + 1 for r in rows])[None, None, :]
        ym, yr = (y0 + y1) / 2, np.maximum((y1 - y0) / 2, .5)
        e = n if nf is None else np.where(self.y < ym, nf, n)
        inrow = (self.k >= ks[0]) & (self.k <= ks[-1])
        for c in ((cx, -cx) if mirror else (cx,)):
            m = (np.abs((self.x - c) / np.maximum(w, .5)) ** e + np.abs((self.y - ym) / yr) ** e <= 1.0) & inrow
            self.add(m, colour, part)

    def loft_y(self, rows, colour, part='body', n=2.4, nz_=None, cx=0.0):
        """Like loft, but slices across the length: rows = (j, half width, k first, k last)."""
        rows = sorted(rows)
        js = np.array([r[0] for r in rows], float)
        j = self.j[0, :, 0].astype(float)
        w = np.interp(j, js, [r[1] for r in rows])[None, :, None]
        z0 = np.interp(j, js, [r[2] for r in rows])[None, :, None]
        z1 = np.interp(j, js, [r[3] + 1 for r in rows])[None, :, None]
        zm, zr = (z0 + z1) / 2, np.maximum((z1 - z0) / 2, .5)
        e = n if nz_ is None else np.where(self.z < zm, nz_, n)
        m = (np.abs((self.x - cx) / np.maximum(w, .5)) ** e + np.abs((self.z - zm) / zr) ** e <= 1.0)
        m &= (self.j >= js[0]) & (self.j <= js[-1])
        self.add(m, colour, part)

    @staticmethod
    def poly(a, b, pts):
        """Point-in-polygon for two broadcastable coordinate arrays."""
        inside = np.zeros(np.broadcast(a, b).shape, bool)
        j = len(pts) - 1
        for n in range(len(pts)):
            (xi, yi), (xj, yj) = pts[n], pts[j]
            if yi != yj:
                inside ^= ((yi > b) != (yj > b)) & (a < (xj - xi) * (b - yi) / (yj - yi) + xi)
            j = n
        return inside

    def box(self, i=None, j=None, k=None):
        """Inclusive cell ranges."""
        m = np.ones(self.V.shape, bool)
        for axis, r in ((self.i, i), (self.j, j), (self.k, k)):
            if r is not None:
                lo, hi = (r, r) if np.isscalar(r) else r
                m &= (axis >= lo) & (axis <= hi)
        return m

    def octagon(self, a, b, a0, a1, b0, b1, cut=2):
        """Cells a0..a1 x b0..b1 (inclusive) with the corners cut by `cut` cells. a, b are cell index arrays."""
        da = np.minimum(a - a0, a1 - a)
        db = np.minimum(b - b0, b1 - b)
        return (da >= 0) & (db >= 0) & (da + db >= cut)

    # ── pixel art on the surface ──
    def _view(self, view):
        """(array axis of the view direction, from the high end?, column coords, row coords)."""
        return {'front': (1, False), 'back': (1, True), 'right': (0, True), 'left': (0, False), 'top': (2, True)}[view]

    def depth(self, view, among):
        axis, high = self._view(view)
        m = among
        if high:
            m = np.flip(m, axis)
        d = m.argmax(axis)
        hit = m.any(axis)
        if high:
            d = self.V.shape[axis] - 1 - d
        return d, hit

    def cell(self, view, a, b):
        """Array indices (first, second non-view axis) of art column a / row b."""
        if view in ('front', 'back'):
            return a + self.nx, b
        if view in ('right', 'left'):
            return a + self.pad, b
        return a + self.nx, b + self.pad                                # top: a = column i, b = depth j

    def art(self, view, a0, b0, rows, pal, parts=None, lift=0, flat=None, mirror=False, part=None, eye=False,
            down=None):
        """Paint rows of characters onto the surface seen from `view`. Columns count from a0, rows from b0
        DOWNWARDS in k (front/back/side) resp. downwards in j (top view: first row = biggest j). `lift` adds
        that many voxels standing on the surface. `flat` = fixed depth cell (front view: j) instead of the
        surface: everything in front is removed and the voxel set there. `mirror` repeats it mirrored in i."""
        axis, high = self._view(view)
        among = self.V if parts is None else self.of(*parts)
        d, hit = self.depth(view, among)
        sgn = 1 if high else -1
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch in '. ' or ch not in pal:
                    continue
                a, b = a0 + c, b0 - r
                for a_ in ((a, -1 - a) if mirror else (a,)):
                    u, v = self.cell(view, a_, b)
                    if not (0 <= u < d.shape[0] and 0 <= v < d.shape[1]) or not hit[u, v]:
                        continue
                    at = int(d[u, v])
                    idx = [u, v]
                    idx.insert(axis, 0)
                    p = self.P[tuple(idx[:axis] + [at] + idx[axis + 1:])] if part is None else PARTS.index(part)
                    if flat is not None:
                        f = flat + (self.pad if axis == 1 else 0)
                        sl = idx[:]
                        if high:
                            sl[axis] = slice(f + 1, None)
                        else:
                            sl[axis] = slice(0, f)
                        self.V[tuple(sl)] = False
                        lo, hi = sorted((f, at))
                        sl[axis] = slice(lo, hi + 1)
                        self.V[tuple(sl)] = True
                        self.C[tuple(sl)] = pal[ch]
                        self.P[tuple(sl)] = p
                        at = f
                    cells = [at + sgn * s for s in range(0 if not lift else 1, max(lift, 0) + 1)]
                    for y in cells:
                        sl = idx[:]
                        sl[axis] = y
                        self.V[tuple(sl)] = True
                        self.C[tuple(sl)] = pal[ch]
                        self.P[tuple(sl)] = p
                        if eye:
                            self.eye[tuple(sl)] = True

    def starfish(self, at, normal, radius, spin, colour, spot, light=None, lift=1, part='body', arms=5, waist=.42):
        """A star lying on the surface around `at` (cells), facing `normal`: every surface voxel whose projection
        along the normal falls inside the star gets `lift` voxels of the star's colour standing on it."""
        n = np.array(normal, float)
        n /= np.linalg.norm(n)
        up = np.array((0.0, 0.0, 1.0)) if abs(n[2]) < .9 else np.array((0.0, -1.0, 0.0))
        e2 = up - n * (up @ n)
        e2 /= np.linalg.norm(e2)
        e1 = np.cross(e2, n)
        dx, dy, dz = self.x - at[0], self.y - at[1], self.z - at[2]
        a = dx * e1[0] + dy * e1[1] + dz * e1[2]
        b = dx * e2[0] + dy * e2[1] + dz * e2[2]
        depth = dx * n[0] + dy * n[1] + dz * n[2]
        pts = []
        for q in range(2 * arms):
            ang = math.radians(90 + spin + q * 180 / arms)
            rr = radius if q % 2 == 0 else radius * waist
            pts.append((rr * math.cos(ang), rr * math.sin(ang)))
        star = self.poly(a, b, pts)
        # one voxel proud, following the curve of whatever it lies on; diagonal neighbours count too, so no
        # corner of the ground shows through the arms
        def dil(v):
            for axis in range(3):
                v = v | np.roll(v, 1, axis) | np.roll(v, -1, axis)
            return v

        near = star & (depth > -3) & (depth <= 4)
        plate = dil(self.V) & ~self.V & near
        skin = self.V & dil(dil(~self.V)) & near
        self.add(plate, colour, part)
        self.paint(skin, colour)
        stars = plate | skin
        rad = np.hypot(a, b)
        if light is not None:
            dots = (self.i + 200 + self.j * 2 + self.k * 2) % 5 == 0
            self.paint(stars & (rad < radius * .5) & dots, spot, only=colour)
            self.paint(stars & (rad < radius * .42) & ~dots, light, only=colour)
        self.paint(stars & (rad < 1.6), spot)

    def emblem(self, view, a0, b0, rows, c, part='body'):
        pal = {'R': c['SF'], 'L': c['SFL'], 'Y': c['SFY']}
        self.art(view, a0, b0, rows, pal, part=part, lift=1)
        self.art(view, a0, b0, rows, pal, part=part, lift=0) if view == 'top' else None

    # ── sea life ──
    def segment(self, a, b, ra, rb, colour, part='body'):
        """Round, tapered limb between two points (cells)."""
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        px, py, pz = self.x - a[0], self.y - a[1], self.z - a[2]
        t = np.clip((px * d[0] + py * d[1] + pz * d[2]) / (d @ d), 0, 1)
        dist = np.sqrt((px - t * d[0]) ** 2 + (py - t * d[1]) ** 2 + (pz - t * d[2]) ** 2)
        m = dist <= ra + (rb - ra) * t
        self.add(m, colour, part)
        return m

    def coral(self, branches, tones, part='body', r=.95):
        """Branching coral: every branch is a path of points (cells), drawn as a thin stick of voxels."""
        for path in branches:
            for n, (a, b) in enumerate(zip(path, path[1:])):
                a, b = np.array(a, float), np.array(b, float)
                steps = int(np.abs(b - a).max() * 3) + 1
                for q in range(steps + 1):
                    at = a + (b - a) * q / steps
                    i0, j0, k0 = int(math.floor(at[0])), int(math.floor(at[1])), int(math.floor(at[2]))
                    wide = 2 if r >= .9 else 1
                    tone = tones['main']
                    if n == 0 and q < steps * .6:
                        tone = tones['dark']
                    if n == len(path) - 2 and q > steps * .55:
                        tone = tones['tip']
                    a0, b0 = i0 + self.nx, j0 + self.pad
                    if 0 <= a0 < self.V.shape[0] and 0 <= k0 < self.V.shape[2] and 0 <= b0 < self.V.shape[1] - 1:
                        self.V[a0, b0:b0 + wide, k0] = True
                        self.C[a0, b0:b0 + wide, k0] = tone
                        self.P[a0, b0:b0 + wide, k0] = PARTS.index(part)

    def surface_point(self, at, normal):
        """Walk from `at` along `normal` to the outermost voxel: where a thing lies on the skin."""
        n = np.array(normal, float)
        n /= np.linalg.norm(n)
        at = np.array(at, float)
        best = None
        for s in np.arange(-10, 12, .5):
            q = at + n * s
            ix, jy, k = int(math.floor(q[0])) + self.nx, int(math.floor(q[1])) + self.pad, int(math.floor(q[2]))
            if 0 <= ix < self.V.shape[0] and 0 <= jy < self.V.shape[1] and 0 <= k < self.V.shape[2] and self.V[ix, jy, k]:
                best = q
        return (at if best is None else best), n

    def scallop(self, at, normal, radius, colour, dark, part='body'):
        """A little ridged sea shell lying on the surface."""
        p, n = self.surface_point(at, normal)
        up = np.array((0.0, 0.0, 1.0)) if abs(n[2]) < .9 else np.array((0.0, -1.0, 0.0))
        e2 = up - n * (up @ n)
        e2 /= np.linalg.norm(e2)
        e1 = np.cross(e2, n)
        dx, dy, dz = self.x - p[0], self.y - p[1], self.z - p[2]
        a = dx * e1[0] + dy * e1[1] + dz * e1[2]
        b = dx * e2[0] + dy * e2[1] + dz * e2[2]
        h_ = dx * n[0] + dy * n[1] + dz * n[2]
        dome = ((a / radius) ** 2 + (b / (radius * .92)) ** 2 + (np.maximum(h_, 0) / (radius * .62)) ** 2 <= 1) & (h_ > -1.6)
        self.add(dome & ~self.V, colour, part)
        self.paint(dome, colour)
        ribs = np.floor(np.arctan2(a, b + radius * 1.1) / .2).astype(int) % 2 == 0
        self.paint(dome & ribs, dark)

    def barnacle(self, at, normal, radius, colour, dark, part='body'):
        """A barnacle: a stubby cream cone with a dark hole on top."""
        p, n = self.surface_point(at, normal)
        dx, dy, dz = self.x - p[0], self.y - p[1], self.z - p[2]
        h_ = dx * n[0] + dy * n[1] + dz * n[2]
        r = np.sqrt(np.maximum(dx * dx + dy * dy + dz * dz - h_ * h_, 0))
        top = max(radius * .9, 1.4)
        cone = (h_ > -1.2) & (h_ <= top) & (r <= radius * (1.05 - .3 * np.clip(h_ / top, 0, 1)) + .2)
        self.add(cone, colour, part)
        self.paint(cone & (r <= radius * .3 + .25) & (h_ > top - 1.1), dark)

    def speckle(self, mask, base, tone, share, size=(2, 2, 2), seed=1):
        """Small flat patches of a second tone, always the same ones (no noise between frames)."""
        cell = (np.floor_divide(self.i + 101, size[0]) * 7 + np.floor_divide(self.j + 101, size[1]) * 131
                + np.floor_divide(self.k + 101, size[2]) * 1031 + seed * 7919)
        r = np.abs(np.sin(cell * 12.9898) * 43758.5453) % 1
        self.paint(mask & (r < share), tone, only=base)

    def shell_core(self):
        core = self.V.copy()
        for axis in range(3):
            core &= np.roll(self.V, 1, axis) & np.roll(self.V, -1, axis)
        return core

    def drop_floating(self):
        """Nothing may hang in the air: keep only what touches the main body (faces or edges)."""
        seen = np.zeros(self.V.shape, bool)
        z = int(self.V.sum((0, 1)).argmax())
        seen[:, :, z] = self.V[:, :, z]
        while True:
            grown = seen.copy()
            for d in range(3):
                grown |= np.roll(grown, 1, d) | np.roll(grown, -1, d)
            grown &= self.V
            if grown.sum() == seen.sum():
                break
            seen = grown
        gone = self.V & ~seen
        print(f'floating voxels removed: {int(gone.sum())}', flush=True)
        if gone.any():
            ix, jy, k = np.nonzero(gone)
            print('  at i', ix.min() - self.nx, ix.max() - self.nx, 'j', jy.min() - self.pad, jy.max() - self.pad,
                  'k', k.min(), k.max(), flush=True)
        self.V = seen


# ═══════════════════════════ stage 1: Shellip ═══════════════════════════
# colours measured on the sheet, then corrected for the standard light (see CAL below)
S1 = dict(
    T=h('51b6ab'), T2=h('70c9b7'), T3=h('a4dbc0'), TD=h('43a095'),        # hide, face, stripe, shade
    MZ=h('c2dcc0'), MZL=h('cbe2c6'), NOS=h('5c7458'), LIP=h('33200f'),     # muzzle, nostril, mouth line
    CR=h('fcefcc'), CRD=h('e6d0a6'), BEL=h('fbe6bc'),                      # cream face / belly
    BR=h('2f1c0d'), BK=h('140f0b'), W=h('f8f6f2'), BROW=h('f0dcae'),       # eye
    SH=h('d6a660'), SHL=h('e6bc76'), SHH=h('eeca86'), SHD=h('bd8c52'),     # shell
    RIM=h('ecdcb4'), RIMD=h('d6c092'),
    CO=h('ff94aa'), COD=h('e86a84'), SF=h('ea7648'), SFL=h('fa8c50'), SFY=h('fcc460'),
)

EYE1 = (          # left eye, cells i -10..-5, rows k 29..24 (label -30..-25 on the grid crop)
    'cBBBB.',
    'BKWKKB',
    'BKKKKB',
    'BKKKKB',
    'BBKKBB',
    'cBBBB.')
EYE1R = (         # right eye, cells i 4..9: mirrored shape, the light stays in the same column
    '.BBBBc',
    'BKWKKB',
    'BKKKKB',
    'BKKKKB',
    'BBKKBB',
    '.BBBBc')

FACE1 = (         # front view, cells i -13..12, first row = k 38: the painted face, mouth and nostrils
    #  -13  -10  -7   -4   |0   3    6    9
    '..............ll..........',   # 38
    '..............ll..........',   # 37
    '..............ll..........',   # 36
    '..............ll..........',   # 35
    '..........l....l..........',   # 34
    '.......fffff..ffffff......',   # 33
    '.....fffffdffffdffffff....',   # 32
    '....ffffffffffffffffff....',   # 31
    '....bbbbffffffffffbbbb....',   # 30
    '...ffffffffffffffffffff...',   # 29
    '..pffffffffffffffffffffp..',   # 28
    '..pffffffffffffffffffffp..',   # 27
    '..pffffffffffffffffffffp..',   # 26
    '..pfffffffffffffffffffffp.',   # 25
    '..CCCCCCffffffffffCCCCCCC.',   # 24
    '..CCCCCCCffffffffCCCCCCC..',   # 23
    '..CCCCCCCCffffffCCCCCCCC..',   # 22
    '...CCCCCCCCffffCCCCCCCC...',   # 21
    '...CCCCCCCCCCCCCCCCCCCC...',   # 20
    '....CCCCCCCCCCCCCCCCCC....',   # 19
    '......CCCCCCCCCCCCCC......',   # 18
    '........CCCCCCCCCC........',   # 17
    '........CCCCCCCCCC........',   # 16
)


def shellip():
    c = S1
    m = Turtle(pitch=9.0, cx=256, ground=472, nose=552, nx=30, ny=54, nz=52)
    i, j, k = m.i, m.j, m.k

    # ── belly and chest ──
    m.loft([(1, 7, 22, 34), (2, 9, 18, 35), (6, 9, 17, 36), (10, 9, 19, 34), (12, 8, 20, 30)], c['BEL'], n=2.6)
    front = {1: 15, 2: 14, 3: 14, 4: 13, 5: 13, 6: 13, 7: 13, 8: 13, 9: 12, 10: 12, 11: 11, 12: 11,
             13: 10, 14: 9, 15: 8, 16: 6, 17: 4, 18: 3}
    wide = {1: 4, 2: 4, 3: 5, 4: 5, 5: 6, 6: 6, 7: 6, 8: 6, 9: 6, 10: 5, 11: 4, 12: 4, 13: 4, 14: 4, 15: 4,
            16: 5, 17: 5, 18: 5}
    m.loft([(12, 6, 11, 19), (13, 6, 10, 18), (14, 6, 9, 18), (15, 7, 8, 18), (17, 7, 7, 17)],
           c['T'], n=2.4)                                                             # neck
    for row, j0 in front.items():                                                    # throat and chest, stepped
        w = wide[row]
        for ii in range(-w, w):
            j1 = j0 + (1 if abs(ii + .5) > w - 1.6 else 0)
            m.add(m.box(i=ii, j=(j1, max(j1 + 5, 20)), k=row), c['CRD'] if row in (4, 9, 12) else c['CR'])
            m.carve(m.box(i=ii, j=(0, j1 - 1), k=row) & m.of('body'))

    # ── carapace ──
    dome = [(7, 12, 21, 42), (9, 12, 20, 41), (10, 12, 19, 41), (13, 12, 17, 41), (14, 12, 18, 40),
            (15, 11, 18, 40), (16, 10, 19, 39), (17, 9, 20, 38), (18, 8, 21, 37), (19, 7, 23, 35), (20, 5, 25, 33)]
    m.loft(dome, c['SH'], n=2.6)
    # the cream rim: flat at the back, climbing over the front shoulder
    y = m.y
    lip_z = np.interp(y, [15, 17, 18.5, 20.5, 22.5, 25, 45], [15, 14.5, 12.5, 10.5, 9, 8, 8])
    plan = (np.abs(m.x) / 14.0) ** 2.6 + (np.abs(y - 29.8) / 13.6) ** 2.6 <= 1
    inner = (np.abs(m.x) / 10.5) ** 2.6 + (np.abs(y - 30.2) / 10.6) ** 2.6 <= 1
    m.carve(m.of('body') & (m.z < lip_z - 1) & m.like(c['SH']))
    rim = plan & ~inner & (m.z >= lip_z - 1) & (m.z < lip_z + 1)
    m.add(rim, c['RIM'])
    m.paint(rim & (m.z < lip_z), c['RIMD'])
    m.paint(rim & (((i + 200) // 2 + (j + 200) // 2) % 3 == 0), c['RIMD'], only=c['RIM'])
    # plates: a seam of darker voxels frames each raised plate
    top = m.octagon(i, j, -6, 5, 25, 36, 3)
    m.paint(top & (k >= 16) & ~m.like(c['RIM']), c['SHD'], only=c['SH'])
    m.paint(m.octagon(i, j, -5, 4, 26, 35, 3) & (k >= 16), c['SHH'], only=c['SHD'])
    for side in (1, -1):
        face = (i * side > 0)
        ring = m.octagon(j, k, 23, 37, 9, 19, 3) & face & (np.abs(m.x) > 7)
        m.paint(ring, c['SHD'], only=c['SH'])
        plate = m.octagon(j, k, 25, 34, 10, 18, 3) & face & (np.abs(m.x) > 7)
        m.paint(plate, c['SHL'], only=c['SHD'])
        surf = m.depth('right' if side > 0 else 'left', m.V)[0]
        for jj in range(25, 35 if side < 0 else 25):
            for kk in range(10, 19):
                if m.octagon(np.array(jj), np.array(kk), 25, 34, 10, 18, 3):
                    ix = int(surf[jj + m.pad, kk])
                    if ix and 10 <= abs(ix - m.nx) < 12:
                        m.add(m.box(i=ix - m.nx + side, j=jj, k=kk), c['SHL'])
    ring = m.octagon(i, k, -7, 6, 8, 17, 3) & (y > 35)
    m.paint(ring, c['SHD'], only=c['SH'])
    m.paint(m.octagon(i, k, -5, 4, 9, 16, 3) & (y > 35), c['SHL'], only=c['SHD'])
    front = m.depth('back', m.V)[0]
    for ii in range(-5, 5):
        for kk in range(10, 16):
            if m.octagon(np.array(ii), np.array(kk), -5, 4, 9, 16, 3):
                jy = int(front[ii + m.nx, kk])
                if jy - m.pad > 36:
                    m.add(m.box(i=ii, j=jy - m.pad + 1, k=kk), c['SHL'])
    m.speckle(m.of('body'), c['SH'], c['SHL'], .05, seed=3)

    # ── front flippers: paddles from the shoulder out, down and back ──
    fx = [6, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25]
    ztop = [12, 12, 11, 9.5, 8, 6.5, 5.3, 4.3, 3.3, 2.3, 1.3]
    zbot = [6, 5, 2.5, 2.5, 1.8, .6, 0, 0, 0, 0, 0]
    yfront = [14, 14, 14, 14, 15, 16, 17, 18.5, 20, 22, 24]
    yback = [20, 20.5, 22, 23, 23.5, 24, 24.5, 25.5, 26.5, 27.5, 28]
    ax = np.abs(m.x)
    for side, part in ((1, 'rf'), (-1, 'lf')):
        zt, zb = np.interp(ax, fx, ztop), np.interp(ax, fx, zbot)
        y0, y1 = np.interp(ax, fx, yfront), np.interp(ax, fx, yback)
        paddle = (m.x * side > 6) & (ax <= 25) & (m.z >= zb) & (m.z <= zt) & (y >= y0) & (y <= y1)
        ymid, yr = (y0 + y1) / 2, (y1 - y0) / 2
        round_ = np.abs((y - ymid) / yr) ** 2.6 + np.abs((m.z - (zt + zb) / 2) / np.maximum((zt - zb) / 2, .5)) ** 4
        paddle &= round_ <= 1.35
        m.add(paddle, c['T'], part)
        m.paint(paddle & (y > y1 - 1.6), c['CR'])                       # cream hem along the trailing edge
        m.paint(paddle & (m.z < zb + 1.0) & (ax > 15), c['CRD'])
        m.speckle(paddle, c['T'], c['T3'], .06, size=(2, 2, 2), seed=11)
        leg = (m.x * side > 6) & (ax < 12) & (m.z < zt - 1) & (m.z <= zb + 1)
        foot = np.abs((y - (19.5 - m.z * .25)) / 4.5) ** 2 + np.abs((ax - 9.5) / 2.8) ** 2 <= 1
        m.add(leg & foot, c['T'], part)
        m.add((m.x * side > 6) & (m.z < 7) & foot, c['T'], part)
        m.paint((m.x * side > 6) & foot & (m.z < 1), c['CR'])

    # ── hind flippers and tail ──
    for side, part in ((1, 'rh'), (-1, 'lh')):
        plan_ = m.poly(m.x * side, y, [(6, 33), (11, 35.5), (15, 39), (15, 43), (13, 45.5), (10, 45.5), (8, 43), (6, 39)])
        top_ = np.interp(y, [33, 36, 40, 43, 46], [6, 6.5, 6, 4.5, 3])
        paddle = plan_ & (m.z <= top_) & (m.x * side > 0)
        m.add(paddle, c['T'], part)
        m.paint(paddle & (m.z < 1) & (y > 37), c['CR'])
        m.speckle(paddle, c['T'], c['T3'], .04, seed=17)
    m.loft_y([(36, 3, 3, 6), (41, 2.4, 4, 6), (44, 1.8, 4, 6), (45, 1.2, 4, 6), (47, 1.1, 4, 6)], c['T'], 'tail', n=3.0)

    m.add(m.box(i=(-7, -5), j=(14, 18), k=(10, 12)) | m.box(i=(4, 6), j=(14, 18), k=(10, 12)), c['T'])

    # ── head ──
    skull = [(16, 7, 6, 16), (17, 8, 5, 17), (18, 9, 5, 18), (19, 10, 4, 20), (20, 11, 4, 21), (21, 11.4, 4, 21),
             (22, 12, 4, 22), (23, 12, 3, 23), (31, 12, 3, 23), (32, 12, 3, 22), (33, 11.6, 3, 22), (34, 11, 3, 21),
             (35, 10, 4, 21), (36, 9, 5, 20), (37, 7, 6, 18), (38, 5, 8, 16)]
    m.loft(skull, c['T'], 'head', n=2.3, nf=4.2)
    head = m.of('head')
    m.paint(head & (m.z < 25) & (y < 5.6 + np.maximum(0, 20 - m.z) * 1.1), c['CR'])      # cream cheeks and chin
    for side, sel in ((1, m.x > 0), (-1, m.x < 0)):                                  # round pads at the sides
        surf = m.depth('right' if side > 0 else 'left', head)[0]
        for jj in range(8, 16):
            for kk in range(24, 31):
                if m.octagon(np.array(jj), np.array(kk), 8, 15, 24, 30, 2):
                    ix = int(surf[jj + m.pad, kk])
                    m.add(m.box(i=ix - m.nx + side, j=jj, k=kk), c['T2'], 'head')
    back = m.depth('back', head)[0]
    for ii in range(-5, 5):
        for kk in range(23, 33):
            if m.octagon(np.array(ii), np.array(kk), -5, 4, 23, 32, 3):
                jy = int(back[ii + m.nx, kk])
                m.add(m.box(i=ii, j=jy - m.pad + 1, k=kk), c['T2'], 'head')

    # the face plate: forehead, eyes and cheeks on one plane, as on the front view
    pal = {'f': c['T2'], 'd': c['T'], 'l': c['T3'], 'b': c['BROW'], 'p': h('9ccbac'), 'C': c['CR']}
    m.art('front', -13, 38, FACE1, pal, parts=('head',))
    for r, (lo, hi) in enumerate(((-9, 8), (-10, 9), (-10, 9), (-10, 9), (-10, 9), (-10, 9), (-10, 9),
                                  (-10, 9), (-10, 9), (-9, 8), (-8, 7), (-7, 6))):
        row = 30 - r
        for ii in range(lo, hi + 1):
            want = 3 if row >= 20 else 4
            col = m.V[ii + m.nx, :, row]
            first = int(col.argmax()) - m.pad
            if first > want:
                tone = m.C[ii + m.nx, first + m.pad, row].copy()
                m.add(m.box(i=ii, j=(want, first), k=row), tone, 'head')
    m.art('front', -10, 29, EYE1, {'B': c['BR'], 'K': c['BK'], 'W': c['W'], 'c': c['BROW']}, parts=('head',), eye=True)
    m.art('front', 4, 29, EYE1R, {'B': c['BR'], 'K': c['BK'], 'W': c['W'], 'c': c['BROW']}, parts=('head',), eye=True)

    # muzzle: a little block standing three voxels proud, two nostrils, the smile
    for row, (lo, hi, j0) in {25: (-3, 2, 1), 24: (-5, 4, 0), 23: (-5, 4, 0), 22: (-4, 3, 0),
                              21: (-3, 2, 0), 20: (-2, 1, 0)}.items():
        m.add(m.box(i=(lo, hi), j=(j0, 5), k=row), c['MZ'], 'head')
    m.paint(m.box(i=(-3, 2), k=25) & (j < 4), c['MZL'])
    m.add(m.box(i=(-6, 5), j=(2, 4), k=19), c['CR'], 'head')                       # lower lip / chin
    m.add(m.box(i=(-5, 4), j=(3, 4), k=18), c['CR'], 'head')
    m.art('front', -5, 24, ('...n..n...',), {'n': c['NOS']}, parts=('head',))
    m.art('front', -4, 22, ('q......q', '.q....q.', '..qqqq..'), {'q': c['LIP']}, parts=('head',))

    # ── coral tuft on the crown ──
    coral = (
        '.......o....',   # 47
        '..oo..oo....',   # 46
        '...oo.o...o.',   # 45
        '....oo....o.',   # 44
        'oo...o..oo..',   # 43
        '..o..o..oooo',   # 42
        '..oooooooo..',   # 41
        '....ooooo...',   # 40
        '.....ooo....')   # 39
    for r, row in enumerate(coral):
        for cc, ch in enumerate(row):
            if ch == 'o':
                ii, kk = -6 + cc, 47 - r
                m.add(m.box(i=ii, j=(12, 13), k=kk), c['CO'], 'head')
    m.paint(m.box(j=(12, 13), k=(39, 42), i=(0, 3)), c['COD'], only=c['CO'])
    m.paint(m.box(j=13, k=(43, 45)), c['COD'], only=c['CO'])

    # ── starfish on the right side of the shell ──
    # drawn as the side view shows it (cells j 28..37, k 20..12) and laid onto the dome, one voxel proud
    star = ('....R.....',
            '...RRR....',
            '...RLR....',
            'RRRYLLYRRR',
            '..RRLLRR..',
            '...YLLY...',
            '...RR.RR..',
            '..RR...RR.',
            '..R.....R.')
    tones = {'R': h('ee5a3c'), 'L': h('ff7a50'), 'Y': h('ffd878')}
    flank = m.depth('right', m.of('body'))[0]
    for r_, row in enumerate(star):
        for cc, ch in enumerate(row):
            jj, kk = 28 + cc, 20 - r_
            u_, v_ = m.cell('right', jj, kk)
            ix_ = int(flank[u_, v_])
            if not m.V[ix_, jj + m.pad, kk]:            # above the dome: stand it on the voxel below
                if ch == '.':
                    continue
                below = np.nonzero(m.V[:, jj + m.pad, :kk].any(1))[0]
                ix_ = int(flank[u_, v_ - 1]) if len(below) else ix_
                m.V[ix_, jj + m.pad, kk] = True
                m.P[ix_, jj + m.pad, kk] = m.P[ix_, jj + m.pad, kk - 1]
                m.C[ix_, jj + m.pad, kk] = c['SF']
            if ch == '.':                               # a shadow ring lifts the star off the tan shell
                near = any(0 <= r_ + a_ < len(star) and 0 <= cc + b_ < len(row) and star[r_ + a_][cc + b_] != '.'
                           for a_, b_ in ((-1, 0), (0, 1), (0, -1)))
                if near and m.V[ix_, jj + m.pad, kk]:
                    m.C[ix_, jj + m.pad, kk] = h('8e5a2a')
                continue
            for dx in (0, 1):
                m.V[ix_ + dx, jj + m.pad, kk] = True
                m.C[ix_ + dx, jj + m.pad, kk] = tones[ch]
                m.P[ix_ + dx, jj + m.pad, kk] = m.P[ix_, jj + m.pad, kk]

    for view in ('right', 'left'):
        side_d = m.depth(view, m.of('head'))[0]
        front_d = m.depth('front', m.V)[0]
        for kk in range(24, 31):                        # the side view draws the eye two cells wide
            u_, v_ = m.cell(view, 4, kk)
            ix_, jy_ = int(side_d[u_, v_]), 4 + m.pad
            if int(front_d[ix_, kk]) != jy_:
                m.C[ix_, jy_, kk] = c['W'] if kk == 28 else c['BR']
                m.eye[ix_, jy_, kk] = True
    m.speckle(m.of('head') & (j > 8) & (k > 17), c['T'], c['T2'], .06, size=(3, 3, 2), seed=5)
    m.carve(m.box(i=(-6, 5), j=(17, 21), k=(17, 19)) & (m.like(c['CR']) | m.like(c['CRD'])))
    for ii in (13, -14):
        m.add(m.box(i=ii, j=23, k=7), c['CRD'])
    return m


# ═══════════════════════════ stage 2: Coralback ═══════════════════════════
S2 = dict(S1, TD=h('3b8c84'), LB=h('7a4a2c'), TL=h('8fd4bc'), MD=h('2b1c0e'), BA=h('f2e8cc'), BAD=h('5a4424'),
          WS=h('f8f0dc'), WSD=h('e6d2ac'), CO=h('f87c98'), COD=h('e8647e'), COL=h('ffa0b4'))

# head, front view: cells i -9..8, first row = k 70
# head, side view: cells j 0..14, first row = k 70
FACE2_S = (
    '.......nn.n....',   # 70
    '......nnKKc....',   # 69
    '......nKWKKc...',   # 68
    '.......KKKBc...',   # 67
    '.......BBBBc...',   # 66
    '.......bbbcc...',   # 65
    '...............',   # 64
    '...............',   # 63
    '...........M...',   # 62
    '...M.....MMcc..',   # 61
    '.MMMMMMMMccccc.',   # 60
    '...cccccccccccc',   # 59
    '....ccccccccccc',   # 58
    '......ccccccccc')   # 57


def coralback():
    c = S2
    m = Turtle(pitch=5.4, cx=256, ground=489, nose=574, nx=50, ny=88, nz=92)
    i, j, k, x, y, z = m.i, m.j, m.k, m.x, m.y, m.z
    ax = np.abs(x)

    # ── belly (plastron), neck base, shoulders ──
    belly = [(16, 4, 33, 40), (18, 7, 31, 43), (20, 9, 29, 44), (25, 13, 27, 46), (30, 15.3, 25, 47),
             (35, 15.3, 24, 47), (40, 14, 22, 46), (44, 12, 21, 44), (47, 10, 22, 42)]
    m.loft(belly, c['BEL'], n=2.5)
    m.loft([(42, 13, 26, 37), (46, 13, 24, 36), (49, 12, 23, 34), (52, 10, 21, 32), (55, 8, 19, 31)], c['T'], n=2.4)
    front_edge = {44: 21, 45: 21, 46: 22, 47: 22, 48: 21.5, 49: 21, 50: 20.5, 51: 19.5, 52: 19.5, 53: 18.5,
                  54: 18, 55: 17, 56: 16, 57: 14, 58: 12}
    back_edge = {55: 31, 56: 30, 57: 29, 58: 28, 59: 27, 60: 26, 61: 25, 62: 25}
    m.loft([(52, 8, 19, 31), (55, 7, 17, 30), (58, 7, 13, 27), (60, 7, 14, 25), (64, 6, 14, 24)], c['T'], n=2.6)
    for row, j0 in front_edge.items():                                        # stepped throat, cream in front
        w = 6 if row < 55 else 5
        for ii in range(-w, w):
            d = 1 if abs(ii + .5) > w - 1.6 else 0
            m.add(m.box(i=ii, j=(int(j0) + d, int(j0) + 5 + d), k=row), c['CRD'] if row % 3 == 0 else c['CR'])
            m.carve(m.box(i=ii, j=(0, int(j0) + d - 1), k=row) & m.of('body'))
    del back_edge

    # chest plates: two columns of flat raised hexagons, a groove between them
    plates = ((-12, -1, 36, 45), (-14, -1, 27, 35), (-12, -1, 20, 26), (-6, -1, 16, 19))
    face = m.depth('front', m.V)[0]
    chest = np.zeros(m.V.shape, bool)
    body = m.of('body')
    for (a0, a1, b0, b1) in plates:
        for aa, bb in ((a0, a1), (-1 - a1, -1 - a0)):
            cells = [(ii, kk) for ii in range(aa, bb + 1) for kk in range(b0, b1 + 1)
                     if m.octagon(np.array(ii), np.array(kk), aa, bb, b0, b1, 3)]
            depths = [int(face[ii + m.nx, kk]) - m.pad for ii, kk in cells]
            front = int(np.percentile([d for d in depths if 15 < d < 34], 30))
            for (ii, kk), d in zip(cells, depths):
                if not 15 < d < 38:
                    continue
                edge = not all(m.octagon(np.array(ii + u), np.array(kk + v), aa, bb, b0, b1, 3)
                               for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                j_ = front + (1 if edge else 0)
                m.carve(m.box(i=ii, j=(0, j_ - 1), k=kk) & body)
                m.add(m.box(i=ii, j=(j_, max(d, j_)), k=kk), c['CR'])
                chest |= m.box(i=ii, j=(j_, max(d, j_)), k=kk)
    # the seams between the plates lie just one voxel behind them
    lead = np.where(chest.any(1), chest.argmax(1), 999)
    near_ = lead.copy()
    for du in range(-3, 4):
        for dv in range(-3, 4):
            near_ = np.minimum(near_, np.roll(np.roll(lead, du, 0), dv, 1))
    skin_ = m.depth('front', m.of('body'))[0]
    for ii in range(-13, 13):
        for kk in range(18, 45):
            a_ = ii + m.nx
            if lead[a_, kk] < 999 or near_[a_, kk] >= 999:
                continue
            lo, hi = int(near_[a_, kk]) + 1, int(skin_[a_, kk])
            if lo < hi < lo + 9:
                m.add(m.box(i=ii, j=(lo - m.pad, hi - m.pad), k=kk), c['CRD'])
    seam = m.of('body') & ~chest & (ax < 16) & (y < 36) & (z >= 15) & (z <= 46) & m.like(c['BEL'])
    m.paint(seam, c['CRD'])
    m.paint(chest, c['CR'])

    # ── carapace: a tilted dome, rim from the top of the back down to the tail ──
    t = np.broadcast_to((y - 45.8) * 0.60 - (z - 38.5) * 0.80, m.V.shape)
    hh = np.broadcast_to((y - 45.8) * 0.80 + (z - 38.5) * 0.60, m.V.shape)
    ax = np.broadcast_to(np.abs(x), m.V.shape)
    q = (ax / 20.3) ** 2.3 + (np.abs(t) / 24.0) ** 2.3
    height = 13.6 * np.clip(1 - q, 0, 1) ** 0.5
    # plates in the (x, t) plane: a hexagonal lattice, five down the middle and four on each side
    cen = [(0.0, v) for v in (-20.0, -10.0, 0.0, 10.0, 20.0)]
    cen += [(u, v) for u in (-13.5, 13.5) for v in (-15.0, -5.0, 5.0, 15.0)]
    cen += [(u, v) for u in (-25.0, 25.0) for v in (-10.0, 0.0, 10.0)]
    d_ = np.stack([np.hypot(x - u, (t - v) * 1.12) for u, v in cen], -1)
    d_.sort(-1)
    edge_d = (d_[..., 1] - d_[..., 0]) / 2
    raise_ = np.where((edge_d > 1.5) & (q < .72), 1.0, 0.0)
    dome = (q <= 1) & (hh >= -1.5) & (hh <= height + raise_)
    m.add(dome, c['SH'])
    m.paint(dome & (edge_d <= 0.7) & (q < .86), c['SHD'])
    m.paint(dome & (edge_d > 2.4) & (q < .72), c['SHL'])
    m.speckle(dome, c['SH'], c['SHL'], .04, seed=3)
    q2 = (ax / 21.6) ** 2.3 + (np.abs(t) / 25.4) ** 2.3
    rim = (q2 <= 1) & (q > .80) & (hh >= -2.2) & (hh <= 1.6)
    m.add(rim, c['RIM'])
    ang = np.broadcast_to(np.arctan2(t / 24.0, x / 20.3), m.V.shape)
    m.paint(rim & (np.broadcast_to(np.floor(ang / (math.pi / 17)), m.V.shape) % 2 == 0), c['RIMD'])
    m.paint(rim & (hh < -1.0), c['CRD'])
    inner_rim = (q <= .80) & (q > .66) & (hh >= -1.5) & (hh < 1.0)
    m.paint(inner_rim, c['SHD'])

    # the back under the shell: one mass with the trunk, no slot seen from any side
    trunk = m.of('body') & ~(dome | rim)
    reach = np.zeros(m.V.shape, bool)
    for n_y, n_z, far in ((.8, .6, 22), (1.0, 0.0, 22), (.55, .83, 22)):
        for step in range(1, far):
            reach |= np.roll(np.roll(trunk, int(round(n_y * step)), 1), int(round(n_z * step)), 2)
    back = reach & (q <= .80) & (hh < -1.0) & (hh >= -14) & (ax <= 17) & ~m.V
    m.add(back, c['SHD'])                      # the sheet shows the shell's brown side plates down to the body
    m.paint(back & (ax > 6) & (np.abs(np.mod(t, 9.0) - 4.5) < 3.2) & (hh < -2.5), c['SH'])
    m.paint(back & ((np.mod(t, 9.0) < 1.0) | (np.abs(hh + 7) < .6)), h('9c6a30'))
    root = m.segment((0, 45, 21), (0, 57, 17), 4.5, 3.0, c['T'], 'tail')      # the tail leaves right below the shell
    m.paint(root & (z < 17.5), c['CR'])

    # ── front flippers ──
    fx = [8, 12, 16, 20, 24, 28, 32, 36, 40, 43, 44]
    zc = [49, 47, 44, 40.5, 37, 33, 28.5, 24, 20, 17.6, 17]
    th = [5, 4.6, 3.8, 3.2, 2.9, 2.7, 2.5, 2.2, 1.9, 1.3, 1]
    out = [(8, 24), (14, 24.5), (20, 23.5), (26, 22.5), (32, 23), (37, 25.5), (41, 30), (44.5, 36), (44.5, 39),
           (42, 40.5), (37, 38), (32, 37), (26, 36.5), (20, 35.5), (14, 34), (8, 33)]
    for side, part in ((1, 'rf'), (-1, 'lf')):
        plan_ = m.poly(x * side, y, out)
        mid = np.interp(ax, fx, zc) - np.clip(y - 30, -8, 8) * 0.12
        half = np.interp(ax, fx, th)
        pad = plan_ & (x * side > 8) & (np.abs(z - mid) <= half)
        m.add(pad, c['T'], part)
        trail = np.where(pad, y, -1e9).max((1, 2), keepdims=True)
        low = np.where(pad, z, 1e9).min(2, keepdims=True)
        m.paint(pad & (z < low + 1.1) & (ax > 11), c['CRD'])
        m.paint(pad & (y > trail - 1.8) & (z < mid + .2) & (ax > 12), c['CR'])
        m.speckle(pad, c['T'], c['TL'], .07, size=(2, 3, 2), seed=21)

    # ── hind legs: thigh forward, shin back, broad foot with three toes and claws ──
    for side, part in ((1, 'rh'), (-1, 'lh')):
        def p(u, s, v):
            return (side * u, s, v)
        for a, b, ra, rb in ((p(9, 42, 23), p(15.5, 37, 14.5), 5.8, 4.6), (p(15.5, 37, 14.5), p(16.2, 42, 5.5), 4.4, 3.4),
                             (p(16.2, 42, 5.5), p(16.8, 41, 2), 3.6, 3.2)):
            m.segment(a, b, ra, rb, c['T'], part)
        foot = m.poly(x * side, y, [(12, 44), (12, 34), (13, 30), (16.5, 29.5), (18.5, 33), (21, 31.5), (24, 33.5),
                                    (23.5, 37), (28, 39.5), (27.5, 42.5), (20, 45), (16, 46.5)])
        foot = foot & (x * side > 0) & (z < np.interp(y, [29, 34, 38, 42, 47], [2.2, 3.2, 4.2, 5, 4]))
        m.add(foot, c['T'], part)
        for (cu, cs) in ((14.5, 29), (22.5, 32.5), (27.5, 40)):
            ci, cj = int(math.floor(side * cu)), int(cs)
            m.add(m.box(i=(ci - 1, ci) if side > 0 else (ci, ci + 1), j=(cj, cj + 2), k=(0, 1)), c['CR'], part)
            m.add(m.box(i=(ci - 1, ci) if side > 0 else (ci, ci + 1), j=(cj + 1, cj + 2), k=2), c['CR'], part)
        legs = m.of(part)
        m.paint(legs & (x * side < 13.6) & (z < 20) & (y < 44), c['CR'])
        m.speckle(legs, c['T'], c['TL'], .03, seed=23)

    # ── tail ──
    m.loft_y([(44, 8, 14, 22), (48, 7, 14, 21), (52, 5.5, 13, 19), (57, 4.2, 11, 16), (62, 3, 10, 13),
              (66, 2.2, 10, 12), (69, 1.2, 10, 11)], c['T'], 'tail', n=2.6)
    tail = m.of('tail')
    m.paint(tail & (z < np.interp(y, [44, 52, 57, 62, 70], [17, 15, 13, 11.5, 11])), c['CR'])
    m.speckle(tail, c['T'], c['TL'], .04, seed=29)

    # ── head ──
    head_rows = [(57, 8.2, 7, 20), (58, 9.4, 4, 21), (59, 10, 3, 22), (60, 10, 3, 23), (61, 10, 0, 25), (62, 10, 0, 25),
                 (64, 10, 0, 26), (66, 10, 2, 26), (67, 10, 4, 26), (68, 9.8, 5, 26), (69, 9.5, 6, 25), (70, 9, 7, 24),
                 (71, 8, 9, 23), (72, 7, 10, 22), (73, 6, 11, 21)]
    rows = np.array(head_rows, float)
    kk_ = k[0, 0, :].astype(float)
    w = np.interp(kk_, rows[:, 0], rows[:, 1])[None, None, :]
    j0 = np.interp(kk_, rows[:, 0], rows[:, 2])[None, None, :]
    j1 = np.interp(kk_, rows[:, 0], rows[:, 3] + 1)[None, None, :]
    # the head is a wedge in plan: each eye lies on the slanting flank and is seen from the front AND the side
    top_w = np.interp(y, [0, 2, 3, 5, 7, 9, 11, 12, 14, 19, 21, 23, 26, 27],
                      [1.8, 2.8, 3.6, 4.6, 5.6, 7.0, 8.6, 9.4, 10.2, 10, 9, 7.5, 5, 3])
    w = np.minimum(w, top_w)
    ym, yr = (j0 + j1) / 2, (j1 - j0) / 2
    ey = np.where(y < ym, 12.0, 2.4)
    head = ((ax / np.maximum(w, .5)) ** 6.0 + (np.abs(y - ym) / yr) ** ey <= 1.12) & (ax <= w) & (y >= j0) & (y <= j1)
    head &= (k >= 57) & (k <= 73)
    # the hooked tip of the beak
    head |= m.box(i=(-2, 1), j=(0, 3), k=60) | m.box(i=(-1, 0), j=(0, 2), k=59)
    m.add(head, c['T'], 'head')
    # light stripe over forehead and beak
    m.paint(m.of('head') & (np.abs(x) < 2.6) & (z > 62), c['T2'])
    m.paint(m.of('head') & (z < 60) & (y < 19) & ~(m.box(i=(-1, 0), j=(0, 2))), c['CR'])
    # ear discs
    for side, view in ((1, 'right'), (-1, 'left')):
        surf = m.depth(view, m.of('head'))[0]
        for jj in range(15, 22):
            for kk in range(62, 70):
                if m.octagon(np.array(jj), np.array(kk), 15, 21, 62, 69, 2):
                    ix = int(surf[jj + m.pad, kk])
                    m.add(m.box(i=ix - m.nx + side, j=jj, k=kk), c['T2'], 'head')
    pal = {'d': c['TD'], 'c': c['CR'], 'K': c['BK'], 'B': c['BR'], 'b': c['LB'], 'W': c['W'], 'n': h('2c6b5e'),
           'M': c['MD']}
    for view in ('right', 'left'):
        m.art(view, 0, 70, FACE2_S, pal, parts=('head',))
    # mark the eyes for blinking
    m.eye |= m.of('head') & (m.like(h('6e241c')) | m.like(c['BK']) | m.like(c['BR']) | m.like(c['LB']) | m.like(c['W'])) & (k >= 65) & (k <= 69)

    # ── corals ──
    pink = dict(main=c['CO'], dark=c['COD'], tip=c['COL'])
    m.coral([[(-.5, 17, 73), (-3, 13, 76), (-5, 11, 78), (-5, 10, 81)], [(-3, 13, 76), (-4, 13, 80)],
             [(-.5, 17, 73), (-2, 16, 78), (-3, 15, 82), (-3, 15, 84)], [(-2, 16, 79), (-1, 15, 81)],
             [(0, 18, 73), (0, 19, 79), (0, 20, 83), (0, 21, 85)], [(0, 19, 78), (1, 17, 81), (1, 16, 83)],
             [(0, 18, 75), (1, 19, 79), (2, 20, 83)], [(0, 19, 75), (2, 21, 77), (4, 23, 79), (5, 24, 81)],
             [(2, 21, 77), (3, 21, 80)],
             [(0, 18, 77), (-3, 18, 80), (-5, 19, 82)], [(0, 18, 77), (3, 17, 79), (5, 16, 81)]], pink, part='head')
    # on the shell: (branches), right side first (+x)
    m.coral([[(9, 40, 53), (11, 40, 60), (11, 39, 65), (10, 39, 68)], [(11, 40, 58), (13, 36, 61), (13, 34, 64)],
             [(10, 42, 55), (12, 45, 60), (13, 47, 64), (13, 48, 68)], [(12, 45, 60), (13, 50, 62), (14, 53, 63)],
             [(11, 40, 60), (8, 41, 64), (8, 41, 67)], [(12, 44, 58), (15, 45, 61), (16, 44, 64)]], pink)
    m.coral([[(-9, 40, 53), (-11, 39, 58), (-12, 37, 62), (-12, 36, 64)], [(-11, 39, 58), (-14, 40, 60), (-16, 40, 62)],
             [(-10, 41, 54), (-10, 43, 60), (-9, 43, 63)], [(-11, 38, 59), (-9, 37, 62)],
             [(-13, 41, 55), (-15, 44, 57), (-17, 45, 58)]], pink)
    m.coral([[(10, 50, 47), (12, 54, 52), (13, 56, 54), (13, 57, 56)], [(12, 54, 52), (14, 57, 51), (15, 60, 52)],
             [(11, 52, 49), (9, 56, 53), (9, 57, 55)]], pink)
    m.coral([[(-11, 46, 50), (-13, 48, 55), (-13, 49, 58)], [(-13, 48, 55), (-16, 50, 56), (-17, 51, 57)],
             [(-12, 47, 52), (-10, 50, 56), (-9, 51, 58)]], pink)
    m.coral([[(0, 63, 12), (0, 62, 16), (0, 61, 18)], [(0, 63, 13), (0, 65, 16), (0, 66, 18)],
             [(0, 65, 15), (0, 67, 16), (0, 68, 17)], [(0, 62, 15), (1, 60, 17)]], pink, part='tail', r=.75)

    # ── starfish, shells, barnacles ──
    m.emblem('right', 43, 49, ('......R.....',
                              '......RR....',
                              'RR...RRR....',
                              '.RRYLLYR....',
                              '..RLLLLR....',
                              '...LLLLYRRR.',
                              '...RYLLR.RRR',
                              '.RRLLLYR....',
                              'RRRR.RRR....',
                              'RR....RRR...',
                              'R......RR...',
                              '.......RR...'), c)
    for at, nrm, r in (((0.0, 55.0, 47.5), (0, .78, .62), 4.4), ((13.0, 58.0, 31.0), (.45, .88, .12), 4.4),
                       ((-13.0, 58.0, 31.0), (-.45, .88, .12), 4.4)):
        m.scallop(at, nrm, r, c['WS'], c['WSD'])
    for side, part in ((1, 'rf'), (-1, 'lf')):
        for (bu, bv, r) in ((16.0, 28.0, 1.7), (20.5, 30.5, 1.3), (16.5, 33.0, 1.2), (21.0, 26.5, .9)):
            col_ = np.nonzero(m.V[int(math.floor(side * bu)) + m.nx, int(bv) + m.pad])[0]
            col_ = col_[col_ < 62]
            if len(col_):
                m.barnacle((side * bu, bv, col_.max() + .5), (side * .35, -.45, .82), r, c['BA'], c['BAD'], part=part)
    for side, part in ((1, 'rf'), (-1, 'lf')):
        for bu, bk, r in ((17.0, 46.5, 1.6), (19.5, 45.0, 1.2), (16.0, 43.5, 1.1)):
            face_ = m.depth('front', m.V)[0]
            jj = int(face_[int(math.floor(side * bu)) + m.nx, int(bk)]) - m.pad
            if 0 < jj < 45:
                m.barnacle((side * bu, jj + .5, bk), (side * .2, -.97, .15), r, c['BA'], c['BAD'], part=part)
    for at, nrm in (((9.0, 39.0, 52.0), (.55, .2, .8)), ((16.0, 55.0, 42.0), (.75, .6, .3))):
        m.barnacle(at, nrm, 2.0, c['BA'], c['BAD'])
    nose_ = m.depth('front', m.of('head'))[0]
    for ii in (-2, 1):
        for kk in (65,):
            jj = int(nose_[ii + m.nx, kk])
            if m.V[ii + m.nx, jj, kk]:
                m.C[ii + m.nx, jj, kk] = h('123c3e')
    m.speckle(m.of('head') & (j > 8) & (k > 64), c['T'], c['TL'], .05, size=(3, 3, 2), seed=5)
    return m


# ═══════════════════════════ stage 3: Atollon ═══════════════════════════
# Finer grid: the sheet of this stage draws voxels of about 3 px in the side view (nose hole, beak steps,
# claw steps), 3.67 px in the larger front view. Everything below is traced in SHEET PIXELS and converted.
S3 = dict(S2, RD=h('1d505a'), RM=h('2c7480'), RL=h('92e6ee'), RG=h('10343c'), RK=h('45535d'),
          RKL=h('5a6a73'), RKD=h('333f48'), TR=h('805832'), TRD=h('5c3b20'), LF=h('5caa50'), LFD=h('3a7a36'),
          MR=h('6e222a'), TG=h('b04a54'), SF=h('ec6c34'), SFL=h('f88444'), SFY=h('f8b452'), ST=h('a0aeb0'),
          STL=h('b6c2c2'), STD=h('6e7e82'), EAR=h('e8dcb8'), GR=h('5c6468'), SHG=h('8a5626'), SHR=h('b57c36'),
          TDD=h('2c6c66'), CRL=h('ead8ac'), WS=h('f2dcc0'), WSD=h('c89c74'))


def atollon():
    c = S3
    m = Turtle(pitch=3.0, cx=256, ground=489, nose=521, nx=62, ny=172, nz=140)
    x, y, z = m.x, m.y, m.z
    ax = np.broadcast_to(np.abs(x), m.V.shape)
    zz = np.broadcast_to(z, m.V.shape)
    yy = np.broadcast_to(y, m.V.shape)
    xx = np.broadcast_to(x, m.V.shape)
    k1 = m.k[0, 0, :].astype(float) + .5
    j1 = m.j[0, :, 0].astype(float) + .5

    # sheet pixel -> cell: side view (j, k), front view (x, k)
    def sj(u):
        return (u - 521) / 3.0

    def sk(v):
        return (482 - v) / 3.0

    def fx(u):
        return (u - 256) / 3.667

    def fk(v):
        return (489 - v) / 3.667

    def rows(table, value):
        """table sorted by key -> np.interp over `value`, NaN outside."""
        t = np.array(sorted(table), float)
        out = [np.interp(value, t[:, 0], t[:, n]) for n in range(1, t.shape[1])]
        inside = (value >= t[0, 0]) & (value <= t[-1, 0])
        return out, inside

    def by_k(side, width, colour, part, n=2.6, mx=1):
        """Round volume sliced level by level. side = (v, u front, u back) from the side view, width =
        (v, centre x, half width) in cells; `mx` mirrors the centre."""
        (j0, j1_), in0 = rows([(sk(v), sj(a), sj(b)) for v, a, b in side], k1)
        (cx, w), _ = rows([(sk(v), a, b) for v, a, b in width], k1)
        ym, yr = ((j0 + j1_) / 2)[None, None, :], np.maximum((j1_ - j0) / 2, .6)[None, None, :]
        d = np.abs((x - mx * cx[None, None, :]) / np.maximum(w, .6)[None, None, :]) ** n + np.abs((y - ym) / yr) ** n
        mask = (d <= 1.0) & in0[None, None, :]
        m.add(mask, colour, part)
        return mask

    def by_j(side, width, colour, part, n=2.8):
        """Round volume sliced along the length. side = (u, v top, v bottom), width = (u, half width cells)."""
        (z1, z0), in0 = rows([(sj(u), sk(a), sk(b)) for u, a, b in side], j1)
        (w,), _ = rows([(sj(u), a) for u, a in width], j1)
        zm, zr = ((z0 + z1) / 2)[None, :, None], np.maximum((z1 - z0) / 2, .6)[None, :, None]
        d = np.abs(x / np.maximum(w, .6)[None, :, None]) ** n + np.abs((z - zm) / zr) ** n
        mask = (d <= 1.0) & in0[None, :, None]
        m.add(mask, colour, part)
        return mask

    # pixel-art on a view, given as polygons in sheet pixels
    def surface(view, among):
        return m.depth(view, among)

    def stamp(view, pts, colour, lift=0, among=None, part=None, rim=None, dk=0.0):
        """Every surface cell of `view` whose centre falls into the sheet-pixel polygon gets `colour`, plus `lift`
        voxels standing on it. view: front | right | left. `dk` shifts front-view rows (head: +7)."""
        among = m.V if among is None else among
        d, hit = surface(view, among)
        pts = np.array(pts, float)
        if view == 'front':
            a = (np.arange(d.shape[0]) - m.nx + .5) * 3.667 + 256
            b = 489 - (np.arange(d.shape[1]) + .5 - dk) * 3.667
        elif view == 'back':
            a = 256 - (np.arange(d.shape[0]) - m.nx + .5) * 3.667
            b = 998 - (np.arange(d.shape[1]) + .5) * 3.667
        else:
            a = 521 + (np.arange(d.shape[0]) - m.pad + .5) * 3.0
            b = 482 - (np.arange(d.shape[1]) + .5) * 3.0
        inside = m.poly(a[:, None], b[None, :], [tuple(p) for p in pts]) & hit
        axis, high = m._view(view)
        sgn = 1 if high else -1
        done = []
        for u, v in np.argwhere(inside):
            at = int(d[u, v])
            idx = [int(u), int(v)]
            idx.insert(axis, at)
            p = m.P[tuple(idx)] if part is None else PARTS.index(part)
            edge = not (0 < u < d.shape[0] - 1 and 0 < v < d.shape[1] - 1
                        and inside[u - 1, v] and inside[u + 1, v] and inside[u, v + 1] and inside[u, v - 1])
            tone = rim if (rim is not None and edge) else colour
            for s in range(0, lift + 1):
                idx[axis] = at + sgn * s
                if 0 <= idx[axis] < m.V.shape[axis]:
                    m.V[tuple(idx)] = True
                    m.C[tuple(idx)] = tone
                    m.P[tuple(idx)] = p
                    done.append(tuple(idx))
        return done

    def stone(view, u0, v0, u1, v1, part, lift=1):
        du, dv = (u1 - u0) * .26, (v1 - v0) * .26
        pts = [(u0 + du, v0), (u1 - du, v0), (u1, v0 + dv), (u1, v1 - dv), (u1 - du, v1), (u0 + du, v1),
               (u0, v1 - dv), (u0, v0 + dv)]
        cells = stamp(view, pts, c['ST'], lift=lift, among=m.of(part), part=part, rim=c['STD'])
        top = [(u0 + du, v0 - 1), (u1 - du, v0 - 1), (u1 - du, v0 + 5), (u0 + du, v0 + 5)]
        stamp(view, top, c['STL'], among=m.of(part), part=part)
        return cells

    # ── trunk and plastron ──
    by_k([(225, 640, 800), (260, 628, 830), (300, 632, 850), (340, 636, 862), (380, 660, 858), (405, 700, 840),
          (420, 720, 815)],
         [(225, 0, 16), (260, 0, 22), (300, 0, 24), (340, 0, 25), (380, 0, 24), (405, 0, 19), (420, 0, 12)],
         c['BEL'], 'body', n=2.8)
    # chest: two columns of domed plates
    chest_front = np.interp(zz, [13, 17, 21, 30, 40, 47, 52], [63, 59, 55, 47.5, 40, 36, 39])
    chest_half = np.interp(zz, [13, 17, 21, 30, 40, 45, 50], [6, 13, 18, 21.5, 21.5, 17, 11])
    u_ = np.clip((ax - 10.5) / 11.0, -1, 1)
    bulge = np.zeros(m.V.shape, np.float32)
    for z_lo, z_hi in ((13, 24), (24, 36), (36, 50)):
        t_ = np.clip((zz - (z_lo + z_hi) / 2) / ((z_hi - z_lo) / 2), -1, 1)
        inrow = (zz >= z_lo) & (zz < z_hi)
        bulge = np.where(inrow, 3.6 * np.sqrt(np.clip(1 - np.abs(t_) ** 2.6, 0, 1))
                         * np.sqrt(np.clip(1 - np.abs(u_) ** 2.6, 0, 1)), bulge)
    chest = (zz >= 13) & (zz < 50) & (ax <= chest_half) & (yy >= chest_front - bulge) & (yy < chest_front + 16)
    m.carve((zz >= 10) & (zz < 50) & (ax <= 23) & (yy < chest_front - bulge) & (yy < 70) & m.of('body'))
    m.add(chest, c['BEL'])
    groove = (ax < 1) | (np.abs(zz - 24) < .6) | (np.abs(zz - 36) < .6)
    front_skin = chest & (yy < chest_front - bulge + 2.2)
    m.paint(front_skin & ~groove, c['CRL'])
    m.paint(front_skin & groove, c['CRD'])
    m.paint(front_skin & (bulge > 2.9) & ~groove, h('fbeac2'))
    # the flank of the plastron, seen between the legs: plate seams
    belly = m.of('body') & (zz < 46) & (yy > 56)
    m.paint(belly & ((np.abs(yy - 72) < .6) | (np.abs(yy - 90) < .6) | (np.abs(zz - (31 + (yy > 72) * 2)) < .6)
                     | (np.abs(zz - 40) < .6)), c['CRD'])

    # ── neck ──
    neck = by_k([(228, 590, 640), (240, 578, 646), (260, 596, 656), (280, 601, 668), (300, 612, 683),
                 (320, 626, 697), (342, 638, 706)],
                [(228, 0, 9.5), (240, 0, 10.5), (262, 0, 11.3), (285, 0, 13), (300, 0, 12.2), (342, 0, 12.5)],
                c['T'], 'body', n=2.5)
    cream_u = np.interp(zz, [sk(v) for v in (342, 320, 305, 290, 275, 262, 250, 230)],
                        [660, 641, 640, 628, 614, 601, 592, 590])
    throat = neck & (521 + yy * 3.0 < cream_u)
    m.paint(throat, h('f8e8c2'))
    m.paint(throat & (np.floor_divide(m.k + 1, 3) % 2 == 0), h('ead4a4'))
    m.paint(throat & (ax < 4) & (np.floor_divide(m.k + 1, 3) % 2 == 1), c['CRL'])
    # curved scale seams on the flanks of the neck
    for seam in ([(600, 232), (622, 248), (632, 272), (650, 300), (652, 330)],
                 [(622, 214), (645, 238), (656, 262), (672, 286), (680, 310)],
                 [(588, 240), (600, 252), (607, 262)]):
        for view in ('right', 'left'):
            for (u0, v0), (u1, v1) in zip(seam, seam[1:]):
                stamp(view, [(u0 - 1.8, v0), (u0 + 1.8, v0), (u1 + 1.8, v1), (u1 - 1.8, v1)], c['TDD'],
                      among=m.of('body'))

    # ── shoulders: the broad teal collar between neck, shell and front legs ──
    for side in (1, -1):
        for a, b, ra, rb in (((side * 8, 52, 53), (side * 28, 52, 52), 11.0, 10.5),
                             ((side * 28, 52, 52), (side * 38, 50, 40), 10.5, 9.5),
                             ((side * 10, 56, 62), (side * 24, 57, 57), 7.0, 7.0)):
            m.segment(a, b, ra, rb, c['T'])
    for side in (1, -1):                        # round scale bosses on the shoulders, as in the front view
        for bx, bk, br in ((27, 50, 7.0), (19, 57, 5.0), (33, 41, 5.0)):
            face = m.depth('front', m.V)[0]
            for ii in range(int(side * bx - br - 1), int(side * bx + br + 2)):
                for kk in range(int(bk - br * .75 - 1), int(bk + br * .75 + 2)):
                    d_ = math.hypot((ii + .5 - side * bx) / br, (kk + .5 - bk) / (br * .75))
                    if d_ <= 1:
                        jj = int(face[ii + m.nx, kk]) - m.pad
                        if 30 < jj < 60:
                            m.add(m.box(i=ii, j=jj - 1, k=kk), c['T'] if d_ < .78 else c['TDD'])

    # ── front legs ──
    side_leg = [(268, 646, 694), (290, 640, 700), (300, 636, 703), (320, 634, 706), (340, 636, 706), (360, 642, 703),
                (375, 642, 700), (390, 637, 699), (400, 633, 697), (410, 628, 694), (420, 624, 691),
                (430, 621, 686), (440, 618, 680), (450, 617, 672), (460, 608, 669), (470, 598, 666), (482, 596, 660)]
    front_leg = [(268, 165, 220), (285, 128, 220), (300, 112, 214), (320, 101, 186), (340, 92, 166),
                 (350, 86, 156), (370, 78, 150), (400, 69, 152), (420, 71, 150), (440, 75, 152), (455, 70, 160),
                 (470, 61, 170), (489, 56, 172)]
    # front view rows use the front scale, so the two tables meet at the same level k
    width = [(482 - fk(v) * 3.0, (256 - (a + b) / 2) / 3.667, (b - a) / 2 / 3.667) for v, a, b in front_leg]
    for side, part in ((1, 'rf'), (-1, 'lf')):
        by_k(side_leg, width, c['T'], part, n=2.7, mx=side)
        # foot: four separate toes fanning from the ankle (outer one out, inner one in), a claw on each
        m.carve(m.of(part) & (zz < 9) & (yy < 36))
        m.segment((side * 38, 42, 10), (side * 38, 36, 5), 9.0, 7.5, c['T'], part)
        for tx, ty in ((47.5, 32.0), (42.5, 29.5), (33.5, 29.5), (28.0, 32.5)):
            toe(m, part, (side * 38, 39, 6.0), (side * tx, ty, 4.2), 4.4, 3.9, 3.0, 2.2, c['T'], c['CR'], c['CRL'])
    legs = m.of('rf', 'lf')
    m.speckle(legs, c['T'], c['TL'], .05, size=(2, 2, 2), seed=37)
    m.speckle(legs, c['T'], c['TD'], .09, size=(3, 3, 2), seed=38)
    m.paint(legs & m.like(c['T']) & (ax < np.interp(zz, [4, 20, 30, 40], [30, 27, 24, 20])) & (zz < 40) & (zz > 10)
            & (yy < 50), c['CR'])
    rear_line = np.interp(zz, [sk(v) for v in (482, 460, 440, 420, 400)], [34, 41, 46, 53, 58])
    m.paint(legs & m.like(c['T']) & (yy > rear_line) & (zz < 26) & (zz > 9), c['CR'])
    # stone plates: front face (traced in the front view) and outer flank (side view)
    front_stones = ((89, 360, 114, 386), (87, 390, 118, 415), (89, 418, 115, 438), (90, 443, 114, 451),
                    (62, 369, 87, 389), (58, 396, 83, 417), (61, 420, 84, 440), (66, 351, 81, 368),
                    (116, 378, 130, 393), (119, 399, 135, 415), (119, 422, 136, 438))
    for part, mirror_ in (('lf', False), ('rf', True)):
        for u0, v0, u1, v1 in front_stones:
            a, b = (512 - u1, 512 - u0) if mirror_ else (u0, u1)
            stone('front', a, v0, b, v1, part, lift=2)
    side_stones = ((663, 373, 675, 388), (652, 388, 678, 406), (643, 408, 667, 425), (636, 428, 652, 444),
                   (640, 373, 659, 398), (625, 402, 644, 421), (615, 422, 637, 441), (666, 410, 678, 423),
                   (651, 424, 668, 443), (630, 380, 645, 398))
    for part, view in (('rf', 'right'), ('lf', 'left')):
        for u0, v0, u1, v1 in side_stones:
            stone(view, u0, v0, u1, v1, part, lift=1)

    # ── hind legs: heavy thigh, waist, broad foot ──
    side_hind = [(355, 815, 862), (375, 812, 866), (390, 805, 872), (400, 800, 875), (410, 799, 871),
                 (420, 801, 860), (430, 806, 861), (440, 814, 874), (450, 821, 880), (460, 822, 882),
                 (470, 813, 881), (482, 808, 879)]
    width = [(355, 24, 8), (380, 27, 10), (400, 28.5, 10.5), (420, 28.5, 9), (440, 29, 8), (460, 29.5, 8.5),
             (472, 30, 10.5), (482, 30, 11)]
    for side, part in ((1, 'rh'), (-1, 'lh')):
        by_k(side_hind, width, c['T'], part, n=2.6, mx=side)
        m.carve(m.of(part) & (zz < 8) & (yy < sj(830)))
        m.segment((side * 30, sj(850), 8), (side * 30, sj(826), 4.5), 8.0, 6.5, c['T'], part)
        for tx, ty in ((39.5, sj(832)), (31.0, sj(826)), (22.5, sj(830))):
            toe(m, part, (side * 30, sj(840), 5.5), (side * tx, ty, 3.7), 4.3, 3.7, 2.8, 2.1, c['T'], c['CR'], c['CRL'])
    legs = m.of('rh', 'lh')
    m.C[legs & m.like(c['T'])] = np.minimum(np.array(c['T']) * 1.07, 1.0)
    m.C[legs & m.like(c['CR'])] = c['CRL']
    m.speckle(legs, c['T'], c['TL'], .05, seed=39)
    m.speckle(legs, c['T'], c['TD'], .09, size=(3, 3, 2), seed=40)
    m.paint(legs & (ax < 22.5) & (zz < 30) & (zz > 9), c['CR'])
    for view, part in (('right', 'rh'), ('left', 'lh')):   # the little ring on the knee
        for pts, col in (([(835, 384), (843, 384), (846, 389), (843, 394), (835, 394), (833, 389)], c['EAR']),
                         ([(837.5, 387), (841.5, 387), (841.5, 391), (837.5, 391)], c['GR'])):
            stamp(view, pts, col, lift=1 if col is c['EAR'] else 0, among=m.of(part))

    # ── tail ──
    by_j([(838, 362, 405), (870, 369, 414), (890, 374, 426), (910, 385, 433), (930, 399, 439), (950, 405, 443),
          (965, 415, 443), (980, 420, 440), (1000, 422, 436), (1012, 427, 433)],
         [(838, 13), (870, 11), (900, 9.5), (930, 7.5), (960, 5.8), (990, 3.8), (1012, 1.4)], c['T'], 'tail', n=2.5)
    tail = m.of('tail')
    under = np.interp(yy, [sj(u) for u in (838, 870, 890, 910, 930, 950, 980, 1012)],
                      [sk(v) for v in (392, 400, 410, 418, 424, 429, 430, 430)])
    m.paint(tail & (zz < under), c['CR'])
    m.paint(tail & m.like(c['CR']) & (np.floor_divide(m.j, 4) % 2 == 0), c['CRD'])
    m.speckle(tail, c['T'], c['TL'], .07, seed=41)
    m.speckle(tail, c['T'], c['TD'], .09, size=(3, 3, 2), seed=42)

    # ── carapace ──
    def rim_base(xv, jv):
        ang = np.abs(np.arctan2(xv / 50.0, -(jv - 87.0) / 42.0))
        return np.interp(ang, [0, .35, .6, .9, 1.25, 1.57, 2.1, 2.6, 3.15], [83, 80, 72, 61, 50, 45, 42, 39, 37])

    H_ = [(662, 250), (668, 232), (680, 220), (690, 214), (700, 209), (720, 203), (750, 200), (780, 199),
          (810, 205), (840, 224), (860, 247), (875, 270), (890, 296), (900, 320), (910, 345)]
    W_ = [(46, 20), (50, 33), (58, 43), (70, 48), (88, 49.5), (100, 48), (112, 42), (120, 34), (126, 25), (131, 8)]
    jj1 = j1
    Hj = np.interp(jj1, [sj(u) for u, v in H_], [sk(v) for u, v in H_])[None, :]
    Wj = np.interp(jj1, [a for a, b in W_], [b for a, b in W_])[None, :]
    within = ((jj1 >= 46) & (jj1 <= 131))[None, :]
    X2, J2 = np.meshgrid(m.x[:, 0, 0], jj1, indexing='ij')
    base = rim_base(X2, J2)
    rx = np.clip(np.abs(X2) / Wj, 0, 1.2)
    top = base + np.maximum(Hj - base, 1.0) * np.clip(1 - rx ** 2.7, 0, 1) ** .55
    inside = within & (rx <= .97)

    # hexagonal plates: seeds on the dome, the grooves where two seeds are equally near
    seeds = [(0, 57), (0, 74), (0, 95), (0, 114), (0, 130)]
    for u, v in ((22, 62), (27, 84), (26, 106), (22, 126), (44, 70), (46, 95), (42, 118), (35, 48)):
        seeds += [(u, v), (-u, v)]

    def top_at(u, v):
        return float(top[int(math.floor(u)) + m.nx, int(math.floor(v)) + m.pad])

    cen = [(u, v, top_at(u, v)) for u, v in seeds if v < 96]

    def from_back(u, v):
        xv, zv = fx(512 - u), (998 - v) / 3.667
        col = top[int(math.floor(xv)) + m.nx]
        hit = np.nonzero((col >= zv) & within[0] & (jj1 > 80))[0]
        jv = float(jj1[hit.max()]) if len(hit) else float(jj1[int(np.argmax(col * within[0]))])
        return (xv, jv, min(zv, top_at(xv, jv)))

    for u, v in ((256, 682), (256, 748), (256, 832), (182, 805), (330, 805), (122, 772), (390, 772),
                 (162, 725), (350, 725)):
        cen.append(from_back(u, v))
    d_ = np.stack([np.sqrt((X2 - u) ** 2 + (J2 - v) ** 2 + ((top - w_) * .8) ** 2) for u, v, w_ in cen], -1)
    order = np.argsort(d_, -1)[..., :2]
    first = np.take_along_axis(d_, order[..., :1], -1)[..., 0]
    second = np.take_along_axis(d_, order[..., 1:], -1)[..., 0]
    edge = (second - first) / 2
    # every plate is a low stepped pyramid: three terraces above the groove
    step = np.zeros(edge.shape)
    for need in (1.3, 4.0, 6.6):
        step += edge > need
    surf = np.round(top) + step - 1
    surf = np.where(rx > .9, np.round(top) + np.minimum(step, 1) - 1, surf)
    K3 = m.k[0, 0, :][None, None, :]
    dome = inside[..., None] & (K3 <= surf[..., None]) & (K3 >= (base - 5)[..., None])
    dome &= ~((yy < 54) & (zz < 74))                      # leave the neck its room
    m.add(dome, c['SH'])
    near = dome & (K3 >= (surf - 3)[..., None])
    e3 = np.broadcast_to(edge[..., None], m.V.shape)
    m.paint(near & (e3 <= 1.3), c['SHG'])
    m.paint(near & (e3 > 1.3) & (e3 <= 2.4), c['SHR'])
    m.paint(near & (((e3 > 4.0) & (e3 <= 4.7)) | ((e3 > 6.6) & (e3 <= 7.3))), c['SHD'])
    m.paint(near & (e3 > 8.4), h('dcae5e'))

    # the rim: a row of fat rounded beads riding the edge of the dome, dark above, bright below
    ts = np.linspace(-math.pi, math.pi, 721)
    px_ = 50.0 * np.sign(np.sin(ts)) * np.abs(np.sin(ts)) ** .78
    pj_ = 87.0 - 43.0 * np.sign(np.cos(ts)) * np.abs(np.cos(ts)) ** .78
    pk_ = rim_base(px_, pj_)
    pts = np.stack([px_, pj_, pk_], 1)
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    half_len = arc[-1] / 2
    count = max(int(round(half_len / 14.0)), 1)
    bead = half_len / count
    band = (zz > 28) & (zz < 92) & (yy > 36) & (yy < 140) & (ax < 60)
    band &= (ax > 6) | (yy > 120) | (zz > 76)
    idx = np.nonzero(band)
    P3 = np.stack([xx[idx], yy[idx], zz[idx]], 1).astype(np.float32)
    best = np.full(len(P3), 1e9, np.float32)
    which = np.zeros(len(P3), np.int32)
    for n_, p_ in enumerate(pts.astype(np.float32)):
        dd = (P3[:, 0] - p_[0]) ** 2 + (P3[:, 1] - p_[1]) ** 2
        dd += np.where(np.abs(P3[:, 2] - p_[2]) > 14, 1e6, 0)
        better = dd < best
        best[better], which[better] = dd[better], n_
    dz = P3[:, 2] - pk_[which]
    frac = (np.abs(arc[which] - half_len) / bead) % 1.0              # mirrored: beads meet at the front
    round_ = np.clip(1 - np.abs(2 * frac - 1) ** 4, 0, 1) ** .5
    rh = 3.2 + 2.0 * round_                                          # reach outwards
    rv = 3.4 + 2.2 * round_                                          # half height
    flat = np.sqrt(best)
    m_ = (np.abs(flat / rh) ** 2.6 + np.abs((dz + .5) / rv) ** 2.6) <= 1.0

    def mask_of(sel):
        out = np.zeros(m.V.shape, bool)
        out[tuple(a[sel] for a in idx)] = True
        return out

    rim = mask_of(m_)
    m.add(rim, c['RM'])
    m.paint(mask_of(m_ & (dz > 1.0)), c['RD'])
    m.paint(mask_of(m_ & (dz < -.6)), c['RL'])
    m.paint(mask_of(m_ & ((frac < .09) | (frac > .91))), c['RG'])
    m.speckle(rim, c['RD'], c['RM'], .12, seed=35)
    m.speckle(rim, c['RL'], c['RM'], .08, seed=36)

    # ── head: upper beak, open mouth, lower jaw ──
    up = by_j([(521, 228, 250), (525, 222, 248), (530, 218, 243), (535, 215, 245), (540, 211, 246), (550, 206, 243),
               (558, 203, 246), (566, 201, 246), (575, 200, 241), (585, 199, 237), (595, 199, 244), (605, 200, 256),
               (615, 201, 262), (625, 204, 264), (635, 214, 264), (646, 232, 262)],
              [(521, 3.2), (527, 5.6), (535, 8.0), (545, 9.8), (556, 11.5), (620, 11.5), (635, 10.5), (646, 8.5)],
              c['T'], 'head', n=3.0)
    jaw = by_j([(530, 258, 268), (535, 256, 273), (540, 255, 276), (550, 251, 275), (560, 247, 273),
                (570, 241, 273), (580, 237, 275), (590, 240, 278), (600, 250, 282), (612, 262, 292)],
               [(530, 5.5), (540, 8.5), (556, 11.0), (575, 11.8), (612, 11.0)], c['CR'], 'head', n=3.0)
    # the lips of the lower jaw rise towards the corners of the mouth, those of the beak too
    lift_x = np.clip((ax - 2.5) * .6, 0, 3.5)
    jaw_top = np.interp(yy, [sj(u) for u in (530, 540, 550, 560, 570, 580)],
                        [sk(v) for v in (258, 255, 251, 247, 241, 237)])
    side_wall = (yy >= 14) & (yy < 20) & (ax > 6) & (zz > jaw_top) & (zz < jaw_top + lift_x) & (ax < 11.4)
    m.add(side_wall & ~m.V, c['CR'], 'head')
    beak_low = np.interp(yy, [sj(u) for u in (521, 530, 540, 550, 566, 585)],
                         [sk(v) for v in (249, 243, 245, 242, 245, 238)])
    m.carve(m.of('head') & (yy < 16) & (zz < beak_low + np.clip((ax - 2.5) * .35, 0, 2.2)) & (zz > jaw_top + np.where(yy < 8, np.minimum(lift_x, 2), lift_x)))
    # the inside of the mouth: a dark red back wall, deeper in the middle, and the tongue
    inner = (yy >= 12 + np.clip(ax - 6, 0, 6) * 1.2) & (yy < 22) & (ax < 9.6) & (zz >= jaw_top - 1) & (zz < beak_low + 3)
    m.add(inner & ~m.V, c['MR'], 'head')
    m.paint(inner & (np.abs(zz - jaw_top) > 1) & (yy < 15), c['MR'])
    floor_ = (yy >= 4) & (yy < 14) & (ax < 7.5) & (zz >= jaw_top - 1.2) & (zz < jaw_top + .2)
    m.paint(floor_, c['TG'])
    m.add((yy >= 6) & (yy < 13) & (ax < 4) & (zz >= jaw_top) & (zz < jaw_top + 1.2) & ~m.V, c['TG'], 'head')
    m.paint(m.of('head') & jaw & m.like(c['CR']) & (zz < np.interp(yy, [3, 12, 30], [70, 69, 67]))
            & (np.floor_divide(m.j, 3) % 2 == 0), h('cfb27e'))
    # snout ridge: a lighter band down the middle of the beak, the hooked tip
    m.paint(up & (ax < 3.2) & (yy < 12), h('7cc4b0'))
    m.paint(up & (ax < 2.2) & (yy >= 12) & (yy < 24) & (zz > 88), c['T2'])

    # eyes: a slanted facet on either side of the snout, seen from the front and from the side
    j_eye = 6.6 + (ax - 5.0) * 1.55
    socket = m.of('head') & (ax >= 5) & (ax < 12) & (zz >= 83) & (zz < 92) & (yy < j_eye)
    m.carve(socket)
    skin = m.of('head') & (ax >= 5) & (ax < 12) & (zz >= 83) & (zz < 92) & (yy >= j_eye - .2) & (yy < j_eye + 2.6)
    m.add(skin, c['T'], 'head')
    brow = (ax >= 5) & (ax < 12) & (yy >= j_eye - 2.4) & (yy < j_eye + 2) & \
        (zz >= 88.4 + np.clip(ax - 6, 0, 3.4)) & (zz < 90.6 + np.clip(ax - 6, 0, 3.4))
    m.add(brow, c['T'], 'head')
    pal = {'n': c['TDD'], 'K': c['BK'], 'B': h('581d12'), 'W': h('fff8ee'), 'g': h('e8d8c8')}
    #     |x| = 5   6   7   8   9  10
    eye_rows = ((91, '....nn'),
                (90, '...nnn'),
                (89, '..nnKn'),
                (88, '.nnKWn'),
                (87, 'nnKgWn'),
                (86, 'nKBBWn'),
                (85, '.nnnn.'))
    for side in (1, -1):
        face = m.depth('front', m.of('head'))[0]
        for kk, row in eye_rows:
            for n_, ch in enumerate(row):
                if ch == '.':
                    continue
                a = 5 + n_
                ii = a if side > 0 else -1 - a
                jj = int(face[ii + m.nx, kk]) - m.pad
                for deep in (0, 1):
                    if m.V[ii + m.nx, jj + m.pad + deep, kk]:
                        m.C[ii + m.nx, jj + m.pad + deep, kk] = pal[ch]
                        if ch in 'KBWg':
                            m.eye[ii + m.nx, jj + m.pad + deep, kk] = True
    for view in ('right', 'left'):
        d_, hit_ = m.depth(view, m.of('head'))
        front_ = m.depth('front', m.V)[0]
        for pts_, col_ in (([(547, 213.5), (562, 212), (565, 218), (562, 227), (548, 228), (543, 222)], h('150a0a')),
                           ([(547, 219), (556, 217), (556, 227), (548, 227)], h('46170f')),
                           ([(550, 219), (555, 219), (555, 224), (550, 224)], h('0c0606')),
                           ([(556.5, 216), (562, 217), (561, 227), (556.5, 227)], h('fff8ee')),
                           ([(548, 218), (551, 218), (551, 221), (548, 221)], h('ffffff'))):
            a_ = 521 + (np.arange(d_.shape[0]) - m.pad + .5) * 3.0
            b_ = 482 - (np.arange(d_.shape[1]) + .5) * 3.0
            for u_, v_ in np.argwhere(m.poly(a_[:, None], b_[None, :], pts_) & hit_):
                x_ = int(d_[u_, v_])
                seen = int(front_[x_, v_]) == u_
                xa = abs(x_ - m.nx + .5)
                slope = (xa < 8 and v_ >= 89) or (xa < 7 and v_ >= 88)      # the brow slants down to the middle
                pupil = np.allclose(m.C[x_, u_, v_], pal['B'], atol=.02)
                if not seen or col_[2] > .95 or (col_[0] < .5 and m.C[x_, u_, v_][0] < .5 and not slope and not pupil):
                    m.C[x_, u_, v_] = col_
                    m.eye[x_, u_, v_] = True
    for view in ('right', 'left'):
        d_, hit_ = m.depth(view, m.of('head'))
        a_ = 521 + (np.arange(d_.shape[0]) - m.pad + .5) * 3.0
        b_ = 482 - (np.arange(d_.shape[1]) + .5) * 3.0
        for pts_ in ([(566, 229), (592, 228), (592, 242), (566, 244)], [(537, 232), (547, 232), (547, 240), (537, 240)]):
            for u_, v_ in np.argwhere(m.poly(a_[:, None], b_[None, :], pts_) & hit_):
                x_ = int(d_[u_, v_])
                col_ = m.C[x_, u_, v_]
                if col_[0] > col_[1] * 1.02:                 # cream or the red of the mouth
                    m.C[x_, u_, v_] = c['T']
    # nostrils
    for ii in (-3, 2):
        face = m.depth('front', m.of('head'))[0]
        for kk in (84, 85):
            jj = int(face[ii + m.nx, kk]) - m.pad
            m.C[ii + m.nx, jj + m.pad, kk] = h('123c3e')
    for view in ('right', 'left'):
        # ear ring
        stamp(view, [(582, 218), (588, 218), (591, 221), (591, 226), (588, 229), (582, 229), (579, 226), (579, 221)],
              c['EAR'], lift=1, among=m.of('head'))
        stamp(view, [(582, 221), (588, 221), (588, 227), (582, 227)], c['GR'], lift=0, among=m.of('head'))
        # seams of the cheek scales
        for u0, v0, u1, v1 in ((570, 206, 574, 222), (574, 222, 570, 235), (600, 205, 605, 222), (605, 222, 598, 238)):
            stamp(view, [(u0 - 1.6, v0), (u0 + 1.6, v0), (u1 + 1.6, v1), (u1 - 1.6, v1)], c['TDD'],
                  among=m.of('head'))
    head = m.of('head')
    m.speckle(head & (yy > 14), c['T'], c['TD'], .07, size=(3, 3, 2), seed=44)

    # the grin: a crescent, deep in the middle, its corners climbing into the cheeks
    for n_ in range(-9, 9):                     # further out the side profile of jaw and beak stays open
        xv = abs(n_ + .5)
        front = int(round(float(np.interp(xv, [0, 3.2, 5.6, 8, 9.8, 10.5], [3, 3.5, 4.5, 6.5, 9, 11]))))
        top_ = 76.4 if xv < 2 else 77.0 + 3.8 * (xv / 10.0) ** 2
        low_ = 73.6 + 6.0 * (xv / 10.0) ** 2.2
        ii = n_ + m.nx
        for kk in range(68, 84):
            zc = kk + .5
            for jj in range(0, front + 8):
                at = (ii, jj + m.pad, kk)
                if low_ <= zc < top_:
                    if jj < front + 3:
                        m.V[at] = False
                        m.eye[at] = False
                        continue
                    col = h('4e141c') if zc > (low_ + top_) / 2 else c['MR']
                elif top_ <= zc < top_ + 2.0:
                    if jj < front:
                        continue
                    col = c['T'] if xv >= 2 else h('7cc4b0')
                elif low_ - 3.0 <= zc < low_:
                    if jj < front or jj > front + 3:
                        continue
                    col = c['CRL']
                else:
                    continue
                if low_ <= zc < top_ or not m.V[at] or jj < front + 2:
                    m.V[at] = True
                    m.C[at] = col
                    m.P[at] = PARTS.index('head')
    # the light pink tuft that hangs onto the forehead
    for n_ in (-2, -1, 0, 1):
        for kk in range(91, 96):
            col_ = np.nonzero(m.V[n_ + m.nx, m.pad:m.pad + 30, kk])[0]
            if len(col_):
                m.V[n_ + m.nx, m.pad + int(col_[0]) - 1, kk] = True
                m.C[n_ + m.nx, m.pad + int(col_[0]) - 1, kk] = c['CO'] if kk % 3 else c['COL']
                m.P[n_ + m.nx, m.pad + int(col_[0]) - 1, kk] = PARTS.index('head')
    # ── the upper beak, column by column: one smooth teal bill ending in one hook ──
    # lower edge (cells k) as the side sheet draws it, per cell of depth: hook, notch, two small teeth, corner
    low_side = np.interp(yy, [.5, 1.5, 2.5, 3.5, 4.9, 5.0, 7.9, 8.0, 9.9, 10.0, 14.9, 15.0, 19],
                         [78, 77, 79, 80, 80, 79, 79, 80, 80, 79, 79, 80, 82])
    # and as the front sheet draws it, per column: the curved upper lip
    low_front = np.interp(ax, [0, 1.6, 2.5, 3.5, 4.5, 5.5, 11.5], [77, 77, 78, 79, 79, 80, 80])
    bill_low = np.floor(np.maximum(low_side, low_front) + .5)
    half_w = np.interp(yy, [sj(u) for u in (521, 527, 535, 545, 556, 620)], [3.0, 5.6, 8.0, 9.8, 11.4, 11.4])
    rounding = np.clip(1.0 - (zz - bill_low), 0, 1) * .8
    ztop = np.where(ax < 5, np.interp(yy, [0, 2, 18], [85, 87, 87]), 83)          # ends below the eyes
    bill = (ax < half_w - np.where(half_w > 5, rounding, 0)) & (yy > 0) & (yy < 18) & (zz >= bill_low) & (zz < ztop)
    red = m.like(c['MR']) | m.like(h('4e141c')) | m.like(c['TG'])
    under = m.of('head') & (yy < 18) & (zz >= 74) & (zz < bill_low) & (ax < 11.5) & ~(red & (yy >= 11))
    m.carve(under & ~jaw)
    teeth = m.like(c['CR']) | m.like(c['CRL']) | m.like(h('cfb27e'))
    m.paint(under & jaw & ~teeth & ~red, c['CR'])
    m.add(bill & ~m.V, c['T'], 'head')
    keep = m.eye | ((ax >= 5) & (zz >= 83))
    m.paint(bill & ~keep, c['T'])
    skin = m.of('head') & (yy < 18) & (zz >= bill_low) & (zz < 91) & (ax < 11.5) & ~keep & ~red
    m.paint(skin, c['T'])
    m.paint(skin & (zz < 81) & (yy < 13), h('66ac98'))
    m.paint(skin & (zz < 81) & (yy < 13) & (np.floor_divide(m.j, 2) % 2 == 0) & (ax >= 3), h('5ea692'))
    m.paint(skin & (ax < 3.0) & (yy < 12), h('7cc4b0'))
    m.paint(skin & (yy < 2.5) & (ax < 2.0) & (zz < 80), h('8cd2bc'))           # the hooked tip
    for view in ('right', 'left'):
        stamp(view, [(563, 243), (570, 239), (576, 235), (579, 238), (572, 243), (566, 247)], h('3a1016'),
              among=m.of('head'))
    for ii in (-3, 2):
        face = m.depth('front', m.of('head'))[0]
        for kk in (84, 85):
            m.C[ii + m.nx, int(face[ii + m.nx, kk]), kk] = h('123c3e')
    for view in ('right', 'left'):                                            # nostril dot in the side view
        stamp(view, [(522.2, 224), (525.8, 224), (525.8, 228), (522.2, 228)], h('123c3e'), among=m.of('head'))
    for ii in (-8, 7):                                                        # the two small fangs
        face = m.depth('front', m.of('head'))[0]
        for kk in (80, 81, 82):
            jf = int(face[ii + m.nx, kk])
            for deep in range(3 if kk < 82 else 2):
                m.C[ii + m.nx, jf + deep, kk] = h('c8d0a0')
    # the corner of the mouth: the cream lower jaw climbs to meet the bill, as the side sheet draws it
    jaw_line = np.interp(yy, [sj(u) for u in (546, 556, 564, 570, 578)], [sk(v) for v in (252, 249, 245, 240, 237)])
    corner = (yy >= 10) & (yy < 19) & (ax >= 6) & (ax < 10.6) & (zz >= 74) & (zz < jaw_line) & (zz < bill_low)
    m.add(corner, c['CR'], 'head')

    # ── sea life ──
    def surf_z(u, v):
        col = np.nonzero(m.V[int(math.floor(u)) + m.nx, int(v) + m.pad])[0]
        return float(col.max()) if len(col) else 40.0

    def walk_line(pts_):
        cells = [tuple(int(math.floor(q_)) for q_ in pts_[0])]
        for b_ in pts_[1:]:
            a_ = np.array(cells[-1])
            dd = np.array([int(math.floor(q_)) for q_ in b_]) - a_
            done = np.zeros(3)
            for _ in range(int(np.abs(dd).sum())):
                frac_ = np.where(dd != 0, (done + 1) / np.maximum(np.abs(dd), 1), np.inf)
                frac_[done >= np.abs(dd)] = np.inf
                done[int(np.argmin(frac_))] += 1
                cells.append(tuple((a_ + np.sign(dd) * done).astype(int)))
        return cells

    def stick(pts_, tones, part, w, tip=True):
        cells = walk_line(pts_)
        for n_, (ii, jj, kk) in enumerate(cells):
            tone = tones['tip'] if tip and n_ >= len(cells) - 4 else tones['dark'] if n_ < len(cells) * .3 \
                else tones['main']
            m.add(m.box(i=(ii, ii + w - 1), j=(jj, jj + w - 1), k=kk), tone, part)

    def branch(base_, tip_, tones, part, w=2, twig=True):
        """A coral arm leaning outwards, ending upright, with short forks on the way."""
        b_, t_ = np.array(base_, float), np.array(tip_, float)
        elbow = b_ + (t_ - b_) * np.array((.72, .72, .55))
        stick([b_, elbow, t_], tones, part, w)
        if not twig:
            return
        out = t_[:2] - b_[:2]
        across = np.array((-out[1], out[0])) / max(np.hypot(*out), 1.0)
        if np.hypot(*out) < 2:
            across = np.array((1.0, 0.0))
        long_ = np.linalg.norm(t_ - b_)
        for frac_, way, rise in ((.55, 1, .36),):
            if long_ * (1 - frac_) < 3:
                continue
            at = b_ + (elbow - b_) * (frac_ / .72) if frac_ < .72 else elbow + (t_ - elbow) * ((frac_ - .72) / .28)
            knee = at + np.array((across[0] * way * 2.6, across[1] * way * 2.6, 1.6))
            stick([at, knee, knee + np.array((0, 0, long_ * rise))], tones, part, w)

    def bush(base_, tips, tones, part='body', w=2, stem=5, twig=True):
        b_ = np.array(base_, float)
        stick([b_ - (0, 0, 2), b_ + (0, 0, stem)], dict(tones, main=tones['dark'], tip=tones['dark']), part, w + 1)
        for t_ in tips:
            branch(b_ + (0, 0, stem - 1), t_, tones, part, w, twig)

    pink = dict(main=c['CO'], dark=c['COD'], tip=c['COL'])
    red = dict(main=h('dc4864'), dark=h('b02c48'), tip=h('f4869a'))
    green = dict(main=c['LF'], dark=c['LFD'], tip=h('7cc46c'))

    # head crest
    hz = surf_z
    #        base (u, v)   tip (u, v)   x base, x tip
    crest = (((560, 201), (550, 175), -3, -8), ((567, 201), (567, 163), 0, 3), ((573, 200), (578, 169), -5, -13),
             ((578, 200), (586, 154), -1, -3), ((583, 200), (597, 154), 3, 9), ((589, 200), (610, 150), -4, -9),
             ((595, 200), (614, 142), 0, 0), ((600, 201), (625, 163), 4, 13), ((603, 203), (630, 185), 6, 15),
             ((590, 201), (592, 172), -7, -15), ((570, 201), (560, 180), 4, 11), ((605, 204), (622, 178), -6, -14),
             ((585, 200), (573, 172), 6, 6))
    for n_, ((bu_, bv), (tu, tv), bx, tx) in enumerate(crest):
        b_ = np.array((bx - 1, sj(bu_), min(sk(bv), surf_z(bx - 1, sj(bu_))) - 1))
        t_ = np.array((tx - 1, sj(tu), sk(tv) - 1))
        stick([b_, t_], pink, 'head', 2)
        mid_ = b_ + (t_ - b_) * (.55 if n_ % 2 else .4)
        way = 1 if n_ % 3 else -1
        stick([mid_, mid_ + (way * 1, -way * 3, 2), mid_ + (way * 1, -way * 3, 6)], pink, 'head', 1)
    for side in (1, -1):                                  # the low arms that creep back over the cheek
        x0 = side * 11 - 1
        stick([(x0 - side * 3, sj(590), 92), (x0, sj(604), sk(214)), (x0 + side, sj(624), sk(205))], pink, 'head', 2)
        stick([(x0, sj(604), sk(214)), (x0, sj(607), sk(221)), (x0 + side, sj(615), sk(219))], pink, 'head', 2)

    # rocks: rounded, faceted stones piled on the dome
    def boulder(u, v, r, lift_=0.0, tone=None):
        cz = surf_z(u, v) + r * .45 + lift_
        d = (np.abs(xx - u) / r) ** 2.8 + (np.abs(yy - v) / r) ** 2.8 + (np.abs(zz - cz) / (r * .82)) ** 2.8
        rock = d <= 1
        m.add(rock, tone or c['RK'])
        m.paint(rock & (zz > cz + r * .38), c['RKL'])
        m.paint(rock & (zz < cz - r * .4), c['RKD'])
        m.speckle(rock, c['RK'], c['RKL'], .10, seed=int(abs(u * 7 + v)) + 1)
        m.speckle(rock, c['RK'], c['RKD'], .12, seed=int(abs(u * 3 + v)) + 2)

    boulder(-13, 96, 10.5)
    for u, v, r in ((-26, 90, 6.0), (-20, 83, 6.0), (-18, 108, 5.5), (-28, 99, 4.5), (-18, 75, 4.0),
                    (17, 84, 7.0), (15, 73, 6.0), (23, 80, 4.5), (17, 105, 6.0), (13, 97, 5.0), (25, 99, 4.0)):
        boulder(u, v, r)
    boulder(6, 93, 5.0, tone=h('8d9496'))

    # palm: trunk in rings, a crown of seven drooping fronds with leaflets
    pz = surf_z(14, 93) - 2
    crown = np.array((17.0, 97.0, 119.0))
    trunk = [np.array((13.0, 92.0, pz)), np.array((14.0, 93.0, pz + 9)), np.array((16.0, 95.5, 110)), crown]
    for n_, (a, b) in enumerate(zip(trunk, trunk[1:])):
        sm = m.segment(a, b, 3.0 - .5 * n_, 2.5 - .45 * n_, c['TR'])
        m.paint(sm & (np.floor_divide(m.k, 3) % 2 == 0), c['TRD'])
    for n_, ang_ in enumerate((15, 66, 118, 170, 222, 272, 325)):
        a_r = math.radians(ang_)
        d = np.array((math.cos(a_r), math.sin(a_r), 0.0))
        side_v = np.array((-d[1], d[0], 0.0))
        length = 19.0 if n_ % 2 == 0 else 16.0
        lift_ = 6.5 if n_ % 2 == 0 else 4.0
        for s in np.arange(0, 1.001, .025):
            at = crown + d * length * s + np.array((0, 0, lift_ * math.sin(s * math.pi * .85) - 8.0 * s * s))
            width = 2.9 * math.sin(min(s * 1.1 + .12, 1) * math.pi) + .5
            if int(s * length) % 3 == 2:
                width *= .55                                   # notches between the leaflets
            for wq in np.arange(-width, width + .01, .5):
                q_ = at + side_v * wq + np.array((0, 0, -abs(wq) * .5))
                ii, jj, kk = int(math.floor(q_[0])), int(math.floor(q_[1])), int(math.floor(q_[2]))
                m.add(m.box(i=ii, j=jj, k=(kk - 1, kk)), c['LFD'] if abs(wq) < .6 or n_ % 3 == 2 else c['LF'])
    m.add(m.box(i=(15, 18), j=(95, 98), k=(117, 122)), c['LF'])

    # coral forks, traced line by line from the back view (pixels of the g_c crop: 5x, origin 120/540):
    # thin Y branches with air between them, every branch a little before or behind its neighbour
    bare = m.V.copy()                       # the island without its corals: what grows stands on this

    def fork(lines, jv, tones, shift=(0, 0), flat=None, part='body'):
        def cell(px, py, off):
            u_, v_ = 120 + px / 5.0 + shift[0], 540 + py / 5.0 + shift[1]
            return np.array(((256 - u_) / 3.667 - 1, jv + off, (998 - v_) / 3.667 - 1))

        foot = cell(*lines[0][0], 0)
        col_ = np.nonzero(bare[int(math.floor(min(max(foot[0], -44), 44))) + m.nx, int(jv) + m.pad])[0]
        ground = float(col_.max()) if len(col_) else 60.0
        sink = max(foot[2] - ground - 5.0, 0.0)                    # no pillars: sit low on the shell
        shift = (shift[0], shift[1] + sink * 3.667)
        foot = cell(*lines[0][0], 0)
        if foot[2] > ground - 1:                                   # a short thick foot down into the shell
            stick([(foot[0], foot[1], ground - 2), foot],
                  dict(tones, main=tones['dark'], tip=tones['dark']), part, 3, tip=False)
        for n_, line in enumerate(lines):
            off = (0, 3, -3, 2, -2, 4, -4, 1)[n_ % 8]
            pts_ = [cell(px, py, 0 if q_ == 0 else off) for q_, (px, py) in enumerate(line)]
            stick(pts_, tones, part, 2, tip=False)
            end = pts_[-1]
            stick([end, end + (0, 0, 2)], dict(tones, main=tones['tip'], dark=tones['tip']), part, 2, tip=False)

    big = (((670, 610), (660, 545), (610, 500), (570, 450), (560, 385)),
           ((570, 450), (515, 430), (505, 410)), ((515, 440), (510, 475)),
           ((610, 500), (625, 425), (622, 305)), ((625, 425), (690, 385), (692, 345)),
           ((660, 545), (725, 480), (752, 425), (758, 305)),
           ((752, 425), (812, 415), (805, 365)), ((725, 480), (795, 478), (832, 440)))
    back_r = (((905, 470), (872, 385), (850, 215)), ((872, 385), (902, 330), (905, 258)),
              ((905, 440), (990, 420), (995, 300), (975, 262)), ((995, 310), (1070, 285), (1078, 212)))
    front_r = (((1125, 870), (1112, 760), (1055, 700), (1042, 615)), ((1112, 760), (1122, 565)),
               ((1120, 650), (1182, 622), (1192, 535)), ((1112, 770), (1205, 720), (1268, 645)),
               ((1205, 720), (1262, 762), (1305, 745)))
    front_l = (((272, 925), (275, 850), (282, 705)), ((274, 862), (182, 822), (176, 775)),
               ((274, 850), (348, 802), (356, 735)), ((270, 800), (218, 765), (213, 730)),
               ((348, 802), (402, 800), (408, 778)))
    far_l = (((235, 690), (228, 640), (135, 600), (130, 520)), ((182, 622), (210, 595), (212, 548)),
             ((228, 650), (130, 672), (60, 648), (45, 640)), ((135, 600), (155, 570), (152, 520)))
    fork(big, 109, red)
    fork(back_r, 108, pink)
    fork(front_r, 117, pink)
    fork(front_l, 114, pink)
    fork(far_l, 82, pink)
    fork(big, 68, red, shift=(68, -12))                           # the red tree on the front left
    fork(front_l, 76, pink, shift=(-30, -55))                    # pink, right of the neck
    fork(front_l, 60, pink, shift=(150, -45))
    # grass tufts
    for u, v, n_, hgt, seed in ((-36, 72, 9, 12, 1), (26, 97, 8, 11, 2), (-23, 111, 6, 9, 3)):
        rng = np.random.RandomState(seed)
        col_ = np.nonzero(bare[u + m.nx, v + m.pad])[0]
        base_ = float(col_.max()) if len(col_) else 60.0
        for _ in range(n_):
            du, dv = rng.uniform(-4, 4), rng.uniform(-3, 3)
            lean = (rng.uniform(-3, 3), rng.uniform(-3, 3))
            tall = hgt * rng.uniform(.6, 1.0)
            stick([(u + du, v + dv, base_ - 1), (u + du, v + dv, base_ + tall * .5),
                   (u + du + lean[0], v + dv + lean[1], base_ + tall)], green, 'body', 1)
    # corals along the tail: three short separate sticks per group, as drawn
    for u0, u1, u2 in ((904, 912, 920), (950, 962, 972), (981, 987, 993)):
        for n_, (u, hgt) in enumerate(((u0, 4.0), (u1, 6.5), (u2, 3.5))):
            jv = sj(u)
            half_ = float(np.interp(u, [838, 870, 900, 930, 960, 990, 1012], [13, 11, 9.5, 7.5, 5.8, 3.8, 1.4]))
            side = int(round((-.45, 0, .4)[n_] * half_))
            base_ = surf_z(side, jv) - 2
            stick([(side - 1, jv, base_), (side - 1, jv + 2, base_ + hgt)], pink, 'tail', 2)
            if n_ == 1:
                stick([(side - 1, jv + 1, base_ + 3), (side + 1, jv + 1, base_ + 4), (side + 1, jv + 1, base_ + 6)],
                      pink, 'tail', 1)

    # starfish: traced from the side view, raised two voxels, on both flanks
    star = [(777, 249), (773, 262), (742, 257), (760, 272), (747, 295), (768, 283), (785, 303), (782, 281),
            (802, 272), (781, 266)]
    core = [(774, 262), (781, 266), (782, 276), (772, 280), (763, 272), (766, 265)]
    star = [(775 + (u - 775) * 1.12, 272 + (v - 272) * 1.12) for u, v in star]
    for view in ('right', 'left'):
        stamp(view, star, c['SF'], lift=3, among=m.of('body'), rim=h('c85a3c'))
        stamp(view, core, c['SFL'], among=m.of('body'))
        for u, v in ((772, 270), (766, 277), (778, 274), (770, 262)):
            stamp(view, [(u - 1.6, v - 1.6), (u + 1.6, v - 1.6), (u + 1.6, v + 1.6), (u - 1.6, v + 1.6)], c['SFY'],
                  among=m.of('body'))
    # sea shells: fans traced in the views that show them, ribs running to the hinge
    def fan(view, u, v, r):
        ring = [(-.3, 1.0), (-.42, .68), (-1.0, .2), (-.86, -.5), (-.38, -.95), (.38, -.95), (.86, -.5), (1.0, .2),
                (.42, .68), (.3, 1.0)]
        pts_ = [(u + a_ * r, v + b_ * r) for a_, b_ in ring]
        stamp(view, pts_, c['WS'], lift=1, among=m.of('body'), rim=c['WSD'])
        stamp(view, [(u + a_ * r * .66, v - .12 * r + b_ * r * .66) for a_, b_ in ring[2:8]] + [(u, v + .6 * r)],
              c['WS'], lift=1, among=m.of('body'))
        for ex, ey in ((-.66, -.56), (-.22, -.84), (.22, -.84), (.66, -.56)):
            tip_ = (u + ex * r, v + ey * r)
            stamp(view, [(u - 1.6, v + .7 * r), (u + 1.6, v + .7 * r), (tip_[0] + 2.0, tip_[1]),
                         (tip_[0] - 2.0, tip_[1])], c['WSD'], among=m.of('body'))

    for u, v, r in ((257, 684, 17), (130, 778, 16), (182, 802, 13), (330, 802, 13), (382, 778, 16)):
        fan('back', u, v, r)
    for view in ('right', 'left'):
        fan(view, 843, 300, 15)
        fan(view, 887, 321, 8)

    # barnacles: top of the shell, shoulders (side and front views), legs
    for side in (1, -1):
        view = 'right' if side > 0 else 'left'
        surf_x = m.depth(view, m.of('body'))[0]
        for u, v, r in ((706, 241, 2.5), (723, 253, 2.8), (663, 316, 3.0), (650, 311, 2.0),
                        (651, 327, 2.2), (668, 333, 2.6), (678, 327, 2.0)):
            jj, kk = int(sj(u)), int(sk(v))
            ix = int(surf_x[jj + m.pad, kk]) - m.nx
            m.barnacle((ix + .5 - side, jj + .5, kk + .5), (side * .7, -.2, .65), r, c['BA'], c['BAD'])
        face = m.depth('front', m.V)[0]
        for u, v, r in ((127, 290, 3.4), (143, 287, 3.0), (122, 309, 2.8), (106, 316, 2.0)):
            a = u if side < 0 else 512 - u
            ii, kk = int(math.floor(fx(a))), int(fk(v))
            jj = int(face[ii + m.nx, kk]) - m.pad
            if 0 < jj < 70:
                m.barnacle((ii + .5, jj + .5, kk + .5), (side * .2, -.95, .25), r, c['BA'], c['BAD'],
                           part=PARTS[int(m.P[ii + m.nx, jj + m.pad, kk])])
    # the leaning plastron must not leave its old lower edge behind as a blade under the belly
    m.carve(m.of('body') & (zz < 21) & (yy > 40) & (yy < 92))
    return m


# ═══════════════════════════ mesh, renders, comparisons ═══════════════════════════
def mesh(m, V=None, col=None):
    return K.mesh(m, V=m.V if V is None else V, col=m.C if col is None else col,
                  mid=(m.nx, m.pad), claws=[])[0]


def lights():
    """The one light of all monsters (kindlet.py, docs/monster_standard.md 8.3)."""
    sc = bpy.context.scene
    for energy, rot, tint in K.SUNS:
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
    bg.inputs['Strength'].default_value = K.WORLD
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 24
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'


def wipe():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)


def shot(me, rot, cam_at, ortho, size, path, el=0.0):
    wipe()
    sc = bpy.context.scene
    o = bpy.data.objects.new('v', me)
    o.rotation_euler = rot
    sc.collection.objects.link(o)
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', ortho, 4000
    co = bpy.data.objects.new('c', cam)
    co.location = (cam_at[0], -900 * math.cos(el), cam_at[1] + 900 * math.sin(el))
    co.rotation_euler = (math.radians(90) - el, 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    lights()
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return K.pixels(path)


# where each view of a plan sheet sits (pixels): front (cx, ground), side nose, back (cx, ground), top (cx, bottom)
LAYOUT = {1: dict(front=(256, 472), side=(552, 472), back=(256, 986), top=(768, 986)),
          2: dict(front=(256, 489), side=(574, 489), back=(256, 1000), top=(768, 1014)),
          3: dict(front=(256, 489, 3.667), side=(521, 482, 3.0), back=(256, 998, 3.667), top=(765, 1014, 2.9))}


def plan_render(stage, m, me, out):
    lay = LAYOUT[stage]
    full = np.zeros((1024, 1024, 4), np.float32)
    tmp = f'{out}/_t.png'
    for name, rot, qx, qy in (('front', (0, 0, 0), 0, 0), ('side', (0, 0, -math.pi / 2), 1, 0),
                              ('back', (0, 0, math.pi), 0, 1), ('top', (math.pi / 2, 0, 0), 1, 1)):
        mu, mv = qx * 512 + 256, qy * 512 + 256
        a, b = lay[name][:2]
        p = lay[name][2] if len(lay[name]) > 2 else m.p
        half = 512 / p
        if name == 'side':
            x0, z0 = (mu - a) / p, (b - mv) / p
        else:
            x0, z0 = (mu - a) / p, (b - mv) / p
        r = shot(me, rot, (x0, z0), half, (512, 512), tmp)
        full[qy * 512:qy * 512 + 512, qx * 512:qx * 512 + 512] = r
    os.remove(tmp)
    bg = np.array((1.0, 0.0, 1.0), np.float32)
    rgb = full[..., :3] * full[..., 3:] + bg * (1 - full[..., 3:])
    K.save(f'{out}/s{stage}_plan_render.png', rgb)


# three-quarter pictures: a perspective camera, fitted to landmarks of the reference pictures.
# (turn of the front figure, turn of the back figure, camera elevation in degrees); FOCAL in picture pixels.
CAMS = {1: (-40, -148, 18), 2: (-40, -145, 14), 3: (-46, -134, 17)}
FOCAL = 2400.0


def stil_render(stage, m, me, out):
    stil = K.pixels(f'{REF}/s{stage - 1}_stil.jpg')
    H, W = stil.shape[:2]
    bg = stil[5, 5, :3]
    fg = np.abs(stil[..., :3] - bg).sum(2) > 0.22
    fg[:40], fg[-20:], fg[:, :20], fg[:, -20:] = False, False, False, False
    half = [K.bbox(fg[:, :W // 2]), K.bbox(fg[:, W // 2:])]
    full = np.zeros((H, W, 3), np.float32)
    full[:] = bg
    tmp = f'{out}/_t.png'
    turn_a, turn_b, el = CAMS[stage]
    el = math.radians(el)
    ix, jy, k = np.nonzero(m.V)
    X, Y, Z = (ix - m.nx + .5)[::7], (jy - m.pad + .5)[::7], (k + .5)[::7]
    for n, turn in enumerate((turn_a, turn_b)):
        x0, x1, y0, y1 = half[n]
        x0, x1 = x0 + n * W // 2, x1 + n * W // 2
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        px, py = c * X - s * Y, s * X + c * Y
        mx, my, mz = (px.max() + px.min()) / 2, (py.max() + py.min()) / 2, (Z.max() + Z.min()) / 2
        px, py, pz = px - mx, py - my, Z - mz                   # around the middle of the figure
        dist = FOCAL * np.ptp(Z) / (y1 - y0)
        for _ in range(8):                                      # distance so that the heights agree
            d = dist + py * math.cos(el) - pz * math.sin(el)
            v = py * math.sin(el) + pz * math.cos(el)
            sx, sy = FOCAL * px / d, -FOCAL * v / d
            dist *= np.ptp(sy) / (y1 - y0)
        cx = (x0 + x1) / 2 - (sx.max() + sx.min()) / 2          # where the figure's middle falls
        cy = (y0 + y1) / 2 - (sy.max() + sy.min()) / 2
        wipe()
        sc = bpy.context.scene
        o = bpy.data.objects.new('v', me)
        o.rotation_euler = (0, 0, math.radians(turn))
        o.location = (-mx, -my, -mz)
        sc.collection.objects.link(o)
        cam = bpy.data.cameras.new('c')
        cam.sensor_width, cam.sensor_fit, cam.clip_end = 36.0, 'HORIZONTAL', 20000
        cam.lens = FOCAL * 36.0 / W
        cam.shift_x, cam.shift_y = (W / 2 - cx) / W, (cy - H / 2) / W
        co = bpy.data.objects.new('c', cam)
        co.location = (0, -dist * math.cos(el), dist * math.sin(el))
        co.rotation_euler = (math.radians(90) - el, 0, 0)
        sc.collection.objects.link(co)
        sc.camera = co
        lights()
        sc.render.resolution_x, sc.render.resolution_y = W, H
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        r = K.pixels(tmp)
        full[:] = r[..., :3] * r[..., 3:] + full * (1 - r[..., 3:])
    os.remove(tmp)
    K.save(f'{out}/s{stage}_stil_render.png', full)


# albedo gains from the median colour of each material, plan sheet / render, per stage
GAINS = {1: dict(teal=(1.07, 1.07, 1.09), pink=(.98, .88, 1.12)),
         2: dict(teal=(1.17, 1.04, 1.09), pink=(1.02, .96, 1.12)),
         3: dict(teal=(1.03, 1.02, 1.03), tan=(1.08, 1.12, 1.16), pink=(.98, .90, 1.10), cream=(.95, .94, .92))}


def tone(m, stage):
    r, g, b = m.C[..., 0].copy(), m.C[..., 1].copy(), m.C[..., 2].copy()
    v = np.maximum(np.maximum(r, g), b) > .2
    kind = dict(teal=v & (g > r * 1.15) & (b > r * 1.05),
                pink=v & (r > g * 1.4) & (b > g * 1.02),
                tan=v & (r > g * 1.12) & (g > b * 1.25) & (g > r * .55),
                cream=(r > .7) & (g > .65) & (b > .45) & (r >= g) & (g > r * .85) & (b > r * .6))
    for name, gain in GAINS[stage].items():
        mask = kind[name] & m.V
        col = m.C[mask] * np.array(gain, m.C.dtype)
        if name == 'tan':                       # kindlet's material glows for very red colours
            col[:, 0] = np.minimum(col[:, 0], .86)
        m.C[mask] = np.minimum(col, 1.0)
    return m


def throat(m, k_lo, k_hi, half, y_max, gain=(1.36, 1.19, 1.08)):
    r, g, b = m.C[..., 0], m.C[..., 1], m.C[..., 2]
    cream = (r > .55) & (g > .45) & (b > .3) & (r >= g) & (g > r * .8) & (b > r * .5) & (b < r * .93)
    mask = m.V & cream & (m.k >= k_lo) & (m.k <= k_hi) & (np.abs(m.x) < half) & (m.y < y_max)
    m.C[mask] = np.minimum(m.C[mask] * np.array(gain, m.C.dtype), 1.0)
    return m


def chin(m):
    """Stage 3: throat and chin in warm light cream (colour only; they hang in the shadow of the jaw)."""
    ax, k = np.abs(m.x), np.broadcast_to(m.k, m.V.shape)
    r, g, b = m.C[..., 0], m.C[..., 1], m.C[..., 2]
    under = m.V & (ax < 13) & (m.y < 34) & (k >= 40) & (k < 76) & (r > .5) & (g > .4) & (b < r * .93) & (g > r * .72)
    m.C[under] = np.minimum(m.C[under] * np.array((1.14, 1.14, 1.16), m.C.dtype), 1.0)
    shade = under & ((k < 68) | ((k < 73) & (m.y > 11)))
    band = np.where((k[shade] + 1) // 3 % 2 == 0, .92, 1.0)[:, None]
    m.C[shade] = np.minimum(np.array((1.0, .94, .80), m.C.dtype) * band, 1.0)
    lip = under & (k >= 68) & (((m.i + 100) // 2) % 2 == 0)       # the jaw is built of upright ribs
    m.C[lip] *= np.array((.90, .88, .86), m.C.dtype)
    belly = m.V & (ax < 24) & (m.y < 80) & (k >= 10) & (k < 40) & (r > .5) & (g > .4) & (b < r * .93) & (g > r * .72)
    m.C[belly] = np.minimum(m.C[belly] * 1.16, np.array((1.0, .96, .76), m.C.dtype))   # the leaning plastron
    return m


def bib(m):
    """Stage 1: the chin and breast that lie in the shadow of the big head, in warm cream."""
    k = np.broadcast_to(m.k, m.V.shape)
    r, g, b = m.C[..., 0], m.C[..., 1], m.C[..., 2]
    under = m.V & (np.abs(m.x) < 9) & (m.y < 22) & (k >= 4) & (k < 20) & (r > .5) & (g > .4) & (b < r * .93) \
        & (g > r * .72)
    shade = under & (k >= 10)
    m.C[shade] = np.minimum(m.C[shade] * np.array((1.22, 1.14, 1.02), m.C.dtype), 1.0)
    deep = under & (k >= 11) & (m.y > 2)                        # right under the muzzle: warm, not grey
    m.C[deep] = np.where(np.isin(k[deep], (12, 15))[:, None], (1.0, .88, .66), (1.0, .95, .74))
    return m


def gorge(m):
    """Stage 2: throat under the mouth in warm cream (colour only; the head shades it)."""
    k = np.broadcast_to(m.k, m.V.shape)
    r, g, b = m.C[..., 0], m.C[..., 1], m.C[..., 2]
    under = m.V & (np.abs(m.x) < 7) & (m.y < 30) & (k >= 44) & (k < 61) & (r > .5) & (g > .4) & (b < r * .93) \
        & (g > r * .72)
    for sel, tone_ in ((under & (k >= 53), (1.0, .93, .72)), (under & (k < 53), (1.0, .90, .68))):
        m.C[sel] = np.minimum(np.array(tone_, m.C.dtype) * np.where(k[sel] % 3 == 0, .92, 1.0)[:, None], 1.0)
    belly = m.V & (np.abs(m.x) < 16) & (m.y < 36) & (k >= 15) & (k < 45) & (r > .5) & (g > .4) & (b < r * .97) \
        & (g > r * .72)
    m.C[belly] = np.minimum(m.C[belly] * 1.14, np.array((1.0, .96, .76), m.C.dtype))   # it leans: light cream
    return m


def lean(m, z_top, z_bot, slope, half):
    """The plastron hangs back towards the legs: every column of its front is set back the further down it is,
    the picture on it (plates, seams) moves with the surface."""
    for ii in range(-half, half):
        for kk in range(z_bot, z_top):
            a = ii + m.nx
            body = m.V[a, :, kk] & (m.P[a, :, kk] == PARTS.index('body'))
            if not body.any():
                continue
            d = int(body.argmax())
            r, g, b = m.C[a, d, kk]
            if not (r > .5 and g >= r * .72 and b > r * .4 and r >= g):
                continue
            run = d
            while run < m.V.shape[1] and m.V[a, run, kk]:
                run += 1
            s = min(int(round(slope * (z_top - kk))), run - d - 4)
            if s <= 0:
                continue
            front = m.C[a, d:d + 3, kk].copy()
            m.V[a, d:d + s, kk] = False
            m.C[a, d + s:d + s + 3, kk] = front
    return m


def refine(m, f):
    """The same figure on a grid f times finer (every voxel the same size): the occupancy is sampled between the
    old cell centres, which turns one coarse step into several small ones."""
    ny, nz = m.V.shape[1] - m.pad, m.V.shape[2]
    t = Turtle(pitch=m.p / f, cx=m.cx, ground=m.ground, nose=m.nose, nx=int(round(m.nx * f)), ny=int(round(ny * f)),
               nz=int(round(nz * f)), pad=int(round(m.pad * f)))
    src = ((np.arange(-t.nx, t.nx) + .5) / f + m.nx - .5, (np.arange(-t.pad, t.V.shape[1] - t.pad) + .5) / f
           + m.pad - .5, (np.arange(t.V.shape[2]) + .5) / f - .5)
    low = [np.floor(s).astype(int) for s in src]
    frac = [s - l for s, l in zip(src, low)]
    V = np.pad(m.V, 2)
    occ = np.zeros(t.V.shape, np.float32)
    best = np.zeros(t.V.shape, np.float32)
    pick = [np.zeros(t.V.shape, np.int16) for _ in range(3)]
    for corner in range(8):
        bit = [(corner >> a) & 1 for a in range(3)]
        idx = [np.clip(low[a] + bit[a], -2, m.V.shape[a] + 1) for a in range(3)]
        w = [(frac[a] if bit[a] else 1 - frac[a]).astype(np.float32) for a in range(3)]
        weight = w[0][:, None, None] * w[1][None, :, None] * w[2][None, None, :]
        full = V[np.ix_(idx[0] + 2, idx[1] + 2, idx[2] + 2)]
        occ += weight * full
        better = full & (weight > best)
        best[better] = weight[better]
        for a in range(3):
            shape = [1, 1, 1]
            shape[a] = -1
            grid = np.broadcast_to(np.clip(idx[a], 0, m.V.shape[a] - 1).reshape(shape), t.V.shape)
            pick[a][better] = grid[better]
    t.V = (occ > .499) & (best > 0)          # ties on flat faces must all fall the same way
    # thin coral sticks would break apart when sampled like that: take them over voxel for voxel
    near = [np.clip(np.round(sv).astype(int), 0, m.V.shape[a] - 1) for a, sv in enumerate(src)]
    pink = m.V & (m.C[..., 0] > m.C[..., 1] * 1.4) & (m.C[..., 2] > m.C[..., 1] * 1.02)
    thin = pink[np.ix_(*near)]
    for a in range(3):
        pick[a][thin] = np.broadcast_to(near[a].reshape([-1 if b == a else 1 for b in range(3)]), t.V.shape)[thin]
    t.V |= thin
    at = tuple(pick)
    t.C = m.C[at].copy()
    t.P = m.P[at].copy()
    t.eye = m.eye[at] & t.V
    return t


def sheet(m, view, pts, colour, lift=0, among='head', eye=False):
    """Stage 2: paint every surface cell of `view` inside a polygon given in pixels of its plan sheet."""
    d, hit = m.depth(view, m.of(among))
    if view == 'front':
        a = m.cx + (np.arange(d.shape[0]) - m.nx + .5) * m.p
    else:
        a = m.nose + (np.arange(d.shape[0]) - m.pad + .5) * m.p
    b = m.ground - (np.arange(d.shape[1]) + .5) * m.p
    inside = m.poly(a[:, None], b[None, :], pts) & hit
    axis, high = m._view(view)
    for u, v in np.argwhere(inside):
        idx = [int(u), int(v)]
        idx.insert(axis, int(d[u, v]))
        for s in range(lift + 1):
            idx[axis] = int(d[u, v]) + (s if high else -s)
            if 0 <= idx[axis] < m.V.shape[axis]:
                m.V[tuple(idx)] = True
                m.C[tuple(idx)] = colour
                m.P[tuple(idx)] = PARTS.index(among)
                m.eye[tuple(idx)] = eye


def face2(m):
    """Stage 2 face on the fine grid, traced from the side view of its sheet (the eyes lie on the slanting
    flanks, so the front view reads them from the same voxels)."""
    c = S2
    teal, dark_teal = c['T'], c['TD']
    for view in ('right', 'left'):
        sheet(m, view, [(607, 103), (643, 103), (645, 141), (606, 141)], teal)
        sheet(m, view, [(615, 109), (630, 108), (633, 114), (632, 131), (627, 137), (614, 137), (610, 131),
                        (610, 117)], h('1a100e'), eye=True)
        sheet(m, view, [(611, 126), (631, 124), (629, 134), (625, 137), (615, 137), (611, 132)], h('5c2c18'), eye=True)
        sheet(m, view, [(615, 131), (627, 129), (625, 137), (617, 137)], h('94502a'), eye=True)
        sheet(m, view, [(615, 119), (625, 119), (626, 128), (616, 129)], h('100a0a'), eye=True)
        sheet(m, view, [(630, 109), (637, 112), (641, 118), (640, 133), (634, 138), (627, 137), (631, 130),
                        (632, 114)], h('f6efdc'), eye=True)
        sheet(m, view, [(616.5, 115), (621, 115), (621, 121), (616.5, 121)], h('ffffff'), eye=True)
        sheet(m, view, [(625, 130), (629, 130), (629, 134), (625, 134)], h('ecdcc8'), eye=True)
        # lid line, then a brow ridge standing one voxel proud
        sheet(m, view, [(611, 108.5), (617, 105.5), (633, 105), (640, 110), (640, 112.5), (631, 109), (616, 110),
                        (611, 113)], h('1b5a52'))
        sheet(m, view, [(605, 104), (616, 97), (635, 96), (646, 106), (643, 109), (633, 101), (617, 102),
                        (608, 108)], h('7fd4c2'), lift=1)
        sheet(m, view, [(612, 139), (630, 140), (640, 135), (641, 138), (631, 143), (612, 142)], h('7ccfbb'))
        # mouth: a fine dark line that hooks up at the corner, the cream lip below it
        sheet(m, view, [(590, 164), (627, 163), (634, 156), (641, 154), (652, 166), (640, 173), (598, 173)], c['CR'])
        sheet(m, view, [(580, 157.5), (590, 156.5), (596, 160.5), (624, 160.5), (629, 154), (636, 149), (641, 148),
                        (641, 151), (636, 153), (630, 159), (625, 164), (594, 164), (580, 162)], c['MD'])
        # cheek scales
        sheet(m, view, [(596, 144), (603, 144), (603, 152), (596, 152)], h('66bba9'))
    for u0 in (246.5, 262.0):
        sheet(m, 'front', [(u0, 131), (u0 + 3.6, 131), (u0 + 3.6, 138), (u0, 138)], h('10383a'))
    return m


def toe(m, part, root, tip, r0, r1, reach, rc, colour, claw, top):
    """A digit from the ankle `root` to `tip` (x, y, z in cells) and a claw that leaves it in the same
    direction, `reach` cells long, tapering to a point that rests on the floor."""
    a, b = np.array(root, float), np.array(tip, float)
    d = b - a
    d[2] = 0
    d /= np.linalg.norm(d)
    m.segment(a, b, r0, r1, colour, part)
    s0 = b + d * r1 * .75 + (0, 0, .1)
    s1 = b + d * (r1 + reach * .4) + (0, 0, -.6)
    s2 = b + d * (r1 + reach * .8) + (0, 0, -b[2] + rc * .5)
    m.segment(s0, s1, rc, rc * .95, claw, part)
    m.segment(s1, s2, rc * .95, rc * .75, claw, part)
    lit = m.of(part) & m.like(claw) & (m.z > b[2] + rc * .35)
    m.paint(lit, top)


def feet2(m):
    """Stage 2 hind feet: three toes fanning forward and out, as front, side and top view draw them."""
    c = S2
    for side, part in ((1, 'rh'), (-1, 'lh')):
        m.carve(m.of(part) & (m.z < 8))
        m.segment((side * 25, 62, 9), (side * 25, 58, 4.5), 5.6, 5.0, c['T'], part)
        for tx, ty in ((22.5, 50.0), (32.0, 51.0), (38.5, 58.0)):
            toe(m, part, (side * 25, 59, 4.6), (side * tx, ty, 3.0), 4.3, 3.7, 2.4, 1.9, c['T'], c['CR'], h('fbf0d8'))
        m.carve(m.of(part) & (m.z < .0))
    return m


def pieces(V):
    """Label every face-connected piece; the largest first."""
    left, found = V.copy(), []
    while left.any():
        part = np.zeros(V.shape, bool)
        part[tuple(np.argwhere(left)[0])] = True
        count = 1
        while True:
            grown = part.copy()
            for axis in range(3):
                grown |= np.roll(part, 1, axis) | np.roll(part, -1, axis)
            part = grown & V
            if part.sum() == count:
                break
            count = part.sum()
        found.append(part)
        left &= ~part
    return sorted(found, key=lambda p: -int(p.sum()))


def weld(m):
    """One casting: whatever only touches by an edge or a corner gets the voxel that joins it face to face."""
    for _ in range(24):
        found = pieces(m.V)
        if len(found) == 1:
            break
        main = found[0]
        near = np.zeros(m.V.shape, bool)
        for axis in range(3):
            near |= np.roll(main, 1, axis) | np.roll(main, -1, axis)
        for piece in found[1:]:
            done = False
            for u, v, w in np.argwhere(piece):
                for d in ((1, 1, 0), (1, -1, 0), (1, 0, 1), (1, 0, -1), (0, 1, 1), (0, 1, -1), (1, 1, 1),
                          (1, 1, -1), (1, -1, 1), (-1, 1, 1), (2, 0, 0), (0, 2, 0), (0, 0, 2)):
                    for sign in (1, -1):
                        end = (u + d[0] * sign, v + d[1] * sign, w + d[2] * sign)
                        if any(not 0 <= e < n for e, n in zip(end, m.V.shape)) or not main[end]:
                            continue
                        at = [u, v, w]
                        for axis in range(3):                    # walk there one face at a time
                            while at[axis] != end[axis]:
                                at[axis] += 1 if end[axis] > at[axis] else -1
                                if not m.V[tuple(at)]:
                                    m.V[tuple(at)] = True
                                    m.C[tuple(at)] = m.C[u, v, w]
                                    m.P[tuple(at)] = m.P[u, v, w]
                        done = True
                        break
                    if done:
                        break
                if done:
                    break
    print('pieces after welding:', len(pieces(m.V)))
    return m


STAGES = {1: lambda: weld(bib(throat(tone(shellip(), 1), 8, 19, 9, 22))), 2: lambda: weld(feet2(face2(refine(gorge(throat(tone(lean(coralback(), 41, 16, .38, 17), 2), 40, 57, 9, 32)), 1.5)))),
          3: lambda: weld(chin(tone(atollon(), 3)))}


def run(stage, out, what):
    m = STAGES[stage]()
    m.drop_floating()
    ix, jy, k = np.nonzero(m.V)
    print(f'STAGE {stage}: {int(m.V.sum())} voxels; i {ix.min() - m.nx}..{ix.max() - m.nx} '
          f'j {jy.min() - m.pad}..{jy.max() - m.pad} k {k.min()}..{k.max()}', flush=True)
    if 'check' in what:
        return
    me = mesh(m)
    if 'plan' in what:
        plan_render(stage, m, me, out)
    if 'stil' in what:
        stil_render(stage, m, me, out)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    out = os.path.abspath(args[0])
    os.makedirs(out, exist_ok=True)
    what = args[2].split(',') if len(args) > 2 else ['plan', 'stil']
    for n in (int(a) for a in (args[1] if len(args) > 1 else '1').split(',')):
        run(n, out, what)
