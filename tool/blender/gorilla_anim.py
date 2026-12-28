"""Gorilla line (3 stages, species 'terraking'): rigid-voxel rig on the CLEAN part model of gorilla.py, monster standard
(docs/monster_standard.md): calm loop + one special idle per stage, attack, hurt, knuckle walk, gates, live crystal/stone glow.

    blender --background --python tool/blender/gorilla_anim.py -- --stage 0 --out <ABS dir> [--views front,back,map] [--samples 64]
    ... --gates                    seams + ground + slide + attach (no rendering)
    ... --aura <ABS aura.json>     per-frame anchors of the live element (battle front/back + map headings)
    ... --still x.png --pose idle:0.5 [--view front]      ... --strip <ABS dir> [--view front]

Parts: body (trunk, shoulders, rump, chest; pivot on the hip axis, so rearing up turns about the hind legs), head (+ face, crown),
eye_p/n, arm_p/n (one piece shoulder -> fist; the fists are planted like feet), leg_p/n. Rotations as monster_rig: rot y > 0 tips
the top FORWARD, a hanging limb swings BACK; rot y < 0 swings it forward; rot x on a +y limb > 0 swings it OUT.
Idles (my choice, the user gave none for the gorilla): Stufe 1 = playful youngster (looks left/right, two bounces on its fists),
Stufe 2 = chest beat (rises on the hind legs, both fists drum the chest), Stufe 3 = king's ground pound (rears up, both fists up,
slams them down: dust + the crystals flare live). Attack = wind-up, one-arm smash, follow-through, recovery. Hurt = jerk back.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glimmergnaw_bake as gb  # noqa: E402
import gorilla as go  # noqa: E402
import monster_rig as mrg  # noqa: E402
import phoenix_anim as pa  # noqa: E402
import std_anim as sa  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
from monster_rig import Pose, blink, burst, osc, pulse  # noqa: E402
from std_anim import osc0  # noqa: E402

SG = {'p': 1, 'n': -1}
LEGS = ('arm_p', 'arm_n', 'leg_p', 'leg_n')        # knuckle walker: the fists are planted like the feet
CFG = {0: dict(shadow=(.50, .46, -.02), map_k=1.45), 1: dict(shadow=(.56, .52, -.04), map_k=1.6), 2: dict(shadow=(.62, .58, -.06), map_k=1.75)}
TONE = {0: (1.10, .86), 1: (1.10, .86), 2: (1.10, .86)}   # the rig's emission lift brightens: a little darker + more saturated


def _tone(hexcol, st):
    import colorsys
    c = hexcol.lstrip('#')
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    sat, dk = TONE[st]
    r, g, b = colorsys.hsv_to_rgb(h, min(1.0, s * sat), v * dk)
    return '#%02x%02x%02x' % (int(r * 255), int(g * 255), int(b * 255))


def joints(st):
    """Joint positions from the fitted dimensions (gorilla_params_sN.json), sideways squash YS applied like the builder does."""
    g = lambda n, d: go.prm(st, n, d)
    ys = go.prm(st, 'ys', {0: .90, 1: .96, 2: .76}[st])
    sx, sy, sz = {0: (g('sx', .19), g('sy', .26), g('sz', .54)), 1: (g('sx', .10), g('sy', .38), g('sz', .50)),
                  2: (g('sx', .04), g('sy', .46), g('sz', .60))}[st]
    lx, ly = {0: (g('lx', -.15), g('ly', .25)), 1: (g('lx', -.22), g('ly', .28)), 2: (g('lx', -.28), g('ly', .23))}[st]
    lz = (.28, .26, .24)[st]
    dx, dz = {0: (g('dx', .33), g('dz', .55)), 1: (g('dx', .24), g('dz', .58)), 2: (g('dx', .20), g('dz', .62))}[st]
    dr = {0: g('dr', .27), 1: g('dr', .29), 2: g('dr', .265)}[st]
    return dict(sh=(sx, sy * ys, sz), hip=(lx, ly * ys, lz), neck=(dx - dr * .25, 0, dz + .02), body=(lx, 0, lz),
                eye=(dx + dr, dr * .38, dz + (1.45 * dr) * .56))


def build(st):
    go.CLEAN = True
    tw.DEPTH = 8
    tw.SMOOTH_MATS = True
    b = go.new_builder(st)
    for k, m in list(b.M.items()):                                   # tone the palette for the rig's lighting
        if k in ('dark', 'white', 'eyewhite'):
            continue
        nd = m.node_tree.nodes.get('Principled BSDF')
        if nd is None:
            continue
        c = nd.inputs['Base Color'].default_value
        hx = '#%02x%02x%02x' % tuple(int(max(0, min(1, v)) ** (1 / 2.2) * 255) for v in c[:3])
        t = _tone(hx, st)
        nd.inputs['Base Color'].default_value = tuple(((int(t[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)) + (1,)
    go.STAGES[st](b)
    bpy.context.view_layer.update()
    groups = {}
    for o in b.objs:
        groups.setdefault(o.get('grp', 'body'), []).append(o)
    j = joints(st)
    parts = {'body': ('root', j['body']), 'head': ('body', j['neck'])}
    for s, sg in SG.items():
        ex, ey, ez = j['eye']
        parts['eye_' + s] = ('head', (ex, sg * ey, ez))
        parts['arm_' + s] = ('body', (j['sh'][0], sg * j['sh'][1], j['sh'][2]))
        parts['leg_' + s] = ('root', (j['hip'][0], sg * j['hip'][1], j['hip'][2]))
    missing = [g for g in groups if g not in parts]
    if missing:
        raise RuntimeError('groups without a rig part (would vanish): %s' % missing)
    rig = mrg.Rig(parts, groups)
    rig.reset()
    rig.floor = mrg.lowest_z(rig)
    return rig


def fin(r, P, pin=True):
    sa.fin(r, P, LEGS, pin)


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def arms(P, deg, out=0.0, side=None):
    """Swing the arms forward by deg (negative rot y on a hanging limb), roll out by out; side = 'p'/'n' for one arm only."""
    for s, sg in SG.items():
        if side and s != side:
            continue
        P.add('arm_' + s, rot=(sg * out, -deg, 0))


# ── calm ──────────────────────────────────────────────────────────────────────────────────────────────
def base(P, t, k=2):
    """Never still, never inflating: weight shifts from fist to fist, the head drifts and looks, the shoulders roll a little."""
    a = 1.0 if k >= 2 else .5
    P.add('body', rot=(1.0 * a * osc(t, 1), .6 * a * osc(t, 2), .8 * a * osc0(t, 1, .25)))
    P.add('head', rot=(.8 * a * osc(t, 1), 1.6 * a * osc(t, 2), 4.0 * a * osc(t, 1) + 1.2 * a * osc(t, 3)))
    for s, sg in SG.items():
        P.add('arm_' + s, rot=(sg * .8 * a * osc0(t, 2, .2 if sg > 0 else .7), 0, 0))


def calm(r, t):
    P = Pose()
    base(P, t, 2)
    eyes(P, blink(t, .62, .05))
    fin(r, P)


# ── idles (one per stage) ─────────────────────────────────────────────────────────────────────────────
def idle_s0(r, t):
    """Stufe 1, the youngster: looks left, then right, blinks, then two playful bounces on its fists (body bobs, head nods)."""
    P = Pose()
    base(P, t, 3)
    look = gb.curve(t, [(0, 0), (.06, 0), (.16, 1), (.28, 1), (.38, -1), (.50, -1), (.58, 0), (1, 0)])
    b1 = pulse(t, .62, .67, .69, .75)
    b2 = pulse(t, .78, .83, .85, .92)
    bob = b1 + b2
    P.add('head', rot=(-4 * look, -3 * abs(look) + 8 * bob, 30 * look))
    P.add('body', d=(0, 0, .035 * bob), rot=(0, -5 * bob, 5 * look))
    arms(P, -4 * bob, 6 * bob)
    eyes(P, blink(t, .30) + .5 * bob)
    fin(r, P)


def idle_s1(r, t):
    """Stufe 2, the armoured gorilla: rises on its hind legs (body turns back about the hips), both fists drum the chest four times
    in turn, head thrown back, then it drops onto its fists again."""
    P = Pose()
    base(P, t, 3)
    up = pulse(t, .08, .24, .74, .90)
    P.add('body', rot=(0, -20 * up, 0))
    beat_p = sum(pulse(t, a, a + .03, a + .04, a + .08) for a in (.30, .44))
    beat_n = sum(pulse(t, a, a + .03, a + .04, a + .08) for a in (.37, .51))
    P.add('arm_p', rot=(-4 * up, -(30 * up + 12 * beat_p), 0))
    P.add('arm_n', rot=(4 * up, -(30 * up + 12 * beat_n), 0))
    P.add('head', rot=(0, -10 * up + 3 * (beat_p + beat_n), 6 * math.sin(2 * math.pi * 3 * t) * up))
    eyes(P, .3 * up + blink(t, .86))
    fin(r, P)


def idle_s2(r, t):
    """Stufe 3, the crowned king: rears up, both fists rise, a pause at the top, then it slams both fists down onto the ground
    (the crystals flare live), a short shake through the body, and settles."""
    P = Pose()
    base(P, t, 3)
    rear = gb.curve(t, [(0, 0), (.10, 0), (.34, 1), (.44, 1), (.52, -.15), (.60, 0), (1, 0)])
    lift = gb.curve(t, [(0, 0), (.12, 0), (.34, 1), (.44, 1), (.52, -.2), (.62, 0), (1, 0)])
    shake = burst(t, .52, 6, 5.0) * pulse(t, .50, .52, .70, .82)
    P.add('body', rot=(2 * shake, -18 * rear, 0))
    arms(P, 34 * lift, 10 * max(0.0, lift))
    P.add('head', rot=(0, -12 * max(0.0, rear) + 6 * shake, 3 * shake))
    eyes(P, .6 * max(0.0, rear) + blink(t, .88))
    fin(r, P)


# ── combat ────────────────────────────────────────────────────────────────────────────────────────────
def make_attack(st):
    amp = (.85, 1.0, 1.15)[st]

    def attack(r, t):
        """Anticipation (leans back, right fist cocked back and up), strike (body lunges forward, the fist smashes forward-down),
        follow-through (head and other arm follow), recovery."""
        P = Pose()
        base(P, t, 1)
        ant = pulse(t, .04, .30, .34, .42)
        hit = pulse(t, .36, .46, .54, .72)
        foll = pulse(t, .46, .56, .62, .86)
        P.add('body', rot=(3 * hit * amp, (-10 * ant + 12 * hit + 3 * foll) * amp, -5 * ant + 6 * hit))
        P.add('arm_p', rot=(6 * ant, (24 * ant - 34 * hit) * amp, 0))
        P.add('arm_n', rot=(-3 * ant, (-6 * ant + 8 * foll) * amp, 0))
        P.add('head', rot=(0, (-8 * ant + 10 * hit) * amp, -6 * ant + 8 * hit))
        eyes(P, .5 * hit)
        fin(r, P)
    return attack


def make_hurt(st):
    def hurt(r, t):
        P = Pose()
        base(P, t, 1)
        hit = gb.curve(t, [(0, 0), (.15, 1), (.40, .5), (.70, .12), (1, 0)])
        wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
        P.add('body', rot=(3 * wob, -10 * hit, 4 * wob))
        P.add('head', rot=(0, -14 * hit, 8 * wob))
        arms(P, -6 * hit, 8 * hit)
        eyes(P, .9 * hit)
        fin(r, P)
        r.flash(.9 if t < .12 else (.45 if t < .28 else 0.0))
    return hurt


# ── walk (map): knuckle walk, diagonal gait ───────────────────────────────────────────────────────────
def make_walk(st):
    A = (20, 18, 16)[st]

    def walk(r, t):
        P = Pose()
        base(P, t, 1)
        s_ = 2 * math.pi * t
        for nm, sg in SG.items():
            ph_a = 0.0 if nm == 'p' else math.pi
            ph_l = ph_a + math.pi                                         # diagonal: right fist with left foot
            for part, ph_ in (('arm_' + nm, ph_a), ('leg_' + nm, ph_l)):
                ang = A * math.sin(s_ + ph_)                              # > 0 = limb behind
                lift = max(0.0, -math.cos(s_ + ph_))                      # limb swinging forward is lifted
                P.add(part, d=(0, 0, .035 * lift), rot=(0, ang, 0))
        P.add('body', d=(0, 0, .010 * (1 - math.cos(2 * s_)) / 2), rot=(2.5 * math.sin(s_), 1.2 * math.cos(2 * s_), 3 * math.sin(s_)))
        P.add('head', rot=(-2 * math.sin(s_), -2 * math.cos(2 * s_), -4 * math.sin(s_)))
        fin(r, P, pin=False)
    return walk


def anims(st):
    idle = (idle_s0, idle_s1, idle_s2)[st]
    return sa.table(calm, idle, make_attack(st), make_hurt(st), make_walk(st), LEGS)


def anchors(st):
    """Live crystal / stone glow: shoulder stones (crystals on Stufe 3), the head stone / crown, the spine, the fists."""
    return [('crys_p', 'arm_p', sa.extreme('arm_p', (0, .35, 1), .05)), ('crys_n', 'arm_n', sa.extreme('arm_n', (0, -.35, 1), .05)),
            ('crown', 'head', sa.extreme('head', (0, 0, 1), .04)), ('back', 'body', sa.extreme('body', (-.45, 0, 1), .05)),
            ('hand_p', 'arm_p', sa.extreme('arm_p', (.3, 0, -1), .03)), ('hand_n', 'arm_n', sa.extreme('arm_n', (.3, 0, -1), .03)),
            ('head', 'head', sa.centre('head'))]


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    st = int(argv[argv.index('--stage') + 1]) if '--stage' in argv else 0
    roots = ['head', 'arm_p', 'arm_n', 'leg_p', 'leg_n']
    sa.main('gorilla', st, lambda: build(st), anims(st), CFG[st], LEGS, roots, anchors(st), body='body')


if __name__ == '__main__':
    main()
