"""Monster voices and signature moves (2026-12-29, monster-moves pass).

Every monster gets its OWN voice and its own signature attack, built from its
body and its fantastic element (docs/monster_moves.md). Per monster:

    cry_<line>, cry_<line>_b   the call (detail page, entrance), two real takes
                               played round-robin by MonsterMoves.cry
    move_<line>_cast           windup + release of the signature attack, started
                               with the action (the shared element swing plays too)
    move_<line>_hit            the signature impact, layered on the shared hit
                               cues at the moment the blow lands

Rules (docs/audio.md, "Regeln aus dem Hör-Feedback"): one gesture per cue, warm
not shiny, no bells, no saturation; build_sfx.py adds the low-pass roof and the
level (-17 dB RMS, peak <= 0.8). Fights must not sound idyllic: no marimba,
flute or bells here.

Each function draws its noise from its OWN seeded generator, so adding or
reordering cues here never changes another clip.
"""
import numpy as np
from synth import *
from sfx import _mix, _thud, _cry


def _n(n, seed):
    return np.random.default_rng(seed).standard_normal(n)


def _env(n, a, tau):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / tau)


def _bandnoise(dur, fc, q, a, tau, seed):
    n = int(dur * SR)
    return fade(bandpass(_n(n, seed), fc, q) * _env(n, a, tau), 0, 0.01)


def _rumble_swell(dur, fc, seed, mod=9.0, depth=0.5, rise=0.6):
    """A low ground rumble that swells in over `rise` of its length and dies."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = lowpass(_n(n, seed), fc, 3)
    x *= (1 - depth) + depth * np.abs(np.sin(np.pi * mod * t))
    k = np.clip(t / (dur * rise), 0, 1)
    env = k * k * (3 - 2 * k) * np.where(t > dur * rise, np.exp(-(t - dur * rise) / (dur * 0.25)), 1.0)
    return fade(x * env / (np.max(np.abs(x)) + 1e-9), 0.002, 0.02)


def _grains(dur, density, lo, hi, decay, seed):
    """Sparse soft crackle (embers): short noise grains under a low-pass, not a hiss."""
    n = int(dur * SR)
    out = np.zeros(n)
    r = np.random.default_rng(seed)
    for _ in range(max(1, int(density * dur))):
        t = r.uniform(0, dur * 0.9)
        k = int(r.uniform(0.001, 0.005) * SR)
        b = r.standard_normal(k) * np.exp(-np.arange(k) / (k / 4))
        i = int(t * SR)
        m = min(k, n - i)
        out[i:i + m] += b[:m] * r.uniform(.3, 1) * np.exp(-t / decay)
    return highpass(lowpass(out, hi, 2), lo, 1)


def _snort(dur, seed, f=1100, gain=1.0):
    """One breath blown hard through the nostrils: a short, nasal noise puff."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = formant(_n(n, seed), [(f, 3, 1.0), (f * 2.1, 4, 0.35), (380, 2, 0.5)])
    env = np.minimum(1, t / 0.012) * np.exp(-t / (dur * 0.35))
    return fade(x * env / (np.max(np.abs(x * env)) + 1e-9), 0, 0.015) * gain


# ── Bull (cinderhawk): a volcano on its back ────────────────────────────────
# Voice: a hard snort and a deep, rough bellow with the volcano rumbling under it.
# Signature "Vulkanausbruch": it stamps, the crater swells with a rumble, lava
# bombs burst out with a deep whump and fly in a high arc; they land as a heavy
# lava splat that sizzles out.

def cry_bull():
    """Snort-snort, then a deep bellow that sinks; the volcano rumbles under it."""
    bellow = _cry(0.68, 128, 84, "o", 0.018, 0.42, 1, 0.05, 0.22)
    bellow = lowpass(bellow, 1800, 2)
    return _mix(0.88, [
        (_snort(0.13, 101, 1050), 0.0, 0.55),
        (_snort(0.15, 102, 950), 0.13, 0.65),
        (bellow, 0.18, 0.95),
        (_rumble_swell(0.7, 120, 103, mod=7, depth=0.4, rise=0.45), 0.16, 0.45),
    ])


def cry_bull_b():
    """Take B: a shorter, rising-then-falling low call, ending in one long exhale."""
    bellow = _cry(0.5, 102, 118, "u", 0.02, 0.5, 1, 0.04, 0.2)
    tail = _cry(0.3, 118, 80, "o", 0.015, 0.35, 1, 0.01, 0.2)
    voice = lowpass(np.concatenate([bellow[:int(0.46 * SR)], tail]), 1700, 2)
    return _mix(0.9, [
        (voice, 0.0, 0.95),
        (_rumble_swell(0.8, 110, 111, mod=6, depth=0.45, rise=0.5), 0.0, 0.45),
        (_snort(0.24, 112, 900), 0.64, 0.6),
    ])


def move_bull_cast():
    """Windup + release: the rumble swells (~0.1 s), the crater bursts with a deep
    whump, the lava bombs rush up and away with a dark roar and a few embers."""
    n_roar = int(0.42 * SR)
    t = np.arange(n_roar) / SR
    roar = sweep_lowpass(_n(n_roar, 121), 380, 1300, 12, 2)
    roar *= np.sin(np.pi * np.minimum(1, t / 0.42)) ** 1.4
    burst = _bandnoise(0.22, 420, 0.8, 0.004, 0.06, 122)
    return _mix(0.62, [
        (_rumble_swell(0.2, 95, 120, mod=11, depth=0.55, rise=0.65), 0.0, 0.8),
        (_thud(0.32, 50, 1.0), 0.10, 1.0),
        (burst, 0.10, 0.7),
        (roar / (np.max(np.abs(roar)) + 1e-9), 0.12, 0.42),
        (_grains(0.45, 45, 700, 3800, 0.3, 123), 0.13, 0.35),
    ])


def move_bull_hit():
    """The bomb lands: a heavy, wet lava splat with a sub thump, then a soft sizzle."""
    n = int(0.14 * SR)
    t = np.arange(n) / SR
    blob = np.sin(2 * np.pi * np.cumsum(np.geomspace(190, 62, n)) / SR) * np.exp(-t / 0.05)
    sizzle = _bandnoise(0.5, 2400, 1.3, 0.03, 0.18, 131) * 0.5
    return _mix(0.6, [
        (_bandnoise(0.2, 340, 0.7, 0.002, 0.045, 130), 0.0, 1.0),
        (_thud(0.3, 46, 1.0), 0.0, 0.9),
        (fade(blob, 0, 0.01), 0.005, 0.6),
        (sizzle, 0.05, 0.35),
        (_grains(0.45, 40, 900, 3600, 0.25, 132), 0.04, 0.3),
    ])


ALL = {n: f for n, f in globals().items() if callable(f) and not n.startswith("_") and f.__module__ == __name__}
