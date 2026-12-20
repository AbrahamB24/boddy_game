"""Lantern golem line (lantern.py): rigid-voxel rig + clips calm / idle (one per stage) / attack / hurt / walk, gates, lamp anchors, bake.

    blender --background --python tool/blender/lantern_anim.py -- --stage 0 --out <ABS>/docs/renders/monsters/lantern_anim/s0 \
        [--views front,back,map] [--only calm,idle] [--samples 32] [--scale 1.0]
    ... --seams | --ground | --attach | --clear | --slide     gates (no rendering)
    ... --strip <ABS dir> [--view front] [--samples 8] [--scale .5]   8 frames of every clip as PNG (contact sheet)
    ... --lamp <ABS lamp.json>                                  per-frame window anchors (front, back) for the live lamp overlay
    ... --still x.png --pose idle:0.4 [--view front]

The body (box + roof + belt, one mesh), ring, eyes, arms (2 segments), legs front/hind (3 segments), wings, tail (2 segments) are rigid
voxel blocks; colours come from the sheet projection painted per part with the registration saved by a whole-model run
(`lantern.py --paint` writes tool/blender/lantern_reg_sN.json). Body is baked NOLIGHT (window dark): the lamp glow is live in Flutter.
Rotations as in monster_rig: rot y > 0 tips the top FORWARD (a hanging part swings backward), rot x = roll (hanging part on +y: out),
rot z = yaw. Wings: raise(P, deg) lifts both tips, spread(P, deg) opens them (less sweep) - the wing angle per clip.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glimmergnaw_bake as gb  # noqa: E402
import lantern as lt  # noqa: E402
import lantern_paint as lp  # noqa: E402
import monster_rig as mrg  # noqa: E402
import phoenix as ph  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
from monster_rig import Pose, blink, burst, osc, pulse, ramp  # noqa: E402

lp.DARK = .74
FLOOR = [0.0]
CFG = {0: dict(shadow=(.36, .36, -.02), map_k=1.3), 1: dict(shadow=(.42, .42, -.04), map_k=1.5), 2: dict(shadow=(.48, .48, -.05), map_k=1.7)}
SG = {'p': 1, 'n': -1}
FEET = ['legf_p_2', 'legf_n_2', 'legh_p_2', 'legh_n_2']
MERGE = ('frame', 'waist', 'roof', 'head')
STAGE = [0]
os.environ.setdefault('LANTERN_WINTINT', '1')                  # the rig bake tints the lit window amber (lantern_paint.py)
GLOW_EMIT = float(os.environ.get('LANTERN_GLOW', '0.85'))
LIT = os.environ.get('LANTERN_LIT', '1') == '1'     # user 2026-12-14: the whole box glows -> bake the window LIT; Flutter only modulates (breath, flicker, dips)


# ── rig ───────────────────────────────────────────────────────────────────────────────────────────────
def relink_painted(rig):
    """Feed the painted vertex colour into the rig's emission lift and AO multiply (as tiger_anim.relink_painted)."""
    for n_, e_ in list(rig.emit0.items()):
        m_ = bpy.data.materials[n_]
        if n_ not in ('white', 'dark', 'eyewhite') and 'glow' not in n_:
            m_.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .12
            rig.emit0[n_] = (e_[0], .12)
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        vc = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeVertexColor']
        if not vc:
            continue
        bsdf = nt.nodes['Principled BSDF']
        for n in nt.nodes:
            if n.bl_idname == 'ShaderNodeMix':
                nt.links.new(vc[0].outputs['Color'], n.inputs['A'])
        nt.links.new(vc[0].outputs['Color'], bsdf.inputs['Emission Color'])
        es_ = GLOW_EMIT if 'glow' in m.name else .12                 # the lit window really glows (user 2026-12-14: the whole box glows)
        bsdf.inputs['Emission Strength'].default_value = es_
        rig.emit0[m.name] = (rig.emit0[m.name][0], es_)


def build(st, paint=True):
    STAGE[0] = st
    lt.NOLIGHT = not LIT
    c = dict(lt.CFG[st])
    c['st'] = st
    S = c['s']
    pal = lt.pal_for(st)
    b = ph.P(pal, 1.0)
    tw.DEPTH = 8
    lt.JOINTS.clear()
    lt.build(b, st)
    bpy.context.view_layer.update()
    dz = min((o.matrix_world @ v.co).z for o in b.objs if o.type == 'MESH' for v in o.data.vertices)
    for o in b.objs:
        o.location.z -= dz
    bpy.context.view_layer.update()
    orig = tw.voxelise

    def vox_paint(objs):
        grp = objs[0].get('grp') if objs else None
        ob = orig(objs)
        if paint and grp and not str(grp).startswith('eye_') and len(ob.data.polygons):
            lp.paint(ob, st, not LIT, use_saved=True, dz=dz)
        return ob
    tw.voxelise = vox_paint
    groups = {}
    for o in b.objs:
        g = o.get('grp')
        if g is None:
            print('NO GRP', o.name)
            g = 'body'
        groups.setdefault('body' if g in MERGE else g, []).append(o)
    J = {n: (v[0] * S, v[1] * S, v[2] * S - dz) for n, v in lt.JOINTS.items()}
    parts = {'body': ('root', J['body']), 'ring': ('body', J['ring']), 'eye_p': ('body', J['eye_p']), 'eye_n': ('body', J['eye_n']),
             'tail': ('body', J['tail']), 'tail_1': ('tail', J['tail_1'])}
    for s in SG:
        parts['arm_' + s] = ('body', J['arm_' + s])
        parts['arm_%s_low' % s] = ('arm_' + s, J['arm_%s_low' % s])
        for k in ('legf', 'legh'):
            for i in range(3):
                parts['%s_%s_%d' % (k, s, i)] = ('body' if i == 0 else '%s_%s_%d' % (k, s, i - 1), J['%s_%s_%d' % (k, s, i)])
        if c['wing']:
            parts['wing_' + s] = ('body', J['wing_' + s])
            for f_ in lt.FEATHERS:                                   # stage 3: every fan feather is its own part (fold like a fan)
                if f_['side'] == s:
                    parts[f_['name']] = ('wing_' + s, J[f_['name']])
    missing = [g for g in groups if g not in parts]
    if missing:
        raise RuntimeError('groups without a rig part (would vanish): %s' % missing)
    try:
        rig = mrg.Rig(parts, groups)
    finally:
        tw.voxelise = orig
    if paint:
        relink_painted(rig)
    rig.k = 1.0
    rig.dz = dz
    rig.S = S
    rig.vox = [v for v in rig.vox if len(v.data.vertices)]
    rig.reset()
    FLOOR[0] = mrg.lowest_z(rig)
    return rig


# ── feet ──────────────────────────────────────────────────────────────────────────────────────────────
def _feet(r):
    out = {}
    for n in FEET:
        v = next((o for o in r.vox if o.name == 'vox_' + n), None)
        if v is None:
            continue
        mw = v.matrix_world
        pts = [mw @ q.co for q in v.data.vertices]
        zm = min(p.z for p in pts)
        low = [p for p in pts if p.z < zm + .02]
        out[n] = (sum(p.x for p in low) / len(low), sum(p.y for p in low) / len(low), zm)
    return out


def pin_feet(r, P):
    """Planted feet stay planted: after posing, every foot on the ground is swung back to its rest x by pitching its thigh about the hip."""
    if not hasattr(r, '_rest_feet'):
        r.reset()
        bpy.context.view_layer.update()
        r._rest_feet = _feet(r)
        r._leg_len = {n: max(.2, r.world[n[:-1] + '0'].z - r._rest_feet[n][2]) for n in r._rest_feet}
        r.apply(P)
        bpy.context.view_layer.update()
    for _ in range(3):
        bpy.context.view_layer.update()
        now = _feet(r)
        moved = False
        for n, (x0, y0, z0) in r._rest_feet.items():
            x, y, z = now[n]
            w = 1.0 - max(0.0, min(1.0, (z - z0 - .008) / .025))
            dth = -math.degrees((x0 - x) / r._leg_len[n]) * w
            if abs(dth) > .05:
                th = n[:-1] + '0'
                cur = P.rot.get(th, [0, 0, 0])[1]
                dth = max(-16 - cur, min(16 - cur, dth))
                P.add(th, rot=(0, dth, 0))
                moved = True
            dy = math.degrees((y0 - y) / r._leg_len[n]) * w
            if abs(dy) > .05:
                th = n[:-1] + '0'
                cur = P.rot.get(th, [0, 0, 0])[0]
                dy = max(-16 - cur, min(16 - cur, dy))
                P.add(th, rot=(dy, 0, 0))
                moved = True
        if not moved:
            break
        r.apply(P)


def fin(r, P, pin=True):
    _fan(P)
    r.apply(P)
    if hasattr(r, 'vox'):
        if pin:
            pin_feet(r, P)
        d = FLOOR[0] - mrg.lowest_z(r)
        if d > 0.0005:
            r.root.location = r.root.location + Vector((0, 0, d))


# ── pose helpers ──────────────────────────────────────────────────────────────────────────────────────
def osc0(t, f, ph):
    """Phase-shifted whole-cycle sine that is exactly 0 at t = 0 and 1 (every clip starts and ends in the rest pose)."""
    return osc(t, f, ph) - osc(0.0, f, ph)


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def raise_w(P, deg):
    """Lift both wing tips by deg (wing_p on +y: rot x > 0 lifts)."""
    P.add('wing_p', rot=(deg, 0, 0))
    P.add('wing_n', rot=(-deg, 0, 0))


def spread(P, deg):
    """Open the wings: less sweep back, more lateral (the wing angle that solves the side-vs-3/4 conflict per clip)."""
    P.add('wing_p', rot=(0, 0, -deg))
    P.add('wing_n', rot=(0, 0, deg))


def arms(P, deg, low=0.0, out=0.0):
    """Swing both arms forward by deg (hanging part: negative rot y = forward); low = extra forearm; out = roll outward."""
    for s, sg in SG.items():
        P.add('arm_' + s, rot=(sg * out, -deg, 0))
        P.add('arm_%s_low' % s, rot=(sg * out * .5, -low, 0))


FOLD = tuple(float(x) for x in os.environ.get('LANTERN_FOLD', '0,70').split(','))   # stage 3: wings folded against the body (roll down, yaw back)


FAN_C = float(os.environ.get('LANTERN_FANC', '-.5'))     # stage 3: the alpha (rad) every feather collapses to when the fan is closed
FAN_S = float(os.environ.get('LANTERN_FANS', '.30'))      # spread of the closed fan over the feather rows (rad)


def folded():
    return STAGE[0] == 2


def _fan(P):
    """Stage 3: every feather swings about the wing's fan axis. o = 0: all feathers stacked on top of each other (a closed fan, a little
    stepped so the rows stay readable); o = 1: the modelled open fan. The feathers open one after the other (top edge first)."""
    if not folded():
        return
    o = getattr(P, 'wo', 0.0)
    for f in lt.FEATHERS:
        a_c = FAN_C + FAN_S * f['t'] + .025 * f['tier']
        phi = a_c - f['alpha']
        oo = max(0.0, min(1.0, o * 1.45 - .45 * f['t']))
        oo = oo * oo * (3 - 2 * oo)
        e = Quaternion(Vector(f['axis']).normalized(), phi * (1 - oo)).to_euler('XYZ')
        P.add(f['name'], rot=(math.degrees(e.x), math.degrees(e.y), math.degrees(e.z)))


def unfold(P, o):
    """Stage 3 only: opens the wings by o (0 = folded as in calm/walk, 1 = the pose the clip adds on top)."""
    if folded():
        P.wo = o
        P.add('wing_p', rot=(FOLD[0] * o, 0, -FOLD[1] * o))
        P.add('wing_n', rot=(-FOLD[0] * o, 0, FOLD[1] * o))


def base(P, t, k=2):
    """Never still, never inflating: small whole-cycle sines. Ring pendulum, tiny yaw/roll of the body, arms and wings drift, tail wags."""
    a = 1.0 if k >= 2 else .5
    if folded():
        P.add('wing_p', rot=(-FOLD[0], 0, FOLD[1]))
        P.add('wing_n', rot=(FOLD[0], 0, -FOLD[1]))
    P.add('body', rot=(.7 * a * osc(t, 1), .6 * a * osc(t, 2), .9 * a * osc(t, 1)))
    P.add('ring', rot=(5 * a * osc(t, 2), 4 * a * osc(t, 3), 0))
    P.add('arm_p', rot=(0, 2.4 * a * osc(t, 2), 0))
    P.add('arm_n', rot=(0, 2.4 * a * osc0(t, 2, .25), 0))
    P.add('arm_p_low', rot=(0, 2.0 * a * osc(t, 3), 0))
    P.add('arm_n_low', rot=(0, 2.0 * a * osc0(t, 3, .3), 0))
    P.add('wing_p', rot=(2.2 * a * osc(t, 2), 0, 1.5 * a * osc(t, 1)))
    P.add('wing_n', rot=(-2.2 * a * osc0(t, 2, .2), 0, -1.5 * a * osc0(t, 1, .1)))
    P.add('tail', rot=(0, 1.5 * a * osc(t, 2), 7 * a * osc(t, 1)))
    P.add('tail_1', rot=(0, 2.5 * a * osc(t, 3), 6 * a * osc(t, 2)))


def calm(r, t):
    P = Pose()
    base(P, t, 2)
    eyes(P, blink(t, .62, .05))
    fin(r, P)


# ── idles (one per stage) ─────────────────────────────────────────────────────────────────────────────
def idle_s0(r, t):
    """Stage 1: curious little lantern. Looks around (body yaws left, pause, right), the lamp wobbles (ring swings, body rolls),
    hops once, blinks twice."""
    # user 2026-12-14: the idle must be clearly special, not a calm variant -> two big cheering hops, arms thrown up, the lamp swings wildly
    P = Pose()
    base(P, t, 3)
    h1 = pulse(t, .06, .16, .24, .34)
    h2 = pulse(t, .42, .54, .66, .80)
    hop = .65 * h1 + h2
    env = pulse(t, .04, .12, .84, .96)
    P.add('root', d=(0, 0, .055 * hop))
    arms(P, -75 * hop, -25 * hop, 30 * hop)
    P.add('body', rot=(10 * osc(t, 3) * env, -6 * hop, 8 * osc(t, 2) * env))
    P.add('ring', rot=(28 * osc(t, 4) * env, 18 * osc(t, 3) * env, 0))
    P.add('tail', rot=(0, 0, 22 * osc(t, 3) * env))
    eyes(P, .55 * hop + blink(t, .82))
    fin(r, P)


def idle_s1(r, t):
    """Stage 2: stretches its wings. Wings lift and open, a small flap, chest tips back, arms drop out, then fold back."""
    # user 2026-12-14: special idle = shakes out the wings with fast flaps and lifts off the ground a little with each beat
    P = Pose()
    base(P, t, 3)
    up = pulse(t, .08, .22, .78, .92)
    beat = .5 - .5 * math.cos(2 * math.pi * 5 * t)               # 5 flaps per clip, 0..1
    raise_w(P, 24 * up + 34 * beat * up)
    spread(P, 26 * up)
    P.add('root', d=(0, 0, .05 * up * beat), rot=(0, -8 * up, 0))
    arms(P, 8 * up, 0, 24 * up)
    P.add('ring', rot=(10 * osc(t, 5) * up, -8 * up, 0))
    P.add('tail', rot=(0, -10 * up, 8 * osc(t, 5) * up))
    eyes(P, .35 * up + blink(t, .84))
    fin(r, P)


def idle_s2(r, t):
    """Stage 3: majestic. Wings swing wide open, arms spread, body rises on its toes of lean-back, a slow deep sway (the light breathes live)."""
    P = Pose()
    base(P, t, 2)
    reign = pulse(t, .06, .36, .66, .92)                       # slow: the fan unfolds feather by feather, holds, folds again
    unfold(P, reign)
    P.add('root', d=(0, 0, .04 * reign), rot=(0, -4 * reign, 0))   # rises a little on the open fan
    P.add('wing_p', rot=(40 * reign + 6 * osc(t, 3) * reign, 0, -32 * reign))
    P.add('wing_n', rot=(-40 * reign - 6 * osc0(t, 3, .1) * reign, 0, 32 * reign))
    P.add('root', rot=(0, -6 * reign + 2 * osc(t, 2) * reign, 0))
    arms(P, -6 * reign, 0, 20 * reign)
    P.add('tail', rot=(0, 8 * reign, 10 * osc(t, 1) * reign))
    P.add('ring', rot=(0, -6 * reign, 4 * osc(t, 3) * reign))
    eyes(P, .3 * reign + blink(t, .86))
    fin(r, P)


# ── combat ────────────────────────────────────────────────────────────────────────────────────────────
def make_attack(st):
    amp = (.8, 1.0, 1.15)[st]

    def pose_attack(r, t):
        """Anticipation (lean back, arms raised back, wings up), strike (lean forward, both arms smash forward-down), follow-through, recovery."""
        P = Pose()
        base(P, t, 1)
        ant = pulse(t, .02, .30, .34, .42)
        strike = pulse(t, .34, .46, .52, .66)
        land = pulse(t, .46, .54, .60, .82)
        S = r.S
        P.add('root', d=(.02 * S * strike - .01 * S * ant, 0, 0), rot=(0, (-8 * ant + 15 * strike + 4 * land) * amp, 0))
        arms(P, (-55 * ant + 85 * strike) * amp, (-30 * ant + 45 * strike) * amp, 0)
        P.add('ring', rot=(0, 16 * ant - 22 * strike, 0))
        unfold(P, pulse(t, .02, .26, .62, .82))                     # stage 3: wings open for the wind-up and the strike, fold again after
        raise_w(P, 22 * ant * amp - (8 if STAGE[0] == 0 else 0) * strike)
        spread(P, (6 if STAGE[0] == 0 else 0) * strike)
        P.add('tail', rot=(0, 6 * ant - 8 * strike, 8 * osc(t, 2) * strike))
        eyes(P, .5 * ant + .8 * strike)
        fin(r, P)
    return pose_attack


def make_hurt(st):
    def pose_hurt(r, t):
        P = Pose()
        base(P, t, 1)
        hit = pulse(t, .0, .16, .34, .74)
        shake = burst(t, .10, 5, 3.0, 1.0) * pulse(t, .10, .12, .55, .90)
        S = r.S
        P.add('root', d=(-.03 * S * hit, 0, 0), rot=(5 * shake, -12 * hit, 6 * shake))
        arms(P, -20 * hit + 6 * shake, -10 * hit, 14 * hit)
        wk = .2 if folded() else 1.0                                 # stage 3: the folded wings only twitch
        raise_w(P, (18 * hit + 5 * shake) * wk)
        spread(P, 10 * hit * wk)
        P.add('ring', rot=(8 * shake, 20 * hit, 10 * shake))
        P.add('tail', rot=(0, -10 * hit, 12 * shake))
        eyes(P, .9 * hit)
        fin(r, P)
    return pose_hurt


# ── walk (map) ────────────────────────────────────────────────────────────────────────────────────────
def make_walk(st):
    A = (20, 18, 16)[st]
    knee = (30, 28, 26)[st]

    def leg_cycle(P, name, ph, t):
        """Thigh swings +-A about the hip, the knee folds while the leg swings forward, the foot stays level."""
        ang = A * math.sin(2 * math.pi * (t + ph))                   # > 0 = foot behind
        swing = max(0.0, -math.cos(2 * math.pi * (t + ph)))          # leg moving forward
        kn = knee * swing * swing
        P.add(name + '_0', rot=(0, ang, 0))
        P.add(name + '_1', rot=(0, kn, 0))
        P.add(name + '_2', rot=(0, -(ang + kn), 0))

    def pose_walk(r, t):
        P = Pose()
        base(P, t, 1)
        S = r.S
        for s in SG:
            ph = 0.0 if s == 'p' else .5
            leg_cycle(P, 'legf_' + s, ph, t)
            leg_cycle(P, 'legh_' + s, ph + .5, t)
            sg = SG[s]
            P.add('arm_' + s, rot=(0, -.8 * A * math.sin(2 * math.pi * (t + ph + .5)), 0))
            P.add('arm_%s_low' % s, rot=(0, -6 - 5 * math.sin(2 * math.pi * (t + ph + .5)), 0))
        P.add('root', d=(0, 0, .012 * S * (1 - math.cos(4 * math.pi * t)) / 2), rot=(0, 0, 2.0 * math.sin(2 * math.pi * t)))
        P.add('body', rot=(2 * math.sin(2 * math.pi * t), 1.2 * math.sin(4 * math.pi * t), 0))
        P.add('wing_p', rot=(5 * math.sin(4 * math.pi * t), 0, 0))
        P.add('wing_n', rot=(-5 * math.sin(4 * math.pi * t), 0, 0))
        P.add('tail', rot=(0, 0, 14 * math.sin(2 * math.pi * t)))
        P.add('tail_1', rot=(0, 0, 10 * math.sin(2 * math.pi * (t - .15))))
        P.add('ring', rot=(6 * math.sin(4 * math.pi * t), 0, 0))
        fin(r, P, pin=False)
    return pose_walk


class _Cap:
    S = 1.0

    def apply(self, P):
        self.P = P

    def flash(self, v):
        pass


def _cap(fn, t, S=1.0):
    c = _Cap()
    c.S = S
    fn(c, t)
    return c.P


def anims(st, S=1.0):
    idle = (idle_s0, idle_s1, idle_s2)[st]
    walk = make_walk(st)

    def walk_in(r, t):
        fin(r, _cap(calm, 0.0, r.S).blend(_cap(walk, 0.0, r.S), gb.smooth(t)), pin=False)

    def walk_out(r, t):
        fin(r, _cap(walk, 1.0, r.S).blend(_cap(calm, 0.0, r.S), gb.smooth(t)), pin=False)
    return {'calm': (40, 12, True, calm), 'idle': (40, 12, False, idle), 'attack': (26, 16, False, make_attack(st)),
            'hurt': (10, 14, False, make_hurt(st)), 'walk': (8, 10, True, walk), 'walk_in': (6, 10, False, walk_in),
            'walk_out': (6, 10, False, walk_out)}


# ── gates ─────────────────────────────────────────────────────────────────────────────────────────────
def _vec(P):
    out = {}
    for n in set(P.d) | set(P.gro) | set(P.scale) | set(P.rot):
        out[n] = list(P.d.get(n, [0, 0, 0])) + list(P.rot.get(n, [0, 0, 0])) + list(P.gro.get(n, [0, 0, 0]))
        s = P.scale.get(n)
        out[n] += [x - 1 for x in s] if isinstance(s, tuple) else [(s - 1)] * 3 if s is not None else [0, 0, 0]
    return out


def check_seams(table, walk, S=1.0):
    """Every clip starts and ends in exactly the calm rest pose; walk loops; walk_in/out connect rest and walk."""
    rv = _vec(_cap(table['calm'][3], 0.0, S))
    w0, w1 = _vec(_cap(walk, 0.0, S)), _vec(_cap(walk, 1.0, S))
    expect = {('walk', 'start'): w1, ('walk', 'end'): w0, ('walk_in', 'end'): w0, ('walk_out', 'start'): w1}
    worst = 0.0
    for name, (n, fps, loop, fn) in table.items():
        for t, tag in ((0.0, 'start'), (1.0, 'end')):
            v = _vec(_cap(fn, t, S))
            target = expect.get((name, tag), rv)
            if name == 'walk' and tag in ('start', 'end'):
                target = w0 if tag == 'start' else w0           # t=0 and t=1 must be the same pose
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


def attach_gate(rig, table, tol=.03):
    """No limb may come loose: the root end of every limb part (top .06 of legs/arms, the wing root, the tail root, the ring base) is measured
    against the nearest body voxel; the mean gap may not grow more than tol above its rest value."""
    from mathutils.kdtree import KDTree
    bv = next(v for v in rig.vox if v.name == 'vox_body')
    kd = KDTree(len(bv.data.vertices))
    for i, q in enumerate(bv.data.vertices):
        kd.insert(q.co, i)
    kd.balance()
    inv0 = bv.matrix_world.copy()
    rig.reset()
    bpy.context.view_layer.update()
    inv0 = bv.matrix_world.inverted()
    roots = ('legf_p_0', 'legf_n_0', 'legh_p_0', 'legh_n_0', 'arm_p', 'arm_n', 'wing_p', 'wing_n', 'tail', 'ring')
    # child -> parent gaps (chain joints must stay joined too)
    chain = (('arm_p_low', 'arm_p'), ('arm_n_low', 'arm_n'), ('tail_1', 'tail')) + tuple(
        ('%s_%s_%d' % (k, s, i), '%s_%s_%d' % (k, s, i - 1)) for k in ('legf', 'legh') for s in SG for i in (1, 2))
    vox = {v.name[4:]: v for v in rig.vox}

    def top_idx(v, frac=.07):
        z = [(v.matrix_world @ q.co).z for q in v.data.vertices]
        zm = max(z)
        ix = [i for i, zz in enumerate(z) if zz > zm - frac]
        return ix[::max(1, len(ix) // 150)]

    def gap_body(v, idx):
        return sum(kd.find(inv0 @ (v.matrix_world @ v.data.vertices[i].co))[2] for i in idx) / len(idx)

    def gap_part(v, pv, idx):
        k2 = KDTree(len(pv.data.vertices))
        for i, q in enumerate(pv.data.vertices):
            k2.insert(pv.matrix_world @ q.co, i)
        k2.balance()
        return sum(k2.find(v.matrix_world @ v.data.vertices[i].co)[2] for i in idx) / len(idx)
    ix = {n: top_idx(vox[n]) for n in roots if n in vox}
    rest = {n: gap_body(vox[n], ix[n]) for n in ix}
    cx = {}
    for c_, p_ in chain:
        if c_ in vox and p_ in vox:
            cx[c_] = (p_, top_idx(vox[c_]))
    restc = {c_: gap_part(vox[c_], vox[p_], idxs) for c_, (p_, idxs) in cx.items()}
    print('rest gaps', {k: round(g, 3) for k, g in rest.items()})
    bad = []
    for name, (n, fps, loop, fn) in table.items():
        worst = 0.0
        for i in range(0, n, 2):
            rig.reset()
            fn(rig, i / n)
            bpy.context.view_layer.update()
            inv = bv.matrix_world.inverted()
            for nm in ix:
                v = vox[nm]
                g = sum(kd.find(inv @ (v.matrix_world @ v.data.vertices[j].co))[2] for j in ix[nm]) / len(ix[nm]) - rest[nm]
                worst = max(worst, g)
                if g > tol:
                    bad.append((name, i, nm, round(g, 3)))
            for c_, (p_, idxs) in cx.items():
                g = gap_part(vox[c_], vox[p_], idxs) - restc[c_]
                worst = max(worst, g)
                if g > tol:
                    bad.append((name, i, c_, round(g, 3)))
        print('attach %-9s worst +%.3f' % (name, worst), flush=True)
    rig.reset()
    return bad


def slide_gate(rig, table):
    rig.reset()
    bpy.context.view_layer.update()
    rest = _feet(rig)
    for name, (n, fps, loop, fn) in table.items():
        if name.startswith('walk'):
            continue
        worst, wl = 0.0, ''
        for i in range(n + 1):
            rig.reset()
            fn(rig, min(i, n - 1) / n if i < n else 1.0)
            bpy.context.view_layer.update()
            for leg, (x, y, z) in _feet(rig).items():
                x0, y0, z0 = rest[leg]
                if z - z0 < .008:
                    d = math.hypot(x - x0, y - y0)
                    if d > worst:
                        worst, wl = d, '%s@%d' % (leg, i)
        print('SLIDE %-8s worst planted-foot drift %.3f units  %s' % (name, worst, wl), flush=True)


# ── lamp anchors ──────────────────────────────────────────────────────────────────────────────────────
def _face_rows(sc_, cam, emp, vdir, W, Hh, amin=90.0, maxn=3):
    """One frame's lit window faces as a flat list, 11 numbers per face (corners TL,TR,BR,BL, cx, cy, r): EVERY lantern side that
    faces the camera in this pose (user 2026-12-14: all sides glow, also while the lantern turns in the idle), biggest first."""
    from bpy_extras.object_utils import world_to_camera_view as w2c
    body_c = sum((e.matrix_world.translation for e in emp['+x'] + emp['-x']), Vector()) / 8
    found = []
    for k, es in emp.items():
        ctr = sum((e.matrix_world.translation for e in es), Vector()) / 4
        nw = (ctr - body_c).normalized()
        if nw.dot(vdir) > -.12:
            continue
        P = []
        for e in es:
            v = w2c(sc_, cam, e.matrix_world.translation)
            P.append([v.x * W, (1 - v.y) * Hh])
        P = sorted(P, key=lambda p: p[1])
        top = sorted(P[:2], key=lambda p: p[0])
        bot = sorted(P[2:], key=lambda p: -p[0])
        Q = top + bot
        area = abs(sum(Q[i][0] * Q[(i + 1) % 4][1] - Q[(i + 1) % 4][0] * Q[i][1] for i in range(4))) / 2
        if area < amin:
            continue
        cx = sum(p[0] for p in Q) / 4
        cy = sum(p[1] for p in Q) / 4
        hwid = math.hypot(Q[1][0] - Q[0][0], Q[1][1] - Q[0][1]) / 2
        found.append((area, [round(v, 1) for p in Q for v in p] + [round(cx, 1), round(cy, 1), round(hwid * 1.4, 1)]))
    found.sort(key=lambda f: -f[0])
    row = []
    for _, r in found[:maxn]:
        row += r
    return row


def lamp_export(st, path, table):
    import json
    from bpy_extras.object_utils import world_to_camera_view as w2c
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K._mats.clear()
    gb.FW, gb.FH = 560, 448
    gb.ANIMS = {k: v for k, v in table.items() if not k.startswith('walk')}
    rig = build(st, paint=False)
    c = lt.CFG[st]
    S = c['s']
    hw, zb, zt = (c['hw'] - .044) * S, (c['zb'] + .03) * S, (c['zt'] - .03) * S
    H = c['hw'] * S
    bw = rig.world['body']
    faces = {'+x': [(H, y * hw, z) for y in (-1, 1) for z in (zt, zb)], '+y': [(x * hw, H, z) for x in (-1, 1) for z in (zt, zb)],
             '-x': [(-H, y * hw, z) for y in (-1, 1) for z in (zt, zb)], '-y': [(x * hw, -H, z) for x in (-1, 1) for z in (zt, zb)]}
    emp = {}
    for k, pts in faces.items():
        es = []
        for p in pts:
            e = bpy.data.objects.new('lamp', None)
            bpy.context.scene.collection.objects.link(e)
            e.parent = rig.piv['body']
            e.location = Vector((p[0], p[1], p[2] - rig.dz)) - bw
            es.append(e)
        emp[k] = es
    res = {'views': {}}
    for view in ('front', 'back'):
        gb.battle_camera(rig, gb.VIEWS[view])
        sc_ = bpy.context.scene
        cam = sc_.camera
        rig.reset()
        bpy.context.view_layer.update()
        vdir = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        clips = {}
        for name, (n, fps, loop, fn) in table.items():
            if name.startswith('walk'):
                continue
            fr = []
            for i in range(n):
                rig.reset()
                fn(rig, i / n)
                bpy.context.view_layer.update()
                fr.append(_face_rows(sc_, cam, emp, vdir, 560, 448))
            clips[name] = fr
        res['views'][view] = clips
        print('lamp', view, 'frames', {k: len(v) for k, v in clips.items()}, flush=True)
    json.dump(res, open(path, 'w'), separators=(',', ':'))
    print('wrote', path)


def lamp_export_map(st, path, table):
    """Window anchors for the MAP clips (iso camera as in monster_rig.bake): views se/ne/nw/sw, clips 'walk' and 'idle' (= the calm sheet).
    Merged into the existing lamp.json (battle views stay). Source px of the 544x435 map frame."""
    import json
    from bpy_extras.object_utils import world_to_camera_view as w2c
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K._mats.clear()
    gb.FW, gb.FH = 560, 448
    rig = build(st, paint=False)
    c = lt.CFG[st]
    S = c['s']
    hw, zb, zt = (c['hw'] - .044) * S, (c['zb'] + .03) * S, (c['zt'] - .03) * S
    H = c['hw'] * S
    bw = rig.world['body']
    faces = {'+x': [(H, y * hw, z) for y in (-1, 1) for z in (zt, zb)], '+y': [(x * hw, H, z) for x in (-1, 1) for z in (zt, zb)],
             '-x': [(-H, y * hw, z) for y in (-1, 1) for z in (zt, zb)], '-y': [(x * hw, -H, z) for x in (-1, 1) for z in (zt, zb)]}
    nrm = {'+x': Vector((1, 0, 0)), '+y': Vector((0, 1, 0)), '-x': Vector((-1, 0, 0)), '-y': Vector((0, -1, 0))}
    emp = {}
    for k, pts in faces.items():
        es = []
        for p in pts:
            e = bpy.data.objects.new('lamp', None)
            bpy.context.scene.collection.objects.link(e)
            e.parent = rig.piv['body']
            e.location = Vector((p[0], p[1], p[2] - rig.dz)) - bw
            es.append(e)
        emp[k] = es
    mk = CFG[st]['map_k']
    mrg.rb.frame(1.7 * mk, 1.7 * mk, 5 / mk, 0.80, 0.0, fit=False)
    sc_ = bpy.context.scene
    cam = sc_.camera
    W, Hh = sc_.render.resolution_x, sc_.render.resolution_y
    bpy.context.view_layer.update()
    vdir = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    res = json.load(open(path)) if os.path.exists(path) else {'views': {}}

    def quad(k):
        P = []
        for e in emp[k]:
            v = w2c(sc_, cam, e.matrix_world.translation)
            P.append([v.x * W, (1 - v.y) * Hh])
        P = sorted(P, key=lambda p: p[1])
        top = sorted(P[:2], key=lambda p: p[0])
        bot = sorted(P[2:], key=lambda p: -p[0])
        return top + bot
    for h, yaw in gb.HEADINGS.items():
        rig.face.rotation_euler = (0, 0, math.radians(yaw))
        rig.reset()
        bpy.context.view_layer.update()
        clips = {}
        for name, key in (('walk', 'walk'), ('calm', 'idle')):
            n, fps, loop, fn = table[name]
            fr = []
            for i in range(n):
                rig.reset()
                fn(rig, i / n)
                rig.face.rotation_euler = (0, 0, math.radians(yaw))
                bpy.context.view_layer.update()
                fr.append(_face_rows(sc_, cam, emp, vdir, W, Hh, amin=40.0))
            clips[key] = fr
        res['views'][h] = clips
        print('lamp map', h, flush=True)
    json.dump(res, open(path, 'w'), separators=(',', ':'))
    print('wrote', path)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', type=int, default=0)
    ap.add_argument('--out', default='docs/renders/monsters/lantern_anim/tmp')
    ap.add_argument('--views', default='front')
    ap.add_argument('--headings', default='se,ne,nw,sw')
    ap.add_argument('--only', default='')
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--scale', type=float, default=1.0)
    for g_ in ('seams', 'ground', 'clear', 'attach', 'slide', 'nopaint'):
        ap.add_argument('--' + g_, action='store_true')
    ap.add_argument('--strip')
    ap.add_argument('--lamp')
    ap.add_argument('--lampmap')
    ap.add_argument('--still')
    ap.add_argument('--pose')
    ap.add_argument('--view', default='front')
    a = ap.parse_args(argv)
    st = a.stage
    cfg = CFG[st]
    S = lt.CFG[st]['s']
    STAGE[0] = st
    table = anims(st)
    only =[x for x in a.only.split(',') if x] or None
    if a.seams:
        check_seams(table, make_walk(st), S)
        return
    if a.lamp:
        lamp_export(st, a.lamp, table)
        return
    if a.lampmap:
        lamp_export_map(st, a.lampmap, table)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K._mats.clear()
    rig = build(st, paint=not a.nopaint)
    if a.slide:
        slide_gate(rig, table)
        return
    if a.attach:
        bad = attach_gate(rig, table)
        print('DETACHED', len(bad), bad[:30])
        return
    if a.ground:
        bad = mrg.ground_report(rig, table)
        print('BELOW GROUND', len(bad), bad[:20])
        return
    if a.clear:
        bad = mrg.clearance(rig, table, body='body', ellipsoid=((0, 0, .40 * S - rig.dz), (.19 * S, .19 * S, .12 * S)),
                            watch=('arm_p_low', 'arm_n_low', 'legf_p_2', 'legf_n_2', 'legh_p_2', 'legh_n_2'), limit=.25)
        print('CLEARANCE', len(bad), bad[:20])
        return
    if a.strip or a.still:
        gb.FW, gb.FH = int(560 * a.scale), int(448 * a.scale)
        gb.ANIMS = {k: v for k, v in table.items() if not k.startswith('walk')}
        gb.engine(a.samples)
        gb.shadow_catcher(5.0)
        sh = gb.contact_shadow(0)
        sh.scale = (cfg['shadow'][0], cfg['shadow'][1], 1)
        sh.location = (cfg['shadow'][2], 0, .004)
        cam_loc = gb.battle_camera(rig, gb.VIEWS[a.view])
        gb.lights(cam_loc, Vector((0, 0, .5)), .25)
        if a.strip:
            os.makedirs(a.strip, exist_ok=True)
            for name, (n, fps, loop, fn) in table.items():
                if name.startswith('walk') and name != 'walk':
                    continue
                for k in range(8):
                    rig.reset()
                    fn(rig, k / 8)
                    bpy.context.view_layer.update()
                    gb.render_frame(os.path.join(os.path.abspath(a.strip), 's%d_%s_%d_%s.png' % (st, a.view, k, name)))
            return
        for spec in a.pose.split(','):
            name, tt = spec.split(':')
            rig.reset()
            table[name][3](rig, float(tt))
            bpy.context.view_layer.update()
            gb.render_frame(os.path.abspath(a.still.replace('.png', '_%s_%s.png' % (name, tt))))
        return
    mrg.bake(lambda: build(st, paint=not a.nopaint), table, a.out, a.views, a.samples, a.scale, cfg['map_k'], 'lantern', st, cfg['shadow'], only,
             map_anims=('walk', 'calm', 'walk_in', 'walk_out'), headings=a.headings.split(','))


if __name__ == '__main__':
    main()
