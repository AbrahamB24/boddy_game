"""Blossom deer line (deer.py): rigid-voxel rig + ONE idle per stage (with songbirds that FLY IN and OUT), attack, hurt, walk.

    blender --background --python tool/blender/deer_anim.py -- --stage 0 --out docs/renders/monsters/deer_anim/s0 \
        [--views front,back,map] [--headings se,ne,nw,sw] [--only idle,attack] [--samples 32] [--scale 1.0]
    ... --seams      every clip starts/ends in the rest pose (walk has in/out clips)
    ... --ground     nothing ever goes below the floor, in any frame
    ... --clear      legs never sink into the body ellipsoid
    ... --still x.png --pose idle:0.4 [--view front]

Idles (one per stage, all different, real breathing in the body, birds come INTO the picture and leave it again):
    Stufe 1 fawn   = a blue tit lands on the antler stump; the fawn looks up cross-eyed, ears prick, tail wags; the bird flies off, the fawn sniffs
    Stufe 2 young  = a blue tit lands on the right antler; the deer slowly turns its head to it, bird chirps and hops; follows it away with its eyes
    Stufe 3 stag   = a blue tit and a yellow bird land on the antlers; the stag lifts its head proudly, chest out, then shakes the antlers - both flutter up and settle - and leave
Combat: anticipation -> strike -> follow-through -> recovery (fawn head-butt, young antler thrust + stomp, stag rears and sweeps the antlers up); hurt = recoil.
Walk: diagonal gait, planted hooves, knees flex while a leg swings forward, head counter-motion, antlers sway.
Rotations as in monster_rig: rot y > 0 tips the top FORWARD; rot x = roll; rot z = yaw (towards +y).
Birds are NOT in the camera fit and sit far away (outside the frame) in every clip except idle.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deer as dr  # noqa: E402
import glimmergnaw_bake as gb  # noqa: E402
import monster_rig as mrg  # noqa: E402
import phoenix_anim as pa  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
from monster_rig import Pose, blink, burst, osc, pulse, ramp  # noqa: E402
import live_anchors as la  # noqa: E402

SG = {'p': 1, 'n': -1}
FLOOR = [0.0]
KS = [1.0]                      # model scale of the current rig (finer voxels); pose offsets are in scaled rig units
SCALE = {0: 1.7, 1: 1.5, 2: 1.3}
CFG = {
    0: dict(shadow=(.30, .17, -.01), map_k=1.25, idle_frames=60),
    1: dict(shadow=(.38, .13, -.02), map_k=1.75, idle_frames=60),
    2: dict(shadow=(.46, .20, -.02), map_k=1.95, idle_frames=60),
}
LEGS = (('legf_p', 'shinf_p', 'f', 1), ('legf_n', 'shinf_n', 'f', -1), ('legh_p', 'shinh_p', 'h', 1), ('legh_n', 'shinh_n', 'h', -1))


# ── rig ───────────────────────────────────────────────────────────────────────────────────────────────
def build(st):
    pal = dr.pal_for(st)
    b = pa.G(pal, 1.0)
    tw.DEPTH = 8
    dr.build(b, st, birds=True)
    bpy.context.view_layer.update()
    dz = min((o.matrix_world @ v.co).z for o in b.objs if o.type == 'MESH' for v in o.data.vertices)
    for o in b.objs:
        o.location.z -= dz
    k = SCALE[st]
    bpy.context.view_layer.update()
    for o in b.objs:
        o.matrix_world = Matrix.Scale(k, 4) @ o.matrix_world
    bpy.context.view_layer.update()
    groups = {}
    for o in b.objs:
        groups.setdefault(o['grp'], []).append(o)

    def S(v):
        return (v[0] * k, v[1] * k, (v[2] - dz) * k)
    J = {n: (S(v) if isinstance(v, tuple) else v) for n, v in dr.JOINTS.items() if n not in ('zb', 's', 'sx', 'sy', 'sz')}
    parts = {'torso': ('root', J['torso']), 'body': ('torso', J['torso']), 'tail': ('torso', J['tail']), 'vine': ('torso', J['torso']),
             'neck': ('torso', J['neck']), 'wreath': ('neck', J['neck']), 'head': ('neck', J['head']), 'antler': ('head', J['head'])}
    for s, sg in SG.items():
        parts['ear_' + s] = ('head', (J['ear'][0], sg * J['ear'][1], J['ear'][2]))
        parts['eye_' + s] = ('head', (J['eye'][0], sg * J['eye'][1], J['eye'][2]))
        parts['legf_' + s] = ('torso', (J['legf'][0], sg * J['legf'][1], J['legf'][2]))
        parts['shinf_' + s] = ('legf_' + s, (J['kneef'][0], sg * J['kneef'][1], J['kneef'][2]))
        parts['legh_' + s] = ('torso', (J['legh'][0], sg * J['legh'][1], J['legh'][2]))
        parts['shinh_' + s] = ('legh_' + s, (J['kneeh'][0], sg * J['kneeh'][1], J['kneeh'][2]))
    for (n, sg, kind, base, bs) in dr.BIRDS:
        bj = {a: S(v) for a, v in dr.bird_joints(base, bs).items()}
        parts[n] = ('antler', bj['body'])
        parts[n + '_tail'] = (n, bj['tail'])
        parts[n + '_head'] = (n, bj['head'])
        parts[n + '_jaw'] = (n + '_head', bj['jaw'])
        parts[n + '_wp'] = (n, bj['wp'])
        parts[n + '_wn'] = (n, bj['wn'])
    missing = [g for g in groups if g not in parts]
    if missing:
        raise RuntimeError('groups without a rig part (would vanish): %s' % missing)
    rig = mrg.Rig(parts, groups)
    rig.face.scale = (1 / k, 1 / k, 1 / k)
    rig.k = k
    rig.dz = dz
    KS[0] = k
    rig.vox = [v for v in rig.vox if len(v.data.vertices)]
    print('PARTS', [(v.name, len(v.data.vertices)) for v in rig.vox])
    rig.reset()
    FLOOR[0] = mrg.lowest_z(rig)
    return rig


def fin(r, P):
    r.apply(P)
    if hasattr(r, 'vox'):
        d = FLOOR[0] - mrg.lowest_z(r)
        if d > 0.0005:
            r.root.location = r.root.location + Vector((0, 0, d * r.k))


# ── birds ─────────────────────────────────────────────────────────────────────────────────────────────
def away(sg):
    k = KS[0]
    return Vector((1.2 * k, sg * 1.3 * k, 2.3 * k))


def birds_rest(P):
    """Every clip: all birds sit far outside the frame (and outside the camera fit)."""
    for (n, sg, kind, base, bs) in dr.BIRDS:
        P.add(n, d=tuple(away(sg)))
        P.grow(n, -.998, -.998, -.998)                          # and shrunk to a speck: a head turn can never swing the far-away bird into the frame


def lerp(a, b, w):
    return a + (b - a) * w


def bird_pose(P, n, sg, t, in0, land, off, out, chirps=(), hops=(), flutters=(), look=None):
    """Fly in from outside the frame, land, sit (chirp, hop, flutter), take off, fly out. Adds the DELTA to birds_rest."""
    k = KS[0]
    A = away(sg)
    pos = Vector((0, 0, 0))
    fly, pitch, yaw, flap_amp = 0.0, 0.0, 0.0, 1.0
    flap = osc(t, 17)
    yaw_in = math.degrees(math.atan2(-sg * 1.3, -1.2))
    yaw_out = math.degrees(math.atan2(sg * 1.3, 1.2))
    if t < in0 or t > out:
        pos = A.copy()
    elif t < land:                                              # fly in: decelerate, flare, land
        u = (t - in0) / (land - in0)
        s = gb.smooth(u)
        pos = A * (1 - s) ** 1.8
        pos.z += .10 * k * math.sin(u * math.pi * 2) * (1 - s)
        fly = 1.0 if u < .82 else max(0.0, (1 - u) / .18)
        pitch = 8 * (1 - gb.smooth((u - .45) / .35)) - 24 * gb.smooth((u - .62) / .38) * (1 - gb.smooth((u - .92) / .08))
        yaw = yaw_in * (1 - gb.smooth((u - .35) / .55))
        flap_amp = 1.0 - .3 * gb.smooth((u - .7) / .3)
    elif t < off:                                               # perched
        for h in hops:
            pos.z += .045 * k * pulse(t, h, h + .012, h + .022, h + .034)
        for f0, f1 in flutters:                                 # shaken by the antlers: flutter up and settle
            e = pulse(t, f0, f0 + .02, f1 - .03, f1)
            pos.z += .16 * k * e
            fly = max(fly, e)
    else:                                                       # take off: crouch, jump, climb out
        u = (t - off) / (out - off)
        c = pulse(t, off, off + .012, off + .016, off + .026)
        pos = A * gb.smooth(u) ** 1.8
        pos.z += -.02 * k * (1 - gb.smooth(u * 14)) + .05 * k * pulse(u, 0.02, .12, .2, .4)
        fly = gb.smooth(u * 12)
        pitch = 6 * (1 - gb.smooth(u * 6)) - 10 * gb.smooth(u * 3)
        yaw = yaw_out * gb.smooth(u * 4)
    if in0 <= t <= out:
        P.grow(n, .998, .998, .998)                             # full size only while it is flying/perched (then it is far outside the frame at the ends)
    spread = fly * (55 + 38 * flap * flap_amp)
    P.add(n, d=tuple(pos - A), rot=(0, pitch, yaw))
    P.add(n + '_wp', rot=(spread, 0, 0))
    P.add(n + '_wn', rot=(-spread, 0, 0))
    P.add(n + '_tail', rot=(0, 6 * fly * flap + (-18 if fly > .5 and t < land else 0) * fly, 0))
    chirp = max([pulse(t, c0, c0 + .008, c0 + .02, c0 + .03) for c0 in chirps] or [0.0])
    P.add(n + '_jaw', rot=(0, 26 * chirp, 0))
    P.add(n + '_head', rot=(0, -9 * chirp - 4 * fly, (look or (lambda tt: 0))(t)))
    P.add(n, d=(0, 0, 0))


# ── shared pieces ─────────────────────────────────────────────────────────────────────────────────────
def base(P, t, k=2):
    """Never still, never inflating (user 2026-12-09): soft integer-frequency sines, zero at t=0 and t=1 - weight shift, neck and
    head drift, ear twitch, tail flick. k>=2 full (calm/idle), k=1 half (under attack/hurt/walk)."""
    a = 1.0 if k >= 2 else .5
    P.add('torso', rot=(.6 * a * osc(t, 1), .5 * a * osc(t, 2), .8 * a * osc(t, 1)))
    P.add('neck', rot=(0, 1.5 * a * osc(t, 2), 2.0 * a * osc(t, 1)))
    P.add('head', rot=(1.2 * a * osc(t, 3), 1.5 * a * osc(t, 2), 3.0 * a * osc(t, 1)))
    P.add('ear_p', rot=(0, 0, 4.0 * a * osc(t, 3)))
    P.add('ear_n', rot=(0, 0, -4.0 * a * osc(t, 2)))
    P.add('tail', rot=(0, 2.0 * a * osc(t, 2), 6.0 * a * osc(t, 1)))
    P.add('antler', rot=(0, .0, 0))
    birds_rest(P)


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def ears(P, flick, prick=0.0):
    """Ears: flick = quick twitch (rot z), prick = both turn up/forward."""
    P.add('ear_p', rot=(-16 * prick + 8 * flick, -10 * prick, 12 * flick))
    P.add('ear_n', rot=(16 * prick, -10 * prick, -4 * flick))


def stand_on_four(P, t):
    pass


# ── idles ─────────────────────────────────────────────────────────────────────────────────────────────
def idle_s0(r, t):
    """Fawn: a blue tit lands on the antler stump; the fawn looks up cross-eyed, ears prick, tail wags; bird leaves; fawn sniffs."""
    P = Pose()
    base(P, t, 3)
    notice = pulse(t, .10, .24, .64, .78)                       # looks up at the bird
    cock = pulse(t, .34, .42, .56, .64)                         # tilts its head at the chirping bird
    sniff = pulse(t, .84, .88, .93, .97)
    bob = osc(t, 6) * sniff
    P.add('neck', rot=(0, -8 * notice + 14 * sniff, 4 * cock))
    P.add('head', rot=(8 * cock, -12 * notice + 8 * sniff + 3 * bob, 10 * notice))
    P.add('torso', rot=(0, -2 * notice + 3 * sniff, 0))
    ears(P, burst(t, .52, 8, 6) * cock, .9 * notice)
    wag = pulse(t, .34, .40, .60, .68)
    P.add('tail', rot=(0, 6 * wag, 24 * wag * osc(t, 7)))
    for s in SG:
        P.add('legf_' + s, rot=(0, 4 * sniff, 0))
    eyes(P, blink(t, .30) + blink(t, .72))
    bird_pose(P, 'b1', 1, t, .08, .30, .66, .90, chirps=(.40, .47, .54), hops=(.44, .59),
              look=lambda tt: 14 * pulse(tt, .38, .42, .55, .60) - 10 * pulse(tt, .44, .46, .50, .54))
    fin(r, P)


def idle_s1(r, t):
    """Young deer: slowly turns its head to the blue tit on the right antler, bird chirps and hops, follows it away with its eyes."""
    P = Pose()
    base(P, t, 3)
    turn = gb.curve(t, [(0, 0), (.22, 0), (.38, 1), (.66, 1), (.78, .5), (.92, 0), (1, 0)])
    up = pulse(t, .26, .36, .68, .84)
    P.add('neck', rot=(-3 * turn, -5 * up, 10 * turn))
    P.add('head', rot=(3 * turn, -9 * up, 14 * turn))
    P.add('torso', rot=(0, 0, 3 * turn))
    ears(P, burst(t, .44, 7, 5) * turn + burst(t, .62, 7, 6) * turn, .7 * turn)
    for s in SG:
        P.add('legf_' + s, rot=(0, -1.5 * up, 0))
    P.add('tail', rot=(0, 0, 10 * osc(t, 3) * pulse(t, .4, .5, .64, .76)))
    eyes(P, blink(t, .12) + blink(t, .56) + blink(t, .86))
    bird_pose(P, 'b1', 1, t, .06, .26, .72, .94, chirps=(.34, .42, .62), hops=(.46, .53),
              look=lambda tt: 16 * pulse(tt, .30, .34, .48, .52) - 12 * pulse(tt, .54, .56, .66, .70))
    fin(r, P)


def idle_s2(r, t):
    """Stag: two birds land on the antlers; lifts its head proudly, chest out, then shakes the antlers (birds flutter up and settle); birds leave."""
    P = Pose()
    base(P, t, 2)
    proud = pulse(t, .30, .44, .66, .84)
    shake = burst(t, .50, 6.0, 5.0) * pulse(t, .50, .52, .60, .64)
    P.add('torso', rot=(0, -3 * proud, 0))
    P.add('neck', rot=(0, -9 * proud, 3 * shake))
    P.add('head', rot=(2 * shake, -9 * proud - 2 * abs(shake), 16 * shake))
    for s in SG:
        P.add('legf_' + s, rot=(0, -3 * proud, 0))
    ears(P, burst(t, .70, 7, 6) * proud, .5 * proud)
    P.add('tail', rot=(0, -5 * proud, 8 * osc(t, 2) * proud))
    eyes(P, blink(t, .18) + blink(t, .76))
    fl = ((.52, .62),)
    bird_pose(P, 'b1', 1, t, .04, .24, .72, .92, chirps=(.34, .42), hops=(.46,), flutters=fl,
              look=lambda tt: 12 * pulse(tt, .30, .34, .44, .48))
    bird_pose(P, 'b2', -1, t, .10, .30, .78, .98, chirps=(.38, .66), hops=(.58,), flutters=fl,
              look=lambda tt: -12 * pulse(tt, .36, .40, .48, .52))
    fin(r, P)


# ── combat ────────────────────────────────────────────────────────────────────────────────────────────
def make_attack(st):
    A = (.8, 1.0, 1.2)[st]
    k = lambda: KS[0]  # noqa: E731

    def attack(r, t):
        """Anticipation (weight back, head down) -> thrust forward with head/antlers (strike) -> follow-through -> settle."""
        P = Pose()
        base(P, t, 1)
        K_ = k()
        wind = gb.curve(t, [(0, 0), (.24, 1), (.32, 1), (.40, 0), (1, 0)])
        lunge = pulse(t, .32, .42, .60, .86)
        sweep = gb.curve(t, [(0, 0), (.34, 0), (.42, 1), (.52, -.5), (.66, 0), (1, 0)])
        stomp = pulse(t, .12, .20, .26, .34)
        P.add('root', d=(.12 * A * lunge * K_, 0, -.02 * A * wind * K_ + .02 * A * pulse(t, .32, .38, .42, .5) * K_),
              rot=(0, -4 * wind + 5 * lunge, 0))
        P.add('torso', rot=(0, -4 * wind + 4 * lunge, 0))
        if st == 0:                                                  # fawn: head-butt
            P.add('neck', rot=(0, -6 * wind + 20 * max(0, sweep), 0))
            P.add('head', rot=(0, -4 * wind + 14 * max(0, sweep), 0))
        elif st == 1:                                                # young: stamp the right fore hoof, then antler thrust
            P.add('legf_p', d=(0, 0, .07 * K_ * stomp), rot=(0, -28 * stomp, 0))
            P.add('shinf_p', rot=(0, 40 * stomp, 0))
            P.add('neck', rot=(0, 8 * wind + 26 * max(0, sweep), 0))
            P.add('head', rot=(0, 6 * wind + 14 * max(0, sweep), 0))
        else:                                                        # stag: rears the forehand, slams down and sweeps the antlers up
            rear = gb.curve(t, [(0, 0), (.20, 1), (.34, 1), (.42, 0), (1, 0)])
            P.add('torso', rot=(0, -12 * rear, 0))
            for s in SG:
                P.add('legf_' + s, d=(0, 0, .06 * K_ * rear), rot=(0, -34 * rear, 0))
                P.add('shinf_' + s, rot=(0, 50 * rear, 0))
            P.add('neck', rot=(0, -10 * rear + 34 * max(0, sweep) - 22 * min(0, sweep), 0))
            P.add('head', rot=(0, -6 * rear + 18 * max(0, sweep) - 16 * min(0, sweep), 0))
        for s in SG:
            P.add('legh_' + s, rot=(0, -8 * wind + 6 * lunge, 0))
        P.add('tail', rot=(0, -10 * wind + 8 * lunge, 8 * osc(t, 2) * lunge))
        ears(P, 0, -.6 * lunge)
        eyes(P, .25 * wind)
        fin(r, P)
    return attack


def make_hurt(st):
    def pose_hurt(r, t):
        P = Pose()
        base(P, t, 1)
        K_ = KS[0]
        hit = gb.curve(t, [(0, 0), (.15, 1), (.40, .5), (.70, .12), (1, 0)])
        wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
        P.add('root', d=(-.07 * K_ * hit, .01 * K_ * wob, 0), rot=(3 * wob, -5 * hit, 4 * wob))
        P.add('torso', rot=(0, -4 * hit, 0))
        P.add('neck', rot=(0, -10 * hit, 5 * wob))
        P.add('head', rot=(0, -14 * hit, 8 * wob))
        for s in SG:
            P.add('legf_' + s, rot=(0, 7 * hit, 0))
        P.add('tail', rot=(0, -12 * hit, 14 * hit * math.cos(t * 6)))
        ears(P, 0, -1.0 * hit)
        eyes(P, .9 * hit)
        fin(r, P)
        r.flash(.9 if t < .12 else (.45 if t < .28 else 0.0))
    return pose_hurt


def make_walk(st):
    def pose_walk(r, t):
        """Diagonal gait (right fore + left hind, then the other pair); a leg lifts and its knee flexes only while swinging forward."""
        P = Pose()
        base(P, t, 1)
        K_ = KS[0]
        s = 2 * math.pi * t
        amp = (20, 22, 22)[st]
        lift = (.03, .05, .055)[st] * K_
        flex = (38, 44, 44)[st]
        for nm, sg in (('p', 1), ('n', -1)):
            for pre, ph_ in (('f', 0.0), ('h', math.pi)):
                a = s + ph_ + (0 if sg > 0 else math.pi)
                lf = max(0.0, math.cos(a))
                P.add('leg%s_%s' % (pre, nm), d=(0, 0, lift * lf), rot=(0, -amp * math.sin(a), 0))
                P.add('shin%s_%s' % (pre, nm), rot=(0, flex * lf * lf, 0))
        P.add('root', d=(0, 0, .010 * K_ * (1 - math.cos(2 * s)) / 2), rot=(-1.5 * math.sin(s), 1.0 * math.cos(2 * s), 1.5 * math.sin(s)))
        P.add('torso', rot=(1.2 * math.sin(s), -.8 * math.cos(2 * s), 0))
        P.add('neck', rot=(0, 2.2 * math.cos(2 * s + .6), -2 * math.sin(s)))
        P.add('head', rot=(0, -2.5 * math.cos(2 * s + .6), -2.5 * math.sin(s)))
        P.add('antler', rot=(1.0 * math.sin(s + 1.0), 0, 0))
        P.add('tail', rot=(0, 2 * math.cos(2 * s), 7 * math.sin(s + .8)))
        ears(P, .25 * max(0, math.sin(s * 2)), 0)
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
    """The always-on soft loop (player: calm, then now and then the special idle with the birds)."""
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
    KS[0] = 1.0
    dr.BIRDS[:] = [('b1', 1, 'blue', (0, 0, 0), .2)] + ([('b2', -1, 'yellow', (0, 0, 0), .2)] if len(dr.BIRDS) > 1 else [])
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


CLEAR = {   # body ellipsoid in MODEL units (before SCALE): centre, radii (set from the stage config at run time)
}


def clear_ellipsoid(st):
    c = dr.stage_cfg(st)
    s = c['s']
    sx, sy, sz = s * c['bl'], s * c['bw'], s * c['bd']
    return (0, 0, c['H'] * s), (.40 * sx, .17 * sy, .17 * sz)


# the camera must frame the deer only: birds and petals fly in from OUTSIDE the picture
_orig_battle_camera = gb.battle_camera


def _battle_camera(rig, direction, pad=0.24):
    keep = rig.vox
    rig.vox = [v for v in keep if not v.name.startswith(('vox_b1', 'vox_b2'))]
    try:
        return _orig_battle_camera(rig, direction, pad)
    finally:
        rig.vox = keep


gb.battle_camera = _battle_camera


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', type=int, required=True)
    ap.add_argument('--out', default='docs/renders/monsters/deer_anim/tmp')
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
    KS[0] = SCALE[st]
    dr.BIRDS[:] = [('b1', 1, 'blue', (0, 0, 0), .2)] + ([('b2', -1, 'yellow', (0, 0, 0), .2)] if st == 2 else [])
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
            c, rr = clear_ellipsoid(st)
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
        AN = la.auto(rig, line=('body',), carriers=('torso',), tail='tail', head='antler', lo=.12, hi=.88)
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
    mrg.bake(lambda: build(st), table, a.out, a.views, a.samples, a.scale, cfg['map_k'], 'deer', st, cfg['shadow'], only,
             map_anims=('walk', 'walk_in', 'walk_out', 'calm'), headings=a.headings.split(','))


if __name__ == '__main__':
    main()
