"""Live-element anchors for ANY rigid-voxel monster rig (monster_rig.Rig), in the fire tiger's fire.json format
(docs/monster_standard.md section 1; Flutter: lib/features/creatures/widgets/fire_overlay.dart, FireAnchors).

Nine anchors per frame, each = x, y, upx, upy in SOURCE pixels of the baked cell (up = 0.1 model units, so its length is the pixel
size of 0.1 units): c0..c6 = a line over the body (front -> back, where the element is born), 7 = tail tip, 8 = head (kept free of
glow / a second emitter, depending on the style).

    import live_anchors as la
    AN = la.auto(rig, line=('body',), carriers=('torso',), tail='tail', head='head')      # rest-pose points, each riding on a part
    la.export(rig, table, AN, out_json, map_k, battle=('calm', 'idle', 'attack', 'hurt'), map_clips=('walk', 'calm'))

The caller must set up gb.battle_camera exactly as for the bake (same pad default, same gb.ANIMS) - export() sets gb.ANIMS itself to
the battle clips, like monster_rig.bake does.
"""
import json
import math
import os

import bpy
from mathutils import Vector

import glimmergnaw_bake as gb
import render_building as rb

# Bake speed (Teil-B lines only, the shared gb.engine stays untouched): keep the Cycles scene between frames, only the rigid
# parts' transforms change from frame to frame, so the voxel meshes are not re-synced and their BVHs not rebuilt every frame.
if not getattr(gb.engine, '_persistent', False):
    _engine0 = gb.engine

    def _engine(samples):
        _engine0(samples)
        bpy.context.scene.render.use_persistent_data = True

    _engine._persistent = True
    gb.engine = _engine


def _verts(part):
    ob = bpy.data.objects.get('vox_' + part)
    if ob is None:
        return []
    M = ob.matrix_world
    return [M @ v.co for v in ob.data.vertices]


def auto(rig, line, carriers=None, tail=None, head=None, lo=.10, hi=.90, inset=.015, band=.40, mode='top', tail_mode='far',
         line_pts=None):
    """Rest-pose anchor points: [(part, Vector)] * 9.

    line      parts whose TOP surface carries c0..c6 (front = +x first). mode 'top' = highest voxel in an x slab near the midline;
              mode 'rim' = the widest +y outline at mid height (for round bells/shells seen from the side).
    carriers  part each line point rides on (default: the line part that owns the nearest vertex).
    tail      part whose farthest vertex from its pivot is the tail anchor (None = last line point).
    head      part whose top centre is the head anchor (None = first line point).
    line_pts  explicit world points instead of the automatic line (list of 7).
    """
    rig.reset()
    bpy.context.view_layer.update()
    own = []
    for p in line:
        for v in _verts(p):
            own.append((p, v))
    if not own:
        raise RuntimeError('no voxels in line parts %s' % (line,))
    pts = []
    if line_pts:
        pts = [Vector(p) for p in line_pts]
    else:
        xs = [v.x for _, v in own]
        x0, x1 = min(xs), max(xs)
        ym = max(abs(v.y) for _, v in own) or 1.0
        w = (x1 - x0) / 10.0
        for i in range(7):
            f = lo + (hi - lo) * i / 6.0
            x = x1 - f * (x1 - x0)
            sel = [v for _, v in own if abs(v.x - x) < w and abs(v.y) < band * ym] or [v for _, v in own if abs(v.x - x) < 2 * w]
            if mode == 'rim':
                zs = sorted(v.z for v in sel)
                zm = zs[len(zs) // 2]
                v = max((v for v in sel if abs(v.z - zm) < .1 * (zs[-1] - zs[0] + 1e-6)), key=lambda q: q.y, default=sel[0])
                pts.append(Vector((x, 0.0, v.z)))
            else:
                pts.append(Vector((x, 0.0, max(v.z for v in sel) - inset)))
    res = []
    for i, p in enumerate(pts):
        if carriers:
            part = carriers[min(i, len(carriers) - 1)]
        else:
            part = min(own, key=lambda pv: (pv[1] - p).length_squared)[0]
        res.append((part, p))
    if tail:
        tv = _verts(tail)
        piv = rig.piv[tail].matrix_world.translation
        if tail_mode == 'top':
            tp = max(tv, key=lambda v: v.z)
        else:
            tp = max(tv, key=lambda v: (v - piv).length_squared)
        res.append((tail, tp.copy()))
    else:
        res.append(res[6])
    if head:
        hv = _verts(head)
        c = sum(hv, Vector()) / len(hv)
        top = max(v.z for v in hv)
        res.append((head, Vector((c.x, 0.0, top - .25 * (top - c.z)))))
    else:
        res.append(res[0])
    return res


def _empties(rig, AN):
    pairs = []
    for part, p in AN:
        piv = rig.piv[part]
        pair = []
        for o_ in ((0, 0, 0), (0, 0, .1)):
            e = bpy.data.objects.new('an', None)
            bpy.context.scene.collection.objects.link(e)
            e.location = (p[0] + o_[0], p[1] + o_[1], p[2] + o_[2])
            bpy.context.view_layer.update()
            e.parent = piv
            e.matrix_parent_inverse = piv.matrix_world.inverted()
            pair.append(e)
        pairs.append(pair)
    rig.reset()
    bpy.context.view_layer.update()
    return pairs


def _rows(rig, table, names, pairs, W, H):
    from bpy_extras.object_utils import world_to_camera_view as w2c
    sc_, cam_ = bpy.context.scene, bpy.context.scene.camera
    clips = {}
    for name in names:
        if name not in table:
            continue
        n, fps, loop, fn = table[name]
        frames = []
        for i in range(n):
            rig.reset()
            fn(rig, i / n)
            bpy.context.view_layer.update()
            row = []
            for e0, e1 in pairs:
                v0 = w2c(sc_, cam_, e0.matrix_world.translation)
                v1 = w2c(sc_, cam_, e1.matrix_world.translation)
                x0, y0 = v0.x * W, (1 - v0.y) * H
                x1, y1 = v1.x * W, (1 - v1.y) * H
                row += [round(x0, 1), round(y0, 1), round(x1 - x0, 2), round(y1 - y0, 2)]
            frames.append(row)
        clips[name] = frames
    rig.reset()
    return clips


def export(rig, table, AN, path, map_k, battle=('calm', 'idle', 'attack', 'hurt'), map_clips=('walk', 'calm'),
           views=('front', 'back'), headings=('se', 'ne', 'nw', 'sw')):
    """Write the anchors of every battle clip (front/back cameras of the bake) and of the map clips (4 headings) to path."""
    pairs = _empties(rig, AN)
    gb.ANIMS = {k: table[k] for k in battle if k in table}           # same framing union as monster_rig.bake's battle views
    res = {'frame': [gb.FW, gb.FH], 'order': ['c0', 'c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'tail', 'head'],
           'parts': [p for p, _ in AN], 'views': {}}
    for view in views:
        gb.battle_camera(rig, gb.VIEWS[view])
        res['views'][view] = _rows(rig, table, battle, pairs, gb.FW, gb.FH)
    if headings:
        rb.frame(1.7 * map_k, 1.7 * map_k, 5 / map_k, 0.80, 0.0, fit=False)
        sc = bpy.context.scene
        W, H = sc.render.resolution_x, sc.render.resolution_y
        res['map_frame'] = [W, H]
        for h in headings:
            rig.face.rotation_euler = (0, 0, math.radians(gb.HEADINGS[h]))
            res['views'][h] = _rows(rig, table, map_clips, pairs, W, H)
        rig.face.rotation_euler = (0, 0, 0)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    json.dump(res, open(os.path.abspath(path), 'w'), separators=(',', ':'))
    print('LIVE anchors written', path, {v: {k: len(f) for k, f in c.items()} for v, c in res['views'].items()})
    return res


def seams(table, cap, vec, rest='calm', walk='walk'):
    """Generic seam gate: every clip starts/ends in the rest clip's t=0 pose; walk loops; walk_in/out blend."""
    rv = vec(cap(table[rest][3], 0.0))
    w0, w1 = vec(cap(table[walk][3], 0.0)), vec(cap(table[walk][3], 1.0))
    expect = {(walk, 'start'): w1, (walk, 'end'): w0, ('walk_in', 'end'): w0, ('walk_out', 'start'): w1}
    worst = 0.0
    for name, (n, fps, loop, fn) in table.items():
        for t, tag in ((0.0, 'start'), (1.0, 'end')):
            v = vec(cap(fn, t))
            target = expect.get((name, tag), rv)
            dev, where = 0.0, ''
            for part in set(v) | set(target):
                a, b2 = v.get(part, [0] * 12), target.get(part, [0] * 12)
                for i, (x, y) in enumerate(zip(a, b2)):
                    d = abs(x - y) * (1.0 if i in (3, 4, 5) else 100.0)
                    if d > dev:
                        dev, where = d, '%s[%d]' % (part, i)
            worst = max(worst, dev)
            print('%-9s %-5s max deviation = %.3f %s%s' % (name, tag, dev, where, '' if dev < 0.05 else '   <-- JUMP'))
    print('WORST', round(worst, 3))
    return worst


def vec(P):
    out = {}
    for n in set(P.d) | set(P.gro) | set(P.scale):
        out[n] = list(P.d.get(n, [0, 0, 0])) + list(P.rot.get(n, [0, 0, 0])) + list(P.gro.get(n, [0, 0, 0]))
        s = P.scale.get(n)
        out[n] += [x - 1 for x in s] if isinstance(s, tuple) else [(s - 1)] * 3 if s is not None else [0, 0, 0]
    return out


# ── generic gates (lantern_anim.py attach/slide pattern, for any monster_rig.Rig) ─────────────────────
def attach(rig, table, roots, body='body', tol=.03, frac=.07, step=2):
    """No limb may come loose (docs/monster_standard.md section 3): the top `frac` of every root part's voxels is measured against
    the nearest body voxel in the body's own frame; the mean gap may not grow more than tol (body-local units) above its rest value.
    Returns [(clip, frame, part, growth)]."""
    from mathutils.kdtree import KDTree
    bv = next(v for v in rig.vox if v.name == 'vox_' + body)
    kd = KDTree(len(bv.data.vertices))
    for i, q in enumerate(bv.data.vertices):
        kd.insert(q.co, i)
    kd.balance()
    vox = {v.name[4:]: v for v in rig.vox}
    rig.reset()
    bpy.context.view_layer.update()

    def top_idx(v):
        z = [(v.matrix_world @ q.co).z for q in v.data.vertices]
        zm, zn = max(z), min(z)
        ix = [i for i, zz in enumerate(z) if zz > zm - frac * max(.2, (zm - zn) / .3)]
        return ix[::max(1, len(ix) // 150)]

    def gap(v, idx):
        inv = bv.matrix_world.inverted()
        return sum(kd.find(inv @ (v.matrix_world @ v.data.vertices[j].co))[2] for j in idx) / len(idx)
    ix = {n: top_idx(vox[n]) for n in roots if n in vox}
    rest = {n: gap(vox[n], ix[n]) for n in ix}
    bad = []
    for name, (n, fps, loop, fn) in table.items():
        worst, wn = 0.0, ''
        for i in range(0, n, step):
            rig.reset()
            fn(rig, i / n)
            bpy.context.view_layer.update()
            for nm in ix:
                g = gap(vox[nm], ix[nm]) - rest[nm]
                if g > worst:
                    worst, wn = g, nm
                if g > tol:
                    bad.append((name, i, nm, round(g, 3)))
        print('attach %-9s worst +%.3f %s' % (name, worst, wn), flush=True)
    rig.reset()
    print('DETACHED', len(bad), bad[:12])
    return bad


def slide(rig, table, feet, lift=.008):
    """Planted feet stay put: for every non-walk clip the bottom of each foot part may not drift in x/y while it is on the floor."""
    def low(part):
        if bpy.data.objects.get('vox_' + part) is None:
            return None
        return _foot(part)                 # rest-pose sole vertices, tracked (see _foot)
    rig.reset()
    bpy.context.view_layer.update()
    for f in feet:
        _SOLE.pop(f, None)
    rest = {f: low(f) for f in feet}
    rest = {f: p for f, p in rest.items() if p is not None}
    tw = 0.0
    for name, (n, fps, loop, fn) in table.items():
        if name.startswith('walk'):
            continue
        worst, wl = 0.0, ''
        ref = dict(rest)                   # where each foot was set down (rest at the start; re-set after every lift = a hop/leap)
        for i in range(n):
            rig.reset()
            fn(rig, i / n)
            bpy.context.view_layer.update()
            for f, p0 in rest.items():
                p = low(f)
                if p.z - p0.z < lift:
                    if ref[f] is None:
                        ref[f] = p
                    q = ref[f]
                    d = math.hypot(p.x - q.x, p.y - q.y)
                    if d > worst:
                        worst, wl = d, '%s@%d' % (f, i)
                else:
                    ref[f] = None
        if True:                           # every clip ends where it started (the next clip starts from rest)
            for f, p0 in rest.items():
                if ref[f] is not None:
                    d = math.hypot(ref[f].x - p0.x, ref[f].y - p0.y)
                    if d > worst:
                        worst, wl = d, '%s@loop' % f
        tw = max(tw, worst)
        print('SLIDE %-8s worst planted-foot drift %.3f  %s' % (name, worst, wl), flush=True)
    rig.reset()
    print('SLIDE MAX %.3f' % tw)
    return tw


class _TagList(list):
    """b.objs that tags EVERY object appended with the builder's current part (b.grp) - also the ones made by helpers that bypass
    b.E / b.L (griffin.tri_feather, bmesh feathers ...), which would otherwise all fall into 'body' and not move with their part."""

    def __init__(self, owner, items=()):
        super().__init__(items)
        self.owner = owner

    def append(self, o):
        try:
            if 'grp' not in o:
                o['grp'] = getattr(self.owner, 'grp', 'body')
        except TypeError:
            pass
        super().append(o)

    def extend(self, it):
        for o in it:
            self.append(o)


def tag_all(b):
    b.objs = _TagList(b, b.objs)
    return b


_SOLE = {}


def sole_reset():
    _SOLE.clear()


def _foot(part):
    """The foot's sole: the vertices lowest IN THE REST POSE (picked on the first call after rig.reset), tracked rigidly. Re-picking the
    lowest vertices every frame would jump by half a foot length as soon as a flat sole tilts a hair (toe or heel becomes 'lowest')."""
    ob = bpy.data.objects.get('vox_' + part)
    M = ob.matrix_world
    if part not in _SOLE:
        ws = [(M @ v.co, i) for i, v in enumerate(ob.data.vertices)]
        zm = min(w.z for w, _ in ws)
        _SOLE[part] = [i for w, i in ws if w.z < zm + .01]
    vs = ob.data.vertices
    pts = [M @ vs[i].co for i in _SOLE[part]]
    c = sum(pts, Vector()) / len(pts)
    c.z = min(p.z for p in pts)
    return c


def pin_feet(r, P, feet, max_deg=14.0):
    """tiger_anim.pin_feet for any rig: after posing, every foot that is on the ground is swung back to its rest x by pitching its
    LEG about the hip (the leg stays attached); a lifted foot is left alone (blended in over 2.5 cm of lift). Call after r.apply(P)."""
    if not hasattr(r, 'vox'):
        return
    if not hasattr(r, '_rest_feet'):
        P0 = P
        r.reset()
        bpy.context.view_layer.update()
        for n in feet:
            _SOLE.pop(n, None)
        r._rest_feet = {n: _foot(n) for n in feet if bpy.data.objects.get('vox_' + n)}
        r._leg_len = {n: max(.12, r.world[n][2] - r._rest_feet[n].z) for n in r._rest_feet}
        r.apply(P0)
    # Numerical solve per foot: the leg's local x and y rotation are the two unknowns, the foot's world x/y drift the two errors
    # (finite-difference jacobian, so it works for upright tiger legs as well as splayed frog legs or folded owl legs).
    off = getattr(P, 'foot_off', None)              # a clip that lands the feet elsewhere (a leap) pins them THERE
    for n, p0 in r._rest_feet.items():
        if off:
            p0 = p0 + Vector((off[0], off[1], 0))
        acc = [0.0, 0.0]                          # correction added to this leg so far (clamped to +-max_deg)
        for _ in range(3):
            bpy.context.view_layer.update()
            p = _foot(n)
            w = 1.0 - max(0.0, min(1.0, (p.z - p0.z - .008) / .025))
            ex, ey = (p0.x - p.x) * w, (p0.y - p.y) * w
            if math.hypot(ex, ey) < .002:
                break
            cols = []
            for ax in (0, 1):
                d = [0.0, 0.0, 0.0]
                d[ax] = 1.0
                P.add(n, rot=tuple(d))
                r.apply(P)
                bpy.context.view_layer.update()
                q = _foot(n)
                cols.append((q.x - p.x, q.y - p.y))
                d[ax] = -1.0
                P.add(n, rot=tuple(d))
            (a, c), (b, e) = cols                  # [a b; c e] * (rx, ry) = (ex, ey)
            det = a * e - b * c
            if abs(det) > 1e-7:
                rx, ry = (ex * e - b * ey) / det, (a * ey - c * ex) / det
            else:                                  # degenerate: least-squares on the stronger axis only
                ax = 0 if a * a + c * c >= b * b + e * e else 1
                ja, jb = cols[ax]
                nn = ja * ja + jb * jb
                g = (ja * ex + jb * ey) / nn if nn > 1e-9 else 0.0
                rx, ry = (g, 0.0) if ax == 0 else (0.0, g)
            rx = max(-max_deg - acc[0], min(max_deg - acc[0], rx))
            ry = max(-max_deg - acc[1], min(max_deg - acc[1], ry))
            acc[0] += rx
            acc[1] += ry
            P.add(n, rot=(rx, ry, 0))
            r.apply(P)
