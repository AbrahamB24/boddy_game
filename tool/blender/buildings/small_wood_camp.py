"""The Wood Camp (Holzfäller), after the user's concept picture (2026-12-14): the ONLY
lumber camp of era I (the large camp is gone). A walled sawmill yard, 4 x 4 tiles.

At the back (north-west) the tall half-timbered mill house with the tile roof, a stone
chimney and a purple flag on its ridge. Two open timber wings with tile roofs reach out
from it: the west wing is the saw shed with a water wheel in the stream at its south end,
the north-east wing is the log store, open to the east, full of log piles. In front a
low stone wall closes the yard; the gate is in the south wall, ONE straight cobbled
path runs from it to the mill door. Logs, boards, a chopping block, a bench and barrels
lie in the yard.

Layout (x east, y north; the camera looks from +x/-y):

      saw shed (W)  | mill house (tall) | log store (NE, open to the east)
      wheel + stream (SW)   cobbled yard, logs, boards          east wall
                       gate in the south wall

Moving parts: the water wheel turns, the pit saw rides in its kerf, the flag waves,
plants sway, lit windows and lanterns glow by themselves.
"""
import math
import random

from fw_kit import *  # noqa: F401,F403
from camp_kit import *  # noqa: F401,F403
import fw_kit as F
import civic_kit as C
import era1_common as E
import town_kit as T

ID = 'small_wood_camp'
W, H = 4, 4
ENTRANCE = ('s', 1)                 # the gate in the south fence, x = -0.5, in line with the mill door
CHIMNEY = (-0.5, 1.4, G + 2.0)      # z set by build() from the real ridge
HEADROOM = 1.0                       # minimum only: the frame grows to hold the model (2026-12-25)
# cells the monsters may walk (grid x from the west, y from the NORTH): the gate row up to the door
WALKWAY_TO = [(1, 3), (1, 2), (1, 1), (2, 3), (2, 2)]

# the mill house
MX0, MX1, MY0, MY1 = -1.9, 0.0, 0.2, 1.9
MEAVE = G + 0.85
# the saw shed (west wing) and the log store (north-east wing)
SX0, SX1, SY0, SY1 = -1.9, -0.8, -1.0, 0.2
NX0, NX1, NY0, NY1 = 0.0, 1.9, 0.7, 1.9
WALL_H = 0.42
WALL_T = 0.12


def pit_saw(M, x0, x1, y, h=0.3):
    """A log on a trestle with a two-man saw in it."""
    xm = (x0 + x1) / 2
    for x in (x0 + 0.06, x1 - 0.06):
        for g in (-1, 1):
            beam((x, y + g * 0.18, G), (x, y + g * 0.05, G + h), 0.04, M['timber'])
        beam((x, y - 0.07, G + h), (x, y + 0.07, G + h), 0.05, M['timber'])
        beam((x, y - 0.14, G + 0.17), (x, y + 0.14, G + 0.17), 0.03, M['timber'])
    r = 0.07
    log(M, (x0, y, G + h + r), (x1, y, G + h + r), r, 'bark_lt')
    blemishes(M, (x0, y, G + h + r), (x1, y, G + h + r), r, random.Random(7))
    with anim('pitsaw', 'bob', pivot=(xm, y, G + h + r), amp=0.05, period=1.3):
        rbox((xm, y, G + h + r), (0.1, 0.022, 0.4), (0, 0, 0), M['iron'], bevel=0)
        beam((xm, y - 0.07, G + h + r + 0.2), (xm, y + 0.07, G + h + r + 0.2), 0.04, M['timber'])
        beam((xm, y - 0.07, G + h + r - 0.2), (xm, y + 0.07, G + h + r - 0.2), 0.04, M['timber'])
    for i in range(5):
        a = i * 1.3
        ellipsoid(xm + math.cos(a) * 0.12, y + math.sin(a) * 0.1 - 0.02, G + 0.012,
                  0.05, 0.035, 0.015, M['log_end'], seg=8, rings=4)


def open_wing(M, x0, x1, y0, y1, eave, axis, pitch=40.0, oe=0.1, stone_back=None, join=(0.0, 0.0)):
    """An open timber wing: corner and mid posts, a wall plate round the top, a tie beam
    with a king post in each gable and a tile roof. stone_back = 'w'|'e'|'s'|'n': that side
    is a closed stone wall (the one against the mill or the yard wall)."""
    x0, x1, y0, y1 = (F.on_grid(v) for v in (x0, x1, y0, y1))
    zp = eave
    xs = [x0 + 0.05, x1 - 0.05]
    ys = [y0 + 0.05, y1 - 0.05]
    nmid = 2
    if axis == 'y':
        ys = [y0 + 0.05 + (y1 - y0 - 0.1) * i / (nmid + 1) for i in range(nmid + 2)]
    else:
        xs = [x0 + 0.05 + (x1 - x0 - 0.1) * i / (nmid + 1) for i in range(nmid + 2)]
    for x in xs:
        for y in ys:
            edge = x in (xs[0], xs[-1]) or y in (ys[0], ys[-1])
            if stone_back == "w" and x == xs[0] or stone_back == "n" and y == ys[-1]:
                continue                                    # the stone wall carries the plate here
            if edge:
                F.beam((x, y, G), (x, y, zp), 0.05, M['timber'])
    for y in (ys[0], ys[-1]):
        F.beam((x0 + 0.05, y, zp - 0.03), (x1 - 0.05, y, zp - 0.03), 0.05, M['timber'])
    for x in (xs[0], xs[-1]):
        F.beam((x, y0 + 0.05, zp - 0.03), (x, y1 - 0.05, zp - 0.03), 0.05, M['timber'])
    # braces under the plate on the long open sides
    for (xa, ya, xb, yb) in ([(xs[0], ys[1], xs[0], ys[1])] if False else []):
        pass
    if stone_back:
        # the back wall is ONE piece with the mill house's stone ground floor: same outer plane
        # (the base is inset 0.1 under the jetty), same height, same dark plinth, and it runs
        # into the house base (join = how far it reaches past the wing's end towards the house)
        WH = 0.74
        if stone_back == "w":
            ya, yb = y0 - join[0], y1 + join[1]
            xo = x0 + 0.1
            F.box(xo + 0.06, (ya + yb) / 2, G, 0.12, yb - ya, WH, M["stone"], bevel=0.008)
            F.box(xo + 0.06, (ya + yb) / 2, G, 0.16, yb - ya + 0.02, 0.08, M["stone_dk"], bevel=0.008)
        else:
            xa, xb = x0 - join[0], x1 + join[1]
            yo = y1 - 0.1
            F.box((xa + xb) / 2, yo - 0.06, G, xb - xa, 0.12, WH, M["stone"], bevel=0.008)
            F.box((xa + xb) / 2, yo - 0.06, G, xb - xa + 0.02, 0.16, 0.08, M["stone_dk"], bevel=0.008)
    # open gables: tie beam + king post + two rafters' feet
    tp = math.tan(math.radians(pitch))
    if axis == 'y':
        span = x1 - x0
        for y in (y0 + 0.05, y1 - 0.05):
            F.beam((x0 + 0.05, y, zp + 0.05), (x1 - 0.05, y, zp + 0.05), 0.045, M['timber'])
            F.beam(((x0 + x1) / 2, y, zp + 0.05), ((x0 + x1) / 2, y, zp + span / 2 * tp * 0.8), 0.04, M['timber'])
        return F.gable_roof(M, (x0 + x1) / 2, (y0 + y1) / 2, zp, y1 - y0, span, 'y', M['roof'],
                            oh=0.12, oe=oe, pitch=pitch)
    span = y1 - y0
    for x in (x0 + 0.05, x1 - 0.05):
        F.beam((x, y0 + 0.05, zp + 0.05), (x, y1 - 0.05, zp + 0.05), 0.045, M['timber'])
        F.beam((x, (y0 + y1) / 2, zp + 0.05), (x, (y0 + y1) / 2, zp + span / 2 * tp * 0.8), 0.04, M['timber'])
    return F.gable_roof(M, (x0 + x1) / 2, (y0 + y1) / 2, zp, x1 - x0, span, 'x', M['roof'],
                        oh=0.12, oe=oe, pitch=pitch)


def fence(M, pts, h=0.3):
    """A wooden post-and-rail yard fence along a polyline: square posts with caps and
    two stout rails, posts every 0.25."""
    for i in range(len(pts) - 1):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        L = math.hypot(xb - xa, yb - ya)
        n = max(1, round(L / 0.25))
        for k in range(n + 1):
            x, y = xa + (xb - xa) * k / n, ya + (yb - ya) * k / n
            F.box(x, y, G, 0.06, 0.06, h, M['timber'], bevel=0.004)
            F.box(x, y, G + h, 0.075, 0.075, 0.025, M['planks'], bevel=0.003)
        for z in (h * 0.38, h * 0.78):
            F.beam((xa, ya, G + z), (xb, yb, G + z), 0.03, M['planks'], bevel=0.003)


def blemishes(M, p0, p1, r, rnd):
    """Knots and stains on the visible (top and south) side of a peeled log lying along x."""
    xa, xb = sorted((p0[0], p1[0]))
    yc, zc = (p0[1] + p1[1]) / 2, p0[2]
    for _ in range(rnd.choice((1, 2, 2, 3))):
        u = rnd.uniform(xa + 0.08, xb - 0.08)
        if rnd.random() < 0.5:                                   # a knot hole on the top
            F.ellipsoid(u, yc + rnd.uniform(-0.3, 0.3) * r, zc + r * 0.96, 0.026, 0.022, 0.014, M['timber'], seg=8, rings=5)
        else:                                                    # on the south side
            F.ellipsoid(u, yc - r * 0.96, zc + rnd.uniform(-0.3, 0.4) * r, 0.026, 0.014, 0.024, M['timber'], seg=8, rings=5)
    for _ in range(rnd.choice((1, 2))):                          # darker stained patches
        u = rnd.uniform(xa + 0.1, xb - 0.1)
        F.ellipsoid(u, yc - r * 0.93, zc + rnd.uniform(-0.2, 0.5) * r, 0.07, 0.014, 0.03, M['planks'], seg=8, rings=5)
        F.ellipsoid(u + 0.05, yc + rnd.uniform(-0.3, 0.3) * r, zc + r * 0.93, 0.06, 0.03, 0.014, M['planks'], seg=8, rings=5)


def pile(M, x, y, length, rows, r, axis='x', seed=1, mat='bark'):
    """A stack of cut logs, hex-packed, every log its own length, radius and nudge, the cut
    ends light with a dark heart (seen from the open end)."""
    rnd = random.Random(seed)
    for i in range(rows):
        n = rows - i
        for k in range(n):
            rr = r * rnd.uniform(0.9, 1.1)
            o = (k - (n - 1) / 2) * 2 * r * 1.04
            z = G + r + i * r * 1.74
            ln = length * rnd.uniform(0.82, 1.0)
            sh = rnd.uniform(-0.05, 0.05) * length                  # the log sticks out a little
            yaw = rnd.uniform(-0.04, 0.04)
            if axis == 'x':
                p0 = (x - ln / 2 + sh, y + o, z)
                p1 = (x + ln / 2 + sh, y + o + yaw * ln, z)
                ec = (p1[0] + 0.004, p1[1], z)
                ca = (1, 0, 0)
            else:
                p0 = (x + o, y - ln / 2 + sh, z)
                p1 = (x + o + yaw * ln, y + ln / 2 + sh, z)
                ec = (p1[0], p1[1] + 0.004, z)
                ca = (0, 1, 0)
            log(M, p0, p1, rr, mat, ends=False)
            if mat == 'bark_lt' and axis == 'x':
                blemishes(M, p0, p1, rr, rnd)
            disc(M, ec, ca, rr * 0.98, 0.016, 'log_end')
            disc(M, (ec[0] + ca[0] * 0.004, ec[1] + ca[1] * 0.004, z), ca, rr * 0.4, 0.012, 'ox')


def lone_log(M, p0, p1, r):
    log(M, p0, p1, r, ends=False)
    d = (p1[0] - p0[0], p1[1] - p0[1])
    L = math.hypot(*d)
    disc(M, p1, (d[0] / L, d[1] / L, 0), r * 0.96, 0.012, 'log_end')
    disc(M, p1, (d[0] / L, d[1] / L, 0), r * 0.4, 0.014, 'ox')


def gate_leaf(M, x, y, w, h, rot):
    """A plain plank gate leaf with two timber battens: no iron, nothing sticking out."""
    F.rbox((x, y, G + h / 2), (w, 0.04, h), (0, 0, rot), M["planks"], bevel=0.004)
    for fz in (0.2, 0.75):
        F.rbox((x, y, G + h * fz), (w, 0.055, 0.04), (0, 0, rot), M["timber"], bevel=0.003)


def axe_in_block(M, x, y, h):
    """An axe stuck in the top of the chopping block, the head clearly above the cut."""
    F.beam((x - 0.01, y, G + h + 0.05), (x - 0.15, y + 0.07, G + h + 0.28), 0.02, M["timber"])
    F.rbox((x + 0.01, y - 0.005, G + h + 0.06), (0.075, 0.022, 0.085), (0, 0.35, 0.3), M["iron"], bevel=0.003)


def bench(M, x, y, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    F.rbox((x, y, G + 0.17), (0.36, 0.1, 0.035), (0, 0, rot), M['planks'], bevel=0.004)
    for f in (-0.14, 0.14):
        F.rbox((x + c * f, y + s * f, G + 0.085), (0.035, 0.09, 0.17), (0, 0, rot), M['timber'], bevel=0.004)


def water_wheel(M, cx, cy, cz, R):
    """A paddle wheel standing in the stream, its axle running into the shed (north)."""
    wheel(M, (cx, cy, cz), R, axis='y', n=12, width=0.16, paddles=True, t=0.03)
    F.beam((cx, cy, cz), (cx, cy + 0.2, cz), 0.04, M['iron'])


def build():
    random.seed(31)
    M = mats()
    C.vivid(M)
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    M['bark'] = F.plain('bark', '#5e4029', rough=0.95, bump=0.5, bump_scale=70, vary=0.12)
    M['bark_lt'] = F.plain('bark_lt', '#c9a068', rough=0.88, bump=0.35, bump_scale=90, vary=0.1, emit='#a8804f', emit_strength=0.3)   # peeled logs under a roof: bare wood, no bark
    M['water'] = F.plain('water', '#2fa6cc', rough=0.1, bump=0.0, vary=0.0)

    # ── the mill house in the north-west corner: stone ground floor, half-timbered upper
    #    storey, steep tile roof, three dormers, a log hoist under the gable ────────────────
    global CHIMNEY
    T.PITCH = 44.0
    ridge = T.wing(M, MX0, MX1, MY0, MY1, 'y', doors=[('s', -0.5, 0.26, 0.44)], tall=0.9,
                   wstep=0.8, jstep=0.2, oh=0.12, win_dz=0.4,
                   dormers=[(0.5, 'e'), (1.05, 'w')], dormer_drop=0.2, dormer_back=0.35,
                   jskip_e=[(0.7, 1.95)], jskip_s=[(-1.95, -0.7)],
                   skip=[('e', 1.3, 0.7), ('s', -1.35, 0.6)], skip_up=[(f, 0.0, 99.0) for f in "nsew"])
    F.chimney(M, -0.95, 1.55, ridge - 0.2, 0.55)
    chim_top = ridge - 0.2 + 0.55 + 0.13
    E.flag(M, -0.95, 1.05, ridge, 0.5, 0.3)
    # ── the saw shed (south-west, ridge along x): stone back wall, pit saw, boards ───────
    open_wing(M, SX0, SX1, SY0, SY1, G + 0.8, 'x', pitch=38.0, stone_back='w', join=(0.0, 0.1))
    pit_saw(M, -1.6, -1.0, -0.45)
    board_stack(M, -1.45, 0.0, 0.4, 0.2, 0.26, 0.0)
    # (the small saw outside was removed: user review 2026-12-23)
    F.barrel(M, -1.5, -0.88, r=0.07, h=0.17)

    # ── the log store (east of the house): open to the east, stone back wall to the north ──
    open_wing(M, NX0, NX1, NY0, NY1, G + 0.8, 'x', pitch=38.0, stone_back='n', join=(0.1, 0.0))
    pile(M, 1.15, 1.1, 1.3, 3, 0.085, axis='x', seed=3, mat='bark_lt')
    pile(M, 1.15, 1.6, 1.3, 2, 0.085, axis='x', seed=5, mat='bark_lt')

    # ── the wooden yard fence, the gate in the south side in front of the mill door ──────
    ex, ey = F.entrance_point(W, H, *ENTRANCE)                     # (-0.5, -2.0)
    GATE = 0.4
    FX, FY = 1.92, -1.92
    WXF = -1.74                                                      # the west fence runs into the middle of the stone wall
    fence(M, [(WXF, FY), (ex - GATE, FY)])                         # south side, west of the gate
    fence(M, [(ex + GATE, FY), (FX, FY)])                            # south side, east of the gate
    fence(M, [(FX, FY), (FX, NY1 - 0.05)])                       # east side, all the way to the stone back wall (user review)
    fence(M, [(WXF, FY), (WXF, SY0 - 0.03)])                        # west side, ending against the saw shed wall
    for sx in (ex - GATE, ex + GATE):                                # the tall gate posts
        F.box(sx, FY, G, 0.09, 0.09, 0.52, M['timber'], bevel=0.005)
        F.box(sx, FY, G + 0.52, 0.12, 0.12, 0.03, M['planks'], bevel=0.004)
    for sg in (-1, 1):                                               # both leaves stand open, hung on the posts
        gate_leaf(M, ex + sg * (GATE - 0.03), FY + 0.18, 0.3, 0.42, math.pi / 2 + sg * 0.25)
    C.climber(M, 's', -1.92, 0.6, 0.3, 4)

    # ── the path: straight from the gate to the mill door ────────────────────────────────
    F.cobble_path(M, [(ex, ey), (ex, MY0 - 0.02)], seed=5)

    # ── the yard: a working sawmill yard ─────────────────────────────────────────────────
    crane(M, 0.55, -1.05, 0.85, (0.95, -1.05), 0.35, load='log')     # a jib crane lifting a log
    pile(M, 1.2, -1.6, 1.0, 3, 0.09, axis='x', seed=11)            # the big pile
    lone_log(M, (0.1, -1.7, G + 0.07), (0.7, -1.66, G + 0.07), 0.07)
    stump(M, 1.2, -0.55, r=0.11, h=0.14)
    axe_in_block(M, 1.2, -0.55, 0.14)                  # the chopping block
    stump(M, 1.45, -0.35, r=0.07, h=0.09)
    sawhorse(M, 0.55, 0.3, 1.2)
    billets(M, -0.02, 0.47, 0.34, 0.26, 0.16, 'y')                     # split firewood stacked against the house wall
    board_stack(M, 0.95, 0.3, 0.5, 0.26, 0.24, 0.2)
    wheelbarrow(M, 0.15, -0.5, 0.4, load=None, s=1.5)               # a barrow loaded with split logs
    for k, (sd, zz) in enumerate(((-0.05, 0.17), (0.0, 0.17), (0.05, 0.17), (-0.025, 0.215), (0.025, 0.215))):
        c_, s_ = math.cos(0.4), math.sin(0.4)
        bx, by = 0.15 + sd * 1.5 * c_, -0.5 + sd * 1.5 * s_            # the logs lie across the barrow, side by side along it
        lone_log(M, (bx + s_ * 0.1, by - c_ * 0.1, G + zz * 1.5 + 0.01), (bx - s_ * 0.1, by + c_ * 0.1, G + zz * 1.5 + 0.01), 0.026)
    bench(M, 1.6, 0.35)
    F.barrel(M, -0.2, 0.5, r=0.075, h=0.18)
    F.barrel(M, -0.75, -0.3, r=0.075, h=0.18)
    F.crate(M, 1.75, -1.2, 0.12, 0.3)
    F.bush(M, -1.82, 1.82, 0.15, 3, ['fl_white'])
    F.bush(M, -0.2, 0.45 + 0.1, 0.1, 6, ['fl_yel'])
    F.flower_patch(M, 0.2, -1.82, 5, ['fl_white', 'fl_pink'], 7)
    F.flower_patch(M, 1.75, -0.65, 4, ['fl_yel', 'fl_red'], 8)
    F.lantern(M, 's', MY0, -0.2, G + 0.55)
    C.climber(M, 'w', MX0, 1.2, 0.5, 1)
    C.climber(M, 's', MY0, -0.15, 0.5, 2)
    CHIMNEY = (-0.95, 1.55, chim_top)
    return M
