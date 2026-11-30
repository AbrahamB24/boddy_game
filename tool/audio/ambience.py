"""Quiet world loops: wind and birds by day, wind and crickets by night.

Not building sounds (those wait until a building is finished, user rule
2026-11-30). The hospital's own quiet loop is the only building one: a bubbling
pot and a few soft wind chimes, played only while its screen is open.

Each loop is seamless: the tail is cross-faded into the head.
    blender -b --python tool/audio/build_ambience.py
"""
import numpy as np
from synth import *


def _loop(x, seconds, xf=2.0):
    """x is longer than `seconds` by xf; fold the surplus onto the start."""
    n = int(seconds * SR)
    k = int(xf * SR)
    head, tail = x[:k].copy(), x[n:n + k].copy()
    w = np.linspace(0, 1, k)
    out = x[:n].copy()
    out[:k] = head * w + tail * (1 - w)
    return out


def _wind(n, level=1.0, fc=650, depth=0.45, rate=0.11):
    t = np.arange(n) / SR
    x = lowpass(pink(n), fc, 2)
    slow = 1 - depth + depth * (0.5 + 0.5 * np.sin(2 * np.pi * rate * t + 1.3)) * (0.6 + 0.4 * np.sin(2 * np.pi * rate * 0.37 * t))
    return x * slow * level


def _chirp(f0, f1, dur, gain=1.0, vib=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = np.geomspace(f0, f1, n) * (1 + vib * np.sin(2 * np.pi * 40 * t))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.25 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return x * np.sin(np.pi * t / dur) ** 1.4 * gain


def amb_day(seconds=40, seed=11):
    r = np.random.default_rng(seed)
    n = int((seconds + 2) * SR)
    x = _wind(n, 1.0, 600) * 0.5
    x += highpass(lowpass(pink(n), 3200, 1), 1200, 1) * 0.04 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.08 * np.arange(n) / SR))  # leaves
    for _ in range(int(seconds * 0.5)):  # a bird call roughly every two seconds
        t0 = r.uniform(0, seconds)
        f = r.uniform(2300, 3600)
        phrase = np.zeros(int(0.5 * SR))
        for k in range(int(r.integers(2, 5))):
            c = _chirp(f * r.uniform(.9, 1.1), f * r.uniform(1.15, 1.5), r.uniform(.05, .09), 0.5, 0.01)
            j = int(k * r.uniform(.09, .13) * SR)
            phrase[j:j + len(c)] += c[:len(phrase) - j]
        i = int(t0 * SR)
        x[i:i + len(phrase)] += lowpass(phrase, 5200, 2) * 0.09 * r.uniform(.5, 1)
    return _loop(x, seconds)


def amb_night(seconds=40, seed=12):
    r = np.random.default_rng(seed)
    n = int((seconds + 2) * SR)
    t = np.arange(n) / SR
    x = _wind(n, 1.0, 420, 0.5, 0.08) * 0.38
    # crickets: soft pulsed tone bursts around 3.4 kHz, a few voices out of phase
    cr = np.zeros(n)
    for v in range(3):
        f = 3300 + 130 * v
        gate = (np.sin(2 * np.pi * (13 + 1.3 * v) * t + v) > 0.35).astype(float)
        burst = (np.sin(2 * np.pi * (0.45 + 0.07 * v) * t + 2 * v) > 0.1).astype(float)
        cr += np.sin(2 * np.pi * f * t) * gate * burst
    x += lowpass(cr, 4200, 2) * 0.018
    return _loop(x, seconds)


def amb_hospital(seconds=30, seed=13):
    """A pot bubbling quietly and now and then a soft chime."""
    r = np.random.default_rng(seed)
    n = int((seconds + 2) * SR)
    x = lowpass(pink(n), 380, 2) * 0.12
    for _ in range(int(seconds * 3)):
        t0 = r.uniform(0, seconds)
        f0 = r.uniform(180, 420)
        b = np.sin(2 * np.pi * np.cumsum(np.geomspace(f0, f0 * r.uniform(1.6, 2.4), int(0.07 * SR))) / SR)
        b *= np.exp(-np.arange(len(b)) / SR / 0.025)
        i = int(t0 * SR)
        x[i:i + len(b)] += b * r.uniform(.04, .1)
    pent = ["C6", "D6", "E6", "G6", "A6"]
    for _ in range(int(seconds / 6)):
        i = int(r.uniform(0, seconds) * SR)
        c = bell(pent[int(r.integers(0, 5))], 2.0, 1.4)
        x[i:i + len(c)] += c[:n - i] * 0.04
    return _loop(x, seconds)


ALL = {"amb_day": amb_day, "amb_night": amb_night, "amb_hospital": amb_hospital}
