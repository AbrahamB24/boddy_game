"""Nightblade line (shadowcat.py, species 'nightblade'): rigid-voxel rig + ONE idle per stage, attack, hurt, walk (griffin_anim.py pattern).

    blender --background --python tool/blender/shadowcat_anim.py -- --stage 0 --out docs/renders/monsters/shadowcat_anim/s0 \
        [--views front,back,map] [--headings se,ne,nw,sw] [--only idle,attack] [--samples 32] [--scale 1.0]
    ... --seams      every clip starts/ends in the rest pose (walk has in/out clips)
    ... --ground     nothing ever goes below the floor, in any frame
    ... --clear      paws never sink into the body ellipsoid
    ... --still x.png --pose idle:0.4 [--view front]

Idles (one per stage, all different, real breathing in the body):
    Stufe 1 kitten = lifts a front paw and licks it (head dips to the paw), tail tip curls
    Stufe 2 lynx   = looks round over the shoulder, back flames surge and flicker, tail-flame wisp lashes
    Stufe 3 lion   = rears the head up and roars (head thrown back, chest out), mane bristles, tail flame surges
Combat: crouch (anticipation) -> pounce with a front-paw swipe (strike) -> follow-through -> recovery; hurt = recoil + flinch.
Walk: cat diagonal gait (right fore + left hind together), body bob, head counter-motion, tail lags.
Rotations as in monster_rig: rot y > 0 tips the top FORWARD; rot z = yaw (towards +y).
The model is built SCALE[st] times larger (finer voxels, as in the shadowcat renders) and the rig's face empty is scaled back by 1/SCALE.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glimmergnaw_bake as gb  # noqa: E402
import monster_rig as mrg  # noqa: E402
import phoenix_anim as pa  # noqa: E402
import pro_kit as K  # noqa: E402
import shadowcat as sc  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
from monster_rig import Pose, blink, burst, osc, pulse, ramp  # noqa: E402
import live_anchors as la  # noqa: E402

SG = {'p': 1, 'n': -1}
FLOOR = [0.0]
CFG = {
    0: dict(shadow=(.42, .30, -.02), map_k=1.10, idle_frames=40),
    1: dict(shadow=(.55, .30, -.05), map_k=1.45, idle_frames=40),
    2: dict(shadow=(.80, .40, -.10), map_k=2.10, idle_frames=40),
}
# joints in model units BEFORE SCALE (after each stage's lift): torso centre, neck base, front/hind leg tops (+y side),
# tail root, tail-flame root, back flames, mane, eye centre (+y side)
J = {
    0: dict(tor=(-.05, 0, .45), neck=(.20, 0, .61), lf=(.10, .125, .41), lh=(-.24, .13, .39), tail=(-.34, 0, .51),
            eye=(.513, .1325, .743)),
    1: dict(tor=(0, 0, .85), neck=(.47, 0, 1.04), lf=(.34, .195, .90), lh=(-.54, .195, .92), tail=(-.72, 0, .88),
            tailf=(-1.26, 0, .56), flame=(-.20, 0, .92), eye=(.892, .12, 1.326)),
    2: dict(tor=(0, 0, 1.04), neck=(.80, 0, 1.30), lf=(.58, .18, 1.06), lh=(-.52, .19, 1.04), tail=(-.80, 0, 1.06),
            tailf=(-1.60, -.10, .55), mane=(.70, 0, 1.30), eye=(1.512, .168, 1.503)),
}


DARK = .58          # the bake lights + rig emission lift the fur; the sheet's fur is near-black violet


def _dark(hexcol, k):
    c = hexcol.lstrip('#')
    return '#%02x%02x%02x' % tuple(int(int(c[i:i + 2], 16) * k) for i in (0, 2, 4))


def _sat(hexcol, s, v):
    import colorsys
    c = hexcol.lstrip('#')
    h, s0, v0 = colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    return '#%02x%02x%02x' % tuple(int(x * 255) for x in colorsys.hsv_to_rgb(h, min(1.0, s0 * s), v0 * v))


def build(st):
    pal = {k: (_dark(v, DARK) if k.startswith(('fur', 'belly', 'ear', 'brow', 'foot', 'cream', 'brown', 'wing')) else
               _sat(v, 1.10, .80) if k.startswith('mane') else
               _sat(v, 1.45, .82) if k.startswith(('vio', 'glow', 'crystal', 'paw', 'nose', 'claw', 'tip')) else v) for k, v in sc.BASE.items()}
    b = pa.G(pal, 1.0)
    tw.DEPTH = 8
    sc.STAGES[st](b)
    bpy.context.view_layer.update()                       # stand on z = 0: the stages lift the whole model (legs too) - drop it back
    dz = min((o.matrix_world @ v.co).z for o in b.objs if o.type == 'MESH' for v in o.data.vertices)
    for o in b.objs:
        o.location.z -= dz
    k = sc.SCALE.get(st, 1.0)
    from mathutils import Matrix
    bpy.context.view_layer.update()
    for o in b.objs:
        o.matrix_world = Matrix.Scale(k, 4) @ o.matrix_world
    bpy.context.view_layer.update()
    groups = {}
    for o in b.objs:
        groups.setdefault(o['grp'], []).append(o)
    j = {n: (v[0] * k, v[1] * k, (v[2] - dz) * k) for n, v in J[st].items()}
    ex, ey, ez = j['eye']
    parts = {'torso': ('root', j['tor']), 'body': ('torso', j['tor']), 'head': ('torso', j['neck']), 'tail': ('torso', j['tail']),
             'spark': ('root', None)}
    if 'tailf' in j:
        parts['tailf'] = ('tail', j['tailf'])
    if 'flame' in j:
        parts['flame'] = ('torso', j['flame'])
    if 'mane' in j:
        parts['mane'] = ('torso', j['mane'])
    for s, sg in SG.items():
        parts['eye_' + s] = ('head', (ex, sg * ey, ez))
        parts['legf_' + s] = ('torso', (j['lf'][0], sg * j['lf'][1], j['lf'][2]))
        parts['legh_' + s] = ('torso', (j['lh'][0], sg * j['lh'][1], j['lh'][2]))
    missing = [g for g in groups if g not in parts]
    if missing:
        raise RuntimeError('groups without a rig part (would vanish): %s' % missing)
    rig = mrg.Rig(parts, groups)
    rig.face.scale = (1 / k, 1 / k, 1 / k)                 # back to game size (the voxels stay fine)
    rig.k = k
    rig.dz = dz
    rig.vox = [v for v in rig.vox if len(v.data.vertices)]   # a part too small for the voxel grid is empty
    print('PARTS', [(v.name, len(v.data.vertices)) for v in rig.vox])
    rig.reset()
    FLOOR[0] = mrg.lowest_z(rig)
    return rig


def fin(r, P):
    r.apply(P)
    if hasattr(r, 'vox'):
        d = FLOOR[0] - mrg.lowest_z(r)                     # ground_clamp, but the root lives under the 1/SCALE face empty
        if d > 0.0005:
            r.root.location = r.root.location + Vector((0, 0, d * r.k))


def base(P, t, k=2):
    """Never still, never inflating (user 2026-12-09): soft integer-frequency sines, zero at t=0 and t=1 - weight shift, head drift,
    tail sway (cats never hold the tail still), the tail-flame wisp trails. k=2 full (calm/idle), k=1 half (attack/hurt/walk)."""
    a = 1.0 if k >= 2 else .5
    P.add('torso', rot=(.6 * a * osc(t, 1), .5 * a * osc(t, 2), .8 * a * osc(t, 1)))
    P.add('head', rot=(1.2 * a * osc(t, 3), 1.5 * a * osc(t, 2), 3.5 * a * osc(t, 1)))
    P.add('tail', rot=(2.0 * a * osc(t, 2), 1.5 * a * osc(t, 2), 8.0 * a * osc(t, 1)))
    P.add('tailf', rot=(3.0 * a * osc(t, 2), 0, 0))


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def lick(t, t0, t1, n=3):
    """0..1 envelope of a paw-lick bout and the lick strokes inside it."""
    env = pulse(t, t0, t0 + .08, t1 - .08, t1)
    u = ramp(t, t0 + .08, t1 - .08)
    return env, env * .5 * (1 - math.cos(2 * math.pi * n * u))


def idle_s0(r, t):
    """Kitten: lifts the right front paw, licks it three times (head dips to it), puts it down; tail tip curls; blinks."""
    P = Pose()
    base(P, t, 2)
    env, st_ = lick(t, .14, .70)
    P.add('legf_n', d=(.02 * env, 0, .10 * env), rot=(0, -62 * env, -6 * env))        # paw up and forward, in front of the chest
    P.add('head', rot=(0, 16 * env + 7 * st_, -10 * env))                               # head bows and turns to the paw, lick strokes
    P.add('torso', rot=(-3 * env, -4 * env, 0))                                         # weight onto the other legs
    P.add('legf_p', rot=(4 * env, 0, 0))
    curl = math.sin(4 * math.pi * t)
    P.add('tail', rot=(5 * curl, 0, 12 * math.sin(2 * math.pi * t)))
    eyes(P, .55 * env + blink(t, .82))
    fin(r, P)


def idle_s1(r, t):
    """Lynx: looks round over the shoulder and back; the back flames surge and flicker, the tail wisp lashes."""
    P = Pose()
    base(P, t, 2)
    look = gb.curve(t, [(0, 0), (.16, 0), (.30, 1), (.48, 1), (.62, -.45), (.74, -.45), (.88, 0), (1, 0)])
    P.add('head', rot=(-6 * look, -4 * abs(look), 34 * look))
    P.add('torso', rot=(0, 0, 6 * look))
    surge = pulse(t, .28, .40, .56, .74)
    fl = osc(t, 6) * (.3 + .7 * surge)
    P.grow('flame', .03 * fl, .04 * surge, .22 * surge + .06 * fl)
    P.add('tail', rot=(0, -6 * surge, 14 * osc(t, 2)))
    P.add('tailf', rot=(10 * osc(t, 4), 0, 0))
    P.grow('tailf', .05 * surge, .05 * surge, .14 * surge)
    eyes(P, blink(t, .10) + blink(t, .80))
    fin(r, P)


def idle_s2(r, t):
    """Lion: rears the head up and roars (head thrown back, chest out), the mane bristles, the tail flame surges."""
    P = Pose()
    base(P, t, 2)
    up = pulse(t, .14, .30, .62, .82)
    roar = pulse(t, .30, .36, .56, .64)
    shake = burst(t, .32, 7.0, 5.0) * roar
    P.add('torso', rot=(0, -5 * up, 0))
    P.add('head', d=(0, 0, .03 * up), rot=(2 * shake, -24 * up - 6 * roar, 3 * shake))
    P.grow('mane', .04 * roar, .07 * roar, .08 * roar)
    for s in SG:
        P.add('legf_' + s, rot=(0, -4 * up, 0))
    P.add('tail', rot=(0, -10 * up, 8 * osc(t, 1) * up))
    P.grow('tailf', .10 * roar, .10 * roar, .22 * roar)
    eyes(P, blink(t, .08) + .35 * roar)
    fin(r, P)


def make_attack(st):
    A = (.8, 1.0, 1.2)[st]

    def attack(r, t):
        """Crouch (anticipation) -> pounce forward with a right-paw swipe (strike) -> follow-through -> settle back."""
        P = Pose()
        base(P, t, 1)
        crouch = gb.curve(t, [(0, 0), (.22, 1), (.30, 1), (.36, 0), (1, 0)])
        lunge = pulse(t, .30, .40, .62, .86)
        swipe = gb.curve(t, [(0, 0), (.32, 0), (.38, 1), (.46, -.4), (.60, 0), (1, 0)])
        P.add('root', d=(.10 * A * lunge, 0, -.03 * A * crouch + .025 * A * pulse(t, .30, .36, .40, .48)),
              rot=(0, 5 * crouch - 6 * lunge, 0))
        P.add('torso', rot=(0, 4 * crouch - 5 * lunge, 0))
        P.add('head', rot=(0, -8 * crouch + 10 * lunge, 0))
        for s in SG:
            P.add('legh_' + s, rot=(0, -10 * crouch + 8 * lunge, 0))
            P.add('legf_' + s, rot=(0, 8 * crouch, 0))
        P.add('legf_n', d=(0, 0, .08 * A * max(0.0, swipe)), rot=(0, -70 * max(0.0, swipe) + 20 * min(0.0, swipe), 0))
        P.add('tail', rot=(0, -14 * crouch + 10 * lunge, 10 * osc(t, 2) * lunge))
        P.grow('flame', 0, .03 * lunge, .18 * lunge)
        P.grow('tailf', .06 * lunge, .06 * lunge, .15 * lunge)
        P.grow('mane', .04 * lunge, .06 * lunge, .06 * lunge)
        eyes(P, .3 * crouch)
        fin(r, P)
    return attack


def make_hurt(st):
    def pose_hurt(r, t):
        P = Pose()
        base(P, t, 1)
        hit = gb.curve(t, [(0, 0), (.15, 1), (.40, .5), (.70, .12), (1, 0)])
        wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
        P.add('root', d=(-.08 * hit, .01 * wob, 0), rot=(3 * wob, -6 * hit, 4 * wob))
        P.add('torso', rot=(0, -5 * hit, 0))
        P.add('head', rot=(0, -16 * hit, 8 * wob))
        for s in SG:
            P.add('legf_' + s, rot=(0, 8 * hit, 0))
        P.add('tail', rot=(0, 10 * hit, 16 * hit * math.cos(t * 6)))
        P.grow('flame', 0, -.02 * hit, -.25 * hit)
        P.grow('tailf', -.10 * hit, -.10 * hit, -.20 * hit)
        eyes(P, .9 * hit)
        fin(r, P)
        r.flash(.9 if t < .12 else (.45 if t < .28 else 0.0))
    return pose_hurt


def make_walk(st):
    def pose_walk(r, t):
        """Cat diagonal gait: right fore + left hind together, then the other pair; feet lift only while swinging forward."""
        P = Pose()
        base(P, t, 1)
        s = 2 * math.pi * t
        amp = (22, 26, 24)[st]
        lift = (.035, .05, .07)[st]
        for nm, sg in (('p', 1), ('n', -1)):
            for pre, ph_ in (('legf_', 0.0), ('legh_', math.pi)):
                a = s + ph_ + (0 if sg > 0 else math.pi)
                lf = max(0.0, math.cos(a))
                P.add(pre + nm, d=(0, 0, lift * lf), rot=(0, -amp * math.sin(a), 0))
        P.add('root', d=(0, 0, .012 * (1 - math.cos(2 * s)) / 2), rot=(-2 * math.sin(s), 1.2 * math.cos(2 * s), 2 * math.sin(s)))
        P.add('torso', rot=(1.5 * math.sin(s), -1 * math.cos(2 * s), 0))
        P.add('head', rot=(0, -2.5 * math.cos(2 * s), -3 * math.sin(s)))
        P.add('tail', rot=(0, 3 * math.cos(2 * s), 9 * math.sin(s + .8)))
        P.add('tailf', rot=(6 * math.sin(s + 1.6), 0, 0))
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


def calm(r, t):
    """The always-on soft loop (player: calm, then now and then the special idle)."""
    P = Pose()
    base(P, t, 2)
    eyes(P, blink(t, .55))
    fin(r, P)


def anims(st):
    idle = (idle_s0, idle_s1, idle_s2)[st]
    walk = make_walk(st)

    def walk_in(r, t):
        fin(r, _cap(calm, 0.0).blend(_cap(walk, 0.0), gb.smooth(t)))

    def walk_out(r, t):
        fin(r, _cap(walk, 1.0).blend(_cap(calm, 0.0), gb.smooth(t)))
    return {'calm': (40, 12, True, calm), 'idle': (CFG[st]['idle_frames'], 12, False, idle), 'attack': (26, 16, False, make_attack(st)),
            'hurt': (10, 14, False, make_hurt(st)), 'walk': (8, 10, True, walk),
            'walk_in': (6, 10, False, walk_in), 'walk_out': (6, 10, False, walk_out)}


def _vec(P):
    out = {}
    for n in set(P.d) | set(P.gro) | set(P.scale):
        out[n] = list(P.d.get(n, [0, 0, 0])) + list(P.rot.get(n, [0, 0, 0])) + list(P.gro.get(n, [0, 0, 0]))
        s = P.scale.get(n)
        out[n] += [x - 1 for x in s] if isinstance(s, tuple) else [(s - 1)] * 3 if s is not None else [0, 0, 0]
    return out


def check_seams(table, walk):
    rv = _vec(_cap(table['calm'][3], 0.0))
    w0, w1 = _vec(_cap(walk, 0.0)), _vec(_cap(walk, 1.0))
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


CLEAR = {   # body ellipsoid in MODEL units (before SCALE) for the clearance gate: centre, radii
    0: ((-.08, 0, .45), (.40, .21, .18)),
    1: ((-.10, 0, .85), (.85, .18, .22)),
    2: ((-.05, 0, 1.04), (.85, .27, .30)),
}


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', type=int, required=True)
    ap.add_argument('--out', default='docs/renders/monsters/shadowcat_anim/tmp')
    ap.add_argument('--views', default='front')
    ap.add_argument('--headings', default='se,ne,nw,sw')
    ap.add_argument('--only', default='')
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--seams', action='store_true')
    ap.add_argument('--ground', action='store_true')
    ap.add_argument('--clear', action='store_true')
    ap.add_argument('--still')
    ap.add_argument('--pose')
    ap.add_argument('--view', default='front')
    ap.add_argument('--fire', help='write the per-frame live-element anchors (fire.json format) of every clip, no rendering')
    a = ap.parse_args(argv)
    st = a.stage
    cfg = CFG[st]
    table = anims(st)
    only = [x for x in a.only.split(',') if x] or None
    if a.seams:
        check_seams(table, make_walk(st))
        return
    if a.ground or a.clear:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        rig = build(st)
        if a.ground:
            bad = mrg.ground_report(rig, table)
            print('BELOW GROUND', len(bad), bad[:20])
        if a.clear:
            k = rig.k
            c, rr = CLEAR[st]
            bad = mrg.clearance(rig, table, body='body', ellipsoid=((c[0] * k, c[1] * k, (c[2] - rig.dz) * k), tuple(x * k for x in rr)),
                                watch=('legf_p', 'legf_n', 'legh_p', 'legh_n', 'head', 'tail'), limit=.25)
            print('CLEARANCE', len(bad), bad[:20])
        return
    if a.fire:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        gb.FW, gb.FH = 560, 448
        rig = build(st)
        gb.engine(1)
        AN = la.auto(rig, line=('body',), carriers=('torso',), tail='tailf' if 'tailf' in rig.piv else 'tail', head='head', lo=.10, hi=.90)
        la.export(rig, table, AN, a.fire, cfg['map_k'])
        return
    if a.still:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        gb.FW, gb.FH = int(560 * a.scale), int(448 * a.scale)
        gb.ANIMS = {k: v for k, v in table.items() if k not in ('walk', 'walk_in', 'walk_out')}
        rig = build(st)
        gb.engine(a.samples)
        gb.shadow_catcher(5.0)
        sh = gb.contact_shadow(0)
        sh.scale = (cfg['shadow'][0], cfg['shadow'][1], 1)
        sh.location = (cfg['shadow'][2], 0, .004)
        cam_loc = gb.battle_camera(rig, gb.VIEWS[a.view])
        gb.lights(cam_loc, Vector((0, 0, .5)), .25)
        for spec in a.pose.split(','):
            name, tt = spec.split(':')
            rig.reset()
            table[name][3](rig, float(tt))
            bpy.context.view_layer.update()
            gb.render_frame(os.path.abspath(a.still.replace('.png', '_%s_%s.png' % (name, tt))))
        return
    mrg.bake(lambda: build(st), table, a.out, a.views, a.samples, a.scale, cfg['map_k'], 'shadowcat', st, cfg['shadow'], only,
             map_anims=('walk', 'walk_in', 'walk_out', 'calm'), headings=a.headings.split(','))


if __name__ == '__main__':
    main()
