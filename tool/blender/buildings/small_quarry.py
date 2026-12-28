"""The Stonemason's yard (Steinmetz / Steinlager), after the user's concept pictures
(2026-12-14): the ONLY stone camp of era I (the large camp is gone). 4 x 4 tiles.

The mason's house is an L of two half-timbered wings (stone ground floor with round
arches onto the courtyard, tile roofs with a dormer each, one chimney) in the north and
west. The courtyard between them is closed by a wooden rail fence on the south and east,
the gate in the south fence faces the door. It holds the working yard: two grindstones,
two wheelbarrows, a rubble heap, a barrel. The open plank-roofed block store (the
"Unterstand") stands in the south-west corner, a stone-walled crane corner in the
north-east.

Layout (x east, y north; the camera looks from +x/-y):

      west wing (tall, along y) + north wing (along x), crane corner NE
      block store (SW), courtyard with grindstones / barrows / rubble
                       gate in the south fence, cobbled path to the door

Moving parts: the crane load bobs, plants sway, windows and lantern glow by themselves.
"""
import math
import random

from fw_kit import *  # noqa: F401,F403
from camp_kit import *  # noqa: F401,F403
import fw_kit as F
import civic_kit as C
import era1_common as E
import town_kit as T
from buildings.small_wood_camp import open_wing, fence, gate_leaf

ID = 'small_quarry'
W, H = 4, 4
ENTRANCE = ('s', 2)                 # the gate in the south fence, x = 0.5
CHIMNEY = (-0.2, 1.45, G + 2.0)     # z set by build() from the real ridge
HEADROOM = 1.0                       # minimum only: the frame grows to hold the model; higher values only shipped an empty band (2026-12-25)
# cells the monsters may walk (grid x from the west, y from the NORTH): the gate up to the door
WALKWAY_TO = [(2, 3), (2, 2), (2, 1), (1, 3), (1, 2)]

# the L: west wing along y, north wing along x
WX0, WX1, WY0, WY1 = -2.0, -0.8, 0.0, 2.0
FY0 = -1.5                          # the crane foundation south of the west wing
NX0, NX1, NY0, NY1 = -0.68, 0.6, 0.8, 2.0
DOOR_X = 0.2                        # the house door (the path bends to it from the gate)


def arch_opening(M, face, fixed, a, w=0.5, h=0.46):
    """A round-arched bay in the stone ground floor: a dark opening whose top is a true
    half circle (built from thin vertical slices), a stone surround of the same shape, a
    keystone."""
    P, D = F.P, F.D
    r = w / 2
    hs = h - r                                  # the straight part under the half circle
    n = 9
    dw = w / n
    for k in range(n):
        u = -r + (k + 0.5) * dw
        top = hs + math.sqrt(max(r * r - u * u, 0.0))
        sr = r + 0.07
        stop = hs + math.sqrt(max(sr * sr - u * u, 0.0)) if abs(u) < sr else hs
        F.rbox(P(face, fixed, a + u, G + stop / 2, 0.012), D(face, dw + 0.05, 0.07, stop), (0, 0, 0), M['stone_dk'], bevel=0)
        F.rbox(P(face, fixed, a + u, G + top / 2, 0.045), D(face, dw + 0.05, 0.09, top), (0, 0, 0), M['dark'], bevel=0)
    for s in (-1, 1):
        F.rbox(P(face, fixed, a + s * (r + 0.05), G + hs / 2, 0.02), D(face, 0.07, 0.05, hs), (0, 0, 0), M['stone_dk'], bevel=0.003)
    F.rbox(P(face, fixed, a, G + h + 0.07, 0.04), D(face, 0.07, 0.05, 0.08), (0, 0, 0), M['stone'], bevel=0.003)


def work_in_arch(M, x, y, rot):
    """A trestle with a block being dressed, standing at the foot of an open arch."""
    stone_block(M, x, y, G, (0.2, 0.17, 0.13), rot)
    F.rbox((x, y, G + 0.145), (0.1, 0.03, 0.025), (0, 0, rot + 0.5), M['iron'], bevel=0)


def stone_wall(M, pts, h=0.34, t=0.14):
    """A low dry-stone wall along a polyline: a dark plinth, light courses, a cap."""
    for i in range(len(pts) - 1):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        L = math.hypot(xb - xa, yb - ya)
        rot = math.atan2(yb - ya, xb - xa)
        c = ((xa + xb) / 2, (ya + yb) / 2)
        F.rbox((c[0], c[1], G + 0.04), (L + t, t + 0.03, 0.08), (0, 0, rot), M['stone_dk'], bevel=0.008)
        F.rbox((c[0], c[1], G + 0.08 + (h - 0.14) / 2), (L + t, t, h - 0.14), (0, 0, rot), M['stone'], bevel=0.008)
        F.rbox((c[0], c[1], G + h - 0.03), (L + t + 0.02, t + 0.04, 0.06), (0, 0, rot), M['rock_cut'], bevel=0.008)


def grindstone(M, x, y, rot=0.0):
    """A round grindstone in a timber trestle, a trough underneath."""
    c, s = math.cos(rot), math.sin(rot)
    ax = (-s, c, 0)
    R = 0.2
    zc = G + 0.25
    for f in (-1, 1):
        for g in (-1, 1):
            px, py = x + c * g * 0.1 - s * f * 0.09, y + s * g * 0.1 + c * f * 0.09
            F.beam((px, py, G), (x - s * f * 0.09, y + c * f * 0.09, zc), 0.025, M['timber'])
    F.beam((x - s * 0.1, y + c * 0.1, zc), (x + s * 0.1, y - c * 0.1, zc), 0.022, M['iron'])
    disc(M, (x, y, zc), ax, R, 0.07, 'rock_cut')
    disc(M, (x, y, zc), ax, R * 0.3, 0.085, 'iron')
    F.rbox((x + c * 0.02, y + s * 0.02, G + 0.045), (0.22, 0.12, 0.05), (0, 0, rot), M['planks'], bevel=0.004)


def rubble(M, cx, cy, rx, ry, n, seed):
    """A heap of broken stones, highest in the middle."""
    rnd = random.Random(seed)
    for _ in range(n):
        a = rnd.uniform(0, math.tau)
        d = math.sqrt(rnd.random())
        x, y = cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d
        z = G + 0.07 * (1 - d) * 2.2 + 0.03
        r = rnd.uniform(0.045, 0.085)
        F.ellipsoid(x, y, z, r, r * rnd.uniform(0.7, 1.1), r * rnd.uniform(0.6, 0.9),
                    M['rock' if rnd.random() < 0.65 else 'rock_cut'], seg=8, rings=5)


def crane_big(M, x, y, z0):
    """A heavy timber crane bolted to the platform: a sill frame with four knee braces, a
    thick post, a long jib with a strut, a counter-arm with a stone weight, a bobbing
    hoist with a block hanging from it."""
    tm, ir = M['timber'], M['iron']
    for (ax, ay, bx, by) in ((-0.26, 0, 0.26, 0), (0, -0.26, 0, 0.26)):          # the sill cross
        F.beam((x + ax, y + ay, z0 + 0.05), (x + bx, y + by, z0 + 0.05), 0.055, tm)
    for (dx, dy) in ((0.26, 0), (-0.26, 0), (0, 0.26), (0, -0.26)):               # knee braces
        F.beam((x + dx, y + dy, z0 + 0.05), (x, y, z0 + 0.55), 0.04, tm)
        F.box(x + dx, y + dy, z0 + 0.04, 0.09, 0.09, 0.02, ir, bevel=0.003)       # bolt plates on the deck
    F.beam((x, y, z0), (x, y, z0 + 1.5), 0.095, tm)                               # the post
    for z in (0.3, 0.8, 1.25):
        F.box(x, y, z0 + z, 0.15, 0.15, 0.03, ir, bevel=0.003)                    # iron bands
    tip = (x + 1.05, y, z0 + 1.62)
    F.beam((x, y, z0 + 1.42), tip, 0.065, tm)                                      # the jib
    F.beam((x, y, z0 + 0.85), (x + 0.55, y, z0 + 1.52), 0.045, tm)                 # its strut
    F.beam((x, y, z0 + 1.45), (x - 0.38, y, z0 + 1.5), 0.06, tm)                   # the counter-arm
    # the stone weight HANGS under the arm on two iron straps (user review 2026-12-23 pin 3: the block
    # used to swallow the arm's end): straps run from the block's top into the arm's underside
    wx_ = x - 0.3
    stone_block(M, wx_, y, z0 + 1.2, (0.16, 0.14, 0.14), 0.0)
    for dxx in (-0.05, 0.05):
        za = z0 + 1.45 + 0.05 * (0.3 - dxx) / 0.38 - 0.02                         # just inside the arm's underside
        F.beam((wx_ + dxx, y, z0 + 1.33), (wx_ + dxx, y, za), 0.018, ir, bevel=0)
    F.beam((x, y, z0 + 1.5), (x, y, z0 + 1.6), 0.05, tm)
    with F.anim('hoist_rope', 'frameRope', pivot=tip, amp=0.1, period=9.0, extra=(0, 1)):
        F.beam(tip, (tip[0], tip[1], z0 + 0.55), 0.016, ir, bevel=0)
    with F.anim('hoist', 'frameLoad', pivot=tip, amp=0.1, period=9.0, extra=(0, 1)):
        F.box(tip[0], tip[1], z0 + 0.5, 0.06, 0.06, 0.05, ir, bevel=0.003)
        stone_block(M, tip[0], tip[1], z0 + 0.32, (0.24, 0.18, 0.18), 0.3)


def stone_works(M):
    """What makes it read as a stone yard: a stepped rock face with drill holes and wedge
    marks, a sawing table with a slab, a column on trestles, stacked dressed slabs."""
    rk, rc, dk = M['rock'], M['rock_cut'], M['stone_dk']
    for t_, (x0_, x1_, y0_, y1_, ncourse) in enumerate(((1.15, 1.65, -0.98, -0.02, 2), (1.31, 1.65, -0.9, -0.1, 4), (1.42, 1.66, -0.76, -0.14, 6))):
        hh_ = 0.105
        for c_ in range(ncourse):
            course(M, x0_, x1_, y0_, y1_, G + c_ * hh_, hh_, seed=10 * t_ + c_, off=-0.1 * (c_ % 2))
    for yy in (-0.75, -0.6, -0.45, -0.3, -0.15):                       # wedge/drill marks on the cut face
        F.box(1.42, yy, G + 0.52, 0.03, 0.035, 0.05, dk, bevel=0)
        F.box(1.31, yy, G + 0.29, 0.03, 0.035, 0.05, dk, bevel=0)
    stone_block(M, 0.95, -0.2, G, (0.3, 0.22, 0.16), 0.2)              # blocks split off the face
    stone_block(M, 0.95, -0.85, G, (0.26, 0.2, 0.14), -0.3)
    statue_on_pedestal(M, -0.42, 0.3)                                  # the finished piece on show, in the corner where the two houses meet
    # a half-carved column lying on two blocks
    for dy in (-0.14, 0.14):
        stone_block(M, 0.0, -0.95 + dy, G, (0.14, 0.12, 0.08), 0)
    disc(M, (0.0, -0.95, G + 0.15), (0, 1, 0), 0.075, 0.5, 'stone')
    disc(M, (0.0, -0.78, G + 0.15), (0, 1, 0), 0.095, 0.06, 'rock_cut')
    # stacked dressed slabs, tidy
    for i in range(5):
        F.rbox((-0.62, -1.4, G + 0.025 + i * 0.05), (0.36 - 0.01 * (i % 2), 0.24, 0.05), (0, 0, 0.04 * (i % 3)), M['stone' if i % 2 else 'rock_cut'], bevel=0.004)
    F.box(-0.62, -1.4, G + 0.27, 0.3, 0.05, 0.02, M['timber'], bevel=0)


def pile(M, cx, cy, nx, ny, nz, s=(0.26, 0.2, 0.14), seed=0, z=None):
    """A tidy pile of dressed blocks: every layer on two timber battens, the blocks in mixed
    stone with small gaps and slight offsets."""
    rnd = random.Random(seed)
    z0 = G if z is None else z
    for k in range(nz):
        zk = z0 + k * s[2]
        F.box(cx, cy, zk, nx * (s[0] + 0.024) - 0.06, ny * (s[1] + 0.024) - 0.06, s[2], M['rock_cut'], bevel=0)
        for i in range(nx):
            for j in range(ny):
                px = cx + (i - (nx - 1) / 2) * (s[0] + 0.024)
                py = cy + (j - (ny - 1) / 2) * (s[1] + 0.024)
                h = s[2]
                mat = 'rock_cut'
                F.rbox((px, py, zk + h / 2), (s[0], s[1], h), (0, 0, 0), M[mat], bevel=0.004)


def course(M, x0, x1, y0, y1, z, h, seed, off):
    """One running-bond course of ashlar along y, a dark core behind so the joints read."""
    rnd = random.Random(seed)
    F.box((x0 + x1) / 2, (y0 + y1) / 2, z, x1 - x0 - 0.1, y1 - y0 - 0.06, h, M['rock_cut'], bevel=0)   # recessed: only the deep joints show it
    y = y0 + off
    while y < y1 - 0.02:
        ln = rnd.uniform(0.13, 0.24)
        ya, yb = max(y0, y), min(y1, y + ln)
        if yb - ya > 0.05:
            mat = 'rock_cut'
            F.rbox(((x0 + x1) / 2, (ya + yb) / 2, z + h / 2), (x1 - x0, yb - ya - 0.024, h - 0.024), (0, 0, 0), M[mat], bevel=0.004)
        y += ln


def stored(M, x, y, kind, rot=0.0, z=None):
    """Material and tools kept in an opening."""
    z0 = G if z is None else z
    if kind == 'col':                                   # a standing column with base and capital
        disc(M, (x, y, z0 + 0.17), (0, 0, 1), 0.06, 0.34, 'rock_cut')
        F.rbox((x, y, z0 + 0.02), (0.15, 0.15, 0.04), (0, 0, rot), M['rock_cut'], bevel=0.005)
        F.rbox((x, y, z0 + 0.36), (0.14, 0.14, 0.04), (0, 0, rot), M['rock_cut'], bevel=0.005)
    elif kind == 'lying':                               # a drum lying on two blocks
        c, sn = math.cos(rot), math.sin(rot)
        for g in (-1, 1):
            F.rbox((x + g * 0.12 * c, y + g * 0.12 * sn, z0 + 0.03), (0.07, 0.07, 0.06), (0, 0, rot), M['rock_cut'], bevel=0.004)
        disc(M, (x, y, z0 + 0.12), (c, sn, 0), 0.055, 0.34, 'rock_cut')
    elif kind == 'quader':                              # two squared blocks, one on the other
        stone_block(M, x, y, z0, (0.22, 0.17, 0.11), rot)
        stone_block(M, x + 0.01, y, z0 + 0.11, (0.18, 0.15, 0.1), rot + 0.1)
    elif kind == 'tools':                               # pick, crowbar, mallet and chisels on a block
        stone_block(M, x, y, z0, (0.2, 0.15, 0.08), rot)
        F.rbox((x, y, z0 + 0.1), (0.09, 0.016, 0.016), (0, 0, rot + 0.4), M['timber'], bevel=0)
        F.rbox((x + 0.06, y, z0 + 0.1), (0.035, 0.03, 0.035), (0, 0, rot + 0.4), M['iron'], bevel=0)
        F.rbox((x - 0.04, y + 0.045, z0 + 0.085), (0.07, 0.012, 0.012), (0, 0, rot - 0.3), M['iron'], bevel=0)
        F.beam((x + 0.12, y - 0.1, z0), (x + 0.2, y - 0.1, z0 + 0.34), 0.012, M['iron'], bevel=0)
        F.beam((x + 0.2, y - 0.14, z0), (x + 0.26, y - 0.14, z0 + 0.3), 0.014, M['timber'], bevel=0)
        F.rbox((x + 0.26, y - 0.14, z0 + 0.31), (0.012, 0.1, 0.02), (0, 0, 0), M['iron'], bevel=0)


def arch_door_at(M, face, fixed, a, w, h, zb, frame=True):
    """The house door (stone surround with a stepped arch, double plank leaf, straps, two steps)
    standing on a floor at height zb."""
    P, D = F.P, F.D
    for s in ((-1, 1) if frame else ()):
        F.rbox(P(face, fixed, a + s * (w / 2 + 0.035), zb + h / 2, 0.022), D(face, 0.07, 0.05, h + 0.02), (0, 0, 0), M['stone_dk'], bevel=0.003)
    for i, (ww, hh) in enumerate(((w + 0.14, 0.05), (w + 0.04, 0.045), (w - 0.1, 0.04)) if frame else ()):
        F.rbox(P(face, fixed, a, zb + h + 0.02 + i * 0.045, 0.022 + 0.004 * i), D(face, ww, 0.05, hh), (0, 0, 0), M['stone_dk'], bevel=0.003)
    if frame:
        F.rbox(P(face, fixed, a, zb + h + 0.08, 0.04), D(face, 0.07, 0.05, 0.09), (0, 0, 0), M['stone'], bevel=0.003)
    for s in (-1, 1):
        F.rbox(P(face, fixed, a + s * (w / 4 + 0.003), zb + h / 2, 0.034), D(face, w / 2 - 0.006, 0.03, h), (0, 0, 0), M['planks'], bevel=0.003)
    F.rbox(P(face, fixed, a, zb + h / 2, 0.052), D(face, 0.02, 0.02, h), (0, 0, 0), M['timber'], bevel=0)
    for z in (0.28, 0.72):
        F.rbox(P(face, fixed, a, zb + h * z, 0.056), D(face, w - 0.03, 0.02, 0.022), (0, 0, 0), M['iron'], bevel=0)
    F.rbox(P(face, fixed, a, zb + 0.015, 0.07), D(face, w + 0.2, 0.14, 0.03), (0, 0, 0), M['stone'], bevel=0.004)
    F.rbox(P(face, fixed, a, zb + 0.015, 0.15), D(face, w + 0.32, 0.10, 0.03), (0, 0, 0), M['stone'], bevel=0.004)


def chimney_stone(M, x, y, zb, h):
    """A stone chimney with NO tile-coloured parts: a collar sunk into the roof, the shaft, a
    dark cap with a soot-black flue and two small stone pots."""
    F.box(x, y, zb, 0.32, 0.32, 0.58, M['stone'], bevel=0.01)                 # collar, covering the ridge cap
    F.box(x, y, zb + 0.5, 0.22, 0.22, h - 0.5, M['stone'], bevel=0.01)       # shaft
    F.box(x, y, zb + h - 0.02, 0.28, 0.28, 0.05, M['stone_dk'], bevel=0.008)  # cap
    F.box(x, y, zb + h + 0.02, 0.18, 0.18, 0.02, M['iron'], bevel=0)         # the flue
    for dx in (-0.05, 0.05):
        F.box(x + dx, y, zb + h + 0.03, 0.05, 0.05, 0.09, M['stone_dk'], bevel=0.004)


def statue_on_pedestal(M, x, y):
    """The mason's finished piece on show: a robed master mason, a third larger than life, on a
    stepped pedestal with a guild plaque. Robe with folds and a hem, belt, sleeves, a hood with a
    beard; the raised hand holds a mallet, the lowered one a chisel. Faces the yard (south-east)."""
    rc, st, dk, ir = M['rock_cut'], M['stone'], M['stone_dk'], M['iron']
    F.box(x, y, G, 0.44, 0.44, 0.05, dk, bevel=0.006)                         # foot slab
    F.box(x, y, G + 0.05, 0.36, 0.36, 0.2, st, bevel=0.006)                   # the die
    F.box(x, y, G + 0.25, 0.42, 0.42, 0.035, rc, bevel=0.004)                 # cornice
    F.box(x, y, G + 0.285, 0.32, 0.32, 0.04, st, bevel=0.004)                 # top step
    F.box(x - 0.015, y - 0.185, G + 0.15, 0.17, 0.03, 0.1, M['gold'], bevel=0.003)   # the guild plaque
    F.box(x - 0.015, y - 0.2, G + 0.18, 0.1, 0.02, 0.025, ir, bevel=0)        # chisel + mallet mark
    F.box(x - 0.015, y - 0.2, G + 0.135, 0.07, 0.02, 0.025, ir, bevel=0)
    # the piece itself: a monster in white stone, sitting upright with folded wings, horns and a
    # curled tail, looking out towards the gate
    K = 1.3
    rot = -math.pi / 4
    c, sn = math.cos(rot), math.sin(rot)
    z0 = G + 0.325
    def at(f, l):
        return (x + K * (c * f - sn * l), y + K * (sn * f + c * l))
    def ell(f, l, z, rx, ry, rz):
        p = at(f, l)
        F.ellipsoid(p[0], p[1], z0 + K * z, K * rx, K * ry, K * rz, rc, seg=12, rings=8)
    def bm(f1, l1, z1, f2, l2, z2, t):
        p, q = at(f1, l1), at(f2, l2)
        F.beam((p[0], p[1], z0 + K * z1), (q[0], q[1], z0 + K * z2), K * t, rc, bevel=0)
    ell(0.0, 0.0, 0.13, 0.1, 0.085, 0.095)                      # body
    for l_ in (-0.07, 0.07):
        ell(-0.05, l_, 0.075, 0.06, 0.045, 0.06)                # haunches
        bm(0.08, l_ * 0.6, 0.17, 0.09, l_ * 0.6, 0.0, 0.032)    # front legs
        bm(0.09, l_ * 0.6, 0.012, 0.13, l_ * 0.6, 0.012, 0.03)  # paws
    ell(0.09, 0.0, 0.24, 0.05, 0.05, 0.085)                     # neck
    ell(0.13, 0.0, 0.34, 0.065, 0.05, 0.045)                    # head
    ell(0.2, 0.0, 0.32, 0.045, 0.034, 0.028)                    # snout
    for l_ in (-1, 1):
        bm(0.11, l_ * 0.03, 0.37, 0.05, l_ * 0.055, 0.47, 0.02)  # horns
        bm(0.0, l_ * 0.06, 0.17, -0.1, l_ * 0.13, 0.4, 0.022)    # wing spars
        bm(0.0, l_ * 0.06, 0.17, -0.12, l_ * 0.1, 0.12, 0.018)
        ell(-0.08, l_ * 0.115, 0.25, 0.055, 0.012, 0.1)          # wing membranes
    for (f_, l_, z_, r_) in ((-0.14, 0.03, 0.06, 0.04), (-0.2, 0.09, 0.045, 0.032), (-0.23, 0.15, 0.04, 0.026), (-0.2, 0.2, 0.05, 0.02)):
        ell(f_, l_, z_, r_, r_, r_)                              # the curled tail
    # at the foot of the pedestal: the block it was cut from, chips, a chisel
    stone_block(M, x + 0.44, y + 0.02, G, (0.2, 0.16, 0.12), 0.4)
    F.rbox((x + 0.36, y - 0.22, G + 0.02), (0.1, 0.02, 0.02), (0, 0, 0.5), ir, bevel=0)


def build():
    random.seed(41)
    M = mats()
    C.vivid(M)
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)

    # ── the L-shaped house ───────────────────────────────────────────────────────────────
    global CHIMNEY
    T.PITCH = 44.0
    SU = [(f, 0.0, 99.0) for f in 'nsew']
    BH = T.BASE_H
    DA = -1.4                                                 # the door on the platform
    ridge_w = T.wing(M, WX0, WX1, WY0, WY1, 'y', passage=(0.435, 0.54, 0.46), tall=1.0, wstep=0.8, jstep=0.2, oh=0.12, win_dz=0.4,
           dormers=[], dormer_drop=0.0, dormer_back=0.3, plinth_pad=0.0,
           jskip_e=[(NY0 - 0.05, WY1 + 0.05)], snap_wins=True, extra_holes=[('s', DA, 0.22)],
           skip=[('e', (NY0 + NY1) / 2, (NY1 - NY0) / 2 + 0.1), ('s', DA, 0.4)], skip_up=SU)
    ridge = T.wing(M, NX0, NX1, NY0, NY1, 'x', doors=[('s', DOOR_X, 0.26, 0.44)], passage_y=(-0.28, 0.5, 0.46), tall=0.5, oe=0.0, plinth_pad=0.0,
                   wstep=0.8, jstep=0.2, oh=0.12, win_dz=0.4,
                   dormers=[], dormer_drop=0.2, dormer_back=0.35, snap_wins=True, jskip_w=[(NY0 - 0.2, NY1 + 0.2)],
                   skip=[('w', (NY0 + NY1) / 2, (NY1 - NY0) / 2 + 0.1), ('e', (NY0 + NY1) / 2, 0.7)], skip_up=SU)
    F.gable_roof(M, NX1 + 0.07, (NY0 + NY1) / 2, G + BH + F.on_grid(0.5), 0.14, F.on_grid(NY1) - F.on_grid(NY0), 'x', M['roof'], oh=0.12, oe=0.0, pitch=44.0)   # the roof reaches out over the store
    # the passages are closed at the back: the outer wall runs through unbroken
    F.box(WX0 + 0.16, 0.435, G + 0.08, 0.12, 0.56, 0.46 - 0.06, M['stone'], bevel=0.008)
    F.box(-0.28, NY1 - 0.16, G + 0.08, 0.5, 0.12, 0.46 - 0.06, M['stone'], bevel=0.008)
    work_in_arch(M, WX1 + 0.12, 0.435, 0.0)
    work_in_arch(M, -0.28, NY0 - 0.1, 1.57)
    chimney_stone(M, -0.2, 1.45, ridge - 0.45, 0.8)
    chim_top = ridge - 0.45 + 0.8 + 0.13
    chimney_stone(M, -1.4, 0.45, ridge_w - 0.45, 0.8)                # the big house gets one too

    # the roofs of the two houses meet cleanly: the north wing starts beyond the big roof's overhang;
    # the slot between the walls is closed with plaster, the bases run into each other
    F.box(-0.74, 1.4, G + BH, 0.12, 1.2, 0.5, M['plaster'], bevel=0)
    fya, fyb = F.on_grid(NY0) + 0.1, F.on_grid(NY1) - 0.1
    F.box(-0.74, (fya + fyb) / 2, G, 0.4, fyb - fya, BH, M['stone'], bevel=0.008)
    F.box(-0.74, (fya + fyb) / 2, G, 0.4, fyb - fya, 0.08, M['stone_dk'], bevel=0.006)

    # ── the crane foundation south of the west wing: HOLLOW, one big hall with the passage
    #    through the wing, a deck on top with the crane, the stair on its east side ─────────
    fx0, fx1, fy0, fy1 = F.on_grid(WX0) + 0.1, F.on_grid(WX1) - 0.1, FY0, WY0 + 0.15       # on the same voxel grid as the house base: no 1-voxel step
    ph = 0.46
    xm, ym = (fx0 + fx1) / 2, (fy0 + fy1) / 2
    F.box(xm, ym, G, fx1 - fx0, fy1 - fy0, 0.08, M['stone_dk'], bevel=0.01)     # plinth: flush with the walls, like the house's
    F.box(fx0 + 0.07, ym, G + 0.08, 0.14, fy1 - fy0, BH - 0.08, M['stone'], bevel=0.01)     # west wall
    F.box(xm, fy0 + 0.07, G + 0.08, fx1 - fx0, 0.14, BH - 0.08, M['stone'], bevel=0.01)      # south wall
    F.box(xm, ym, G + ph, fx1 - fx0, fy1 - fy0, BH - ph, M['stone'], bevel=0.008)             # the deck slab
    # the opening under the deck: the SAME stepped round arches as the house passages
    # (0.54 wide, springing 0.22 below the lintel), spread evenly over the whole length
    nb_, pw_ = 2, 0.54
    gap_ = ((0.9 - fy0) - (nb_ + 1) * pw_) / (nb_ + 2)       # one facade: the hall's two arches and the house passage, evenly spread
    edges = [fy0]
    for i in range(nb_):
        ya = fy0 + gap_ * (i + 1) + pw_ * i
        edges += [ya, ya + pw_]
        for st in range(4):
            e = 0.035 * (st + 1)
            for ys_, sg in ((ya, 1), (ya + pw_, -1)):
                F.box(fx1 - 0.07, ys_ + sg * e / 2, G + ph - 0.24 + 0.06 * st, 0.14, e, 0.06, M['stone'], bevel=0.004)
    edges.append(fy1)
    for k in range(0, len(edges), 2):
        ya, yb = edges[k], edges[k + 1]
        if k > 0:
            F.box(fx1 - 0.07, (ya + yb) / 2, G + 0.08, 0.14, yb - ya, ph - 0.08, M['stone'], bevel=0.01)
    nx_, ny_ = 4, 6                                                                           # a flagstone deck, flush with the house base
    tx, ty = (fx1 - fx0) / nx_, (fy1 - fy0) / ny_
    for i in range(nx_):
        for j in range(ny_):
            F.box(fx0 + (i + 0.5) * tx, fy0 + (j + 0.5) * ty, G + BH, tx - 0.012, ty - 0.012, 0.012,
                  M['stone' if (i + j) % 2 else 'stone_dk'], bevel=0.002)
    pcap = 0.16                                                                               # the stair wall carries on round the deck to the house
    F.box(fx0 + 0.05, (fy0 - 0.36 + fy1) / 2, G + BH, 0.1, fy1 - fy0 + 0.36, pcap, M['stone'], bevel=0.006)
    z0 = G + BH + 0.012
    z0 = G + BH + 0.012
    arch_door_at(M, 's', WY0, DA, 0.32, 0.43, z0, frame=False)           # the same stone portal as the house door, on the deck
    crane_big(M, -1.4, -1.0, z0)
    stone_block(M, -1.2, -0.45, z0, (0.2, 0.15, 0.1), 0.3)
    F.barrel(M, -1.6, -0.3, r=0.06, h=0.14, z=z0)
    # the stair runs ALONG the south face of the foundation, in the strip between it and the
    # fence, climbing west to a small landing at deck height; from the landing one steps
    # north onto the deck
    sy1, sy0 = fy0, fy0 - 0.3
    run = 0.09
    for k in range(8):
        xk = fx1 - run / 2 - k * run
        h = 0.09 * (k + 1)
        F.box(xk, (sy0 + sy1) / 2, G, run, sy1 - sy0, h, M['rock_cut'], bevel=0.004)
        F.box(xk, sy0 - 0.03, G, run, 0.06, h + 0.05, M['stone'], bevel=0.004)
    lx0, lx1 = fx0, fx1 - 8 * run                                           # the landing
    F.box((lx0 + lx1) / 2, (sy0 - 0.06 + sy1) / 2, G, lx1 - lx0, sy1 - sy0 + 0.06, BH, M['stone'], bevel=0.008)     # the landing, flush with the cheeks
    F.box((lx0 + lx1) / 2, sy0 - 0.03, G + BH, lx1 - lx0, 0.06, pcap, M['stone'], bevel=0.006)                         # low parapet on the south edge
    F.box(xm, ym, G + 0.005, fx1 - fx0 - 0.3, fy1 - fy0 - 0.3, 0.012, M['gravel'], bevel=0.002)   # a gravel floor in the hall
    stone_block(M, -1.15, 0.35, G, (0.22, 0.18, 0.11), 0.1)
    # stored in the two arches: columns, squared blocks, tools
    b1 = fy0 + gap_ + pw_ / 2
    b2 = fy0 + 2 * gap_ + 1.5 * pw_
    stored(M, fx1 - 0.24, b1 - 0.15, 'col')
    stored(M, fx1 - 0.24, b1 + 0.08, 'col', 0.3)
    stored(M, fx1 - 0.4, b1 + 0.2, 'tools', 0.5)
    stored(M, fx1 - 0.25, b2 - 0.13, 'quader', -0.2)
    stored(M, fx1 - 0.25, b2 + 0.13, 'lying', 1.57)
    stored(M, fx1 - 0.45, b2 - 0.05, 'tools', -0.4)
    # and in the two passages of the house
    stored(M, -1.1, 0.34, 'col')
    stored(M, -1.1, 0.53, 'col', 0.2)
    stored(M, -0.4, 1.08, 'quader', 0.1)
    stored(M, -0.12, 1.1, 'col', 0.0)


    # ── the block store ("Unterstand", plank roof) east of the north wing ──────────────────
    tile = M['roof']
    roof2 = M['roof2']
    M['roof'] = M['shingle']
    M['roof2'] = M['shingle']
    open_wing(M, 0.8, 2.0, 0.8, 2.0, G + 0.8, 'x', pitch=38.0, stone_back='n', join=(0.0, 0.0))
    M['roof'] = tile
    M['roof2'] = roof2
    F.box(0.66, (fya + fyb) / 2, G, 0.42, fyb - fya, BH, M['stone'], bevel=0.008)      # the house base runs on into the store: no gap
    F.box(0.66, (fya + fyb) / 2, G, 0.42, fyb - fya, 0.08, M['stone_dk'], bevel=0.006)
    pile(M, 1.3, 1.5, 3, 2, 3, seed=3)
    stone_block(M, 1.65, 1.1, G, (0.3, 0.22, 0.12), 0.15)
    stone_block(M, 1.0, 1.1, G, (0.3, 0.22, 0.17), 0.1)
    F.barrel(M, 1.78, 0.45, r=0.065, h=0.16)

    # the trade's mark: a hanging sign with chisel and mallet by the door, gargoyles on the deck wall,
    # a finished statue on show in the yard
    # the guild sign stands OUT from the wall on a wrought arm and hangs on two chains, turned
    # towards the yard (its face looks east), so it reads from the gate and does not stick to the wall
    sx0, sy0w, sz0 = 0.42, NY0, G + BH + 0.5
    F.beam((sx0, sy0w + 0.02, sz0), (sx0, sy0w - 0.34, sz0), 0.03, M['timber'])
    F.beam((sx0, sy0w + 0.02, sz0 - 0.2), (sx0, sy0w - 0.24, sz0 - 0.015), 0.022, M['timber'])
    F.ellipsoid(sx0, sy0w - 0.35, sz0, 0.025, 0.025, 0.025, M['iron'])
    by_ = sy0w - 0.26
    for dyy in (-0.1, 0.1):
        F.beam((sx0, by_ + dyy, sz0 - 0.01), (sx0, by_ + dyy, sz0 - 0.07), 0.01, M['iron'], bevel=0)
    F.rbox((sx0, by_, sz0 - 0.19), (0.035, 0.34, 0.24), (0, 0, 0), M['planks'], bevel=0.004)           # the board
    F.rbox((sx0, by_, sz0 - 0.19), (0.045, 0.36, 0.03), (0, 0, 0), M['timber'], bevel=0.003)
    F.rbox((sx0, by_, sz0 - 0.07), (0.045, 0.36, 0.03), (0, 0, 0), M['timber'], bevel=0.003)
    F.rbox((sx0, by_, sz0 - 0.31), (0.045, 0.36, 0.03), (0, 0, 0), M['timber'], bevel=0.003)
    for fxs in (1, -1):                                                           # chisel and mallet on both faces
        xe = sx0 + fxs * 0.028
        F.rbox((xe, by_ - 0.06, sz0 - 0.2), (0.02, 0.1, 0.1), (0, 0, 0), M['rock_cut'], bevel=0.003)
        F.beam((xe, by_ - 0.1, sz0 - 0.27), (xe, by_ - 0.03, sz0 - 0.12), 0.022, M['iron'], bevel=0)
        F.beam((xe, by_ + 0.09, sz0 - 0.26), (xe, by_ + 0.05, sz0 - 0.14), 0.02, M['timber'], bevel=0)
        F.rbox((xe, by_ + 0.05, sz0 - 0.12), (0.03, 0.1, 0.05), (0, 0, 0), M['gold'], bevel=0.003)

    # ── the rail fence on the south and east, the gate in front of the door ────────────────
    ex, ey = F.entrance_point(W, H, *ENTRANCE)
    GATE = 0.4
    FY, FX = -1.83, 1.95
    sy1_, sy0_ = fy0, fy0 - 0.3                                  # the stair's width
    fence(M, [(fx1 - 0.04, FY), (ex - GATE, FY)])
    F.box(fx1 - 0.04, -1.83, G, 0.14, 0.14, 0.3, M['stone'], bevel=0.006)        # the stair's foot: a stone pier the fence runs into
    F.box(fx1 - 0.04, -1.83, G + 0.3, 0.17, 0.17, 0.04, M['stone'], bevel=0.004)
    fence(M, [(ex + GATE, FY), (FX, FY)])
    fence(M, [(FX, FY), (FX, 1.84)])                       # on to the store's back wall, through its corner post
    for sx in (ex - GATE, ex + GATE):
        F.box(sx, FY, G, 0.09, 0.09, 0.52, M['timber'], bevel=0.005)
        F.box(sx, FY, G + 0.52, 0.12, 0.12, 0.03, M['planks'], bevel=0.004)
    for sg in (-1, 1):
        gate_leaf(M, ex + sg * (GATE - 0.03), FY + 0.18, 0.3, 0.42, math.pi / 2 + sg * 0.25)

    # ── the path and the working yard ────────────────────────────────────────────────────
    F.cobble_path(M, [(ex, ey), (ex, -0.2), (DOOR_X, 0.3), (DOOR_X, NY0 - 0.02)], seed=5)
    grindstone(M, 1.3, 0.25, 0.1)
    stone_works(M)
    wheelbarrow(M, -0.3, -1.3, 0.5, load=None, s=1.3)
    wheelbarrow(M, 1.5, -1.4, 0.1, load='rock', s=1.3)
    F.bush(M, -1.95, 1.95, 0.14, 3, ['fl_white'])
    F.bush(M, 1.9, 1.95, 0.12, 4, ['fl_yel'])
    F.flower_patch(M, -1.3, -1.75, 4, ['fl_white', 'fl_pink'], 7)
    F.flower_patch(M, 1.0, -1.8, 4, ['fl_yel', 'fl_red'], 8)
    C.climber(M, 'w', WX0, 1.2, 0.5, 1)
    C.climber(M, 's', NY0 + 0.1, 0.1, 0.5, 2)

    # ── light (user review 2026-12-23, small_quarry pins 2 + 4-7) ─────────────────────────────
    # a lantern over the house door and one each side of the deck door, the same height rule as the kit
    F.wall_lamp(M, 's', NY0, DOOR_X, G + 0.44 + 0.2)
    for sg in (-1, 1):
        F.wall_lamp(M, 's', WY0, DA + sg * 0.3, z0 + 0.43 * 0.9)
    # every opening lit: a lantern hangs in each arch under the deck and in both house passages
    C.sway_lamp(M, fx1 - 0.1, b1 - 0.03, G + ph)
    C.sway_lamp(M, fx1 - 0.1, b2 + 0.03, G + ph)
    C.sway_lamp(M, -1.25, 0.435, G + 0.46)
    C.sway_lamp(M, -0.28, 1.28, G + 0.46)
    # small lanterns on the two gate posts
    for i, sx in enumerate((ex - GATE, ex + GATE)):
        zt = G + 0.55
        F.box(sx, FY, zt, 0.05, 0.05, 0.015, M['iron'], bevel=0)
        F.box(sx, FY, zt + 0.015, 0.045, 0.045, 0.06, M[C.LAMP_KEYS[(i + 3) % 6]], bevel=0.003)
        F.box(sx, FY, zt + 0.075, 0.06, 0.06, 0.015, M['iron'], bevel=0)
        F.cyl(sx, FY, zt + 0.09, 0.02, 0.004, 0.025, M['iron'], seg=8)
    CHIMNEY = (-0.2, 1.45, chim_top)
    return M
