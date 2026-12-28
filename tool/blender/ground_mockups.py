"""Ten ground-texture looks with a REALISTIC water-to-land transition (user 2026-12-25),
rendered with the map's own voxel pipeline (block size, sun, camera, glossy water as in
water_mockups.py). One still per look: a lake patch, land texture -> shore band -> shallows
(the bottom shows through) -> deep water.

    blender -b -P tool/blender/ground_mockups.py -- <out_dir> [<n> ...]

Writes <out_dir>/g<NN>.png.
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pro_kit as K  # noqa: E402
import render_building as rb  # noqa: E402
import terrain_voxel as TV  # noqa: E402
import water_mockups as W  # noqa: E402

GU, HALF = TV.GU, W.HALF
hsh, mix, depth_at = W.hsh, W.mix, W.depth_at
WATER_TOP = 3                      # water surface (blocks)
LAND = 4                           # normal land height


def noise(x, y, s, seed=0):
    return 0.5 + 0.25 * math.sin(x / s + seed) * math.cos(y / (s * 1.3) - seed) + \
        0.25 * math.sin((x + y) / (s * 0.7) + 2 * seed)


def clear(d, tint, deep, k=62.0):
    """Water colour over a bottom: depth tints, sky mirrored far away."""
    return mix(tint, deep, d / k)


def over_bottom(bot, d, tint, deep, x, y, solid=0.2):
    a = min(1.0, solid + d / 60.0)
    c = mix(bot, mix(tint, deep, d / 80.0), a)
    return mix(c, '#cfe8f2', 0.05 + 0.12 * W.far(x, y))


def foam(x, y, d, w=2.0, p=0.0):
    lap = 1.6 + 1.2 * math.sin(0.09 * (x + y) + p) + 0.8 * math.sin(0.23 * (x - y))
    return abs(d - lap) < w * 0.5 and hsh(x // 2, y // 2, 8) < 0.85


# Each look: land(x, y, e) -> (hex, top)  [e = metres inland, >0]
#            water(x, y, d) -> (hex, h)   [d = depth, >0]
def L1():   # Sandstrand: gras -> trockener Sand -> nasser Sand -> tuerkises Flachwasser
    def land(x, y, e):
        if e > 24:
            g = hsh(x // 3, y // 3, 1)
            return (mix('#548e26', '#6fa02c', g) if hsh(x, y, 2) > 0.1 else '#3d7a2a'), LAND
        if e > 18:                                           # grass thins into sand with tufts
            return ('#6a9a2c' if hsh(x, y, 3) < (e - 18) / 6.0 else '#e2cf9c'), LAND
        if e > 4:
            return mix('#e6d3a4', '#d6c08c', hsh(x // 2, y // 2, 4)), LAND
        return mix('#a89468', '#bfa97a', hsh(x, y, 5)), LAND - 1     # wet sand, a step lower

    def water(x, y, d):
        if foam(x, y, d, 2.2):
            return '#f4fcfd', 2
        return over_bottom('#d8c594', d, '#5cd0cc', '#1a6f94', x, y, 0.1 + 0.0 * d), 1
    return land, water


def L2():   # Schaumsaum: duenne Schaumlinien laufen den dunklen nassen Sand hinauf
    def land(x, y, e):
        if e > 14:
            return mix('#5b9429', '#7aa633', hsh(x // 3, y // 3, 1)), LAND
        if e > 6:
            return mix('#dccb9a', '#cdb98a', hsh(x // 2, y // 2, 2)), LAND
        return mix('#8d7a52', '#a38f64', hsh(x, y, 3)), LAND - 1

    def water(x, y, d):
        for k, off in enumerate((0.0, 6.0, 13.0)):
            if abs(d - (2.5 + off + 1.5 * math.sin(0.1 * (x + y) + k))) < 0.9 and hsh(x // 3, y // 3, k) < 0.8:
                return '#f6fdfe', 2
        return over_bottom('#c9b886', d, '#47aebf', '#17608a', x, y, 0.25), 1
    return land, water


def L3():   # Kiesufer: runde Steine, klares Wasser ueber Kieseln
    def land(x, y, e):
        n = hsh(x // 2, y // 2, 4)
        if e > 20:
            return mix('#4f8a2a', '#6a9a30', hsh(x // 3, y // 3, 1)), LAND
        pb = ['#8a8d90', '#a39a8c', '#6f7377', '#b3a58e', '#c6c0b4']
        h = LAND + (1 if n > 0.8 and e > 6 else 0)
        return pb[int(n * 5) % 5], h

    def water(x, y, d):
        pb = ['#8a8d90', '#a39a8c', '#6f7377', '#b3a58e']
        bot = pb[int(hsh(x // 2, y // 2, 4) * 4) % 4]
        if d < 2.5 and foam(x, y, d, 1.2):
            return '#eef9fb', 1
        return over_bottom(bot, d, '#4aa8ac', '#17607c', x, y, 0.12), 1
    return land, water


def L4():   # Schilfufer: Matsch, Schilfgras im Flachen, truebes Gruengruen
    def land(x, y, e):
        if e > 16:
            return mix('#4a8222', '#5f9628', hsh(x // 3, y // 3, 1)), LAND
        if e > 7:
            return mix('#5d7a30', '#6f6a35', hsh(x // 2, y // 2, 2)), LAND
        return mix('#4e4126', '#665434', hsh(x, y, 3)), LAND - 1

    def water(x, y, d):
        if d < 16 and hsh(x, y, 9) < 0.13 * (1 - d / 16.0):
            return '#5f8f30', 3                               # reed stalks poking out
        return over_bottom('#5a4d30', d, '#4a7a52', '#27503f', x, y, 0.45), 1
    return land, water


def L5():   # Felsenkueste: graue Platten, Stufen ins tiefe Dunkelblau, Gischt
    def land(x, y, e):
        if e > 26:
            return mix('#5a8e2a', '#6c9c30', hsh(x // 3, y // 3, 1)), LAND
        step = 4 + int(max(0, 26 - e) // 7)
        c = ['#8a8d92', '#7b7e84', '#9a9ca0', '#6c6f75'][int(hsh(x // 4, y // 4, 2) * 4) % 4]
        return c, min(step, 7)

    def water(x, y, d):
        if d < 5 and hsh(x // 2, y // 2, 4) < 0.55:
            return '#f4fbfd', 2
        return mix('#2a7f9c', '#0f3d5e', d / 38.0), 1
    return land, water


def L6():   # Moor: dunkler Torf, Pfuetzen, Grasbueschel, braunes Wasser
    def land(x, y, e):
        n = hsh(x // 3, y // 3, 6)
        if n < 0.13:
            return '#4b6a46', LAND - 1                       # puddles of moor water
        if hsh(x, y, 7) < 0.10:
            return '#6f8a3a', LAND + 1                       # tufts
        return mix('#4b4a2a', '#5b5a30', hsh(x // 2, y // 2, 8)), LAND

    def water(x, y, d):
        return over_bottom('#3d3524', d, '#6a6a3c', '#2c3a2a', x, y, 0.55), 1
    return land, water


def L7():   # Blumenwiese mit Uferkante: Erdkante faellt ins Wasser
    def land(x, y, e):
        r = hsh(x, y, 9)
        if e < 3:
            return mix('#6b4a2a', '#7e5a34', hsh(x, y, 2)), LAND
        if r < 0.03:
            return ['#d8352c', '#f4f0e6', '#f2cf3a', '#e982b4', '#4b6fd8'][int(hsh(x, y, 5) * 5) % 5], LAND
        return mix('#5a9a26', '#7bb030', hsh(x // 2, y // 2, 1)), LAND

    def water(x, y, d):
        if d < 3.0:
            return '#5a4a30', 1                              # the undercut dirt wall in the water
        return over_bottom('#8a8a6a', d, '#3f98ae', '#175b7c', x, y, 0.3), 1
    return land, water


def L8():   # Duenen: Sand mit Rippeln, Strandhafer, flache Wellenlinien
    def land(x, y, e):
        rip = math.sin((x * 0.5 + y) * 0.55 + 3 * noise(x, y, 11))
        h = LAND + (1 if rip > 0.55 and e > 5 else 0)
        if e > 12 and hsh(x // 2, y // 2, 4) < 0.07:
            return '#7ea23a', LAND + 2                       # dune grass
        return ('#e8d6a6' if rip > 0.2 else '#d9c690'), h

    def water(x, y, d):
        if foam(x, y, d, 1.6):
            return '#f7fdfe', 2
        return over_bottom('#e0cf9f', d, '#4fc2cf', '#1c6e96', x, y, 0.15), 1
    return land, water


def L9():   # Lagune: weisser Sand, glasiges Tuerkis bis Tiefblau
    def land(x, y, e):
        if e > 20:
            return mix('#4f9a30', '#68b038', hsh(x // 3, y // 3, 1)), LAND
        return mix('#f6efd6', '#efe5c4', hsh(x // 2, y // 2, 2)), LAND - (1 if e < 3 else 0)

    def water(x, y, d):
        t = min(1.0, d / 70.0)
        c = mix('#7fe6d8', '#1a6fa6', t ** 0.8)
        if d < 14:
            c = mix('#f0efd8', c, d / 14.0 * 0.9 + 0.1)      # white sand glows through
        return mix(c, '#d6f0f6', 0.05 + 0.10 * W.far(x, y)), 1
    return land, water


def L10():  # Herbstwald: Laubstreu, Erde, Teewasser
    def land(x, y, e):
        n = hsh(x // 2, y // 2, 3)
        leaf = ['#b4651f', '#c98a2b', '#8a4a1c', '#a8541a', '#d6a63c']
        if e < 4:
            return '#5b4228', LAND - 1
        if n < 0.5:
            return leaf[int(hsh(x, y, 4) * 5) % 5], LAND
        return mix('#5e4a2a', '#6f5a34', hsh(x, y, 5)), LAND

    def water(x, y, d):
        return over_bottom('#6a4a28', d, '#8a6a3a', '#3a3426', x, y, 0.4), 1
    return land, water


LOOKS = [L1, L2, L3, L4, L5, L6, L7, L8, L9, L10]

def _t(x, y, e, amp):
    # a wobbling inland distance: the zones interlock in tongues and patches, not in rings
    return e + amp * (noise(x, y, 9, 1) + noise(x, y, 4.5, 2) - 1.0) * 2.0


def mix13(amp, sand_w, grass_blend, pebble_share):
    PEB = ['#8a8d90', '#a39a8c', '#6f7377', '#b3a58e', '#c6c0b4']

    def land(x, y, e):
        t = _t(x, y, e, amp)
        r = hsh(x, y, 11)
        g = mix('#548e26', '#6fa02c', hsh(x // 3, y // 3, 1))
        if t > sand_w + grass_blend:
            return (g if hsh(x, y, 2) > 0.08 else '#3d7a2a'), LAND
        if t > sand_w:                                        # grass thins out into sand + gravel
            k = (t - sand_w) / grass_blend
            if r < k * 0.85:
                return (mix('#4a8224', '#6a9a2c', r), LAND)
            if r < k * 0.85 + 0.10 * (1 - k):                 # first pebbles already in the turf edge
                return PEB[int(hsh(x, y, 4) * 5) % 5], LAND
            return mix('#cfba88', '#dccb9a', hsh(x // 2, y // 2, 5)), LAND
        if t > 5:                                             # dry sand with pebbles that get denser to the water
            share = pebble_share * (1 - (t - 5) / max(1.0, sand_w - 5)) + 0.04
            if hsh(x // 2, y // 2, 6) < share:
                return PEB[int(hsh(x // 2, y // 2, 7) * 5) % 5], LAND + (1 if hsh(x, y, 8) < 0.12 else 0)
            return mix('#e6d3a4', '#d2bd8c', hsh(x // 2, y // 2, 5)), LAND
        if t > 1.5:                                           # the gravel band, sand between the stones
            if hsh(x // 2, y // 2, 6) < 0.55 + 0.2 * pebble_share:
                return PEB[int(hsh(x // 2, y // 2, 7) * 5) % 5], LAND
            return mix('#a8946a', '#bfa97a', hsh(x, y, 5)), LAND
        return mix('#8d7a52', '#a38f64', hsh(x, y, 5)), LAND - 1   # wet rim, one step down

    def water(x, y, d):
        if foam(x, y, d, 1.8):
            return '#f4fcfd', 2
        stone = hsh(x // 2, y // 2, 4) < 0.22 * pebble_share + 0.05
        bot = PEB[int(hsh(x // 2, y // 2, 4) * 5) % 5] if stone else mix('#d8c594', '#c9b886', hsh(x // 2, y // 2, 3))
        if d < 14 and hsh(x // 3, y // 3, 12) < 0.25:           # light caustic flecks in the shallows
            bot = mix(bot, '#fff6d0', 0.4)
        a = min(1.0, 0.10 + d / 55.0)
        c = mix(bot, mix('#5cd0cc', '#1a6f94', d / 70.0), a)
        return mix(c, '#cfe8f2', 0.05), 1
    return land, water


def L11():   # 1+3: Sand und Kiesel, Gras franst in Zungen aus
    return mix13(5.0, 20, 14, 0.30)


def L12():   # 1+3: mehr Kies, breiter, weicher Uebergang
    return mix13(7.0, 24, 20, 0.55)


def L13():   # 1+3: Sandstrand, Kiesel nur nahe am Wasser, Gras dringt in Fleckchen ein
    return mix13(4.0, 16, 12, 0.14)


LOOKS += [L11, L12, L13]

def segments(seed, sharp, base_w, amp):
    # the shore changes along its length: stretches of pure sand, stretches of pure gravel, and mixed ones
    PEB = ['#8a8d90', '#a39a8c', '#6f7377', '#b3a58e', '#c6c0b4']

    def gshare(x, y):
        th = math.atan2(y, x)
        v = 0.55 * math.sin(2 * th + seed) + 0.45 * math.sin(3 * th + 2.1 * seed) + 0.3 * math.sin(5 * th + 0.7)
        v = 0.5 + 0.5 * math.tanh(sharp * (v + 0.12))               # 0 = sand beach .. 1 = gravel bar
        return v

    def land(x, y, e):
        g = gshare(x, y)
        sand_w = base_w + 6 * (1 - g)                        # sand beaches are wider
        blend = 10 + 8 * g
        t = _t(x, y, e, amp)
        r = hsh(x, y, 11)
        grass = mix('#548e26', '#6fa02c', hsh(x // 3, y // 3, 1))
        sand = mix('#e6d3a4', '#d2bd8c', hsh(x // 2, y // 2, 5))
        def peb(k):
            return PEB[int(hsh(x // 2, y // 2, 7 + k) * 5) % 5]
        if t > sand_w + blend:
            return (grass if hsh(x, y, 2) > 0.08 else '#3d7a2a'), LAND
        if t > sand_w:
            k = (t - sand_w) / blend
            if r < k * 0.85:
                return mix('#4a8224', '#6a9a2c', r), LAND
            if r < k * 0.85 + 0.16 * g * (1 - k):
                return peb(0), LAND
            return mix('#cfba88', '#dccb9a', hsh(x // 2, y // 2, 5)), LAND
        if t > 5:
            share = (0.9 * g ** 1.5) * (0.55 + 0.45 * (1 - (t - 5) / max(1.0, sand_w - 5))) + 0.01
            if hsh(x // 2, y // 2, 6) < share:
                return peb(0), LAND + (1 if hsh(x, y, 8) < 0.15 * g else 0)
            return sand, LAND
        if t > 1.5:
            if hsh(x // 2, y // 2, 6) < 1.1 * g ** 1.3:
                return peb(0), LAND
            return mix('#a8946a', '#bfa97a', hsh(x, y, 5)), LAND
        return mix('#8d7a52', '#a38f64', hsh(x, y, 5)), LAND - 1

    def water(x, y, d):
        g = gshare(x, y)
        if foam(x, y, d, 1.8):
            return '#f4fcfd', 2
        stone = hsh(x // 2, y // 2, 4) < 0.5 * g * max(0.0, 1 - d / 40.0)
        bot = PEB[int(hsh(x // 2, y // 2, 4) * 5) % 5] if stone else mix('#d8c594', '#c9b886', hsh(x // 2, y // 2, 3))
        if d < 14 and hsh(x // 3, y // 3, 12) < 0.25:
            bot = mix(bot, '#fff6d0', 0.4)
        a = min(1.0, 0.10 + d / 55.0)
        c = mix(bot, mix('#5cd0cc', '#1a6f94', d / 70.0), a)
        return mix(c, '#cfe8f2', 0.05), 1
    return land, water


def L14():   # Abschnitte: Sandstrand / Kiesbank / gemischt, weiche Wechsel
    return segments(0.6, 1.6, 15, 5.0)


def L15():   # Abschnitte, klarere Gegensaetze
    return segments(2.2, 3.0, 15, 5.0)


def L16():   # Abschnitte mit breiterem, ruhigerem Gras-Uebergang
    return segments(4.0, 2.0, 18, 7.0)


LOOKS += [L14, L15, L16]
GLOSS = dict(rough=0.10, bump=0.35, bump_scale=220.0)
MATTE = dict(rough=0.9, bump=0.0, vary=0.0)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    out = os.path.abspath(argv[0])
    which = [int(a) for a in argv[1:]] or list(range(1, 11))
    os.makedirs(out, exist_ok=True)
    for n in which:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        K._mats.clear()
        land, water = LOOKS[n - 1]()
        pl, pw = W.PB(), W.PB()
        vl, vw = TV.Vox(pl.l, GU), TV.Vox(pw.l, GU)
        for x in range(-HALF, HALF):
            for y in range(-HALF, HALF):
                d = depth_at(x + 0.5, y + 0.5)
                if d > 0:
                    d = d + 14 + 20 * math.sin(math.tau * x / 130 + 0.7) * math.sin(math.tau * y / 105) + \
                        11 * math.sin(math.tau * (x - y) / 77 + 1.3) + 8 * math.sin(math.tau * (x + 0.5 * y) / 53 + 2.1)
                    d = max(d, 0.6)
                    c, h = water(x + 0.5, y + 0.5, d)
                    vw.box(x, y, 0, x + 1, y + 1, 2 + h, pw(c))
                else:
                    c, top = land(x + 0.5, y + 0.5, -d)
                    vl.box(x, y, 0, x + 1, y + 1, top, pl(c))
        # a few reeds/stones on the land would hide the ground; the ground is the subject
        gob = W.build(vl, f'land{n}')
        wob = W.build(vw, f'water{n}', None, GLOSS)
        K.lighting()
        scene = bpy.context.scene
        rb.frame(HALF * 2 * GU, HALF * 2 * GU, TV.TILE_SCALE, 0.62, fit=False)
        TV.setup_cycles(scene, 10, transparent=True)
        scene.view_settings.exposure = -0.2
        scene.render.filepath = os.path.join(out, f'g{n:02d}.png')
        bpy.ops.render.render(write_still=True)
        print('look', n, 'done')


if __name__ == "__main__":
    main()
