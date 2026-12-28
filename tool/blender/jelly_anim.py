"""Ice jellyfish line (jellyfish.py): rigid-voxel rig + ONE idle per stage, attack, hurt, swim (= map walk).

    blender --background --python tool/blender/jelly_anim.py -- --stage 0 --out docs/renders/monsters/jelly_anim/s0 \
        [--views front,back,map] [--headings se,ne,nw,sw] [--only idle,attack] [--samples 32] [--scale 1.0]
    ... --seams      every clip starts/ends in exactly the idle rest pose (walk has in/out clips)
    ... --ground     nothing ever goes below the floor, in any frame
    ... --still x.png --pose idle:0.4 [--view front]

Rig: the bell is ONE mesh (dome, rim, frill; breathing = scaling it, no seams). Eyes, brows, mouth, crown and shoulder crystals ride on the bell.
Every tentacle = 3 rigid segments (curled arms 4) chained root -> tip, a ball in the upper segment's colour covers each joint.
Tentacles hang from the ROOT (not the bell) so squeezing the bell never distorts them.
Idles (all different, real breathing = the bell swells):
    Stufe 1 pearl jelly   = looks around (slow yaw left and right), blinks, tentacles trail
    Stufe 2 crown jelly   = greeting: both curled arms lift out and wave, bell tips back proudly
    Stufe 3 frost sovereign = majestic: every tentacle fans out like a cloak, big inhale, crown nods, eyes half closed
Combat: anticipation (squeeze + pull back) -> strike (lunge forward, tentacles whip) -> follow-through -> recovery; hurt = recoil + squash.
Swim (map): bell pulse once per cycle, body bobs, tentacles trail behind with lag.
Nothing floats free, nothing ever flickers: every part is one rigid voxel mesh moved as a block (see feedback-animation-principles).
Rotations as in monster_rig: rot y > 0 tips the top FORWARD; rot x = roll; rot z = yaw.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glimmergnaw_bake as gb  # noqa: E402
import jellyfish as jf  # noqa: E402
import monster_rig as mrg  # noqa: E402
import phoenix_anim as pa  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
from monster_rig import Pose, blink, breath, burst, osc, pulse, ramp  # noqa: E402
import live_anchors as la  # noqa: E402

FLOOR = [0.0]
KS = [1.0]
SCALE = {0: 1.5, 1: 1.15, 2: 1.05}
CFG = {
    0: dict(shadow=(.40, .40, 0.0), map_k=1.4, idle_frames=60),
    1: dict(shadow=(.46, .46, 0.0), map_k=1.9, idle_frames=60),
    2: dict(shadow=(.52, .52, 0.0), map_k=2.1, idle_frames=60),
}
HOVER = .05            # the whole jelly floats this much (x model scale) above its rest height so it can bob without ever dipping below the floor
TIPS = {}              # tentacle name -> (outward x, outward y) unit vector, from its root


# ── rig ───────────────────────────────────────────────────────────────────────────────────────────────
def build(st):
    pal = jf.pal_for(st)
    b = pa.G(pal, 1.0)
    tw.DEPTH = 8
    jf.build(b, st)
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
    J = {n: S(v) for n, v in jf.JOINTS.items()}
    bp = J['bell']
    parts = {'bell': (None, bp), 'head': ('bell', bp), 'mouth': ('bell', bp), 'mantle': ('bell', bp), 'crown': ('bell', J['crown']),
             'eye_p': ('bell', J['eye']), 'eye_n': ('bell', (J['eye'][0], -J['eye'][1], J['eye'][2]))}
    for name, nseg in jf.TENTS:
        for s in range(nseg):
            key = '%s_%d' % (name, s)
            parts[key] = (None if s == 0 else '%s_%d' % (name, s - 1), J[key])
        x, y = J[name + '_0'][0], J[name + '_0'][1]
        n = math.hypot(x, y) or 1.0
        TIPS[name] = (x / n, y / n) if name.startswith('t') else (0.0, 1.0 if name == 'c1' else -1.0)
    missing = [g for g in groups if g not in parts]
    if missing:
        raise RuntimeError('groups without a rig part (would vanish): %s' % missing)
    rig = mrg.Rig(parts, groups)
    rig.face.scale = (1 / k, 1 / k, 1 / k)
    rig.k = k
    rig.dz = dz
    KS[0] = k
    rig.vox = [v for v in rig.vox if len(v.data.vertices)]
    print('PARTS', len(rig.vox))
    rig.reset()
    FLOOR[0] = mrg.lowest_z(rig)
    return rig


def fin(r, P):
    r.apply(P)
    if hasattr(r, 'vox'):
        d = FLOOR[0] - mrg.lowest_z(r)
        if d > 0.0005:
            r.root.location = r.root.location + Vector((0, 0, d * r.k))


def tents(st=None):
    return [(n, s) for n, s in jf.TENTS]


def phase(name):
    return (sum(ord(c) * (i + 3) for i, c in enumerate(name)) % 100) / 100.0 * 2 * math.pi


def swing(P, name, seg, amount, ang=None):
    """Swing segment `seg` of a tentacle OUTWARD from the bell by `amount` degrees (negative = inward)."""
    ox, oy = TIPS[name]
    P.add('%s_%d' % (name, seg), rot=(amount * oy, -amount * ox, 0))


def lash(P, name, seg, amount):
    """Swing a segment FORWARD (tip towards +x) by `amount` degrees (negative = backwards)."""
    P.add('%s_%d' % (name, seg), rot=(0, -amount, 0))


def drift(P, t, cyc=2, amp=7.0):
    """Tentacles always ripple: a travelling wave runs down each one (own phase per tentacle). Whole cycles only, so every clip starts and ends alike."""
    for name, nseg in jf.TENTS:
        ph0 = phase(name)
        for s in range(nseg):
            w = 2 * math.pi * cyc * t + ph0 - s * 1.1
            a = amp * (.35 + .30 * s)
            P.add('%s_%d' % (name, s), rot=(a * math.sin(w), a * .8 * math.sin(w + 1.3), 0))


def base(P, t, k=2, pulse_amp=1.0):
    """The jelly never stands still: a real swim pulse - the bell squeezes (narrow + tall), the body shoots up, then the bell relaxes and
    the body sinks while the tentacles trail behind and flare; the crown follows with a lag."""
    c = breath(t, k, 0.0)                    # contraction 0..1
    up = breath(t, k, .14) - breath(0, k, .14)   # zero at t=0/1: the rest pose never depends on the pulse strength
    fl = breath(t, k, .30) - breath(0, k, .30)
    P.grow('bell', -.075 * pulse_amp * c, -.075 * pulse_amp * c, .060 * pulse_amp * c)
    P.add('crown', rot=(0, -2.5 * (breath(t, k, .12) - breath(0, k, .12)), 0))
    K_ = KS[0]
    P.add('root', d=(0, 0, K_ * (HOVER + .10 * pulse_amp * up)))
    for name, nseg in jf.TENTS:
        for s in range(nseg):
            swing(P, name, s, (-9 * c + 14 * fl) * pulse_amp * (.5 if s == 0 else 1.0))
            lash(P, name, s, -5 * fl * (s + 1) / nseg)
    drift(P, t, 2, 7.0)


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def squeeze(P, v):
    """Extra bell contraction: narrower, taller."""
    P.grow('bell', -.12 * v, -.12 * v, .08 * v)


def wiggle(P, t, amp, f, env):
    """Excited tentacle wriggle: every tentacle whips side to side, travelling wave."""
    for name, nseg in jf.TENTS:
        for s in range(nseg):
            w = osc(t, f, phase(name) / (2 * math.pi) - s * .12)
            P.add('%s_%d' % (name, s), rot=(amp * env * w * (.4 + .3 * s), amp * .6 * env * math.sin(2 * math.pi * f * t + phase(name) - s * 1.4), 0))


# ── idles ─────────────────────────────────────────────────────────────────────────────────────────────
def idle_s0(r, t):
    """Pearl jelly (playful): bouncy swim pulses, looks around with its whole body, two big excited hops, wriggles all its tentacles, blinks."""
    P = Pose()
    base(P, t, 4, 1.15)
    K_ = KS[0]
    look = math.sin(2 * math.pi * t) * pulse(t, .03, .16, .84, .97)
    P.add('root', rot=(0, 0, 26 * look))
    P.add('bell', rot=(5 * math.sin(2 * math.pi * 2 * t), 3 * look, 0))
    hop = pulse(t, .26, .32, .34, .42) + pulse(t, .62, .68, .70, .78)
    P.add('root', d=(0, 0, K_ * .20 * hop), rot=(0, -5 * hop, 0))
    squeeze(P, .8 * (pulse(t, .20, .26, .28, .31) + pulse(t, .56, .62, .64, .67)))
    wiggle(P, t, 24, 5, pulse(t, .44, .50, .58, .64) + pulse(t, .84, .88, .94, .98) * .6)
    eyes(P, blink(t, .12) + blink(t, .50) + blink(t, .80))
    fin(r, P)


def idle_s1(r, t):
    """Crown jelly (performer): lifts both curled arms and waves them big, sways and bows with the music, little hop, crown nods."""
    P = Pose()
    base(P, t, 3, 1.1)
    K_ = KS[0]
    up = pulse(t, .06, .20, .80, .94)
    wave = osc(t, 5) * pulse(t, .20, .27, .72, .80)
    sway = math.sin(2 * math.pi * 2 * t) * up
    P.add('root', d=(0, 0, K_ * .16 * pulse(t, .46, .52, .54, .62)), rot=(5 * sway, -4 * up, 16 * sway))
    P.add('bell', rot=(0, -8 * up, 0))
    P.add('crown', rot=(0, -4 * up + 4 * wave, 5 * wave))
    for nm, sg in (('c0', -1), ('c1', 1)):
        swing(P, nm, 0, 52 * up)
        swing(P, nm, 1, 40 * up + 14 * wave)
        swing(P, nm, 2, 20 * up + 30 * wave)
        swing(P, nm, 3, 8 * up + 40 * wave)
        lash(P, nm, 1, -24 * up)
        lash(P, nm, 2, 20 * wave * sg)
    wiggle(P, t, 12, 3, up * .8)
    eyes(P, blink(t, .05) + blink(t, .60) + blink(t, .86))
    fin(r, P)


def idle_s2(r, t):
    """Frost sovereign (majestic): rises, a slow deep inhale, every tentacle fans out like a cloak with a ripple running through it, arms spread, crown rocks."""
    P = Pose()
    base(P, t, 2, 1.25)
    K_ = KS[0]
    reign = pulse(t, .08, .30, .70, .92)
    P.add('bell', rot=(0, -5 * reign, 0))
    P.add('root', d=(0, 0, K_ * .24 * reign), rot=(0, 0, 10 * math.sin(2 * math.pi * 1 * t) * reign))
    P.add('crown', rot=(5 * math.sin(2 * math.pi * 3 * t) * reign, -4 * reign, 0))
    for name, nseg in jf.TENTS:
        a = 40 if name.startswith('c') else 30
        for s in range(nseg):
            ripple = 1.0 + .45 * math.sin(2 * math.pi * 3 * t - s * 1.0 + phase(name))
            swing(P, name, s, a * reign * ripple * (.55 if s == 0 else 1.0))
    eyes(P, .50 * reign + blink(t, .80))
    fin(r, P)


# ── combat ────────────────────────────────────────────────────────────────────────────────────────────
def make_attack(st):
    reach = (.55, .65, .75)[st]
    arms = (0.0, 1.0, 1.0)[st]
    flare = (14.0, 24.0, 40.0)[st]

    def pose_attack(r, t):
        P = Pose()
        base(P, t, 1, .6)
        K_ = KS[0]
        ant = pulse(t, .02, .26, .30, .36)                       # squeeze hard, rise, pull back, coil the tentacles
        strike = pulse(t, .30, .40, .46, .64)                    # lunge
        land = pulse(t, .46, .56, .62, .86)                      # squash on impact
        squeeze(P, 1.5 * ant * (1 - strike))
        P.grow('bell', .10 * land, .10 * land, -.14 * land)
        P.add('root', d=(-.25 * reach * K_ * ant + 1.25 * reach * K_ * strike, 0, K_ * (.16 * ant + .05 * strike)),
              rot=(0, -12 * ant + 34 * strike, 10 * (strike - ant) * (1 if st != 1 else -1)))
        P.add('bell', rot=(0, -12 * ant + 20 * strike, 0))
        P.add('crown', rot=(0, -8 * ant + 14 * strike - 10 * land, 0))
        for name, nseg in jf.TENTS:
            arm = name.startswith('c')
            for s in range(nseg):
                lag = s * .05
                w = pulse(t, .30 + lag, .42 + lag, .52 + lag, .76 + lag)           # the whip travels down the tentacle
                gather = ant * (1 - strike)
                big = 1.7 if (arm and arms) else 1.0
                lash(P, name, s, (-26 * gather + (46 + 18 * s) * w * big) * (.6 if s == 0 else 1.0))
                swing(P, name, s, (flare * strike - 20 * gather) * (.5 if s == 0 else 1.0))
        eyes(P, .6 * ant + .6 * strike)
        fin(r, P)
    return pose_attack


def make_hurt(st):
    def pose_hurt(r, t):
        P = Pose()
        base(P, t, 1, .5)
        K_ = KS[0]
        hit = pulse(t, .0, .16, .34, .74)
        shake = burst(t, .10, 5, 3.0, 1.0) * pulse(t, .10, .12, .55, .90)
        P.add('root', d=(-.34 * K_ * hit, 0, K_ * .12 * pulse(t, .02, .16, .22, .5)), rot=(8 * shake, -14 * hit, 10 * shake))
        P.grow('bell', .10 * hit, .10 * hit, -.15 * hit)
        P.add('bell', rot=(7 * shake, -8 * hit, 0))
        P.add('crown', rot=(0, 10 * shake, 6 * shake))
        for name, nseg in jf.TENTS:
            for s in range(nseg):
                swing(P, name, s, (40 * hit + 16 * shake * (s + 1) / nseg) * (.5 if s == 0 else 1.0))
        eyes(P, .9 * hit)
        fin(r, P)
    return pose_hurt


# ── swim (the map "walk") ─────────────────────────────────────────────────────────────────────────────
def make_walk(st):
    def pose_walk(r, t):
        """Strong pulse swim: squeeze and shoot forward, relax and glide; tentacles trail behind with a travelling lag, the bell rocks."""
        P = Pose()
        base(P, t, 1, 1.3)
        K_ = KS[0]
        p = breath(t, 1, 0.0)
        P.add('root', d=(.07 * K_ * math.sin(2 * math.pi * (t - .05)), 0, 0), rot=(3 * math.sin(2 * math.pi * t), 5 * math.sin(2 * math.pi * (t - .1)), 0))
        squeeze(P, .7 * p)
        P.add('bell', rot=(0, 4 * math.sin(2 * math.pi * (t - .1)), 0))
        for name, nseg in jf.TENTS:
            for s in range(nseg):
                w = breath(t, 1, .12 + .08 * s)
                lash(P, name, s, -14 * w)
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
    """The always-on soft loop: a slow, small swim pulse (no big bob), tentacles ripple, the bell sways a hair, the crown follows."""
    P = Pose()
    base(P, t, 2, .35)
    P.add('bell', rot=(1.5 * osc(t, 1), 1.2 * osc(t, 2), 0))
    P.add('root', rot=(0, 0, 3.0 * osc(t, 1)))
    eyes(P, blink(t, .62))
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
    ap.add_argument('--out', default='docs/renders/monsters/jelly_anim/tmp')
    ap.add_argument('--views', default='front')
    ap.add_argument('--headings', default='se,ne,nw,sw')
    ap.add_argument('--only', default='')
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--seams', action='store_true')
    ap.add_argument('--ground', action='store_true')
    ap.add_argument('--still')
    ap.add_argument('--pose')
    ap.add_argument('--view', default='front')
    ap.add_argument('--fire', help='write the per-frame live-element anchors (fire.json format) of every clip, no rendering')
    a = ap.parse_args(argv)
    st = a.stage
    cfg = CFG[st]
    KS[0] = SCALE[st]
    # the tentacle table (TIPS / TENTS) is needed by the pose functions, so build the rig once (cheap) before anything else
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K._mats.clear()
    rig = build(st)
    table = anims(st)
    only = [x for x in a.only.split(',') if x] or None
    if a.seams:
        check_seams(table, make_walk(st))
        return
    if a.ground:
        bad = mrg.ground_report(rig, table)
        print('BELOW GROUND', len(bad), bad[:20])
        return
    if a.fire:
        gb.FW, gb.FH = 560, 448
        gb.engine(1)
        AN = la.auto(rig, line=('bell',), carriers=('bell',), tail=None, head='crown', lo=.10, hi=.90)
        la.export(rig, table, AN, a.fire, cfg['map_k'])
        return
    if a.still:
        gb.FW, gb.FH = int(560 * a.scale), int(448 * a.scale)
        gb.ANIMS = {k: v for k, v in table.items() if k not in ('walk', 'walk_in', 'walk_out')}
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
    mrg.bake(lambda: build(st), table, a.out, a.views, a.samples, a.scale, cfg['map_k'], 'jelly', st, cfg['shadow'], only,
             map_anims=('walk', 'walk_in', 'walk_out', 'calm'), headings=a.headings.split(','))


if __name__ == '__main__':
    main()
