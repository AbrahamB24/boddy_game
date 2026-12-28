"""Fachwerk kit: the shared parts of every building in the Hatchery style.

Every building script in tool/blender/buildings/ builds its smooth model from
THESE parts, and make_building.py turns it into the shipped voxel art. Three
things are fixed here so that no building can drift from another:

  * SCALE. 1 tile = 5 m (the Hatchery's door is 0.40 tiles = 2.0 m). Use m()
    to author in metres; the DIM table holds the norm sizes of doors,
    windows, storeys and the plinth. A building that needs a door uses
    DIM['door'], never a number of its own.
  * MATERIALS. One palette for all (base_materials()); a building adds only
    what is its own (eggs, fish, meat).
  * VOXEL SIZE. VOX is one block's edge in tiles, the same for every
    building (see make_building.voxelize). The Remesh modifier's own depth is
    RELATIVE to the model's size, so at one fixed depth a 10x10 castle would
    come out in blocks 2.5x coarser than a 4x3 hatchery.

Coordinates: x east, y north, z up, in tiles, origin at the footprint's
centre. The camera looks from +x/-y, so the SOUTH ('s', normal -y) and EAST
('e', normal +x) faces are the ones a player sees. Authoring happens with the
yard at z = G (pro_kit's ground height); make_building lowers the whole
scene so the yard lands at z = 0 — the game draws buildings on its own map
ground, without plinth or turf (user 2026-11-03).
"""
import math
import random

from mathutils import Vector

from pro_kit import (G, beam, blade_mat, box, cyl, ellipsoid, plain, rbox,  # noqa: F401
                     strands, tex_mat, tri_prism, blob)
import pro_kit as K

# ── scale ───────────────────────────────────────────────────
TILE_M = 5.0                      # metres per tile


def m(metres):
    """Metres -> tiles."""
    return metres / TILE_M


# Norm sizes, in tiles (metres in the comment). Width x height.
DIM = {
    'door': (m(1.0), m(2.0)),           # 1.0 x 2.0 m house door
    'door_wide': (m(1.4), m(2.2)),      # double door, shop / inn
    'gate': (m(2.6), m(3.0)),           # barn / workshop / wagon gate
    'window': (m(0.85), m(1.1)),        # ground-floor window
    'window_up': (m(1.0), m(1.3)),      # upper-floor window
    'window_small': (m(0.6), m(0.8)),   # loft / gable / stair window
    'plinth': m(0.5),                   # stone base under the timber frame
    'storey': m(3.5),                   # floor-to-floor, joists included
    'timber': m(0.26),                  # post / rail section
    'jetty': m(0.35),                   # upper floor overhang
    'person': m(1.8),                   # the reference figure in lineup.py
}

# One voxel's edge, in tiles: the block size of the shipped Hatchery
# (Remesh depth 8 at scale 0.99 over its 4.1822-tile bounding box, the render
# that was approved on 2026-11-03). 0.0165 tiles = 8.3 cm.
VOX = 4.1822 / (0.99 * 256)
# Plinth, rails and eaves sit on WHOLE voxels (user 2026-12-12: white lines between
# the beams): a voxel cut by two surfaces takes the plaster behind them.
DIM['plinth'] = 6 * VOX


def on_grid(h):
    """A height rounded to whole voxels (use for eaves and storeys)."""
    return round(h / VOX) * VOX


PITCH = 50.0                      # roof pitch, degrees
ROOF_THICK = 0.075                # tile slab thickness (gable_roof's default)
TP = math.tan(math.radians(PITCH))


# ── materials ───────────────────────────────────────────────
def base_materials():
    """The shared palette. Building scripts add their own keys to the dict."""
    M = {}
    # CHEERIER + MORE SATURATED (user 2026-11-09): the Hospital's 'vivid' set
    # is now the shared palette for every building.
    M['plaster'] = tex_mat('plaster', 'white_plaster_rough_01', 1.0,
                           tint=(1.0, 0.94, 0.80), sat=0.22, val=2.2,
                           rough=1.0, nstr=0.9, vary=0.05)
    M['timber'] = tex_mat('timber', 'dark_wood', 0.8, tint=(0.9, 0.58, 0.38),
                          sat=1.25, val=0.9, nstr=0.8, vary=0.12)
    M['planks'] = tex_mat('planks', 'weathered_planks', 0.7,
                          tint=(1.8, 1.15, 0.7), sat=1.35, val=1.3, nstr=0.9)
    M['roof'] = tex_mat('roof', 'clay_roof_tiles_02', 1.55,
                        tint=(1.32, 0.76, 0.52), sat=1.5, val=1.32,
                        nstr=1.5, vary=0.05)
    M['roof2'] = tex_mat('roof2', 'clay_roof_tiles_02', 1.55,
                         tint=(1.25, 0.72, 0.5), sat=1.5, val=1.2,
                         nstr=1.5, vary=0.05)
    M['stone'] = tex_mat('stone', 'old_stone_wall', 1.2,
                         tint=(1.2, 1.04, 0.86), sat=1.0, val=1.25,
                         nstr=1.2, vary=0.06)
    M['stone_dk'] = tex_mat('stone_dk', 'old_stone_wall', 1.2,
                            tint=(0.98, 0.86, 0.72), sat=1.0, val=1.0,
                            nstr=1.2, vary=0.10)
    M['cobble'] = plain('cobble', '#d2c4a6', rough=0.85, bump=0.55,
                        bump_scale=40, vary=0.14, speck='#a89878')
    M['grass'] = tex_mat('grass', 'leafy_grass', 1.4, tint=(0.88, 1.12, 0.45),
                         sat=1.7, val=1.1, nstr=0.7, vary=0.04)
    M['dirt'] = tex_mat('dirt', 'park_dirt', 1.2, tint=(1.05, 0.88, 0.62),
                        sat=1.0, val=0.95, nstr=0.8, vary=0.08)
    M['soil'] = tex_mat('soil', 'park_dirt', 1.0, tint=(0.75, 0.55, 0.38),
                        sat=1.0, val=0.7, nstr=1.0, vary=0.04)
    M['hay'] = tex_mat('hay', 'reed_roof_03', 0.55, tint=(1.55, 1.2, 0.62),
                       sat=1.3, val=1.4, nstr=1.0, vary=0.10)
    M['straw'] = plain('straw', '#e2b956', rough=0.85, bump=0.0, vary=0.18)
    M['straw_dk'] = plain('straw_dk', '#b8862f', rough=0.9, bump=0.0, vary=0.2)
    M['iron'] = plain('iron', '#3a3633', rough=0.5, metal=1.0, bump=0.05)
    M['gold'] = plain('gold', '#f2b632', rough=0.28, metal=1.0, bump=0.0)
    M['linen'] = plain('linen', '#ecd9ae', rough=0.95, bump=0.25,
                       bump_scale=120, vary=0.05)
    M['awning'] = plain('awning', '#e6cf9e', rough=0.95, bump=0.3,
                        bump_scale=140, vary=0.04)
    M['sack'] = plain('sack', '#c9ac78', rough=0.95, bump=0.35,
                      bump_scale=90, vary=0.12)
    M['leaf'] = plain('leaf', '#4fb01e', rough=0.7, bump=0.5, bump_scale=70,
                      vary=0.2, speck='#74c82e')
    M['leaf2'] = plain('leaf2', '#7cc934', rough=0.7, bump=0.5, bump_scale=70,
                       vary=0.2, speck='#a2da44')
    M['stem'] = plain('stem', '#4f7a22', rough=0.8, bump=0.0)
    M['teal'] = plain('teal', '#1fa89c', rough=0.7, vary=0.1)
    M['red'] = plain('red', '#e0402a', rough=0.7, vary=0.1)
    M['mustard'] = plain('mustard', '#f0b020', rough=0.7, vary=0.1)
    M['pane'] = plain('pane', '#15232a', rough=0.12, bump=0.0, vary=0.0)
    M['pane_glow'] = plain('pane_glow', '#ffb14a', rough=0.4, bump=0.0,
                           emit='#ff9a2e', emit_strength=3.0, vary=0.0)
    M['lamp'] = plain('lamp', '#ffd07a', rough=0.3, bump=0.0, emit='#ffc060',
                      emit_strength=9.0, vary=0.0)
    M['blade'] = blade_mat('blade', '#3e6f1b', '#c4cf45')
    M['blade2'] = blade_mat('blade2', '#4f8420', '#e0d654')
    for k, c in {'fl_red': '#d8352c', 'fl_blue': '#4b6fd8', 'fl_white': '#f4f0e6',
                 'fl_pink': '#e982b4', 'fl_yel': '#f2cf3a'}.items():
        M[k] = plain(k, c, rough=0.6, bump=0.0, vary=0.1)
    return M


# ── face helpers ────────────────────────────────────────────
# ALL FOUR SIDES are modelled (user 2026-11-03: "alle Seiten gleich
# modelliert, damit später Drehungen möglich sein würden"): 's' south
# (normal -y), 'n' north (+y), 'e' east (+x), 'w' west (-x). `fixed` is the
# wall plane's y (s, n) or x (e, w); `a` runs along the wall.
OUT = {'s': (0, -1), 'n': (0, 1), 'e': (1, 0), 'w': (-1, 0)}


def P(face, fixed, a, z, off=0.0):
    """A point on a wall: `a` runs along it, `off` pushes it outward."""
    ox, oy = OUT[face]
    if face in ('s', 'n'):
        return Vector((a, fixed + oy * off, z))
    return Vector((fixed + ox * off, a, z))


def D(face, along, depth, h):
    """Box dimensions for something lying flat on a wall."""
    return (along, depth, h) if face in ('s', 'n') else (depth, along, h)


def timber_off(face, fixed, t):
    """How far out (from the wall plane) a timber of thickness t is centred, so its
    OUTER plane lies on a voxel boundary: a voxel cut by the beam face and the
    plaster behind it takes the plaster (user 2026-12-12). Returns (off, reach)."""
    sgn = OUT[face][0] + OUT[face][1]
    want = fixed + sgn * 0.0367
    outer = (math.ceil(want / VOX - 1e-6) if sgn > 0 else math.floor(want / VOX + 1e-6)) * VOX
    reach = abs(outer - fixed)
    return reach - t / 2, reach


# Optional per-face tweak a building sets around a wing call: {face: {'ext': h}} cuts the top
# plate over every opening of that face and lifts the two posts beside it by h (a window that
# reaches above the plate). Empty = nothing changes for any other building.
WALL_EXTRA = {}


def wall_frame(M, face, fixed, a0, a1, z0, z1, nb, braces=(), t=3 * VOX,
               mid=False, holes=(), mid_through=False, sill_gaps=(), mid_over=False):
    """The half-timber: sill, plate, posts and diagonal braces on one wall.

    holes = [(a, w)] - openings (windows, doors) on this wall. Posts, braces
    and the mid rail keep out of them, so no timber ever crosses a pane.
    Rails stop at the outer post's centre and posts stop at the rails'
    centres, so no two end faces sit coplanar (that z-fights as black squares).
    """
    xs = [a0 + (a1 - a0) * i / nb for i in range(nb + 1)]
    off, reach = timber_off(face, fixed, t)
    spans = [(a - (w / 2 + w * 0.36 + 0.02), a + (w / 2 + w * 0.36 + 0.02))
             for a, w in holes]
    # posts keep out of the shutters too (they used to hide them)
    pspans = [(a - (w / 2 + w * 0.36 + 0.04), a + (w / 2 + w * 0.36 + 0.04)) for a, w in holes]

    def hit(lo, hi):
        return any(hi > l and lo < h for l, h in spans)
    # the sill, cut where a DOOR stands on it (a door's own case is its frame;
    # a beam across the doorway blocked it, user 2026-12-02)
    segs0 = [(a0, a1)]
    for ga, gw in sill_gaps:
        rposts = [p for i, p in enumerate(xs)
                  if not (any(l < p < h for l, h in pspans) and 0 < i < nb)]
        lo = max([p for p in rposts if p <= ga - gw / 2 - t] or [a0])   # to the nearest posts,
        hi = min([p for p in rposts if p >= ga + gw / 2 + t] or [a1])   # so no stub is left
        nxt = []
        for l, h in segs0:
            if hi <= l or lo >= h:
                nxt.append((l, h))
                continue
            if lo > l:
                nxt.append((l, lo))
            if hi < h:
                nxt.append((hi, h))
        segs0 = nxt
    e = reach                            # the corner: the other face's beams stand this far out
    for l, h in segs0:
        l, h = (l - e if l == a0 else l), (h + e if h == a1 else h)
        beam(P(face, fixed, l, z0 + t / 2, off), P(face, fixed, h, z0 + t / 2, off),
             t, M['timber'])
    _x = WALL_EXTRA.get(face)
    _gaps = []
    if _x and holes:
        _rp = [p for i, p in enumerate(xs) if not (any(l < p < h for l, h in pspans) and 0 < i < nb)]
        for l, h in sorted(pspans):
            lo = max([p for p in _rp if p <= l] or [a0])
            hi = min([p for p in _rp if p >= h] or [a1])
            _gaps.append((lo, hi))
    _cur = a0 - e
    for lo, hi in _gaps:
        if lo > _cur:
            beam(P(face, fixed, _cur, z1 - t / 2, off), P(face, fixed, lo, z1 - t / 2, off), t, M["timber"])
        _cur = max(_cur, hi)
    if a1 + e > _cur:
        beam(P(face, fixed, _cur, z1 - t / 2, off), P(face, fixed, a1 + e, z1 - t / 2, off), t, M["timber"])
    for lo, hi in _gaps:                  # the posts beside the opening run on up past the plate
        for pa_ in (lo, hi):
            if a0 < pa_ < a1:
                _h = _x['ext'] if 'tan' not in _x else max(0.05, (_x['half'] - abs(pa_ - _x['center'])) * _x['tan'] - 0.1)
                beam(P(face, fixed, (round(pa_ / VOX - 0.5) + 0.5) * VOX, z1 - t / 2, off),
                     P(face, fixed, (round(pa_ / VOX - 0.5) + 0.5) * VOX, z1 + _h, off), 3 * VOX, M['timber'])
    if mid and not (_x and _x.get('nomid')):
        zm = (z0 + z1) / 2
        segs = []
        cur = a0
        # mid_through: the storey rail is one unbroken beam, the openings above
        # and below it do not cut it (user 2026-11-09: two walls lacked it)
        for l, h in ([] if mid_through else sorted(spans)):
            if l > cur + 0.05:
                segs.append((cur, min(l, a1)))
            cur = max(cur, h)
        if a1 > cur + 0.05:
            segs.append((cur, a1))
        # A rail runs from post to post: snapped inward to the nearest posts
        # left standing, so it never stops in the middle of a plaster panel
        # (beside a door it did, user 2026-11-03).
        posts = [a for i, a in enumerate(xs)
                 if not (any(l < a < h for l, h in pspans) and 0 < i < nb)]
        for l, h in segs:
            inside = [a for a in posts if l - 1e-6 <= a <= h + 1e-6]
            if len(inside) < 2:
                continue
            beam(P(face, fixed, inside[0], zm, off),
                 P(face, fixed, inside[-1], zm, off), 3 * VOX, M["timber"])
        if mid_over:                     # one beam through the whole wall, standing proud of the posts
            beam(P(face, fixed, a0, zm, off + VOX), P(face, fixed, a1, zm, off + VOX), 3 * VOX, M["timber"])
    # A post is WHOLE voxels wide and centred on a voxel (user 2026-12-12: a
    # white sliver of plaster split some posts where one straddled the grid)
    tp = 3 * VOX

    def snap(a):
        return (round(a / VOX - 0.5) + 0.5) * VOX
    for i, a in enumerate(xs):
        if any(l < a < h for l, h in pspans) and 0 < i < nb:
            continue
        if i in (0, nb):
            # ONE solid corner column, 4 voxels square, both outer planes on the
            # grid: two posts side by side left a 1-voxel sliver of plaster between
            # them (user 2026-12-12). The other face builds the very same square.
            edge = (math.floor((a - 0.0367) / VOX + 1e-6) if i == 0 else math.ceil((a + 0.0367) / VOX - 1e-6)) * VOX
            ac = edge + 2 * VOX if i == 0 else edge - 2 * VOX
            dep = 4 * VOX
            rbox(P(face, fixed, ac, (z0 + z1) / 2, reach - dep / 2),
                 D(face, 4 * VOX, dep, z1 - z0), (0, 0, 0), M['timber'], bevel=0.002)
            continue
        ae = snap(a)
        beam(P(face, fixed, ae, z0 + t / 2, off),
             P(face, fixed, ae, z1 - t / 2, off), tp, M['timber'])
    for i in braces:
        if hit(xs[i], xs[i + 1]):
            continue
        sgn = 1 if i % 2 == 0 else -1
        pa = P(face, fixed, xs[i], z0 + t / 2 if sgn > 0 else z1 - t / 2, off * 0.6)
        pb = P(face, fixed, xs[i + 1], z1 - t / 2 if sgn > 0 else z0 + t / 2, off * 0.6)
        beam(pa, pb, t * 0.8, M['timber'])
    return xs


def window_w(w):
    """The width a window really gets: a whole number of voxels (12 for a
    normal one, 7 for a small one), so the openings come out the same each time."""
    return (7 if w < 0.15 else 12) * VOX


def _room_lit(face, fixed, zc):
    key = f'{face}{round(fixed, 1)}:{int((zc - G) / 0.5)}'
    return sum(ord(c) * (i + 3) for i, c in enumerate(key)) % 100 < 85


def window(M, face, fixed, a, zc, w, h, shut='teal', glow=False, planter=None, ph=None, sill=True):
    """A framed window with a cross, stone sill, shutters, flower box.

    BUILT ON THE VOXEL GRID (user 2026-11-09: some lit windows came out wrong -
    panes of 1 to 3 voxels, the frame lit, half a pane). Every edge sits on a
    voxel boundary: frame and cross are 2 voxels, each pane 3 voxels wide, the
    pane is one layer deep and the frame two layers proud of it. A small window
    is one pane in a frame. The voxel grid is world-aligned, so the centre is
    snapped to it (the yard is lowered by G before voxelising)."""
    V = VOX
    small = w < 0.15
    nfr, ncr = 2, (0 if small else 2)
    if small:
        nw, nh = 7, 10
    else:
        pw = 3
        ph = ph or (5 if h > 0.24 else 4)
        nw, nh = 2 * nfr + ncr + 2 * pw, 2 * nfr + ncr + 2 * ph
    w, h = nw * V, nh * V
    a = round((a - w / 2) / V) * V + w / 2
    zc = round((zc - G - h / 2) / V) * V + h / 2 + G
    sg = OUT[face][0] + OUT[face][1]
    if sg > 0:                                  # the first voxel layer outside the wall
        c1 = (math.floor(fixed / V - 0.5 + 1e-6) + 1.5) * V
    else:
        c1 = (math.ceil(fixed / V - 0.5 - 1e-6) - 0.5) * V
    d1 = abs(c1 - fixed)
    # LIT BY ROOM (user 2026-12-23): the windows of one wall and one storey belong to one room, so they are all lit or
    # all dark, and most rooms are lit. The caller's `glow` no longer decides.
    glow = _room_lit(face, fixed, zc)
    pane = M['pane_glow'] if glow else M['pane']
    # the pane fills ONLY the opening: under the frame its edge would tie with the
    # frame's outer face and light the rim (user 2026-11-09)
    rbox(P(face, fixed, a, zc, d1), D(face, w - 2 * nfr * V, 0.9 * V, h - 2 * nfr * V), (0, 0, 0), pane, bevel=0)

    def part(u0, u1, v0, v1, dep=1.9):           # voxel units from the window's lower left
        uc = a - w / 2 + (u0 + u1) / 2 * V
        vc = zc - h / 2 + (v0 + v1) / 2 * V
        rbox(P(face, fixed, uc, vc, d1 + (dep / 2 - 0.45) * V), D(face, (u1 - u0) * V, dep * V, (v1 - v0) * V),
             (0, 0, 0), M['timber'], bevel=0)
    part(0, nfr, 0, nh)
    part(nw - nfr, nw, 0, nh)
    part(nfr, nw - nfr, 0, nfr)
    part(nfr, nw - nfr, nh - nfr, nh, 1.1)
    if not small:                               # the cross: as strong as the frame
        pw_ = (nw - 2 * nfr - ncr) // 2
        ph_ = (nh - 2 * nfr - ncr) // 2
        part(nfr + pw_, nfr + pw_ + ncr, nfr, nh - nfr)
        part(nfr, nw - nfr, nfr + ph_, nfr + ph_ + ncr)
    if sill:
        rbox(P(face, fixed, a, zc - h / 2 - 0.02, 0.03), D(face, w + 0.1, 0.07, 0.03), (0, 0, 0), M['stone'])
    if shut:
        sw = w * 0.36
        for sgn in (-1, 1):
            c = P(face, fixed, a + sgn * (w / 2 + sw / 2 + 0.03), zc, 0.03)
            d = D(face, sw, 0.02, h)
            box(c.x, c.y, c.z - h / 2, d[0], d[1], d[2], M[shut], bevel=0.003)
    if planter:
        c = P(face, fixed, a, zc - h / 2 - 0.075, 0.07)
        rbox(c, D(face, w + 0.04, 0.07, 0.06), (0, 0, 0), M['planks'])
        flowers(face, fixed, a, zc - h / 2 - 0.04, w, planter)


def _flowers(face, fixed, a, z, w, cols):
    rnd = random.Random(int(a * 977) + 3)
    for i in range(7):
        aa = a + (i / 6 - 0.5) * w * 0.9
        p = P(face, fixed, aa, z, 0.07 + rnd.uniform(-0.01, 0.01))
        h = rnd.uniform(0.04, 0.08)
        beam(p, p + Vector((0, 0, h)), 0.006, K._mats['stem'], bevel=0)
        ellipsoid(p.x, p.y, p.z + h, 0.017, 0.017, 0.014,
                  K._mats[rnd.choice(cols)], seg=8, rings=6)
        ellipsoid(p.x, p.y, p.z + 0.02, 0.03, 0.03, 0.03, K._mats['leaf'],
                  seg=8, rings=6)


def door(M, face, fixed, a, w, h, z0, step="stone", lamps='pair'):
    """A plank door in a timber case, iron straps, ring handle, stone step.

    Everything stands on WHOLE voxels (user 2026-12-13: errors in the beams at
    the Castle's hall door): the leaf is one voxel proud of the wall, the case
    two voxels, the straps lie on the leaf; centre line, width and heights are
    snapped, so no sliver of plaster shows between the case and the leaf and
    the case has no ragged second outline."""
    V = VOX
    ac = round(a / V) * V                    # the door's centre line on a voxel line
    w = max(2, round(w / V / 2)) * 2 * V     # an even number of voxels wide
    z0 = round(z0 / V) * V
    h = round(h / V) * V
    t = 2 * V
    rbox(P(face, fixed, ac, z0 + h / 2, V / 2), D(face, w, V, h), (0, 0, 0),
         M['planks'], bevel=0)
    for da in (-w / 2 - V, w / 2 + V):
        beam(P(face, fixed, ac + da, z0, V), P(face, fixed, ac + da, z0 + h + V, V),
             t, M['timber'], bevel=0)
    beam(P(face, fixed, ac - w / 2 - t, z0 + h + V, V),
         P(face, fixed, ac + w / 2 + t, z0 + h + V, V), t, M['timber'], bevel=0)
    for fz in (0.2, 0.75):
        zs = math.floor((z0 + h * fz) / V) * V + V / 2
        beam(P(face, fixed, ac - w / 2, zs, 1.5 * V),
             P(face, fixed, ac + w / 2, zs, 1.5 * V), V, M['iron'], bevel=0)
    c = P(face, fixed, ac + w * 0.3, z0 + h * 0.5, 2 * V)
    ellipsoid(c.x, c.y, c.z, 0.012, 0.012, 0.012, M['iron'], seg=8, rings=6)
    rbox(P(face, fixed, ac, z0 - 0.012, 0.09), D(face, w + 0.2, 0.18, 0.045),
         (0, 0, 0), M[step])
    if lamps == 'pair':                      # a lantern each side, high, all at the same height (user 2026-12-23)
        for sg in (-1, 1):
            wall_lamp(M, face, fixed, ac + sg * (w / 2 + 5 * V + 0.06), z0 + h * 0.9)
    elif lamps == 'top':                       # one over the middle
        wall_lamp(M, face, fixed, ac, z0 + h + 0.2)


# ── roofs ────────────────────────────────────────────────────
def gable_roof(M, cx, cy, z0, length, span, axis, mat, oh=0.15, oe=0.16,
               thick=0.075, pitch=PITCH):
    """Two tile slabs meeting at a ridge. z0 = eave height of the WALL top.
    axis = the ridge's direction ('x' or 'y'). Returns the ridge height.

    The slabs SIT ON the walls: their underside runs through the wall top's
    outer edge, so the tiles are one roof-thickness above the plaster. Laid
    with their TOP on that edge (as before 2026-11-03) the wall's top corner
    poked through every eave and voxelised as a pale streak along the roof."""
    tp = math.tan(math.radians(pitch))
    s = span / 2.0
    rise = s * tp
    zr = z0 + rise + thick / math.cos(math.radians(pitch))
    reach = s + oh
    slope = reach / math.cos(math.radians(pitch))
    d = reach / 2.0
    p = math.radians(pitch)
    for sgn in (-1, 1):
        top_c = (zr - d * tp)
        nz, nh = math.cos(p), math.sin(p)
        cz = top_c - thick / 2 * nz
        off = d * sgn - thick / 2 * nh * sgn
        if axis == 'x':
            c = (cx, cy + off, cz)
            eul = (-p * sgn, 0, 0)
            dims = (length + 2 * oe, slope + 0.02, thick)
        else:
            c = (cx + off, cy, cz)
            eul = (0, p * sgn, 0)
            dims = (slope + 0.02, length + 2 * oe, thick)
        rbox(c, dims, eul, mat, bevel=0.012)
    if axis == 'x':
        rbox((cx, cy, zr + 0.012), (length + 2 * oe, 0.1, 0.1),
             (math.radians(45), 0, 0), M['roof2'], bevel=0.01)
    else:
        rbox((cx, cy, zr + 0.012), (0.1, length + 2 * oe, 0.1),
             (0, math.radians(45), 0), M['roof2'], bevel=0.01)
    return zr


def gable_fill(M, face, fixed, a0, a1, z_base, pitch=PITCH, depth=0.07,
               mat='plaster'):
    """The plain plaster triangle of a gable, its sloped edges SUNK a little
    under the roof's top surface. gable_roof lays the tiles' top exactly on
    the triangle's edge, and two coincident faces voxelise as a streak of
    plaster across the roof. Every face builds INWARD from its wall plane."""
    tp = math.tan(math.radians(pitch))
    mid, half = (a0 + a1) / 2, (a1 - a0) / 2
    # up INTO the roof slab (which sits a thickness above the wall line, see
    # gable_roof), but short of its top
    sink = 0.04
    lift = ROOF_THICK / math.cos(math.radians(pitch))
    pts = ((a0, z_base), (a1, z_base), (mid, z_base + half * tp + lift - sink))
    if face == 's':
        tri_prism(*pts, fixed, fixed + depth, M[mat], axis='x')
    elif face == 'n':
        tri_prism(*pts, fixed - depth, fixed, M[mat], axis='x')
    elif face == 'w':
        tri_prism(*pts, fixed, fixed + depth, M[mat], axis='y')
    else:
        tri_prism(*pts, fixed - depth, fixed, M[mat], axis='y')


GABLE_WINDOW = False                   # T.wing sets it: a centred attic window sits above the collar


GABLE_COLLAR = 0.45                   # collar beam height as a fraction of the gable rise


def gable_wall(M, face, fixed, a0, a1, z_base, pitch=PITCH, depth=0.07,
               king=True, emblem_z=None):
    """The plaster triangle of a gable end on any face, with its king
    post and two rafter braces. Returns the apex height."""
    tp = math.tan(math.radians(pitch))
    mid, half = (a0 + a1) / 2, (a1 - a0) / 2
    rise = half * tp
    gable_fill(M, face, fixed, a0, a1, z_base, pitch, depth)
    if king:
        # A real gable frame (user 2026-11-03: "Balken, welche ins Nichts
        # führen"): two RAFTERS from the apex down into both corners, where
        # they sit on the wall plate; a COLLAR beam between them; and the
        # KING POST standing on the collar up to the apex. The rafters lie
        # just under the tiles — gable_roof lifts the slab a full thickness
        # above this edge, so they cannot poke through it any more.
        apex = z_base + rise
        t = 3 * VOX
        goff, _ = timber_off(face, fixed, t)
        dz = t / 2 + 0.004                   # rafter top flush under the slab
        top = apex - dz / math.cos(math.radians(pitch))
        for sgn in (-1, 1):
            beam(P(face, fixed, mid, top, goff),
                 P(face, fixed, mid + sgn * half, z_base, goff), t,
                 M['timber'])
        if GABLE_COLLAR is None:             # no collar, no king post (the gable window stays clear)
            return z_base + rise
        zc = z_base + rise * GABLE_COLLAR
        reach = (top - zc) / tp               # rafter half-width at the collar
        beam(P(face, fixed, mid - reach, zc, goff),
             P(face, fixed, mid + reach, zc, goff), t, M['timber'])
        zpost = zc + 0.24 if (GABLE_WINDOW and rise >= 0.5) else zc      # leave the window clear
        beam(P(face, fixed, mid, zpost, goff), P(face, fixed, mid, top, goff),
             t, M["timber"])
    return z_base + rise


def chimney(M, x, y, z_top_of_roof_base, h=0.62):
    box(x, y, z_top_of_roof_base, 0.22, 0.22, h, M['stone'], bevel=0.01)
    box(x, y, z_top_of_roof_base + h - 0.02, 0.28, 0.28, 0.05, M['stone_dk'],
        bevel=0.008)
    for dx in (-0.05, 0.05):
        cyl(x + dx, y, z_top_of_roof_base + h + 0.03, 0.036, 0.03, 0.1, M['roof2'],
            seg=12)


# ── the guild sign: what makes the purpose readable at a glance ──
def hanging_sign(M, face, fixed, a, z, emblem, size=m(1.4), reach=None,
                 board='planks'):
    """A wrought bracket out of the wall with a board hanging from it.

    emblem(center: Vector, size, normal_off) draws the symbol on the board's
    outer face; it is the building's trade mark (an egg, a fish, a ham) and
    must read as a SILHOUETTE at map scale, so keep it big and in one
    contrasting material. size is the board's width; it is ~1.4 m, larger
    than a real sign, because at 5 m a tile a real one is two voxels wide.
    """
    reach = reach or size * 1.25
    off = 0.02
    sgn = 1
    tip = a + sgn * reach
    beam(P(face, fixed, a, z, off), P(face, fixed, tip, z, off), 0.03, M['timber'])
    beam(P(face, fixed, a, z - reach * 0.6, off),
         P(face, fixed, a + sgn * reach * 0.7, z - 0.01, off), 0.022, M['timber'])
    ca = a + sgn * reach * 0.55
    bh = size * 0.8
    for da in (-size * 0.3, size * 0.3):
        beam(P(face, fixed, ca + da, z, off), P(face, fixed, ca + da, z - 0.06, off),
             0.008, M['iron'], bevel=0)
    c = P(face, fixed, ca, z - 0.06 - bh / 2, off)
    rbox(c, D(face, size, 0.025, bh), (0, 0, 0), M[board])
    emblem(P(face, fixed, ca, z - 0.06 - bh / 2, off + 0.02), size)


# ── yard props ───────────────────────────────────────────────
def barrel(M, x, y, r=0.085, h=0.2, z=None):
    z0 = G if z is None else z
    # The hoops sit ON the barrel's real profile (user 2026-11-09: the straps did
    # not fit): it bulges from 0.88 r at the ends to r in the middle, and each
    # hoop takes the radius of the body at its height, plus a clear 0.012 on top.
    def prof(f):
        return r * (0.88 + 0.12 * (1 - abs(f - 0.5) * 2))
    cyl(x, y, z0, prof(0), prof(0.5), h * 0.5, M['planks'], seg=24)
    cyl(x, y, z0 + h * 0.5, prof(0.5), prof(1), h * 0.5, M['planks'], seg=24)
    # whole rings (user 2026-11-09: no single dots): wide, clearly proud of the
    # staves so the voxeliser keeps every one as a closed circle
    # (user 2026-12-12: hoops only 1-2 voxels high, but a closed circle all round):
    # 2 voxels tall, on the grid, 1.2 voxels proud, 32 segments, three of them
    for fz in (0.12, 0.50, 0.78):
        rr = prof(fz) + 1.2 * VOX
        zh = z0 + round(h * fz / VOX) * VOX
        cyl(x, y, zh, rr, rr, 2 * VOX, M['iron'], seg=32)
    cyl(x, y, z0 + h - 0.002, r * 0.86, r * 0.86, 0.006, M['timber'], seg=16)


def sack(M, x, y, s=1.0, rot=0.0, key='sack'):
    ellipsoid(x, y, G + 0.07 * s, 0.075 * s, 0.062 * s, 0.085 * s, M[key], egg=0.35,
              tilt=(0, 0, rot))
    ellipsoid(x, y, G + 0.152 * s, 0.026 * s, 0.026 * s, 0.022 * s, M[key], seg=10,
              rings=6)


def _cm(M, name):
    """Crate materials, made on demand so every building's palette has them."""
    if name not in M:
        spec = {'crate': ('#c9a062', 0.85), 'crate_dk': ('#7a4a26', 0.85), 'apple': ('#c8352a', 0.5)}[name]
        M[name] = plain(name, spec[0], rough=spec[1], bump=0.25, bump_scale=90)
    return M[name]


CRATE_KINDS = (1, 2, 3, 6, 9, 1, 4, 6, 9, 2)         # the user's picks 2026-12-13 (1 2 3 6 9, 4 improved)


def crate(M, x, y, s=0.14, rot=0.0, z=None, kind=None):
    """A wooden crate in one of the picked designs (kind 1 slatted-plank crate with braces, 2 slat
    crate, 3 open apple crate, 4 iron-banded chest, 6 iron-bound crate, 9 panelled timber crate);
    kind=None picks one by position so a yard shows a mix."""
    z0 = G if z is None else z
    if kind is None:
        kind = CRATE_KINDS[int(abs(x * 37.0 + y * 91.0) * 10) % len(CRATE_KINDS)]
    # straps and frames stay straight and unbroken only on the voxel grid (user review 2026-12-23)
    rot = round(rot / (math.pi / 2)) * (math.pi / 2)
    x, y, s = round(x / VOX) * VOX, round(y / VOX) * VOX, round(s / VOX / 2) * 2 * VOX
    c, sn = math.cos(rot), math.sin(rot)
    h = s / 2
    lt, dk, ir = _cm(M, 'crate'), _cm(M, 'crate_dk'), M['iron']

    def pt(u, v, zz):
        return (x + c * u - sn * v, y + sn * u + c * v, zz)

    def rb(u, v, zc, size, mat, bevel=0.002):
        rbox(pt(u, v, zc), size, (0, 0, rot), mat, bevel=bevel)

    pw = max(0.022, s * 0.15)
    posts = ((-1, -1), (1, -1), (-1, 1), (1, 1))
    if kind == 1:                                   # plank crate: horizontal slats on every face, dark frame, brace
        rb(0, 0, z0 + s / 2, (s - 0.012, s - 0.012, s - 0.006), dk)
        n = 4
        for i in range(n):
            zz = z0 + pw + (s - 2 * pw) * (i + 0.5) / n
            hh = (s - 2 * pw) / n * 0.8
            for sg in (-1, 1):
                rb(sg * (h - 0.004), 0, zz, (0.012, s - 2 * pw, hh), lt, 0.001)
                rb(0, sg * (h - 0.004), zz, (s - 2 * pw, 0.012, hh), lt, 0.001)
        for su, sv in posts:
            rb(su * (h - pw / 2), sv * (h - pw / 2), z0 + s / 2, (pw, pw, s), M['timber'])
        for zz in (z0 + pw / 2, z0 + s - pw / 2):
            for sg in (-1, 1):
                rb(sg * (h - 0.004), 0, zz, (0.016, s - 0.01, pw), M['timber'], 0.001)
                rb(0, sg * (h - 0.004), zz, (s - 0.01, 0.016, pw), M['timber'], 0.001)
        lo, hi, d = z0 + pw, z0 + s - pw, h + 0.006
        for sg in (-1, 1):
            beam(pt(sg * d, -(h - pw), lo), pt(sg * d, h - pw, hi), 0.014, M['timber'], bevel=0.001)
            beam(pt(-(h - pw), sg * d, lo), pt(h - pw, sg * d, hi), 0.014, M['timber'], bevel=0.001)
    elif kind == 2:                                 # slat crate: dark gaps between horizontal slats
        rb(0, 0, z0 + s / 2, (s - 0.02, s - 0.02, s - 0.02), dk)
        n = 5
        for i in range(n):
            zz = z0 + s * (i + 0.5) / n
            for sg in (-1, 1):
                rb(sg * (h - 0.005), 0, zz, (0.014, s, s / n * 0.72), lt, 0.001)
                rb(0, sg * (h - 0.005), zz, (s, 0.014, s / n * 0.72), lt, 0.001)
        for su, sv in posts:
            rb(su * (h - pw / 2), sv * (h - pw / 2), z0 + s / 2, (pw, pw, s), M['timber'])
    elif kind == 3:                                 # open apple crate with vertical slats
        hh = s * 0.62
        n = 6
        for sg in (-1, 1):
            for i in range(n):
                u = -h + s * (i + 0.5) / n
                rb(sg * (h - 0.005), u, z0 + hh / 2, (0.012, s / n * 0.78, hh), lt, 0.001)
                rb(u, sg * (h - 0.005), z0 + hh / 2, (s / n * 0.78, 0.012, hh), lt, 0.001)
        rb(0, 0, z0 + 0.01, (s - 0.01, s - 0.01, 0.02), dk)
        for su, sv in posts:
            rb(su * (h - 0.012), sv * (h - 0.012), z0 + hh / 2, (0.026, 0.026, hh), M['timber'])
        ap = _cm(M, 'apple')
        for i in range(3):
            for j in range(3):
                px, py, pz = pt(-h * 0.55 + i * h * 0.55, -h * 0.55 + j * h * 0.55, z0 + hh - 0.005)
                ellipsoid(px, py, pz, s * 0.15, s * 0.15, s * 0.13, ap, seg=10, rings=6)
    elif kind == 6:                                 # dark crate bound in iron, brass studs
        rb(0, 0, z0 + s / 2, (s, s, s), dk)
        for sg in (-1, 1):
            rb(sg * (h + 0.001), 0, z0 + s / 2, (0.008, s, s * 0.12), ir, 0)
            rb(0, sg * (h + 0.001), z0 + s / 2, (s + 0.018, 0.008, s * 0.12), ir, 0)
            for zz in (z0 + s * 0.08, z0 + s * 0.92):
                rb(sg * (h + 0.001), 0, zz, (0.008, s, s * 0.07), ir, 0)
                rb(0, sg * (h + 0.001), zz, (s + 0.018, 0.008, s * 0.07), ir, 0)
        for su, sv in posts:
            for zz in (z0 + s * 0.06, z0 + s * 0.94):
                px, py, pz = pt(su * (h - 0.01), sv * (h - 0.01), zz)
                ellipsoid(px, py, pz, 0.011, 0.011, 0.011, M['gold2'] if 'gold2' in M else M['gold'], seg=8, rings=5)
    elif kind == 9:                                 # heavy timber crate: frame, recessed light panels, overhanging lid
        pq = s * 0.2
        rb(0, 0, z0 + s * 0.42, (s - 0.02, s - 0.02, s * 0.84), dk)
        for sg in (-1, 1):
            rb(sg * (h - 0.007), 0, z0 + s * 0.42, (0.012, s - pq * 1.1, s * 0.84 - pq * 1.1), lt, 0.001)
            rb(0, sg * (h - 0.007), z0 + s * 0.42, (s - pq * 1.1, 0.012, s * 0.84 - pq * 1.1), lt, 0.001)
        for su, sv in posts:
            rb(su * (h - pq / 2), sv * (h - pq / 2), z0 + s * 0.42, (pq, pq, s * 0.84), M['timber'])
        rb(0, 0, z0 + s * 0.92, (s + 0.04, s + 0.04, s * 0.16), M['timber'], 0.004)
        rb(0, 0, z0 + s * 1.0, (s * 0.5, s * 0.1, s * 0.05), dk)
    else:                                           # 4: the chest - planked body, arched lid, iron bands, lock, feet
        d = s * 0.78                                # depth (local v)
        bh = s * 0.58
        rb(0, 0, z0 + bh / 2 + 0.01, (s, d, bh), dk, 0.003)
        for i in range(1, 4):                       # plank joints
            zz = z0 + 0.01 + bh * i / 4
            for sg in (-1, 1):
                rb(sg * (h + 0.0005), 0, zz, (0.004, d, 0.004), M['timber'], 0)
                rb(0, sg * (d / 2 + 0.0005), zz, (s, 0.004, 0.004), M['timber'], 0)
        for su in (-1, 1):                          # feet
            for sv in (-1, 1):
                rb(su * (h - 0.015), sv * (d / 2 - 0.015), z0 + 0.005, (0.03, 0.03, 0.02), M['timber'], 0.001)
        layers = 5
        zb = z0 + 0.01 + bh
        hw = d / 2
        rise = hw * 0.85
        for k in range(layers):                     # the lid: an arch of stacked slabs
            t0, t1 = math.asin(k / layers), math.asin((k + 1) / layers)
            wk = 2 * hw * math.cos((t0 + t1) / 2)
            rb(0, 0, zb + rise * (k + 0.5) / layers, (s + 0.01, wk, rise / layers + 0.001), dk, 0.001)
        for u in (-0.32, 0.32):                     # two iron bands over body and lid
            rb(u * s, 0, z0 + 0.01 + bh / 2, (0.03, d + 0.008, bh + 0.004), ir, 0)
            for k in range(layers):
                t0, t1 = math.asin(k / layers), math.asin((k + 1) / layers)
                wk = 2 * hw * math.cos((t0 + t1) / 2) + 0.008
                rb(u * s, 0, zb + rise * (k + 0.5) / layers, (0.03, wk, rise / layers + 0.003), ir, 0)
        rb(0, -d / 2 - 0.006, zb - 0.01, (s * 0.1, 0.01, s * 0.15), M['gold2'] if 'gold2' in M else M['gold'], 0.001)   # lock plate
        rb(0, -d / 2 - 0.012, zb - 0.014, (0.012, 0.004, 0.02), ir, 0)


def hay_bale(M, x, y, z, sx, sy, sz, rot=0.0):
    rbox((x, y, z + sz / 2), (sx, sy, sz), (0, 0, rot), M['hay'], bevel=0.02)
    for f in (-0.28, 0.28):
        c = Vector((f * sx, 0, 0))
        c = Vector((x + c.x * math.cos(rot), y + c.x * math.sin(rot), z + sz / 2))
        rbox(c, (0.014, sy + 0.012, sz + 0.012), (0, 0, rot), M['iron'], bevel=0)


def hay_scatter(M, cx, cy, r, n, seed=1):
    rnd = random.Random(seed)
    lst = []
    for _ in range(n):
        a = rnd.uniform(0, 6.28)
        d = r * math.sqrt(rnd.random())
        p = Vector((cx + math.cos(a) * d, cy + math.sin(a) * d, G + 0.004))
        b = rnd.uniform(0, 6.28)
        L = rnd.uniform(0.05, 0.11)
        q = p + Vector((math.cos(b) * L, math.sin(b) * L, rnd.uniform(0, 0.018)))
        lst.append((p, q, 0.006))
    strands(lst, M['straw'], 'hayscatter')


def _bush(M, x, y, r=0.22, seed=0, flowers_cols=None):
    rnd = random.Random(seed)
    for i in range(6):
        a = rnd.uniform(0, 6.28)
        d = rnd.uniform(0, r * 0.7)
        rr = r * rnd.uniform(0.5, 0.85)
        ellipsoid(x + math.cos(a) * d, y + math.sin(a) * d, G + rr * 0.75,
                  rr, rr, rr * 0.85, M['leaf'] if i % 2 else M['leaf2'], seg=14,
                  rings=10)
    if flowers_cols:
        for i in range(10):
            a = rnd.uniform(0, 6.28)
            d = rnd.uniform(0.3, 1.0) * r
            ellipsoid(x + math.cos(a) * d, y + math.sin(a) * d,
                      G + rnd.uniform(0.12, 0.3), 0.022, 0.022, 0.02,
                      M[rnd.choice(flowers_cols)], seg=8, rings=6)


def _flower_patch(M, cx, cy, n, cols, seed, rx=0.18, ry=0.12):
    rnd = random.Random(seed)
    for _ in range(n):
        x = cx + rnd.uniform(-rx, rx)
        y = cy + rnd.uniform(-ry, ry)
        h = rnd.uniform(0.05, 0.11)
        beam((x, y, G), (x, y, G + h), 0.006, M['stem'], bevel=0)
        ellipsoid(x, y, G + h, 0.02, 0.02, 0.016, M[rnd.choice(cols)], seg=8,
                  rings=6)


PLOT = None     # (W, H) of the plot, set by make_building: cobble paths end exactly at the tile border


def _to_border(p, eps=0.16, inset=0.05):
    if not PLOT:
        return p
    hx, hy = PLOT[0] / 2, PLOT[1] / 2
    x, y = p
    if abs(abs(x) - hx) < eps:
        x = math.copysign(hx - inset, x)
    if abs(abs(y) - hy) < eps:
        y = math.copysign(hy - inset, y)
    return (x, y)


def cobble_path(M, pts, seed=5, width=0.27):
    """Rounded cobbles along a polyline [(x, y), ...] at yard level. The ends that run to the plot
    edge stop exactly at the tile border (user review 2026-12-23: the road starts there)."""
    pts = [tuple(_to_border(tuple(p)) if i in (0, len(pts) - 1) else tuple(p)) for i, p in enumerate(pts)]
    rnd = random.Random(seed)
    half = width / 2
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i] + (0,)), Vector(pts[i + 1] + (0,))
        L = (b - a).length
        n = int(L / 0.115) + 1
        dirv = (b - a).normalized()
        nrm = Vector((-dirv.y, dirv.x, 0))
        for k in range(n + 1):
            for side in (-half, 0.0, half):
                p = a + dirv * (L * k / max(n, 1)) + nrm * (side + rnd.uniform(-0.03, 0.03))
                p += dirv * rnd.uniform(-0.03, 0.03)
                if PLOT:                                                       # never past the tile border
                    p.x = max(-PLOT[0] / 2 + 0.05, min(PLOT[0] / 2 - 0.05, p.x))
                    p.y = max(-PLOT[1] / 2 + 0.05, min(PLOT[1] / 2 - 0.05, p.y))
                sx = rnd.uniform(0.085, 0.135)
                sy = rnd.uniform(0.085, 0.125)
                ellipsoid(p.x, p.y, G + 0.004, sx * 0.62, sy * 0.62, 0.03,
                          M['cobble'], seg=12, rings=7,
                          tilt=(0, 0, rnd.uniform(0, 3.14)))


DOOR_LAMPS = []    # (face, fixed, a) of the standard door lamps; ad-hoc lanterns next to them are skipped


def lantern(M, face, fixed, a, z):
    for (lf, lx, la) in DOOR_LAMPS:
        if lf == face and abs(lx - fixed) < 0.12 and abs(la - a) < 0.45:
            return
    beam(P(face, fixed, a, z + 0.05, 0.012), P(face, fixed, a, z + 0.05, 0.075),
         0.014, M['iron'], bevel=0)
    c = P(face, fixed, a, z, 0.085)
    ellipsoid(c.x, c.y, c.z, 0.026, 0.026, 0.04, M['lamp'], seg=10, rings=8)


def person(M, x, y, rot=0.0):
    """A 1.8 m reference figure (lineup checks only, never in a building)."""
    h = DIM['person']
    if 'skin' not in M:
        M['skin'] = plain('skin', '#d9a47a', rough=0.6, bump=0.0)
        M['cloth'] = plain('cloth', '#3d5f8f', rough=0.9, bump=0.0)
    cyl(x, y, G, 0.035, 0.03, h * 0.5, M['cloth'], seg=10)
    cyl(x, y, G + h * 0.5, 0.045, 0.04, h * 0.36, M['cloth'], seg=10)
    ellipsoid(x, y, G + h * 0.93, 0.024, 0.024, 0.03, M['skin'], seg=10, rings=8)


# ── moving parts (user 2026-11-03: "Kleider wiegen sich im Wind, Blumen
#    wanken, Licht flackert von einer Kerze") ──────────────────────────────
# Everything built inside `with anim(...)` becomes ONE moving layer: it is
# voxelised on its own, cut out of the map's base picture and drawn by the app
# leaning about `pivot` (AnimatedBuildingArt). The pivot is in authoring
# coordinates (yard at z = G): the line a hanging thing hangs from, the ground
# a plant grows out of.
#
# Kinds and their defaults (amp, period in seconds):
#   'sway'  washing, flowers, bushes, a cat's tail: shear about the pivot
#   'bob'   something floating: up and down
#   'rock'  a boat rolling: the whole layer turns about the pivot by amp radians, no distortion
# Light needs no group: every emissive material becomes a glow/flicker layer
# by itself (see GLOW_LAYERS in make_building.py).
ANIMS = []
_ANIM_DEFAULTS = {'sway': (0.10, 2.8), 'bob': (0.006, 3.0), 'rock': (0.04, 3.2),
                  'frame': (0.0, 14.0), 'frameLoad': (0.2, 14.0), 'frameRope': (0.2, 14.0), 'frameCycle': (0.0, 3.0), 'frameCycleEmblem': (0.0, 3.0)}


class anim:
    def __init__(self, name, kind='sway', pivot=(0, 0, 0), amp=None, extra=None,
                 period=None):
        a, p = _ANIM_DEFAULTS[kind]
        self.spec = dict(name=name, kind=kind, pivot=tuple(pivot),
                         amp=a if amp is None else amp,
                         period=p if period is None else period, extra=extra)

    def __enter__(self):
        import bpy
        self._before = set(bpy.data.objects)
        return self

    def __exit__(self, *exc):
        import bpy
        new = [o for o in bpy.data.objects if o not in self._before]
        for o in new:
            o['anim'] = self.spec['name']
        if new:
            ANIMS.append(self.spec)
        return False


def reset_anims():
    ANIMS.clear()
    DOOR_LAMPS.clear()


# ── trees like the map's (user 2026-11-09) ───────────────────
# ONE tree size for every building (user 2026-11-09: proportions identical
# everywhere; if there is no room the footprint grows, the tree does not shrink).
TREE_S = {'conifer': 1.6, 'broadleaf': 1.5}


def map_tree(M, x, y, kind='conifer', s=None, name=None):
    """The MAP's own tree (terrain_voxel's voxel props), scaled by s. At s = 1
    it is ~0.65 tiles tall — already much smaller than the old firs, so it
    never hides the building. It sways like every other plant."""
    import terrain_voxel as TV
    s = TREE_S[kind] if s is None else s
    v = TV.tree_conifer() if kind == 'conifer' else TV.tree_broadleaf()
    with anim(name or f'tree{x:+.2f}{y:+.2f}', 'sway', pivot=(x, y, G), amp=0.05,
              period=5.0):
        ob = TV.build_mesh(v, 'maptree')
        ob.location = (x, y, G)
        ob.scale = (s, s, s)
    return ob


# ── the road apron (user 2026-11-09) ──────────────────────────
ROAD_STEP = 1 / 18      # make_roads.STEP
ROAD_HALF_W = 0.28      # make_roads.HALF_W


def road_apron(M, W, H, face, k, depth=0.5):
    """The building's path IS the road: from the entrance cell's outer edge
    `depth` tiles inwards, the very carriageway of make_roads.py (0.56 wide,
    dirt bed, rounded cobbles on the same 1/18 grid, kerb stones outside), so
    the road tile in front of the entrance continues into it seamlessly."""
    if 'bed' not in M:
        M['bed'] = tex_mat('road_bed', 'park_dirt', 1.0, tint=(0.85, 0.70, 0.52),
                           sat=1.0, val=0.75, nstr=1.0, vary=0.05)
        M['cobble2'] = plain('cobble2', '#bfae8e', rough=0.85, bump=0.55,
                             bump_scale=40, vary=0.14, speck='#988a70')
    ex, ey = entrance_point(W, H, face, k)
    inward = {'s': (0, 1), 'n': (0, -1), 'e': (-1, 0), 'w': (1, 0)}[face]
    tang = (-inward[1], inward[0])
    rnd = random.Random(77 + k)
    n_u = round(1 / ROAD_STEP)
    n_v = int(round(depth / ROAD_STEP))
    for j in range(n_v):
        v = ROAD_STEP * (j + 0.5)
        for i in range(n_u):
            u = -0.5 + ROAD_STEP * (i + 0.5)
            px = ex + tang[0] * u + inward[0] * v
            py = ey + tang[1] * u + inward[1] * v
            if abs(u) <= ROAD_HALF_W:
                box(px, py, G, ROAD_STEP, ROAD_STEP, 0.014, M['bed'], bevel=0)
                r = ROAD_STEP * rnd.uniform(0.40, 0.47)
                sl = ROAD_STEP / 2 - r
                ellipsoid(px + rnd.uniform(-sl, sl), py + rnd.uniform(-sl, sl),
                          G + 0.016, r, r * rnd.uniform(0.85, 1.0), 0.022,
                          M['cobble' if rnd.random() < 0.7 else 'cobble2'],
                          seg=12, rings=7, tilt=(0, 0, rnd.uniform(0, 3.14)))
            elif abs(u) <= ROAD_HALF_W + ROAD_STEP:
                box(px, py, G, ROAD_STEP * 0.9, ROAD_STEP * 0.9, 0.032,
                    M['stone_dk'], bevel=0)


# ── the entrance (user 2026-11-03) ──────────────────────────
# One whole footprint cell on the edge, where the building's path meets the
# road. ENTRANCE = (face, k): the k-th cell along that face, counted in the
# direction of increasing x (faces s, n) or y (faces e, w).
def entrance_point(W, H, face, k):
    """The middle of the entrance cell's OUTER edge — where the path ends."""
    if face == 's':
        return (-W / 2 + k + 0.5, -H / 2)
    if face == 'n':
        return (-W / 2 + k + 0.5, H / 2)
    if face == 'e':
        return (W / 2, -H / 2 + k + 0.5)
    return (-W / 2, -H / 2 + k + 0.5)


def entrance_grid(W, H, face, k):
    """(cx, cy, dx, dy) for kBuildingEntrance. Grid x = Blender x, but grid y
    runs the other way: Blender SOUTH (-y) is the grid's +y side (the map's
    lower-left edge, the one facing the camera)."""
    if face == 's':
        return (k, H - 1, 0, 1)
    if face == 'n':
        return (k, 0, 0, -1)
    if face == 'e':
        return (W - 1, H - 1 - k, 1, 0)
    return (0, H - 1 - k, -1, 0)


# ── plants move by themselves ───────────────────────────────
# Every flower box, flower patch and bush is its own swaying layer, rooted
# where it grows. On a face the camera does not see the layer comes out empty
# and anim_pass drops it, so the hidden sides cost nothing.
def flowers(face, fixed, a, z, w, cols):
    p = P(face, fixed, a, z, 0.07)
    with anim(f'box_{face}{fixed:+.2f}{a:+.2f}{z:.2f}', 'sway',
              pivot=(p.x, p.y, z), amp=0.25, period=3.1):
        _flowers(face, fixed, a, z, w, cols)


def bush(M, x, y, r=0.22, seed=0, flowers_cols=None):
    with anim(f'bush{x:+.2f}{y:+.2f}', 'sway', pivot=(x, y, G), amp=0.06,
              period=4.4):
        _bush(M, x, y, r, seed, flowers_cols)


def flower_patch(M, cx, cy, n, cols, seed, rx=0.18, ry=0.12):
    with anim(f'patch{cx:+.2f}{cy:+.2f}', 'sway', pivot=(cx, cy, G),
              amp=0.25, period=3.4):
        _flower_patch(M, cx, cy, n, cols, seed, rx, ry)


def entrance_turned(W, H, face, k, r):
    """The entrance after r quarter turns CLOCKWISE on the map: returns
    (W', H', face', k') for entrance_grid. Turning clockwise seen from above
    maps (x, y) -> (y, -x) and swaps the footprint's sides on odd turns."""
    x, y = entrance_point(W, H, face, k)
    w, h = W, H
    for _ in range(r % 4):
        x, y = y, -x
        w, h = h, w
    eps = 1e-6
    if abs(y + h / 2) < eps:
        return w, h, 's', int(math.floor(x + w / 2))
    if abs(y - h / 2) < eps:
        return w, h, 'n', int(math.floor(x + w / 2))
    if abs(x - w / 2) < eps:
        return w, h, 'e', int(math.floor(y + h / 2))
    return w, h, 'w', int(math.floor(y + h / 2))


def snapc(a):
    """Snap a coordinate to the CENTRE of a voxel (for 3-voxel posts)."""
    return (round(a / VOX - 0.5) + 0.5) * VOX


# ── wall lanterns at doors (user 2026-12-23: all on one height, high enough; most doors a pair, one each side,
#    or one in the middle above) ──
_WALL_LAMPS = [0]


def wall_lamp(M, face, fixed, a, z):
    """An iron bracket out of the wall carrying one lit lantern (centre height z), flicker material by count."""
    DOOR_LAMPS.append((face, fixed, a))
    if 'lampA' not in M:
        import civic_kit
        civic_kit.lamp_mats(M)
    keys = ['lampA', 'lampB', 'lampC', 'lampD', 'lampE', 'lampF']
    key = keys[_WALL_LAMPS[0] % len(keys)]
    _WALL_LAMPS[0] += 1
    V = VOX
    a = round(a / V) * V
    rbox(P(face, fixed, a, z + 0.06, 0.05), D(face, 0.03, 0.1, 0.03), (0, 0, 0), M['iron'], bevel=0)        # arm
    rbox(P(face, fixed, a, z + 0.045, 0.1), D(face, 0.05, 0.05, 0.03), (0, 0, 0), M['iron'], bevel=0)       # cap
    rbox(P(face, fixed, a, z, 0.1), D(face, 0.06, 0.06, 0.07), (0, 0, 0), M[key], bevel=0)                   # the flame
    rbox(P(face, fixed, a, z - 0.045, 0.1), D(face, 0.05, 0.05, 0.02), (0, 0, 0), M['iron'], bevel=0)       # base
