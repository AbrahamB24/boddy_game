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

ID = 'small_house'
W, H = 2, 2

# the house box, authoring coordinates (x east, y north; camera at +x/-y)
X0, X1, Y0, Y1 = -0.55, 0.92, -0.30, 0.50
EAVE = G + on_grid(1.0)
XD = 0.5                       # the door's x == the entrance cell's middle
ENTRANCE = ('s', 1)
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


def build():
    global CHIMNEY
    random.seed(17)
    M = materials()
    C.vivid(M)
    C.lamp_mats(M)
    C.reset_lamps()
    door_w, door_h = DIM['door']
    # a window on every side: s one, e one, n three, w one (user 2026-12-12)
    ridge = C.hall(
        M, X0, X1, Y0, Y1, EAVE, axis='x',
        wins=[('s', -0.22, 'teal', True),
              ('n', -0.3, 'teal', False), ('n', 0.2, 'red', True), ('n', 0.68, 'mustard', False),
              ('e', 0.1, 'mustard', True), ('w', 0.1, 'teal', True)],
        doors=[('s', XD, door_w, door_h)], mid=False)
    cx, cy = -0.3, 0.2
    chimney(M, cx, cy, ridge - 0.12, 0.55)
    CHIMNEY = (cx, cy, ridge - 0.12 + 0.55 + 0.13)

    # climbers on the plaster between the windows (some, not all)
    C.climber(M, 'w', X0, -0.18, 0.55, 1)
    C.climber(M, 'w', X0, 0.40, 0.75, 2)
    C.climber(M, 'n', Y1, 0.0, 0.7, 3)
    C.climber(M, 'n', Y1, 0.45, 0.45, 4)
    C.climber(M, 's', Y0, -0.47, 0.62, 5)
    C.climber(M, 'e', X1, -0.2, 0.55, 6)

    # the porch lies INSIDE the wall's length (no roof over a corner): roof on two
    # posts over the door, bench beside the path, no floor of its own
    # both posts on ONE line, centred on voxels (user 2026-12-12)
    py = snapc(Y0 - 0.38)
    px0, px1 = snapc(XD - 0.3), snapc(XD + 0.3)
    for x in (px0, px1):
        beam((x, py, G), (x, py, G + 0.56), 3 * VOX, M['timber'])
    rbox((XD, (py + Y0) / 2, G + 0.64), (0.70, 0.56, 0.04),
         (math.radians(14), 0, 0), M['roof'], bevel=0.005)
    bx = XD - 0.27
    rbox((bx, Y0 - 0.12, G + m(0.45)), (0.22, 0.07, 0.018), (0, 0, 0), M['planks'], bevel=0.004)
    for x in (bx - 0.08, bx + 0.08):
        rbox((x, Y0 - 0.12, G + m(0.45) / 2), (0.02, 0.06, m(0.45)), (0, 0, 0),
             M['timber'], bevel=0.003)
    cat(M, bx, Y0 - 0.12, G + m(0.45) + 0.01, rot=math.radians(-90))

    # THE path: straight from the door's threshold to the middle of the entrance cell's edge
    ex, ey = entrance_point(W, H, *ENTRANCE)
    cobble_path(M, [(XD, Y0 - 0.07), (ex, ey - 0.02)], seed=4)

    # the yard; the bed's fence screens it from the road (south and east)
    woodpile(M, X0 - 0.115, -0.28, -0.04)
    barrel(M, X0 - 0.09, 0.36, r=0.07, h=0.17)               # rain butt
    veg_bed(M, -0.95, -0.35, -0.95, -0.62)
    fence(M, [(-0.99, -0.62), (-0.99, -0.99), (-0.31, -0.99), (-0.31, -0.62)])
    washing_line(M, (-0.15, 0.80), (0.55, 0.80))             # behind the house
    bush(M, 0.88, 0.78, 0.17, 1, ['fl_white', 'fl_pink'])
    bush(M, 0.9, -0.62, 0.11, 2)
    bush(M, -0.9, 0.75, 0.13, 3, ['fl_yel'])
    flower_patch(M, 0.12, -0.88, 6, ['fl_red', 'fl_yel'], 5)
    flower_patch(M, 0.85, -0.25, 5, ['fl_blue', 'fl_white'], 6)
