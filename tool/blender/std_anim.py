"""Monster-standard helpers (docs/monster_standard.md, Feuer-Tiger pattern) shared by the rigid-voxel rigs built on monster_rig:

  * calm / idle two-tier clip table (calm 40 f loop, idle 40 f special once, attack 26 f, hurt 10 f, walk 8 f + walk_in/out)
  * zero-phase motion helpers (osc0), planted feet (pin_feet), floor clamp (fin)
  * gates: seams (every clip starts/ends in the calm rest pose), ground, attach (limb roots stay on the body), slide, clearance
  * live-element anchors (aura.json): named points that ride on rig parts, projected per frame for the battle views (front, back)
    and the map headings (se, ne, nw, sw) with exactly the cameras the bake uses. Format (source px of the frame cell):
        {"names": [...], "views": {"front": {"calm": [[x0, y0, upx0, upy0, x1, ...], ...], ...}, "se": {"walk": [...], "idle": [...]}}}
    up = the projection of 0.1 model units straight up in the anchor's part frame (its length = px per 0.1 units).
    Map clip 'idle' is the calm sheet (the map set plays calm as 'idle').

A line script keeps its own poses and calls these; see dragon_anim.py / owl_anim.py / griffin_anim.py / gorilla_anim.py.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glimmergnaw_bake as gb  # noqa: E402
import monster_rig as mrg  # noqa: E402
import pro_kit as K  # noqa: E402
from monster_rig import osc  # noqa: E402

MAP_ANIMS = ('walk', 'calm', 'walk_in', 'walk_out')


def osc0(t, f, ph=0.0):
    """Whole-cycle sine shifted to be exactly 0 at t = 0 and t = 1 (every clip starts and ends in the rest pose)."""
    return osc(t, f, ph) - osc(0.0, f, ph)


# ── feet ──────────────────────────────────────────────────────────────────────────────────────────────
def feet(r, legs):
    """Sole position per leg. The sole = the vertices that are lowest in the REST pose (first call, always made at rest), tracked
    by index afterwards: a tilting paw does not make the measured point jump from the whole sole to one claw tip."""
    out = {}
    if not hasattr(r, '_foot_idx'):
        r._foot_idx = {}
    for n in legs:
        v = next((o for o in r.vox if o.name == 'vox_' + n), None)
        if v is None or not len(v.data.vertices):
            continue
        mw = v.matrix_world
        vs = v.data.vertices
        if n not in r._foot_idx:
            ix = list(range(0, len(vs), max(1, len(vs) // 1500)))
            zs = [(mw @ vs[i].co).z for i in ix]
            zm = min(zs)
            r._foot_idx[n] = [i for i, z in zip(ix, zs) if z < zm + .02]
        pts = [mw @ vs[i].co for i in r._foot_idx[n]]
        out[n] = (sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts), min(p.z for p in pts))
    return out


def pin_feet(r, P, legs, clamp=16.0):
    """Planted feet stay planted: after posing, a foot that is on the ground is swung back to its rest x/y by turning its leg about
    the hip (tiger/lantern pin_feet for one-piece legs). Walk clips are not pinned."""
    if not hasattr(r, '_rest_feet'):
        r.reset()
        bpy.context.view_layer.update()
        r._rest_feet = feet(r, legs)
        r._leg_len = {n: max(.12, r.world[n].z - r._rest_feet[n][2]) for n in r._rest_feet}
        r.apply(P)
        bpy.context.view_layer.update()
    for _ in range(3):
        bpy.context.view_layer.update()
        now = feet(r, legs)
        moved = False
        for n, (x0, y0, z0) in r._rest_feet.items():
            if n not in now:
                continue
            x, y, z = now[n]
            w = 1.0 - max(0.0, min(1.0, (z - z0 - .008) / .025))
            if w <= 0:
                continue
            dth = -math.degrees((x0 - x) / r._leg_len[n]) * w
            if abs(dth) > .05:
                cur = P.rot.get(n, [0, 0, 0])[1]
                dth = max(-clamp - cur, min(clamp - cur, dth))
                P.add(n, rot=(0, dth, 0))
                moved = True
            dy = math.degrees((y0 - y) / r._leg_len[n]) * w
            if abs(dy) > .05:
                cur = P.rot.get(n, [0, 0, 0])[0]
                dy = max(-clamp - cur, min(clamp - cur, dy))
                P.add(n, rot=(dy, 0, 0))
                moved = True
        if not moved:
            break
        r.apply(P)


def fin(r, P, legs=(), pin=True):
    """Apply a pose; on a real rig pin the planted feet, then lift the creature just enough that nothing is below the floor."""
    r.apply(P)
    if hasattr(r, 'vox'):
        if pin and legs:
            pin_feet(r, P, legs)
        d = r.floor - mrg.lowest_z(r)
        if d > 0.0005:
            r.root.location = r.root.location + Vector((0, 0, d))


# ── clip table ────────────────────────────────────────────────────────────────────────────────────────
class _Cap:
    S = 1.0

    def apply(self, P):
        self.P = P

    def flash(self, v):
        pass


def cap(fn, t):
    c = _Cap()
    fn(c, t)
    return c.P


def table(calm, idle, attack, hurt, walk, legs=()):
    """The standard clip table. walk_in / walk_out blend the calm rest pose and the walk."""
    def walk_in(r, t):
        fin(r, cap(calm, 0.0).blend(cap(walk, 0.0), gb.smooth(t)), legs, pin=False)

    def walk_out(r, t):
        fin(r, cap(walk, 1.0).blend(cap(calm, 0.0), gb.smooth(t)), legs, pin=False)
    return {'calm': (40, 12, True, calm), 'idle': (40, 12, False, idle), 'attack': (26, 16, False, attack),
            'hurt': (10, 14, False, hurt), 'walk': (8, 10, True, walk), 'walk_in': (6, 10, False, walk_in),
            'walk_out': (6, 10, False, walk_out)}


# ── gates ─────────────────────────────────────────────────────────────────────────────────────────────
def _vec(P):
    out = {}
    for n in set(P.d) | set(P.gro) | set(P.scale) | set(P.rot):
        out[n] = list(P.d.get(n, [0, 0, 0])) + list(P.rot.get(n, [0, 0, 0])) + list(P.gro.get(n, [0, 0, 0]))
        s = P.scale.get(n)
        out[n] += [x - 1 for x in s] if isinstance(s, tuple) else [(s - 1)] * 3 if s is not None else [0, 0, 0]
    return out


def check_seams(tbl):
    """Every clip starts and ends in exactly the calm rest pose; walk loops; walk_in/out connect rest and walk. No P.grow allowed
    (no inflating, user 2026-12-09)."""
    rv = _vec(cap(tbl['calm'][3], 0.0))
    walk = tbl['walk'][3]
    w0 = _vec(cap(walk, 0.0))
    w1 = _vec(cap(walk, 1.0))
    expect = {('walk', 'start'): w0, ('walk', 'end'): w0, ('walk_in', 'end'): w0, ('walk_out', 'start'): w1}
    worst, grow = 0.0, 0
    for name, (n, fps, loop, fn) in tbl.items():
        for k in range(n):
            P = cap(fn, k / n)
            if any(abs(x) > 1e-9 for g in P.gro.values() for x in g):
                grow += 1
        for t, tag in ((0.0, 'start'), (1.0, 'end')):
            v = _vec(cap(fn, t))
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
    print('GROW FRAMES', grow, '' if grow == 0 else '   <-- inflating is not allowed')
    print('WORST', round(worst, 3))
    return worst, grow


def attach_gate(rig, tbl, roots, body='body', tol=.03, chain=()):
    """No limb may come loose: the top .07 of every root part is measured against the nearest body voxel (in the body's frame); the
    mean gap may not grow more than tol above its rest value. chain = (child, parent) pairs measured against each other."""
    from mathutils.kdtree import KDTree
    vox = {v.name[4:]: v for v in rig.vox}
    bv = vox[body]
    kd = KDTree(len(bv.data.vertices))
    for i, q in enumerate(bv.data.vertices):
        kd.insert(q.co, i)
    kd.balance()
    rig.reset()
    bpy.context.view_layer.update()

    def near_idx(v, frac=.07):
        """The joint end of v: its vertices nearest to the part's pivot (shoulder, hip, neck, tail root) at rest. A wing that
        opens away from the flank is fine; a shoulder that leaves the body is not."""
        name = v.name[4:]
        pv = rig.world.get(name)
        if pv is None:
            pv = v.matrix_world @ v.data.vertices[0].co
        pts = [((v.matrix_world @ q.co - pv).length, i) for i, q in enumerate(v.data.vertices)]
        pts.sort()
        m = max(20, int(len(pts) * frac))
        ix = [i for _, i in pts[:m]]
        return ix[::max(1, len(ix) // 150)]

    def gap_body(v, idx):
        inv = bv.matrix_world.inverted()
        return sum(kd.find(inv @ (v.matrix_world @ v.data.vertices[i].co))[2] for i in idx) / len(idx)

    def gap_part(v, pv, idx):
        k2 = KDTree(len(pv.data.vertices))
        for i, q in enumerate(pv.data.vertices):
            k2.insert(pv.matrix_world @ q.co, i)
        k2.balance()
        return sum(k2.find(v.matrix_world @ v.data.vertices[i].co)[2] for i in idx) / len(idx)
    ix = {n: near_idx(vox[n]) for n in roots if n in vox}
    rest = {n: gap_body(vox[n], ix[n]) for n in ix}
    cx = {c_: (p_, near_idx(vox[c_])) for c_, p_ in chain if c_ in vox and p_ in vox}
    restc = {c_: gap_part(vox[c_], vox[p_], idxs) for c_, (p_, idxs) in cx.items()}
    print('rest gaps', {k: round(g, 3) for k, g in rest.items()})
    bad = []
    for name, (n, fps, loop, fn) in tbl.items():
        worst, wn = 0.0, ''
        for i in range(0, n, 2):
            rig.reset()
            fn(rig, i / n)
            bpy.context.view_layer.update()
            for nm in ix:
                g = gap_body(vox[nm], ix[nm]) - rest[nm]
                if g > worst:
                    worst, wn = g, nm
                if g > tol:
                    bad.append((name, i, nm, round(g, 3)))
            for c_, (p_, idxs) in cx.items():
                g = gap_part(vox[c_], vox[p_], idxs) - restc[c_]
                if g > worst:
                    worst, wn = g, c_
                if g > tol:
                    bad.append((name, i, c_, round(g, 3)))
        print('attach %-9s worst +%.3f %s' % (name, worst, wn), flush=True)
    rig.reset()
    return bad


def slide_gate(rig, tbl, legs):
    rig.reset()
    bpy.context.view_layer.update()
    rest = feet(rig, legs)
    out = {}
    for name, (n, fps, loop, fn) in tbl.items():
        if name.startswith('walk'):
            continue
        worst, wl = 0.0, ''
        flo, fl_i = 0.0, -1
        for i in range(n + 1):
            rig.reset()
            fn(rig, min(i, n - 1) / n if i < n else 1.0)
            bpy.context.view_layer.update()
            ft = feet(rig, legs)
            if ft:
                lift = min(z - rest[k][2] for k, (x, y, z) in ft.items())
                if lift > flo:
                    flo, fl_i = lift, i
            for leg, (x, y, z) in ft.items():
                x0, y0, z0 = rest[leg]
                if z - z0 < .008:
                    d = math.hypot(x - x0, y - y0)
                    if d > worst:
                        worst, wl = d, '%s@%d' % (leg, i)
        out[name] = worst
        print('SLIDE %-8s worst planted-foot drift %.3f units  %s   | all feet off the floor max %.3f @%d%s' % (
            name, worst, wl, flo, fl_i, '' if flo < .012 or name == 'idle' else '   <-- FLOATING'), flush=True)
    rig.reset()
    return out


# ── live-element anchors ──────────────────────────────────────────────────────────────────────────────
def _pts(rig, part):
    v = next(o for o in rig.vox if o.name == 'vox_' + part)
    mw = v.matrix_world
    return [mw @ q.co for q in list(v.data.vertices)[::max(1, len(v.data.vertices) // 4000)]]


def centre(part, dz=0.0, dx=0.0):
    """Anchor position = bounding-box centre of the part's voxels at rest (+ offsets)."""
    def f(rig):
        p = _pts(rig, part)
        return Vector(((min(q.x for q in p) + max(q.x for q in p)) / 2 + dx, (min(q.y for q in p) + max(q.y for q in p)) / 2,
                       (min(q.z for q in p) + max(q.z for q in p)) / 2 + dz))
    return f


def extreme(part, d, k=.04):
    """Anchor position = mean of the part's voxels that lie furthest along direction d (top of a head, tip of a wing ...)."""
    d = Vector(d).normalized()

    def f(rig):
        p = _pts(rig, part)
        m = max(q.dot(d) for q in p)
        s = [q for q in p if q.dot(d) > m - k]
        return sum(s, Vector()) / len(s)
    return f


def _empties(rig, anchors):
    """anchors: [(name, part, (x, y, z) world rest position or f(rig) -> position)]. Two empties per anchor (point + 0.1 up) parented
    to the part pivot."""
    out = []
    rig.reset()
    bpy.context.view_layer.update()
    for name, part, p in anchors:
        if callable(p):
            p = p(rig)
        piv = rig.piv.get(part)
        base = rig.world.get(part)
        if piv is None or base is None:
            raise RuntimeError('anchor %s: no rig part %s' % (name, part))
        es = []
        for dz in (0.0, .1):
            e = bpy.data.objects.new('anc_' + name, None)
            bpy.context.scene.collection.objects.link(e)
            e.parent = piv
            e.location = Vector((p[0], p[1], p[2] + dz)) - base
            es.append(e)
        out.append(es)
    return out


def _project(sc_, cam, emp, W, H):
    from bpy_extras.object_utils import world_to_camera_view as w2c
    row = []
    for e0, e1 in emp:
        a = w2c(sc_, cam, e0.matrix_world.translation)
        b = w2c(sc_, cam, e1.matrix_world.translation)
        x, y = a.x * W, (1 - a.y) * H
        row += [round(x, 1), round(y, 1), round(b.x * W - x, 2), round((1 - b.y) * H - y, 2)]
    return row


def aura_export(build_rig, tbl, anchors, path, map_k, views=('front', 'back'), headings=('se', 'ne', 'nw', 'sw')):
    """Writes aura.json for the battle views and the map headings (cameras exactly as monster_rig.bake sets them up)."""
    import render_building as rb
    names = [a[0] for a in anchors]
    res = {'names': names, 'views': {}}
    battle = {k: v for k, v in tbl.items() if k not in MAP_ANIMS or k in ('idle', 'calm')}
    for view in views:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        gb.FW, gb.FH = 560, 448
        gb.ANIMS = battle
        rig = build_rig()
        gb.battle_camera(rig, gb.VIEWS[view])
        sc_ = bpy.context.scene
        emp = _empties(rig, anchors)
        clips = {}
        for name, (n, fps, loop, fn) in battle.items():
            fr = []
            for i in range(n):
                rig.reset()
                fn(rig, i / n)
                bpy.context.view_layer.update()
                fr.append(_project(sc_, sc_.camera, emp, 560, 448))
            clips[name] = fr
        res['views'][view] = clips
        print('aura', view, {k: len(v) for k, v in clips.items()}, flush=True)
    if headings:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        gb.FW, gb.FH = 560, 448
        gb.ANIMS = tbl
        rig = build_rig()
        emp = _empties(rig, anchors)
        rb.frame(1.7 * map_k, 1.7 * map_k, 5 / map_k, 0.80, 0.0, fit=False)
        sc_ = bpy.context.scene
        W, H = sc_.render.resolution_x, sc_.render.resolution_y
        for h in headings:
            yaw = gb.HEADINGS[h]
            clips = {}
            for name, key in (('walk', 'walk'), ('calm', 'idle')):
                n, fps, loop, fn = tbl[name]
                fr = []
                for i in range(n):
                    rig.reset()
                    fn(rig, i / n)
                    rig.face.rotation_euler = (0, 0, math.radians(yaw))
                    bpy.context.view_layer.update()
                    fr.append(_project(sc_, sc_.camera, emp, W, H))
                clips[key] = fr
            res['views'][h] = clips
            print('aura map', h, flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    json.dump(res, open(path, 'w'), separators=(',', ':'))
    print('wrote', path)


# ── stills ────────────────────────────────────────────────────────────────────────────────────────────
def stills(build_rig, tbl, out_png, poses, view='front', samples=16, scale=.6, shadow=(.5, .4, -.02)):
    """poses = 'clip:t,clip:t' -> out_png with _clip_t suffix per pose (same camera as the bake)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K._mats.clear()
    gb.FW, gb.FH = int(560 * scale), int(448 * scale)
    gb.ANIMS = {k: v for k, v in tbl.items() if k not in MAP_ANIMS or k == 'calm'}
    rig = build_rig()
    gb.engine(samples)
    gb.shadow_catcher(5.0)
    sh = gb.contact_shadow(0)
    sh.scale = (shadow[0], shadow[1], 1)
    sh.location = (shadow[2], 0, .004)
    cam_loc = gb.battle_camera(rig, gb.VIEWS[view])
    gb.lights(cam_loc, Vector((0, 0, .5)), .25)
    for spec in poses.split(','):
        name, tt = spec.split(':')
        rig.reset()
        tbl[name][3](rig, float(tt))
        bpy.context.view_layer.update()
        gb.render_frame(os.path.abspath(out_png.replace('.png', '_%s_%s.png' % (name, tt))))


def strip(build_rig, tbl, out_dir, tag, view='front', samples=8, scale=.5, shadow=(.5, .4, -.02), k=8):
    """k frames of every clip (walk included) as PNG for a contact sheet."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K._mats.clear()
    gb.FW, gb.FH = int(560 * scale), int(448 * scale)
    gb.ANIMS = {kk: v for kk, v in tbl.items() if kk not in ('walk_in', 'walk_out')}
    rig = build_rig()
    gb.engine(samples)
    gb.shadow_catcher(5.0)
    sh = gb.contact_shadow(0)
    sh.scale = (shadow[0], shadow[1], 1)
    sh.location = (shadow[2], 0, .004)
    cam_loc = gb.battle_camera(rig, gb.VIEWS[view])
    gb.lights(cam_loc, Vector((0, 0, .5)), .25)
    os.makedirs(out_dir, exist_ok=True)
    for name, (n, fps, loop, fn) in tbl.items():
        if name in ('walk_in', 'walk_out'):
            continue
        for i in range(k):
            rig.reset()
            fn(rig, i / k)
            bpy.context.view_layer.update()
            gb.render_frame(os.path.join(os.path.abspath(out_dir), '%s_%s_%s_%d.png' % (tag, view, name, i)))


# ── one CLI for every line ────────────────────────────────────────────────────────────────────────────
def main(monster, st, build_rig, tbl, cfg, legs, roots, anchors, body='body', chain=(), clear=None):
    """cfg: dict(shadow=(sx, sy, x), map_k=k). clear: optional (ellipsoid, watch, limit) for mrg.clearance."""
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', type=int, default=0)
    ap.add_argument('--out', default='')
    ap.add_argument('--views', default='front')
    ap.add_argument('--headings', default='se,ne,nw,sw')
    ap.add_argument('--only', default='')
    ap.add_argument('--samples', type=int, default=64)
    ap.add_argument('--scale', type=float, default=1.0)
    for g_ in ('seams', 'ground', 'clear', 'attach', 'slide', 'gates'):
        ap.add_argument('--' + g_, action='store_true')
    ap.add_argument('--aura')
    ap.add_argument('--strip')
    ap.add_argument('--still')
    ap.add_argument('--pose', default='calm:0.0')
    ap.add_argument('--view', default='front')
    a = ap.parse_args(argv)
    only = [x for x in a.only.split(',') if x] or None
    if a.seams or a.gates:
        check_seams(tbl)
        if not a.gates:
            return
    if a.aura:
        aura_export(build_rig, tbl, anchors, a.aura, cfg['map_k'])
        return
    if a.strip:
        strip(build_rig, tbl, a.strip, '%s_s%d' % (monster, st), a.view, 8, a.scale if a.scale != 1.0 else .5, cfg['shadow'])
        return
    if a.still:
        stills(build_rig, tbl, a.still, a.pose, a.view, 16, a.scale if a.scale != 1.0 else .6, cfg['shadow'])
        return
    if a.ground or a.attach or a.slide or a.clear or a.gates:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        rig = build_rig()
        if a.ground or a.gates:
            bad = mrg.ground_report(rig, tbl)
            print('BELOW GROUND', len(bad), bad[:20])
        if a.slide or a.gates:
            slide_gate(rig, tbl, legs)
        if a.attach or a.gates:
            bad = attach_gate(rig, tbl, roots, body, chain=chain)
            print('DETACHED', len(bad), bad[:30])
        if (a.clear or a.gates) and clear:
            bad = mrg.clearance(rig, tbl, body=body, ellipsoid=clear[0], watch=clear[1], limit=clear[2])
            print('CLEARANCE', len(bad), bad[:20])
        return
    mrg.bake(build_rig, tbl, a.out, a.views, a.samples, a.scale, cfg['map_k'], monster, st, cfg['shadow'], only,
             map_anims=MAP_ANIMS, headings=a.headings.split(','))
