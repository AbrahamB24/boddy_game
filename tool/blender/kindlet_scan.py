"""Test (2026-12-27): Kindlet read voxel by voxel from the reference sheet s<N>_plan.jpg instead of built from shapes.

    blender --background --python tool/blender/kindlet_scan.py -- OUTDIR [stage=3]

The sheet holds four orthographic views (front, side, back, top). Each is cut into its voxel grid (cell = PITCH
pixels, median colour); the body is the intersection of the silhouettes with rounded cross-sections, and every
surface voxel takes the colour of the view that looks at it most directly. Writes OUTDIR/s<N>_scan.png.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kindlet as k  # noqa: E402

PITCH = 6.3
COLOURS = 22
STAGE = int(k.ARGS[1]) if len(k.ARGS) > 1 else 3


def cells(img, box, nx, ny):
    """Grid of (occupied, median colour) over the figure's bounding box; row 0 = top."""
    fg, rgb = box
    ys, xs = np.nonzero(fg)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    occ, col = np.zeros((nx, ny), bool), np.zeros((nx, ny, 3), np.float32)
    for i in range(nx):
        for j in range(ny):
            ax, bx = x0 + (x1 - x0) * (i + .22) / nx, x0 + (x1 - x0) * (i + .78) / nx
            ay, by = y0 + (y1 - y0) * (j + .22) / ny, y0 + (y1 - y0) * (j + .78) / ny
            sel = (slice(int(ay), max(int(by), int(ay) + 1)), slice(int(ax), max(int(bx), int(ax) + 1)))
            m = fg[sel]
            if m.mean() >= .5:
                occ[i, j] = True
                col[i, j] = np.median(rgb[sel][m], axis=0)
    return occ, col


def views():
    a = k.pixels(f'{k.REF}/s{STAGE}_plan.jpg')[..., :3]
    h, w = a.shape[:2]
    fg = ~((a[..., 0] > .62) & (a[..., 2] > .62) & (a[..., 1] < .4))
    cut = {}
    for name, ys, xs in (('front', (0, h // 2), (0, w // 2)), ('side', (0, h // 2), (w // 2, w)),
                         ('back', (h // 2, h), (0, w // 2)), ('top', (h // 2, h), (w // 2, w))):
        cut[name] = (fg[ys[0]:ys[1], xs[0]:xs[1]], a[ys[0]:ys[1], xs[0]:xs[1]])

    def size(name):
        ys, xs = np.nonzero(cut[name][0])
        return xs.max() - xs.min() + 1, ys.max() - ys.min() + 1

    nx = round(size('front')[0] / PITCH)
    nz = round(size('front')[1] / PITCH)
    ny = round(size('side')[0] / PITCH)
    out = {}
    o, c = cells('front', cut['front'], nx, nz)                 # (x, z) with z up
    out['front'] = o[:, ::-1], c[:, ::-1]
    o, c = cells('side', cut['side'], ny, nz)                   # faces left: column 0 = the nose = small y
    out['side'] = o[:, ::-1], c[:, ::-1]
    o, c = cells('back', cut['back'], nx, nz)                   # seen from behind: mirrored
    out['back'] = o[::-1, ::-1], c[::-1, ::-1]
    o, c = cells('top', cut['top'], nx, ny)                     # head at the bottom of the picture
    out['top'] = o[:, ::-1], c[:, ::-1]
    return out, (nx, ny, nz)


def runs(V, axis):
    """For every filled voxel: its offset from the middle of its run along `axis`, as a share of the half length."""
    out = np.zeros(V.shape, np.float32)
    B, O = np.moveaxis(V, axis, 0), np.moveaxis(out, axis, 0)
    for a in range(B.shape[1]):
        for b in range(B.shape[2]):
            line = B[:, a, b]
            i = 0
            while i < len(line):
                if not line[i]:
                    i += 1
                    continue
                j = i
                while j < len(line) and line[j]:
                    j += 1
                mid, half = (i + j - 1) / 2, (j - i) / 2
                O[i:j, a, b] = np.abs(np.arange(i, j) - mid) / half
                i = j
    return out


# the figure in parts, so each keeps its own cross-section: depth rows y (0 = nose), heights z, distance from the
# middle |dx| (all in voxels of the S3 sheet) and the roundness n (2 = ellipse, big = box)
PARTS = {
    'head': dict(y=(0, 23), z=(31, 49), dx=(0, 13), n=3.2),
    'ears': dict(y=(10, 17), z=(45, 54), dx=(7, 15), n=6),
    'mane': dict(y=(9, 42), z=(37, 60), dx=(0, 9), n=2.0),
    'pauldron': dict(y=(14, 31), z=(22, 41), dx=(11, 23), n=2.6),
    'body': dict(y=(12, 55), z=(14, 38), dx=(0, 14), n=2.6),
    'neck': dict(y=(12, 28), z=(28, 44), dx=(0, 11), n=2.4),
    'tail_root': dict(y=(51, 67), z=(21, 40), dx=(0, 6), n=2.2),
    'tail': dict(y=(60, 75), z=(30, 60), dx=(0, 7), n=2.4),
    'front_legs': dict(y=(9, 28), z=(0, 23), dx=(6, 18), n=3.0),
    'hind_legs': dict(y=(40, 58), z=(0, 24), dx=(6, 18), n=3.0),
}


def hull(v, dims):
    nx, ny, nz = dims
    F, B, S, T = v['front'][0], v['back'][0], v['side'][0], v['top'][0]
    A = F | B
    A = A | A[::-1]
    T = T | T[::-1]
    full = A[:, None, :] & S[None, :, :] & T[:, :, None]
    xs, ys, zs = np.meshgrid(np.arange(nx), np.arange(ny), np.arange(nz), indexing='ij')
    dx = np.abs(xs - (nx - 1) / 2)
    V = np.zeros(full.shape, bool)
    for p in PARTS.values():
        box = ((ys >= p['y'][0]) & (ys < p['y'][1]) & (zs >= p['z'][0]) & (zs < p['z'][1])
               & (dx >= p['dx'][0] - .5) & (dx <= p['dx'][1]))
        P = full & box
        rx, ry, rz = runs(P, 0), runs(P, 1), runs(P, 2)
        n = p['n']
        V |= P & (rx ** n + rz ** n <= 1.15) & (rx ** n + ry ** n <= 1.25)
    return V


def first_hit(V, axis, reverse):
    a = np.flip(V, axis) if reverse else V
    hit = a & (np.cumsum(a, axis) == 1)
    return np.flip(hit, axis) if reverse else hit


def colour(V, v, dims):
    nx, ny, nz = dims
    pad = np.pad(V, 2).astype(np.float32)
    soft = sum(np.roll(pad, (i, j, l), (0, 1, 2)) for i in (-1, 0, 1) for j in (-1, 0, 1) for l in (-1, 0, 1)) / 27
    normal = np.stack([-np.gradient(soft, axis=i)[2:-2, 2:-2, 2:-2] for i in range(3)], -1)
    best = np.full(V.shape, -9.0, np.float32)
    C = np.zeros(V.shape + (3,), np.float32)
    done = np.zeros(V.shape, bool)
    sources = (('front', 1, False, (0, -1, 0), .06), ('side', 0, False, (-1, 0, 0), 0), ('side', 0, True, (1, 0, 0), 0),
               ('back', 1, True, (0, 1, 0), 0), ('top', 2, True, (0, 0, 1), -.02))
    for name, axis, reverse, d, bias in sources:
        occ, col = v[name]
        hit = first_hit(V, axis, reverse)
        if name == 'front':
            sheet, seen = col[:, None, :, :], occ[:, None, :]
        elif name == 'back':
            sheet, seen = col[:, None, :, :], occ[:, None, :]
        elif name == 'side':
            sheet, seen = col[None, :, :, :], occ[None, :, :]
        else:
            sheet, seen = col[:, :, None, :], occ[:, :, None]
        sheet = np.broadcast_to(sheet, V.shape + (3,))
        score = normal @ np.array(d, np.float32) + bias
        take = hit & np.broadcast_to(seen, V.shape) & (score > best)
        C[take] = sheet[take]
        best[take] = score[take]
        done |= take
    # voxels no view sees: the colour of the nearest one that has it
    while True:
        todo = V & ~done
        if not todo.any():
            break
        grown = False
        for axis in (0, 1, 2):
            for step in (1, -1):
                near = np.roll(done, step, axis) & todo
                if near.any():
                    C[near] = np.roll(C, step, axis)[near]
                    done |= near
                    todo &= ~near
                    grown = True
        if not grown:
            break
    return C


def palette(v):
    """One small palette from the sheet (k-means), so the surfaces stay calm and clean."""
    px = np.concatenate([col[occ] for occ, col in v.values()])
    order = np.argsort(px @ np.array((.3, .59, .11), np.float32))
    centres = px[order[np.linspace(0, len(px) - 1, COLOURS).astype(int)]].copy()
    for _ in range(25):
        idx = ((px[:, None] - centres[None]) ** 2).sum(-1).argmin(1)
        for i in range(COLOURS):
            if (idx == i).any():
                centres[i] = px[idx == i].mean(0)
    return centres


def main():
    v, dims = views()
    pal = palette(v)
    for name, (occ, col) in v.items():
        col[occ] = pal[((col[occ][:, None] - pal[None]) ** 2).sum(-1).argmin(1)]
    V = hull(v, dims)
    C = colour(V, v, dims)
    print('grid', dims, 'voxels', int(V.sum()), flush=True)
    me, span, height = k.mesh(None, V=V, col=C, claws=[])
    stil = k.pixels(f'{k.REF}/s{STAGE}_stil.jpg')
    H, W = stil.shape[:2]
    bg = stil[5, 5, :3]
    fg = np.abs(stil[..., :3] - bg).sum(2) > .14
    half = [k.bbox(fg[:, :W // 2]), k.bbox(fg[:, W // 2:])]
    centres = [(half[0][0] + half[0][1]) / 2, (half[1][0] + half[1][1]) / 2 + W // 2]
    turns = [[-40, -.25], [-136, .25]]
    scale, lift = 190.0, height * .45
    os.makedirs(k.OUT, exist_ok=True)
    tmp = f'{k.OUT}/_scan.png'
    for attempt in range(3):                # match size and place of the reference figures, like kindlet.run
        k.render(me, span, height, tmp, (W, H), turns, scale, lift)
        r = k.pixels(tmp)
        a = r[..., 3] > .5
        mine = [k.bbox(a[:, :W // 2]), k.bbox(a[:, W // 2:])]
        if attempt == 2:
            break
        f = (half[0][3] - half[0][2]) / (mine[0][3] - mine[0][2])
        px = scale / W
        dy = (half[0][2] + half[0][3]) / 2 - (mine[0][2] + mine[0][3]) / 2
        for i in range(2):
            now = (mine[i][0] + mine[i][1]) / 2 + (W // 2 if i else 0)
            off = (now - W / 2) * px
            want = (centres[i] - W / 2) * px / f
            turns[i][1] = (turns[i][1] * scale + want - off) / (scale / f)
        lift += dy * px / math.cos(math.radians(28))
        lift -= (H / 2 - (half[0][2] + half[0][3]) / 2) * px * (1 / f - 1) / math.cos(math.radians(28))
        scale /= f
    out = r[..., :3] * r[..., 3:] + bg * (1 - r[..., 3:])
    k.save(f'{k.OUT}/s{STAGE}_scan.png', out)
    os.remove(tmp)


main()
