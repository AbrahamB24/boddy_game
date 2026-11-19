import bpy, numpy as np, sys
src, dst, sel = sys.argv[sys.argv.index('--')+1:][:3]
sel = [int(x) for x in sel.split(',')]
im = bpy.data.images.load(src); w, h = im.size
a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]   # top-down
fw, fh, cols = 560, 448, 8
tiles = []
for i in sel:
    r, c = divmod(i, cols)
    t = a[r*fh:(r+1)*fh, c*fw:(c+1)*fw]
    t = t[40:420, 100:480]
    bg = np.array([.16, .17, .2, 1], dtype=np.float32)
    al = t[..., 3:4]; t = t[..., :3]*al + bg[:3]*(1-al)
    tiles.append(t)
per = 5
rows = [np.concatenate(tiles[i:i+per] + [np.zeros_like(tiles[0])]*(per-len(tiles[i:i+per])), 1) for i in range(0, len(tiles), per)]
m = np.concatenate(rows, 0)[::-1]
H, W = m.shape[:2]
out = bpy.data.images.new('m', W, H)
out.pixels = np.dstack([m, np.ones((H, W, 1), np.float32)]).ravel().tolist()
out.filepath_raw = dst; out.file_format = 'PNG'; out.save()
