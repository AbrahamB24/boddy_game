"""Animations of the fire bull line: splits the voxel model of bull.py into rigid parts and bakes sprite sheets.

    blender --background --factory-startup --python tool/blender/bull_anim.py -- OUTDIR [stages 1,2,3]
        [still | strip | probe | map | mapstill | check | aura] [resume] [only=walk,idle]

`resume` skips every sheet that is already newer than the model and this script.
Writes OUTDIR/s<N>/{front,back}_{calm,idle,attack,hurt}.webp and side_flee.webp (frames 560x448, 8 columns);
`map` writes {se,ne,nw,sw}_{walk,calm}.webp (544x435, map camera 30 deg). Test modes: `probe` (6 idle/attack
frames), `strip` (every 2nd frame of the moves), `still` (test poses), `check` (poses only: ground + frame edge).
The model faces -Y; rx > 0 tips a part's front DOWN (head nods, a leg's hoof swings back, the tail lifts).
`aura` writes OUTDIR/s<N>/aura.json (anchor 'crater' per frame and clip, no rendering) for the live volcano smoke.
Light: kindlet.py only.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kindlet as k  # noqa: E402
import bull as b  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(ARGS[0])
FW, FH, COLS = 560, 448, 8
EL = math.radians(28)
TURN = {'front': -40, 'back': -136, 'side': -72}
# hip = legs below this height move; neck = joint the head (with its neck) turns around (y, z); tail = tail root;
# fl/hl = front and hind leg columns (|x|, y); size = translation factor; eyes = (z0, z1, |x|0, |x|1, lid colour)
CFG = {1: dict(hip=7, neck=(14, 19), tail=(36, 13), fl=(6.5, 15), hl=(6.5, 32), size=1.0,
               eyes=(26, 31, 3.4, 9.6, b.BODY), jaw=(23, 20, 6, 5)),
       2: dict(hip=22, neck=(27, 39), tail=(58, 37), fl=(9.5, 25), hl=(9.5, 55), size=1.45,
               eyes=(49, 51, 2.9, 8.6, b.BODY), jaw=(42, 40, 8, 6)),
       3: dict(hip=23, neck=(30, 39), tail=(69, 40), fl=(11.5, 29), hl=(11.5, 63), size=1.6,
               eyes=(46, 48, 3.4, 9.0, b.DARK), jaw=(35, 30, 11, 5))}
CLIPS = {'calm': (40, 12), 'idle': (40, 12), 'attack': (26, 16), 'hurt': (10, 14), 'flee': (8, 14), 'walk': (8, 10)}
HEADINGS = {'se': 0, 'ne': 90, 'nw': 180, 'sw': 270}
MAP_W, MAP_H, MAP_FEET, MAP_EL = 544, 435, .66, math.radians(30)
MAP_SIZE = {1: 107.0, 2: 146.0, 3: 165.0}
# volcano crater (y, rim z) in model cells, as in bull.py crater(); the live smoke is born just above the rim
CRATER = {1: (28.5, 27), 2: (38.5, 56), 3: (41.5, 65)}
UNIT = 50.0                                                           # one aura 'model unit' = 50 voxels
LEGS = ('lf', 'rf', 'lh', 'rh')
PARTS = ('body', 'head', 'jaw', 'tail') + LEGS
ONLY = next((a[5:].split(',') for a in ARGS if a.startswith('only=')), None)
VERTS = {}


# ─────────────────────────── rig ───────────────────────────
def erode(mask):
    out = mask.copy()
    for axis in range(3):
        out &= np.roll(mask, 1, axis) & np.roll(mask, -1, axis)
    return out


def build(st):
    m = b.STAGES[st]()
    b.drop_floating(m)
    cfg = CFG[st]
    group = {n: m.G == b.GROUPS.index(n) + 1 for n in b.GROUPS}
    neck, torso = m.info.get('neck', np.zeros(m.V.shape, bool)) & m.V, m.info['torso']
    Z = m.Z - .5
    # where the neck runs into the torso the surface stays on the body (no slit across the chest when the head lifts);
    # its hidden core moves with the head and fills the gap
    parts = {'body': group['body'] & ~(neck & ~torso), 'head': group['head'] | (neck & group['body'] & ~torso)
             | (erode(neck & torso) & group['body']), 'tail': group['tail'].copy()}
    for name in LEGS:
        own = group[name] & (Z <= cfg['hip'])
        parts['body'] |= group[name] & (Z > cfg['hip'])
        side, front = name[0] == 'l', name[1] == 'f'
        cx, cy = cfg['fl' if front else 'hl']
        cx = -cx if side else cx
        plug = erode(m.V) & parts['body'] & (np.abs(m.X - cx) < 3.0 * cfg['size']) & (np.abs(m.Y - cy) < 3.0 * cfg['size'])
        plug &= (Z > cfg['hip']) & (Z <= cfg['hip'] + 4 * cfg['size'])
        parts[name] = own | plug

    filled = np.nonzero(m.V)
    mid = [(a.min() + a.max() + 1) / 2 for a in filled[:2]]

    def local(x, y, z):                                                # model cells -> mesh coordinates
        return Vector((x - m.x0 - mid[0], y - m.y0 - mid[1], z))

    pivot = {'head': local(0, *cfg['neck']), 'tail': local(0, *cfg['tail']),
             'body': local(0, (cfg['fl'][1] + cfg['hl'][1]) / 2, cfg['hip']),
             'rear': local(0, cfg['hl'][1], cfg['hip']), 'kick': local(0, cfg['fl'][1], cfg['hip']),
             'spin': local(0, (cfg['fl'][1] + cfg['hl'][1]) / 2, 0),
             'crater': local(0, CRATER[st][0], CRATER[st][1] + 2.5)}
    for name in LEGS:
        cx, cy = cfg['fl' if name[1] == 'f' else 'hl']
        pivot[name] = local(-cx if name[0] == 'l' else cx, cy, cfg['hip'] + 1.5 * cfg['size'])

    # the jaw: stage 3 has its own (open mouth as on the sheet), the others are cut off the head
    line, chin, hinge, half = cfg['jaw']
    if st == 3:
        jaw = group['jaw']
    else:
        jaw = parts['head'] & (Z >= chin) & (Z < line) & (m.Y < hinge) & (np.abs(m.X) < half)
        rest = parts['head'] & ~jaw
        inner = erode(m.V)
        floor_ = jaw & ~np.roll(jaw, -1, 2) & inner
        wall = rest & (np.roll(jaw, 1, 2) | np.roll(jaw, 1, 1)) & inner
        m.C[floor_ | wall] = b.MOUTH
        m.C[floor_ & (np.abs(m.X) < half * .55)] = b.TONGUE
        parts['head'] = rest
        if st == 2:                                                    # two small teeth in the front corners
            xs, ys, zs = np.nonzero(floor_)
            front = ys.min()
            row = xs[ys == front]
            jaw = jaw.copy()
            for x in (row.min(), row.max()):
                z = zs[(xs == x) & (ys == front)].max()
                jaw[x, front, z + 1] = True
                m.C[x, front, z + 1] = b.WHITE
    parts['jaw'] = jaw
    pivot['jaw'] = local(0, hinge, line)

    # closed eyes: the eye voxels on the face turn into fur with a lid line
    z0, z1, x0, x1, lid = cfg['eyes']
    closed = m.C.copy()
    eyes = np.zeros(m.V.shape, bool)
    for c in (b.BLACK, b.WHITE, b.AMBER, b.YELLOW, b.RED, b.ORANGE, b.GOLD):
        eyes |= np.abs(m.C - np.array(c, np.float32)).sum(-1) < .02
    face = m.V & (np.cumsum(m.V, 1) <= 2)
    eyes &= face & parts['head'] & (Z >= z0) & (Z <= z1) & (np.abs(m.X) > x0) & (np.abs(m.X) < x1)
    closed[eyes] = lid
    closed[eyes & (Z == (z0 + z1) // 2)] = b.BLACK

    meshes = {n: k.mesh(m, V=V, mid=mid, claws=[])[0] for n, V in parts.items()}
    meshes['head_closed'] = k.mesh(m, V=parts['head'], col=closed, mid=mid, claws=[])[0]
    print('parts', {n: int(v.sum()) for n, v in parts.items()}, 'eye voxels', int(eyes.sum()), flush=True)
    return meshes, pivot


# ─────────────────────────── poses ───────────────────────────
def osc(t, f):
    return math.sin(2 * math.pi * f * t)


def pulse(t, a, b_, c, d):
    if t <= a or t >= d:
        return 0.0
    x = (t - a) / (b_ - a) if t < b_ else (1.0 if t <= c else (d - t) / (d - c))
    return x * x * (3 - 2 * x)


class Pose(dict):
    closed = False

    def __init__(self, st):
        super().__init__()
        self.s = CFG[st]['size']

    def add(self, name, rx=0, ry=0, rz=0, x=0, y=0, z=0):
        o = self.setdefault(name, [0.0] * 6)
        for i, val in enumerate((rx, ry, rz, x * self.s, y * self.s, z * self.s)):
            o[i] += val


def mouth(P, deg):
    P.add('jaw', rx=deg)


def life(P, st, t):
    """The always-on soft motion; zero at t = 0 and 1."""
    a = (1.0, .8, .6)[st - 1]
    P.add('head', rx=1.6 * a * osc(t, 1), ry=1.0 * a * osc(t, 2), rz=2.4 * a * osc(t, 1))
    P.add('tail', rz=9.0 * osc(t, 1), rx=2.5 * osc(t, 2))


def calm(st, t):
    P = Pose(st)
    life(P, st, t)
    P.closed = .46 < t < .53
    return P


def idle(st, t):
    """One thing cattle really do, per stage (1 tail chase + plop, 2 horn show, 3 rear-up roar + stamp + tail whip)."""
    P = Pose(st)
    life(P, st, t)
    if st == 1:                                   # chases its own tail: two turns, dizzy, plops on its bottom
        ease = lambda x: x * x * (3 - 2 * x)
        x = min(1.0, max(0.0, (t - .10) / .40))
        spin = pulse(t, .06, .10, .50, .54)
        P.add('spin', rz=720 * ease(x))
        P.add('head', rz=34 * pulse(t, .02, .08, .52, .60), rx=6 * spin)
        P.add('tail', rz=26 * osc(t, 8) * spin, rx=14 * spin)
        P.add('body', rz=-8 * spin)
        for n, ph in (('lf', 0.0), ('rh', 0.0), ('rf', math.pi), ('lh', math.pi)):
            P.add(n, rx=-16 * math.sin(2 * math.pi * 6 * t + ph) * spin, z=1.6 * max(0.0, math.cos(2 * math.pi * 6 * t + ph)) * spin)
        mouth(P, 16 * (.5 + .5 * osc(t, 6)) * spin)
        dizzy = pulse(t, .52, .58, .66, .74)           # wobbles, eyes shut, legs give way a little
        P.add('head', rz=22 * osc(t, 3) * dizzy, rx=8 * dizzy + 6 * osc(t, 4) * dizzy)
        P.add('body', rz=5 * osc(t, 3) * dizzy, rx=3 * osc(t, 4) * dizzy)
        P.add('root', x=1.1 * osc(t, 3) * dizzy)
        P.add('tail', rz=12 * osc(t, 3) * dizzy)
        plop = pulse(t, .66, .74, .84, .93)            # sits down hard, front end up
        P.add('rear', rx=-20 * plop, z=-1.0 * plop)
        P.add('head', rx=-8 * plop)
        bounce = pulse(t, .72, .75, .76, .80)
        P.add('rear', rx=-5 * bounce)
        mouth(P, 22 * pulse(t, .72, .75, .77, .82))
        P.add('tail', rz=14 * osc(t, 5) * plop)
        P.closed = .54 < t < .70 or .72 < t < .78
    elif st == 2:                                 # horn show: shakes its head, jabs the ground, rips the horns up, snorts
        shake = pulse(t, .03, .08, .22, .28)
        P.add('head', rz=24 * osc(t, 5) * shake, ry=9 * osc(t, 5) * shake, rx=-4 * shake)
        P.add('body', rz=3 * osc(t, 5) * shake)
        P.add('tail', rz=18 * osc(t, 5) * shake)
        down = pulse(t, .26, .33, .37, .41)            # horns towards the floor
        rip = pulse(t, .39, .44, .48, .58)             # and up in one pull
        P.add('head', rx=34 * down - 44 * rip, z=-1.5 * down, y=-1.0 * down)
        P.add('body', rx=5 * down - 4 * rip)
        P.add('root', z=-.8 * down)
        for n in ('lf', 'rf'):
            P.add(n, rx=10 * down - 18 * rip, z=1.6 * rip)
        P.add('tail', rx=18 * rip)
        for a in (.60, .68, .76):                      # three snorts: head pushes forward, mouth pops open
            snort = pulse(t, a, a + .02, a + .04, a + .07)
            P.add('head', rx=11 * snort, y=-1.3 * snort, rz=3 * osc(t, 12) * snort)
            P.add('body', rx=-2 * snort)
            mouth(P, 12 * snort)
        shake2 = pulse(t, .84, .88, .93, .98)
        P.add('head', rz=12 * osc(t, 4) * shake2, rx=-6 * shake2)
        P.closed = .24 < t < .30 or .59 < t < .83
    else:                                         # rears up, roars with the chest out, stamps down, whips the tail
        ready = pulse(t, .02, .12, .14, .20)
        P.add('body', z=-1.5 * ready)
        P.add('head', rx=14 * ready)
        up = pulse(t, .14, .30, .48, .60)
        P.add('rear', rx=-24 * up)
        P.add('head', rx=14 * up)
        for n, ph in (('lf', 0.0), ('rf', .5)):
            P.add(n, rx=-26 * up + 10 * osc(t + ph / 5, 5) * up)
        roar = pulse(t, .28, .33, .45, .52)            # head far back, mouth wide, the whole frame shudders
        P.add('head', rz=5 * osc(t, 11) * roar, rx=-26 * roar)
        P.add('body', rx=-3 * roar, ry=1.0 * osc(t, 9) * roar)
        mouth(P, 22 * roar)
        P.add('tail', rx=22 * up, rz=24 * osc(t, 4) * roar)
        stamp = pulse(t, .58, .62, .66, .76)
        P.add('body', z=-2.2 * stamp, ry=1.5 * osc(t, 13) * stamp)
        P.add('head', rx=24 * stamp, z=-2.0 * stamp)
        toss = pulse(t, .72, .79, .83, .92)
        P.add('head', rx=-18 * toss, ry=10 * osc(t, 4) * toss)
        mouth(P, 15 * toss)
        whip = pulse(t, .72, .78, .90, .98)
        P.add('tail', rz=40 * osc(t, 4) * whip, rx=12 * whip)
        P.add('body', rz=3 * osc(t, 4) * whip)
        P.closed = .06 < t < .16
    return P


def attack(st, t):
    """The bull's charge: head down, lunge, horns ripped upwards."""
    P = Pose(st)
    a = (1.0, .9, .8)[st - 1]
    load = pulse(t, 0, .22, .32, .42)
    lunge = pulse(t, .32, .46, .58, .82)
    gore = pulse(t, .44, .52, .60, .76)
    P.add('root', y=2.5 * load - 9.0 * lunge * a, z=2.0 * pulse(t, .34, .42, .44, .52))
    P.add('body', rx=4 * load - 3 * lunge)
    P.add('head', rx=24 * load * a + 20 * lunge * a - 42 * gore * a, z=-1.5 * load, y=-1.0 * gore)
    P.add('tail', rx=26 * lunge - 8 * load, rz=10 * osc(t, 3) * load)
    for n in ('lf', 'rf'):
        P.add(n, rx=12 * load - 28 * pulse(t, .32, .40, .44, .54))
    for n in ('lh', 'rh'):
        P.add(n, rx=-10 * load + 26 * lunge)
    P.add('rf', rx=-18 * pulse(t, .06, .12, .14, .20) + 20 * pulse(t, .16, .20, .22, .28))   # one scrape
    mouth(P, (12 if st == 3 else 30) * pulse(t, .46, .53, .62, .72))
    return P


def hurt(st, t):
    P = Pose(st)
    hit = pulse(t, 0, .2, .32, .96)
    P.add('root', y=4.5 * hit, x=.7 * osc(t, 3) * (1 - t))
    P.add('body', rx=-5 * hit)
    P.add('head', rx=-15 * hit, rz=10 * osc(t, 2) * (1 - t))
    P.add('tail', rx=-10 * hit, rz=14 * osc(t, 2) * (1 - t))
    mouth(P, (10 if st == 3 else 24) * pulse(t, .05, .2, .4, .7))
    P.closed = .1 < t < .7
    return P


def flee(st, t):
    """Heavy gallop: fore and hind pairs swing against each other, the body hops."""
    P = Pose(st)
    a = 2 * math.pi * t
    for name, ph in (('lf', 0.0), ('rf', .55), ('lh', math.pi), ('rh', math.pi + .55)):
        P.add(name, rx=-30 * math.sin(a + ph), z=2.6 * max(0.0, math.cos(a + ph)))
    P.add('root', z=3.0 * max(0.0, math.sin(a + .6)))
    P.add('body', rx=4 * math.sin(a + 1.4))
    P.add('head', rx=-5 * math.sin(a + 1.4) + 6)
    P.add('tail', rx=20 + 10 * math.sin(a + 2.4), rz=8 * math.sin(a))
    mouth(P, (6 if st == 3 else 14) + 6 * math.sin(a * 2))
    return P


def walk(st, t):
    """A trot: diagonal pairs swing together, the lifted hooves leave the floor."""
    P = Pose(st)
    a = 2 * math.pi * t
    swing = (20, 18, 16)[st - 1]
    for name, ph in (('lf', 0.0), ('rh', 0.0), ('rf', math.pi), ('lh', math.pi)):
        P.add(name, rx=-swing * math.sin(a + ph), z=2.4 * max(0.0, math.cos(a + ph)))
    # no head or body bob: under one screen pixel on the map, it only makes the voxel steps shimmer
    P.add('tail', rz=10 * math.sin(a))
    return P


ANIMS = {'calm': calm, 'idle': idle, 'attack': attack, 'hurt': hurt, 'flee': flee, 'walk': walk}


def matrices(P, pivot):
    def mat(name, piv):
        rx, ry, rz, x, y, z = P.get(name, [0] * 6)
        r = (Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
             @ Matrix.Rotation(math.radians(rx), 4, 'X'))
        return Matrix.Translation(piv + Vector((x, y, z))) @ r @ Matrix.Translation(-piv)

    root = mat('root', Vector((0, 0, 0))) @ mat('spin', pivot['spin'])     # spin = turning on the spot
    rear = root @ mat('rear', pivot['rear'])                  # everything but the hind legs (standing up)
    kick = root @ mat('kick', pivot['kick'])                  # everything but the front legs (bucking)
    standing = 'rear' in P
    base = rear if standing else kick
    body = base @ mat('body', pivot['body'])
    head = body @ mat('head', pivot['head'])
    out = {'body': body, 'head': head, 'jaw': head @ mat('jaw', pivot['jaw']), 'tail': body @ mat('tail', pivot['tail'])}
    for n in LEGS:
        parent = (rear if n[1] == 'f' else root) if standing else (kick if n[1] == 'h' else root)
        out[n] = parent @ mat(n, pivot[n])
    return out


def low(M, name):
    a = np.array(M[name], np.float32)
    return float((VERTS[name] @ a[2, :3] + a[2, 3]).min())


def settle(M, grounded):
    """Planted hooves stay on the floor, and nothing ever goes below it."""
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


def pose(st, pivot, clip, t):
    P = ANIMS[clip](st, t)
    return P, settle(matrices(P, pivot), clip != 'flee')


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
    b.gpu()
    sc.render.film_transparent = True
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = FW, FH
    return objs


def frame(objs, meshes, pivot, st, view, clip, t, path, yaw=None):
    P, M = pose(st, pivot, clip, t)
    turn = Matrix.Rotation(math.radians(TURN[view] if yaw is None else yaw), 4, 'Z')
    objs['head'].data = meshes['head_closed' if P.closed else 'head']
    for n, o in objs.items():
        o.matrix_world = turn @ M[n]
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return k.pixels(path)


def save_sheet(path, frames):
    fh, fw = frames[0].shape[:2]
    cols = min(COLS, len(frames))
    cols = COLS if path.endswith('.webp') else cols
    rows = math.ceil(len(frames) / cols)
    sheet = np.zeros((rows * fh, cols * fw, 4), np.float32)
    for i, f in enumerate(frames):
        y, x = divmod(i, cols)
        sheet[y * fh:(y + 1) * fh, x * fw:(x + 1) * fw] = f
    im = bpy.data.images.new('sheet', cols * fw, rows * fh, alpha=True)
    im.pixels.foreach_set(sheet[::-1].ravel())
    im.filepath_raw = path
    im.file_format = 'WEBP' if path.endswith('.webp') else 'PNG'
    im.save(quality=92)
    bpy.data.images.remove(im)


def fresh(path):
    """A sheet that a stopped run already finished for the current model."""
    here = os.path.dirname(os.path.abspath(__file__))
    newest = max(os.path.getmtime(os.path.join(here, n)) for n in ('bull.py', 'bull_anim.py'))
    return 'resume' in ARGS and os.path.exists(path) and os.path.getmtime(path) > newest


# ─────────────────────────── framing ───────────────────────────
def screen(st, pivot, view, clip, t, points):
    """Screen coordinates of the posed hull points (same maths as the camera)."""
    _, M = pose(st, pivot, clip, t)
    turn = Matrix.Rotation(math.radians(TURN[view]), 4, 'Z')
    xs, ys, lows = [], [], []
    for n in PARTS:
        a = np.array(turn @ M[n], np.float32)
        q = points[n] @ a[:3, :3].T + a[:3, 3]
        xs.append(q[:, 0])
        ys.append(q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL))
        lows.append(q[:, 2])
    x, y = np.concatenate(xs), np.concatenate(ys)
    return float(x.min()), float(x.max()), float(y.min()), float(y.max()), float(np.concatenate(lows).min())


def fit(st, pivot):
    """One camera scale per stage so that no frame of any clip is cut off; per view the horizontal centre of the
    resting figure and its floor line. front and back share the scale."""
    rest, every = {}, {}
    for view in TURN:
        rest[view] = screen(st, pivot, view, 'calm', 0, VERTS)
        boxes = [screen(st, pivot, view, c, i / CLIPS[c][0], VERTS)
                 for c in (('flee',) if view == 'side' else ('calm', 'idle', 'attack', 'hurt'))
                 for i in range(CLIPS[c][0])]
        every[view] = (min(q[0] for q in boxes), max(q[1] for q in boxes), min(q[2] for q in boxes),
                       max(q[3] for q in boxes), min(q[4] for q in boxes))
    if 'check' in ARGS:
        for view in ('front', 'back'):
            r = rest[view]
            print(f'DIAG {view} rest w {r[1] - r[0]:.1f} h {r[3] - r[2]:.1f} low {r[2]:.1f}')
            for c in ('calm', 'idle', 'attack', 'hurt'):
                q = [screen(st, pivot, view, c, i / CLIPS[c][0], VERTS) for i in range(CLIPS[c][0])]
                print(f'DIAG {view} {c}: left {min(a[0] for a in q) - r[0]:.1f} right {max(a[1] for a in q) - r[1]:.1f} '
                      f'down {min(a[2] for a in q) - r[2]:.1f} up {max(a[3] for a in q) - r[3]:.1f}')
    scale = 0
    for view in TURN:
        r, e = rest[view], every[view]
        scale = max(scale, (r[1] - r[0]) / .80, (r[3] - r[2]) / (.78 * FH / FW),
                    (e[1] - e[0]) / .96, (e[3] - e[2]) / (.95 * FH / FW))
    h = scale * FH / FW
    # front and back share one floor line: 7 % above the lower edge, more only if a move reaches further down
    margin = max([.07] + [(rest[v][2] - every[v][2]) / h + .012 for v in ('front', 'back')])
    aim = {}
    for view in TURN:
        r, e = rest[view], every[view]
        cx = (r[0] + r[1]) / 2
        cx = min(max(cx, e[1] - .48 * scale), e[0] + .48 * scale)       # slide only as far as a move needs
        low_ = margin if view != 'side' else max(.07, (r[2] - e[2]) / h + .012)
        cy = r[2] + h * (.5 - low_)
        aim[view] = (cx, cy)
        print(f'FIT s{st - 1} {view}: lowest point {e[4]:.3f}, width use {(e[1] - e[0]) / scale:.2f}, '
              f'height use {(e[3] - e[2]) / h:.2f}', flush=True)
    return scale, aim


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
    tmp = f'{out}/_mapframe.png'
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


# ─────────────────────────── live element anchors ───────────────────────────
def aura_points(st, pivot, clip, t, turn, to_px):
    """Crater anchor (x, y, up x, up y) in cell pixels: the body's crater point and the point 0.1 unit above it."""
    _, M = pose(st, pivot, clip, t)
    a = np.array(turn @ M['body'], np.float32)
    p0 = np.array(pivot['crater'], np.float32)
    q = [to_px(a[:3, :3] @ p + a[:3, 3]) for p in (p0, p0 + np.array((0, 0, .1 * UNIT), np.float32))]
    return [round(float(q[0][0]), 1), round(float(q[0][1]), 1), round(float(q[1][0] - q[0][0]), 2),
            round(float(q[1][1] - q[0][1]), 2)]


def aura_export(st, pivot, scale, aims, out):
    import json
    res = {'names': ['crater'], 'views': {}}
    for view in ('front', 'back'):
        cx, cy = aims[view]

        def to_px(q, cx=cx, cy=cy):
            ys = q[2] * math.cos(EL) + q[1] * math.sin(EL)
            return FW / 2 + (q[0] - cx) / scale * FW, FH / 2 - (ys - cy) / scale * FW

        turn = Matrix.Rotation(math.radians(TURN[view]), 4, 'Z')
        res['views'][view] = {c: [aura_points(st, pivot, c, i / CLIPS[c][0], turn, to_px) for i in range(CLIPS[c][0])]
                              for c in ('calm', 'idle', 'attack', 'hurt')}
    cx, cy = aims['side']
    turn = Matrix.Rotation(math.radians(TURN['side']), 4, 'Z')

    def to_px(q):
        ys = q[2] * math.cos(EL) + q[1] * math.sin(EL)
        return FW / 2 + (q[0] - cx) / scale * FW, FH / 2 - (ys - cy) / scale * FW

    res['views']['front']['flee'] = [aura_points(st, pivot, 'flee', i / CLIPS['flee'][0], turn, to_px)
                                     for i in range(CLIPS['flee'][0])]
    pts = np.concatenate([VERTS[n] for n in PARTS])                    # the map: same camera as bake_map
    q = pts @ np.array(Matrix.Rotation(math.radians(45), 3, 'Z'), np.float32).T
    sx, sy = q[:, 0], q[:, 2] * math.cos(MAP_EL) + q[:, 1] * math.sin(MAP_EL)
    mscale = math.sqrt(float(np.ptp(sx)) * float(np.ptp(sy))) * MAP_W / MAP_SIZE[st]
    for h, yaw in HEADINGS.items():
        rot = Matrix.Rotation(math.radians(yaw + 45), 3, 'Z')
        paws = rot @ Vector((pivot['body'].x, pivot['body'].y, 0))
        cys = paws.y * math.sin(MAP_EL) + (MAP_FEET - .5) * MAP_H * mscale / MAP_W
        turn = Matrix.Rotation(math.radians(yaw + 45), 4, 'Z')

        def to_px(q, paws=paws, cys=cys):
            ys = q[2] * math.cos(MAP_EL) + q[1] * math.sin(MAP_EL)
            return MAP_W / 2 + (q[0] - paws.x) / mscale * MAP_W, MAP_H / 2 - (ys - cys) / mscale * MAP_W

        res['views'][h] = {key: [aura_points(st, pivot, clip, i / CLIPS[clip][0], turn, to_px)
                                 for i in range(CLIPS[clip][0])] for clip, key in (('walk', 'walk'), ('calm', 'idle'))}
    json.dump(res, open(f'{out}/aura.json', 'w'), separators=(',', ':'))
    print(f'AURA s{st - 1} written', flush=True)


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
        out = f'{OUT}/s{st - 1}'
        os.makedirs(out, exist_ok=True)
        if 'aura' in ARGS:
            scale, aims = fit(st, pivot)
            aura_export(st, pivot, scale, aims, out)
            continue
        if 'map' in ARGS or 'mapstill' in ARGS:
            bake_map(st, meshes, pivot, out, 'mapstill' in ARGS)
            continue
        scale, aims = fit(st, pivot)
        if 'check' in ARGS:
            continue
        objs = scene(meshes, scale)
        cam = bpy.context.scene.camera
        fwd = Vector((0, math.cos(EL), -math.sin(EL)))
        up = Vector((0, math.sin(EL), math.cos(EL)))

        def aim(view):
            cam.location = Vector((aims[view][0], 0, 0)) + up * aims[view][1] - fwd * 900

        tmp = f'{out}/_frame.png'
        if 'probe' in ARGS:
            aim('front')
            shots = (('calm', 0), ('idle', .15), ('idle', .42), ('idle', .66), ('idle', .86), ('attack', .55))
            save_sheet(f'{out}/probe.png', [frame(objs, meshes, pivot, st, 'front', c, t, tmp) for c, t in shots])
        elif 'strip' in ARGS:
            for clip, step in (('idle', 2), ('attack', 2), ('hurt', 1), ('flee', 1)):
                view = 'side' if clip == 'flee' else 'front'
                aim(view)
                n = CLIPS[clip][0]
                save_sheet(f'{out}/strip_{clip}.png',
                           [frame(objs, meshes, pivot, st, view, clip, i / n, tmp) for i in range(0, n, step)])
        elif 'still' in ARGS:
            shots = []
            for view, clip, t in (('front', 'calm', 0), ('back', 'calm', 0), ('front', 'idle', .42),
                                  ('front', 'attack', .55), ('side', 'flee', .1), ('side', 'flee', .6),
                                  ('front', 'calm', .5), ('back', 'idle', .42)):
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
