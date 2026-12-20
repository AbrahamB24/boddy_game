"""Projection painting for the lantern golem: the patina / rust / glyph colours of every non-glow part are taken from the sheet.

Used by lantern.py (`--paint`).  paint(ob, st) after tw.voxelise():
  1. each sheet view (front, back, side) is registered to the model by a silhouette-IoU search (scale + shift),
  2. every voxel face looks at the sheet pixel its normal axis sees (+-x front/back, +-y side, +z side), hidden faces keep their material colour,
  3. the sampled colour is blended with the material colour; glow-like samples (the lit window behind frames) are rejected,
  4. own materials stay: glow*/nolight* (live-glow window), eyes (dark, white, eyewhite, brow).
"""
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import tiger_paint as tp

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, '..', '..', 'docs', 'reference', 'lantern_sheet.jpg')
BANDS = {0: (45, 232), 1: (284, 482), 2: (522, 728)}
COLS = {'front': (30, 300), 'q': (395, 655), 'side': (745, 965), 'back': (1045, 1295)}
KEEP = {'dark', 'white', 'eyewhite', 'brow', 'eyering'}
GLOW = {'glow', 'glow2', 'glow3', 'glowmid', 'nolight', 'nolight2', 'nolight3'}
LIN = 2.2
MIX = float(os.environ.get('LANTERN_MIX', .85))
AO_LEN = float(os.environ.get('LANTERN_AOLEN', .035))
AO_K = float(os.environ.get('LANTERN_AOK', .55))
MATCOL = {'teal': (124, 132, 124), 'teal2': (158, 164, 152), 'teal3': (92, 100, 94), 'bronze': (152, 102, 44), 'bronze2': (228, 176, 80),
          'wing': (112, 76, 36), 'wing2': (232, 184, 98), 'wing3': (178, 128, 62), 'bronzedark': (66, 42, 20), 'dark2': (62, 48, 38), 'rust': (150, 98, 52)}
WING_A = np.array([[120, 78, 30]], np.float32)       # coverts (dark, for contrast)
WING_B = np.array([[255, 228, 134]], np.float32)     # primaries (light)
WING_C = np.array([[226, 170, 78]], np.float32)      # primaries (alternate, mid)
DARK = float(os.environ.get('LANTERN_DARK', 1.0))                      # the bake lights pale everything: pre-darken (set by lantern_anim)
_sheet = None
_views = {}


def sheet_px():
    global _sheet
    if _sheet is None:
        img = bpy.data.images.load(SHEET)
        w, h = img.size
        _sheet = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3] * 255.0
    return _sheet


def load_views(st):
    px = sheet_px()
    y0, y1 = BANDS[st]
    V = {}
    for name in ('front', 'back', 'side'):
        x0, x1 = COLS[name]
        reg = px[y0:y1, x0:x1]
        mx, mn = reg.max(axis=2), reg.min(axis=2)
        lum = reg @ np.array([.3, .59, .11])
        m = tp.largest(((mx - mn) > 30) | (lum > 72))
        raw = tp.fill_outside(reg, m, 12)
        V[name] = (reg, m, raw, clean(raw))
    return V


def boxblur(a, r):
    """Separable box blur over the first two axes (edge-clamped)."""
    for ax in (0, 1):
        n = a.shape[ax]
        pad = [(0, 0)] * a.ndim
        pad[ax] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax)
        hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax)
        lo = np.take(c, np.arange(0, n), axis=ax)
        a = (hi - lo) / (2 * r + 1)
    return a


# calm material palette (sRGB): the sheet only decides WHICH material a pixel is, not its noisy colour
PAL = {'teal': (108, 178, 158), 'gold': (204, 156, 76), 'dark': (50, 38, 30), 'rust': (176, 104, 52)}
CLS = ('teal', 'gold', 'dark', 'rust')


def clean(rgb):
    """De-noised sheet: per-pixel material class (teal patina / gold-bronze / dark / rust accent), majority-smoothed, flat palette colours
    with a gentle luminance variation.  Large calm areas, rust only where it is really there."""
    c = boxblur(rgb.astype(np.float32), 1)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    lum = c @ np.array([.3, .59, .11], np.float32)
    dark = (lum < 58) | ((lum < 72) & (c.max(-1) - c.min(-1) < 22))
    teal = ~dark & (g > r - 9) & (b > r - 32)
    rust = ~dark & ~teal & (r > g * 1.32) & (lum < 150)
    gold = ~dark & ~teal & ~rust
    pr = np.stack([teal, gold, dark, rust], -1).astype(np.float32)
    pr = boxblur(pr, 3)
    pr[..., 3] *= .8                                                    # rust has to win clearly
    k = pr.argmax(-1)
    lb = boxblur(lum[..., None], 4)[..., 0]
    out = np.zeros(rgb.shape, np.float32)
    for i, n in enumerate(CLS):
        sel = k == i
        mean = lb[sel].mean() if sel.any() else 1.0
        f = np.clip(lb / max(mean, 1.0), .9, 1.12)
        out[sel] = np.array(PAL[n], np.float32)[None, :] * f[sel][:, None]
    return out


REGFILE = os.path.join(HERE, 'lantern_reg_s%d.json')


def paint(ob, st, nolight=False, use_saved=False, dz=0.0):
    """use_saved: registration + zmax from lantern_reg_sN.json (written by a whole-model run); dz = the rig lifted its model by -dz."""
    import json
    me = ob.data
    if st not in _views:
        _views[st] = load_views(st)
    V = _views[st]
    pts = tp.model_points(me)
    zmax = pts[:, 2].max()
    reg = {}
    saved = json.load(open(REGFILE % st)) if use_saved else None
    if saved:
        zmax = saved['zmax'] - dz
    for name in ('front', 'back', 'side'):
        if saved:
            reg[name] = tuple(saved['reg'][name])
            continue
        a = pts[:, 1] if name == 'front' else (-pts[:, 1] if name == 'back' else -pts[:, 0])
        amin = a.min()
        M = tp.raster(a, pts[:, 2], amin, zmax)
        iou, sc, tx, ty = tp.register(V[name][1], M)
        print('register %s: IoU %.3f scale %.3f' % (name, iou, sc))
        reg[name] = (amin, sc, tx, ty)
    if not saved:
        json.dump({'zmax': float(zmax), 'reg': {k: [float(x) for x in v] for k, v in reg.items()}}, open(REGFILE % st, 'w'))

    def sample(name, a, z, clean_=False):
        amin, sc, tx, ty = reg[name]
        j = (tx + sc * (a - amin) * tp.RES).astype(int)
        i = (ty + sc * (zmax - z) * tp.RES).astype(int)
        rgb = V[name][3] if clean_ else V[name][2]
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
    ax = np.abs(nrm).argmax(axis=1)
    sg = np.sign(nrm[np.arange(npoly), ax])
    bm = bmesh.new()
    bm.from_mesh(me)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    hidden = np.zeros(npoly, bool)
    for i in range(npoly):
        d = Vector([float(sg[i]) if k == ax[i] else 0.0 for k in range(3)])
        hit = bvh.ray_cast(Vector(cen[i]) + Vector(nrm[i]) * .004 + d * .004, d, 6.0)
        hidden[i] = hit[0] is not None
    bm2 = bmesh.new()
    bm2.from_mesh(me)
    bvh2 = BVHTree.FromBMesh(bm2)
    bm2.free()
    ao = np.ones(npoly, np.float32)
    for i in range(npoly):
        if hidden[i]:
            continue
        n = Vector(nrm[i])
        t1 = n.cross(Vector((0, 0, 1)) if abs(n.z) < .9 else Vector((1, 0, 0))).normalized()
        t2 = n.cross(t1)
        o = Vector(cen[i]) + n * .003
        hits = 0
        for t in (t1, -t1, t2, -t2):
            if bvh2.ray_cast(o, (n * .6 + t * .8).normalized(), AO_LEN)[0] is not None:
                hits += 1
        ao[i] = 1.0 - AO_K * hits / 4.0
    col = np.zeros((npoly, 3), np.float32)
    ccl = np.zeros((npoly, 3), np.float32)
    for name, sel in (('front', (ax == 0) & (sg > 0)), ('back', (ax == 0) & (sg < 0)), ('side', (ax == 1) | ((ax == 2) & (sg > 0)))):
        if not sel.any():
            continue
        idx = np.where(sel)[0]
        a = cen[idx, 1] if name == 'front' else (-cen[idx, 1] if name == 'back' else -cen[idx, 0])
        col[idx] = sample(name, a, cen[idx, 2])
        ccl[idx] = sample(name, a, cen[idx, 2], True)
    # base colours of the materials
    base = np.zeros((npoly, 3), np.float32)
    keep = np.zeros(npoly, bool)
    isglow = np.zeros(npoly, bool)
    emit = {}
    for i, mt in enumerate(me.materials):
        if mt is None:
            continue
        c = np.array(mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3]) ** (1 / LIN) * 255.0
        base[mi == i] = c
        nm = mt.name.split('.')[0]
        if nm in KEEP:
            keep |= (mi == i)
        if nm in GLOW:
            isglow |= (mi == i)
        emit[i] = nm
    r, g, b = col[:, 0], col[:, 1], col[:, 2]
    glowlike = (r > 185) & (g > 110) & (b < 150) & (r - b > 80)
    lum = col @ np.array([.3, .59, .11])
    use = ~hidden & ~glowlike
    backwin = (ax == 0) & (sg < 0) & (st >= 1)                         # stages 2/3: the sheet shows a plate at the back, the user wants the lit lantern window
    lum = np.where(backwin & isglow, 175.0, lum)
    use = np.where(isglow, ~hidden & (lum > 85) & ~backwin, use)                    # window: sheet pattern, but not the pupils
    cleaned = np.where(isglow[:, None], col, ccl)
    out = np.where(use[:, None], MIX * cleaned + (1 - MIX) * base, base)
    nmv = np.array([emit.get(int(x), '') for x in mi])
    print('paint mats:', {k: int((nmv == k).sum()) for k in sorted(set(nmv.tolist()))})
    ll = ccl @ np.array([.3, .59, .11])
    for nm_, col_ in MATCOL.items():                                     # calm material colours (no rust): the sheet only gives a +-8 % light variation
        sel_ = (nmv == nm_) & ~keep & ~isglow
        if sel_.any():
            var = np.clip(ll[sel_] / max(ll[sel_].mean(), 1.0), .93, 1.07)
            out[sel_] = np.array(col_, np.float32)[None, :] * var[:, None]
    wingf = np.isin(nmv, ['wing', 'wing2', 'wing3']) & ~keep             # wings: three calm gold tones, no sheet speckle
    wcol = np.where((nmv == 'wing')[:, None], WING_A, np.where((nmv == 'wing3')[:, None], WING_C, WING_B))
    out = np.where(wingf[:, None], wcol[:, :3] * np.ones((1, 3)), out)
    rs_ = np.random.RandomState(11)                                      # gold highlights: every 4th wing face catches the light, a few sit in shade
    gr_ = np.ones(len(out), np.float32)                                  # gradient: dark at the wing root, pale gold at the feather tips
    for sd_ in (1.0, -1.0):
        ws_ = wingf & (np.sign(cen[:, 1]) == sd_)
        if ws_.sum() < 20:
            continue
        ay_ = np.abs(cen[ws_, 1])
        rt_ = cen[ws_][ay_ <= np.percentile(ay_, 4)].mean(axis=0)
        dd_ = np.linalg.norm(cen[ws_] - rt_[None, :], axis=1)
        gr_[ws_] = np.clip(dd_ / max(np.percentile(dd_, 98), 1e-4), 0, 1)
    gv_ = .70 + .52 * gr_ ** .8
    wl_ = np.minimum(out * gv_[:, None] * (1 + .05 * (rs_.rand(len(out))[:, None] - .5)), 255.0)
    tip_ = np.clip((gr_ - .55) / .45, 0, 1) ** 1.5 * .30
    wl_ = wl_ + (255.0 - wl_) * tip_[:, None]
    out = np.where(wingf[:, None], wl_, out)
    stn_ = np.isin(nmv, ['teal', 'teal2', 'teal3']) & ~keep              # stone: mottled light/dark faces
    sf_ = np.where(rs_.rand(len(out)) > .5, 1.07, .93)
    out = np.where(stn_[:, None], out * sf_[:, None], out)
    dk = np.isin(nmv, ['bronzedark', 'dark2']) & ~keep                   # joints / hands stay dark
    out = np.where(dk[:, None], .5 * out + .5 * np.array(PAL['dark'], np.float32), out)
    out = out * ao[:, None]                                              # dark seams where parts meet
    if nolight:                                                          # dark window keeps the lattice relief; the glow is a live overlay
        dk = np.array([66., 48., 26.])
        out = np.where(isglow[:, None], dk[None, :] * np.clip(lum / 175.0, .55, 1.25)[:, None], out)
    elif os.environ.get('LANTERN_WINTINT', '0') == '1':                  # lit window (the rig bake): the material's own amber (glow/glow2/glow3) with a little of the sheet's relief, so it reads as light and not as plaster
        out = np.where(isglow[:, None], np.array([255., 168., 30.], np.float32)[None, :] * np.clip(lum / 175.0, .75, 1.2)[:, None], out)
    out = out * DARK
    lin =(out / 255.0) ** LIN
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
    me.materials.append(mat)
    pi = len(me.materials) - 1
    gm = bpy.data.materials.new('sheetglow')
    gm.use_nodes = True
    nt2 = gm.node_tree
    b2 = nt2.nodes['Principled BSDF']
    n2 = nt2.nodes.new('ShaderNodeVertexColor')
    n2.layer_name = 'Col'
    nt2.links.new(n2.outputs['Color'], b2.inputs['Base Color'])
    if not nolight:
        nt2.links.new(n2.outputs['Color'], b2.inputs['Emission Color'])
        b2.inputs['Emission Strength'].default_value = .45
    b2.inputs['Roughness'].default_value = 1.0
    me.materials.append(gm)
    gi = len(me.materials) - 1
    for k, poly in enumerate(me.polygons):
        if not keep[k]:
            poly.material_index = gi if isglow[k] else pi
    print('painted faces %d of %d (hidden %d, glow-like rejected %d)' % ((~keep).sum(), npoly, hidden.sum(), (glowlike & ~keep).sum()))
