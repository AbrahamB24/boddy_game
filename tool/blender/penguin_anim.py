"""Ice penguin line (3 stages): jointed rig + ONE idle per stage, attack, hurt, walk (leafwing_anim.py pattern).

    blender --background --python tool/blender/penguin_anim.py -- --stage 0 --out docs/renders/monsters/penguin_anim/s0 \
        [--views front,map] [--headings se,ne] [--only idle,attack] [--samples 32] [--scale 1.0]
    ... --seams      every clip starts/ends in the rest pose (walk has in/out clips)
    ... --ground     nothing ever goes below the floor, in any frame
    ... --still x.png --pose idle:0.4 [--view front]

(Stage numbers here are the code's 0-2 = the user's Stufe 1-3.)
Stufe 1 (s0) round chick     : idle = waddling sway, curious head tilts, two little flipper flaps, tips forward onto its belly and rocks back up
                               attack = winds back, lunges head first with flapping flippers; walk = classic penguin waddle
Stufe 2 (s1) crystal penguin : idle = puffs up, crown shivers, flippers spread twice, looks left and right
                               attack = rears up, claps the flippers forward, beak thrust; walk = heavier waddle
Stufe 3 (s2) ice sovereign   : idle = proud, slow wing beat (up, then a long sweep down), a second smaller beat, looks around
                               attack = crouch, leap, wings slam forward; walk = dignified stride, wings half folded
Wings/flippers are ONE rigid part per side. rot y > 0 tips the top FORWARD; rot x on a wing: sg * a raises the outer edge;
rot z on a wing: sg * a sweeps it back. Parts: torso/body/head/tail, eye_p/n, wing_p/n, foot_p/n.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glimmergnaw_bake as gb  # noqa: E402
import monster_rig as mrg  # noqa: E402
import penguin as pg  # noqa: E402
pg.WITH_FOLDED = True                                    # stage 3 carries a separate FOLDED wing (wingf_) + the spread one (wing_/wingo_)
import phoenix_anim as pa  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402
from monster_rig import Pose, blink, osc, pulse, ramp  # noqa: E402
import live_anchors as la  # noqa: E402

SG = {'p': 1, 'n': -1}
FLOOR = [0.0]
SWEEPF = [0.0]                                            # folded wings also lie BACK along the back
FOLD = [0.0]                                              # stage 3: wings hang folded in the rest pose (user 2026-11-17); the model itself is spread
CFG = {
    0: dict(shadow=(.42, .36, .02), map_k=1.25, pad=.50, idle_frames=40, A=1.0),
    1: dict(shadow=(.52, .44, .02), map_k=1.6, pad=.90, idle_frames=40, A=1.35),
    2: dict(shadow=(.58, .48, .02), map_k=2.7, pad=.60, idle_frames=40, A=1.7),
}
# joints (model coordinates; values derived from penguin.py torso()/feather_wing())
J = {
    0: dict(tor=(0, 0, .14), neck=(.05, 0, .52), sh=(0, .28, .66), tail=(-.34, 0, .12), eye=(.394, .248, .778), foot=(.12, .138, .03)),
    1: dict(tor=(0, 0, .16), neck=(.06, 0, 1.13), sh=(0, .354, 1.13), tail=(-.437, 0, .15), eye=(.324, .17, 1.35), foot=(.153, .177, .035)),
    2: dict(tor=(0, 0, .20), neck=(.07, 0, 1.51), sh=(-.02, .392, 1.447), tail=(-.518, 0, .18), eye=(.322, .161, 1.72), foot=(.182, .21, .042), el=(-.06, .742, 1.617)),
}


def _dark(hexcol):
    """Same tone as the other baked monsters: the battle lighting washes the plain palette out."""
    import colorsys
    c = hexcol.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    r, g, b = colorsys.hsv_to_rgb(h, min(1.0, s * 1.15), v * .78)
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))


def build(st):
    FOLD[0] = 78.0 if st == 2 else 0.0
    SWEEPF[0] = 26.0 if st == 2 else 0.0
    pal = {k: (v if k in ("dark", "white", "eyewhite") else _dark(v)) for k, v in pg.BASE.items()}
    b = pa.G(pal, 1.0)
    tw.DEPTH = 8
    pg.STAGES[st](b)
    groups = {}
    for o in b.objs:
        groups.setdefault(o['grp'], []).append(o)
    j = {k: tuple(Vector(v)) for k, v in J[st].items()}

    def mir(p, sg):
        return (p[0], sg * abs(p[1]), p[2])
    parts = {'torso': ('root', j['tor']), 'body': ('torso', j['tor']), 'head': ('torso', j['neck']), 'tail': ('torso', j['tail'])}
    for s, sg in SG.items():
        parts['eye_' + s] = ('head', mir(j['eye'], sg))
        parts['wing_' + s] = ('torso', mir(j['sh'], sg))
        parts['wingf_' + s] = ('torso', mir(j['sh'], sg))
        if 'el' in j:
            parts['wingo_' + s] = ('wing_' + s, mir(j['el'], sg))
        parts['foot_' + s] = ('torso', mir(j['foot'], sg))
    rig = mrg.Rig(parts, groups)
    rig.reset()
    FLOOR[0] = mrg.lowest_z(rig)
    return rig


def fin(r, P):
    r.apply(P)
    if hasattr(r, 'vox'):
        mrg.ground_clamp(r, FLOOR[0])


def wave(t, lag=0.0, k=1):
    """A travelling wave that is exactly 0 at t=0 and t=1 (so every clip meets the rest pose)."""
    return math.sin(math.pi * t) ** 1.5 * math.sin(2 * math.pi * (k * t - lag))


def base(P, t, k=2):
    """Never still, never inflating (user 2026-12-09): soft integer-frequency sines (rest pose at t=0 and t=1) - weight shift,
    head drift, flipper and tail twitch. k=2 full (calm/idle), k=1 half (under attack/hurt/walk)."""
    a = 1.0 if k >= 2 else .5
    P.add('root', rot=(1.2 * a * osc(t, 1), 0, .8 * a * osc(t, 1)))
    P.add('torso', rot=(.8 * a * osc(t, 2), .8 * a * osc(t, 2), 1.2 * a * osc(t, 1)))
    P.add('head', rot=(1.5 * a * osc(t, 3), 2.0 * a * osc(t, 2), 4.0 * a * osc(t, 1)))
    for s, sg in SG.items():
        P.add('wing_' + s, rot=(sg * 2.5 * a * osc(t, 2 if sg > 0 else 3), 0, 0))
        P.add('wingf_' + s, rot=(sg * 1.2 * a * osc(t, 2 if sg > 0 else 3), 0, 0))
    P.add('tail', rot=(0, 1.5 * a * osc(t, 2), 5.0 * a * osc(t, 1)))


def eyes(P, closed):
    s = max(.08, 1 - .92 * closed)
    P.set_scale('eye_p', (1, 1, s))
    P.set_scale('eye_n', (1, 1, s))


def wings(P, flap=0.0, sweep=0.0, twist=0.0):
    """flap: + raises the outer edge (deg); sweep: + sweeps back; twist: pitches the leading edge."""
    for s, sg in SG.items():
        P.add('wing_' + s, rot=(sg * flap, twist, sg * sweep))


# Stage 3 wing = inner arm (shoulder -> elbow) + outer wing (elbow -> wrist and the feathers). Rest = FOLDED like a bird's: the elbow
# points forward and down, then the outer wing is turned back and laid along the body. sp = 0 folded .. 1 fully spread (the model pose).
WF = dict(fi=55.0, si=85.0, fo=0.0, so=0.0, ty=0.0, sc=1.0, dx=0.0, oy=-60.0, dy=0.0)
if os.environ.get('PG_WF'):
    WF = dict(zip(('fi', 'si', 'fo', 'so', 'ty', 'sc', 'dx', 'oy', 'dy'), (float(x) for x in os.environ['PG_WF'].split(','))))


def wings2(P, sp=0.0, flap=0.0, sweep=0.0, ofl=0.0, osw=0.0):
    k = 1.0 - sp
    for s, sg in SG.items():
        P.add('wing_' + s, rot=(sg * (flap - WF['fi'] * k), WF['ty'] * k, sg * (sweep + WF['si'] * k)))
        P.add('wingo_' + s, rot=(sg * (ofl + WF['fo'] * k), WF.get('oy', 0.0) * k, sg * (osw + WF['so'] * k)))
        # two separate wings: the FOLDED one (own geometry, correct by construction) shows at rest, the spread one takes over once the
        # wing is opening; the swap sits where both are tucked along the flank, so it reads as one wing opening
        u = min(1.0, max(0.0, (sp - .26) / .10))
        P.set_scale('wingf_' + s, (max(.001, 1 - u),) * 3)
        P.set_scale('wing_' + s, (max(.001, u),) * 3)


def feet(P, st, lift_p=0.0, lift_n=0.0, fwd_p=0.0, fwd_n=0.0):
    A = CFG[st]['A']
    P.add('foot_p', d=(.06 * A * fwd_p, 0, .05 * A * lift_p))
    P.add('foot_n', d=(.06 * A * fwd_n, 0, .05 * A * lift_n))


def hit_curve(t):
    return gb.curve(t, [(0, 0), (.15, 1), (.40, .5), (.70, .12), (1, 0)])


# ══════════ shared waddle (all stages) ══════════
def waddle(P, st, t, amp=1.0, wing_swing=14.0, fold=0.0):
    A = CFG[st]['A']
    s = 2 * math.pi * t
    for nm, sg in SG.items():
        a = s + (0 if sg > 0 else math.pi)
        lf = max(0.0, math.cos(a))
        feet(P, st, **{'lift_' + nm: lf, 'fwd_' + nm: math.sin(a)})
        if st != 2:
            P.add('wing_' + nm, rot=(sg * (wing_swing * math.sin(a) + fold), 0, sg * (-3 + 2 * math.sin(a + .8))))
    if st == 2:
        wings2(P, 0.0, flap=2 * math.sin(s))
    P.add('root', d=(0, 0, .02 * A * (1 - math.cos(2 * s)) / 2), rot=(6 * amp * math.sin(s), 1 + 1.2 * math.cos(2 * s), 3.5 * amp * math.sin(s - .4)))
    P.add('head', rot=(-3 * amp * math.sin(s), -2 * math.cos(2 * s), -5 * amp * math.sin(s)))
    P.add('tail', rot=(0, 3 * math.cos(2 * s), 9 * math.sin(s + .6)))


# ══════════ Stufe 1 (s0): round chick ══════════
def idle_s0(r, t):
    """Waddling sway, curious head tilts, two quick flipper flaps, tips forward onto the belly, rocks back up, blinks."""
    P = Pose()
    base(P, t, 2)
    sway = wave(t, .0, 1)
    look = gb.curve(t, [(0, 0), (.08, 0), (.15, 1), (.22, 1), (.29, -1), (.36, -1), (.42, 0), (1, 0)])
    flaps = pulse(t, .46, .50, .62, .66) * abs(math.sin(2 * math.pi * 2 * (t - .46)))
    tip = pulse(t, .72, .80, .84, .92)
    P.add('root', d=(.05 * tip, 0, -.03 * tip), rot=(5 * sway, 30 * tip, 3 * wave(t, .3, 1)))
    P.add('torso', rot=(0, 6 * tip, 2 * look))
    P.add('head', rot=(8 * look, -4 * abs(look) - 12 * tip, 26 * look))
    wings(P, flap=42 * flaps + 14 * tip, sweep=-4 * tip)
    feet(P, 0, fwd_p=.8 * tip, fwd_n=.8 * tip)
    P.add('tail', rot=(0, 6 * tip, 8 * wave(t, .4, 1)))
    eyes(P, blink(t, .08) + blink(t, .56) + blink(t, .84))
    fin(r, P)


def attack_s0(r, t):
    P = Pose()
    base(P, t, 1)
    wind = gb.curve(t, [(0, 0), (.30, 1), (.38, 1), (.46, 0), (1, 0)])
    strike = pulse(t, .36, .46, .58, .80)
    P.add('root', d=(-.06 * wind + .20 * strike, 0, .03 * wind), rot=(0, -11 * wind + 24 * strike, 0))
    P.add('head', d=(.03 * strike, 0, 0), rot=(0, -8 * wind + 16 * strike, 0))
    wings(P, flap=30 * wind + 26 * strike * abs(math.sin(2 * math.pi * 3 * (t - .36))), sweep=-8 * wind - 22 * strike)
    feet(P, 0, fwd_p=.7 * strike, fwd_n=.7 * strike)
    P.add('tail', rot=(0, 6 * wind, 14 * strike * math.sin(2 * math.pi * 2 * t)))
    eyes(P, .35 * strike)
    fin(r, P)


def hurt_s0(r, t):
    P = Pose()
    base(P, t, 1)
    hit = hit_curve(t)
    wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
    P.add('root', d=(-.09 * hit, .01 * wob, .02 * hit), rot=(7 * wob, -16 * hit, 4 * wob))
    P.add('head', rot=(0, -14 * hit, 8 * wob))
    wings(P, flap=48 * hit + 6 * math.cos(t * 12) * hit, sweep=-6 * hit)
    P.add('tail', rot=(0, 10 * hit, 16 * hit * math.cos(t * 6)))
    eyes(P, .9 * hit)
    fin(r, P)
    r.flash(.9 if t < .12 else (.45 if t < .28 else 0.0))


def walk_s0(r, t):
    P = Pose()
    base(P, t, 1)
    waddle(P, 0, t, 1.0, 16.0)
    fin(r, P)


# ══════════ Stufe 2 (s1): crystal penguin ══════════
def idle_s1(r, t):
    """Draws itself up (no inflating), the crown shivers, spreads the flippers twice, looks left and right."""
    P = Pose()
    base(P, t, 2)
    puff = pulse(t, .10, .22, .50, .62)
    sp1 = pulse(t, .16, .22, .30, .36)
    sp2 = pulse(t, .40, .46, .54, .60)
    shiver = puff * math.sin(2 * math.pi * 6 * t)
    look = gb.curve(t, [(0, 0), (.66, 0), (.72, 1), (.78, 1), (.84, -1), (.90, -1), (.96, 0), (1, 0)])
    P.add('root', rot=(1.5 * wave(t, .0, 1), -4 * puff, 0))
    P.add('torso', rot=(0, -5 * puff, 2 * look))
    P.add('head', d=(0, 0, .02 * puff), rot=(2.5 * shiver, -7 * puff + 3 * abs(look), 28 * look))
    wings(P, flap=36 * (sp1 + sp2) + 6 * puff, sweep=-4 * (sp1 + sp2))
    P.add('tail', rot=(0, 4 * puff, 8 * wave(t, .4, 1) + 5 * look))
    eyes(P, blink(t, .06) + blink(t, .62) + blink(t, .84))
    fin(r, P)


def attack_s1(r, t):
    """Rears up, claps the flippers forward, beak thrust, settles."""
    P = Pose()
    base(P, t, 1)
    rear = gb.curve(t, [(0, 0), (.28, 1), (.36, 1), (.44, 0), (1, 0)])
    strike = pulse(t, .34, .44, .56, .80)
    A = CFG[1]['A']
    P.add('root', d=(-.05 * rear + .20 * strike * A, 0, .02 * rear), rot=(0, -9 * rear + 14 * strike, 0))
    P.add('torso', rot=(0, -6 * rear + 10 * strike, 0))
    P.add('head', d=(.05 * strike, 0, 0), rot=(0, -10 * rear + 26 * strike, 0))
    wings(P, flap=42 * rear - 10 * strike, sweep=-10 * rear - 30 * strike)
    feet(P, 1, fwd_p=.6 * strike, fwd_n=.6 * strike)
    P.add('tail', rot=(0, 5 * rear, 12 * strike * math.sin(2 * math.pi * 2 * t)))
    eyes(P, .35 * strike)
    fin(r, P)


def hurt_s1(r, t):
    P = Pose()
    base(P, t, 1)
    hit = hit_curve(t)
    wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
    P.add('root', d=(-.10 * hit, .01 * wob, .02 * hit), rot=(5 * wob, -12 * hit, 4 * wob))
    P.add('head', rot=(6 * wob, -15 * hit + 6 * math.sin(t * 40) * hit * (1 - t), 8 * wob))      # the crown shakes
    wings(P, flap=40 * hit + 5 * math.cos(t * 10) * hit, sweep=-5 * hit)
    P.add('tail', rot=(0, 10 * hit, 14 * hit * math.cos(t * 6)))
    eyes(P, .9 * hit)
    fin(r, P)
    r.flash(.9 if t < .12 else (.45 if t < .28 else 0.0))


def walk_s1(r, t):
    P = Pose()
    base(P, t, 1)
    waddle(P, 1, t, .85, 12.0)
    fin(r, P)


# ══════════ Stufe 3 (s2): ice sovereign ══════════
def idle_s2(r, t):
    """Proud: draws up, one slow wing beat (up, then a long sweep down), a smaller second beat, looks around, the crown trails."""
    P = Pose()
    base(P, t, 2)
    up = pulse(t, .08, .22, .78, .92)
    raise1 = math.sin(math.pi * ramp(t, .18, .34))
    down1 = math.sin(math.pi * ramp(t, .34, .56))
    beat2 = math.sin(math.pi * ramp(t, .62, .80)) * .55
    look = gb.curve(t, [(0, 0), (.40, 0), (.47, 1), (.55, 1), (.63, -1), (.71, -1), (.79, 0), (1, 0)])
    P.add('torso', rot=(0, -5 * up, 2 * look))
    P.add('head', d=(0, 0, .02 * up), rot=(0, 4 * up - 3 * down1 + 2 * abs(look), 22 * look))
    spread = pulse(t, .14, .32, .62, .80)                # the wings open (rest = folded) and close again
    wings2(P, spread, flap=12 * raise1 * spread - 18 * down1 * spread + 8 * beat2 * spread, sweep=4 * up)
    P.add('tail', rot=(0, 3 * up, 6 * wave(t, .4, 1) + 4 * look))
    eyes(P, blink(t, .06) + blink(t, .82))
    fin(r, P)


def attack_s2(r, t):
    """Crouch with the wings drawn up, leap forward, slam both wings forward and down, recover."""
    P = Pose()
    base(P, t, 1)
    A = CFG[2]['A']
    crouch = gb.curve(t, [(0, 0), (.26, 1), (.32, 1), (.38, 0), (1, 0)])
    leap = pulse(t, .30, .42, .56, .82)
    slam = pulse(t, .36, .46, .58, .78)
    P.add('root', d=(-.04 * crouch + .20 * leap * A, 0, -.03 * crouch + .09 * math.sin(math.pi * ramp(t, .34, .62))), rot=(0, 6 * crouch + 3 * leap, 0))
    P.add('torso', rot=(0, 8 * crouch - 11 * leap + 8 * slam, 0))
    P.add('head', d=(.02 * slam, 0, 0), rot=(0, -8 * crouch + 20 * slam, 0))
    openf = pulse(t, .10, .24, .64, .86)
    wings2(P, openf, flap=22 * crouch - 46 * slam, sweep=-10 * crouch - 26 * slam)
    feet(P, 2, fwd_p=.7 * leap, fwd_n=.7 * leap)
    P.add('tail', rot=(0, 6 * crouch, 12 * slam))
    eyes(P, .4 * slam)
    fin(r, P)


def hurt_s2(r, t):
    P = Pose()
    base(P, t, 1)
    hit = hit_curve(t)
    wob = math.sin(t * 2 * math.pi * 3) * (1 - t)
    P.add('root', d=(-.10 * hit, .01 * wob, 0), rot=(4 * wob, -9 * hit, 4 * wob))
    P.add('head', rot=(0, -16 * hit, 8 * wob))
    wings2(P, .85 * hit, flap=6 * math.cos(t * 12) * hit, sweep=6 * hit)           # the wings snap open and tremble
    P.add('tail', rot=(0, 10 * hit, 14 * hit * math.cos(t * 6)))
    eyes(P, .9 * hit)
    fin(r, P)
    r.flash(.9 if t < .12 else (.45 if t < .28 else 0.0))


def walk_s2(r, t):
    """Dignified stride: wings folded, calm body sway."""
    P = Pose()
    base(P, t, 1)
    waddle(P, 2, t, .7, 5.0)
    fin(r, P)


IDLE = (idle_s0, idle_s1, idle_s2)
ATTACK = (attack_s0, attack_s1, attack_s2)
HURT = (hurt_s0, hurt_s1, hurt_s2)
WALK = (walk_s0, walk_s1, walk_s2)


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
    if FOLD[0]:
        wings2(P, 0.0)
    fin(r, P)


def anims(st):
    idle, walk = IDLE[st], WALK[st]

    def walk_in(r, t):
        fin(r, _cap(calm, 0.0).blend(_cap(walk, 0.0), gb.smooth(t)))

    def walk_out(r, t):
        fin(r, _cap(walk, 1.0).blend(_cap(calm, 0.0), gb.smooth(t)))
    return {'calm': (40, 12, True, calm), 'idle': (CFG[st]['idle_frames'], 12, False, idle), 'attack': (26, 16, False, ATTACK[st]),
            'hurt': (10, 14, False, HURT[st]), 'walk': (8, 10, True, walk),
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
    ap.add_argument('--out', default='docs/renders/monsters/penguin_anim/tmp')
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
    FOLD[0] = 78.0 if st == 2 else 0.0
    SWEEPF[0] = 26.0 if st == 2 else 0.0
    cfg = CFG[st]
    table = anims(st)
    only = [x for x in a.only.split(',') if x] or None
    if a.seams:
        check_seams(table, WALK[st])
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
        gb.battle_camera.__defaults__ = (cfg.get('pad', 0.36),)
        rig = build(st)
        gb.engine(1)
        AN = la.auto(rig, line=('body', 'head'), tail='tail', head='head', lo=.30, hi=.95)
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
        for k, spec in enumerate(a.pose.split(",")):          # several poses: one rig, files <still>_<n>.png
            if "@" in spec:                                          # idle:0@fi;si;fo;so;ty  -> try wing-fold values in one run
                spec, wfv = spec.split("@")
                WF.update(dict(zip(("fi", "si", "fo", "so", "ty", "sc", "dx", "oy", "dy"), (float(x) for x in wfv.split(";")))))
            name, tt = spec.split(":")
            rig.reset()
            table[name][3](rig, float(tt))
            bpy.context.view_layer.update()
            gb.render_frame(os.path.abspath(a.still.replace(".png", "_%d.png" % k)))
        return
    gb.battle_camera.__defaults__ = (cfg.get('pad', 0.36),)
    mrg.bake(lambda: build(st), table, a.out, a.views, a.samples, a.scale, cfg['map_k'], 'penguin', st, cfg['shadow'], only,
             map_anims=('walk', 'walk_in', 'walk_out', 'calm'), headings=a.headings.split(','))


if __name__ == '__main__':
    main()
