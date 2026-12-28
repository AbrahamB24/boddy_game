"""Animations of the plant hedgehog: rigid voxel parts plus leaves that bristle one by one.

blender --background --factory-startup --python tool/blender/hedgehog_anim.py -- OUTDIR [stages 1,2,3] [keys]

Writes OUTDIR/s<N>_{calm,idle}.webp (40 frames @12, 8 columns, front view). `keys` renders only six moments of the
idle to OUTDIR/s<N>_keys.png. Preview clips; battle and map sheets come after the idle ideas are approved.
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
FW, FH, COLS, FRAMES = 448, 360, 8, 40
EL, TURN = math.radians(24), -42
LEGS = ('lf', 'rf', 'lh', 'rh')
# blueprint pixels: `cut` = the coat in front of it rides on the head; hip row, neck (s, v), leg columns (front, hind), front/hind rows, mouth row of the jaw
CFG = {1: dict(hip=424, neck=(672, 320), cut=700, u=(193, 193), s=(668, 858), jaw=None),
       2: dict(hip=386, neck=(660, 232), cut=680, u=(194, 194), s=(668, 915), jaw=None),
       3: dict(hip=346, neck=(668, 222), cut=695, u=(158, 172), s=(652, 872), jaw=222)}
MOUTH = H.h('4a1812')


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
        for name, left, front in (('lf', True, True), ('rf', False, True), ('lh', True, False), ('rh', False, False)):
            u = cfg['u'][0 if front else 1]
            u = u if left else 512 - u
            own = legs & ((m.u < 256) == left) & ((m.s < half) == front)
            plug = parts['body'] & (m.v >= cfg['hip'] - 4 * p) & (m.v < cfg['hip'])     # hidden inside the body
            plug &= (np.abs(m.u - u) < 3.0 * p) & (np.abs(m.s - cfg['s'][0 if front else 1]) < 3.0 * p)
            for axis in (0, 1):
                plug &= np.roll(plug, 1, axis) & np.roll(plug, -1, axis)
            parts[name] = own | plug
            self.pivot[name] = local(u, cfg['s'][0 if front else 1], cfg['hip'] - 2 * p)
        self.pivot['body'] = local(256, half, cfg['hip'])
        self.pivot['head'] = local(256, *cfg['neck'])

        colour = m.C.copy()
        if cfg['jaw']:                                     # the lower jaw as its own part, mouth lined dark
            muzzle = parts['head'] & (m.s < 602) & (np.abs(m.u - 256) < 44) & (m.v < 258)
            jaw = muzzle & (m.v >= cfg['jaw'])
            colour[jaw & (m.v < cfg['jaw'] + p)] = MOUTH
            colour[muzzle & ~jaw & (m.v >= cfg['jaw'] - p) & (m.s > 540)] = MOUTH
            parts['jaw'], parts['head'] = jaw, parts['head'] & ~jaw
            self.pivot['jaw'] = local(256, 600, cfg['jaw'])

        self.meshes = {n: H._mesh(m, V=V, col=colour, mid=mid, claws=[])[0] for n, V in parts.items()}
        self.mat = self.meshes['body'].materials[0]
        self.verts = {}
        for n, me in self.meshes.items():
            a = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', a)
            self.verts[n] = a.reshape(-1, 3)

        # leaves, flowers and branches ride on whichever of head and body is nearer
        near = {n: np.argwhere(parts[n]) + (.5, .5, .5) - (mid[0], mid[1], 0) for n in ('body', 'head')}

        def owner(q):
            d = {n: ((near[n] - q) ** 2).sum(1).min() for n in near}
            return 'head' if d['head'] < d['body'] else 'body'

        self.leaves = [Leaf(pl, origin, owner(pl[0] - origin)) for pl in m.plates]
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
    def __init__(self):
        super().__init__()
        self.waves = []                       # functions of the place along the body (0 neck .. 1 tail)

    def add(self, name, rx=0, ry=0, rz=0, x=0, y=0, z=0):
        o = self.setdefault(name, [0.0] * 6)
        for i, val in enumerate((rx, ry, rz, x, y, z)):
            o[i] += val

    def bristle(self, u):
        return math.radians(min(48.0, sum(w(u) for w in self.waves)))


def life(P, t):
    """Always slightly moving: sniffing nose, drifting head, weight shift, a soft ripple in the leaves."""
    sniff = pulse(t, .10, .14, .30, .34) + pulse(t, .62, .66, .74, .78)
    P.add('head', rx=1.6 * osc(t, 1) + 2.2 * osc(t, 10) * sniff, rz=2.4 * osc(t, 1), ry=1.0 * osc(t, 2))
    P.add('body', ry=0.7 * osc(t, 1))
    P.waves.append(lambda u: 2.5 + 2.5 * math.sin(2 * math.pi * (t - 0.55 * u)))


def calm(st, t):
    P = Pose()
    life(P, t)
    return P


def idle(st, t):
    P = Pose()
    life(P, t)
    if st == 1:                               # curls into a ball, wobbles, peeks, pops open
        ball = pulse(t, .08, .24, .76, .86)
        peek = pulse(t, .50, .57, .66, .72)
        rock = osc((t - .24) / .26, 1.5) * pulse(t, .24, .30, .44, .50)
        P.add('root', rx=42 * ball - 30 * peek, z=-7.0 * ball + 3.2 * pulse(t, .84, .89, .90, .96), x=1.6 * rock)
        P.add('body', ry=13 * rock)
        P.add('head', rx=10 * ball - 14 * peek, z=-7.0 * ball + 6.0 * peek, y=18.0 * ball - 14.0 * peek,
              rz=12 * osc(t, 9) * peek)
        for leg, back in (('lf', 2.0), ('rf', 2.0), ('lh', -2.0), ('rh', -2.0)):
            P.add(leg, z=7.0 * ball, y=back * ball)
        P.waves.append(lambda u: 24 * ball + 5 * ball * math.sin(2 * math.pi * (3 * t - u)))
    elif st == 2:                             # ducks, then shakes from the head to the tail
        duck = pulse(t, .06, .18, .76, .90)
        shake = pulse(t, .22, .30, .62, .74)
        P.add('root', z=-1.6 * duck)
        P.add('body', ry=8 * osc(t, 11) * pulse(t, .28, .36, .64, .74))
        P.add('head', rx=9 * duck, rz=20 * osc(t + .02, 11) * shake, ry=10 * osc(t + .02, 11) * shake)
        for leg in LEGS:
            P.add(leg, z=1.6 * duck)
        front = (t - .20) / .46               # where the wave is
        P.waves.append(lambda u: 44 * max(0.0, 1 - abs(u - front * 1.3 + .15) / .34) * pulse(t, .20, .26, .72, .80)
                       + 12 * shake * abs(math.sin(2 * math.pi * (11 * t - u))))
    else:                                     # deep roar, mane standing up
        brace = pulse(t, .06, .22, .30, .36)
        roar = pulse(t, .32, .40, .70, .82)
        up = pulse(t, .26, .40, .72, .88)
        P.add('root', y=1.5 * brace - 2.0 * roar)
        P.add('body', rx=4 * brace - 4 * up)
        P.add('head', rx=12 * brace - 24 * up, y=-1.5 * roar, z=1.0 * up, rz=2.2 * osc(t, 13) * roar)
        P.add('jaw', rx=30 * roar + 3 * osc(t, 13) * roar)
        P.waves.append(lambda u: 40 * up * (1 - .55 * u) + 4 * roar * math.sin(2 * math.pi * (13 * t - 3 * u)))
    return P


def matrices(P, pivot):
    def mat(name, piv):
        rx, ry, rz, x, y, z = P.get(name, [0] * 6)
        r = (Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
             @ Matrix.Rotation(math.radians(rx), 4, 'X'))
        return Matrix.Translation(piv + Vector((x, y, z))) @ r @ Matrix.Translation(-piv)

    root = mat('root', Vector((0, 0, 0)))
    body = root @ mat('body', pivot['body'])
    out = {'body': body, 'head': body @ mat('head', pivot['head'])}
    if 'jaw' in pivot:
        out['jaw'] = out['head'] @ mat('jaw', pivot['jaw'])
    for n in LEGS:
        out[n] = root @ mat(n, pivot[n])
    return out


def lowest(M, verts):
    a = np.array(M, np.float32)
    return float((verts @ a[2, :3] + a[2, 3]).min())


def grounded(rig, M, leaves):
    """Paws stay on the floor and nothing ever goes below it."""
    for n in LEGS:
        z = lowest(M[n], rig.verts[n])
        if z < 0:
            M[n] = Matrix.Translation((0, 0, -z)) @ M[n]
    z = min([lowest(M[n], rig.verts[n]) for n in M]
            + [lowest(M[n], v) for n, (v, _f, _c) in leaves.items()]
            + [lowest(M[n], rig.verts[f'wood_{n}']) for n in rig.wood])
    if z < 0:
        lift = Matrix.Translation((0, 0, -z))
        for n in M:
            M[n] = lift @ M[n]
    return M


# ─────────────────────────── scene ───────────────────────────
def scene(scale):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', scale, 4000
    co = bpy.data.objects.new('c', cam)
    co.rotation_euler = (math.radians(90) - EL, 0, 0)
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
    cy.samples, cy.use_adaptive_sampling, cy.seed, cy.use_animated_seed = 24, False, 7, False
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
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = FW, FH
    return co


def frame(rig, pose, path):
    sc = bpy.context.scene
    for o in [o for o in sc.collection.objects if o.name.startswith('p_')]:
        bpy.data.objects.remove(o)
    for me in [me for me in bpy.data.meshes if me.name.startswith('leaves')]:
        bpy.data.meshes.remove(me)
    leaves = rig.leaf_meshes(pose)
    M = grounded(rig, matrices(pose, rig.pivot), leaves)
    turn = Matrix.Rotation(math.radians(TURN), 4, 'Z')
    items = [(rig.meshes[n], M[n]) for n in M]
    items += [(raw_mesh(f'leaves_{n}', v, f, c, rig.mat), M[n]) for n, (v, f, c) in leaves.items()]
    items += [(me, M[n]) for n, me in rig.wood.items()]
    for i, (me, matrix) in enumerate(items):
        o = bpy.data.objects.new(f'p_{i}', me)
        o.matrix_world = turn @ matrix
        sc.collection.objects.link(o)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return K.pixels(path)


def save_sheet(path, frames, cols=COLS):
    rows = math.ceil(len(frames) / cols)
    sheet = np.zeros((rows * FH, cols * FW, 4), np.float32)
    for i, f in enumerate(frames):
        y, x = divmod(i, cols)
        sheet[y * FH:(y + 1) * FH, x * FW:(x + 1) * FW] = f
    im = bpy.data.images.new('sheet', cols * FW, rows * FH, alpha=True)
    im.pixels.foreach_set(sheet[::-1].ravel())
    im.filepath_raw = path
    im.file_format = 'WEBP' if path.endswith('.webp') else 'PNG'
    im.save(quality=92)
    bpy.data.images.remove(im)


def main():
    stages = [int(a) for a in (ARGS[1] if len(ARGS) > 1 else '1,2,3').split(',')]
    os.makedirs(OUT, exist_ok=True)
    for st in stages:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        rig = Rig(st)
        pts = np.concatenate(list(rig.verts.values()) + [v for v, _f, _c in rig.leaf_meshes(calm(st, 0)).values()])
        q = pts @ np.array(Matrix.Rotation(math.radians(TURN), 3, 'Z'), np.float32).T
        sx, sy = q[:, 0], q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL)
        scale = max(float(np.ptp(sx)) / .80, float(np.ptp(sy)) / (.74 * FH / FW))
        cam = scene(scale)
        fwd = Vector((0, math.cos(EL), -math.sin(EL)))
        up = Vector((0, math.sin(EL), math.cos(EL)))
        floor = float(sy.min()) + scale * FH / FW * (.5 - .07)
        cam.location = Vector(((float(sx.min()) + float(sx.max())) / 2, 0, 0)) + up * floor - fwd * 900
        tmp = f'{OUT}/_frame.png'
        if 'keys' in ARGS:
            moments = (0, .20, .34, .46, .58, .70)
            save_sheet(f'{OUT}/s{st}_keys.png', [frame(rig, idle(st, t), tmp) for t in moments], 3)
        else:
            for name, clip in (('calm', calm), ('idle', idle)):
                save_sheet(f'{OUT}/s{st}_{name}.webp', [frame(rig, clip(st, i / FRAMES), tmp) for i in range(FRAMES)])
                print(f'BAKED s{st} {name}', flush=True)
        os.remove(tmp)


if __name__ == '__main__':
    main()
