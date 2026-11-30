"""Fourth SFX pass (2026-11-30): the event sounds that were missing, in the same
one-gesture, warm style as sfx3.py (see its docstring for the rules).

Building sounds are NOT made here on purpose (user rule 2026-11-30): a building's
sounds are created when that building is finished. Only the hospital (healing_hut)
is finished so far, so it is the only building with sounds (hospital_*).
"""
import numpy as np
from synth import *
from sfx import _mix, _whoosh, _thud
from sfx2 import _crackle, _blip
from sfx3 import _tone, _bloom, _scoop_chord


def welcome():
    """Signed in / welcome back: a major-seventh chord blooming open."""
    return _bloom(["C5", "E5", "G5", "B5"], 1.8, attack=.35, tau=.9, bend=1.0, lp=4200)


def pvp_found():
    return _mix(1.1, [(_tone(440, 660, 0.45, (1, .3, .12), attack=.03, tau=.4, lp=3500), 0, 0.6),
                      (_bloom(["A4", "E5", "A5"], 1.0, attack=.08, tau=.45, lp=3800), 0, 0.8),
                      (taiko(0.8, 66), 0, 0.5)])


def energy_full():
    return _mix(1.0, [(_bloom(["C5", "G5"], 0.95, attack=.18, tau=.4, bend=.6, lp=3800), 0, 1),
                      (_tone(392, 523, 0.3, (1, .2), attack=.02, tau=.2, lp=3000, gain=0.4), 0, 1)])


def energy_empty():
    return _mix(0.5, [(_tone(220, 110, 0.4, (1, .25), tau=.18, lp=1200), 0, 0.9), (_thud(0.25, 70, 0.5), 0, 1)])


def page():
    """A screen change: a very soft air movement, nothing more."""
    return _whoosh(0.22, 500, 2000, 0.22, 1.0)


def paper():
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    rustle = bandpass(noise(n), 2800, 0.8) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 22 * t))) * np.sin(np.pi * t / 0.3) ** 1.5
    return lowpass(rustle, 5500, 2) * 0.5


def breed_start():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    b = _bloom(["F4", "A4", "C5"], 1.6, attack=.5, tau=.7, lp=2600)
    pulse = 0.72 + 0.28 * np.sin(2 * np.pi * 1.6 * t) * np.exp(-t / 1.0)
    return fade(b[:n] * pulse[:len(b)], 0, 0.05)


def research_done():
    return _mix(1.8, [(_tone(392, 784, 0.55, (1, .3, .1), shape=.9, attack=.04, tau=.4, lp=4200), 0, 0.5),
                      (_bloom(["G4", "B4", "D5", "G5"], 1.7, attack=.25, tau=.8, lp=4300), 0.05, 1)])


# ── hospital (healing_hut): the one finished building ──────────────────────
def hospital_start():
    """A treatment begins: low, gentle, a slow swell."""
    return _bloom(["F4", "A4", "C5"], 1.3, attack=.45, tau=.55, lp=2600, gain=0.9)


def hospital_done():
    """A monster is healed: bright but soft, rising a little."""
    return _mix(1.8, [(_bloom(["C5", "E5", "G5", "C6"], 1.7, attack=.12, tau=.8, bend=.7, lp=4300), 0, 1),
                      (bell("A5", 1.0, 5), 0.02, 0.18)])


def hospital_revive():
    """Back from K.O.: a warm thump and one long rising swell."""
    return _mix(2.4, [(_thud(0.4, 58, 0.5), 0, 1),
                      (_tone(196, 392, 0.9, (1, .3, .1), shape=1.1, attack=.1, tau=.7, lp=2800, gain=0.5), 0, 1),
                      (_bloom(["G4", "D5", "G5", "B5"], 2.3, attack=.7, tau=1.0, lp=4000), 0.2, 1)])


ALL = {n: f for n, f in globals().items() if callable(f) and not n.startswith("_") and f.__module__ == __name__}
