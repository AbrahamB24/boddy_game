"""Fit the frog body numbers (CFG[st] tuples in frog.py) to the sheet silhouettes by coordinate descent on strict IoU (see frog_ov2.py).
Fast: no voxelising, Workbench silhouettes of the raw meshes.  ABSOLUTE paths.

    blender --background --python tool/blender/frog_fit.py -- <stage> <out.json> [sweeps 3] [views front,q,side,back] [start.json]
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frog as fr  # noqa: E402
import phoenix as ph  # noqa: E402
import phoenix3 as p3  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
ST = int(args[0])
OUT = args[1]
SWEEPS = int(args[2]) if len(args) > 2 else 3
VIEWS = (args[3] if len(args) > 3 else 'front,q,side,back').split(',')
START = args[4] if len(args) > 4 else None
SHEET = os.path.join(HERE, '..', '..', 'docs', 'reference', 'frog_sheet.jpg')
BANDS = {0: (60, 222), 1: (290, 472), 2: (520, 728)}
COLS = {'front': (55, 290), 'q': (400, 640), 'side': (700, 1000), 'back': (1080, 1275)}
CW, CH, HH = 640, 440, 400
RES = 300


def place(m, align_left=False, ref=None):
    ys, xs = np.where(m if ref is None else ref)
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
DCM = {}
BODY = bool(os.environ.get('FROG_NOANT'))
for v in VIEWS:
    y0, y1 = BANDS[ST]
    x0, x1 = COLS[v]
    reg = sheet[y0:y1, x0:x1, :3]
    a = ((reg.max(axis=2) - reg.min(axis=2)) > 38) | ((reg @ np.array([.3, .59, .11])) > 110)
    if BODY:  # body-only: flora pixels (pink, wood, crystal) = don't care, antlers not built
        r_, g_, b_ = reg[:, :, 0], reg[:, :, 1], reg[:, :, 2]
        lum_ = reg @ np.array([.3, .59, .11])
        fl = ((r_ > g_ + 22) & (b_ > g_ * .55)) | ((r_ > g_ + 8) & (lum_ < 110)) | (b_ > g_ + 10)
        for _ in range(3):
            fl = fl | np.roll(fl, 1, 0) | np.roll(fl, -1, 0) | np.roll(fl, 1, 1) | np.roll(fl, -1, 1)
        a2 = a & ~fl
        DCM[v] = place(fl & a, v in ('side', 'q'), ref=a2)
        a = a2
    SHEETM[v] = place(a, v in ('side', 'q'))


def build_and_score(cfg, save=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fr.CFG[ST] = cfg
    b = ph.P(fr.pal_for(ST), 1.0)
    fr.REC = True
    fr.NAT.clear()
    fr.install(b)
    fr.build(b, ST)
    fr.REC = False
    objs = b.objs
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    zmin = 9.0
    for o in objs:
        mw = o.matrix_world
        zmin = min(zmin, min((mw @ v.co).z for v in o.data.vertices))
    c = sum(pts, Vector()) / len(pts)
    cs = [Vector((min(p[i] for p in pts) for i in range(3))), Vector((max(p[i] for p in pts) for i in range(3)))]
    c = (cs[0] + cs[1]) / 2
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'FLAT'
    sc.display.shading.color_type = 'SINGLE'
    sc.display.shading.single_color = (1, 1, 1)
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.view_settings.view_transform = 'Standard'
    big = (cs[1] - cs[0]).length
    ious = []
    for v in VIEWS:
        cam = bpy.data.cameras.new('c' + v)
        cam.type = 'ORTHO'
        cam.ortho_scale = big * 1.05
        co = bpy.data.objects.new('c' + v, cam)
        sc.collection.objects.link(co)
        vv = Vector(p3.VIEWS[v])
        vv.z = vv.z * float(os.environ.get('FIT_ELEV', '1'))
        co.location = c + vv
        co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        sc.camera = co
        bpy.context.view_layer.update()
        path = os.path.join(os.environ.get('TEMP', '.'), 'fit_%d_%s.png' % (ST, v))
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(path)
        w, h = im.size
        arr = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
        bpy.data.images.remove(im)
        m = arr[:, :, 3] > .5
        if not m.any():
            ious.append(0.0)
            continue
        if v == 'side':
            m = m[:, ::-1]
        B = place(m, v in ('side', 'q'))
        A = SHEETM[v]
        D = ~DCM[v] if v in DCM else np.ones_like(A)
        ious.append((A & B & D).sum() / max(1, ((A | B) & D).sum()))
        if save:
            outimg = np.zeros((CH, CW, 3), np.uint8) + 30
            outimg[A & B] = (150, 150, 150)
            outimg[A & ~B] = (230, 60, 60)
            outimg[~A & B] = (60, 200, 230)
            save.append(outimg)
    pen = max(0.0, -zmin - .006) * 30
    return float(np.mean(ious)) - pen, ious


def flat(cfg):
    items = []
    for k, v in cfg.items():
        if k in ('s', 'fat', 'tall', 'eye'):
            continue
        if k == 'torso':
            for i, e in enumerate(v):
                for j in range(5):
                    items.append(((k, i, j), e[j]))
        elif isinstance(v, tuple):
            for j in range(len(v)):
                items.append(((k, j), v[j]))
        else:
            items.append(((k,), v))
    return items


def get(cfg, key):
    o = cfg[key[0]]
    for k in key[1:]:
        o = o[k]
    return o


def put(cfg, key, val):
    cfg = dict(cfg)
    if len(key) == 1:
        cfg[key[0]] = val
    elif key[0] == 'torso':
        t = [list(e) for e in cfg['torso']]
        t[key[1]][key[2]] = val
        cfg['torso'] = tuple(tuple(e) for e in t)
    else:
        l = list(cfg[key[0]])
        l[key[1]] = val
        cfg[key[0]] = tuple(l)
    return cfg


cfg0 = fr.CFG[ST]
if START and os.path.exists(START):
    cfg0 = dict(fr.CFG[ST])
    cfg0.update(json.load(open(START)))
    for k, v in list(cfg0.items()):
        if isinstance(v, list):
            cfg0[k] = tuple(tuple(e) if isinstance(e, list) else e for e in v)
base = {k: v for k, v in fr.CFG[ST].items()}
init_items = dict(flat(base))
FROZEN = set()   # parameter groups not fitted
if ST != 0:
    FROZEN.add('tl')
cur = cfg0
best, ious = build_and_score(cur)
print('start', round(best, 4), [round(i, 3) for i in ious], flush=True)
import random
rng = random.Random(5)
ONLY = [x for x in os.environ.get('FIT_ONLY', '').split(',') if x]
if BODY:
    FROZEN |= {'ab', 'ab2', 'al'}
items = [(k, v) for k, v in flat(cur) if k[0] not in FROZEN and (not ONLY or k[0] in ONLY)]
for sw_i in range(SWEEPS):
    rel = .09 / (1 + sw_i * .8)
    order = items[:]
    rng.shuffle(order)
    for key, _ in order:
        v = get(cur, key)
        v0 = init_items[key]
        step = max(.006, abs(v) * rel)
        wide = float(os.environ.get('FIT_WIDE', '1'))
        lo = v0 - max(.10, abs(v0) * .55) * wide
        hi = v0 + max(.10, abs(v0) * .55) * wide
        if key[0] in ('sk', 'sn', 'jw', 'thr', 'ar', 'hr', 'hT', 'torso', 'belly', 'hF', 'aH') and (key[-1] in (1, 2, 3, 4) or key[0] == 'ar' or key[0] == 'hr'):
            pass
        improved = False
        for d in (1, -1):
            nv = min(hi, max(lo, v + d * step))
            if nv == v:
                continue
            if abs(nv) < .012 and key[0] in ('ar', 'hr'):
                continue
            cand = put(cur, key, nv)
            s, io = build_and_score(cand)
            if s > best + 1e-4:
                best, cur, ious = s, cand, io
                improved = True
                break
        if improved:
            print(sw_i, key, '->', round(best, 4), [round(i, 3) for i in ious], flush=True)
    json.dump({k: v for k, v in cur.items()}, open(OUT, 'w'))
    print('sweep', sw_i, 'best', round(best, 4), flush=True)
json.dump({k: v for k, v in cur.items()}, open(OUT, 'w'))
print('final', round(best, 4), [round(i, 3) for i in ious])
