"""Animations of the plant hedgehog (Thornling line): rigid voxel parts plus leaves that bristle one by one.

blender --background --factory-startup --python tool/blender/hedgehog_anim.py -- OUTDIR [stages 1,2,3] [probe | map | mapprobe] [resume]

Frames, clips and cameras as in kindlet_anim.py: OUTDIR/s<N>/{front,back}_{calm,idle,attack,hurt}.webp and
side_flee.webp (560x448, 8 columns); `map` writes {se,ne,nw,sw}_{walk,calm}.webp (544x435). `probe` renders a few
test poses to s<N>/probe.png. `resume` skips every sheet newer than the model and this script.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hedgehog as H  # noqa: E402

K = H.K
ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(ARGS[0])
FW, FH, COLS = 560, 448, 8
EL = math.radians(28)
TURN = {'front': -40, 'back': -136, 'side': -72}
CLIPS = {'calm': (40, 12), 'idle': (40, 12), 'attack': (26, 16), 'hurt': (10, 14), 'flee': (8, 14), 'walk': (8, 10)}
HEADINGS = {'se': 0, 'ne': 90, 'nw': 180, 'sw': 270}
MAP_W, MAP_H, MAP_FEET, MAP_EL = 544, 435, .66, math.radians(30)
MAP_SIZE = {1: 107.0, 2: 146.0, 3: 165.0}
LEGS = ('lf', 'rf', 'lh', 'rh')
# blueprint pixels: `cut` = the coat in front of it rides on the head; hip row, neck (s, v), leg columns (front, hind),
# front/hind rows, eye box (v0, v1, du0, du1), jaw (mouth line v, chin v, hinge s, half width)
CFG = {1: dict(hip=424, neck=(672, 320), cut=700, u=(193, 193), s=(668, 858), eye=(190, 258, 30, 98), jaw=(276, 302, 600, 30)),
       2: dict(hip=386, neck=(660, 232), cut=680, u=(194, 194), s=(668, 915), eye=(136, 176, 18, 68), jaw=(197, 224, 600, 34)),
       3: dict(hip=346, neck=(668, 222), cut=695, u=(158, 172), s=(652, 872), eye=(158, 198, 16, 70), jaw=(222, 258, 602, 40))}
MOUTH, TONGUE = H.h('4a1812'), H.h('d8706a')


def lin(c):
    c = np.array(c, np.float32)
    return (*np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), 1.0)


# ─────────────────────────── rig ───────────────────────────
class Leaf:
    """One plate: vertices kept in its own frame so that it can lift its tip round the root."""

    def __init__(self, plate, origin, part):
        root, f, w, n, W, cells, size, thick = plate
        self.part = part
        self.root = root - origin
        self.f, self.w, self.n = f, w, n
        local, self.faces, self.cols = [], [], []
        for (i, j), colour in cells.items():
            tone = lin(colour)
            for (dx, dy, dz), quad in K.FACES:
                if not dz and (i + dx, j + dy) in cells:
                    continue
                k = len(local)
                local += [((i + x) * size, (j + y - W / 2) * size, (z - 0.5) * thick) for x, y, z in quad]
                self.faces.append((k, k + 1, k + 2, k + 3))
                self.cols += [tone] * 4
        self.local = np.array(local, np.float32)
        centre = self.root + f * self.local[:, 0].max() / 2
        self.back = float(centre[1])                  # position along the body, for waves

    def verts(self, angle):
        c, s = math.cos(angle), math.sin(angle)
        f = self.f * c + self.n * s                   # tip up, never into the body
        n = self.n * c - self.f * s
        return self.root + self.local @ np.array((f, self.w, n), np.float32)


def cubes(cells, origin, colour):
    """Half-size voxel cells (branches) as one vertex/face list."""
    tone, verts, faces, cols = lin(colour), [], [], []
    for cell in cells:
        for (dx, dy, dz), quad in K.FACES:
            if (cell[0] + dx, cell[1] + dy, cell[2] + dz) in cells:
                continue
            k = len(verts)
            verts += [tuple((cell[i] + c[i]) * 0.5 - origin[i] for i in range(3)) for c in quad]
            faces.append((k, k + 1, k + 2, k + 3))
            cols += [tone] * 4
    return verts, faces, cols


def raw_mesh(name, verts, faces, cols, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.array(cols, np.float32).ravel())
    me.materials.append(mat)
    return me


class Rig:
    def __init__(self, st):
        m = getattr(H, f'stage{st}')()
        H.drop_floating(m)
        cfg, p = CFG[st], m.p
        G = np.where(m.V, m.G, 0)
        face = (G == 3) & (m.C[..., 0] > m.C[..., 1]) & (m.s < cfg['neck'][0] + 4 * p) & (m.v < cfg['neck'][1] + 30)
        face &= ~(m.C[..., 0] > 2.5 * m.C[..., 1])             # berries stay on the back
        G[face] = 2                                        # the face was painted over coat voxels
        coat = m.V & ((G == 0) | (G == 3))                 # the coat (marked "tail"): back, or hood over the head
        hood = coat & (m.s < cfg['cut']) & (m.v < cfg['neck'][1] + 10)
        G[coat] = 1
        G[hood] = 2
        legs = (G == 4) & (m.v >= cfg['hip'])
        G[(G == 4) & ~legs] = 1
        filled = np.nonzero(m.V)
        mid = [(a.min() + a.max() + 1) / 2 for a in filled[:2]]
        origin = np.array((m.X[0, 0, 0] - .5 + mid[0], m.Y[0, 0, 0] - .5 + mid[1], 0))

        def local(u, s, v):
            return Vector(tuple(m.pt(u, s, v) - origin))

        core = hood & (m.s > cfg['cut'] - 5 * p)            # the back keeps a hidden filling under the hood's edge
        for axis in (0, 1, 2):
            core &= np.roll(m.V, 2, axis) & np.roll(m.V, -2, axis)
        half = sum(cfg['s']) / 2
        parts, self.pivot = {'body': (G == 1) | core, 'head': G == 2}, {}
        inside = m.V.copy()
        for axis in (0, 1, 2):
            inside &= np.roll(m.V, 1, axis) & np.roll(m.V, -1, axis)
        for name, left, front in (('lf', True, True), ('rf', False, True), ('lh', True, False), ('rh', False, False)):
            u = cfg['u'][0 if front else 1]
            u = u if left else 512 - u
            own = legs & ((m.u < 256) == left) & ((m.s < half) == front)
            top = own & (m.v < cfg['hip'] + 3 * p)          # the leg's own cross-section, run up into the body:
            plug = top.any(2)[..., None] & inside            # hidden at rest, fills the joint when the leg swings
            plug = plug & (m.v >= cfg['hip'] - 7 * p) & (m.v < cfg['hip'])
            parts[name] = own | plug
            self.pivot[name] = local(u, cfg['s'][0 if front else 1], cfg['hip'] - 2 * p)
        self.pivot['body'] = local(256, half, cfg['hip'])
        self.pivot['head'] = local(256, *cfg['neck'])

        colour = m.C.copy()
        line, chin, hinge, half_w = cfg['jaw']            # only voxels hidden while the mouth is shut get mouth colours
        jaw = parts['head'] & (m.v > line) & (m.v < chin) & (m.s < hinge) & (np.abs(m.u - 256) < half_w + 4)
        rest = parts['head'] & ~jaw
        inner = m.V.copy()
        for axis in range(3):
            inner &= np.roll(m.V, 1, axis) & np.roll(m.V, -1, axis)
        floor_ = jaw & ~np.roll(jaw, -1, 2) & inner
        wall = rest & (np.roll(jaw, 1, 2) | np.roll(jaw, 1, 1)) & inner
        colour[floor_ | wall] = MOUTH
        colour[floor_ & (np.abs(m.u - 256) < half_w * .6)] = TONGUE
        parts['head'], parts['jaw'] = rest, jaw
        self.pivot['jaw'] = local(256, hinge, line)
        if st > 1:                                        # two small teeth in the front corners
            xs, ys, zs = np.nonzero(floor_)
            front = ys.min()
            row = np.nonzero(floor_[:, front, :].any(1))[0]
            for x in (row.min(), row.max()):
                z = zs[(xs == x) & (ys == front)].max()
                parts['jaw'] = parts['jaw'].copy()
                parts['jaw'][x, front, z + 1] = True
                colour[x, front, z + 1] = K.WHITE

        v0, v1, du0, du1 = cfg['eye']                     # closed eyes: fur with a lid line
        dark = np.zeros(m.V.shape, bool)
        for c in (K.BLACK, K.WHITE, K.EYE_AMBER):
            dark |= np.abs(m.C - np.array(c, np.float32)).sum(-1) < .02
        du = np.abs(m.u - 256)
        eye = parts['head'] & dark & (m.v >= v0) & (m.v <= v1) & (du >= du0) & (du <= du1) & (m.s < cfg['neck'][0] - 30)
        closed = colour.copy()
        closed[eye] = H.FACE
        rows = m.v[eye]
        closed[eye & (np.abs(m.v - (rows.min() + rows.max()) / 2) <= m.p * .6)] = K.BLACK

        self.meshes = {n: H._mesh(m, V=V, col=colour, mid=mid, claws=[])[0] for n, V in parts.items()}
        self.meshes['head_closed'] = H._mesh(m, V=parts['head'], col=closed, mid=mid, claws=[])[0]
        self.mat = self.meshes['body'].materials[0]
        self.verts = {}
        for n, me in self.meshes.items():
            a = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', a)
            self.verts[n] = a.reshape(-1, 3)
        print('parts', {n: int(v.sum()) for n, v in parts.items()}, 'eye voxels', int(eye.sum()), flush=True)

        # leaves, flowers and branches ride on whichever of head and body is nearer
        near = {n: np.argwhere(V) + (.5, .5, .5) - (mid[0], mid[1], 0)            # without the hidden filling: it lies
                for n, V in (('body', G == 1), ('head', parts['head']))}            # in the head too and would win ties

        def owner(q):
            d = {n: ((near[n] - q) ** 2).sum(1).min() for n in near}
            return 'head' if d['head'] < d['body'] else 'body'

        def flower(plate):                          # blossoms stay where they grow (shoulders)
            return any(np.allclose(c, p) for c in plate[5].values() for p in (H.WHITE_F, H.PINK_F))

        def framing(root):                          # leaves round the face, rooted just behind the cut
            return (m.nose + root[1] * m.p < cfg['cut'] + 18) and (m.ground - root[2] * m.p < cfg['neck'][1] + 20)

        def leaf_owner(plate):
            if flower(plate):                       # only the crest blossoms turn with the head, never the shoulders
                crest = m.nose + plate[0][1] * m.p < cfg['cut'] and m.ground - plate[0][2] * m.p < cfg['neck'][1] - 60
                return 'head' if crest else 'body'
            return 'head' if framing(plate[0]) else owner(plate[0] - origin)

        self.leaves = [Leaf(pl, origin, leaf_owner(pl)) for pl in m.plates]
        wood = {'body': set(), 'head': set()}
        for cell in m.sticks:
            wood[owner((np.array(cell) + .5) * .5 - origin)].add(cell)
        self.wood = {n: raw_mesh(f'wood_{n}', *cubes(c, origin, H.TWIG), self.mat) for n, c in wood.items() if c}
        for n, me in self.wood.items():
            a = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', a)
            self.verts[f'wood_{n}'] = a.reshape(-1, 3)
        ys = [leaf.back for leaf in self.leaves]
        self.y0, self.y1 = min(ys), max(ys)
        red = (G == 1) & (m.C[..., 0] > 2.5 * m.C[..., 1])
        self.berry = tuple(np.median(m.C[red], 0)) if red.any() else H.h('c62828')
        self._ball = None

    def ball(self):
        self._ball = self._ball or Ball(self)
        return self._ball

    def leaf_meshes(self, pose):
        """One mesh per owning part, every leaf raised by the pose's bristle function."""
        out = {}
        for part in ('body', 'head'):
            verts, faces, cols = [], [], []
            for leaf in self.leaves:
                if leaf.part != part:
                    continue
                u = (leaf.back - self.y0) / (self.y1 - self.y0)
                v = leaf.verts(max(0.0, pose.bristle(u)))
                k = len(verts)
                verts += list(v)
                faces += [tuple(k + i for i in f) for f in leaf.faces]
                cols += leaf.cols
            if verts:
                out[part] = (np.array(verts, np.float32), faces, cols)
        return out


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
    ball = peek = 0.0                        # curled up (stage 1), face looking out
    roll = (0.0, 0.0, 0.0)                   # of the ball: rx, ry, x

    def __init__(self):
        super().__init__()
        self.waves = []                       # functions of the place along the body (0 neck .. 1 tail)

    def add(self, name, rx=0, ry=0, rz=0, x=0, y=0, z=0):
        o = self.setdefault(name, [0.0] * 6)
        for i, val in enumerate((rx, ry, rz, x, y, z)):
            o[i] += val

    def bristle(self, u):
        return math.radians(min(48.0, sum(w(u) for w in self.waves)))


def mouth(P, deg):
    P.add('jaw', rx=deg)


def life(P, t, ripple=1.8):
    """Always slightly moving: sniffing nose, drifting head, weight shift, a soft ripple in the leaves."""
    sniff = pulse(t, .10, .14, .30, .34) + pulse(t, .62, .66, .74, .78)
    P.add('head', rx=1.6 * osc(t, 1) + 1.6 * osc(t, 8) * sniff, rz=2.4 * osc(t, 1), ry=1.0 * osc(t, 2))
    P.add('body', ry=0.7 * osc(t, 1))
    if ripple:
        P.waves.append(lambda u: ripple + ripple * math.sin(2 * math.pi * (t - 0.55 * u)))


def calm(st, t):
    P = Pose()
    life(P, t)
    P.closed = .46 < t < .53
    return P


def idle(st, t):
    P = Pose()
    life(P, t)
    if st == 1:                               # curls into a ball, wobbles, peeks, squeaks, pops open
        ball = pulse(t, .08, .26, .76, .88)
        peek = pulse(t, .50, .57, .66, .72)
        rock = osc((t - .26) / .24, 1.5) * pulse(t, .26, .31, .45, .50)
        P.ball, P.peek = ball, peek
        P.roll = (-8 * peek, 14 * rock, 1.8 * rock)
        P.add('root', z=3.2 * pulse(t, .86, .90, .91, .97))
        P.add('head', rx=14 * ball * (1 - peek), rz=10 * osc(t, 9) * peek, y=-3.0 * peek, z=-2.0 * peek)
        for leg in LEGS:
            P.add(leg, z=5.0 * ball)
        mouth(P, 26 * pulse(t, .86, .89, .93, .97))
        P.closed = .14 < t < .50
        P.waves.append(lambda u: 10 * ball + 4 * ball * math.sin(2 * math.pi * (3 * t - u)))
    elif st == 2:                             # ducks, then shakes from the head to the tail
        duck = pulse(t, .06, .18, .76, .90)
        shake = pulse(t, .22, .30, .62, .74)
        P.add('root', z=-1.6 * duck)
        P.add('body', ry=8 * osc(t, 9) * pulse(t, .28, .36, .64, .74))
        P.add('head', rx=9 * duck, rz=20 * osc(t + .02, 9) * shake, ry=10 * osc(t + .02, 9) * shake)
        for leg in LEGS:
            P.add(leg, z=1.6 * duck)
        P.closed = .24 < t < .70
        mouth(P, 18 * pulse(t, .80, .84, .90, .95))
        front = (t - .20) / .46               # where the wave is
        P.waves.append(lambda u: 44 * max(0.0, 1 - abs(u - front * 1.3 + .15) / .34) * pulse(t, .20, .26, .72, .80)
                       + 12 * shake * abs(math.sin(2 * math.pi * (9 * t - u))))
    else:                                     # deep roar, mane standing up
        brace = pulse(t, .06, .22, .30, .36)
        roar = pulse(t, .32, .40, .70, .82)
        up = pulse(t, .26, .40, .72, .88)
        P.add('root', y=1.5 * brace - 2.0 * roar)
        P.add('body', rx=4 * brace - 4 * up)
        P.add('head', rx=12 * brace - 24 * up, y=-1.5 * roar, z=1.0 * up, rz=2.2 * osc(t, 13) * roar)
        mouth(P, 32 * roar + 3 * osc(t, 13) * roar)
        P.closed = .10 < t < .26
        P.waves.append(lambda u: 40 * up * (1 - .55 * u) + 4 * roar * math.sin(2 * math.pi * (13 * t - 3 * u)))
    return P


def attack(st, t):
    """Crouch, bristle, then: 1 a rolling headfirst hop, 2 a charge with the leaf crest, 3 a heavy paw swipe."""
    P = Pose()
    crouch = pulse(t, 0, .22, .30, .40)
    lunge = pulse(t, .30, .42, .52, .74)
    hit = pulse(t, .34, .44, .48, .62)
    bristle = pulse(t, .06, .26, .56, .84)
    P.waves.append(lambda u: 34 * bristle)
    air = pulse(t, .32, .43, .46, .60)
    if st == 1:
        P.add('root', y=3.0 * crouch - 11.0 * lunge, z=-1.0 * crouch + 6.0 * air, rx=-8 * crouch + 26 * lunge)
        P.add('head', rx=-4 * crouch + 12 * lunge, y=2.0 * lunge)
        for n in ('lf', 'rf'):
            P.add(n, rx=12 * crouch - 26 * lunge, y=2.0 * lunge)
        for n in ('lh', 'rh'):
            P.add(n, rx=-12 * crouch + 24 * lunge)
    elif st == 2:
        P.add('root', y=3.5 * crouch - 11.0 * lunge, z=-1.2 * crouch + 3.5 * air)
        P.add('body', rx=5 * crouch + 5 * lunge)
        P.add('head', rx=10 * crouch + 24 * hit, y=-1.5 * lunge)
        for n in ('lf', 'rf'):
            P.add(n, rx=14 * crouch - 24 * lunge)
        for n in ('lh', 'rh'):
            P.add(n, rx=-14 * crouch + 26 * lunge)
    else:
        P.add('root', y=3.0 * crouch - 8.0 * lunge, z=-1.0 * crouch + 2.5 * air)
        P.add('body', rx=5 * crouch - 6 * lunge)
        P.add('head', rx=9 * crouch - 9 * lunge, y=-1.5 * lunge)
        P.add('lf', rx=12 * crouch - 32 * hit, z=2.5 * hit)
        P.add('rf', rx=12 * crouch - 18 * lunge)
        for n in ('lh', 'rh'):
            P.add(n, rx=-12 * crouch + 22 * lunge)
    mouth(P, 32 * pulse(t, .24, .38, .46, .56))
    return P


def hurt(st, t):
    P = Pose()
    hit = pulse(t, 0, .2, .32, .96)
    P.add('root', y=5.0 * hit, x=.8 * osc(t, 3) * (1 - t))
    P.add('body', rx=-6 * hit)
    P.add('head', rx=-12 * hit, rz=9 * osc(t, 2) * (1 - t))
    mouth(P, 24 * pulse(t, .05, .2, .4, .7))
    P.closed = .1 < t < .7
    P.waves.append(lambda u: 36 * hit)
    return P


def flee(st, t):
    """Panicked gallop, leaves flattened by the wind and flapping."""
    P = Pose()
    a = 2 * math.pi * t
    swing = {1: 30, 2: 32, 3: 24}[st]
    for name, ph in (('lf', 0.0), ('rf', .55), ('lh', math.pi), ('rh', math.pi + .55)):
        P.add(name, rx=-swing * math.sin(a + ph), z=3.0 * max(0.0, math.cos(a + ph)))
    P.add('root', z=3.5 * max(0.0, math.sin(a + .6)))
    P.add('body', rx=5 * math.sin(a + 1.4))
    P.add('head', rx=-6 * math.sin(a + 1.4) + 5, y=-1.5)
    mouth(P, 18 + 6 * math.sin(a))
    P.waves.append(lambda u: 8 + 8 * math.sin(a - 4 * u))
    return P


def walk(st, t):
    """A trot without any head or body bob: under a screen pixel on the map, it only makes the voxels shimmer."""
    P = Pose()
    a = 2 * math.pi * t
    for name, ph in (('lf', 0.0), ('rh', 0.0), ('rf', math.pi), ('lh', math.pi)):
        P.add(name, rx=-20 * math.sin(a + ph), z=2.6 * max(0.0, math.cos(a + ph)))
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
    out = {'body': body, 'head': head, 'jaw': head @ mat('jaw', pivot['jaw'])}
    for n in LEGS:
        out[n] = root @ mat(n, pivot[n])
    return out


def lowest(M, verts):
    a = np.array(M, np.float32)
    return float((verts @ a[2, :3] + a[2, 3]).min())


def grounded(rig, M, leaves, planted):
    """Planted paws stay on the floor and nothing ever goes below it."""
    if planted:
        for n in LEGS:
            z = lowest(M[n], rig.verts[n])
            if z < 1.2:
                M[n] = Matrix.Translation((0, 0, -z)) @ M[n]
    z = min([lowest(M[n], rig.verts[n]) for n in M]
            + [lowest(M[n], v) for n, (v, _f, _c) in leaves.items()]
            + [lowest(M[n], rig.verts[f'wood_{n}']) for n in rig.wood])
    if z < 0:
        lift = Matrix.Translation((0, 0, -z))
        for n in M:
            M[n] = lift @ M[n]
    return M


# ─────────────────────────── the ball (stage 1) ───────────────────────────
def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


class Ball:
    """Curled up: the coat closes round a voxel ball; belly, paws and head are drawn inside it."""

    def __init__(self, rig):
        pts = np.concatenate([v for v, _f, _c in rig.leaf_meshes(Pose()).values()])
        lo, hi = pts.min(0), pts.max(0)
        self.R = float(np.mean(hi - lo)) * .43
        self.C = np.array((0, (lo[1] + hi[1]) / 2, self.R + 1.0), np.float32)
        # one even place on the ball per leaf, each taken by the nearest leaf that is still free
        n = len(rig.leaves)
        z = 1 - 2 * (np.arange(n) + .5) / n
        a = np.arange(n) * math.pi * (3 - math.sqrt(5))
        spots = np.stack((np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z), 1)
        own = np.array([leaf.root for leaf in rig.leaves], np.float32) - self.C
        own /= np.linalg.norm(own, axis=1)[:, None]
        far = own @ spots.T
        self.dir = np.zeros((n, 3), np.float32)
        free_leaf, free_spot = np.ones(n, bool), np.ones(n, bool)
        for k in np.argsort(-far, axis=None):
            i, j = divmod(int(k), n)
            if free_leaf[i] and free_spot[j]:
                self.dir[i] = spots[j]
                free_leaf[i] = free_spot[j] = False
        # all leaves point away from the front, which would leave that spot bare: a rosette of extra ones covers it
        big = sorted(rig.leaves, key=lambda leaf: float(leaf.local[:, 0].max()))[int(.7 * len(rig.leaves))]
        self.rosette = []
        for count, off in ((5, .25), (9, .52), (13, .78), (18, 1.05), (22, 1.32)):
            for k in range(count):
                a = 2 * math.pi * (k + .5 * (count % 3)) / count
                d = np.array((math.sin(off) * math.cos(a), -math.cos(off), math.sin(off) * math.sin(a)), np.float32)
                if off < 1 or d[2] > 0:             # higher rows only above: the leaves hang down over the gap
                    self.rosette.append((big, d))
        step = int(math.ceil(self.R))
        cells = {(x, y, z) for x in range(-step, step) for y in range(-step, step) for z in range(-step, step)
                 if (x + .5) ** 2 + (y + .5) ** 2 + (z + .5) ** 2 <= (self.R - .5) ** 2}
        self.core = cubes_full(cells, H.h('3f6b24'))
        berries = set()                                   # a few berries stay visible between the leaves
        for k in range(9):
            z0 = .75 - 1.3 * k / 8
            d = np.array((math.cos(2.4 * k) * math.sqrt(1 - z0 * z0), math.sin(2.4 * k) * math.sqrt(1 - z0 * z0), z0))
            q = np.floor(d * (self.R + 1.6)).astype(int)
            berries |= {(q[0] + i, q[1] + j, q[2] + l) for i in (0, 1) for j in (0, 1) for l in (0, 1)}
        self.berries = cubes_full(berries, rig.berry)

    def items(self, rig, M, pose, leaves_bristle):
        """Meshes in model space (before the camera turn): every part morphed by pose.ball."""
        b, peek = smooth(pose.ball), pose.peek
        C, R = self.C, self.R
        out = []

        def world(v, matrix):
            a = np.array(matrix, np.float32)
            return v @ a[:3, :3].T + a[:3, 3]

        def pull(v, strength):
            d = v - C
            r = np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
            return v + (C + d * np.minimum(1.0, R * .86 / r) - v) * strength

        def copy(me, v):
            twin = me.copy()
            twin.name = 'leaves_twin'
            twin.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
            out.append(twin)

        for n, matrix in M.items():
            key = 'head_closed' if n == 'head' and pose.closed else n
            s = b * (1 - peek) if n in ('head', 'jaw') else b
            copy(rig.meshes[key], pull(world(rig.verts[key], matrix), s))
        for n, me in rig.wood.items():
            copy(me, pull(world(rig.verts[f'wood_{n}'], M[n]), b))

        verts, faces, cols = [], [], []
        front = np.array((0, -1.0, .2), np.float32) / math.hypot(1, .2)
        grow = smooth((b - .35) / .5)                     # the filling only shows once the coat has moved
        coat = [(leaf, self.dir[i], False) for i, leaf in enumerate(rig.leaves)]
        for leaf, d, extra in coat + [(leaf, d, True) for leaf, d in self.rosette if grow]:
            d = d.copy()
            near = float(d @ front)
            if peek and near > .68:                       # the coat opens where the face looks out
                side = d - front * near
                side /= max(np.linalg.norm(side), 1e-6)
                c = near + (.68 - near) * peek
                d = front * c + side * math.sqrt(1 - c * c)
            back = np.array((0, 1.0, 0), np.float32) - d * d[1]
            if extra or np.linalg.norm(back) < .2:        # the rosette shingles downwards
                back = np.array((0, 0, -1.0), np.float32) + d * d[2]
            back /= np.linalg.norm(back)
            f1 = back * math.cos(.3) + d * math.sin(.3)
            n1 = d * math.cos(.3) - back * math.sin(.3)
            a = np.array(M[leaf.part], np.float32)
            f0, w0, n0 = (a[:3, :3] @ np.asarray(x, np.float32) for x in (leaf.f, leaf.w, leaf.n))
            root = world(np.asarray(leaf.root, np.float32)[None], M[leaf.part])[0]
            root = root + (C + d * (R - .3) - root) * b
            f = f0 + (f1 - f0) * b
            f /= max(np.linalg.norm(f), 1e-6)
            nn = n0 + (n1 - n0) * b
            nn = nn - f * float(nn @ f)
            nn /= max(np.linalg.norm(nn), 1e-6)
            w = np.cross(nn, f) * (1 if float(np.cross(leaf.n, leaf.f) @ leaf.w) > 0 else -1)
            ang = max(0.0, leaves_bristle((leaf.back - rig.y0) / (rig.y1 - rig.y0))) * (1 - .6 * b)
            f, nn = f * math.cos(ang) + nn * math.sin(ang), nn * math.cos(ang) - f * math.sin(ang)
            if extra:
                root, f, nn = C + d * (R - .6), f1, n1
                w = np.cross(nn, f) * (1 if float(np.cross(leaf.n, leaf.f) @ leaf.w) > 0 else -1)
            v = root + leaf.local * (grow if extra else 1.0) @ np.array((f, w, nn), np.float32)
            k = len(verts)
            verts += list(v)
            faces += [tuple(k + j for j in q) for q in leaf.faces]
            cols += leaf.cols
        out.append(raw_mesh('leaves_ball', verts, faces, cols, rig.mat))

        if grow:
            for name, (v, fc, cl) in (('core', self.core), ('berries', self.berries)):
                out.append(raw_mesh(f'leaves_{name}', C + v * grow, fc, cl, rig.mat))

        rx, ry, x = pose.roll
        T = Vector(tuple(C))
        roll = (Matrix.Translation(T + Vector((x, 0, 0))) @ Matrix.Rotation(math.radians(ry), 4, 'Y')
                @ Matrix.Rotation(math.radians(rx), 4, 'X') @ Matrix.Translation(-T))
        low = 1e9
        for me in out:
            v = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', v)
            v = world(v.reshape(-1, 3), roll)
            me.vertices.foreach_set('co', v.ravel())
            low = min(low, float(v[:, 2].min()))
        lift = -low if low < 0 else 0.0
        return [(me, Matrix.Translation((0, 0, lift))) for me in out]


def cubes_full(cells, colour):
    """Body-size voxel cells as vertices (round the origin), faces and colours."""
    tone, verts, faces, cols = lin(colour), [], [], []
    for cell in cells:
        for (dx, dy, dz), quad in K.FACES:
            if (cell[0] + dx, cell[1] + dy, cell[2] + dz) in cells:
                continue
            k = len(verts)
            verts += [tuple(cell[i] + c[i] for i in range(3)) for c in quad]
            faces.append((k, k + 1, k + 2, k + 3))
            cols += [tone] * 4
    return np.array(verts, np.float32), faces, cols


# ─────────────────────────── scene ───────────────────────────
def scene(scale, el=EL, size=(FW, FH), samples=48):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', scale, 4000
    co = bpy.data.objects.new('c', cam)
    co.rotation_euler = (math.radians(90) - el, 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    for energy, rot, tint in K.SUNS:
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
    bg.inputs['Strength'].default_value = K.WORLD
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.samples, cy.use_adaptive_sampling, cy.seed, cy.use_animated_seed = samples, False, 7, False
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
            break
    sc.render.film_transparent = True
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = size
    return co


def frame(rig, st, turn_deg, pose, path, planted=True):
    sc = bpy.context.scene
    for o in [o for o in sc.collection.objects if o.name.startswith('p_')]:
        bpy.data.objects.remove(o)
    for me in [me for me in bpy.data.meshes if me.name.startswith('leaves')]:
        bpy.data.meshes.remove(me)
    leaves = rig.leaf_meshes(pose)
    M = grounded(rig, matrices(pose, rig.pivot), leaves, planted)
    turn = Matrix.Rotation(math.radians(turn_deg), 4, 'Z')
    items = [(rig.meshes['head_closed' if n == 'head' and pose.closed else n], M[n]) for n in M]
    items += [(raw_mesh(f'leaves_{n}', v, f, c, rig.mat), M[n]) for n, (v, f, c) in leaves.items()]
    items += [(me, M[n]) for n, me in rig.wood.items()]
    if pose.ball > 0:
        items = rig.ball().items(rig, M, pose, pose.bristle)
    for i, (me, matrix) in enumerate(items):
        o = bpy.data.objects.new(f'p_{i}', me)
        o.matrix_world = turn @ matrix
        sc.collection.objects.link(o)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return K.pixels(path)


def save_sheet(path, frames, cols=COLS):
    fh, fw = frames[0].shape[:2]
    rows = math.ceil(len(frames) / cols)
    sheet = np.zeros((rows * fh, cols * fw, 4), np.float32)
    cut_off = 0
    for i, f in enumerate(frames):
        y, x = divmod(i, cols)
        sheet[y * fh:(y + 1) * fh, x * fw:(x + 1) * fw] = f
        edge = np.concatenate((f[0, :, 3], f[-1, :, 3], f[:, 0, 3], f[:, -1, 3]))
        cut_off += bool((edge > .6).any())
    if cut_off:
        print(f'EDGE {path}: {cut_off} frames touch the border', flush=True)
    im = bpy.data.images.new('sheet', cols * fw, rows * fh, alpha=True)
    im.pixels.foreach_set(sheet[::-1].ravel())
    im.filepath_raw = path
    im.file_format = 'WEBP' if path.endswith('.webp') else 'PNG'
    im.save(quality=92)
    bpy.data.images.remove(im)


def fresh(path):
    """A sheet that a stopped run already finished for the current model."""
    here = os.path.dirname(os.path.abspath(__file__))
    newest = max(os.path.getmtime(os.path.join(here, n)) for n in ('hedgehog.py', 'hedgehog_anim.py'))
    return 'resume' in ARGS and os.path.exists(path) and os.path.getmtime(path) > newest


def rest_points(rig):
    leaves = rig.leaf_meshes(Pose())
    return np.concatenate([v for n, v in rig.verts.items() if n != 'head_closed'] + [v for v, _f, _c in leaves.values()])


def bake_map(st, rig, out, probe):
    """The model faces -Y; yaw + 90 turns it to +x, -45 is the map camera's azimuth."""
    pts = rest_points(rig)
    q = pts @ np.array(Matrix.Rotation(math.radians(45), 3, 'Z'), np.float32).T
    sx, sy = q[:, 0], q[:, 2] * math.cos(MAP_EL) + q[:, 1] * math.sin(MAP_EL)
    scale = math.sqrt(float(np.ptp(sx)) * float(np.ptp(sy))) * MAP_W / MAP_SIZE[st]
    cam = scene(scale, MAP_EL, (MAP_W, MAP_H), 32)
    fwd = Vector((0, math.cos(MAP_EL), -math.sin(MAP_EL)))
    up = Vector((0, math.sin(MAP_EL), math.cos(MAP_EL)))
    tmp = f'{out}/_frame.png'
    shots = []
    for h, yaw in HEADINGS.items():
        paws = Matrix.Rotation(math.radians(yaw + 45), 3, 'Z') @ Vector((rig.pivot['body'].x, rig.pivot['body'].y, 0))
        cam.location = paws + up * ((MAP_FEET - .5) * MAP_H * scale / MAP_W) - fwd * 900
        for clip in ('walk', 'calm'):
            n = CLIPS[clip][0]
            path = f'{out}/{h}_{clip}.webp'
            if not probe and fresh(path):
                continue
            frames = []
            for i in ([1] if probe else range(n)):
                P = ANIMS[clip](st, i / n)
                P.waves = []                       # still leaves on the map: at that size they only shimmer
                frames.append(frame(rig, st, yaw + 45, P, tmp))
            if probe:
                shots += frames
            else:
                save_sheet(path, frames)
                print(f'BAKED s{st - 1} {h}_{clip}', flush=True)
    if probe:
        save_sheet(f'{out}/mapprobe.png', shots)
    if os.path.exists(tmp):
        os.remove(tmp)


def bake_battle(st, rig, out, probe):
    """One camera scale per stage, fitted to the rest pose of all three views; feet on the same line."""
    pts = rest_points(rig)
    ext = {}
    for view, turn in TURN.items():
        q = pts @ np.array(Matrix.Rotation(math.radians(turn), 3, 'Z'), np.float32).T
        sx, sy = q[:, 0], q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL)
        ext[view] = (float(sx.min()), float(sx.max()), float(sy.min()), float(sy.max()))
    scale = max(max((e[1] - e[0]) / .78, (e[3] - e[2]) / (.74 * FH / FW)) for e in ext.values())
    cam = scene(scale)
    fwd = Vector((0, math.cos(EL), -math.sin(EL)))
    up = Vector((0, math.sin(EL), math.cos(EL)))

    def aim(view):
        e = ext[view]
        cam.location = Vector(((e[0] + e[1]) / 2, 0, 0)) + up * (e[2] + scale * FH / FW * (.5 - .07)) - fwd * 900

    tmp = f'{out}/_frame.png'

    def shot(view, clip, t):
        return frame(rig, st, TURN[view], ANIMS[clip](st, t), tmp, planted=clip != 'flee')

    if probe:
        shots = []
        for view, clip, t in (('front', 'calm', 0), ('back', 'calm', 0), ('front', 'calm', .5), ('front', 'idle', .45),
                              ('front', 'attack', .24), ('front', 'attack', .44), ('front', 'hurt', .3),
                              ('side', 'flee', .25)):
            aim(view)
            shots.append(shot(view, clip, t))
        save_sheet(f'{out}/probe.png', shots, 4)
    else:
        for view, clips in (('front', ('calm', 'idle', 'attack', 'hurt')), ('back', ('calm', 'idle', 'attack', 'hurt')),
                            ('side', ('flee',))):
            aim(view)
            for clip in clips:
                path = f'{out}/{view}_{clip}.webp'
                only = [x[5:] for x in ARGS if x.startswith('only=')]
                if fresh(path) or (only and f'{view}_{clip}' not in only):
                    continue
                n = CLIPS[clip][0]
                save_sheet(path, [shot(view, clip, i / n) for i in range(n)])
                print(f'BAKED s{st - 1} {view}_{clip}', flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)


def main():
    stages = [int(a) for a in (ARGS[1] if len(ARGS) > 1 else '1,2,3').split(',')]
    for st in stages:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        rig = Rig(st)
        out = f'{OUT}/s{st - 1}'
        os.makedirs(out, exist_ok=True)
        if 'map' in ARGS or 'mapprobe' in ARGS:
            bake_map(st, rig, out, 'mapprobe' in ARGS)
        else:
            bake_battle(st, rig, out, 'probe' in ARGS)


if __name__ == '__main__':
    main()
