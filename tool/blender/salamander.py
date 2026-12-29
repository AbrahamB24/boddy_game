"""Fire salamander line (common fire monster), built 1:1 from the Gemini blueprints.

blender --background --factory-startup --python tool/blender/salamander.py -- OUTDIR [stages, e.g. 1,2,3] [check]
All measures are pixels of docs/reference/salamander/s<N>_plan.jpg (front view u/v, side view s/v).
Voxel grid, mesh, light rig and comparison sheets come from kindlet.py, the solids from axolotl.py.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kindlet as K  # noqa: E402


import axolotl as A  # noqa: E402


h = K.hexc
HIDE, HIDE_D, HIDE_L = h('2f3037'), h('222329'), h('4a4c58')
ORANGE, ORANGE_D, ORANGE_L = h('dc6000'), h('b14800'), h('eb7204')
INK, WHITE, TOE = h('150a08'), h('fdfaf4'), h('dca266')            # no blush on any monster
RED, FIRE, GOLD, YELLOW = K.F_RED, h('f86a10'), h('ffa414'), h('ffd83c')
FLAME_EDGE = h('f4580c')

K.REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs', 'reference', 'salamander')
A.EL.update({1: 27.0, 2: 24.0, 3: 22.0})
A.YAW.update({2: (-52, -130), 3: (-55, -128)})

SIDE = lambda m, half: np.abs(m.u - m.cx) <= half * m.p          # slab of 2*half voxels on the middle plane


def licks(m, pts):
    """Break the long edges of a flame outline into small side tongues (the closing root edge stays)."""
    cs, cv = (sum(p[i] for p in pts) / len(pts) for i in (0, 1))
    out = [pts[0]]
    for (s0, v0), (s1, v1) in zip(pts, pts[1:]):
        ds, dv = s1 - s0, v1 - v0
        length = math.hypot(ds, dv)
        if length > 4.5 * m.p:
            ns, nv = -dv / length, ds / length
            if ns * ((s0 + s1) / 2 - cs) + nv * ((v0 + v1) / 2 - cv) < 0:
                ns, nv = -ns, -nv
            for at, push in ((0.38, -0.7), (0.58, 1.3)):
                out.append((s0 + ds * at + ns * push * m.p, v0 + dv * at + nv * push * m.p))
        out.append((s1, v1))
    return out


def flame(m, pts, half=1.0):
    """Voxel flame on the middle plane from a side-view outline: a thin red edge, orange, a gold body and a
    yellow heart low in the tongue. The colour follows the depth inside the outline, so the bands curve with it."""
    shape = m.side_poly(licks(m, pts))[0]
    low = max(v for _, v in pts)
    top = min(v for _, v in pts)
    rel = np.clip((low - m.v[0]) / (low - top), 0, 1)          # 0 root .. 1 tip
    rooted = shape | (rel <= 0.02)                             # the root is no edge
    rows = np.nonzero(shape.any(0))[0]
    rooted[:, :rows.min()] = True
    depth, ring = np.zeros(shape.shape), shape.copy()
    inner = rooted.copy()
    for _ in range(9):
        inner = inner & np.roll(inner, 1, 0) & np.roll(inner, -1, 0) & np.roll(inner, 1, 1) & np.roll(inner, -1, 1)
        depth += inner & shape
    ys, zs = np.indices(shape.shape)
    flicker = ((ys * 7 + zs * 3) % 11) / 11 - 0.5
    heat = np.minimum(depth * max(1.0, m.p / 4.8), 4) * 0.27 + (1 - rel) * 0.62 - 0.12 + flicker * 0.16
    for k in range(int(round(half * 2))):
        wide = (k + 1) / 2 if half > 1 else 1
        keep = shape & (depth >= min(k, 3))
        body = keep[None] & SIDE(m, max(wide, 1))
        m.add(body, FLAME_EDGE)
        for limit, tone in ((0.25, FIRE), (0.8, GOLD), (1.22, YELLOW)):
            m.paint(body & (heat > limit)[None], tone)


def spot(m, s, v, r, region):
    """Glowing patch on the flank: orange square-ish blot with a gold heart."""
    d = np.maximum(np.abs(m.s - s), np.abs(m.v - v))
    d2 = np.hypot(m.s - s, m.v - v)
    m.paint(region & (d <= r) & (d2 <= r * 1.25), FIRE)
    m.paint(region & (d <= r * 0.45), GOLD)


def foot(m, u, s, pad, tips_at, thick, claw):
    """One foot per side: a pad under the ankle at (u, s) and one toe to every claw of `tips_at` = [(u, s of the
    claw's front edge)], as measured on the sheet's front and side view. Every toe runs down to the floor and ends
    in a hooked claw of `claw` voxels (wide, deep, high), the upper half one voxel back. Left foot, mirrored."""
    p = m.p
    width, high = pad
    body = m.ell(u, s, m.ground - high * 0.45, width, width, high, 2.6)
    tips = np.zeros(m.V.shape, bool)
    for tu, ts in tips_at:
        x = int(round(m.pt(tu, 0, 0)[0] - (m.X[0, 0, 0] - 0.5) - claw[0] / 2))
        y = int(round(m.pt(0, ts, 0)[1] - (m.Y[0, 0, 0] - 0.5)))
        root = m.pt(tu, ts + (claw[1] + 1) * p, m.ground - p * claw[2] * 0.6)
        body |= m.seg(m.pt(u, s, m.ground - high * 0.85), root, thick * 1.25, thick)[0]
        body[x:x + claw[0], :y + claw[1], :] = False            # no dark toe over or before the claw
        for z in range(claw[2]):
            back = 1 if z >= (claw[2] + 1) // 2 else 0
            tips[x:x + claw[0], y + back:y + back + claw[1], z] = True
    for mask, colour in ((body, HIDE), (tips, TOE)):
        both = mask | mask[::-1]
        m.add(both, colour)
        m.G[both] = K.GROUPS.index('legs') + 1


# The muscles, half a body (du = distance from the middle plane). (du, s, v, ru, rs, rv) is a rounded muscle,
# (du0, s0, v0, du1, s1, v1, r) a long one. The lava runs in the grooves between neighbouring muscles.
MUSCLES = {
    2: ((46, 680, 348, 26, 36, 46), (58, 686, 385, 63, 660, 452, 18), (26, 660, 268, 30, 34, 50),
        (30, 718, 342, 40, 26, 54), (30, 758, 344, 40, 26, 52), (22, 732, 298, 36, 46, 24),
        (50, 804, 374, 28, 40, 44), (59, 794, 396, 64, 828, 450, 19), (0, 872, 374, 34, 38, 34),
        (0, 940, 360, 30, 34, 28), (0, 978, 290, 22, 44, 34)),
    3: ((100, 690, 276, 48, 44, 52), (98, 696, 340, 36, 36, 36), (106, 690, 366, 104, 642, 452, 29),
        (36, 650, 262, 34, 38, 50), (48, 744, 298, 40, 44, 62), (26, 738, 232, 42, 54, 32),
        (44, 790, 278, 38, 34, 36), (76, 812, 358, 36, 52, 58), (80, 842, 394, 80, 826, 452, 25),
        (0, 880, 358, 40, 44, 36), (0, 950, 348, 30, 40, 30), (0, 980, 282, 22, 40, 36)),
}


# muscles of one limb count as one, so no seam rings an arm or a leg
SAME = {2: {1: 0, 7: 6}, 3: {1: 0, 2: 0, 8: 7}}
# instead the limbs get slanting cracks as drawn on the sheet: ('front', (du, v) points) or ('side', (s, v) points)
STROKES = {
    2: (('front', ((66, 358), (54, 382), (60, 412))), ('side', ((668, 340), (688, 368), (672, 392), (668, 416))),
        ('side', ((800, 350), (816, 372), (806, 398)))),
    3: (('front', ((128, 356), (116, 384), (100, 396), (92, 420))), ('side', ((672, 250), (694, 284), (722, 262))),
        ('side', ((694, 284), (688, 320))), ('side', ((676, 362), (692, 388), (672, 402), (664, 430))),
        ('side', ((804, 336), (826, 366), (850, 344))), ('side', ((826, 366), (820, 396)))),
}


def muscle_lava(m, stage):
    """Seams along the muscles: every surface voxel belongs to the muscle it sits deepest in; where two claim it
    alike, lava glows, one voxel wide, and gold where three meet. Head, belly, claws and mace stay free."""
    exposed = np.zeros(m.V.shape, bool)
    for axis in range(3):
        for d in (-1, 1):
            exposed |= m.V & ~np.roll(m.V, d, axis)
    hide = np.zeros(m.V.shape, bool)
    for tone in (HIDE, HIDE_D, HIDE_L):
        hide |= np.abs(m.C - np.array(tone, np.float32)).sum(-1) < .01
    du = np.abs(m.u - m.cx)
    vol = np.nonzero(m.V)
    pts = np.stack((du[vol], m.s[vol], m.v[vol]), 1)
    dist = []
    for f in MUSCLES[stage]:
        if len(f) == 6:
            r = np.array(f[3:], float)
            dist.append((np.linalg.norm((pts - f[:3]) / r, axis=1) - 1) * r.min())
        else:
            p0, p1 = np.array(f[0:3], float), np.array(f[3:6], float)
            along_ = np.clip((pts - p0) @ (p1 - p0) / ((p1 - p0) @ (p1 - p0)), 0, 1)
            dist.append(np.linalg.norm(pts - p0 - along_[:, None] * (p1 - p0), axis=1) - f[6])
    lab = np.full(m.V.shape, -1)
    lab[vol] = np.stack(dist, 1).argmin(1)
    for part, whole in SAME[stage].items():
        lab[lab == part] = whole
    higher, others = np.zeros(m.V.shape, int), []
    for axis in range(3):
        for step in (-1, 1):
            n = np.roll(lab, step, axis)
            higher += (lab >= 0) & (n > lab)
            others.append(np.where((n >= 0) & (n != lab), n, -1))
    others = np.sort(np.stack(others), 0)
    kinds = (others[0] >= 0).astype(int) + ((others[1:] != others[:-1]) & (others[1:] >= 0)).sum(0)
    mace_zone = (m.s > 915) & (m.v < 272)
    free = exposed & hide & ~mace_zone & (m.G != K.GROUPS.index('head') + 1) & (m.v < m.ground - 7 * m.p)
    seam = free & (higher > 0)                                  # one voxel wide, on one side of the border
    outer = m.V & ~np.where(m.X > 0, np.roll(m.V, -1, 0), np.roll(m.V, 1, 0))
    ahead = m.V & ~np.roll(m.V, 1, 1)
    legs = free & (m.G == K.GROUPS.index('legs') + 1)
    for view, pts_ in STROKES[stage]:
        a_, face = (du, ahead) if view == 'front' else (m.s, outer)
        d, _ = m.line_d(a_, m.v, list(pts_))
        seam |= legs & face & (d <= m.p * 0.6)
    # heat by depth: the middle of the groove is the hottest, yellow where it lies deepest between two muscles or
    # where seams meet, gold elsewhere, with an orange lip beside it (a carved furrow would hide the glow in shade)
    solid = m.V.astype(np.float32)
    for axis in range(3):
        solid = sum(np.roll(solid, d, axis) for d in range(-2, 3)) / 5
    lip = np.zeros(m.V.shape, bool)
    for axis in range(3):
        for step in (-1, 1):
            lip |= np.roll(seam, step, axis)
    lip &= free & ~seam & (higher == 0)
    m.C[lip] = np.array(FIRE, np.float32)
    m.C[seam] = np.array(GOLD, np.float32)
    m.C[seam & ((kinds >= 2) | (solid > 0.5))] = np.array(YELLOW, np.float32)


# belly orange per stage, calibrated so the render matches the sheet's picture (base, light, seam)
SKIN = {1: ('d86814', 'da7e1e', 'cc6212'), 2: ('e0681a', 'da8226', 'b85210'), 3: ('ff6a0e', 'ff8420', 'e0520a')}


def recolour(m, stage):
    """Swap the working oranges for the stage's calibrated ones."""
    old = [np.array(c, np.float32) for c in (ORANGE, ORANGE_L, ORANGE_D, h('c45200'))]
    masks = [np.abs(m.C - c).sum(-1) < .01 for c in old]
    for mask, tone in zip(masks, SKIN[stage] + (SKIN[stage][2],)):
        m.C[mask] = np.array(h(tone), np.float32)


def sheen(m):
    """Lighter voxels wherever the dark hide has nothing above it: the sheets' bright edges, which make the
    forms readable under the shared light."""
    hide = m.V & (np.abs(m.C - np.array(HIDE, np.float32)).sum(-1) < .01)
    open_top = hide & ~np.roll(m.V, -1, 2)
    m.C[open_top] = np.array(HIDE_L, np.float32)


# hide tones per body part (plain, lit top edge) and the groove where two parts meet
PARTS = {'head': ('373943', '535662'), 'legs': ('353742', '4f525f'), 'body': ('24252c', '3a3c46'),
         'tail': ('2b2c34', '444651')}
GROOVE = h('111216')


def readable(m):
    """Forms must read at a glance: every body part gets its own grey, and a dark groove is painted on the lower
    part where a higher one (head over legs over body and tail) sits against it."""
    plain = np.abs(m.C - np.array(HIDE, np.float32)).sum(-1) < .01
    lit = np.abs(m.C - np.array(HIDE_L, np.float32)).sum(-1) < .01
    ids = {name: K.GROUPS.index(name) + 1 for name in PARTS}
    for name, (tone, top) in PARTS.items():
        part = m.V & (m.G == ids[name])
        m.C[part & plain] = np.array(h(tone), np.float32)
        m.C[part & lit] = np.array(h(top), np.float32)
    exposed = np.zeros(m.V.shape, bool)
    for axis in range(3):
        for d in (-1, 1):
            exposed |= m.V & ~np.roll(m.V, d, axis)
    for high, low in (('head', ('legs', 'body', 'tail')), ('legs', ('body', 'tail'))):
        near = m.V & (m.G == ids[high])
        for _ in range(1 if m.p > 6 else 2):
            near = near | np.logical_or.reduce([np.roll(near, d, a) for a in range(3) for d in (-1, 1)])
        under = np.logical_or.reduce([m.G == ids[n] for n in low])
        m.C[near & under & exposed & (plain | lit)] = GROOVE


# ─────────────────────────── stage 1 ───────────────────────────
SHEET_FACE = [((52, 54, 60), HIDE), ((34, 34, 40), HIDE), ((76, 78, 84), HIDE_L), ((20, 8, 6), INK),
              ((70, 30, 20), INK), ((232, 232, 236), WHITE), ((226, 104, 36), ORANGE), ((240, 140, 40), ORANGE_L),
              ((200, 90, 30), ORANGE_D), ((222, 82, 92), ORANGE), ((250, 5, 250), None)]


SHEET_2 = [((48, 50, 56), HIDE), ((30, 30, 36), HIDE), ((72, 74, 80), HIDE_L), ((10, 6, 6), INK),
           ((90, 40, 24), ORANGE_D), ((236, 232, 220), WHITE), ((226, 98, 30), ORANGE), ((240, 140, 40), ORANGE_L),
           ((180, 70, 24), ORANGE_D), ((250, 5, 250), None)]
SHEET_3 = [((52, 54, 60), HIDE), ((30, 30, 34), HIDE), ((82, 84, 90), HIDE_L), ((8, 4, 4), INK),
           ((74, 36, 26), h('5e2a1c')), ((112, 52, 34), h('783a24')), ((236, 96, 20), h('f86a10')), ((250, 176, 40), h('ffa414')),
           ((190, 60, 20), h('c95f14')), ((110, 28, 20), h('6e1c12')), ((226, 196, 148), h('e8c890')), ((180, 140, 100), h('e8c890')),
           ((250, 5, 250), None)]


def stage1():
    m = A.Axo(pitch=8.6, front_cx=256, ground=475, nose=535)
    # legs with the round shoulder and hip pads standing out on the flanks
    for sign in (-1, 1):
        u = 256 + sign * 55
        m.limb(u, [(664, 385, 36), (660, 430, 29), (656, 462, 27)], HIDE)
        m.limb(u, [(806, 385, 38), (814, 430, 29), (816, 462, 27)], HIDE)
        m.add(m.ell(256 + sign * 74, 661, 390, 26, 37, 40, 2.6), HIDE)
        m.add(m.ell(256 + sign * 76, 808, 388, 28, 40, 43, 2.6), HIDE)
    m.mark('legs')
    body = m.ell(256, 735, 368, 82, 130, 72, 2.4)
    neck = m.ell(256, 668, 318, 56, 52, 50, 2.4)
    m.add(body | neck, HIDE)
    # orange belly and chest with its round raised plate
    bib = (body | neck) & (m.s < 650) & (np.abs(m.u - 256) < 52)
    m.paint(bib, ORANGE)
    m.paint(body & (m.v > 413) & (np.abs(m.u - 256) < 48), ORANGE_D)
    plate = (((m.u - 256) / 33) ** 2 + ((m.v - 358) / 30) ** 2 <= 1) & (m.s >= 606) & (m.s < 625)
    m.add(plate, ORANGE_L)
    m.paint(body & (m.s > 830) & (m.v > 385) & (np.abs(m.u - 256) < 30), ORANGE)
    # glowing spots along the flanks and on the pads
    flank = m.V & (np.abs(m.u - 256) > 36)
    for s, v, r in ((716, 318, 15), (766, 311, 15), (815, 320, 14)):
        spot(m, s, v, r, flank & (m.v < 345))
    pads = m.V & (np.abs(m.u - 256) > 80)
    spot(m, 658, 390, 13, pads)
    spot(m, 671, 405, 7, pads)
    spot(m, 794, 378, 13, pads)
    spot(m, 812, 400, 6, pads)
    m.mark('body')
    # tail, orange underneath, with the flame at its tip
    path = [(845, 385, 40), (885, 379, 33), (925, 362, 25), (955, 336, 18), (972, 308, 14), (975, 285, 11)]
    before = m.V.copy()
    m.tube(path, HIDE)
    d, _ = m.line_d(m.s, m.v, [(s, v) for s, v, _ in path])
    under = np.interp(m.s, [s for s, _, _ in path[:-1]], [v for _, v, _ in path[:-1]])
    m.paint(m.V & ~before & (m.v > under + 8) & (m.v > 300), ORANGE)
    flame(m, [(960, 296), (946, 270), (950, 242), (966, 232), (972, 204), (986, 228), (1002, 246), (1008, 276),
              (992, 296)], 2.0)
    m.mark('tail')
    # crest along the back
    for pts in ([(722, 312), (728, 275), (742, 250), (748, 270), (762, 312)],
                [(768, 312), (774, 278), (792, 254), (800, 278), (812, 312)],
                [(815, 325), (822, 295), (838, 276), (846, 298), (852, 325)],
                [(850, 345), (854, 320), (866, 306), (874, 325), (878, 345)],
                [(884, 362), (892, 338), (904, 330), (912, 362)],
                [(918, 350), (928, 318), (942, 312), (944, 345)]):
        flame(m, pts)
    m.mark('tail')
    # head
    head = m.ell(256, 654, 210, 116, 94, 96, 2.12)
    m.add(head, HIDE)
    # round cheek pads on the sides of the head, as on the sheet's side view
    for sign in (-1, 1):
        m.add(m.ell(256 + sign * 104, 626, 224, 17, 30, 32, 2.4), HIDE)
    zones = [
        (lambda a, v: (a / 120) ** 2.3 + (abs(v - 212) / 100) ** 2.3 <= 1, lambda a, v: 554 + 66 * min((a / 120) ** 2.3 + (abs(v - 212) / 100) ** 2.3, 1) ** 2.0),
        (lambda a, v: a < 34 and 224 <= v < 271, lambda a, v: 550 + 5 * (a / 34) ** 4),              # muzzle
        (lambda a, v: a < 17 and 228 <= v < 244, lambda a, v: 546),                                   # nose
    ]
    relief(m, zones, FACE_1)
    # outside the face: calm hide above, one clean orange jaw line below, the same from every side
    side_of = (np.abs(m.u - 256) > 84) & (m.v > 140) & (m.v < 300) & (m.s < 720) & m.V
    jaw_line = 252 - np.clip((np.abs(m.u - 256) - 60) * 0.25, 0, 12) + np.clip((m.s - 590) * 0.5, 0, 60)
    m.paint(side_of & (m.v <= jaw_line) & (np.abs(m.C - np.array(HIDE_L, np.float32)).sum(-1) > .01), HIDE)
    m.paint(side_of & (m.v > jaw_line) & (m.s < 596) & (np.abs(m.u - 256) <= 96), ORANGE_L)
    m.paint(side_of & (m.v > jaw_line) & ((m.s >= 596) | (np.abs(m.u - 256) > 96)), HIDE)
    nose = (m.s < 557) & (np.abs(m.u - 256) < 11) & (np.abs(m.v - 236) < 5)
    m.paint(nose, INK)
    # round bear ears with an orange inside
    for sign in (-1, 1):
        u = 256 + sign * 103
        ear = (((m.u - u) / 33) ** 2 + ((m.v - 133) / 34) ** 2 <= 1) & (m.s >= 640) & (m.s < 675)
        m.add(ear, HIDE)
        inner = (((m.u - (u - sign * 3)) / 19) ** 2 + ((m.v - 138) / 22) ** 2 <= 1)
        m.V[ear & inner & (m.s < 649)] = False
        m.paint(ear & inner & (m.s < 658), ORANGE)
    m.mark('head')
    for pts in ([(594, 135), (600, 100), (612, 84), (620, 100), (637, 135)],
                [(636, 125), (642, 85), (662, 60), (668, 84), (685, 125)],
                [(684, 140), (692, 108), (704, 95), (722, 120), (722, 150)],
                [(716, 172), (728, 142), (744, 130), (752, 160), (742, 185)],
                [(734, 228), (744, 196), (762, 186), (770, 214), (756, 235)]):
        flame(m, pts)
    m.mark('head')
    for s0, front in ((650, 613), (819, 783)):
        foot(m, 201, s0, (26, 20), [(179, front + 6), (201, front), (222, front + 6)], 1.05, (2, 1, 2))
    skin = (m.s < 600) & (np.abs(m.u - 256) < 108) & (m.v > 140) & (m.v < 285)
    m.smooth((HIDE,), keep=skin)
    recolour(m, 1)
    sheen(m)
    readable(m)
    return m


BROWN, BROWN_D, BROWN_L = h('5e2a1c'), h('401b14'), h('783a24')
TOOTH, MAW = h('e8c890'), h('6e1c12')
TOOTH_D = h('c89c66')


def leg(m, chain, colour=HIDE):
    """Leg through (u offset from the middle, s, v, radius px) joints, both sides."""
    for sign in (-1, 1):
        for (u0, s0, v0, r0), (u1, s1, v1, r1) in zip(chain, chain[1:]):
            a, b = m.pt(m.cx + sign * u0, s0, v0), m.pt(m.cx + sign * u1, s1, v1)
            m.add(m.seg(a, b, r0 / m.p, r1 / m.p)[0], colour)


def flat_cheek(m, s0, v0, cols, rows, limit):
    """Level both flanks where an eye goes, so it sits on one plane instead of running over the steps of the head
    and reads from three quarters too."""
    mid = m.V.shape[0] // 2
    y0 = int(round((s0 - m.nose) / m.p - 0.5 - (m.Y[0, 0, 0] - 0.5)))
    z0 = int(round((m.ground - v0) / m.p - 0.5))
    near = np.abs(m.u[:, 0, 0] - m.cx) <= limit
    flats = {}
    for sign in (-1, 1):
        def steps(x):
            return x - mid + 1 if sign > 0 else mid - x

        def at(n):
            return mid + n - 1 if sign > 0 else mid - n

        edges = []
        for j in range(rows):
            for i in range(cols):
                xs = np.nonzero(m.V[:, y0 + i, z0 - j] & near & ((np.arange(m.V.shape[0]) - mid + 0.5) * sign > 0))[0]
                if len(xs):
                    edges.append(steps(xs.max() if sign > 0 else xs.min()))
        if not edges:
            continue
        flat = int(round(float(np.percentile(edges, 70))))
        flats[sign] = at(flat)
        for j in range(-2, rows + 1):                       # the rows above: the brow may stand one voxel proud
            for i in range(-1, cols + 1):
                y, z = y0 + i, z0 - j
                inner = [n for n in range(1, flat + 1) if m.V[at(n), y, z]]
                eye = 0 <= j < rows and 0 <= i < cols
                if eye and inner:
                    for n in range(max(inner) + 1, flat + 1):
                        m.V[at(n), y, z] = True
                        m.C[at(n), y, z] = m.C[at(max(inner)), y, z]
                        m.G[at(n), y, z] = m.G[at(max(inner)), y, z]
                for n in range(flat + (2 if j < 0 else 1), flat + 8):
                    if 0 <= at(n) < m.V.shape[0]:
                        m.V[at(n), y, z] = False
    return flats, y0, z0


def front_slit(m, flats, y0, z0):
    """The same eyes seen from the front: two voxels wide, dark, an orange rim below. The highlight is the one of
    the side eye on the outer voxel."""
    for sign, x in flats.items():
        for k, rows in ((1, 'kkkkf'), ):
            xi = x - sign * k
            for j, c in enumerate(rows, 1):
                z = z0 - j
                m.V[xi, :y0, z] = False
                behind = ~m.V[xi, y0:y0 + 4, z]
                m.C[xi, y0:y0 + 4, z][behind] = np.array(HIDE, np.float32)
                m.V[xi, y0:y0 + 4, z] = True
                m.C[xi, y0, z] = EYE_TONES[c]


def flank_eye(m, s0, v0, art, tones, limit):
    """A salamander's eye set into each side of the head: pixel art (columns from `s0` backwards, rows from `v0`
    down) on the outermost voxel, flush, so the brow above it gives the look. `limit` = widest the flank can be."""
    nx = m.V.shape[0]
    y0 = int(round((s0 - m.nose) / m.p - 0.5 - (m.Y[0, 0, 0] - 0.5)))
    z0 = int(round((m.ground - v0) / m.p - 0.5))
    near = np.abs(m.u[:, 0, 0] - m.cx) <= limit
    for j, row in enumerate(art):
        for i, c in enumerate(row):
            if c == '.':
                continue
            y, z = y0 + i, z0 - j
            xs = np.nonzero(m.V[:, y, z] & near)[0]
            if not len(xs):
                continue
            for x, inward in ((xs.min(), 1), (xs.max(), -1)):
                m.C[x, y, z] = tones[c]
                if not m.V[x + inward, y - 1, z]:          # the stair of a slanting flank shows from the front
                    m.C[x + inward, y, z] = tones[c]


EYE_ART = {2: ('....kkfkk',
               'kkkkkkffk',
               'wkkkkkffk',
               'kkkkkkffk',
               'kkkkkkfgk',
               'fkkkkffk.'),
           3: ('.....kkk',
               '..kkkyfk',
               'kkwkyffk',
               '.kffffk.',
               '..kkkk..')}
EYE_TONES = {'k': INK, 'w': WHITE, 'f': FIRE, 'g': GOLD, 'y': YELLOW}


def fangs(m, jaw, down, long=2, front=True):
    """Single pointed teeth along the lip of a jaw: in front and along the sides, with gaps between them.
    `down` = the upper jaw, whose teeth hang. Every tooth starts at the lip of its own column."""
    jaw = jaw & m.V
    used = jaw.any(2)
    mid = jaw.shape[0] // 2
    spots = []
    for k in (2, 5, 8) if front else ():                         # front teeth, mirrored pairs
        for x in (mid + k - 1, mid - k):
            if used[x].any():
                spots.append((x, int(used[x].argmax()), long + 1 if k == 5 else long - 1))
    ys = np.nonzero(used.any(0))[0]
    for y, n in zip(ys[1::3][:5], (long, 1, long, 1, long)):  # side teeth, uneven like a real bite
        xs = np.nonzero(used[:, y])[0]
        spots += [(xs.min(), y, n), (xs.max(), y, n)]
    for x, y, n in spots:
        z = np.nonzero(jaw[x, y])[0]
        lip = z.min() if down else z.max()
        for i in range(1, n + 1):
            zz = lip - i if down else lip + i
            m.V[x, y, zz] = True
            m.C[x, y, zz] = TOOTH


# stage 1 face, half a face per row (from the middle line outwards), rows from the top at voxel layer 34
FACE_1 = ('lllhhhhhhhhhh',   # 34
          'llhhhhhhhhhhh',
          'hhhhkkkhhhhhh',   # 32  eyes
          'hhhkkkkkohhhh',
          'hhhkkkkkohhhh',
          'hhhkkkkkohhhh',
          'hhhhkkkoohhhh',   # 28
          'kkhhhooohhhhh',   # nose
          'hhhhhhhhOOOOO',   # 26
          'hhhhkOOOOOOOO',   # mouth corners
          'hkkkOOOOOOOOO',   # 24  mouth, dark against the orange chin
          'OkkOOOOOOOOOh',   # two dips below: a 'w' smile
          'oooooooooooh.',
          'oooooooooh...',   # 21
          'ddddddddh....')


def relief(m, zones, art, top=34, back=6):
    """The face as a designed relief: `zones` = [(where(du, v), s(du, v)), ...] give each front column its depth
    (later zones win, du = distance from the middle line), `art` its colour. Only the front voxel carries it."""
    tones = {'h': HIDE, 'l': HIDE_L, 'n': HIDE_D, 'o': ORANGE, 'O': ORANGE_L, 'd': ORANGE_D, 'k': INK}
    y0 = int(m.Y[0, 0, 0] - 0.5)
    mid = m.V.shape[0] // 2
    for x in range(m.V.shape[0]):
        du = abs(float(m.u[x, 0, 0]) - m.cx)
        k = int(du / m.p)
        for row, line in enumerate(art):
            z = top - row
            v = float(m.v[0, 0, z])
            depth = None
            for where, at in zones:
                if where(du, v):
                    depth = at(du, v)
            if depth is None or k >= len(line) or line[k] == '.':
                continue
            y = int(round((depth - m.nose) / m.p)) - y0
            m.V[x, :y, z] = False
            behind = ~m.V[x, y + 1:y + back, z]
            m.C[x, y + 1:y + back, z][behind] = np.array(HIDE, np.float32)
            m.V[x, y:y + back, z] = True
            m.C[x, y, z] = tones[line[k]]
    for x, z in ((mid - 7, 31), (mid + 5, 31)):                  # one highlight per eye, both on the same side
        m.C[x, int(m.V[x, :, z].argmax()), z] = np.array(WHITE, np.float32)


def side_mouth(m, s0=546, s1=600, top=220, low=246):
    """The open jaws seen from the side: a dark red gap with single fangs along both lips."""
    nx = m.V.shape[0]
    rows = m.v[0, 0, :]
    ys = np.nonzero((m.s[0, :, 0] >= s0) & (m.s[0, :, 0] < s1))[0]
    gap = np.nonzero((rows > top) & (rows < low))[0]
    upper, lower = gap.max() + 1, gap.min() - 1
    for n, y in enumerate(ys):
        for half in (slice(0, nx // 2), slice(nx // 2, nx)):
            xs = np.nonzero(m.V[half, y, upper])[0]
            if not len(xs):
                continue
            left = half.start == 0
            edge = half.start + (xs.min() if left else xs.max())
            inner = edge + (2 if left else -2)
            m.V[inner, y, gap] = True
            m.C[inner, y, gap] = MAW
            if n % 3 == 0:
                for z in (upper - 1, upper - 2):
                    m.V[edge, y, z] = True
                    m.C[edge, y, z] = TOOTH
            elif n % 3 == 1:
                for z in (lower + 1,):
                    m.V[edge, y, z] = True
                    m.C[edge, y, z] = TOOTH
                    m.V[edge, y, lower] = True


def head3d(m, stage, outline, widths, palette, clear_s, clear_v, ref_cx=255.6, dome=2.3):
    """A long head built from two views of the sheet at once: the profile is the side view's outline, the width
    follows `widths` = [(s, half width px)], rounded in two steps at top and bottom. Sides are painted from the
    side view, the faces looking forward from the front view, so eyes, mouth and cheek sit where they are drawn."""
    sheet = K.pixels(f'{K.REF}/s{stage}_plan.jpg')[..., :3] * 255
    keys = np.array([k for k, _ in palette or []], np.float32)

    def tone_at(x, y):
        seen = np.median(sheet[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2].reshape(-1, 3), axis=0)
        return palette[int(np.abs(keys - seen).sum(1).argmin())][1]

    du = np.abs(m.u - m.cx)
    m.V &= ~((m.s < clear_s) & (m.v > clear_v[0]) & (m.v < clear_v[1]) & (du < 75))
    shape = m.side_poly(outline)
    half = np.interp(m.s, [a for a, _ in widths], [b for _, b in widths])
    mask = shape[0]                                              # (s, up) of the profile
    height = np.arange(mask.shape[1]) + 0.5
    fill = np.zeros(mask.shape)
    for y in np.nonzero(mask.any(1))[0]:                         # round cross-section: dome above, fuller below
        zs = np.nonzero(mask[y])[0]
        mid, h2 = (zs.min() + zs.max() + 1) / 2, (zs.max() - zs.min() + 1) / 2 + 0.35
        t = np.clip(np.abs(height - mid) / h2, 0, 1)
        n = np.where(height > mid, dome, 3.4)
        fill[y] = (1 - t ** n) ** (1 / n)
    head = shape & (du <= half * fill[None] + 0.3 * m.p)
    m.V |= head
    m.C[head] = np.array(HIDE, np.float32)
    if palette is None:
        return head
    nx = m.V.shape[0]
    open_front = head & ~np.roll(m.V, 1, 1)
    open_side = head & np.where(m.X > 0, ~np.roll(m.V, -1, 0), ~np.roll(m.V, 1, 0))
    for x, y, z in zip(*np.nonzero(open_front | open_side)):
        front = open_front[x, y, z] and (not open_side[x, y, z] or du[x, y, z] < half[x, y, z] - 2 * m.p)
        tone = tone_at(ref_cx + m.u[x, y, z] - m.cx, m.v[x, y, z]) if front else tone_at(m.s[x, y, z], m.v[x, y, z])
        if tone is None:
            continue
        mouthy = np.allclose(tone, MAW) or np.allclose(tone, TOOTH)
        brown = np.allclose(tone, BROWN) or np.allclose(tone, BROWN_L)
        if (mouthy and not 222 < m.v[x, y, z] < 248) or (brown and m.s[x, y, z] < 615):
            tone = HIDE
        m.C[x, y, z] = tone
    return head


def side_art(m, head, s0, v0, art, tones, lift=()):
    """Pixel art on both flanks of the head, voxel exact: columns run from `s0` backwards, rows from `v0` down.
    Every pixel takes the outermost head voxel there; tones named in `lift` stand one voxel proud."""
    nx = m.V.shape[0]
    y0 = int(round((s0 - m.nose) / m.p - 0.5 - (m.Y[0, 0, 0] - 0.5)))
    z0 = int(round((m.ground - v0) / m.p - 0.5))
    for j, row in enumerate(art):
        for i, c in enumerate(row):
            if c == '.':
                continue
            xs = np.nonzero(head[:, y0 + i, z0 - j])[0]
            if not len(xs):
                continue
            for x, out in ((xs.min(), -1), (xs.max(), 1)):
                if c in lift:
                    x += out
                    head[x, y0 + i, z0 - j] = True
                m.V[x, y0 + i, z0 - j] = True
                m.C[x, y0 + i, z0 - j] = tones[c]
                if head[x - out, y0 + i, z0 - j]:          # the stair of a slanting flank shows two voxels
                    m.C[x - out, y0 + i, z0 - j] = tones[c]


def scaled(layers, factor):
    """The same foot drawing on a finer grid."""
    def pick(n):
        return [min(int((i + 0.5) / factor), n - 1) for i in range(int(round(n * factor)))]
    out = []
    for rows in layers:
        cols, deep = pick(len(rows[0])), pick(len(rows))
        out.append([''.join(rows[j][i] for i in cols) for j in deep])
    return out


def plate_seams(m, region, step):
    """Belly scutes: darker joints across and one down the middle."""
    belly = region & ((np.abs(m.C - np.array(ORANGE, np.float32)).sum(-1) < .01)
                      | (np.abs(m.C - np.array(ORANGE_L, np.float32)).sum(-1) < .01))
    m.paint(belly & ((m.v + np.abs(m.u - 256) * 0.25) % step < m.p), ORANGE_D)
    m.paint(belly & (np.abs(m.u - 256) < m.p), ORANGE_D)


# ─────────────────────────── stage 2 ───────────────────────────
def stage2():
    m = A.Axo(pitch=4.8, front_cx=256, ground=462, nose=535)
    leg(m, [(38, 688, 340, 29), (58, 686, 385, 20), (64, 667, 425, 17), (63, 660, 450, 16)])
    leg(m, [(40, 802, 358, 34), (59, 794, 392, 24), (64, 830, 420, 16), (63, 817, 450, 15)])
    for sign in (-1, 1):
        m.add(m.ell(256 + sign * 46, 678, 352, 22, 32, 42, 2.4), HIDE)
        m.add(m.ell(256 + sign * 50, 804, 368, 24, 38, 42, 2.4), HIDE)
    m.mark('legs')
    body = m.ell(256, 735, 345, 56, 108, 50, 2.5)
    chest = m.ell(256, 672, 340, 52, 46, 62, 2.4)
    neck = m.seg(m.pt(256, 672, 320), m.pt(256, 663, 212), 43 / m.p, 40 / m.p)[0]
    for sign in (-1, 1):                                        # shoulders: no notch between bib and leg
        m.add(m.ell(256 + sign * 34, 674, 332, 17, 30, 40, 2.2), HIDE)
    torso = body | chest | neck
    m.add(torso, HIDE)
    bib = torso & (m.v > 225) & (((m.v >= 292) & (m.s < 668) & (np.abs(m.u - 256) < 40))
                             | ((m.v < 292) & (m.s < 646) & (np.abs(m.u - 256) < 30)))     # neck sides stay dark
    m.paint(bib, ORANGE)
    m.paint(body & (m.v > 372) & (np.abs(m.u - 256) < 36), ORANGE)
    seams = bib & (m.s < 668) & (np.abs(m.u - 256) < 34) & (m.v > 250)
    m.paint(seams & (m.v % 24 < m.p), h('c45200'))
    skin = torso & ~bib & (m.v > 236) & (m.v < 322) & (m.s < 700)
    outer = skin & (~np.roll(m.V, -1, 0) | ~np.roll(m.V, 1, 0))           # the flanks of the neck
    for line in ([(652, 236), (668, 252), (660, 272), (678, 292), (672, 322)], [(668, 252), (688, 262), (694, 280)]):
        d, _ = m.line_d(m.s, m.v, line)
        m.paint(outer & (d < m.p * 0.75), FIRE)
        m.paint(outer & (d < m.p * 0.3), GOLD)
    m.mark('body')
    path = [(825, 364, 39), (870, 377, 31), (920, 371, 25), (960, 349, 21), (981, 312, 18), (979, 276, 16),
            (964, 250, 14), (950, 228, 12)]
    before = m.V.copy()
    m.tube(path, HIDE)
    tail = m.V & ~before
    for (s0, v0, r0), (s1, v1, r1) in zip(path, path[1:]):       # orange along the underside and the outer curve
        d = np.array((s1 - s0, v1 - v0), float)
        d /= np.linalg.norm(d)
        t = ((m.s - s0) * d[0] + (m.v - v0) * d[1])
        off = (m.s - s0) * -d[1] + (m.v - v0) * d[0]
        part = tail & (t >= -4) & (t <= np.hypot(s1 - s0, v1 - v0) + 4)
        m.paint(part & (off > r1 * 0.3) & (off < r0 + 8), ORANGE)
    flame(m, [(933, 232), (918, 208), (924, 185), (938, 188), (940, 160), (953, 132), (956, 165), (968, 180),
              (976, 205), (966, 232)], 2)
    for pts in ([(724, 305), (728, 280), (744, 266), (752, 284), (756, 305)],
                [(764, 305), (766, 275), (786, 262), (790, 282), (796, 305)],
                [(803, 318), (806, 295), (824, 282), (830, 300), (836, 318)],
                [(846, 345), (850, 322), (862, 310), (872, 345)],
                [(880, 358), (886, 340), (898, 338), (906, 358)],
                [(920, 356), (928, 326), (942, 324), (946, 350)]):
        flame(m, pts)
    m.mark('tail')
    outline = [(533, 190), (546, 186), (562, 180), (576, 170), (590, 156), (610, 146), (632, 138), (660, 134), (684, 142),
               (698, 158), (708, 178), (708, 206), (704, 228), (696, 244), (680, 250), (650, 240), (620, 238),
               (584, 241), (564, 236), (548, 230), (546, 222), (533, 218)]
    widths = [(533, 27), (548, 35), (576, 40), (600, 56), (626, 68), (660, 66), (690, 54), (712, 36)]
    head = head3d(m, 2, outline, widths, None, 640, (130, 250), dome=1.9)
    half = np.interp(m.s, [a for a, _ in widths], [b for _, b in widths])
    lip = np.interp(m.s, [533, 590, 620, 646], [219, 219, 209, 197])        # the mouth curves up at the corner
    jaw = head & (m.v >= lip) & (m.s < 648 - np.clip(m.v - 222, 0, 40) * 0.4)    # dark behind the cheek
    m.V &= ~(jaw & (np.abs(m.u - 256) > half - m.p))                          # the upper lip overhangs
    m.paint(jaw, ORANGE)
    m.paint(jaw & (m.v >= lip + 14) & (m.s < 640), ORANGE_D)
    m.paint(head & (m.v >= lip - m.p) & (m.v < lip) & (m.s < 640), INK)       # mouth line
    m.paint(head & (m.s < 550) & (np.abs(np.abs(m.u - 256) - 15) < m.p * 0.6) & (np.abs(m.v - 197) < m.p * 0.6), INK)
    for sign in (-1, 1):
        cheek = m.ell(256 + sign * 58, 634, 211, 12, 19, 15, 2.6)          # raised cheek block behind the mouth
        m.add(cheek, ORANGE)
        bridge = m.seg(m.pt(256 + sign * 12, 544, 189), m.pt(256 + sign * 17, 590, 172), 5 / m.p, 7 / m.p)[0]
        m.add(bridge, HIDE)                                      # two ridges running up the snout
        m.add(m.ell(256 + sign * 15, 545, 194, 8, 9, 7, 2.2), HIDE)                  # nostril bump
        m.paint(m.ell(256 + sign * 15, 539, 194, 5, 8, 4, 2.0), INK)
    head |= m.V & (m.s < 690) & (m.v < 250) & (m.v > 140)
    for sign in (-1, 1):                                        # big ears leaning back, orange inside
        d, t_ = m.line_d(m.u, m.v, [(256 + sign * 42, 170), (256 + sign * 68, 142), (256 + sign * 90, 108)])
        wide = np.interp(t_, (0.0, 0.45, 1.0), (18.0, 22.0, 4.0))
        front = 640 + np.clip(170 - m.v, 0, 70) * 0.5
        ear = (d <= wide) & (m.s >= front) & (m.s < front + 28)
        m.add(ear, HIDE)
        inner = ear & (d < wide - 8.5) & (t_ > 0.08)
        m.V[inner & (m.s < front + 5)] = False
        m.paint(inner & (m.s < front + 11), ORANGE)
        flank = inner & (m.s >= front + 9) & (m.s < front + 21) & ~np.roll(m.V, 1 if sign < 0 else -1, 0)
        m.paint(flank, ORANGE)
    for sign in (-1, 1):                                        # brow ledge over the eye, lowest at the front
        m.add(m.seg(m.pt(256 + sign * 40, 578, 161), m.pt(256 + sign * 66, 630, 148), 6 / m.p, 8 / m.p)[0], HIDE)
    m.mark('head')
    for pts in ([(596, 152), (598, 114), (612, 96), (622, 120), (634, 112), (642, 148)],
                [(628, 144), (640, 112), (662, 96), (686, 74), (680, 104), (694, 116), (690, 144)],
                [(678, 160), (692, 128), (714, 120), (730, 106), (722, 134), (716, 170)],
                [(690, 204), (712, 164), (756, 182), (728, 196), (716, 220)],
                [(690, 250), (704, 212), (736, 232), (714, 244), (712, 262)],
                [(682, 292), (690, 250), (718, 276), (704, 296)]):
        flame(m, pts)
    m.mark('head')
    for s0, front in ((658, 617), (815, 776)):
        foot(m, 193, s0, (19, 18), [(155, front + 16), (178, front), (201, front + 2), (221, front + 18)], 1.05, (2, 2, 3))
    skin = (head & (m.V))
    m.smooth((HIDE,), keep=skin)
    muscle_lava(m, 2)
    recolour(m, 2)
    sheen(m)
    readable(m)
    flats = flat_cheek(m, 580, 163, 9, 6, 70)
    flank_eye(m, 580, 163, EYE_ART[2], EYE_TONES, 70)
    front_slit(m, *flats)
    return m


# ─────────────────────────── stage 3 ───────────────────────────
# ── stage 3 head, traced from the blueprint: side profiles (s, v), half widths (s, du) and the horn outline ──
TOP_3 = ((531, 214), (534, 207), (539, 201), (546, 196), (555, 193), (565, 186), (576, 180), (590, 174), (602, 168), (612, 160),
         (624, 155), (652, 156), (668, 172), (674, 190))
LIP_3 = ((531, 219), (540, 224), (560, 223), (578, 219), (592, 213), (601, 213), (606, 240), (650, 238), (674, 224))
WIDE_3 = ((531, 19), (535, 26), (541, 32), (548, 34), (556, 35), (570, 39), (585, 45), (600, 50), (625, 53), (652, 49), (674, 36))
JAW_TOP_3 = ((538, 251), (560, 247), (575, 241), (590, 230), (604, 218))
JAW_LOW_3 = ((538, 265), (560, 270), (582, 265), (604, 250))
JAW_WIDE_3 = ((538, 27), (550, 37), (574, 43), (604, 46))
# one side's horn as (du, v) in the front view: three clear points on a single plate
HORN_3 = ((30, 152), (55, 112), (61, 143), (83, 119), (75, 156), (92, 168), (68, 193), (40, 188))


def curve(table, s):
    return np.interp(s, [a for a, _ in table], [b for _, b in table])


def inside(u, v, poly):
    hit = np.zeros(u.shape, bool)
    for (u0, v0), (u1, v1) in zip(poly, poly[1:] + poly[:1]):
        if v0 == v1:
            continue
        cross = ((v0 > v) != (v1 > v)) & (u < u0 + (v - v0) * (u1 - u0) / (v1 - v0))
        hit ^= cross
    return hit


def head_3(m):
    """Skull, snout with its stepped bridge, open jaws, teeth, horn crown and cheek flames of the last stage."""
    du = np.abs(m.u - m.cx)
    q = m.p
    m.V &= ~((m.s < 602) & (du < 60) & (m.v > 140) & (m.v < 295))
    # upper head: a rounded box between the profile lines, the lip drawn up towards the mouth corners
    top = curve(TOP_3, m.s)
    low = curve(LIP_3, m.s) - np.where(m.s < 602, 6 + 9 * np.clip(du / 42, 0, 1) ** 2, 0)
    mid, half = (top + low) / 2, (low - top) / 2 + 2.0
    t = np.clip(np.abs(m.v - mid) / half, 0, 1)
    wide = curve(WIDE_3, m.s) * (1 - t ** np.where(m.v < mid, 3.0, 6.0)) ** 0.28
    dome = 531 + 15 * np.clip(du / 36, 0, 1) ** 2.2 + 9 * np.clip(np.abs(m.v - 212) / 15, 0, 1) ** 2   # round tip
    upper = (m.s >= dome) & (m.s <= 674) & (du <= wide) & (m.v >= top) & (m.v <= low)
    m.add(upper, HIDE)
    bridge = (m.s >= 548) & (m.s <= 610) & (du < 15) & (m.v >= top - q * 1.1) & (m.v < top + q)
    m.add(bridge, HIDE)                                                     # the raised middle of the nose
    for sign in (-1, 1):
        corner = m.ell(256 + sign * 37, 622, 160, 17, 22, 13, 3.0)          # square forehead plates
        m.add(corner, HIDE)
        nostril = m.ell(256 + sign * 15, 540, 201, 8, 10, 7, 2.8)
        m.add(nostril, HIDE)
    brow_plate = ((m.v >= 143) & (m.v <= 180) & (m.s >= 590 + np.clip(175 - m.v, 0, 34) * 0.8) & (m.s <= 645)
                  & (du <= 43 - np.clip(175 - m.v, 0, 34) * 0.3))
    m.add(brow_plate, HIDE)
    # open mouth: a red back wall far behind, the slim lower jaw below the gap
    wall = (m.s >= 596) & (m.s < 608) & (du < 34) & (m.v > 208) & (m.v < 248)
    m.add(wall, h('8e2a1c'))
    bow = np.clip(du / curve(JAW_WIDE_3, m.s), 0, 1)
    jtop = curve(JAW_TOP_3, m.s) - 9 - 24 * bow ** 2.5
    jlow = curve(JAW_LOW_3, m.s) - 7 - 20 * bow ** 2.5
    jaw = (m.s >= 537 + 15 * np.clip(du / 30, 0, 1) ** 2.2) & (m.s <= 604) & (du <= curve(JAW_WIDE_3, m.s)) & (m.v >= jtop) & (m.v <= jlow)
    m.add(jaw, HIDE)
    lid = jaw & ~np.roll(jaw, -1, 2)
    m.paint(lid & (bow < 0.82) & (m.s > 544), MAW)
    m.paint(lid & (du < 11) & (m.s > 548), h('b03a2c'))                     # tongue
    for sign in (-1, 1):
        for a, b, r in (((14, 558, 258), (15, 557, 274), 6.5),):
            spike, _ = m.seg(m.pt(256 + sign * a[0], a[1], a[2]), m.pt(256 + sign * b[0], b[1], b[2]), r / q, 0.6)
            m.add(spike, HIDE)
    m.fine = []
    fine_teeth(m, upper, True, ((1, 3), (5, 3), (9, 4)), ((7, 3), (11, 4), (15, 3), (19, 3)))
    fine_teeth(m, jaw, False, ((1, 3), (5, 3), (9, 4)), ((8, 3), (12, 3), (16, 3), (20, 2)))
    # horn crown: the traced front outline, leaning back as it rises, two voxels and a half thick
    shape = inside(du, m.v, list(HORN_3))
    lean = 612 + np.clip(180 - m.v, -20, 80) * 0.9 + np.clip(du - 55, 0, 40) * 0.35
    crown = shape & (m.s >= lean) & (m.s < lean + 14)
    m.add(crown, HIDE_L)
    m.horns = crown
    for sign in (-1, 1):                                                    # one flame on each cheek
        for a, b, r in (((52, 608, 188), (68, 622, 168), 10), ((49, 612, 214), (62, 624, 204), 7)):
            tuft, along_ = m.seg(m.pt(256 + sign * a[0], a[1], a[2]), m.pt(256 + sign * b[0], b[1], b[2]), r / q, 0.7)
            m.add(tuft, FIRE)


def _teeth(m, jaw, sign, spots, down):
    for off, s, long in spots:
        x = int(round(m.pt(256 + sign * off, 0, 0)[0] - (m.X[0, 0, 0] - 0.5) - 0.5))
        y = int(round(m.pt(0, s, 0)[1] - (m.Y[0, 0, 0] - 0.5) - 0.5))
        for yy in (y, y + 1, y + 2):
            zs = np.nonzero(jaw[x, yy])[0]
            if len(zs):
                break
        else:
            continue
        lip = zs.min() if down else zs.max()
        for i in range(1, long + 1):
            z = lip - i if down else lip + i
            m.V[x, yy, z] = True
            m.C[x, yy, z] = np.array(TOOTH, np.float32)


def fine_teeth(m, jaw, down, front, side):
    """Teeth from blocks of half a voxel, standing in a row just inside the rim of a jaw. `front` = [(half voxels
    from the middle, length)], `side` = [(half voxels behind the tip, length)]; lengths in half voxels."""
    jaw = jaw & m.V
    mid = jaw.shape[0] // 2
    face = -1 if down else 1

    def put(x, y, wide_x, wide_y, long):
        # root in the lip of the column below the tooth's centre, then narrowing to one small block
        cx, cy = int(min(max(x + wide_x / 2, 0), jaw.shape[0] - 1)), int(y + wide_y / 2)
        zs = np.nonzero(jaw[cx, cy])[0]
        if not len(zs):
            return
        lip = zs.min() if down else zs.max() + 1
        for i in range(long):
            thin = 0.72 if i == long - 1 else 1.0                   # sturdy blocks, the tip only a little narrower
            sx = wide_x * (1.15 * thin if wide_x == 1 else 0.9)
            sy = wide_y * (1.15 * thin if wide_y == 1 else 0.9)
            a = lip + face * i * 0.5
            lo = (x + (wide_x - sx) / 2, y + (wide_y - sy) / 2, min(a, a + face * 0.5))
            hi = (lo[0] + sx, lo[1] + sy, max(a, a + face * 0.5))
            m.fine.append((lo, hi, TOOTH_D if i == 0 else TOOTH))

    first = int(np.nonzero(jaw.any(axis=(0, 2)))[0].min())
    for off, long in front:
        for sign in (-1, 1):
            x = mid + off * 0.5 if sign > 0 else mid - off * 0.5 - 1
            col = int(x + 0.5)
            ys = np.nonzero(jaw[col].any(1))[0]
            if len(ys):
                put(x, ys.min() + 0.05, 1, 0.5, long)
    for back, long in side:
        y = first + back * 0.5
        xs = np.nonzero(jaw[:, int(y + 0.5)].any(1))[0]
        if len(xs):
            put(xs.min() + 0.05, y, 0.5, 1, long)
            put(xs.max() + 0.45, y, 0.5, 1, long)


def eyes_3(m):
    """Big slanting eyes in sockets that wrap the corner between face and flank: a gold iris with a dark slit, seen
    from the front, from three quarters and from the side."""
    tones = dict(EYE_TONES)
    plain, lit = (np.array(h(c), np.float32) for c in PARTS['head'])
    head = m.V & (m.G == K.GROUPS.index('head') + 1) & (m.s < 676) & (np.abs(m.u - m.cx) < 62)
    m.C[head & (np.abs(m.C - lit).sum(-1) < .01)] = plain
    m.C[m.horns] = np.array(h('24252c'), np.float32)
    m.C[m.horns & ~np.roll(m.V, -1, 2)] = np.array(h('4a4c58'), np.float32)
    # one eye per side that runs from the face round the corner onto the flank, in a socket under the brow
    front = ((189, 'kk'), (187, 'kfk'), (184, 'kffk'), (182, 'kfyfk'))
    flank = ((181, 'kykfk'), (180, 'kfkfk'), (179, 'kffk'), (179, 'kffk'), (179, 'kfk'), (179, 'kk'))
    mid = m.V.shape[0] // 2
    yf = int(round(m.pt(0, 568, 0)[1] - (m.Y[0, 0, 0] - 0.5) - 0.5))
    corner_n = int(round(37 / m.p))                 # voxels from the middle to the corner
    for side in (-1, 1):
        def at(n):
            return mid + n - 1 if side > 0 else mid - n

        def z_of(top, j):
            return int(round((m.ground - top) / m.p - 0.5)) - j

        def put(x, y, z, tone):
            m.V[x, y, z] = True
            m.C[x, y, z] = tone
            m.G[x, y, z] = K.GROUPS.index('head') + 1

        for i, (top, col_) in enumerate(front):
            x = at(corner_n - len(front) + 1 + i)
            for j, c in enumerate(col_):
                z = z_of(top, j)
                m.V[x, :yf, z] = False
                for y in range(yf + 1, yf + 4):
                    put(x, y, z, np.array(HIDE, np.float32))
                put(x, yf, z, tones[c])
        for k, (top, col_) in enumerate(flank):
            y = yf + k
            for j, c in enumerate(col_):
                z = z_of(top, j)
                for n in range(corner_n + 1, corner_n + 10):        # open the flank in front of the eye
                    m.V[at(n), y, z] = False
                for n in range(corner_n - 2, corner_n):
                    put(at(n), y, z, m.C[at(n), y, z] if m.V[at(n), y, z] else np.array(HIDE, np.float32))
                put(at(corner_n), y, z, tones[c])
    du = np.abs(m.u - m.cx)
    ridge = head & (m.s < 572) & (du < 24) & ~np.roll(m.V, -1, 2)
    m.C[ridge] = lit
    hide = np.abs(m.C - plain).sum(-1) < .01
    edge = head & hide & (m.s < 600) & (m.v > 205) & (m.v < 232) & ~np.roll(m.V, 1, 2)
    m.C[edge] = GROOVE
    corner = head & (m.s >= 590) & (m.s < 606) & (m.v > 210) & (m.v < 222) & (du > 36)
    m.C[corner] = np.array(FIRE, np.float32)
    for side in (-1, 1):                                    # two dark nostrils on the front of the snout
        x = int(round(m.pt(256 + side * 11, 0, 0)[0] - (m.X[0, 0, 0] - 0.5) - 0.5))
        z = int(round((m.ground - 198) / m.p - 0.5))
        ys = np.nonzero(m.V[x, :, z])[0]
        if len(ys):
            m.C[x, ys[0], z] = np.array(INK, np.float32)
    brow = np.zeros(m.V.shape, bool)
    for side in (-1, 1):
        for a, b in (((14, 564, 183), (32, 570, 172)), ((32, 570, 172), (40, 594, 168))):
            brow |= m.seg(m.pt(256 + side * a[0], a[1], a[2]), m.pt(256 + side * b[0], b[1], b[2]), 4.5 / m.p, 6 / m.p)[0]
    new = brow & ~m.V
    m.V |= new
    m.C[new] = np.array(h(PARTS['head'][1]), np.float32)
    m.G[new] = K.GROUPS.index('head') + 1


def mace(m, u, s, v):
    """The morning star as on the sheet: a dark egg with a few ridges, short square spikes (orange foot, gold,
    yellow tip) all round it and three taller ones on top that read as a crown of flames."""
    q = m.p
    ball = m.ell(u, s, v, 33, 34, 35, 2.0)
    m.add(ball, HIDE)
    m.paint(ball & (np.abs((m.v - v) - (m.s - s) * 0.45) < q * 0.6), FIRE)        # one lava seam
    c = np.array(m.pt(u, s, v))
    spikes = [((0, 0, 1), 34), ((0, .65, .76), 26), ((0, -.65, .76), 26),
              ((0, 1, .1), 17), ((0, -1, .1), 17), ((0, .7, -.7), 15), ((0, -.7, -.7), 15)]
    for side in (-1, 1):
        spikes += [((side, 0, .15), 17), ((side * .7, .7, .2), 16), ((side * .7, -.7, .2), 16),
                   ((side * .7, 0, .72), 18), ((side * .65, .1, -.7), 14)]
    for d, length in spikes:
        d = np.array(d, float) / np.linalg.norm(d)
        spike, along_ = m.seg(c + d * 28 / q, c + d * (33 + length) / q, 10 / q, 0.55)
        spike &= ~ball
        m.add(spike, FIRE)
        m.paint(spike & (along_ > 0.4), GOLD)
        m.paint(spike & (along_ > 0.72), YELLOW)


def stage3():
    m = A.Axo(pitch=4.35, front_cx=256, ground=464, nose=533)
    q = m.p
    leg(m, [(88, 690, 280, 40), (104, 694, 345, 29), (108, 668, 400, 27), (104, 645, 445, 26)])
    leg(m, [(58, 815, 335, 46), (76, 808, 375, 30), (80, 850, 412, 22), (80, 830, 448, 22)])
    for sign in (-1, 1):
        u = 256 + sign * 96
        m.add(m.ell(u, 688, 272, 44, 39, 49, 2.0), HIDE)                  # shoulder boulder
        m.add(m.ell(u + sign * 16, 684, 250, 34, 31, 27, 2.0), HIDE)        # pauldron step on top
        m.add(m.ell(u + sign * 30, 692, 284, 22, 25, 27, 2.0), HIDE)        # deltoid bulge on the outside
        m.add(m.ell(u + sign * 2, 696, 334, 33, 32, 34, 2.0), HIDE)         # upper arm
        m.add(m.ell(256 + sign * 72, 815, 352, 31, 49, 51, 2.0), HIDE)      # thigh
        m.add(m.ell(256 + sign * 92, 808, 346, 20, 32, 34, 2.0), HIDE)      # thigh muscle
    m.mark('legs')
    body = m.ell(256, 735, 300, 62, 118, 74, 2.5)
    hump = m.ell(256, 698, 262, 66, 70, 72, 2.4)
    hips = m.ell(256, 822, 336, 58, 62, 46, 2.4)
    chest = m.ell(256, 682, 318, 66, 56, 78, 2.4)
    neck = m.seg(m.pt(256, 680, 265), m.pt(256, 625, 230), 46 / q, 36 / q)[0]
    torso = body | hump | hips | chest | neck
    m.add(torso, HIDE)
    for sign in (-1, 1):                                        # rounded ribs: no flat wall between the limbs
        m.add(m.ell(256 + sign * 40, 750, 306, 34, 42, 48, 2.0), HIDE)
    front = np.interp(m.v, [230, 270, 310, 350, 390], [598, 620, 638, 658, 690]) + ((m.u - 256) / 66) ** 2 * 18
    m.V &= ~((m.s < front) & (np.abs(m.u - 256) < 64) & (m.v > 252) & (m.v < 400))
    bib = (chest | body | neck) & (m.s < 668) & (np.abs(m.u - 256) < 72) & (m.v > 245)
    m.paint(bib, ORANGE)
    m.paint((body | hips | chest) & (m.v > 352) & (np.abs(m.u - 256) < 52), ORANGE)
    m.paint(bib & (m.v < 335) & (np.abs(m.u - 256) < 46), ORANGE_L)          # the lit upper plate
    plate_seams(m, torso & (m.s < 670), 30)
    plate_seams(m, torso & (m.v > 352), 26)
    m.mark('body')
    path = [(850, 346, 40), (895, 362, 29), (938, 358, 23), (974, 336, 19), (985, 302, 15), (976, 272, 13), (966, 250, 12)]
    before = m.V.copy()
    m.tube(path, HIDE)
    tail = m.V & ~before
    under = np.interp(m.s, [850, 895, 938, 974, 1010], [366, 372, 366, 340, 300])
    m.paint(tail & (m.v > under), ORANGE)
    m.paint(tail & (m.s > 978) & (m.v > 262), ORANGE)
    mace(m, 256, 966, 228)
    for pts in ([(786, 270), (800, 232), (836, 222), (826, 262), (812, 292)],
                [(808, 300), (822, 262), (852, 256), (846, 302)],
                [(830, 330), (846, 292), (874, 288), (868, 332)],
                [(862, 346), (874, 310), (894, 300), (894, 346)],
                [(894, 350), (904, 326), (916, 326), (918, 350)],
                [(932, 350), (942, 310), (960, 312), (954, 346)]):
        flame(m, pts)
    m.mark('tail')
    # great back plates of flame, broad and overlapping, traced from the side view
    for pts in ([(618, 182), (622, 142), (636, 122), (654, 110), (652, 142), (662, 186)],
                [(648, 192), (656, 150), (676, 122), (702, 104), (726, 93), (716, 128), (718, 196)],
                [(706, 214), (726, 172), (750, 146), (794, 134), (774, 162), (770, 224)],
                [(744, 244), (764, 204), (794, 184), (834, 190), (806, 208), (800, 254)],
                [(778, 272), (798, 238), (838, 232), (816, 250), (818, 286)]):
        flame(m, pts, 2)
    # jagged grey spikes over the shoulders, between the plates and the arms
    for sign in (-1, 1):
        for a, b, r in (((34, 700, 212), (68, 744, 144), 16), ((42, 728, 236), (76, 790, 192), 15),
                        ((46, 746, 262), (74, 806, 240), 13)):
            spike = m.seg(m.pt(256 + sign * a[0], a[1], a[2]), m.pt(256 + sign * b[0], b[1], b[2]), r / q, 0.6)[0]
            new = spike & ~m.V
            m.add(spike, HIDE)
            m.paint(new & ~np.roll(m.V, -1, 2), HIDE_L)
    m.mark('body')
    # head, traced from the blueprint
    head_3(m)
    head = m.V & (m.s < 674) & (m.v < 268) & (np.abs(m.u - 256) < 56)
    m.mark('head')
    for pts in ([(574, 180), (580, 160), (592, 148), (607, 136), (607, 160), (612, 180)],):
        flame(m, pts)
    m.mark('head')
    foot(m, 156, 650, (29, 26), [(107, 606), (139, 590), (175, 591), (206, 608)], 1.75, (2, 2, 4))
    foot(m, 175, 828, (23, 26), [(149, 792), (167, 781), (185, 782), (203, 794)], 1.5, (2, 2, 4))
    keep = head | (m.G == K.GROUPS.index('head') + 1)
    m.smooth((HIDE,), keep=keep)
    muscle_lava(m, 3)
    recolour(m, 3)
    sheen(m)
    readable(m)
    eyes_3(m)
    return m


if __name__ == '__main__':
    stages = {1: stage1, 2: stage2, 3: stage3}
    for n in (int(a) for a in (K.ARGS[1] if len(K.ARGS) > 1 else '1,2,3').split(',')):
        K.run(n, stages[n])
