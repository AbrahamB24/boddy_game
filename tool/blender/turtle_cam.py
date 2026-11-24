"""Camera fit: for every stage/view find the (azimuth, elevation) whose silhouette best matches the sheet crop (the sheet's camera is unknown).

    blender --background --python tool/blender/turtle_cam.py -- <render dir with vox_sN.blend> <sheet png> [stages]
Writes tool/blender/turtle_cams.json {"s_view": [az, el, iou]} which turtle.py uses for the compare renders. Silhouette only (Workbench, 200 px).
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turtle_measure as tm  # noqa: E402

V = Vector


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    d, sheet = argv[0], argv[1]
    stages = [int(s) for s in (argv[2] if len(argv) > 2 else '0,1,2').split(',')]
    sh = tm.load(sheet)
    rgb = sh[..., :3]
    smask = tm.sheet_mask(rgb)
    jp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'turtle_cams.json')
    res = json.load(open(jp)) if os.path.exists(jp) else {}
    cand = {'front': [(0, e) for e in range(6, 26, 4)], 'side': [(-90, e) for e in range(4, 24, 4)], 'back': [(180, e) for e in range(6, 26, 4)],
            'q': [(a, e) for a in range(-80, -20, 10) for e in range(10, 44, 6)]}
    for st in stages:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join(d, 'vox_s%d.blend' % st)))
        ob = bpy.data.objects['voxels']
        sc = bpy.context.scene
        sc.render.engine = 'BLENDER_WORKBENCH'
        sc.render.resolution_x = sc.render.resolution_y = 200
        sc.render.film_transparent = True
        sc.display.shading.light = 'FLAT'
        sc.display.shading.color_type = 'OBJECT'
        sc.render.image_settings.file_format = 'PNG'
        corners = [ob.matrix_world @ V(c) for c in ob.bound_box]
        c = sum(corners, V()) / 8
        cam = bpy.data.cameras.new('c')
        cam.type = 'ORTHO'
        co = bpy.data.objects.new('c', cam)
        sc.collection.objects.link(co)
        sc.camera = co
        for vi, v in enumerate(tm.VIEWS):
            x0, x1 = tm.X[vi]
            y0, y1 = tm.Y[st]
            m = smask[y0:y1, x0:x1]
            refn = tm.norm(m, tm.classes(rgb[y0:y1, x0:x1], m))
            best = (-1, None)
            for az, el in cand[v]:
                p = 6.0 * V((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
                co.location = c + p
                co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
                cam.ortho_scale = tm.__dict__.get('tight', None) and 0 or 0
                bpy.context.view_layer.update()
                inv = co.matrix_world.inverted()
                pts = [inv @ q for q in corners]
                cam.ortho_scale = max(max(q.x for q in pts) - min(q.x for q in pts), max(q.y for q in pts) - min(q.y for q in pts)) * 1.08
                fp = os.path.join(d, '_cam.png')
                sc.render.filepath = fp
                bpy.ops.render.render(write_still=True)
                r = tm.load(fp)
                if v == 'side':
                    r = r[:, ::-1]
                rm = r[..., 3] > .5
                rn = tm.norm(rm, tm.classes(r[..., :3], rm))
                if rn is None:
                    continue
                i = tm.iou(refn[0][0], rn[0][0])
                if i > best[0]:
                    best = (i, (az, el))
            res['%d_%s' % (st, v)] = [best[1][0], best[1][1], round(best[0], 3)]
            print('CAM S%d %-5s az %d el %d iou %.3f' % (st, v, best[1][0], best[1][1], best[0]))
    json.dump(res, open(jp, 'w'), indent=0)


main()
