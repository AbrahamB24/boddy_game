"""Third SFX pass (2026-11-30, user feedback): "einige Töne klingen blechern oder zu
hoch aufgedreht" and "eine Niederlage soll nicht aus zwei oder drei einzelnen Teilen
sein, sondern ein zusammenhängender Sound".

Rules for everything in this file:
  * ONE gesture per cue: a tone that glides, a chord that swells or sags. Layers
    start together or overlap, nothing is laid end to end as separate notes.
  * Warm, not shiny: saw/sine voices through low-passes, no bells above ~A6, no
    bright noise bursts. build_sfx.py also low-passes every clip at 9 kHz.
  * Overrides same-named cues from sfx.py / sfx2.py and replaces the six oldest UI
    clips (tap, place, success, collect, fanfare, deny), which were the original
    shrill square-wave beeps.
"""
import numpy as np
from synth import *
from sfx import _mix, _whoosh, _thud
from sfx2 import _crackle, _glide, _blip, _rumble


# ── building blocks ────────────────────────────────────────────────────────
def _tone(f0, f1, dur, harms=(1, .4, .2, .1), shape=1.0, attack=.01, tau=None, lp=5500, gain=1.0, vib=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = glide_curve(f0, f1, n, shape)
    if vib:
        f = f * (1 + vib * np.sin(2 * np.pi * 5 * t))
    x = harmonic_tone(f, n, harms)
    env = np.minimum(1, t / attack) * (np.exp(-t / tau) if tau else 1.0)
    return fade(lowpass(x * env, lp, 2), 0, 0.03) * gain


def _bloom(notes, dur, attack=.2, tau=.8, harms=(1, .3, .12), bend=0.0, detune=.003, lp=4500, gain=1.0):
    """A chord that fades in and rings out: one swell, no onset per note."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.minimum(1, t / attack) * np.exp(-np.maximum(0, t - attack) / tau)
    out = np.zeros(n)
    for nt in notes:
        f0 = hz(nt)
        for d in (-detune, 0, detune):
            f = f0 * (1 + d) * 2 ** ((bend * np.minimum(1, t / dur)) / 12)
            out += harmonic_tone(f, n, harms)
    out = lowpass(out * env / (len(notes) * 1.6), lp, 2)
    return fade(out, 0, 0.04) * gain


def _scoop_chord(notes, dur, semis=-3.0, t_scoop=.14, attack=.05, hold=.3, tau=.9, lp=3200, gain=1.0):
    """Brass-like chord: every note scoops up into pitch, holds, rings out."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    bend = semis * (1 - np.minimum(1, t / t_scoop)) ** 2
    out = np.zeros(n)
    for nt in notes:
        f = hz(nt) * 2 ** (bend / 12)
        out += saw_bl(f, n, 14) + 0.5 * saw_bl(f * 1.004, n, 14)
    out = lowpass(out * swell_env(n, attack, hold, tau) / (len(notes) * 1.8), lp, 2)
    return fade(out, 0, 0.05) * gain


def _sag_chord(notes, dur, drop=2.5, t0=.6, t1=2.3, attack=.15, hold=.4, tau=1.0, lp0=1700, lp1=480, gain=1.0):
    """The opposite: a chord that holds, then sags in pitch while the filter closes."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = np.clip((t - t0) / (t1 - t0), 0, 1)
    u = u * u * (3 - 2 * u)  # smoothstep: no kink where the sag starts
    out = np.zeros(n)
    for nt in notes:
        f = hz(nt) * 2 ** (-drop * u / 12)
        out += saw_bl(f, n, 12) + 0.5 * saw_bl(f * 1.005, n, 12)
    out = out * swell_env(n, attack, hold, tau) / (len(notes) * 1.8)
    out = lowpass_sweep(out, lp0, lp1, steps=12)
    return fade(out, 0, 0.05) * gain


def _soft_hit(f=70, dur=.5, gain=1.0):
    return _thud(dur, f, gain)


# ── the six oldest UI clips, re-made warm and quiet ────────────────────────
def tap():
    return _mix(0.08, [(woodblock("A5", 0.07), 0, 0.7), (lowpass(noise(int(.02 * SR)), 2500, 1) * expdecay(int(.02 * SR), .005), 0, 0.5)])


def place():
    return _mix(0.2, [(_thud(0.16, 105, 0.9), 0, 1), (woodblock("G4", 0.12), 0, 0.5)])


def success():
    return _mix(0.5, [(marimba("C5", 0.45), 0, 0.6), (marimba("G5", 0.45), 0, 0.45)])


def collect():
    return _mix(0.45, [(marimba("G5", 0.4), 0, 0.5), (marimba("D6", 0.4), 0, 0.35), (marimba("G4", 0.4), 0, 0.3)])


def fanfare():
    return _scoop_chord(["C4", "G4", "C5", "E5"], 0.9, -2.5, .1, .03, .12, .3, 3000)


def deny():
    return _mix(0.3, [(_tone(230, 150, 0.22, (1, .25), tau=.12, lp=1500), 0, 0.9), (_thud(0.16, 80, 0.5), 0, 1)])


# ── single bells / pings: strike once, all partials together ───────────────
def coin():
    return _mix(0.7, [(bell("A5", 0.6, 6.5), 0, 0.5), (bell("E6", 0.6, 7), 0, 0.35)])


def coins_big():
    parts = [(bell(n_, 0.5, 6), t, 0.3) for n_, t in [("A5", 0), ("E6", .02), ("C6", .045), ("G5", .07), ("E6", .09)]]
    return _mix(0.9, parts)


def message():
    return _mix(0.7, [(pluck("G5", 0.6, .9, 3), 0, 0.5), (pluck("D6", 0.6, .8, 3.5), 0, 0.35)])


def turn_start():
    return _mix(0.5, [(bell("C6", 0.45, 6), 0, 0.3), (bell("G5", 0.45, 6), 0, 0.22)])


def xp_tick():
    return _mix(0.25, [(bell("A5", 0.2, 9), 0, 0.4)])


# ── results: one continuous sound each ─────────────────────────────────────
def victory():
    """A brass chord that scoops up into pitch, holds and rings out, with one big drum
    and a soft cymbal wash under it (all start together)."""
    n = int(3.2 * SR)
    wash = bandpass(noise(n), 3500, 0.7) * swell_env(n, .25, .1, .6) * 0.12
    return _mix(3.4, [(_scoop_chord(["G3", "C4", "E4", "G4", "C5", "E5"], 3.2, -3, .16, .07, .5, .95, 3300), 0, 1),
                      (taiko(1.2, 64), 0, 0.7), (wash, 0, 1)])


def defeat():
    """A single sigh: a low chord that holds, then sags in pitch while the sound
    darkens and fades. One sound, no separate notes."""
    return _mix(3.6, [(_sag_chord(["A2", "E3", "A3", "C4", "E4"], 3.4, 2.8, .5, 2.6, .18, .5, 1.1, 1600, 420), 0, 1),
                      (_thud(0.7, 46, 0.5), 0, 1)])


def faint():
    n = int(1.0 * SR)
    return _mix(1.0, [(_tone(440, 95, 0.95, (1, .4, .15), shape=0.8, tau=.4, lp=2500), 0, 0.9), (_thud(0.4, 55, 0.7), 0, 1)])


def catch_fail():
    n = int(0.06 * SR)
    return _mix(0.7, [(lowpass(noise(n), 3000, 1) * expdecay(n, .015), 0, 0.5),
                      (_tone(720, 200, 0.6, (1, .3), shape=.7, tau=.22, lp=2800), 0, 0.9)])


def catch_success():
    return _mix(2.0, [(_scoop_chord(["C5", "E5", "G5", "C6"], 1.9, -2, .1, .03, .25, .7, 4200), 0, 1),
                      (_tone(500, 1500, 0.5, (1, .2), shape=1.4, tau=.3, lp=3500), 0, 0.35)])


def hatch():
    """The shell crumbles while a chord swells out of the cracking: one event."""
    return _mix(2.6, [(_crackle(1.0, 80, 1200, 6000, .5, 71), 0, 0.9),
                      (_bloom(["C5", "E5", "G5", "C6"], 2.4, attack=.7, tau=.9, lp=4200), 0.1, 1)])


def egg_crack():
    return _mix(0.7, [(_crackle(0.65, 70, 1500, 6500, .3, 73), 0, 1), (_thud(0.1, 200, 0.3), 0, 1)])


def levelup():
    return _mix(2.2, [(_tone(523, 1047, 0.7, (1, .3, .12), shape=.8, attack=.05, tau=.6, lp=4500), 0, 0.5),
                      (_bloom(["C5", "E5", "G5", "C6"], 2.1, attack=.35, tau=.9, lp=4500), 0.1, 1)])


def evolve():
    n = int(2.6 * SR)
    t = np.arange(n) / SR
    rise = bandpass(noise(n), 1400, 0.6) * (t / 2.6) ** 2 * 0.3
    return _mix(3.8, [(rise, 0, 1),
                      (_tone(110, 1760, 2.4, (1, .5, .25), shape=1.8, attack=.2, lp=4500, gain=0.5), 0, 1),
                      (_bloom(["C4", "G4", "C5", "E5", "G5"], 3.0, attack=.5, tau=1.1, lp=4500), 1.7, 1),
                      (_thud(0.7, 52, 0.8), 2.2, 1)])


def upgrade():
    return _mix(1.4, [(_tone(330, 990, 0.4, (1, .3), shape=1.0, attack=.03, tau=.4, lp=4500), 0, 0.5),
                      (_bloom(["G4", "C5", "E5"], 1.3, attack=.15, tau=.6, lp=4500), 0.05, 1)])


def build_start():
    return _mix(0.4, [(woodblock("G3", 0.25), 0, 0.9), (_thud(0.25, 115, 0.8), 0, 1)])


def build_done():
    return _mix(1.5, [(woodblock("G3", 0.2), 0, 0.8), (_thud(0.2, 115, 0.6), 0, 1),
                      (_bloom(["C5", "E5", "G5"], 1.4, attack=.12, tau=.55, lp=4300), 0.04, 0.9)])


def remove():
    n = int(0.5 * SR)
    crumble = lowpass(highpass(noise(n), 400), 4500, 1) * expdecay(n, 0.09) * 0.4
    return _mix(0.55, [(_thud(0.3, 55, 0.9), 0, 1), (crumble, 0, 1)])


# ── fight cues that used to be two or three notes ──────────────────────────
def hit_crit():
    n = int(0.08 * SR)
    snap = lowpass(highpass(noise(n), 1500), 6500, 1) * expdecay(n, .02)
    return _mix(0.5, [(_thud(0.4, 62, 1.0), 0, 1), (snap, 0, 0.8), (_tone(900, 600, 0.3, (1, .2), tau=.1, lp=3000), 0, 0.3)])


def buff():
    return _mix(0.8, [(_tone(330, 880, 0.55, (1, .35, .15), shape=1.0, attack=.04, tau=.35, lp=4000), 0, 0.8),
                      (_whoosh(0.4, 500, 3200, 0.2), 0, 1)])


def debuff():
    return _mix(0.9, [(_tone(620, 150, 0.7, (1, .3), shape=.8, attack=.03, tau=.3, lp=3000), 0, 0.8),
                      (_whoosh(0.5, 2200, 250, 0.2), 0, 1)])


def heal():
    return _bloom(["G4", "C5", "E5", "G5"], 1.7, attack=.45, tau=.7, bend=1.0, lp=4200)


def effective():
    return _mix(0.6, [(_tone(420, 1250, 0.3, (1, .3, .1), shape=1.0, attack=.02, tau=.25, lp=4000), 0, 0.8),
                      (_bloom(["G5", "D6"], 0.55, attack=.08, tau=.25, lp=4500), 0.05, 0.5)])


def resisted():
    return _mix(0.4, [(_tone(250, 115, 0.3, (1, .2), tau=.14, lp=1200), 0, 0.9), (_thud(0.18, 80, 0.6), 0, 1)])


def drain():
    n = int(0.5 * SR)
    return _mix(0.7, [(_whoosh(0.45, 3500, 250, 0.35, 1.1), 0, 1), (_tone(180, 420, 0.35, (1, .3), tau=.2, lp=1800), 0, 0.5)])


def status_sleep():
    return _mix(1.5, [(_tone(660, 330, 1.3, (1, .3), shape=.9, attack=.2, tau=.6, lp=2200, vib=0.012), 0, 0.7),
                      (_bloom(["C4", "E4", "G4"], 1.4, attack=.3, tau=.6, lp=1800), 0, 0.5)])


def status_poison():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    f = glide_curve(150, 260, n)
    x = harmonic_tone(f, n, (1, .5, .25)) * (0.55 + 0.45 * np.sin(2 * np.pi * 15 * t)) * np.exp(-t / .5)
    bub = lowpass(noise(n), 900, 2) * (0.5 + 0.5 * np.sin(2 * np.pi * 11 * t)) * np.exp(-t / .4) * 0.3
    return _mix(0.9, [(fade(lowpass(x, 1500, 2), 0, .03), 0, 0.8), (bub, 0, 1)])


def debuff_slow():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    rate = np.cumsum(np.geomspace(18, 3, n)) / SR
    x = harmonic_tone(glide_curve(700, 110, n), n, (1, .3)) * (0.5 + 0.5 * np.sin(2 * np.pi * rate)) * np.exp(-t / .6)
    return _mix(0.9, [(fade(lowpass(x, 2500, 2), 0, .03), 0, 0.8), (_whoosh(0.7, 2500, 150, 0.15), 0, 1)])


def debuff_attack():
    return _tone(520, 170, 0.6, (1, .3, .1), shape=.8, attack=.03, tau=.3, lp=2200)


def debuff_regress():
    n = int(0.8 * SR)
    t = np.arange(n) / SR
    f = 150 * np.exp(np.log(1300 / 150) * np.sin(np.pi * t / 0.8) ** 1.2)  # up and back down, one voice
    x = harmonic_tone(f, n, (1, .3)) * np.sin(np.pi * np.minimum(1, t / .8)) ** .6
    return fade(lowpass(x, 3000, 2), 0, .04)


def buff_armor():
    n = int(0.1 * SR)
    clink = lowpass(highpass(noise(n), 3000), 7000, 1) * expdecay(n, 0.02)
    return _mix(1.0, [(bell("C5", 0.9, 4), 0, 0.5), (bell("G5", 0.8, 5), 0, 0.25), (clink, 0, 0.35),
                      (_bloom(["C4", "G4"], 0.9, attack=.05, tau=.3, lp=2500), 0, 0.4)])


def buff_haste():
    return _mix(0.6, [(_tone(380, 1500, 0.35, (1, .3), shape=1.2, attack=.03, tau=.25, lp=4000), 0, 0.8),
                      (_whoosh(0.35, 500, 5000, 0.25), 0, 1)])


def regen_tick():
    return _bloom(["G4", "D5"], 0.7, attack=.15, tau=.3, bend=.6, lp=3500, gain=0.9)


def item_use():
    return _mix(0.55, [(_tone(600, 1400, 0.12, (1, .2), tau=.08, lp=3500), 0, 0.6),
                       (_bloom(["C5", "G5"], 0.5, attack=.08, tau=.2, lp=4000), 0.03, 0.6)])


def status_frost():
    return _mix(0.9, [(_whoosh(0.5, 4500, 1200, 0.3, 1.4), 0, 1), (_bloom(["E5", "B5"], 0.8, attack=.15, tau=.35, lp=3500), 0, 0.5)])


def status_freeze():
    return _mix(1.1, [(_crackle(0.2, 200, 2500, 7500, 0.07, 33), 0, 0.8), (_bloom(["A4", "E5"], 1.0, attack=.03, tau=.5, lp=3000), 0, 0.5),
                      (_thud(0.25, 90, 0.5), 0, 1)])


def status_dazzled():
    n = int(0.15 * SR)
    flash = lowpass(highpass(noise(n), 3500), 8000, 1) * expdecay(n, 0.04)
    return _mix(0.8, [(_whoosh(0.2, 1200, 6000, 0.35, 1.6), 0, 1), (flash, 0.05, 0.4), (_bloom(["E5", "B5"], 0.7, attack=.05, tau=.3, lp=3800), 0.05, 0.5)])


def impact_ice():
    return _mix(0.45, [(_crackle(0.25, 170, 3000, 8000, 0.08, 23), 0, 0.8), (_bloom(["G5", "C6"], 0.4, attack=.01, tau=.12, lp=4500), 0, 0.5)])


def impact_light():
    return _mix(0.5, [(_bloom(["E5", "B5"], 0.45, attack=.01, tau=.15, lp=4500), 0, 0.6), (_whoosh(0.2, 1500, 6000, 0.3, 1.5), 0, 1)])


def battle_start():
    """One swelling gesture: low brass chord and a drum roll build together to the peak."""
    n = int(2.0 * SR)
    t = np.arange(n) / SR
    rise = bandpass(noise(n), 1200, 0.6) * (t / 2.0) ** 2 * 0.25
    roll = np.zeros(n)
    for i, tt in enumerate(np.geomspace(0.05, 1.7, 22)):
        k = int(tt * SR)
        h = taiko(0.25, 70 + 4 * (i % 3))
        roll[k:k + len(h)] += h[:n - k] * (0.25 + 0.75 * tt / 1.7)
    return _mix(2.2, [(rise, 0, 1), (roll, 0, 0.6),
                      (_scoop_chord(["D3", "A3", "D4", "F#4"], 2.1, -2, .25, .45, .5, .5, 2200), 0.1, 0.8),
                      (taiko(1.0, 56), 1.75, 0.9)])


def ice_attack():
    return _mix(0.95, [(_whoosh(0.5, 1200, 4000, 0.4, 1.4), 0, 1), (_crackle(0.5, 150, 1500, 5000, 0.25, 11), 0.15, 0.6),
                       (_tone(2200, 900, 0.3, (1, .2), tau=.1, lp=3500, gain=0.25), 0.3, 1)])


OVERRIDES = {n: f for n, f in globals().items() if callable(f) and not n.startswith("_") and f.__module__ == __name__}
