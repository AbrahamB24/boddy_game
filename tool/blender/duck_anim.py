"""Animations of the duck line (Puddlo, Wavebill, Maelmallard): splits the voxel model of duck.py into rigid parts and
bakes sprite sheets. Same outputs, frame sizes, camera and light as phoenix_fire_anim.py / kindlet_anim.py.

    blender --background --factory-startup --python tool/blender/duck_anim.py -- OUTDIR [stages 1,2,3]
        [probe | strip | check | map | mapstill | wings] [resume] [only=walk,idle]

Stages 1 and 2 rest with the wings folded; stage 2 has a second, spread wing (the pose of the reference sheets), and a
clip swaps to it while it still lies back along the body, so the wing reads as opening. Stage 3 has arms and always
carries its great wings open, as on the sheet; its clips only move them. The model faces -Y;
rx > 0 tips a part's front down (the tail lifts), rz > 0 turns the head towards +x.
"""
import math
import os
import sys
import time

T0 = time.time()

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duck as D  # noqa: E402
import kindlet as k  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(ARGS[0])
FW, FH, COLS = 560, 448, 8
EL = math.radians(28)
TURN = {'front': -40, 'back': -136, 'side': -72}
CLIPS = {'calm': (40, 12), 'idle': (40, 10), 'attack': (26, 16), 'hurt': (10, 14), 'flee': (8, 14), 'walk': (8, 10)}
HEADINGS = {'se': 0, 'ne': 90, 'nw': 180, 'sw': 270}
MAP_W, MAP_H, MAP_FEET, MAP_EL = 544, 435, .66, math.radians(30)
MAP_SIZE = {1: 107.0, 2: 146.0, 3: 165.0}
ONLY = next((a[5:].split(',') for a in ARGS if a.startswith('only=')), None)
VERTS = {}
CENTRE = [0.0]


SCALE = [1.0]                                              # moves are written in sheet cells
STAGE = [1]                                                # the stage being posed


def gi(name):
    return D.GROUPS.index(name) + 1


# ─────────────────────────── rig ───────────────────────────
def model(st, pose):
    m = D.STAGES[st](pose) if st > 1 else D.STAGES[st]()
    D.clean(m)
    return m


def build(st):
    folded = model(st, 'folded') if st < 3 else None
    spread = model(st, 'spread') if st > 1 else None
    if st > 1:
        m = model(st, 'bare')
        if st == 3:                                        # a round shoulder joint under the root of each great wing
            f = getattr(m, 'f', 1.0)
            for sx in (-9, 9):
                m.set_group('body')
                m.add(m.ell((sx * f, 29.0 * f, 52.0 * f), (3.6 * f,) * 3) & ~m.V, D.NAVY)
    else:
        m = model(1, 'folded')
        wings = (m.G == gi('wl')) | (m.G == gi('wr'))
        m.V, m.G = m.V & ~wings, np.where(wings, 0, m.G)
    f = SCALE[0] = getattr(m, 'f', 1.0)                  # voxels per sheet cell (stage 3 is built finer)
    G = np.where(m.V, m.G, 0)
    G[m.V & (G == 0)] = gi('body')
    inner = m.V.copy()
    for axis in range(3):
        inner &= np.roll(m.V, 1, axis) & np.roll(m.V, -1, axis)

    parts = {n: G == gi(n) for n in ('body', 'head', 'jaw', 'tail', 'll', 'lr', 'al', 'ar', 'crest')}
    if st == 2:                                            # the long neck bends on its own, the head rides on it
        neck = parts['body'] & (m.z >= 43) & (np.abs(m.x + .5) <= 5) & (m.y >= 13) & (m.y <= 24)
        parts['body'] = parts['body'] & ~neck
        parts['neck'] = neck
    colours = {n: m.C for n in parts}

    def near(mask, n):
        for _ in range(n):
            grown = mask.copy()
            for axis in range(3):
                grown |= np.roll(mask, 1, axis) | np.roll(mask, -1, axis)
            mask = grown
        return mask

    # hidden overlap at every joint: the parent keeps a buried copy of the child's root, so no gap ever opens
    joints = [('head', 'neck' if 'neck' in parts else 'body'), ('neck', 'body'), ('tail', 'body'), ('ll', 'body'),
              ('lr', 'body'), ('al', 'body'), ('ar', 'body'), ('crest', 'head'), ('jaw', 'head')]
    plugs = {}
    for child, parent in joints:
        if child in parts and parts[child].any():
            plugs[parent] = plugs.get(parent, False) | (parts[child] & inner & near(parts.get(parent, parts['body']), round(3 * f)))
    for parent, plug in plugs.items():
        parts[parent] = parts[parent] | plug

    for side, name in (('l', 'wl'), ('r', 'wr')):
        if folded is not None:
            parts['wf' + side], colours['wf' + side] = folded.V & (folded.G == gi(name)), folded.C
        if spread is not None:
            parts['ws' + side], colours['ws' + side] = spread.V & (spread.G == gi(name)), spread.C

    a = {n: Vector(v) for n, v in m.anchor.items()}
    pivot = {'body': a['hip'], 'rear': Vector((0, a['hip'].y + 6, a['hip'].z)), 'head': a.get('head', a['neck']),
             'neck': a['neck'], 'jaw': a['jaw'], 'tail': a['tail'], 'll': a['ll'], 'lr': a['lr'],
             'al': a.get('al', a['hip']), 'ar': a.get('ar', a['hip']), 'crest': a.get('crest', a['neck']),
             'wfl': a['wl'], 'wfr': a['wr'], 'wsl': a['wl'], 'wsr': a['wr']}

    # closed eyes: the eye voxels turn into face with a lid line
    head_c = colours['head']
    dark = np.zeros(m.V.shape, bool)
    for c in (D.EYE_K, D.EYE_N, D.GLINT, D.SCLERA):
        dark |= np.abs(head_c - np.array(c, np.float32)).sum(-1) < .02
    front = 14 if st < 3 else 16
    eye = parts['head'] & dark & (m.y <= front * f + (2 if f > 1 else 0))
    if st == 1:
        eye &= (m.z >= 27) & (m.z <= 32)
    elif st == 2:
        eye &= (m.z >= 52) & (m.z <= 57)
    else:
        eye &= (m.z >= 65.5 * f) & (m.z <= 70.5 * f)
    lid = head_c.copy()
    lid[eye] = D.HEAD3 if st == 3 else (D.WHITE1 if st == 1 else D.WHITE2)
    if eye.any():
        line = int(np.median(m.z[eye])) - (0 if st == 3 else 1)
        lid[eye & (m.z >= line) & (m.z < line + round(f))] = D.EYE_K

    mid = [-m.x0, -m.y0]
    meshes = {n: k.mesh(m, V=V, col=colours[n], mid=mid, claws=[])[0] for n, V in parts.items() if V.any()}
    meshes['head_closed'] = k.mesh(m, V=parts['head'], col=lid, mid=mid, claws=[])[0]
    leaves = D.leaf_mesh(m, None, meshes['body'].materials[0])
    if leaves:
        meshes['leaves'] = leaves
    CENTRE[0] = float(np.mean([m.y[parts['body']].min(), m.y[parts['body']].max() + 1]))
    print('parts', {n: int(v.sum()) for n, v in parts.items()}, 'eye voxels', int(eye.sum()), flush=True)
    return meshes, pivot


# ─────────────────────────── poses ───────────────────────────
def osc(t, f):
    return math.sin(2 * math.pi * f * t)


def pulse(t, a, b, c, d):
    if t <= a or t >= d:
        return 0.0
    x = (t - a) / (b - a) if t < b else (1.0 if t <= c else (d - t) / (d - c))
    return x * x * (3 - 2 * x)


class Pose(dict):
    closed = False

    def __init__(self):
        super().__init__()
        self.open = {'l': False, 'r': False}

    def add(self, name, rx=0, ry=0, rz=0, x=0, y=0, z=0):
        o = self.setdefault(name, [0.0] * 6)
        for i, val in enumerate((rx, ry, rz, x, y, z)):
            o[i] += val


def wing(P, side, amount, up=0.0, back=0.0, twist=0.0):
    """Open one spread wing by `amount` 0..1 towards `up` degrees above and `back` degrees behind the sheet's pose.
    Stage 3: the wing is open already and only moves by `amount` of those angles."""
    sign = -1 if side == 'l' else 1
    if STAGE[0] == 3:
        P.add('ws' + side, ry=-sign * up * amount, rz=sign * back * amount, rx=twist)
        return
    if amount <= .12:
        return
    P.open[side] = True
    u = -62 + (up + 62) * amount
    b = 80 + (back - 80) * amount
    P.add('ws' + side, ry=-sign * u, rz=sign * b, rx=twist)


def flap_small(P, side, up):
    """The folded wing lifting off the flank. Stage 3: a light stroke of the open wing."""
    sign = -1 if side == 'l' else 1
    if STAGE[0] == 3:
        P.add('ws' + side, ry=-sign * .35 * up)
        return
    P.add('wf' + side, ry=-sign * up)


def arms(P, out=0.0, fwd=0.0):
    """Maelmallard's arms: `out` raises them sideways, `fwd` swings them to the front."""
    P.add('al', ry=out, rx=-fwd)
    P.add('ar', ry=-out, rx=-fwd)


def life(P, st, t):
    breath = .5 - .5 * math.cos(2 * math.pi * 2 * t)
    P.add('head', rx=1.8 * osc(t, 1), ry=2.0 * osc(t, 1), rz=5.0 * osc(t, 1), z=.35 * breath)
    P.add('neck', rx=1.6 * osc(t, 1), rz=2.0 * osc(t, 1))
    P.add('tail', rz=4.0 * osc(t, 1), rx=1.4 * (1 - math.cos(2 * math.pi * t)))
    P.add('crest', rx=2.0 * osc(t - .1, 1), rz=2.0 * osc(t - .15, 1))
    for side in 'lr':
        flap_small(P, side, 2.0 * breath if st < 3 else 9.0 * breath - 3.0)
    if st == 3:
        arms(P, out=2.5 * breath, fwd=1.5 * osc(t, 1))


def calm(st, t):
    P = Pose()
    life(P, st, t)
    P.add('head', ry=8 * pulse(t, .58, .64, .78, .84))                 # a curious tilt
    P.closed = .40 < t < .46
    return P


def idle(st, t):
    P = Pose()
    life(P, st, t)
    if st == 1:                  # Gründeln: tips over, head to the ground, tail up waggling; comes up and shakes it off
        dive = pulse(t, .06, .20, .46, .56)
        waggle = pulse(t, .18, .24, .42, .48)
        P.add('body', rx=30 * dive)
        P.add('head', rx=14 * dive, ry=6 * osc(t, 7) * waggle)
        P.add('tail', rx=10 * dive, rz=26 * osc(t, 7) * waggle)
        for n, s_ in (('ll', 1), ('lr', -1)):
            P.add(n, rx=s_ * 9 * osc(t, 7) * waggle)
        for side in 'lr':
            flap_small(P, side, 20 * dive)
        P.closed = .20 < t < .44
        shake = pulse(t, .60, .64, .76, .82)
        P.add('body', ry=8 * osc(t, 12) * shake)
        P.add('head', ry=13 * osc(t, 12) * shake, rz=9 * osc(t, 12) * shake)
        P.add('tail', rz=14 * osc(t, 12) * shake)
        for side in 'lr':
            flap_small(P, side, 46 * shake * abs(osc(t, 6)))
        chirp = pulse(t, .83, .86, .88, .91) + pulse(t, .91, .93, .95, .98)
        P.add('jaw', rx=32 * chirp)
        P.add('head', rx=-12 * pulse(t, .82, .86, .94, .98))
        P.add('root', z=4.0 * pulse(t, .83, .87, .88, .93))
    elif st == 2:                # rears up, throws its wings wide and beats them three times, then fans the tail
        up_ = pulse(t, .06, .22, .62, .76)
        opened = pulse(t, .08, .26, .60, .74)
        beats = pulse(t, .24, .30, .52, .60)
        stroke = math.sin(2 * math.pi * (t - .24) / .12) * beats
        for side in 'lr':
            wing(P, side, opened, up=2 + 26 * stroke, back=2 + 12 * math.cos(2 * math.pi * (t - .24) / .12) * beats)
        P.add('body', rx=-13 * up_)
        P.add('neck', rx=-14 * up_)
        P.add('head', rx=-6 * up_)
        P.add('root', z=2.4 * up_ + 1.2 * stroke)
        P.add('tail', rx=14 * up_ + 5 * stroke)
        P.add('jaw', rx=30 * pulse(t, .34, .39, .46, .52))
        wag = pulse(t, .76, .80, .92, .97)
        P.add('tail', rz=24 * osc(t, 9) * wag, rx=10 * wag)
        P.add('body', ry=4 * osc(t, 9, ) * wag)
        look = pulse(t, .78, .83, .90, .96)
        P.add('neck', rz=16 * look)
        P.add('head', rz=20 * look, ry=10 * look)
        P.closed = .80 < t < .86
    else:                        # war cry: bows, unfurls the great wings, flexes both arms, roars to the sky
        bow = pulse(t, .02, .12, .16, .24)
        P.add('body', rx=10 * bow)
        P.add('head', rx=10 * bow)                     # the beak stops at the collar
        P.add('tail', rz=6 * bow)
        P.closed = .06 < t < .18
        opened = pulse(t, .16, .34, .74, .90)
        pump = pulse(t, .40, .46, .66, .72)
        beat = math.sin(2 * math.pi * (t - .40) / .16) * pump
        for side in 'lr':
            wing(P, side, opened, up=8 * pulse(t, .24, .34, .72, .80) + 16 * beat, back=2 + 8 * math.cos(2 * math.pi * (t - .40) / .16) * pump)
        flex = pulse(t, .26, .40, .70, .82)
        arms(P, out=34 * flex + 7 * beat, fwd=16 * flex)
        roar = pulse(t, .38, .46, .64, .72)
        P.add('body', rx=-7 * flex, z=-1.0 * flex)
        P.add('head', rx=-20 * roar, rz=3 * osc(t, 15) * roar)
        P.add('jaw', rx=34 * roar + 3 * osc(t, 17) * roar)
        P.add('crest', rx=-6 * roar + 3 * osc(t, 8) * roar)
        P.add('tail', rz=9 * osc(t, 3) * flex, rx=8 * flex)
        settle_ = pulse(t, .86, .90, .92, .97)
        P.add('head', ry=9 * osc(t, 11) * settle_)
    return P


def attack(st, t):
    P = Pose()
    crouch = pulse(t, 0, .22, .30, .40)
    lunge = pulse(t, .30, .44, .54, .74)
    P.add('root', y=3.0 * crouch - 10.0 * lunge, z=-1.0 * crouch + 5.0 * pulse(t, .32, .44, .48, .62))
    P.add('body', rx=-6 * crouch + 10 * lunge)
    P.add('neck', rx=-18 * crouch + {1: 14, 2: 24, 3: 4}[st] * lunge)
    P.add('head', rx=-8 * crouch + (8 if st < 3 else 6) * lunge, y=-1.0 * lunge)
    P.add('tail', rx=16 * lunge)
    for n in ('ll', 'lr'):
        P.add(n, rx=10 * crouch - 30 * lunge, z=2.0 * lunge)
    spread = pulse(t, .10, .28, .58, .80)
    for side in 'lr':
        if st > 1:
            wing(P, side, spread, up=30 - 44 * pulse(t, .34, .46, .52, .66), back=14 * crouch - 12 * lunge)
        else:
            flap_small(P, side, 62 * spread * abs(osc(t, 5)))
    if st == 3:
        arms(P, out=30 * crouch + 8 * lunge, fwd=-30 * crouch + 78 * lunge)
    P.add('jaw', rx=32 * pulse(t, .26, .40, .48, .56))
    return P


def hurt(st, t):
    P = Pose()
    hit = pulse(t, 0, .2, .32, .96)
    P.add('root', y=5.0 * hit, x=.9 * osc(t, 3) * (1 - t))
    P.add('body', rx=-8 * hit)
    P.add('neck', rx=-18 * hit, rz=8 * osc(t, 2) * (1 - t))
    P.add('head', rx=-14 * hit)
    P.add('tail', rx=12 * hit)
    for side in 'lr':
        if st > 1:
            wing(P, side, .55 * hit, up=14, back=30)
        else:
            flap_small(P, side, 46 * hit)
    if st == 3:
        arms(P, out=26 * hit, fwd=-14 * hit)
    P.add('jaw', rx=28 * pulse(t, .05, .2, .4, .7))
    P.closed = .1 < t < .7
    return P


def flee(st, t):
    """Waddles off at a run, wings half open and beating."""
    P = Pose()
    a = 2 * math.pi * t
    for n, ph in (('ll', 0.0), ('lr', math.pi)):
        P.add(n, rx=-32 * math.sin(a + ph), z=3.0 * max(0.0, math.cos(a + ph)))
    P.add('root', z=2.2 * abs(math.sin(a)))
    P.add('body', rx=9 + 3 * math.sin(2 * a), ry=5 * math.sin(a))
    P.add('neck', rx=12 - 4 * math.sin(2 * a))
    P.add('head', rx=-7, ry=-5 * math.sin(a))
    P.add('tail', rx=18 + 7 * math.sin(2 * a + 1), rz=8 * math.sin(a))
    for side in 'lr':
        if st > 1:
            wing(P, side, .62, up=10 + 30 * math.sin(2 * a), back=36)
        else:
            flap_small(P, side, 36 + 32 * math.sin(2 * a))
    if st == 3:
        P.add('al', rx=32 * math.sin(a))
        P.add('ar', rx=-32 * math.sin(a))
    P.add('jaw', rx=16 + 8 * math.sin(2 * a))
    return P


def walk(st, t):
    P = Pose()
    a = 2 * math.pi * t
    for n, ph in (('ll', 0.0), ('lr', math.pi)):
        P.add(n, rx=-22 * math.sin(a + ph), z=2.4 * max(0.0, math.cos(a + ph)))
    # no body roll or bob: on the map it moves less than a voxel and only makes every edge shimmer (flicker 3-4 %)
    P.add('tail', rz=8 * math.sin(a))
    if st == 3:
        P.add('al', rx=10 * math.sin(a))
        P.add('ar', rx=-10 * math.sin(a))
    return P


def wings_pose(st, t):
    """Test only: folded at t = 0, then opening to the sheet's pose."""
    P = Pose()
    for side in 'lr':
        wing(P, side, t)
    return P


ANIMS = {'calm': calm, 'idle': idle, 'attack': attack, 'hurt': hurt, 'flee': flee, 'walk': walk, 'wings': wings_pose}


def matrices(P, pivot):
    def mat(name, piv):
        rx, ry, rz, x, y, z = P.get(name, [0] * 6)
        r = (Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
             @ Matrix.Rotation(math.radians(rx), 4, 'X'))
        return Matrix.Translation(piv + Vector((x, y, z)) * SCALE[0]) @ r @ Matrix.Translation(-piv)

    root = Matrix.Translation((0, -CENTRE[0], 0)) @ mat('root', Vector((0, 0, 0)))
    rear = root @ mat('rear', pivot['rear'])
    body = rear @ mat('body', pivot['body'])
    neck = body @ mat('neck', pivot['neck'])
    head = neck @ mat('head', pivot['head'])
    out = {'body': body, 'leaves': body, 'neck': neck, 'head': head, 'jaw': head @ mat('jaw', pivot['jaw']),
           'crest': head @ mat('crest', pivot['crest']), 'tail': body @ mat('tail', pivot['tail']),
           'al': body @ mat('al', pivot['al']), 'ar': body @ mat('ar', pivot['ar']),
           'll': rear @ mat('ll', pivot['ll']), 'lr': rear @ mat('lr', pivot['lr'])}
    for side, sign in (('l', -1), ('r', 1)):
        # a fraction of a voxel off the grid: the wing lies on the body without two faces in one plane
        off = Matrix.Translation((sign * .2, .17, .13))
        for kind in ('wf', 'ws'):
            name = kind + side
            out[name] = body @ off @ mat(name, pivot[name])
    return out


def shown(P, meshes):
    """The parts seen in this pose: each wing folded or spread."""
    names = ['body', 'leaves', 'neck', 'head', 'jaw', 'crest', 'tail', 'al', 'ar', 'll', 'lr']
    names += [('ws' if 'ws' + s in meshes and (P.open[s] or 'wf' + s not in meshes) else 'wf') + s for s in 'lr']
    return [n for n in names if n in meshes]


def low(M, name):
    a = np.array(M[name], np.float32)
    return float((VERTS[name] @ a[2, :3] + a[2, 3]).min())


def settle(M, names, pivot, grounded):
    """Nothing below the floor in any frame: the tail lifts, feet stand on the floor, else the figure rises."""
    if 'tail' in names and low(M, 'tail') < 0:
        piv = pivot['tail']
        base = M['tail'].copy()
        for deg in range(1, 40):
            M['tail'] = base @ Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, 'X') @ Matrix.Translation(-piv)
            if low(M, 'tail') >= -.05:
                break
    if grounded:
        for n in ('ll', 'lr'):
            z = low(M, n)
            if z < 1.5:
                M[n] = Matrix.Translation((0, 0, -z)) @ M[n]
    z = min(low(M, n) for n in names if n in VERTS)
    if z < -.05:
        for n in M:
            M[n] = Matrix.Translation((0, 0, -z)) @ M[n]
    return M


def posed(meshes, pivot, st, clip, t):
    STAGE[0] = st
    P = ANIMS[clip](st, t)
    names = shown(P, meshes)
    airborne = clip == 'flee' or P.get('root', [0] * 6)[5] > 1.5
    return P, names, settle(matrices(P, pivot), names, pivot, not airborne)


# ─────────────────────────── scene ───────────────────────────
def scene(meshes, scale):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    objs = {}
    for name in meshes:
        if name == 'head_closed':
            continue
        o = bpy.data.objects.new(name, meshes[name])
        sc.collection.objects.link(o)
        objs[name] = o
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', scale, 4000
    co = bpy.data.objects.new('c', cam)
    co.rotation_euler = (math.radians(90) - EL, 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    D.lights()                                               # kindlet's light, unchanged (standard 8.3)
    me = bpy.data.meshes.new('floor')
    me.from_pydata([(-400, -400, -.02), (400, -400, -.02), (400, 400, -.02), (-400, 400, -.02)], [], [(0, 1, 2, 3)])
    floor = bpy.data.objects.new('floor', me)
    floor.is_shadow_catcher = True
    floor.visible_diffuse = floor.visible_glossy = False
    sc.collection.objects.link(floor)
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.samples, cy.use_adaptive_sampling, cy.seed, cy.use_animated_seed = 48, False, 7, False
    print('device', D.use_gpu(), flush=True)
    sc.render.film_transparent = True
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = FW, FH
    return objs


def frame(objs, meshes, pivot, st, view, clip, t, path, yaw=None):
    P, names, M = posed(meshes, pivot, st, clip, t)
    turn = Matrix.Rotation(math.radians(TURN[view] if yaw is None else yaw), 4, 'Z')
    objs['head'].data = meshes['head_closed' if P.closed else 'head']
    for n, o in objs.items():
        o.hide_render = n not in names
        if n in M:
            o.matrix_world = turn @ M[n]
    bpy.context.scene.render.filepath = path
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    if 'probe' in ARGS:
        print(f'frame {time.time() - t1:.1f}s at {time.time() - T0:.0f}s', flush=True)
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
    here = os.path.dirname(os.path.abspath(__file__))
    newest = max(os.path.getmtime(os.path.join(here, n)) for n in ('duck.py', 'duck_anim.py'))
    return 'resume' in ARGS and os.path.exists(path) and os.path.getmtime(path) > newest


def cloud(meshes, pivot, st, clips, turn):
    """Screen box of every pose of these clips in one view: the camera must hold all of them."""
    box = [1e9, -1e9, 1e9, -1e9]
    rot = np.array(Matrix.Rotation(math.radians(turn), 3, 'Z'), np.float32)
    for clip in clips:
        n = CLIPS[clip][0]
        for i in range(n):
            _, names, M = posed(meshes, pivot, st, clip, i / n)
            for name in names:
                if name not in VERTS:
                    continue
                a = np.array(M[name], np.float32)
                q = (VERTS[name] @ a[:3, :3].T + a[:3, 3]) @ rot.T
                sx, sy = q[:, 0], q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL)
                box = [min(box[0], sx.min()), max(box[1], sx.max()), min(box[2], sy.min()), max(box[3], sy.max())]
    return [float(v) for v in box]


def bake_map(st, meshes, pivot, out, still):
    P, names, M = posed(meshes, pivot, st, 'calm', 0)
    pts = []
    for n in names:
        if n in VERTS:
            a = np.array(M[n], np.float32)
            pts.append(VERTS[n] @ a[:3, :3].T + a[:3, 3])
    pts = np.concatenate(pts)
    q = pts @ np.array(Matrix.Rotation(math.radians(45), 3, 'Z'), np.float32).T
    sx, sy = q[:, 0], q[:, 2] * math.cos(MAP_EL) + q[:, 1] * math.sin(MAP_EL)
    scale = math.sqrt(float(np.ptp(sx)) * float(np.ptp(sy))) * MAP_W / MAP_SIZE[st]
    objs = scene(meshes, scale)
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
        feet = (pivot['ll'] + pivot['lr']) / 2
        paws = Matrix.Rotation(math.radians(yaw + 45), 3, 'Z') @ Vector((feet.x, feet.y - CENTRE[0], 0))
        cam.location = paws + up * ((MAP_FEET - .5) * MAP_H * scale / MAP_W) - fwd * 900
        for clip in ('walk', 'calm'):
            if ONLY and clip not in ONLY:
                continue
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
            if n == 'leaves':
                continue
            a = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', a)
            VERTS[n] = a.reshape(-1, 3)
        print(f'built s{st - 1} at {time.time() - T0:.0f}s', flush=True)
        out = f'{OUT}/s{st - 1}'
        os.makedirs(out, exist_ok=True)
        if 'map' in ARGS or 'mapstill' in ARGS:
            bake_map(st, meshes, pivot, out, 'mapstill' in ARGS)
            continue
        # one camera scale per stage that holds every frame of every battle clip, spread wings included
        ext = {v: cloud(meshes, pivot, st, ('flee',) if v == 'side' else ('calm', 'idle', 'attack', 'hurt'), t)
               for v, t in TURN.items()}
        scale = max(max((e[1] - e[0]) / .94, (e[3] - e[2]) / (.90 * FH / FW)) for e in ext.values())
        print(f'scale s{st - 1} {scale:.0f} boxes', {v: [round(x) for x in e] for v, e in ext.items()}, flush=True)
        objs = scene(meshes, scale)
        cam = bpy.context.scene.camera
        fwd = Vector((0, math.cos(EL), -math.sin(EL)))
        up = Vector((0, math.sin(EL), math.cos(EL)))

        def aim(view):                                      # feet on the same line in every view
            e = ext[view]
            cam.location = Vector(((e[0] + e[1]) / 2, 0, 0)) + up * (e[2] + scale * FH / FW * (.5 - .05)) - fwd * 900

        tmp = f'{out}/_frame.png'
        if 'probe' in ARGS:                                       # a few idle frames, for tuning
            aim('front')
            save_sheet(f'{out}/probe.png', [frame(objs, meshes, pivot, st, 'front', 'idle', t, tmp)
                                            for t in (0, .14, .30, .38, .50, .66, .80, .86)])
        elif 'wings' in ARGS:                                     # folded -> spread, front and back
            shots = []
            for view in ('front', 'back'):
                aim(view)
                shots += [frame(objs, meshes, pivot, st, view, 'wings', t, tmp) for t in (0, .14, .5, 1.0)]
            save_sheet(f'{out}/wings.png', shots)
        elif 'check' in ARGS:                                     # a few attack, hurt and flee frames, rough
            bpy.context.scene.cycles.samples = 16
            shots = []
            for view, clip, t in (('front', 'calm', 0), ('front', 'attack', .24), ('front', 'attack', .46), ('back', 'attack', .46),
                                  ('back', 'calm', 0), ('front', 'hurt', .24), ('side', 'flee', .1), ('side', 'flee', .6)):
                aim(view)
                shots.append(frame(objs, meshes, pivot, st, view, clip, t, tmp))
            save_sheet(f'{out}/check.png', shots)
        elif 'strip' in ARGS:
            for clip, step in (('idle', 2), ('attack', 2), ('hurt', 1), ('flee', 1)):
                view = 'side' if clip == 'flee' else 'front'
                aim(view)
                n = CLIPS[clip][0]
                save_sheet(f'{out}/strip_{clip}.png',
                           [frame(objs, meshes, pivot, st, view, clip, i / n, tmp) for i in range(0, n, step)])
        else:
            for view, clips in (('side', ('flee',)), ('front', ('calm', 'idle', 'attack', 'hurt')),
                                ('back', ('calm', 'idle', 'attack', 'hurt'))):
                aim(view)
                for clip in clips:
                    if ONLY and clip not in ONLY:
                        continue
                    if fresh(f'{out}/{view}_{clip}.webp'):
                        continue
                    n = CLIPS[clip][0]
                    frames = [frame(objs, meshes, pivot, st, view, clip, i / n, tmp) for i in range(n)]
                    save_sheet(f'{out}/{view}_{clip}.webp', frames)
                    print(f'BAKED s{st - 1} {view}_{clip} ({n} frames)', flush=True)
        if os.path.exists(tmp):
            os.remove(tmp)


main()
