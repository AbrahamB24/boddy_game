"""Puddlo -> Wavebill -> Maelmallard (water common, duck), traced voxel by voxel from the Gemini sheets.

blender --background --factory-startup --python tool/blender/duck.py -- OUTDIR [stages 1,2,3] [tag] [check|views|quarter]

Cell coordinates are the ones of the grid crops of docs/reference/duck/s<N>_plan.jpg: x = column beside the middle line
(cell x spans x..x+1), y = depth from the beak tip, z = layer above the floor. Mesh, material and light come from
kindlet.py, unchanged (docs/monster_standard.md 8.3).
Writes s<N>_ansichten_<tag>.png (sheet | model, four views at sheet scale) and s<N>_vergleich_<tag>.png.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kindlet as K  # noqa: E402

h = K.hexc
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'reference', 'duck')

GROUPS = ('body', 'head', 'jaw', 'tail', 'wl', 'wr', 'll', 'lr', 'al', 'ar', 'crest')


def shade(c, f):
    return tuple(min(1.0, x * f) for x in c)


class Duck:
    """Voxel grid in cell coordinates. pitch/ground/nose/vnose map cells onto the sheet."""

    def __init__(self, pitch, ground, nose, vnose, xr, yr, zr, cx=256):
        self.p, self.ground, self.nose, self.vnose, self.cx = pitch, ground, nose, vnose, cx
        self.x0, self.y0 = -xr, yr[0]
        xs, ys, zs = np.arange(-xr, xr), np.arange(*yr), np.arange(0, zr)
        self.x, self.y, self.z = np.meshgrid(xs, ys, zs, indexing='ij')
        self.V = np.zeros(self.x.shape, bool)
        self.C = np.zeros(self.x.shape + (3,), np.float32)
        self.G = np.zeros(self.x.shape, np.int8)
        self.group = 'body'
        self.anchor = {}
        self.leaves = []                  # tilted pixel plates: (part, 8 corner points, colour)

    # ── basic ──
    def set_group(self, name):
        self.group = name

    def add(self, mask, colour):
        self.V |= mask
        self.C[mask] = colour
        self.G[mask] = GROUPS.index(self.group) + 1

    def cut(self, mask):
        self.V &= ~mask
        self.G[mask] = 0

    def paint(self, mask, colour):
        self.C[mask & self.V] = colour

    def box(self, x, y, z):
        """Mask of a cell box, every argument an int or an inclusive (lo, hi)."""
        m = np.ones(self.V.shape, bool)
        for grid, r in ((self.x, x), (self.y, y), (self.z, z)):
            lo, hi = (r, r) if isinstance(r, (int, np.integer)) else r
            m &= (grid >= lo) & (grid <= hi)
        return m

    def mir(self, mask):
        return mask[::-1]

    def both(self, mask):
        return mask | mask[::-1]

    def boxm(self, x, y, z):
        """box() on the left side and its mirror image (cell x -> -1 - x)."""
        return self.both(self.box(x, y, z))

    # ── solids ──
    def loft(self, rows, colour, nf=2.6, nb=2.6, cx=0.0, top=None):
        """Stacked superellipse layers. rows: {z: (y_first, y_last, half_width)}; `top`: {y: half_width} limit from the
        top view. nf / nb = squareness of the front / back half."""
        total = np.zeros(self.V.shape, bool)
        xc, yc = self.x + 0.5 - cx, self.y + 0.5
        for z, (y0, y1, w) in rows.items():
            mid, b = (y0 + y1 + 1) / 2, (y1 + 1 - y0) / 2
            d = (yc - mid) / b
            n = np.where(d < 0, nf, nb)
            m = (self.z == z) & (np.abs(xc / w) ** n + np.abs(d) ** n <= 1.0)
            total |= m
        if top:
            lim = np.full(self.V.shape, 99.0)
            for y, w in top.items():
                lim[self.y == y] = w
            total &= np.abs(xc) <= lim
        self.add(total, colour)
        return total

    def ell(self, c, r, n=2.2):
        """Superellipsoid mask; centre and radii in cells."""
        return (np.abs((self.x + 0.5 - c[0]) / r[0]) ** n + np.abs((self.y + 0.5 - c[1]) / r[1]) ** n
                + np.abs((self.z + 0.5 - c[2]) / r[2]) ** n) <= 1.0

    def seg(self, a, b, ra, rb):
        """Tapered round limb between two points (cells); returns (mask, t)."""
        P = np.stack((self.x + 0.5, self.y + 0.5, self.z + 0.5), -1)
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        t = np.clip(((P - a) @ d) / (d @ d), 0, 1)
        dist = np.linalg.norm(P - (a + t[..., None] * d), axis=-1)
        return dist <= ra + (rb - ra) * t, t

    def poly(self, pts, plane):
        """Point-in-polygon on cell centres. plane: 'yz' (side view), 'xz' (front), 'xy' (top)."""
        a = {'x': self.x, 'y': self.y, 'z': self.z}[plane[0]] + 0.5
        b = {'x': self.x, 'y': self.y, 'z': self.z}[plane[1]] + 0.5
        inside = np.zeros(self.V.shape, bool)
        j = len(pts) - 1
        for i in range(len(pts)):
            (xi, yi), (xj, yj) = pts[i], pts[j]
            if yi != yj:
                inside ^= ((yi > b) != (yj > b)) & (a < (xj - xi) * (b - yi) / (yj - yi) + xi)
            j = i
        return inside

    # ── painting on the visible skin ──
    def front_first(self, ymax=999):
        """Front-most voxel of every (x, z) column."""
        return self.V & (np.cumsum(self.V, axis=1) == 1) & (self.y <= ymax)

    def outer_side(self):
        """Voxel farthest from the middle of every (y, z) row, on both sides."""
        left = self.V & (np.cumsum(self.V, axis=0) == 1) & (self.x < 0)
        right = self.V & (np.cumsum(self.V[::-1], axis=0)[::-1] == 1) & (self.x >= 0)
        return left | right

    def front_rows(self, ranges, colour, ymax=999):
        """ranges: {z: [(x_lo, x_hi), ...]} painted on the front-most voxel."""
        skin = self.front_first(ymax)
        for z, spans in ranges.items():
            for lo, hi in spans:
                self.paint(skin & (self.z == z) & (self.x >= lo) & (self.x <= hi), colour)

    def art(self, rows, x, z_top, tones, ymax=999, plane_y=None):
        """Pixel art on the front skin: rows top to bottom starting at layer z_top, columns from cell x to the right.
        With plane_y every pixel is set on that depth (flat eye plate)."""
        skin = self.front_first(ymax)
        for r, line in enumerate(rows):
            for c, ch in enumerate(line):
                if ch == '.':
                    continue
                if plane_y is None:
                    self.paint(skin & (self.x == x + c) & (self.z == z_top - r), tones[ch])
                else:
                    self.cut(self.box(x + c, (self.y0, plane_y - 1), z_top - r))
                    m = self.box(x + c, plane_y, z_top - r)
                    self.add(m, tones[ch])

    def leaf(self, rows, root, down, side, tones, thick=0.8, cell=1.0):
        """A leaf-like detail as on the sheets: a thin pixel plate, tilted freely. Rows run from `root` along `down`,
        columns along `side`; one colour per cell. Its root must lie inside the body."""
        root, down, side = (np.array(v, float) for v in (root, down, side))
        down /= np.linalg.norm(down)
        side -= down * (side @ down)
        side /= np.linalg.norm(side)
        normal = np.cross(side, down)
        if normal[2] < 0:
            normal = -normal
        w = max(map(len, rows))
        for i, line in enumerate(rows):
            for j, ch in enumerate(line):
                if ch == '.':
                    continue
                corner = root + down * i * cell + side * (j - w / 2) * cell
                pts = [corner + side * a * cell + down * b * cell + normal * c * thick
                       for c in (0, 1) for b in (0, 1) for a in (0, 1)]
                self.leaves.append((self.group, pts, tones[ch]))

    def plate(self, rows, root, down, side, tones, thick=1.0):
        """A thin petal / feather plate: bitmap rows run from `root` along `down`, columns along `side`."""
        root, down, side = (np.array(v, float) for v in (root, down, side))
        down /= np.linalg.norm(down)
        side -= down * (side @ down)
        side /= np.linalg.norm(side)
        normal = np.cross(down, side)
        P = np.stack((self.x + 0.5, self.y + 0.5, self.z + 0.5), -1) - root
        r = P @ down
        c = P @ side + max(map(len, rows)) / 2
        n = np.abs(P @ normal)
        near = n <= thick * 0.5 + 0.22
        for i, line in enumerate(rows):
            for j, ch in enumerate(line):
                if ch != '.':
                    self.add(near & (r >= i - 0.15) & (r < i + 1.15) & (c >= j - 0.12) & (c < j + 1.12), tones[ch])


# ─────────────────────────── shared parts ───────────────────────────
def webbed_foot(m, side, ankle, tips, web, ridge, ankle_r=2.1):
    """Left foot: a flat web scalloped between three toes, a raised ridge on every toe, the toe tips standing out."""
    ax, ay = ankle
    a = np.array(ankle, float)
    t = [np.array(q, float) for q in tips]                       # outer, middle, inner
    dip = lambda p, q: tuple((p + q) / 2 + (a - (p + q) / 2) * 0.1)
    outline = [(ax + 1.5, ay + 2.5), (ax - 1.5, ay + 2.5), (ax - 3.0, ay + 0.6), tuple(t[0]), dip(t[0], t[1]), tuple(t[1]),
               dip(t[1], t[2]), tuple(t[2]), (ax + 2.2, ay - 0.5)]
    left = m.x < 0
    flat = (m.z == 0) & left
    m.add(side(m.poly(outline, 'xy') & flat), web)
    px, py = m.x + 0.5, m.y + 0.5

    def near(p, q, r, upto=1.0):
        d = q - p
        k = np.clip(((px - p[0]) * d[0] + (py - p[1]) * d[1]) / (d @ d), 0, upto)
        return np.hypot(px - p[0] - k * d[0], py - p[1] - k * d[1]) <= r

    for tip in t:
        m.add(side(near(a, tip, 0.72) & flat), ridge)             # the toe itself runs to its tip
        m.add(side((np.hypot(px - tip[0], py - tip[1]) <= 1.05) & flat), ridge)
        m.add(side(near(a, tip, 0.62, 0.74) & (m.z == 1) & left), ridge)
    heel = a + (0, 3.4)
    m.add(side(near(a, heel, 0.8) & flat), web)
    for z, r in ((1, ankle_r), (2, ankle_r - 0.7)):
        m.add(side((np.hypot(px - ax, py - ay) <= r) & (m.z == z) & left), ridge)


def bevelled(m, cells, wide_of, rings=1):
    """A curl drawn in the side view: {(y, z): colour}. Outline cells are one column narrower on each side, so the
    wave reads rounded instead of like a slab."""
    def inset(y, z):
        for d in range(1, rings + 1):                           # how close to the outline
            if any((y + dy, z + dz) not in cells for dy, dz in ((d, 0), (-d, 0), (0, d), (0, -d))):
                return rings + 1 - d
        return 0

    for (y, z), colour in cells.items():
        lo, hi = wide_of(y, z)
        cut = min(inset(y, z), (hi - lo - 1) // 2)
        m.add(m.box((lo + cut, hi - cut), y, z), colour)


class Sketch:
    """A flat drawing over two cell axes: colour and how many voxels it stands proud."""

    def __init__(self, a, b):
        self.a, self.b = a + 0.5, b + 0.5
        self.h = np.zeros(a.shape, int)
        self.c = np.zeros(a.shape + (3,), np.float32)

    def put(self, mask, colour, height):
        self.h[mask] = height
        self.c[mask] = colour

    def blade(self, root, tip, width, colour, height, rim=None, tip_colour=None, tip_len=0.2, light=None):
        """One feather from root to tip: rounded, narrowing, white rim along its lower side and at its end."""
        r, t = np.array(root, float), np.array(tip, float)
        d = t - r
        k = np.clip(((self.a - r[0]) * d[0] + (self.b - r[1]) * d[1]) / (d @ d), 0, 1)
        qa, qb = self.a - r[0] - k * d[0], self.b - r[1] - k * d[1]
        dist = np.hypot(qa, qb)
        half = width / 2 * np.sqrt(np.clip(1 - 0.8 * np.clip((k - 0.6) / 0.4, 0, 1) ** 2, 0, 1))
        inside = dist <= half
        self.put(inside, colour, height)
        below = qb < 0
        if light is not None:
            self.put(inside & below & (dist > half - width * 0.34), light, height)
        if rim is not None:
            self.put(inside & below & (dist > half - 1.05), rim, height)
        if tip_colour is not None:
            self.put(inside & (k > 1 - tip_len), tip_colour, height)


def _grow(w):
    for _ in range(60):
        grown = np.maximum.reduce([w, np.roll(w, 1, 0), np.roll(w, -1, 0), np.roll(w, 1, 1), np.roll(w, -1, 1)])
        w = np.where(w != 0, w, grown)
    return w


def on_flank(m, side, sk):
    """Lay a (y, z) sketch on the left flank of the body as it is now, mirrored by `side`."""
    body = m.V & (m.G == GROUPS.index('body') + 1)
    half = np.where(body, -(m.x + 0.5) + 0.5, 0).max(0)                  # (ny, nz)
    half = np.where(half > 0, half, _grow(half))
    for _ in range(4):                                                  # an even surface, not every step of the body
        half = np.maximum.reduce([half, np.roll(half, 1, 0) - 0.5, np.roll(half, -1, 0) - 0.5, np.roll(half, 1, 1) - 0.5,
                                  np.roll(half, -1, 1) - 0.5])
    half = np.round(half)
    low = np.minimum.reduce([half, np.roll(half, 1, 0), np.roll(half, -1, 0), np.roll(half, 1, 1), np.roll(half, -1, 1)])
    dist = -(m.x + 0.5)
    h_, c_ = sk.h[None, :, :], sk.c[None, :, :, :]
    mask = (h_ > 0) & (dist > low[None] - 1.0) & (dist <= half[None] + h_ - 0.4)
    col = np.broadcast_to(c_, m.C.shape)
    m.add(side(mask), side(col)[side(mask)])


# ─────────────────────────── stage 1: Puddlo ───────────────────────────
BLUE1, WHITE1 = h('aedbf8'), h('e6edf8')
EYE_K, EYE_N, GLINT = h('1c1a18'), h('3c2a20'), h('ffffff')
ORANGE, ORANGE_L, LEG = h('e8972e'), h('eca53c'), h('e07c22')
MOUTH, MOUTH_L = h('6e2010'), h('96301a')
CURL, CURL_L, CURL_M, CURL_D = h('2cb8ee'), h('a6ecfa'), h('6cd4f2'), h('2a98d6')
AQUA, AQUA_D, PETAL_W = h('78c6e2'), h('46a0c8'), h('e0e9f6')
FIN_L, FIN_M, FIN_D = h('a8ecfa'), h('70d4f4'), h('42b8e6')

EYE1 = ('.NNNN.',
        'NKGKKN',
        'NKKKKN',
        'NKKKKN',
        'NNKKNN',
        '.NNNN.')


def stage1():
    m = Duck(pitch=9.0, ground=482.7, nose=566, vnose=988, xr=20, yr=(-2, 52), zr=54)
    # ── legs and webbed feet (three toes) ──
    for name, mirror in (('ll', False), ('lr', True)):
        m.set_group(name)
        side = (lambda q: q[::-1]) if mirror else (lambda q: q)
        m.add(side(m.box((-7, -6), (23, 24), (1, 6))), LEG)
        webbed_foot(m, side, (-6.0, 23.5), ((-11.2, 17.4), (-7.4, 15.8), (-3.4, 17.2)), ORANGE, ORANGE_L, ankle_r=1.7)
    # ── body ──
    m.set_group('body')
    rows = {5: (15, 31, 9), 6: (14, 33, 10), 7: (13, 34, 10.4), 8: (12, 35, 11.4), 9: (11, 36, 12), 10: (10, 37, 12),
            11: (10, 38, 12), 12: (10, 39, 12), 13: (10, 39, 12), 14: (10, 40, 12), 15: (10, 40, 12),
            16: (10, 41, 12), 17: (10, 35, 12), 18: (10, 34, 11.4), 19: (11, 33, 10), 20: (11, 31, 9)}
    top = {30: 11.6, 31: 11, 32: 9, 33: 8, 34: 7, 35: 7, 36: 5, 37: 4, 38: 3, 39: 2, 40: 2, 41: 2}
    body = m.loft(rows, BLUE1, nf=2.5, nb=2.5, top=top)
    m.front_rows({z: [(-8, 7)] for z in range(7, 18)}, WHITE1, ymax=17)
    m.front_rows({z: [(-6, 5)] for z in range(5, 7)}, WHITE1, ymax=20)
    m.paint(body & (m.y <= 12), WHITE1)
    # wings: a raised oval on each flank, white quill stripes, the rear tip stands out
    for name, mirror in (('wl', False), ('wr', True)):
        m.set_group(name)
        side = (lambda q: q[::-1]) if mirror else (lambda q: q)
        oval = m.poly([(17, 14), (18, 16), (21, 17.6), (26, 18), (29, 17.2), (34.2, 17), (33.5, 14.5), (31, 12),
                       (28, 9.8), (24, 9), (20, 9.8), (18, 11.5)], 'yz')
        panel = side((m.x == -13) & oval)
        m.add(panel, BLUE1)
        for z, a, b in ((16, 30, 33), (15, 29, 32), (13, 27, 31), (12, 26, 30), (10, 25, 28)):
            m.paint(panel & (m.z == z) & (m.y >= a) & (m.y <= b), WHITE1)
        m.add(side(m.box((-12, -11), (31, 34), (15, 16))), WHITE1)
        m.add(side(m.box((-12, -11), (29, 30), (15, 16))), BLUE1)
    # ── tail fin: forked, rising backwards (bitmap of the top view) ──
    m.set_group('tail')
    fin = {47: 'LL..............LL',
           46: 'LLLLL........LLLLL',
           45: 'DMLMLLLL..LLLLMLMD',
           44: 'DMLMLMLL..LLMLMLMD',
           43: 'DDDLLMLLLLLLMLLDDD',
           42: '.DMDLLMLLLLMLLDMD.',
           41: '.DDMDLMMLLMMLDMDD.',
           40: '..DDDDMMLLMMDDDD..',
           39: '...DDDDDDDDDDDD...'}
    tones = {'L': FIN_L, 'M': FIN_M, 'D': FIN_D}

    outline = {25: [(-9, -8)], 24: [(-9, -7)], 23: [(-9, -6)], 22: [(-9, -4)], 21: [(-9, -2)], 20: [(-9, -1)],
               19: [(-8, -1)], 18: [(-8, -1)], 17: [(-7, -1)], 16: [(-5, -1)], 15: [(-4, -1)], 14: [(-3, -1)]}
    for z, spans in outline.items():
        line = fin[max(39, min(47, int(round(39 + (z - 14) * 0.73))))]
        y = int(math.floor(40.0 + (z - 15) * 0.52))
        for lo, hi in spans:
            for x in range(lo, hi + 1):
                ch = line[x + 9] if line[x + 9] != '.' else 'L'
                for xx in (x, -1 - x):
                    m.add(m.box(xx, (y, y + 1), z), tones[ch])
    for y in (39, 40):                                          # the fin grows out of the tail stub
        m.add(m.box((-2, 1), y, (13, 16)), BLUE1)
    # ── head ──
    m.set_group('head')
    rows = {20: (9, 20, 8), 21: (6, 21, 10), 22: (6, 22, 11), 23: (6, 23, 12), 24: (6, 24, 12), 25: (6, 25, 12),
            26: (6, 26, 12), 27: (6, 26, 12), 28: (6, 26, 12), 29: (6, 26, 12), 30: (6, 26, 12), 31: (6, 26, 12),
            32: (6, 26, 12), 33: (6, 26, 12), 34: (6, 26, 12), 35: (6, 25, 12), 36: (6, 25, 11.2), 37: (6, 24, 11),
            38: (6, 24, 10), 39: (7, 23, 9), 40: (9, 22, 7), 41: (10, 20, 5)}
    m.loft(rows, BLUE1, nf=3.6, nb=2.05)
    disc = (((m.y + 0.5 - 14) / 5.0) ** 2 + ((m.z + 0.5 - 28.6) / 5.0) ** 2 <= 1.0)      # raised side disc
    m.add(m.both((m.x == -13) & disc), BLUE1)
    # face: the white mask, row by row from the front view
    left = {36: (-8, -8), 35: (-9, -5), 34: (-10, -5), 33: (-10, -4), 32: (-11, -4), 31: (-11, -4), 30: (-11, -4),
            29: (-11, -4), 28: (-13, -4), 27: (-13, -4), 26: (-13, -4), 25: (-13, -4)}
    face = {z: [(a, b), (-1 - b, -1 - a)] for z, (a, b) in left.items()}
    face.update({24: [(-10, 9)], 23: [(-8, 7)], 22: [(-7, 6)], 21: [(-5, 4)], 20: [(-4, 3)]})
    m.front_rows(face, WHITE1, ymax=13)
    # cheek patch on the side disc (side view)
    skin = m.outer_side()
    for z, a, b in ((29, 12, 14), (28, 10, 15), (27, 9, 16), (26, 9, 16), (25, 10, 15), (24, 11, 14)):
        m.paint(skin & (m.z == z) & (m.y >= a) & (m.y <= b), WHITE1)
    tones = {'N': EYE_N, 'K': EYE_K, 'G': GLINT}
    for x in (-9, 3):                                            # glint in the same column on both eyes
        m.art(EYE1, x, 32, tones, ymax=12, plane_y=6)
    # ── upper bill ──
    width = {0: 3, 1: 5, 2: 5, 3: 5, 4: 6, 5: 6}
    for z, y_from, half in ((28, 4, 3), (27, 2, 4), (26, 0, 5), (25, 0, 6)):
        for y in range(y_from, 6):
            w = min(half, width[y])
            m.add(m.box((-w, w - 1), y, z), ORANGE_L if z >= 27 or y < 2 else ORANGE)
    m.cut(m.box((-2, 1), (0, 3), 25))                            # the notch of the open mouth
    m.add(m.box((-4, 3), (4, 5), 24), MOUTH)
    m.add(m.box((-5, -5), (4, 5), 24), ORANGE)
    m.add(m.box((4, 4), (4, 5), 24), ORANGE)
    # ── lower bill (moves) ──
    m.set_group('jaw')
    m.add(m.box((-5, 4), (2, 5), 23), ORANGE)
    m.add(m.box((-3, 2), (2, 3), 23), MOUTH_L)
    m.add(m.box((-4, 3), (4, 5), 23), MOUTH)
    m.add(m.box((-4, 3), (2, 5), 22), ORANGE)
    m.add(m.box((-3, 2), 2, 22), ORANGE_L)
    # ── the hooked curl on the crown (side view), four cells thick ──
    m.set_group('head')
    curl = {50: {14: CURL, 15: CURL, 16: CURL, 17: CURL_D},
            49: {13: CURL, 14: CURL_L, 15: CURL_L, 16: CURL_L, 17: CURL_L, 18: CURL},
            48: {12: CURL, 13: CURL_L, 14: CURL_L, 15: CURL, 16: CURL, 17: CURL_L, 18: CURL_L, 19: CURL_D},
            47: {11: CURL_M, 12: CURL_L, 13: CURL_L, 14: CURL_D, 16: CURL_D, 17: CURL_M, 18: CURL_L, 19: CURL_L, 20: CURL_D},
            46: {11: CURL_M, 12: CURL_L, 13: CURL_D, 17: CURL_D, 18: CURL_M, 19: CURL_L, 20: CURL},
            45: {12: CURL_D, 13: CURL_M, 17: CURL, 18: CURL_M, 19: CURL_M, 20: CURL_D},
            44: {16: CURL, 17: CURL_M, 18: CURL_M, 19: CURL},
            43: {15: CURL, 16: CURL_M, 17: CURL, 18: CURL, 19: CURL_D},
            42: {14: CURL, 15: CURL, 16: CURL, 17: CURL, 18: CURL_D}}
    bevelled(m, {(y, z): c for z, cells in curl.items() for y, c in cells.items()},
             lambda y, z: (-1, 0) if z == 50 else (-2, 1))
    # ── collar of petals, draped on the body: front petals from the front view, rear ones from the top view ──
    m.set_group('body')
    tones = {'W': PETAL_W, 'A': AQUA, 'D': AQUA_D}
    big = ('.DDDDD.',
           'WDAADDW',
           'WAAAAAW',
           'WAWAAAW',
           'WAAAWAW',
           '.WAAAW.',
           '..WAW..',
           '...W...')
    mid = ('.DDDD.',
           'WDAADW',
           'WAAAAW',
           'WAWAAW',
           'WAAAAW',
           '.WAAW.',
           '..WW..')
    m.leaf(big, (0.0, 10.6, 20.0), (0, -0.66, -0.75), (1, 0, 0), tones, cell=1.05)
    for s_ in (-1, 1):
        m.leaf(mid, (s_ * 5.2, 11.6, 20.0), (s_ * 0.34, -0.66, -0.67), (0.89, s_ * 0.45, 0), tones, cell=1.05)
        m.leaf(mid, (s_ * 8.0, 16.0, 20.6), (s_ * 0.86, -0.12, -0.5), (0.14, s_ * 1.0, 0), tones, cell=1.05)
        m.leaf(mid, (s_ * 6.8, 21.5, 21.6), (s_ * 0.76, 0.56, -0.33), (-s_ * 0.6, 0.8, 0), tones)
    m.leaf(mid, (0.0, 24.0, 22.0), (0, 0.97, -0.25), (1, 0, 0), tones)
    m.anchor = dict(neck=(0, 17, 20), hip=(0, 23.5, 6), jaw=(0, 6, 23.5), tail=(0, 36, 14), wl=(-13, 21, 17),
                    wr=(13, 21, 17), ll=(-6, 24, 5.5), lr=(6, 24, 5.5))
    return m


# ─────────────────────────── stage 2: Wavebill ───────────────────────────
BLUE2, WHITE2 = h('b0daf9'), h('e8eef8')
PALE2 = h('b4dcf8')
W_L, W_B = h('74cef2'), h('22a6ea')
T_A = h('5cc6ea')
T_L, T_W, T_M, T_B = h('90def4'), h('c8f0fa'), h('38acd8'), h('22a8e6')
SCLERA = h('f4f6fa')


def stage2(pose='spread'):
    import duck_trace                                    # Wavebill is traced part by part from the plan sheet
    return duck_trace.stage2(sys.modules[__name__], pose)


# ─────────────────────────── stage 3: Maelmallard ───────────────────────────
NAVY, NAVY_D, DARK = h('2a4874'), h('1a3054'), h('223c66')
WH3, C_L, C_B, COV, GREY = h('e6ecf4'), h('66c6e4'), h('2c80cc'), h('a0c6e6'), h('6c8cb4')
MUS, MUS_L = h('5c80aa'), h('7096bc')
OR3, OR3_D, CLAW = h('e4861e'), h('b45a12'), h('424a60')
HEAD3, BROW = h('c0e0f8'), h('344e82')
CY, CY_D = h('52b8da'), h('2e90b8')

# wing outlines, left side, in pixels of the sheet crop (6x, origin 6/50): x = (px-1500)/27.6, z = (2628-py)/27.6
def stage3(pose='spread'):
    import duck_trace                                    # Maelmallard is traced part by part from the plan sheet
    return duck_trace.stage3(sys.modules[__name__], pose)


STAGES = {1: stage1, 2: stage2, 3: stage3}


# ───────────────────────────── mesh + render ─────────────────────────────
def clean(m):
    """Nothing may hang in the air: keep what touches the main body face to face."""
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
    lost = m.V & ~seen
    names = {}
    for g in np.unique(m.G[lost]):
        sel = lost & (m.G == g)
        where = np.nonzero(sel)
        names[GROUPS[g - 1]] = (int(sel.sum()), int(where[0].mean()) + m.x0, int(where[1].mean()) + m.y0,
                                int(where[2].mean()))
    print(f'floating voxels removed: {int(lost.sum())} {names if lost.any() else ""}')
    m.V = seen
    m.G = np.where(seen, m.G, 0)


BOX = ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))


def mesh_of(m, V=None, col=None):
    V = m.V if V is None else V
    col = m.C if col is None else col
    return K.mesh(m, V=V, col=col, mid=[-m.x0, -m.y0], claws=[])[0]


def leaf_mesh(m, part, material):
    """The leaf plates of one rig part (part None = all), with the voxel material."""
    verts, faces, cols = [], [], []
    for group, pts, colour in m.leaves:
        if part is not None and group != part:
            continue
        base = len(verts)
        c = np.array(colour)
        tone = (*np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), 1.0)
        verts += [tuple(q) for q in pts]
        for face in BOX:
            faces.append(tuple(base + i for i in face))
            cols += [tone] * 4
    if not verts:
        return None
    me = bpy.data.meshes.new('leaves')
    me.from_pydata(verts, [], faces)
    me.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.array(cols, np.float32).ravel())
    me.materials.append(material)
    return me


def lights():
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


def use_gpu():
    cy = bpy.context.scene.cycles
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
                cy.device = 'GPU'
                return kind
    except Exception as e:                                   # noqa: BLE001
        print('CPU render', e)
    return 'CPU'


def shoot(me, rot, el, target, ortho, size, path, samples=32):
    """One orthographic render: mesh turned by `rot`, camera `el` degrees down, centred on `target` (world)."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    for part in me if isinstance(me, list) else [me]:
        o = bpy.data.objects.new('v', part)
        o.matrix_world = rot
        sc.collection.objects.link(o)
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', ortho, 4000
    co = bpy.data.objects.new('c', cam)
    e = math.radians(el)
    co.location = Vector(target) - Vector((0, math.cos(e), -math.sin(e))) * 900
    co.rotation_euler = (math.radians(90) - e, 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    lights()
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    use_gpu()
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return K.pixels(path)


def over(img, bg):
    return img[..., :3] * img[..., 3:] + np.array(bg, np.float32) * (1 - img[..., 3:])


def views(n, m, me, tag, out):
    """Front, side, back and top at exactly the sheet's scale, beside the sheet."""
    p = m.p
    tmp = f'{out}/_view.png'
    size = 512 / p
    zc = (m.ground - 256) / p
    plan = K.pixels(f'{REF}/s{n}_plan.jpg')[..., :3]
    mine = np.zeros((1024, 1024, 3), np.float32)
    mine[:] = (1.0, 0.0, 1.0)
    for qx, qy, rot, target in (
            (0, 0, Matrix(), (0, 0, zc)),
            (1, 0, Matrix.Rotation(math.radians(-90), 4, 'Z'), ((768 - m.nose) / p, 0, zc)),
            (0, 1, Matrix.Rotation(math.radians(180), 4, 'Z'), (0, 0, zc)),
            (1, 1, Matrix.Rotation(math.radians(90), 4, 'X'), (0, 0, (m.vnose - 768) / p))):
        img = shoot(me, rot, 0, target, size, (512, 512), tmp)
        mine[qy * 512:(qy + 1) * 512, qx * 512:(qx + 1) * 512] = over(img, (1, 0, 1))
    K.save(f'{out}/s{n}_ansichten_{tag}.png', np.hstack([plan, np.ones((1024, 8, 3), np.float32), mine]))
    K.save(f'{out}/s{n}_modell_{tag}.png', mine)
    os.remove(tmp)


def surface_points(m):
    core = m.V.copy()
    for d in range(3):
        core &= np.roll(m.V, 1, d) & np.roll(m.V, -1, d)
    s = m.V & ~core
    return np.stack((m.x[s] + 0.5, m.y[s] + 0.5, m.z[s] + 0.5), 1).astype(np.float32)


def project(pts, yaw, el):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    x = pts[:, 0] * c - pts[:, 1] * s
    y = pts[:, 0] * s + pts[:, 1] * c
    e = math.radians(el)
    return x, pts[:, 2] * math.cos(e) + y * math.sin(e)


def stil_figures(n):
    """The two figures of the three-quarter picture: (mask, (x0, x1, y0, y1)) each, and the background colour."""
    img = K.pixels(f'{REF}/s{n}_stil.jpg')[..., :3]
    bg = np.median(img[:20, :20].reshape(-1, 3), axis=0)
    fg = np.abs(img - bg).sum(2) > 0.2
    H, W = fg.shape
    cut = {1: W // 2, 2: 672, 3: 668}[n]
    out = []
    for lo, hi in ((0, cut), (cut, W)):
        part = fg[:, lo:hi]
        ys = np.nonzero(part.sum(1) > 4)[0]
        xs = np.nonzero(part.sum(0) > 4)[0]
        box = (int(xs[0]) + lo, int(xs[-1]) + lo + 1, int(ys[0]), int(ys[-1]) + 1)
        out.append((fg[box[2]:box[3], box[0]:box[1]], box))
    return img, bg, out


def raster(x, y, hw):
    """Silhouette of projected points in a small grid normalised to the figure's box."""
    g = np.zeros((160, 160), bool)
    u = ((x - x.min()) / max(np.ptp(x), 1e-6) * 157).astype(int)
    v = ((y.max() - y) / max(np.ptp(y), 1e-6) * 157).astype(int)
    for du in range(3):
        for dv in range(3):
            g[v + dv, u + du] = True
    return g


def fit_camera(pts, mask, yaws, els):
    ys = (np.arange(160) * mask.shape[0] / 160).astype(int)
    xs = (np.arange(160) * mask.shape[1] / 160).astype(int)
    ref = mask[ys][:, xs]
    best = (0, 0, 0)
    for yaw in yaws:
        for el in els:
            x, y = project(pts, yaw, el)
            aspect = np.ptp(x) / np.ptp(y)
            want = mask.shape[1] / mask.shape[0]
            g = raster(x, y, None)
            score = (g & ref).sum() / (g | ref).sum() - 0.35 * abs(math.log(aspect / want))
            if score > best[0]:
                best = (score, yaw, el)
    return best


# yaw / elevation of the two figures of each three-quarter picture (fitted once with `fit`)
CAMS = {(1, 0): (-48, 22), (1, 1): (-130, 20), (2, 0): (-38, 16), (2, 1): (-144, 16), (3, 0): (-36, 20), (3, 1): (-146, 20)}


def quarter(n, m, me, tag, out, fit=False):
    img, bg, figs = stil_figures(n)
    H, W = img.shape[:2]
    pts = surface_points(m)
    canvas = np.zeros((H, W, 3), np.float32)
    canvas[:] = bg
    tmp = f'{out}/_q.png'
    for k, (mask, box) in enumerate(figs):
        if (n, k) in CAMS and not fit:
            yaw, el = CAMS[(n, k)]
        else:
            yaws = range(-70, -9, 2) if k == 0 else range(-170, -99, 2)
            score, yaw, el = fit_camera(pts, mask, yaws, range(14, 33, 2))
            CAMS[(n, k)] = (yaw, el)
            print(f'FIT s{n} figure {k}: yaw {yaw} el {el} score {score:.3f}')
        x, y = project(pts, yaw, el)
        e = math.radians(el)
        # corner points make the true extent half a voxel larger than the centre points
        hx, hy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
        unit = (np.ptp(y) + 1.2) / (box[3] - box[2])              # world units per pixel
        cx_px, cy_px = (box[0] + box[1]) / 2, (box[2] + box[3]) / 2
        tx = hx + (W / 2 - cx_px) * unit
        ty = hy - (H / 2 - cy_px) * unit
        up = Vector((0, math.sin(e), math.cos(e)))
        target = Vector((tx, 0, 0)) + up * ty
        shot = shoot(me, Matrix.Rotation(math.radians(yaw), 4, 'Z'), el, target, max(W, H) * unit, (W, H), tmp, 40)
        a = shot[..., 3:]
        canvas = shot[..., :3] * a + canvas * (1 - a)
    K.save(f'{out}/s{n}_vergleich_{tag}.png', np.vstack([img, np.ones((6, W, 3), np.float32), canvas]))
    os.remove(tmp)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    out = os.path.abspath(args[0])
    os.makedirs(out, exist_ok=True)
    stages = [int(a) for a in (args[1] if len(args) > 1 else '1,2,3').split(',')]
    tag = args[2] if len(args) > 2 else 'v1'
    for n in stages:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        folded = 'folded' in args and n == 2      # stage 3 rests with its wings open (it has arms)
        m = STAGES[n]('folded') if folded else STAGES[n]()
        clean(m)
        print(f'STAGE {n}: {int(m.V.sum())} voxels')
        if 'check' in args:
            continue
        me = mesh_of(m)
        leaves = leaf_mesh(m, None, me.materials[0])
        me = [me] + ([leaves] if leaves else [])
        if folded:
            tag_n = tag + '_angelegt'
        else:
            tag_n = tag
        if 'quarter' not in args:
            views(n, m, me, tag_n, out)
        if 'views' not in args:
            quarter(n, m, me, tag_n, out, 'fit' in args)


if __name__ == '__main__':
    main()
