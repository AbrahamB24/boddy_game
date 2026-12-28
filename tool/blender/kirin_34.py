"""The user's two three-quarter views per stage (docs/reference/kirin_s*_34.jpg: front-left | rear-left).
An orthographic camera is fitted to each half by silhouette overlap; the cubes it sees take their colour from it."""
import math
import numpy as np

DIRS = ('front', 'back', 'yp', 'yn', 'top', 'bot')
NORMAL = {'front': (1, 0, 0), 'back': (-1, 0, 0), 'yp': (0, 1, 0), 'yn': (0, -1, 0), 'top': (0, 0, 1), 'bot': (0, 0, -1)}
VIEWS = (45.0, 135.0)                    # start yaw of the left and the right half
ELEV = 30.0


def axes(yaw, elev):
    a, e = math.radians(yaw), math.radians(elev)
    f = -np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    r = np.cross(f, (0, 0, 1))
    r /= np.linalg.norm(r)
    return f, r, np.cross(r, f)


def splat(shape, u, v, rad):
    out = np.zeros(shape, bool)
    for a in range(-rad, rad + 1):
        for b in range(-rad, rad + 1):
            out[np.clip(v + b, 0, shape[0] - 1), np.clip(u + a, 0, shape[1] - 1)] = True
    return out


def fit(points, edge, msk, yaw, vox, elev=None):
    """elev given = both angles are locked, only scale and offset are searched."""
    def cover(p):
        f, r, up = axes(p[0], p[1])
        u = (points @ r * p[2] + p[3]).astype(int)
        v = (-(points @ up) * p[2] + p[4]).astype(int)
        m = splat(msk.shape, u, v, max(1, int(round(edge * p[2] * .62))))
        return (m & msk).sum() / max((m | msk).sum(), 1)

    f, r, up = axes(yaw, ELEV if elev is None else elev)
    pu, pv = points @ r, -(points @ up)
    ys, xs = np.nonzero(msk)
    s = (ys.max() - ys.min()) / (pv.max() - pv.min())
    p = [yaw, ELEV if elev is None else elev, s, (xs.min() + xs.max()) / 2 - (pu.min() + pu.max()) / 2 * s,
         (ys.min() + ys.max()) / 2 - (pv.min() + pv.max()) / 2 * s]
    best = cover(p)
    step = [8.0, 6.0, s * .06, 14.0, 14.0]
    for _ in range(6):
        moved = True
        while moved:
            moved = False
            for i in range(0 if elev is None else 2, 5):
                for sg in (1, -1):
                    q = list(p)
                    q[i] += sg * step[i]
                    sc = cover(q)
                    if sc > best + 1e-4:
                        p, best, moved = q, sc, True
        step = [x * .5 for x in step]
    return p, best


def sample(m, cells, img, mask_of, shade, skip_cube, rouge_fix):
    """Colour per cube (un-shaded) from whichever half sees it best; returns (colours, have, cameras)."""
    I, J, K = cells
    V = m.V / 100
    occ = m.part > 0
    centre = np.stack([(560 - (m.s0 + (I + .5) * m.V)) / 100, (J + .5 - m.ny / 2) * V, (K + .5) * V], axis=1)
    pad = np.pad(occ, 1)
    exposed = {}
    for d in DIRS:
        n = NORMAL[d]
        exposed[d] = ~pad[I + 1 - n[0], J + 1 + n[1], K + 1 + n[2]]     # grid i runs against world x
    surface = np.zeros(len(I), bool)
    for d in DIRS:
        surface |= exposed[d]
    pts = centre[surface][::2]

    colour = np.zeros((len(I), 3), np.float32)
    weight = np.zeros(len(I), np.float32)
    cams = []
    half = img.shape[1] // 2
    for side, yaw in enumerate(VIEWS):
        pic = img[:, side * half:(side + 1) * half, :3]
        msk, _ = mask_of(pic)
        p, iou = fit(pts, V, msk, yaw, V)
        cams.append(dict(yaw=p[0], elev=p[1], s=p[2], tx=p[3], ty=p[4], iou=iou, side=side))
        print('  3/4 view %d: yaw %.1f elev %.1f scale %.1f IoU %.3f' % (side, p[0], p[1], p[2], iou))
        core = msk.copy()
        for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            core &= np.roll(msk, (a, b), (0, 1))
        pic, core = rouge_fix(pic.copy(), core, msk)
        f, r, up = axes(p[0], p[1])
        faces = []
        for d in DIRS:
            n = np.array(NORMAL[d], float)
            facing = -(n @ f)
            if facing <= .05:
                continue
            idx = np.nonzero(exposed[d])[0]
            c = centre[idx] + n * V / 2
            faces.append((d, idx, (c @ r * p[2] + p[3]).astype(int), (-(c @ up) * p[2] + p[4]).astype(int),
                          c @ f, facing))
        rad = max(1, int(round(V * p[2] * .5)))
        z = np.full(msk.shape, np.inf, np.float32)
        for d, idx, u, v, depth, facing in faces:
            for a in range(-rad, rad + 1):
                for b in range(-rad, rad + 1):
                    np.minimum.at(z, (np.clip(v + b, 0, z.shape[0] - 1), np.clip(u + a, 0, z.shape[1] - 1)), depth)
        for d, idx, u, v, depth, facing in faces:
            uu = np.clip(u, 1, pic.shape[1] - 2)
            vv = np.clip(v, 1, pic.shape[0] - 2)
            ok = (depth <= z[vv, uu] + V * 1.5) & core[vv, uu] & ~skip_cube[idx]
            if not ok.any():
                continue
            c = np.median(np.stack([pic[vv[ok] + a, uu[ok] + b] for a in (-1, 0, 1) for b in (-1, 0, 1)]), axis=0)
            albedo = np.clip(c / shade[d], 0, 1)
            sel = idx[ok]
            np.add.at(colour, sel, albedo * facing)
            np.add.at(weight, sel, facing)
    have = weight > 0
    colour[have] /= weight[have][:, None]
    return colour, have, cams


def camera(c, w=672, h=756):
    """Arguments for shoot(): the fitted camera of one half, in the renderer's units."""
    f, r, up = axes(c['yaw'], c['elev'])
    tgt = r * ((w / 2 - c['tx']) / c['s']) + up * ((c['ty'] - h / 2) / c['s'])
    return tuple(tgt), tuple(f), (0, 0, 1), (w + .01) / c['s'] * 100, (h + .01) / c['s'] * 100, 2 * c['s'] / 100
