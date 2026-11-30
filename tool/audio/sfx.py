"""Every new one-shot sound effect. Each function returns a mono float array.

Design rules (so the set sounds like ONE game):
  * warm and woody — marimba / pluck / bell / soft noise, no harsh square beeps
  * short: UI < 0.35 s, gameplay beats 0.4–1.6 s, jingles 2–4 s
  * the same two scales everywhere: C major (good news) and A minor (bad news)
"""
import numpy as np
from synth import *


def _mix(length, parts):
    """parts: [(mono, t_seconds, gain)] -> mono mixed into `length` seconds."""
    out = np.zeros(int(length * SR))
    for m, t, g in parts:
        i = int(t * SR)
        if i >= len(out):
            continue
        m = m[:len(out) - i]
        out[i:i + len(m)] += m * g
    return out


def _whoosh(dur, f0, f1, gain=1.0, q=1.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise(n)
    fc = np.geomspace(f0, f1, 16)
    out = np.zeros(n)
    pos = np.linspace(0, 15, n)
    for i, f in enumerate(fc):
        w = np.clip(1 - np.abs(pos - i), 0, 1)
        out += bandpass(x, f, q) * w
    env = np.sin(np.pi * np.minimum(1, t / dur)) ** 1.5
    return out * env * gain


def _thud(dur=0.25, f=70, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * np.cumsum(f * (1 + 1.2 * np.exp(-t / 0.03))) / SR) * np.exp(-t / 0.09)
    x += lowpass(noise(n), 700) * np.exp(-t / 0.02) * 0.6
    return fade(x, 0, 0.01) * gain


def _sparkle(dur, base="C6", count=10, spread=0.5, decay=3.0, gain=0.2, scale=(0, 2, 4, 7, 9, 12, 14, 16)):
    out = np.zeros(int(dur * SR))
    r = np.random.default_rng(7)
    for i in range(count):
        n_ = midi(base) + int(r.choice(scale))
        t = (i / count) * spread + float(r.uniform(0, 0.04))
        b = bell(n_, 0.7, decay)
        j = int(t * SR)
        m = min(len(b), len(out) - j)
        if m > 0:
            out[j:j + m] += b[:m] * gain * float(r.uniform(.5, 1))
    return out


# ── UI ─────────────────────────────────────────────────────────────────────
def ui_open():
    return _mix(0.3, [(_whoosh(0.2, 500, 2400, 0.35), 0, 1), (marimba("E5", 0.2), 0.1, 0.35)])


def ui_close():
    return _mix(0.28, [(_whoosh(0.18, 2200, 450, 0.3), 0, 1), (marimba("A4", 0.18), 0.02, 0.28)])


def ui_tab():
    return _mix(0.12, [(woodblock("C6", 0.1), 0, 0.5)])


def coin():
    return _mix(0.7, [(bell("E6", 0.5, 4.5), 0, 0.5), (bell("B6", 0.6, 3.5), 0.07, 0.45)])


def coins_big():
    parts = []
    for i, n_ in enumerate(["E6", "G6", "B6", "E6", "B6", "G6", "E7"]):
        parts.append((bell(n_, 0.5, 4.5), i * 0.055, 0.35))
    return _mix(1.0, parts)


def message():
    return _mix(0.7, [(bell("G5", 0.5, 3.5), 0, 0.5), (bell("D6", 0.6, 3.0), 0.12, 0.5)])


# ── settlement ─────────────────────────────────────────────────────────────
def build_start():
    parts = []
    for i, t in enumerate([0, 0.2, 0.4]):
        parts.append((woodblock("G3", 0.2), t, 0.9))
        parts.append((_thud(0.15, 120, 0.4), t, 1.0))
    return _mix(0.7, parts)


def build_done():
    parts = [(woodblock("G3", 0.2), 0, 0.9), (_thud(0.15, 120, 0.4), 0, 1)]
    for i, n_ in enumerate(["C5", "E5", "G5", "C6"]):
        parts.append((marimba(n_, 0.5), 0.18 + i * 0.09, 0.55))
    parts.append((_sparkle(0.9, "C6", 8, 0.35, 3.5, 0.28), 0.5, 1))
    return _mix(1.4, parts)


def upgrade():
    parts = []
    for i, n_ in enumerate(["G4", "C5", "E5", "G5", "C6"]):
        parts.append((pluck(n_, 0.7), i * 0.075, 0.55))
    parts.append((_sparkle(0.8, "E6", 6, 0.3, 4, 0.25), 0.4, 1))
    return _mix(1.3, parts)


def remove():
    n = int(0.5 * SR)
    crumble = highpass(noise(n), 500) * expdecay(n, 0.09) * 0.4
    return _mix(0.55, [(_thud(0.3, 55, 0.9), 0, 1), (crumble, 0.02, 1)])


# ── progression ────────────────────────────────────────────────────────────
def levelup():
    parts = []
    for i, n_ in enumerate(["C5", "E5", "G5", "C6", "E6", "G6"]):
        parts.append((pluck(n_, 1.0, 1.0, 1.2), i * 0.085, 0.5))
    parts.append((bell("C6", 1.6, 1.6), 0.5, 0.5))
    parts.append((bell("G6", 1.6, 1.8), 0.5, 0.3))
    parts.append((pad(["C4", "E4", "G4", "C5"], 1.5, 0.15, 0.9), 0.45, 0.35))
    parts.append((_sparkle(1.2, "C7", 10, 0.7, 2.5, 0.2), 0.55, 1))
    return _mix(2.2, parts)


def evolve():
    d = 3.4
    n = int(d * SR)
    t = np.arange(n) / SR
    rise = sweep_lowpass(saw_bl(110, n, 20) + saw_bl(220.6, n, 20) * 0.5, 300, 6500, 20) * np.minimum(1, t / 2.2) ** 2
    rise *= np.where(t < 2.4, 1, np.exp(-(t - 2.4) * 6)) * 0.35
    parts = [(rise, 0, 1), (_whoosh(2.4, 300, 5000, 0.35, 1.0), 0, 1)]
    for i, n_ in enumerate(["C5", "E5", "G5", "C6", "E6", "G6", "C7"]):
        parts.append((pluck(n_, 1.2, 1.0, 1.0), 2.2 + i * 0.07, 0.45))
    parts.append((pad(["C4", "G4", "C5", "E5", "G5"], 1.8, 0.05, 1.2), 2.35, 0.55))
    parts.append((bell("C6", 2.0, 1.4), 2.4, 0.5))
    parts.append((_sparkle(1.5, "C6", 16, 1.0, 2.2, 0.22), 2.4, 1))
    parts.append((_thud(0.5, 60, 0.7), 2.35, 1))
    return _mix(d + 0.4, parts)


def xp_tick():
    return _mix(0.25, [(bell("A6", 0.2, 6), 0, 0.35)])


# ── battle ─────────────────────────────────────────────────────────────────
def hit_light():
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    snap = highpass(noise(n), 1500) * np.exp(-t / 0.025)
    return _mix(0.2, [(snap, 0, 0.7), (_thud(0.15, 150, 0.7), 0, 1)])


def hit_heavy():
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    crack = highpass(noise(n), 900) * np.exp(-t / 0.05)
    return _mix(0.5, [(crack, 0, 0.7), (_thud(0.4, 62, 1.0), 0, 1)])


def hit_crit():
    parts = [(hit_heavy(), 0, 1), (bell("A6", 0.5, 4), 0.01, 0.3), (bell("E7", 0.4, 6), 0.03, 0.2)]
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    parts.append((highpass(noise(n), 4000) * np.exp(-t / 0.03), 0, 0.5))
    return _mix(0.7, parts)


def miss():
    return _mix(0.4, [(_whoosh(0.3, 3000, 700, 0.45, 1.8), 0, 1)])


def faint():
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    f = 440 * np.exp(-t * 1.5)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.5)
    x += 0.4 * np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR) * np.exp(-t * 4)
    return _mix(1.1, [(fade(x, 0.005, 0.1), 0, 0.5), (_thud(0.4, 55, 0.5), 0.6, 1)])


def heal():
    parts = []
    for i, n_ in enumerate(["G4", "C5", "E5", "G5", "C6", "E6"]):
        parts.append((pluck(n_, 1.0, 1.05, 1.5), i * 0.07, 0.4))
    parts.append((pad(["C5", "E5", "G5"], 1.1, 0.12, 0.7), 0.1, 0.2))
    parts.append((_sparkle(1.0, "G6", 8, 0.5, 3, 0.18), 0.2, 1))
    return _mix(1.5, parts)


def buff():
    parts = [(marimba(n_, 0.5), i * 0.07, 0.5) for i, n_ in enumerate(["E5", "G5", "B5", "E6"])]
    parts.append((_whoosh(0.35, 600, 3500, 0.25), 0, 1))
    return _mix(0.8, parts)


def debuff():
    parts = [(marimba(n_, 0.5), i * 0.09, 0.5) for i, n_ in enumerate(["B4", "G4", "E4", "B3"])]
    parts.append((_whoosh(0.4, 2500, 300, 0.25), 0, 1))
    return _mix(0.9, parts)


def turn_start():
    return _mix(0.4, [(bell("C6", 0.4, 5), 0, 0.35), (bell("G6", 0.35, 6), 0.06, 0.25)])


def victory():
    # Bright short fanfare, C major: C-E-G-C, pause, G-C-E-G-C^ with a big chord.
    parts = []
    for n_, t, d in [("C5", 0, .16), ("E5", .16, .16), ("G5", .32, .16), ("C6", .48, .5)]:
        parts.append((horn(n_, d + .2, 0.02, 0.15), t, 0.55))
        parts.append((pluck(n_, 0.8), t, 0.3))
    for n_, t in [("G5", 1.05), ("C6", 1.25), ("E6", 1.45), ("G6", 1.65)]:
        parts.append((pluck(n_, 1.4, 1.0, 1.0), t, 0.4))
    chord = pad(["C4", "G4", "C5", "E5", "G5", "C6"], 2.0, 0.04, 1.0)
    parts.append((chord, 1.65, 0.7))
    parts.append((horn("C5", 2.0, 0.04, 0.8), 1.65, 0.5))
    parts.append((horn("G5", 2.0, 0.04, 0.8), 1.65, 0.4))
    parts.append((taiko(1.0, 65), 0, 0.6))
    parts.append((taiko(1.2, 65), 1.65, 0.7))
    parts.append((_sparkle(1.4, "C6", 12, 0.9, 2.2, 0.22), 1.65, 1))
    return _mix(3.9, parts)


def defeat():
    # Soft, not cruel: A minor, slow sinking line and a quiet low chord.
    parts = []
    for n_, t in [("E5", 0), ("D5", .45), ("C5", .9), ("A4", 1.4)]:
        parts.append((cello(n_, 0.9, 0.05, 0.3), t, 0.55))
        parts.append((pluck(n_, 1.2, .9, 1.2), t, 0.3))
    parts.append((pad(["A2", "E3", "A3", "C4"], 2.4, 0.2, 1.3), 1.4, 0.7))
    parts.append((taiko(1.2, 48), 1.4, 0.55))
    return _mix(3.8, parts)


# ── catching & hatching ────────────────────────────────────────────────────
def catch_throw():
    return _mix(0.5, [(_whoosh(0.35, 400, 4200, 0.45, 1.2), 0, 1), (woodblock("A5", 0.1), 0.3, 0.3)])


def catch_shake():
    parts = [(woodblock("D4", 0.15), 0, 0.7), (_thud(0.12, 140, 0.4), 0, 1),
             (woodblock("F4", 0.12), 0.1, 0.5)]
    return _mix(0.3, parts)


def catch_success():
    parts = []
    for i, n_ in enumerate(["C5", "E5", "G5", "C6"]):
        parts.append((marimba(n_, 0.6), i * 0.1, 0.5))
    parts.append((bell("C6", 1.4, 1.8), 0.4, 0.5))
    parts.append((bell("G6", 1.4, 2.0), 0.45, 0.3))
    parts.append((pad(["C4", "E4", "G4", "C5"], 1.2, 0.05, 0.8), 0.4, 0.4))
    parts.append((_sparkle(1.0, "C6", 10, 0.7, 2.6, 0.2), 0.45, 1))
    return _mix(2.0, parts)


def catch_fail():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    pop = highpass(noise(n), 800) * np.exp(-t / 0.04)
    parts = [(pop, 0, 0.6), (_thud(0.2, 100, 0.6), 0, 1)]
    for i, n_ in enumerate(["E4", "D4", "B3"]):
        parts.append((marimba(n_, 0.4), 0.12 + i * 0.11, 0.45))
    return _mix(0.8, parts)


def egg_crack():
    out = np.zeros(int(0.9 * SR))
    for t, f in [(0.0, 3200), (0.18, 2600), (0.33, 3600), (0.62, 2800)]:
        n = int(0.05 * SR)
        k = bandpass(noise(n), f, 3) * np.exp(-np.arange(n) / SR / 0.012) * 3
        i = int(t * SR)
        out[i:i + n] += k
        out[i:i + n] += _thud(0.05, 260, 0.3)[:n]
    return out


def hatch():
    parts = [(egg_crack(), 0, 0.9)]
    for i, n_ in enumerate(["G5", "C6", "E6", "G6"]):
        parts.append((pluck(n_, 1.0, 1.0, 1.4), 0.9 + i * 0.08, 0.45))
    parts.append((bell("C6", 1.5, 1.8), 1.0, 0.45))
    parts.append((_sparkle(1.2, "E6", 12, 0.9, 2.4, 0.2), 1.0, 1))
    return _mix(2.5, parts)


# ── monster voices (formant synthesis; pitch + vowel set the "species" feel) ─
def _cry(dur, f_start, f_end, vowel, wobble=0.0, growl=0.0, gain=1.0, attack=0.02, release=0.12):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = np.geomspace(f_start, f_end, n)
    f = f * (1 + wobble * np.sin(2 * np.pi * 7 * t))
    src = saw_bl(f, n, 16)
    if growl:
        src *= (1 - growl) + growl * np.abs(np.sin(np.pi * 38 * t))
    v = {"a": [(750, 6, 1.0), (1150, 6, 0.6), (2600, 6, 0.25)],
         "o": [(450, 6, 1.0), (850, 6, 0.5), (2500, 6, 0.15)],
         "e": [(500, 6, 1.0), (1850, 6, 0.55), (2600, 6, 0.25)],
         "i": [(300, 6, 1.0), (2300, 6, 0.6), (3000, 6, 0.3)],
         "u": [(320, 6, 1.0), (800, 6, 0.3), (2500, 6, 0.1)]}[vowel]
    x = formant(src, v)
    x += 0.04 * highpass(noise(n), 2500) * np.sin(np.pi * np.minimum(1, t / dur))
    x *= adsr(n, attack, 0.08, 0.8, release)
    return x / (np.max(np.abs(x)) + 1e-9) * 0.8 * gain


def cry_small():
    # Chirpy two-note "pip-pii".
    a = _cry(0.12, 700, 950, "i", 0.01, 0, 1, 0.01, 0.04)
    b = _cry(0.2, 900, 1250, "e", 0.015, 0, 1, 0.01, 0.08)
    return _mix(0.45, [(a, 0, 0.7), (b, 0.15, 0.7)])


def cry_mid():
    a = _cry(0.35, 330, 460, "a", 0.012, 0.15, 1, 0.03, 0.14)
    return _mix(0.5, [(a, 0, 0.8)])


def cry_large():
    a = _cry(0.6, 160, 110, "o", 0.01, 0.35, 1, 0.05, 0.25)
    return _mix(0.8, [(a, 0, 0.9), (lowpass(noise(int(0.5 * SR)), 400) * expdecay(int(0.5 * SR), 0.2) * 0.15, 0, 1)])


def cry_roar():
    n = int(1.0 * SR)
    a = _cry(1.0, 120, 70, "a", 0.02, 0.6, 1, 0.08, 0.3)
    t = np.arange(n) / SR
    breath = bandpass(noise(n), 1400, 0.8) * np.sin(np.pi * t) * 0.25
    return _mix(1.2, [(a, 0, 0.85), (breath, 0.05, 1)])


# name -> (function, file extension kind)
ALL = {
    "ui_open": ui_open, "ui_close": ui_close, "ui_tab": ui_tab, "coin": coin, "coins_big": coins_big,
    "message": message,
    "build_start": build_start, "build_done": build_done, "upgrade": upgrade, "remove": remove,
    "levelup": levelup, "evolve": evolve, "xp_tick": xp_tick,
    "hit_light": hit_light, "hit_heavy": hit_heavy, "hit_crit": hit_crit, "miss": miss, "faint": faint,
    "heal": heal, "buff": buff, "debuff": debuff, "turn_start": turn_start,
    "victory": victory, "defeat": defeat,
    "catch_throw": catch_throw, "catch_shake": catch_shake, "catch_success": catch_success,
    "catch_fail": catch_fail, "egg_crack": egg_crack, "hatch": hatch,
    "cry_small": cry_small, "cry_mid": cry_mid, "cry_large": cry_large, "cry_roar": cry_roar,
}
