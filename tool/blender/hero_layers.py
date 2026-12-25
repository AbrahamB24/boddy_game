"""Hero creator art on the PEAR base figure (user pick 7, no mouth, 2026-12-22): every part as its own
transparent layer, one fixed camera.

    "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --python tool/blender/hero_layers.py -- \
        --out assets/images/hero [--only skin,face,hair_1] [--samples 48]

Same kit and look as the tutorial wizard (narrators.py): ellipsoids voxelised on ONE global grid, so
layers rendered separately line up voxel for voxel. Layers the player recolours are rendered white /
light grey ('tint', 'tint2', 'tint3' = lit, shaded, deep) and multiplied with the chosen colour in
Flutter, so the voxel shading survives. Everything else keeps its own colours.

Body layers (skin_<n>, body_<n>_c, body_<n>_f) come from ONE lit scene per outfit, cut by a flat ID render.
Head and item layers are rendered one by one, so what a body part would hide in a real render has to be hidden
by hand: the occluder is added to the scene as an invisible HOLDOUT object.
  hair/beard/gear/item  hidden by the bare figure (back hair, a hat's inside, a staff behind the fist)
  hair, hood           hidden by the figure incl. tunic and armour
  rings (belts, bands)  only the half facing the camera

Facing +x, z up. Names: body_<n>_c (tinted by outfit colour) / body_<n>_f (fixed), skin (the whole bare
figure, tinted by skin colour), face, hair_<n>, beard_<n>, gear_<n>_c / gear_<n>_f, item_<n>_f /
item_<n>_c (tinted by the item glow colour). Draw order: HeroComposer._compose in
lib/features/avatar/hero_look.dart. The bare figure is hero_base7.py's, kept in sync here.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cute_monsters as cm  # noqa: E402
import pro_kit as K  # noqa: E402
import thunderwake_voxel as tw  # noqa: E402

PAL = dict(
    tint='#ffffff', tint2='#d2d2d2', tint3='#a6a6a6',
    leather='#79502d', leather2='#4f321b', gold='#e2b94a', steel='#c3cad4', steel2='#8e97a6',
    wood='#7a5230', iron='#3a3a46', page='#fff6dc', bone='#f0e8d0', shirt='#e6dcc4',
    ribbon='#b02a2a', cheek='#ffb4a0', feather='#f4f4f4', eyewhite='#f4ece0', brow='#5a3626',
    cover='#8c2b36', cover2='#5c1a24',
    glowflame=('#ff3a00', '#ff3a00', 1.6), glowflame2=('#ffa000', '#ffa000', 1.5), glowlamp=('#ff9800', '#ff9800', 1.7),
    glowtint=('#ffffff', '#ffffff', 1.6),
)

HEAD = (.05, 0, .82)
HR = (.27, .245, .24)

# Arms. The figure's right arm (-y, on the viewer's left) is bent forward into a fist that holds the
# item; the left hangs relaxed at the side. (elbow, wrist) per side.
ARM = {
    -1: ((.07, -.37, .47), (.15, -.47, .40)),
    1: ((.04, .335, .47), (.11, .37, .35)),
}
RH = (.175, -.50, .385)    # right fist: the item goes through here, out beside the body, clear of the face
LH = (.115, .37, .33)      # left hand

CAM_DIR = (5.2 / 6.56, -4.0 / 6.56)      # horizontal direction towards the camera


def ring(b, cx, cy, z, rx, ry, r, m, n=56, full=False):
    """A band of beads round a body: hugs the shape, never sticks out like a plate. Only the half
    facing the camera unless full: layers are rendered one by one, so the far half would otherwise
    show through the body in front of it."""
    for k in range(n):
        a = k / n * 2 * math.pi
        if not full and math.cos(a) * CAM_DIR[0] + math.sin(a) * CAM_DIR[1] < -.06:
            continue
        b.E(cx + math.cos(a) * rx, cy + math.sin(a) * ry, z, r, r, r, m)


def ring_yz(b, x, cy, cz, ry, rz, r, m, n=44):
    """A full ring standing in the y-z plane (a shield's rim), facing the camera's side."""
    for k in range(n):
        a = k / n * 2 * math.pi
        b.E(x, cy + math.cos(a) * ry, cz + math.sin(a) * rz, r, r, r, m)


def hug(rx, ry, zc, rz, z, pad=.012):
    """Radii of an ellipsoid (centre height zc, half height rz) at height z, plus a little."""
    f = math.sqrt(max(0.0, 1 - ((z - zc) / rz) ** 2))
    return rx * f + pad, ry * f + pad


def arm(b, sg, m, upto='wrist', r=.08, cuff=None):
    """Sleeve along the base figure's arm: shoulder -> elbow -> wrist."""
    el, wr = ARM[sg]
    b.E(0, sg * .25, .60, r * 1.22, r * 1.18, r * 1.18, m)
    b.L((0, sg * .25, .60), el, r, r * .9, m)
    b.E(*el, r * .95, r * .93, r * .93, m)
    if upto == 'wrist':
        # the sleeve ends in an opening a little WIDER than the fist, which comes out of it: a cut end of the same
        # width as the fist would run through it and come out ragged
        end = tuple(el[i] + (wr[i] - el[i]) * .72 for i in range(3))
        b.L(el, end, r, r * .98, m)
        if cuff:
            t = .62
            b.E(el[0] + (wr[0] - el[0]) * t, el[1] + (wr[1] - el[1]) * t, el[2] + (wr[2] - el[2]) * t, r * .98, r * .96, r * .55, cuff)


# ── the bare figure ──────────────────────────────────────────────────────

def _hand(b, p, side):
    x, y, z = p
    b.E(x, y, z, .062, .058, .07, 'tint')
    for k, dy in enumerate((-.032, -.011, .011, .032)):
        b.E(x + .012, y + dy, z - .075 - (.006 if k in (1, 2) else 0), .019, .017, .045, 'tint')
    b.E(x + .045, y - side * .05, z - .015, .022, .02, .04, 'tint', (0, .6, 0))


def _fist(b, p):
    """A closed fist round a shaft that runs up and down through it."""
    x, y, z = p
    b.E(x, y, z, .075, .072, .068, 'tint')
    for dy in (-.047, -.016, .016, .047):
        b.E(x + .058, y + dy, z - .004, .024, .022, .03, 'tint')
    b.E(x + .02, y + .068, z + .05, .03, .024, .026, 'tint')                # thumb over the top


def _foot(b, x, y):
    b.E(x + .065, y, .042, .12, .085, .043, 'tint')
    for dy in (-.05, -.017, .017, .05):
        b.E(x + .165, y + dy, .030, .027, .024, .023, 'tint2')


def head(b):
    b.E(.05, 0, .86, .27, .245, .21, 'tint')                      # skull
    b.E(.09, 0, .70, .21, .175, .14, 'tint')                      # slim lower face: no cheek pouches
    b.E(.18, 0, .70, .12, .135, .095, 'tint')
    for sg in (-1, 1):
        b.E(.03, sg * .255, .83, .05, .05, .085, 'tint')
        b.L((.02, sg * .27, .86), (-.02, sg * .335, .94), .06, .02, 'tint')
        b.E(.015, sg * .30, .84, .028, .018, .05, 'tint2')
    b.E(.285, 0, .75, .075, .062, .060, 'tint')
    b.E(.335, 0, .74, .045, .045, .042, 'tint2')
    for sg in (-1, 1):
        b.E(.365, sg * .018, .725, .010, .012, .010, 'tint3')


def skin(b):
    b.E(.02, 0, .64, .14, .13, .08, 'tint')                      # short neck under the head
    b.E(0, 0, .41, .30, .28, .23, 'tint')
    b.E(.04, 0, .31, .23, .21, .13, 'tint')
    b.E(0, 0, .53, .23, .22, .12, 'tint')
    b.E(.28, 0, .27, .025, .03, .025, 'tint3')
    for sg in (-1, 1):
        b.L((0, sg * .115, .22), (.01, sg * .12, .06), .105, .09, 'tint')
        _foot(b, .0, sg * .125)
        el, wr = ARM[sg]
        b.E(0, sg * .25, .60, .095, .09, .09, 'tint')
        b.L((0, sg * .25, .60), el, .075, .065, 'tint')
        b.E(*el, .068, .066, .066, 'tint')
        b.L(el, wr, .062, .052, 'tint')
    _fist(b, RH)
    _hand(b, LH, 1)
    head(b)


def _hs(y, z):
    """x of the head's surface at (y, z): things on the face sit ON it instead of standing off."""
    t = 1 - (y / HR[1]) ** 2 - ((z - HEAD[2]) / HR[2]) ** 2
    return HEAD[0] + HR[0] * math.sqrt(max(t, 0.0))


def face(b):
    """Face variant 7 (user pick 2026-12-22): determined, slanted dark eyes tilted inward, ONE highlight voxel,
    no brows, no mouth. Every part sits ON the head's surface (_hs), flat, nothing stands off the face."""
    ez = HEAD[2] - HR[2] * .02
    for sg in (-1, 1):
        ye = sg * .115
        b.E(_hs(ye, ez) - .036 + .012, ye, ez, .036, .078, .066, 'dark', (sg * .5, 0, 0))
        yh, zh = sg * .105, ez + .028
        b.E(_hs(yh, zh) + .006, yh, zh, .022, .022, .022, 'white')


# ── outfits ──────────────────────────────────────────────────────────────

def body_c(b, n):
    if n == 0:   # robe
        b.E(0, 0, .44, .325, .305, .17, 'tint')               # belly: the robe must enclose the whole skin pear
        b.E(0, 0, .50, .26, .25, .17, 'tint')                 # chest
        b.E(0, 0, .30, .335, .31, .20, 'tint')                # hips
        b.E(0, 0, .12, .385, .355, .12, 'tint')               # skirt flares to the floor
        b.E(0, 0, .035, .405, .375, .035, 'tint2')            # hem band
        for sg in (-1, 1):
            arm(b, sg, 'tint', cuff='tint2', r=.09)
    elif n == 1:  # tunic + trouser legs
        b.E(0, 0, .43, .315, .295, .24, 'tint')
        b.E(0, 0, .55, .245, .235, .11, 'tint')
        b.E(0, 0, .27, .28, .265, .13, 'tint2')               # hips: no bare skin between belt and trousers
        for sg in (-1, 1):
            arm(b, sg, 'tint', upto='elbow', r=.088)
            b.L((0, sg * .118, .30), (.01, sg * .12, .12), .114, .106, 'tint2')
    elif n == 2:  # armour: the tabard is the colour
        b.E(.305, 0, .43, .05, .125, .22, 'tint')                # tabard: a cloth panel hanging from the chest, in front of the plate
        b.E(.27, 0, .22, .05, .115, .12, 'tint2')               # its lower end hangs over the hip plate
    else:         # explorer: vest + scarf
        b.E(.23, -.14, .46, .085, .11, .19, 'tint'); b.E(.23, .14, .46, .085, .11, .19, 'tint')
        ring(b, .03, 0, .635, .215, .21, .036, 'tint')
        b.E(.18, -.08, .56, .04, .06, .11, 'tint2')


def boot(b, sg, mat):
    """A boot: shaft, rounded foot, toe cap. Part of the fixed group, so the trouser leg or greave hangs over the
    shaft's top and the opening is never seen."""
    y = sg * .12
    b.L((0, y, .205), (.01, y, .09), .104, .097, mat)
    # a sloping top (toe down) gives regular voxel steps; a flat dome gives random islands of light and dark
    b.E(.075, y, .068, .15, .104, .07, mat, (0, .2, 0))
    b.E(.2, y, .05, .06, .088, .05, mat, (0, .3, 0))


def body_f(b, n):
    if n == 0:
        ring(b, 0, 0, .40, *hug(.335, .31, .30, .20, .40, pad=.028), .026, 'gold')                # sash round the hips
        ring(b, 0, 0, .44, *hug(.26, .25, .50, .17, .44, pad=.026), .022, 'gold')
        b.E(.355, 0, .385, .045, .055, .06, 'gold')                                      # knot, proud of the robe's surface
        for sg in (-1, 1):
            b.L((.35, sg * .03, .36), (.335, sg * .065, .19), .032, .022, 'gold')           # tassels
            b.E(.43, sg * .125, .05, .075, .09, .055, 'leather', (0, .25, 0))                         # toe caps under the hem
    elif n == 1:
        rx, ry = hug(.315, .295, .45, .26, .40, pad=.02)
        ring(b, 0, 0, .40, rx, ry, .024, 'leather'); b.E(rx + .01, 0, .40, .03, .05, .04, 'gold')
    elif n == 2:
        b.E(0, 0, .46, .305, .285, .24, 'steel')
        b.E(0, 0, .60, .24, .23, .12, 'steel')
        b.E(0, 0, .27, .27, .25, .12, 'steel2')               # hip plate
        for sg in (-1, 1):
            b.L((0, sg * .118, .30), (.01, sg * .12, .12), .118, .108, 'steel2')
            b.E(.09, sg * .12, .30, .075, .095, .075, 'steel')                    # knee guard
            b.E(0, sg * .27, .66, .13, .12, .10, 'steel2')
            arm(b, sg, 'steel', r=.082, cuff='steel2')
        ring(b, 0, 0, .34, *hug(.305, .285, .46, .24, .34, pad=.024), .024, 'gold')
    else:
        b.E(0, 0, .42, .305, .285, .28, 'shirt')
        b.E(0, 0, .60, .24, .23, .12, 'shirt')
        for sg in (-1, 1):
            b.L((0, sg * .118, .30), (.01, sg * .12, .12), .114, .106, 'leather')
            arm(b, sg, 'shirt', r=.085, cuff='shirt')
        rx, ry = hug(.305, .285, .42, .28, .33, pad=.02)
        ring(b, 0, 0, .33, rx, ry, .024, 'leather2'); b.E(rx + .01, 0, .33, .03, .05, .04, 'gold')


# ── hair, beard ──────────────────────────────────────────────────────────

def hair(b, n):
    b.E(.0, 0, .915, .295, .285, .22, 'tint')                                       # cap, set back
    b.E(.17, 0, 1.045, .13, .22, .055, 'tint')                                      # fringe, well above the eyes
    for sg in (-1, 1):
        b.E(.08, sg * .25, .90, .07, .04, .10, 'tint2')                            # sideburns
    if n == 2:    # long
        b.E(-.27, 0, .70, .11, .26, .30, 'tint')
        for sg in (-1, 1):
            b.E(-.10, sg * .27, .78, .08, .05, .16, 'tint2')
    elif n == 3:  # spiky
        for (x, y, h) in ((.12, 0, .36), (.0, .14, .32), (.0, -.14, .32), (-.14, .08, .30), (-.14, -.09, .30), (-.02, 0, .40)):
            b.L((x, y, 1.05), (x - .04, y * 1.6, 1.05 + h), .095, .012, 'tint', seg=8)
    elif n == 4:  # bun and two braids
        b.E(-.14, 0, 1.20, .12, .12, .11, 'tint'); b.E(-.08, 0, 1.12, .17, .16, .03, 'tint2')
        for sg in (-1, 1):
            b.chain([(.0, sg * .265, .90, .07), (.0, sg * .30, .74, .06), (.01, sg * .31, .60, .055), (.02, sg * .31, .50, .05)], 'tint')
            b.E(.02, sg * .31, .46, .03, .03, .03, 'tint2')


def beard(b, n):
    if n == 1:
        b.E(.23, 0, .665, .13, .18, .10, 'tint'); b.E(.28, 0, .72, .07, .15, .04, 'tint2')
    elif n == 2:  # the wizard's cloud
        b.E(.21, 0, .60, .17, .165, .19, 'tint'); b.E(.16, 0, .45, .14, .14, .18, 'tint')
        b.E(.10, 0, .33, .09, .10, .12, 'tint2')
    else:         # moustache
        b.E(.31, 0, .705, .07, .17, .038, 'tint')
        for sg in (-1, 1):
            b.E(.29, sg * .15, .675, .04, .05, .05, 'tint2')


# ── headgear ─────────────────────────────────────────────────────────────

def gear_c(b, n):
    if n == 1:    # pointed hat, tip bending over
        b.E(.03, 0, 1.015, .45, .43, .05, 'tint3')
        b.chain([(.03, 0, 1.03, .27), (.01, 0, 1.22, .21), (-.05, 0, 1.38, .15), (-.15, 0, 1.50, .10),
                 (-.28, 0, 1.56, .065)], 'tint')       # must stay inside the canvas (top edge)
    elif n == 2:  # helmet: only the plume is the player's colour, the steel is fixed (gear_f)
        b.chain([(.17, 0, 1.19, .04), (.08, 0, 1.27, .055), (-.04, 0, 1.30, .06), (-.16, 0, 1.25, .055),
                 (-.26, 0, 1.13, .045), (-.30, 0, 1.02, .035)], 'tint')          # a crest from brow to nape
        b.chain([(.12, 0, 1.20, .036), (-.02, 0, 1.25, .045), (-.14, 0, 1.2, .04)], 'tint2')
    elif n == 3:  # crown: a band of beads and points, in the gear colour
        ring(b, .05, 0, 1.06, .20, .195, .028, 'tint', full=True)
        ring(b, .05, 0, 1.095, .20, .195, .028, 'tint', full=True)
        for k in range(7):
            a = k / 7 * 2 * math.pi + .2
            b.L((.05 + math.cos(a) * .20, math.sin(a) * .195, 1.07), (.05 + math.cos(a) * .215, math.sin(a) * .21, 1.22),
                .075, .035, 'tint2', seg=6)
    elif n == 4:  # hood: a shell round the back and sides of the head, rolled edge round the face, cowl on the shoulders
        b.E(-.10, 0, .90, .28, .30, .27, 'tint')
        b.E(-.03, 0, 1.05, .27, .26, .11, 'tint')
        for sg in (-1, 1):
            b.E(.02, sg * .265, .84, .15, .075, .23, 'tint')
        ring_yz(b, .10, 0, .84, .30, .29, .04, 'tint2')                              # rolled edge framing the face
        b.chain([(-.30, 0, 1.04, .15), (-.40, 0, 1.10, .10), (-.47, 0, 1.17, .06)], 'tint')   # peak hanging down the back
        ring(b, 0, 0, .625, .27, .28, .055, 'tint2', full=True)                    # cowl draped over the shoulders
    elif n == 5:  # cap
        b.E(.03, 0, 1.03, .29, .28, .12, 'tint'); b.E(.30, 0, .995, .14, .21, .03, 'tint2')
    # n == 6 (horned helmet) is all fixed colour: see gear_f


def _helm(b):
    b.E(.04, 0, 1.04, .305, .295, .13, 'steel')
    b.E(.04, 0, .975, .318, .308, .045, 'steel2')
    for sg in (-1, 1):
        b.E(-.02, sg * .27, .80, .07, .04, .085, 'steel2')               # cheek guards: behind and below the eyes
    b.E(.31, 0, .93, .028, .045, .115, 'steel2')                         # nose guard
    b.E(.27, 0, 1.0, .05, .20, .02, 'steel2')                            # brow band


def gear_f(b, n):
    if n == 2:
        _helm(b)
    elif n == 1:
        ring(b, .03, 0, 1.09, .262, .252, .02, 'gold')
        b.E(-.28, 0, 1.56, .05, .05, .05, 'gold')
    elif n == 3:
        for k in range(7):
            a = k / 7 * 2 * math.pi + .2
            b.E(.05 + math.cos(a) * .215, math.sin(a) * .21, 1.24, .03, .03, .03, 'gold')
    elif n == 5:
        b.chain([(-.05, .21, 1.10, .026), (-.12, .25, 1.19, .048), (-.19, .28, 1.29, .058), (-.25, .29, 1.38, .048),
                (-.29, .29, 1.46, .030)], 'feather')
        b.L((-.05, .21, 1.10), (-.30, .29, 1.47), .012, .008, 'steel2', seg=6)
        b.E(.0, .20, 1.09, .05, .03, .035, 'gold')
    elif n == 6:
        _helm(b)
        for sg in (-1, 1):
            b.chain([(.04, sg * .29, 1.0, .06), (.04, sg * .37, 1.06, .052), (.02, sg * .43, 1.16, .042),
                     (.0, sg * .44, 1.27, .026)], 'bone')


# ── items: held in the right fist (x, y) = RH, the shaft runs through it ─

BOOK_A = math.atan2(-4.0, 5.2)          # the book's front faces the camera


BOOKA = -0.30                              # turned: front cover AND the spine show
BOOK_Z = .50


def _bp(x, y, u, v):
    """Book-local (u out of the front cover, v across, -v = the spine) to world x, y. The book sits a little
    behind the fist, so the fist closes over its lower edge."""
    c, s_ = math.cos(BOOKA), math.sin(BOOKA)
    return x - .02 + u * c - v * s_, y + .075 + u * s_ + v * c


BOOK_K = 1.18                              # the whole book scaled about its centre


def _be(b, x, y, u, v, z, rx, ry, rz, m):
    k = BOOK_K
    px, py = _bp(x, y, u * k, v * k)
    b.E(px, py, BOOK_Z + (z - BOOK_Z) * k, rx * k, ry * k, rz * k, m, (0, 0, BOOKA))


def _book_f(b, x, y):
    """A closed hardcover: dark red leather, cream page block between the boards, spine with three gold bands,
    gold corner guards, a ribbon. The glowing seal on the front is item_c."""
    cz = BOOK_Z
    _be(b, x, y, 0, .01, cz, .044, .098, .136, 'page')                                # page block, shorter than the boards
    _be(b, x, y, -.06, 0, cz, .018, .118, .152, 'cover')                              # back board
    _be(b, x, y, .06, 0, cz, .018, .118, .152, 'cover')                               # front board
    _be(b, x, y, 0, -.115, cz, .078, .020, .152, 'cover2')                            # spine
    for sz in (-.105, 0, .105):
        _be(b, x, y, 0, -.137, cz + sz, .08, .012, .015, 'gold')                      # spine bands
    for sz in (-1, 1):
        for sv in (-1, 1):
            _be(b, x, y, .066, sv * .105, cz + sz * .135, .024, .030, .030, 'gold')   # corner guards
    _be(b, x, y, .02, .125, cz + .02, .06, .012, .12, 'leather2')                     # clasp strap round the page edge side
    _be(b, x, y, .02, .131, cz + .02, .016, .012, .03, 'gold')
    _be(b, x, y, .0, .05, cz - .155, .008, .022, .07, 'ribbon')                       # ribbon bookmark


def _book_c(b, x, y):
    cz = BOOK_Z
    _be(b, x, y, .082, .0, cz, .014, .052, .052, 'glowtint')                          # the glowing seal: a four-point star
    for dv, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        _be(b, x, y, .082, dv * .058, cz + dz * .058, .014, .026 if dv else .016, .016 if dv else .026, 'glowtint')


def _sw(b, x, y, u, v, z, rx, ry, rz, m):
    """Sword part in a frame turned so the flat of the blade faces the camera, origin = the fist."""
    c, s_ = math.cos(BOOK_A), math.sin(BOOK_A)
    b.E(x + u * c - v * s_, y + u * s_ + v * c, z, rx, ry, rz, m, (0, 0, BOOK_A))


def item_f(b, n):
    x, y, z = RH
    if n == 1:    # staff: iron shoe, gold bands, a claw round the gem
        b.L((x, y, .0), (x, y, 1.12), .042, .040, 'wood')
        b.E(x, y, .025, .05, .05, .03, 'iron')
        for zz in (.55, .90):
            b.E(x, y, zz, .054, .054, .017, 'gold')
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4
            b.L((x + math.cos(a) * .035, y + math.sin(a) * .035, 1.10), (x + math.cos(a) * .095, y + math.sin(a) * .095, 1.25),
                .024, .012, 'gold', seg=6)
        b.E(x, y, 1.115, .06, .06, .02, 'gold')
    elif n == 2:  # sword: pommel, wrapped grip, crossguard with knobs, fuller, taper
        b.E(x, y, .295, .05, .05, .05, 'gold')
        b.L((x, y, .33), (x, y, .47), .03, .03, 'leather')
        for zz in (.35, .39, .43):
            b.E(x, y, zz, .036, .036, .011, 'leather2')
        for sg in (-1, 1):
            _sw(b, x, y, 0, sg * .19, .50, .045, .045, .045, 'gold')
        _sw(b, x, y, 0, 0, .50, .038, .19, .032, 'gold')
        _sw(b, x, y, 0, 0, .80, .03, .125, .29, 'steel')
        _sw(b, x, y, 0, 0, 1.10, .028, .095, .05, 'steel'); _sw(b, x, y, 0, 0, 1.16, .024, .055, .045, 'steel')
        _sw(b, x, y, 0, 0, 1.21, .02, .024, .03, 'steel')
        _sw(b, x, y, .026, 0, .78, .010, .04, .24, 'bone')
    elif n == 3:  # axe: leather grip, socket, big bearded head, spike and peen
        b.L((x, y, .0), (x, y, .98), .04, .036, 'wood')
        b.E(x, y, .38, .05, .05, .09, 'leather2')
        b.E(x, y, .02, .045, .045, .03, 'iron')
        b.E(x, y, .86, .056, .056, .075, 'iron')
        b.E(x, y - .16, .86, .036, .17, .17, 'steel2')
        b.E(x, y - .31, .86, .028, .05, .21, 'steel')
        b.E(x, y - .22, .68, .03, .09, .07, 'steel2')
        b.E(x, y - .10, 1.0, .03, .05, .07, 'steel2')
        b.E(x, y + .10, .86, .04, .065, .075, 'steel2')
    elif n == 4:  # book: turned so its front cover faces the camera; page block, gold corners, clasp, ribbon
        _book_f(b, x, y)
    elif n == 5:  # torch: wrapped head, iron band, a living flame
        b.L((x, y, .16), (x, y, .78), .04, .036, 'wood')
        b.E(x, y, .80, .078, .078, .065, 'leather2')
        b.E(x, y, .74, .054, .054, .012, 'iron')
        b.E(x, y, .94, .105, .105, .15, 'glowflame2')                                    # bright body of the flame
        for sg in (-1, 1):
            b.E(x, y + sg * .085, .93, .05, .05, .12, 'glowflame')                     # cooler orange flanks
        b.E(x, y, 1.06, .07, .07, .06, 'glowflame')
        b.spike(x + .03, y, 1.03, .20, .05, .2, 0, 'glowflame'); b.spike(x - .03, y + .02, 1.01, .16, .045, -.25, 0, 'glowflame')
        b.E(x + .11, y - .05, 1.13, .018, .018, .018, 'glowflame2'); b.E(x - .09, y + .02, 1.22, .016, .016, .016, 'glowflame2')
    elif n == 6:  # lantern on a shepherd's hook: pole through the fist, the lantern swings from the hook
        b.L((x, y, .0), (x, y, .98), .036, .034, 'wood')
        b.E(x, y, .025, .044, .044, .028, 'iron')
        b.chain([(x, y, .98, .035), (x, y - .035, 1.045, .032), (x, y - .10, 1.06, .03), (x, y - .15, 1.015, .028)], 'wood')
        lx, ly = x, y - .15
        for zz in (.99, .955, .92):
            b.E(lx, ly, zz, .015, .015, .018, 'iron')
        b.E(lx, ly, .895, .085, .085, .03, 'iron'); b.E(lx, ly, .87, .07, .07, .02, 'iron')
        b.E(lx, ly, .63, .09, .09, .022, 'iron')
        for k in range(4):
            a = k * math.pi / 2 + .5
            b.L((lx + math.cos(a) * .083, ly + math.sin(a) * .083, .64), (lx + math.cos(a) * .083, ly + math.sin(a) * .083, .88),
                .02, .02, 'iron', seg=6)
        ring(b, lx, ly, .76, .088, .088, .012, 'iron', n=24, full=True)
        b.E(lx, ly, .665, .034, .034, .04, 'page')                                     # the candle
    elif n == 7:  # wand: gold cap and bands
        b.L((x, y, .33), (x + .11, y - .05, .78), .032, .024, 'wood')
        b.E(x, y, .335, .045, .045, .03, 'gold')
        for t in (.30, .55, .78):
            b.E(x + .11 * t, y - .05 * t, .33 + .45 * t, .04, .04, .014, 'gold')
    elif n == 8:  # shield: steel rim, gold boss and cross (the face is item_c)
        ring_yz(b, .175, LH[1] + .055, .40, .215, .245, .026, 'steel2')
        b.E(.215, LH[1] + .055, .40, .06, .06, .06, 'gold')
        b.E(.12, LH[1] + .02, .43, .045, .06, .03, 'leather'); b.E(.13, LH[1] + .035, .34, .04, .055, .03, 'leather')   # straps to the forearm
        b.E(.205, LH[1] + .055, .40, .012, .03, .19, 'gold'); b.E(.205, LH[1] + .055, .40, .012, .17, .03, 'gold')


def item_c(b, n):
    x, y, z = RH
    if n == 1:    # the gem
        b.E(x, y, 1.20, .098, .098, .098, 'glowtint')
    elif n == 4:  # covers + spine, tinted
        _book_c(b, x, y)
    elif n == 6:  # the glass
        lx, ly = x, y - .15
        b.E(lx, ly, .735, .036, .036, .05, 'glowlamp')                                 # the flame itself, small and warm
        b.spike(lx, ly, .74, .11, .03, 0, 0, 'glowlamp')
        b.E(lx, ly, .70, .024, .024, .024, 'glowlamp')
    elif n == 7:  # a five-point star facing the camera
        cx, cy, cz = x + .13, y - .055, .90
        b.E(cx, cy, cz, .058, .058, .058, 'glowtint')
        for k in range(5):
            a = math.radians(90 + 72 * k)
            b.L((cx, cy, cz), (cx, cy + math.cos(a) * .15, cz + math.sin(a) * .15), .045, .014, 'glowtint', seg=6)
    elif n == 8:
        b.E(.16, LH[1] + .055, .40, .04, .205, .235, 'tint')
        b.E(.195, LH[1] + .055, .40, .014, .15, .18, 'tint2')


# ── the layer list ───────────────────────────────────────────────────────

def layers():
    out = {}
    # Body scenes: skin, clothes and fixed parts of one outfit are built in ONE scene and each group is rendered
    # with the other groups as real holdout geometry. So what a trouser leg, sleeve or tunic hides really is
    # hidden, nothing leaks, and the group layers never overlap (draw order no longer matters).
    for n in range(4):
        out[f'skin_{n}'] = ('scene', n, 'skin')
        out[f'body_{n}_c'] = ('scene', n, 'c')
        out[f'body_{n}_f'] = ('scene', n, 'f')
    out['face'] = face
    for n in range(1, 5):
        out[f'hair_{n}'] = lambda b, n=n: hair(b, n)
    for n in (1, 2, 3):
        out[f'beard_{n}'] = lambda b, n=n: beard(b, n)
    for n in range(1, 7):
        if n != 6:
            out[f'gear_{n}_c'] = lambda b, n=n: gear_c(b, n)
        if n != 4:
            out[f'gear_{n}_f'] = lambda b, n=n: gear_f(b, n)
    for n in range(1, 9):
        out[f'item_{n}_f'] = lambda b, n=n: item_f(b, n)
    for n in (1, 4, 6, 7, 8):
        out[f'item_{n}_c'] = lambda b, n=n: item_c(b, n)
    return out


W, H = 320, 440
CTR = (0.0, 0.0, 0.74)
ORTHO = 1.9


def figure_hull(b):
    """The bare figure plus the widest clothes (tunic, armour): what long hair and a hood must not poke through."""
    skin(b)
    body_c(b, 1)
    body_f(b, 2)


def occluder_for(name):
    if name.startswith('hair_') or name == 'gear_4_c':
        return figure_hull
    if name.startswith(('beard_', 'gear_', 'item_')):
        return skin
    return None


def _boots(b, n):
    if n > 0:
        for sg in (-1, 1):
            boot(b, sg, ('leather', 'steel2', 'leather2')[n - 1])


def scene_groups(n):
    def fixed(b):
        body_f(b, n)
        _boots(b, n)
    return {'skin': skin, 'c': lambda b: body_c(b, n), 'f': fixed}


def _fire_only_emits(b):
    """Flames and lamp light: black base colour, so only the emission counts. A lit coloured base plus emission goes
    through AgX as flat peach."""
    for k in ('glowflame', 'glowflame2', 'glowlamp'):
        m = b.M.get(k)
        if m is not None:
            m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)


def render_layer(name, fn, out, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    if True:
        b = cm.B(PAL)
        _fire_only_emits(b)
        fn(b)
        if not b.objs:
            return
        tw.voxelise(b.objs)
        occ = occluder_for(name)
    if occ is not None:
        hb = cm.B(PAL)
        occ(hb)
        hob = tw.voxelise(hb.objs)
        hob.is_holdout = True
    K.lighting(sky=0.85, sun=5.5)
    K.rim_light(Vector((-0.6, 0.5, 0.7)))
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    co = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(co)
    ctr = Vector(CTR)
    co.location = ctr + Vector((5.2, -4.0, 2.8))
    co.rotation_euler = (ctr - co.location).to_track_quat('-Z', 'Y').to_euler()
    cam.ortho_scale = ORTHO
    sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.exposure = 0.3
    K.render(os.path.join(out, name + '.png'))


def _stage(sc, samples):
    K.lighting(sky=0.85, sun=5.5)
    K.rim_light(Vector((-0.6, 0.5, 0.7)))
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    co = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(co)
    ctr = Vector(CTR)
    co.location = ctr + Vector((5.2, -4.0, 2.8))
    co.rotation_euler = (ctr - co.location).to_track_quat('-Z', 'Y').to_euler()
    cam.ortho_scale = ORTHO
    sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.exposure = 0.3


def render_scene(n, out, samples, want):
    """ONE lit render of a whole outfit (skin + clothes + fixed parts, real occlusion), plus a flat ID render with
    hard edges; the beauty image is then cut by the ID image into layers that never overlap and add up exactly
    to the real picture: skin_<n>, body_<n>_c, body_<n>_f."""
    import numpy as np
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tw.SMOOTH_MATS = True
    tw.DEPTH = 8
    objs = {}
    for g, gf in scene_groups(n).items():
        gb = cm.B(PAL)
        gf(gb)
        if gb.objs:
            ob = tw.voxelise(gb.objs)
            if g != 'skin':
                # clothes stand a hair off the skin: surfaces of two parts must never coincide (z-fight = black specks)
                ob.scale = (1.04, 1.04, 1.0)
                if g == 'c':
                    ob.visible_shadow = False       # cloth does not cast blotchy shadows onto boots and belts
            objs[g] = ob
    sc = bpy.context.scene
    _stage(sc, samples)
    tmp = os.path.abspath(os.path.join(out, f'_scene_{n}'))
    K.render(tmp + '_beauty.png')
    # ID pass: pure R / G / B emission, hard edges
    cols = {'skin': (1, 0, 0, 1), 'c': (0, 1, 0, 1), 'f': (0, 0, 1, 1)}
    for g, ob in objs.items():
        m = bpy.data.materials.new('id_' + g)
        m.use_nodes = True
        nt = m.node_tree
        for nd in list(nt.nodes):
            nt.nodes.remove(nd)
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = cols[g]
        em.inputs['Strength'].default_value = 1.0
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(em.outputs[0], o.inputs['Surface'])
        ob.data.materials.clear()
        ob.data.materials.append(m)
        for p in ob.data.polygons:
            p.material_index = 0
    sc.render.filter_size = 0.0
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.0
    sc.view_settings.look = 'None'
    K.render(tmp + '_id.png')

    def load(path):
        im = bpy.data.images.load(path)
        im.colorspace_settings.name = 'Non-Color'
        im.alpha_mode = 'CHANNEL_PACKED'
        a = np.empty(W * H * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        return a.reshape(H, W, 4)
    beauty, ids = load(tmp + '_beauty.png'), load(tmp + '_id.png')
    owner = np.full((H, W), -1)
    solid = ids[..., 3] > 0.5
    owner[solid] = np.argmax(ids[..., :3], axis=2)[solid]
    names = {0: f'skin_{n}', 1: f'body_{n}_c', 2: f'body_{n}_f'}
    for gi, name in names.items():
        if name not in want:
            continue
        lay = np.zeros_like(beauty)
        sel = (owner == gi) & (beauty[..., 3] > 0)
        lay[sel] = beauty[sel]
        im = bpy.data.images.new(name, W, H, alpha=True)
        im.colorspace_settings.name = 'Non-Color'
        im.alpha_mode = 'CHANNEL_PACKED'
        im.pixels.foreach_set(lay.reshape(-1))
        im.file_format = 'PNG'
        dst = os.path.abspath(os.path.join(out, name + '.png'))
        im.save(filepath=dst)
        print('wrote', name, os.path.exists(dst))
    for suffix in () if os.environ.get('HERO_KEEP') else ('_beauty.png', '_id.png'):
        try:
            os.remove(tmp + suffix)
        except OSError:
            pass


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--out', required=True)
    ap.add_argument('--samples', type=int, default=48)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    allL = layers()
    names = [n for n in a.only.split(',') if n] or list(allL)
    done = set()
    for n in names:
        if isinstance(allL[n], tuple):
            sn = allL[n][1]
            if sn not in done:
                done.add(sn)
                render_scene(sn, a.out, a.samples, set(names))
        else:
            render_layer(n, allL[n], a.out, a.samples)


if __name__ == '__main__':
    main()
