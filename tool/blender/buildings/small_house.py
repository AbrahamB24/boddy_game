"""The Small House: a long, low timber house with a deep porch (concept 9,
chosen 2026-12-12 from ten mock-ups; rebuilt to docs/building_standard.md).

Footprint 2 x 2 tiles (10 x 10 m) — tier D. The house is 5.8 x 4 m, ridge along
x, a porch on posts over the south door, the door right above the entrance
cell: ONE straight cobbled path runs from the porch to the middle of that
cell's outer edge, where the road has to be.

Reads as: people live here. Washing on a line, a fenced vegetable bed, a bench
with a cat on the porch, firewood against the wall, a chimney (the app draws
its smoke), warm windows. At least one window on every side (user 2026-12-12).
No guild sign — a home has none.

Moving parts: washing, flower patches, bushes, the cat's tail; the lantern
flickers and the lit windows breathe.
"""
import math
import random

from mathutils import Vector

from fw_kit import *  # noqa: F401,F403
import civic_kit as C
import fw_kit as F
import town_kit as T

ID = 'small_house'
W, H = 2, 2

# the house box, authoring coordinates (x east, y north; camera at +x/-y)
X0, X1, Y0, Y1 = -0.80, 0.40, -0.45, 0.65
EAVE = G + on_grid(1.0)
PITCH = 42.0                   # flatter roof (user 2026-12-18)
XD = -0.5                       # the door x == the entrance cell middle
ENTRANCE = ("s", 0)
CHIMNEY = (-0.3, 0.2, G + 1.6)  # z set by build() from the real ridge


def materials():
    M = base_materials()
    M['cabbage'] = plain('cabbage', '#7fae3c', rough=0.7, bump=0.5,
                         bump_scale=60, vary=0.15, speck='#a6c95a')
    M['carrot_top'] = plain('carrot_top', '#4e8d2a', rough=0.8, bump=0.0,
                            vary=0.2)
    M['bed'] = tex_mat('bed', 'park_dirt', 0.8, tint=(0.62, 0.45, 0.32),
                       sat=1.0, val=0.6, nstr=1.2, vary=0.05)
    M['shirt_b'] = plain('shirt_b', '#4f7fc4', rough=0.95, bump=0.2,
                         bump_scale=120, vary=0.05)
    M['shirt_r'] = plain('shirt_r', '#c8463a', rough=0.95, bump=0.2,
                         bump_scale=120, vary=0.05)
    M['cat'] = plain('cat', '#d9822b', rough=0.9, bump=0.4, bump_scale=90,
                     vary=0.05)
    M['log_end'] = plain('log_end', '#d8b07a', rough=0.9, bump=0.3,
                         bump_scale=80, vary=0.15)
    return M


def fence(M, pts, h=0.16, step=0.06):
    """A picket fence along a polyline at yard level."""
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i] + (G,)), Vector(pts[i + 1] + (G,))
        L = (b - a).length
        n = max(1, int(L / step))
        for k in range(n + 1):
            p = a + (b - a) * (k / n)
            beam(p, p + Vector((0, 0, h)), 0.022, M['planks'], bevel=0.003)
        for z in (h * 0.35, h * 0.8):
            beam(a + Vector((0, 0, z)), b + Vector((0, 0, z)), 0.016,
                 M['timber'], bevel=0.002)


def veg_bed(M, x0, x1, y0, y1, seed=3):
    rnd = random.Random(seed)
    box((x0 + x1) / 2, (y0 + y1) / 2, G, x1 - x0, y1 - y0, 0.03, M['bed'],
        bevel=0.008)
    rows = 3
    for r in range(rows):
        y = y0 + (y1 - y0) * (r + 0.5) / rows
        n = int((x1 - x0) / 0.08)
        for k in range(n):
            x = x0 + 0.05 + (x1 - x0 - 0.1) * k / max(1, n - 1)
            if r == 1:                       # carrots: a tuft of leaves
                for _ in range(3):
                    a = rnd.uniform(0, 6.28)
                    beam((x, y, G + 0.03), (x + math.cos(a) * 0.02,
                                           y + math.sin(a) * 0.02, G + 0.08),
                         0.012, M['carrot_top'], bevel=0)
            else:                            # cabbages
                rr = rnd.uniform(0.028, 0.036)
                ellipsoid(x, y, G + 0.03 + rr * 0.7, rr, rr, rr * 0.8,
                          M['cabbage'], seg=10, rings=8)


def washing_line(M, a, b, h=0.40):
    """Two posts, a line, and laundry hanging from it."""
    a, b = Vector(a + (G,)), Vector(b + (G,))
    for p in (a, b):
        beam(p, p + Vector((0, 0, h + 0.02)), 0.03, M['timber'])
    top_a, top_b = a + Vector((0, 0, h)), b + Vector((0, 0, h))
    beam(top_a, top_b, 0.012, M['linen'], bevel=0)
    d = (top_b - top_a)
    rot = math.atan2(d.y, d.x)
    items = [(0.17, 0.15, 'linen'), (0.09, 0.11, 'shirt_b'),
             (0.09, 0.11, 'shirt_r'), (0.15, 0.13, 'awning')]
    total = sum(w for w, _, _ in items) + 0.03 * (len(items) - 1)
    t = (1 - total / d.length) / 2
    for w, hh, key in items:
        c = top_a + d * (t + w / 2 / d.length)
        # each piece swings on its own from where it is pegged
        with anim(f'wash_{key}', 'sway', pivot=(c.x, c.y, c.z), amp=0.50,
                  period=2.0):
            rbox((c.x, c.y, c.z - hh / 2 - 0.006), (w, 0.012, hh), (0, 0, rot),
                 M[key], bevel=0.003)
        t += (w + 0.03) / d.length


def woodpile(M, x, y0, y1, h=0.2):
    """Split logs stacked against the west wall, ends toward the camera, under
    a lean-to of PLANKS (not tiles) on two posts on the outer side."""
    rnd = random.Random(8)
    r = 0.028
    rows = int(h / (2 * r))
    n = int((y1 - y0) / (2 * r))
    for i in range(rows):
        for k in range(n - (i % 2)):
            y = y0 + r + k * 2 * r + (i % 2) * r
            z = G + r + i * 2 * r * 0.92
            xx = x + rnd.uniform(-0.01, 0.01)
            beam((xx - 0.07, y, z), (xx + 0.07, y, z), 2 * r * 0.95,
                 M['log_end'] if (i + k) % 3 == 0 else M['planks'], bevel=0.006)
    for y in (y0 - 0.02, y1 + 0.02):               # posts on the outer side
        beam((x - 0.095, y, G), (x - 0.095, y, G + h + 0.09), 0.026, M['timber'], bevel=0.003)
    rbox((x, (y0 + y1) / 2, G + h + 0.095), (0.24, y1 - y0 + 0.1, 0.022),
         (0, math.radians(14), 0), M['planks'], bevel=0.004)


def cat(M, x, y, z, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)

    def at(dx, dz):
        return (x + dx * c, y + dx * s, z + dz)
    ellipsoid(*at(0, 0.035), 0.05, 0.032, 0.035, M['cat'], tilt=(0, 0, rot))
    ellipsoid(*at(0.05, 0.065), 0.024, 0.024, 0.022, M['cat'], seg=10, rings=8)
    for sg in (-1, 1):
        ex, ey = x + 0.055 * c - sg * 0.013 * s, y + 0.055 * s + sg * 0.013 * c
        ellipsoid(ex, ey, z + 0.09, 0.008, 0.008, 0.014, M['cat'], seg=6,
                  rings=4)
    # the tail hangs over the bench's edge and flicks
    with anim('cat_tail', 'sway', pivot=at(-0.04, 0.012), amp=0.6, period=1.9):
        beam(at(-0.04, 0.012), at(-0.07, -0.085), 0.02, M['cat'], bevel=0)


def bench(M, x, y0, y1):
    """A plank bench against the east wall, seat 45 cm high."""
    seat = m(0.45)
    rbox((x, (y0 + y1) / 2, G + seat), (0.07, y1 - y0, 0.018), (0, 0, 0),
         M['planks'], bevel=0.004)
    for y in (y0 + 0.03, y1 - 0.03):
        rbox((x, y, G + seat / 2), (0.06, 0.02, seat), (0, 0, 0), M['timber'],
             bevel=0.003)


def cart(M, x, y, rot=0.0):
    """A small two-wheeled hand cart (from the reference picture) with a load of
    firewood, handles toward the house."""
    c, s = math.cos(rot), math.sin(rot)

    def at(dx, dy, z=0.0):
        return (x + c * dx - s * dy, y + s * dx + c * dy, G + z)
    rbox(at(0, 0, 0.13), (0.34, 0.2, 0.03), (0, 0, rot), M['planks'], bevel=0.004)
    for sg in (-1, 1):                                   # side boards
        rbox(at(0, sg * 0.1, 0.18), (0.34, 0.025, 0.09), (0, 0, rot), M['planks'], bevel=0.004)
    rbox(at(-0.17, 0, 0.18), (0.025, 0.2, 0.09), (0, 0, rot), M['planks'], bevel=0.004)
    for sg in (-1, 1):                                   # wheels: rim of beams + spokes
        wc = Vector(at(0.02, sg * 0.14, 0.09))
        n = 12
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            p0 = wc + Vector((math.cos(a0) * c, math.cos(a0) * s, math.sin(a0))) * 0.09
            p1 = wc + Vector((math.cos(a1) * c, math.cos(a1) * s, math.sin(a1))) * 0.09
            beam(p0, p1, 0.03, M['timber'], bevel=0.003)
        for a in (0, math.pi / 2):
            d = Vector((math.cos(a) * c, math.cos(a) * s, math.sin(a))) * 0.09
            beam(wc - d, wc + d, 0.022, M['timber'], bevel=0.002)
    for sg in (-1, 1):                                   # handles
        beam(at(-0.15, sg * 0.08, 0.14), at(-0.42, sg * 0.07, 0.2), 0.024, M['timber'], bevel=0.003)
    rnd = random.Random(5)
    for i in range(4):                                   # firewood load
        beam(at(-0.1 + i * 0.08, -0.05, 0.2), at(-0.1 + i * 0.08, 0.05, 0.2), 0.05,
             M['log_end'] if i % 2 else M['planks'], bevel=0.006)


def awning(M, x, y0, w, z, face_y):
    """A small tiled lean-to over the door, on two posts (reference: tile roof on
    brackets over the front door). Posts and roof sit on whole voxels."""
    px0, px1 = snapc(x - w / 2), snapc(x + w / 2)
    py = snapc(y0)
    for px in (px0, px1):
        beam((px, py, G), (px, py, G + 0.64), 3 * VOX, M['timber'])
    back = face_y - 0.09                      # the tiles stop short of the wall + its timber (no clipping)
    rbox((x, (py - 0.06 + back) / 2, G + 0.72), (w + 0.1, back - py + 0.06, 0.04),
         (math.radians(14), 0, 0), M['roof'], bevel=0.005)


def build():
    global CHIMNEY
    random.seed(17)
    F.GABLE_COLLAR = None                  # gables without collar beam: the attic window sits free (user 2026-12-18)
    M = materials()
    C.vivid(M)
    C.lamp_mats(M)
    C.reset_lamps()
    door_w, door_h = DIM['door']
    # windows sit ON a post position: hall() drops that post and its shutters, so the
    # window is centred between the two neighbouring posts (user 2026-12-18)
    def post(a0, a1, k):
        a0, a1 = F.on_grid(a0), F.on_grid(a1)
        nb = max(2, round((a1 - a0) / 0.3))
        return a0 + (a1 - a0) * k / nb, nb
    ys = lambda k: post(Y0, Y1, k)[0]
    xs = lambda k: post(X0, X1, k)[0]
    ridge = C.hall(
        M, X0, X1, Y0, Y1, EAVE, axis='y', pitch=PITCH, oh=0.12, oe=0.12,
        wins=[('s', xs(3), 'red', True),
              ('e', ys(1), 'red', True), ('e', ys(3), 'red', True),
              ('n', xs(2), 'teal', True),
              ('w', ys(1), 'teal', True), ('w', ys(3), 'teal', True)],
        doors=[('s', XD, door_w, door_h)], mid=False)
    xm = (F.on_grid(X0) + F.on_grid(X1)) / 2
    ym = (F.on_grid(Y0) + F.on_grid(Y1)) / 2
    eave = G + F.on_grid(EAVE - G)
    span = F.on_grid(X1) - F.on_grid(X0)

    # a small attic window in the south and north gable, like the reference
    rise = (span / 2) * math.tan(math.radians(PITCH))
    zwin = eave + rise * 0.45 - 0.01 - DIM["window_small"][1] / 2      # clear ABOVE the plate (review 2026-12-23)
    for face, fixed in (('s', F.on_grid(Y0)), ('n', F.on_grid(Y1))):
        F.window(M, face, fixed, xm, zwin, *DIM['window_small'], None, True)

    # the dormer on the east slope (the half-timbered cross gable of the picture)
    d = 0.18 * span
    DEPTH = 0.24
    zd = ridge - (d + DEPTH) * math.tan(math.radians(PITCH)) - 0.02
    drop = 0.06                                   # slide the dormer down the slope
    d += drop / math.tan(math.radians(PITCH))
    zd -= drop
    T.dormer(M, xm + d, ys(2), zd, "e", w=0.36, hgt=0.28, depth=DEPTH, back=0.1, pitch=32.0, main_pitch=PITCH, oe=0.15, reach=d + DEPTH)   # top stays well below the ridge

    cx, cy = xm, 0.45
    chimney(M, cx, cy, ridge - 0.12, 0.6)
    CHIMNEY = (cx, cy, ridge - 0.12 + 0.6 + 0.13)

    # ivy climbing the south gable beside the door and the east wall
    C.climber(M, 's', Y0, -0.2, 0.8, 1)
    C.climber(M, 'e', X1, 0.1, 0.7, 2)
    C.climber(M, 'e', X1, 0.65, 0.5, 3)
    C.climber(M, 'w', X0, 0.1, 0.6, 4)
    C.climber(M, 'n', Y1, 0.2, 0.7, 5)

    # the little tiled awning over the door
    awning(M, XD, Y0 - 0.26, 0.5, G, Y0)

    # THE path: straight from the threshold to the middle of the entrance cell's edge
    ex, ey = entrance_point(W, H, *ENTRANCE)
    cobble_path(M, [(XD, Y0 - 0.07), (ex, ey - 0.02)], seed=4)

    # yard: cart and barrel against the east wall, vegetable bed screened by a fence
    cart(M, X1 + 0.42, 0.3, rot=math.radians(90))
    barrel(M, X1 + 0.1, -0.3, r=0.07, h=0.17)
    barrel(M, X0 - 0.1, -0.3, r=0.07, h=0.17)
    veg_bed(M, 0.35, 0.95, -0.95, -0.62)
    fence(M, [(0.31, -0.99), (0.31, -0.62)])             # the front (south) side is open (user review 2026-12-23)
    fence(M, [(0.99, -0.99), (0.99, -0.62)])
    washing_line(M, (-0.55, 0.88), (0.15, 0.88))
    woodpile(M, X0 - 0.115, 0.1, 0.34)
    bush(M, 0.9, 0.85, 0.15, 1, ['fl_white', 'fl_pink'])
    bush(M, -0.92, -0.75, 0.12, 2)
    bush(M, -0.9, 0.8, 0.13, 3, ['fl_yel'])
    flower_patch(M, -0.1, -0.88, 6, ['fl_red', 'fl_yel'], 5)
    flower_patch(M, 0.75, -0.3, 5, ['fl_blue', 'fl_white'], 6)
