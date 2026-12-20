"""Ten tutorial-narrator concepts in the game's voxel style (cute_monsters pipeline).

    "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --python tool/blender/narrators.py -- --out docs/renders/narrators [--only wick,owl] [--samples 32] [--size 480]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cute_monsters as cm  # noqa: E402

FLAME = ('#ffe9a0', '#ffb030', 2.4)
FLAME2 = ('#fff6cc', '#ffd860', 2.4)


def face(b, h, r, er=.10, az=34, el=6):
    b.eyes(h, r, er, az, el)


def wick(b):
    """Candle wisp: wax body, a living flame on top, a tiny scarf of wax drips."""
    b.E(0, 0, .46, .34, .34, .46, 'wax')
    b.E(.02, 0, .12, .38, .38, .10, 'waxd')
    for k in range(6):
        a = k / 6 * 2 * math.pi
        b.E(math.cos(a) * .33, math.sin(a) * .33, .72, .08, .08, .15 + .05 * (k % 2), 'wax')   # drips
    b.E(0, 0, .96, .26, .26, .08, 'wax')
    b.L((0, 0, .98), (0, 0, 1.12), .035, .03, 'wick')
    b.E(0, 0, 1.30, .17, .17, .26, 'flame'); b.E(0, 0, 1.26, .10, .10, .17, 'flame2')
    b.spike(0, 0, 1.46, .22, .06, 0, 0, 'flame')
    face(b, (0, 0, .50), (.34, .34, .46), .09, 36, 4)
    b.E(.34, 0, .40, .03, .06, .02, 'dark')
    for sg in (-1, 1):
        b.E(.27, sg * .22, .38, .06, .05, .04, 'cheek')
        b.L((0, sg * .32, .50), (.14, sg * .46, .34), .05, .045, 'wax')


def owl(b):
    """Scholar owl: round body, spectacles, a small scroll under the wing."""
    b.E(0, 0, .46, .38, .34, .44, 'body'); b.E(.20, 0, .42, .24, .24, .32, 'belly')
    h, r = (.04, 0, .98), (.36, .38, .32)
    b.E(*h, *r, 'body')
    b.E(.22, 0, .96, .20, .26, .20, 'belly')
    b.E(.34, 0, .88, .06, .05, .07, 'beak', (0, .3, 0))
    for sg in (-1, 1):
        b.E(.30, sg * .15, 1.0, .11, .11, .11, 'glass'); b.E(.33, sg * .15, 1.0, .07, .07, .07, 'dark')
        b.E(.37, sg * .13, 1.03, .025, .025, .025, 'white')
        b.L((.20, sg * .20, 1.16), (.02, sg * .30, 1.34), .05, .02, 'body')           # ear tuft
        b.E(-.04, sg * .38, .46, .12, .07, .30, 'wing', (.3 * sg, 0, 0))
        b.E(.08, sg * .12, .05, .10, .07, .04, 'beak')
    b.L((.30, .10, 1.0), (.30, -.10, 1.0), .015, .015, 'beak')
    b.L((.28, .34, .40), (.28, .34, .72), .06, .06, 'scroll'); b.E(.28, .34, .73, .075, .075, .02, 'scrollx')
    b.E(.28, .34, .39, .075, .075, .02, 'scrollx')


def wizard(b):
    """Tiny old wizard: a tall hat that bends over, a cloud of white beard, a lit staff."""
    b.E(0, 0, .38, .36, .34, .44, 'robe'); b.E(.0, 0, .08, .42, .40, .08, 'robe2')
    h, r = (.06, 0, .88), (.28, .27, .26)
    b.E(*h, *r, 'skin')
    b.E(.22, 0, .86, .06, .06, .06, 'skin2')
    b.E(.20, 0, .66, .26, .30, .32, 'beard'); b.E(.14, 0, .50, .20, .24, .30, 'beard')
    for sg in (-1, 1):
        b.E(.22, sg * .12, .98, .08, .10, .06, 'beard')                                # brows
        b.eyes(h, r, .075, 36, 12)
    b.E(.0, 0, 1.06, .46, .44, .06, 'hat2')
    b.chain([(0, 0, 1.08, .26), (-.02, 0, 1.32, .20), (-.08, 0, 1.54, .14), (-.20, 0, 1.70, .09), (-.36, 0, 1.76, .06)], 'hat')
    b.E(-.40, 0, 1.74, .05, .05, .05, 'flame')
    b.L((.46, -.20, .06), (.46, -.20, 1.14), .035, .035, 'wood')
    b.E(.46, -.20, 1.22, .10, .10, .10, 'gem')
    # arms: right holds the staff, left is raised and points the way
    b.E(.04, -.30, .62, .12, .12, .12, 'robe')                                         # shoulders
    b.E(.04, .30, .62, .12, .12, .12, 'robe')
    b.L((.04, -.30, .62), (.38, -.26, .50), .10, .085, 'robe')
    b.E(.44, -.22, .50, .095, .095, .095, 'skin')                                      # fist round the staff
    b.L((.04, .30, .62), (.30, .46, .84), .10, .085, 'robe')
    b.E(.30, .46, .84, .10, .10, .10, 'robe2')                                         # cuff
    b.E(.34, .49, .92, .095, .085, .09, 'skin')                                        # open hand
    b.L((.34, .50, .96), (.46, .54, 1.08), .035, .03, 'skin')                          # pointing finger
    for dz, dy in ((0, 0), (.04, .04)):
        b.E(.40, .46 + dy, .90 + dz * .5, .04, .04, .05, 'skin')                      # curled fingers


def lantern(b):
    """A floating lantern with a face: iron cage, the flame is the speaker."""
    b.E(0, 0, .10, .28, .28, .06, 'iron'); b.E(0, 0, 1.0, .30, .30, .06, 'iron')
    b.E(0, 0, .56, .30, .30, .40, 'glass2')
    for k in range(6):
        a = k / 6 * 2 * math.pi
        b.L((math.cos(a) * .30, math.sin(a) * .30, .12), (math.cos(a) * .30, math.sin(a) * .30, 1.0), .028, .028, 'iron')
    b.E(0, 0, .52, .20, .20, .26, 'flame'); b.E(0, 0, .50, .12, .12, .17, 'flame2')
    b.spike(0, 0, .70, .18, .05, 0, 0, 'flame')
    b.chain([(0, 0, 1.04, .05), (0, 0, 1.26, .045), (.08, 0, 1.40, .04)], 'iron')
    b.E(.10, 0, 1.46, .09, .09, .03, 'iron')
    b.eyes((0, 0, .54), (.30, .30, .40), .075, 40, 8, 'dark')
    b.E(.30, 0, .44, .03, .07, .02, 'dark')


def book(b):
    """A living book that floats open, pages flapping like wings, ribbon bookmark tail."""
    b.E(0, 0, .56, .30, .46, .38, 'cover')
    b.E(.28, 0, .56, .04, .40, .34, 'page')
    for sg in (-1, 1):
        b.E(-.02, sg * .50, .74, .26, .30, .05, 'page', (.5 * sg, -.2, 0))
        b.E(-.02, sg * .72, .90, .20, .22, .04, 'page2', (.9 * sg, -.2, 0))
    b.E(.0, 0, .20, .30, .40, .06, 'cover2')
    b.eyes((.28, 0, .60), (.04, .40, .34), .10, 0, 8, 'dark')
    for sg in (-1, 1):
        b.E(.34, sg * .14, .60, .07, .08, .07, 'white'); b.E(.38, sg * .14, .60, .045, .05, .05, 'dark')
    b.E(.35, 0, .44, .03, .08, .02, 'dark')
    b.chain([(-.14, 0, .30, .05), (-.20, .10, .16, .045), (-.14, .20, .06, .04)], 'ribbon')
    b.E(.30, 0, .84, .04, .12, .06, 'ribbon')


def fox(b):
    """Scout fox with a bright scarf and a rolled map."""
    b.E(-.02, 0, .38, .36, .26, .26, 'body'); b.E(.12, 0, .34, .24, .20, .18, 'belly')
    b.legs4(.22, -.22, .15, .26, .08, 'body', 'paw')
    h, r = (.38, 0, .74), (.34, .32, .30)
    b.E(*h, *r, 'body'); b.E(.66, 0, .66, .15, .13, .10, 'belly'); b.nose((.66, 0, .66), (.15, .13, .10), .04, 8)
    b.eyes(h, r, .095, 36, 10)
    for sg in (-1, 1):
        b.L((.32, sg * .18, .94), (.24, sg * .28, 1.22), .11, .04, 'body')
        b.E(.34, sg * .18, 1.0, .05, .05, .08, 'belly')
    b.chain([(.22, 0, .56, .14), (.24, .12, .52, .13), (.20, .24, .46, .11)], 'scarf')
    b.E(.28, 0, .54, .17, .22, .09, 'scarf')
    b.chain([(-.32, 0, .30, .10), (-.58, 0, .34, .14), (-.78, 0, .50, .12)], 'body'); b.E(-.80, 0, .52, .10, .10, .10, 'belly')
    b.L((.30, -.22, .46), (.52, -.34, .46), .06, .06, 'scroll'); b.E(.52, -.34, .46, .02, .075, .075, 'scrollx')


def shroom(b):
    """Mushroom elder: a spotted cap hat, a gentle face on the stem, a walking root."""
    b.E(0, 0, .34, .26, .26, .38, 'stem'); b.E(0, 0, .06, .34, .34, .06, 'stem2')
    b.E(0, 0, .86, .56, .56, .26, 'cap')
    b.E(0, 0, .74, .54, .54, .08, 'gills')
    for (x, y, z, r) in ((.20, .20, 1.04, .09), (-.22, .10, 1.02, .08), (.06, -.26, 1.0, .09), (.30, -.10, .98, .06),
                         (-.10, .30, .94, .06), (-.04, .0, 1.12, .08)):
        b.E(x, y, z, r, r, r * .5, 'spot')
    b.eyes((0, 0, .50), (.26, .26, .30), .075, 38, 8)
    b.E(.26, 0, .40, .03, .06, .02, 'dark')
    for sg in (-1, 1):
        b.L((.0, sg * .24, .36), (.14, sg * .44, .22), .045, .04, 'stem')
        b.E(.20, sg * .50, .50, .06, .08, .06, 'white')
        b.E(.18, sg * .20, .56, .06, .03, .04, 'brow')
    b.E(.34, .30, .02, .10, .08, .05, 'stem2')


def moth(b):
    """Glow moth: velvet body, huge soft wings that carry the light, feathered antennae."""
    b.E(0, 0, .52, .20, .20, .36, 'body'); b.E(.10, 0, .74, .20, .20, .18, 'fur')
    h, r = (.12, 0, .96), (.22, .22, .20)
    b.E(*h, *r, 'fur')
    b.eyes(h, r, .095, 38, 4)
    for sg in (-1, 1):
        b.E(-.10, sg * .46, .78, .12, .44, .34, 'wing', (-.5 * sg, .1, 0))
        b.E(-.10, sg * .40, .42, .10, .32, .24, 'wing2', (.5 * sg, .1, 0))
        b.E(-.04, sg * .56, .80, .05, .13, .13, 'glow', (-.5 * sg, .1, 0))
        b.E(-.06, sg * .46, .46, .05, .09, .09, 'glow')
        b.chain([(.20, sg * .10, 1.12, .03), (.26, sg * .22, 1.32, .028), (.22, sg * .34, 1.48, .025)], 'fur')
        b.E(.22, sg * .35, 1.50, .05, .05, .05, 'glow')
    b.E(0, 0, .22, .10, .10, .12, 'body')
    b.E(.02, 0, .62, .12, .12, .12, 'glow')


def squire(b):
    """Herald squirrel with a little horn: puffed cheeks, tail like a question mark."""
    b.E(0, 0, .40, .32, .28, .38, 'body'); b.E(.14, 0, .34, .22, .22, .30, 'belly')
    h, r = (.14, 0, .90), (.38, .36, .32)
    b.E(*h, *r, 'body'); b.E(.44, 0, .80, .14, .14, .11, 'belly'); b.nose((.44, 0, .80), (.14, .14, .11), .04, 8)
    b.eyes(h, r, .10, 36, 10); b.tooth(.46, .70, .04)
    for sg in (-1, 1):
        b.L((.10, sg * .22, 1.14), (.02, sg * .28, 1.40), .08, .03, 'body')
        b.E(.34, sg * .24, .78, .10, .10, .09, 'belly')
        b.L2((.04, .30, .54), (.22, .34, .58), .06, .05, 'body')
    b.chain([(-.28, 0, .30, .12), (-.46, 0, .52, .17), (-.46, 0, .84, .20), (-.30, 0, 1.08, .19), (-.12, 0, 1.12, .14)], 'tail')
    b.L((.38, -.28, .60), (.50, -.28, .84), .045, .10, 'horn'); b.E(.54, -.28, .88, .10, .10, .10, 'horn')
    b.E2(.12, .15, .05, .16, .09, .06, 'body')


def gnome(b):
    """Cellar gnome with a red cap, big nose and a candle in a tin holder."""
    b.E(0, 0, .30, .30, .28, .34, 'coat'); b.E(0, 0, .06, .34, .32, .06, 'boot')
    for sg in (-1, 1):
        b.E(.08, sg * .12, .08, .16, .11, .08, 'boot')
    h, r = (.04, 0, .74), (.26, .25, .24)
    b.E(*h, *r, 'skin'); b.E(.28, 0, .70, .10, .09, .09, 'skin2')
    b.E(.12, 0, .52, .20, .24, .24, 'beard')
    b.eyes(h, r, .07, 38, 10)
    b.chain([(-.02, 0, .90, .26), (-.06, 0, 1.10, .20), (-.14, 0, 1.28, .14), (-.28, 0, 1.38, .09)], 'hat')
    b.E(.0, 0, .92, .32, .31, .05, 'hatrim')
    b.L2((.04, .26, .42), (.28, .32, .46), .06, .05, 'coat')
    b.E(.32, .34, .46, .07, .07, .07, 'skin')
    b.E(.32, .34, .36, .10, .10, .02, 'tin'); b.L((.32, .34, .38), (.32, .34, .56), .035, .035, 'wax')
    b.E(.32, .34, .66, .06, .06, .10, 'flame'); b.E(.32, .34, .64, .035, .035, .06, 'flame2')


def jelly(b):
    """Dream jelly: a glass bell that glows from within, tendrils that spell a ribbon."""
    b.E(0, 0, .84, .46, .46, .34, 'bell')
    b.E(0, 0, .82, .30, .30, .22, 'glow')
    for k in range(9):
        a = k / 9 * 2 * math.pi
        b.E(math.cos(a) * .44, math.sin(a) * .44, .56, .08, .08, .06, 'rim')
    b.eyes((.0, 0, .76), (.46, .46, .34), .085, 40, 4)
    b.E(.44, 0, .62, .03, .07, .02, 'dark')
    for k in range(5):
        a = k / 5 * 2 * math.pi + .3
        x, y = math.cos(a) * .22, math.sin(a) * .22
        b.chain([(x, y, .56, .05), (x * 1.3, y * 1.3, .36, .045), (x * 1.0, y * 1.0, .18, .04), (x * 1.5, y * 1.5, .06, .035)], 'tent')
    b.E(.20, .22, 1.34, .05, .05, .05, 'glow'); b.E(-.18, -.20, 1.44, .035, .035, .035, 'glow')


GLO = ('#fff29a', '#ffe030', 1.5)
cm.SPECIES.clear()
cm.SPECIES.update({
    'n01_wick': (wick, dict(wax='#fff1cf', waxd='#e8c98a', wick='#3a2a1a', cheek='#ffb8a0', flame=FLAME, flame2=FLAME2)),
    'n02_owl': (owl, dict(body='#9a7a5a', belly='#f1dfbf', wing='#7a5c40', beak='#e8a030', glass='#f4e6a0',
                          scroll='#f1dfbf', scrollx='#c7a46c')),
    'n03_wizard': (wizard, dict(robe='#4a5cb0', robe2='#33417f', skin='#f0c8a0', skin2='#e0a888', beard='#f4f1ea',
                                hat='#3c4a98', hat2='#2c3878', wood='#7a5230', gem='#79e0ff',
                                flame=('#bff0ff', '#4fd0ff', 2.0))),
    'n04_lantern': (lantern, dict(iron='#3a3a46', glass2='#ffe9b0', flame=FLAME, flame2=FLAME2)),
    'n05_book': (book, dict(cover='#8a3c3c', cover2='#6a2a2a', page='#fff6dc', page2='#efe0b8', ribbon='#e0b040')),
    'n06_fox': (fox, dict(body='#d9743a', belly='#fff0d6', paw='#6a3a24', scarf='#3c8ad0', scroll='#f1dfbf',
                          scrollx='#c7a46c')),
    'n07_shroom': (shroom, dict(stem='#f1e4c8', stem2='#d9c79e', cap='#c8503c', gills='#e6c9a0', spot='#fff6e0',
                                brow='#a89070')),
    'n08_moth': (moth, dict(body='#7a5a8a', fur='#e8dff0', wing='#b89ad8', wing2='#9a7cc0',
                            glow=('#fff7c0', '#ffe070', 2.0))),
    'n09_squire': (squire, dict(body='#b87840', belly='#f6e4c0', tail='#c88a4c', horn='#e0b040')),
    'n10_gnome': (gnome, dict(coat='#4f8a4a', boot='#5a3a24', skin='#f0c8a0', skin2='#e0a888', beard='#f4f1ea',
                              hat='#c8403a', hatrim='#a8302c', tin='#8a8a96', wax='#fff1cf', flame=FLAME,
                              flame2=FLAME2)),
})

if __name__ == '__main__':
    cm.main()
