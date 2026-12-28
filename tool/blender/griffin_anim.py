"""Griffin line (3 stages): jointed rig + ONE idle per stage, attack, hurt, walk (owl_anim.py pattern).

    blender --background --python tool/blender/griffin_anim.py -- --stage 0 --out docs/renders/monsters/griffin_anim/s0 \
        [--views front,map] [--headings se,ne] [--only idle,attack] [--samples 32] [--scale 1.0]
    ... --seams      every clip starts/ends in the rest pose (walk has in/out clips)
    ... --ground     nothing ever goes below the floor, in any frame
    ... --still x.png --pose idle:0.4 [--view front]

My choices (user gave no idle wishes for the griffin): s0 idle = looks around and pecks the ground; s1 idle = ruffles, quick wing
flutter; s2 idle = rears up and spreads the wings with ONE beat. Combat: wings open, 2-3 pecks / lunge, hurt = puff + jerk back.
Rotations as in owl_anim: rot y > 0 tips the top FORWARD; rot x on a wing: + raises outward-pointing feathers (sg * a).
Parts: torso/body/head/tail, eye_p/n, wing_p/n (+wing_out_), legf_p/n (front), legh_p/n (hind).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glimmergnaw_bake as gb  # noqa: E402
import griffin as gr  # noqa: E402
import monster_rig as mrg  # noqa: E402
import phoenix_anim as pa  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
from monster_rig import Pose, blink, breath, burst, osc, pulse, ramp  # noqa: E402
import std_anim as sa  # noqa: E402
from std_anim import osc0  # noqa: E402

SG = {'p': 1, 'n': -1}
FLOOR = [0.0]
DARKEN, SAT = .66, 1.35
STAGE_TONE = {0: (1.15, .70), 1: (1.15, .70), 2: (1.1, .68)}
WING_OUT = {0: 18, 1: 22, 2: 24}                   # how far the wings raise when "spread" (deg)
CFG = {
    0: dict(shadow=(.46, .38, -.02), map_k=1.25, idle_frames=40),
    1: dict(shadow=(.50, .38, -.02), map_k=1.35, idle_frames=36),
    2: dict(shadow=(.62, .42, -.10), map_k=1.60, idle_frames=36),
}
J = {   # joints for the 2026-11-14 model (griffin.py stage0..2: head centre, shoulder = first wing root, leg tops, tail base)
    0: dict(neck=(.12, 0, .56), sh=(-.02, .20, .56), lf=(.04, .15, .30), lh=(-.34, .15, .34), tail=(-.40, 0, .44), eye=(.348, .146, .765), tor=(0, 0, .30)),
    1: dict(neck=(.25, 0, .74), sh=(-.04, .27, .66), lf=(.06, .16, .30), lh=(-.52, .16, .38), tail=(-.64, 0, .62), eye=(.51, .162, .975), tor=(0, 0, .40)),
    2: dict(neck=(.40, 0, .98), sh=(.04, .36, .95), lf=(.32, .19, .45), lh=(-.50, .20, .50), tail=(-.62, 0, .74), eye=(.70, .162, 1.256), tor=(0, 0, .45)),
}


def _dark(hexcol):
    import colorsys
    c = hexcol.lstrip('#')
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    sat, dk_ = STAGE_TONE.get(_dark.stage, (SAT, DARKEN))
    r, g, b = colorsys.hsv_to_rgb(h, min(1.0, s * sat), v * dk_)
    return '#%02x%02x%02x' % (int(r * 255), int(g * 255), int(b * 255))


def build(st):
    _dark.stage = st
    pal = {k: (v if k in ('dark', 'white', 'eyewhite') else _dark(v)) for k, v in gr.pal_for(st).items()}
    b = pa.G(pal, 1.0)
    tw.DEPTH = 8
    gr.STAGES[st](b)
    groups = {}
    for o in b.objs:
        groups.setdefault(o['grp'], []).append(o)
    j = J[st]
    ex, ey, ez = j['eye']
    parts = {'torso': ('root', j['tor']), 'body': ('torso', j['tor']), 'head': ('torso', j['neck']), 'tail': ('torso', j['tail'])}
    for s, sg in SG.items():
        parts['eye_' + s] = ('head', (ex, sg * ey, ez))
        parts['wing_' + s] = ('torso', (j['sh'][0], sg * j['sh'][1], j['sh'][2]))
        if st > 0:
            parts['wing_out_' + s] = ('wing_' + s, (j['sh'][0], sg * j['sh'][1], j['sh'][2]))
        parts['legf_' + s] = ('torso', (j['lf'][0], sg * j['lf'][1], j['lf'][2]))
        parts['legh_' + s] = ('torso', (j['lh'][0], sg * j['lh'][1], j['lh'][2]))
    rig = mrg.Rig(parts, groups)
    rig.reset()
    FLOOR[0] = mrg.lowest_z(rig)
    rig.floor = FLOOR[0]
    return rig


LEGS = ('legf_p', 'legf_n', 'legh_p', 'legh_n')


def fin(r, P, pin=True):
    sa.fin(r, P, LEGS, pin)


def base(P, t, k=2):
    """Never still, never inflating (user 2026-12-09): small zero-phase whole-cycle sines. Head drift + nod, weight shift, wings
    settle, the lion tail swings with a lagging second wave. k < 2 = half amplitude."""
    a = 1.0 if k >= 2 else .5
    P.add('head', rot=(1.2 * a * osc(t, 1), 1.5 * a * osc(t, 2), 3.5 * a * osc(t, 1)))
    P.add('torso', rot=(.7 * a * osc(t, 1), .4 * a * osc(t, 2), .5 * a * osc0(t, 1, .25)))
    for s, sg in SG.items():
        P.add('wing_' + s, rot=(sg * 1.5 * a * osc0(t, 2, .15), .8 * a * osc(t, 1), 0))
    P.add('tail', rot=(0, 1.0 * a * (1 - math.cos(2 * math.pi * 2 * t)), 7.0 * a * osc(t, 1) + 2.5 * a * osc(t, 3)))   # pitch only UP: the tail tip lies on the floor, never pushes the body up


def calm(r, t):
    P = Pose()
    base(P, t, 2)
    eyes(P, blink(t, .62, .05))
    fin(r, P)


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def wings(P, st, out, flap=0.0):
    """Raise both wings by `out` (0..1 of this stage's spread); `flap` adds degrees on top (+ = up)."""
    for s, sg in SG.items():
        P.add('wing_' + s, rot=(sg * (WING_OUT[st] * out + flap), 0, 0))


def scratch(t, t0=.04, t1=.36, reps=3):
    """Chick scratches the ground with its right foot: reach forward (lifted), then rake back with the foot on the ground.
    Returns (leg pitch deg, lift, envelope); everything is 0 outside [t0, t1] so the clip stays on the rest pose."""
    if not (t0 < t < t1):
        return 0.0, 0.0, 0.0
    x = (t - t0) / (t1 - t0)
    env = min(1.0, x * 6, (1 - x) * 6)
    u = (x * reps) % 1.0
    if u < .45:
        k = u / .45
        rot, lift = 14 - 56 * gb.smooth(k), math.sin(math.pi * k)
    else:
        k = (u - .45) / .55
        rot, lift = -42 + 56 * k, 0.0
    return rot * env, lift * env, env


def idle_s0(r, t):
    """Chick: first scratches the ground with a foot (user 2026-11-16), then looks left and right, blinks, pecks twice."""
    P = Pose()
    base(P, t, 2)
    sr, sl, se = scratch(t)
    P.add('legf_p', d=(0, 0, .07 * sl), rot=(0, sr, 0))
    yaw = gb.curve(t, [(0, 0), (.38, 0), (.46, 1), (.54, 1), (.62, -1), (.70, -1), (.76, 0), (1, 0)])
    peck = max(pulse(t, .80, .83, .85, .88), pulse(t, .89, .92, .94, .97))
    P.add('head', rot=(0, 2 * abs(yaw) + 26 * peck + 16 * se, 34 * yaw))
    P.add('torso', rot=(0, 9 * peck + 12 * se, 5 * yaw))      # the body bows more, the neck joint less (stays attached)
    P.add('tail', rot=(0, -6 * peck, 6 * yaw))
    wings(P, 0, 0, flap=4 * peck + 3 * se)
    eyes(P, blink(t, .40) + blink(t, .78))
    fin(r, P)


def idle_s1(r, t):
    """Juvenile: ruffles up, quick wing flutter, shakes the head."""
    P = Pose()
    base(P, t, 2)
    fl = pulse(t, .22, .30, .64, .72)
    flut = fl * (.5 + .5 * math.sin(2 * math.pi * 5 * (t - .22)))
    puff = pulse(t, .20, .34, .60, .74)
    P.add('torso', rot=(0, -3 * puff, 0))                     # ruffles up: chest lifts (no inflating, user 2026-12-09)
    wings(P, 1, .8 * fl, flap=46 * flut - 8 * fl)
    P.add('root', d=(0, 0, .035 * fl * max(0.0, math.sin(2 * math.pi * 5 * (t - .22)))))   # two or three little hops with the beats
    P.add('head', rot=(0, 0, 12 * burst(t, .74, 3.0, 4.0) * (1 - ramp(t, .88, 1.0))))
    P.add('torso', rot=(0, 0, 1.5 * burst(t, .74, 3.0, 4.0) * (1 - ramp(t, .88, 1.0)) + 3 * fl * math.sin(2 * math.pi * 6 * t)))
    P.add('tail', rot=(0, 3 * fl, 8 * fl * math.sin(2 * math.pi * 6 * t)))
    eyes(P, blink(t, .08) + blink(t, .84))
    fin(r, P)


def idle_s2(r, t):
    """Griffin: rears up on the hind legs, wings spread, ONE beat, settles down."""
    P = Pose()
    base(P, t, 2)
    up = pulse(t, .12, .36, .70, .90)
    beat = math.sin(math.pi * ramp(t, .42, .62))
    deg = -26 * up                                   # rear up about the planted HIND feet (they never slide)
    a_ = math.radians(deg)
    px = J[2]['lh'][0] - .01
    P.add('root', d=(px - px * math.cos(a_), 0, px * math.sin(a_)), rot=(0, deg, 0))
    P.add('head', rot=(0, 6 * up - 3 * beat, 0))
    for s, sg in SG.items():
        P.add('legf_' + s, rot=(0, 34 * up, 0))   # fold back under the chest instead of reaching forward
        P.add('legh_' + s, rot=(0, 8 * up, 0))
    wings(P, 2, 1.5 * up, flap=-55 * beat + 14 * up)
    P.add('tail', rot=(0, 10 * up, 0))
    eyes(P, blink(t, .08) + .25 * up * (1 - up))
    fin(r, P)


def make_attack(st):
    npeck = (2, 3, 3)[st]
    A = (.9, 1.0, 1.15)[st]

    def attack(r, t):
        P = Pose()
        base(P, t, 1)
        open_ = pulse(t, .02, .26, .80, .98)
        wind = gb.curve(t, [(0, 0), (.24, 1), (.30, 1), (.36, 0), (1, 0)])
        peck = 0.0
        width = .50 / npeck
        for i in range(npeck):
            a = .30 + i * width
            peck = max(peck, pulse(t, a, a + .035, a + .06, a + .12))
        lunge = pulse(t, .30, .40, .70, .86)
        P.add('root', d=(.012 * A * lunge, 0, 0), rot=(0, -3 * wind + 4 * lunge, 0))   # small: the feet stay planted
        P.add('torso', rot=(0, -6 * wind + 9 * peck, 0))
        P.add('head', d=(.012 * peck, 0, 0), rot=(0, -12 * wind + (28, 34, 36)[st] * peck, 0))
        wings(P, st, open_, flap=-3 * peck)
        for s, sg in SG.items():
            P.add('legf_' + s, rot=(0, -4 * wind + (-22 if s == 'p' else 0) * peck, 0))   # the striking paw swings up and forward (no offset: stays on the shoulder)
            P.add('legh_' + s, rot=(0, 3 * wind, 0))
        P.add('tail', rot=(0, 8 * wind + 12 * peck, 0))
        eyes(P, .35 * peck)
        fin(r, P)
    return attack


def make_hurt(st):
    def pose_hurt(r, t):
        P = Pose()
        base(P, t, 1)
        hit = gb.curve(t, [(0, 0), (.15, 1), (.40, .5), (.70, .12), (1, 0)])
        wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
        P.add('root', rot=(3 * wob, -8 * hit, 4 * wob))
        P.add('torso', rot=(0, -6 * hit, 0))
        P.add('head', rot=(0, -14 * hit, 8 * wob))
        wings(P, st, .6 * hit, flap=3 * math.cos(t * 9) * hit)
        for s, sg in SG.items():
            P.add('legf_' + s, rot=(0, (10 if s == 'p' else -6) * hit, 0))
        P.add('tail', rot=(0, 12 * hit, 18 * hit * math.cos(t * 6)))
        eyes(P, .9 * hit)
        fin(r, P)
        r.flash(.9 if t < .12 else (.45 if t < .28 else 0.0))
    return pose_hurt


def make_walk(st):
    big = st == 2

    def pose_walk(r, t):
        """Diagonal gait: front-right + hind-left together, then the other pair; body bob, head counter-motion, wings slightly raised."""
        P = Pose()
        base(P, t, 1)
        s = 2 * math.pi * t
        amp = 28 if big else 24
        for nm, sg in (('p', 1), ('n', -1)):
            for pre, ph_ in (('legf_', 0.0), ('legh_', math.pi)):
                a = s + ph_ + (0 if sg > 0 else math.pi)
                lf = max(0.0, math.cos(a))
                P.add(pre + nm, d=(0, 0, (.05 if big else .035) * lf), rot=(0, -amp * math.sin(a), 0))
        wings(P, st, .15 if big else 0.0, flap=2 * math.sin(2 * s) + 1.0)
        P.add('root', d=(0, 0, .014 * (1 - math.cos(2 * s)) / 2), rot=(-3 * math.sin(s), 1 + 1.5 * math.cos(2 * s), 3 * math.sin(s)))
        P.add('torso', d=(.008 * math.sin(s - 1.4), 0, 0), rot=(1.5 * math.sin(s), -1.2 * math.cos(2 * s), 0))
        P.add('head', d=(.02 * math.sin(s - 1.0), 0, 0), rot=(0, -3 * math.cos(2 * s), -4 * math.sin(s)))
        P.add('tail', rot=(0, 3 * math.cos(2 * s), 10 * math.sin(s + .6)))
        fin(r, P, pin=False)
    return pose_walk


def anims(st):
    idle = (idle_s0, idle_s1, idle_s2)[st]
    return sa.table(calm, idle, make_attack(st), make_hurt(st), make_walk(st), LEGS)


def anchors(st):
    """Live stone dust (cragmole = stone): wing tips and wing edges shed glittering sand, the paws stir dust, the chest glints."""
    wo = 'wing_out_%s' if st > 0 else 'wing_%s'
    return [('wing_p', wo % 'p', sa.extreme(wo % 'p', (-.3, .6, .5))), ('wing_n', wo % 'n', sa.extreme(wo % 'n', (-.3, -.6, .5))),
            ('wingm_p', 'wing_p', sa.centre('wing_p')), ('wingm_n', 'wing_n', sa.centre('wing_n')),
            ('foot_fp', 'legf_p', sa.extreme('legf_p', (0, 0, -1))), ('foot_fn', 'legf_n', sa.extreme('legf_n', (0, 0, -1))),
            ('foot_hp', 'legh_p', sa.extreme('legh_p', (0, 0, -1))), ('foot_hn', 'legh_n', sa.extreme('legh_n', (0, 0, -1))),
            ('chest', 'body', sa.extreme('body', (1, 0, .3))), ('head', 'head', sa.centre('head')), ('tail', 'tail', sa.extreme('tail', (-1, 0, 0)))]


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    st = int(argv[argv.index('--stage') + 1]) if '--stage' in argv else 0
    roots = ['head', 'tail'] + ['%s_%s' % (k, s) for k in ('wing', 'legf', 'legh') for s in SG]
    chain = tuple(('wing_out_' + s, 'wing_' + s) for s in SG) if st > 0 else ()
    sa.main('griffin', st, lambda: build(st), anims(st), CFG[st], LEGS, roots, anchors(st), chain=chain)


if __name__ == '__main__':
    main()
