"""Close-up renders of the turtle heads from vox_sN.blend (front / 3/4 / side) for the eye check.

    blender --background --python tool/blender/turtle_eyes.py -- <render dir> [stages]
Writes <dir>/eye_sN_{front,q,side}.png (360 px). turtle_eyes_cmp.ps1 puts them next to a crop of the real phoenix eye."""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pro_kit as K  # noqa: E402
import turtle as T  # noqa: E402

V = Vector


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    d = argv[0]
    stages = [int(x) for x in (argv[1] if len(argv) > 1 else '0,1,2').split(',')]
    for st in stages:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join(d, 'vox_s%d.blend' % st)))
        P = T.PARAMS[st]
        head = V((P['hx'], 0, P['hz']))
        sc = bpy.context.scene
        sc.render.resolution_x = sc.render.resolution_y = 360
        sc.render.engine = 'CYCLES'
        sc.cycles.device = 'CPU'
        sc.cycles.samples = 12
        sc.cycles.use_denoising = True
        sc.render.film_transparent = True
        sc.view_settings.view_transform = 'Standard'
        for v, (az, el) in (('front', (0, 12)), ('q', (-45, 14)), ('side', (-90, 8))):
            cam = bpy.data.cameras.new('c_' + v)
            cam.type = 'ORTHO'
            cam.ortho_scale = max(P['hrx'], P['hry']) * 3.2
            co = bpy.data.objects.new('c_' + v, cam)
            sc.collection.objects.link(co)
            p = 6.0 * V((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
            co.location = head + p
            co.rotation_euler = (head - co.location).to_track_quat('-Z', 'Y').to_euler()
            sc.camera = co
            K.render(os.path.join(d, 'eye_s%d_%s.png' % (st, v)))


main()
