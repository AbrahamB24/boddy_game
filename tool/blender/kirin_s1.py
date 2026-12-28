"""Blossom kirin, Stufe 1 (s0), rebuilt as a real 3D voxel model in the style of the user's picture
(docs/reference/kirin_s1_34.jpg). Sizes read from the orthographic sheet kirin_s1.jpg, 6 sheet px = 1 voxel.
Eyes follow the picture, no blush.

blender --background --factory-startup --python tool/blender/kirin_s1.py -- --out <abs dir>
"""
import bpy, sys, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kirin as K
import kirin_34

U = 0.06                                   # world units per voxel
X0, X1, Y0, Y1, Z1 = -44, 24, -22, 22, 54
X, Y, Z = np.meshgrid(np.arange(X0, X1) + .5, np.arange(Y0, Y1) + .5, np.arange(Z1) + .5, indexing='ij')

GREEN, GREEN_L, GREEN_D = (138, 170, 70), (162, 188, 84), (112, 146, 56)
LEAF, LEAF_L, LEAF_D = (90, 158, 62), (122, 184, 74), (58, 118, 46)
CREAM, CREAM_D = (234, 214, 152), (212, 188, 122)
GOLD, GOLD_L, GOLD_D = (238, 190, 68), (248, 214, 102), (208, 138, 40)
EYE, EYE_R, NOSE = (30, 24, 16), (96, 80, 28), (86, 112, 40)

occ = np.zeros(X.shape, bool)
col = np.zeros(X.shape + (3,), np.float32)
part = np.zeros(X.shape, np.int16)
_n = [0]


def add(mask, colour):
    _n[0] += 1
    occ[mask] = True
    col[mask] = colour
    part[mask] = _n[0]
    return mask


def paint(mask, colour):
    col[mask & occ] = colour


def ball(c, r, n=2.0):
    """Superellipsoid; n > 2 is boxier."""
    return (np.abs((X - c[0]) / r[0]) ** n + np.abs((Y - c[1]) / r[1]) ** n + np.abs((Z - c[2]) / r[2]) ** n) <= 1


def blade(base, tip, width, colour, edge=None, vein=None, th=1.3, peak=.45, up=(0, 0, 1), outline=None):
    """A flat pointed petal / leaf from base to tip; `up` is roughly its face normal."""
    b, t = np.array(base, float), np.array(tip, float)
    a = t - b
    ln = np.linalg.norm(a)
    a /= ln
    side = np.cross(up, a)
    side /= np.linalg.norm(side)
    nrm = np.cross(a, side)
    p = np.stack([X - b[0], Y - b[1], Z - b[2]], axis=-1)
    u, v, w = p @ a / ln, p @ side, p @ nrm
    half = width / 2 * np.where(u < peak, .55 + .45 * u / peak, 1 - ((u - peak) / (1 - peak)) ** 1.4)
    m = (u >= 0) & (u <= 1) & (np.abs(v) <= half) & (np.abs(w) <= th / 2 + .25)
    add(m, colour)
    if edge is not None:
        paint(m & (np.abs(v) > half - 1.1) & (u > .35), edge)
        if outline is not None:
            paint(m & (np.abs(v) > half - 1.0) & (u <= .6), outline)
    if vein is not None:
        paint(m & (np.abs(v) < .8) & (u < .6), vein)
    return m


def tube(pts, radii, colour):
    m = np.zeros(X.shape, bool)
    for (p0, r0), (p1, r1) in zip(zip(pts, radii), zip(pts[1:], radii[1:])):
        a, b = np.array(p0, float), np.array(p1, float)
        d = b - a
        p = np.stack([X - a[0], Y - a[1], Z - a[2]], axis=-1)
        h = np.clip(p @ d / (d @ d), 0, 1)
        m |= np.linalg.norm(p - h[..., None] * d, axis=-1) <= r0 + (r1 - r0) * h
    return add(m, colour)


def blotches(mask, colour, spots):
    """The soft lighter / darker pixel patches on the fur."""
    for c, r in spots:
        for sy in (-1, 1):
            paint(mask & ball((c[0], c[1] * sy, c[2]), r, 3), colour)


def build():
    # ── legs ──
    for x, hip in ((6.5, False), (-14, True)):
        for sy in (-1, 1):
            leg = add(ball((x, 7 * sy, 6), (3.9, 3.7, 7.5), 3.2), GREEN)
            add(ball((x + 1.2, 7 * sy, 1.6), (4.8, 3.9, 2.2), 4), GREEN)
            toes = (Z < 2.4) & (X > x + 3.4) & (np.abs(Y - 7 * sy) < 3.6)
            add(toes & (np.abs(Y - 7 * sy) % 2.5 > .6) & (X < x + 6.6), CREAM_D)
            paint(leg & (X < x - 1.5), GREEN_D)

    # ── body ──
    body = add(ball((-4, 0, 14.5), (15.5, 10, 9), 2.5), GREEN)
    body |= add(ball((-12, 0, 15.8), (9.5, 10.6, 8.6), 2.3), GREEN)
    body = occ & ball((-5.5, 0, 14.8), (18, 11.5, 10.2), 3)
    paint(body & (Z < 10.5), CREAM)
    paint(body & (Z < 7.6), CREAM_D)
    paint(body & (X > 5) & (np.abs(Y) < 6.6 - np.maximum(0, Z - 14) * .5) & (Z < 19), CREAM)
    blotches(body & (Z > 13), GREEN_L, [((-2, 9, 18), (4, 3, 2)), ((-7, 10, 13), (3, 2.5, 2.5)),
                                        ((-6, 3, 23), (4, 3, 2)), ((-14, 6, 20), (3, 2.5, 2.5))])
    blotches(body & (Z > 10.5), GREEN_D, [((-4, 10, 12), (2.5, 2.5, 1.6)), ((-11, 3, 23), (2, 2, 2))])

    # shoulder and hip plates
    for x, z, r in ((5.5, 10.5, 5.6), (-13.5, 12, 6.6)):
        for sy in (-1, 1):
            pl = add(ball((x, 9 * sy, z), (r, 2.6, r * 1.05), 2.4), GREEN)
            paint(pl & ball((x + 1, 11 * sy, z + 2), (2.6, 3, 2.2), 2.5), GREEN_L)

    # ── head ──
    head = add(ball((8.5, 0, 33), (11.6, 12.6, 11.4), 2.6) & (X < 18.6), GREEN)
    for sy in (-1, 1):                                                        # round cheek plates
        pl = add(ball((7.5, 11.5 * sy, 30.5), (6, 2.3, 6.4), 2.2), GREEN)
        paint(pl & ball((8.5, 13 * sy, 32.5), (3, 3, 3), 2), GREEN_L)
    blotches(head & (Z > 39), GREEN_L, [((12.5, 4, 43), (3.5, 2.5, 2.5)), ((3, 7.5, 42), (3, 3, 3))])
    blotches(head, GREEN_D, [((-2, 6, 35.5), (3, 4, 2.5))])

    # face mask: cream with a green widow's peak
    ay = np.abs(Y)
    top = 38.2 - np.maximum(0, 2.8 - ay) * 1.7 - np.maximum(0, ay - 7) * 1.25
    face = head & (X > 13.5) & (ay < 10.2) & (Z < top) & (Z > 21.5 + np.maximum(0, ay - 6.5) * .9)
    paint(face, CREAM)
    paint(face & (Z < 23.9), CREAM_D)

    # muzzle, nose, mouth
    muz = add(ball((18.5, 0, 26.3), (3.2, 5, 3.5), 3.5) & (X > 18.6), CREAM)
    front = np.zeros(X.shape, bool)                                           # the frontmost voxel of every column
    last = (X1 - X0 - 1) - np.argmax(occ[::-1], axis=0)
    for d in (0, 1):
        front[np.clip(last - d, 0, None), np.arange(Y1 - Y0)[:, None], np.arange(Z1)[None, :]] = True
    front &= occ & (X > 16)
    paint(front & (ay < 2.1) & (Z > 27.5) & (Z < 29.1), NOSE)
    paint(front & (ay < 1.1) & (Z > 26.5) & (Z <= 27.5), NOSE)
    for y, z in ((.5, 25.5), (.5, 24.5), (1.5, 23.5), (2.5, 23.5), (3.5, 24.5)):    # little cat mouth
        paint(front & (np.abs(ay - y) < .6) & (np.abs(Z - z) < .6), NOSE)

    # eyes: dark, olive rim below, one white highlight (same side on both, as in the picture)
    for sy in (-1, 1):
        dy, dz = Y - 6.3 * sy, Z - 32
        eye = front & (np.abs(dy / 2.9) ** 2.6 + np.abs(dz / 3.6) ** 2.6 <= 1)
        paint(eye, EYE_R)
        paint(eye & (np.abs(dy) < 1.9) & (dz > -1.6) & (dz < 2.6), EYE)
        paint(eye & (dy > -1.6) & (dy < .4) & (dz > .4) & (dz < 2.4), (255, 255, 255))

    # ears
    for sy in (-1, 1):
        for i in range(10):
            z = 40 + i
            half = max(1.2, 5.2 - i * .5)
            cy = (8.8 + i * .25) * sy
            m = (np.abs(Z - z - .5) < .5) & (np.abs(Y - cy) <= half) & (np.abs(X - 8) <= 2.6 - i * .12)
            add(m, GREEN)
            paint(m & (X > 8) & (np.abs(Y - cy) < half - 1.4) & (i > 0) & (i < 8), LEAF_D)

    # ── sprout on the head ──
    tube([(7, 0, 43), (7, 0, 49)], [1.0, .9], LEAF)
    for sy in (-1, 1):
        blade((7, 1.2 * sy, 48.5), (7, 10 * sy, 52), 4.6, LEAF, edge=LEAF_L, vein=LEAF_D, th=1.0, up=(1, 0, .15))

    # ── petal collar: a tilted ring, low on the chest and high on the back ──
    cx, cz = 6, 20
    neck = add(ball((7, 0, 20), (7.4, 8.4, 5.5), 2.4), GREEN)                     # carries the petals
    paint(neck & (X > 8) & (np.abs(Y) < 5.5), CREAM)
    for i, ang in enumerate((0, 45, 90, 132, 166, 194, 228, 270, 315)):
        a = np.radians(ang)
        ca, sa = np.cos(a), np.sin(a)
        base = (cx + 7.5 * ca, 7.5 * sa, cz - 2.5 * ca + 1.5)
        tip = (cx + 15.5 * ca, 18.5 * sa, cz - 9 * ca + (i % 2) * 2.4 - 2.6)
        up = (ca * .75 + .1, sa * .75, .68)
        blade(base, tip, 8.6, GOLD if i % 2 == 0 else (226, 172, 54), edge=GOLD_L, vein=GOLD_D, th=1.4, up=up,
              outline=(196, 128, 36))

    # ── tail with three leaves ──
    tube([(-20, 0, 16), (-25, 0, 16), (-29, 0, 18), (-31.5, 0, 21)], [1.9, 1.5, 1.2, 1.1], GREEN)
    for tip, w in (((-30, 0, 34), 3.6), ((-40, 0, 25), 3.4), ((-27, 6, 28), 3.0)):
        blade((-31.5, 0, 20.5), tip, w, LEAF, edge=LEAF_L, vein=LEAF_D, th=2.0, up=(0, 1, 0))


# ── mesh with per-corner ambient occlusion ───────────────────────────────────────────────────
SHADE = {(1, 0, 0): .97, (-1, 0, 0): .82, (0, 1, 0): .83, (0, -1, 0): .9, (0, 0, 1): 1.1, (0, 0, -1): .66}


def mesh():
    pad = np.pad(occ, 2)
    I, J, Kk = np.nonzero(occ)
    verts, colors = [], []
    for n, shade in SHADE.items():
        ax = [abs(v) for v in n].index(1)
        u, v = [a for a in (0, 1, 2) if a != ax]
        sel = ~pad[I + 2 + n[0], J + 2 + n[1], Kk + 2 + n[2]]
        cells = np.stack([I[sel], J[sel], Kk[sel]], axis=1)
        order = ((0, 0), (1, 0), (1, 1), (0, 1))
        if (n[ax] > 0) == (ax == 1):                    # keep the winding outward
            order = order[::-1]
        for cu, cv in order:
            off = np.zeros(3)
            off[ax] = 1 if n[ax] > 0 else 0
            off[u], off[v] = cu, cv

            def solid(du, dv):
                q = cells + 2 + np.array(n)
                q[:, u] += du
                q[:, v] += dv
                return pad[q[:, 0], q[:, 1], q[:, 2]]
            s1, s2 = solid(2 * cu - 1, 0), solid(0, 2 * cv - 1)
            corner = solid(2 * cu - 1, 2 * cv - 1)
            ao = 3 - (s1.astype(int) + s2 + corner)
            ao[s1 & s2] = 0
            light = np.array([.66, .79, .91, 1.0])[ao] * shade
            verts.append((cells + off + (X0, Y0, 0)) * U)
            colors.append(np.clip(col[cells[:, 0], cells[:, 1], cells[:, 2]] / 255 * light[:, None], 0, 1))
    # (faces, 4 corners) per direction
    out_v, out_c, k = [], [], 0
    for _ in SHADE:
        out_v.append(np.stack(verts[k:k + 4], axis=1).reshape(-1, 3))
        out_c.append(np.stack(colors[k:k + 4], axis=1).reshape(-1, 3))
        k += 4
    verts, colors = np.concatenate(out_v), np.concatenate(out_c)
    me = bpy.data.meshes.new('kirin')
    me.from_pydata(verts.tolist(), [], np.arange(len(verts)).reshape(-1, 4).tolist())
    lin = np.where(colors <= .04045, colors / 12.92, ((colors + .055) / 1.055) ** 2.4)
    at = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', np.c_[lin, np.ones(len(lin))].astype(np.float32).ravel())
    bpy.context.collection.objects.link(bpy.data.objects.new('kirin', me))


def main(out):
    build()
    comps = K.components(occ)
    for c in comps[1:]:
        print('FLOATING', len(c), 'voxels near', np.mean(c, axis=0) + (X0, Y0, 0))
    print('voxels', int(occ.sum()), 'loose pieces', len(comps) - 1)

    sc, co = K.setup()
    mesh()
    ref = K.load_rgb(os.path.join(K.REF, 'kirin_s1_34.jpg'))[..., :3]
    bg = K.mask_of(ref)[1]
    half, h = ref.shape[1] // 2, ref.shape[0]
    pad = np.pad(occ, 1)
    surf = occ & ~(pad[2:, 1:-1, 1:-1] & pad[:-2, 1:-1, 1:-1] & pad[1:-1, 2:, 1:-1] & pad[1:-1, :-2, 1:-1]
                   & pad[1:-1, 1:-1, 2:] & pad[1:-1, 1:-1, :-2])
    pts = np.stack([X[surf], Y[surf], Z[surf]], axis=1) * U
    mine = []
    for side, yaw in enumerate(kirin_34.VIEWS):
        msk, _ = K.mask_of(ref[:, side * half:(side + 1) * half])
        p, iou = kirin_34.fit(pts, U, msk, (37, 132)[side], U, elev=29)
        print('view %d: yaw %.1f elev %.1f IoU %.3f' % (side, p[0], p[1], iou))
        c = dict(yaw=p[0], elev=p[1], s=p[2], tx=p[3], ty=p[4])
        tgt, fwd, up, w, hh, px = kirin_34.camera(c, half, h)
        path = os.path.join(out, 'view%d.png' % side)
        K.shoot(sc, co, path, tgt, fwd, up, w, hh, px)
        mine.append(K.over(K.load_rgb(path), bg))
    mine = np.concatenate(mine, axis=1)
    K.save_rgb(os.path.join(out, 'modell.png'), mine)
    K.save_rgb(os.path.join(out, 'vergleich.png'),
               np.concatenate([ref[:, :half * 2].repeat(2, 0).repeat(2, 1), mine], axis=0))

    # straight views
    row = []
    for name, d in (('front', (-1, 0, 0)), ('side', (0, -1, 0)), ('back', (1, 0, 0))):
        path = os.path.join(out, name + '.png')
        tx = -7 * U if name == 'side' else 0
        K.shoot(sc, co, path, (tx, 0, 26 * U), d, (0, 0, 1), 380, 340, 2)
        row.append(K.over(K.load_rgb(path), bg))
    K.save_rgb(os.path.join(out, 'ansichten.png'), np.concatenate(row, axis=1))


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = dict(zip(argv[::2], argv[1::2]))
    out = os.path.abspath(opt.get('--out', os.path.join(HERE, '..', '..', 'docs', 'renders', 'monsters', 'kirin_neu')))
    os.makedirs(out, exist_ok=True)
    main(out)
