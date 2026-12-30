"""Animations of the coral turtle line (Shellip, Coralback, Atollon): splits the voxel model of coralturtle.py
into rigid parts and bakes sprite sheets.

    blender --background --python tool/blender/coralturtle_anim.py -- OUTDIR [stages 1,2,3] [still | strip | probe | map | mapstill] [resume] [only=walk,idle]

Same frames, clips and cameras as kindlet_anim.py: OUTDIR/s<N>/{front,back}_{calm,idle,attack,hurt}.webp and
side_flee.webp (facing left), frames 560x448, 8 columns. `map` writes {se,ne,nw,sw}_{walk,calm}.webp (544x435).
The light is kindlet.py's (docs/monster_standard.md 8.3); nothing here changes it.
The model faces -Y; rx > 0 tips a part's front DOWN; a flipper on +x is raised by ry < 0, on -x by ry > 0.

Idles (one per stage, all different):
  1 Shellip    swims on dry land: head up, rows both flippers in big strokes like a hatchling running to sea.
  2 Coralback  shakes the water off: whole body and head wobble, flippers flap, eyes shut, then chin up.
  3 Atollon    deep island call: draws breath, lifts the head, bellows with open jaw, stamps a front foot.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coralturtle as ct  # noqa: E402
import kindlet as k  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(ARGS[0])
FW, FH, COLS = 560, 448, 8
EL = math.radians(28)
TURN = {'front': -40, 'back': -136, 'side': -72}
# pivots in cells (x from the middle, y = depth from the nose, z = height); legs are given for +x
# stages 2 and 3 were remodelled 1.5x finer (v7); their numbers below are the old cell values times SC
SC = {1: 1.0, 2: 1.5, 3: 1.5}
_OLD = {1: dict(head=(0, 17, 17), jaw=(0, 9, 22), tail=(0, 37, 6), front=(8, 17, 9), hind=(9, 33, 7),
                grounded=('lf', 'rf', 'lh', 'rh')),
        2: dict(head=(0, 21, 58), jaw=(0, 12, 61), tail=(0, 45, 17), front=(9, 29, 46), hind=(9, 42, 23),
                grounded=('lh', 'rh')),
        3: dict(head=(0, 22, 53), jaw=(0, 17, 53), tail=(0, 73, 21), front=(19, 36, 38), hind=(17, 66, 27),
                grounded=('lf', 'rf', 'lh', 'rh'))}
CFG = {st: {k_: (tuple(c * SC[st] for c in v) if k_ != 'grounded' else v) for k_, v in d.items()}
       for st, d in _OLD.items()}
CUR = [1.0]          # cell scale of the stage being baked (Pose offsets x, y, z)
CLIPS = {'calm': (40, 12), 'idle': (40, 12), 'attack': (26, 16), 'hurt': (10, 14), 'flee': (8, 14), 'walk': (8, 10)}
HEADINGS = {'se': 0, 'ne': 90, 'nw': 180, 'sw': 270}
MAP_W, MAP_H, MAP_FEET, MAP_EL = 544, 435, .66, math.radians(30)
MAP_SIZE = {1: 107.0, 2: 146.0 * 1.5, 3: 165.0 * 1.5}
LEGS = ('lf', 'rf', 'lh', 'rh')
PARTS = ('body', 'head', 'jaw', 'tail') + LEGS
ONLY = next((a[5:].split(',') for a in ARGS if a.startswith('only=')), None)
MOUTH, TONGUE = k.hexc('4a1418'), k.hexc('d0626a')
LID = k.hexc('1d4a46')
VERTS = {}


# ─────────────────────────── rig ───────────────────────────
def grow(mask, inside, steps):
    """`mask` spreading into `inside`: the hidden plug that keeps a joint closed while the part turns."""
    out = mask.copy()
    for _ in range(steps):
        nxt = out.copy()
        for axis in range(3):
            nxt |= np.roll(out, 1, axis) | np.roll(out, -1, axis)
        out |= nxt & inside
    return out & ~mask


def build(st):
    m = ct.STAGES[st]()
    m.drop_floating()
    cfg = CFG[st]
    x, y, z = np.broadcast_arrays(m.x, m.y, m.z)
    own = {n: m.V & (m.P == ct.PARTS.index(n)) for n in ct.PARTS}
    inner = m.V.copy()
    for axis in range(3):
        inner &= np.roll(m.V, 1, axis) & np.roll(m.V, -1, axis)

    head = own['head']
    if st == 1:                  # the little muzzle: lower lip and chin
        jaw = head & (z < 21) & (y < 7) & (np.abs(x) < 7)
    elif st == 2:                # under the mouth line
        jaw = head & (z < 60 * 1.5) & (y < 12 * 1.5)
    else:                        # the open lower jaw; fangs, beak tip and the back of the mouth stay with the head
        q = 1.5
        jaw = head & (z < 54 * q) & (y < 18 * q) & ~((y < 3 * q) & (z >= 52 * q) & (np.abs(x) < 2.5 * q))
        jaw &= ~((z >= 52 * q) & (np.abs(x) > 4.6 * q) & (np.abs(x) < 6.2 * q) & (y >= 6 * q) & (y < 8 * q))
        jaw &= ~((z >= 52 * q) & (y >= 7 * q) & (y < 11 * q))
    rest = head & ~jaw

    floor_ = jaw & ~np.roll(jaw, -1, 2) & inner
    wall = rest & (np.roll(jaw, 1, 2) | np.roll(jaw, 1, 1)) & inner
    if st < 3:                   # only voxels hidden while the mouth is shut get mouth colours
        m.C[floor_ | wall] = MOUTH
        m.C[floor_ & (np.abs(x) < 3)] = TONGUE

    parts = {n: own[n].copy() for n in ct.PARTS}
    parts['head'], parts['jaw'] = rest, jaw
    body_in = own['body'] & inner
    for n in LEGS + ('tail', 'head'):
        parts[n] |= grow(parts[n], body_in, 4)
    parts['jaw'] |= grow(jaw, rest & inner, 3)
    parts['body'] |= grow(own['body'], (rest | own['tail']) & inner, 3)

    pivot = {n: Vector(cfg[n]) for n in ('head', 'jaw', 'tail')}
    for n, p, side in (('lf', 'front', -1), ('rf', 'front', 1), ('lh', 'hind', -1), ('rh', 'hind', 1)):
        pivot[n] = Vector((side * cfg[p][0], cfg[p][1], cfg[p][2]))
    pivot['body'] = Vector((0, (cfg['front'][1] + cfg['hind'][1]) / 2, cfg['hind'][2]))
    pivot['rear'] = Vector((0, cfg['hind'][1], cfg['hind'][2]))

    # closed eyes: the eye voxels turn into skin with a lid line across the middle
    eye = m.eye & rest
    closed = m.C.copy()
    skin = np.array(k.hexc('4fa79d'), np.float32)
    closed[eye] = skin
    zs = np.nonzero(eye)[2]
    mid_z = int(round((zs.min() + zs.max()) / 2))
    line = np.zeros(m.V.shape, bool)
    line[:, :, mid_z] = True
    closed[eye & line] = LID

    meshes = {n: ct.mesh(m, V=v) for n, v in parts.items()}
    meshes['head_closed'] = ct.mesh(m, V=parts['head'], col=closed)
    print('STAGE', st, 'parts', {n: int(v.sum()) for n, v in parts.items()}, 'eye voxels', int(eye.sum()), flush=True)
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

    def add(self, name, rx=0, ry=0, rz=0, x=0, y=0, z=0):
        o = self.setdefault(name, [0.0] * 6)
        for i, val in enumerate((rx, ry, rz, x * CUR[0], y * CUR[0], z * CUR[0])):
            o[i] += val


def life(P, t):
    """The always-on soft motion; zero at t = 0 and 1."""
    P.add('head', rx=1.6 * osc(t, 1), rz=2.2 * osc(t, 1))
    P.add('tail', rz=6.0 * osc(t, 1))


def calm(st, t):
    P = Pose()
    life(P, t)
    if st < 3:
        P.add('lf', ry=1.6 * osc(t, 1))
        P.add('rf', ry=-1.6 * osc(t, 1))
    P.closed = .46 < t < .53
    return P


def mouth(P, deg):
    P.add('jaw', rx=deg)


def idle(st, t):
    P = Pose()
    life(P, t)
    if st == 1:                      # swims on dry land
        up = pulse(t, .06, .18, .80, .93)
        a = 2 * math.pi * 3 * (t - .12) / .75
        stroke, lift = math.sin(a), max(0.0, math.cos(a))
        for n, side in (('lf', -1), ('rf', 1)):
            P.add(n, rz=side * 26 * stroke * up, ry=-side * (6 + 24 * lift) * up)
        for n, ph in (('lh', 0.0), ('rh', math.pi)):
            P.add(n, rx=-16 * math.sin(a * 2 + ph) * up)
        P.add('head', rx=-13 * up + 4 * math.sin(a * 2) * up, z=1.0 * up)
        P.add('body', rx=-3 * up, ry=4 * stroke * up)
        P.add('tail', rz=22 * math.sin(a * 2) * up)
        mouth(P, 24 * (pulse(t, .22, .27, .34, .40) + pulse(t, .55, .60, .67, .73)))
        P.closed = .83 < t < .91
    elif st == 2:                    # shakes the water off
        crouch = pulse(t, .04, .14, .20, .28)
        shake = pulse(t, .20, .28, .60, .70)
        w = math.sin(2 * math.pi * 6.5 * (t - .2) / .5)
        P.add('root', z=-1.5 * crouch)
        P.add('head', rx=12 * crouch + 6 * shake, ry=13 * w * shake, rz=10 * w * shake)
        P.add('body', ry=6.5 * -w * shake)
        for n, side in (('lf', -1), ('rf', 1)):
            P.add(n, ry=-side * (20 * shake + 10 * math.sin(2 * math.pi * 13 * t) * shake),
                  rz=side * 8 * w * shake)
        P.add('tail', rz=24 * w * shake, rx=8 * shake)
        proud = pulse(t, .70, .78, .90, .97)
        P.add('head', rx=-12 * proud)
        for n, side in (('lf', -1), ('rf', 1)):
            P.add(n, ry=-side * 9 * proud)
        mouth(P, 18 * pulse(t, .72, .78, .84, .90))
        P.closed = .17 < t < .68
    else:                            # the island call
        breath = pulse(t, .04, .18, .22, .32)
        call = pulse(t, .26, .38, .62, .72)
        roar = pulse(t, .32, .40, .58, .66)
        P.add('head', rx=9 * breath - 13 * call, z=-1.5 * breath + 2.0 * call, y=1.5 * breath - 1.0 * call,
              rz=3.0 * osc(t, 11) * roar)
        P.add('body', rx=-1.6 * call)
        mouth(P, 27 * roar)
        lift = pulse(t, .72, .80, .82, .86)
        stamp = pulse(t, .85, .87, .89, .96)
        P.add('lf', rx=-20 * lift, z=6.0 * lift)
        P.add('root', z=-1.4 * stamp)
        P.add('head', rx=7 * stamp)
        P.add('tail', rx=10 * call, rz=10 * osc(t, 4) * call)
        P.closed = .10 < t < .28
    return P


def attack(st, t):
    P = Pose()
    crouch = pulse(t, 0, .22, .30, .40)
    lunge = pulse(t, .30, .42, .52, .72)
    swipe = pulse(t, .34, .44, .48, .60)
    far = {1: 7.0, 2: 9.0, 3: 9.0}[st]
    hop = {1: 4.0, 2: 4.0, 3: 2.0}[st]
    P.add('root', y=2.5 * crouch - far * lunge, z=-1.0 * crouch + hop * pulse(t, .32, .43, .46, .60))
    P.add('body', rx=3 * crouch - 4 * lunge)
    P.add('head', rx=8 * crouch - 7 * lunge, y=1.5 * crouch - 2.0 * lunge)
    P.add('tail', rx=10 * lunge - 6 * crouch, rz=10 * osc(t, 2) * lunge)
    if st == 3:                      # rams with the head and stamps down
        P.add('lf', rx=10 * crouch - 24 * swipe, z=5.0 * swipe)
        P.add('rf', rx=10 * crouch - 12 * lunge)
    else:                            # slaps with both flippers
        for n, side in (('lf', -1), ('rf', 1)):
            P.add(n, ry=-side * (34 * crouch - 6 * swipe), rz=side * (20 * crouch - 34 * swipe))
    P.add('lh', rx=-9 * crouch + 16 * lunge)
    P.add('rh', rx=-9 * crouch + 16 * lunge)
    mouth(P, (30 if st == 3 else 34) * pulse(t, .24, .38, .46, .54))
    return P


def hurt(st, t):
    P = Pose()
    hit = pulse(t, 0, .2, .32, .96)
    P.add('root', y=4.0 * hit, x=.8 * osc(t, 3) * (1 - t))
    P.add('body', rx=-4 * hit)
    P.add('head', rx=8 * hit, y=3.0 * hit, rz=7 * osc(t, 2) * (1 - t))          # pulls the head back to the shell
    P.add('tail', rx=-8 * hit)
    for n, side in (('lf', -1), ('rf', 1)):
        P.add(n, ry=-side * 14 * hit)
    mouth(P, 20 * pulse(t, .05, .2, .4, .7))
    P.closed = .1 < t < .7
    return P


def flee(st, t):
    """Scrambling away: diagonal pairs row fast, the body hops."""
    P = Pose()
    a = 2 * math.pi * t
    for name, side, ph in (('lf', -1, 0.0), ('rf', 1, math.pi)):
        if st == 3:
            P.add(name, rx=-24 * math.sin(a + ph), z=3.5 * max(0.0, math.cos(a + ph)))
        else:
            P.add(name, rz=side * 26 * math.sin(a + ph), ry=-side * 22 * max(0.0, math.cos(a + ph)))
    for name, ph in (('lh', math.pi), ('rh', 0.0)):
        P.add(name, rx=-28 * math.sin(a + ph), z=3.0 * max(0.0, math.cos(a + ph)))
    P.add('root', z=2.5 * max(0.0, math.sin(2 * a)))
    P.add('body', rx=5 * math.sin(a + 1.4), ry=4 * math.sin(a))
    P.add('head', rx=-4 * math.sin(a + 1.4) + 4, y=-1.0)
    P.add('tail', rx=12 + 8 * math.sin(a + 2.4), rz=10 * math.sin(a))
    mouth(P, 14 + 6 * math.sin(a * 2))
    return P


def walk(st, t):
    """A slow turtle gait: diagonal pairs together, the lifted foot leaves the floor."""
    P = Pose()
    a = 2 * math.pi * t
    for name, side, ph in (('lf', -1, 0.0), ('rf', 1, math.pi)):
        if st == 3:
            P.add(name, rx=-15 * math.sin(a + ph), z=2.6 * max(0.0, math.cos(a + ph)))
        elif st == 2:                # upright: the flippers swing like arms
            P.add(name, rx=-14 * math.sin(a + ph))
        else:                        # the hatchling rows itself forward
            P.add(name, rz=side * 18 * math.sin(a + ph), ry=-side * 14 * max(0.0, math.cos(a + ph)))
    for name, ph in (('lh', math.pi), ('rh', 0.0)):
        P.add(name, rx=-17 * math.sin(a + ph), z=2.4 * max(0.0, math.cos(a + ph)))
    P.add('tail', rz=8 * math.sin(a))
    return P


ANIMS = {'calm': calm, 'idle': idle, 'attack': attack, 'hurt': hurt, 'flee': flee, 'walk': walk}


def matrices(P, pivot):
    def mat(name, piv):
        rx, ry, rz, x, y, z = P.get(name, [0] * 6)
        r = (Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
             @ Matrix.Rotation(math.radians(rx), 4, 'X'))
        return Matrix.Translation(piv + Vector((x, y, z))) @ r @ Matrix.Translation(-piv)

    root = mat('root', Vector((0, 0, 0)))
    rear = root @ mat('rear', pivot['rear'])                        # everything but the hind legs
    body = rear @ mat('body', pivot['body'])
    head = body @ mat('head', pivot['head'])
    out = {'body': body, 'head': head, 'jaw': head @ mat('jaw', pivot['jaw']), 'tail': body @ mat('tail', pivot['tail'])}
    for n in LEGS:
        out[n] = (rear if n[1] == 'f' else root) @ mat(n, pivot[n])
    return out


def low(M, name):
    a = np.array(M[name], np.float32)
    return float((VERTS[name] @ a[2, :3] + a[2, 3]).min())


def settle(M, grounded):
    """Planted feet stay on the floor, and nothing ever goes below it."""
    for n in grounded:
        z = low(M, n)
        if z < 1.2:
            M[n] = Matrix.Translation((0, 0, -z)) @ M[n]
    z = min(low(M, n) for n in PARTS)
    if z < -1e-4:
        lift = Matrix.Translation((0, 0, -z))
        for n in PARTS:
            M[n] = lift @ M[n]
    return M


# ─────────────────────────── scene ───────────────────────────
def scene(meshes, scale):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    objs = {}
    for name in PARTS:
        o = bpy.data.objects.new(name, meshes[name])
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
    M = settle(matrices(P, pivot), () if clip == 'flee' else CFG[st]['grounded'])
    turn = Matrix.Rotation(math.radians(TURN[view] if yaw is None else yaw), 4, 'Z')
    centre = Matrix.Translation((0, -pivot['body'].y, 0))          # turn around the middle of the body
    objs['head'].data = meshes['head_closed' if P.closed else 'head']
    for n, o in objs.items():
        o.matrix_world = turn @ centre @ M[n]
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return k.pixels(path)


def save_sheet(path, frames):
    FH, FW = frames[0].shape[:2]
    rows = math.ceil(len(frames) / COLS)
    sheet = np.zeros((rows * FH, COLS * FW, 4), np.float32)
    for i, f in enumerate(frames):
        y, x = divmod(i, COLS)
        sheet[y * FH:(y + 1) * FH, x * FW:(x + 1) * FW] = f
    im = bpy.data.images.new('sheet', COLS * FW, rows * FH, alpha=True)
    im.pixels.foreach_set(sheet[::-1].ravel())
    im.filepath_raw = path
    im.file_format = 'WEBP' if path.endswith('.webp') else 'PNG'
    im.save(quality=92)
    bpy.data.images.remove(im)


def fresh(path):
    """A sheet that a stopped run already finished for the current model."""
    here = os.path.dirname(os.path.abspath(__file__))
    newest = max(os.path.getmtime(os.path.join(here, n)) for n in ('coralturtle.py', 'coralturtle_anim.py'))
    return 'resume' in ARGS and os.path.exists(path) and os.path.getmtime(path) > newest


def bake_map(st, meshes, pivot, out, still):
    """The map's sheets. The model faces -Y; yaw + 90 turns it to +x, -45 is the map camera's azimuth."""
    mid_y = pivot['body'].y
    pts = np.concatenate([VERTS[n] for n in PARTS]) - np.array((0, mid_y, 0), np.float32)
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
        paws = Vector((0, 0, 0))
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
        CUR[0] = SC[st]
        meshes, pivot = build(st)
        VERTS.clear()
        for n, me in meshes.items():
            a = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', a)
            VERTS[n] = a.reshape(-1, 3)
        if 'map' in ARGS or 'mapstill' in ARGS:
            out = f'{OUT}/s{st - 1}'
            os.makedirs(out, exist_ok=True)
            bake_map(st, meshes, pivot, out, 'mapstill' in ARGS)
            continue
        # one camera scale per stage, fitted to the rest pose of all three views (front and back the same size)
        pts = np.concatenate([VERTS[n] for n in PARTS]) - np.array((0, pivot['body'].y, 0), np.float32)
        ext = {}
        for view, turn in TURN.items():
            q = pts @ np.array(Matrix.Rotation(math.radians(turn), 3, 'Z'), np.float32).T
            sx, sy = q[:, 0], q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL)
            ext[view] = (float(sx.min()), float(sx.max()), float(sy.min()), float(sy.max()))
        print('lights', k.SUNS, k.WORLD, flush=True)
        scale = max(max((e[1] - e[0]) / .80, (e[3] - e[2]) / (.78 * FH / FW)) for e in ext.values())
        objs = scene(meshes, scale)
        cam = bpy.context.scene.camera
        fwd = Vector((0, math.cos(EL), -math.sin(EL)))
        up = Vector((0, math.sin(EL), math.cos(EL)))
        out = f'{OUT}/s{st - 1}'
        os.makedirs(out, exist_ok=True)

        def aim(view):                                      # feet on the same line in every view
            e = ext[view]
            cx, cy_ = (e[0] + e[1]) / 2, e[2] + scale * FH / FW * (.5 - .07)
            cam.location = Vector((cx, 0, 0)) + up * cy_ - fwd * 900

        tmp = f'{out}/_frame.png'
        if 'probe' in ARGS:                                       # single idle frames, for tuning
            aim('front')
            save_sheet(f'{out}/probe.png',
                       [frame(objs, meshes, pivot, st, 'front', 'idle', t, tmp) for t in (.24, .32, .5, .6)])
        elif 'strip' in ARGS:                                       # every 4th frame of the new moves
            for clip, step in (('idle', 2), ('attack', 2), ('hurt', 1), ('flee', 1)):
                view = 'side' if clip == 'flee' else 'front'
                aim(view)
                n = CLIPS[clip][0]
                save_sheet(f'{out}/strip_{clip}.png',
                           [frame(objs, meshes, pivot, st, view, clip, i / n, tmp) for i in range(0, n, step)])
        elif 'still' in ARGS:
            shots = []
            for view, clip, t in (('front', 'calm', 0), ('back', 'calm', 0), ('front', 'idle', .45),
                                  ('front', 'attack', .45), ('side', 'flee', .1), ('side', 'flee', .6),
                                  ('front', 'calm', .5), ('front', 'hurt', .25)):
                aim(view)
                shots.append(frame(objs, meshes, pivot, st, view, clip, t, tmp))
            save_sheet(f'{out}/still.png', shots)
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
