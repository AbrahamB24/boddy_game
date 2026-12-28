"""Plant frog line (frog.py): rigid-voxel rig + calm / ONE special idle per stage / attack / hurt / map walk (otter_anim.py pattern,
docs/monster_standard.md). Stage numbers here = code s0-s2 (user: Stufe 1-3).

    blender --background --python tool/blender/frog_anim.py -- --stage 0 --out <abs dir> --views front,back,map --samples 64
    ... --seams | --ground | --attach | --slide        gates (no rendering)
    ... --still OUT.png --pose idle:0.4,attack:0.4 [--view front|back]
    ... --fire OUT.json                                 live-element anchors (fire.json format), no rendering

Rules: NO inflating/breathing (no throat pumping either), the frog is always slightly moving (calm loop); the special idle comes now and then.
    Stufe 1 (froglet with tadpole tail): spots a fly - looks up left/right, tail wiggles, two little hops in place
    Stufe 2 (moss frog with antlers)   : croaks - head tilts back, the jaw opens wide twice, eyes squeeze, then a slow look round
    Stufe 3 (grove toad)               : heavy and wise - lifts one front hand and wipes over the eye, a slow satisfied blink, shakes the moss
Combat: crouch (anticipation) -> leap forward, jaw snaps open (strike) -> land, follow-through -> settle back; hurt = recoil + flinch.
Walk: toad crawl, diagonal pairs, feet lift only while swinging forward, head counter-motion, tail (stage 1) trails.
Rotations as in monster_rig: rot y > 0 tips the top FORWARD (front goes DOWN); rot z = yaw (towards +y).
Live element (Flutter, fire_overlay.dart style): glowing spores / pollen from the moss back, petals at the antler flowers.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frog as fr  # noqa: E402
import glimmergnaw_bake as gb  # noqa: E402
import live_anchors as la  # noqa: E402
import monster_rig as mrg  # noqa: E402
import owl as ow  # noqa: E402
import phoenix_anim as pa  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
from monster_rig import Pose, blink, burst, osc, pulse, ramp  # noqa: E402

SG = {'p': 1, 'n': -1}
FLOOR = [0.0]
CFG = {
    0: dict(shadow=(.36, .30, -.04), map_k=1.15, idle_frames=40, A=.9),
    1: dict(shadow=(.42, .36, -.02), map_k=1.40, idle_frames=40, A=1.0),
    2: dict(shadow=(.52, .44, -.02), map_k=1.70, idle_frames=40, A=1.15),
}


def _eyes_fwd(b, cfg, hz):
    """frog.eyes_fwd with clean groups for the rig: the socket bulbs belong to the head (skin), the phoenix eye parts of BOTH eyes
    to 'eye_p' (both sit at the same height, so a z-squash about the eye centre blinks both and moves neither)."""
    er = cfg['eye']
    ex, ey, edz = cfg['ey']
    ez = hz + edz
    b.grp = 'head'
    for sg in (-1, 1):
        b.E(ex, sg * ey, ez, er * 1.35, er * 1.3, er * 1.25, 'head2')
    b.grp = 'eye_p'
    oE = b.E
    cx0 = ex + .01
    cy0 = ey + er * 1.05
    yaw = math.radians(40)

    def E2(x, y, z, rx, ry, rz, m, rot=None):
        sg = 1 if y > 0 else -1
        th = -sg * yaw
        dx, dy = x - cx0, abs(y) - cy0
        nx = cx0 + dx * math.cos(th * sg) - dy * math.sin(th * sg) * sg * sg
        ny = cy0 + dx * math.sin(th * sg) * sg + dy * math.cos(th * sg)
        r0 = rot or (0, 0, 0)
        return oE(nx, sg * ny, z, rx, ry, rz, m, (r0[0], r0[1], r0[2] + th))
    b.E = E2
    ow.eyes(b, (cx0, ey + er * 1.05, ez), .44 * er / .068 * 1.5, wy=.06, tilt=.0, bk=.5, bz=.075, pk=1.0)
    b.E = oE
    b.grp = 'head'


fr.eyes_fwd = _eyes_fwd


def geo(st):
    """Pivots in model units (before frog's per-stage scale s)."""
    c = fr.CFG[st]
    hz = c['hz']
    jx, jrx, jry, jrz, jdz = c['jw']
    sx, srx = c['sn'][0], c['sn'][1]
    jx = min(jx, sx + srx - jrx)
    tor = c['torso'][1]
    tx, ty, tz = c['hT'][0], c['hT'][1], c['hT'][2]
    return dict(tor=(tor[0], 0, tor[1]), head=(c['sk'][0] - .10, 0, hz - .07), jaw=(jx - jrx * .85, 0, hz + jdz + .02),
                eye=(c['ey'][0] + .01, c['ey'][1] + c['eye'] * 1.05, hz + c['ey'][2]), lf=c['aS'], lh=(tx, ty, tz + .04), tail=(c['tl'][0], 0, c['tl'][2]),
                hand=(c['aH'][0], c['aH'][1], .03), foot=(c['hF'][0], c['hF'][1], .03))


def build(st):
    pal = fr.pal_for(st)
    for k_ in list(pal):
        if k_ in ('dark', 'white', 'eyewhite'):
            continue
        c_ = pal[k_].lstrip('#')
        pal[k_] = '#%02x%02x%02x' % tuple(int(int(c_[i:i + 2], 16) * .86) for i in (0, 2, 4))   # the bake lights pale everything: pre-darken
    b = la.tag_all(pa.G(pal, 1.0))
    tw.DEPTH = 8
    fr.REC = False
    fr.NAT.clear()
    fr.install(b)
    fr.build(b, st)
    bpy.context.view_layer.update()
    s = fr.CFG[st]['s']
    dz = min((o.matrix_world @ v.co).z for o in b.objs if o.type == 'MESH' for v in o.data.vertices)
    for o in b.objs:
        o.location.z -= dz
    bpy.context.view_layer.update()
    groups = {}
    for o in b.objs:
        groups.setdefault(o.get('grp', 'body'), []).append(o)
    j = {n: (v[0] * s, v[1] * s, v[2] * s - dz) for n, v in geo(st).items()}
    parts = {'torso': ('root', j['tor']), 'body': ('torso', j['tor']), 'head': ('torso', j['head']), 'jaw': ('head', j['jaw']),
             'eye_p': ('head', j['eye']), 'eye_n': ('head', (j['eye'][0], -j['eye'][1], j['eye'][2])),
             'tail': ('torso', j['tail'])}
    for s_, sg in SG.items():
        parts['legf_' + s_] = ('torso', (j['lf'][0], sg * j['lf'][1], j['lf'][2]))
        parts['legh_' + s_] = ('torso', (j['lh'][0], sg * j['lh'][1], j['lh'][2]))
    missing = [g for g in groups if g not in parts]
    if missing:
        raise RuntimeError('groups without a rig part (would vanish): %s' % missing)
    parts = {k_: v for k_, v in parts.items() if k_ in groups or k_ in ('torso',)}
    rig = mrg.Rig(parts, groups)
    rig.k = 1.0
    rig.dz = dz
    rig.vox = [v for v in rig.vox if len(v.data.vertices)]
    rig.reset()
    FLOOR[0] = mrg.lowest_z(rig)
    S_[0] = s
    return rig


S_ = [1.0]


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
    """Never still, never inflating: soft integer-frequency sines (zero at t=0 and t=1) - weight shift, head drift and tilt, the jaw
    a hair, tail sway (stage 1). k=2 full (calm/idle), k=1 half (under attack/hurt/walk)."""
    a = 1.0 if k >= 2 else .5
    P.add('root', rot=(.8 * a * osc(t, 1), 0, 0))
    P.add('torso', rot=(.4 * a * osc(t, 2), .6 * a * osc(t, 2), .8 * a * osc(t, 1)))
    P.add('head', rot=(1.5 * a * osc(t, 3), 1.6 * a * osc(t, 2), 3.5 * a * osc(t, 1)))
    P.add('tail', rot=(0, 2.0 * a * osc(t, 2), 8.0 * a * osc(t, 1)))


def legs_set(P, f=0.0, h=0.0, lift_f=0.0, lift_h=0.0):
    for s_ in SG:
        P.add('legf_' + s_, d=(0, 0, lift_f), rot=(0, f, 0))
        P.add('legh_' + s_, d=(0, 0, lift_h), rot=(0, h, 0))


def calm(r, t):
    P = Pose()
    base(P, t, 2)
    eyes(P, blink(t, .58))
    fin(r, P)


def idle_s0(r, t):
    """Froglet: spots a fly - looks up left, up right, the tadpole tail wiggles, two little hops in place, a blink."""
    P = Pose()
    base(P, t, 2)
    s = S_[0]
    look = gb.curve(t, [(0, 0), (.06, 0), (.16, 1), (.26, 1), (.34, -1), (.44, -1), (.52, 0), (1, 0)])
    up = pulse(t, .06, .14, .46, .54)
    P.add('head', rot=(6 * look, -10 * up, 22 * look))
    P.add('eye_p', rot=(0, 0, 0))
    wig = osc(t, 7) * (pulse(t, .14, .20, .44, .50) + pulse(t, .80, .84, .94, .98))
    P.add('tail', rot=(0, 0, 22 * wig))
    hops = []
    for (t0, t1) in ((.56, .70), (.72, .86)):
        u = ramp(t, t0, t1)
        crouch = pulse(t, t0 - .03, t0, t0 + .01, t0 + .03) + pulse(t, t1 - .02, t1, t1 + .01, t1 + .04)
        air = math.sin(math.pi * u) if t0 < t < t1 else 0.0
        hops.append((crouch, air))
    crouch = sum(c for c, _ in hops)
    air = sum(a for _, a in hops)
    P.add('root', d=(0, 0, .09 * s * air), rot=(0, -6 * air + 3 * crouch, 0))
    legs_set(P, f=-4 * air + 4 * crouch, h=6 * air - 6 * crouch)   # small: a big leg swing drags the toes over the floor
    P.add('torso', rot=(0, 3 * crouch, 0))
    eyes(P, blink(t, .30) + .4 * crouch)
    fin(r, P)


def idle_s1(r, t):
    """Moss frog: croaks - tilts the head back, opens the jaw wide twice (eyes squeeze), then looks slowly left and right."""
    P = Pose()
    base(P, t, 2)
    tilt = pulse(t, .06, .16, .50, .60)
    c1 = pulse(t, .18, .23, .27, .32)
    c2 = pulse(t, .34, .39, .43, .48)
    look = gb.curve(t, [(0, 0), (.60, 0), (.70, 1), (.78, 1), (.86, -1), (.92, -1), (.98, 0), (1, 0)])
    P.add('head', rot=(0, -12 * tilt + 2 * (c1 + c2), 16 * look))
    P.add('jaw', rot=(0, 20 * (c1 + c2), 0))
    P.add('torso', rot=(0, -3 * tilt, 3 * look))
    legs_set(P, f=2 * tilt)
    eyes(P, .7 * (c1 + c2) + blink(t, .80))
    fin(r, P)


def idle_s2(r, t):
    """Grove toad: lifts its right front hand and wipes it over the eye (head leans into it), puts it down, a slow satisfied
    blink, then shakes the moss and antlers once."""
    P = Pose()
    base(P, t, 2)
    s = S_[0]
    lift = pulse(t, .08, .20, .46, .58)
    wipe = osc(t, 6) * pulse(t, .20, .24, .42, .46)
    P.add('legf_n', d=(0, 0, .05 * s * lift), rot=(-6 * lift, -34 * lift + 6 * wipe, 10 * lift))
    P.add('torso', rot=(-3 * lift, -2 * lift, 0))
    P.add('head', rot=(-6 * lift, 6 * lift + 3 * wipe, -8 * lift))
    slow = pulse(t, .62, .68, .74, .80)
    shake = burst(t, .84, 7.0, 6.0) * pulse(t, .84, .86, .94, .98)
    P.add('head', rot=(8 * shake, 0, 6 * shake))
    eyes(P, .8 * lift + .95 * slow)
    fin(r, P)


IDLE = {0: idle_s0, 1: idle_s1, 2: idle_s2}


def make_attack(st):
    A = CFG[st]['A']

    def attack(r, t):
        """Crouch (anticipation) -> leap forward, the jaw snaps open (strike) -> land, follow-through -> settle back."""
        P = Pose()
        base(P, t, 1)
        s = S_[0]
        crouch = gb.curve(t, [(0, 0), (.24, 1), (.32, 1), (.38, 0), (1, 0)])
        # the body only travels while airborne (planted feet never slide): leap forward, land, snap, small hop back home
        u1, u2 = ramp(t, .32, .50), ramp(t, .66, .82)
        sm = lambda u: u * u * (3 - 2 * u)
        leap = sm(u1) - sm(u2)
        air = math.sin(math.pi * u1) + .6 * math.sin(math.pi * u2)
        snap = pulse(t, .40, .46, .52, .64)
        land = pulse(t, .48, .52, .56, .64) + .6 * pulse(t, .80, .83, .86, .92)
        P.foot_off = (.16 * A * s * leap, 0.0)       # landed feet are pinned at the landing spot (live_anchors.pin_feet)
        P.add('root', d=(.16 * A * s * leap, 0, -.02 * s * crouch + .12 * A * s * air), rot=(0, 4 * crouch - 3 * air + 2 * land, 0))   # flat body in the air: a pitched body drags the hind toes
        P.add('head', rot=(0, -8 * crouch + 6 * air - 6 * snap, 0))
        P.add('jaw', rot=(0, 26 * snap, 0))
        legs_set(P, f=4 * crouch - 6 * air + 3 * land, h=-5 * crouch + 3 * air)
        P.add('tail', rot=(0, -10 * crouch, 18 * osc(t, 2) * leap))
        eyes(P, .3 * crouch + .2 * snap)
        fin(r, P)
    return attack


def make_hurt(st):
    def pose_hurt(r, t):
        P = Pose()
        base(P, t, 1)
        s = S_[0]
        hit = gb.curve(t, [(0, 0), (.15, 1), (.40, .5), (.70, .12), (1, 0)])
        wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
        P.add('torso', rot=(2 * wob, -4 * hit, 2 * wob))   # recoil by leaning the torso, the feet stay put
        P.add('head', rot=(0, -12 * hit, 8 * wob))
        P.add('jaw', rot=(0, 8 * hit, 0))
        legs_set(P, f=6 * hit)
        P.add('tail', rot=(0, 8 * hit, 16 * hit * math.cos(t * 6)))
        eyes(P, .9 * hit)
        fin(r, P)
        r.flash(.9 if t < .12 else (.45 if t < .28 else 0.0))
    return pose_hurt


def make_walk(st):
    def pose_walk(r, t):
        """Toad crawl: diagonal pairs (right fore + left hind), a foot lifts only while it swings forward; body sways, head counters."""
        P = Pose()
        base(P, t, 1)
        s = S_[0]
        w = 2 * math.pi * t
        lift = .035 * s
        for nm, sg in SG.items():
            for pre, ph_, amp in (('legf_', 0.0, 16), ('legh_', math.pi, 14)):
                a = w + ph_ + (0 if sg > 0 else math.pi)
                lf = max(0.0, math.cos(a))
                P.add(pre + nm, d=(0, 0, lift * lf), rot=(0, -amp * math.sin(a), 0))
        P.add('root', d=(0, 0, .008 * s * (1 - math.cos(2 * w)) / 2), rot=(-2 * math.sin(w), 1.0 * math.cos(2 * w), 3 * math.sin(w)))
        P.add('torso', rot=(1.5 * math.sin(w), 0, 3 * math.sin(w + .6)))
        P.add('head', rot=(0, -2 * math.cos(2 * w), -4 * math.sin(w)))
        P.add('tail', rot=(0, 2 * math.cos(2 * w), 14 * math.sin(w + .9)))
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


def _scene(st, a, table):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K._mats.clear()
    return build(st)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', type=int, default=0)
    ap.add_argument('--out', default='docs/renders/monsters/frog_anim/tmp')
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
    table = anims(st)
    if a.seams:
        S_[0] = fr.CFG[st]['s']
        la.seams(table, _cap, la.vec)
        return
    if a.ground or a.attach or a.slide:
        rig = _scene(st, a, table)
        if a.ground:
            bad = mrg.ground_report(rig, table)
            print('BELOW GROUND', len(bad), bad[:20])
        if a.attach:
            la.attach(rig, table, ('legf_p', 'legf_n', 'legh_p', 'legh_n', 'head', 'tail'))
        if a.slide:
            la.slide(rig, table, ('legf_p', 'legf_n', 'legh_p', 'legh_n'))
        return
    if a.fire:
        rig = _scene(st, a, table)
        gb.FW, gb.FH = 560, 448
        gb.engine(1)
        AN = la.auto(rig, line=('body',), carriers=('torso',), tail='tail' if 'tail' in rig.piv and st == 0 else None, head='head',
                     lo=.12, hi=.88)
        la.export(rig, table, AN, a.fire, cfg['map_k'])
        return
    if a.still:
        gb.FW, gb.FH = int(560 * a.scale), int(448 * a.scale)
        gb.ANIMS = {k: v for k, v in table.items() if not k.startswith('walk')}
        rig = _scene(st, a, table)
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
    mrg.bake(lambda: build(st), table, a.out, a.views, a.samples, a.scale, cfg['map_k'], 'frog', st, cfg['shadow'],
             [x for x in a.only.split(',') if x] or None, map_anims=('walk', 'walk_in', 'walk_out', 'calm'), headings=a.headings.split(','))


if __name__ == '__main__':
    main()
