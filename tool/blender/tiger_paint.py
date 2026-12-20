"""Projection painting for the fire tiger: stripes, cream belly/muzzle/paws and fur tones are taken from the user's sheet.

Used by tiger.py (`--paint`). paint(ob, st) after tw.voxelise():
  1. each sheet view (front, back, side) is registered to the model by a silhouette-IoU search (scale + shift),
  2. every voxel face looks at the sheet pixel its (smoothed) normal axis sees (+-x front/back, +-y side, +z side), hidden faces = fur,
  3. the sampled colour is snapped to a tiny palette (fur / stripe / cream) -> flat voxel colours, no mush,
  4. own materials stay: eyes, ears, nose, fangs, flames (modelled by hand).
"""
import os
from collections import deque

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, '..', '..', 'docs', 'reference', 'tiger_sheet.jpg')
BANDS = {0: (38, 232), 1: (262, 472), 2: (500, 728)}
COLS = {'front': (50, 270), 'side': (660, 1110), 'back': (1120, 1310)}
FACES_LEFT = {0: True, 1: True, 2: False}            # sheet side view: head on the left (stages 1, 2) or right (stage 3)
KEEP = {'dark', 'white', 'eyewhite', 'brow', 'ear', 'nose', 'fang', 'flame', 'flame2', 'flame3', 'flame4', 'muzzle', 'cheek', 'belly', 'paw', 'paw2'}
LIN = 2.2
RES = 150.0                                          # model raster: pixels per world unit
MAJ = int(os.environ.get('TIGER_MAJ', 0))                      # majority-filter passes (0 = keep thin stripes)

_sheet = None


def sheet_px():
    global _sheet
    if _sheet is None:
        img = bpy.data.images.load(SHEET)
        w, h = img.size
        _sheet = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3] * 255.0
    return _sheet


def largest(m):
    h, w = m.shape
    seen = np.zeros_like(m)
    best = None
    for y in range(h):
        for x in range(w):
            if m[y, x] and not seen[y, x]:
                comp = [(y, x)]
                seen[y, x] = True
                dq = deque([(y, x)])
                while dq:
                    cy, cx = dq.popleft()
                    for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            comp.append((ny, nx))
                            dq.append((ny, nx))
                if best is None or len(comp) > len(best):
                    best = comp
    out = np.zeros_like(m)
    for y, x in best:
        out[y, x] = True
    return out


def fill_outside(rgb, m, passes=10):
    """Colour of the nearest inside pixel for every outside pixel (so a slightly misregistered sample still gets a tiger colour)."""
    out = rgb.copy()
    have = m.copy()
    for _ in range(passes):
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(have, dy, 0), dx, 1)
            sc = np.roll(np.roll(out, dy, 0), dx, 1)
            new = sh & ~have
            out[new] = sc[new]
            have |= new
    return out


def load_views(st):
    px = sheet_px()
    y0, y1 = BANDS[st]
    V = {}
    for name, (x0, x1) in COLS.items():
        reg = px[y0:y1, x0:x1]
        mx, mn = reg.max(axis=2), reg.min(axis=2)
        lum = reg @ np.array([.3, .59, .11])
        m = largest(((mx - mn) > 38) | (lum > 110))
        V[name] = (reg, m, fill_outside(reg, m))
    return V


def model_points(me):
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', co)
    return co.reshape(n, 3)


def raster(a, z, amin, zmax):
    """Silhouette of the points as a closed boolean image: columns = a, rows = zmax - z."""
    j = ((a - amin) * RES).astype(int)
    i = ((zmax - z) * RES).astype(int)
    h, w = i.max() + 3, j.max() + 3
    m = np.zeros((h, w), bool)
    m[i, j] = True
    for _ in range(2):
        d = m.copy()
        d[1:] |= m[:-1]
        d[:-1] |= m[1:]
        d[:, 1:] |= m[:, :-1]
        d[:, :-1] |= m[:, 1:]
        m = d
    e = m.copy()
    for _ in range(1):
        e[1:] &= m[:-1]
        e[:-1] &= m[1:]
        e[:, 1:] &= m[:, :-1]
        e[:, :-1] &= m[:, 1:]
    return m


def register(A, M):
    """Find sc, tx, ty so that M (model raster) scaled by sc and shifted covers the sheet mask A best (IoU)."""
    ys, xs = np.where(M)
    hA, wA = A.shape
    hM = ys.max() - ys.min() + 1
    sc0 = (np.where(A)[0].max() - np.where(A)[0].min() + 1) / hM
    Ay0, Ax0 = np.where(A)[0].min(), np.where(A)[1].min()
    cnt = A.sum()

    def iou(sc, tx, ty):
        i = (ty + sc * ys).astype(int)
        j = (tx + sc * xs).astype(int)
        mk = np.zeros_like(A)
        for di in (0, 1):
            for dj in (0, 1):
                ii, jj = i + di, j + dj
                ok = (ii >= 0) & (ii < hA) & (jj >= 0) & (jj < wA)
                mk[ii[ok], jj[ok]] = True
        inter = (mk & A).sum()
        return inter / max(1, mk.sum() + cnt - inter)

    best = (-1, sc0, 0, 0)
    for sc in sc0 * np.arange(.70, 1.35, .04):
        ty0 = np.where(A)[0].max() - sc * ys.max()
        for tx0 in range(-60, int(wA) + 60, 8):
            for dy in range(-30, 31, 10):
                v = iou(sc, tx0, ty0 + dy)
                if v > best[0]:
                    best = (v, sc, tx0, ty0 + dy)
    v0, sc, tx, ty = best
    for step, ds in ((3, .02), (1, .008)):
        improved = True
        while improved:
            improved = False
            for dsc in (-ds, 0, ds):
                for dx in (-step, 0, step):
                    for dy in (-step, 0, step):
                        v = iou(sc + dsc, tx + dx, ty + dy)
                        if v > best[0] + 1e-6:
                            best = (v, sc + dsc, tx + dx, ty + dy)
                            improved = True
            _, sc, tx, ty = best
    return best


def srgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def snap_palette(pal):
    """(colour, class) candidates: class 0 fur, 1 stripe, 2 cream."""
    fur, stripe, belly = srgb(pal['fur']), srgb(pal['stripe']), srgb(pal['belly'])
    cand = [(fur, 0), (fur * .86, 0), (np.array([190, 105, 25.]), 0), (np.array([150, 80, 20.]), 0), (np.array([255, 170, 40.]), 0),
            (np.array([255, 215, 80.]), 0), (np.array([255, 235, 150.]), 0), (np.array([240, 170, 70.]), 0),
            (stripe, 1), (np.array([110, 35, 15.]), 1), (np.array([75, 25, 15.]), 1), (np.array([60, 55, 55.]), 1),
            (belly, 2), (np.array([235, 205, 160.]), 2), (np.array([250, 235, 215.]), 2), (np.array([210, 175, 125.]), 2)]
    return np.array([c for c, _ in cand]), np.array([k for _, k in cand])


def smooth_normals(cen, nrm, cell=.05):
    key = np.floor(cen / cell).astype(np.int64)
    key -= key.min(axis=0)
    dim = key.max(axis=0) + 3
    flat = (key[:, 0] + 1) * dim[1] * dim[2] + (key[:, 1] + 1) * dim[2] + (key[:, 2] + 1)
    uk, inv = np.unique(flat, return_inverse=True)
    acc = np.zeros((len(uk), 3))
    np.add.at(acc, inv, nrm)
    out = np.zeros_like(nrm)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                k2 = flat + dx * dim[1] * dim[2] + dy * dim[2] + dz
                pos = np.searchsorted(uk, k2).clip(0, len(uk) - 1)
                ok = uk[pos] == k2
                out[ok] += acc[pos[ok]]
    ln = np.linalg.norm(out, axis=1, keepdims=True)
    return out / np.maximum(ln, 1e-6)


REGFILE = os.path.join(HERE, 'tiger_reg_s%d.json')
DZ = 0.0                                             # model was lifted by -DZ (rig build) after the saved registration
_views = {}


def paint(ob, st, pal, use_saved=False):
    """use_saved: take registration + zmax from tiger_reg_sN.json (written by a whole-model paint run), so single rig parts
    can be painted consistently without registering each part's own silhouette."""
    import json
    me = ob.data
    if st not in _views:
        _views[st] = load_views(st)
    V = _views[st]
    pts = model_points(me)
    zmax = pts[:, 2].max()
    left = FACES_LEFT[st]
    saved = None
    if use_saved:
        saved = json.load(open(REGFILE % st))
        zmax = saved['zmax'] - DZ
    # registration per view: horizontal model axis a (side: -x if the head is on the left of the sheet, else +x; front/back: y)
    reg = {}
    for name in ('front', 'back', 'side'):
        a = (pts[:, 1] if name != 'side' else (-pts[:, 0] if left else pts[:, 0]))
        if saved:
            reg[name] = tuple(saved['reg'][name])
            continue
        amin = a.min()
        M = raster(a, pts[:, 2], amin, zmax)
        iou, sc, tx, ty = register(V[name][1], M)
        print('register %s: IoU %.3f scale %.3f' % (name, iou, sc))
        reg[name] = (amin, sc, tx, ty)
    if not saved:
        json.dump({'zmax': float(zmax), 'reg': {k: [float(x) for x in v] for k, v in reg.items()}}, open(REGFILE % st, 'w'))

    def sample(name, a, z):
        amin, sc, tx, ty = reg[name]
        j = (tx + sc * (a - amin) * RES).astype(int)
        i = (ty + sc * (zmax - z) * RES).astype(int)
        rgb = V[name][2]
        h, w = rgb.shape[:2]
        return rgb[i.clip(0, h - 1), j.clip(0, w - 1)]

    npoly = len(me.polygons)
    cen = np.empty(npoly * 3, np.float32)
    me.polygons.foreach_get('center', cen)
    cen = cen.reshape(npoly, 3)
    nrm = np.empty(npoly * 3, np.float32)
    me.polygons.foreach_get('normal', nrm)
    nrm = nrm.reshape(npoly, 3)
    mi = np.empty(npoly, np.int64)
    me.polygons.foreach_get('material_index', mi)
    sn = smooth_normals(cen, nrm)
    ax = np.abs(sn).argmax(axis=1)
    sg = np.sign(sn[np.arange(npoly), ax])
    # exposure test: a face looking along +-axis must not hit the model within a few voxels
    bm = bmesh.new()
    bm.from_mesh(me)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    hidden = np.zeros(npoly, bool)
    for i in range(npoly):
        d = Vector([float(sg[i]) if k == ax[i] else 0.0 for k in range(3)])
        hit = bvh.ray_cast(Vector(cen[i]) + Vector(nrm[i]) * .004 + d * .004, d, 6.0)
        hidden[i] = hit[0] is not None
    col = np.zeros((npoly, 3), np.float32)
    for name, sel in (('front', (ax == 0) & (sg > 0)), ('back', (ax == 0) & (sg < 0)), ('side', (ax == 1) | ((ax == 2) & (sg > 0)))):
        if not sel.any():
            continue
        idx = np.where(sel)[0]
        a = cen[idx, 1] if name != 'side' else (-cen[idx, 0] if left else cen[idx, 0])
        col[idx] = sample(name, a, cen[idx, 2])
    cand, cls = snap_palette(pal)
    d2 = ((col[:, None, :] - cand[None, :, :]) ** 2).sum(axis=2)
    lab = cls[d2.argmin(axis=1)]
    lab[hidden] = 0
    under = (ax == 2) & (sg < 0)
    lab[under] = 2                                   # underside = cream belly
    # majority filter over spatial neighbours (no specks): cells of .02
    for _ in range(MAJ):
        key = np.floor(cen / .02).astype(np.int64)
        key -= key.min(axis=0)
        dim = key.max(axis=0) + 3
        flat = (key[:, 0] + 1) * dim[1] * dim[2] + (key[:, 1] + 1) * dim[2] + (key[:, 2] + 1)
        uk, inv = np.unique(flat, return_inverse=True)
        acc = np.zeros((len(uk), 3))
        np.add.at(acc, (inv, lab), 1)
        tot = np.zeros((npoly, 3))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    k2 = flat + dx * dim[1] * dim[2] + dy * dim[2] + dz
                    pos = np.searchsorted(uk, k2).clip(0, len(uk) - 1)
                    ok = uk[pos] == k2
                    tot[ok] += acc[pos[ok]]
        lab = tot.argmax(axis=1)
    # Isolated cream faces are anti-aliased stripe edges that snapped to the wrong palette entry: on a turning part they show up
    # as grey-white slivers that appear and vanish (the nape flicker of stage 3). Real cream (muzzle, belly, paws) comes in areas.
    if not os.environ.get('TIGER_KEEPCREAM'):
        key = np.floor(cen / .02).astype(np.int64)
        key -= key.min(axis=0)
        dim = key.max(axis=0) + 3
        flat = (key[:, 0] + 1) * dim[1] * dim[2] + (key[:, 1] + 1) * dim[2] + (key[:, 2] + 1)
        uk, inv = np.unique(flat, return_inverse=True)
        acc = np.zeros((len(uk), 3))
        np.add.at(acc, (inv, lab), 1)
        tot = np.zeros((npoly, 3))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    k2 = flat + dx * dim[1] * dim[2] + dy * dim[2] + dz
                    pos = np.searchsorted(uk, k2).clip(0, len(uk) - 1)
                    ok = uk[pos] == k2
                    tot[ok] += acc[pos[ok]]
        lone = (lab == 2) & ~under & (tot[:, 2] < .45 * tot.sum(axis=1))
        lab[lone] = tot[lone][:, :2].argmax(axis=1)
        # Same for single stripe faces on fur: dark dots that blink on and off while a part turns (user, stage 3 shoulder).
        dot = (lab == 1) & (tot[:, 1] < float(os.environ.get('TIGER_SPECK', .35)) * tot.sum(axis=1))
        lab[dot] = 0
        print('isolated stripe faces repainted:', int(dot.sum()))
        print('isolated cream faces repainted:', int(lone.sum()))
    tone = {0: srgb(pal['fur']), 1: srgb(pal['stripe']), 2: srgb(pal['belly'])}
    out = np.zeros((npoly, 3), np.float32)
    for k in (0, 1, 2):
        out[lab == k] = tone[k]
    # own (hand-modelled) materials keep their colour
    own = {}
    for i, mt in enumerate(me.materials):
        if mt is not None and mt.name.split('.')[0] in KEEP and mt.use_nodes:
            own[i] = np.array(mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3]) ** (1 / LIN) * 255.0
    for i, c in own.items():
        out[mi == i] = c
    # head fur gets the lighter 'head' tone only where modelled head (keeps the colour variety of the sheet): skip, painted by sheet
    lin = (out / 255.0) ** LIN
    loops = np.empty(len(me.loops), np.int64)
    ls = np.empty(npoly, np.int64)
    me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(npoly, np.int64)
    me.polygons.foreach_get('loop_total', lt)
    cols = np.ones((len(me.loops), 4), np.float32)
    for i in range(npoly):
        cols[ls[i]:ls[i] + lt[i], :3] = lin[i]
    attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    attr.data.foreach_set('color', cols.reshape(-1))
    mat = bpy.data.materials.new('sheetpaint')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    node = nt.nodes.new('ShaderNodeVertexColor')
    node.layer_name = 'Col'
    nt.links.new(node.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 1.0
    me.materials.clear()
    me.materials.append(mat)
    for poly in me.polygons:
        poly.material_index = 0
    print('painted: faces %d, stripe %d, cream %d' % (npoly, (lab == 1).sum(), (lab == 2).sum()))
