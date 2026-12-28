"""Animations of the Kindlet line: splits the voxel model of kindlet.py into rigid parts and bakes sprite sheets.

    blender --background --python tool/blender/kindlet_anim.py -- OUTDIR [stages 1,2,3] [still | strip | probe | map | mapstill] [resume] [only=walk,idle]

`resume` skips every sheet that is already newer than the model and this script.
`only=` bakes just these clips (after a change to one pose: minutes instead of hours).

Writes OUTDIR/s<N>/{front,back}_{calm,idle,attack,hurt}.webp and side_flee.webp (the catch screen: running
away, facing left), frames 560x448, 8 columns. `map` writes the settlement-map sheets instead:
{se,ne,nw,sw}_{walk,calm}.webp, frames 544x435, the map's camera (30 deg, azimuth 45). `still` renders a few test poses to s<N>/still.png instead.
The model faces -Y; rx > 0 tips a part's front DOWN (head nods, a leg's paw swings back, the tail lifts).
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kindlet as k  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(ARGS[0])
FW, FH, COLS = 560, 448, 8
EL = math.radians(28)
TURN = {'front': -40, 'back': -136, 'side': -72}
# hip row, neck (s, v), tail root (s, v), leg columns, front/hind rows, eye box (v0, v1, du0, du1),
# jaw (mouth line v, chin v, hinge s, half width): the lower muzzle swings open
CFG = {1: dict(hip=405, neck=(668, 305), tail=(855, 355), u=(207, 305), s=(664, 822), eye=(198, 252, 26, 80), jaw=(270, 308, 578, 46)),
       2: dict(hip=372, neck=(650, 288), tail=(855, 325), u=(206, 308), s=(666, 832), eye=(201, 238, 20, 64), jaw=(257, 278, 574, 34)),
       3: dict(hip=366, neck=(652, 262), tail=(862, 322), u=(194, 318), s=(656, 830), eye=(186, 210, 16, 54), jaw=(235, 255, 572, 33))}
CLIPS = {'calm': (40, 12), 'idle': (40, 12), 'attack': (26, 16), 'hurt': (10, 14), 'flee': (8, 14), 'walk': (8, 10)}
# the map: heading yaws, frame size, ground point of the paws in the frame, on-screen size (sqrt of the box) per stage
HEADINGS = {'se': 0, 'ne': 90, 'nw': 180, 'sw': 270}
MAP_W, MAP_H, MAP_FEET, MAP_EL = 544, 435, .66, math.radians(30)
MAP_SIZE = {1: 107.0, 2: 146.0, 3: 165.0}
LEGS = ('lf', 'rf', 'lh', 'rh')
PARTS = ('body', 'head', 'jaw', 'tail') + LEGS
ONLY = next((a[5:].split(',') for a in ARGS if a.startswith('only=')), None)
MOUTH, TONGUE = k.hexc('4a120e'), k.hexc('e0706c')
VERTS = {}


# ─────────────────────────── rig ───────────────────────────
def build(st):
    m = k.STAGES[st]()
    k.drop_floating(m)
    cfg, p = CFG[st], m.p
    G = np.where(m.V, m.G, 0)
    G[m.V & (G == 0)] = 1                                   # anything unmarked stays with the body
    legs = (G == 4) & (m.v >= cfg['hip'])
    G[(G == 4) & ~legs] = 1
    filled = np.nonzero(m.V)
    mid = [(a.min() + a.max() + 1) / 2 for a in filled[:2]]
    origin = np.array((m.X[0, 0, 0] - .5, m.Y[0, 0, 0] - .5, 0))

    def local(u, s, v):                                     # blueprint pixels -> mesh coordinates
        q = m.pt(u, s, v) - origin
        return Vector((q[0] - mid[0], q[1] - mid[1], q[2]))

    half = sum(cfg['s']) / 2
    parts, pivot = {}, {}
    for name, gid in (('body', 1), ('head', 2), ('tail', 3)):
        parts[name] = G == gid
    for name, left, front in (('lf', True, True), ('rf', False, True), ('lh', True, False), ('rh', False, False)):
        own = legs & ((m.u < 256) == left) & ((m.s < half) == front)
        band = parts['body'] & (m.v >= cfg['hip'] - 3 * p) & (m.v < cfg['hip'])       # plug hidden inside the body
        band &= ((m.u < 256) == left) & (np.abs(m.u - cfg['u'][0 if left else 1]) < 3.2 * p)
        band &= np.abs(m.s - cfg['s'][0 if front else 1]) < 3.2 * p
        for axis in (0, 1):
            band &= np.roll(band, 1, axis) & np.roll(band, -1, axis)
        parts[name] = own | band
        pivot[name] = local(cfg['u'][0 if left else 1], cfg['s'][0 if front else 1], cfg['hip'] - p)
    pivot['body'] = local(256, half, cfg['hip'])
    pivot['head'] = local(256, *cfg['neck'])
    pivot['tail'] = local(256, *cfg['tail'])

    claws = {n: [] for n in LEGS}
    for cx, cy, colour in m.claw_list:
        x, y = int(cx) - 1, int(cy) + 1
        side = 'l' if m.u[x, 0, 0] < 256 else 'r'
        claws[side + ('f' if m.s[0, y, 0] < half else 'h')].append((cx, cy, colour))

    pivot['rear'] = local(256, cfg['s'][1], cfg['hip'] - p)     # standing up turns around the hind hips

    # the jaw: cut off the head; only voxels hidden while the mouth is shut get mouth colours
    cut, chin, hinge, half_w = cfg['jaw']
    jaw = parts['head'] & (m.v > cut) & (m.v < chin) & (m.s < hinge) & (np.abs(m.u - 256) < half_w + 4)
    rest = parts['head'] & ~jaw
    inner = m.V.copy()
    for axis in range(3):
        inner &= np.roll(m.V, 1, axis) & np.roll(m.V, -1, axis)
    floor_ = jaw & ~np.roll(jaw, -1, 2) & inner                     # the top of the jaw
    wall = rest & (np.roll(jaw, 1, 2) | np.roll(jaw, 1, 1)) & inner    # roof and back of the mouth
    m.C[floor_ | wall] = MOUTH
    m.C[floor_ & (np.abs(m.u - 256) < half_w * .6)] = TONGUE
    parts['head'], parts['jaw'] = rest, jaw
    pivot['jaw'] = local(256, hinge, cut)
    xs, ys, zs = np.nonzero(floor_)
    front, top = ys.min(), zs.max()
    mx = m.V.shape[0] // 2
    if st > 1:                                                      # two small teeth in the front corners
        row = floor_[:, front, :].any(1)
        for x in (np.nonzero(row)[0].min(), np.nonzero(row)[0].max()):
            z = zs[(xs == x) & (ys == front)].max()
            parts['jaw'] = parts['jaw'].copy()
            parts['jaw'][x, front, z + 1] = True
            m.C[x, front, z + 1] = k.WHITE
    lick = np.zeros(m.V.shape, bool)                                # the tongue tip for licking
    zf = zs[ys == front].max()
    lick[mx - 1:mx + 1, front - 3:front + 1, zf] = True
    licked = m.C.copy()
    licked[lick] = TONGUE

    # closed eyes: the dark eye voxels turn into fur with a lid line
    closed = m.C.copy()
    v0, v1, du0, du1 = cfg['eye']
    dark = np.zeros(m.V.shape, bool)
    for c in (k.BLACK, k.WHITE, k.EYE_AMBER, k.BROWN_D):
        dark |= np.abs(m.C - np.array(c, np.float32)).sum(-1) < .02
    du = np.abs(m.u - 256)
    eye = parts['head'] & dark & (m.v >= v0) & (m.v <= v1) & (du >= du0) & (du <= du1) & (m.s < cfg['neck'][0] - 40)
    closed[eye] = k.ORANGE_D
    closed[eye & (np.abs(m.v - (v0 + v1) / 2) <= p * .6)] = k.BLACK

    meshes = {}
    for name, V in parts.items():
        meshes[name] = k.mesh(m, V=V, mid=mid, claws=claws.get(name, []))[0]
    meshes['head_closed'] = k.mesh(m, V=parts['head'], col=closed, mid=mid, claws=[])[0]
    meshes['lick'] = k.mesh(m, V=lick, col=licked, mid=mid, claws=[])[0]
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
    lick = False

    def add(self, name, rx=0, ry=0, rz=0, x=0, y=0, z=0):
        o = self.setdefault(name, [0.0] * 6)
        for i, val in enumerate((rx, ry, rz, x, y, z)):
            o[i] += val


def life(P, t):
    """The always-on soft motion; zero at t = 0 and 1."""
    P.add('head', rx=1.8 * osc(t, 1), ry=1.2 * osc(t, 2), rz=2.6 * osc(t, 1))
    P.add('tail', rx=3.0 * osc(t, 2), rz=8.0 * osc(t, 1))


def calm(st, t):
    P = Pose()
    life(P, t)
    P.closed = .46 < t < .53
    return P


def mouth(P, deg):
    P.add('jaw', rx=deg)


def idle(st, t):
    """One thing a red panda really does, per stage."""
    P = Pose()
    life(P, t)
    if st == 1:                      # stands up on its hind legs to look big, squeaks, wobbles, plops down
        up = pulse(t, .08, .26, .68, .80)
        wob = osc(t, 7) * pulse(t, .26, .36, .62, .70)
        P.add('rear', rx=-62 * up)
        P.add('root', x=1.2 * wob)
        P.add('body', ry=6 * wob)
        P.add('head', rx=42 * up, ry=-9 * wob, z=-3.0 * up)          # pulled in, so the flame stays in the frame
        for n, side in (('lf', 1), ('rf', -1)):
            P.add(n, rx=-62 * up - 9 * side * wob, ry=16 * side * up)
        P.add('tail', rx=52 * up, rz=9 * wob)
        squeak = pulse(t, .32, .37, .42, .46) + pulse(t, .50, .55, .60, .64)
        mouth(P, 30 * squeak)
        land = pulse(t, .79, .82, .85, .92)
        P.add('body', z=-2.0 * land)
        P.add('head', z=-2.5 * land, rx=8 * land)
        P.closed = .81 < t < .92
    elif st == 2:                    # washes its face: licks a paw, wipes over eye and cheek, shakes its head
        lift = pulse(t, .06, .16, .68, .78)
        lick = pulse(t, .16, .20, .36, .40)
        wipe = pulse(t, .40, .45, .62, .68)
        bob = max(0.0, osc(t, 14))
        rub = osc(t, 8) * wipe
        # the paw passes outside the cheek, or it vanishes inside the big head
        P.add('rf', rx=-118 * lift - 16 * wipe - 16 * rub, ry=12 * lift, rz=34 * lift + 6 * rub, z=1.5 * lift)
        P.add('head', rx=16 * lift + 6 * lick * bob - 5 * rub, ry=10 * lift + 8 * rub, rz=14 * lift + 7 * rub)
        mouth(P, 16 * lick)
        P.lick = lick > .5 and bob > .3
        P.closed = .24 < t < .66
        shake = pulse(t, .78, .82, .90, .96)
        P.add('head', rz=17 * osc(t, 11) * shake, ry=9 * osc(t, 11) * shake)
        P.add('tail', rz=18 * osc(t, 3) * lift, rx=6 * lift)
    else:                            # stretches low, rears up, spreads its paws and roars
        low = pulse(t, .04, .16, .24, .34)
        P.add('body', rx=13 * low, z=-1.5 * low)
        P.add('head', rx=-10 * low, z=-4.5 * low, y=-1.0 * low)
        for n in ('lf', 'rf'):
            P.add(n, rx=-38 * low, z=-4.5 * low)
        P.add('tail', rx=22 * low)
        up = pulse(t, .36, .50, .76, .88)
        roar = pulse(t, .48, .54, .70, .76)
        P.add('rear', rx=-50 * up)
        P.add('head', rx=30 * up - 6 * roar, rz=8 * osc(t, 13) * roar)
        for n, side in (('lf', 1), ('rf', -1)):
            P.add(n, rx=-46 * up, ry=30 * side * up)
        P.add('tail', rx=38 * up, rz=16 * osc(t, 4) * up)
        mouth(P, 14 * pulse(t, .12, .18, .24, .30) + 38 * roar)       # a yawn while stretching, then the roar
        land = pulse(t, .86, .89, .91, .97)
        P.add('body', z=-1.8 * land)
        P.add('head', z=-1.5 * land)
        P.closed = .10 < t < .28
    return P


def attack(st, t):
    P = Pose()
    crouch = pulse(t, 0, .22, .30, .40)
    lunge = pulse(t, .30, .42, .52, .72)
    swipe = pulse(t, .34, .44, .48, .60)
    P.add('root', y=3.0 * crouch - 9.0 * lunge, z=-1.0 * crouch + 4.5 * pulse(t, .32, .43, .46, .60))
    P.add('body', rx=5 * crouch - 6 * lunge)
    P.add('head', rx=9 * crouch - 8 * lunge, y=-1.5 * lunge)
    P.add('tail', rx=14 * lunge - 8 * crouch)
    P.add('lf', rx=14 * crouch - 34 * swipe, z=2.5 * swipe)
    P.add('rf', rx=14 * crouch - 22 * lunge)
    P.add('lh', rx=-14 * crouch + 26 * lunge)
    P.add('rh', rx=-14 * crouch + 26 * lunge)
    mouth(P, 36 * pulse(t, .24, .38, .46, .54))                   # wide open in the leap, snaps shut
    return P


def hurt(st, t):
    P = Pose()
    hit = pulse(t, 0, .2, .32, .96)
    P.add('root', y=5.0 * hit, x=.8 * osc(t, 3) * (1 - t))
    P.add('body', rx=-6 * hit)
    P.add('head', rx=-13 * hit, rz=9 * osc(t, 2) * (1 - t))
    P.add('tail', rx=-10 * hit)
    mouth(P, 24 * pulse(t, .05, .2, .4, .7))
    P.closed = .1 < t < .7
    return P


def flee(st, t):
    """Panicked gallop: fore and hind pairs swing against each other, the body hops and pitches."""
    P = Pose()
    a = 2 * math.pi * t
    for name, ph in (('lf', 0.0), ('rf', .55), ('lh', math.pi), ('rh', math.pi + .55)):
        P.add(name, rx=-36 * math.sin(a + ph), z=3.0 * max(0.0, math.cos(a + ph)))
    P.add('root', z=3.5 * max(0.0, math.sin(a + .6)))
    P.add('body', rx=6 * math.sin(a + 1.4))
    P.add('head', rx=-6 * math.sin(a + 1.4) + 5, y=-1.5)
    P.add('tail', rx=18 + 10 * math.sin(a + 2.4), rz=6 * math.sin(a))
    mouth(P, 19 + 7 * math.sin(a * 2))                            # panting
    return P


def walk(st, t):
    """A trot: diagonal pairs swing together, the lifted paws leave the floor, head and tail follow."""
    P = Pose()
    a = 2 * math.pi * t
    for name, ph in (('lf', 0.0), ('rh', 0.0), ('rf', math.pi), ('lh', math.pi)):
        P.add(name, rx=-20 * math.sin(a + ph), z=2.6 * max(0.0, math.cos(a + ph)))
    # no head or body bob: under one screen pixel on the map, it only makes the voxel steps shimmer
    P.add('tail', rz=9 * math.sin(a))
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
    """Planted paws stay on the floor, and nothing ever goes below it."""
    if grounded:
        for n in LEGS:
            z = low(M, n)
            if z < 1.2:
                M[n] = Matrix.Translation((0, 0, -z)) @ M[n]
    z = min(low(M, n) for n in PARTS)
    if z < 0:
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
    for name in PARTS + ('lick',):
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
    M = settle(matrices(P, pivot), clip != 'flee')
    turn = Matrix.Rotation(math.radians(TURN[view] if yaw is None else yaw), 4, 'Z')
    objs['head'].data = meshes['head_closed' if P.closed else 'head']
    for n, o in objs.items():
        o.matrix_world = turn @ M['jaw' if n == 'lick' else n]
    objs['lick'].hide_render = not P.lick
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
    newest = max(os.path.getmtime(os.path.join(here, n)) for n in ('kindlet.py', 'kindlet_anim.py'))
    return 'resume' in ARGS and os.path.exists(path) and os.path.getmtime(path) > newest


def bake_map(st, meshes, pivot, out, still):
    """The map's sheets. The model faces -Y; yaw + 90 turns it to +x, -45 is the map camera's azimuth."""
    pts = np.concatenate([VERTS[n] for n in PARTS])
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
        paws = Matrix.Rotation(math.radians(yaw + 45), 3, 'Z') @ Vector((pivot['body'].x, pivot['body'].y, 0))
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
        if 'map' in ARGS or 'mapstill' in ARGS:
            out = f'{OUT}/s{st - 1}'
            os.makedirs(out, exist_ok=True)
            bake_map(st, meshes, pivot, out, 'mapstill' in ARGS)
            continue
        # one camera scale per stage, fitted to the rest pose of all three views (front and back the same size)
        pts = np.concatenate([VERTS[n] for n in PARTS])
        ext = {}
        for view, turn in TURN.items():
            q = pts @ np.array(Matrix.Rotation(math.radians(turn), 3, 'Z'), np.float32).T
            sx, sy = q[:, 0], q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL)
            ext[view] = (float(sx.min()), float(sx.max()), float(sy.min()), float(sy.max()))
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
