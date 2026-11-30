"""Second SFX set: everything that makes a fight read by ear.

Layers instead of one clip per ability. A hit is heard as
    swing (element clip) + impact (element) + weight (hit_light/heavy/crit)
    + effectiveness sting + the status it landed,
so ~200 abilities get thousands of distinct combinations from ~60 clips.
"""
import numpy as np
from synth import *
from sfx import _mix, _whoosh, _thud, _sparkle, _cry


# ── small building blocks ──────────────────────────────────────────────────
def _crackle(dur, density=80, lo=1200, hi=7000, decay=0.25, seed=3):
    n = int(dur * SR)
    out = np.zeros(n)
    r = np.random.default_rng(seed)
    for _ in range(max(1, int(density * dur))):
        t = r.uniform(0, dur * 0.95)
        k = int(r.uniform(0.0008, 0.006) * SR)
        b = r.standard_normal(k) * np.exp(-np.arange(k) / (k / 4))
        i = int(t * SR)
        out[i:i + k] += b[:max(0, n - i)][:k] * r.uniform(.25, 1) * np.exp(-t / decay)
    return highpass(lowpass(out, hi, 1), lo, 1)


def _blip(f0, f1, dur=0.05, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = np.geomspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (dur / 2.5)) * gain


def _glide(f0, f1, dur, decay=None, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = np.geomspace(f0, f1, n)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x *= np.exp(-t / (decay or dur / 2)) * np.minimum(1, t / 0.004)
    return fade(x, 0, 0.01) * gain


def _gate_buzz(dur, f=110, rate=55, lo=400, gain=1.0, seed=5):
    n = int(dur * SR)
    r = np.random.default_rng(seed)
    steps = int(dur * rate) + 2
    g = np.repeat((r.random(steps) > 0.35).astype(float), int(SR / rate))[:n]
    g = np.pad(g, (0, max(0, n - len(g))))
    x = saw_bl(f, n, 30) * g
    return highpass(x, lo, 1) * gain


def _rumble(dur, fc=300, mod=22, depth=0.7):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = lowpass(noise(n), fc, 2) * (1 - depth + depth * np.abs(np.sin(np.pi * mod * t)))
    return x


# ── element swings (the three that were missing) ───────────────────────────
def ice_attack():
    parts = [(_whoosh(0.5, 3500, 9000, 0.45, 1.6), 0, 1),
             (_sparkle(0.9, "C7", 14, 0.55, 5.0, 0.26, (0, 3, 7, 10, 12, 15, 19)), 0.12, 1),
             (_glide(5200, 1600, 0.25, 0.08, 0.35), 0.35, 1),
             (_crackle(0.25, 260, 4500, 9000, 0.1, 11), 0.42, 0.7)]
    return _mix(0.95, parts)


def lightning_attack():
    parts = [(_gate_buzz(0.45, 120, 60, 350, 0.45), 0, 1),
             (_whoosh(0.35, 800, 8000, 0.4, 1.2), 0, 1),
             (_crackle(0.5, 220, 1800, 9000, 0.25, 13), 0.1, 0.8)]
    n = int(0.12 * SR)
    clap = noise(n) * expdecay(n, 0.03)
    parts += [(clap, 0.4, 0.9), (_thud(0.5, 52, 0.9), 0.4, 1)]
    return _mix(0.95, parts)


def stone_attack():
    parts = [(_whoosh(0.35, 160, 1100, 0.55, 0.9), 0, 1),
             (_rumble(0.6, 380, 18, 0.75), 0.05, 0.45),
             (_crackle(0.5, 55, 250, 2800, 0.25, 17), 0.3, 0.8),
             (_thud(0.45, 48, 1.0), 0.34, 1)]
    return _mix(0.9, parts)


# ── element impacts (short, layered under hit_light / hit_heavy) ───────────
def impact_fire():
    n = int(0.3 * SR)
    burst = bandpass(noise(n), 1800, 0.9) * expdecay(n, 0.1)
    return _mix(0.4, [(_crackle(0.35, 140, 1200, 6500, 0.12, 21), 0, 0.9), (burst, 0, 0.5), (_thud(0.2, 90, 0.5), 0, 1)])


def impact_ice():
    parts = [(bell(n_, 0.4, 8), i * 0.025, 0.3) for i, n_ in enumerate(["G7", "C7", "E7"])]
    parts.append((_crackle(0.25, 170, 4500, 10000, 0.08, 23), 0, 0.9))
    return _mix(0.5, parts)


def impact_plant():
    n = int(0.25 * SR)
    slap = bandpass(noise(n), 900, 1.2) * expdecay(n, 0.04)
    leaf = highpass(noise(n), 3500) * expdecay(n, 0.08)
    return _mix(0.3, [(slap, 0, 0.9), (_thud(0.15, 170, 0.5), 0, 1), (leaf, 0.02, 0.35)])


def impact_lightning():
    n = int(0.01 * SR)
    click = noise(n)
    return _mix(0.4, [(click, 0, 1.0), (_gate_buzz(0.25, 180, 45, 500, 0.4, 7), 0, 1),
                      (_crackle(0.3, 200, 2000, 9000, 0.1, 25), 0, 0.7), (_thud(0.2, 80, 0.5), 0, 1)])


def impact_water():
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    splash = sweep_lowpass(noise(n), 900, 4200, 10) * expdecay(n, 0.08)
    parts = [(splash, 0, 0.7)]
    for i, (a, b) in enumerate([(500, 1100), (700, 1500), (420, 900), (800, 1700)]):
        parts.append((_blip(a, b, 0.045, 0.5), 0.04 + i * 0.045, 1))
    return _mix(0.4, parts)


def impact_stone():
    n = int(0.3 * SR)
    grit = lowpass(noise(n), 1600, 1) * expdecay(n, 0.07)
    return _mix(0.4, [(_thud(0.3, 58, 1.0), 0, 1), (_crackle(0.3, 90, 300, 3200, 0.1, 27), 0.01, 0.8), (grit, 0, 0.4)])


def impact_light():
    parts = [(bell("E7", 0.5, 5), 0, 0.35), (bell("B6", 0.5, 5), 0.03, 0.3), (_whoosh(0.2, 2000, 9000, 0.35, 1.5), 0, 1)]
    return _mix(0.55, parts)


def impact_shadow():
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * 58 * t) * np.minimum(1, t / 0.035) * np.exp(-t / 0.16)
    dis = (np.sin(2 * np.pi * 220 * t) + np.sin(2 * np.pi * 233 * t)) * np.exp(-t / 0.2) * 0.25
    air = lowpass(noise(n), 500, 2) * np.exp(-t / 0.12) * 0.5
    return _mix(0.5, [(sub, 0, 1), (dis, 0, 1), (air, 0, 1)])


def effective():
    parts = [(marimba(n_, 0.4), i * 0.06, 0.5) for i, n_ in enumerate(["G5", "B5", "D6"])]
    parts.append((_sparkle(0.5, "G6", 6, 0.25, 4, 0.2), 0.1, 1))
    return _mix(0.65, parts)


def resisted():
    n = int(0.3 * SR)
    return _mix(0.45, [(pluck("D3", 0.4, 0.6, 3), 0, 0.7), (pluck("A2", 0.4, 0.5, 3), 0.1, 0.5),
                       (lowpass(noise(n), 350, 2) * expdecay(n, 0.05), 0, 0.5)])


# ── status landed on the target ────────────────────────────────────────────
def status_burn():
    return _mix(0.85, [(_whoosh(0.3, 300, 3500, 0.5, 1), 0, 1), (_crackle(0.7, 150, 1000, 6500, 0.35, 31), 0.1, 0.8),
                       (_thud(0.2, 80, 0.5), 0.2, 1)])


def status_poison():
    parts = [(_blip(180, 520, 0.09, 0.6), t, 1) for t in (0, .11, .2, .34)]
    parts.append((lowpass(cello("B2", 0.7, 0.1, 0.3) + cello("C3", 0.7, 0.1, 0.3), 600, 2), 0, 0.5))
    return _mix(0.85, parts)


def status_frost():
    return _mix(0.9, [(_sparkle(0.9, "E7", 10, 0.5, 4, 0.2), 0, 1), (_whoosh(0.5, 6500, 1500, 0.3, 1.4), 0, 1)])


def status_freeze():
    return _mix(1.0, [(_crackle(0.2, 280, 3500, 10000, 0.07, 33), 0, 1), (bell("A7", 0.9, 2.0), 0.02, 0.3),
                      (bell("E6", 0.9, 2.5), 0.05, 0.25), (_thud(0.25, 90, 0.5), 0.12, 1)])


def status_petrify():
    return _mix(0.95, [(_rumble(0.6, 500, 26, 0.85), 0, 0.7), (_crackle(0.5, 60, 300, 3000, 0.3, 35), 0.1, 0.8),
                       (_thud(0.4, 50, 0.9), 0.45, 1)])


def status_paralysis():
    parts = []
    for i, t in enumerate((0, 0.09, 0.19, 0.33)):
        parts.append((_gate_buzz(0.08, 140 + 30 * i, 60, 400, 0.6, 40 + i), t, 1))
    parts.append((_crackle(0.55, 160, 1800, 9000, 0.25, 36), 0, 0.7))
    return _mix(0.8, parts)


def status_soaked():
    n = int(0.3 * SR)
    splash = sweep_lowpass(noise(n), 800, 3800, 10) * expdecay(n, 0.09)
    parts = [(splash, 0, 0.6)] + [(_blip(1400, 800, 0.06, 0.45), 0.25 + i * 0.12, 1) for i in range(3)]
    return _mix(0.8, parts)


def status_dazzled():
    n = int(0.15 * SR)
    flash = highpass(noise(n), 5000) * expdecay(n, 0.04)
    return _mix(0.8, [(_whoosh(0.2, 1500, 10000, 0.4, 1.8), 0, 1), (flash, 0.12, 0.6), (bell("E7", 0.7, 3), 0.12, 0.4),
                      (bell("B7", 0.6, 4), 0.14, 0.25)])


def status_fear():
    n = int(0.8 * SR)
    t = np.arange(n) / SR
    trem = 0.55 + 0.45 * np.sin(2 * np.pi * 11 * t)
    cluster = (saw_bl(hz("E5"), n, 10) + saw_bl(hz("F5"), n, 10) + saw_bl(hz("Bb5"), n, 10)) * trem
    cluster = lowpass(cluster, 3000, 2) * np.exp(-t / 0.5) * 0.3
    return _mix(0.9, [(cluster, 0, 1), (cello("E3", 0.8, 0.02, 0.3), 0, 0.5), (taiko(0.6, 60), 0, 0.5)])


def status_sleep():
    parts = [(pluck(n_, 1.0, 0.7, 1.2), i * 0.3, 0.45) for i, n_ in enumerate(["E5", "C5", "G4"])]
    parts.append((pad(["C4", "E4", "G4"], 1.2, 0.3, 0.7), 0.1, 0.25))
    return _mix(1.4, parts)


def status_confusion():
    n = int(0.8 * SR)
    t = np.arange(n) / SR
    f = 500 + 260 * np.sin(2 * np.pi * 5.5 * t) * (1 - t / 0.9)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.6 * np.sin(2 * np.pi * np.cumsum(f * 1.07) / SR)
    x *= np.exp(-t / 0.5) * np.minimum(1, t / 0.01)
    return _mix(0.9, [(fade(x, 0, 0.05) * 0.5, 0, 1), (_blip(900, 250, 0.2, 0.4), 0.55, 1)])


# ── debuffs ────────────────────────────────────────────────────────────────
def debuff_blind():
    return _mix(0.6, [(_whoosh(0.35, 2000, 220, 0.4, 1.0), 0, 1), (marimba("G3", 0.5), 0.15, 0.5)])


def debuff_slow():
    parts = [(woodblock(n_, 0.12), t, 0.7) for n_, t in zip(["G5", "E5", "C5", "G4", "C4"], [0, .08, .18, .32, .52])]
    parts.append((_whoosh(0.7, 2500, 150, 0.25, 1.0), 0, 1))
    return _mix(0.9, parts)


def debuff_attack():
    return _mix(0.8, [(lowpass(pluck(n_, 0.6, 0.6, 2), 1500, 2), i * 0.11, 0.55) for i, n_ in enumerate(["D5", "A4", "E4"])]
                + [(_glide(240, 90, 0.4, 0.2, 0.5), 0.1, 1)])


def debuff_defense():
    return _mix(0.8, [(_crackle(0.3, 160, 800, 6000, 0.1, 41), 0, 0.9), (bell("C4", 0.7, 4.5), 0, 0.45),
                      (_glide(900, 200, 0.4, 0.15, 0.4), 0.05, 1)])


def debuff_regress():
    n = int(0.3 * SR)
    up = _glide(180, 3000, 0.3, 0.3, 0.4)
    down = _glide(3000, 90, 0.35, 0.35, 0.4)
    t = np.arange(len(up)) / SR
    return _mix(0.85, [(up * (0.6 + 0.4 * np.sin(2 * np.pi * 20 * t)), 0, 1), (down, 0.3, 1),
                       (woodblock("C5", 0.1), 0.62, 0.5)])


# ── self effects ───────────────────────────────────────────────────────────
def buff_armor():
    n = int(0.1 * SR)
    clink = highpass(noise(n), 5000) * expdecay(n, 0.02)
    parts = [(bell("C5", 0.9, 3.5), 0, 0.5), (clink, 0, 0.5), (pluck("G5", 0.6, 1, 2), 0.12, 0.4), (pluck("C6", 0.6, 1, 2), 0.2, 0.4)]
    return _mix(1.0, parts)


def buff_rage():
    return _mix(0.95, [(_cry(0.6, 95, 150, "a", 0.03, 0.7, 1, 0.05, 0.2), 0, 0.7), (taiko(0.7, 62), 0.05, 0.6),
                       (bandpass(noise(int(0.6 * SR)), 900, 0.7) * np.linspace(0, 1, int(0.6 * SR)) ** 2, 0, 0.3)])


def buff_haste():
    parts = [(_whoosh(0.3, 500, 6000, 0.4, 1.2), 0, 1)]
    parts += [(marimba(n_, 0.3), 0.12 + i * 0.05, 0.5) for i, n_ in enumerate(["C6", "E6", "G6", "C7"])]
    return _mix(0.7, parts)


def regen_tick():
    return _mix(0.7, [(pluck("G5", 0.6, 1, 2), 0, 0.4), (pluck("D6", 0.6, 1, 2), 0.1, 0.35), (_sparkle(0.5, "G6", 4, 0.3, 4, 0.12), 0.1, 1)])


def drain():
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    suck = _whoosh(0.4, 4000, 300, 0.4, 1.2)
    return _mix(0.8, [(suck, 0, 1), (_blip(150, 400, 0.12, 0.5), 0.1, 1), (pluck("C6", 0.4, 1, 3), 0.42, 0.3)])


def recoil():
    return _mix(0.5, [(_thud(0.25, 90, 0.9), 0, 1), (_glide(320, 110, 0.3, 0.12, 0.5), 0.02, 1)])


# ── ticks and skipped turns ────────────────────────────────────────────────
def tick_burn():
    return _crackle(0.3, 90, 1200, 6500, 0.15, 51)


def tick_poison():
    return _mix(0.3, [(_blip(200, 520, 0.09, 0.7), 0, 1), (_blip(180, 380, 0.07, 0.4), 0.1, 1)])


def tick_generic():
    return _mix(0.25, [(marimba("A3", 0.2), 0, 0.6)])


def skip_turn():
    n = int(0.3 * SR)
    return _mix(0.35, [(_glide(300, 140, 0.25, 0.1, 0.6), 0, 1), (lowpass(noise(n), 800, 1) * expdecay(n, 0.06), 0, 0.3)])


# ── battle UI ──────────────────────────────────────────────────────────────
def battle_start():
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    riser = bandpass(noise(n), 1500, 0.6) * (t / 1.0) ** 2 * 0.25
    cym = highpass(noise(int(1.4 * SR)), 5000) * expdecay(int(1.4 * SR), 0.5)
    return _mix(1.9, [(riser, 0, 1), (horn("D3", 1.6, 0.25, 0.5), 0.2, 0.55), (horn("A3", 1.4, 0.25, 0.5), 0.3, 0.35),
                      (taiko(1.0, 58), 0.85, 0.9), (taiko(0.8, 70), 1.05, 0.6), (cym, 0.85, 0.25)])


def ap_charge():
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    f = np.geomspace(110, 330, n)
    hum = lowpass(np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR), 1500, 1)
    hum *= np.minimum(1, t / 0.2) * np.exp(-np.maximum(0, t - 0.4) * 12)
    return _mix(0.7, [(hum, 0, 0.5), (bell("G6", 0.4, 5), 0.42, 0.3)])


def switch_in():
    return _mix(0.4, [(_whoosh(0.22, 700, 3000, 0.4, 1.2), 0, 1), (_blip(400, 900, 0.08, 0.6), 0.18, 1),
                      (_sparkle(0.3, "G6", 3, 0.1, 6, 0.15), 0.2, 1)])


def item_use():
    return _mix(0.55, [(_blip(700, 1500, 0.06, 0.6), 0, 1), (marimba("C6", 0.35), 0.06, 0.45),
                       (marimba("G6", 0.35), 0.12, 0.4), (_sparkle(0.4, "E6", 4, 0.2, 5, 0.12), 0.14, 1)])


def flee():
    n = int(0.08 * SR)
    steps = [(lowpass(noise(n), 900, 2) * expdecay(n, 0.02), i * 0.09, 0.7) for i in range(5)]
    return _mix(0.85, steps + [(_whoosh(0.6, 2500, 400, 0.3, 0.9), 0.1, 1)])


def attack_wide():
    return _mix(0.9, [(_whoosh(0.7, 300, 5000, 0.5, 0.9), 0, 1), (_rumble(0.5, 250, 10, 0.4), 0, 0.25),
                      (_sparkle(0.6, "C6", 8, 0.4, 3, 0.15), 0.3, 1)])


# ── monster voices per element ─────────────────────────────────────────────
def cry_fire():
    return _mix(0.7, [(_cry(0.55, 210, 120, "a", 0.015, 0.55, 1, 0.02, 0.18), 0, 0.85), (_crackle(0.5, 100, 1500, 7000, 0.3, 61), 0.05, 0.4)])


def cry_ice():
    return _mix(0.6, [(_cry(0.4, 900, 1400, "i", 0.02, 0.0, 1, 0.03, 0.15), 0, 0.7), (_sparkle(0.5, "C7", 5, 0.3, 6, 0.12), 0.1, 1)])


def cry_plant():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    leaf = bandpass(noise(n), 3500, 0.8) * np.sin(np.pi * t / 0.5) * 0.25
    return _mix(0.7, [(_cry(0.5, 260, 200, "o", 0.03, 0.12, 1, 0.06, 0.2), 0, 0.85), (leaf, 0, 1)])


def cry_lightning():
    return _mix(0.55, [(_cry(0.35, 520, 820, "e", 0.01, 0.65, 1, 0.01, 0.1), 0, 0.8), (_crackle(0.35, 200, 2000, 9000, 0.2, 63), 0, 0.5)])


def cry_water():
    parts = [(_cry(0.55, 340, 520, "u", 0.07, 0.1, 1, 0.04, 0.2), 0, 0.85)]
    parts += [(_blip(500 + 100 * i, 1000 + 120 * i, 0.05, 0.35), 0.1 + i * 0.1, 1) for i in range(4)]
    return _mix(0.8, parts)


def cry_stone():
    return _mix(1.0, [(_cry(0.8, 92, 68, "o", 0.008, 0.5, 1, 0.08, 0.3), 0, 0.9), (_rumble(0.7, 260, 14, 0.6), 0, 0.3)])


def cry_light():
    return _mix(0.95, [(_cry(0.7, 520, 780, "a", 0.02, 0, 1, 0.08, 0.25), 0, 0.7), (pad(["C5", "E5", "G5"], 0.8, 0.12, 0.4), 0, 0.3),
                       (bell("C7", 0.7, 3), 0.15, 0.25)])


def cry_shadow():
    a = _cry(0.8, 180, 148, "u", 0.03, 0.25, 1, 0.1, 0.3)
    b = _cry(0.8, 192, 158, "u", 0.03, 0.25, 1, 0.1, 0.3)
    n = int(0.8 * SR)
    return _mix(1.0, [(a, 0, 0.6), (b, 0.02, 0.5), (lowpass(noise(n), 450, 2) * np.sin(np.pi * np.arange(n) / n) * 0.25, 0, 1)])


ALL = {n: f for n, f in globals().items() if callable(f) and not n.startswith("_") and f.__module__ == __name__}
