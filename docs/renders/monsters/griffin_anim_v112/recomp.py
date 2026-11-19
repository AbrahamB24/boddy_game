import bpy, os, sys, glob, numpy as np
src, dst, q = sys.argv[sys.argv.index('--')+1:][:3]
os.makedirs(dst, exist_ok=True)
bpy.context.scene.render.image_settings.quality = int(q)
bpy.context.scene.render.image_settings.file_format = 'WEBP'
bpy.context.scene.render.image_settings.color_mode = 'RGBA'
for p in sorted(glob.glob(os.path.join(src, '*.webp'))):
    im = bpy.data.images.load(p)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    out = bpy.data.images.new('o', w, h, alpha=True)
    out.colorspace_settings.name = 'Non-Color'
    out.alpha_mode = 'STRAIGHT'
    out.pixels.foreach_set(a)
    out.file_format = 'WEBP'
    out.filepath_raw = os.path.join(dst, os.path.basename(p))
    out.save_render(os.path.join(dst, os.path.basename(p)), scene=bpy.context.scene)
    bpy.data.images.remove(im); bpy.data.images.remove(out)
    print('done', os.path.basename(p))
