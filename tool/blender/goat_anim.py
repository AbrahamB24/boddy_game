"""Light goat line (goat.py): rigid-voxel rig + calm / ONE special idle per stage / attack / hurt / map walk (otter_anim.py pattern,
docs/monster_standard.md). Stage numbers here = code s0-s2 (user: Stufe 1-3).

    blender --background --python tool/blender/goat_anim.py -- --stage 0 --out <abs dir> --views front,back,map --samples 64
    ... --seams | --ground | --attach | --slide        gates (no rendering)
    ... --still OUT.png --pose idle:0.4,attack:0.4 [--view front|back]
    ... --fire OUT.json                                 live-element anchors (fire.json format), no rendering

The halo / sun disc is NOT baked (GOAT_NOHALO): it was a floating part, and it is the goat's fantastic element - drawn live in the app
(fire_overlay.dart: halo ring + rising light motes + glow on the fur), over the head anchor of fire.json.
Rules: NO inflating/breathing, always slightly moving (calm loop); the special idle comes now and then.
    Stufe 1 (glow kid)     : playful - two stiff-legged pronks in place (all four hooves leave the floor), a head toss
    Stufe 2 (sun goat)     : paws the ground with a front hoof three times, then lifts its head and looks into the light
    Stufe 3 (radiant ibex) : rears up on the hind legs (turning about the hind hooves), horns swept back, holds, comes down
Combat: lower the horns (anticipation) -> charge and head-butt upward (strike) -> follow-through -> settle; hurt = recoil.
Walk: diagonal gait, hooves lift only while swinging forward, head nods with the step, tail flicks.
Rotations as in monster_rig: rot y > 0 tips the top FORWARD (front goes DOWN); rot z = yaw (towards +y).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

os.environ.setdefault('GOAT_NOHALO', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glimmergnaw_bake as gb  # noqa: E402
import goat as gt  # noqa: E402
import live_anchors as la  # noqa: E402
import monster_rig as mrg  # noqa: E402
import phoenix_anim as pa  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
from monster_rig import Pose, blink, burst, osc, pulse, ramp  # noqa: E402

SG = {'p': 1, 'n': -1}
FLOOR = [0.0]
S_ = [1.0]
HIND = [-.29]
CFG = {
    0: dict(shadow=(.40, .26, -.02), map_k=1.15, idle_frames=40, A=.85),
    1: dict(shadow=(.50, .30, -.03), map_k=1.40, idle_frames=40, A=1.0),
    2: dict(shadow=(.58, .34, -.04), map_k=1.70, idle_frames=40, A=1.15),
}


def geo(st):
    c = gt.stage_cfg(st)
    s, hk = c['s'], c['hk']
    k = hk * s ** .5 if st else hk * .88
    hz = .77 * s + (.04 if st == 0 else 0)
    hx = .52 * s
    return dict(tor=(0, 0, .50 * s), head=(.42 * s, 0, .72 * s), ear=(hx - .035 * k, .12 * k, hz), eye=(hx + .075 * k, .078 * k, hz + .02 * k),
                beard=(hx + .15 * k, 0, hz - .12 * k), lf=(.27 * s, .115 * s, .44 * s), lh=(-.26 * s, .12 * s, .48 * s),
                tail=(-.38 * s, 0, .55 * s), hind=-.29 * s)


def build(st):
    pal = gt.pal_for(st)
    for k_ in list(pal):
        if k_ in ('dark', 'white', 'eyewhite'):
            continue
        c_ = pal[k_].lstrip('#')
        pal[k_] = '#%02x%02x%02x' % tuple(int(int(c_[i:i + 2], 16) * .84) for i in (0, 2, 4))   # cream fur: the bake lights wash it out
    b = la.tag_all(pa.G(pal, 1.0))
    tw.DEPTH = 8
    gt.build(b, st)
    bpy.context.view_layer.update()
    dz = min((o.matrix_world @ v.co).z for o in b.objs if o.type == 'MESH' for v in o.data.vertices)
    for o in b.objs:
        o.location.z -= dz
    bpy.context.view_layer.update()
    groups = {}
    for o in b.objs:
        groups.setdefault(o.get('grp', 'body'), []).append(o)
    G = geo(st)
    j = {n: (v[0], v[1], v[2] - dz) for n, v in G.items() if n != 'hind'}
    parts = {'torso': ('root', j['tor']), 'body': ('torso', j['tor']), 'head': ('torso', j['head']), 'horn': ('head', j['head']),
             'beard': ('head', j['beard']), 'tail': ('torso', j['tail'])}
    for s_, sg in SG.items():
        parts['eye_' + s_] = ('head', (j['eye'][0], sg * j['eye'][1], j['eye'][2]))
        parts['ear_' + s_] = ('head', (j['ear'][0], sg * j['ear'][1], j['ear'][2]))
        parts['legf_' + s_] = ('torso', (j['lf'][0], sg * j['lf'][1], j['lf'][2]))
        parts['legh_' + s_] = ('torso', (j['lh'][0], sg * j['lh'][1], j['lh'][2]))
    missing = [g for g in groups if g not in parts]
    if missing:
        raise RuntimeError('groups without a rig part (would vanish): %s' % missing)
    parts = {k_: v for k_, v in parts.items() if k_ in groups or k_ == 'torso'}
    rig = mrg.Rig(parts, groups)
    rig.k = 1.0
    rig.dz = dz
    rig.vox = [v for v in rig.vox if len(v.data.vertices)]
    rig.reset()
    FLOOR[0] = mrg.lowest_z(rig)
    S_[0] = gt.stage_cfg(st)['s']
    HIND[0] = G['hind']
    return rig


FEET = ('legf_p', 'legf_n', 'legh_p', 'legh_n')


def fin(r, P):
    r.apply(P)
    if hasattr(r, 'vox'):
        la.pin_feet(r, P, FEET)                     # planted feet stay planted (tiger_anim.pin_feet)
        d = FLOOR[0] - mrg.lowest_z(r)
        if d > 0.0005:
            r.root.location = r.root.location + Vector((0, 0, d))


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def base(P, t, k=2):
    """Never still, never inflating: soft integer-frequency sines (zero at t=0 and t=1) - weight shift, head drift, ear flicks,
    beard and tail. k=2 full (calm/idle), k=1 half (under attack/hurt/walk)."""
    a = 1.0 if k >= 2 else .5
    P.add('torso', rot=(.6 * a * osc(t, 1), .5 * a * osc(t, 2), .8 * a * osc(t, 1)))
    P.add('head', rot=(1.2 * a * osc(t, 3), 1.6 * a * osc(t, 2), 3.5 * a * osc(t, 1)))
    P.add('ear_p', rot=(5.0 * a * osc(t, 3), 0, 0))
    P.add('ear_n', rot=(-5.0 * a * osc(t, 2), 0, 0))
    P.add('beard', rot=(0, 3.0 * a * osc(t, 2), 2.0 * a * osc(t, 1)))
    P.add('tail', rot=(0, 3.0 * a * osc(t, 2), 8.0 * a * osc(t, 1)))


def calm(r, t):
    P = Pose()
    base(P, t, 2)
    eyes(P, blink(t, .58))
    fin(r, P)


def idle_s0(r, t):
    """Glow kid: two stiff-legged pronks in place (all four hooves leave the floor, legs stay straight), then a happy head toss."""
    P = Pose()
    base(P, t, 2)
    s = S_[0]
    air = 0.0
    crouch = 0.0
    for (t0, t1) in ((.10, .30), (.36, .56)):
        air += math.sin(math.pi * ramp(t, t0, t1)) if t0 < t < t1 else 0.0
        crouch += pulse(t, t0 - .05, t0 - .01, t0, t0 + .02) + pulse(t, t1 - .02, t1, t1 + .02, t1 + .06)
    P.add('root', d=(0, 0, .10 * s * air - .015 * s * crouch), rot=(0, -3 * air, 0))
    for s_ in SG:
        P.add('legf_' + s_, rot=(0, -6 * air + 3 * crouch, 0))
        P.add('legh_' + s_, rot=(0, 6 * air - 3 * crouch, 0))
    P.add('head', rot=(0, -6 * air, 0))
    toss = burst(t, .66, 5.0, 4.0) * pulse(t, .64, .66, .80, .88)
    P.add('head', rot=(10 * toss, -8 * pulse(t, .62, .66, .78, .86), 6 * toss))
    P.add('ear_p', rot=(-14 * air, 0, 0))
    P.add('ear_n', rot=(14 * air, 0, 0))
    P.add('tail', rot=(0, -10 * air, 0))
    eyes(P, .3 * crouch + blink(t, .84))
    fin(r, P)


def idle_s1(r, t):
    """Sun goat: paws the ground with the right front hoof three times (lifts, scrapes back, sets down), then lifts the head and looks up."""
    P = Pose()
    base(P, t, 2)
    s = S_[0]
    env = pulse(t, .06, .12, .50, .56)
    u = ramp(t, .12, .50)
    sc_ = .5 - .5 * math.cos(2 * math.pi * 3 * u) if .12 < t < .50 else 0.0
    P.add('legf_n', d=(0, 0, .035 * s * env * (.4 + .6 * sc_)), rot=(0, -18 * env * (1 - sc_) + 10 * env * sc_, 0))
    P.add('torso', rot=(0, 2 * env, 0))
    P.add('head', rot=(0, 10 * env, -6 * env))
    look = pulse(t, .60, .70, .86, .94)
    P.add('head', rot=(0, -16 * look, 8 * look))
    P.add('ear_p', rot=(-8 * look, 0, 0))
    P.add('ear_n', rot=(8 * look, 0, 0))
    eyes(P, blink(t, .58) + .35 * look)
    fin(r, P)


def idle_s2(r, t):
    """Radiant ibex: rears up onto its hind legs (turning about the hind hooves, never through the floor), horns swept back,
    the forelegs fold, holds for a heartbeat and comes down again."""
    P = Pose()
    base(P, t, 2)
    rear = pulse(t, .12, .36, .56, .80)
    a = -24.0 * rear                                         # body pitch: top backward = front up
    fx = HIND[0]
    ar = math.radians(a)
    P.add('root', d=(fx - fx * math.cos(ar), 0, fx * math.sin(ar)), rot=(0, a, 0))
    for s_ in SG:
        P.add('legf_' + s_, rot=(0, -30 * rear, 0))           # forelegs fold forward
        P.add('legh_' + s_, rot=(0, 20 * rear, 0))            # hind legs stay under the body (counter the pitch)
    P.add('head', rot=(0, 14 * rear, 0))
    P.add('tail', rot=(0, 16 * rear, 0))
    P.add('ear_p', rot=(-10 * rear, 0, 0))
    P.add('ear_n', rot=(10 * rear, 0, 0))
    eyes(P, blink(t, .06) + blink(t, .84))
    fin(r, P)


IDLE = {0: idle_s0, 1: idle_s1, 2: idle_s2}


def make_attack(st):
    A = CFG[st]['A']

    def attack(r, t):
        """Lower the horns (anticipation) -> charge and butt upward (strike) -> follow-through -> settle back."""
        P = Pose()
        base(P, t, 1)
        s = S_[0]
        lower = gb.curve(t, [(0, 0), (.24, 1), (.32, 1), (.40, .2), (1, 0)])
        charge = pulse(t, .30, .40, .56, .84)
        butt = pulse(t, .38, .44, .52, .66)
        P.add('root', d=(.045 * A * s * charge - .02 * s * lower, 0, -.01 * s * lower), rot=(0, 5 * lower - 3 * butt, 0))   # a lunge over planted hooves (pin_feet swings the legs)
        P.add('torso', rot=(0, 3 * lower - 4 * butt, 0))
        P.add('head', rot=(0, 18 * lower - 30 * butt, 0))
        for s_ in SG:
            P.add('ear_' + s_, rot=(0, -8 * charge, 0))
        P.add('tail', rot=(0, -10 * lower, 10 * osc(t, 2) * charge))
        eyes(P, .3 * lower)
        fin(r, P)
    return attack


def make_hurt(st):
    def pose_hurt(r, t):
        P = Pose()
        base(P, t, 1)
        s = S_[0]
        hit = gb.curve(t, [(0, 0), (.15, 1), (.40, .5), (.70, .12), (1, 0)])
        wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
        P.add('root', d=(-.05 * s * hit, .01 * s * wob, 0), rot=(3 * wob, -5 * hit, 4 * wob))
        P.add('torso', rot=(0, -4 * hit, 0))
        P.add('head', rot=(0, -14 * hit, 8 * wob))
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
        """Diagonal gait (right fore + left hind, then the other pair); a hoof lifts only while it swings forward; the head nods."""
        P = Pose()
        base(P, t, 1)
        s = S_[0]
        w = 2 * math.pi * t
        lift = .04 * s
        for nm, sg in SG.items():
            for pre, ph_ in (('legf_', 0.0), ('legh_', math.pi)):
                a = w + ph_ + (0 if sg > 0 else math.pi)
                lf = max(0.0, math.cos(a))
                P.add(pre + nm, d=(0, 0, lift * lf), rot=(0, -20 * math.sin(a), 0))
        P.add('root', d=(0, 0, .010 * s * (1 - math.cos(2 * w)) / 2), rot=(-1.5 * math.sin(w), 1.0 * math.cos(2 * w), 1.5 * math.sin(w)))
        P.add('torso', rot=(1.2 * math.sin(w), -.8 * math.cos(2 * w), 0))
        P.add('head', rot=(0, -3 * math.cos(2 * w + .6), -2.5 * math.sin(w)))
        P.add('tail', rot=(0, 2 * math.cos(2 * w), 8 * math.sin(w + .8)))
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
        fin(r, _cap(calm, 0.0).blend(_cap(walk, 0.0), gb.smooth(t)))

    def walk_out(r, t):
        fin(r, _cap(walk, 1.0).blend(_cap(calm, 0.0), gb.smooth(t)))
    return {'calm': (40, 12, True, calm), 'idle': (CFG[st]['idle_frames'], 12, False, IDLE[st]), 'attack': (26, 16, False, make_attack(st)),
            'hurt': (10, 14, False, make_hurt(st)), 'walk': (8, 10, True, walk),
            'walk_in': (6, 10, False, walk_in), 'walk_out': (6, 10, False, walk_out)}


def _scene(st):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K._mats.clear()
    return build(st)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', type=int, default=0)
    ap.add_argument('--out', default='docs/renders/monsters/goat_anim/tmp')
    ap.add_argument('--views', default='front')
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--only', default='')
    ap.add_argument('--headings', default='se,ne,nw,sw')
    for g_ in ('seams', 'ground', 'attach', 'slide'):
        ap.add_argument('--' + g_, action='store_true')
    ap.add_argument('--still')
    ap.add_argument('--pose')
    ap.add_argument('--view', default='front')
    ap.add_argument('--fire', help='write the per-frame live-element anchors (fire.json format), no rendering')
    a = ap.parse_args(argv)
    st = a.stage
    cfg = CFG[st]
    S_[0] = gt.stage_cfg(st)['s']
    HIND[0] = geo(st)['hind']
    table = anims(st)
    if a.seams:
        la.seams(table, _cap, la.vec)
        return
    if a.ground or a.attach or a.slide:
        rig = _scene(st)
        if a.ground:
            bad = mrg.ground_report(rig, table)
            print('BELOW GROUND', len(bad), bad[:20])
        if a.attach:
            la.attach(rig, table, ('legf_p', 'legf_n', 'legh_p', 'legh_n', 'head', 'tail'))
        if a.slide:
            la.slide(rig, table, ('legf_p', 'legf_n', 'legh_p', 'legh_n'))
        return
    if a.fire:
        rig = _scene(st)
        gb.FW, gb.FH = 560, 448
        gb.engine(1)
        AN = la.auto(rig, line=('body',), carriers=('torso',), tail='tail', head='head', lo=.12, hi=.88)
        la.export(rig, table, AN, a.fire, cfg['map_k'])
        return
    if a.still:
        gb.FW, gb.FH = int(560 * a.scale), int(448 * a.scale)
        gb.ANIMS = {k: v for k, v in table.items() if not k.startswith('walk')}
        rig = _scene(st)
        gb.engine(a.samples)
        cy_ = bpy.context.scene.cycles
        cy_.use_adaptive_sampling = False
        cy_.seed = 7
        cy_.use_animated_seed = False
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
    mrg.bake(lambda: build(st), table, a.out, a.views, a.samples, a.scale, cfg['map_k'], 'goat', st, cfg['shadow'],
             [x for x in a.only.split(',') if x] or None, map_anims=('walk', 'walk_in', 'walk_out', 'calm'), headings=a.headings.split(','))


if __name__ == '__main__':
    main()
