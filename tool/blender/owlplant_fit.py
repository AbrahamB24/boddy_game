"""Fit the owlplant.py CF numbers (DEF[st]) to the sheet silhouettes by coordinate descent on strict IoU (see owlplant_ov.py). Workbench silhouettes of the raw meshes (no voxelising).
ABSOLUTE paths.

    blender --background --python tool/blender/owlplant_fit.py -- <stage> <out.json> [sweeps 3] [views front,q,side,back] [start.json]
env: FIT_ONLY=a,b (only these keys), FIT_WIDE=1.0 (bound width), FIT_RES=300
"""
import json
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import owlplant as op  # noqa: E402
import phoenix as ph  # noqa: E402
import phoenix3 as p3  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
ST = int(args[0])
OUT = args[1]
SWEEPS = int(args[2]) if len(args) > 2 else 3
VIEWS = (args[3] if len(args) > 3 else 'front,q,side,back').split(',')
START = args[4] if len(args) > 4 else None
SHEET = os.path.join(HERE, '..', '..', 'docs', 'reference', 'owl_plant_sheet.png')
BANDS = {0: (50, 232), 1: (288, 482), 2: (518, 728)}
COLS = {'front': (30, 312), 'q': (395, 655), 'side': (715, 1015), 'back': (1030, 1320)}
CW, CH, HH = 640, 440, 400
RES = int(os.environ.get('FIT_RES', '300'))
WEIGHT = dict(front=1.0, q=1.0, side=1.0, back=1.0)


def place(m, align_left=False):
    ys, xs = np.where(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    c = m[y0:y1, x0:x1]
    sc = HH / c.shape[0]
    nh, nw = HH, max(1, int(c.shape[1] * sc))
    yi = (np.arange(nh) / sc).astype(int).clip(0, c.shape[0] - 1)
    xi = (np.arange(nw) / sc).astype(int).clip(0, c.shape[1] - 1)
    r = c[yi][:, xi]
    cv = np.zeros((CH, CW), bool)
    oy = CH - 10 - nh
    ox = 10 if align_left else (CW - nw) // 2
    cv[oy:oy + nh, ox:min(CW, ox + nw)] = r[:, :CW - ox]
    return cv


img = bpy.data.images.load(SHEET)
sw, sh = img.size
sheet = np.array(img.pixels[:], dtype=np.float32).reshape(sh, sw, 4)[::-1] * 255
SHEETM = {}
for v in VIEWS:
    y0, y1 = BANDS[ST]
    x0, x1 = COLS[v]
    reg = sheet[y0:y1, x0:x1, :3]
    SHEETM[v] = place(((reg.max(axis=2) - reg.min(axis=2)) > 38) | ((reg @ np.array([.3, .59, .11])) > 110), v in ('side', 'q'))


import cute_monsters as cm  # noqa: E402
from mathutils import Euler  # noqa: E402

REC = []


def rec_E(s, x, y, z, rx, ry, rz, m, tilt=None):
    R = Euler(tilt).to_matrix() if tilt else None
    A = np.diag([rx, ry, rz])
    if R is not None:
        A = np.array(R) @ A
    REC.append((0, np.array([x, y, z], float), A, 0, 0))


def rec_L(s, p0, p1, r0, r1, m, seg=12):
    REC.append((1, np.array(p0, float), np.array(p1, float), r0, r1))


cm.B.E = rec_E
op.E_lo = rec_E
cm.B.L = rec_L
PAD = float(os.environ.get('FIT_PAD', '.006'))
RS = 380   # figure height in px


def cam_axes(v):
    pos = np.array(p3.VIEWS[v], float)
    f = -pos / np.linalg.norm(pos)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return np.stack([r, u])   # 2x3


AX = {v: cam_axes(v) for v in VIEWS}


def raster(prims, v):
    P = AX[v]
    # extents
    ext = []
    for k, a, b, c, d in prims:
        if k == 0:
            c2 = P @ a
            h = np.sqrt(np.diag(P @ b @ b.T @ P.T)) + PAD
            ext.append((c2 - h, c2 + h))
        else:
            p, q = P @ a, P @ b
            rr = max(c, d) + PAD
            ext.append((np.minimum(p, q) - rr, np.maximum(p, q) + rr))
    lo = np.min([e[0] for e in ext], axis=0)
    hi = np.max([e[1] for e in ext], axis=0)
    sc = RS / (hi[1] - lo[1])
    W = int((hi[0] - lo[0]) * sc) + 2
    H = RS + 2
    m = np.zeros((H, W), bool)
    for (k, a, b, c, d), (el, eh) in zip(prims, ext):
        x0 = max(0, int((el[0] - lo[0]) * sc)); x1 = min(W, int((eh[0] - lo[0]) * sc) + 2)
        y0 = max(0, int((el[1] - lo[1]) * sc)); y1 = min(H, int((eh[1] - lo[1]) * sc) + 2)
        if x1 <= x0 or y1 <= y0:
            continue
        xs = (np.arange(x0, x1) + .5) / sc + lo[0]
        ys = (np.arange(y0, y1) + .5) / sc + lo[1]
        X, Y = np.meshgrid(xs, ys)
        if k == 0:
            c2 = P @ a
            Q = P @ b @ b.T @ P.T + np.eye(2) * PAD * PAD
            Qi = np.linalg.inv(Q)
            dx, dy = X - c2[0], Y - c2[1]
            ins = dx * dx * Qi[0, 0] + 2 * dx * dy * Qi[0, 1] + dy * dy * Qi[1, 1] <= 1
        else:
            p, q = P @ a, P @ b
            dv = q - p
            ll = dv @ dv
            t = np.clip(((X - p[0]) * dv[0] + (Y - p[1]) * dv[1]) / max(ll, 1e-12), 0, 1)
            dist = np.hypot(X - (p[0] + t * dv[0]), Y - (p[1] + t * dv[1]))
            ins = dist <= (c + (d - c) * t + PAD)
        m[y0:y1, x0:x1] |= ins
    return m[::-1]


def build_and_score(cfg, save=None):
    REC.clear()
    for mt in list(bpy.data.materials):
        bpy.data.materials.remove(mt)
    op.set_cfg(ST, cfg)
    b = ph.P(op.pal_for(ST), 1.0)
    op.STAGES[ST](b)
    zmin = 9.0
    for k, a, bb, c, d in REC:
        if k == 0:
            zmin = min(zmin, a[2] - np.sqrt((bb @ bb.T)[2, 2]))
        else:
            zmin = min(zmin, a[2] - c, bb[2] - d)
    ious = []
    for v in VIEWS:
        m = raster(REC, v)
        if v == 'side':
            m = m[:, ::-1]
        B = place(m, v in ('side', 'q'))
        A = SHEETM[v]
        ious.append((A & B).sum() / max(1, (A | B).sum()))
        if save is not None:
            im = np.zeros((CH, CW, 3), np.uint8) + 30
            im[A & B] = (150, 150, 150)
            im[A & ~B] = (230, 60, 60)
            im[~A & B] = (60, 200, 230)
            save.append(im)
    pen = max(0.0, -zmin - .006) * 30
    w = [WEIGHT[v] for v in VIEWS]
    return float(np.average(ious, weights=w)) - pen, ious


cur = dict(op.DEF[ST])
if START and os.path.exists(START):
    cur.update(json.load(open(START)))
init = dict(op.DEF[ST])
ONLY = [x for x in os.environ.get('FIT_ONLY', '').split(',') if x]
WIDE = float(os.environ.get('FIT_WIDE', '1'))
SKIP = {'tn', 'tup', 'scl', 'hl', 'hh', 'hw', 'wnx', 'wnz', 'hrx', 'lot_dx', 'lot_dz', 'crest_dx', 'crest_dz', 'ax', 'az', 'ay', 'tln', 'tx', 'tw', 'tsp', 'wl1', 'wl2', 'ww1', 'ww2', 'wny', 'wn1', 'wda_x', 'wda_z', 'wdb_x', 'wdb_y', 'wdb_z', 'blen', 'lh', 'hk', 'big'}
ABS = dict(bx=.04, bz=.04, hx=.04, hz=.06, wsx=.05, lfx=.08, lhx=.1, cx=.04, lot_dx=.03, crest_dx=.04)
TOL = dict(way=.5, waz=.6, wl1=.5, wl2=.5, wdb_x=.6, wdb_y=.6, wdb_z=.4, wda_x=.6, wda_z=.4, tln=.5, tdr=.5, tsp=.6, tw=.5, hry=.1, hrz=.1, brx=.15, bry=.15, brz=.15, ear_h=.3, big=.08, blen=.3, lh=.25, lft=.25, lht=.25, hh=.12, hl=.12, hw=.12, hk=.12, lot_k=.2, try_=.15, trz=.15, trx=.25, hqrx=.15, hqry=.15, hqrz=.15, cry=.15, crz=.15, crx=.2, ww1=.3, ww2=.3, w_back=.3, toz=.2, hqz=.2, cz=.2, tox=.15, hqx=.2, cx=.3, lfy=.25, lhy=.25, lfs=.2, ak=.25, fl=.4)
items = [k for k, v in cur.items() if k not in SKIP and (not ONLY or k in ONLY)]
t0 = time.time()
best, ious = build_and_score(cur)
print('start', round(best, 4), [round(i, 3) for i in ious], 'eval s', round(time.time() - t0, 1), flush=True)
import random
rng = random.Random(7)
for sw_i in range(SWEEPS):
    rel = .12 / (1 + sw_i * .8)
    order = items[:]
    rng.shuffle(order)
    for key in order:
        v = cur[key]
        v0 = init[key]
        step = max(.012, abs(v) * rel)
        lo = v0 - max(.08, abs(v0) * .25) * WIDE
        hi = v0 + max(.08, abs(v0) * .25) * WIDE
        if key in ABS:
            lo, hi = v0 - ABS[key], v0 + ABS[key]
        if key in TOL:
            lo, hi = v0 * (1 - TOL[key]), v0 * (1 + TOL[key])
        for d in (1, -1):
            nv = min(hi, max(lo, v + d * step))
            if nv == v:
                continue
            cand = dict(cur)
            cand[key] = nv
            s, io = build_and_score(cand)
            if s > best + 1e-4:
                best, cur, ious = s, cand, io
                print(sw_i, key, '->', round(nv, 3), round(best, 4), [round(i, 3) for i in ious], flush=True)
                # keep going the same direction once
                for _ in range(2):
                    nv2 = min(hi, max(lo, cur[key] + d * step))
                    if nv2 == cur[key]:
                        break
                    c2 = dict(cur)
                    c2[key] = nv2
                    s2, io2 = build_and_score(c2)
                    if s2 > best + 1e-4:
                        best, cur, ious = s2, c2, io2
                    else:
                        break
                break
    json.dump(cur, open(OUT, 'w'))
    print('sweep', sw_i, 'best', round(best, 4), 'elapsed', round(time.time() - t0), flush=True)

NR = int(os.environ.get('FIT_RAND', '0'))
for it in range(NR):
    cand = dict(cur)
    for key in rng.sample(items, rng.choice([2, 3, 4])):
        v0 = init[key]
        lo = v0 - max(.08, abs(v0) * .25) * WIDE
        hi = v0 + max(.08, abs(v0) * .25) * WIDE
        if key in ABS:
            lo, hi = v0 - ABS[key], v0 + ABS[key]
        if key in TOL:
            lo, hi = v0 * (1 - TOL[key]), v0 * (1 + TOL[key])
        st_ = max(.012, abs(cur[key]) * .08)
        cand[key] = min(hi, max(lo, cur[key] + rng.gauss(0, st_ * 1.5)))
    s, io = build_and_score(cand)
    if s > best + 1e-4:
        best, cur, ious = s, cand, io
        if it % 5 == 0:
            print('rand', it, round(best, 4), [round(i, 3) for i in ious], flush=True)
            json.dump(cur, open(OUT, 'w'))
json.dump(cur, open(OUT, 'w'))
print('final', round(best, 4), [round(i, 3) for i in ious])
if os.environ.get('FIT_OV'):
    tiles = []
    build_and_score(cur, save=tiles)
    out = np.concatenate(tiles, axis=1)
    im = bpy.data.images.new('ov', out.shape[1], out.shape[0])
    buf = np.ones((out.shape[0], out.shape[1], 4), np.float32)
    buf[:, :, :3] = out[::-1] / 255.0
    im.pixels = buf.ravel().tolist()
    im.filepath_raw = os.environ['FIT_OV']
    im.file_format = 'PNG'
    im.save()
