"""Animations of the fire phoenix line (species 'blazeling'): splits the voxel model of phoenix_fire.py into rigid
parts and bakes sprite sheets. Same outputs, frame sizes, camera and light as kindlet_anim.py.

    blender --background --factory-startup --python tool/blender/phoenix_fire_anim.py -- OUTDIR [stages 1,2,3]
        [probe | strip | map | mapstill] [resume] [only=walk,idle]

Every wing exists twice: folded (the resting pose) and spread. A clip swaps them while the spread one still lies
back along the body, so the wing reads as opening. The model faces -Y; rx > 0 tips a part's front down (the tail
lifts), rz > 0 turns the head towards +x.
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
import phoenix_fire as F  # noqa: E402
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
MOUTH = k.hexc('4a120e')
# (s, v) pivots; hip = top of the moving legs; neck = rows that bend (s2, s3); jaw = (mouth line v, chin v, hinge s,
# half width); shoulder = (du, s, v)
CFG = {1: dict(hip=440, legs=(748, 450), head=(700, 300), tail=(835, 385), jaw=(256, 279, 613, 24), neck=None,
               shoulder=(80, 700, 340)),
       2: dict(hip=396, legs=(728, 396), head=(700, 188), tail=(766, 352), jaw=(169, 188, 654, 13), neck=(232, 700),
               shoulder=(30, 712, 252)),
       3: dict(hip=404, legs=(712, 404), head=(678, 184), tail=(766, 354), jaw=(170, 186, 626, 13), neck=(230, 672),
               shoulder=(30, 690, 250))}
VERTS = {}


# ─────────────────────────── rig ───────────────────────────
def build(st):
    bare, folded = F.__dict__[f'stage{st}']('bare'), F.__dict__[f'stage{st}']('folded')
    spread = F.__dict__[f'stage{st}']('spread') if st > 1 else None
    for m in (bare, folded, spread):
        if m is not None:
            k.drop_floating(m)
    m, cfg, p = bare, CFG[st], bare.p
    G = np.where(m.V, m.G, 0)
    G[m.V & (G == 0)] = 1
    legs = (G == 4) & (m.v >= cfg['hip'])
    G[(G == 4) & ~legs] = 1
    filled = np.nonzero(m.V)
    mid = [(a.min() + a.max() + 1) / 2 for a in filled[:2]]
    origin = np.array((m.X[0, 0, 0] - .5, m.Y[0, 0, 0] - .5, 0))

    def local(u, s, v):
        q = m.pt(u, s, v) - origin
        return Vector((q[0] - mid[0], q[1] - mid[1], q[2]))

    inner = m.V.copy()
    for axis in range(3):
        inner &= np.roll(m.V, 1, axis) & np.roll(m.V, -1, axis)

    parts = {'body': G == 1, 'head': G == 2, 'tail': G == 3, 'll': legs & (m.u < 256), 'lr': legs & (m.u >= 256)}
    pivot = {'head': local(256, *cfg['head']), 'tail': local(256, *cfg['tail']), 'body': local(256, 720, cfg['hip'])}
    for name, sign in (('ll', -1), ('lr', 1)):
        pivot[name] = local(256 + sign * 45, *cfg['legs'])
    pivot['rear'] = local(256, cfg['legs'][0] + 40, cfg['hip'])

    if cfg['neck']:                                       # the bare neck bends on its own, the head rides on it
        top, at = cfg['neck']
        neck = parts['body'] & (m.v < top) & (m.du < 26) & (m.s < at + 45)
        plug = neck & (m.v > top - 6 * p) & inner         # hidden overlap: no gap when the neck bends
        parts['body'] = (parts['body'] & ~neck) | plug
        parts['neck'] = neck
        pivot['neck'] = local(256, at, top)
    else:
        parts['neck'] = np.zeros(m.V.shape, bool)
        pivot['neck'] = pivot['head']

    colours = {n: m.C for n in parts}
    cut, chin, hinge, half_w = cfg['jaw']
    jaw = parts['head'] & (m.v >= cut) & (m.v < chin) & (m.s < hinge) & (m.du <= half_w)
    rest = parts['head'] & ~jaw
    head_c = m.C.copy()
    wall = rest & (np.roll(jaw, 1, 2) | np.roll(jaw, 1, 1)) & inner
    head_c[wall] = MOUTH
    jaw_c = m.C.copy()
    jaw_c[jaw & ~np.roll(jaw, -1, 2) & inner] = MOUTH
    parts['head'], parts['jaw'] = rest, jaw
    colours['head'], colours['jaw'] = head_c, jaw_c
    pivot['jaw'] = local(256, hinge, cut)

    du_s, s_s, v_s = cfg['shoulder']
    for side, sign in (('l', -1), ('r', 1)):
        half = (m.u < 256) if sign < 0 else (m.u >= 256)
        diff = folded.V & (~bare.V | (np.abs(folded.C - bare.C).sum(-1) > .01))
        parts['wf' + side], colours['wf' + side] = diff & half, folded.C
        pivot['wf' + side] = local(256 + sign * du_s, s_s, v_s)
        if spread is not None:
            parts['ws' + side], colours['ws' + side] = spread.V & ~bare.V & half, spread.C
            pivot['ws' + side] = pivot['wf' + side]

    # closed eyes: the eye voxels turn into face with a lid line
    dark = np.zeros(m.V.shape, bool)
    for c in (F.EYE, F.EYE_B, F.WHITE, F.AMBER):
        dark |= np.abs(head_c - np.array(c, np.float32)).sum(-1) < .02
    eye = parts['head'] & dark & (m.du >= 10) & (m.v < cut)
    closed = head_c.copy()
    closed[eye] = F.FACE
    if eye.any():
        line = np.median(m.v[eye])
        closed[eye & (np.abs(m.v - line) <= p * .6)] = F.EYE

    meshes = {n: k.mesh(m, V=V, col=colours[n], mid=mid, claws=[])[0] for n, V in parts.items() if V.any()}
    meshes['head_closed'] = k.mesh(m, V=parts['head'], col=closed, mid=mid, claws=[])[0]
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
    """Open one wing by `amount` 0..1 towards `up` degrees above and `back` degrees behind the sheet's spread pose."""
    if amount <= .12:
        return
    sign = -1 if side == 'l' else 1
    P.open[side] = True
    u = -58 + (up + 58) * amount
    b = 78 + (back - 78) * amount
    P.add('ws' + side, ry=-sign * u, rz=sign * b, rx=twist)


def flap_small(P, side, up):
    """The folded wing lifting off the flank (the chick's flutter, little shrugs)."""
    sign = -1 if side == 'l' else 1
    P.add('wf' + side, ry=-sign * up)


def life(P, t):
    P.add('head', rx=2.0 * osc(t, 1), ry=2.5 * osc(t, 2), rz=5.0 * osc(t, 1))
    P.add('neck', rx=1.5 * osc(t, 1), rz=2.0 * osc(t, 1))
    P.add('tail', rz=3.5 * osc(t, 1), rx=1.2 * (1 - math.cos(2 * math.pi * t)))


def calm(st, t):
    P = Pose()
    life(P, t)
    P.add('head', ry=7 * pulse(t, .58, .64, .78, .84))                 # a curious tilt
    P.closed = .40 < t < .46
    return P


def idle(st, t):
    P = Pose()
    life(P, t)
    if st == 1:                  # tries to fly: crouches, flutters and hops, topples onto its rump, chirps, shakes
        crouch = pulse(t, .02, .08, .10, .14)
        fly = pulse(t, .12, .18, .46, .52)
        beat = abs(osc(t, 9))
        hop = abs(osc(t - .14, 4)) * pulse(t, .14, .18, .44, .48)
        P.add('body', z=-2.5 * crouch)
        P.add('head', z=-2.5 * crouch, rx=10 * crouch - 14 * fly)
        P.add('root', z=9.0 * hop)
        for side in 'lr':
            flap_small(P, side, 78 * beat * fly + 12 * crouch)
        P.add('tail', rx=16 * fly * beat)
        fall = pulse(t, .50, .58, .70, .80)
        P.add('rear', rx=-26 * fall)
        P.add('tail', rx=30 * fall)
        for n in ('ll', 'lr'):
            P.add(n, rx=-30 * fall - 14 * osc(t, 8) * fall * (1 if n == 'll' else -1), z=2.0 * fall)
        for side in 'lr':
            flap_small(P, side, 30 * fall)
        chirp = pulse(t, .22, .25, .28, .31) + pulse(t, .36, .39, .42, .45) + pulse(t, .62, .65, .67, .70)
        P.add('jaw', rx=34 * chirp)
        P.closed = .54 < t < .61
        shake = pulse(t, .80, .83, .90, .95)
        P.add('body', ry=8 * osc(t, 12) * shake)
        P.add('head', ry=13 * osc(t, 12) * shake, rz=8 * osc(t, 12) * shake)
        for side in 'lr':
            flap_small(P, side, 26 * shake * abs(osc(t, 12)))
    elif st == 2:                # preens: opens one wing, nibbles under it, then stretches both wide and shakes
        one = pulse(t, .04, .14, .44, .52)
        wing(P, 'r', one, up=6, back=26)
        turn = pulse(t, .10, .20, .44, .52)
        nib = osc(t, 14) * pulse(t, .20, .24, .40, .44)
        P.add('neck', rz=48 * turn, rx=24 * turn + 5 * nib)
        P.add('head', rz=62 * turn, rx=30 * turn + 9 * nib, ry=14 * turn)
        P.add('jaw', rx=20 * max(0.0, nib))
        P.closed = .24 < t < .38
        big = pulse(t, .54, .66, .80, .90)
        for side in 'lr':
            wing(P, side, big, up=34 + 8 * osc(t, 7) * big, back=-4)
        P.add('neck', rx=-20 * big)
        P.add('head', rx=-14 * big)
        P.add('body', rx=-7 * big)
        P.add('tail', rx=22 * big, rz=12 * osc(t, 6) * big)
        P.add('root', z=1.5 * big)
        P.add('jaw', rx=24 * pulse(t, .64, .68, .72, .77))
        shake = pulse(t, .80, .84, .92, .97)
        P.add('body', ry=6 * osc(t, 13) * shake)
        P.add('head', ry=12 * osc(t, 13) * shake, rz=10 * osc(t, 13) * shake)
        P.add('tail', rz=14 * osc(t, 13) * shake)
    else:                        # rebirth: bows deep, unfurls, lifts off with two great beats and a call, lands, folds
        bow = pulse(t, .03, .14, .20, .30)
        P.add('neck', rx=34 * bow)
        P.add('head', rx=20 * bow)
        P.add('body', rx=9 * bow, z=-2.5 * bow)
        P.add('tail', rx=20 * bow)
        P.closed = .10 < t < .24
        opened = pulse(t, .14, .34, .82, .95)
        beats = pulse(t, .34, .40, .70, .76)
        phase = 2 * math.pi * (t - .34) / .21
        stroke = math.sin(phase) * beats
        up = 4 + 26 * pulse(t, .24, .34, .80, .86) + 34 * stroke
        for side in 'lr':
            wing(P, side, opened, up=up - 30 * bow, back=-6 + 14 * math.cos(phase) * beats)
        air = pulse(t, .30, .44, .68, .82)
        P.add('root', z=15.0 * air - 3.0 * math.sin(phase) * beats * air)
        for n in ('ll', 'lr'):
            P.add(n, rx=26 * air)
        P.add('body', rx=-12 * air)
        P.add('tail', rx=14 * air + 6 * math.cos(phase) * beats, rz=9 * osc(t, 3) * air)
        call = pulse(t, .42, .50, .66, .74)
        P.add('neck', rx=-20 * call)
        P.add('head', rx=-16 * call, rz=4 * osc(t, 15) * call)
        P.add('jaw', rx=34 * call)
        land = pulse(t, .81, .85, .87, .93)
        P.add('body', z=-2.5 * land)
        P.add('neck', rx=10 * land)
    return P


def attack(st, t):
    P = Pose()
    crouch = pulse(t, 0, .22, .30, .40)
    lunge = pulse(t, .30, .44, .54, .74)
    P.add('root', y=3.0 * crouch - 10.0 * lunge, z=-1.0 * crouch + 6.0 * pulse(t, .32, .44, .48, .62))
    P.add('body', rx=-6 * crouch + 9 * lunge)
    P.add('neck', rx=-18 * crouch + 26 * lunge)
    P.add('head', rx=-8 * crouch + 10 * lunge, y=-1.0 * lunge)
    P.add('tail', rx=18 * lunge)
    for n in ('ll', 'lr'):
        P.add(n, rx=10 * crouch - 34 * lunge, z=2.0 * lunge)
    spread = pulse(t, .10, .28, .58, .80)
    for side in 'lr':
        if st > 1:
            wing(P, side, spread, up=44 - 62 * pulse(t, .34, .46, .52, .66), back=12 * crouch - 14 * lunge)
        else:
            flap_small(P, side, 70 * spread * abs(osc(t, 5)))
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
            wing(P, side, .55 * hit, up=24, back=30)
        else:
            flap_small(P, side, 50 * hit)
    P.add('jaw', rx=28 * pulse(t, .05, .2, .4, .7))
    P.closed = .1 < t < .7
    return P


def flee(st, t):
    """Runs for it on two legs, wings half open and beating."""
    P = Pose()
    a = 2 * math.pi * t
    for n, ph in (('ll', 0.0), ('lr', math.pi)):
        P.add(n, rx=-34 * math.sin(a + ph), z=3.0 * max(0.0, math.cos(a + ph)))
    P.add('root', z=2.5 * abs(math.sin(a)))
    P.add('body', rx=10 + 3 * math.sin(2 * a))
    P.add('neck', rx=14 - 4 * math.sin(2 * a))
    P.add('head', rx=-6)
    P.add('tail', rx=20 + 7 * math.sin(2 * a + 1), rz=6 * math.sin(a))
    for side in 'lr':
        if st > 1:
            wing(P, side, .62, up=20 + 40 * math.sin(2 * a), back=34)
        else:
            flap_small(P, side, 40 + 36 * math.sin(2 * a))
    P.add('jaw', rx=18 + 8 * math.sin(2 * a))
    return P


def walk(st, t):
    P = Pose()
    a = 2 * math.pi * t
    for n, ph in (('ll', 0.0), ('lr', math.pi)):
        P.add(n, rx=-22 * math.sin(a + ph), z=2.6 * max(0.0, math.cos(a + ph)))
    P.add('tail', rz=7 * math.sin(a))           # no body or head bob: under a pixel on the map, it only shimmers
    return P


ANIMS = {'calm': calm, 'idle': idle, 'attack': attack, 'hurt': hurt, 'flee': flee, 'walk': walk}


def matrices(P, pivot):
    def mat(name, piv):
        rx, ry, rz, x, y, z = P.get(name, [0] * 6)
        r = (Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
             @ Matrix.Rotation(math.radians(rx), 4, 'X'))
        return Matrix.Translation(piv + Vector((x, y, z))) @ r @ Matrix.Translation(-piv)

    root = mat('root', Vector((0, 0, 0)))
    rear = root @ mat('rear', pivot['rear'])
    body = rear @ mat('body', pivot['body'])
    neck = body @ mat('neck', pivot['neck'])
    head = neck @ mat('head', pivot['head'])
    out = {'body': body, 'neck': neck, 'head': head, 'jaw': head @ mat('jaw', pivot['jaw']),
           'tail': body @ mat('tail', pivot['tail']), 'll': rear @ mat('ll', pivot['ll']),
           'lr': rear @ mat('lr', pivot['lr'])}
    for side, sign in (('l', -1), ('r', 1)):
        # a fifth of a voxel off the grid: the wing lies on the body without two faces in one plane
        off = Matrix.Translation((sign * .2, .17, .13))
        for kind in ('wf', 'ws'):
            name = kind + side
            if name in pivot:
                out[name] = body @ off @ mat(name, pivot[name])
    return out


def shown(P, meshes):
    """The parts seen in this pose: each wing folded or spread."""
    names = ['body', 'neck', 'head', 'jaw', 'tail', 'll', 'lr']
    names += [('ws' if P.open[s] and 'ws' + s in meshes else 'wf') + s for s in 'lr']
    return [n for n in names if n in meshes]


def low(M, name):
    a = np.array(M[name], np.float32)
    return float((VERTS[name] @ a[2, :3] + a[2, 3]).min())


def settle(M, names, grounded):
    if grounded:
        for n in ('ll', 'lr'):
            z = low(M, n)
            if z < 1.2:
                M[n] = Matrix.Translation((0, 0, -z)) @ M[n]
    z = min(low(M, n) for n in names)
    if z < 0:
        for n in M:
            M[n] = Matrix.Translation((0, 0, -z)) @ M[n]
    return M


def posed(meshes, pivot, st, clip, t):
    P = ANIMS[clip](st, t)
    names = shown(P, meshes)
    airborne = clip == 'flee' or P.get('root', [0] * 6)[5] > 1.0
    return P, names, settle(matrices(P, pivot), names, not airborne)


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
    for energy, rot, tint in k.SUNS:                          # kindlet's light, unchanged (standard 8.3)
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
    newest = max(os.path.getmtime(os.path.join(here, n)) for n in ('phoenix_fire.py', 'phoenix_fire_anim.py'))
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
                a = np.array(M[name], np.float32)
                q = (VERTS[name] @ a[:3, :3].T + a[:3, 3]) @ rot.T
                sx, sy = q[:, 0], q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL)
                box = [min(box[0], sx.min()), max(box[1], sx.max()), min(box[2], sy.min()), max(box[3], sy.max())]
    return [float(v) for v in box]


def bake_map(st, meshes, pivot, out, still):
    P, names, M = posed(meshes, pivot, st, 'calm', 0)
    pts = np.concatenate([VERTS[n] for n in names])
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
        paws = Matrix.Rotation(math.radians(yaw + 45), 3, 'Z') @ Vector((feet.x, feet.y, 0))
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
            a = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', a)
            VERTS[n] = a.reshape(-1, 3)
        print(f'built s{st - 1} at {time.time() - T0:.0f}s', flush=True)
        out = f'{OUT}/s{st - 1}'
        os.makedirs(out, exist_ok=True)
        if 'map' in ARGS or 'mapstill' in ARGS:
            bake_map(st, meshes, pivot, out, 'mapstill' in ARGS)
            continue
        # one camera scale per stage that holds every frame of every battle clip, flying and spread wings included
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
                                            for t in (0, .14, .3, .44, .58, .68, .74, .9)])
        elif 'check' in ARGS:                                     # a few attack, hurt and flee frames, rough
            bpy.context.scene.cycles.samples = 12
            shots = []
            for view, clip, t in (('front', 'attack', .24), ('front', 'attack', .46), ('back', 'attack', .46),
                                  ('front', 'hurt', .24), ('side', 'flee', .1), ('side', 'flee', .6)):
                aim(view)
                shots.append(frame(objs, meshes, pivot, st, view, clip, t, tmp))
            save_sheet(f'{out}/check.png', shots)
        elif 'strip' in ARGS:
            for clip, step in (('idle', 3), ('attack', 2), ('hurt', 1), ('flee', 1)):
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
