"""The Hospital (healing hut), rebuilt 1:1 from the user's reference picture
(2026-12-13): a stone infirmary with terracotta roofs (7 x 6 tiles).

Layout as the camera sees it in the reference (x east, y north, camera from +x/-y):

    nave (ridge along y) on the west side: pointed windows between stepped
        buttresses, three dormers on the court slope, cross finials, an eight-sided
        apse with a cone roof at its south end
    arcade wing (ridge along x) on the north side: round arches on columns, open to
        the court, beds inside, a door in the back wall, the red-cross banner on
        its east gable
    court: well in a cobble ring, raised herb beds, potion stall against the nave,
        the patients' cart; ONE straight path from the open gate to the arcade door
    low stone wall, a stone arch over the gate (high enough to walk under), shield
"""
import math
import random

from civic_kit import *  # noqa: F401,F403
from pro_kit import plain, tex_mat
import fw_kit as F
import town_kit as T

ID = 'healing_hut'
W, H = 7, 6
ENTRANCE = ('s', 3)
WALKWAY_TO = [(3, 3)]
HEADROOM = 1.0
GLOW = {'pane_glow': ('glow', 0.45, 6.0), **LAMP_GLOW}

NX0, NX1 = -2.7, -1.3               # nave, x range (moved 0.3 east: room to the west wall)
NY0, NY1 = -1.2, 2.98                # nave, y range: runs to the plot line like the wing (user 2026-12-13)
EAVE = G + F.on_grid(1.12)
WX0, WX1 = -1.3, 1.6                # arcade wing, x range
WY0, WY1 = 1.78, 2.98               # its y range: its back wall IS the north plot wall
WEAVE = G + F.on_grid(0.8)
APSE = ((NX0 + NX1) / 2, NY0, 0.7)  # x, y, radius
WALL_Y, WALL_X, WALL_N = -2.93, 3.43, 2.93
CHIMNEY = (-2.0, -0.2, EAVE + 1.05)


def cart(M, x, y):
    """A small hand cart that carries the patients (user 2026-11-09): a plank bed
    with low sides on two wheels, handles pointing to the path (west), a blanket
    with the red cross and a pillow on it."""
    zb = G + 0.095
    rbox((x, y, zb), (0.34, 0.2, 0.025), (0, 0, 0), M['planks'], bevel=0.003)
    for sy in (-1, 1):                                          # the long sides
        rbox((x, y + sy * 0.1, zb + 0.04), (0.34, 0.02, 0.055), (0, 0, 0), M['timber'], bevel=0.003)
    for sx in (-1, 1):                                          # the head and foot boards
        rbox((x + sx * 0.17, y, zb + 0.04), (0.02, 0.2, 0.055), (0, 0, 0), M['timber'], bevel=0.003)
    rbox((x + 0.02, y, zb + 0.03), (0.24, 0.15, 0.035), (0, 0, 0), M['flag_w'], bevel=0.004)   # blanket
    rbox((x + 0.02, y, zb + 0.054), (0.13, 0.04, 0.014), (0, 0, 0), M['flag_r'], bevel=0.001)   # its cross: four equal arms
    rbox((x + 0.02, y, zb + 0.054), (0.04, 0.13, 0.014), (0, 0, 0), M['flag_r'], bevel=0.001)
    ellipsoid(x + 0.12, y, zb + 0.048, 0.04, 0.055, 0.025, M['flag_w'], seg=10, rings=6)         # pillow
    beam((x, y - 0.14, G + 0.07), (x, y + 0.14, G + 0.07), 0.02, M['timber'], bevel=0.003)       # axle
    for sy in (-1, 1):                                          # the wheels: disc, hub, two spokes
        wy = y + sy * 0.13
        ellipsoid(x, wy, G + 0.07, 0.07, 0.014, 0.07, M['planks'], seg=16, rings=8)
        rbox((x, wy + sy * 0.012, G + 0.07), (0.012, 0.012, 0.15), (0, 0, 0), M['timber'], bevel=0.002)
        rbox((x, wy + sy * 0.012, G + 0.07), (0.15, 0.012, 0.012), (0, 0, 0), M['timber'], bevel=0.002)
        ellipsoid(x, wy + sy * 0.016, G + 0.07, 0.02, 0.016, 0.02, M['iron'], seg=8, rings=5)
    for sy in (-1, 1):                                          # the two handles, down to grip height
        beam((x - 0.17, y + sy * 0.08, zb + 0.02), (x - 0.46, y + sy * 0.08, G + 0.085), 0.02,
             M['timber'], bevel=0.003)
    beam((x - 0.46, y - 0.08, G + 0.085), (x - 0.46, y + 0.08, G + 0.085), 0.022, M['timber'], bevel=0.003)



def cross_finial(M, x, y, z):
    box(x, y, z, 0.07, 0.07, 0.05, M['stone_dk'], bevel=0.004)
    box(x, y, z + 0.05, 0.045, 0.045, 0.16, M['stone'], bevel=0.004)          # equal arms: 0.16 up and across
    box(x, y, z + 0.05 + 0.058, 0.16, 0.045, 0.045, M['stone'], bevel=0.004)



def lancet(M, face, fixed, a, zc, tall=True, ph=13):
    """A tall pointed stone-framed window: two grid-built windows over each other
    with a stone transom, jambs, a pointed arch of two slanted beams, a sill."""
    V = F.VOX
    h = (6 + 2 * ph) * V                                   # one big window, twice as high (user 2026-12-14)
    zc = G + round((zc - G - h / 2) / V) * V + h / 2
    z2 = zc
    F.window(M, face, fixed, a, zc, *F.DIM['window_up'], None, True, ph=ph)
    hw = 6 * V + 0.035
    zlo, zhi = zc - h / 2, z2 + h / 2
    if tall:
        rbox(F.P(face, fixed, a, (zc + z2) / 2, 0.03), F.D(face, 12 * V, 0.05, 2 * V), (0, 0, 0), M['stone_dk'], bevel=0)
    for s in (-1, 1):
        rbox(F.P(face, fixed, a + s * hw, (zlo + zhi) / 2, 0.03), F.D(face, 0.05, 0.05, zhi - zlo + 0.03), (0, 0, 0), M['stone_dk'], bevel=0.003)
        beam(F.P(face, fixed, a + s * hw, zhi, 0.03), F.P(face, fixed, a, zhi + 0.13, 0.03), 0.05, M['stone_dk'], bevel=0.003)


def buttress(M, x, y, face):
    """A stepped buttress on an east/west face (out = +x for 'e')."""
    sg = 1 if face == 'e' else -1
    box(x + sg * 0.05, y, G, 0.11, 0.1, 0.72, M['stone_dk'], bevel=0.005)
    box(x + sg * 0.035, y, G + 0.72, 0.08, 0.1, EAVE - G - 0.72 - 0.02, M['stone_dk'], bevel=0.005)


def portal(M, x1, a):
    """The big main entrance on the nave's court face: a wide double door in a deep
    stone surround, steps, and a tiled hood on two posts."""
    w, h = 0.46, 0.62
    T.arch_door(M, 'e', x1, a, w, h)
    for s in (-1, 1):                                   # posts of the hood
        beam((x1 + 0.3, a + s * (w / 2 + 0.17), G), (x1 + 0.3, a + s * (w / 2 + 0.17), G + h + 0.2), 0.035, M['stone'], bevel=0.003)
        box(x1 + 0.3, a + s * (w / 2 + 0.17), G, 0.1, 0.1, 0.04, M['stone_dk'], bevel=0.004)
    rbox((x1 + 0.15, a, G + h + 0.26), (0.36, w + 0.42, 0.03), (0, 0.4, 0), M['roof'], bevel=0.004)


def nave(M):
    x0, x1, y0, y1 = NX0, NX1, NY0, NY1
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    pl = F.DIM['plinth']
    box(xm, ym, G, x1 - x0 + 0.06, y1 - y0 + 0.06, pl, M['stone_dk'], bevel=0.01)
    box(xm, ym, G + pl, x1 - x0, y1 - y0, EAVE - G - pl, M['stone'], bevel=0.008)
    for by in (-0.95, -0.15, 0.65):                            # buttresses on the court side, windows between
        buttress(M, x1, by, 'e')
    for a in (-0.55, 0.25):
        lancet(M, 'e', x1, a, G + 0.46, tall=False)
    portal(M, x1, 1.2)
    for by in (-0.95, -0.2, 0.55, 1.3, 2.05, 2.8):
        buttress(M, x0, by, 'w')
    for a in (-0.58, 0.17, 0.92, 1.67, 2.42):
        lancet(M, 'w', x0, a, G + 0.46, tall=False)
    for k in (-0.42, 0.0, 0.42):                               # the back: three very tall windows side by side
        lancet(M, 'n', y1, xm + k, G + 0.5, tall=False, ph=17)
    ridge = F.gable_roof(M, xm, ym, EAVE, y1 - y0, x1 - x0, 'y', M['roof'], oh=0.07, oe=0.03)
    F.gable_fill(M, 's', y0, x0, x1, EAVE, mat='stone')
    F.gable_fill(M, 'n', y1, x0, x1, EAVE, mat='stone')
    F.window(M, 'n', y1, xm, EAVE + 0.4, *F.DIM['window_up'], None, True, ph=11)   # and one very big window in the gable
    d = 0.33
    zd = ridge - (d + 0.32) * math.tan(math.radians(F.PITCH)) - 0.02
    for a in (-0.7, 0.3, 1.3):                              # three dormers on the court slope
        T.dormer(M, xm + d, a, zd, 'e', oe=0.17)
    for a in (-0.7, 0.3, 1.3, 2.3):                          # four on the west slope, spread evenly
        T.dormer(M, xm - d, a, zd, 'w', oe=0.17)
    F.chimney(M, CHIMNEY[0], CHIMNEY[1], ridge - 0.5, 0.6)
    F.chimney(M, CHIMNEY[0], 1.8, ridge - 0.5, 0.6)                 # the second chimney
    with F.anim('flag_nave', 'sway', pivot=(xm, 0.8, ridge + 0.05), amp=0.06, period=3.4):
        cross_flag(M, xm, 0.8, ridge + 0.05, 0.9, 0.3)
    return ridge


def half_cone(x, y, z, r1, r2, h, mat, y_cut, seg=32):
    """A cone with everything north of y_cut cut away (the cut face is closed)."""
    import bmesh
    from mathutils import Vector
    import pro_kit as PK
    bm = bmesh.new()
    bm.loops.layers.uv.verify()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h, calc_uvs=True)
    for v in bm.verts:
        v.co = Vector((v.co.x + x, v.co.y + y, v.co.z + z + h / 2))
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, y_cut, 0), plane_no=(0, 1, 0), clear_outer=True)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return PK._put(PK._mesh('halfcone', bm), mat, 0.0, True)


def diag_lancet(M, x, y, ang, dist, zc, w=0.2, h=0.53):
    """The same pointed window as the nave's, on a slanted face: lit pane, timber frame
    with the cross, stone jambs, pointed arch, sill (user 2026-12-14: all windows alike)."""
    ca, sa = math.cos(ang), math.sin(ang)
    rot = (0, 0, ang + math.pi / 2)

    def pt(u, off, z):
        return (x + ca * (dist + off) - sa * u, y + sa * (dist + off) + ca * u, z)
    rbox(pt(0, 0.03, zc), (w, 0.03, h), rot, M['pane_glow'], bevel=0)
    for s in (-1, 1):
        rbox(pt(s * w / 2, 0.04, zc), (0.035, 0.045, h + 0.035), rot, M['timber'], bevel=0)
    for dz in (-1, 1):
        rbox(pt(0, 0.04, zc + dz * h / 2), (w + 0.035, 0.045, 0.035), rot, M['timber'], bevel=0)
    rbox(pt(0, 0.045, zc), (0.03, 0.045, h), rot, M['timber'], bevel=0)
    rbox(pt(0, 0.045, zc), (w, 0.045, 0.03), rot, M['timber'], bevel=0)
    hw = w / 2 + 0.035
    for s in (-1, 1):
        rbox(pt(s * hw, 0.03, zc), (0.05, 0.05, h + 0.06), rot, M['stone_dk'], bevel=0.003)
        beam(pt(s * hw, 0.03, zc + h / 2 + 0.03), pt(0, 0.03, zc + h / 2 + 0.16), 0.05, M['stone_dk'], bevel=0.003)
    rbox(pt(0, 0.05, zc - h / 2 - 0.03), (w + 0.12, 0.08, 0.04), rot, M['stone'], bevel=0.003)


def apse(M):
    """The eight-sided apse at the nave's south end. Built from eight stone slabs
    turned so the south and east/west faces lie on the voxel grid: those get real
    grid-built windows, the two diagonal faces get slanted frames."""
    x, y, r = APSE
    wall = F.on_grid(0.92)
    pl = F.DIM['plinth']
    ap = r * math.cos(math.pi / 8)
    fw = 2 * r * math.sin(math.pi / 8)

    def ring(depth, inset, z0, h, mat, grow=0.0):
        for i in range(8):
            a = i * math.pi / 4
            d = ap + grow - depth / 2 - inset
            rbox((x + d * math.cos(a), y + d * math.sin(a), z0 + h / 2),
                 (depth, fw + 0.06 + 2 * grow * 0.4142, h), (0, 0, a), M[mat], bevel=0.004)
    ring(0.16, 0.0, G, pl, 'stone_dk', 0.03)
    ring(0.16, 0.0, G + pl, wall - pl, 'stone')
    ring(0.16, 0.0, G + wall - 0.04, 0.05, 'stone_dk', 0.04)
    ys = y - ap                                                     # the south face's plane
    lancet(M, 's', ys, x, G + 0.46, tall=False)
    for sx in (-1, 1):                                              # the diagonal faces
        ang = -math.pi / 2 + sx * math.pi / 4
        diag_lancet(M, x, y, ang, ap, G + 0.46)
    top = G + wall
    half_cone(x, y, top, r * 1.2, 0.02, 0.52, M['roof'], y + 0.04)   # cut at the nave's gable wall: ends there, never inside the building


def arcade_wing(M):
    """Open to the south: round arches on columns, a back wall with the door, beds
    inside, an east gable wall with a window and the banner."""
    xm, ym = (WX0 + WX1) / 2, (WY0 + WY1) / 2
    pl = F.DIM['plinth']
    box(xm, ym, G, WX1 - WX0, WY1 - WY0, 0.03, M['cobble'], bevel=0.003)
    box(xm, WY1 - 0.05, G, WX1 - WX0, 0.1, WEAVE - G, M['stone'], bevel=0.008)          # back wall
    box(xm, WY1 - 0.05, G, WX1 - WX0 + 0.02, 0.14, pl, M['stone_dk'], bevel=0.008)
    box(WX1 - 0.05, ym, G, 0.1, WY1 - WY0, WEAVE - G, M['stone'], bevel=0.008)          # east end
    box(WX1 - 0.05, ym, G, 0.14, WY1 - WY0 + 0.02, pl, M['stone_dk'], bevel=0.008)
    T.arch_door(M, 's', WY1 - 0.1, 0.0, 0.26, 0.44)
    # columns every 0.6, one exactly at each end; arches between
    spring = G + 0.42
    cols = [-0.9 + 0.6 * i for i in range(5)]              # the door (x=0) sits between two columns
    arch_pts = [WX0 + 0.03] + cols                         # the first arch springs from the nave wall
    cy = WY0 + 0.03
    for x in cols:
        F.cyl(x, cy, G, 0.05, 0.05, spring - G, M['stone'], seg=12)
        box(x, cy, G, 0.13, 0.13, 0.04, M['stone_dk'], bevel=0.004)
        box(x, cy, spring - 0.03, 0.13, 0.13, 0.05, M['stone_dk'], bevel=0.004)
    top = WEAVE - 0.02
    for a, b in zip(arch_pts, arch_pts[1:]):
        xc, r = (a + b) / 2, (b - a) / 2 - 0.03
        pts = [(xc + r * math.cos(math.pi * k / 8), spring + 0.02 + r * math.sin(math.pi * k / 8)) for k in range(9)]
        for (x0_, z0_), (x1_, z1_) in zip(pts, pts[1:]):
            beam((x0_, cy, z0_), (x1_, cy, z1_), 0.055, M['stone'], bevel=0.003)
    for x in cols:                                              # haunches above each column
        box(x, cy, spring + 0.02, 0.12, 0.1, top - spring - 0.02, M['stone'], bevel=0.004)
    box(xm, cy, top - 0.04, WX1 - WX0, 0.1, 0.07, M['stone'], bevel=0.004)
    # the roof runs on INTO the nave roof (user 2026-12-14): no gap, no stray corner
    ax0 = WX0 + 0.06                                 # the roof ends AT the nave wall: no tiles through the stone
    ridge = F.gable_roof(M, (ax0 + WX1) / 2, ym, WEAVE, WX1 - ax0, WY1 - WY0, 'x', M['roof'], oh=0.07, oe=0.06)
    t = math.tan(math.radians(F.PITCH))             # the valley piece: starts at the nave eave, runs into the nave roof
    half = (WY1 - WY0) / 2 - (EAVE - WEAVE) / t     # same slope plane and same ridge as the wing roof: no step
    rx0 = NX0 + 0.5
    F.gable_roof(M, (rx0 + WX0) / 2, ym, EAVE, WX0 - rx0, 2 * half, 'x', M['roof'], oh=0.0, oe=0.0)
    F.gable_fill(M, 'e', WX1, WY0, WY1, WEAVE, mat='stone')
    for x, by in [(bx_, by_) for by_ in (WY1 - 0.32, WY1 - 0.78) for bx_ in (-1.05, -0.7, -0.35, 0.35, 0.7, 1.05, 1.4)]:   # two rows of beds
        box(x, by, G + 0.03, 0.17, 0.34, 0.06, M['planks'], bevel=0.004)
        box(x, by - 0.02, G + 0.09, 0.15, 0.28, 0.03, M['flag_w'], bevel=0.004)
        ellipsoid(x, by + 0.12, G + 0.14, 0.06, 0.05, 0.025, M['flag_w'], seg=10, rings=6)
        box(x, by - 0.04, G + 0.12, 0.1, 0.03, 0.01, M['flag_r'], bevel=0.001)
        box(x, by - 0.04, G + 0.12, 0.03, 0.1, 0.01, M['flag_r'], bevel=0.001)
    for a, b in zip(cols, cols[1:]):
        sway_lamp(M, (a + b) / 2, cy, spring + 0.28)
    box(WX0 + 0.04, cy, G, 0.08, 0.13, spring - G + 0.02, M['stone'], bevel=0.004)   # pilaster at the nave wall
    # a second big banner on the long north wall, centred (user 2026-12-14)
    nx_, nz_, nw_, nh_ = (WX0 + WX1) / 2, G + 0.4, 0.5, 0.52
    rbox((nx_, WY1 + 0.024, nz_), (nw_, 0.02, nh_), (0, 0, 0), M['flag_w'], bevel=0.002)
    rbox((nx_, WY1 + 0.05, nz_), (0.13, 0.026, 0.38), (0, 0, 0), M['flag_r'], bevel=0.001)
    rbox((nx_, WY1 + 0.05, nz_), (0.38, 0.026, 0.13), (0, 0, 0), M['flag_r'], bevel=0.001)
    beam((nx_ - nw_ / 2 - 0.03, WY1 + 0.03, nz_ + nh_ / 2 + 0.02), (nx_ + nw_ / 2 + 0.03, WY1 + 0.03, nz_ + nh_ / 2 + 0.02), 0.022, M['timber'], bevel=0.002)
    # the banner on the east wall, hung from a rod
    bx, by_ = WX1 + 0.012, ym                   # centred on the gable wall, no window beside it
    bw, bh, bz = 0.56, 0.62, G + 0.6
    rbox((bx + 0.012, by_, bz), (0.02, bw, bh), (0, 0, 0), M['flag_w'], bevel=0.002)
    rbox((bx + 0.026, by_, bz), (0.012, 0.14, 0.42), (0, 0, 0), M['flag_r'], bevel=0.001)     # equal-armed cross
    rbox((bx + 0.026, by_, bz), (0.012, 0.42, 0.14), (0, 0, 0), M['flag_r'], bevel=0.001)
    beam((bx + 0.02, by_ - bw / 2 - 0.03, bz + bh / 2 + 0.02), (bx + 0.02, by_ + bw / 2 + 0.03, bz + bh / 2 + 0.02), 0.022, M['timber'], bevel=0.002)
    return ridge


def stall(M, x, y):
    """The potion stall against the nave's east wall: counter, posts, a roof
    sloping down to the court, bottles, barrel and basket."""
    xf, xb = x + 0.2, x - 0.2
    for sy in (-1, 1):
        beam((xf, y + sy * 0.22, G), (xf, y + sy * 0.22, G + 0.4), 0.03, M['timber'], bevel=0.003)
        beam((xb, y + sy * 0.22, G), (xb, y + sy * 0.22, G + 0.52), 0.03, M['timber'], bevel=0.003)
    box(xf - 0.04, y, G, 0.12, 0.44, 0.12, M['planks'], bevel=0.004)
    box(xf - 0.04, y, G + 0.12, 0.14, 0.46, 0.03, M['planks'], bevel=0.004)
    rbox((x, y, G + 0.5), (0.5, 0.52, 0.025), (0, 0.22, 0), M['planks'], bevel=0.004)
    for i, c in enumerate(('red', 'teal', 'mustard', 'fl_blue')):
        ellipsoid(xf - 0.04, y - 0.15 + 0.1 * i, G + 0.2, 0.022, 0.022, 0.035, M[c], seg=8, rings=5)
    F.barrel(M, x - 0.1, y + 0.4, 0.09, 0.22)


def court_wall(M, gate=0.32, wh=0.26):
    """plot_wall, but the north side is the arcade wing itself (user 2026-12-13): the
    wall starts at the wing's east gable and runs on in its line."""
    wx, wy, wn = WALL_X, WALL_Y, WALL_N
    for x0, x1 in ((-wx, -gate), (gate, wx)):
        box((x0 + x1) / 2, wy, G, x1 - x0, 0.1, wh, M['stone'], bevel=0.008)
        box((x0 + x1) / 2, wy, G + wh, x1 - x0 + 0.02, 0.13, 0.03, M['stone_dk'], bevel=0.005)
    xa = WX1 - 0.1
    box((xa + wx) / 2, wn, G, wx - xa, 0.1, wh, M['stone'], bevel=0.008)
    box((xa + wx) / 2, wn, G + wh, wx - xa + 0.02, 0.13, 0.03, M['stone_dk'], bevel=0.005)
    xb = NX0 + 0.05                                   # closed: a short piece from the west wall to the nave
    box((-wx + xb) / 2, wn, G, xb + wx, 0.1, wh, M['stone'], bevel=0.008)
    box((-wx + xb) / 2, wn, G + wh, xb + wx + 0.02, 0.13, 0.03, M['stone_dk'], bevel=0.005)
    ym = (wy + wn) / 2
    for sx in (-1, 1):
        box(sx * wx, ym, G, 0.1, wn - wy, wh, M['stone'], bevel=0.008)
        box(sx * wx, ym, G + wh, 0.13, wn - wy + 0.02, 0.03, M['stone_dk'], bevel=0.005)
        for py in (wy, wn):
            box(sx * wx, py, G, 0.15, 0.15, 0.42, M['stone'], bevel=0.01)
            box(sx * wx, py, G + 0.42, 0.19, 0.19, 0.04, M['stone_dk'], bevel=0.006)
        box(sx * gate, wy, G, 0.14, 0.14, 0.5, M['stone'], bevel=0.01)
        box(sx * gate, wy, G + 0.5, 0.18, 0.18, 0.04, M['stone_dk'], bevel=0.006)


def court_ivy(M, gate=0.32, seed=1):
    wx, wy, wn = WALL_X, WALL_Y, WALL_N
    sides = [(WX1 + 0.25, wn, wx - 0.15, wn, (0, -1)), (-wx + 0.25, wn, NX0 - 0.25, wn, (0, -1)),
             (-wx + 0.25, wy, -gate - 0.2, wy, (0, 1)), (gate + 0.2, wy, wx - 0.25, wy, (0, 1)),
             (-wx, wy + 0.25, -wx, wn - 0.25, (1, 0)), (wx, wy + 0.25, wx, wn - 0.25, (-1, 0))]
    for i, (x0, y0, x1, y1, inw) in enumerate(sides):
        ivy(M, x0, y0, x1, y1, inw, seed + i)
        ivy(M, x0, y0, x1, y1, (-inw[0], -inw[1]), seed + 20 + i)


def gate_arch(M):
    """A stone arch over the open gate (springing at 0.78, so every monster walks
    under it), the red-cross shield on the west pillar."""
    g = 0.32
    zs = G + 0.78
    for s in (-1, 1):
        box(s * g, WALL_Y, G + 0.5, 0.14, 0.14, zs - G - 0.5, M['stone'], bevel=0.008)
        box(s * g, WALL_Y, zs - 0.02, 0.18, 0.18, 0.04, M['stone_dk'], bevel=0.005)
    pts = [(g * math.cos(math.pi * k / 10), zs + g * math.sin(math.pi * k / 10)) for k in range(11)]
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        beam((xa, WALL_Y, za), (xb, WALL_Y, zb), 0.085, M['stone'], bevel=0.004)
    box(0, WALL_Y, zs + g - 0.02, 0.1, 0.12, 0.08, M['stone_dk'], bevel=0.004)
    sy_, sz_ = WALL_Y - 0.075, G + 0.64                  # the shield on the pillar's FRONT (south) face
    rbox((-g, sy_, sz_), (0.11, 0.02, 0.16), (0, 0, 0), M['flag_w'], bevel=0.002)
    rbox((-g, sy_ - 0.02, sz_), (0.09, 0.022, 0.03), (0, 0, 0), M['flag_r'], bevel=0.001)   # white ground, red cross, equal arms, proud of the board
    rbox((-g, sy_ - 0.02, sz_), (0.03, 0.022, 0.09), (0, 0, 0), M['flag_r'], bevel=0.001)


def slab_zone(M, cells, seed, skip=()):
    """Flat flagstones with grass joints: cells = [(x, y)] on a 0.19 grid; each
    slab is its own size and turn, some are missing so the grass shows."""
    rnd = random.Random(seed)
    for x, y in cells:
        if rnd.random() < 0.18 or any((x - sx) ** 2 + (y - sy) ** 2 < sr * sr for sx, sy, sr in skip):
            continue
        sx_, sy_ = rnd.uniform(0.13, 0.165), rnd.uniform(0.13, 0.165)
        rbox((x + rnd.uniform(-0.012, 0.012), y + rnd.uniform(-0.012, 0.012), G + 0.009),
             (sx_, sy_, 0.018), (0, 0, rnd.uniform(-0.12, 0.12)),
             M['cobble'] if rnd.random() < 0.6 else M['stone_dk'], bevel=0.004)


def bed_frame(M, x0, x1, y0, y1):
    """A raised bed: four timber boards on stone corner blocks, filled with soil."""
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    for y in (y0, y1):
        box(xm, y, G, x1 - x0, 0.04, 0.085, M['planks'], bevel=0.004)
    for x in (x0, x1):
        box(x, ym, G, 0.04, y1 - y0, 0.085, M['planks'], bevel=0.004)
    for x in (x0, x1):
        for y in (y0, y1):
            box(x, y, G, 0.06, 0.06, 0.1, M['stone_dk'], bevel=0.004)
    box(xm, ym, G + 0.03, x1 - x0 - 0.04, y1 - y0 - 0.04, 0.045, M['soil'], bevel=0.004)


def bed_sign(M, x, y):
    beam((x, y, G), (x, y, G + 0.13), 0.012, M['timber'], bevel=0.002)
    rbox((x, y, G + 0.12), (0.075, 0.012, 0.05), (0, 0, 0), M['linen'], bevel=0.002)


def raised_bed(M, x0, x1, y0, y1, kind, seed):
    """kind: herb | lavender | cabbage | flowers | beans. The plants sway."""
    rnd = random.Random(seed)
    bed_frame(M, x0, x1, y0, y1)
    z0 = G + 0.075
    nx = max(2, int((x1 - x0) / 0.1))
    ny = max(1, int((y1 - y0) / 0.1))
    pts = [(x0 + 0.05 + (x1 - x0 - 0.1) * (i + 0.5) / nx + rnd.uniform(-0.012, 0.012),
            y0 + 0.05 + (y1 - y0 - 0.1) * (j + 0.5) / ny + rnd.uniform(-0.012, 0.012))
           for i in range(nx) for j in range(ny)]
    with F.anim(f'bed{x0:+.1f}{y0:+.1f}', 'sway', pivot=((x0 + x1) / 2, y0, z0), amp=0.1, period=3.0 + 0.3 * (seed % 4)):
        for k, (x, y) in enumerate(pts):
            if kind == 'herb':
                for d in (-0.02, 0.02):
                    ellipsoid(x + d, y, z0 + 0.04, 0.03, 0.03, 0.04 + 0.02 * rnd.random(), M['leaf' if k % 2 else 'leaf2'], seg=8, rings=5)
            elif kind == 'lavender':
                ellipsoid(x, y, z0 + 0.025, 0.04, 0.04, 0.03, M['leaf'], seg=8, rings=5)
                for d in (-0.025, 0.0, 0.025):
                    h = 0.1 + 0.04 * rnd.random()
                    beam((x + d, y, z0 + 0.03), (x + d, y, z0 + h), 0.008, M['stem'], bevel=0)
                    ellipsoid(x + d, y, z0 + h + 0.02, 0.012, 0.012, 0.035, M['fl_purple'], seg=6, rings=4)
            elif kind == 'cabbage':
                ellipsoid(x, y, z0 + 0.045, 0.052, 0.052, 0.045, M['leaf2'], seg=10, rings=6)
                ellipsoid(x, y, z0 + 0.065, 0.034, 0.034, 0.035, M['leaf'], seg=8, rings=5)
            elif kind == 'flowers':
                ellipsoid(x, y, z0 + 0.02, 0.035, 0.035, 0.025, M['leaf'], seg=8, rings=5)
                for d, c in ((-0.02, 'fl_red'), (0.02, 'fl_yel' if k % 2 else 'fl_white')):
                    h = 0.07 + 0.05 * rnd.random()
                    beam((x + d, y, z0 + 0.02), (x + d, y, z0 + h), 0.007, M['stem'], bevel=0)
                    ellipsoid(x + d, y, z0 + h, 0.026, 0.026, 0.02, M[c], seg=8, rings=5)
            elif kind == 'beans':
                if k % 2 == 0:                               # a pole tripod with climbing beans
                    top = z0 + 0.3
                    for a in (0, 2.1, 4.2):
                        beam((x + 0.05 * math.cos(a), y + 0.04 * math.sin(a), z0), (x, y, top), 0.011, M['timber'], bevel=0)
                    for t in range(6):
                        zz = z0 + 0.05 + t * 0.04
                        rr = 0.05 * (1 - t / 7.0)
                        ellipsoid(x + rr * 0.6, y, zz, 0.024, 0.024, 0.02, M['leaf' if t % 2 else 'leaf2'], seg=6, rings=4)
                else:
                    ellipsoid(x, y, z0 + 0.03, 0.03, 0.03, 0.03, M['leaf2'], seg=6, rings=4)
    bed_sign(M, x0 + 0.06, y0 - 0.06)


def stool_and_basket(M, x, y):
    cyl(x, y, G + 0.07, 0.04, 0.04, 0.02, M['planks'], seg=12)
    for k in range(3):
        a = k * 2.094
        beam((x + 0.025 * math.cos(a), y + 0.025 * math.sin(a), G), (x + 0.035 * math.cos(a), y + 0.035 * math.sin(a), G + 0.075), 0.012, M['timber'], bevel=0)
    bx, by = x + 0.16, y + 0.06
    cyl(bx, by, G, 0.055, 0.07, 0.08, M['straw_dk'], seg=14)
    cyl(bx, by, G + 0.075, 0.07, 0.07, 0.014, M['straw'], seg=14)
    for k in range(5):
        a = k * 1.3
        ellipsoid(bx + 0.025 * math.cos(a), by + 0.025 * math.sin(a), G + 0.11, 0.022, 0.016, 0.03, M['leaf' if k % 2 else 'leaf2'], seg=6, rings=4)


def well_extras(M, x, y):
    """Round the court well: a stone step ring, a finial on its roof, a trough, a spare bucket and herb pots."""
    cyl(x, y, G, 0.27, 0.27, 0.035, M['stone_dk'], seg=20)
    cyl(x, y, G + 0.035, 0.235, 0.235, 0.03, M['stone'], seg=20)
    ellipsoid(x, y, G + 0.415 * 1.8 + 0.03, 0.03, 0.03, 0.035, M['stone'], seg=8, rings=5)
    tx, ty = x + 0.42, y - 0.22                        # a timber trough with water beside it
    box(tx, ty, G, 0.3, 0.13, 0.09, M['planks'], bevel=0.004)
    box(tx, ty, G + 0.07, 0.26, 0.09, 0.02, M['water'], bevel=0.002)
    for s in (-1, 1):
        box(tx + s * 0.12, ty, G, 0.04, 0.15, 0.1, M['timber'], bevel=0.003)
    cyl(x - 0.3, y - 0.2, G + 0.02, 0.035, 0.04, 0.06, M['planks'], seg=12)        # the spare bucket
    cyl(x - 0.3, y - 0.2, G + 0.075, 0.042, 0.042, 0.012, M['iron'], seg=12)
    for k, (px, py, c) in enumerate(((0.3, 0.22, 'fl_red'), (0.4, 0.14, 'fl_white'), (-0.3, 0.2, 'fl_yel'))):
        cyl(x + px, y + py, G + 0.02, 0.03, 0.036, 0.05, M['red'], seg=10)
        ellipsoid(x + px, y + py, G + 0.09, 0.04, 0.04, 0.035, M['leaf'], seg=8, rings=5)
        ellipsoid(x + px, y + py, G + 0.12, 0.022, 0.022, 0.02, M[c], seg=6, rings=4)


def garden(M):
    """The refined court (user 2026-12-13): flagstones round the well and along
    the nave, six raised beds with different crops and signs, planted corners,
    red-flowering bushes along the wall, a stool, a basket, stock."""
    M['fl_purple'] = plain('fl_purple', '#8a55c8', rough=0.6, bump=0.0, vary=0.1)
    wx, wy = 1.1, -0.2
    cyl(wx, wy, G, 0.4, 0.4, 0.02, M['cobble'], seg=20)
    well(M, wx, wy)
    well_extras(M, wx, wy)
    # flagstones: a ring round the well, a walk along the nave wall, a landing in front of the arcade
    ring = [(wx + 0.19 * i, wy + 0.19 * j) for i in range(-4, 5) for j in range(-4, 5)
            if 0.43 < math.hypot(0.19 * i, 0.19 * j) < 0.78]
    slab_zone(M, ring, 7)
    walk = [(NX1 + 0.17 + 0.19 * i, -1.1 + 0.19 * j) for i in range(2) for j in range(13)]
    slab_zone(M, walk, 8)
    land = [(-1.3 + 0.19 * i, 0.95 + 0.0 * i) for i in range(0, 0)]
    cart(M, -0.6, 0.45)
    slab_zone(M, [(NX1 + 0.33 + 0.19 * i, 1.2 + 0.19 * j) for i in range(5) for j in (-1, 0, 1)], 9)   # walk from the main door
    stall(M, NX1 + 0.4, -1.08)
    stool_and_basket(M, NX1 + 0.55, -0.15)
    # beds in tidy rows either side of the path, same size, same gaps
    raised_bed(M, -2.6, -0.5, -2.65, -2.25, 'herb', 5)
    raised_bed(M, 0.5, 2.4, -2.65, -2.25, 'beans', 6)
    raised_bed(M, -1.2, -0.5, -1.95, -1.55, 'flowers', 4)
    raised_bed(M, 0.5, 1.7, -1.95, -1.55, 'lavender', 3)
    raised_bed(M, 1.9, 3.0, -1.95, -1.55, 'herb', 1)
    raised_bed(M, 2.0, 3.0, -0.55, -0.15, 'cabbage', 2)
    raised_bed(M, 2.0, 3.0, 0.25, 0.65, 'flowers', 8)
    raised_bed(M, 0.6, 1.8, 0.85, 1.25, 'lavender', 7)
    # little hedges of herbs along the path's start and bushes with red blooms
    for i, (x, y) in enumerate(((-2.0, WALL_Y + 0.22), (2.0, WALL_Y + 0.22), (2.7, WALL_Y + 0.22),
                                (3.2, -1.2), (3.2, 0.4), (2.4, WALL_N - 0.2),
                                (3.2, 1.8))):
        F.bush(M, x, y, 0.17, 10 + i, [['fl_red'], ['fl_red', 'fl_white'], ['fl_pink'], ['fl_yel', 'fl_red']][i % 4])
    for i, (x, y, cols) in enumerate(((-3.15, -2.5, ['fl_pink', 'fl_white']), (3.15, -0.3, ['fl_white', 'fl_yel']),
                                      (-3.2, -1.7, ['fl_red', 'fl_yel']), (-3.2, 0.3, ['fl_blue', 'fl_white']))):
        F.flower_patch(M, x, y, 14, cols, 31 + i)
    # stock: barrels, sacks, crates, a pot by the gate
    F.barrel(M, 3.15, 1.35, 0.11, 0.26)
    F.barrel(M, 3.1, 1.7, 0.09, 0.22)
    F.sack(M, 3.15, 0.95, 1.0, 0.4)
    F.crate(M, -3.2, -0.9, 0.12, -0.2)


def build():
    random.seed(11)
    reset_lamps()
    M = vivid(mats())
    lamp_mats(M)
    ridge_n = nave(M)
    apse(M)
    ridge_w = arcade_wing(M)

    # court: ONE straight path from the gate to the arcade door; well and cart on opposite sides
    F.cobble_path(M, [(0.0, WALL_Y), (0.0, WY1 - 0.3)], seed=3)
    garden(M)

    court_wall(M)
    iron_gate(M, WALL_Y)
    gate_arch(M)
    court_ivy(M)
    fx, fy, fz = WX1 - 0.3, (WY0 + WY1) / 2, ridge_w + 0.05
    with F.anim('flag_wing', 'sway', pivot=(fx, fy, fz), amp=0.06, period=3.2):
        cross_flag(M, fx, fy, fz, 0.9, 0.3)
    F.road_apron(M, W, H, *ENTRANCE, depth=0.11)
    for tx, ty, kind in ((-2.85, -2.4, 'conifer'), (2.9, -2.45, 'broadleaf'),
                         (2.85, 2.35, 'conifer')):
        F.map_tree(M, tx, ty, kind, s=2.2)
