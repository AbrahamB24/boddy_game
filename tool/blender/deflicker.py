"""Temporal despeckle for baked sheets: a pixel that lies outside the range of its two neighbours in time (by more than thr),
is opaque in all three frames and ISOLATED in space is a one-frame flicker; it is set to the mean of the neighbours.
Real motion comes in connected runs and is left alone. Same rule as flicker_check.py, so what that gate measures goes away.

    blender --background --python tool/blender/deflicker.py -- <dir with meta_*.json> [--thr 0.06] [--passes 2]
Rewrites the sheets in place (a backup of each lives in <dir>/_orig/ the first time).
"""
import json
import os
import shutil
import sys

import bpy
import numpy as np


def interior(alpha):
    o = alpha > .98
    m = o.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            m &= np.roll(np.roll(o, dy, 0), dx, 1)
    return m


ISO = os.environ.get('DEFL_ISO', '0') == '1'
DOT = .08                                          # a lone dot must differ this much (luminance) from its neighbours in time and in space
AGREE = .08                                        # neighbours may differ by this much (luminance) for a pixel to count as a pop
BLOB = 30                                          # max jumping pixels in the 11x11 window around a fixable blob
BTHR = .06                                         # blobs are judged more strictly than the isolated pixels: they fade over 2 frames


def deflicker(fr, loop, thr=.06, passes=2):
    """fr: list of (h, w, 4) float arrays. Returns (frames, number of pixels changed)."""
    n = len(fr)
    changed = 0
    for _ in range(passes):
        lum = [f[..., 0] * .3 + f[..., 1] * .59 + f[..., 2] * .11 for f in fr]
        new = [f.copy() for f in fr]
        for i in range(n):
            if not loop and (i == 0 or i == n - 1):
                continue
            p, q = (i - 1) % n, (i + 1) % n
            m = interior(fr[i][..., 3]) & interior(fr[p][..., 3]) & interior(fr[q][..., 3])
            lo, hi = np.minimum(lum[p], lum[q]), np.maximum(lum[p], lum[q])
            fl = m & ((lum[i] < lo - thr) | (lum[i] > hi + thr))
            nb = sum(np.roll(np.roll(fl, dy, 0), dx, 1).astype(np.int8) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - fl
            fl &= nb <= 1
            if not ISO:
                fl[:] = False                                      # single-pixel rule off: on fine fur texture it imports neighbour speckle
            fl &= np.abs(lum[p] - lum[q]) < AGREE                 # only where both neighbours agree: a pop, not a moving edge
            # A SMALL BLOB (a few dozen pixels, not a motion edge): outside the neighbours' range, and few jumping pixels around it.
            jump = m & ((lum[i] < lo - BTHR) | (lum[i] > hi + BTHR)) & (np.abs(lum[p] - lum[q]) < .08)   # neighbours agree: a pop, not motion
            ii = np.pad(jump.astype(np.int32), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
            hh, ww = jump.shape
            y0, y1 = np.clip(np.arange(hh) - 5, 0, hh), np.clip(np.arange(hh) + 6, 0, hh)
            x0, x1 = np.clip(np.arange(ww) - 5, 0, ww), np.clip(np.arange(ww) + 6, 0, ww)
            box = ii[y1][:, x1] - ii[y0][:, x1] - ii[y1][:, x0] + ii[y0][:, x0]
            fl |= jump & (box <= BLOB)
            # LONE DOTS: outside the temporal range AND an outlier among its own 8 spatial neighbours (a dot that shows for one frame
            # on a smooth patch). Repainted with the spatial median of the neighbours, so no pixel is imported from another frame.
            tj = m & ((lum[i] < lo - DOT) | (lum[i] > hi + DOT))
            if tj.any():
                # reference = median of the RING 3 px away (24 px): a dot up to ~4x4 px cannot drag its own reference along
                stack = np.stack([np.roll(np.roll(fr[i][..., :3], dy, 0), dx, 1) for dy in range(-3, 4) for dx in range(-3, 4)
                                  if max(abs(dy), abs(dx)) == 3])
                med = np.median(stack, axis=0)
                ml = med[..., 0] * .3 + med[..., 1] * .59 + med[..., 2] * .11
                dots = tj & (np.abs(lum[i] - ml) > DOT)
                if dots.any():
                    new[i][..., :3][dots] = med[dots]
                    changed += int(dots.sum())
                    fl &= ~dots
            if fl.any():
                # Copy the neighbour pixel that is closer to the current one (an existing palette colour; a mean of two different
                # pixels would invent speckle colours on textured fur).
                use_p = (np.abs(lum[p] - lum[i]) <= np.abs(lum[q] - lum[i]))[..., None]
                pick = np.where(use_p, fr[p][..., :3], fr[q][..., :3])
                new[i][..., :3][fl] = pick[fl]
                changed += int(fl.sum())
        fr = new
    return fr, changed


def read_sheet(path, n, cols, fw, fh):
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = 'Non-Color'
    im.alpha_mode = 'STRAIGHT'
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    k = w / (cols * fw)
    cw, ch = int(round(fw * k)), int(round(fh * k))
    return a, [a[(i // cols) * ch:(i // cols + 1) * ch, (i % cols) * cw:(i % cols + 1) * cw].copy() for i in range(n)], cw, ch


def write_sheet(path, sheet_top_first, frames, cols, cw, ch):
    for i, f in enumerate(frames):
        r, c = divmod(i, cols)
        sheet_top_first[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = f
    h, w = sheet_top_first.shape[:2]
    img = bpy.data.images.new('s', w, h, alpha=True)
    img.colorspace_settings.name = 'Non-Color'
    img.alpha_mode = 'STRAIGHT'
    img.pixels = sheet_top_first[::-1].ravel().tolist()
    img.file_format = 'WEBP'
    img.filepath_raw = path
    bpy.context.scene.render.image_settings.quality = 92
    img.save()
    bpy.data.images.remove(img)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    d = os.path.abspath(argv[0])
    thr = float(argv[argv.index('--thr') + 1]) if '--thr' in argv else .06
    passes = int(argv[argv.index('--passes') + 1]) if '--passes' in argv else 2
    os.makedirs(os.path.join(d, '_orig'), exist_ok=True)
    for mf in sorted(f for f in os.listdir(d) if f.startswith('meta_') and f.endswith('.json')):
        meta = json.load(open(os.path.join(d, mf)))
        cols, fw, fh = meta['cols'], meta['frame_w'], meta['frame_h']
        groups = meta['anims']
        if meta.get('view') == 'map':
            groups = {h + '_' + k: v for h, g in meta['anims'].items() for k, v in g.items()}
        for name, an in groups.items():
            n = an['frames']
            if n < 3:
                continue
            path = os.path.join(d, an['sheet'])
            bak = os.path.join(d, '_orig', an['sheet'])
            if not os.path.exists(bak):
                shutil.copy2(path, bak)
            sheet, fr, cw, ch = read_sheet(bak, n, cols, fw, fh)          # always filter the untouched original
            out, ch_n = deflicker(fr, bool(an.get('loop')), thr, passes)
            write_sheet(path, sheet, out, cols, cw, ch)
            print('DEFLICKER %-24s pixels changed %d' % (mf[5:-5] + ':' + name, ch_n), flush=True)


main()
