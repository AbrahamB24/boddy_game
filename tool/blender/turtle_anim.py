"""Turtle line (3 stages): jointed rig + ONE idle per stage, attack, hurt, walk (griffin_anim.py pattern).

    blender --background --python tool/blender/turtle_anim.py -- --stage 0 --out docs/renders/monsters/turtle_anim/s0 \
        [--views front,map] [--headings se,ne] [--only idle,attack] [--samples 32] [--scale 1.0]
    ... --seams      every clip starts/ends in the rest pose (walk has in/out clips)
    ... --ground     nothing ever goes below the floor, in any frame
    ... --still x.png --pose idle:0.4 [--view front]

Idles (user 2026-11-24: one per stage, fitting the animal, real breathing): s0 = hatchling pulls its head into the shell, pops it out and paddles
the front flippers; s1 = looks left and right, blinks, a lazy flipper wave, shell sways; s2 = old tortoise lifts its head high, a snort (head
bob + body puff), the shell rocks with the heavy breath. Combat: head retracts (wind-up), shell-bash lunge, recover. Walk: diagonal gait (front
flipper/leg + opposite rear), flippers sweep on the sea turtles, legs swing on the tortoise.
Parts: body (shell + belly + ferns/bark), head, eye_p/n, fl_p/n (front flippers / legs), rl_p/n (rear), tail.
Rotations as in griffin_anim: rot y > 0 tips the top FORWARD; rot x on a sideways limb: sg * a raises its tip; rot z sweeps it (sg * a = back).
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
import thunderwake_voxel as tw  # noqa: E402
import turtle as tt  # noqa: E402
from monster_rig import Pose, blink, burst, osc, pulse, ramp  # noqa: E402
import live_anchors as la  # noqa: E402

SG = {'p': 1, 'n': -1}
FLOOR = [0.0]
DARKEN, SAT = .66, 1.35
STAGE_TONE = {0: (1.15, .70), 1: (1.15, .70), 2: (1.1, .68)}
CFG = {
    0: dict(shadow=(.40, .34, .0), map_k=1.15, idle_frames=40),
    1: dict(shadow=(.46, .40, .0), map_k=1.30, idle_frames=40),
    2: dict(shadow=(.66, .54, .02), map_k=1.70, idle_frames=40),
}


def _dark(hexcol):
    import colorsys
    c = hexcol.lstrip('#')
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    sat, dk_ = STAGE_TONE.get(_dark.stage, (SAT, DARKEN))
    r, g, b = colorsys.hsv_to_rgb(h, min(1.0, s * sat), v * dk_)
    return '#%02x%02x%02x' % (int(r * 255), int(g * 255), int(b * 255))


def joints(st):
    """Pivot points from the model's own parameters (turtle.PARAMS)."""
    P = tt.PARAMS[st]
    if st < 2:
        k = st
        eye_x = P['hx'] + P['hrx'] * .78
        eye_y = P['hry'] * .44
        return dict(tor=(0, 0, .30 + .1 * k), neck=(P['hx'] - P['hrx'] * 1.1, 0, P['hz'] - .02),
                    fl=(.25 + .02 * k, .20 + .03 * k, .19 + .02 * k + P['dz']), rl=(-.22 - .03 * k, .13 + .01 * k, .15 + .02 * k + P['dz']),
                    tail=(-.34 - .04 * k, 0, .17 + .03 * k), eye=(eye_x, eye_y, P['hz'] - .02 * P['hrz']))
    return dict(tor=(0, 0, .50), neck=(P['hx'] - P['hrx'] * 1.3, 0, P['hz'] - .02),
                fl=(P['sx'], P['sy'], P['sz']), rl=(P['hsx'], P['hsy'], .32 + P['dz']), tail=(-.50, 0, .20),
                eye=(P['hx'] + P['hrx'] * .88, P['hry'] * .62, P['hz'] - .02 * P['hrz']))


def build(st):
    _dark.stage = st
    pal = dict(tt.BASE)
    if st == 2:
        pal.update(tt.PAL2)
    pal = {k: (v if k in ('dark', 'white', 'eyewhite') else _dark(v)) for k, v in pal.items()}
    b = pa.G(pal, 1.0)
    tw.DEPTH = 8
    tw.SMOOTH_MATS = True
    tt.STAGES[st](b)
    groups = {}
    for o in b.objs:
        groups.setdefault(o['grp'], []).append(o)
    j = joints(st)
    ex, ey, ez = j['eye']
    parts = {'torso': ('root', j['tor']), 'body': ('torso', j['tor']), 'head': ('torso', j['neck']), 'tail': ('torso', j['tail'])}
    for s, sg in SG.items():
        parts['eye_' + s] = ('head', (ex, sg * ey, ez))
        parts['fl_' + s] = ('torso', (j['fl'][0], sg * j['fl'][1], j['fl'][2]))
        parts['rl_' + s] = ('torso', (j['rl'][0], sg * j['rl'][1], j['rl'][2]))
    rig = mrg.Rig(parts, groups)
    rig.reset()
    FLOOR[0] = mrg.lowest_z(rig)
    return rig


def fin(r, P):
    r.apply(P)
    if hasattr(r, 'vox'):
        mrg.ground_clamp(r, FLOOR[0])


def base(P, t, k=2, st=0):
    """Never still, never inflating (user 2026-12-09): soft integer-frequency sines, zero at t=0 and t=1 - the shell rocks a hair,
    the head drifts and tastes the air, flippers and tail twitch. k=2 full (calm/idle), k=1 half (under attack/hurt/walk)."""
    a = 1.0 if k >= 2 else .5
    P.add('torso', rot=(.8 * a * osc(t, 1), .6 * a * osc(t, 2), .8 * a * osc(t, 1)))
    P.add('head', d=(.004 * a * osc(t, 2), 0, 0), rot=(1.2 * a * osc(t, 3), 2.0 * a * osc(t, 2), 4.5 * a * osc(t, 1)))
    for s, sg in SG.items():
        P.add('fl_' + s, rot=(sg * 2.0 * a * osc(t, 2 if sg > 0 else 3), 0, 0))
    P.add('tail', rot=(0, 1.5 * a * osc(t, 2), 5.0 * a * osc(t, 1)))


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def flippers(P, st, lift=0.0, sweep=0.0):
    """Front flippers: lift (deg, + raises the tip) and sweep (deg, + = back)."""
    for s, sg in SG.items():
        P.add('fl_' + s, rot=(sg * lift, 0, sg * sweep))


def idle_s0(r, t):
    """Hatchling: pulls the head into the shell, pops it back out, paddles both front flippers twice, blinks."""
    P = Pose()
    base(P, t, 2)
    pull = pulse(t, .10, .22, .40, .52)
    paddle = pulse(t, .56, .62, .88, .94) * math.sin(2 * math.pi * 2 * ramp(t, .56, .94))
    P.add('head', d=(-.085 * pull, 0, -.01 * pull), rot=(0, 8 * pull, 0))
    P.add('torso', rot=(0, -2 * pull, 0))
    flippers(P, 0, lift=6 * pull + 8 * abs(paddle), sweep=26 * paddle)
    for s, sg in SG.items():
        P.add('rl_' + s, rot=(sg * 4 * abs(paddle), 0, -sg * 8 * paddle))
    P.add('tail', rot=(0, 0, 8 * paddle))
    eyes(P, .8 * pull + blink(t, .70) + blink(t, .84))
    fin(r, P)


def idle_s1(r, t):
    """Young turtle: looks left, then right, lazily waves one flipper, shell sways with the head turn."""
    P = Pose()
    base(P, t, 2)
    yaw = gb.curve(t, [(0, 0), (.14, 0), (.26, 1), (.40, 1), (.52, -1), (.66, -1), (.76, 0), (1, 0)])
    wave = pulse(t, .78, .84, .92, .98) * math.sin(2 * math.pi * 3 * ramp(t, .78, .98))
    P.add('head', d=(.015 * abs(yaw), 0, 0), rot=(0, 3 * abs(yaw), 30 * yaw))
    P.add('torso', rot=(0, 0, 5 * yaw))
    P.add('tail', rot=(0, 0, -7 * yaw))
    P.add('fl_p', rot=(22 * pulse(t, .76, .84, .94, .99) + 10 * wave, 0, 8 * wave))
    P.add('body', rot=(2.0 * yaw, 0, 0))
    eyes(P, blink(t, .10) + blink(t, .60))
    fin(r, P)


def idle_s2(r, t):
    """Old tortoise: lifts its heavy head high, ONE snort (head dips, the shell rocks - no inflating), settles; the legs stay planted."""
    P = Pose()
    base(P, t, 2)
    up = pulse(t, .12, .30, .68, .86)
    snort = math.sin(math.pi * ramp(t, .44, .58))
    P.add('head', d=(.03 * up, 0, .05 * up - .012 * snort), rot=(0, -12 * up + 10 * snort, 0))
    P.add('torso', rot=(0, -2 * up + 2.5 * snort, 0))
    P.add('tail', rot=(0, 3 * up, 5 * math.sin(2 * math.pi * ramp(t, .5, .9)) * up))
    eyes(P, blink(t, .06) + .35 * snort + blink(t, .80))
    fin(r, P)


def make_attack(st):
    A = (.9, 1.0, 1.1)[st]

    def attack(r, t):
        P = Pose()
        base(P, t, 1)
        wind = gb.curve(t, [(0, 0), (.30, 1), (.36, 1), (.44, 0), (1, 0)])
        bash = pulse(t, .36, .46, .60, .86)
        P.add('root', d=(.07 * A * bash - .02 * wind, 0, 0), rot=(0, -3 * wind + 5 * bash, 0))
        P.add('torso', rot=(0, -4 * wind + 6 * bash, 0))
        P.add('head', d=(-.05 * wind + .06 * A * bash, 0, 0), rot=(0, 6 * wind + 18 * bash, 0))
        if st < 2:
            flippers(P, st, lift=10 * wind - 8 * bash, sweep=-22 * wind + 30 * bash)
        else:
            for s, sg in SG.items():
                P.add('fl_' + s, rot=(0, -8 * wind + (-12 if s == 'p' else 8) * bash, 0))
        for s, sg in SG.items():
            P.add('rl_' + s, rot=(0, 3 * wind - 5 * bash, 0))
        P.add('tail', rot=(0, -6 * wind, 8 * bash))
        eyes(P, .4 * bash)
        fin(r, P)
    return attack


def make_hurt(st):
    def pose_hurt(r, t):
        P = Pose()
        base(P, t, 1)
        hit = gb.curve(t, [(0, 0), (.15, 1), (.40, .5), (.70, .12), (1, 0)])
        wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
        P.add('root', d=(-.07 * hit, .01 * wob, 0), rot=(3 * wob, -6 * hit, 4 * wob))
        P.add('head', d=(-.07 * hit, 0, 0), rot=(0, -10 * hit + 3 * wob, 6 * wob))
        if st < 2:
            flippers(P, st, lift=-8 * hit, sweep=14 * hit)
        P.add('tail', rot=(0, 10 * hit, 14 * hit * math.cos(t * 6)))
        eyes(P, .9 * hit)
        fin(r, P)
        r.flash(.9 if t < .12 else (.45 if t < .28 else 0.0))
    return pose_hurt


def make_walk(st):
    big = st == 2

    def pose_walk(r, t):
        """Diagonal gait: front-right + rear-left together, then the other pair. Sea turtles sweep their flippers (and lift on the recovery
        stroke), the tortoise swings its legs from the shoulder and lifts each foot; body bob, head counter-motion."""
        P = Pose()
        base(P, t, 1)
        s = 2 * math.pi * t
        for nm, sg in (('p', 1), ('n', -1)):
            for pre, ph_ in (('fl_', 0.0), ('rl_', math.pi)):
                a = s + ph_ + (0 if sg > 0 else math.pi)
                lf = max(0.0, math.cos(a))
                if big:
                    P.add(pre + nm, d=(0, 0, .045 * lf), rot=(0, -22 * math.sin(a), 0))
                else:
                    amp = 24 if pre == 'fl_' else 14
                    P.add(pre + nm, rot=(sg * (14 if pre == 'fl_' else 8) * lf, 0, sg * amp * math.sin(a)))
        P.add('root', d=(0, 0, (.016 if big else .012) * (1 - math.cos(2 * s)) / 2), rot=(-2 * math.sin(s), 1 + 1.2 * math.cos(2 * s), 3 * math.sin(s)))
        P.add('torso', d=(.006 * math.sin(s - 1.4), 0, 0), rot=(1.2 * math.sin(s), -1.0 * math.cos(2 * s), 0))
        P.add('head', d=(.015 * math.sin(s - 1.0), 0, 0), rot=(0, -2.5 * math.cos(2 * s), -3 * math.sin(s)))
        P.add('tail', rot=(0, 2 * math.cos(2 * s), 8 * math.sin(s + .6)))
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


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', type=int, required=True)
    ap.add_argument('--out', default='docs/renders/monsters/turtle_anim/tmp')
    ap.add_argument('--views', default='front')
    ap.add_argument('--headings', default='se,ne,nw,sw')
    ap.add_argument('--only', default='')
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--seams', action='store_true')
    ap.add_argument('--ground', action='store_true')
    ap.add_argument('--clearance', action='store_true')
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
    if a.clearance:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        rig = build(st)
        P = tt.PARAMS[st]
        zu = (.19 if st == 0 else .223 if st == 1 else .20) + P['dz']
        top = (.47 if st == 0 else .647 if st == 1 else .27 + .53 * P['flat']) + P['dz']
        cx_ = 0.0 if st < 2 else .03
        bad = mrg.clearance(rig, table, body='body', ellipsoid=((cx_, 0, (zu + top) / 2), (P['a'] * 1.0, P['b'] * 1.0, (top - zu) / 2 * .95)),
                            watch=('fl_p', 'fl_n', 'rl_p', 'rl_n'), limit=.30)
        print('CLEARANCE VIOLATIONS', len(bad), bad[:10])
        return
    if a.ground:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        rig = build(st)
        bad = mrg.ground_report(rig, table)
        print('BELOW GROUND', len(bad), bad[:20])
        return
    if a.fire:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        gb.FW, gb.FH = 560, 448
        rig = build(st)
        gb.engine(1)
        AN = la.auto(rig, line=('body',), carriers=('body',), tail='tail', head='head', lo=.12, hi=.88)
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
        name, tt_ = a.pose.split(':')
        rig.reset()
        table[name][3](rig, float(tt_))
        bpy.context.view_layer.update()
        gb.render_frame(os.path.abspath(a.still))
        return
    mrg.bake(lambda: build(st), table, a.out, a.views, a.samples, a.scale, cfg['map_k'], 'turtle', st, cfg['shadow'], only,
             map_anims=('walk', 'walk_in', 'walk_out', 'calm'), headings=a.headings.split(','))


if __name__ == '__main__':
    main()
