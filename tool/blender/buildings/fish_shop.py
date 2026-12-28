"""The Fisher's Hut (Fischerhütte), rebuilt 1:1 from the user's new concept picture
(2026-12-17). 4 x 4 tiles. Draft module: the game's id stays `fish_shop`; this file
replaces buildings/fish_shop.py once the previews are approved.

A two-storey half-timbered house (stone ground floor, plaster + timber upper floor, red
tile roof, a stone chimney) stands on the land at the back (north). In front of it a
wooden dock on piles in the water: the west deck carries a net frame with big nets hung
over it, a fish crate, a net-covered chest and a crate; a plank walk runs along the
house to the door, a jetty reaches south into the water (the road ends at its tip), the
east pier holds two fish crates. East of the house the earth plateau (with a raw cliff)
carries two drying racks hung with fish, a barrel and baskets. Two rowing boats lie in
the water.

Layout (x east, y north; the camera looks from +x/-y):

    land + house (back)            plateau: racks, barrel, baskets (east)
    west deck (nets)   plank walk along the house   east pier (fish crates)
    water, jetty to the south (the road), two rowing boats

Moving parts: nets and fish sway, the boats bob, plants sway, windows glow by themselves.
"""
import flag_fountain_kit as FK
import math
import random

from fw_kit import *  # noqa: F401,F403
from camp_kit import *  # noqa: F401,F403
import fw_kit as F
import civic_kit as C
import era1_common as E
import town_kit as T

ID = 'fish_shop'
GLOW = {
    "pane_glow": ("glow", 0.45, 6.0), "lamp": ("flicker", 0.7, 1.0), **C.LAMP_GLOW,
}
W, H = 4, 4
ENTRANCE = [("s", 2), ("n", 1)]      # the jetty tip (x = 0.5) and the back door (x = -0.5)
CHIMNEY = (-0.3, 1.4, G + 3.2)      # z set by build() from the real ridge
HEADROOM = 1.0
# cells the monsters may walk (grid x from the west, y from the NORTH): jetty, then the walk to the door
WALKWAY_TO = [(2, 3), (2, 2), (2, 1), (1, 2), (1, 1), (1, 0)]

UP = 0.06                           # the platform lies close to the ground; land and decks share this level
WZ = G + 0.01                       # the pond is sunk into the ground; water surface
ZD = G + UP                         # deck top
WATER = (-1.98, 1.98, -1.98, 0.6)   # the pond

# the house (outer wall planes; the stone base is inset 0.1)
HX0, HX1, HY0, HY1 = -1.95, 0.54, 0.45, 1.85
YS = HY0 + 0.1                      # the south stone wall plane = 0.55
DECK_N = 0.53                       # deck and land meet here, under the plinth


class Lift:
    """Everything built inside stands UP higher: author it at G, it ends on the deck level."""

    def __init__(self, dz=UP):
        self.dz = dz

    def __enter__(self):
        import bpy
        self._before = set(bpy.data.objects)
        return self

    def __exit__(self, *exc):
        import bpy
        for o in bpy.data.objects:
            if o not in self._before and o.parent is None:
                o.location.z += self.dz
        return False


# ── the dock ──────────────────────────────────────────────────────────────────
def deck(M, x0, x1, y0, y1):
    """Planks along y with dark gaps, a joist frame and edge beams underneath."""
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    box(xm, ym, ZD - 0.11, x1 - x0 - 0.02, y1 - y0 - 0.02, 0.05, M['timber'], bevel=0.002)
    n = max(2, round((x1 - x0) / 0.14))
    pw = (x1 - x0) / n
    for i in range(n):
        x = x0 + (i + 0.5) * pw
        box(x, ym, ZD - 0.07, pw - 0.018, y1 - y0, 0.07, M['planks'], bevel=0.003)
    for y in (y0 + 0.02, y1 - 0.02):                      # the rim boards at the ends of the planks
        box(xm, y, ZD - 0.14, x1 - x0, 0.04, 0.09, M['timber'], bevel=0.003)
    for x in (x0 + 0.02, x1 - 0.02):
        box(x, ym, ZD - 0.14, 0.04, y1 - y0, 0.09, M['timber'], bevel=0.003)


def pile(M, x, y, extra=0.1):
    cyl(x, y, WZ - 0.05, 0.05, 0.05, ZD + extra - WZ + 0.05, M['wood'], seg=10, bevel=0.0)
    ellipsoid(x, y, ZD + extra, 0.05, 0.05, 0.022, M['wood'], seg=10, rings=5)


def ramps(M):
    """Grass slopes down from the raised land to the map ground on the north, east and west edges."""
    a = math.atan2(UP, 0.18)
    L = math.hypot(0.18, UP) + 0.02
    zm = G + UP / 2 - 0.02
    rbox((1.89, 1.09, zm), (L, 1.78, 0.04), (0, a, 0), M["grass"], bevel=0.003)
    rbox((-1.89, 1.255, zm), (L, 1.45, 0.04), (0, -a, 0), M["grass"], bevel=0.003)
    rbox((0.0, 1.89, zm), (3.6, L, 0.04), (-a, 0, 0), M["grass"], bevel=0.003)


def jetty_ramp(M):
    """The road ends on a cobbled landing at the south edge; two low plank steps lead up to the jetty."""
    box(0.5, -1.56, G - 0.01, 0.68, 0.12, 0.05, M["planks"], bevel=0.003)
    box(0.5, -1.56, G + 0.035, 0.7, 0.14, 0.012, M["timber"], bevel=0.002)


def ripples(M):
    """Light ripple dashes on the water, drifting along the ground's diagonal like the map's sea;
    two emissive materials pulse out of step, so the surface seems to shimmer and move."""
    rnd = random.Random(23)
    covered = ((-1.97, -0.49, -1.81, 0.54), (-0.51, 0.46, -0.34, 0.54), (0.44, 1.96, -0.34, 0.21),
               (0.17, 0.83, -1.99, -0.32), (0.55, 1.65, -1.6, -0.4))      # decks, jetty, boat: nothing to see there
    k = 0
    pts = [[], [], [], []]
    y = -1.9
    while y < 0.5:
        x = -1.9 + (0.17 if int((y + 2) / 0.28) % 2 else 0.0)
        while x < 1.9:
            px, py = x + rnd.uniform(-0.12, 0.12), y + rnd.uniform(-0.09, 0.09)
            inpond = py < 0.2 or px < 0.4
            if inpond and not any(a <= px <= b and c <= py <= d for a, b, c, d in covered):
                ln = rnd.uniform(0.06, 0.13)
                if rnd.random() < 0.5:
                    ln, wd = ln, 0.022
                else:
                    ln, wd = 0.022, ln
                pts[k % 4].append((px, py, ln, wd))
                k += 1
            x += 0.4
        y += 0.32
    # four groups bob out of step: the ripples visibly move over the water
    for gi, (per, amp) in enumerate(((2.6, 0.016), (3.1, 0.013), (3.7, 0.018), (4.3, 0.014))):
        with F.anim('water%d' % gi, 'bob', pivot=(0, 0, WZ), amp=amp, period=per):
            for px, py, ln, wd in pts[gi]:
                box(px, py, WZ - 0.004, ln, wd, 0.016, M['ripple'], bevel=0)


def pond(M):
    for (x0, x1, y0, y1) in ((-1.98, 1.98, -1.98, 0.2), (-1.98, 0.45, 0.2, DECK_N)):      # the rest is the map grass
        box((x0 + x1) / 2, (y0 + y1) / 2, WZ - 0.06, x1 - x0, y1 - y0, 0.06, M["water"], bevel=0)


def land(M, x0, x1, y0, y1, top="dirt"):
    """Earth with a raw cliff side, a tan top."""
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    box(xm, ym, G, x1 - x0, y1 - y0, ZD - G - 0.04, M["soil"], bevel=0.004)
    box(xm, ym, ZD - 0.04, x1 - x0, y1 - y0, 0.04, M[top], bevel=0.003)


# ── nets and fish ─────────────────────────────────────────────────────────────
def net_panel(M, a, b, ztop, hang, bulge, nrm, name, sp=0.085):
    """A net hung from a rail: strands down to a sagging hem, cross strands between them,
    the whole sheet bulging out a little, swaying about the rail."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(3, round(L / sp))
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L

    def zb(u):
        return ztop - hang * (0.62 + 0.38 * math.sin(math.pi * u))

    def pt(u, z):
        o = bulge * math.sin(math.pi * u)
        return (a[0] + (b[0] - a[0]) * u + nrm[0] * o, a[1] + (b[1] - a[1]) * u + nrm[1] * o, z)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    with F.anim(name, 'sway', pivot=(mx, my, ztop), amp=0.11, period=3.4):
        for i in range(n + 1):
            u = i / n
            beam(pt(u, ztop - 0.01), pt(u, zb(u)), 0.02, M['net'], bevel=0)
        k = 1
        while ztop - k * sp > ztop - hang:
            z = ztop - k * sp
            for i in range(n):
                u0, u1 = i / n, (i + 1) / n
                if z >= zb(u0) and z >= zb(u1):
                    beam(pt(u0, z), pt(u1, z), 0.02, M['net'], bevel=0)
            k += 1
        for i in range(n):                                # the hem rope
            u0, u1 = i / n, (i + 1) / n
            beam(pt(u0, zb(u0)), pt(u1, zb(u1)), 0.026, M['tar'], bevel=0)


def net_frame(M):
    """Six posts in two columns, rails along x, a rail along the east column, nets over them."""
    PH = 0.95
    xs = (-1.72, -0.72)
    ys = (-1.62, -0.72, 0.18)
    zt = ZD + PH
    for x in xs:
        for y in ys:
            beam((x, y, ZD), (x, y, zt + 0.02), 0.07, M['wood'])
            ellipsoid(x, y, zt + 0.03, 0.04, 0.04, 0.025, M['wood'], seg=10, rings=5)
    for y in ys:                                          # the rails along x, a little proud of the posts
        beam((xs[0] - 0.05, y, zt - 0.03), (xs[1] + 0.05, y, zt - 0.03), 0.06, M['wood'])
    beam((xs[1], ys[0] - 0.05, zt - 0.03), (xs[1], ys[2] + 0.05, zt - 0.03), 0.06, M['wood'])
    beam((xs[0], ys[0], zt - 0.04), (xs[0], ys[2], zt - 0.04), 0.03, M['net'], bevel=0)   # a rope along the west column
    for y in ys:                                          # rope bindings where rail meets post
        for x in xs:
            box(x, y, zt - 0.075, 0.09, 0.09, 0.03, M['net'], bevel=0.002)
    ztn = zt - 0.04
    net_panel(M, (xs[0], ys[0]), (xs[1], ys[0]), ztn, 0.62, 0.07, (0, -1), 'net_front')
    net_panel(M, (xs[0], ys[0]), (xs[0], ys[1]), ztn, 0.6, 0.07, (-1, 0), 'net_wl')
    net_panel(M, (xs[0], ys[1]), (xs[0], ys[2]), ztn, 0.6, 0.06, (-1, 0), 'net_wl2')
    net_panel(M, (xs[0], ys[1]), (xs[1], ys[1]), ztn, 0.5, 0.06, (0, 1), 'net_mid')
    net_panel(M, (xs[0], ys[2]), (xs[1], ys[2]), ztn, 0.55, 0.06, (0, 1), 'net_back')


def _fish_mats(M, mat):
    if mat == 'fish_o':
        return M['fish_o'], M['fish_od'], M['fish_olt']
    return M['fish_s'], M['fish_dk'], M['fish_lt']


def fish_body(M, x, y, z, mat='fish_s', rot=0.0, s=1.0):
    """One fish lying on its side (along u = rot), seen from above: dark back, light belly,
    head with eye and gill, forked tail, a dorsal fin."""
    body, dk, lt = _fish_mats(M, mat)
    c, sn = math.cos(rot), math.sin(rot)

    def P_(u, v, dz=0.0):
        return (x + c * u * s - sn * v * s, y + sn * u * s + c * v * s, z + dz * s)
    ellipsoid(*P_(0, 0), 0.085 * s, 0.032 * s, 0.026 * s, body, seg=14, rings=8, tilt=(0, 0, rot))
    ellipsoid(*P_(0.0, -0.013, 0.004), 0.07 * s, 0.018 * s, 0.022 * s, lt, seg=12, rings=6, tilt=(0, 0, rot))   # belly
    ellipsoid(*P_(-0.005, 0.016, 0.012), 0.065 * s, 0.015 * s, 0.018 * s, dk, seg=12, rings=6, tilt=(0, 0, rot))  # back
    ellipsoid(*P_(0.07, 0.0), 0.034 * s, 0.026 * s, 0.022 * s, body, seg=10, rings=6, tilt=(0, 0, rot))         # head
    ellipsoid(*P_(0.07, -0.019, 0.01), 0.011 * s, 0.006 * s, 0.011 * s, M['fl_white'], seg=8, rings=4, tilt=(0, 0, rot))
    ellipsoid(*P_(0.073, -0.023, 0.01), 0.006 * s, 0.005 * s, 0.006 * s, M['dark'], seg=6, rings=4, tilt=(0, 0, rot))
    rbox(P_(0.045, -0.02, 0.0), (0.006 * s, 0.006 * s, 0.03 * s), (0, 0, rot), dk, bevel=0)                     # gill
    for sg in (-1, 1):                                                                                          # forked tail
        rbox(P_(-0.115, sg * 0.014), (0.05 * s, 0.01 * s, 0.014 * s), (0, 0, rot + sg * 0.5), body, bevel=0)
    rbox(P_(-0.01, 0.012, 0.03), (0.04 * s, 0.006 * s, 0.018 * s), (0, 0, rot), dk, bevel=0)                    # dorsal fin


def fish_crate(M, x, y, rot=0.0):
    """A wicker-sided open crate on the deck, packed with ice and fish."""
    w, d, h = 0.42, 0.32, 0.17
    c, s = math.cos(rot), math.sin(rot)
    rbox((x, y, ZD + h / 2), (w, d, h - 0.02), (0, 0, rot), M['wicker'], bevel=0.004)
    for u, v, ww, dd in ((0, d / 2, w + 0.02, 0.025), (0, -d / 2, w + 0.02, 0.025),
                         (w / 2, 0, 0.025, d + 0.02), (-w / 2, 0, 0.025, d + 0.02)):
        rbox((x + c * u - s * v, y + s * u + c * v, ZD + h - 0.005), (ww, dd, 0.03), (0, 0, rot), M['timber'], bevel=0.003)
    for u in (-w / 2, w / 2):
        for v in (-d / 2, d / 2):
            rbox((x + c * u - s * v, y + s * u + c * v, ZD + h / 2 - 0.01), (0.035, 0.035, h), (0, 0, rot), M['timber'], bevel=0.003)
    rbox((x, y, ZD + h - 0.012), (w - 0.07, d - 0.07, 0.035), (0, 0, rot), M['ice'], bevel=0.003)
    rnd = random.Random(int(abs(x * 31 + y * 17) * 100))
    fz = ZD + h + 0.012                                       # the crate is heaped: two layers of fish, the ice hardly shows
    for row in (-1, 1):
        for col in (-1, 1):
            u, v = col * 0.1 + rnd.uniform(-0.015, 0.015), row * 0.065 + rnd.uniform(-0.01, 0.01)
            fish_body(M, x + c * u - s * v, y + s * u + c * v, fz + 0.012, "fish_s", rot + rnd.uniform(-0.2, 0.2) + (0 if col > 0 else math.pi), 1.0)
    for k in range(3):
        u, v = (k - 1) * 0.12, rnd.uniform(-0.03, 0.03)
        fish_body(M, x + c * u - s * v, y + s * u + c * v, fz + 0.045, "fish_o" if k == 1 else "fish_s", rot + rnd.uniform(-0.35, 0.35) + (math.pi if k == 1 else 0), 1.0)


def net_chest(M, x, y):
    """A low plank chest with a net thrown over it."""
    rbox((x, y, ZD + 0.1), (0.5, 0.36, 0.2), (0, 0, 0.0), M['planks'], bevel=0.005)
    rnd = random.Random(5)
    for _ in range(9):
        ellipsoid(x + rnd.uniform(-0.2, 0.2), y + rnd.uniform(-0.13, 0.13), ZD + 0.2 + rnd.uniform(0, 0.02),
                  rnd.uniform(0.07, 0.11), rnd.uniform(0.06, 0.09), 0.03, M['net'], seg=10, rings=6,
                  tilt=(0, 0, rnd.uniform(0, 3.1)))
    for u in (-0.2, 0.0, 0.2):                              # net hanging over the south face
        ellipsoid(x + u, y - 0.19, ZD + 0.13, 0.07, 0.02, 0.075, M['net'], seg=10, rings=6)


def wood_crate(M, x, y):
    F.crate(M, x, y, 0.3, 0.0, z=ZD, kind=1)


# ── the drying racks (lifted: built at G) ────────────────────────────────────
def hang_fish(M, x, y, ztop, i, S=1.25):
    """A fish hung by its head, tail down: a slender tapered body, a dark blue back, a silver
    belly, a small eye, a thin gill, a wide forked tail and a fin on the back. S scales it."""
    body, dk, lt = _fish_mats(M, 'fish_o' if i % 4 == 3 else 'fish_s')
    beam((x, y, ztop), (x, y, ztop - 0.07), 0.012, M['net'], bevel=0)
    zt = ztop - 0.05
    zc = zt - 0.15 * S
    ellipsoid(x, y, zc, 0.042 * S, 0.032 * S, 0.12 * S, body, seg=14, rings=10)                          # body
    ellipsoid(x, y, zt - 0.045 * S, 0.03 * S, 0.026 * S, 0.05 * S, body, seg=10, rings=6)                  # the pointed head
    ellipsoid(x, y, zc - 0.115 * S, 0.026 * S, 0.02 * S, 0.06 * S, body, seg=10, rings=6)                  # the slim tail root
    ellipsoid(x - 0.02 * S, y - 0.008 * S, zc + 0.005 * S, 0.02 * S, 0.034 * S, 0.13 * S, dk, seg=12, rings=8)    # dark back
    ellipsoid(x + 0.022 * S, y - 0.01 * S, zc - 0.01 * S, 0.02 * S, 0.033 * S, 0.11 * S, lt, seg=12, rings=8)      # silver belly
    ellipsoid(x + 0.004 * S, y - 0.03 * S, zt - 0.05 * S, 0.011 * S, 0.006, 0.011 * S, M['fl_white'], seg=8, rings=4)
    ellipsoid(x + 0.004 * S, y - 0.035 * S, zt - 0.05 * S, 0.006 * S, 0.005, 0.006 * S, M['dark'], seg=6, rings=4)
    rbox((x + 0.002, y - 0.034 * S, zt - 0.1 * S), (0.05 * S, 0.006, 0.006 * S), (0, 0, 0), dk, bevel=0)   # the gill
    for sg in (-1, 1):                                                                                  # wide forked tail
        rbox((x + sg * 0.03 * S, y, zc - 0.215 * S), (0.022 * S, 0.014, 0.085 * S), (0, sg * 0.5, 0), dk, bevel=0)
    rbox((x - 0.04 * S, y, zc + 0.1 * S), (0.026 * S, 0.01, 0.06 * S), (0, -0.3, 0), dk, bevel=0)       # dorsal fin
    rbox((x + 0.036 * S, y - 0.01 * S, zc - 0.05 * S), (0.02 * S, 0.01, 0.045 * S), (0, 0.4, 0), lt, bevel=0)


LAYER_DEPTH = {}      # layer name -> (x, y, bias): make_building sorts these by the camera's depth, every quarter turn


def drying_rack(M, x0, x1, y, top, nfish, name):
    """Two crossed-leg frames and a rail resting in the forks, fish on strings.
    Every leg, the fish and the rail are separate layers; the bake orders them by depth for each
    view, so the fish always hang behind the legs nearer the camera and in front of the far ones."""
    cx = (x0 + x1) / 2
    for x in (x0 + 0.08, x1 - 0.08):
        for g in (-1, 1):
            n = '%s_leg%d%d' % (name, int(x > cx), g > 0)
            with F.anim(n, 'bob', pivot=(x, y, G), amp=0.0, period=3.0):
                beam((x, y - g * 0.15, G), (x, y + g * 0.035, top + 0.12), 0.045, M['wood'])
            LAYER_DEPTH[n] = (x, y - g * 0.06, 0.0)
    with F.anim(name, 'sway', pivot=(cx, y, G + top), amp=0.2, period=2.6):
        for i in range(nfish):
            x = x0 + 0.3 + (x1 - x0 - 0.6) * i / max(1, nfish - 1)
            hang_fish(M, x, y + (0.02 if i % 2 else -0.02), top - 0.01, i)
    LAYER_DEPTH[name] = (cx, y, 0.0)
    with F.anim(name + '_rail', 'bob', pivot=(cx, y, G + top), amp=0.0, period=3.0):
        beam((x0, y, top), (x1, y, top), 0.05, M['wood'])
        for x in (x0 + 0.08, x1 - 0.08):
            box(x, y, top - 0.02, 0.07, 0.07, 0.045, M['net'], bevel=0.002)
    LAYER_DEPTH[name + '_rail'] = (cx, y, 0.02)


def basket(M, x, y, r=0.085, h=0.1, fish=True):
    cyl(x, y, G, r * 0.82, r, h, M['wicker'], seg=16)
    cyl(x, y, G + h - 0.012, r + 0.012, r + 0.012, 0.024, M['timber'], seg=16)
    for g in (-1, 1):                                        # two ear handles
        ellipsoid(x + g * (r + 0.012), y, G + h + 0.015, 0.014, 0.03, 0.03, M['wicker'], seg=8, rings=6)
    if fish:
        ellipsoid(x, y, G + h - 0.005, r * 0.78, r * 0.78, 0.022, M['ice'], seg=14, rings=5)
        fish_body(M, x, y, G + h + 0.02, "fish_s", 0.5, 1.0)


# ── boats ─────────────────────────────────────────────────────────────────────
def rowboat(M, cx, cy, yaw, L=1.05, B=0.4, name='boat'):
    """A rowing boat, kept simple so it reads: a mid-brown hull, one dark rim, a light
    wooden floor, three light thwarts, a raised stem and stern post, one oar."""
    c, s = math.cos(yaw), math.sin(yaw)
    z0 = WZ
    n = 24
    sl = L / n

    def wp(u, v, z):
        return (cx + c * u - s * v, cy + s * u + c * v, z)

    def wid_at(t):
        return B * max(0.12, (1 - abs(t) ** 2.4)) ** 0.7
    with F.anim(name, "rock", pivot=(cx, cy, WZ), amp=0.05, period=3.4):      # the boat rolls to and fro, undistorted
        for k in range(n):
            t = (k + 0.5) / n * 2 - 1
            wid = wid_at(t)
            rise = 0.05 * abs(t) ** 2.6
            u = t * L / 2
            rbox(wp(u, 0, z0 + 0.04), (sl * 1.7, wid, 0.07), (0, 0, yaw), M['planks'], bevel=0.002)             # hull
            rbox(wp(u, 0, z0 + 0.082), (sl * 1.7, max(0.02, wid - 0.08), 0.03), (0, 0, yaw), M['crate'], bevel=0)  # light floor
            for sg in (-1, 1):
                vv = sg * (wid / 2 - 0.02)
                rbox(wp(u, vv, z0 + 0.1 + rise / 2), (sl * 1.7, 0.055, 0.12 + rise), (0, 0, yaw), M['planks'], bevel=0.002)   # side
                rbox(wp(u, vv, z0 + 0.17 + rise), (sl * 1.7, 0.055, 0.02), (0, 0, yaw), M['wood'], bevel=0)                   # the dark rim
        for sg, ht in ((1, 0.2), (-1, 0.15)):                                                                   # stem and stern post
            rbox(wp(sg * (L / 2 - 0.015), 0, z0 + 0.1 + ht / 2), (0.05, 0.05, ht), (0, 0, yaw), M['wood'], bevel=0.002)
        for t in (-0.42, 0.04, 0.5):                                                                              # the thwarts
            wd = wid_at(t)
            rbox(wp(t * L / 2, 0, z0 + 0.13), (0.1, wd - 0.02, 0.03), (0, 0, yaw), M['crate'], bevel=0.002)
        p0, p1 = wp(0.04, -0.12, z0 + 0.16), wp(-0.04, 0.34, z0 + 0.2)                                           # one oar, blade out over the side
        beam(p0, p1, 0.022, M['crate'], bevel=0.002)
        rbox(wp(-0.05, 0.4, z0 + 0.2), (0.07, 0.12, 0.012), (0, 0, yaw), M['crate'], bevel=0.002)


def build():
    random.seed(17)
    M = mats()
    C.vivid(M)
    C.lamp_mats(M)
    C.reset_lamps()
    E.extra_mats(M)
    M['water'] = F.plain('water', '#2fa6cc', rough=0.85, bump=0.0, vary=0.0)
    M['wicker'] = F.plain('wicker', '#b07c3c', rough=0.9, bump=0.5, bump_scale=130, vary=0.1)
    M['ice'] = F.plain('ice', '#d4e6ee', rough=0.3, bump=0.1, vary=0.04)
    M['net'] = F.plain('net', '#6f6a45', rough=0.95, bump=0.2, vary=0.1)
    M['wood'] = F.plain('wood', '#7a5430', rough=0.9, bump=0.5, bump_scale=70, vary=0.12)
    M["ripple"] = F.plain("ripple", "#6cc4de", rough=0.3, bump=0.0, vary=0.0)
    M['fish_s'] = F.plain('fish_s', '#6f8ca3', rough=0.35, metal=0.3, bump=0.05, vary=0.08)
    M["fish_dk"] = F.plain("fish_dk", "#2f4a66", rough=0.4, metal=0.2, bump=0.05, vary=0.06)
    M["fish_lt"] = F.plain("fish_lt", "#cfdde6", rough=0.35, metal=0.2, bump=0.05, vary=0.05)
    M["fish_o"] = F.plain("fish_o", "#e08a3e", rough=0.5, bump=0.05, vary=0.08)
    M["fish_od"] = F.plain("fish_od", "#a8481f", rough=0.5, bump=0.05, vary=0.08)
    M["fish_olt"] = F.plain("fish_olt", "#f2c07a", rough=0.5, bump=0.05, vary=0.08)

    pond(M)
    FK.ripple_water(M, 'rect', 'pondrip', 0.0, -0.9, WZ, 3.8, 2.0, seed=8, n=30)     # the map's drifting ripples

    # ── land ────────────────────────────────────────────────────────────────────

    # ── piles ───────────────────────────────────────────────────────────────────
    for (x, y) in ((-1.86, -1.77), (-1.25, -1.77), (-0.62, -1.77), (-0.58, -1.05), (-0.55, -0.34), (-1.86, -1.0), (-1.86, -0.25),
                   (0.22, -1.38), (0.78, -1.38), (0.78, -1.0), (0.22, -1.0),
                   (0.46, -0.31), (1.05, -0.31), (1.92, -0.31), (1.92, 0.12)):
        pile(M, x, y, extra=0.1 if (x, y) != (-0.58, -1.05) else 0.05)

    # ── decks ───────────────────────────────────────────────────────────────────
    deck(M, -1.95, -0.5, -1.80, DECK_N)                     # the west deck
    deck(M, -0.5, 0.45, -0.33, DECK_N)                      # the walk along the house
    deck(M, 0.45, 1.95, -0.33, 0.2)                         # the east pier
    deck(M, 0.18, 0.82, -1.5, -0.33)
    jetty_ramp(M)                       # the jetty

    net_frame(M)
    fish_crate(M, -0.9, -1.12)
    net_chest(M, -0.85, -0.3)
    wood_crate(M, -0.6, 0.27)
    for k in range(5):                                      # planks stacked against the house wall
        box(-1.28, 0.22, ZD + 0.03 * k, 0.5, 0.3, 0.03, M['planks'], bevel=0.003)
    fish_crate(M, 1.12, -0.12)
    fish_crate(M, 1.6, -0.12)

    # ── the house, on the land ────────────────────────────────────────────────
    global CHIMNEY
    with Lift(0.0):
        T.PITCH = 48.0
        pl_up = ['fl_white']
        wins = [("s", -1.5, "SH", False, 0.0, None, pl_up), ('s', -0.75, "SH", True, 0.0, None, None),
                ('s', -0.1, "SH", False, 0.0, None, pl_up),
                ("e", 0.9, "SH", True, 0.0, None, pl_up), ("e", 1.5, "SH", False, 0.0, None, pl_up),
                ("n", -1.5, "SH", False, 0.0, None, None), ('n', -0.75, "SH", True, 0.0, None, None),
                ("n", 0.0, "SH", False, 0.0, None, None),
                ('w', 1.15, "SH", True, 0.0, None, pl_up)]
        wins = [(f, a, ["teal", "red", "mustard"][i % 3], *rest) for i, (f, a, _s, *rest) in enumerate(wins)]   # shutters
        ridge = T.wing(M, HX0, HX1, HY0, HY1, 'x', doors=[], tall=0.85, oh=0.12, oe=0.14, jstep=0.3, win_dz=0.42,
                       wins_custom=(wins, []), stone_wins=[('s', -0.69), ("n", -1.4), ('w', 1.15)],
                       gable_windows="e", beds=False)
        F.door(M, "s", YS, -0.1, 0.24, 0.46, ZD, step="planks")
        F.rbox(F.P('s', YS, -0.1, ZD + 0.52 - G + G, 0.03), F.D("s", 0.4, 0.07, 0.05), (0, 0, 0), M['stone'], bevel=0.004)
        YN = HY1 - 0.1                                      # the back door, with its own cobbled way to the north edge
        F.door(M, "n", YN, -0.5, 0.24, 0.46, G, step="stone")
        F.rbox(F.P("n", YN, -0.5, G + 0.52, 0.03), F.D("n", 0.4, 0.07, 0.05), (0, 0, 0), M["stone"], bevel=0.004)
        F.cobble_path(M, [(-0.5, YN + 0.1), (-0.5, 2.0)], seed=3, width=0.22)
        ch_base = ridge - 0.5
        F.chimney(M, -0.3, 1.4, ch_base, 0.82)
        CHIMNEY = (-0.3, 1.4, ch_base + 0.82 + 0.13 + UP)

        # ── the plateau east of the house: two drying racks, a barrel, baskets ─
        drying_rack(M, 1.02, 1.97, 0.62, 0.72, 3, 'rack_a')
        drying_rack(M, 1.02, 1.97, 1.36, 0.86, 4, 'rack_b')
        F.barrel(M, 0.8, 0.66, r=0.1, h=0.24)
        basket(M, 1.42, 0.55)
        basket(M, 1.72, 0.52, r=0.07, h=0.08)
        basket(M, 1.66, 1.1, r=0.085, h=0.11, fish=True)
        F.bush(M, -1.8, 1.8, 0.14, 3, ['fl_white'])
        F.bush(M, 0.3, 1.78, 0.12, 4, ['fl_yel'])

    # ── boats ───────────────────────────────────────────────────────────────────
    rowboat(M, 1.08, -1.0, math.pi / 2, name="boat_a")
    return M
