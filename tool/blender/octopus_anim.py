"""Animations of the shadow octopus line: splits the voxel model of octopus.py into rigid parts and bakes sheets.

    blender --background --factory-startup --python tool/blender/octopus_anim.py -- OUTDIR [stages 1,2,3]
            [still | strip | map | mapstill] [resume] [only=walk,idle]

Same frames, clips, cameras and light as kindlet_anim.py: OUTDIR/s<N>/{front,back}_{calm,idle,attack,hurt}.webp
and side_flee.webp; `map` writes {se,ne,nw,sw}_{walk,calm}.webp. `still` renders test poses to s<N>/still.png.
Parts: body, head, trunk, two arms (ua = upper, fa = fore) and eight tentacles with a joint before the tip.
The model faces -Y. Translations are given in blueprint pixels, so all stages read the same numbers.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import octopus as O  # noqa: E402
import kindlet as k  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(ARGS[0])
FW, FH, COLS = 560, 448, 8
EL = math.radians(28)
TURN = {'front': -40, 'back': -136, 'side': -72}
CLIPS = {'calm': (40, 12), 'idle': (40, 12), 'attack': (26, 16), 'hurt': (10, 14), 'flee': (8, 14), 'walk': (8, 10)}
HEADINGS = {'se': 0, 'ne': 90, 'nw': 180, 'sw': 270}
MAP_W, MAP_H, MAP_FEET, MAP_EL = 544, 435, .66, math.radians(30)
MAP_SIZE = {1: 107.0, 2: 146.0, 3: 165.0}
ONLY = next((a[5:].split(',') for a in ARGS if a.startswith('only=')), None)
ARMS = ('ua_l', 'ua_r', 'fa_l', 'fa_r')
TENT = tuple(f't{i}{s}' for i in range(4) for s in 'lr')            # i: 0 = front .. 3 = back
VERTS, PITCH = {}, [6.0]


# ─────────────────────────── rig ───────────────────────────
def parent(name):
    if name.endswith('_tip'):
        return name[:-4]
    if name.startswith('fa_'):
        return 'ua_' + name[3:]
    if name == 'trunk':
        return 'head'
    return None if name == 'body' else 'body'


def build(st):
    m = (O.stage1, O.stage2, O.stage3)[st - 1]()
    k.drop_floating(m)
    p = PITCH[0] = m.p
    col = O.tune(O.relief(m.V, m.C))
    filled = np.nonzero(m.V)
    mid = [(a.min() + a.max() + 1) / 2 for a in filled[:2]]
    origin = np.array((m.X[0, 0, 0] - .5, m.Y[0, 0, 0] - .5, 0))
    inner = m.V.copy()                                              # voxels nobody can see while at rest
    for axis in range(3):
        inner &= np.roll(m.V, 1, axis) & np.roll(m.V, -1, axis)

    def local(u, s, v):                                             # blueprint pixels -> mesh coordinates
        q = m.pt(u, s, v) - origin
        return Vector((q[0] - mid[0], q[1] - mid[1], q[2]))

    own = {n: m.V & (m.L == i) for i, n in enumerate(m.names)}
    own = {n: v for n, v in own.items() if v.any()}
    pivot = {n: local(*at) for n, at in m.pivot.items()}
    pivot['body'] = local(256, m.axis, m.ground - 70)

    # hidden plugs around every joint, carried by the moving part, so no gap ever opens
    parts = {n: v.copy() for n, v in own.items()}
    for name in own:
        up = parent(name)
        if up is None or name not in m.pivot:
            continue
        u, s, v = m.pivot[name]
        near = (m.u - u) ** 2 + (m.s - s) ** 2 + (m.v - v) ** 2 < 34.0 ** 2
        parts[name] |= own[up] & inner & near

    # every fine tile rides on the part of the nearest voxel it may stick to
    tiles, cache = {n: [] for n in parts}, {}
    centre_of = np.stack((m.X, m.Y, m.Z), -1)
    for fam, corners, colour in m.deco:
        fam = tuple(f for f in fam if f in own) or ('body',)
        if fam not in cache:
            pts = np.concatenate([centre_of[own[f]] for f in fam])
            who = np.concatenate([np.full(int(own[f].sum()), i) for i, f in enumerate(fam)])
            cache[fam] = (pts, who)
        pts, who = cache[fam]
        at = corners.mean(0)
        tiles[fam[who[((pts - at) ** 2).sum(1).argmin()]]].append((fam, corners, colour))

    def make(name, colours):
        return O.mesh(m, V=parts[name], col=colours, mid=mid, deco=tiles[name])[0]

    meshes = {n: make(n, col) for n in parts}

    # closed eyes: the eye voxels turn into skin with a lid line; the third eye can flash
    head = parts['head']
    eyes = m.eyes & head
    closed = col.copy()
    if eyes.any():
        skin = np.median(col[head & ~eyes & ~inner], axis=0)
        closed[eyes] = skin
        zs = np.nonzero(eyes)[2]
        line = eyes & (np.abs(m.Z - (int(np.percentile(zs, 40)) + .5)) <= .5 * max(1.0, 6.0 / p))
        closed[line] = k.hexc('0e0a1c')
    flash = col.copy()
    third = m.third & head
    flash[third] = np.clip(col[third] * 1.35 + .12, 0, 1)
    meshes['head_closed'] = make('head', closed)
    meshes['head_flash'] = make('head', flash)
    turn = dict(m.turn)
    print('parts', {n: int(v.sum()) for n, v in parts.items()}, 'eye voxels', int(eyes.sum()), int(third.sum()),
          'tiles', {n: len(t) for n, t in tiles.items() if t}, flush=True)
    return meshes, pivot, turn


# ─────────────────────────── poses ───────────────────────────
def osc(t, f, ph=0.0):
    return math.sin(2 * math.pi * f * t + ph)


def swell(t, f, ph):
    """0 .. 1 and back, starting and ending where t = 0 does."""
    return .5 * (osc(t, f, ph) - math.sin(ph)) * .5 + .5 * max(0.0, osc(t, f, ph) - math.sin(ph)) * .5


def pulse(t, a, b, c, d):
    if t <= a or t >= d:
        return 0.0
    x = (t - a) / (b - a) if t < b else (1.0 if t <= c else (d - t) / (d - c))
    return x * x * (3 - 2 * x)


class Pose(dict):
    closed = False
    flash = False

    def add(self, name, rx=0, ry=0, rz=0, x=0, y=0, z=0):
        o = self.setdefault(name, [0.0] * 6)
        for i, val in enumerate((rx, ry, rz, x, y, z)):
            o[i] += val

    def tent(self, name, yaw=0.0, lift=0.0, curl=0.0):
        """A tentacle: turn around the body, raise from its root, curl the tip further in."""
        o = self.setdefault('tent:' + name, [0.0] * 3)
        for i, val in enumerate((yaw, lift, curl)):
            o[i] += val

    def arm(self, part, side, fwd=0.0, out=0.0, twist=0.0):
        """Raise an arm part forwards / away from the body, mirrored for the two sides."""
        s = 1 if side == 'l' else -1
        self.add(f'{part}_{side}', rx=-fwd, ry=s * out, rz=s * twist)


def life(P, t, st, amount=1.0):
    """The always-on soft motion: the tentacles curl one after the other, head, trunk and arms drift."""
    for i in range(4):
        for side, ph in (('l', 0.0), ('r', 2.4)):
            a = -1.3 * i - ph
            P.tent(f't{i}{side}', yaw=2.6 * amount * (osc(t, 1, a) - math.sin(a)),
                   lift=1.6 * amount * swell(t, 1, a + .7), curl=13.0 * amount * swell(t, 1, a - .6))
    P.add('head', rx=1.3 * osc(t, 1), ry=.9 * osc(t, 2), rz=(1.8 if st < 3 else 1.2) * osc(t, 1))
    P.add('trunk', rx=3.0 * amount * osc(t, 2), rz=4.0 * amount * osc(t, 1))
    for side, ph in (('l', 0.0), ('r', 1.7)):
        if st == 2:
            P.arm('ua', side, fwd=2.0 * (osc(t, 1, ph) - math.sin(ph)), out=2.5 * (osc(t, 1, ph + 1) - math.sin(ph + 1)))
            P.arm('fa', side, fwd=4.0 * (osc(t, 1, ph - 1) - math.sin(ph - 1)), out=5.0 * (osc(t, 1, ph) - math.sin(ph)))
        else:
            P.arm('ua', side, fwd=1.2 * (osc(t, 1, ph) - math.sin(ph)))
            P.arm('fa', side, fwd=3.0 * (osc(t, 1, ph - 1) - math.sin(ph - 1)))


def calm(st, t):
    P = Pose()
    life(P, t, st)
    P.closed = .46 < t < .53
    return P


def idle(st, t):
    P = Pose()
    life(P, t, st, .5)
    if st == 1:                      # hides behind its front tentacles, peeks, pops out with a happy hop
        hide = pulse(t, .06, .20, .50, .57)
        peek = pulse(t, .30, .35, .40, .46)
        for side, s in (('l', 1), ('r', -1)):
            open_ = peek if side == 'l' else 0.0
            P.tent(f't0{side}', yaw=-s * 6 * hide + s * 34 * open_, lift=74 * hide - 24 * open_, curl=26 * hide - 14 * open_)
            P.tent(f't1{side}', yaw=-s * 22 * hide, lift=44 * hide, curl=40 * hide)
        P.add('head', rx=2 * hide - 5 * peek, rz=-7 * peek, z=-6 * hide)
        crouch = pulse(t, .57, .62, .64, .68)
        hop = pulse(t, .66, .72, .76, .84)
        P.add('root', z=62 * hop)
        P.add('head', z=-16 * crouch, rx=-9 * hop)
        for i in range(4):
            for side in 'lr':
                P.tent(f't{i}{side}', lift=16 * hop, curl=36 * hop)
        land = pulse(t, .83, .86, .88, .93)
        P.add('head', z=-18 * land)
        happy = pulse(t, .84, .89, .93, .98)
        P.add('head', ry=9 * osc(t, 8) * happy)
        P.closed = .10 < t < .28 or .72 < t < .80
        P.flash = .68 < t < .80
    elif st == 2:                    # dances like a snake charmer's cobra, then opens the third eye and winks
        dance = pulse(t, .05, .16, .62, .72)
        wave = osc(t, 4.0)
        for side, ph in (('l', 0.0), ('r', math.pi)):
            w = math.sin(2 * math.pi * 4 * t + ph)
            w2 = math.sin(2 * math.pi * 4 * t + ph - 1.2)
            P.arm('ua', side, fwd=18 * dance + 14 * w * dance, out=16 * dance + 14 * w * dance)
            P.arm('fa', side, fwd=22 * w2 * dance, out=24 * w2 * dance)
        P.add('head', rz=9 * wave * dance, ry=8 * wave * dance)
        P.add('body', ry=4 * wave * dance)
        P.add('trunk', rz=10 * wave * dance)
        for i in range(4):
            for side, ph in (('l', 0.0), ('r', math.pi)):
                P.tent(f't{i}{side}', curl=26 * max(0.0, math.sin(2 * math.pi * 4 * t + ph - .8 * i)) * dance)
        wink = pulse(t, .72, .78, .90, .96)
        P.add('head', rx=-9 * wink, rz=10 * wink)
        for side in 'lr':
            P.arm('fa', side, fwd=26 * wink, out=20 * wink)
        P.flash = .74 < t < .80 or .83 < t < .90
        P.closed = .79 < t < .86
    else:                            # gathers itself, rises on its tentacles, spreads the claws and roars
        low = pulse(t, .05, .17, .25, .33)
        rise = pulse(t, .30, .46, .78, .90)
        roar = pulse(t, .48, .54, .72, .78)
        shake = osc(t, 13) * roar
        P.add('head', rx=14 * low - 17 * roar, rz=3 * shake, z=-6 * low)
        P.add('body', rx=5 * low - 5 * rise, z=-6 * low + 15 * rise)
        P.add('trunk', rx=10 * low - 34 * roar, rz=8 * shake)
        for side in 'lr':
            P.arm('ua', side, fwd=14 * low + 24 * rise, out=-4 * low + 30 * rise)
            P.arm('fa', side, fwd=30 * low + 14 * rise + 6 * shake, out=14 * rise, twist=8 * low - 12 * rise)
        for i in range(4):
            for side, s in (('l', 1), ('r', -1)):
                P.tent(f't{i}{side}', yaw=s * 6 * rise * (1.5 - i), lift=(30 if i == 0 else 8) * rise,
                       curl=(34 - 6 * i) * rise + 8 * shake)
        P.closed = .12 < t < .40
        P.flash = .42 < t < .80 and (t < .48 or t > .50)
    return P


def attack(st, t):
    P = Pose()
    life(P, t, st, .3)
    wind = pulse(t, 0, .20, .30, .40)
    hit = pulse(t, .30, .42, .52, .76)
    if st == 1:                      # curls up and butts the foe head first
        P.add('root', y=20 * wind - 90 * hit, z=55 * pulse(t, .30, .42, .46, .62))
        P.add('head', rx=-14 * wind + 24 * hit, z=-14 * wind)
        for i in range(4):
            for side in 'lr':
                P.tent(f't{i}{side}', lift=6 * wind + 18 * hit, curl=40 * wind + 10 * hit)
        P.closed = .40 < t < .62
    elif st == 2:                    # both arm tentacles rear back and lash forward, one after the other
        P.add('root', y=14 * wind - 48 * hit)
        P.add('body', rx=-5 * wind + 8 * hit)
        P.add('head', rx=-6 * wind + 9 * hit)
        for side, d in (('l', 0.0), ('r', .07)):
            back = pulse(t, 0 + d, .20 + d, .28 + d, .38 + d)
            lash = pulse(t, .30 + d, .40 + d, .48 + d, .70 + d)
            P.arm('ua', side, fwd=-26 * back + 62 * lash, out=20 * back - 6 * lash)
            P.arm('fa', side, fwd=-34 * back + 36 * lash, out=16 * back)
        for side in 'lr':
            P.tent(f't0{side}', lift=28 * hit, curl=18 * hit)
        P.flash = .32 < t < .56
    else:                            # raises both claws and tears them down through the foe
        down = pulse(t, .34, .44, .56, .80)
        P.add('root', y=16 * wind - 52 * down)
        P.add('body', rx=-7 * wind + 11 * down, z=8 * wind)
        P.add('head', rx=-8 * wind + 8 * down)
        P.add('trunk', rx=-24 * down)
        for side in 'lr':
            P.arm('ua', side, fwd=56 * wind + 10 * down, out=26 * wind - 6 * down)
            P.arm('fa', side, fwd=36 * wind - 14 * down, out=8 * wind, twist=-10 * wind + 14 * down)
        for i in range(2):
            for side in 'lr':
                P.tent(f't{i}{side}', lift=22 * wind * (1 - i * .5), curl=30 * wind)
        P.flash = .30 < t < .60
    return P


def hurt(st, t):
    P = Pose()
    hit = pulse(t, 0, .2, .32, .96)
    shiver = osc(t, 3) * (1 - t)
    P.add('root', y=34 * hit, x=5 * shiver)
    P.add('head', rx=-13 * hit, rz=8 * shiver)
    P.add('body', rx=-5 * hit)
    P.add('trunk', rx=-20 * hit, rz=14 * shiver)
    for side in 'lr':
        P.arm('ua', side, fwd=22 * hit, out=18 * hit)
        P.arm('fa', side, fwd=18 * hit, out=10 * hit)
    for i in range(4):
        for side in 'lr':
            P.tent(f't{i}{side}', lift=7 * hit, curl=34 * hit)
    P.closed = .08 < t < .75
    return P


def scuttle(P, t, amount):
    """Neighbouring tentacles step against each other: swing forward in the air, push back on the floor."""
    a = 2 * math.pi * t
    for i in range(4):
        for side, s in (('l', 1), ('r', -1)):
            ph = a + math.pi * ((i + (side == 'r')) % 2)
            P.tent(f't{i}{side}', yaw=s * 10 * amount * math.sin(ph), lift=13 * amount * max(0.0, math.cos(ph)),
                   curl=18 * amount * max(0.0, math.cos(ph)))


def flee(st, t):
    P = Pose()
    a = 2 * math.pi * t
    scuttle(P, t, 1.4)
    if st == 1:                      # hasty little hops
        P.add('root', z=30 * max(0.0, math.sin(a)))
    P.add('head', rx=9 + 4 * math.sin(2 * a), ry=4 * math.sin(a))
    P.add('body', rx=5)
    P.add('trunk', rx=14 + 8 * math.sin(2 * a))
    for side, ph in (('l', 0.0), ('r', math.pi)):
        P.arm('ua', side, fwd=-20 + 14 * math.sin(a + ph), out=12)
        P.arm('fa', side, fwd=16 * math.sin(a + ph - .8), out=8)
    P.closed = False
    return P


def walk(st, t):
    """A tentacle crawl; no head or body bob, on the map it only makes the voxel steps shimmer."""
    P = Pose()
    a = 2 * math.pi * t
    scuttle(P, t, 1.0)
    for side, ph in (('l', 0.0), ('r', math.pi)):
        P.arm('ua', side, fwd=6 * math.sin(a + ph))
        P.arm('fa', side, fwd=6 * math.sin(a + ph - 1))
    P.add('trunk', rz=6 * math.sin(a))
    return P


ANIMS = {'calm': calm, 'idle': idle, 'attack': attack, 'hurt': hurt, 'flee': flee, 'walk': walk}


def matrices(P, pivot, turn, names):
    def mat(name, piv):
        rx, ry, rz, x, y, z = P.get(name, [0] * 6)
        r = (Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
             @ Matrix.Rotation(math.radians(rx), 4, 'X'))
        return Matrix.Translation(piv + Vector((x, y, z)) / PITCH[0]) @ r @ Matrix.Translation(-piv)

    def about(piv, angle, axis):
        return Matrix.Translation(piv) @ Matrix.Rotation(math.radians(angle), 4, axis) @ Matrix.Translation(-piv)

    root = mat('root', Vector((0, 0, 0)))
    body = root @ mat('body', pivot['body'])
    out = {'body': body}
    out['head'] = body @ mat('head', pivot['head'])
    if 'trunk' in names:
        out['trunk'] = out['head'] @ mat('trunk', pivot['trunk'])
    for side in 'lr':
        if f'ua_{side}' in names:
            out[f'ua_{side}'] = body @ mat(f'ua_{side}', pivot[f'ua_{side}'])
            out[f'fa_{side}'] = out[f'ua_{side}'] @ mat(f'fa_{side}', pivot[f'fa_{side}'])
    for n in TENT:
        if n not in names:
            continue
        yaw, lift, curl = P.get('tent:' + n, [0.0] * 3)
        radial = Vector((*turn[n], 0))
        tangent = radial.cross(Vector((0, 0, 1)))
        out[n] = root @ about(pivot[n], yaw, 'Z') @ about(pivot[n], max(lift, 0), tangent)
        out[n + '_tip'] = out[n] @ about(pivot[n + '_tip'], max(curl, 0), tangent)
    return out


def settle(M):
    """Nothing ever goes below the floor."""
    low = 0.0
    for n, v in VERTS.items():
        a = np.array(M[n], np.float32)
        low = min(low, float((v @ a[2, :3] + a[2, 3]).min()))
    if low < 0:
        up = Matrix.Translation((0, 0, -low))
        for n in M:
            M[n] = up @ M[n]
    return M


# ─────────────────────────── scene ───────────────────────────
def scene(meshes, scale):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    objs = {}
    for name in VERTS:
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
    me.from_pydata([(-600, -600, -.02), (600, -600, -.02), (600, 600, -.02), (-600, 600, -.02)], [], [(0, 1, 2, 3)])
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


def frame(objs, meshes, pivot, turn, st, view, clip, t, path, yaw=None):
    P = ANIMS[clip](st, t)
    M = settle(matrices(P, pivot, turn, VERTS))
    spin = Matrix.Rotation(math.radians(TURN[view] if yaw is None else yaw), 4, 'Z')
    objs['head'].data = meshes['head_closed' if P.closed else 'head_flash' if P.flash else 'head']
    for n, o in objs.items():
        o.matrix_world = spin @ M[n]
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
    newest = max(os.path.getmtime(os.path.join(here, n)) for n in ('octopus.py', 'octopus_anim.py'))
    return 'resume' in ARGS and os.path.exists(path) and os.path.getmtime(path) > newest


def bake_map(st, meshes, pivot, turn, out, still):
    pts = np.concatenate(list(VERTS.values()))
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
            frames = [frame(objs, meshes, pivot, turn, st, 'front', clip, i / n, tmp, yaw=yaw + 45) for i in todo]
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
        meshes, pivot, turn = build(st)
        VERTS.clear()
        for n, me in meshes.items():
            if n in ('head_closed', 'head_flash'):
                continue
            a = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', a)
            VERTS[n] = a.reshape(-1, 3)
        out = f'{OUT}/s{st - 1}'
        os.makedirs(out, exist_ok=True)
        if 'map' in ARGS or 'mapstill' in ARGS:
            bake_map(st, meshes, pivot, turn, out, 'mapstill' in ARGS)
            continue
        # one camera scale per stage, fitted to the rest pose of all three views; room above for hops and arms
        pts = np.concatenate(list(VERTS.values()))
        ext = {}
        for view, angle in TURN.items():
            q = pts @ np.array(Matrix.Rotation(math.radians(angle), 3, 'Z'), np.float32).T
            sx, sy = q[:, 0], q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL)
            ext[view] = (float(sx.min()), float(sx.max()), float(sy.min()), float(sy.max()))
        scale = max(max((e[1] - e[0]) / .80, (e[3] - e[2]) / (.78 * FH / FW)) for e in ext.values())
        objs = scene(meshes, scale)
        cam = bpy.context.scene.camera
        fwd = Vector((0, math.cos(EL), -math.sin(EL)))
        up = Vector((0, math.sin(EL), math.cos(EL)))

        def aim(view):                                      # feet on the same line in every view
            e = ext[view]
            cx, cy_ = (e[0] + e[1]) / 2, e[2] + scale * FH / FW * (.5 - .07)
            cam.location = Vector((cx, 0, 0)) + up * cy_ - fwd * 900

        def shot(view, clip, t):
            return frame(objs, meshes, pivot, turn, st, view, clip, t, tmp)

        tmp = f'{out}/_frame.png'
        if 'probe' in ARGS:                                        # a few idle frames, for tuning
            aim('front')
            save_sheet(f'{out}/probe.png', [shot('front', 'idle', t) for t in (.2, .28, .38)])
        elif 'still' in ARGS:
            shots = []
            for view, clip, t in (('front', 'calm', 0), ('back', 'calm', 0),
                                  ('front', 'idle', {1: .24, 2: .22, 3: .22}[st]),
                                  ('front', 'idle', {1: .38, 2: .40, 3: .60}[st]),
                                  ('front', 'idle', {1: .74, 2: .76, 3: .68}[st]),
                                  ('front', 'attack', .24), ('front', 'attack', .46), ('front', 'hurt', .25),
                                  ('side', 'flee', .1), ('side', 'flee', .6), ('front', 'walk', .25),
                                  ('front', 'calm', .5)):
                aim(view)
                shots.append(shot(view, clip, t))
            save_sheet(f'{out}/still.png', shots)
        elif 'strip' in ARGS:
            for clip, step in (('idle', 2), ('attack', 2)):
                aim('front')
                n = CLIPS[clip][0]
                save_sheet(f'{out}/strip_{clip}.png', [shot('front', clip, i / n) for i in range(0, n, step)])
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
                    frames = [shot(view, clip, i / n) for i in range(n)]
                    save_sheet(f'{out}/{view}_{clip}.webp', frames)
                    print(f'BAKED s{st - 1} {view}_{clip} ({n} frames)', flush=True)
        if os.path.exists(tmp):
            os.remove(tmp)


main()
