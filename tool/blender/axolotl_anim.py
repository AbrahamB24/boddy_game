"""Animations of the axolotl line: splits the voxel model of axolotl.py into rigid parts and bakes sprite sheets.

    blender --background --python tool/blender/axolotl_anim.py -- OUTDIR [stages 1,2,3] [still | map | mapstill] [resume]

Same frames, clips and cameras as kindlet_anim.py: OUTDIR/s<N>/{front,back}_{calm,idle,attack,hurt}.webp and
side_flee.webp; `map` writes {se,ne,nw,sw}_{walk,calm}.webp. `still` renders test poses to s<N>/still.png.
Extra parts of this animal: three gill fans per side, a jaw, the back crest and (adult) the head crest. Their
roots are doubled by hidden voxels inside the body, so nothing comes loose.
The model faces -Y; rx > 0 tips a part's front DOWN, ry = +v on a left gill / -v on a right one raises it.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import axolotl as A  # noqa: E402  (also sets the axolotl's light rig on kindlet)
import kindlet as k  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(ARGS[0])
FW, FH, COLS = 560, 448, 8
EL = math.radians(28)
TURN = {'front': -40, 'back': -136, 'side': -72}
# hip row, tail root (s, v), leg columns (front, hind), leg rows s (front, hind), neck (s, v),
# eye box (v0, v1, du0, du1, s max), jaw (mouth line v, chin v, hinge s, half width)
CFG = {1: dict(hip=405, tail=(835, 368), u=(195, 195), s=(655, 800), neck=(668, 305),
               eye=(188, 236, 32, 96, 640), jaw=(258, 300, 590, 48),
               over_head=(690, 260)),
       2: dict(hip=392, tail=(838, 372), u=(188, 203), s=(625, 775), neck=(652, 280),
               eye=(182, 218, 22, 82, 630), jaw=(239, 262, 585, 36),
               over_head=(688, 272)),
       3: dict(hip=398, tail=(848, 375), u=(154, 186), s=(618, 805), neck=(640, 262),
               eye=(216, 246, 30, 82, 620), jaw=(None, 292, 600, 52),
               over_head=(662, 232))}
CLIPS = {'calm': (40, 12), 'idle': (40, 12), 'attack': (26, 16), 'hurt': (10, 14), 'flee': (8, 14), 'walk': (8, 10)}
HEADINGS = {'se': 0, 'ne': 90, 'nw': 180, 'sw': 270}
MAP_W, MAP_H, MAP_FEET, MAP_EL = 544, 435, .66, math.radians(30)
MAP_SIZE = {1: 107.0, 2: 146.0, 3: 165.0}
UNIT = {1: 1.0, 2: 1.35, 3: 1.8}                 # translations are in voxels, the adult has more of them
LEGS = ('lf', 'rf', 'lh', 'rh')
GILLS = tuple(f'g{i}{side}' for i in range(3) for side in 'lr')
PARTS = ('body', 'head', 'jaw', 'tail', 'seam', 'crest', 'hcrest') + GILLS + LEGS
MOUTH, TONGUE = k.hexc('4a1220'), k.hexc('e0708a')
VERTS = {}


# ─────────────────────────── rig ───────────────────────────
def record_gills():
    """Remember which voxels each gill call adds: those are the fan, outside the head."""
    for name in ('gill', 'blade_gill'):
        orig = getattr(A.Axo, name)

        def wrapped(self, pts, width, s, *args, _orig=orig, **kw):
            before = self.V.copy()
            _orig(self, pts, width, s, *args, **kw)
            if not hasattr(self, 'fans'):
                self.fans = []
            self.fans.append((self.V & ~before, pts[0], s))

        setattr(A.Axo, name, wrapped)


record_gills()


def grow(a, n):
    for _ in range(n):
        b = a.copy()
        for axis in range(3):
            b |= np.roll(a, 1, axis) | np.roll(a, -1, axis)
        a = b
    return a


def build(st):
    m = (A.stage1, A.stage2, A.stage3)[st - 1]()
    k.drop_floating(m)
    cfg, p = CFG[st], m.p
    G = np.where(m.V, m.G, 0)
    G[m.V & (G == 0)] = 1
    legs = (G == 4) & (m.v >= cfg['hip'])
    G[(G == 4) & ~legs] = 1
    filled = np.nonzero(m.V)
    mid = [(a.min() + a.max() + 1) / 2 for a in filled[:2]]
    origin = np.array((m.X[0, 0, 0] - .5, m.Y[0, 0, 0] - .5, 0))
    inner = m.V.copy()                                           # voxels nobody can see while at rest
    for axis in range(3):
        inner &= np.roll(m.V, 1, axis) & np.roll(m.V, -1, axis)

    def local(u, s, v):
        q = m.pt(u, s, v) - origin
        return Vector((q[0] - mid[0], q[1] - mid[1], q[2]))

    parts, pivot = {}, {}
    root_s = cfg['tail'][0]
    G[(G == 3) & (m.s < cfg['over_head'][0]) & (m.v < cfg['over_head'][1])] = 2   # the crest on the skull turns with it
    centre = np.abs(m.u - 256) <= 1.6 * p
    crest = (G == 3) & (m.s < root_s) & centre                    # the sail over the back stays on the back
    G[(G == 3) & (m.s < root_s) & ~centre] = 1
    head = G == 2
    body = G == 1
    parts['tail'] = (G == 3) & ~crest
    parts['tail'] = parts['tail'] | (body & inner & (m.s >= root_s - 3 * p) & grow(parts['tail'], 3))
    parts['crest'] = crest | (body & inner & grow(crest, 3))
    # a slightly smaller copy of what lies just before the tail root: it swings with the tail and fills the joint
    parts['seam'] = (parts['crest'] | body) & (m.s >= root_s - 2 * p) & (m.s < root_s) & grow((G == 3) & ~crest, 2)
    hcrest = np.zeros(m.V.shape, bool)
    if st == 3:
        poly = m.side_poly([(548, 206), (556, 178), (572, 158), (580, 170), (592, 140), (616, 122), (620, 150),
                            (634, 144), (650, 162), (642, 215), (590, 208)])
        hcrest = head & poly & centre & (m.v < 199)
    parts['hcrest'] = hcrest | (head & inner & grow(hcrest, 3)) if st == 3 else hcrest
    head = head & ~hcrest

    for i, (fan, root, depth) in enumerate(m.fans):
        for side, left in (('l', True), ('r', False)):
            own = fan & head & ((m.u < 256) == left)
            head = head & ~own
            u = root[0] if left else 512 - root[0]
            parts[f'g{i}{side}'] = own
            pivot[f'g{i}{side}'] = local(u, depth, root[1])
    for n in GILLS:                                              # hidden plugs, so a waving fan leaves no gap
        parts[n] = parts[n] | (head & inner & grow(parts[n], 2))

    for name, left, front in (('lf', True, True), ('rf', False, True), ('lh', True, False), ('rh', False, False)):
        half = sum(cfg['s']) / 2
        own = legs & ((m.u < 256) == left) & ((m.s < half) == front)
        u = cfg['u'][0 if front else 1]
        u = u if left else 512 - u
        s = cfg['s'][0 if front else 1]
        band = body & inner & (m.v >= cfg['hip'] - 4 * p) & (m.v < cfg['hip'])
        band &= (np.abs(m.u - u) < 3.5 * p) & (np.abs(m.s - s) < 3.5 * p)
        parts[name] = own | band
        pivot[name] = local(u, s, cfg['hip'] - p)

    # the jaw: cut off the head; only voxels hidden while the mouth is shut get mouth colours
    cut, chin, hinge, half_w = cfg['jaw']
    if cut is None:                                              # the adult: along the curve of its mouth line
        col = np.floor(np.abs(m.X))
        cut = 238.6 + 24.5 + np.where(col < 4, 0.0, np.where(col < 9, p, np.where(col < 11, 0.0, -p))) + p / 2
        hinge_v = 262
    else:
        hinge_v = cut
    jaw = head & (m.v > cut) & (m.v < chin) & (m.s < hinge) & (np.abs(m.u - 256) < half_w)
    head = head & ~jaw
    floor_ = jaw & ~np.roll(jaw, -1, 2) & inner
    wall = head & (np.roll(jaw, 1, 2) | np.roll(jaw, 1, 1)) & inner
    m.C[floor_ | wall] = MOUTH
    m.C[floor_ & (np.abs(m.u - 256) < half_w * .6)] = TONGUE
    parts['head'], parts['jaw'], parts['body'] = head, jaw, body
    pivot['jaw'] = local(256, hinge, hinge_v)

    pivot['body'] = local(256, sum(cfg['s']) / 2, cfg['hip'])
    pivot['head'] = local(256, *cfg['neck'])
    pivot['hcrest'] = pivot['head']
    pivot['crest'] = pivot['body']
    pivot['tail'] = local(256, *cfg['tail'])
    row = int((m.ground - (CFG[st]['jaw'][0] or 262)) // p)      # in front of the mouth: where bubbles start
    mx = int(np.argmin(np.abs(m.u[:, 0, 0] - 256)))
    front_y = int(np.nonzero(m.V[mx - 1:mx + 1, :, row].any(0))[0].min())
    pivot['mouth'] = local(256, m.s[0, front_y, 0] - p, m.v[0, 0, row])

    # closed eyes: the eye voxels turn into skin with a lid line
    v0, v1, du0, du1, s_max = cfg['eye']
    du = np.abs(m.u - 256)
    box = (parts['head'] & ~inner & (m.v >= v0) & (m.v <= v1) & (du >= du0) & (du <= du1) & (m.s < s_max))
    dark = m.C.max(-1) < .45
    eye = box & dark
    eye |= box & (m.C.min(-1) > .82) & grow(eye, 1)
    closed = m.C.copy()
    if eye.any():
        closed[eye] = np.median(m.C[box & ~eye], axis=0)
        zs = np.nonzero(eye)[2]
        line = eye & (np.abs(m.Z - (int(np.median(zs)) + .5)) < .7)
        closed[line] = np.median(m.C[eye & dark], axis=0)

    meshes = {}
    for name in PARTS:
        if parts[name].any():
            meshes[name] = k.mesh(m, V=parts[name], mid=mid, claws=[])[0]
    if 'seam' in meshes:                                          # inset, so it never fights with the faces above it
        co = np.empty(len(meshes['seam'].vertices) * 3, np.float32)
        meshes['seam'].vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        centre3 = (co.max(0) + co.min(0)) / 2
        meshes['seam'].vertices.foreach_set('co', (centre3 + (co - centre3) * .965).astype(np.float32).ravel())
        meshes['seam'].update()
    meshes['head_closed'] = k.mesh(m, V=parts['head'], col=closed, mid=mid, claws=[])[0]
    print('parts', {n: int(v.sum()) for n, v in parts.items()}, 'eye voxels', int(eye.sum()), flush=True)
    return meshes, pivot


# ─────────────────────────── poses ───────────────────────────
def osc(t, f, ph=0.0):
    return math.sin(2 * math.pi * f * t + ph)


def pulse(t, a, b, c, d):
    if t <= a or t >= d:
        return 0.0
    x = (t - a) / (b - a) if t < b else (1.0 if t <= c else (d - t) / (d - c))
    return x * x * (3 - 2 * x)


def ease(t, a, b):
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)


class Pose(dict):
    closed = False

    def add(self, name, rx=0, ry=0, rz=0, x=0, y=0, z=0):
        o = self.setdefault(name, [0.0] * 6)
        for i, val in enumerate((rx, ry, rz, x, y, z)):
            o[i] += val


def gills(P, lift=0.0, back=0.0, fan=None):
    """Raise (lift) and sweep back (back) the fans, mirrored on both sides."""
    for i in range(3) if fan is None else (fan,):
        P.add(f'g{i}l', ry=lift, rz=-back)
        P.add(f'g{i}r', ry=-lift, rz=back)


def life(P, t, amount=1.0):
    """The always-on soft motion: the fans wave one after the other, the tail tip sways; no body bobbing."""
    for i in range(3):
        gills(P, lift=4.5 * amount * (osc(t, 1, -1.2 * i) - math.sin(-1.2 * i)),
              back=3.0 * amount * (osc(t, 1, -1.2 * i - .9) - math.sin(-1.2 * i - .9)), fan=i)
    P.add('head', rx=.9 * osc(t, 1), ry=.7 * osc(t, 2))
    P.add('tail', rz=7.0 * osc(t, 1), rx=1.0 * osc(t, 2))


def calm(st, t):
    P = Pose()
    life(P, t)
    P.closed = .46 < t < .53
    return P


def idle(st, t):
    P = Pose()
    life(P, t, .6)
    if st == 1:                      # sneezes, a bubble comes out of the nose, it looks after it and is pleased
        ah = pulse(t, .10, .18, .22, .26) * .55 + pulse(t, .24, .36, .42, .46)
        choo = pulse(t, .43, .48, .52, .66)
        P.add('head', rx=-13 * ah + 17 * choo, y=1.0 * ah - 1.0 * choo)
        P.add('body', rx=-3 * ah + 4 * choo)
        P.add('root', y=1.8 * choo)
        P.add('tail', rx=-3 * choo)
        gills(P, lift=13 * ah - 8 * choo, back=22 * choo)
        P.add('jaw', rx=8 * ah + 22 * choo)
        look = pulse(t, .62, .70, .80, .86)
        P.add('head', rx=-9 * look, rz=7 * look)
        happy = pulse(t, .83, .87, .93, .98)
        P.add('tail', rz=20 * osc(t, 9) * happy)
        P.add('head', ry=8 * osc(t, 7) * happy)
        gills(P, lift=9 * happy)
        P.closed = .32 < t < .57 or .81 < t < .85
    elif st == 2:                    # blows a bubble, watches it rise until it pops
        blow = pulse(t, .08, .16, .44, .50)
        watch = pulse(t, .48, .62, .76, .82)
        pop = pulse(t, .77, .80, .84, .90)
        P.add('head', rx=4 * blow - 15 * watch + 9 * pop, rz=6 * watch, y=-.6 * blow)
        P.add('jaw', rx=10 * blow + 5 * pop)
        gills(P, lift=-6 * blow + 8 * watch + 15 * pop, back=6 * blow)
        P.add('body', rx=2 * blow - 2 * watch)
        P.add('tail', rz=10 * osc(t, 3) * watch)
        happy = pulse(t, .86, .90, .94, .98)
        P.add('head', ry=9 * osc(t, 6) * happy)
        P.closed = .16 < t < .30 or .80 < t < .88
    else:                            # draws breath, then roars: mouth wide, gills and crest rise
        inhale = pulse(t, .06, .18, .24, .34)
        roar = pulse(t, .28, .38, .70, .82)
        shake = pulse(t, .38, .44, .64, .70)
        P.add('head', rx=8 * inhale - 17 * roar, rz=2.5 * osc(t, 14) * shake, y=-1.0 * roar * UNIT[st])
        P.add('body', rx=2.5 * inhale - 3 * roar, z=-.5 * inhale * UNIT[st])
        P.add('jaw', rx=5 * inhale + 36 * roar)
        gills(P, lift=-8 * inhale + 17 * roar + 3 * osc(t, 15) * shake, back=8 * inhale - 6 * roar)
        P.add('crest', z=2.2 * roar * UNIT[st])
        P.add('hcrest', z=1.6 * roar * UNIT[st])
        P.add('tail', rz=8 * osc(t, 7) * shake, rx=-3 * roar)
        P.closed = .14 < t < .28 or .44 < t < .62
    return P


def bubble(st, t):
    """(size 0..1, forward, up, popped 0..1) of the idle bubble, in voxels from the mouth; None if there is none."""
    if st == 1:
        born, free, burst, end, big = .50, .62, .80, .87, 1.0
    elif st == 2:
        born, free, burst, end, big = .18, .48, .78, .86, 1.0
    else:
        return None
    if not born <= t < end:
        return None
    size = big * (.25 + .75 * ease(t, born, free))
    go = ease(t, free, burst)
    radius = 4.6 * UNIT[st] * size
    forward = radius + 1.0 + 4.0 * go * UNIT[st] + .6 * osc(t, 5) * go
    up = 11.0 * go * UNIT[st]
    pop = 0.0 if t < burst else (t - burst) / (end - burst)
    return size, forward, up, pop


def attack(st, t):
    P = Pose()
    U = UNIT[st]
    life(P, t, .3)
    if st == 1:                      # head first into the foe
        crouch = pulse(t, 0, .22, .28, .40)
        lunge = pulse(t, .28, .44, .54, .80)
        P.add('root', y=(3.0 * crouch - 10.0 * lunge) * U, z=3.5 * pulse(t, .30, .42, .46, .62))
        P.add('body', rx=5 * crouch + 4 * lunge)
        P.add('head', rx=-7 * crouch + 17 * lunge, y=-1.2 * lunge)
        gills(P, lift=10 * crouch, back=30 * lunge)
        P.add('tail', rx=-4 * lunge, rz=14 * osc(t, 3) * lunge)
        for n in ('lf', 'rf'):
            P.add(n, rx=26 * lunge)
        for n in ('lh', 'rh'):
            P.add(n, rx=-14 * crouch + 30 * lunge)
        P.closed = .40 < t < .60
    elif st == 2:                    # a quick turn on the spot, the tail whips round
        wind = pulse(t, 0, .18, .22, .34)
        turn = ease(t, .24, .72)
        air = pulse(t, .22, .40, .56, .74)
        P.add('root', rz=-24 * wind + 360 * turn, z=4.0 * air * U, y=-5.0 * air * U)
        P.add('head', rz=-10 * wind + 14 * air)
        P.add('tail', rz=18 * wind - 34 * air + 16 * pulse(t, .70, .78, .82, .94))
        gills(P, lift=8 * air, back=20 * air)
        for n in LEGS:
            P.add(n, rx=(16 if n[1] == 'f' else -16) * air)
    else:                            # ducks low, then shoots water from the mouth (the jet is drawn live)
        duck = pulse(t, .02, .26, .34, .46)
        fire = pulse(t, .36, .46, .68, .84)
        kick = osc(t, 16) * pulse(t, .46, .50, .64, .70)
        P.add('body', rx=7 * duck - 2 * fire, z=-1.4 * duck * U, y=(2.0 * duck - 3.0 * fire) * U)
        P.add('head', rx=12 * duck - 5 * fire + 1.2 * kick, z=-1.2 * duck * U, y=(1.0 * duck - 2.5 * fire + .4 * kick) * U)
        P.add('jaw', rx=34 * fire)
        gills(P, lift=-9 * duck + 6 * fire, back=10 * duck + 24 * fire)
        P.add('crest', z=1.5 * duck * U)
        P.add('tail', rx=-4 * fire, rz=10 * duck - 6 * fire)
        for n in ('lf', 'rf'):
            P.add(n, rx=-10 * duck + 8 * fire)
        P.closed = .10 < t < .24
    return P


def hurt(st, t):
    P = Pose()
    U = UNIT[st]
    hit = pulse(t, 0, .2, .32, .96)
    shiver = osc(t, 3) * (1 - t)
    if st == 1:                      # squeezes the eyes shut, the fans droop
        P.add('root', y=4.0 * hit, x=.6 * shiver)
        P.add('head', rx=9 * hit, rz=6 * shiver)
        gills(P, lift=-22 * hit)
        P.add('tail', rz=-10 * hit)
        P.add('jaw', rx=9 * pulse(t, .05, .2, .4, .7))
        P.closed = .05 < t < .85
    elif st == 2:                    # flinches back, the fans lie flat
        P.add('root', y=5.0 * hit * U, z=1.5 * pulse(t, .02, .2, .3, .6), x=.6 * shiver)
        P.add('body', rx=-5 * hit)
        P.add('head', rx=-11 * hit, rz=8 * shiver)
        gills(P, lift=-9 * hit, back=28 * hit)
        P.add('tail', rx=-3 * hit, rz=12 * shiver)
        P.add('jaw', rx=14 * pulse(t, .05, .2, .4, .7))
        P.closed = .1 < t < .7
    else:                            # only the head gives way, the armour takes the blow
        P.add('root', y=1.2 * hit * U, x=.4 * shiver)
        P.add('head', rz=15 * hit, ry=8 * hit, rx=5 * hit, y=1.5 * hit * U)
        gills(P, back=12 * hit)
        P.add('tail', rz=6 * shiver)
        P.closed = .15 < t < .6
    return P


def flee(st, t):
    P = Pose()
    U = UNIT[st]
    a = 2 * math.pi * t
    if st == 1:                      # hasty little hops
        hop = max(0.0, math.sin(a))
        P.add('root', z=5.0 * hop)
        P.add('body', rx=7 * math.sin(a + 1.3))
        P.add('head', rx=-6 * math.sin(a + 1.3) - 4)
        for n in LEGS:
            front = n[1] == 'f'
            P.add(n, rx=(-30 if front else 30) * math.sin(a + (0 if front else .6)), z=2.0 * max(0.0, math.cos(a)))
        gills(P, lift=6 * math.sin(a + 2), back=24)
        P.add('tail', rz=14 * math.sin(a), rx=-3)
    else:                            # wriggles away, a wave running from head to tail
        wig = 1.0 if st == 2 else .7
        for name, ph in (('lf', 0.0), ('rh', .4), ('rf', math.pi), ('lh', math.pi + .4)):
            P.add(name, rx=-30 * wig * math.sin(a + ph), z=2.6 * U * max(0.0, math.cos(a + ph)))
        P.add('body', rz=7 * wig * math.sin(a), ry=3 * math.sin(a), z=.8 * U * abs(math.sin(a)))
        P.add('head', rz=-9 * wig * math.sin(a + .5), rx=-3)
        P.add('tail', rz=24 * wig * math.sin(a - 1.4))
        gills(P, lift=5 * math.sin(2 * a), back=22)
    return P


def walk(st, t):
    """A salamander waddle: diagonal pairs, the body rolls from side to side, the tail swings against it."""
    P = Pose()
    U = UNIT[st]
    a = 2 * math.pi * t
    swing, roll, bob = {1: (22, 6.0, 1.0), 2: (19, 4.0, .7), 3: (14, 2.5, .5)}[st]
    for name, ph in (('lf', 0.0), ('rh', 0.0), ('rf', math.pi), ('lh', math.pi)):
        P.add(name, rx=-swing * math.sin(a + ph), z=2.4 * U * max(0.0, math.cos(a + ph)))
    P.add('body', ry=roll * math.sin(a), rz=.8 * roll * math.sin(a), z=bob * U * abs(math.sin(a)))
    P.add('head', ry=-.7 * roll * math.sin(a), rz=-.7 * roll * math.sin(a), z=bob * U * abs(math.sin(a)))
    P.add('tail', rz=-13 * math.sin(a - .7))
    gills(P, lift=4 * math.sin(2 * a), back=5)
    return P


ANIMS = {'calm': calm, 'idle': idle, 'attack': attack, 'hurt': hurt, 'flee': flee, 'walk': walk}


def matrices(P, pivot):
    def mat(name, piv):
        rx, ry, rz, x, y, z = P.get(name, [0] * 6)
        r = (Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
             @ Matrix.Rotation(math.radians(rx), 4, 'X'))
        return Matrix.Translation(piv + Vector((x, y, z))) @ r @ Matrix.Translation(-piv)

    root = mat('root', Vector((0, 0, 0)))
    body = root @ mat('body', pivot['body'])
    head = body @ mat('head', pivot['head'])
    out = {'body': body, 'head': head, 'jaw': head @ mat('jaw', pivot['jaw']), 'tail': body @ mat('tail', pivot['tail']),
           'crest': body @ mat('crest', pivot['crest']), 'hcrest': head @ mat('hcrest', pivot['hcrest'])}
    out['seam'] = out['tail']
    for n in GILLS:
        out[n] = head @ mat(n, pivot[n])
    for n in LEGS:
        out[n] = root @ mat(n, pivot[n])
    return out


def low(M, name):
    a = np.array(M[name], np.float32)
    return float((VERTS[name] @ a[2, :3] + a[2, 3]).min())


def settle(M, grounded):
    """Planted feet stay on the floor, and nothing ever goes below it."""
    if grounded:
        for n in LEGS:
            z = low(M, n)
            if z < 1.2:
                M[n] = Matrix.Translation((0, 0, -z)) @ M[n]
    z = min(low(M, n) for n in PARTS if n in VERTS)
    if z < 0:
        lift = Matrix.Translation((0, 0, -z))
        for n in PARTS:
            M[n] = lift @ M[n]
    return M


# ─────────────────────────── bubble ───────────────────────────
def cubes(name, cells, colour):
    """Flat pixel cells (unit cubes) with a glowing colour of their own."""
    verts, faces = [], []
    corners = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    for cx, cy in cells:
        base = len(verts)
        verts += [(cx + x, cy + y, z) for x, y, z in corners]
        faces += [tuple(base + i for i in q) for q in quads]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    em = tree.nodes.new('ShaderNodeEmission')
    lin = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in colour]
    em.inputs['Color'].default_value = (*lin, 1)
    tree.links.new(em.outputs['Emission'], tree.nodes['Material Output'].inputs['Surface'])
    me.materials.append(mat)
    return me


def bubble_objects(st):
    r = int(round(4.6 * UNIT[st]))
    span = range(-r - 1, r + 2)
    ring = [(x, y) for x in span for y in span if r - 1.05 < math.hypot(x, y) <= r + .2]
    shine = [(x, y) for x in span for y in span if math.hypot(x + r * .42, y - r * .42) <= r * .22]
    burst = [(round(d * r * math.cos(a)), round(d * r * math.sin(a)))
             for a in (i * math.pi / 4 + .3 for i in range(8)) for d in (1.15, 1.4)]
    return {'ring': cubes('ring', ring, k.hexc('bfeaf6')), 'shine': cubes('shine', shine, k.hexc('ffffff')),
            'burst': cubes('burst', burst, k.hexc('d8f4fc'))}


# ─────────────────────────── scene ───────────────────────────
def scene(meshes, scale, st):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    objs = {}
    for name in PARTS:
        if name in meshes:
            o = bpy.data.objects.new(name, meshes[name])
            sc.collection.objects.link(o)
            objs[name] = o
    for name, me in bubble_objects(st).items():
        o = bpy.data.objects.new(name, me)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        o.hide_render = True
        sc.collection.objects.link(o)
        objs[name] = o
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', scale, 4000
    co = bpy.data.objects.new('c', cam)
    co.rotation_euler = (math.radians(90) - EL, 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    for energy, rot, tint in k.SUNS:
        sun = bpy.data.lights.new('s', 'SUN')
        sun.energy, sun.angle, sun.color = energy, math.radians(10), tint
        s = bpy.data.objects.new('s', sun)
        s.rotation_euler = tuple(math.radians(r) for r in rot)
        sc.collection.objects.link(s)
    me = bpy.data.meshes.new('floor')
    me.from_pydata([(-400, -400, -.02), (400, -400, -.02), (400, 400, -.02), (-400, 400, -.02)], [], [(0, 1, 2, 3)])
    floor = bpy.data.objects.new('floor', me)
    floor.is_shadow_catcher = True
    floor.visible_diffuse = floor.visible_glossy = False
    sc.collection.objects.link(floor)
    world = bpy.data.worlds.new('w')
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.75, .76, .8, 1)
    bg.inputs['Strength'].default_value = k.WORLD
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.samples, cy.use_adaptive_sampling, cy.seed, cy.use_animated_seed = 48, False, 7, False
    try:
        pref = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
            try:
                pref.compute_device_type = kind
            except TypeError:
                continue
            pref.get_devices()
            if any(d.type == kind for d in pref.devices):
                for d in pref.devices:
                    d.use = d.type == kind
                cy.device = 'GPU'
                print('GPU', kind, flush=True)
                break
    except Exception as e:                                   # noqa: BLE001
        print('CPU render', e)
    sc.render.film_transparent = True
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = FW, FH
    return objs


def frame(objs, meshes, pivot, st, view, clip, t, path, yaw=None):
    P = ANIMS[clip](st, t)
    M = settle(matrices(P, pivot), clip != 'flee')
    turn = Matrix.Rotation(math.radians(TURN[view] if yaw is None else yaw), 4, 'Z')
    objs['head'].data = meshes['head_closed' if P.closed else 'head']
    for n in PARTS:
        if n in objs:
            objs[n].matrix_world = turn @ M[n]
    for n in ('ring', 'shine', 'burst'):
        objs[n].hide_render = True
    b = bubble(st, t) if clip == 'idle' else None
    if b:
        size, forward, up, pop = b
        at = turn @ (pivot['mouth'] + Vector((0, -forward, up)))
        look = bpy.context.scene.camera.rotation_euler
        fwd = look.to_matrix() @ Vector((0, 0, -1))
        for n in (('burst',) if pop > 0 else ('ring', 'shine')):
            o = objs[n]
            o.hide_render = False
            o.location = at - fwd * (6 if n == 'ring' else 7)
            o.rotation_euler = look
            o.scale = (size * (.85 + .5 * pop),) * 3 if n == 'burst' else (size,) * 3
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return k.pixels(path)


def save_sheet(path, frames):
    fh, fw = frames[0].shape[:2]
    rows = math.ceil(len(frames) / COLS)
    sheet = np.zeros((rows * fh, COLS * fw, 4), np.float32)
    for i, f in enumerate(frames):
        y, x = divmod(i, COLS)
        sheet[y * fh:(y + 1) * fh, x * fw:(x + 1) * fw] = f
    im = bpy.data.images.new('sheet', COLS * fw, rows * fh, alpha=True)
    im.pixels.foreach_set(sheet[::-1].ravel())
    im.filepath_raw = path
    im.file_format = 'WEBP' if path.endswith('.webp') else 'PNG'
    im.save(quality=92)
    bpy.data.images.remove(im)


def fresh(path):
    """A sheet that a stopped run already finished for the current model."""
    here = os.path.dirname(os.path.abspath(__file__))
    newest = max(os.path.getmtime(os.path.join(here, n)) for n in ('axolotl.py', 'axolotl_anim.py'))
    return 'resume' in ARGS and os.path.exists(path) and os.path.getmtime(path) > newest


def body_points():
    return np.concatenate([VERTS[n] for n in PARTS if n in VERTS])


def bake_map(st, meshes, pivot, out, still):
    pts = body_points()
    q = pts @ np.array(Matrix.Rotation(math.radians(45), 3, 'Z'), np.float32).T
    sx, sy = q[:, 0], q[:, 2] * math.cos(MAP_EL) + q[:, 1] * math.sin(MAP_EL)
    scale = math.sqrt(float(np.ptp(sx)) * float(np.ptp(sy))) * MAP_W / MAP_SIZE[st]
    objs = scene(meshes, scale, st)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = MAP_W, MAP_H
    sc.cycles.samples = 32
    cam = sc.camera
    cam.rotation_euler = (math.radians(90) - MAP_EL, 0, 0)
    fwd = Vector((0, math.cos(MAP_EL), -math.sin(MAP_EL)))
    up = Vector((0, math.sin(MAP_EL), math.cos(MAP_EL)))
    tmp = f'{out}/_frame.png'
    shots = []
    for h, yaw in HEADINGS.items():
        paws = Matrix.Rotation(math.radians(yaw + 45), 3, 'Z') @ Vector((pivot['body'].x, pivot['body'].y, 0))
        cam.location = paws + up * ((MAP_FEET - .5) * MAP_H * scale / MAP_W) - fwd * 900
        for clip in ('walk', 'calm'):
            n = CLIPS[clip][0]
            if not still and fresh(f'{out}/{h}_{clip}.webp'):
                continue
            todo = [1] if still else range(n)
            frames = [frame(objs, meshes, pivot, st, 'front', clip, i / n, tmp, yaw=yaw + 45) for i in todo]
            if still:
                shots += frames
            else:
                save_sheet(f'{out}/{h}_{clip}.webp', frames)
                print(f'BAKED s{st - 1} {h}_{clip} ({n} frames)', flush=True)
    if still:
        save_sheet(f'{out}/mapstill.png', shots)
    if os.path.exists(tmp):
        os.remove(tmp)


def main():
    stages = [int(a) for a in (ARGS[1] if len(ARGS) > 1 else '1,2,3').split(',')]
    for st in stages:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        meshes, pivot = build(st)
        VERTS.clear()
        for n, me in meshes.items():
            if n == 'head_closed':
                continue
            a = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', a)
            VERTS[n] = a.reshape(-1, 3)
        out = f'{OUT}/s{st - 1}'
        os.makedirs(out, exist_ok=True)
        if 'map' in ARGS or 'mapstill' in ARGS:
            bake_map(st, meshes, pivot, out, 'mapstill' in ARGS)
            continue
        # one camera scale per stage, fitted to the rest pose of all three views
        pts = body_points()
        ext = {}
        for view, turn in TURN.items():
            q = pts @ np.array(Matrix.Rotation(math.radians(turn), 3, 'Z'), np.float32).T
            sx, sy = q[:, 0], q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL)
            ext[view] = (float(sx.min()), float(sx.max()), float(sy.min()), float(sy.max()))
        scale = max(max((e[1] - e[0]) / .80, (e[3] - e[2]) / (.78 * FH / FW)) for e in ext.values())
        objs = scene(meshes, scale, st)
        cam = bpy.context.scene.camera
        fwd = Vector((0, math.cos(EL), -math.sin(EL)))
        up = Vector((0, math.sin(EL), math.cos(EL)))

        def aim(view):                                      # feet on the same line in every view
            e = ext[view]
            cx, cy_ = (e[0] + e[1]) / 2, e[2] + scale * FH / FW * (.5 - .07)
            cam.location = Vector((cx, 0, 0)) + up * cy_ - fwd * 900

        tmp = f'{out}/_frame.png'
        if 'still' in ARGS:
            key = {1: (.34, .48, .72), 2: (.40, .62, .80), 3: (.20, .52, .60)}[st]
            shots = []
            for view, clip, t in (('front', 'calm', 0), ('back', 'calm', 0), ('front', 'calm', .5),
                                  ('front', 'idle', key[0]), ('front', 'idle', key[1]), ('front', 'idle', key[2]),
                                  ('front', 'attack', .24), ('front', 'attack', .50), ('front', 'hurt', .25),
                                  ('side', 'flee', .2), ('side', 'flee', .7), ('front', 'walk', .25)):
                aim(view)
                shots.append(frame(objs, meshes, pivot, st, view, clip, t, tmp))
            save_sheet(f'{out}/still.png', shots)
        else:
            for view, clips in (('side', ('flee',)), ('front', ('calm', 'idle', 'attack', 'hurt')),
                                ('back', ('calm', 'idle', 'attack', 'hurt'))):
                aim(view)
                for clip in clips:
                    if fresh(f'{out}/{view}_{clip}.webp'):
                        continue
                    n = CLIPS[clip][0]
                    frames = [frame(objs, meshes, pivot, st, view, clip, i / n, tmp) for i in range(n)]
                    save_sheet(f'{out}/{view}_{clip}.webp', frames)
                    print(f'BAKED s{st - 1} {view}_{clip} ({n} frames)', flush=True)
        if os.path.exists(tmp):
            os.remove(tmp)


main()
