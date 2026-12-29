"""Wavebill and Maelmallard, traced part by part from the plan sheets (imported by duck.py).

Every outline and every colour area here is drawn by hand against enlarged grid crops of the sheets; nothing is read
from the pictures. Coordinates are sheet cells: x beside the middle line, y from the beak tip, z above the floor. Each
part has one base colour and a few connected bands, feathers are single blades with a pale tip.
"""
import numpy as np


# ─────────────────────────── drawing helpers ───────────────────────────
def both(poly):
    """Outline of a part symmetric about the middle line, given its left half from top to bottom."""
    return list(poly) + [(-a, b) for a, b in reversed(poly)]


def flip(poly):
    return [(-a, b) for a, b in poly]


def inpoly(poly, a, b):
    """Point in polygon for arrays of points."""
    inside = np.zeros(np.broadcast(a, b).shape, bool)
    j = len(poly) - 1
    for i in range(len(poly)):
        (xi, yi), (xj, yj) = poly[i], poly[j]
        if yi != yj:
            inside ^= ((yi > b) != (yj > b)) & (a < (xj - xi) * (b - yi) / (yj - yi) + xi)
        j = i
    return inside


def rounded(m, front, side, n=2.4):
    """The rounded solid of two outlines: per layer, a superellipse over the x run (front) and y run (side)."""
    fx = m.poly(front, 'xz')[:, 0, :]
    sy = m.poly(side, 'yz')[0, :, :]
    out = np.zeros(m.V.shape, bool)
    xs, ys = m.x[:, 0, 0] + 0.5, m.y[0, :, 0] + 0.5
    for z in range(m.V.shape[2]):
        if not fx[:, z].any() or not sy[:, z].any():
            continue
        xi, yi = np.nonzero(fx[:, z])[0], np.nonzero(sy[:, z])[0]
        cx, rx = (xs[xi[0]] + xs[xi[-1]]) / 2, (xs[xi[-1]] - xs[xi[0]]) / 2 + 0.55
        cy, ry = (ys[yi[0]] + ys[yi[-1]]) / 2, (ys[yi[-1]] - ys[yi[0]]) / 2 + 0.55
        out[:, :, z] = (np.abs((xs[:, None] - cx) / rx) ** n + np.abs((ys[None, :] - cy) / ry) ** n) <= 1.0
    return out


def side_shape(m, outline, areas, base, wide):
    """A thin shape drawn in the side view: `areas` are (polygon, colour) painted in order over `base`; `wide(y, z)`
    gives its x run, one and two cells narrower at the rim so it reads round."""
    Y, Z = m.y[0] + 0.5, m.z[0] + 0.5                                # (ny, nz)
    inside = inpoly(outline, Y, Z)
    col = np.zeros((*Y.shape, 3), np.float32)
    col[:] = base
    for poly, c in areas:
        col[inpoly(poly, Y, Z)] = c
    core = lambda s: s & np.roll(s, 1, 0) & np.roll(s, -1, 0) & np.roll(s, 1, 1) & np.roll(s, -1, 1)
    c1 = core(inside)
    c2 = core(c1)
    for yi, zi in zip(*np.nonzero(inside)):
        y, z = int(m.y[0, yi, 0]), int(m.z[0, 0, zi])
        lo, hi = wide(y, z)
        cut = min(0 if c2[yi, zi] else (1 if c1[yi, zi] else 2), (hi - lo) // 2)
        m.add(m.box((lo + cut, hi - cut), y, z), tuple(col[yi, zi]))


def sweep(m, path, wide, thick, colour):
    """A smooth tapering ribbon along `path` [(x, y, z)]. wide/thick: [(t, half)] half sizes across x and in the y-z
    plane. colour(t, out, dx) gets, per voxel, how far along (0..1), where across the ribbon (-1 top/inside .. 1
    under/outside) and the sideways offset."""
    pts = np.array(path, float)
    lens = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    n = int(lens[-1] * 3) + 2
    ss = np.linspace(0, lens[-1], n)
    P = np.stack([np.interp(ss, lens, pts[:, i]) for i in range(3)], 1)
    for _ in range(12):                                              # round the corners of the hand-set path
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    T = np.gradient(P, axis=0)
    N = np.stack((T[:, 2], -T[:, 1]), 1)                             # in (y, z): downwards / outwards of the curl
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    t = ss / lens[-1]
    hx, hh = np.interp(t, *zip(*wide)), np.interp(t, *zip(*thick))
    lo, hi = P.min(0) - 6, P.max(0) + 6
    sel = ((m.x + 0.5 >= lo[0]) & (m.x + 0.5 <= hi[0]) & (m.y + 0.5 >= lo[1]) & (m.y + 0.5 <= hi[1])
           & (m.z + 0.5 >= lo[2]) & (m.z + 0.5 <= hi[2]))
    q = np.stack((m.x[sel] + 0.5, m.y[sel] + 0.5, m.z[sel] + 0.5), 1)
    best = np.full(len(q), 1e9)
    at = np.zeros(len(q), int)
    for i in range(n):
        d = ((q[:, 0] - P[i, 0]) / hx[i]) ** 2 + ((q[:, 1] - P[i, 1]) ** 2 + (q[:, 2] - P[i, 2]) ** 2) / hh[i] ** 2
        near = d < best
        best[near], at[near] = d[near], i
    keep = best <= 1.0
    out = np.clip(((q[:, 1] - P[at, 1]) * N[at, 0] + (q[:, 2] - P[at, 2]) * N[at, 1]) / hh[at], -1, 1)
    dx = q[:, 0] - P[at, 0]
    part = np.zeros(m.V.shape, bool)
    col = np.zeros(m.V.shape + (3,), np.float32)
    idx = tuple(a[keep] for a in np.nonzero(sel))
    part[idx] = True
    col[idx] = colour(t[at][keep], out[keep], dx[keep])
    part &= m.z >= 0
    m.add(part, col[part])


def paint_by(n, base, *rules):
    """n colours: `base`, then every (mask, colour) in order."""
    col = np.zeros((n, 3), np.float32)
    col[:] = base
    for mask, c in rules:
        col[mask] = c
    return col


def plate(m, poly, X, y0, thick, colour, areas=()):
    """One feather as a flat plate: outline in (X, z), depth y0 (array over x, z) .. y0 + thick - 1."""
    Z = m.z + 0.5
    inside = inpoly(poly, X, Z) & (m.y >= y0) & (m.y < y0 + thick) & (X < 0.5)
    col = np.zeros(m.V.shape + (3,), np.float32)
    col[:] = colour
    for area, c in areas:
        col[inpoly(area, X, Z)] = c
    m.add(inside, col[inside])


def blade(a, b, p0, p1, wide):
    """A feather from p0 to p1 in a plane: inside, and how far along (0..1)."""
    d = np.array(p1, float) - np.array(p0, float)
    n = np.linalg.norm(d)
    d /= n
    s = (a - p0[0]) * d[0] + (b - p0[1]) * d[1]
    q = -(a - p0[0]) * d[1] + (b - p0[1]) * d[0]
    k = np.clip(s / n, 0, 1)
    w = wide * np.where(k < 0.65, 0.8 + 0.2 * k / 0.65, 1 - 0.7 * (np.maximum(k - 0.65, 0) / 0.35) ** 1.6)
    return (s >= -0.5) & (s <= n + 0.3) & (np.abs(q) <= w), k


# ─────────────────────────── stage 2: Wavebill ───────────────────────────
def stage2(D, pose='spread'):
    h = D.h
    m = D.Duck(pitch=5.9, ground=493, nose=617, vnose=956.7, xr=46, yr=(-2, 72), zr=80, cx=257)
    W, B = D.WHITE2, D.BLUE2
    SKY, BLUE, MID, SOFT = D.W_L, D.W_B, h('1a86cc'), h('94c4e8')
    PALE = D.PALE2
    # ── legs and webbed feet ──
    for name, sx, k in (('ll', -1, 0), ('lr', 1, 1)):
        m.set_group(name)
        mir = flip if k else (lambda q: q)
        for xs, ys, zs in (((-9, -7), (23, 24), (10, 13)), ((-9, -8), (24, 26), (6, 10)), ((-10, -9), (23, 24), (3, 6)),
                           ((-11, -9), (22, 23), (1, 3))):
            xs = (-1 - xs[1], -1 - xs[0]) if k else xs
            m.add(m.box(xs, ys, zs), D.LEG)
        web = mir([(-9, 26), (-12, 23), (-19, 16), (-20, 14), (-19, 13), (-16, 14), (-15, 13), (-16, 10), (-14, 9),
                   (-12, 12), (-11, 13), (-10, 11), (-9, 9), (-7, 9), (-7, 12), (-8, 14), (-7, 18), (-6, 23), (-7, 26)])
        m.add(m.poly(web, 'xy') & (m.z == 0), D.ORANGE)
        for tx, ty in ((-18.0, 14.5), (-14.5, 11.0), (-8.0, 10.5)):       # raised ridge on every toe
            tx = -tx if k else tx
            m.add(m.seg((9.0 if k else -9.0, 22.5, 1.6), (tx, ty, 1.3), 1.25, 0.8)[0] & (m.z >= 1), D.ORANGE_L)
    # ── body: round breast, full belly, rump running into the tail ──
    m.set_group('body')
    front = both([(-4, 42), (-7, 39.5), (-9, 36), (-10.5, 31), (-11.5, 25), (-11, 19), (-9.5, 15), (-7, 13), (-3, 12)])
    side = [(22, 12), (18.5, 15), (16, 19), (13, 23), (11.5, 27), (10, 31), (10, 36), (11.5, 39), (14, 42), (24, 42),
            (26, 39), (29, 35), (33, 30), (37, 27), (42, 25), (43, 21), (39, 18), (33, 16), (28, 13), (25, 12)]
    torso = rounded(m, front, side, 2.3)
    taper = np.interp(m.y + 0.5, (10, 25, 30, 34, 38, 42, 44), (11.5, 11.5, 10, 8, 6, 4, 3))
    torso &= np.abs(m.x + 0.5) <= taper
    m.add(torso, B)
    belly = m.poly(both([(-5, 40), (-7, 33), (-7, 24), (-6, 20), (-4, 17), (-2, 15.5)]), 'xz')
    m.paint(torso & belly & (np.cumsum(torso, axis=1) <= 2) & (m.y <= 24), W)
    for sx in (-7.8, 7.8):                                            # thighs
        m.add(m.ell((sx, 23.5, 16.8), (4.2, 5.6, 5.8)), B)
    neck = rounded(m, both([(-4, 48), (-3.6, 41), (-4.6, 39)]),
                   [(14, 39), (14.5, 44), (13, 48), (23, 48), (22, 44), (24, 39)], 2.8)
    m.add(neck, B)
    m.paint(neck & (np.cumsum(neck, axis=1) <= 2) & (m.x >= -3) & (m.x <= 2), W)
    # ── head: one blue, the white face around eyes and bill as one patch ──
    m.set_group('head')
    hf = both([(-5, 64), (-8, 62), (-9.6, 59), (-10.6, 55), (-10.8, 50.5), (-9.5, 48), (-7, 46.6), (-4, 46)])
    hs = [(12, 46.5), (10, 49), (9.5, 55), (10, 59), (12, 62), (15, 64), (22, 64), (25.5, 62), (28, 56), (28, 50),
          (26, 47), (22, 46)]
    head = rounded(m, hf, hs, 2.7)
    m.add(head, B)
    face = both([(-0.5, 53), (-2, 54), (-2, 56.5), (-3, 58), (-4, 59), (-6.5, 59), (-8, 58), (-9, 56), (-10, 54),
                 (-11, 53), (-11, 50), (-9, 49), (-8, 48), (-6, 47), (-3, 46)])
    m.paint(head & m.poly(face, 'xz') & (np.cumsum(head, axis=1) <= 2) & (m.y <= 17), W)
    tones = {'K': D.EYE_K, 'N': D.EYE_N, 'G': D.GLINT, 'W': D.SCLERA}
    for rows, x0 in ((('.K...', 'KWKK.', 'KWKGK', 'KWKKK', 'KWKKK', '..NN.'), -8),
                     (('...K.', 'KKWKK', 'KGKWK', 'KKKWK', 'KKKWK', '.NN..'), 3)):
        m.art(rows, x0, 57, tones, ymax=16, plane_y=10)
    disc = ((m.y + 0.5 - 17) / 5.4) ** 2 + ((m.z + 0.5 - 51) / 2.9) ** 2 <= 1.0      # round cheek pads
    edge = np.where(head, np.abs(m.x + 0.5) + 0.5, 0).max(0)
    m.add(disc & (np.abs(m.x + 0.5) + 0.5 == edge[None] + 1), W)
    # ── bill: flat and broad, the upper half overhanging ──
    wide = np.interp(m.y + 0.5, (0, 1.6, 3, 5, 12), (2.0, 2.6, 4.0, 5.0, 5.0))
    upper = m.poly([(0, 50), (0, 52), (3, 52), (5, 53), (8, 54.4), (11, 54.4), (11, 50)], 'yz') & (np.abs(m.x + 0.5) <= wide)
    upper &= (np.abs(m.x + 0.5) <= np.interp(m.z + 0.5, (50, 51.5, 52.5, 54.5), (6, 4.6, 3.6, 2.2)))
    m.add(upper, D.ORANGE)
    m.paint(upper & (m.z >= 52), D.ORANGE_L)
    m.paint(upper & (m.z == 50) & (m.y >= 2) & (np.abs(m.x + 0.5) < 4), D.MOUTH)
    m.set_group('jaw')
    lower = m.poly([(1, 47.4), (1, 49.6), (11, 49.6), (11, 47.4)], 'yz') & (np.abs(m.x + 0.5) <= np.minimum(wide, 4.0))
    m.add(lower, D.ORANGE)
    m.paint(lower & (m.z == 49) & (np.abs(m.x + 0.5) <= 3) & (m.y <= 8), D.MOUTH)
    m.paint(lower & (m.z == 47), h('c4761c'))
    # ── wave crest: two rolling curls and a tail wave, bands traced from the side view ──
    m.set_group('crest')
    outline = [(5.5, 66), (5.5, 70), (7, 72), (9, 74), (11, 75.5), (13, 76), (19, 76), (21, 75), (23, 73), (24, 72),
               (25, 73), (27, 73), (28, 72), (29, 70), (28.5, 68.5), (27, 69), (26, 70.5), (25, 70), (25, 66), (27, 64),
               (29, 63.5), (31, 64), (31.5, 66), (33, 65), (33, 63), (31, 61), (29, 60.5), (26, 61), (24, 62), (22, 63),
               (13, 63), (15, 66), (16, 68), (16, 70), (13, 70), (10, 69), (9, 67), (10, 65), (10, 63.5), (8, 63.5),
               (6, 65)]
    areas = [
        ([(5.5, 66), (7, 72), (11, 76), (19, 77), (23, 74), (23, 66), (21, 64), (20, 71), (17, 73), (12, 72), (9, 70),
          (9, 66), (11, 64), (8, 63)], D.T_L),
        ([(5.5, 63), (5.5, 70), (7, 70), (10, 72.5), (13, 74), (18, 74), (18, 73), (13, 73), (10, 71), (8, 69),
          (9, 66), (11, 63)], D.T_W),
        ([(23, 70), (24, 73), (30, 73), (30, 68), (27, 68), (27, 71), (25, 71), (24, 69)], D.T_W),
        ([(25, 63.5), (27, 62.8), (30, 62.8), (31.5, 64), (34, 67), (34, 64), (31, 62.2), (26, 62.2)], h('5cc6ea'))]
    side_shape(m, outline, areas, D.T_B, lambda y, z: (-4, 3) if (13 <= y <= 24 and 64 <= z <= 74) else (-3, 2))
    for z in range(62, 66):                                           # the root sits on the crown
        m.add(m.box((-3, 2), (15, 22), z), D.T_B)
    # ── collar: a ring of pointed leaves on breast, shoulders and back, white rim, aqua heart ──
    m.set_group('body')
    grown = m.V & (m.z >= 29) & (m.z <= 43) & (m.y <= 34) & (m.y >= 8)
    step = ((1, 0), (-1, 0), (0, 1), (0, -1))
    for dx, dy in step:
        grown = grown | np.roll(np.roll(grown, dx, 0), dy, 1)
    wider = grown.copy()
    for dx, dy in step:
        wider |= np.roll(np.roll(grown, dx, 0), dy, 1)
    theta = np.degrees(np.arctan2(m.x + 0.5, -(m.y + 0.5 - 18.5)))   # 0 = front
    u = (np.mod(theta + 25.0, 50.0) - 25.0) / 25.0                   # -1..1 across one leaf
    long = np.interp(np.abs(theta), (0, 40, 80, 140, 180), (8.0, 6.0, 4.5, 4.0, 5.0))
    low = np.interp(np.abs(theta), (0, 40, 90, 180), (32.0, 34.0, 36.0, 36.0))
    tip = low - 0.5 + (long + 0.5) * np.abs(u) ** 2.2
    zz = m.z + 0.5
    leaf = (grown & (zz >= tip) & (m.z <= 42)) | (wider & (zz >= tip) & (zz < tip + 3.6))
    m.add(leaf, D.PETAL_W)
    inner = leaf & (zz >= tip + 1.8) & (np.abs(u) <= 0.72)
    m.paint(inner, h('a4def2'))
    m.paint(inner & (np.abs(u) <= 0.3) & (zz >= tip + 2.8) & (m.z <= 40), D.AQUA)
    # ── tail: two blades rising in a V, two long ones trailing low; each one smooth ribbon ──
    m.set_group('tail')

    def feather(t, out, dx):
        return paint_by(len(t), D.T_B, (out < 0.35, h('5cc6ea')), ((out < -0.2) | (np.abs(dx) < 1.0), D.T_L),
                        ((np.abs(dx) >= 2.2), D.T_B), (t > 0.8, D.T_W))

    for s in (-1, 1):
        sweep(m, [(s * 1.5, 39, 21), (s * 4, 46, 23), (s * 7, 51.5, 28), (s * 8.6, 54.5, 33.5), (s * 9.2, 57, 39)],
              [(0, 3.0), (0.4, 3.2), (0.8, 2.2), (1, 0.8)], [(0, 2.8), (0.4, 2.4), (1, 0.9)], feather)
        sweep(m, [(s * 2, 39, 20), (s * 5, 46, 15), (s * 9.5, 53, 12), (s * 13.5, 60, 13), (s * 15.5, 66, 17.5)],
              [(0, 3.2), (0.45, 3.8), (0.8, 2.6), (1, 0.8)], [(0, 2.8), (0.5, 2.3), (1, 0.9)], feather)
    m.add(m.box((-3, 2), (38, 41), (19, 23)), B)
    # ── wings ──
    if pose == 'spread':
        spread_wing2(D, m)
    elif pose == 'folded':
        closed_wing2(D, m)
    m.anchor = dict(neck=(0, 19, 44), head=(0, 19, 47), hip=(0, 24, 15), jaw=(0, 9, 48.5), tail=(0, 40, 21),
                    wl=(-9, 22, 36), wr=(9, 22, 36), ll=(-7.5, 24.5, 14), lr=(7.5, 24.5, 14), crest=(0, 19, 63))
    return m


def spread_wing2(D, m):
    """The open wing of the front view: every flight feather traced (blue above, sky middle, white lower rim), pale
    coverts proud of them, the pale arm in front."""
    h = D.h
    W, PALE, SOFT, SKY, BLUE, MID = D.WHITE2, D.PALE2, h('94c4e8'), D.W_L, D.W_B, h('1a86cc')
    # (outline, sky part, white part)
    flight = [
        ([(-41, 63), (-40, 63), (-39, 61), (-37, 59.5), (-34, 57.5), (-30, 55), (-28, 49), (-32, 50), (-35.5, 53),
          (-39, 55.5), (-40, 57), (-40, 59), (-41, 59)],
         [(-40, 62), (-38, 59), (-35, 56), (-32, 53.5), (-30, 50), (-33, 51.5), (-36, 54), (-39, 57)],
         [(-42, 64), (-40, 63), (-39, 59), (-38, 56.5), (-36, 54.5), (-33, 52.5), (-30, 50.5), (-34, 51), (-37, 54),
          (-42, 58)]),
        ([(-42, 54), (-40, 54), (-38, 52.5), (-35, 52), (-31, 51), (-28, 49), (-24, 45), (-31, 46), (-35, 46.5),
          (-38, 48), (-40, 50), (-42, 52)],
         [(-40, 53), (-37, 50), (-33, 48.5), (-27, 46.5), (-32, 46), (-36, 48), (-39, 50.5)],
         [(-43, 54), (-40, 54), (-39.5, 50.5), (-36, 48), (-32, 46.5), (-29, 45.5), (-35, 45.5), (-43, 50)]),
        ([(-40, 46), (-37, 46), (-33, 45), (-28, 45), (-24, 42), (-21, 39), (-28, 40.5), (-32, 40.5), (-35, 41.5),
          (-37, 43), (-40, 44)],
         [(-36, 44), (-32, 43), (-28, 42), (-24, 40), (-33, 40.5), (-36, 42.5)],
         [(-41, 46.5), (-37.5, 45.5), (-36, 43), (-33, 41.5), (-29, 40.5), (-35, 40), (-41, 43)]),
        ([(-34, 38), (-32, 39), (-29, 40), (-23, 40), (-19, 36), (-24, 36.5), (-28, 36), (-32, 36), (-34, 37)],
         [(-32, 39), (-28, 38.5), (-23, 37.5), (-27, 36.8), (-31, 37.3)],
         [(-35, 38.3), (-32, 37.2), (-28, 37), (-26, 35.5), (-34, 35.5)]),
        ([(-28, 33), (-27, 35), (-24, 37), (-19, 38), (-16, 34), (-22, 33), (-24, 32), (-28, 32)],
         [(-26, 35), (-23, 36), (-20, 34), (-24, 33), (-26, 33)],
         [(-29, 33), (-24, 33), (-23, 31.5), (-29, 31.5)]),
        ([(-22, 31), (-20, 33), (-17, 35), (-12, 35), (-14, 32), (-17, 30), (-22, 30)],
         [(-20, 32.5), (-17, 33.5), (-15, 32.5), (-20, 31.5)],
         [(-23, 31), (-19, 31), (-18, 29.5), (-23, 29.5)]),
        ([(-16, 30), (-15, 33), (-11, 34), (-9, 31), (-12, 29), (-16, 29)],
         [(-15, 32), (-12, 33), (-11, 31), (-14, 31)],
         [(-17, 30), (-13, 29.8), (-12, 28.5), (-17, 28.5)])]
    under = [(-30, 56), (-24, 50), (-18, 43), (-10, 39), (-8, 30), (-12, 30), (-18, 35), (-26, 40), (-31, 47)]
    arm = [(-30, 54), (-27, 54.5), (-22, 51), (-18, 47), (-15, 43), (-10, 41), (-7, 39), (-8, 32), (-11, 33),
           (-14, 35), (-19, 38), (-22, 42), (-25, 47), (-29, 50)]
    lead = [(-30, 54), (-27, 54.5), (-22, 51), (-18, 47), (-15, 43), (-10, 41), (-7, 39), (-8, 37), (-11, 38.5),
            (-16, 41), (-19, 45), (-23, 48.5), (-28, 52)]
    coverts = [[(-30, 49.5), (-25, 49), (-22, 46), (-25, 45.5), (-29, 47)],
               [(-29, 45.5), (-24, 45), (-20, 42), (-23, 41.5), (-27, 43)],
               [(-26, 41.5), (-21, 41), (-17, 38), (-21, 37.5), (-24, 39)],
               [(-23, 37.5), (-18, 38), (-13, 35), (-17, 34), (-21, 35)]]
    for name, X in (('wl', m.x + 0.5), ('wr', -(m.x + 0.5))):
        m.set_group(name)
        flat = np.full(m.V.shape, 22)
        plate(m, under, X, flat, 2, MID)
        for i, (outline, sky, white) in enumerate(flight):
            plate(m, outline, X, flat + (i % 2) - 1 + 1, 2, BLUE, [(sky, SKY), (white, W)])
        for poly in coverts:
            plate(m, poly, X, flat - 1, 4, PALE)
        plate(m, arm, X, flat - 1, 4, PALE)
        plate(m, lead, X, flat - 2, 2, SOFT)


# ─────────────────────────── soft shapes (independent of the resolution) ───────────────────────────
class Grid:
    """Sheet coordinates of a grid `f` times finer than the sheet cells (all voxels stay one size)."""

    def __init__(self, m, f):
        self.m, self.f = m, f
        self.X, self.Y, self.Z = (((a + 0.5) / f).astype(np.float32) for a in (m.x, m.y, m.z))

    def ell(self, c, r, n=2.2):
        return (np.abs((self.X - c[0]) / r[0]) ** n + np.abs((self.Y - c[1]) / r[1]) ** n
                + np.abs((self.Z - c[2]) / r[2]) ** n) <= 1.0

    def capsule(self, a, b, ra, rb):
        a, b = np.array(a, np.float32), np.array(b, np.float32)
        d = b - a
        dx, dy, dz = self.X - a[0], self.Y - a[1], self.Z - a[2]
        t = np.clip((dx * d[0] + dy * d[1] + dz * d[2]) / (d @ d), 0, 1)
        r2 = (dx - t * d[0]) ** 2 + (dy - t * d[1]) ** 2 + (dz - t * d[2]) ** 2
        return r2 <= (ra + (rb - ra) * t) ** 2

    def rounded(self, front, side, n=2.4):
        f = self.f
        return rounded(self.m, [(a * f, b * f) for a, b in smooth(front)],
                       [(a * f, b * f) for a, b in smooth(side)], n)


def smooth(poly, rounds=2):
    """Cut the corners of a hand-set outline so it runs softly."""
    pts = [np.array(p, float) for p in poly]
    for _ in range(rounds):
        nxt = []
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            nxt += [0.75 * p + 0.25 * q, 0.25 * p + 0.75 * q]
        pts = nxt
    return [(float(p[0]), float(p[1])) for p in pts]


def dilate(mask, n):
    """`mask` grown by n voxels, roundish."""
    out = mask.copy()
    where = np.nonzero(mask)
    if not len(where[0]):
        return out
    box = tuple(slice(max(a.min() - n - 1, 0), a.max() + n + 2) for a in where)
    cur = mask[box].copy()
    for i in range(n):
        g = cur.copy()
        for axis in range(3):
            g |= np.roll(cur, 1, axis) | np.roll(cur, -1, axis)
        if i % 2:
            for ax, ay in ((0, 1), (0, 2), (1, 2)):
                for s in (-1, 1):
                    for u in (-1, 1):
                        g |= np.roll(np.roll(cur, s, ax), u, ay)
        cur = g
    out[box] = cur
    return out


def depth2d(flat, n):
    """How many cells (up to n) every cell of a 2D shape lies inside its outline."""
    dist = np.zeros(flat.shape, np.float32)
    cur = flat.copy()
    for i in range(n):
        dist[cur] = i + 1
        cur = cur & np.roll(cur, 1, 0) & np.roll(cur, -1, 0) & np.roll(cur, 1, 1) & np.roll(cur, -1, 1)
    return dist


def leaf(A, B, p0, p1, w, point=2.0):
    """A rounded feather outline from root p0 to tip p1 in a plane: (inside, distance to its free rim)."""
    d = np.array(p1, float) - np.array(p0, float)
    n = np.linalg.norm(d)
    d /= n
    s = (A - p0[0]) * d[0] + (B - p0[1]) * d[1]
    q = -(A - p0[0]) * d[1] + (B - p0[1]) * d[0]
    k = np.clip(s / n, 0, 1)
    half = w * np.where(k < 0.5, 0.82 + 0.18 * np.sin(np.pi * k), np.clip(1 - ((k - 0.5) / 0.5) ** point, 0, 1) ** (point / 4))
    inside = (s >= 0) & (s <= n) & (np.abs(q) <= half)
    return inside, np.minimum(half - np.abs(q), (n - s) * 0.8)


def scales(g, limb, a, b, row, around, tones, bump=2.0):
    """Feather scales lying on a limb from a to b: rows with round lower edges, each overlapping the next one by a
    step of one voxel; lower rim light, the shade under the row above darker."""
    base, light, shade = tones
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    d /= np.linalg.norm(d)
    e1 = np.cross(d, (1.0, 0.0, 0.0))
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(d, e1)
    idx = np.nonzero(dilate(limb, 1))
    P = np.stack((g.X[idx], g.Y[idx], g.Z[idx]), 1) - a
    t = P @ d
    th = np.arctan2(P @ e2, P @ e1) / (2 * np.pi) * around

    def edge(i):
        u = th + 0.5 * np.mod(i, 2)
        u = 2 * (u - np.floor(u)) - 1
        return i * row + bump * np.sqrt(np.clip(1 - u * u, 0, 1))

    i = np.floor(t / row)
    i -= t < edge(i)
    phase = (t - edge(i)) / np.maximum(edge(i + 1) - edge(i), 0.5)
    col = paint_by(len(t), base, (phase < 0.22, shade), (phase > 0.7, light))
    keep = limb[idx] | (phase > 0.5)
    part = np.zeros(g.m.V.shape, bool)
    full = np.zeros(g.m.V.shape + (3,), np.float32)
    k = tuple(x[keep] for x in idx)
    part[k] = True
    full[k] = col[keep]
    part &= g.m.z >= 0
    g.m.add(part, full[part])


def paint_by_grid(m, base, *rules):
    """A colour for every voxel: `base`, then every (mask, colour) in order."""
    col = np.zeros(m.V.shape + (3,), np.float32)
    col[:] = base
    for mask, c in rules:
        col[mask] = c
    return col


def puffed(g, outline, y_mid, half, colour, areas=(), R=3.0, rim=0.45, X=None):
    """A soft feather pad: outline in (X, z), mid depth y_mid (array), thickest inside and thinning to the rim."""
    X = g.X if X is None else X
    f = g.f
    flat = inpoly(smooth(outline, 1), X[:, 0, :], g.Z[:, 0, :])
    if not flat.any():
        return
    k = np.clip(depth2d(flat, int(R * f)) / (R * f), 0, 1)
    hh = half * (rim + (1 - rim) * np.sqrt(1 - (1 - k) ** 2))
    inside = flat[:, None, :] & (np.abs(g.Y - y_mid) <= hh[:, None, :]) & (X < 0.5)
    col = np.zeros(g.m.V.shape + (3,), np.float32)
    col[:] = colour
    for area, c in areas:
        col[inpoly(smooth(area, 1), X, g.Z)] = c
    g.m.add(inside, col[inside])


def ribbon(g, path, wide, thick, colour):
    """A soft tapering feather along `path`, elliptical in section. colour(t, out, a): how far along, -1 top/inside ..
    1 under/outside, and across as a fraction of the half width (-1 .. 1)."""
    pts = np.array(path, float)
    lens = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    n = int(lens[-1] * 3) + 2
    ss = np.linspace(0, lens[-1], n)
    P = np.stack([np.interp(ss, lens, pts[:, i]) for i in range(3)], 1)
    for _ in range(14):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    T = np.gradient(P, axis=0)
    N = np.stack((T[:, 2], -T[:, 1]), 1)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    t = ss / lens[-1]
    hx, hh = np.interp(t, *zip(*wide)), np.interp(t, *zip(*thick))
    lo, hi = P.min(0) - 7, P.max(0) + 7
    idx = np.nonzero((g.X >= lo[0]) & (g.X <= hi[0]) & (g.Y >= lo[1]) & (g.Y <= hi[1])
                     & (g.Z >= lo[2]) & (g.Z <= hi[2]))
    q = np.stack((g.X[idx], g.Y[idx], g.Z[idx]), 1)
    best = np.full(len(q), 1e9)
    at = np.zeros(len(q), int)
    for i in range(n):
        d = ((q[:, 0] - P[i, 0]) / hx[i]) ** 2 + ((q[:, 1] - P[i, 1]) ** 2 + (q[:, 2] - P[i, 2]) ** 2) / hh[i] ** 2
        near = d < best
        best[near], at[near] = d[near], i
    keep = best <= 1.0
    out = np.clip(((q[:, 1] - P[at, 1]) * N[at, 0] + (q[:, 2] - P[at, 2]) * N[at, 1]) / hh[at], -1, 1)
    a = (q[:, 0] - P[at, 0]) / hx[at]
    part = np.zeros(g.m.V.shape, bool)
    col = np.zeros(g.m.V.shape + (3,), np.float32)
    k = tuple(x[keep] for x in idx)
    part[k] = True
    col[k] = colour(t[at][keep], out[keep], a[keep])
    part &= g.m.z >= 0
    g.m.add(part, col[part])


def closed_shell(g, yc, rx, ry, feathers, edge=(2.5, 125.0), inner=4.0, span=None, lift=(0.8, 1.1), outline=None):
    """The folded wing as a shell that bulges gently off the body. It wraps an oval around the trunk: s is the way
    along that oval from the spine towards the flank, z the height. rx / ry give the oval per height. feathers:
    (root, tip, half width, level, colour, tip colour, rim colour) in (s, z); higher levels lie further out."""
    zs = g.Z
    RX = np.interp(zs, *zip(*rx)).astype(np.float32)
    RY = np.interp(zs, *zip(*ry)).astype(np.float32)
    ax, ay = np.abs(g.X) / RX, (g.Y - yc) / RY
    r = np.sqrt(ax * ax + ay * ay)
    deg = np.degrees(np.arctan2(ax, ay))
    mean = span or max(v for _, v in rx)              # length of the way in feather coordinates
    s = np.radians(deg) * mean
    dr = (r - 1.0) * (RX + RY) / 2
    out = np.full(g.m.V.shape, -99.0, np.float32)
    col = np.zeros(g.m.V.shape + (3,), np.float32)
    region = (deg >= edge[0]) & (deg <= edge[1]) & (zs >= rx[0][0]) & (zs <= rx[-1][0])
    for p0, p1, w, level, colour, tip, rim in sorted(feathers, key=lambda f: f[3]):
        inside, edge_d = leaf(s, zs, p0, p1, w)
        height = lift[0] * level + lift[1] * np.sqrt(np.clip(edge_d / 1.8, 0, 1))
        top = inside & region & (height >= out)
        d = np.array(p1, float) - np.array(p0, float)
        k = ((s[top] - p0[0]) * d[0] + (zs[top] - p0[1]) * d[1]) / (d @ d)
        col[top] = paint_by(len(k), colour, (k > 0.74, tip), (edge_d[top] < 0.8, rim))
        out[top] = height[top]
    shell = (dr <= out) & (dr >= -inner) & (out > -50)
    if outline is not None:
        inside = out > -50
        core = inside.copy()
        for axis in (0, 2):
            for step in (-2, 2):
                core &= np.roll(inside, step, axis)
        col[inside & ~core] = outline
    for name, sel in (('wl', g.X < 0), ('wr', g.X >= 0)):
        g.m.set_group(name)
        g.m.add(shell & sel, col[shell & sel])


# ─────────────────────────── stage 2 folded wing ───────────────────────────
def closed_wing2(D, m):
    """The closed wing on the flank: one clear wing outline on a shell that bulges softly off the body. Three calm
    steps, each a voxel proud of the next: pale coverts, a scalloped sky row and three long feathers with pale tips."""
    h = D.h
    W, PALE, SOFT, BLUE, SKY, MID = D.WHITE2, D.PALE2, h('78b4e8'), D.W_B, D.W_L, h('1672b4')
    g = Grid(m, 1.0)
    yc = 22.0
    RX = np.interp(g.Z, (13, 17, 23, 29, 34, 39, 43, 45), (8.5, 11.0, 14.5, 16.5, 16.0, 13.0, 9.0, 6.0)).astype(np.float32)
    RY = np.interp(g.Z, (13, 17, 23, 28, 32, 36, 40, 45), (16.0, 20.0, 21.0, 16.0, 12.5, 9.5, 7.5, 6.0)).astype(np.float32)
    ax, ay = np.abs(g.X) / RX, (g.Y - yc) / RY
    r = np.sqrt(ax * ax + ay * ay)
    ss = np.radians(np.degrees(np.arctan2(ax, ay))) * 15.0          # way along the flank from the spine
    Z = g.Z
    dr = (r - 1.0) * (RX + RY) / 2

    def area(poly):
        return inpoly(smooth(poly, 1), ss, Z)

    outline = [(19, 42.5), (25, 42), (30, 38.5), (32.5, 33), (31.5, 28), (27, 24), (20, 22), (14, 20), (8, 17.5),
               (12, 22), (6, 23.5), (12, 26.5), (7, 30.5), (12, 32), (12, 38), (15, 41.5)]
    primaries = area(outline)
    middle = area([(31, 37), (32.5, 33), (31, 28), (27, 25.5), (23, 28.5), (19, 25.5), (15, 29), (10, 29.5), (12, 36),
                   (18, 40), (26, 40)]) & primaries
    coverts = area([(19, 42.5), (25, 42), (30, 38.5), (31.5, 35), (28, 32), (23.5, 35.5), (19, 32), (13, 36),
                    (13, 40), (15, 41.5)]) & primaries
    split = np.zeros(m.V.shape, bool)
    for (s0, z0), (s1, z1) in (((28, 26), (12, 21.5)), ((29, 31), (11, 26.5))):   # the lines between the long feathers
        line = z0 + (ss - s0) * (z1 - z0) / (s1 - s0)
        split |= (ss >= s1 - 1) & (ss <= s0) & (np.abs(Z - line) <= 0.55)

    def rim(mask):
        """The lower edge of a row, one voxel wide."""
        return mask & ~np.roll(mask, 1, 2)

    col = np.zeros(m.V.shape + (3,), np.float32)
    col[:] = BLUE
    col[split] = D.h('125a94')
    col[primaries & (ss < 11)] = D.T_L
    col[primaries & (ss < 8.5)] = W
    height = np.full(m.V.shape, 0.9, np.float32)
    col[middle] = SKY
    col[rim(middle)] = W
    height[middle] = 1.6
    col[coverts] = PALE
    col[rim(coverts)] = D.h('e0ecf8')
    height[coverts] = 2.3
    lead = primaries & ~area([(15, 39), (23, 39.5), (28, 36), (29.5, 30), (26, 26), (8, 18), (2, 30), (10, 38)])
    col[lead & (Z > 27)] = SOFT
    height[lead & (Z > 27)] = 2.4
    shell = primaries & (dr <= height) & (dr >= -4.0)
    for name, sel in (('wl', g.X < 0), ('wr', g.X >= 0)):
        m.set_group(name)
        m.add(shell & sel, col[shell & sel])


# ─────────────────────────── stage 3: Maelmallard ───────────────────────────
FINE = 1.5
SHAPE = 'A'                          # stage 3 body: one of the shapes 'A' to 'D' below (chosen: A) or 'v33'


def stage3(D, pose='spread', shape=None):
    shape = shape or SHAPE
    if shape != 'v33':
        return stage3_shape(D, pose, shape)
    h = D.h
    F = FINE
    m = D.Duck(pitch=4.6 / F, ground=488.5, nose=603, vnose=950, xr=int(60 * F), yr=(-3, int(88 * F)), zr=int(100 * F))
    m.f = F
    g = Grid(m, F)
    X, Y, Z = g.X, g.Y, g.Z
    AX = np.abs(X)
    NAVY, MUS = D.NAVY, D.MUS
    WH, CY, C_L, C_B, DEEP = D.WH3, D.CY, D.C_L, D.C_B, h('1c58a2')
    ICE, AQ, AQ_D = h('b4e6f2'), h('6cc4e0'), h('3a9cc4')
    SL_D, SL_L = h('4c6c98'), h('7c9ec4')

    # ── feet: three forward toes and one rear toe, grey claws ──
    for name, sx in (('ll', 1), ('lr', -1)):
        m.set_group(name)
        P = lambda p: (p[0] * sx, p[1], p[2])
        for a, b, ra, rb in (((-10.5, 27, 3), (-19.5, 14, 2), 2.3, 1.5), ((-10.0, 26, 3), (-13.0, 9.5, 2), 2.4, 1.5),
                             ((-9.0, 26, 3), (-6.5, 12, 2), 2.3, 1.5), ((-9.5, 28, 3), (-10, 39, 2), 2.2, 1.4)):
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 3.4)          # knuckle: each toe arches
            m.add((g.capsule(P(a), P(mid), ra, rb + 0.5) | g.capsule(P(mid), P(b), rb + 0.5, rb)) & (m.z >= 0), D.OR3)
            d = np.array(b, float) - np.array(a, float)
            d /= np.linalg.norm(d[:2])
            t1 = (b[0] + d[0] * 2.0, b[1] + d[1] * 2.0, 1.9)
            t2 = (b[0] + d[0] * 3.6, b[1] + d[1] * 3.6, 0.5)
            m.add((g.capsule(P(b), P(t1), 1.5, 1.2) | g.capsule(P(t1), P(t2), 1.2, 0.6)) & (m.z >= 0), D.CLAW)
        m.add(g.capsule(P((-10, 27.5, 3)), P((-10, 25.5, 9)), 2.8, 2.3) & (m.z >= 0), D.OR3)
        m.add(g.capsule(P((-10, 25.5, 9)), P((-10.1, 28, 18)), 2.3, 2.5), D.OR3_D)

    # ── thighs: round muscles with feather scales ──
    m.set_group('body')
    for s in (-1, 1):
        thigh = g.ell((s * 9.6, 29.0, 26), (5.0, 8.8, 10.5), 2.1) | g.capsule((s * 9.6, 30, 25), (s * 10, 27.5, 16), 4.2, 2.8)
        scales(g, thigh, (s * 9.5, 33, 37), (s * 10, 26, 14), 3.8, 8, (MUS, SL_L, SL_D))

    # ── torso and neck ──
    tf = both([(-6, 60), (-10, 57), (-12, 52), (-11, 46), (-8.6, 40), (-6.6, 33), (-6.4, 28), (-6.6, 22), (-4, 17)])
    ts = [(14, 17), (11.5, 24), (10.5, 30), (8, 36), (6, 42), (6, 48), (8, 53), (12, 58), (15, 61), (29, 61), (34, 56),
          (34.5, 48), (35, 40), (36, 32), (37, 26), (34, 19), (28, 16)]
    torso = g.rounded(tf, ts, 2.3)
    m.add(torso, NAVY)
    m.paint(torso & (Z < 36), MUS)
    neck = g.rounded(both([(-5, 65), (-4.4, 57), (-6, 53)]), [(14, 53), (12, 62), (13, 65), (27, 65), (28, 53)], 2.4)
    m.add(neck, D.HEAD3)
    m.paint(neck & (Y <= 19), WH)
    body = torso | neck
    m.paint(torso & (Y < 19) & (Z > 50) & (AX <= 5.5 - 0.02 * (Z - 58) ** 2), WH)          # the white throat

    plumage(D, m, g, body)

    # ── arms: one rounded line from the shoulder to the fist, in feather scales ──
    for name, s in (('al', -1), ('ar', 1)):
        m.set_group(name)
        up = g.capsule((s * 13.5, 25, 51), (s * 21.5, 25, 42), 3.8, 4.2)
        fore = (g.capsule((s * 21.5, 25, 42), (s * 23.8, 22.5, 34), 4.3, 4.4)
                | g.capsule((s * 23.8, 22.5, 34), (s * 24, 21, 28), 4.4, 2.9))
        scales(g, up, (s * 14, 25, 52), (s * 22, 25, 41), 3.6, 8, (MUS, SL_L, SL_D))
        scales(g, fore, (s * 21, 26, 44), (s * 24, 21, 27), 3.6, 8, (MUS, SL_L, SL_D))
        # fist: palm, three curled fingers, thumb, claws
        palm = g.ell((s * 24, 20.5, 25), (3.5, 4.2, 4.2), 2.2)
        m.add(palm, D.OR3)
        for dx in (-2.3, 0.1, 2.5):
            a, b, c = (s * (24 + dx), 19, 24), (s * (24 + dx), 16, 21.5), (s * (24 + dx), 16.8, 18)
            m.add(g.capsule(a, b, 1.35, 1.2) | g.capsule(b, c, 1.2, 1.1), D.OR3)
            m.add(g.capsule(c, (s * (24 + dx), 18.6, 16.8), 0.95, 0.5), D.CLAW)
        m.add(g.capsule((s * 21.6, 20.5, 24.5), (s * 20.2, 18, 21.5), 1.4, 1.1), D.OR3)
        m.add(g.capsule((s * 20.2, 18, 21.5), (s * 20.8, 18.6, 19.2), 0.95, 0.5), D.CLAW)
        m.paint(palm & (Z <= 22.5), D.OR3_D)
        # three flat pointed wave feathers at the elbow, sweeping back and out, white along both edges
        for z0, z1, y1 in ((38, 46.5, 35.5), (34, 38.5, 37.5), (31, 31, 35.5)):
            if pose == 'folded':
                y1 -= 5
            x0, x1 = s * 25.0, s * 30.0
            mid = ((x0 + x1) / 2, (24.0 + y1) / 2 + 1.0, (z0 + z1) / 2 - 0.8)
            ribbon(g, [(x0, 24.0, z0), mid, (x1, y1, z1)], [(0, 1.8), (0.6, 1.5), (1, 0.8)],
                   [(0, 2.2), (0.45, 2.5), (1, 0.5)],
                   lambda t, out, a: paint_by(len(t), C_L, ((np.abs(out) > 0.45) | (t > 0.8), WH)))

    # ── shoulder pads: three domed tiers with scalloped hems ──
    for name, s in (('al', -1), ('ar', 1)):
        m.set_group(name)
        cx, cy = s * 16.0, 25.0
        th = np.arctan2(Y - cy, (X - cx) * s)
        wave = 1.6 * np.abs(np.sin(th * 3.0))
        side = X * s > 8
        dome = g.ell((cx, cy, 49.5), (8.2, 8.4, 6.6), 2.2)
        m.add(dome & (Z >= 47.0 - wave) & side, NAVY)
        m.paint(dome & (Z >= 47.0 - wave) & (Z < 48.6 - wave) & side, CY)
        low = 51.0 - 1.6 * np.abs(np.sin(th * 3.0 + np.pi / 6))
        tier = dilate(dome, 1) & (Z >= low) & (Z <= 53.5) & side
        m.add(tier, NAVY)
        m.paint(tier & (Z < low + 1.4), CY)

    # ── collar: rounded pointed leaves around the neck, white rim, pale heart ──
    m.set_group('body')
    ruff(D, m, g)

    # ── head ──
    m.set_group('head')
    hf = both([(-5, 78.5), (-8.4, 74.5), (-9.8, 68), (-9.2, 64), (-7.2, 61), (-4.4, 59.5)])
    hs = [(12.5, 60), (10.5, 63), (10, 68), (10.4, 73), (13, 76.5), (16, 78.8), (24, 78.8), (28, 75.5), (30, 70),
          (29.4, 63), (26.5, 59.5)]
    head = g.rounded(hf, hs, 2.3)
    m.add(head, D.HEAD3)
    m.paint(head & inpoly(both([(-4.5, 80), (-3.5, 75), (-1.5, 72.5), (0, 71.5)]), X, Z) & (Y <= 21), C_B)
    cheek = dilate(head, 2) & ((((Y - 19.5) / 6.2) ** 2 + ((Z - 65.4) / 3.8) ** 2) <= 1.0) & (AX > 7)
    cheek |= dilate(head, 3) & ((((Y - 20.0) / 3.6) ** 2 + ((Z - 65.2) / 2.2) ** 2) <= 1.0) & (AX > 7)
    m.add(cheek, WH)
    # eyes: flat plates, white outside, dark pupil with one glint
    tones = {'W': D.SCLERA, 'K': D.EYE_K, 'G': D.GLINT}
    for rows, x0 in ((('WWKKKK', 'WWKGGK', 'WWKGGK', 'WWKKKK', 'WWKKKK', '.WKKK.'), -10),
                     (('KKKKWW', 'KGGKWW', 'KGGKWW', 'KKKKWW', 'KKKKWW', '.KKKW.'), 4)):
        eye_plate(m, rows, x0, 104, tones)
    # brows: a thick slanting bar proud of the forehead
    bar = inpoly([(-10.4, 74), (-9.4, 77), (-5, 74.4), (-1.2, 71.6), (-1.4, 69.4), (-3.5, 70.2), (-6.8, 71.4)], -AX, Z)
    m.add(dilate(head, 2) & bar & (Y < 17), D.BROW)
    # ── hooked bill ──
    narrow = AX <= 1.3 + 0.55 * Y
    diamond = inpoly(smooth(both([(-1.3, 69), (-1.9, 67.4), (-2.7, 65.8), (-4.8, 64.4), (-4.6, 63.2), (-3, 62),
                                  (-1.4, 59.8)]), 1), X, Z)
    profile = inpoly(smooth([(12, 68.8), (8, 69.2), (5, 68.4), (2.5, 66.8), (1, 64.2), (0.8, 60.2), (2.2, 59),
                             (3.6, 60.4), (3.6, 62.6), (6, 63), (12, 63)], 1), Y, Z)
    upper = diamond & narrow & profile
    m.add(upper, D.OR3)
    m.paint(upper & (Z >= 66), D.ORANGE_L)
    m.paint(upper & (np.abs(Z - 63.4) <= 0.4) & (Y >= 4), h('8a3a0c'))
    m.paint(upper & (AX >= 2.2) & (AX < 3.4) & (np.abs(Z - 66.6) <= 0.6) & (Y < 7), h('8a3a0c'))
    m.set_group('jaw')
    lower = inpoly(smooth([(4, 60.2), (4, 63.2), (12, 63.2), (12, 60.6), (7, 59.6)], 1), Y, Z) & (AX <= 1.2 + 0.4 * (Y - 2))
    m.add(lower & (AX <= 4), D.OR3_D)

    # ── the great wave crest ──
    wave_crest(D, g)

    # ── tail: five thick soft waves, joined at the root, each rolling into its own curl ──
    m.set_group('tail')
    white, pale = h('e8eef8'), h('90d4ea')

    def wave(start, body_c, edge_c):
        def f(t, out, a):
            curl = t > start
            return paint_by(len(t), body_c, (np.abs(a) < 0.3, pale), (np.abs(a) > 0.66, edge_c),
                            ((out > 0.45) & (np.abs(a) <= 0.66), DEEP), (curl & (out > 0.0), white),
                            (curl & (out > -0.45) & (out <= 0.0), pale), (t > 0.9, white))

        return f

    for xe, yc, r, w, start, bc, ec in ((0, 72.0, 9.0, 5.0, 0.62, h('3aa2d8'), DEEP),
                                        (12.0, 73.0, 6.0, 4.0, 0.72, h('2076c4'), NAVY),
                                        (-12.0, 73.0, 6.0, 4.0, 0.72, h('2076c4'), NAVY),
                                        (21.5, 70.0, 5.0, 3.3, 0.74, h('3aa2d8'), DEEP),
                                        (-21.5, 70.0, 5.0, 3.3, 0.74, h('3aa2d8'), DEEP)):
        k = xe / abs(xe) if xe else 0
        path = [(k * 2.2, 33, 29), (k * 2.6 + xe * 0.25, 42, 21), (k * 0.8 + xe * 0.64, 50, 11.5), (xe * 0.9, 59, 4.8),
                (xe * 0.98, yc - 4, 3.0)]
        for ang in (-90, -55, -20, 15, 50, 85, 115, 145):
            path.append((xe, yc + r * np.cos(np.radians(ang)), 2.8 + r + r * np.sin(np.radians(ang))))
        ribbon(g, path, [(0, w * 0.6), (0.3, w * 0.75), (0.7, w * 0.85), (0.92, w * 0.72), (1, 1.2)],
               [(0, 3.0), (0.4, 2.5), (0.72, 2.5), (0.9, 2.3), (1, 1.2)], wave(start, bc, ec))
    m.add(g.ell((0, 33.5, 27), (5.6, 5.0, 5.6), 2.2), NAVY)

    # ── wings ──
    if pose == 'spread':
        spread_wing3(D, g)
    elif pose == 'folded':
        closed_wing3(D, g)
    anchor = dict(neck=(0, 20, 57), head=(0, 20, 61), hip=(0, 28, 26), jaw=(0, 11, 62), tail=(0, 40, 28),
                  wl=(-12, 33, 57), wr=(12, 33, 57), ll=(-11, 28, 16), lr=(11, 28, 16), al=(-15, 24, 52),
                  ar=(15, 24, 52), crest=(0, 20, 77))
    m.anchor = {k: tuple(v * F for v in p) for k, p in anchor.items()}
    return m


def plumage(D, m, g, body, breast=None):
    """Breast, belly and back feathers lying on the trunk `body`; `g` may be a moved View of the grid."""
    h = D.h
    X, Y, Z = g.X, g.Y, g.Z
    AX = np.abs(X)
    NAVY, WH, CY = D.NAVY, D.WH3, D.CY
    ICE, AQ, AQ_D = h('b4e6f2'), h('6cc4e0'), h('3a9cc4')

    def feather(p0, p1, w, proud, side, colour, rim, core=None, point=2.0):
        """A scale lying on the trunk: raised `proud` voxels, seen along the body axis."""
        inside, edge = leaf(X, Z, p0, p1, w)
        p0, p1, w = (p0[0] * 0.8, p0[1]), (p1[0] * 0.8, p1[1]), w * 0.85
        for q0, q1 in ((p0, p1), ((-p0[0], p0[1]), (-p1[0], p1[1]))):
            inside, edge = leaf(X, Z, q0, q1, w, point)
            along = ((X - q0[0]) * (q1[0] - q0[0]) + (Z - q0[1]) * (q1[1] - q0[1])) / ((q1[0] - q0[0]) ** 2 + (q1[1] - q0[1]) ** 2)
            area = dilate(body, proud) & inside & side                # thin at the root, standing out at the tip
            if proud > 3:
                area &= (along > 0.42) | dilate(body, proud - 2)
            col = np.zeros(m.V.shape + (3,), np.float32)
            col[:] = colour
            col[edge < 1.15] = rim
            if core is not None:
                at = lambda k: (q0[0] + (q1[0] - q0[0]) * k, q0[1] + (q1[1] - q0[1]) * k)
                col[leaf(X, Z, at(0.3), at(0.78), w * 0.36, 1.4)[0]] = core
            add = area & (~body | (area & m.V))
            m.add(add, col[add])
            if p0[0] == 0 and p1[0] == 0:
                break

    front = (Y < 23) & (Y > 0)
    rear = Y > 27
    # belly: soft white scale rows, lowest first
    for x, z in ((0, 24), (3.6, 27.5), (0, 30), (6.4, 31)):
        feather((x, z + 5), (x, z - 4), 4.4, 1, front, WH, h('cdd9ea'))
    if breast is not None:
        breast(D, m, g, body)
    else:
        # three scalloped curtains, each hanging lowest in the middle and lying over the one below: pale middle, aqua
        # flanks, teal edge
        for z0, wide, proud in ((33.0, 7.0, 2), (38.0, 8.8, 3), (43.0, 10.4, 4)):
            low = z0 + 0.07 * AX ** 2 - 1.8 * np.abs(np.sin(np.pi * (AX + 1.8) / 3.6))
            band = dilate(body, proud) & front & (Y < 18.5 - 0.1 * AX) & (AX <= wide) & (Z >= low) & (Z <= low + 9.0)
            band &= ~body | (band & m.V)
            deep = z0 - 33.0
            col = paint_by_grid(m, AQ, (AX < 5.0, ICE), (AX < 2.3, WH if deep > 0 else ICE), (AX > 7.6, AQ_D),
                                (Z < low + 2.6, AQ_D if deep < 6 else AQ), ((Z < low + 2.6) & (AX < 2.3), ICE),
                                (Z < low + 0.9, WH))
            m.add(band, col[band])
        # three rounded petals on top of them, below the white throat
        feather((7.0, 56.5), (9.2, 45.5), 4.1, 4, front, ICE, WH, AQ, 1.4)
        feather((0.0, 55.0), (0.0, 42.0), 4.8, 5, front, ICE, WH, AQ, 1.35)
    # back: wide V shaped rows of navy feathers, each with a scalloped cyan lower edge
    for z0 in (33, 40, 47, 54):
        low = z0 - 3.5 + 0.6 * AX - 1.4 * np.abs(np.sin(np.pi * AX / 4.0))
        row = dilate(body, 1) & rear & (AX <= 10.5) & (Z >= low) & (Z <= low + 5.0)
        row &= ~body | (row & m.V)
        m.add(row, NAVY)
        m.paint(row & (Z < low + 1.5), CY)


def breast_sheet(D, m, g, body):
    """The breast of the sheet's front view: white-rimmed leaves of the collar, then two rows of pointed aqua feathers
    hanging in a V over the white belly. Each feather throws a dark seam on the ones beneath, so it reads alone."""
    h = D.h
    X, Y, Z = g.X, g.Y, g.Z
    WH = D.WH3
    ICE, AQ, AQ_D, TEAL = h('b4e6f2'), h('6cc4e0'), h('3a9cc4'), h('2a7aa6')
    SOFT, DEEPER = h('5fa4c4'), h('1d5c86')
    front = (Y < 23) & (Y > 0)
    ground = body & front & (Z >= 34.0 + 0.04 * X ** 2) & (Z <= 56) & (np.abs(X) <= 13.0)
    m.paint(ground, TEAL)                                            # the gaps between the feathers read as shadow
    # (x, root z, tip z, half width, voxels proud, colour, rim, heart, seam), lowest first
    rows = ((9.4, 45.0, 37.0, 2.6, 1, AQ, ICE, None, DEEPER),
            (5.6, 43.5, 33.5, 3.0, 2, AQ, ICE, None, DEEPER),
            (0.0, 42.0, 31.5, 3.0, 2, AQ, WH, AQ_D, DEEPER),
            (12.0, 51.0, 43.5, 2.6, 2, AQ, WH, None, DEEPER),
            (8.2, 50.5, 39.5, 3.2, 3, ICE, WH, AQ, DEEPER),
            (2.9, 49.5, 37.5, 3.2, 3, ICE, WH, AQ, DEEPER),
            (11.0, 57.5, 49.0, 2.8, 2, ICE, WH, AQ, TEAL),
            (6.2, 58.0, 46.5, 3.2, 3, ICE, WH, AQ, TEAL),
            (3.6, 61.5, 54.0, 2.3, 3, WH, WH, ICE, SOFT),
            (0.0, 57.0, 44.0, 4.0, 4, ICE, WH, AQ, TEAL))
    for x, z0, z1, w, proud, colour, rim, heart, seam in rows:
        for sx in ((1,) if x == 0 else (1, -1)):
            p0, p1 = (sx * x, z0), (sx * x * 1.1, z1)
            inside, edge = leaf(X, Z, p0, p1, w, 1.4)
            halo = leaf(X, Z, p0, (p1[0], p1[1] - 1.7), w + 1.0, 1.4)[0]
            m.paint(dilate(body, proud - 1) & front & halo & ~inside, seam)
            along = (z0 - Z) / (z0 - z1)
            area = dilate(body, proud) & inside & front & ((along > 0.4) | dilate(body, proud - 2))
            area &= ~body | (area & m.V)
            col = paint_by_grid(m, colour, (edge < 1.1, rim))
            if heart is not None:
                col[leaf(X, Z, (p0[0], z0 - (z0 - z1) * 0.3), (p1[0], z0 - (z0 - z1) * 0.78), w * 0.36, 1.4)[0]] = heart
            m.add(area, col[area])


def ruff(D, m, g, k=1.0):
    """The collar of rounded pointed leaves around the neck."""
    h = D.h
    X, Y, Z = g.X, g.Y, g.Z
    WH = D.WH3
    ICE, AQ = h('b4e6f2'), h('6cc4e0')
    DY = Y - 20.5
    m.add(g.ell((0, 20.5, 57.5), (8.0, 8.5, 2.6), 2.2), ICE)
    for ang, reach, half_w, drop, zc, sides in (
            (44, 13.2, 3.0, 3.2, 58.5, (1, -1)), (76, 14.6, 3.3, 3.4, 58.5, (1, -1)),
            (109, 13.8, 3.3, 2.6, 59.5, (1, -1)), (144, 12.6, 3.2, 2.6, 59.5, (1, -1)), (180, 12.4, 3.4, 3.2, 59.5, (1,))):
        for sg in sides:
            d = (sg * np.sin(np.radians(ang)), -np.cos(np.radians(ang)))
            u = X * d[0] + DY * d[1]
            v = -X * d[1] + DY * d[0]
            inside, edge = leaf(u, v, (4.0, 0.0), (reach, 0.0), half_w)
            zt = zc + 0.8 - drop * np.clip((u - 6.0) / (reach - 6.0), 0, 1) ** 1.5 + 0.6 * np.sqrt(np.clip(edge / 2, 0, 1))
            petal = inside & (Z <= zt) & (Z >= zt - 2.3)
            m.add(petal, WH)
            m.paint(petal & (edge >= 1.2), ICE)
            m.paint(petal & (edge >= 2.3) & (u < reach - 4), AQ)


def eye_plate(m, rows, x0, z_top, tones):
    """A flat eye in the grid of the model: columns from x0, rows downwards, all on one depth."""
    cells = [(x0 + c - m.x0, z_top - r, ch) for r, line in enumerate(rows) for c, ch in enumerate(line) if ch != '.']
    fronts = [int(np.argmax(m.V[i, :, z])) for i, z, _ in cells]
    depth = int(np.percentile(fronts, 20))
    for (i, z, ch), front in zip(cells, fronts):
        col = np.zeros(m.V.shape, bool)
        col[i, :depth, z] = True
        m.cut(col)
        col[:] = False
        col[i, depth:max(depth, front) + 1, z] = True
        m.add(col, tones[ch])


def wave_crest(D, g):
    """Concentric bands traced from the side view, the body of the wave round in section."""
    h = D.h
    m, F = g.m, g.f
    WH = D.WH3
    DEEP = h('1c58a2')
    m.set_group('crest')
    outline = [(1, 84), (1, 87), (2, 89), (4, 91), (6, 93), (8, 94.5), (10, 96), (12, 97), (19, 97), (23, 94.5),
               (26, 92), (28, 90), (29.5, 87), (30, 85), (32, 86.5), (36, 86.5), (38, 84), (38, 82), (36.5, 81),
               (35, 83), (33, 83.5), (31.5, 80), (31, 75), (33, 73), (37, 72), (37, 70), (30, 70), (26, 72), (24, 76),
               (13, 76), (16, 80), (17, 84), (15, 86), (10, 86), (12, 84), (12, 82.5), (9, 83.5), (7, 81.5), (5, 83),
               (4, 81), (2, 81)]
    pale, mid = h('90d4ea'), h('3aa2d8')
    areas = [
        ([(0, 80), (0, 92), (6, 95), (12, 98), (19, 98), (25, 95), (29, 90), (31, 83), (31, 74), (28.5, 74), (28.5, 82),
          (27, 87), (24, 90), (19, 92.5), (13, 93), (8, 91.5), (4, 88)], pale),
        ([(0, 80), (0, 87), (4, 88), (8, 92), (13, 93.5), (19, 93), (24, 90.5), (27, 87), (28.5, 82), (26.5, 82),
          (25, 86), (22, 89), (18, 91), (13, 91), (10, 89.5), (8, 86), (10, 80)], WH),
        ([(10, 86), (14, 88), (19, 88), (22, 84), (22, 75), (17, 75), (18, 80), (18, 84), (15, 86)], h('2076c4')),
        ([(14, 75), (15, 80), (17, 84), (15, 86), (10, 86), (12, 88), (17, 87), (19, 84), (19.5, 75)], DEEP),
        ([(23, 76), (24, 82), (23, 87), (21, 89), (24, 88), (26, 84), (26, 76)], h('5cc6ea')),
        ([(29, 82), (30, 88), (39, 88), (39, 80), (35, 80), (35, 84), (32, 84), (31, 82)], WH),
        ([(27, 74), (31, 73), (34, 71.5), (37, 71), (37, 69), (30, 69), (26, 71)], h('2076c4'))]
    Y2, Z2 = g.Y[0], g.Z[0]
    inside = inpoly(smooth(outline, 1), Y2, Z2)
    col = np.zeros((*Y2.shape, 3), np.float32)
    col[:] = mid
    for poly, c in areas:
        col[inpoly(smooth(poly, 1), Y2, Z2)] = c
    R = 4.0
    k = np.clip(depth2d(inside, int(R * F)) / (R * F), 0, 1)
    wide = np.interp(Z2, (70, 75, 82, 88, 93, 97), (4.0, 4.5, 6.0, 6.5, 6.0, 4.0))
    wide = np.where(Y2 >= 30, np.minimum(wide, 3.2), wide)
    wide = np.where((Y2 < 14) & (Z2 < 86), np.minimum(wide, np.maximum((Z2 - 79) * 0.9, 1.2)), wide)
    half = wide * (0.35 + 0.65 * np.sqrt(1 - (1 - k) ** 2))
    part = inside[None] & (np.abs(g.X) <= half[None])
    full = np.broadcast_to(col[None], m.C.shape)
    m.add(part, full[part])
    for s in (-1, 1):                                                # white foam lips along the front roll
        for y, z, rr in ((2.5, 84.5, 2.0), (4.5, 89.0, 2.2), (2.5, 87.5, 1.8)):
            m.add(g.capsule((s * 4.6, y, z), (s * 5.2, y + 1.5, z - 3.0), rr, 0.8), WH)
    root = g.rounded(both([(-3, 81), (-3.8, 75)]), [(14, 73), (14, 81), (28, 81), (28, 73)], 2.4) & (g.Z >= 76)
    m.add(root & ~m.V, h('2076c4'))


def spread_wing3(D, g):
    """The open wing of the front view: eight rounded flight feathers (blue above, sky middle, white lower rim and
    tip), a row of pale coverts, the slate band and the thick navy leading edge."""
    h_deep = D.h('1c58a2')
    m = g.m
    WH, C_L, C_B, COV, GREY, NAVY = D.WH3, D.C_L, D.C_B, D.COV, D.GREY, D.NAVY
    for name, sx in (('wl', 1), ('wr', -1)):
        m.set_group(name)
        X = g.X * sx
        ym = 32.0 + 0.38 * np.clip(-X - 10, 0, None)                  # swept back as on the side view
        for i, (upper, lower) in enumerate(FLIGHT3):                    # each feather lies over the one below it
            outline, sky, white, tip, slant = flight_feather(upper, lower)
            puffed(g, outline, ym - 0.9 + 0.26 * i, 1.8, C_B, [(sky, C_L), (white, WH), (slant, WH), (tip, WH)], R=1.4,
                   rim=0.72, X=X)
        # dark blue behind the feather roots, so that only narrow slits stay between the long feathers
        back = [((x / 4.0 - 256.0) / 4.6, (448.5 - y / 4.0) / 4.6) for x, y in
                ((300, 380), (420, 440), (520, 600), (610, 760), (600, 800), (540, 772), (470, 740), (400, 690),
                 (350, 640), (340, 540), (300, 450))]
        puffed(g, back, ym + 0.2, 0.9, h_deep, R=1.0, rim=0.9, X=X)
        for poly in COVERTS3:
            puffed(g, poly, ym - 0.8, 2.3, COV, R=2.0, X=X)
        puffed(g, SLATE3, ym - 0.6, 2.2, GREY, R=2.5, X=X)
        puffed(g, EDGE3, ym - 1.0, 3.0, NAVY, R=3.0, X=X)
        m.add(g.capsule((-9.0 * sx, 31, 56), (-15.0 * sx, 34, 61), 3.2, 2.8), NAVY)


def closed_wing3(D, g):
    """The folded wing, flat and close on the back: one clear outline from under the shoulder down to three long tips,
    a navy leading edge, pale coverts, a scalloped sky row and the blue flight feathers with pale tips."""
    h = D.h
    m = g.m
    WH, C_L, C_B, COV, NAVY = D.WH3, D.C_L, D.C_B, D.COV, D.NAVY
    DEEP, TIP = h('1c58a2'), h('bfe6f4')
    Z = g.Z
    RX = np.interp(Z, (13, 24, 34, 44, 52, 58, 63), (8.0, 12.0, 14.0, 15.5, 15.5, 12.5, 8.0)).astype(np.float32)
    RY = np.interp(Z, (13, 24, 34, 44, 52, 58, 63), (15.0, 17.0, 16.0, 14.5, 13.0, 11.0, 8.0)).astype(np.float32)
    ax, ay = np.abs(g.X) / RX, (g.Y - 24.0) / RY
    deg = np.degrees(np.arctan2(ax, ay))
    ss = np.radians(deg) * 27.0                                     # way round the body from the spine
    dr = (np.sqrt(ax * ax + ay * ay) - 1.0) * (RX + RY) / 2

    def area(poly):
        return inpoly(smooth(poly, 1), ss, Z)

    wing = area([(9, 58), (20, 62), (34, 60), (43, 53), (45, 43), (40, 34), (32, 28), (22, 23), (13, 17), (4, 13),
                 (10, 23), (3, 25), (11, 32), (4, 35), (9, 42), (8, 51)])
    sky = area([(8, 50), (40, 52), (43, 44), (39, 36), (34, 38.5), (30, 32), (25, 36), (20, 29), (15, 34), (9, 33)]) & wing
    coverts = area([(8, 52), (12, 57), (30, 59), (42, 53), (43, 47), (37, 43.5), (31, 48), (24, 42), (18, 47),
                    (12, 42), (8, 45)]) & wing
    lead = wing & ~area([(0, 8), (0, 56), (12, 55.5), (30, 56.5), (39, 51), (41, 43), (37, 36), (48, 30), (48, 8)])
    col = np.zeros(m.V.shape + (3,), np.float32)
    col[:] = C_B
    for (s0, z0), (s1, z1) in (((33, 33), (9, 19.5)), ((34, 41), (8, 29.5))):   # the lines between the long feathers
        line = z0 + (ss - s0) * (z1 - z0) / (s1 - s0)
        col[(ss >= s1 - 2) & (ss <= s0) & (np.abs(Z - line) <= 0.8)] = DEEP
    col[ss < 11] = TIP
    col[ss < 7.5] = WH
    height = np.full(m.V.shape, 0.7, np.float32)
    for mask, colour, rim, up in ((sky, C_L, WH, 1.4), (coverts, COV, WH, 2.1)):
        col[mask] = colour
        col[mask & ~np.roll(mask, 2, 2)] = rim
        height[mask] = up
    col[lead] = NAVY
    height[lead] = 2.5
    shell = wing & (deg <= 112) & (dr <= height) & (dr >= -4.0)
    for name, sel in (('wl', g.X < 0), ('wr', g.X >= 0)):
        m.set_group(name)
        m.add(shell & sel, col[shell & sel])


# the eight flight feathers of the front view, top one first: (upper edge, lower edge) from the tip inwards, traced
# on a 4x enlargement of the sheet (x, y) -> sheet pixel (x / 4, y / 4 + 40)
FLIGHT3 = [
    ([(106, 64), (136, 66), (154, 86), (176, 118), (216, 150), (250, 178), (292, 210), (322, 238), (366, 266),
      (400, 284), (450, 330)],
     [(106, 140), (126, 176), (130, 202), (148, 230), (186, 268), (226, 302), (262, 326), (292, 342), (322, 362),
      (360, 372), (450, 420)]),
    ([(50, 212), (78, 212), (100, 236), (132, 260), (186, 286), (230, 298), (290, 322), (350, 348), (400, 382),
      (460, 430)],
     [(50, 266), (66, 300), (90, 334), (108, 362), (146, 388), (180, 408), (230, 428), (262, 442), (300, 456),
      (380, 456), (460, 480)]),
    ([(46, 396), (100, 396), (158, 408), (200, 424), (276, 438), (340, 454), (382, 478), (470, 520)],
     [(46, 420), (66, 448), (86, 466), (120, 494), (142, 510), (184, 522), (236, 540), (300, 548), (380, 546),
      (470, 560)]),
    ([(94, 550), (160, 546), (300, 542), (350, 546), (400, 570), (480, 590)],
     [(94, 572), (134, 592), (138, 608), (168, 618), (210, 634), (222, 646), (294, 646), (340, 634), (400, 618),
      (480, 630)]),
    ([(178, 696), (206, 682), (248, 670), (296, 652), (330, 640), (420, 628), (500, 640)],
     [(178, 712), (210, 724), (244, 736), (300, 740), (342, 728), (384, 704), (440, 684), (500, 680)]),
    ([(270, 794), (300, 778), (322, 756), (370, 718), (412, 696), (462, 686), (530, 690)],
     [(270, 818), (312, 824), (362, 812), (404, 790), (442, 758), (480, 738), (530, 730)]),
    ([(358, 850), (392, 820), (430, 778), (462, 744), (504, 726), (570, 724)],
     [(358, 878), (398, 882), (436, 870), (474, 838), (506, 800), (534, 772), (570, 758)]),
    ([(440, 904), (456, 876), (486, 842), (540, 794), (572, 778), (620, 772)],
     [(440, 928), (482, 932), (516, 916), (554, 872), (596, 826), (620, 808)])]


def flight_feather(upper, lower):
    """Outline, sky and white areas of one traced feather in (X, z): blue above, a sky band, a white lower rim and a
    white tip cut on the slant."""
    unit = lambda x, y: ((x / 4.0 - 256.0) / 4.6, (448.5 - y / 4.0) / 4.6)
    x0, x1 = upper[0][0], min(upper[-1][0], lower[-1][0])
    xs = np.unique(np.r_[[p[0] for p in upper], [p[0] for p in lower], np.linspace(x0, x1, 24)])
    xs = xs[(xs >= x0) & (xs <= x1)]
    u, lo = np.interp(xs, *zip(*upper)), np.interp(xs, *zip(*lower))

    def band(frac, upto=1e9):                                        # from the lower edge up to `frac` of the width
        k = xs <= upto
        top = lo + (u - lo) * frac
        return [unit(x, y) for x, y in zip(xs[k], lo[k])] + [unit(x, y) for x, y in zip(xs[k], top[k])][::-1]

    outline = [unit(x, y) for x, y in upper] + [unit(x, y) for x, y in lower][::-1]
    tip = band(1.0, x0 + 34)[:]
    half = len(tip) // 2
    slant = band(0.45, x0 + 78)
    return outline, band(0.6), band(0.27), tip, slant


COVERTS3 = [[(-37, 78.5), (-33, 78.5), (-29, 75), (-27, 72.5), (-31, 72.5), (-34, 75.5)],
           [(-36, 73), (-31, 73), (-27.5, 70), (-27, 68), (-32, 68.6), (-34, 70.5)],
           [(-35, 68), (-29, 68), (-26, 65.5), (-27, 63.6), (-33, 64.4), (-35, 66)],
           [(-33, 63), (-31, 64.6), (-26, 64), (-24, 61.5), (-27, 60.8), (-31, 61.4), (-33, 62)],
           [(-30, 59), (-28, 61), (-24, 61), (-21, 58.5), (-24, 57.3), (-30, 58)],
           [(-27, 55.5), (-25, 57), (-22, 59), (-19, 56), (-22, 54.6), (-26, 54.4)]]
SLATE3 = [(-33, 80), (-28, 77), (-24, 72), (-23, 66), (-21, 61), (-16, 58), (-16, 54), (-23, 56), (-26, 61),
         (-28, 68), (-30, 74), (-34, 78)]
EDGE3 = [(-35, 82), (-33, 82), (-28, 79), (-24, 76), (-22, 72), (-20, 66), (-18, 62), (-15, 60), (-10, 59),
        (-10, 52), (-15, 53), (-20, 55), (-22, 59), (-24, 64), (-25, 70), (-28, 75), (-31, 77.5), (-35, 79)]


# ─────────────────────────── stage 3: four other body shapes to choose from ───────────────────────────
# Head, crest, tail and feet are taken over from the current model; trunk, neck, legs, arms and folded wings are
# built per shape. A = silhouette of the reference, B = bird body, C = tall slim fighter, D = round and compact.
SHAPES = {
    'A': dict(head=(0.0, 0.0, 1.0), tail=0.0, feet=0.0,
              tf=[(-6, 60), (-9.6, 56.5), (-12, 51), (-12, 46), (-9, 40), (-6.4, 33), (-6.4, 28), (-6.6, 22), (-4, 17)],
              ts=[(14, 17), (11.5, 24), (10.5, 30), (8.5, 36), (7, 43), (7.5, 48), (9.5, 53), (13, 58), (15, 60.5), (28, 60.5),
                  (33.5, 55), (35, 48), (35.5, 40), (36, 32), (37, 26), (34, 19), (27, 16)],
              chest=dict(kx=1.16, kz=1.0, dz=0.0, dy=0.0), ruff=(0.0, -0.5, 1.02),
              wing=dict(shoulder=(18.5, 39.5), tip=(58, 12.5), height=24,
                        wz=((10, 14), (15, 20), (24, 27.5), (31, 29.5), (37, 27), (42, 22), (47, 16.5), (52, 12)),
                        wy=((13, 0.74), (18, 0.84), (24, 0.95), (30, 1.0), (37, 0.9), (44, 0.74), (51, 0.6), (58, 0.48)), fine=True)),
    'B': dict(head=(-1.5, 7.0, 1.0), tail=0.0, feet=3.0,
              tf=[(-5, 60), (-10, 55), (-12.5, 46), (-12, 38), (-9.5, 30), (-5, 24)],
              ts=[(6, 44), (7.5, 36), (11, 30), (18, 24), (29, 23), (37, 27), (43, 31), (44, 35), (38, 39), (30, 47),
                  (26, 56), (21, 61), (13, 59), (8, 52)],
              chest=dict(kx=0.95, kz=0.92, dz=3.0, dy=-1.0), ruff=(-1.0, 1.0, 0.82),
              wing=dict(shoulder=(17, 52), tip=(60, 27), height=28, wz=((20, 9), (30, 15.5), (40, 17.5), (48, 15), (54, 11)),
                        wy=((8, 1.0), (30, 1.0), (44, 0.68), (60, 0.2)))),
    'C': dict(head=(-0.5, 11.0, 0.95), tail=9.0, feet=2.5,
              tf=[(-6, 71), (-12.5, 66), (-12.5, 60), (-9, 52), (-6.5, 46), (-5.5, 40), (-4.5, 33)],
              ts=[(15, 33), (13, 42), (9, 54), (8, 63), (13, 71), (27, 72), (32, 65), (32, 55), (30, 44), (30, 34)],
              chest=dict(kx=0.9, kz=1.0, dz=10.0, dy=0.0), ruff=(-0.5, 10.5, 0.9),
              wing=dict(shoulder=(20, 68), tip=(52, 13), height=23, wz=((12, 7), (30, 13), (48, 17), (60, 16), (70, 11)),
                        wy=((10, 1.0), (30, 1.0), (42, 0.7), (54, 0.25)))),
    'D': dict(head=(-1.0, -10.0, 1.2), tail=-1.0, feet=1.0, tf=None, ts=None,
              chest=dict(kx=1.12, kz=0.78, dz=3.5, dy=-1.0), ruff=(-1.0, -10.5, 1.06),
              wing=dict(shoulder=(19, 50), tip=(53, 18), height=29, wz=((15, 12), (25, 20), (34, 22.5), (42, 19), (50, 14)),
                        wy=((8, 1.0), (30, 1.0), (42, 0.72), (54, 0.25)))),
}


class View:
    """The same grid with its coordinates moved, to build a part somewhere else than where it was drawn."""

    def __init__(self, g, kx=1.0, kz=1.0, dz=0.0, dy=0.0):
        self.m, self.f = g.m, g.f
        self.X, self.Y, self.Z = g.X / kx, g.Y - dy, (g.Z - dz) / kz

    ell, capsule = Grid.ell, Grid.capsule


def carry(D_GROUPS, src, m, F, groups, at, to, scale=1.0, rise=None):
    """Copy the voxels of `groups` from `src`, scaled about the point `at` and moved to `to` (sheet cells). rise(y)
    lifts each place by its depth."""
    X, Y, Z = (((a + 0.5) / F).astype(np.float32) for a in (m.x, m.y, m.z))
    if rise is not None:
        Z = Z - rise(Y)
    ix = np.round((at[0] + (X - to[0]) / scale) * F - 0.5).astype(np.int32) - src.x0
    iy = np.round((at[1] + (Y - to[1]) / scale) * F - 0.5).astype(np.int32) - src.y0
    iz = np.round((at[2] + (Z - to[2]) / scale) * F - 0.5).astype(np.int32)
    nx, ny, nz = src.V.shape
    ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny) & (iz >= 0) & (iz < nz)
    idx = np.nonzero(ok)
    j = (ix[idx], iy[idx], iz[idx])
    for name in groups:
        take = src.V[j] & (src.G[j] == D_GROUPS.index(name) + 1)
        if not take.any():
            continue
        mask = np.zeros(m.V.shape, bool)
        where = tuple(a[take] for a in idx)
        mask[where] = True
        col = np.zeros(m.V.shape + (3,), np.float32)
        col[where] = src.C[tuple(a[take] for a in j)]
        m.set_group(name)
        m.add(mask, col[mask])


def flank_wing(D, g, shoulder, tip, height, wz, wy, claws=False, fine=False):
    """The folded wing as on the phoenix: a long teardrop on each flank, from the shoulder to feather tips over the
    tail root. Navy leading edge, two scalloped rows with light rims, three long feathers with pale tips."""
    h = D.h
    m = g.m
    WH, C_L, C_B, COV, NAVY = D.WH3, D.C_L, D.C_B, D.COV, D.NAVY
    DEEP, TIP = h('1c58a2'), h('bfe6f4')
    s, t = np.array(shoulder, float), np.array(tip, float)
    d = t - s
    n = np.linalg.norm(d)
    d /= n
    up = np.array((-d[1], d[0]))                                     # perpendicular, towards the back edge
    if up[1] < 0:
        up = -up
    A = ((g.Y - s[0]) * d[0] + (g.Z - s[1]) * d[1]) / n
    B = ((g.Y - s[0]) * up[0] + (g.Z - s[1]) * up[1]) / height

    def area(poly, da=0.0):
        return inpoly(smooth(poly, 1), A + da, B)

    outline = [(0.0, 0.28), (0.08, 0.46), (0.26, 0.50), (0.5, 0.39), (0.76, 0.22), (1.02, 0.07), (0.84, -0.01),
               (0.93, -0.15), (0.72, -0.17), (0.78, -0.32), (0.56, -0.32), (0.36, -0.44), (0.16, -0.47), (0.02, -0.30),
               (-0.07, 0.0)]
    rows = (([(-.2, 0.6), (0.62, 0.42), (0.68, 0.24), (0.57, 0.11), (0.66, -0.04), (0.56, -0.18), (0.63, -0.31),
              (0.42, -0.6), (-.2, -0.6)], C_L, 1.3),
            ([(-.2, 0.6), (0.36, 0.55), (0.41, 0.27), (0.31, 0.13), (0.41, -0.02), (0.31, -0.17), (0.38, -0.33),
              (0.2, -0.6), (-.2, -0.6)], COV, 2.1))
    wing = area(outline)
    lead = wing & ~area([(0.08, 0.33), (0.27, 0.36), (0.52, 0.27), (1.2, -0.02), (1.2, -0.8), (0.07, -0.8),
                         (0.07, -0.2), (0.04, 0.08)])
    col = np.zeros(m.V.shape + (3,), np.float32)
    col[:] = C_B
    for a1, b1, a0, b0 in ((0.9, -0.12, 0.52, 0.12), (0.76, -0.28, 0.48, -0.06)):   # between the long feathers
        line = b0 + (A - a0) * (b1 - b0) / (a1 - a0)
        col[(A >= a0) & (A <= a1 + 0.05) & (np.abs(B - line) * height <= 0.75)] = DEEP
    col[A > 0.8] = C_L
    col[A > 0.87] = TIP
    col[A > 0.93] = WH
    lift = np.full(m.V.shape, 0.4, np.float32)
    for poly, colour, up_ in rows:
        row = area(poly)
        col[row] = colour
        col[row & ~area(poly, 1.6 / n)] = WH
        lift[row] = up_
    if fine:                                                         # single feathers inside the two calm rows
        SOFT = h('dcecf8')
        for a0, period, phase, mask_rows, rim_col in ((0.13, 0.23, 0.0, 1, WH), (0.26, 0.23, 0.115, 1, WH),
                                                      (0.49, 0.17, 0.05, 0, h('a6dcf2'))):
            u = B / period + phase / period
            u = 2 * (u - np.floor(u)) - 1
            curve = a0 + 0.055 * np.sqrt(np.clip(1 - u * u, 0, 1))
            row = area(rows[mask_rows][0])
            if mask_rows == 0:
                row &= ~area(rows[1][0])
            col[row & (np.abs(A - curve) * n <= 0.6)] = rim_col
            seam = row & (A - curve > 0.6 / n) & (A - curve <= 1.9 / n)
            col[seam] = D.h('4f7db4') if mask_rows else D.h('2a86b4')
            split = row & (np.abs(u) > 0.9) & (A <= curve) & (A > curve - 0.09)      # the gap between two feathers
            col[split] = D.h('4f7db4') if mask_rows else D.h('2a86b4')
    col[lead] = NAVY
    lift[lead] = 2.7
    if fine:                                                         # a light seam along the edge reads from the front
        col[lead & area(outline, 0.045) & ~area([(0.1, 0.27), (0.5, 0.21), (1.2, -0.07), (1.2, -0.9), (0.1, -0.9)])] = C_B
        col[lead & (A > 0.4) & ~area([(0.3, 0.45), (0.52, 0.33), (1.2, 0.0), (1.2, -0.9), (0.3, -0.9)])] = NAVY
        col[lead & (A > 0.4) & area([(0.3, 0.41), (0.52, 0.31), (1.2, -0.02), (1.2, -0.9), (0.3, -0.9)])] = COV
        col[wing & (A < 0.09)] = NAVY
    xo = (np.interp(g.Z, *zip(*wz)) * np.interp(g.Y, *zip(*wy))).astype(np.float32)
    k = np.clip(depth2d(wing[0], int(6 * g.f)) / (6 * g.f), 0, 1)     # the wing rounds off towards its outline
    xo = xo - (3.6 * (1 - np.sqrt(1 - (1 - k) ** 2)))[None].astype(np.float32)
    shell = wing & (np.abs(g.X) <= xo + lift) & (np.abs(g.X) >= np.maximum(xo - 3.6, 0))
    if fine:
        line = wing & (depth2d(wing[0], 4) <= 2.0)[None] & (A < 0.34) & (np.abs(g.X) >= xo + lift - 1.3)
        col = col.copy()
        col[line] = h('a6dcf2')
    for name, sel in (('wl', g.X < 0), ('wr', g.X >= 0)):
        m.set_group(name)
        m.add(shell & sel, col[shell & sel])
        if fine:                                                     # no hollow between wing and body
            fill = wing & (k > 0.3)[None] & (g.Z >= 18) & (g.Y <= 45) & (np.abs(g.X) < np.maximum(xo - 3.6, 0))
            fill &= (np.abs(g.X) >= np.maximum(xo - 14.0, 0)) & sel & ~m.V
            zz = g.Z + 2.2 * np.abs(np.sin(g.X * 0.62))           # the back feathers go on in scalloped rows
            band = np.mod(zz, 4.6) / 4.6
            rows_ = paint_by_grid(m, h('2c4672'), (band < 0.36, C_B), (band < 0.14, h('a6dcf2')))
            m.add(fill, rows_[fill])


def stage3_shape(D, pose, shape):
    h = D.h
    F = FINE
    P = SHAPES[shape]
    donor = stage3(D, 'bare', 'v33')
    m = D.Duck(pitch=4.6 / F, ground=488.5, nose=603, vnose=950, xr=int(60 * F), yr=(-3, int(88 * F)), zr=int(116 * F))
    m.f = F
    g = Grid(m, F)
    X, Y, Z = g.X, g.Y, g.Z
    NAVY, MUS = D.NAVY, D.MUS
    WH = D.WH3
    SL_D, SL_L = h('4c6c98'), h('7c9ec4')
    dy, dz, hk = P['head']

    # ── legs ──
    for name, s in (('ll', -1), ('lr', 1)):                          # the toes as they are, moved inwards
        feet = np.zeros(donor.V.shape, bool)
        feet[:, :, :int(8 * F)] = True
        part = D.Duck(pitch=4.6 / F, ground=488.5, nose=603, vnose=950, xr=int(60 * F), yr=(-3, int(88 * F)),
                      zr=int(100 * F))
        part.V, part.C, part.G = donor.V & feet, donor.C, donor.G
        carry(D.GROUPS, part, m, F, (name,), (s * 10, 26, 0), (s * (10 - P['feet']), 26, 0))
        m.set_group(name)
        x = s * (10 - P['feet'])
        top, ky = {'A': (18, 28), 'B': (26, 28), 'C': (32, 28), 'D': (13, 27)}[shape]
        m.add(g.capsule((x, 27.5, 3), (x, 25.5, 9), 2.9, 2.4) & (m.z >= 0), D.OR3)
        m.add(g.capsule((x, 25.5, 9), (x * 0.95, ky, top), 2.3, 2.6), D.OR3 if top > 20 else D.OR3_D)
    m.set_group('body')
    for s in (-1, 1):
        if shape == 'A':                                             # knees out: an O of two strong thighs
            thigh = g.ell((s * 10.0, 28.5, 26), (5.4, 9.0, 10.5), 2.1) | g.capsule((s * 10.2, 29, 25), (s * 10, 27.5, 16), 4.3, 2.8)
            axis = ((s * 9.5, 33, 37), (s * 10, 26, 14))
        elif shape == 'B':
            thigh = g.ell((s * 7.4, 29, 26), (5.0, 6.6, 7.0), 2.1) | g.capsule((s * 7, 29, 25), (s * 7, 28, 19), 3.8, 2.8)
            axis = ((s * 7, 31, 34), (s * 7, 28, 18))
        elif shape == 'C':
            thigh = g.ell((s * 6.4, 28, 36), (4.4, 6.6, 9.0), 2.1) | g.capsule((s * 6.6, 28, 35), (s * 7, 28, 27), 3.8, 2.7)
            axis = ((s * 6, 31, 47), (s * 7, 28, 26))
        else:
            thigh = g.ell((s * 9.0, 27, 18), (6.4, 8.0, 7.0), 2.2)
            axis = ((s * 8, 29, 27), (s * 9, 26, 12))
        scales(g, thigh, axis[0], axis[1], 3.8, 8, (MUS, SL_L, SL_D))

    # ── trunk and neck ──
    if shape == 'D':
        torso = g.ell((0, 23.5, 34), (15.0, 15.0, 18.0), 2.3)
    else:
        torso = g.rounded(both(P['tf']), P['ts'], 2.3)
    m.add(torso, NAVY)
    m.paint(torso & (Z < {'A': 36, 'B': 40, 'C': 46, 'D': 30}[shape]), MUS)
    neck = {'A': g.capsule((0, 21, 55), (0, 20.5, 66), 6.2, 5.4),
            'B': g.capsule((0, 19, 51), (0, 16.5, 61), 6.6, 4.8) | g.capsule((0, 16.5, 61), (0, 18.5, 71), 4.8, 4.8),
            'C': g.capsule((0, 21, 66), (0, 19.5, 76), 5.6, 4.6),
            'D': g.capsule((0, 21, 46), (0, 20, 52), 7.5, 7.0)}[shape]
    m.add(neck, D.HEAD3)
    m.paint(neck & (Y <= 19), WH)
    c = P['chest']
    body = torso | neck
    throat = (Y < 19) & (np.abs(X) <= 5.0) & (Z > {'A': 50, 'B': 53, 'C': 61, 'D': 42}[shape])
    m.paint(body & throat, WH)
    plumage(D, m, View(g, **c), body, breast_sheet if shape == 'A' else None)
    ry, rz, rk = P['ruff']
    ruff(D, m, View(g, kx=rk, dz=rz, dy=ry), rk)

    # ── head, crest and tail taken over ──
    base = (0.0, 20.0, 60.0)
    carry(D.GROUPS, donor, m, F, ('head', 'jaw', 'crest'), base, (0.0, 20.0 + dy, 60.0 + dz), hk)
    rise = P['tail']
    carry(D.GROUPS, donor, m, F, ('tail',), (0, 0, 0), (0, 0, 0), 1.0,
          rise=lambda y: rise * np.clip((62.0 - y) / 29.0, 0, 1))

    # ── arms ──
    if shape == 'A':                                                 # arms of the sheet: bent, open curled claws
        for name, sd in (('al', -1), ('ar', 1)):
            m.set_group(name)
            up = (g.capsule((sd * 13.5, 25, 49), (sd * 22.5, 25, 40), 4.1, 4.7)
                  | g.ell((sd * 20.0, 24, 43.5), (4.8, 5.6, 5.6), 2.2))                       # biceps
            fore = (g.capsule((sd * 22.5, 25, 40), (sd * 25.6, 22.5, 32.5), 4.9, 5.3)
                    | g.capsule((sd * 25.6, 22.5, 32.5), (sd * 25.6, 20.5, 27.5), 5.2, 3.2))
            scales(g, up, (sd * 14, 25, 50), (sd * 23, 25, 39), 3.8, 8, (MUS, SL_L, SL_D))
            scales(g, fore, (sd * 22, 26, 43), (sd * 26, 20.5, 26), 3.8, 8, (MUS, SL_L, SL_D))
            talons(D, g, (sd * 26.0, 19.0, 26.5), sd)
            # three domed tiers with scalloped hems; the top line falls away from the neck
            cx, cy = sd * 15.0, 25.0
            th = np.arctan2(g.Y - cy, (X - cx) * sd)
            wav = 1.6 * np.abs(np.sin(th * 3.0))
            side = X * sd > 8
            dome = g.ell((cx + sd * 0.8, cy - 0.6, 48.4), (9.0, 9.4, 7.0), 2.2)
            fall = Z <= 56.5 - 0.55 * np.clip(np.abs(X) - 10.0, 0, None)
            top = dome & (Z >= 45.5 - wav) & side & fall
            m.add(top, NAVY)
            m.paint(top & (Z < 47.1 - wav), D.CY)
            low = 49.8 - 1.6 * np.abs(np.sin(th * 3.0 + np.pi / 6))
            tier = dilate(dome, 2) & (Z >= low) & (Z <= 52.6) & side & fall
            m.add(tier, NAVY)
            m.paint(tier & (Z < low + 1.4), D.CY)
            for z0, z1, y1 in ((37, 45.5, 35.5), (33, 37.5, 37.5), (30, 30, 35.5)):
                x0, x1 = sd * 28.0, sd * 33.5
                mid = ((x0 + x1) / 2, (24.0 + y1) / 2 + 1.0, (z0 + z1) / 2 - 0.8)
                ribbon(g, [(x0, 24.0, z0), mid, (x1, y1, z1)], [(0, 1.8), (0.6, 1.5), (1, 0.8)],
                       [(0, 2.2), (0.45, 2.5), (1, 0.5)],
                       lambda t, out, a: paint_by(len(t), D.C_L, ((np.abs(out) > 0.45) | (t > 0.8), WH)))

    # ── folded wings ──
    if pose == 'spread':
        sx = {'A': (0, 0), 'B': (3, -3), 'C': (1, 8), 'D': (1, -9)}[shape]
        spread_wing3(D, View(g, dy=sx[0], dz=sx[1]))
    elif pose == 'folded':
        flank_wing(D, g, **P['wing'])
    if pose == 'folded' and shape == 'C':                                                 # the wing is the arm: claws at its bend
        for name, s in (('wl', -1), ('wr', 1)):
            claw_hand(D, g, (s * 14.5, 17, 47), s, 0.75, name)
    if pose == 'folded' and shape == 'D':
        for name, s in (('wl', -1), ('wr', 1)):
            m.set_group(name)
            m.add(g.capsule((s * 17.5, 21, 34), (s * 15, 12, 30), 4.2, 3.4), NAVY)
            claw_hand(D, g, (s * 14, 10.5, 28.5), s, 0.95, name)
    m.anchor = {k: tuple(v * F for v in p) for k, p in dict(
        neck=(0, 20, 57), head=(0, 20, 61), hip=(0, 28, 26), jaw=(0, 11, 62), tail=(0, 40, 28), wl=(-12, 33, 57),
        wr=(12, 33, 57), ll=(-9, 28, 16), lr=(9, 28, 16), al=(-14, 24, 50), ar=(14, 24, 50), crest=(0, 20, 77)).items()}
    return m


def claw_hand(D, g, wrist, s, k, group=None):
    """An orange hand with three curled toes and a thumb, ending in dark claws; `k` scales it."""
    m = g.m
    if group:
        m.set_group(group)
    w = np.array(wrist, float)
    P = lambda x, y, z: tuple(w + np.array((s * x, y, z)) * k)
    m.add(g.ell(P(0, -0.5, 0), (3.8 * k, 3.8 * k, 3.8 * k), 2.2), D.OR3)
    for x in (-2.8, 0.2, 3.1):
        a, b, c, d = P(x * 0.6, -2, 0), P(x, -5.6, -1.2), P(x, -6.0, -4.4), P(x, -3.8, -5.6)
        m.add(g.capsule(a, b, 1.6 * k, 1.35 * k) | g.capsule(b, c, 1.35 * k, 1.2 * k), D.OR3)
        m.add(g.capsule(c, d, 1.15 * k, 0.6 * k), D.CLAW)
    m.add(g.capsule(P(-2.4, -0.5, -1), P(-3.6, -2.6, -4), 1.5 * k, 1.1 * k), D.OR3)
    m.add(g.capsule(P(-3.6, -2.6, -4), P(-2.4, -3.0, -5.6), 1.0 * k, 0.55 * k), D.CLAW)


def talons(D, g, wrist, side):
    """A raptor hand as on the reference: three thick toes curling down and in, the thumb curling against them, so
    that the open hook shows from the front; dark claws at the tips."""
    m = g.m
    w = np.array(wrist, float)

    def chain(points, radii, colour):
        k = 1.14                                                    # the whole hand, chunky like the reference
        radii = [r * k for r in radii]
        pts = [tuple(w + k * np.array((side * x, y, z))) for x, y, z in points]
        for i in range(len(pts) - 1):
            m.add(g.capsule(pts[i], pts[i + 1], radii[i], radii[i + 1]), colour)

    m.add(g.ell(tuple(w + np.array((side * 0.4, 0.2, -0.4))), (3.3, 4.3, 3.1), 2.2), D.OR3)
    for i, y in enumerate((-4.0, 0.2, 4.4)):
        chain(((0.6, y * 0.55, -1.2), (3.0, y, -3.8), (2.6, y * 1.05 - 0.4, -7.0)), (1.45, 1.2, 1.05),
              D.OR3 if i != 1 else D.OR3_D)
        chain(((2.6, y * 1.05 - 0.4, -7.0), (0.8, y * 1.05 - 1.2, -9.4), (-1.2, y * 1.05 - 1.6, -9.6)),
              (1.05, 0.85, 0.45), D.CLAW)
    chain(((-1.2, -2.2, -0.8), (-3.4, -4.0, -2.8), (-3.5, -4.4, -4.8)), (1.45, 1.2, 1.0), D.OR3_D)
    chain(((-3.5, -4.4, -4.8), (-2.2, -4.4, -6.4)), (1.0, 0.45), D.CLAW)
