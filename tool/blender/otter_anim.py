"""Frost otter line (otter.py): rigid-voxel rig + calm / idle (tiger_anim.py pattern). First: STAGE 3 (code s2) idle.

    blender --background --python tool/blender/otter_anim.py -- --stage 2 --still OUT.png --pose idle:0.4,idle:0.8 [--view front]
    ... --ground     nothing ever goes below the floor, in any frame
    ... --seams      every clip starts/ends in the rest pose

Rules (docs/monster_standard.md + user 2026-12-09): NO inflating/breathing, the monster is always slightly moving (calm loop), the special
idle comes now and then. Stage 3 idle (variant A "watchful guardian"): looks left, looks right, sniffs (whiskers twitch with the head),
and at the end briefly rises onto both hind legs, then settles back.
Real mesh extras (glass crystals, claws, whiskers) are built after the rig and parented to the moving parts.
Rotations as in monster_rig: rot y > 0 tips the top FORWARD (front goes DOWN); rot z = yaw (towards +y).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glimmergnaw_bake as gb  # noqa: E402
import monster_rig as mrg  # noqa: E402
import otter as ot  # noqa: E402
import phoenix_anim as pa  # noqa: E402
import pro_kit as K  # noqa: E402
import render_building as rb  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
from monster_rig import Pose, blink, osc, pulse  # noqa: E402

SG = {'p': 1, 'n': -1}
FLOOR = [0.0]
CFG = {st: dict(shadow=(.75, .32, -.10), map_k=2.0, idle_frames=40) for st in (0, 1, 2)}


def geo(st):
    c = ot.stage_cfg(st)
    s, H, hk = c['s'], c['H'], c['hk']
    sx = s * c['bl']
    zb = H * s
    n0 = (.20 * sx, 0, zb + .03 * s)
    n1 = (n0[0] + .13 * s, 0, n0[2] + c['nz'] * s)
    hz = n1[2] + .035 * s
    hx = n1[0] + .030 * s
    k = hk * s ** .5
    ly = .120 * s * c['bw'] ** .5
    fy = ly * (1.75 if st == 2 else 1.22)
    return dict(tor=(0, 0, zb), neck=n0, head=n1, tail=(-.33 * sx, 0, zb),
                lf=(.21 * sx, fy, zb - .02 * s), lh=(-.22 * sx, ly, zb - .01 * s),
                ear=(hx - .036 * k, .080 * k, hz + .074 * k), eye=(hx + .088 * k, .056 * k, hz + .014 * k), hind_foot_x=-.26 * sx)


def build(st):
    pal = ot.pal_for(st)
    for k, f in (('fur', .84), ('fur2', .84), ('head', .84), ('belly', .84), ('muzzle', .84), ('paw', .84), ('cheek', .84), ('mask', .84),
                 ('back', .84), ('ear', .84)):                                               # the bake lights pale everything: pre-darken
        if k in pal:
            c = pal[k].lstrip('#')
            pal[k] = '#%02x%02x%02x' % tuple(int(int(c[i:i + 2], 16) * f) for i in (0, 2, 4))
    ot.REALCLAW = True
    b = pa.G(pal, 1.0)
    tw.DEPTH = 8
    ot.CR.clear()
    ot.CLAWS.clear()
    ot.build(b, st)
    bpy.context.view_layer.update()
    dz = min((o.matrix_world @ v.co).z for o in b.objs if o.type == 'MESH' for v in o.data.vertices)
    for o in b.objs:
        o.location.z -= dz
    bpy.context.view_layer.update()
    groups = {}
    for o in b.objs:
        groups.setdefault(o['grp'], []).append(o)
    j = {n: (v[0], v[1], v[2] - dz) for n, v in geo(st).items() if n != 'hind_foot_x'}
    parts = {'torso': ('root', j['tor']), 'body': ('torso', j['tor']), 'neck': ('torso', j['neck']), 'head': ('neck', j['head']),
             'tail': ('torso', j['tail']), 'ice': ('torso', j['tor'])}
    for s, sg in SG.items():
        parts['eye_' + s] = ('head', (j['eye'][0], sg * j['eye'][1], j['eye'][2]))
        parts['ear_' + s] = ('head', (j['ear'][0], sg * j['ear'][1], j['ear'][2]))
        parts['legf_' + s] = ('torso', (j['lf'][0], sg * j['lf'][1], j['lf'][2]))
        parts['legh_' + s] = ('torso', (j['lh'][0], sg * j['lh'][1], j['lh'][2]))
    missing = [g for g in groups if g not in parts]
    if missing:
        raise RuntimeError('groups without a rig part (would vanish): %s' % missing)
    rig = mrg.Rig(parts, groups)
    rig.k = 1.0
    rig.dz = dz
    rig.vox = [v for v in rig.vox if len(v.data.vertices)]
    rig.reset()
    bpy.context.view_layer.update()
    # real-mesh extras, parented to the part that carries them
    n0_ = len(bpy.data.objects)
    before = set(bpy.data.objects)
    if not os.environ.get('OTTER_LIVE'):                                                           # bake = body + claws only; crystals/whiskers are live in the app
        ot.glass_build()
        ot.whisker_build()
    ot.claw_build()
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        o.location.z -= dz
    bpy.context.view_layer.update()
    for o in new:
        nm = o.name
        if nm.startswith('claw'):
            idx = int(nm[4:])
            x, y, z, s_, sg_, i_ = ot.CLAWS[idx]
            hind = x < 0
            part = ('legh_' if hind else 'legf_') + ('p' if sg_ > 0 else 'n')
        elif nm.startswith('wh'):
            part = 'head'
        else:                                                                                      # ice crystals
            p0 = o.location
            part = 'tail' if p0.x < j['tail'][0] else 'torso'
        o.parent = rig.piv[part]
        o.matrix_parent_inverse = rig.piv[part].matrix_world.inverted()
    FLOOR[0] = mrg.lowest_z(rig)
    return rig


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def base(P, t, k=2):
    """Never still, never inflating: a constant soft life of small sine motions (integer frequencies -> rest pose at t=0 and 1)."""
    a = 1.0 if k >= 2 else .5
    P.add('root', rot=(.5 * a * osc(t, 1), 0, .5 * a * osc(t, 1)))
    P.add('torso', rot=(0, .5 * a * osc(t, 2), 1.0 * a * osc(t, 1)))
    P.add('neck', rot=(0, 1.0 * a * osc(t, 2), 1.5 * a * osc(t, 1)))
    P.add('head', rot=(1.2 * a * osc(t, 3), 1.5 * a * osc(t, 2), 2.5 * a * osc(t, 1)))
    P.add('tail', rot=(0, 2.0 * a * osc(t, 2), a * (9 * osc(t, 1) + 3 * osc(t, 2))))
    P.add('ear_p', rot=(0, 3.0 * a * osc(t, 2), 0))
    P.add('ear_n', rot=(0, -3.0 * a * osc(t, 3), 0))


def idle_s2(r, t):
    """Stage 3: watchful guardian. Looks left, right, sniffs (whiskers twitch), then briefly rises onto both hind legs and settles."""
    P = Pose()
    base(P, t, 2)
    left = pulse(t, .04, .12, .18, .26)
    right = pulse(t, .26, .34, .40, .48)
    sniff = pulse(t, .48, .50, .52, .54) + pulse(t, .54, .56, .58, .60)
    rear = pulse(t, .62, .74, .86, .97)
    a = -28.0 * rear                                              # body pitch (top backward = front up)
    P.add('neck', rot=(0, -4 * rear, 14 * (left - right)))
    P.add('head', rot=(0, 6 * sniff + 14 * rear, 18 * (left - right)))
    P.add('ear_p', rot=(0, -8 * left, 0))
    P.add('ear_n', rot=(0, -8 * right, 0))
    fx = FOOT[0]                                                  # rotate about the hind feet, never about the world origin
    ar = math.radians(a)
    P.add('root', d=(fx - fx * math.cos(ar), 0, fx * math.sin(ar)), rot=(0, a, 0))
    for s_ in SG:
        P.add('legf_' + s_, rot=(0, -22 * rear, 0))
        P.add('legh_' + s_, rot=(0, 16 * rear, 0))
    P.add('tail', rot=(0, 44 * rear, 0))
    eyes(P, blink(t, .08) + blink(t, .86))
    fin(r, P)


FOOT = [-.26]


def fin(r, P, settle=0.0):
    """Ground clamp. settle > 0 (rolled onto the back): the root is also LOWERED so the back rests on the floor (weighted by settle)."""
    r.apply(P)
    if not hasattr(r, 'vox'):
        return
    d = FLOOR[0] - mrg.lowest_z(r)
    if d > 0.0005:
        r.root.location = r.root.location + Vector((0, 0, d * r.k))
    elif settle > 0 and d < -0.0005:
        r.root.location = r.root.location + Vector((0, 0, d * r.k * min(1.0, settle)))


def idle_s0(r, t):
    """Stage 1 (pup): rolls onto its back, lies there with the paws up and grooms its muzzle, wiggles, then rolls back onto its feet."""
    P = Pose()
    base(P, t, 3)
    roll = pulse(t, .06, .28, .68, .90)
    lie = pulse(t, .28, .34, .64, .70)
    play = osc(t, 4) * lie
    zc = geo(0)['tor'][2]
    ar = math.radians(178.0 * roll)
    P.add('root', d=(0, 0, zc - zc * math.cos(ar)), rot=(178.0 * roll, -16.0 * lie, 0))
    for s_ in SG:                                                                                  # paws alternate in front of the chest / face
        sg = SG[s_]
        P.add('legf_' + s_, rot=(0, -30 * lie + 14 * play * sg, 0))
        P.add('legh_' + s_, rot=(0, 18 * lie, 0))
    P.add('neck', rot=(0, 22 * lie, 0))                                                            # head rolls OVER the back with the chin to the chest
    P.add('head', rot=(0, 32 * lie + 6 * osc(t, 2) * lie, 8 * osc(t, 2) * lie))
    P.add('tail', rot=(0, 10 * lie, 14 * osc(t, 3) * lie))
    P.add('ear_p', rot=(0, -6 * lie, 0))
    P.add('ear_n', rot=(0, -6 * lie, 0))
    eyes(P, blink(t, .02) + .5 * lie)
    fin(r, P, settle=roll)


def idle_s1(r, t):
    """Stage 2: curious. Looks about, sniffs twice (head down, whiskers twitch), lifts one front paw to its nose and rubs it."""
    P = Pose()
    base(P, t, 2)
    look = pulse(t, .04, .12, .20, .28) - pulse(t, .28, .36, .44, .52)
    sniff = pulse(t, .54, .57, .59, .62) + pulse(t, .64, .67, .69, .72)
    paw = pulse(t, .72, .80, .88, .95)
    rub = osc(t, 8) * paw
    P.add('neck', rot=(0, 2 * sniff, 10 * look))
    P.add('head', rot=(0, 8 * sniff + 6 * paw, 16 * look))
    P.add('legf_p', rot=(0, -30 * paw + 4 * rub, 0))
    P.add('root', rot=(0, 0, 0))
    P.add('torso', rot=(0, -2 * paw, 0))
    P.add('ear_p', rot=(0, -8 * look, 0))
    P.add('ear_n', rot=(0, 8 * look, 0))
    eyes(P, blink(t, .10) + .4 * paw)
    fin(r, P)

def calm(r, t):
    P = Pose()
    base(P, t, 2)
    fin(r, P)


IDLE = {0: idle_s0, 1: idle_s1, 2: idle_s2}


def make_attack(st):
    A = (.8, 1.0, 1.15)[st]

    def attack(r, t):
        """Crouch (anticipation) -> lunge with a front-paw swipe and a tail whip (strike) -> follow-through -> settle."""
        P = Pose()
        base(P, t, 1)
        crouch = gb.curve(t, [(0, 0), (.22, 1), (.30, 1), (.36, 0), (1, 0)])
        lunge = pulse(t, .30, .40, .50, .62)
        swipe = gb.curve(t, [(0, 0), (.32, 0), (.38, 1), (.46, -.4), (.60, 0), (1, 0)])
        P.add('root', d=(.06 * A * lunge, 0, -.025 * A * crouch + .03 * A * lunge), rot=(0, 5 * crouch - 6 * lunge, 0))
        P.add('torso', rot=(0, 4 * crouch - 4 * lunge, 0))
        P.add('neck', rot=(0, 3 * crouch - 4 * lunge, 0))
        P.add('head', rot=(0, -6 * crouch + 10 * lunge, 0))
        for s_ in SG:
            P.add('legh_' + s_, rot=(0, -10 * crouch + 8 * lunge, 0))
            P.add('legf_' + s_, rot=(0, 8 * crouch, 0))
            P.add('ear_' + s_, rot=(0, -8 * lunge, 0))
        P.add('legf_n', rot=(0, -34 * max(0.0, swipe) + 12 * min(0.0, swipe), 0))                  # small swing: a big one tears the shoulder off
        P.add('tail', rot=(0, -12 * crouch + 8 * lunge, 28 * osc(t, 2) * lunge))                    # tail whips with the strike
        eyes(P, .3 * crouch)
        fin(r, P)
    return attack


def make_hurt(st):
    def pose_hurt(r, t):
        P = Pose()
        base(P, t, 1)
        hit = gb.curve(t, [(0, 0), (.15, 1), (.40, .5), (.70, .12), (1, 0)])
        wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
        P.add('root', d=(-.05 * hit, .01 * wob, 0), rot=(3 * wob, -5 * hit, 4 * wob))
        P.add('torso', rot=(0, -4 * hit, 0))
        P.add('neck', rot=(0, -6 * hit, 0))
        P.add('head', rot=(0, -12 * hit, 8 * wob))
        for s_ in SG:
            P.add('legf_' + s_, rot=(0, 7 * hit, 0))
            P.add('ear_' + s_, rot=(0, -12 * hit, 0))
        P.add('tail', rot=(0, 8 * hit, 14 * hit * math.cos(t * 6)))
        eyes(P, .9 * hit)
        fin(r, P)
        r.flash(.9 if t < .12 else (.45 if t < .28 else 0.0))
    return pose_hurt


def make_walk(st):
    def pose_walk(r, t):
        """Otter lope: diagonal pairs, feet lift only while swinging forward, body undulates, tail trails."""
        P = Pose()
        base(P, t, 1)
        s = 2 * math.pi * t
        amp = 24
        lift = .045 * (.8, 1.0, 1.15)[st]
        for nm, sg in (('p', 1), ('n', -1)):
            for pre, ph_ in (('legf_', 0.0), ('legh_', math.pi)):
                a = s + ph_ + (0 if sg > 0 else math.pi)
                lf = max(0.0, math.cos(a))
                P.add(pre + nm, d=(0, 0, lift * lf), rot=(0, -amp * math.sin(a), 0))
        P.add('root', d=(0, 0, .010 * (1 - math.cos(2 * s)) / 2), rot=(-2 * math.sin(s), 1.2 * math.cos(2 * s), 3 * math.sin(s)))
        P.add('torso', rot=(1.5 * math.sin(s), -1 * math.cos(2 * s), 4 * math.sin(s + .6)))          # the long body undulates
        P.add('neck', rot=(0, 0, -3 * math.sin(s + .6)))
        P.add('head', rot=(0, -2.5 * math.cos(2 * s), -3 * math.sin(s)))
        P.add('tail', rot=(0, 3 * math.cos(2 * s), 14 * math.sin(s + .9)))
        fin(r, P)
    return pose_walk


class _Cap:
    def apply(self, P):
        self.P = P

    def flash(self, v):
        pass


def _cap(fn, t):
    c = _Cap()
    fn(c, t)
    return c.P


def anims(st):
    walk = make_walk(st)

    def walk_in(r, t):
        r_ = _cap(calm, 0.0).blend(_cap(walk, 0.0), gb.smooth(t))
        fin(r, r_)

    def walk_out(r, t):
        r_ = _cap(walk, 1.0).blend(_cap(calm, 0.0), gb.smooth(t))
        fin(r, r_)
    return {'calm': (40, 12, True, calm), 'idle': (CFG[st]['idle_frames'], 12, False, IDLE[st]), 'attack': (26, 16, False, make_attack(st)),
            'hurt': (10, 14, False, make_hurt(st)), 'walk': (8, 10, True, walk),
            'walk_in': (6, 10, False, walk_in), 'walk_out': (6, 10, False, walk_out)}


def _vec(P):
    out = {}
    for n in set(P.d) | set(P.gro) | set(P.scale):
        out[n] = list(P.d.get(n, [0, 0, 0])) + list(P.rot.get(n, [0, 0, 0])) + list(P.gro.get(n, [0, 0, 0]))
        s = P.scale.get(n)
        out[n] += [x - 1 for x in s] if isinstance(s, tuple) else [(s - 1)] * 3 if s is not None else [0, 0, 0]
    return out


def check_seams(table):
    rv = _vec(_cap(table['idle'][3], 0.0))
    w0, w1 = _vec(_cap(table['walk'][3], 0.0)), _vec(_cap(table['walk'][3], 1.0))
    expect = {('walk', 'start'): w1, ('walk', 'end'): w0, ('walk_in', 'end'): w0, ('walk_out', 'start'): w1}
    worst = 0.0
    for name, (n, fps, loop, fn) in table.items():
        for t, tag in ((0.0, 'start'), (1.0, 'end')):
            v = _vec(_cap(fn, t))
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

def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', type=int, default=2)
    ap.add_argument('--out', default='docs/renders/monsters/otter_anim/tmp')
    ap.add_argument('--views', default='front')
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--ground', action='store_true')
    ap.add_argument('--seams', action='store_true')
    ap.add_argument('--only', default='')
    ap.add_argument('--headings', default='se,ne,nw,sw')
    ap.add_argument('--still')
    ap.add_argument('--pose')
    ap.add_argument('--view', default='front')
    ap.add_argument('--live', help='write per-frame live crystal+whisker anchors (json), no rendering')
    a = ap.parse_args(argv)
    st = a.stage
    FOOT[0] = geo(st)['hind_foot_x']
    table = anims(st)
    if a.seams:
        check_seams(table)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K._mats.clear()
    if a.ground:
        rig = build(st)
        bad = mrg.ground_report(rig, table)
        print('BELOW GROUND', len(bad), bad[:20])
        return
    if a.live:
        import json
        from bpy_extras.object_utils import world_to_camera_view as w2c
        os.environ['OTTER_LIVE'] = '1'
        gb.FW, gb.FH = 560, 448
        gb.ANIMS = {k: v for k, v in table.items() if k not in ('walk', 'walk_in', 'walk_out')}
        rig = build(st)
        gb.engine(1)
        gb.shadow_catcher(5.0)
        jt = geo(st)['tail']
        ents = []                                          # (record, part, empties)
        for it in ot.CR:
            if it['k'] == 'w':
                part, pts = 'head', [it['p'], it['c'], it['q']]
            else:
                part = 'tail' if it['p'][0] < jt[0] else 'torso'
                pts = [it['p'], it['q'] if it['k'] != 'b' else (it['p'][0], it['p'][1], it['p'][2] + .09)]
            es = []
            for p_ in pts:
                e_ = bpy.data.objects.new('an', None)
                bpy.context.scene.collection.objects.link(e_)
                e_.location = (p_[0], p_[1], p_[2] - rig.dz)
                bpy.context.view_layer.update()
                e_.parent = rig.piv[part]
                e_.matrix_parent_inverse = rig.piv[part].matrix_world.inverted()
                es.append(e_)
            ents.append((it, es))
        meta = []
        for ei, (it, es) in enumerate(ents):
            if it['k'] == 'w':
                meta.append({'k': 'w', 'th': it['th']})
            else:
                if it['k'] == 'b':
                    rr = it['r'] * .9
                elif it['k'] == 'p':
                    ln_ = (Vector(it['q']) - Vector(it['p'])).length
                    rr = min(Vector(it['a']).length * .55, ln_ * .22)
                else:
                    ln_ = (Vector(it['q']) - Vector(it['p'])).length
                    rr = max(it['r'] * 1.5, ln_ * .08)
                meta.append({'k': 'c', 'rr': round(rr, 4), 'mat': it['mat']})
        res = {'frame': [560, 448], 'items': meta, 'views': {}}
        dg = bpy.context.evaluated_depsgraph_get
        mapk = CFG[st]['map_k']
        for view in ('front', 'back', 'se', 'ne', 'nw', 'sw'):
            ismap = view in ('se', 'ne', 'nw', 'sw')
            if ismap:
                if view == 'se':
                    gb.shadow_catcher(3.4 * mapk)
                    rb.frame(1.7 * mapk, 1.7 * mapk, 5 / mapk, 0.80, 0.0, fit=False)
                rig.face.rotation_euler = (0, 0, math.radians(gb.HEADINGS[view]))
                FWd, FHd = bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y
            else:
                gb.battle_camera(rig, gb.VIEWS[view])
                FWd, FHd = 560, 448
            sc_, cam_ = bpy.context.scene, bpy.context.scene.camera
            right = cam_.matrix_world.to_3x3() @ Vector((1, 0, 0))
            clips = {}
            for name, (n, fps, loop, fn) in table.items():
                if (name not in ('walk', 'calm')) if ismap else name.startswith('walk'):
                    continue
                frames = []
                for i in range(n):
                    rig.reset()
                    fn(rig, i / n)
                    bpy.context.view_layer.update()
                    deps = dg()
                    row = []
                    for ei, (it, es) in enumerate(ents):
                        ws = [e.matrix_world.translation.copy() for e in es]
                        ss = [w2c(sc_, cam_, w) for w in ws]
                        xy = []
                        for v in ss:
                            xy += [round(v.x * FWd, 1), round((1 - v.y) * FHd, 1)]
                        sample = [ws[0].lerp(ws[-1], f) for f in ((.25, .6) if it['k'] == 'w' else (.15, .5, .9))]
                        seen = 0
                        for w in sample:
                            d_ = w - cam_.matrix_world.translation
                            dl = d_.length
                            hit = sc_.ray_cast(deps, cam_.matrix_world.translation, d_ / dl, distance=dl - .02)[0]
                            seen += 0 if hit else 1
                        vis = round(seen / len(sample), 2)
                        if it['k'] == 'w':
                            row += xy + [vis]
                        else:
                            rr = meta[ei]['rr']
                            p2 = w2c(sc_, cam_, ws[0] + right * rr)
                            wpx = abs(p2.x - ss[0].x) * FWd
                            row += xy + [round(wpx, 2), vis]
                    frames.append(row)
                clips[name] = frames
            res['views'][view] = clips
        json.dump(res, open(os.path.abspath(a.live), 'w'), separators=(',', ':'))
        print('LIVE anchors written', a.live, len(meta), {v: {k: len(f) for k, f in c.items()} for v, c in res['views'].items()})
        return
    if a.still:
        gb.FW, gb.FH = int(560 * a.scale), int(448 * a.scale)
        gb.ANIMS = table
        rig = build(st)
        gb.engine(a.samples)
        cy_ = bpy.context.scene.cycles
        cy_.use_adaptive_sampling = False
        cy_.seed = 7
        cy_.use_animated_seed = False
        gb.shadow_catcher(5.0)
        sh = gb.contact_shadow(0)
        sh.scale = (CFG[st]['shadow'][0], CFG[st]['shadow'][1], 1)
        sh.location = (CFG[st]['shadow'][2], 0, .004)
        cam_loc = gb.battle_camera(rig, gb.VIEWS[a.view])
        gb.lights(cam_loc, Vector((0, 0, .5)), .25)
        for spec in a.pose.split(','):
            name, tt = spec.split(':')
            rig.reset()
            table[name][3](rig, float(tt))
            bpy.context.view_layer.update()
            gb.render_frame(os.path.abspath(a.still.replace('.png', '_%s_%s.png' % (name, tt))))
        return
    mrg.bake(lambda: build(st), table, a.out, a.views, a.samples, a.scale, CFG[st]['map_k'], 'otter', st, CFG[st]['shadow'], [x for x in a.only.split(',') if x] or None,
             map_anims=('walk', 'walk_in', 'walk_out', 'calm'), headings=a.headings.split(','))


if __name__ == '__main__':
    main()
