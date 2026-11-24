"""Silhouette optimiser: coordinate descent over turtle.PARAMS[stage] maximising the 4-view silhouette IoU against the sheet (cameras from turtle_cams.json).

    blender --background --python tool/blender/turtle_opt.py -- <sheet png> <stage> [rounds]
Writes tool/blender/turtle_params.json after every improvement. Ground rule kept: lowest voxel must stay >= -0.004 (penalty otherwise).
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turtle as T  # noqa: E402
import turtle_measure as tm  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

V = Vector
HERE = os.path.dirname(os.path.abspath(__file__))
FREE = {  # name -> (lo, hi)
    'a': (.30, .6), 'b': (.28, .55), 'flat': (.5, 1.2), 'flat2': (.92, 1.15), 'dz': (-.05, .2), 'hx': (.35, 1.0), 'hz': (.12, .45), 'hrx': (.1, .3), 'hry': (.08, .22), 'hrz': (.08, .22),
    'fx': (-.3, .3), 'fy': (.3, 1.0), 'fz': (.03, .3), 'fw': (.07, .25), 'rx': (-.7, -.2), 'ry': (.15, .6), 'rz': (.03, .25), 'rw': (.06, .2), 'ch': (.12, .35), 'tl': (.03, .2), 'sx': (.25, .55), 'sy': (.2, .45), 'sz': (.25, .5), 'fy': (.3, 1.0), 'lr': (.15, .21), 'hsx': (-.55, -.2), 'hsy': (.15, .4), 'hfx': (-.6, -.2), 'hfy': (.2, .6), 'hr': (.11, .15), 'fern': (.45, 1.2),
}


def score_stage(st, refs):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = False
    tw.DEPTH = 8
    pal = dict(T.BASE)
    b = T.ph.P(pal, 1.0)
    T.STAGES[st](b)
    ob = tw.voxelise(b.objs)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x = sc.render.resolution_y = 200
    sc.render.film_transparent = True
    sc.display.shading.light = 'FLAT'
    sc.display.shading.color_type = 'OBJECT'
    corners = [ob.matrix_world @ V(c) for c in ob.bound_box]
    zmin = min(c.z for c in corners)
    c = sum(corners, V()) / 8
    out = []
    for vi, v in enumerate(tm.VIEWS):
        cam = bpy.data.cameras.new('c')
        cam.type = 'ORTHO'
        co = bpy.data.objects.new('c', cam)
        sc.collection.objects.link(co)
        sc.camera = co
        co.location = c + T.cam_pos(v, st)
        co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
        cam.ortho_scale = T.tight(co, corners)
        fp = os.path.join(HERE, '_opt.png')
        sc.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        r = tm.load(fp)
        if v == 'side':
            r = r[:, ::-1]
        rm = r[..., 3] > .5
        rn = tm.norm(rm, tm.classes(r[..., :3], rm))
        out.append(tm.iou(refs[vi][0][0], rn[0][0]) if rn else 0.0)
    s = sum(out) / 4 + .5 * min(out) - (3 * (-.004 - zmin) if zmin < -.004 else 0)
    return s, out


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    sheet, st = argv[0], int(argv[1])
    rounds = int(argv[2]) if len(argv) > 2 else 3
    sh = tm.load(sheet)
    rgb = sh[..., :3]
    sm = tm.sheet_mask(rgb)
    refs = []
    for vi in range(4):
        x0, x1 = tm.X[vi]
        y0, y1 = tm.Y[st]
        m = sm[y0:y1, x0:x1]
        refs.append(tm.norm(m, tm.classes(rgb[y0:y1, x0:x1], m)))
    P = T.PARAMS[st]
    if st == 2:
        FREE['flat'] = (.85, 1.1)
        FREE.update(hz=(.40, .46), sz=(.26, .34), hrz=(.15, .20), fy=(.6, .9), b=(.5, .62), a=(.5, .62), dz=(.08, .18))
    best, ious = score_stage(st, refs)
    print('OPT start %.4f %s' % (best, [round(x, 3) for x in ious]), flush=True)
    for rd in range(rounds):
        step = .07 / (1 + rd)
        for k in list(P):
            if k not in FREE:
                continue
            for sgn in (1, -1):
                old = P[k]
                d = (abs(old) * step if abs(old) > .05 else .02 * (step / .07)) * sgn
                new = min(FREE[k][1], max(FREE[k][0], old + d))
                if new == old:
                    continue
                P[k] = new
                s, o = score_stage(st, refs)
                if s > best + 1e-4:
                    best, ious = s, o
                    print('OPT r%d %s %.4f -> %.4f score %.4f %s' % (rd, k, old, new, s, [round(x, 3) for x in o]), flush=True)
                    all_ = json.load(open(os.path.join(HERE, 'turtle_params.json'))) if os.path.exists(os.path.join(HERE, 'turtle_params.json')) else {}
                    all_[str(st)] = {kk: round(vv, 4) for kk, vv in P.items()}
                    json.dump(all_, open(os.path.join(HERE, 'turtle_params.json'), 'w'), indent=0)
                    break
                P[k] = old
    print('OPT done %.4f %s' % (best, [round(x, 3) for x in ious]), flush=True)


main()
