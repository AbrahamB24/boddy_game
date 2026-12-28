"""Grove owl line (plant starter; model = tool/blender/owlgriffin.py, the latest owlplant build): rigid-voxel rig + calm / ONE special
idle per stage / attack / hurt / map walk (otter_anim.py pattern, docs/monster_standard.md). Stage numbers = code s0-s2 (user: 1-3).

    blender --background --python tool/blender/owlplant_anim.py -- --stage 0 --out <abs dir> --views front,back,map --samples 64
    ... --seams | --ground | --attach | --slide        gates (no rendering)
    ... --still OUT.png --pose idle:0.4,attack:0.4 [--view front|back]
    ... --fire OUT.json                                 live-element anchors (fire.json format), no rendering

Rules: NO inflating/breathing, always slightly moving (calm loop); the special idle comes now and then.
    Stufe 1 (chick, two legs) : owl head turn - looks far over one shoulder, a curious head tilt, back, flutters the stub wings
    Stufe 2 (owl-griffin)     : ruffles - lifts and shakes both wings twice, the tail fan flicks, a head bob
    Stufe 3 (antlered adult)  : spreads the wide wings slowly (shoulders up, sweep forward), raises the head, holds, folds them again
Combat: draw back + wings up (anticipation) -> lunge with the talons/beak forward, wings beat (strike) -> follow-through -> settle.
Walk: chick = alternating little steps with a waddle; owl-griffin / adult = diagonal four-leg gait, wings folded, head steady.
Rotations as in monster_rig: rot y > 0 tips the top FORWARD; on a wing: rot x = sg * a raises the outer edge, rot z = sg * a sweeps back.
Live element (fire_overlay.dart style): glowing pollen / fireflies rising from the fern back, more at the lotus/antler crown.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glimmergnaw_bake as gb  # noqa: E402
import live_anchors as la  # noqa: E402
import monster_rig as mrg  # noqa: E402
import owlgriffin as og  # noqa: E402
import owlplant as op  # noqa: E402
import phoenix_anim as pa  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
from monster_rig import Pose, blink, burst, osc, pulse, ramp  # noqa: E402

SG = {'p': 1, 'n': -1}
FLOOR = [0.0]
CFG = {
    0: dict(shadow=(.40, .32, -.04), map_k=1.15, idle_frames=40, A=.85),
    1: dict(shadow=(.50, .36, -.06), map_k=1.45, idle_frames=40, A=1.0),
    2: dict(shadow=(.70, .44, -.08), map_k=2.0, idle_frames=40, A=1.2),
}
# pivots in model units (from owlgriffin.stage0 / stage1_young / stage2); eyes are measured from the built geometry
J = {
    0: dict(tor=(-.07, 0, .38), head=(.06, 0, .60), lf=(-.04, .13, .26), wing=(-.04, .28, .58), tail=(-.38, 0, .32)),
    1: dict(tor=(-.04, 0, .49), head=(.14, 0, .74), lf=(-.01, .15, .43), lh=(-.30, .15, .47), wing=(-.04, .29, .72), tail=(-.32, 0, .48)),
    2: dict(tor=(-.02, 0, .83), head=(.42, 0, 1.02), lf=(.32, .29, .66), lh=(-.40, .32, .66), wing=(-.02, .33, .86), tail=(-.58, 0, .78)),
}
FEET = ('legf_p', 'legf_n', 'legh_p', 'legh_n')


def _ctr(objs):
    bpy.context.view_layer.update()
    vs = [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]
    return sum(vs, Vector()) / max(1, len(vs))


def build(st):
    pal = og.pal_for(st)
    for k_ in list(pal):
        if k_ in ('dark', 'white', 'eyewhite'):
            continue
        c_ = pal[k_].lstrip('#')
        pal[k_] = '#%02x%02x%02x' % tuple(int(int(c_[i:i + 2], 16) * .88) for i in (0, 2, 4))
    b = la.tag_all(pa.G(pal, 1.0))
    tw.DEPTH = 8
    op.REC = False                                       # ferns as voxels (the live layer adds pollen, not leaves)
    op.NAT.clear()
    og.STAGES[st](b)
    bpy.context.view_layer.update()
    dz = min((o.matrix_world @ v.co).z for o in b.objs if o.type == 'MESH' for v in o.data.vertices)
    for o in b.objs:
        o.location.z -= dz
    bpy.context.view_layer.update()
    groups = {}
    for o in b.objs:
        groups.setdefault(o.get('grp', 'body'), []).append(o)
    j = {n: (v[0], v[1], v[2] - dz) for n, v in J[st].items()}
    parts = {'torso': ('root', j['tor']), 'body': ('torso', j['tor']), 'head': ('torso', j['head']), 'tail': ('torso', j['tail'])}
    for s_, sg in SG.items():
        if 'eye_' + s_ in groups:
            parts['eye_' + s_] = ('head', tuple(_ctr(groups['eye_' + s_])))
        parts['legf_' + s_] = ('torso', (j['lf'][0], sg * j['lf'][1], j['lf'][2]))
        if 'lh' in j:
            parts['legh_' + s_] = ('torso', (j['lh'][0], sg * j['lh'][1], j['lh'][2]))
        parts['wing_' + s_] = ('torso', (j['wing'][0], sg * j['wing'][1], j['wing'][2]))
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
    return rig


def fin(r, P):
    r.apply(P)
    if hasattr(r, 'vox'):
        la.pin_feet(r, P, FEET)
        d = FLOOR[0] - mrg.lowest_z(r)
        if d > 0.0005:
            r.root.location = r.root.location + Vector((0, 0, d))


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def wings(P, raise_=0.0, sweep=0.0, twist=0.0):
    for s_, sg in SG.items():
        P.add('wing_' + s_, rot=(sg * raise_, twist, sg * sweep))


def base(P, t, k=2):
    """Never still, never inflating: soft integer-frequency sines (zero at t=0 and t=1) - weight shift, the owl head drifts and tilts,
    wings settle, the tail fan sways. k=2 full (calm/idle), k=1 half (under attack/hurt/walk)."""
    a = 1.0 if k >= 2 else .5
    P.add('torso', rot=(.6 * a * osc(t, 1), .5 * a * osc(t, 2), .8 * a * osc(t, 1)))
    P.add('head', rot=(2.0 * a * osc(t, 2), 1.5 * a * osc(t, 3), 5.0 * a * osc(t, 1)))
    P.add('wing_p', rot=(1.2 * a * osc(t, 2), 0, 0))
    P.add('wing_n', rot=(-1.2 * a * osc(t, 3), 0, 0))
    P.add('tail', rot=(0, 1.5 * a * osc(t, 2), 4.0 * a * osc(t, 1)))


def calm(r, t):
    P = Pose()
    base(P, t, 2)
    eyes(P, blink(t, .58))
    fin(r, P)


def idle_s0(r, t):
    """Chick: turns its head far over the right shoulder (owl!), a curious tilt, back to the front, then flutters the stub wings."""
    P = Pose()
    base(P, t, 2)
    turn = gb.curve(t, [(0, 0), (.08, 0), (.22, 1), (.40, 1), (.52, 0), (1, 0)])
    tilt = pulse(t, .26, .30, .36, .40)
    flut = osc(t, 9) * pulse(t, .60, .64, .80, .86)
    up = pulse(t, .58, .64, .80, .88)
    P.add('head', rot=(18 * tilt, 0, -70 * turn))
    wings(P, raise_=18 * up + 10 * flut, sweep=-6 * up)
    P.add('tail', rot=(0, -8 * up, 6 * flut))
    eyes(P, blink(t, .44) + blink(t, .90 - .08))
    fin(r, P)


def idle_s1(r, t):
    """Owl-griffin: lifts and shakes both wings twice (ruffling), the tail fan flicks, a quick head bob."""
    P = Pose()
    base(P, t, 2)
    r1 = pulse(t, .08, .16, .30, .38)
    r2 = pulse(t, .44, .52, .64, .72)
    shake = osc(t, 10) * (r1 + r2)
    wings(P, raise_=26 * (r1 + r2) + 6 * shake, sweep=-8 * (r1 + r2), twist=3 * shake)
    P.add('torso', rot=(2 * shake, -2 * (r1 + r2), 0))
    P.add('tail', rot=(0, -10 * (r1 + r2), 10 * shake))
    bob = pulse(t, .78, .82, .86, .92)
    P.add('head', rot=(3 * shake, 12 * bob, 0))
    eyes(P, .5 * (r1 + r2) + blink(t, .80))
    fin(r, P)


def idle_s2(r, t):
    """Antlered grove owl: slowly spreads the wide wings (shoulders up, sweep forward), raises the head proudly, holds, folds them."""
    P = Pose()
    base(P, t, 2)
    spread = pulse(t, .08, .32, .62, .86)
    beat = math.sin(math.pi * ramp(t, .36, .58)) * spread
    wings(P, raise_=34 * spread - 10 * beat, sweep=-16 * spread)
    P.add('torso', rot=(0, -4 * spread, 0))
    P.add('head', rot=(0, -10 * spread, 6 * math.sin(2 * math.pi * 2 * t) * spread))
    P.add('tail', rot=(0, -6 * spread, 0))
    eyes(P, blink(t, .05) + .3 * spread)
    fin(r, P)


IDLE = {0: idle_s0, 1: idle_s1, 2: idle_s2}


def make_attack(st):
    A = CFG[st]['A']

    def attack(r, t):
        """Draw back, wings up (anticipation) -> lunge, beak forward, wings beat down (strike) -> follow-through -> settle."""
        P = Pose()
        base(P, t, 1)
        back = gb.curve(t, [(0, 0), (.26, 1), (.32, 1), (.38, 0), (1, 0)])
        lunge = pulse(t, .32, .42, .58, .84)
        beat = pulse(t, .36, .44, .52, .66)
        P.add('root', d=(.025 * A * lunge - .01 * A * back, 0, 0), rot=(0, -6 * back + 12 * lunge, 0))   # lunge = lean over the planted feet, no slide
        P.add('head', rot=(0, -10 * back + (16 if st else 11) * lunge, 0))   # s0: the owlet's big head opens a gap above 11 deg
        wings(P, raise_=30 * back - 18 * beat, sweep=-10 * back + 10 * beat)
        P.add('tail', rot=(0, 10 * back - 6 * lunge, 0))
        if st == 0:
            P.add('legf_n', d=(0, 0, .03 * A * beat), rot=(0, -20 * beat, 0))
        else:
            for s_ in SG:
                P.add('legf_' + s_, d=(0, 0, .04 * A * beat), rot=(0, -22 * beat, 0))
        eyes(P, .3 * back)
        fin(r, P)
    return attack


def make_hurt(st):
    def pose_hurt(r, t):
        P = Pose()
        base(P, t, 1)
        hit = gb.curve(t, [(0, 0), (.15, 1), (.40, .5), (.70, .12), (1, 0)])
        wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
        P.add('root', d=(-.012 * hit, 0, 0), rot=(2 * wob, -6 * hit, 3 * wob))
        P.add('head', rot=(0, -14 * hit, 10 * wob))
        wings(P, raise_=22 * hit + 4 * math.cos(t * 12) * hit, sweep=-4 * hit)
        P.add('tail', rot=(0, 8 * hit, 12 * hit * math.cos(t * 6)))
        eyes(P, .9 * hit)
        fin(r, P)
        r.flash(.9 if t < .12 else (.45 if t < .28 else 0.0))
    return pose_hurt


def make_walk(st):
    def pose_walk(r, t):
        P = Pose()
        base(P, t, 1)
        w = 2 * math.pi * t
        if st == 0:                                       # chick: two little legs, a waddle
            for nm, sg in SG.items():
                a = w + (0 if sg > 0 else math.pi)
                lf = max(0.0, math.cos(a))
                P.add('legf_' + nm, d=(0, 0, .03 * lf), rot=(0, -18 * math.sin(a), 0))
            P.add('root', d=(0, 0, .012 * (1 - math.cos(2 * w)) / 2), rot=(5 * math.sin(w), 1.0 * math.cos(2 * w), 3 * math.sin(w - .4)))
            wings(P, raise_=4 * math.sin(2 * w))
        else:                                             # owl-griffin: diagonal four-leg gait
            lift = .04 * (1.0 if st == 1 else 1.3)
            for nm, sg in SG.items():
                for pre, ph_ in (('legf_', 0.0), ('legh_', math.pi)):
                    a = w + ph_ + (0 if sg > 0 else math.pi)
                    lf = max(0.0, math.cos(a))
                    P.add(pre + nm, d=(0, 0, lift * lf), rot=(0, -18 * math.sin(a), 0))
            P.add('root', d=(0, 0, .010 * (1 - math.cos(2 * w)) / 2), rot=(-1.5 * math.sin(w), 1.0 * math.cos(2 * w), 1.5 * math.sin(w)))
            P.add('torso', rot=(1.2 * math.sin(w), -.8 * math.cos(2 * w), 0))
        P.add('head', rot=(0, -2.5 * math.cos(2 * w), -3 * math.sin(w)))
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
    ap.add_argument('--out', default='docs/renders/monsters/owlplant_anim/tmp')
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
    limbs = ('legf_p', 'legf_n', 'legh_p', 'legh_n', 'wing_p', 'wing_n', 'head', 'tail')
    if a.seams:
        la.seams(table, _cap, la.vec)
        return
    if a.ground or a.attach or a.slide:
        rig = _scene(st)
        if a.ground:
            bad = mrg.ground_report(rig, table)
            print('BELOW GROUND', len(bad), bad[:20])
        if a.attach:
            la.attach(rig, table, [p for p in limbs if p in rig.piv])
        if a.slide:
            la.slide(rig, table, [p for p in FEET if p in rig.piv])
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
    mrg.bake(lambda: build(st), table, a.out, a.views, a.samples, a.scale, cfg['map_k'], 'owlplant', st, cfg['shadow'],
             [x for x in a.only.split(',') if x] or None, map_anims=('walk', 'walk_in', 'walk_out', 'calm'), headings=a.headings.split(','))


if __name__ == '__main__':
    main()
