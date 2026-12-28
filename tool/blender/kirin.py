"""Blossom kirin, 3 stages, built 1:1 from the user's orthographic sheets (docs/reference/kirin_s1..3.jpg).
Model only (no animation). Parts are placed in *sheet pixels*, read off gridded zooms of the sheet, voxelised on one
grid and painted face by face from the matching view.

blender --background --factory-startup --python tool/blender/kirin.py -- --out <abs dir> --stages 2
Stage index 0..2 = the user's Stufe 1..3.
"""
import bpy, sys, os, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REF = os.path.join(HERE, '..', '..', 'docs', 'reference')
import kirin_34


# ── sheet ────────────────────────────────────────────────────────────────────────────────────
def load_rgb(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1].copy()          # top row first, sRGB 0..1


def save_rgb(path, a):
    h, w = a.shape[:2]
    im = bpy.data.images.new('out', w, h, alpha=True)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = a[..., :3]
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(im)


def mask_of(sheet):
    bg = np.median(sheet[:40, :40, :3].reshape(-1, 3), axis=0)
    return (np.abs(sheet[..., :3] - bg).max(axis=2) > 0.065), bg


# ── voxel grid in sheet pixels ───────────────────────────────────────────────────────────────
class Model:
    """s = side-view x (head has the SMALL s), w = lateral offset, py = sheet y. V = sheet px per voxel."""

    def __init__(self, cfg, V=3.0):
        self.c, self.V = cfg, V
        s0, s1 = cfg['views']['side'][0], cfg['views']['side'][0] + cfg['views']['side'][2]
        self.s0 = s0
        self.g = cfg['ground']
        self.nx = int((s1 - s0) / V)
        self.ny = 2 * int(math.ceil(cfg['halfw'] / V))
        self.nz = int((self.g - cfg['top']) / V) + 1
        self.S = s0 + (np.arange(self.nx) + .5) * V
        self.W = (np.arange(self.ny) + .5 - self.ny / 2) * V
        self.PY = self.g - (np.arange(self.nz) + .5) * V
        self.S3, self.W3, self.P3 = np.meshgrid(self.S, self.W, self.PY, indexing='ij')
        self.part = np.zeros((self.nx, self.ny, self.nz), np.int16)      # 0 = empty
        self.info = [None]                                               # (name, classes, default colour, flat)
        self.along = np.full(self.part.shape, -1.0, np.float32)
        self.across = np.zeros(self.part.shape, np.float32)
        self.front_marks = []
        self.side_marks = []                                             # (voxel mask, colour) on +-y faces
        self.nosample = []                                               # (view, x, y, rx, ry) sheet px

    def add(self, name, mask, cls, col, flat=False):
        self.info.append((name, cls, np.array(col, np.float32) / 255, flat))
        self.part[mask] = len(self.info) - 1

    # side polygon [(s, py)] -> mask over (nx, nz)
    def poly(self, pts, A, B):
        inside = np.zeros(A.shape, bool)
        n = len(pts)
        for i in range(n):
            (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
            if y1 == y2:
                continue
            cond = (y1 > B) != (y2 > B)
            xi = (x2 - x1) * (B - y1) / (y2 - y1) + x1
            inside ^= cond & (A < xi)
        return inside

    def blob(self, name, side, hw, cls, col, along='z', yc=0.0, n=3.0, mirror=False):
        """Side outline kept exactly; depth = half width hw (scalar or [(py|s, hw)]) with a superellipse section.
        along='z': legs/head (hw over height, rounding across each row). along='s': torso/tail (hw over s, rounding
        across each column)."""
        A, B = np.meshgrid(self.S, self.PY, indexing='ij')
        m2 = self.poly(side, A, B)
        u = np.zeros(m2.shape)
        if along == 'z':
            for k in range(self.nz):
                idx = np.nonzero(m2[:, k])[0]
                if len(idx):
                    c, r = (idx[0] + idx[-1]) / 2, (idx[-1] - idx[0]) / 2 + .6
                    u[idx, k] = np.abs(idx - c) / r
            var = B
        else:
            for i in range(self.nx):
                idx = np.nonzero(m2[i])[0]
                if len(idx):
                    c, r = (idx[0] + idx[-1]) / 2, (idx[-1] - idx[0]) / 2 + .6
                    u[i, idx] = np.abs(idx - c) / r
            var = A
        if np.isscalar(hw):
            h = np.full(var.shape, float(hw))
        else:
            xs, ys = zip(*sorted(hw))
            h = np.interp(var, xs, ys)
        rest = np.clip(1 - u ** n, 0, 1) ** (1 / n)
        half = (h * rest)[:, None, :]
        m = np.zeros(self.part.shape, bool)
        for sg in ((-1, 1) if mirror else (1,)):
            m |= (np.abs(self.W3 - sg * yc) <= half) & m2[:, None, :]
        self.add(name, m, cls, col)

    def leaf(self, name, base, tip, wid, th, cls, col, normal=None, mirror=False, peak=.42):
        """Flat pointed blade from base to tip, points = (s, w, py). normal = blade face direction."""
        m = np.zeros(self.part.shape, bool)
        along = np.zeros(self.part.shape, np.float32)
        across = np.zeros(self.part.shape, np.float32)
        for sg in ((-1, 1) if mirror else (1,)):
            p0 = np.array([base[0], sg * base[1], base[2]], float)
            p1 = np.array([tip[0], sg * tip[1], tip[2]], float)
            a = p1 - p0
            L = np.linalg.norm(a)
            a /= L
            nv = np.array(normal if normal is not None else (-1, 0, 0), float)
            nv[1] *= sg
            nv -= a * nv.dot(a)
            if np.linalg.norm(nv) < 1e-3:
                nv = np.array((0, 0, 1.0)) - a * a[2]
            nv /= np.linalg.norm(nv)
            side = np.cross(a, nv)
            d = np.stack([self.S3 - p0[0], self.W3 - p0[1], self.P3 - p0[2]], axis=-1)
            t = d.dot(a) / L
            prof = np.where(t < peak, .55 + .45 * t / peak, np.clip((1 - t) / (1 - peak), 0, 1))
            here = (t >= 0) & (t <= 1.02)
            along = np.where(here, np.clip(t, 0, 1), along).astype(np.float32)
            across = np.where(here, np.abs(d.dot(side)) / np.maximum(wid * prof, self.V * .55), across).astype(np.float32)
            m |= (t >= 0) & (t <= 1.02) & (np.abs(d.dot(side)) <= np.maximum(wid * prof, self.V * .55)) \
                & (np.abs(d.dot(nv)) <= max(th / 2, self.V * .6))
        self.add(name, m, cls, col)
        self.along[m] = along[m]
        self.across[m] = across[m]

    def tube(self, name, pts, radii, cls, col, mirror=False):
        m = np.zeros(self.part.shape, bool)
        for sg in ((-1, 1) if mirror else (1,)):
            for (a, ra), (b, rb) in zip(zip(pts, radii), zip(pts[1:], radii[1:])):
                p0 = np.array([a[0], sg * a[1], a[2]], float)
                p1 = np.array([b[0], sg * b[1], b[2]], float)
                v = p1 - p0
                d = np.stack([self.S3 - p0[0], self.W3 - p0[1], self.P3 - p0[2]], axis=-1)
                t = np.clip(d.dot(v) / v.dot(v), 0, 1)
                dist = np.linalg.norm(d - t[..., None] * v, axis=-1)
                m |= dist <= np.maximum(ra + (rb - ra) * t, self.V * .75)
        self.add(name, m, cls, col)

    def front_disc(self, name, wc, pyc, rw, rh, col, out=1, mirror=True):
        """Colour ellipse on the frontmost surface (eyes); the brow is real raised geometry."""
        if name != 'brow':
            mark = np.zeros(self.part.shape, bool)
            occ = self.part > 0
            for sg in ((-1, 1) if mirror else (1,)):
                for j, w in enumerate(self.W):
                    for k, py in enumerate(self.PY):
                        if ((w - sg * wc) / rw) ** 2 + ((py - pyc) / rh) ** 2 <= 1:
                            hit = np.nonzero(occ[:, j, k])[0]
                            if len(hit):
                                mark[hit[0]:hit[0] + 5, j, k] = occ[hit[0]:hit[0] + 5, j, k]
            self.front_marks.append((mark, np.array(col, np.float32) / 255))
            return
        self.info.append((name, 'X', np.array(col, np.float32) / 255, True))
        pid = len(self.info) - 1
        occ = self.part > 0
        for sg in ((-1, 1) if mirror else (1,)):
            for j, w in enumerate(self.W):
                for k, py in enumerate(self.PY):
                    if ((w - sg * wc) / rw) ** 2 + ((py - pyc) / rh) ** 2 <= 1:
                        hit = np.nonzero(occ[:, j, k])[0]
                        if len(hit):
                            self.part[max(hit[0] - out, 0):hit[0] + 2, j, k] = pid


def side_eye(m, sc, pyc, r, parts=('head', 'muzzle'), sx=1.0):
    """The same eye seen from the side: painted 2 voxels deep into the outermost head voxels."""
    m.nosample.append(('side', sc, pyc, r * 1.5 * max(sx, .7), r * 1.45))
    ok = [i for i, x in enumerate(m.info) if x and x[0] in parts]
    head = np.isin(m.part, ok)
    for name, ds, dp, rs, rp, col in (('spatch', .6, .05, .55, .82, (244, 240, 232)), ('seye', 0, 0, .95, 1.08, (36, 26, 40)),
                                      ('sglint', -.3, -.45, 0, 0, (255, 255, 255))):
        mark = np.zeros(m.part.shape, bool)
        rs_, rp_ = max(rs * r, m.V * .55), max(rp * r, m.V * .55)
        for i, s in enumerate(m.S):
            for k, py in enumerate(m.PY):
                if ((s - sc - ds * r * sx) / max(rs_ * sx, m.V * .55)) ** 2 + ((py - pyc - dp * r) / rp_) ** 2 <= 1:
                    hit = np.nonzero(head[i, :, k])[0]
                    if len(hit):
                        mark[i, hit[0], k] = mark[i, hit[-1], k] = True
        m.side_marks.append((mark, np.array(col, np.float32) / 255))


def green_back(m, s_from):
    head = [i for i, x in enumerate(m.info) if x and x[0] == 'head']
    m.add('head', np.isin(m.part, head) & (m.S3 > s_from), 'G', (138, 180, 78))


def close_holes(part):
    """An empty cell with 4+ filled neighbours is a ragged notch: fill it from a neighbour."""
    p = np.pad(part, 1)
    shifted = [np.roll(p, d, a)[1:-1, 1:-1, 1:-1] for a in range(3) for d in (-1, 1)]
    n = sum((x > 0).astype(np.int8) for x in shifted)
    fill = (part == 0) & (n >= 4)
    for x in shifted:
        take = fill & (x > 0) & (part == 0)
        part[take] = x[take]


def fill_outline(m, cfg, msk, rounds=5):
    """Sheet pixels the model does not cover yet (side or front view) are filled from the neighbouring part."""
    def at(px, py):
        return msk[np.clip(py.astype(int), 0, msk.shape[0] - 1), np.clip(px.astype(int), 0, msk.shape[1] - 1)]
    side = at(m.S3, m.P3)
    front = at(cfg['front_c'] + m.W3, m.P3) | at(cfg['front_c'] - m.W3, m.P3) \
        | at(cfg['back_c'] + m.W3, m.P3) | at(cfg['back_c'] - m.W3, m.P3)
    for _ in range(rounds):
        occ = m.part > 0
        lack_side = ~occ.any(axis=1, keepdims=True)                 # this side-view pixel is still empty
        lack_front = ~occ.any(axis=0, keepdims=True)
        want = ~occ & side & front & (lack_side | lack_front)
        for ax in (0, 1, 2):
            for d in (1, -1):
                src = np.roll(m.part, d, ax)
                take = want & (src > 0) & (m.part == 0)
                m.part[take] = src[take]
                m.along[take] = np.roll(m.along, d, ax)[take]
                m.across[take] = np.roll(m.across, d, ax)[take]


def despeck(part, keep_ids):
    """Drop crumbs: voxels hanging on by a single face."""
    for _ in range(2):
        p = np.pad(part > 0, 1).astype(np.int8)
        n = sum(np.roll(p, d, a) for a in range(3) for d in (-1, 1))[1:-1, 1:-1, 1:-1]
        part[(n <= 1) & ~np.isin(part, keep_ids)] = 0


def eyes(m, wc, pyc, r, brow=None):
    """Phoenix eye recipe (owl.eyes): light patch on the outer side, dark eye, one highlight, brow ridge."""
    for sg in (-1, 1):
        m.nosample.append(('front', m.c['front_c'] + sg * wc, pyc, r * 1.6, r * 1.45))
    m.front_disc('patch', wc + r * .6, pyc + r * .05, r * .72, r * .86, (244, 240, 232), out=1)
    m.front_disc('eye', wc, pyc, r * .95, r * 1.08, (36, 26, 40), out=1)
    m.front_disc('glint', wc - r * .28, pyc - r * .45, m.V * .55, m.V * .55, (255, 255, 255), out=1)
    if brow:
        for i in range(6):
            t = i / 5
            m.front_disc('brow', wc - r * 1.1 + t * r * 2.6, pyc - r * 1.1 - t * r * .75, r * .62, r * .5, brow, out=2)


# ── stage data ───────────────────────────────────────────────────────────────────────────────
G, D, C, T, A, B = (138, 180, 78), (72, 132, 70), (228, 212, 150), (186, 152, 90), (240, 182, 52), (176, 134, 72)


def stage3(m):
    def S(zx, zy):                       # side zoom (x3, origin 320,225)
        return (320 + zx / 3, 225 + zy / 3)

    def P(pts):
        return [S(*p) for p in pts]

    def Q(zx, w, py):                    # side-zoom x, lateral px, sheet y
        return (320 + zx / 3, w, py)

    # hind legs
    m.blob('hpaw', P([(722, 915), (750, 898), (852, 898), (862, 958), (708, 958)]), 20, 'GW', G, yc=35, n=5, mirror=True)
    m.blob('hshin', P([(785, 790), (880, 770), (868, 830), (845, 885), (858, 905), (775, 905), (800, 850)]), 16, 'GW', G,
           yc=35, n=4, mirror=True)
    m.blob('haunch', P([(668, 600), (710, 540), (780, 520), (845, 550), (870, 640), (860, 720), (885, 765), (860, 800),
                        (790, 810), (720, 760), (675, 690)]), [(398, 14), (420, 24), (450, 22), (480, 17), (495, 15)],
           'G', G, yc=38, mirror=True)
    # front legs
    m.blob('fpaw', P([(232, 925), (268, 892), (372, 890), (388, 958), (228, 958)]), 22, 'GW', G, yc=36, n=5, mirror=True)
    m.blob('fshin', P([(322, 760), (425, 760), (405, 850), (395, 900), (315, 895)]), 18, 'GW', G, yc=36, n=4, mirror=True)
    m.blob('farm', P([(295, 600), (440, 600), (445, 740), (425, 790), (325, 790), (300, 700)]), 19, 'G', G, yc=36, mirror=True)
    for dw in (-14, 0, 14):
        for zx, py in ((230, 537), ):
            m.tube('claw', [Q(268, 35 + dw, 531), Q(zx, 35 + dw, 540)], [5, 4], 'W', C, mirror=True)
        m.tube('hclaw', [Q(745, 35 + dw, 532), Q(712, 35 + dw, 540)], [5, 4], 'W', C, mirror=True)
    # torso
    m.blob('torso', P([(330, 500), (430, 468), (560, 458), (760, 462), (835, 500), (875, 570), (868, 690), (800, 715),
                       (690, 718), (600, 735), (500, 772), (400, 778), (300, 765), (240, 700), (235, 610), (270, 540)]),
           [(400, 30), (430, 44), (480, 46), (540, 42), (580, 46), (620, 40), (640, 26)], 'GW', G, along='s', n=2.6)
    # cream bib
    m.blob('bib', P([(215, 600), (330, 560), (352, 700), (350, 775), (300, 775), (245, 740), (205, 690)]),
           [(410, 38), (434, 38), (455, 30), (472, 16), (488, 4)], 'W', C, n=2.2)
    m.blob('neck', P([(235, 620), (255, 450), (330, 340), (420, 345), (480, 450), (470, 600), (420, 660), (300, 690)]),
           [(330, 26), (360, 38), (420, 40), (455, 30)], 'GW', G)

    # spine ridge + its leaves
    for tx, ty, bx, by in ((575, 372, 505, 462), (678, 378, 585, 462), (782, 394, 690, 468), (865, 438, 770, 478),
                           (940, 505, 850, 540), (985, 568, 900, 590), (1030, 628, 945, 650), (1068, 678, 990, 700),
                           (1108, 718, 1040, 735)):
        m.leaf('crest', Q(bx, 0, 225 + by / 3), Q(tx, 0, 225 + ty / 3), 11, 11, 'G', D, normal=(0, 1, 0), peak=.3)

    # tail + fan
    tail = [(830, 575), (905, 625), (975, 695), (1040, 745), (1100, 765), (1160, 760)]
    m.tube('tail', [Q(x, 0, 225 + y / 3) for x, y in tail], [19, 17, 15, 13, 10, 9], 'GW', G)
    for (tx, ty, w, wd) in ((1412, 678, 0, 12), (1385, 780, 0, 10), (1340, 805, 30, 11), (1318, 862, 34, 12),
                            (1190, 882, 46, 11), (1262, 706, 14, 9)):
        m.leaf('fan', Q(1125, 0, 478), Q(tx, w, 225 + ty / 3), wd, 9, 'G', (108, 168, 76), normal=(0, .15, -1),
               mirror=w > 0, peak=.5)
    m.leaf('fanmid', Q(1140, 0, 476), Q(1215, 0, 512), 13, 24, 'G', (108, 168, 76), normal=(1, 0, 0), peak=.45)

    # gold shin fins
    for bz, tz, w in (((395, 870), (502, 728), 58), ((390, 885), (492, 800), 62), ((388, 892), (455, 862), 60)):
        m.leaf('ffin', Q(bz[0], w - 8, 225 + bz[1] / 3), Q(tz[0], w + 6, 225 + tz[1] / 3), 8, 9, 'W', A,
               normal=(0, 1, 0), mirror=True)
    for bz, tz, w in (((855, 872), (940, 728), 56), ((850, 890), (940, 802), 60), ((848, 895), (905, 862), 57)):
        m.leaf('hfin', Q(bz[0], w - 8, 225 + bz[1] / 3), Q(tz[0], w + 6, 225 + tz[1] / 3), 8, 9, 'W', A,
               normal=(0, 1, 0), mirror=True)

    # shoulder leaf cloak
    cloak = (((440, 30, 385), (318, 58, 432)), ((450, 34, 385), (372, 74, 442)), ((465, 36, 383), (455, 68, 448)),
             ((475, 34, 380), (535, 64, 442)), ((480, 30, 376), (610, 54, 428)), ((475, 24, 372), (640, 40, 398)),
             ((420, 28, 392), (330, 50, 456)))
    for i, (b, t) in enumerate(cloak):
        m.leaf('cloak%d' % i, Q(*b), Q(*t), 13, 10, 'G', D, normal=(.15, 1, -.55), mirror=True, peak=.5)

    # mane: core + swept-back petal ring + back rosette
    m.blob('manecore', P([(290, 380), (380, 320), (450, 330), (500, 420), (505, 520), (450, 590), (330, 600), (270, 520)]),
           [(330, 26), (355, 46), (390, 44), (420, 28)], 'W', (214, 142, 40))
    ring = (  # (base), (tip), half width
        ((340, 0, 320), (400, 0, 260), 20),
        ((340, 22, 325), (445, 40, 272), 17),
        ((330, 36, 340), (460, 89, 300), 27),
        ((320, 44, 356), (480, 102, 355), 23),
        ((320, 36, 372), (470, 90, 402), 24),
        ((290, 24, 385), (420, 54, 430), 20),
    )
    for i, (bs, tp, wd) in enumerate(ring):
        m.leaf('ring%d' % i, Q(*bs), Q(*tp), wd, 15, 'W', A, mirror=bs[1] > 0 or tp[1] > 0, peak=.45)
    for i, (bs, tp, wd) in enumerate((
            ((260, 26, 380), (170, 46, 432), 19),            # lower front petals
            ((240, 0, 388), (185, 0, 448), 21),
            ((280, 30, 372), (150, 40, 424), 14))):
        m.leaf('bibpetal%d' % i, Q(*bs), Q(*tp), wd, 13, 'W', (246, 196, 66), mirror=bs[1] > 0, peak=.45)
    for i, (w, py, s) in enumerate((
            (0, 292, 385), (26, 305, 400), (0, 316, 440), (20, 342, 475), (0, 352, 495), (36, 326, 430),
            (46, 350, 445), (22, 368, 480), (44, 372, 440), (0, 335, 465), (60, 320, 385), (64, 376, 400))):
        dw, dp = w * .45, (py - 345) * .45 + 345
        m.leaf('rose%d' % i, Q(310, dw, dp), Q(s, w, py), 14, 13, 'W', (232, 164, 46), normal=(-.6, 0, -.8),
               mirror=w > 0, peak=.55)
    for i, (tx, ty, w) in enumerate(((517, 385, 22), (500, 300, 40), (470, 232, 30), (505, 450, 30), (420, 180, 14))):
        m.leaf('sweep%d' % i, Q(310, w * .7, 345), Q(tx, w, 225 + ty / 3), 14, 13, 'W', A, normal=(0, 1, 0),
               mirror=True)
    for i, (bs, tp, wd) in enumerate((                       # gold petals in front of the antlers
            ((190, 26, 332), (112, 46, 300), 13),
            ((200, 34, 310), (205, 52, 270), 8))):
        m.leaf('brim%d' % i, Q(*bs), Q(*tp), wd, 18, 'W', (246, 190, 60), mirror=True)

    # head
    m.blob('head', P([(95, 420), (150, 345), (215, 318), (300, 335), (330, 420), (300, 500), (230, 520), (150, 500),
                      (100, 465)]),
           [(318, 20), (330, 36), (345, 45), (362, 44), (378, 34), (398, 22)], 'GW', G, n=3.2)
    m.blob('muzzle', P([(40, 408), (75, 385), (150, 395), (200, 420), (200, 470), (60, 465)]),
           [(352, 15), (364, 22), (380, 22)], 'GW', G, n=3)
    m.blob('jaw', P([(55, 440), (100, 425), (200, 455), (200, 505), (115, 515), (70, 490)]),
           [(368, 18), (382, 24), (398, 14)], 'W', C, n=3)
    for i, (b, t) in enumerate((((200, 36, 350), (345, 60, 346)), ((200, 38, 364), (330, 57, 366)),
                                ((200, 30, 376), (300, 46, 383)))):
        m.leaf('cheek%d' % i, Q(*b), Q(*t), 7, 10, 'W', C, normal=(-1, 0, 0), mirror=True, peak=.4)
    m.leaf('forehead', Q(175, 0, 341), Q(165, 0, 302), 12, 12, 'W', A, peak=.42)

    # ears
    m.leaf('ear', Q(235, 34, 346), Q(305, 66, 301), 14, 12, 'G', G, normal=(-1, .2, -.3), mirror=True, peak=.35)
    m.leaf('topleaf', Q(345, 54, 292), Q(428, 87, 261), 9, 9, 'G', D, normal=(-1, 0, 0), mirror=True, peak=.5)

    # antlers
    main = [Q(215, 16, 325), Q(250, 27, 308), Q(305, 39, 292), Q(338, 50, 275), Q(345, 57, 259), Q(342, 55, 242)]
    m.tube('antler', main, [10, 9, 8.5, 7, 6, 4.5], 'W', B, mirror=True)
    m.tube('tine1', [Q(250, 28, 308), Q(262, 36, 285), Q(255, 36, 262)], [7, 6, 4], 'W', B, mirror=True)
    m.tube('tine2', [Q(195, 18, 318), Q(200, 28, 298), Q(202, 34, 270)], [6.5, 5, 4], 'W', (214, 160, 66), mirror=True)

    side_eye(m, 367, 346.5, 8.5)
    eyes(m, 22.5, 346.5, 8.5)


def stage2_young(m):                     # user's Stufe 2 (kirin_s2.jpg)
    def Q(zx, w, py):
        return (350 + zx / 4, w, py)

    def P(pts):
        return [(350 + x / 4, 250 + y / 4) for x, y in pts]

    m.blob('hpaw', P([(722, 945), (755, 922), (850, 922), (855, 984), (722, 984)]), 14, 'GW', G, yc=27, n=5, mirror=True)
    m.blob('hshin', P([(775, 830), (885, 815), (870, 890), (850, 930), (770, 930), (800, 870)]), 12, 'GW', G,
           yc=27, n=4, mirror=True)
    m.blob('haunch', P([(680, 620), (720, 545), (800, 515), (855, 565), (870, 670), (850, 760), (890, 815), (875, 850),
                        (790, 850), (720, 800), (690, 710)]), 14, 'G', G, yc=27, mirror=True)
    m.blob('fpaw', P([(270, 945), (300, 918), (400, 918), (408, 984), (270, 984)]), 14.5, 'GW', G, yc=25, n=5, mirror=True)
    m.blob('fshin', P([(340, 810), (445, 810), (425, 870), (405, 925), (325, 920)]), 12.5, 'GW', G, yc=24, n=4, mirror=True)
    m.blob('farm', P([(325, 650), (465, 650), (465, 790), (440, 835), (345, 835), (330, 740)]), 14, 'G', G, yc=27,
           mirror=True)
    for dw in (-9, 0, 9):
        m.tube('claw', [Q(300, 25 + dw, 485), Q(276, 25 + dw, 492)], [4, 3], 'W', C, mirror=True)
        m.tube('hclaw', [Q(750, 27 + dw, 485), Q(728, 27 + dw, 492)], [4, 3], 'W', C, mirror=True)
    m.blob('torso', P([(360, 580), (440, 520), (560, 505), (760, 505), (835, 530), (875, 600), (865, 700), (780, 740),
                       (660, 750), (560, 795), (440, 800), (340, 760), (310, 660)]),
           [(430, 28), (470, 33), (515, 30), (555, 34), (570, 22)], 'GW', G, along='s', n=2.6)
    m.blob('bib', P([(250, 640), (340, 590), (350, 700), (345, 788), (285, 752), (252, 700)]),
           [(410, 26), (430, 27), (445, 18), (458, 6)], 'W', C, n=2.2)
    m.blob('neck', P([(250, 620), (290, 480), (420, 480), (465, 560), (420, 650), (320, 690)]), 22, 'GW', G)

    for tx, ty in ((675, 420), (782, 445), (866, 490), (922, 550), (975, 620), (1012, 682)):
        s, py = 350 + tx / 4, 250 + ty / 4
        m.leaf('crest', (s - 20, 0, py + 24), (s + 1, 0, py - 2), 10, 10, 'G', D, normal=(0, 1, 0), peak=.3)
    m.tube('tail', [(565, 0, 410), (580, 0, 427), (597, 0, 440), (615, 0, 447), (640, 0, 450)], [13, 11, 9, 7.5, 7],
           'GW', G)
    for tp, wd in (((678, 0, 431), 8), ((679, 8, 456), 8), ((658, 28, 477), 7), ((652, 0, 480), 8)):
        m.leaf('fan', (632, 0, 449), tp, wd, 8, 'G', (108, 168, 76), normal=(0, .15, -1), mirror=tp[1] > 0, peak=.5)
    for tp in ((481, 32, 446), (478, 36, 463)):
        m.leaf('legleaf', (452, 28, 468), tp, 7, 8, 'G', D, normal=(0, 1, 0), mirror=True)

    for i, (bs, tp) in enumerate((((455, 22, 384), (433, 54, 432)), ((460, 24, 384), (448, 59, 423)),
                                  ((465, 26, 383), (466, 54, 431)), ((470, 24, 381), (484, 50, 422)),
                                  ((474, 22, 379), (503, 42, 413)), ((470, 18, 376), (505, 30, 394)))):
        m.leaf('cloak%d' % i, bs, tp, 9, 8, 'G', D, normal=(.15, 1, -.55), mirror=True, peak=.5)

    for i, (bs, tp, wd) in enumerate((((430, 0, 390), (399, 0, 424), 15), ((432, 18, 388), (404, 43, 412), 14),
                                      ((445, 26, 383), (430, 70, 389), 12), ((452, 26, 374), (452, 63, 367), 11),
                                      ((456, 20, 374), (486, 44, 361), 13), ((455, 0, 370), (494, 0, 351), 13))):
        m.leaf('collar%d' % i, bs, tp, wd, 12, 'W', A, mirror=tp[1] > 0, peak=.5)

    m.blob('head', P([(125, 430), (130, 330), (180, 268), (260, 240), (350, 250), (420, 310), (445, 420), (420, 505),
                      (330, 545), (180, 545), (115, 500)]),
           [(308, 18), (318, 30), (335, 37), (355, 39), (372, 35), (386, 22)], 'GW', G, n=3.0)
    m.blob('muzzle', P([(80, 440), (135, 420), (200, 440), (205, 525), (120, 522), (88, 490)]), 14, 'GW', G)
    for i, (py, w) in enumerate(((349, 55), (359, 57), (370, 47))):
        m.leaf('cheek%d' % i, (412, 33, py + 2), (431, w, py), 6, 9, 'W', C, normal=(-1, 0, 0), mirror=True)
    m.leaf('forehead', (399, 0, 332), (408, 0, 288), 9, 10, 'G', D, peak=.4)
    for bs, tp in (((428, 0, 312), (462, 0, 287)), ((440, 0, 325), (468, 0, 309)), ((444, 0, 340), (478, 0, 331)),
                   ((444, 0, 355), (474, 0, 350))):
        m.leaf('headcrest', bs, tp, 7, 9, 'G', D, normal=(0, 1, 0), peak=.3)
    m.leaf('ear', (432, 33, 338), (444, 59, 304), 13, 12, 'G', G, normal=(-1, 0, -.2), mirror=True, peak=.35)
    m.leaf('topleaf', (432, 30, 312), (461, 63, 286), 8, 10, 'G', D, normal=(-1, 0, 0), mirror=True, peak=.5)
    m.tube('antler', [(406, 20, 322), (414, 28, 309), (426, 36, 297), (439, 40, 283), (447, 41, 269)],
           [7, 6.5, 5.5, 4.5, 3.5], 'W', B, mirror=True)
    m.tube('tine', [(416, 30, 306), (421, 27, 296), (422, 26, 284)], [4.5, 3.8, 3], 'W', B, mirror=True)
    green_back(m, 428)
    side_eye(m, 394, 348.5, 8.5, sx=.8)
    eyes(m, 21.8, 348, 8.0)


def stage1_baby(m):                      # user's Stufe 1 (kirin_s1.jpg)
    def P(pts):
        return [(340 + x / 4, 220 + y / 4) for x, y in pts]

    m.blob('hpaw', P([(795, 1222), (832, 1198), (962, 1198), (962, 1263), (795, 1263)]), 19, 'GW', G, yc=38, n=5,
           mirror=True)
    m.blob('hleg', P([(835, 1100), (1005, 1090), (992, 1205), (848, 1205)]), 18, 'GW', G, yc=38, mirror=True)
    m.blob('haunch', P([(772, 960), (825, 905), (940, 900), (1002, 965), (1000, 1080), (940, 1150), (840, 1150),
                        (775, 1080)]), [(442, 14), (455, 22), (475, 24), (495, 20), (507, 12)], 'G', G, yc=42, mirror=True)
    m.blob('fpaw', P([(345, 1220), (380, 1195), (512, 1198), (515, 1263), (342, 1263)]), 20, 'GW', G, yc=38, n=5,
           mirror=True)
    m.blob('fleg', P([(405, 1080), (550, 1080), (540, 1205), (402, 1205)]), 18, 'GW', G, yc=37, mirror=True)
    m.blob('fthigh', P([(412, 1000), (460, 950), (550, 955), (595, 1010), (590, 1095), (540, 1125), (440, 1120),
                        (412, 1060)]), 16, 'G', G, yc=46, mirror=True)
    m.blob('torso', P([(320, 850), (440, 780), (600, 720), (700, 708), (890, 708), (995, 775), (1052, 880),
                       (1055, 1025), (965, 1100), (800, 1140), (590, 1145), (420, 1100), (300, 990)]),
           [(415, 40), (450, 52), (500, 48), (560, 60), (590, 47), (605, 28)], 'GW', G, along='s', n=2.6)
    m.blob('bib', P([(288, 900), (400, 850), (410, 1112), (355, 1085), (295, 1000)]),
           [(432, 38), (460, 43), (482, 38), (498, 24), (510, 8)], 'W', C, n=2.2)

    m.tube('tail', [(596, 0, 444), (614, 0, 437), (628, 0, 428)], [12, 10, 9], 'GW', G)
    for tp, wd in (((667, 0, 365), 11), ((627, 0, 379), 9), ((677, 0, 408), 10), ((647, 33, 419), 10)):
        m.leaf('tailleaf', (629, 0, 427), tp, wd, 11, 'G', (108, 168, 76),
               normal=(0, 1, 0) if tp[1] == 0 else (-1, 0, -.4), mirror=tp[1] > 0, peak=.55)

    for i, (bs, tp, wd) in enumerate((((446, 0, 430), (382, 0, 463), 24), ((450, 30, 426), (390, 68, 453), 22),
                                      ((462, 52, 412), (452, 108, 411), 18), ((480, 42, 402), (500, 92, 397), 17),
                                      ((492, 28, 400), (533, 62, 383), 20), ((492, 0, 397), (552, 0, 368), 20))):
        m.leaf('collar%d' % i, bs, tp, wd, 16, 'W', A, mirror=tp[1] > 0, peak=.55)

    m.blob('head', P([(128, 600), (135, 420), (165, 335), (240, 265), (335, 235), (500, 232), (610, 300), (702, 400),
                      (706, 600), (645, 668), (500, 772), (300, 802), (180, 778), (125, 690)]),
           [(280, 30), (290, 52), (305, 67), (320, 76), (340, 84), (375, 84), (392, 74), (405, 60), (420, 34)],
           'GW', G, n=2.6)
    m.blob('muzzle', P([(80, 640), (90, 590), (140, 575), (170, 600), (170, 700), (95, 695)]), 18, 'GW', G)
    m.leaf('ear', (450, 60, 322), (452, 97, 270), 27, 16, 'G', G, normal=(-1, 0, 0), mirror=True, peak=.25)
    m.tube('stem', [(443, 0, 287), (443, 0, 265), (449, 0, 256)], [5, 4.5, 4], 'G', (90, 156, 66))
    m.leaf('sprout', (443, 2, 264), (470, 45, 238), 11, 10, 'G', (108, 176, 72), normal=(-1, 0, -.35), mirror=True,
           peak=.6)
    green_back(m, 432)
    side_eye(m, 389, 356, 15.0, sx=.55)
    eyes(m, 39, 357, 14.5)


STAGES = {
    0: dict(sheet='kirin_s1.jpg', ground=535.5, top=230, halfw=115, V=3.0, build=stage1_baby, face=(226, 214, 148),
            front_c=170.0, back_c=840.0, top_c=1167.5, top_nose=552, top_k=.875, top_dir=1, side_nose=360,
            views=dict(front=(50, 220, 240, 330), side=(340, 220, 350, 330), back=(720, 220, 240, 330),
                       top=(1040, 180, 260, 390))),
    1: dict(sheet='kirin_s2.jpg', ground=495.5, top=260, halfw=80, V=3.0, build=stage2_young, face=(214, 208, 140),
            front_c=168.5, back_c=840.0, top_c=1175.5, top_nose=227, top_k=.895, top_dir=-1, side_nose=370,
            views=dict(front=(80, 250, 180, 260), side=(350, 250, 340, 260), back=(750, 250, 180, 260),
                       top=(1085, 210, 175, 380))),
    2: dict(sheet='kirin_s3.jpg', ground=543.5, face=(150, 180, 84), top=232, halfw=108, V=3.0, build=stage3,
            front_c=174.5, back_c=914.5, top_c=1170.0, top_nose=601, top_k=458 / 466, top_dir=1, side_nose=333,
            views=dict(front=(60, 225, 230, 330), side=(320, 225, 480, 325), back=(800, 225, 230, 330),
                       top=(1060, 125, 225, 485))),
}


# ── paint ────────────────────────────────────────────────────────────────────────────────────
DIRS = {'front': (0, -1), 'back': (0, 1), 'yp': (1, 1), 'yn': (1, -1), 'top': (2, 1), 'bot': (2, -1)}


# ── paint: designed colours per part (not copied pixels) ─────────────────────────────────────
TONE = {k: np.array(v, np.float32) / 255 for k, v in dict(
    green=(134, 170, 74), green_l=(155, 188, 86), green_d=(96, 134, 54), line=(66, 108, 48),
    leaf=(92, 150, 78), leaf_l=(128, 182, 94), leaf_d=(56, 108, 62),
    cream=(236, 222, 154), cream_d=(196, 170, 104),
    gold_l=(248, 214, 102), gold=(234, 176, 56), orange=(206, 128, 38), rust=(158, 84, 28),
    tan=(204, 166, 94), tan_d=(152, 114, 62), nose=(62, 96, 44), pink=(240, 180, 150)).items()}

FEATURES = {          # sheet px. side polygons = (s, py), front polygons = (w, py) for one half (mirrored)
    0: dict(mask=[(-1, 333), (10, 322), (22, 317), (38, 320), (47, 335), (49, 375), (40, 396), (20, 409), (-1, 413)],
            side_mask=[(340, 318), (398, 318), (408, 345), (408, 408), (340, 412)],
            nose=(11, 369, 378), mouth=(388, 22, 377), blush=None, side_blush=None,
            belly=[(400, 492), (500, 496), (560, 492), (620, 484)], bands=(), hbands=(), swoosh=(), toes=(524, 7)),
    1: dict(mask=[(-1, 351), (7, 345), (9, 334), (19, 328), (31, 333), (39, 346), (40, 366), (35, 379), (20, 384),
                  (-1, 385)],
            side_mask=[(340, 328), (398, 326), (409, 346), (411, 382), (340, 388)],
            nose=(8, 358, 365), mouth=(374, 14, 366), blush=None, side_blush=None,
            belly=[(400, 434), (500, 440), (540, 428), (590, 418)], bands=((452, 457), (474, 479)),
            hbands=((456, 462), (475, 480)),
            swoosh=([(541, 401), (532, 426), (533, 443)], [(557, 411), (536, 430)]), toes=(486, 5)),
    2: dict(mask=None, side_mask=None, nose=(10, 355, 367), mouth=(380, 15, 367), blush=None, side_blush=None,
            belly=[(400, 462), (500, 466), (560, 452), (620, 440), (660, 436)], bands=((481, 487), (513, 519)),
            hbands=((487, 494), (513, 519)),
            swoosh=([(570, 410), (575, 438), (562, 458)], [(599, 420), (574, 453)]), toes=(531, 6)),
}


def near_line(s, py, pts, width):
    hit = np.zeros(s.shape, bool)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        vx, vy = x2 - x1, y2 - y1
        u = np.clip(((s - x1) * vx + (py - y1) * vy) / (vx * vx + vy * vy), 0, 1)
        hit |= np.hypot(s - x1 - u * vx, py - y1 - u * vy) <= width
    return hit


def sheet_faces(m, cfg, sheet, cells, col, flat, names, index):
    """Per face direction: the sheet's colour (snapped to the sheet's own tones) wherever that view sees the face."""
    I, J, K = cells
    occ = m.part > 0
    msk, _ = mask_of(sheet)
    core = msk.copy()
    for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        core &= np.roll(msk, (a, b), (0, 1))
    sheet = sheet[..., :3]
    r_, g_, b_ = sheet[..., 0], sheet[..., 1], sheet[..., 2]
    rouge = (r_ - g_ > .072) & (b_ > .47) & (r_ > .72) & (b_ > g_ - .2)

    data = sheet[core & ~rouge]
    rng = np.random.default_rng(1)
    data = data[rng.choice(len(data), min(len(data), 16000), replace=False)]
    cen = data[rng.choice(len(data), 48, replace=False)].copy()
    for _ in range(16):
        lab = ((data[:, None] - cen[None]) ** 2).sum(-1).argmin(1)
        for i in range(len(cen)):
            if (lab == i).any():
                cen[i] = data[lab == i].mean(0)

    good = core & ~rouge
    fillable = msk | rouge
    for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        fillable |= np.roll(msk, (a, b), (0, 1))
    sheet = sheet.copy()
    for _ in range(18):
        for a, b in ((1, 0), (0, 1), (0, -1), (-1, 0)):
            take = fillable & ~good & np.roll(good, (a, b), (0, 1))
            sheet[take] = np.roll(sheet, (a, b), (0, 1))[take]
            good |= take

    def first(axis, sign):
        o = occ if sign < 0 else np.flip(occ, axis)
        idx = np.argmax(o, axis=axis)
        return idx if sign < 0 else occ.shape[axis] - 1 - idx

    s, w, py = m.S[I], m.W[J], m.PY[K]
    views = {
        'front': (first(0, -1)[J, K] == I, cfg['front_c'] + w, py),
        'back': (first(0, 1)[J, K] == I, cfg['back_c'] - w, py),
        'yp': (first(1, 1)[I, K] == J, s, py),
        'yn': (first(1, -1)[I, K] == J, s, py),
        'top': (first(2, 1)[I, J] == K, cfg['top_c'] + w,
                cfg['top_nose'] - cfg['top_dir'] * (s - cfg['side_nose']) / cfg['top_k']),
    }
    cls = np.array([''] + [x[1] for x in m.info[1:]])[m.part[I, J, K]].astype(str)
    allow_g, allow_w = np.char.find(cls, 'G') >= 0, np.char.find(cls, 'W') >= 0
    out, got = {d: col.copy() for d in DIRS}, {}
    for d, (seen, px, qy) in views.items():
        px = np.clip(px.astype(int), 1, sheet.shape[1] - 2)
        qy = np.clip(qy.astype(int), 1, sheet.shape[0] - 2)
        c = np.median(np.stack([sheet[qy + a, px + b, :3] for a in (-1, 0, 1) for b in (-1, 0, 1)]), axis=0)
        ok = seen & good[qy, px] & ~flat \
            & ((allow_g & (c[:, 1] >= c[:, 0] - .03)) | (allow_w & (c[:, 0] > c[:, 1] + .005)))
        for nv, ex, ey, rx, ry in m.nosample:
            if nv == ('side' if d in ('yp', 'yn') else d):
                ok &= ((px - ex) / (rx * .72)) ** 2 + ((qy - ey) / (ry * .72)) ** 2 > 1
        snap = cen[((c[:, None] - cen[None]) ** 2).sum(-1).argmin(1)]
        out[d][ok] = snap[ok]
        got[d] = ok

    # a face no view sees directly borrows from another face of the same cube
    for d in DIRS:
        need = ~got.get(d, np.zeros(len(I), bool)) & ~flat
        for other in ('yp', 'yn', 'front', 'top', 'back'):
            take = need & got[other]
            out[d][take] = out[other][take]
            need &= ~take

    # single odd dots: a face unlike all its neighbours in the plane takes their most common colour
    for d, (ax, _) in DIRS.items():
        u, v = [a for a in (0, 1, 2) if a != ax]
        nbs = []
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if a or b:
                    p = [I.copy(), J.copy(), K.copy()]
                    p[u] = np.clip(p[u] + a, 0, occ.shape[u] - 1)
                    p[v] = np.clip(p[v] + b, 0, occ.shape[v] - 1)
                    n = index[p[0], p[1], p[2]]
                    nbs.append(np.where(n >= 0, n, np.arange(len(I))))
        nbs = np.stack(nbs, axis=1)
        keys, lab = np.unique(np.round(out[d] * 255).astype(np.int32), axis=0, return_inverse=True)
        L = lab.ravel()[nbs]
        lone = ~(L == lab.ravel()[:, None]).any(1) & ~flat
        votes = np.stack([(L == L[:, i:i + 1]).sum(1) for i in range(8)], axis=1)
        lone &= votes.max(1) >= 3
        win = nbs[np.arange(len(I)), votes.argmax(1)]
        fixed = out[d].copy()
        fixed[lone] = out[d][win[lone]]
        out[d] = fixed
    return out, got


def one_colour_per_cube(m, cells, index, faces, got, normal, col, flat):
    """3/4 views: every cube takes ONE colour, from the view it mostly faces, then the majority of its neighbours."""
    I, J, K = cells
    n = len(I)
    ax, ay = np.abs(normal[:, 0]), np.abs(normal[:, 1])
    first = np.where((ax > ay) & (normal[:, 0] < 0), 'front', np.where((ax > ay), 'back', np.where(normal[:, 1] > 0, 'yp', 'yn')))
    cube = col.copy()
    done = flat.copy()
    for d in ('front', 'back', 'yp', 'yn'):
        take = (first == d) & got[d] & ~done
        cube[take] = faces[d][take]
        done |= take
    for d in ('yp', 'yn', 'front', 'back', 'top'):
        take = got[d] & ~done
        cube[take] = faces[d][take]
        done |= take
    pid = m.part[I, J, K]
    pad = np.pad(index, 2, constant_values=-1)
    offs = [(a, b, c) for a in range(-2, 3) for b in range(-2, 3) for c in range(-2, 3)]
    out = cube.copy()
    for lo in range(0, n, 20000):                      # median over the nearby cubes of the SAME part
        sl = slice(lo, lo + 20000)
        nbs = np.stack([pad[I[sl] + 2 + a, J[sl] + 2 + b, K[sl] + 2 + c] for a, b, c in offs], axis=1)
        same = (nbs >= 0) & (pid[nbs] == pid[sl][:, None])
        vals = np.where(same[..., None], cube[nbs], np.nan)
        out[sl] = np.nanmedian(vals, axis=1)
    out[flat] = col[flat]
    return out.astype(np.float32)


LIT = dict(front=1.0, back=.92, yp=.86, yn=.86, top=1.1, bot=.72)


def rouge_fix(pic, core, msk):
    """Blush pixels take the colour of the clean pixels around them."""
    r, g, b = pic[..., 0], pic[..., 1], pic[..., 2]
    rouge = (r - g > .072) & (b > .42) & (r > .68) & (b > g - .2)
    good = core & ~rouge
    for _ in range(18):
        for a, c in ((1, 0), (0, 1), (0, -1), (-1, 0)):
            take = msk & ~good & np.roll(good, (a, c), (0, 1))
            pic[take] = np.roll(pic, (a, c), (0, 1))[take]
            good |= take
    return pic, good


USE_34_COLOURS = False   # tried in v16: muddier than the sheet colours while the 3D shapes still differ


def from_34(m, cfg, stage, cells, index, cube, flat):
    path = os.path.join(REF, 'kirin_s%d_34.jpg' % (stage + 1))
    if not os.path.exists(path):
        return cube, []
    I, J, K = cells
    s, w, py = m.S[I], m.W[J], m.PY[K]
    skip = flat.copy()                                  # the pictures' own eyes must not bleed into the face
    for view, ex, ey, rx, ry in m.nosample:
        if view == 'front':
            skip |= (s < cfg['side_nose'] + 90) & (((cfg['front_c'] + w - ex) / rx) ** 2 + ((py - ey) / ry) ** 2 < 1)
    col, have, cams = kirin_34.sample(m, cells, load_rgb(path), mask_of, LIT, skip, rouge_fix)
    if not USE_34_COLOURS:
        return cube, cams                               # cameras still drive the side-by-side comparison
    have &= ~flat
    cube = cube.copy()
    cube[have] = col[have]
    # light speckle filter: median with the direct neighbours of the same part
    pid = m.part[I, J, K]
    pad = np.pad(index, 1, constant_values=-1)
    offs = [(0, 0, 0)] + [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if a or b or c]
    out = cube.copy()
    for lo in range(0, len(I), 40000):
        sl = slice(lo, lo + 40000)
        nbs = np.stack([pad[I[sl] + 1 + a, J[sl] + 1 + b, K[sl] + 1 + c] for a, b, c in offs], axis=1)
        same = (nbs >= 0) & (pid[nbs] == pid[sl][:, None])
        out[sl] = np.nanmedian(np.where(same[..., None], cube[nbs], np.nan), axis=1)
    out[flat] = cube[flat]
    return out.astype(np.float32), cams


def paint(m, cfg, stage, sheet):
    ft = FEATURES[stage]
    occ = m.part > 0
    I, J, K = np.nonzero(occ)
    pid = m.part[I, J, K]
    names = np.array([''] + [x[0] for x in m.info[1:]])[pid]
    default = np.stack([x[2] if x else np.zeros(3) for x in m.info])[pid]
    flat = np.array([False] + [x[3] for x in m.info[1:]])[pid]
    s, w, py = m.S[I], m.W[J], m.PY[K]
    aw = np.abs(w)
    t_at, across = m.along[I, J, K], m.across[I, J, K]

    soft = np.pad(occ.astype(np.float32), 3)
    for _ in range(2):
        for ax in range(3):
            soft = (soft + np.roll(soft, 1, ax) + np.roll(soft, -1, ax)) / 3
    grad = np.stack([-(np.roll(soft, -1, ax) - np.roll(soft, 1, ax))[I + 3, J + 3, K + 3] for ax in range(3)], axis=1)
    grad /= np.maximum(np.linalg.norm(grad, axis=1, keepdims=True), 1e-6)
    crowd = soft[I + 3, J + 3, K + 3]
    wide = np.pad(occ.astype(np.float32), 8)
    for _ in range(14):
        for ax in range(3):
            wide = (wide + np.roll(wide, 1, ax) + np.roll(wide, -1, ax)) / 3
    smooth = np.stack([-(np.roll(wide, -1, ax) - np.roll(wide, 1, ax))[I + 8, J + 8, K + 8] for ax in range(3)], axis=1)
    smooth /= np.maximum(np.linalg.norm(smooth, axis=1, keepdims=True), 1e-6)
    fwd, back, side, up = -grad[:, 0] > .4, grad[:, 0] > .45, np.abs(grad[:, 1]) > .5, grad[:, 2] > .5

    col = np.zeros((len(I), 3), np.float32) + TONE['green']

    def put(mask, tone):
        col[mask] = TONE[tone]

    def kind(*prefix):
        r = np.zeros(len(I), bool)
        for p in prefix:
            r |= np.char.startswith(names.astype(str), p)
        return r

    # ── body ──
    belly_y = np.interp(s, *zip(*ft['belly']))
    torso = kind('torso', 'neck')
    put(torso & (py > belly_y), 'cream')
    put(torso & (py > belly_y + 9), 'cream_d')
    spine = torso & up & (aw < 7) & (s > (0, 490, 505)[stage]) & (stage > 0)
    put(spine, 'leaf_d')
    put(spine & ((s % 24) < 9), 'leaf_l')
    put(torso & up & (aw >= 7) & (aw < 26), 'green_l')
    put(torso & (py <= belly_y) & side & (near_line(s, py, [(470, 392), (505, 430), (500, 470)], 2.4)), 'green_d')
    put(kind('manecore'), 'orange')

    tail = kind('tail') & (t_at < 0)
    if tail.any():
        mid = np.zeros(len(I))
        for i_ in np.unique(I[tail]):
            sel = tail & (I == i_)
            mid[sel] = (py[sel].min() + py[sel].max()) / 2
        put(tail & (py > mid + 3), 'cream')
        put(tail & (py > mid + 8), 'cream_d')
        put(tail & ((s % 26) < 4), 'green_d')                                  # segment rings
        put(tail & (py <= mid - 4) & ((s % 26) >= 4), 'green_l')

    legs_f, legs_h = kind('farm', 'fshin', 'fpaw', 'fleg', 'fthigh'), kind('hshin', 'hpaw', 'hleg', 'haunch')
    for legs, bands in ((legs_f, ft['bands']), (legs_h, ft['hbands'])):
        for a, b in bands:
            put(legs & (py >= a) & (py < b), 'cream')
            put(legs & (py >= b) & (py < b + 3), 'green_d')
    put((legs_f | legs_h) & side & (np.abs(grad[:, 2]) < .5) & (crowd < .5), 'green_l')
    put(kind('haunch', 'fthigh') & side & (crowd < .48), 'green_l')
    for line in ft['swoosh']:
        put(kind('haunch') & side & near_line(s, py, line, 3.2), 'leaf_d')
    ty, step = ft['toes']
    paws = kind('fpaw', 'hpaw') & (py > ty) & fwd
    put(paws, 'cream')
    put(paws & ((aw % step) < 2), 'cream_d')
    put(kind('claw', 'hclaw'), 'cream')

    # ── head ──
    head = kind('head', 'muzzle')
    jaw = kind('jaw')
    put(jaw, 'cream')
    put(jaw & (py > 388), 'cream_d')
    put(kind('head') & up, 'green_l')
    if ft['mask']:
        mask = m.poly(ft['mask'], aw, py) & head & (grad[:, 0] < .1) & (s < ft['side_mask'][1][0] + 14)
        mask |= head & side & m.poly(ft['side_mask'], s, py)
        put(mask, 'cream')
        put(mask & (py > ft['mouth'][0] + 9), 'cream_d')
    else:                                                                       # stage 3: cream muzzle only
        muzzle = kind('muzzle') & (py > 367)
        put(muzzle, 'cream')
        put(kind('head') & side & (py > 372) & (s < 400), 'cream')
    front = head & (grad[:, 0] < -.2) & (s < m.S[I[head]].min() + 30 if head.any() else False)
    nw, n0, n1 = ft['nose']
    put((head | jaw) & front & (py >= n0) & (py < n1) & (aw < nw * (1 - .5 * (py - n0) / (n1 - n0))), 'nose')
    my, mw, stem = ft['mouth']
    lips = (head | jaw) & (grad[:, 0] < -.2)
    put(lips & (np.abs(py - my) < 1.7) & (aw < mw) & (aw > 3), 'line')
    put(lips & (np.abs(py - my + 3) < 1.7) & (aw >= mw - 3) & (aw < mw + 2), 'line')
    put(lips & (aw < 2) & (py >= stem) & (py < my), 'line')
    if ft['blush']:
        bw, by, br = ft['blush']
        put(head & (grad[:, 0] < -.1) & (((aw - bw) / (br * 1.3)) ** 2 + ((py - by) / br) ** 2 < 1), 'pink')
        put(head & side & (((s - ft['side_blush'][0]) / (br * 1.1)) ** 2 + ((py - ft['side_blush'][1]) / br) ** 2 < 1),
            'pink')

    bib = kind('bib') & (t_at < 0)
    put(bib, 'cream')
    if stage == 2:
        put(bib & (((py + aw * .85) % 17) < 5), 'cream_d')
    else:
        put(bib & (crowd < .5) & (py > np.percentile(py[bib], 70) if bib.any() else False), 'cream_d')

    antler = kind('antler', 'tine', 'stem')
    put(antler, 'tan')
    put(antler & ((py % 10) < 3), 'tan_d')
    put(kind('stem'), 'leaf')

    # ── blades: petals, leaves, ears ──
    blade = t_at >= 0
    gold = blade & (default[:, 0] > default[:, 1] + .08) & ~kind('cheek')
    put(gold, 'gold')
    put(gold & (t_at > .66), 'gold_l')
    put(gold & (across > .62) & (t_at > .3), 'gold_l')
    put(gold & (t_at < .5) & (across < .42), 'orange')
    put(gold & (t_at < .24), 'orange')
    put(gold & (t_at < .3) & (across < .3), 'rust')
    put(gold & (across > .9) & (t_at <= .66), 'orange')
    dim = gold & back                                                           # the back of the mane is deeper
    for a, b in (('orange', 'rust'), ('gold', 'orange'), ('gold_l', 'gold')):
        col[dim & np.all(np.isclose(col, TONE[a]), axis=1)] = TONE[b]

    cheek = kind('cheek')
    put(cheek, 'cream')
    put(cheek & (t_at < .35), 'cream_d')

    leaf = blade & ~gold & ~cheek & ~kind('ear')
    put(leaf, 'leaf')
    put(leaf & (t_at > .7), 'leaf_l')
    put(leaf & (across < .24) & (t_at < .8), 'leaf_l')
    put(leaf & (across > .7), 'leaf_d')
    put(leaf & (t_at < .2), 'leaf_d')

    ear = kind('ear')
    put(ear, 'green')
    put(ear & (across > .6), 'green_l')
    put(ear & fwd & (across < .5) & (t_at > .12) & (t_at < .78), 'line')
    put(ear & fwd & (across < .25) & (t_at > .2) & (t_at < .6), 'leaf_d')

    brow = kind('brow')
    put(brow, 'gold')
    put(brow & up, 'gold_l')

    # volume: three clean light steps from the surface direction, a darker step inside creases
    lit_dir = smooth @ np.array([-.45, 0, .89], np.float32)
    step_ = np.where(lit_dir > .75, 1.07, np.where(lit_dir < -.35, .86, 1.0))
    step_ *= np.where((crowd > .64) & (t_at >= 0), .86, 1.0)
    col = np.clip(col * step_[:, None], 0, 1).astype(np.float32)
    col[flat] = default[flat]

    index = -np.ones(occ.shape, np.int64)
    index[I, J, K] = np.arange(len(I))
    faces, got = sheet_faces(m, cfg, sheet, (I, J, K), col, flat, names, index)
    cube = one_colour_per_cube(m, (I, J, K), index, faces, got, grad, col, flat)
    flat_cols = {d: faces[d].copy() for d in DIRS}
    cube, cams = from_34(m, cfg, stage, (I, J, K), index, cube, flat)
    lit_cols = {d: cube.copy() for d in DIRS}
    front_first = np.argmax(occ, axis=0)
    for mark, rgb in m.front_marks:                                             # eyes sit flush on the surface
        sel = mark.any(axis=0)[J, K] & (I - front_first[J, K] <= 2)
        flat_cols['front'][sel] = rgb
        sel = mark.any(axis=0)[J, K] & (I - front_first[J, K] <= 5)
        for d in ('front', 'yp', 'yn', 'top', 'bot'):
            lit_cols[d][sel] = rgb
    for mark, rgb in m.side_marks:
        sel = mark[I, J, K]
        flat_cols['yp'][sel & (J >= m.ny / 2)] = rgb
        flat_cols['yn'][sel & (J < m.ny / 2)] = rgb
        for d in ('front', 'yp', 'yn', 'top', 'bot'):
            lit_cols[d][sel] = rgb
    return (I, J, K), index, flat_cols, lit_cols, cams


def mesh(m, cells, index, cols, shade, name):
    I, J, K = cells
    V = m.V / 100
    occ = m.part > 0
    verts, colors = [], []
    pad = np.pad(occ, 1)
    corners = {                                      # CCW seen from outside, in (world x, y, z); world x = -grid i
        'front': [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], 'back': [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)],
        'yp': [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)], 'yn': [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
        'top': [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], 'bot': [(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)]}
    for d, (ax, sg) in DIRS.items():
        n = [I + 1, J + 1, K + 1]
        n[ax] = n[ax] + sg
        ex = np.nonzero(~pad[n[0], n[1], n[2]])[0]
        x0 = (560 - (m.s0 + (I[ex] + 1) * m.V)) / 100
        y0 = (J[ex] - m.ny / 2) * V
        z0 = K[ex] * V
        base = np.stack([x0, y0, z0], axis=1)
        q = base[:, None, :] + np.array(corners[d])[None] * V
        verts.append(q.reshape(-1, 3))
        colors.append(np.repeat(np.clip(cols[d][ex] * shade[d], 0, 1), 4, axis=0))
    verts = np.concatenate(verts)
    colors = np.concatenate(colors)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], np.arange(len(verts)).reshape(-1, 4).tolist())
    lin = np.where(colors <= .04045, colors / 12.92, ((colors + .055) / 1.055) ** 2.4)
    at = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', np.c_[lin, np.ones(len(lin))].astype(np.float32).ravel())
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


# ── render + compare ─────────────────────────────────────────────────────────────────────────
def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'FLAT'
    sc.display.shading.color_type = 'VERTEX'
    sc.display.render_aa = '8'
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.color_mode = 'RGBA'
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    co = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    return sc, co


def shoot(sc, co, path, target, fwd, up, w, h, px):
    from mathutils import Vector, Matrix
    f = Vector(fwd).normalized()
    r = f.cross(Vector(up)).normalized()
    u = r.cross(f)
    mat = Matrix((r, u, -f)).transposed().to_4x4()
    mat.translation = Vector(target) - f * 20
    co.matrix_world = mat
    co.data.ortho_scale = max(w, h) / 100
    sc.render.resolution_x, sc.render.resolution_y = int(w * px), int(h * px)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def over(a, bg):
    al = a[..., 3:4]
    return a[..., :3] * al + bg * (1 - al)


def components(occ):
    """Sizes of 26-connected pieces (anything but the biggest is floating)."""
    seen = np.zeros(occ.shape, bool)
    cells = set(map(tuple, np.argwhere(occ)))
    sizes = []
    while cells:
        stack = [cells.pop()]
        comp = [stack[0]]
        while stack:
            i, j, k = stack.pop()
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    for c in (-1, 0, 1):
                        n = (i + a, j + b, k + c)
                        if n in cells:
                            cells.remove(n)
                            stack.append(n)
                            comp.append(n)
        sizes.append(comp)
    return sorted(sizes, key=len, reverse=True)


VOXEL = 0.0                              # sheet px per voxel; 0 = the stage's own


def build(stage, outdir):
    cfg = STAGES[stage]
    sheet = load_rgb(os.path.join(REF, cfg['sheet']))
    msk, bg = mask_of(sheet)
    sc, co = setup()
    m = Model(cfg, VOXEL or cfg['V'])
    cfg['build'](m)

    # nothing may leave the sheet's front/back and side outlines (1 voxel tolerance)
    def look(px, py):
        px = np.clip(px.astype(int), 0, msk.shape[1] - 1)
        py = np.clip(py.astype(int), 0, msk.shape[0] - 1)
        r = np.zeros(px.shape, bool)
        t = 1
        for a in (-t, 0, t):
            for b in (-t, 0, t):
                r |= msk[np.clip(py + a, 0, msk.shape[0] - 1), np.clip(px + b, 0, msk.shape[1] - 1)]
        return r
    keep = look(m.S3, m.P3) & (look(cfg['front_c'] + m.W3, m.P3) | look(cfg['front_c'] - m.W3, m.P3)
                               | look(cfg['back_c'] + m.W3, m.P3) | look(cfg['back_c'] - m.W3, m.P3))
    eye_ids = [i for i, x in enumerate(m.info) if x and x[3]]
    m.part[~keep & ~np.isin(m.part, eye_ids)] = 0
    close_holes(m.part)
    despeck(m.part, eye_ids)

    fill_outline(m, cfg, msk)
    comps = components(m.part > 0)
    for c in comps[1:]:
        ids = {m.info[m.part[x]][0] for x in c}
        print('FLOATING removed:', len(c), 'voxels of', ids)
        for x in c:
            m.part[x] = 0
    print('stage', stage, 'voxels', int((m.part > 0).sum()), 'loose pieces', len(comps) - 1)

    cells, index, cols, cols34, cams = paint(m, cfg, stage, sheet)
    plain = {d: 1.0 for d in DIRS}
    lit = LIT
    flat_ob = mesh(m, cells, index, cols, plain, 'flat')
    lit_ob = mesh(m, cells, index, cols34, lit, 'lit')

    tag = 's%d' % (stage + 1)
    pairs, scores = [], {}
    for v, (x0, y0, w, h) in cfg['views'].items():
        cz = (cfg['ground'] - (y0 + h / 2)) / 100
        if v == 'front':
            tgt, fwd, up = (0, (x0 + w / 2 - cfg['front_c']) / 100, cz), (-1, 0, 0), (0, 0, 1)
        elif v == 'back':
            tgt, fwd, up = (0, (cfg['back_c'] - (x0 + w / 2)) / 100, cz), (1, 0, 0), (0, 0, 1)
        elif v == 'side':
            tgt, fwd, up = ((560 - (x0 + w / 2)) / 100, 0, cz), (0, -1, 0), (0, 0, 1)
        else:
            s = cfg['side_nose'] + cfg['top_dir'] * (cfg['top_nose'] - (y0 + h / 2)) * cfg['top_k']
            tgt, fwd, up = ((560 - s) / 100, (x0 + w / 2 - cfg['top_c']) / 100, 0), (0, 0, -1), (-cfg['top_dir'], 0, 0)
        flat_ob.hide_render, lit_ob.hide_render = False, True
        p = os.path.join(outdir, '%s_%s.png' % (tag, v))
        shoot(sc, co, p, tgt, fwd, up, w, h, 3)
        mine = load_rgb(p)
        ref = sheet[y0:y0 + h, x0:x0 + w, :3]
        ref3 = ref.repeat(3, 0).repeat(3, 1)
        a, b = msk[y0:y0 + h, x0:x0 + w].repeat(3, 0).repeat(3, 1), mine[..., 3] > .5
        scores[v] = (a & b).sum() / max((a | b).sum(), 1)
        ov = np.zeros(ref3.shape, np.float32) + bg
        ov[a & b] = (.55, .55, .55)
        ov[a & ~b] = (.95, .2, .2)        # only sheet
        ov[~a & b] = (.2, .85, .9)        # only model
        row = np.concatenate([ref3, over(mine, bg), ov], axis=1)
        save_rgb(os.path.join(outdir, '%s_cmp_%s.png' % (tag, v)), row)
    print('IOU', tag, {k: round(float(x), 3) for k, x in scores.items()})

    # three-quarter and extra angles
    flat_ob.hide_render, lit_ob.hide_render = True, False
    shots = []
    for name, yaw in (('q', 40), ('q2', 140)):
        a = math.radians(yaw)
        d = (math.cos(a), math.sin(a), .32)
        p = os.path.join(outdir, '%s_%s.png' % (tag, name))
        I, J, K = cells
        s_mid = m.s0 + (I.min() + I.max() + 1) / 2 * m.V
        zs = (K.max() + 1) * m.V
        ws = max((I.max() - I.min()) * m.V, zs) * 1.45
        shoot(sc, co, p, ((560 - s_mid) / 100, 0, zs / 200), (-d[0], -d[1], -d[2]), (0, 0, 1), ws, ws * .78,
              920 / ws)
        shots.append(over(load_rgb(p), bg))
    save_rgb(os.path.join(outdir, '%s_34.png' % tag), np.concatenate(shots, axis=1))

    if cams:                                    # same camera as the user's 3/4 pictures: theirs on top, model below
        ref = load_rgb(os.path.join(REF, 'kirin_s%d_34.jpg' % (stage + 1)))[..., :3]
        half = ref.shape[1] // 2
        mine = []
        for c in cams:
            tgt, fwd, up, ww, hh, px = kirin_34.camera(c, half, ref.shape[0])
            p = os.path.join(outdir, '%s_ref%d.png' % (tag, c['side']))
            shoot(sc, co, p, tgt, fwd, up, ww, hh, px)
            mine.append(over(load_rgb(p), mask_of(ref)[1]))
        top = ref[:, :half * 2].repeat(2, 0).repeat(2, 1)
        save_rgb(os.path.join(outdir, '%s_cmp34.png' % tag), np.concatenate([top, np.concatenate(mine, axis=1)], axis=0))


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = dict(zip(argv[::2], argv[1::2]))
    out = os.path.abspath(opt.get('--out', os.path.join(HERE, '..', '..', 'docs', 'renders', 'monsters', 'kirin')))
    os.makedirs(out, exist_ok=True)
    VOXEL = float(opt.get('--voxel', 0))
    for st in opt.get('--stages', '2').split(','):
        build(int(st), out)
