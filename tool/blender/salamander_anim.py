"""Animations of the fire salamander line: splits the voxel model of salamander.py into rigid parts and bakes sprite sheets.

    blender --background --python tool/blender/salamander_anim.py -- OUTDIR [stages 1,2,3] [still | check | map | mapstill | pose=clip:view:t,...] [resume]

Same frames, clips and cameras as axolotl_anim.py / kindlet_anim.py: OUTDIR/s<N>/{front,back}_{calm,idle,attack,hurt}.webp and
side_flee.webp; `map` writes {se,ne,nw,sw}_{walk,calm}.webp. `still` renders 12 test poses to s<N>/still.png, `pose=` any frames
you name, `check` prints the numeric gates (floor, slipping, frame margins) without rendering.

Parts of this animal: body, head, jaw, tail (+ a seam that fills the tail joint), the stage-3 mace, four legs, and every flame of
the model as a part of its own (crest on the back, mane on the head, flame on the tail), each hinged at its root so it can lick.
The model faces -Y; rx > 0 tips a part's front DOWN (a leg's foot goes BACK), rx < 0 on a flame leans it back.
The vein glow (red/gold/yellow voxels) is an emission whose strength is animated per frame (Pose.glow).
Idle ideas (chosen by the user, 2026-12-29): 1 chases its own tail flame, 2 scrapes like a bull and snorts fire twice,
3 stamps twice, rears up and roars, then slams the mace into the ground.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import salamander as S  # noqa: E402  (also sets the shared light rig on kindlet)
import kindlet as k  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:]
ONLY = {c for a in ARGS if a.startswith('only=') for c in a[5:].split(',')}     # re-bake just these clips
OUT = os.path.abspath(ARGS[0])
FW, FH, COLS = 560, 448, 8
EL = math.radians(28)
TURN = {'front': -40, 'back': -136, 'side': -72}
# tail root (s, v), neck / head hinge (s, v), the split between front and hind legs (s), per leg (u from the middle, s, v) of its
# hinge, eye box (v0, v1, du0, du1, s max), jaw (mouth line v, chin v, hinge s, half width), nose tip (s, v)
CFG = {1: dict(tail=(845, 385), neck=(660, 305), split=737, front=(55, 662, 390), hind=(55, 812, 390),
               eye=(184, 240, 20, 84, 625), jaw=(262, 312, 612, 70), nose=(546, 238), fire=False),
       2: dict(tail=(825, 364), tip=(880, 376), neck=(666, 244), split=737, front=(40, 686, 345), hind=(42, 800, 366),
               eye=(158, 195, 14, 76, 642), jaw=(222, 262, 626, 50), nose=(534, 198), fire=True),
       3: dict(tail=(850, 346), tip=(905, 360), waist=(755, 300), shoulder=322, neck=(650, 246), split=755, front=(90, 692, 288), hind=(62, 815, 345),
               eye=(172, 210, 14, 46, 604), jaw=(None, 270, 604, 50), nose=(531, 203), fire=True)}
CLIPS = {'calm': (40, 12), 'idle': (40, 12), 'attack': (26, 16), 'hurt': (10, 14), 'flee': (8, 14), 'walk': (8, 10)}
HEADINGS = {'se': 0, 'ne': 90, 'nw': 180, 'sw': 270}
MAP_W, MAP_H, MAP_FEET, MAP_EL = 544, 435, .66, math.radians(30)
MAP_SIZE = {1: 107.0, 2: 146.0, 3: 165.0}
PAD = {3: 1.0}                         # stage 3 is framed a little wider: its tail slam reaches the floor near the viewer
STAGE = [0]
PITCH = {1: 8.6, 2: 4.8, 3: 4.35}
LEGS = ('lf', 'rf', 'lh', 'rh')
BASE_PARTS = ('body', 'chest', 'waistseam', 'shl', 'shr', 'head', 'jaw', 'tail', 'seam', 'tip', 'tipseam', 'mace') + LEGS
PARTS = list(BASE_PARTS)                # base parts that exist plus the flames; filled by build()
FLAME_PARENT = {}                       # flame part -> 'body' | 'head' | 'tail'
FLAME_PHASE = {}
MOUTH, TONGUE = S.MAW, k.hexc('b03a2c')
VERTS = {}
CENT = {}                              # voxel centres per part (model space), for the collision gate
GLOWS = []                              # the emission multipliers of every material
REC = {}
T_SLAM = .66                            # stage 3 idle: the moment the mace hits the ground
SLAM = [24, -12, -20, 35]               # stage 3 tail base: rx up/down and rz in the wind-up (to one side) and in the slam (to the far side)
TIP = [26, -70, 0, 0]                    # stage 3 tail tip: up in the wind-up, whipped down in the slam (rx), plus its own sideways curl (rz)
WHIP = [34, -74, 0, 0.0]                # stage 2 attack: tip rz in the wind-up and in the whip, tip rx (up) in the whip, share of the sweep the tail base takes
T_SNORT = (.56, .74)                    # stage 2 idle: the two snorts


def U(st):
    """Voxels of this stage per voxel of stage 1: translations are written for stage 1 and scaled."""
    return PITCH[1] / PITCH[st]


# ─────────────────────────── rig ───────────────────────────
def record():
    """Remember which voxels each flame / the mace / each tooth row adds: those are parts of their own."""
    flame, mace, teeth = S.flame, S.mace, S.fine_teeth

    def w_flame(m, pts, half=1.0):
        before = m.V.copy()
        flame(m, pts, half)
        REC['flames'].append(m.V & ~before)

    def w_mace(m, u, s, v):
        before = m.V.copy()
        mace(m, u, s, v)
        REC['mace'] = m.V & ~before

    def w_teeth(m, jaw, down, front, side):
        n0 = len(m.fine)
        teeth(m, jaw, down, front, side)
        REC['teeth'].append(m.fine[n0:])

    S.flame, S.mace, S.fine_teeth = w_flame, w_mace, w_teeth


record()


def grow(a, n):
    for _ in range(n):
        b = a.copy()
        for axis in range(3):
            b |= np.roll(a, 1, axis) | np.roll(a, -1, axis)
        a = b
    return a


def build(st):
    REC.clear()
    REC.update(flames=[], mace=None, teeth=[])
    m = (S.stage1, S.stage2, S.stage3)[st - 1]()
    k.drop_floating(m)
    cfg, p = CFG[st], m.p
    G = np.where(m.V, m.G, 0)
    G[m.V & (G == 0)] = 1
    filled = np.nonzero(m.V)
    mid = [(a.min() + a.max() + 1) / 2 for a in filled[:2]]
    origin = np.array((m.X[0, 0, 0] - .5, m.Y[0, 0, 0] - .5, 0))
    inner = m.V.copy()                                           # voxels nobody can see while at rest
    for axis in range(3):
        inner &= np.roll(m.V, 1, axis) & np.roll(m.V, -1, axis)

    def local(u, s, v):
        q = m.pt(u, s, v) - origin
        return Vector((q[0] - mid[0], q[1] - mid[1], q[2]))

    root_s = cfg['tail'][0]
    parts, pivot = {}, {}

    # flames and mace: parts of their own, hinged at their lowest centre
    taken = np.zeros(m.V.shape, bool)
    flames = []
    for mask in REC['flames']:
        mask = mask & m.V
        if mask.sum() < 3:
            continue
        gid = int(np.bincount(G[mask]).argmax())
        cs = float(m.s[mask].mean())
        tip_s = cfg['tip'][0] if 'tip' in cfg else None
        parent = 'head' if gid == 2 else ('tip' if tip_s and cs >= tip_s else ('tail' if cs >= root_s else (
            'chest' if 'waist' in cfg and cs < cfg['waist'][0] else 'body')))
        flames.append((cs, mask, parent))
        taken |= mask
    mace = REC['mace'] & m.V if REC['mace'] is not None else None
    if mace is not None:
        taken |= mace

    # the jaw: cut off the head; only voxels hidden while the mouth is shut get mouth colours
    cut, chin, hinge, half_w = cfg['jaw']
    head = (G == 2) & ~taken
    du = np.abs(m.u - 256)
    if st == 3:                                                  # the adult's lower jaw is modelled: rebuild its mask
        bow = np.clip(du / S.curve(S.JAW_WIDE_3, m.s), 0, 1)
        jtop = S.curve(S.JAW_TOP_3, m.s) - 9 - 24 * bow ** 2.5
        jlow = S.curve(S.JAW_LOW_3, m.s) - 7 - 20 * bow ** 2.5
        jaw = (m.s >= 537 + 15 * np.clip(du / 30, 0, 1) ** 2.2) & (m.s <= 604) & (du <= S.curve(S.JAW_WIDE_3, m.s)) \
            & (m.v >= jtop) & (m.v <= jlow) & head
        hinge_v = 246
    else:
        jaw = head & (m.v > cut) & (m.v < chin) & (m.s < hinge) & (du < half_w)
        hinge_v = cut
    head &= ~jaw
    if st < 3:
        floor_ = jaw & ~np.roll(jaw, -1, 2) & inner
        wall = head & (np.roll(jaw, 1, 2) | np.roll(jaw, 1, 1)) & inner
        m.C[floor_ | wall] = MOUTH
        m.C[floor_ & (du < half_w * .55)] = TONGUE
    parts['head'], parts['jaw'] = head, jaw
    pivot['jaw'] = local(256, hinge, hinge_v)
    pivot['head'] = local(256, *cfg['neck'])
    pivot['nose'] = local(256, cfg['nose'][0] - p, cfg['nose'][1])

    body = (G == 1) & ~taken
    tail = (G == 3) & ~taken
    parts['tail'] = tail | (body & inner & (m.s >= root_s - 3 * p) & grow(tail, 3))
    # a slightly smaller copy of what lies just before the tail root: it swings with the tail and fills the joint
    parts['seam'] = body & (m.s >= root_s - 2 * p) & (m.s < root_s) & grow(tail, 2)
    pivot['tail'] = local(256, *cfg['tail'])
    if 'tip' in cfg:                                              # the curled end of the tail is a limb of its own
        ts, tv = cfg['tip']
        parts['tip'] = parts['tail'] & (m.s >= ts) | (tail & inner & (m.s >= ts - 3 * p) & (m.s < ts) & grow(tail & (m.s >= ts), 3))
        parts['tipseam'] = tail & (m.s >= ts - 2 * p) & (m.s < ts)
        parts['tail'] = parts['tail'] & (m.s < ts)
        pivot['tip'] = local(256, ts, tv)
    if mace is not None:
        parts['mace'] = mace | (tail & inner & grow(mace, 2))
        parts['tail'] &= ~mace
        if 'tip' in parts:
            parts['tip'] &= ~mace
        pivot['mace'] = local(256, 962, 236)
        pivot['mace_c'] = local(256, 966, 228)
    legs = (G == 4) & ~taken
    for name, left, front in (('lf', True, True), ('rf', False, True), ('lh', True, False), ('rh', False, False)):
        own = legs & ((m.u < 256) == left) & ((m.s < cfg['split']) == front)
        parts[name] = own
        du0, s0, v0 = cfg['front' if front else 'hind']
        pivot[name] = local(256 + (-du0 if left else du0), s0, v0)
    body |= (G == 4) & ~taken & ~np.logical_or.reduce([parts[n] for n in LEGS])   # strays
    parts['body'] = body
    pivot['body'] = local(256, (cfg['front'][1] + cfg['hind'][1]) / 2, cfg['front'][2])
    pivot['rear'] = local(256, cfg['hind'][1], m.ground)
    if 'waist' in cfg:                                            # a spine: chest (with head, shoulders) and hips turn against each other
        ws, wv = cfg['waist']
        chest = body & (m.s < ws)
        hips = body & ~chest
        parts['chest'] = chest | (hips & inner & (m.s < ws + 3 * p) & grow(chest, 3))
        parts['waistseam'] = hips & (m.s >= ws) & (m.s < ws + 2 * p)      # rides with the chest, fills the wedge of the joint
        parts['body'] = hips | (chest & inner & (m.s >= ws - 3 * p) & grow(hips, 3))
        pivot['chest'] = local(256, ws, wv)
        for name in ('lf', 'rf'):                                 # the shoulder armour rides on the chest, the arm swings under it
            own = parts[name]
            sh = own & (m.v < cfg['shoulder'])
            low_ = own & ~sh
            parts[name] = low_ | (sh & inner & grow(low_, 3))
            parts['sh' + name[0]] = sh | (low_ & inner & grow(sh, 3))
            pivot['sh' + name[0]] = pivot[name]

    FLAME_PARENT.clear()
    FLAME_PHASE.clear()
    for i, (cs, mask, parent) in enumerate(sorted(flames, key=lambda f: f[0])):
        name = f'fl{i}'
        base = mask & (m.v >= m.v[mask].max() - 1.6 * p)
        pivot[name] = local(float(m.u[base].mean()), float(m.s[base].mean()), float(m.v[mask].max()) + p / 2)
        parts[name] = mask | (parts[parent] & inner & grow(mask, 2))
        FLAME_PARENT[name] = parent
        FLAME_PHASE[name] = .8 * i
    PARTS[:] = [n for n in BASE_PARTS if n in parts and parts[n].any()] + list(FLAME_PARENT)

    # closed eyes: the eye voxels (black, white, the fire of the iris) turn into hide with a lid line
    v0, v1, du0, du1, s_max = cfg['eye']
    box = parts['head'] & ~inner & (m.v >= v0) & (m.v <= v1) & (du >= du0) & (du <= du1) & (m.s < s_max)
    eye = box & ((m.C.max(-1) < .12) | (m.C.min(-1) > .8) | ((m.C[..., 0] > .6) & (m.C[..., 2] < .3)))
    closed = m.C.copy()
    if eye.any():
        rest = box & ~eye
        closed[eye] = np.median(m.C[rest], axis=0) if rest.any() else S.HIDE
        zs = np.nonzero(eye)[2]
        line = eye & (np.abs(m.Z - (int(np.median(zs)) + .5)) < .7)
        closed[line] = S.INK

    CENT.clear()
    for name in PARTS:
        x, y, z = np.nonzero(parts[name])
        CENT[name] = np.stack([x - mid[0] + .5, y - mid[1] + .5, z + .5], 1).astype(np.float32)
    meshes = {}
    teeth = REC['teeth']
    for name in PARTS:
        m.fine = []
        if st == 3 and name in ('head', 'jaw') and len(teeth) == 2:
            m.fine = teeth[0] if name == 'head' else teeth[1]
        meshes[name] = k.mesh(m, V=parts[name], mid=mid, claws=[])[0]
    for seam in ('seam', 'tipseam', 'waistseam'):
        if seam in meshes:                                        # inset, so it never fights with the faces above it
            co = np.empty(len(meshes[seam].vertices) * 3, np.float32)
            meshes[seam].vertices.foreach_get('co', co)
            co = co.reshape(-1, 3)
            centre3 = (co.max(0) + co.min(0)) / 2
            meshes[seam].vertices.foreach_set('co', (centre3 + (co - centre3) * .965).astype(np.float32).ravel())
            meshes[seam].update()
    m.fine = teeth[0] if st == 3 and len(teeth) == 2 else []
    meshes['head_closed'] = k.mesh(m, V=parts['head'], col=closed, mid=mid, claws=[])[0]
    print('parts', {n: int(v.sum()) for n, v in parts.items()}, 'eye voxels', int(eye.sum()), flush=True)
    return meshes, pivot


# ─────────────────────────── poses ───────────────────────────
def osc(t, f, ph=0.0):
    return math.sin(2 * math.pi * f * t + ph)


def osc0(t, f, ph=0.0):
    """Zero at t = 0 (and at t = 1), so a clip that starts and ends at rest stays seamless."""
    return math.sin(2 * math.pi * f * t + ph) - math.sin(ph)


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
    glow = 1.0

    def add(self, name, rx=0, ry=0, rz=0, x=0, y=0, z=0):
        o = self.setdefault(name, [0.0] * 6)
        for i, val in enumerate((rx, ry, rz, x, y, z)):
            o[i] += val


def lick(P, t, amount=1.0, lean=0.0, spread=1.0):
    """Every flame leans by `lean` degrees (negative = back) and flickers; neighbours run a phase apart."""
    for n, ph in FLAME_PHASE.items():
        P.add(n, rx=lean + amount * (5.5 * osc0(t, 2, ph) + 2.5 * osc0(t, 3, 1.9 * ph + .5)),
              ry=amount * spread * 2.4 * osc0(t, 3, ph))


def life(P, t, st, amount=1.0):
    """The always-on soft motion: the flames lick one after the other, the tail sways, the glow breathes; no body bobbing."""
    lick(P, t, amount)
    P.add('head', rx=.9 * osc(t, 1), ry=.7 * osc(t, 2), rz=1.4 * osc(t, 1))
    P.add('body', rz=.5 * osc(t, 1))
    P.add('tail', rz=7.0 * osc(t, 1), rx=1.2 * osc(t, 2))
    if st == 3:                                               # weight shifts through the spine, the shoulders shrug, the head lags
        P.add('chest', rz=1.8 * osc(t, 1), ry=1.4 * osc0(t, 1, .6), rx=.8 * osc(t, 2))
        P.add('body', rz=-1.4 * osc(t, 1), ry=-1.0 * osc0(t, 1, .6))
        P.add('shl', rx=2.4 * osc0(t, 1, .4), z=.5 * osc(t, 1))
        P.add('shr', rx=-2.4 * osc0(t, 1, .4), z=-.5 * osc(t, 1))
        P.add('head', rx=1.0 * osc0(t, 2, .9), rz=-1.4 * osc0(t, 1, -.6))
        P.add('tip', rx=2.5 * osc(t, 2, .5) - 2.5 * math.sin(.5), rz=4.0 * osc(t, 1, -.8) - 4.0 * math.sin(-.8))
        P.add('mace', rx=2.0 * osc(t, 2, .4) - 2.0 * math.sin(.4), rz=2.5 * osc(t, 1))
    P.glow = 1 + .22 * amount * osc(t, 1)


def calm(st, t):
    P = Pose()
    life(P, t, st)
    P.closed = .46 < t < .53
    return P


def idle(st, t):
    P = Pose()
    u = U(st)
    life(P, t, st, .6)
    if st == 1:                      # sees its own tail flame, chases it round and round, snaps, plops down dizzy, shakes it off
        look = pulse(t, .04, .12, .50, .60)
        spin = ease(t, .20, .58)
        curl = pulse(t, .12, .22, .50, .60)
        snap = pulse(t, .36, .39, .41, .44) + pulse(t, .46, .49, .51, .54) + pulse(t, .54, .56, .57, .60)
        flop = pulse(t, .58, .64, .78, .86)
        dizzy = pulse(t, .64, .70, .80, .88)
        shake = pulse(t, .86, .89, .94, .98)
        run = pulse(t, .20, .26, .52, .58)
        P.add('root', rz=360 * spin, ry=5 * curl)
        P.add('head', rz=34 * look + 34 * curl - 6 * osc(t, 5) * dizzy, rx=-2 * look + 12 * flop - 3 * dizzy, ry=7 * osc(t, 6) * shake)
        P.add('body', rz=8 * curl, rx=4 * flop, z=-2.6 * u * flop)
        P.add('tail', rz=-40 * curl + 4 * look, rx=-10 * curl + 6 * flop)
        P.add('jaw', rx=16 * snap + 6 * look)
        for n in LEGS:
            sg = 1 if n in ('lf', 'rh') else -1
            splay = (-20 if n[1] == 'f' else 20) * flop
            P.add(n, rx=15 * sg * math.sin(2 * math.pi * 5 * t) * run + splay,
                  z=1.6 * u * max(0.0, -sg * math.sin(2 * math.pi * 5 * t)) * run)
        lick(P, t, 1.4 * (curl + flop * 0), lean=-14 * run)
        P.glow += .9 * curl
        P.closed = .72 < t < .86
    elif st == 2:                    # lowers its head, scrapes the ground like a bull, then snorts two puffs of fire
        fix = pulse(t, .03, .10, .52, .60) + pulse(t, .66, .70, .74, .78) * .7
        scrape = pulse(t, .08, .12, .38, .42)
        ph = 2 * math.pi * 3 * (t - .10)
        inh = pulse(t, .42, .52, .55, .58) + pulse(t, .62, .70, .72, .74)
        sn1 = pulse(t, .55, .58, .62, .68)
        sn2 = pulse(t, .72, .75, .79, .85)
        shake = pulse(t, .84, .88, .94, .98)
        snort = sn1 + sn2
        P.add('head', rx=18 * fix - 11 * inh + 12 * snort + 4 * math.sin(ph) * scrape, ry=8 * osc(t, 6) * shake, rz=3 * osc(t, 3) * scrape)
        P.add('body', rx=4.5 * fix - 2 * inh + 3 * snort + 3.5 * math.sin(ph) * scrape, z=-.8 * u * fix)
        P.add('tail', rx=9 * fix - 5 * snort + 5 * math.sin(ph) * scrape, rz=14 * osc(t, 3, .8) * scrape + 8 * osc(t, 4) * shake)
        P.add('jaw', rx=7 * inh + 5 * snort)
        P.add('lf', rx=46 * math.sin(ph) * scrape - 8 * scrape, z=5.0 * u * max(0.0, -math.sin(ph)) * scrape)
        P.add('rf', rx=-4 * fix)
        P.add('rh', rx=3 * scrape * math.sin(ph))
        P.add('lh', rx=-3 * scrape * math.sin(ph))
        lick(P, t, .9, lean=-10 * snort - 5 * scrape + 6 * inh, spread=1.6)
        P.glow += .8 * scrape + 1.0 * inh + 2.4 * snort
        P.closed = .40 < t < .46 or .86 < t < .90
    else:                            # stamps twice, rears up and roars, winds up and slams the mace into the ground
        st1, st2 = pulse(t, .02, .06, .08, .11), pulse(t, .12, .16, .18, .21)
        land = pulse(t, .09, .105, .115, .16) + pulse(t, .19, .205, .215, .26)
        rear = ease(t, .24, .36) * (1 - ease(t, .50, .60))
        roar = pulse(t, .30, .36, .46, .52)
        wind = pulse(t, .48, .56, .60, .66)
        slam = pulse(t, .60, T_SLAM, T_SLAM + .02, .82)
        P.add('rear', rx=-18 * rear)
        P.add('body', z=-1.3 * u * land - 1.0 * u * pulse(t, T_SLAM - .02, T_SLAM + .01, T_SLAM + .03, T_SLAM + .1),
              rx=-3 * roar + 2 * land, rz=-8 * wind + 6 * slam)
        P.add('head', rx=-10 * roar + 4 * land - 3 * wind, rz=-10 * wind + 8 * slam, ry=1.5 * osc(t, 14) * pulse(t, .36, .38, .44, .48))
        P.add('jaw', rx=34 * roar + 2 * land)
        P.add('lf', rx=-42 * st1, z=3.8 * u * st1)
        P.add('rf', rx=-42 * st2, z=3.8 * u * st2)
        P.add('lf', rx=6 * pulse(t, .20, .24, .30, .34) - 0 * rear)
        for n, a_ in (('rh', st1), ('lh', st2)):                # the hind legs take the weight in turn, push when it rears, brace for the slam
            P.add(n, rx=-9 * a_ + 10 * rear + 6 * roar + 3 * slam, z=1.8 * u * a_)
        P.add('tail', rx=SLAM[0] * wind + SLAM[1] * slam, rz=SLAM[2] * wind + SLAM[3] * slam)   # up and away, then down across
        P.add('chest', rx=-7 * roar - 4 * rear + 3 * land, ry=-3 * (st1 - st2), rz=-7 * wind + 10 * slam)     # the spine carries the moves
        P.add('body', rx=2 * rear, rz=7 * wind - 11 * slam, ry=3 * (st1 - st2))
        for sh, lift in (('shl', st1), ('shr', st2)):               # the shoulder rises with the lifting paw, both drop on landing
            P.add(sh, rx=-16 * lift + 6 * roar, z=(2.2 * lift - .9 * land + 1.2 * roar) * u)
        P.add('tip', rx=TIP[0] * wind + TIP[1] * slam, rz=TIP[2] * wind + TIP[3] * slam)
        P.add('mace', rx=-8 * wind + 14 * slam, rz=6 * wind - 8 * slam)
        lick(P, t, 1.0, lean=-6 * roar - 14 * slam, spread=1.6)
        for n, ph_ in FLAME_PHASE.items():
            P.add(n, rx=9 * osc(t, 11, ph_) * roar)
        P.glow += 2.0 * land + 1.8 * roar + 2.2 * pulse(t, T_SLAM - .02, T_SLAM + .02, T_SLAM + .05, T_SLAM + .22)
        P.closed = .22 < t < .30 or .58 < t < .70
    return P


def attack(st, t):
    P = Pose()
    u = U(st)
    life(P, t, st, .4)
    if st == 1:                      # head first into the foe with a puff of heat
        crouch = pulse(t, 0, .22, .28, .40)
        lunge = pulse(t, .28, .44, .54, .80)
        P.add('root', y=(3.0 * crouch - 10.0 * lunge) * u, z=3.5 * u * pulse(t, .30, .42, .46, .62))
        P.add('body', rx=5 * crouch + 4 * lunge)
        P.add('head', rx=-7 * crouch + 17 * lunge, y=-1.2 * lunge * u)
        P.add('jaw', rx=8 * crouch + 24 * lunge)
        P.add('tail', rx=-4 * lunge, rz=14 * osc(t, 3) * lunge)
        for n in ('lf', 'rf'):
            P.add(n, rx=26 * lunge)
        for n in ('lh', 'rh'):
            P.add(n, rx=-14 * crouch + 30 * lunge)
        lick(P, t, 1.0, lean=-16 * lunge)
        P.glow += 1.6 * lunge
        P.closed = .46 < t < .62
    elif st == 2:                    # a snapping bite, then the tail whips round
        wind = pulse(t, 0, .20, .26, .38)
        bite = pulse(t, .30, .44, .52, .70)
        whip = pulse(t, .40, .52, .56, .88)
        P.add('rear', rx=-3 * wind + 2 * bite)
        P.add('root', y=(-8.0 * bite + 1.5 * wind) * u, z=2.0 * u * pulse(t, .30, .42, .46, .60))
        P.add('body', rx=-3 * wind + 5 * bite, rz=-6 * whip)
        P.add('head', rx=-10 * wind + 20 * bite, y=-1.5 * bite * u, rz=5 * whip)
        P.add('jaw', rx=26 * wind + 6 * bite - 30 * pulse(t, .46, .50, .52, .60))
        sweep = WHIP[0] * wind + WHIP[1] * whip                   # the base of the tail hardly moves (it sits against the thighs), the tip whips
        P.add('tail', rx=-8 * wind, rz=WHIP[3] * sweep)
        P.add('tip', rx=WHIP[2] * whip, rz=(1 - WHIP[3]) * sweep)
        for n in ('lf', 'rf'):
            P.add(n, rx=22 * bite - 6 * wind)
        for n in ('lh', 'rh'):
            P.add(n, rx=-10 * wind + 14 * bite)
        lick(P, t, 1.0, lean=-18 * bite - 8 * whip)
        P.glow += 1.4 * bite + .8 * whip
        P.closed = .38 < t < .56
    else:                            # rears up, breathes in, blasts fire (the jet itself is drawn by the game)
        wind = pulse(t, 0, .22, .30, .42)
        blast = pulse(t, .34, .44, .70, .88)
        P.add('rear', rx=-12 * wind - 3 * blast)
        P.add('root', y=(-1.5 * blast) * u)
        P.add('body', rx=-3 * wind + 3 * blast, z=-.8 * u * pulse(t, 0, .12, .16, .26))
        P.add('head', rx=-12 * wind + 22 * blast + 1.4 * osc(t, 14) * pulse(t, .44, .5, .66, .72), y=-1.0 * blast * u)
        P.add('jaw', rx=14 * wind + 30 * blast)
        P.add('tail', rx=-3 * blast, rz=8 * wind - 12 * blast)
        P.add('mace', rz=6 * osc(t, 3) * blast)
        P.add('chest', rx=-6 * wind + 8 * blast, rz=2.5 * osc(t, 7) * blast)
        P.add('body', rx=3 * wind - 2 * blast)
        for sh in ('shl', 'shr'):
            P.add(sh, rx=8 * wind - 8 * blast, z=1.0 * u * wind)
        for n in ('lf', 'rf'):
            P.add(n, rx=-8 * wind + 4 * blast)
        lick(P, t, 1.2, lean=-8 * wind - 22 * blast)
        P.glow += 1.4 * wind + 2.6 * blast
        P.closed = .38 < t < .72
    return P


def hurt(st, t):
    P = Pose()
    u = U(st)
    hit = pulse(t, 0, .2, .32, .96)
    shiver = osc(t, 3) * (1 - t)
    if st == 1:                      # squeezes the eyes shut, the flames duck
        P.add('root', y=4.0 * hit * u, x=.6 * shiver * u)
        P.add('head', rx=9 * hit, rz=6 * shiver)
        P.add('tail', rz=-10 * hit)
        P.add('jaw', rx=9 * pulse(t, .05, .2, .4, .7))
        P.closed = .05 < t < .85
    elif st == 2:                    # flinches back, the flames lie flat
        P.add('root', y=5.0 * hit * u, z=1.5 * u * pulse(t, .02, .2, .3, .6), x=.6 * shiver * u)
        P.add('body', rx=-5 * hit)
        P.add('head', rx=-11 * hit, rz=8 * shiver)
        P.add('tail', rx=-3 * hit, rz=12 * shiver)
        P.add('jaw', rx=14 * pulse(t, .05, .2, .4, .7))
        P.closed = .1 < t < .7
    else:                            # only the head gives way, the armour takes the blow
        P.add('root', y=1.2 * hit * u, x=.4 * shiver * u)
        P.add('head', rz=15 * hit, ry=8 * hit, rx=5 * hit, y=1.5 * hit * u)
        P.add('jaw', rx=8 * pulse(t, .05, .2, .4, .7))
        P.add('tail', rz=6 * shiver)
        P.add('mace', rz=10 * shiver)
        P.add('chest', rz=9 * hit, rx=-5 * hit, ry=3 * shiver)
        P.add('body', rz=-4 * hit)
        for sh in ('shl', 'shr'):
            P.add(sh, rx=5 * hit, z=1.2 * u * hit)
        P.closed = .15 < t < .6
    lick(P, t, .5, lean=-18 * hit)
    P.glow = 1 + 1.6 * pulse(t, 0, .08, .16, .5)
    return P


def flee(st, t):
    P = Pose()
    u = U(st)
    a = 2 * math.pi * t
    if st == 1:                      # hasty little hops
        hop = max(0.0, math.sin(a))
        P.add('root', z=5.0 * hop * u)
        P.add('body', rx=7 * math.sin(a + 1.3))
        P.add('head', rx=-6 * math.sin(a + 1.3) - 4)
        for n in LEGS:
            front = n[1] == 'f'
            P.add(n, rx=(-30 if front else 30) * math.sin(a + (0 if front else .6)), z=2.0 * u * max(0.0, math.cos(a)))
        P.add('tail', rz=14 * math.sin(a), rx=-3)
    else:                            # scuttles away, a wave running from head to tail
        wig = 1.0 if st == 2 else .7
        for name, ph in (('lf', 0.0), ('rh', .4), ('rf', math.pi), ('lh', math.pi + .4)):
            P.add(name, rx=-30 * wig * math.sin(a + ph), z=2.6 * u * max(0.0, math.cos(a + ph)))
        P.add('body', rz=7 * wig * math.sin(a), ry=3 * math.sin(a), z=.8 * u * abs(math.sin(a)))
        P.add('head', rz=-9 * wig * math.sin(a + .5), rx=-3)
        P.add('tail', rz=8 * wig * math.sin(a - 1.4))
        P.add('tip', rz=16 * wig * math.sin(a - 1.8))
        if st == 3:
            P.add('mace', rz=10 * math.sin(a - 2.0))
            P.add('chest', rz=-6 * wig * math.sin(a + .5), ry=3 * math.sin(a))
            for sh, ph in (('shl', 0.0), ('shr', math.pi)):
                P.add(sh, rx=-12 * wig * math.sin(a + ph), z=1.0 * u * max(0.0, math.cos(a + ph)))
    lick(P, t, 1.2, lean=-26)
    P.glow = 1.3
    return P


def walk(st, t):
    """A salamander waddle: diagonal pairs, the body rolls from side to side, the tail swings against it."""
    P = Pose()
    u = U(st)
    a = 2 * math.pi * t
    swing, roll, bob = {1: (22, 1.5, 0.0), 2: (19, 1.2, 0.0), 3: (18, 1.0, 0.0)}[st]     # almost no body wobble: on the map it only flickers
    for name, ph in (('lf', 0.0), ('rh', 0.0), ('rf', math.pi), ('lh', math.pi)):
        P.add(name, rx=-swing * math.sin(a + ph), z=2.4 * u * max(0.0, math.cos(a + ph)))
    P.add('body', ry=roll * math.sin(a), rz=.8 * roll * math.sin(a), z=bob * u * abs(math.sin(a)))
    P.add('head', ry=-.7 * roll * math.sin(a), rz=-.7 * roll * math.sin(a), z=bob * u * abs(math.sin(a)))
    P.add('tail', rz=-13 * math.sin(a - .7))
    if st == 3:                                                  # a heavy stride: shoulders roll, the spine twists against the hips
        P.add('mace', rz=-6 * math.sin(a - 1.2))
        for sh, ph in (('shl', 0.0), ('shr', math.pi)):
            P.add(sh, rx=-.42 * swing * math.sin(a + ph), z=1.0 * u * max(0.0, math.cos(a + ph)))
        P.add('chest', rz=3.4 * math.sin(a), ry=2.6 * math.sin(a + .5))
        P.add('body', rz=-3.0 * math.sin(a), ry=-2.0 * math.sin(a + .5))
        P.add('head', rz=-2.2 * math.sin(a - .6), rx=1.3 * math.sin(2 * a - .4))
        P.add('tip', rz=-10 * math.sin(a - 1.5))
    lick(P, t, .8, lean=-6)
    return P


ANIMS = {'calm': calm, 'idle': idle, 'attack': attack, 'hurt': hurt, 'flee': flee, 'walk': walk}


def matrices(P, pivot):
    def mat(name, piv):
        rx, ry, rz, x, y, z = P.get(name, [0] * 6)
        r = (Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y')
             @ Matrix.Rotation(math.radians(rx), 4, 'X'))
        return Matrix.Translation(piv + Vector((x, y, z))) @ r @ Matrix.Translation(-piv)

    root = mat('root', Vector((0, 0, 0)))
    rear = root @ mat('rear', pivot['rear'])                     # rearing turns everything but the hind feet
    body = rear @ mat('body', pivot['body'])
    chest = body @ mat('chest', pivot['chest']) if 'chest' in pivot else body
    head = chest @ mat('head', pivot['head'])
    tail = body @ mat('tail', pivot['tail'])
    out = {'body': body, 'head': head, 'jaw': head @ mat('jaw', pivot['jaw']), 'tail': tail, 'seam': tail}
    if 'chest' in pivot:
        out['chest'] = out['waistseam'] = chest
        out['shl'] = chest @ mat('shl', pivot['shl'])
        out['shr'] = chest @ mat('shr', pivot['shr'])
    end = tail
    if 'tip' in pivot:
        end = tail @ mat('tip', pivot['tip'])
        out['tip'] = out['tipseam'] = end
    if 'mace' in pivot:
        out['mace'] = end @ mat('mace', pivot['mace'])
    parents = {'body': body, 'chest': chest, 'head': head, 'tail': tail, 'tip': end}
    for n, parent in FLAME_PARENT.items():
        out[n] = parents[parent] @ mat(n, pivot[n])
    for n in LEGS:                                                # the hip / shoulder joint travels with the body that carries it, the paw keeps its own pose
        carrier = body if n[1] == 'h' else chest
        hip = pivot[n]
        shift = Matrix.Translation(carrier @ hip - hip)
        out[n] = shift @ mat(n, hip)
    return out


def low(M, name):
    a = np.array(M[name], np.float32)
    return float((VERTS[name] @ a[2, :3] + a[2, 3]).min())


def settle(M, grounded, report=None):
    """Planted feet stay on the floor, and nothing ever goes below it."""
    if grounded:
        for n in LEGS:
            z = low(M, n)
            if z < 1.2:
                M[n] = Matrix.Translation((0, 0, -z)) @ M[n]
    z = min(low(M, n) for n in PARTS if n in VERTS)
    if report is not None:
        report.append(z)
    if z < 0:
        lift = Matrix.Translation((0, 0, -z))
        for n in PARTS:
            M[n] = lift @ M[n]
    return M


# ─────────────────────────── fire puffs and sparks ───────────────────────────
PUFF_COLS = [k.hexc('ffe45a'), k.hexc('ffa414'), k.hexc('f86a10'), k.hexc('b8300c')]
POOL = 24


def unit_cube(name, colour):
    verts = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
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


def rnd(i, j):
    return ((i * 7919 + j * 104729) % 1000) / 1000.0


def particles(st, clip, t, M, pivot):
    """[(position in model space, size in voxels, colour index)] of the idle fire: two nose snorts (stage 2), sparks (stage 3)."""
    out = []
    u = U(st)
    if clip != 'idle':
        return out
    if st == 2:
        mh = M['head']
        nose = pivot['nose']
        for b, tb in enumerate(T_SNORT):
            for side in (-1, 1):
                for j in range(14):
                    r1, r2, r3 = rnd(b * 2 + (side > 0), j), rnd(j, b + 3), rnd(j + 5, b + side + 9)
                    a = (t - tb - .05 * j / 14) / .13
                    if not 0 <= a < 1:
                        continue
                    f = (1.5 + 17.0 * a * (.55 + .45 * r1)) * u                    # a cone that widens and rises
                    off = Vector((side * 2.4 * u + (r2 - .5) * 2 * (.3 + 4.0 * a) * u, -f,
                                  ((r3 - .3) * (.5 + 3.4 * a) + 1.0 + 5.0 * a * a) * u))
                    size = (.7 + .9 * math.sin(math.pi * a)) * (.7 + .6 * r3) * (1 - .45 * a) * u
                    ci = 0 if a < .18 else (1 if a < .42 else (2 if a < .72 else 3))
                    out.append((mh @ (nose + off), size, ci))
    elif st == 3:
        a = (t - T_SLAM) / .18
        if 0 <= a < 1:
            hit = HIT.get(st)
            if hit is not None:
                for j in range(22):
                    ang = 2 * math.pi * (j / 22 + .1 * rnd(j, 1))
                    sp = (1.5 + 3 * rnd(j, 2)) * u                        # up rather than out: the back view has no room below
                    vz = (10 + 9 * rnd(j, 3)) * u
                    pos = hit + Vector((math.cos(ang) * sp * a, math.sin(ang) * sp * a, vz * a - 16 * u * a * a))
                    if pos.z < .5:                                        # gone once it reaches the floor
                        continue
                    out.append((pos, (1.5 - 1.0 * a) * (.7 + .6 * rnd(j, 4)) * u, 0 if a < .3 else (1 if a < .6 else 2)))
    return out


HIT = {}


# ─────────────────────────── scene ───────────────────────────
def scene(meshes, scale, st):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    objs = {}
    for name in PARTS:
        o = bpy.data.objects.new(name, meshes[name])
        sc.collection.objects.link(o)
        objs[name] = o
    pool = []
    for ci, col in enumerate(PUFF_COLS):
        me = unit_cube(f'puff{ci}', col)
        for j in range(POOL):
            o = bpy.data.objects.new(f'puff{ci}_{j}', me)
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
            o.hide_render = True
            sc.collection.objects.link(o)
            pool.append((ci, o))
    objs['_pool'] = pool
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
    GLOWS.clear()
    for name in PARTS + ['head_closed']:
        for mat in meshes[name].materials:
            for node in mat.node_tree.nodes:
                if node.type == 'MATH' and node.operation == 'MULTIPLY' and abs(node.inputs[1].default_value - .13) < 1e-6:
                    GLOWS.append(node.inputs[1])
    return objs


def frame(objs, meshes, pivot, st, view, clip, t, path, yaw=None):
    P = ANIMS[clip](st, t)
    M = settle(matrices(P, pivot), clip != 'flee')
    turn = Matrix.Rotation(math.radians(TURN[view] if yaw is None else yaw), 4, 'Z')
    objs['head'].data = meshes['head_closed' if P.closed else 'head']
    for n in PARTS:
        objs[n].matrix_world = turn @ M[n]
    for sock in GLOWS:
        sock.default_value = .13 * max(P.glow, 0)
    if clip == 'idle' and st == 3 and st not in HIT:
        M0 = settle(matrices(ANIMS['idle'](st, T_SLAM), pivot), True)
        c = M0['mace'] @ pivot['mace_c']
        HIT[st] = Vector((c.x, c.y, low(M0, 'mace') + 1.0))
    shown = {}
    for pos, size, ci in particles(st, clip, t, M, pivot):
        shown.setdefault(ci, []).append((pos, size))
    for ci, o in objs['_pool']:
        o.hide_render = True
    used = {ci: 0 for ci in range(len(PUFF_COLS))}
    for ci, o in objs['_pool']:
        items = shown.get(ci, [])
        if used[ci] < len(items):
            pos, size = items[used[ci]]
            used[ci] += 1
            o.hide_render = False
            o.matrix_world = turn @ Matrix.Translation(pos) @ Matrix.Scale(size, 4)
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
    newest = max(os.path.getmtime(os.path.join(here, n)) for n in ('salamander.py', 'salamander_anim.py'))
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
            if not still and ((ONLY and clip not in ONLY) or (not ONLY and fresh(f'{out}/{h}_{clip}.webp'))):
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


def fit(pts):
    """One camera scale per stage, fitted to the rest pose of all three views, and the extents per view."""
    ext = {}
    for view, turn in TURN.items():
        q = pts @ np.array(Matrix.Rotation(math.radians(turn), 3, 'Z'), np.float32).T
        sx, sy = q[:, 0], q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL)
        ext[view] = (float(sx.min()), float(sx.max()), float(sy.min()), float(sy.max()))
    scale = max(max((e[1] - e[0]) / .80, (e[3] - e[2]) / (.78 * FH / FW)) for e in ext.values()) * PAD.get(STAGE[0], 1.0)
    return scale, ext


def check(st, pivot, scale, ext):
    """Numeric gates without rendering: floor contact, frame margins (fraction of the frame), feet sliding."""
    print(f'--- CHECK stage {st} (scale {scale:.1f})')
    for clip, (n, _) in CLIPS.items():
        worst_z, lifts, margin, slide = 1e9, 0.0, [1e9] * 4, 0.0
        views = ('side',) if clip == 'flee' else ('front', 'back')
        feet0 = None
        for i in range(n):
            rep = []
            M = settle(matrices(ANIMS[clip](st, i / n), pivot), clip != 'flee', rep)
            worst_z = min(worst_z, rep[0])
            if rep[0] < -.01:
                lifts = max(lifts, -rep[0])
            pts = np.concatenate([(VERTS[nm] @ np.array(M[nm], np.float32)[:3, :3].T + np.array(M[nm], np.float32)[:3, 3]) for nm in PARTS])
            for view in views:
                q = pts @ np.array(Matrix.Rotation(math.radians(TURN[view]), 3, 'Z'), np.float32).T
                sx, sy = q[:, 0], q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL)
                e = ext[view]
                cx, cy_ = (e[0] + e[1]) / 2, e[2] + scale * FH / FW * (.5 - .07)
                hw, hh = scale / 2, scale * FH / FW / 2
                margin[0] = min(margin[0], (sx.min() - (cx - hw)) / scale)
                margin[1] = min(margin[1], ((cx + hw) - sx.max()) / scale)
                margin[2] = min(margin[2], ((cy_ + hh) - sy.max()) / scale)
                margin[3] = min(margin[3], (sy.min() - (cy_ - hh)) / scale)
        print(f'{clip:7s} floor-lift {lifts:5.2f}  margins L/R/top/bottom {margin[0]:+.3f} {margin[1]:+.3f} {margin[2]:+.3f} {margin[3]:+.3f}'
              + ('   <-- CUT OFF' if min(margin) < .0 else ''))
    if st == 3:
        for i in range(-2, 3):
            M = matrices(ANIMS['idle'](st, T_SLAM + i * .01), pivot)      # before settle(): a negative z would lift the whole animal
            print(f'slam t={T_SLAM + i * .01:.2f}: mace {low(M, "mace"):6.2f}  tip {low(M, "tip"):6.2f}  tail {low(M, "tail"):6.2f}  body {low(M, "body"):6.2f}')


def cells(name, M):
    a = np.array(M[name], np.float32)
    return np.round(CENT[name] @ a[:3, :3].T + a[:3, 3]).astype(np.int32)


def collide(st, pivot, limit=0):
    """Voxels of the tail chain that sit inside a leg, per clip: the part must never go through anything."""
    print(f'--- COLLISION stage {st}: tail/tip/mace voxels inside legs')
    movers = [n for n in ('tail', 'tip', 'mace') if n in CENT]
    legs = [n for n in LEGS + ('shl', 'shr') if n in CENT]

    def hit(M, mover, others):
        occ = set(map(tuple, np.concatenate([cells(n, M) for n in others if n in CENT])))
        return sum(1 for c in map(tuple, np.concatenate([cells(n, M) for n in mover if n in CENT])) if c in occ)

    base = hit(settle(matrices(ANIMS['calm'](st, 0), pivot), True), movers, legs)
    print('rest', base)
    for clip, (n, _) in CLIPS.items():
        worst = (0, 0)
        for i in range(n):
            M = settle(matrices(ANIMS[clip](st, i / n), pivot), clip != 'flee')
            h = hit(M, movers, legs)
            if h > worst[0]:
                worst = (h, i)
            if h - base > 20 and 'detail' in ARGS:
                per = {lg: hit(M, movers, [lg]) for lg in legs}
                print(f'   {clip} frame {i:2d} t={i / n:.3f}: ' + ', '.join(f'{k} {v}' for k, v in per.items() if v))
        print(f'{clip:7s} worst {worst[0] - base:5d} voxels at frame {worst[1]}/{n}' + ('   <-- THROUGH' if worst[0] - base > limit else ''))


def evaluate(st, clip, ts, pivot, scale, ext):
    """(tail voxels inside legs beyond the rest pose, smallest frame margin, floor lift) over the times ts."""
    movers = [n for n in ('tail', 'tip', 'mace') if n in CENT]
    legs = [n for n in LEGS + ('shl', 'shr') if n in CENT]
    rest = settle(matrices(ANIMS['calm'](st, 0), pivot), True)
    occ0 = set(map(tuple, np.concatenate([cells(n, rest) for n in legs])))
    base = sum(1 for c in map(tuple, np.concatenate([cells(n, rest) for n in movers])) if c in occ0)
    worst, margin, lift = 0, 9.0, 0.0
    for t in ts:
        rep = []
        M = settle(matrices(ANIMS[clip](st, t), pivot), True, rep)
        lift = max(lift, -rep[0]) if rep[0] < 0 else lift
        occ = set(map(tuple, np.concatenate([cells(n, M) for n in legs])))
        worst = max(worst, sum(1 for c in map(tuple, np.concatenate([cells(n, M) for n in movers])) if c in occ) - base)
        pts = np.concatenate([(VERTS[nm] @ np.array(M[nm], np.float32)[:3, :3].T + np.array(M[nm], np.float32)[:3, 3]) for nm in PARTS])
        for view in ('front', 'back'):
            q = pts @ np.array(Matrix.Rotation(math.radians(TURN[view]), 3, 'Z'), np.float32).T
            sx, sy = q[:, 0], q[:, 2] * math.cos(EL) + q[:, 1] * math.sin(EL)
            e = ext[view]
            cx, cy_ = (e[0] + e[1]) / 2, e[2] + scale * FH / FW * (.5 - .07)
            hw, hh = scale / 2, scale * FH / FW / 2
            margin = min(margin, (sx.min() - (cx - hw)) / scale, ((cx + hw) - sx.max()) / scale, ((cy_ + hh) - sy.max()) / scale, (sy.min() - (cy_ - hh)) / scale)
    return worst, margin, lift


def tune_slam(pivot, scale, ext):
    """Grid search: the slam (stage 3) / the whip (stage 2) must swing through free air, stay in the frame and keep the floor."""
    if len(sys.argv) and 'stage2' in ARGS:
        res = []
        for rz in (-40, -55, -74, -90):
            for rx in (0, 25, 45):
                for frac in (0.0, .1, .25):
                    for wind in (34, 15, 0):
                        WHIP[0], WHIP[1], WHIP[2], WHIP[3] = wind, rz, rx, frac
                        w, m, l = evaluate(2, 'attack', [i / 26 for i in range(3, 22)], pivot, scale, ext)
                        res.append((w, round(-float(m), 3), round(l, 2), rz, rx, frac, wind))
        print('WHIP (collisions, -margin, lift, rz, rx):', sorted(res)[:12])
        return
    t_hit = T_SLAM + .015
    res = []
    for rz in (30, 35, 40):
        for tip_rz in (0, 10):
            for tail_rx in (-12, -16, -20, -24):
                for tip_rx in (-65, -70, -75):
                    SLAM[1], SLAM[2], SLAM[3], TIP[1], TIP[3] = tail_rx, -30, rz, tip_rx, tip_rz
                    w, m, l = evaluate(3, 'idle', [.50, .54, .58, .62, .65, .67, .70, .73, .76, .80], pivot, scale, ext)
                    M = matrices(ANIMS['idle'](3, t_hit), pivot)
                    res.append((w, -round(float(m), 3), round(l, 2), round(float(low(M, 'mace')), 2), rz, tip_rz, tail_rx, tip_rx))
    print('SLAM best by collisions (collisions, -margin, lift, mace z, rz, tip rz, tail rx, wind rz):', sorted(res)[:8])
    print('SLAM touching floor', [r for r in sorted(res) if -.3 <= r[3] <= 2.5][:8])


def parse_poses(spec):
    out = []
    for item in spec.split(','):
        clip, view, t = item.split(':')
        out.append((view, clip, float(t)))
    return out


def main():
    stages = [int(a) for a in (ARGS[1] if len(ARGS) > 1 else '1,2,3').split(',')]
    for st in stages:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        meshes, pivot = build(st)
        STAGE[0] = st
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
        scale, ext = fit(body_points())
        if 'collide' in ARGS:
            collide(st, pivot)
            continue
        if 'tune' in ARGS:
            tune_slam(pivot, *fit(body_points()))
            continue
        if 'check' in ARGS:
            check(st, pivot, scale, ext)
            continue
        objs = scene(meshes, scale, st)
        cam = bpy.context.scene.camera
        fwd = Vector((0, math.cos(EL), -math.sin(EL)))
        up = Vector((0, math.sin(EL), math.cos(EL)))

        def aim(view):                                      # feet on the same line in every view
            e = ext[view]
            cx, cy_ = (e[0] + e[1]) / 2, e[2] + scale * FH / FW * (.5 - .07)
            cam.location = Vector((cx, 0, 0)) + up * cy_ - fwd * 900

        tmp = f'{out}/_frame.png'
        custom = [a for a in ARGS if a.startswith('pose=')]
        if 'still' in ARGS or custom:
            if custom:
                poses = parse_poses(custom[0][5:])
            else:
                key = {1: (.16, .40, .64), 2: (.22, .50, .76), 3: (.10, .40, .66)}[st]
                poses = (('front', 'calm', 0), ('back', 'calm', 0), ('front', 'calm', .5),
                         ('front', 'idle', key[0]), ('front', 'idle', key[1]), ('front', 'idle', key[2]),
                         ('front', 'attack', .24), ('front', 'attack', .50), ('front', 'hurt', .25),
                         ('side', 'flee', .2), ('side', 'flee', .7), ('front', 'walk', .25))
            shots = []
            for view, clip, t in poses:
                aim(view)
                shots.append(frame(objs, meshes, pivot, st, view, clip, t, tmp))
            save_sheet(f'{out}/{"pose" if custom else "still"}.png', shots)
        else:
            for view, clips in (('side', ('flee',)), ('front', ('calm', 'idle', 'attack', 'hurt')),
                                ('back', ('calm', 'idle', 'attack', 'hurt'))):
                aim(view)
                for clip in clips:
                    if (ONLY and clip not in ONLY) or (not ONLY and fresh(f'{out}/{view}_{clip}.webp')):
                        continue
                    n = CLIPS[clip][0]
                    frames = [frame(objs, meshes, pivot, st, view, clip, i / n, tmp) for i in range(n)]
                    save_sheet(f'{out}/{view}_{clip}.webp', frames)
                    print(f'BAKED s{st - 1} {view}_{clip} ({n} frames)', flush=True)
        if os.path.exists(tmp):
            os.remove(tmp)


main()
