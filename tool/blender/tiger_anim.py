"""Fire tiger line (tiger.py), STAGE 3 (code s2) first: rigid-voxel rig + idle, attack, hurt, walk (shadowcat_anim.py pattern).

    blender --background --python tool/blender/tiger_anim.py -- --stage 2 --out docs/renders/monsters/tiger_anim/s2 \
        [--views front,back,map] [--headings se,ne,nw,sw] [--only idle,attack] [--samples 32] [--scale 1.0]
    ... --seams      every clip starts/ends in the rest pose (walk has in/out clips)
    ... --ground     nothing ever goes below the floor, in any frame
    ... --clear      paws never sink into the body ellipsoid
    ... --still x.png --pose idle:0.4 [--view front]

Stripes/cream are projection-painted from the sheet per part with the registration saved by a whole-model paint run
(tool/blender/tiger_reg_s2.json, written by `tiger.py --paint --stages 2`).
Stage 3 idle: the saber tiger rears its head and ROARS (jaw really opens, fangs show, mane flares, flames surge, ears pin back).
Combat: crouch (anticipation) -> pounce with a front-paw swipe -> follow-through -> recovery; hurt = recoil + flinch.
Walk: cat diagonal gait (right fore + left hind together), body bob, head counter-motion, tail lags.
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
import phoenix_anim as pa  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
import tiger as tg  # noqa: E402
import tiger_paint as tp  # noqa: E402
from monster_rig import Pose, blink, breath, burst, osc, pulse, ramp  # noqa: E402

SG = {'p': 1, 'n': -1}
FLOOR = [0.0]
STG = {0: (.74, .86, 1.95), 1: (1.0, 1.0, 2.15), 2: (1.12, 1.0, 1.75)}     # body scale s, height factor zf, head scale hk (tiger.py)
TAILS = {0: ((-.40, .66), (-.74, .76)), 1: ((-.40, .64), (-1.04, .34)), 2: ((-.42, .64), (-1.26, .40))}   # tail root, tail tip (x, z) units
CFG = {st: dict(shadow=(.75 * STG[st][0] / 1.12, .32 * STG[st][0] / 1.12, -.12 * STG[st][0] / 1.12), map_k=2.0, idle_frames=40) for st in STG}
for _st in (0, 1):
    os.environ.setdefault('TIGER_NOFIRE', '1')          # stages 1+2: the fire is a live effect in the game, the bake is body only


def geo(st):
    """Joints in model units, derived from tiger.build()'s numbers: torso centre, neck base, jaw hinge, ear base, mane root
    (dummy), back-flame root (dummy), front/hind leg tops (+y side), tail root, tail-flame root (dummy), eye."""
    s, zf, hk = STG[st]
    z0 = .56 * s * zf
    hx, hz = .60 * s, .70 * s * zf + .02
    t0, t1 = TAILS[st]
    return dict(tor=(0, 0, z0), neck=(hx - .14 * s, 0, hz - .06 * s), jaw=(hx + .005 * hk, 0, hz - .092 * hk),
                ear=(hx - .04 * hk, .105 * hk, hz + .095 * hk), mane=(hx - .30, 0, hz), flame=(.14 * s, 0, z0 + .196 * s),
                lf=(.40 * s, .15 * s, z0 - .02 * s), lh=(-.30 * s, .17 * s, z0), tail=(t0[0] * s, 0, t0[1] * s * zf),
                tailf=(t1[0] * s, 0, t1[1] * s * zf), eye=(hx + .112 * hk, .056 * hk, hz + .03 * hk))


PAINTED = ('body', 'head', 'tail', 'legf_p', 'legf_n', 'legh_p', 'legh_n')


def relink_painted(rig):
    """Rig() builds crease-AO and emission from each material's DEFAULT base colour, which ignores the painted vertex colour
    (the painted parts came out white): feed the vertex colour into the AO multiply and into the emission lift."""
    for n_, e_ in list(rig.emit0.items()):                  # less emission lift on EVERY material: colours were washed pale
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
        bsdf.inputs['Emission Strength'].default_value = .12
        rig.emit0[m.name] = (rig.emit0[m.name][0], .12)


def build(st):
    pal = tg.pal_for(st)
    for k, f in (('fur', .84), ('head', .84), ('belly', .84), ('muzzle', .84), ('paw', .84), ('paw2', .84), ('cheek', .84),
                 ('flame', .78), ('flame2', .80), ('flame3', .82), ('flame4', .74)):   # the bake lights pale everything: pre-darken
        c = pal[k].lstrip('#')
        pal[k] = '#%02x%02x%02x' % tuple(int(int(c[i:i + 2], 16) * f) for i in (0, 2, 4))
    b = pa.G(pal, 1.0)
    tw.DEPTH = 8
    _E, _L = b.E, b.L                                   # stripes come from the painted sheet, not from geometry
    b.E = lambda *a, **k: None if (a[6] if len(a) > 6 else k.get('m')) == 'stripe' else _E(*a, **k)
    b.L = lambda *a, **k: None if (a[4] if len(a) > 4 else k.get('m')) == 'stripe' else _L(*a, **k)
    if os.environ.get('TIGER_NOFIRE'):                  # fire is drawn live by the game: bake the body only
        tg.fl = lambda *a, **k: None
    tg.build(b, st)
    if os.environ.get('TIGER_NOFIRE'):                  # keep the three fire rig parts alive with a buried speck each
        g0 = geo(st)
        # The specks sit deep inside the torso: a speck at the mane/tail pivot poked through the nape skin as a grey (unpainted)
        # sliver when the group turned - the flicker the user saw at the neck of stage 3.
        c_ = g0['tor']
        for g_ in ('mane', 'flame', 'tailf'):
            b.grp = g_
            b.E(c_[0], 0, c_[2], .004, .004, .004, 'fur')
    bpy.context.view_layer.update()
    dz = min((o.matrix_world @ v.co).z for o in b.objs if o.type == 'MESH' for v in o.data.vertices)
    for o in b.objs:                                     # stand exactly on z = 0
        o.location.z -= dz
    bpy.context.view_layer.update()
    tp.DZ = dz
    orig = tw.voxelise

    def vox_paint(objs):
        grp = objs[0].get('grp') if objs else None      # read BEFORE voxelise removes the sources
        ob = orig(objs)
        if grp in PAINTED:
            tp.paint(ob, st, pal, use_saved=True)
        return ob
    tw.voxelise = vox_paint
    groups = {}
    for o in b.objs:
        groups.setdefault(o['grp'], []).append(o)
    j = {n: (v[0], v[1], v[2] - dz) for n, v in geo(st).items()}
    parts = {'torso': ('root', j['tor']), 'body': ('torso', j['tor']), 'head': ('torso', j['neck']), 'jaw': ('head', j['jaw']),
             'mane': ('head', j['mane']), 'flame': ('torso', j['flame']), 'tail': ('torso', j['tail']), 'tailf': ('tail', j['tailf'])}
    for s, sg in SG.items():
        parts['eye_' + s] = ('head', (j['eye'][0], sg * j['eye'][1], j['eye'][2]))
        parts['ear_' + s] = ('head', (j['ear'][0], sg * j['ear'][1], j['ear'][2]))
        parts['legf_' + s] = ('torso', (j['lf'][0], sg * j['lf'][1], j['lf'][2]))
        parts['legh_' + s] = ('torso', (j['lh'][0], sg * j['lh'][1], j['lh'][2]))
    missing = [g for g in groups if g not in parts]
    if missing:
        raise RuntimeError('groups without a rig part (would vanish): %s' % missing)
    try:
        rig = mrg.Rig(parts, groups)
    finally:
        tw.voxelise = orig
    relink_painted(rig)
    rig.k = 1.0
    rig.dz = dz
    rig.vox = [v for v in rig.vox if len(v.data.vertices)]
    print('PARTS', [(v.name, len(v.data.vertices)) for v in rig.vox])
    rig.reset()
    FLOOR[0] = mrg.lowest_z(rig)
    return rig


LEGS = ('legf_p', 'legf_n', 'legh_p', 'legh_n')


def _feet(r):
    """Per leg: (x, y, lowest z) of the paw, i.e. the mean xy of the vertices within 2.5 cm of the leg's lowest point."""
    out = {}
    for n in LEGS:
        v = next((o for o in r.vox if o.name == 'vox_' + n), None)
        if v is None:
            continue
        mw = v.matrix_world
        pts = [mw @ q.co for q in v.data.vertices]
        zm = min(p.z for p in pts)
        low = [p for p in pts if p.z < zm + .025]
        out[n] = (sum(p.x for p in low) / len(low), sum(p.y for p in low) / len(low), zm)
    return out


def pin_feet(r, P):
    """Planted feet stay planted (user 2026-12-07, stage 3: 'wird ueber den Boden geschoben'). A rigid leg rides on the torso, so any
    torso pitch, root shift or head throw dragged the paws across the floor. After posing, every paw that is on the ground is
    swung back to its rest x by pitching its LEG about the hip (the leg stays attached); a paw that is lifted (swipe, hop,
    step) is left alone, blended in over 2.5 cm of lift. Two passes."""
    if not hasattr(r, '_rest_feet'):
        r.reset()
        bpy.context.view_layer.update()
        r._rest_feet = _feet(r)
        r._leg_len = {n: max(.25, r.world[n].z - r._rest_feet[n][2]) for n in r._rest_feet}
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
                cur = P.rot.get(n, [0, 0, 0])[1]
                dth = max(-14 - cur, min(14 - cur, dth))
                P.add(n, rot=(0, dth, 0))
                moved = True
        if not moved:
            break
        r.apply(P)


def fin(r, P, pin=True):
    r.apply(P)
    if hasattr(r, 'vox'):
        if pin and not os.environ.get('TIGER_NOPIN'):
            pin_feet(r, P)
        d = FLOOR[0] - mrg.lowest_z(r)
        if d > 0.0005:
            r.root.location = r.root.location + Vector((0, 0, d * r.k))


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def base(P, t, k=2):
    """Never still, never inflating (user 2026-12-07): a constant soft life made only of small sine motions, no breathing swell.
    Head drifts and nods, the tail swings with a second wave on top, the tip lags, the ears twitch out of step, the whole
    body shifts its weight. Every term is sin(2 pi f t) with an integer f, so it is 0 at t = 0 and 1 and every clip still
    starts and ends in the exact rest pose. k >= 2 (idles) = full amount, k < 2 (attack/hurt/walk) = half."""
    a = 1.0 if k >= 2 else .5
    P.add('root', rot=(.7 * a * osc(t, 1), 0, .6 * a * osc(t, 1)))
    P.add('torso', rot=(0, .5 * a * osc(t, 2), 0))
    P.add('head', rot=(1.6 * a * osc(t, 3), 1.8 * a * osc(t, 2), 3.2 * a * osc(t, 1)))
    P.add('tail', rot=(0, 2.2 * a * osc(t, 2), a * (10 * osc(t, 1) + 3.5 * osc(t, 2))))
    P.add('tailf', rot=(6 * a * osc(t, 3), 0, 5 * a * osc(t, 2)))
    P.add('ear_p', rot=(0, 3.2 * a * osc(t, 2), 0))
    P.add('ear_n', rot=(0, -3.2 * a * osc(t, 3), 0))


def idle_s2(r, t):
    """Saber tiger: rears the head up and roars (jaw wide open, head thrown back, chest out), the mane flares, the flames surge,
    the ears pin back, the tail lashes."""
    P = Pose()
    base(P, t, 2)
    up = pulse(t, .14, .30, .64, .84)
    roar = pulse(t, .30, .38, .56, .66)
    shake = burst(t, .34, 7.0, 5.0) * roar
    P.add('torso', rot=(0, -4 * up, 0))
    P.add('head', d=(0, 0, .02 * up), rot=(2 * shake, -26 * up - 8 * roar, 3 * shake))
    P.add('jaw', rot=(0, 44 * roar, 0))
    for s in SG:
        P.add('ear_' + s, rot=(0, -10 * roar, 0))
        P.add('legf_' + s, rot=(0, -3 * up, 0))
    P.grow('body', 0, .03 * roar, .03 * roar)
    P.grow('mane', .05 * roar, .10 * roar, .12 * roar)
    P.grow('flame', .03 * roar, .06 * roar, .20 * roar)
    P.add('tail', rot=(0, -8 * up, 7 * osc(t, 1.5)))
    P.grow('tailf', .08 * roar, .08 * roar, .20 * roar)
    eyes(P, blink(t, .08) + .35 * roar)
    fin(r, P)


def idle_s0(r, t):
    """Stage 1 (cub): curious and playful. Looks left then right with a head tilt, sniffs twice (nose down), a little hop,
    ears flick one after the other, the tail swishes, quick light breathing."""
    P = Pose()
    base(P, t, 3)
    look = osc(t, 1)
    sniff = pulse(t, .52, .56, .60, .64) + pulse(t, .68, .72, .76, .80)
    hop = pulse(t, .28, .34, .38, .44)
    P.add('root', d=(0, 0, .03 * hop))
    P.add('head', rot=(7 * look, 9 * sniff - 3 * hop, 15 * look))
    P.add('torso', rot=(0, 2 * sniff - 2 * hop, 0))
    for s_ in SG:
        P.add('legf_' + s_, rot=(0, 5 * hop, 0))
        P.add('legh_' + s_, rot=(0, -6 * hop, 0))
    P.add('ear_p', rot=(0, -12 * pulse(t, .10, .14, .18, .24), 0))
    P.add('ear_n', rot=(0, -12 * pulse(t, .20, .24, .28, .34), 0))
    P.add('tail', rot=(0, 3 * hop, 20 * osc(t, 2)))
    P.add('tailf', rot=(8 * osc(t, 2), 0, 0))
    eyes(P, blink(t, .82))
    fin(r, P)


def idle_s1(r, t):
    """Stage 2 (young tiger): the stalker. Sinks low with the head down, wiggles the hips, one front paw lifts and sets
    down, a low growl, the tail sweeps close to the ground, the eyes narrow."""
    P = Pose()
    base(P, t, 2)
    crouch = pulse(t, .08, .28, .72, .92)
    paw = pulse(t, .36, .42, .52, .58)
    growl = pulse(t, .54, .60, .68, .74)
    P.add('root', d=(0, 0, -.022 * crouch), rot=(2 * osc(t, 3) * crouch, 0, 0))
    P.add('torso', rot=(0, 5 * crouch, 0))
    P.add('head', rot=(0, 9 * crouch - 3 * growl, 3 * osc(t, 1) * crouch))
    P.add('jaw', rot=(0, 14 * growl, 0))
    for s_ in SG:
        P.add('legf_' + s_, rot=(0, 6 * crouch, 0))
        P.add('legh_' + s_, rot=(0, -5 * crouch, 0))
        P.add('ear_' + s_, rot=(0, 6 * crouch - 8 * growl, 0))
    P.add('legf_p', rot=(0, -26 * paw, 0))
    P.add('tail', rot=(0, 9 * crouch, 24 * osc(t, 1)))
    P.add('tailf', rot=(10 * osc(t, 1), 0, 0))
    eyes(P, .3 * crouch + blink(t, .80))
    fin(r, P)


IDLE = {0: idle_s0, 1: idle_s1, 2: idle_s2}


def calm(r, t):
    """The constant base loop ('calm'): what the monster does the whole time between its special idles. Only the soft
    always-on motion of base(): head drift, tail swing, ear twitches, weight shift. Starts and ends in the rest pose."""
    P = Pose()
    base(P, t, 2)
    fin(r, P)


def make_attack(st):
    A = .7 * STG[st][0] / 1.12

    def attack(r, t):
        """Crouch (anticipation) -> pounce with a right-paw swipe (strike, jaw snaps open) -> follow-through -> settle back."""
        P = Pose()
        base(P, t, 1)
        crouch = gb.curve(t, [(0, 0), (.22, 1), (.30, 1), (.36, 0), (1, 0)])
        lunge = pulse(t, .30, .40, .50, .62)
        hop = pulse(t, .34, .41, .50, .57)
        swipe = gb.curve(t, [(0, 0), (.32, 0), (.38, 1), (.46, -.4), (.60, 0), (1, 0)])
        bite = pulse(t, .34, .40, .48, .56)
        P.add('root', d=(.05 * A * lunge, 0, -.03 * A * crouch + .07 * A * hop),
              rot=(0, 5 * crouch - 6 * lunge, 0))
        P.add('torso', rot=(0, 4 * crouch - 5 * lunge, 0))
        P.add('head', rot=(0, -8 * crouch + 10 * lunge, 0))
        P.add('jaw', rot=(0, 30 * bite, 0))
        for s in SG:
            P.add('legh_' + s, rot=(0, -10 * crouch + 8 * lunge, 0))
            P.add('legf_' + s, rot=(0, 8 * crouch, 0))
            P.add('ear_' + s, rot=(0, -8 * lunge, 0))
        P.add('legf_n', rot=(0, -36 * max(0.0, swipe) + 14 * min(0.0, swipe), 0))      # small swing: a big one tears the shoulder off the chest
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
        P.add('root', d=(-.06 * hit, .01 * wob, 0), rot=(3 * wob, -6 * hit, 4 * wob))
        P.add('torso', rot=(0, -5 * hit, 0))
        P.add('head', rot=(0, -16 * hit, 8 * wob))
        P.add('jaw', rot=(0, 14 * hit, 0))
        for s in SG:
            P.add('legf_' + s, rot=(0, 8 * hit, 0))
            P.add('ear_' + s, rot=(0, -12 * hit, 0))
        P.add('tail', rot=(0, 10 * hit, 16 * hit * math.cos(t * 6)))
        P.grow('flame', 0, -.02 * hit, -.25 * hit)
        P.grow('tailf', -.10 * hit, -.10 * hit, -.20 * hit)
        P.grow('mane', -.05 * hit, -.08 * hit, -.12 * hit)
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
        amp = 22
        lift = .045 * STG[st][0] / 1.12
        for nm, sg in (('p', 1), ('n', -1)):
            for pre, ph_ in (('legf_', 0.0), ('legh_', math.pi)):
                a = s + ph_ + (0 if sg > 0 else math.pi)
                lf = max(0.0, math.cos(a))
                P.add(pre + nm, d=(0, 0, lift * lf), rot=(0, -amp * math.sin(a), 0))
        P.add('root', d=(0, 0, .010 * (1 - math.cos(2 * s)) / 2), rot=(-2 * math.sin(s), 1.2 * math.cos(2 * s), 2 * math.sin(s)))
        P.add('torso', rot=(1.5 * math.sin(s), -1 * math.cos(2 * s), 0))
        P.add('head', rot=(0, -2.5 * math.cos(2 * s), -3 * math.sin(s)))
        P.add('mane', rot=(2 * math.sin(s + .6), 0, 0))
        P.add('tail', rot=(0, 3 * math.cos(2 * s), 9 * math.sin(s + .8)))
        P.add('tailf', rot=(6 * math.sin(s + 1.6), 0, 0))
        fin(r, P, pin=False)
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


def soften_light():
    """TIGER_SOFT=f (0..1): less directional sun, more sky fill, same mean exposure. Faces of a turning part then change brightness less."""
    f = float(os.environ.get('TIGER_SOFT', '1'))
    if f >= 1:
        return
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT' and ob.data.type == 'SUN' and ob.name != 'rim':
            ob.data.energy *= f
    for nd in bpy.context.scene.world.node_tree.nodes:
        if nd.type == 'BACKGROUND':
            nd.inputs[1].default_value += (1 - f) * 3.6 * .6


def anims(st):
    idle = IDLE[st]            # the SPECIAL idle (roar / sniff / stalk): plays now and then, between runs of 'calm'
    walk = make_walk(st)

    def walk_in(r, t):
        fin(r, _cap(calm, 0.0).blend(_cap(walk, 0.0), gb.smooth(t)), pin=False)

    def walk_out(r, t):
        fin(r, _cap(walk, 1.0).blend(_cap(calm, 0.0), gb.smooth(t)), pin=False)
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
    rv = _vec(_cap(table['idle'][3], 0.0))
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


CLEAR = {st: ((-.05 * STG[st][0] / 1.12, 0, .56 * STG[st][0] * STG[st][1]), (.60 * STG[st][0] / 1.12, .24 * STG[st][0] / 1.12, .30 * STG[st][0] / 1.12)) for st in STG}


def attach_gate(rig, table, tol=.03):
    """A leg must never come loose from the body (user 2026-12-07, ALL monsters): the top 0.12 of every leg (its shoulder/hip
    end) is measured against the nearest body voxel; the mean gap may not grow more than tol above its rest value."""
    from mathutils.kdtree import KDTree
    bv = next(v for v in rig.vox if v.name == 'vox_body')
    legs = [v for v in rig.vox if v.name.startswith(('vox_legf_', 'vox_legh_'))]

    def tops(v):
        z = [(v.matrix_world @ q.co).z for q in v.data.vertices]
        zm = max(z)
        ix = [i for i, zz in enumerate(z) if zz > zm - .12]
        return ix[::max(1, len(ix) // 250)]

    def gap(v, idx):
        kd = KDTree(len(bv.data.vertices))
        for i, q in enumerate(bv.data.vertices):
            kd.insert(bv.matrix_world @ q.co, i)
        kd.balance()
        return sum(kd.find(v.matrix_world @ v.data.vertices[i].co)[2] for i in idx) / len(idx)
    rig.reset()
    bpy.context.view_layer.update()
    idx = {v.name: tops(v) for v in legs}
    rest = {v.name: gap(v, idx[v.name]) for v in legs}
    print('rest gaps', {k: round(g, 3) for k, g in rest.items()})
    bad = []
    for name, (n, fps, loop, fn) in table.items():
        worst = 0.0
        for i in range(0, n, 2):
            rig.reset()
            fn(rig, i / n)
            bpy.context.view_layer.update()
            for v in legs:
                g = gap(v, idx[v.name]) - rest[v.name]
                worst = max(worst, g)
                if g > tol:
                    bad.append((name, i, v.name, round(g, 3)))
        print('attach %-9s worst +%.3f' % (name, worst), flush=True)
    rig.reset()
    return bad


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', type=int, default=2)
    ap.add_argument('--out', default='docs/renders/monsters/tiger_anim/tmp')
    ap.add_argument('--views', default='front')
    ap.add_argument('--headings', default='se,ne,nw,sw')
    ap.add_argument('--only', default='')
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--seams', action='store_true')
    ap.add_argument('--ground', action='store_true')
    ap.add_argument('--clear', action='store_true')
    ap.add_argument('--attach', action='store_true')
    ap.add_argument('--slide', action='store_true')
    ap.add_argument('--jerk', action='store_true')
    ap.add_argument('--still')
    ap.add_argument('--fire', help='write the per-frame fire anchors of every clip (front and back) to this json, no rendering')
    ap.add_argument('--pose')
    ap.add_argument('--view', default='front')
    a = ap.parse_args(argv)
    st = a.stage
    cfg = CFG[st]
    table = anims(st)
    only = [x for x in a.only.split(',') if x] or None
    if a.seams:
        check_seams(table, make_walk(st))
        return
    if a.jerk:                                              # one-frame pops: second difference of every part's pose over the clip
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        rig = build(st)
        for name, (n, fps, loop, fn) in table.items():
            if name.startswith('walk'):
                continue
            pts = []
            for i in range(n):
                rig.reset()
                fn(rig, i / n)
                bpy.context.view_layer.update()
                pts.append({k: (o.matrix_world @ Vector((0, 0, 0)), o.matrix_world @ Vector((.2, .1, .3))) for k, o in rig.piv.items()})
            rows = []
            for i in range(n):
                a_, b_, c_ = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
                worst, wp = 0.0, ''
                for k in b_:
                    for j in (0, 1):
                        sd = ((c_[k][j] - b_[k][j]) - (b_[k][j] - a_[k][j])).length
                        if sd > worst:
                            worst, wp = sd, k
                rows.append((worst, i, wp))
            print('JERK %-7s' % name, ' '.join('%d:%.3f(%s)' % (i, w, p_) for w, i, p_ in rows), flush=True)
        return
    if a.slide:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        rig = build(st)
        rig.reset()
        bpy.context.view_layer.update()
        rest = _feet(rig)
        for name, (n, fps, loop, fn) in table.items():
            if name.startswith('walk'):
                continue
            worst, wl = 0.0, ''
            for i in range(n + 1):
                rig.reset()
                fn(rig, i / n)
                bpy.context.view_layer.update()
                for leg, (x, y, z) in _feet(rig).items():
                    x0, y0, z0 = rest[leg]
                    if z - z0 < .008:                                   # on the ground: must not travel
                        d = math.hypot(x - x0, y - y0)
                        if d > worst:
                            worst, wl = d, '%s@%d' % (leg, i)
            print('SLIDE %-8s worst planted-foot drift %.3f units  %s' % (name, worst, wl), flush=True)
        return
    if a.attach:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        bad = attach_gate(build(st), table)
        print('DETACHED', len(bad), bad[:30])
        return
    if a.ground or a.clear:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        rig = build(st)
        if a.ground:
            bad = mrg.ground_report(rig, table)
            print('BELOW GROUND', len(bad), bad[:20])
        if a.clear:
            c, rr = CLEAR[st]
            bad = mrg.clearance(rig, table, body='body', ellipsoid=((c[0], c[1], c[2] - rig.dz), rr),
                                watch=('legf_p', 'legf_n', 'legh_p', 'legh_n', 'head', 'tail'), limit=.25)
            print('CLEARANCE', len(bad), bad[:20])
        return
    if a.fire:
        import json
        from bpy_extras.object_utils import world_to_camera_view as w2c
        AN = (('c0', 'flame', (.34, 0, .02)), ('c1', 'flame', (.21, 0, .07)), ('c2', 'flame', (.08, 0, .08)),
              ('c3', 'flame', (-.06, 0, .075)), ('c4', 'flame', (-.20, 0, .07)), ('c5', 'flame', (-.40, 0, .05)),
              ('c6', 'flame', (-.64, 0, .0)), ('tail', 'tailf', (0, 0, 0)), ('head', 'head', (.157, 0, .067)))
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        gb.FW, gb.FH = 560, 448
        gb.ANIMS = {k: v for k, v in table.items() if k not in ('walk', 'walk_in', 'walk_out')}
        rig = build(st)
        gb.engine(1)
        gb.shadow_catcher(5.0)
        kk_ = STG[st][0] / 1.12                                              # anchors are laid out for stage 3: scale to the body
        pts = []
        for nm_, part_, off_ in AN:
            pair = []
            for o_ in ((0, 0, 0), (0, 0, .1)):
                e_ = bpy.data.objects.new('an_%s' % nm_, None)
                bpy.context.scene.collection.objects.link(e_)
                e_.parent = rig.piv[part_]
                e_.location = ((off_[0] + o_[0]) * kk_, (off_[1] + o_[1]) * kk_, (off_[2] + o_[2]) * kk_)
                pair.append(e_)
            pts.append(pair)
        res = {'frame': [560, 448], 'order': [n_ for n_, _, _ in AN], 'views': {}}
        for view in ('front', 'back'):
            gb.battle_camera(rig, gb.VIEWS[view])
            sc_, cam_ = bpy.context.scene, bpy.context.scene.camera
            clips = {}
            for name, (n, fps, loop, fn) in table.items():
                if name.startswith('walk'):
                    continue
                frames = []
                for i in range(n):
                    rig.reset()
                    fn(rig, i / n)
                    bpy.context.view_layer.update()
                    row = []
                    for e0, e1 in pts:
                        v0 = w2c(sc_, cam_, e0.matrix_world.translation)
                        v1 = w2c(sc_, cam_, e1.matrix_world.translation)
                        x0_, y0_ = v0.x * 560, (1 - v0.y) * 448
                        x1_, y1_ = v1.x * 560, (1 - v1.y) * 448
                        row += [round(x0_, 1), round(y0_, 1), round(x1_ - x0_, 2), round(y1_ - y0_, 2)]
                    frames.append(row)
                clips[name] = frames
            res['views'][view] = clips
        json.dump(res, open(os.path.abspath(a.fire), 'w'), separators=(',', ':'))
        print('FIRE anchors written', a.fire, {v: {k: len(f) for k, f in c.items()} for v, c in res['views'].items()})
        return
    if a.still:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        gb.FW, gb.FH = int(560 * a.scale), int(448 * a.scale)
        gb.ANIMS = {k: v for k, v in table.items() if k not in ('walk', 'walk_in', 'walk_out')}
        rig = build(st)
        gb.engine(a.samples)
        cy_ = bpy.context.scene.cycles
        cy_.use_adaptive_sampling = False                    # same fixed noise pattern as the real bake: frames must not shimmer
        cy_.seed = 7
        cy_.use_animated_seed = False
        if os.environ.get('TIGER_FILTER'):
            cy_.pixel_filter_type = 'BLACKMAN_HARRIS'
            cy_.filter_width = float(os.environ['TIGER_FILTER'])   # test: wider pixel filter against sub-pixel popping
        if os.environ.get('TIGER_NODENOISE'):
            cy_.use_denoising = False                        # test: is the speckle the denoiser?
        gb.shadow_catcher(5.0)
        sh = gb.contact_shadow(0)
        sh.scale = (cfg['shadow'][0], cfg['shadow'][1], 1)
        sh.location = (cfg['shadow'][2], 0, .004)
        cam_loc = gb.battle_camera(rig, gb.VIEWS[a.view])
        gb.lights(cam_loc, Vector((0, 0, .5)), .25)
        soften_light()
        anchors = {}
        if os.environ.get('TIGER_ANCHORS'):
            AN = (('c0', 'flame', (.34, 0, .02)), ('c1', 'flame', (.21, 0, .07)), ('c2', 'flame', (.08, 0, .08)),
                  ('c3', 'flame', (-.06, 0, .075)), ('c4', 'flame', (-.20, 0, .07)), ('c5', 'flame', (-.40, 0, .05)),
                  ('c6', 'flame', (-.64, 0, .0)), ('tail', 'tailf', (0, 0, 0)), ('head', 'head', (.157, 0, .067)))
            for nm_, part_, off_ in AN:
                for k_, o_ in (('p', (0, 0, 0)), ('u', (0, 0, .1))):
                    e_ = bpy.data.objects.new('an_%s_%s' % (nm_, k_), None)
                    bpy.context.scene.collection.objects.link(e_)
                    e_.parent = rig.piv[part_]
                    kk_ = STG[st][0] / 1.12                              # anchors are laid out for stage 3: scale to the body
                    e_.location = ((off_[0] + o_[0]) * kk_, (off_[1] + o_[1]) * kk_, (off_[2] + o_[2]) * kk_)
        for spec in a.pose.split(','):
            name, tt = spec.split(':')
            rig.reset()
            table[name][3](rig, float(tt))
            bpy.context.view_layer.update()
            gb.render_frame(os.path.abspath(a.still.replace('.png', '_%s_%s.png' % (name, tt))))
            if os.environ.get('TIGER_ANCHORS'):
                from bpy_extras.object_utils import world_to_camera_view as w2c
                sc_, cam_ = bpy.context.scene, bpy.context.scene.camera
                fr = {}
                for o_ in bpy.data.objects:
                    if o_.name.startswith('an_'):
                        v_ = w2c(sc_, cam_, o_.matrix_world.translation)
                        fr[o_.name[3:]] = [round(v_.x * gb.FW, 1), round((1 - v_.y) * gb.FH, 1)]
                anchors['%s_%s' % (name, tt)] = fr
        if anchors:
            import json
            json.dump(anchors, open(os.path.abspath(a.still.replace('.png', '_anchors.json')), 'w'))
        return
    mrg.bake(lambda: build(st), table, a.out, a.views, a.samples, a.scale, cfg['map_k'], 'tiger', st, cfg['shadow'], only,
             map_anims=('walk', 'walk_in', 'walk_out', 'calm'), headings=a.headings.split(','))


if __name__ == '__main__':
    main()
