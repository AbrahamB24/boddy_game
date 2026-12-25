"""Grove owl: body = projection copy of the sheet (like gorilla_copy.py), own parts stay separate primitives.

    blender --background --python tool/blender/owlplant_copy.py -- --out <dir> [--stage 1] [--views front,q,side,back] [--cfg cfg.json] [--inflate 1.10]

1. the primitive body (torso, haunch, chest, legs, head, face discs; inflated) is voxelised on its own
2. its occupancy grid is CUT with the visual hull of the sheet silhouettes (front/back union of both halves, side) -> one mesh
3. every visible voxel face takes the colour of the sheet view that sees it (smoothed normals -> one dominant view per region, emission only = sheet brightness 1:1)
4. wings, tail, antlers, lotus, crest, leaves, beak, feet and the PHOENIX-RECIPE EYES stay separate primitives (eyes moved to the sheet's eye position)
Ferns: --noflora style (nature layer), recorded in owlplant_sN_nature.json.
"""
import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import owlplant as op  # noqa: E402
import phoenix as ph  # noqa: E402
import phoenix3 as p3  # noqa: E402
import cute_monsters as cm  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True)
ap.add_argument('--stage', type=int, default=1)
ap.add_argument('--views', default='front,q,side,back')
ap.add_argument('--cfg', default='')
ap.add_argument('--inflate', type=float, default=1.10)
ap.add_argument('--samples', type=int, default=12)
ap.add_argument('--size', type=int, default=640)
ap.add_argument('--thin', type=int, default=1)
ap.add_argument('--smooth', type=float, default=.045)
ap.add_argument('--blur', type=int, default=1)
ap.add_argument('--noflora', action='store_true')
ap.add_argument('--set', default='')
ap.add_argument('--bodyonly', action='store_true')
ap.add_argument('--obl', type=float, default=.2)
ap.add_argument('--carve', type=float, default=0)
ap.add_argument('--wingfix', type=int, default=1)
ap.add_argument('--hobl', type=float, default=.9)
ap.add_argument('--lumfloor', type=float, default=.0)
ap.add_argument('--eyek', type=float, default=1.0)
ap.add_argument('--texmed', type=int, default=0)
ap.add_argument('--smoothocc', type=int, default=0)
ap.add_argument('--seam', type=float, default=.0)
ap.add_argument('--eyezone', type=float, default=0.0)
ap.add_argument('--median', type=float, default=.0)
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
st = A.stage
if A.cfg and os.path.exists(A.cfg):
    op.OVER.update(json.load(open(A.cfg)))
os.makedirs(A.out, exist_ok=True)

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, '..', '..', 'docs', 'reference', 'owl_plant_sheet.png')
BANDS = {0: (50, 232), 1: (288, 482), 2: (518, 728)}
COLS = {'front': (30, 312), 'q': (395, 655), 'side': (715, 1015), 'back': (1030, 1320)}
LIN = 2.2


# ── sheet ──
def load_sheet():
    img = bpy.data.images.load(SHEET)
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    return a[:, :, :3] * 255


def _dil(a, n=1):
    for _ in range(n):
        b_ = a.copy()
        b_[1:, :] |= a[:-1, :]
        b_[:-1, :] |= a[1:, :]
        b_[:, 1:] |= a[:, :-1]
        b_[:, :-1] |= a[:, 1:]
        a = b_
    return a


def _ero(a, n=1):
    return ~_dil(~a, n)


def fill_holes(m):
    bg = ~m
    reach = np.zeros_like(m)
    reach[0, :] = bg[0, :]; reach[-1, :] = bg[-1, :]; reach[:, 0] = bg[:, 0]; reach[:, -1] = bg[:, -1]
    for _ in range(400):
        n = _dil(reach) & bg
        if (n == reach).all():
            break
        reach = n
    return ~reach


def sheet_ref(st):
    sh = load_sheet()
    ref = {}
    y0, y1 = BANDS[st]
    for v in ('front', 'side', 'back'):
        x0, x1 = COLS[v]
        reg = sh[y0:y1, x0:x1]
        mx, mn = reg.max(axis=2), reg.min(axis=2)
        lum = reg @ np.array([.3, .59, .11])
        m = ((mx - mn) > 38) | (lum > 110)
        m = _ero(_dil(m, 2), 2)
        m = fill_holes(m)
        ys, xs = np.where(m)
        sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        ref[v] = (reg[sl], m[sl])
    return ref


REF = sheet_ref(st)
WING = {1: (.25, 1.0, .41, .80), 2: (.20, .97, .39, .77)}      # side view: folded wing zone (u0, u1, v0, v1 as fractions of the silhouette box)

WINGB = {1: (.0, 1.0, .30, .66)}     # back view: the wings hide the torso


def fix_wing(rgb, m, zone):
    """The sheet's side view shows the folded wing across the flank. Keep the feather-row relief (lightness) but force the hue to the body olive,
    so no teal band / dark wing shadow is projected onto the torso."""
    h, w = m.shape
    z = np.zeros_like(m)
    z[int(h * zone[2]):int(h * zone[3]), int(w * zone[0]):int(w * zone[1])] = True
    z &= m
    lum = rgb @ np.array([.3, .59, .11])
    med = np.median(lum[z])
    base = np.array([128., 156., 70.])
    k = np.clip(lum / med, .8, 1.2)
    out = rgb.copy()
    out[z] = np.clip(base[None, :] * k[z][:, None], 0, 255)
    return out


if A.wingfix and st in WING:
    REF['side'] = (fix_wing(REF['side'][0], REF['side'][1], WING[st]), REF['side'][1])
    if st in WINGB:
        REF['back'] = (fix_wing(REF['back'][0], REF['back'][1], WINGB[st]), REF['back'][1])
BLUR = {}
for k, (rgb, m) in REF.items():                 # 3x3 box mean of the sheet colours (a voxel face covers ~2 sheet pixels)
    r = rgb.copy()
    if A.blur:
        r = sum(np.roll(np.roll(rgb, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0
    BLUR[k] = r



def med3(a):
    st_ = np.stack([np.roll(np.roll(a, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)
    return np.median(st_, axis=0)


for _ in range(A.texmed):                       # calmer flanks: 3x3 median on the side / back pictures (keeps edges, kills specks)
    for k in ('side', 'back'):
        BLUR[k] = med3(BLUR[k])


# ── voxel helpers (from gorilla_copy.py) ──
def occupancy(ob):
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(n, 3)
    e = np.array([(me.vertices[ed.vertices[0]].co - me.vertices[ed.vertices[1]].co).length for ed in me.edges[:2000]])
    cs = float(np.median(e))
    o = co.min(axis=0)
    dims = np.round((co.max(axis=0) - o) / cs).astype(int)
    occ = np.zeros(dims, bool)
    events = {}
    for pl in me.polygons:
        nz = pl.normal.z
        if abs(nz) < .9:
            continue
        c = pl.center
        ix, iy = int((c.x - o[0]) / cs), int((c.y - o[1]) / cs)
        k = int(round((c.z - o[2]) / cs))
        events.setdefault((ix, iy), []).append((k, 1 if nz < 0 else -1))
    for (ix, iy), ev in events.items():
        ev.sort()
        depth, start = 0, 0
        for k, t in ev:
            if t == 1:
                if depth == 0:
                    start = k
                depth += 1
            else:
                depth -= 1
                if depth == 0 and 0 <= ix < dims[0] and 0 <= iy < dims[1]:
                    occ[ix, iy, start:k] = True
    return occ, o, cs


def drop_thin(occ, n=2):
    for _ in range(n):
        o = occ
        px = np.zeros_like(o); px[1:] = o[:-1]
        nx = np.zeros_like(o); nx[:-1] = o[1:]
        py = np.zeros_like(o); py[:, 1:] = o[:, :-1]
        ny = np.zeros_like(o); ny[:, :-1] = o[:, 1:]
        pz = np.zeros_like(o); pz[:, :, 1:] = o[:, :, :-1]
        nz_ = np.zeros_like(o); nz_[:, :, :-1] = o[:, :, 1:]
        occ = o & (px | nx) & (py | ny) & (pz | nz_)
    return occ


def mesh_from(occ, o, cs):
    verts, faces = [], []
    nx, ny, nz = occ.shape
    pad = np.zeros((nx + 2, ny + 2, nz + 2), bool)
    pad[1:-1, 1:-1, 1:-1] = occ
    QUADS = {(1, 0, 0): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], (-1, 0, 0): [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)],
             (0, 1, 0): [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)], (0, -1, 0): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
             (0, 0, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], (0, 0, -1): [(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)]}
    for d, q in QUADS.items():
        nb = pad[1 + d[0]:nx + 1 + d[0], 1 + d[1]:ny + 1 + d[1], 1 + d[2]:nz + 1 + d[2]]
        cells = np.argwhere(occ & ~nb)
        base = len(verts)
        corners = (cells[:, None, :] + np.array(q)[None, :, :]) * cs + o
        verts.extend(corners.reshape(-1, 3).tolist())
        k = np.arange(len(cells)) * 4 + base
        faces.extend(np.stack([k, k + 1, k + 2, k + 3], axis=1).tolist())
    me = bpy.data.meshes.new('owlbody')
    me.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=cs * .01)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('owlbody', me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ── frames: model <-> sheet pixels per view (height-normalised, like owlplant_ov) ──
class Frame:
    def __init__(s, bbox):
        (x0, y0, z0), (x1, y1, z1) = bbox
        s.z0, s.z1, s.xmax, s.yc = z0, z1, x1, (y0 + y1) / 2
        s.H = z1 - z0

    front_s = None

    def scale(s, view):
        if view == 'front' and s.front_s:
            return s.front_s
        return s.H / REF[view][1].shape[0]

    def uv(s, view, x, y, z):
        h, w = REF[view][1].shape
        sc = s.scale(view)
        v = h - (z - s.z0) / sc
        if view == 'front':
            u = w / 2 + (y - 0) / sc
        elif view == 'back':
            u = w / 2 - (y - 0) / sc
        else:                                              # side: sheet looks at the +y side, head to the left; front edge of the mask = model's front
            u = (s.xmax - x) / sc
        return u, v


def hull_cut(occ, o, cs, fr):
    nx, ny, nz = occ.shape
    xs = o[0] + (np.arange(nx) + .5) * cs
    ys = o[1] + (np.arange(ny) + .5) * cs
    zs = o[2] + (np.arange(nz) + .5) * cs
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')

    def look(m, u, v):
        h, w = m.shape
        ui, vi = np.floor(u).astype(int), np.floor(v).astype(int)
        ok = (ui >= 0) & (ui < w) & (vi >= 0) & (vi < h)
        r = np.zeros(u.shape, bool)
        r[ok] = m[vi[ok], ui[ok]]
        return r
    keep = occ.copy()
    for view in ('front', 'back'):
        m = REF[view][1]
        m = _dil(m | m[:, ::-1], 1)
        u, v = fr.uv(view, X, Y, Z)
        keep &= look(m, u, v)
    m = _dil(REF['side'][1], 1)
    u, v = fr.uv('side', X, Y, Z)
    keep &= look(m, u, v)
    print('cells', int(occ.sum()), '-> kept', int(keep.sum()))
    return keep


FUR = np.array([.30, .36, .16])


CREAM = np.array([.93, .88, .70])
EYEZ = None


def paint(ob, fr):
    def look(view, c):
        rgb, m = REF[view]
        u, v = fr.uv(view, c.x, abs(c.y) if view == 'side' else c.y, c.z)
        h, w = m.shape
        ui, vi = int(np.clip(u, 0, w - 1)), int(np.clip(v, 0, h - 1))
        if not m[vi, ui]:
            ys, xs = np.where(m[max(vi - 6, 0):vi + 7, max(ui - 6, 0):ui + 7])
            if len(xs):
                k = np.argmin((ys - min(6, vi)) ** 2 + (xs - min(6, ui)) ** 2)
                vi, ui = max(vi - 6, 0) + ys[k], max(ui - 6, 0) + xs[k]
        return np.clip(BLUR[view][vi, ui] / 255.0, 0, 1)

    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    npoly = len(me.polygons)
    cen = np.empty(npoly * 3, np.float32)
    me.polygons.foreach_get('center', cen)
    cen = cen.reshape(npoly, 3)
    nrms = np.empty(npoly * 3, np.float32)
    me.polygons.foreach_get('normal', nrms)
    nrms = nrms.reshape(npoly, 3)
    kd = KDTree(npoly)
    for i in range(npoly):
        kd.insert(cen[i], i)
    kd.balance()
    snrm = np.zeros_like(nrms)
    for i in range(npoly):
        ids = [j for (_, j, _) in kd.find_range(cen[i], A.smooth)]
        v = nrms[ids].sum(axis=0)
        snrm[i] = v / max(np.linalg.norm(v), 1e-6)
    cols = np.zeros((len(me.loops), 4), np.float32)
    cols[:, 3] = 1.0
    face_col = np.zeros((npoly, 3))
    seen = np.zeros(npoly, bool)
    topf = np.zeros(npoly, bool)
    for poly in me.polygons:
        i = poly.index
        sn = snrm[i]
        ax = int(np.argmax(np.abs(sn)))
        sgn = 1 if sn[ax] > 0 else -1
        dvec = Vector([float(sgn) if k == ax else 0.0 for k in range(3)])
        c = poly.center
        if ax == 2:
            view = 'top'
        elif ax == 0:
            view = 'front' if sgn > 0 else 'back'
        else:
            view = 'side'
        if view == 'top':                                       # no top view on the sheet: colour is taken from the neighbouring side faces afterwards
            topf[i] = True
            if st == 0:
                pass
            elif sn[2] > 0 and c.z < fr.z0 + .66 * fr.H:                                       # upper surface: oblique projection of the flank picture (rows wrap over the back)
                rgb, m = REF['side']
                h, w = m.shape
                u, v = fr.uv('side', c.x, 0, c.z + (A.obl - abs(c.y)) * .8)
                zn = WING.get(st, (.25, 1., .41, .8))
                ui, vi = int(np.clip(u, w * zn[0] + 2, w * zn[1] - 2)), int(np.clip(v, h * zn[2] + 3, h * zn[3] - 3))     # stay inside the (recoloured) wing zone: no fern / shadow rows
                face_col[i] = np.clip(BLUR['side'][vi, ui] / 255.0, 0, 1)
                seen[i] = True
            elif sn[2] > 0:                                     # head top: oblique projection of the front picture (leaf crest / feather rows over the crown)
                rgb, m = REF['front']
                h, w = m.shape
                u, v = fr.uv('front', 0, c.y, c.z + (fr.xhead - c.x) * A.hobl)
                ui, vi = int(np.clip(u, 0, w - 1)), int(np.clip(v, h * .15, h - 1))      # below the lotus rows
                face_col[i] = np.clip(BLUR['front'][vi, ui] / 255.0, 0, 1)
                seen[i] = True
            continue
        hit = bvh.ray_cast(c + poly.normal * .004 + dvec * .004, dvec, 6.0)
        if hit[0] is not None:
            face_col[i] = FUR
            continue
        seen[i] = True
        col = look(view, c)
        oth = 1 if ax == 0 else 0
        wa, wb = abs(sn[ax]), abs(sn[oth])
        if A.seam > 0 and ax != 2 and wa - wb < A.seam and wb > 0.05:        # no hard colour edge where two sheet views meet: blend over a band
            v2 = ('front' if sn[0] > 0 else 'back') if oth == 0 else 'side'
            t = .5 * (1 - (wa - wb) / A.seam)
            col = col * (1 - t) + look(v2, c) * t
        if EYEZ and sn[0] > .25:                                 # the sheet's own eyes under my phoenix eyes: cover with face-disc cream
            ey_, ez_, er_ = EYEZ
            d_ = math.hypot(abs(c.y) - ey_, c.z - ez_)
            if d_ < er_ * 1.3:
                wgt = 1.0 if d_ < er_ else 1 - (d_ - er_) / (er_ * .3)
                col = col * (1 - wgt) + CREAM * wgt
        face_col[i] = col
    # top/bottom/hidden faces take the median colour of filled neighbours; repeat with growing radius until everything is filled
    filled = seen.copy()
    for rad in (.05, .08, .12, .2, .4):
        todo = np.where(~filled)[0]
        if not len(todo):
            break
        newc = {}
        for i in todo:
            ids = [j for (_, j, _) in kd.find_range(cen[i], rad) if filled[j]]
            if ids:
                newc[i] = np.median(face_col[ids], axis=0)
        for i, c_ in newc.items():
            face_col[i] = c_
            filled[i] = True
    if A.median > 0:                                    # speck filter: median over the neighbours (never mixes across the sheet's dominant views)
        vid = np.zeros(npoly, int)
        for i in range(npoly):
            vid[i] = int(np.argmax(np.abs(snrm[i])))
        out_c = face_col.copy()
        for i in range(npoly):
            ids = [j for (_, j, _) in kd.find_range(cen[i], A.median) if vid[j] == vid[i]]
            if len(ids) > 3:
                out_c[i] = np.median(face_col[ids], axis=0)
        face_col = out_c
    if A.lumfloor > 0:                                   # dark specks on the torso (shadows / gaps of the sheet) -> lift to the floor, head zone keeps its brows/pupils
        lumf = face_col @ np.array([.3, .59, .11])
        low = (lumf < A.lumfloor) & (cen[:, 2] < fr.z0 + .62 * fr.H) & (snrm[:, 0] < .4)
        olive = np.array([.50, .61, .27])
        face_col[low] = np.clip(olive[None, :] * (.85 + 1.2 * lumf[low])[:, None], 0, 1)
        print('lifted', int(low.sum()))
    for poly in me.polygons:
        for li in poly.loop_indices:
            cols[li, :3] = face_col[poly.index] ** LIN
    attr.data.foreach_set('color', cols.reshape(-1))
    mat = bpy.data.materials.new('sheetpaint')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    node = nt.nodes.new('ShaderNodeVertexColor')
    node.layer_name = 'Col'
    bsdf.inputs['Base Color'].default_value = (0, 0, 0, 1)
    nt.links.new(node.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 1.0
    bsdf.inputs['Roughness'].default_value = 1.0
    me.materials.clear()
    me.materials.append(mat)
    for poly in me.polygons:
        poly.material_index = 0
    print('painted: seen', int(seen.sum()), 'hidden', int((~seen).sum()))


def measure_eyes(fr):
    """Dark pupils in the sheet's front view (head zone) -> world y,z of the +y eye."""
    rgb, m = REF['front']
    h, w = m.shape
    dark = (rgb.max(axis=2) < 70) & m
    zone = np.zeros_like(dark)
    zr = {0: (.12, .40), 1: (.12, .42), 2: (.20, .52)}[st]
    zone[int(h * zr[0]):int(h * zr[1]), int(w * .30):int(w * .70)] = True
    dark &= zone
    ys, xs = np.where(dark)
    left, right = xs < w / 2, xs >= w / 2
    if left.sum() < 4 or right.sum() < 4:
        return None
    half = (xs[right].mean() - xs[left].mean()) / 2
    cv = np.concatenate([ys[left], ys[right]]).mean()
    mine = [o_ for o_ in b.objs if o_.material_slots and o_.material_slots[0].material and o_.material_slots[0].material.name.split('.')[0] == 'dark' and o_.location.y > 0]
    if mine:                                           # vertical anchor: sheet eye row <-> MY eye height (feet stay at the bottom), so the sheet's face lands on my face
        fr.front_s = (mine[0].location.z - fr.z0) / (h - cv)
    sc = fr.scale('front')
    ey = half * sc
    ez = mine[0].location.z if mine else fr.z0 + (h - cv) * sc
    print('sheet eyes: half spacing', round(ey, 3), 'z', round(ez, 3))
    return ey, ez


# ── build ──
bpy.ops.wm.read_factory_settings(use_empty=True)
tw.SMOOTH_MATS = True
tw.DEPTH = 8
op.set_cfg(st, op.OVER.get(str(st)) or op.OVER.get(st))
for kv in [q for q in A.set.split(',') if q]:
    k_, v_ = kv.split('=')
    op.CF[k_] = float(v_)
op.CF['scl'] = 0.0                                             # the projection brings the feather scales
b = ph.P(op.pal_for(st), 1.0)
PROJM = {'body', 'head', 'belly', 'belly2', 'disc', 'disc2'}
FLAG = {'on': False}
_E, _L = cm.B.E, cm.B.L


def E_wrap(s, x, y, z, rx, ry, rz, m, tilt=None):
    on = FLAG['on'] and m in PROJM
    if on:
        rx, ry, rz = rx * A.inflate, ry * A.inflate, rz * A.inflate
    _E(s, x, y, z, rx, ry, rz, m, tilt)
    if on:
        s.objs[-1]['proj'] = 1


def L_wrap(s, p0, p1, r0, r1, m, seg=12):
    _L(s, p0, p1, r0, r1, m, seg)
    if FLAG['on'] and m in PROJM and st != 0:
        s.objs[-1]['proj'] = 1


cm.B.E, cm.B.L = E_wrap, L_wrap
for nm in (('stage0',) if st == 0 else ('griffin_body', 'griffin_legs', 'owl_head')):
    f0 = getattr(op, nm)

    def mk(f0):
        def w(*a, **k):
            FLAG['on'] = True
            try:
                return f0(*a, **k)
            finally:
                FLAG['on'] = False
        return w
    setattr(op, nm, mk(f0))
op.STAGES = {0: op.stage0, 1: op.stage1, 2: op.stage2}
op.REC = A.noflora
op.NAT.clear()
op.STAGES[st](b)
op.REC = False
proj = [o_ for o_ in b.objs if o_.get('proj')]
rest = [o_ for o_ in b.objs if not o_.get('proj')]
print('objects: projected', len(proj), 'separate', len(rest))

bpy.context.view_layer.update()
lo, hi = np.array([1e9] * 3), np.array([-1e9] * 3)
for o_ in b.objs:
    for c in o_.bound_box:
        w_ = o_.matrix_world @ Vector(c)
        lo = np.minimum(lo, [w_.x, w_.y, w_.z])
        hi = np.maximum(hi, [w_.x, w_.y, w_.z])
fr = Frame((tuple(lo), tuple(hi)))
fr.xhead = op.g('hx') + .15
me0 = measure_eyes(fr)
print('model bbox', lo.round(3), hi.round(3))

vox = tw.voxelise(proj)
occ, o, cs = occupancy(vox)
bpy.data.objects.remove(vox)
occ = hull_cut(occ, o, cs, fr)
occ = drop_thin(occ, A.thin)


def carve(occ, o, cs, fr, strength):
    """Recess the dark seams of the sheet's feather rows into the surface (1 voxel deep): relief instead of flat terraces."""
    nx, ny, nz = occ.shape
    xs = o[0] + (np.arange(nx) + .5) * cs
    ys = o[1] + (np.arange(ny) + .5) * cs
    zs = o[2] + (np.arange(nz) + .5) * cs
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    pad = np.zeros((nx + 2, ny + 2, nz + 2), bool)
    pad[1:-1, 1:-1, 1:-1] = occ
    pyp, pym = ~pad[1:-1, 2:, 1:-1], ~pad[1:-1, :-2, 1:-1]
    pxp, pxm = ~pad[2:, 1:-1, 1:-1], ~pad[:-2, 1:-1, 1:-1]
    zmax = fr.z0 + .66 * fr.H
    cut = np.zeros_like(occ)
    for view, sel in (('side', (pyp | pym)), ('front', pxp), ('back', pxm)):
        rgb, m = REF[view]
        lum = rgb @ np.array([.3, .59, .11])
        mean = sum(np.roll(np.roll(lum, dy, 0), dx, 1) for dy in range(-3, 4) for dx in range(-3, 4)) / 49.0
        d = lum - mean
        u, v = fr.uv(view, X, np.abs(Y) if view == 'side' else Y, Z)
        h, w = m.shape
        ui, vi = np.clip(u.astype(int), 0, w - 1), np.clip(v.astype(int), 0, h - 1)
        dd = d[vi, ui]
        cut |= occ & sel & (dd < -strength) & (Z < zmax)
    # never open the body up: only carve where the body is at least 3 voxels thick behind the cell
    def er(a):
        p = np.zeros((nx + 2, ny + 2, nz + 2), bool)
        p[1:-1, 1:-1, 1:-1] = a
        return a & p[2:, 1:-1, 1:-1] & p[:-2, 1:-1, 1:-1] & p[1:-1, 2:, 1:-1] & p[1:-1, :-2, 1:-1] & p[1:-1, 1:-1, 2:] & p[1:-1, 1:-1, :-2]
    core = er(occ)
    pc = np.zeros((nx + 2, ny + 2, nz + 2), bool)
    pc[1:-1, 1:-1, 1:-1] = core
    near = pc[2:, 1:-1, 1:-1] | pc[:-2, 1:-1, 1:-1] | pc[1:-1, 2:, 1:-1] | pc[1:-1, :-2, 1:-1] | pc[1:-1, 1:-1, 2:] | pc[1:-1, 1:-1, :-2] | core
    cut &= near
    out = occ & ~cut
    print('carved', int(cut.sum()))
    return out


if A.carve > 0:
    occ = carve(occ, o, cs, fr, A.carve)
for _ in range(A.smoothocc):                       # round off bumps / terraces: box blur of the occupancy, threshold .5
    p_ = np.zeros((occ.shape[0] + 2, occ.shape[1] + 2, occ.shape[2] + 2), np.float32)
    p_[1:-1, 1:-1, 1:-1] = occ
    acc = sum(p_[1 + dx:occ.shape[0] + 1 + dx, 1 + dy:occ.shape[1] + 1 + dy, 1 + dz:occ.shape[2] + 1 + dz] for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)) / 27.0
    occ = acc >= .45
body = mesh_from(occ, o, cs)
if me0 and A.eyezone > 0:
    EYEZ = (me0[0], me0[1], me0[0] * A.eyezone)
paint(body, fr)

# eyes onto the sheet's eye position (phoenix recipe stays, never projected)
EYEM = {'dark', 'white', 'eyewhite', 'brow'}
eye_objs = [o_ for o_ in rest if o_.material_slots and o_.material_slots[0].material and o_.material_slots[0].material.name.split('.')[0] in EYEM]
if st == 0:                                              # the chick has no brow ridge (green discs under the eyes)
    for o_ in [q for q in eye_objs if q.material_slots[0].material.name.split('.')[0] == 'brow']:
        eye_objs.remove(o_)
        rest.remove(o_)
        bpy.data.objects.remove(o_)
me_ = me0
if me_ and eye_objs:
    ey, ez = me_
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    for sg in (-1, 1):
        side = [o_ for o_ in eye_objs if o_.location.y * sg > 0]
        darks = [o_ for o_ in side if o_.material_slots[0].material.name.split('.')[0] == 'dark']
        if not darks:
            continue
        d0 = darks[0].location.copy()
        hit = bvh.ray_cast(Vector((5, sg * ey, ez)), Vector((-1, 0, 0)), 10)
        if hit[0] is None:
            continue
        tgt = Vector((hit[0].x + .004, sg * ey, ez))
        for o_ in side:
            o_.location += tgt - d0
            if A.eyek != 1.0:
                o_.location = tgt + (o_.location - tgt) * A.eyek
                o_.scale = o_.scale * A.eyek
        print('eye', sg, 'surface x', round(hit[0].x, 3), 'y', round(tgt.y, 3), 'z', round(tgt.z, 3))
bpy.context.view_layer.update()
if os.environ.get('OWL_DEBUG'):
    for o_ in rest:
        if o_.location.x > .15 and abs(o_.location.y) < .25 and o_.location.z > .5:
            print('REST', o_.material_slots[0].material.name if o_.material_slots else '-', [round(v, 3) for v in o_.location], [round(v, 3) for v in o_.dimensions])
if A.bodyonly:
    for o_ in rest:
        bpy.data.objects.remove(o_)
else:
    tw.voxelise(rest)

# ── render ──
K.lighting(sky=0.9, sun=4.5)
K.rim_light(Vector((-0.6, 0.5, 0.7)))
sc = bpy.context.scene
allobj = [o_ for o_ in sc.objects if o_.type == 'MESH']
corners = [o_.matrix_world @ Vector(c) for o_ in allobj for c in o_.bound_box]
c = sum(corners, Vector()) / len(corners)
c = Vector(((min(q.x for q in corners) + max(q.x for q in corners)) / 2, (min(q.y for q in corners) + max(q.y for q in corners)) / 2,
            (min(q.z for q in corners) + max(q.z for q in corners)) / 2))
sc.render.resolution_x = sc.render.resolution_y = A.size
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = A.samples
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
ortho = 2.05 * max((q - c).length for q in corners)
nat = {}
for v in A.views.split(','):
    cam = bpy.data.cameras.new('cam_' + v)
    cam.type = 'ORTHO'
    co = bpy.data.objects.new('cam_' + v, cam)
    sc.collection.objects.link(co)
    co.location = c + p3.VIEWS[v]
    co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()
    cam.ortho_scale = ortho * .85
    sc.camera = co
    bpy.context.view_layer.update()
    if A.noflora:
        nat[v] = op.export_nature(sc, co, cam, c, body)
    K.render(os.path.join(A.out, 'owlplant_s%d_%s.png' % (st, v)))
if A.noflora:
    with open(os.path.join(A.out, 'owlplant_s%d_nature.json' % st), 'w') as fh:
        json.dump(dict(stage=st, size=A.size, views=nat), fh)
