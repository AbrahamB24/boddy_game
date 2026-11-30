"""Four happy, loopable themes that share ONE tune.

The leitmotif (MOT, 4 bars) and its answer (ANS, 4 bars) come back in every
piece in a different costume, so the game has a musical identity:

    village — C major, 104 BPM  the tune, gentle: marimba, flute, harp-like plucks
    title   — D major,  88 BPM  the tune BROAD (every note twice as long) on horn
    wild    — G major, 120 BPM  the tune bouncy and syncopated, pizzicato feel
    battle  — Eb major, 152 BPM the tune as a charge: brass, power chords, galloping bass, big drums

Three more calm-rotation pieces for people who find the first three too cozy (user
2026-11-30): still no fight, but more drive and space.
    expedition — D major, 116 BPM  the tune as a march: snare, staccato strings, brass
    horizon    — A major,  96 BPM  the tune wide and cinematic: string swells, harp, timpani
    drift      — E lydian, 112 BPM the tune floating over pulsing sixteenth arpeggios

All major keys, bright timbres, no minor-key sections. Every piece is 40-64 bars
(1.5-2 min) in 8-bar sections that build: theme, contrast, tender, finale. Each
folds its reverb tail onto bar 1, so the loop point is gapless.
"""
import numpy as np
from functools import lru_cache
from synth import *

# C-major chords as (bass, voicing); transposed per piece by Score.shift.
CH = {
    "C": ("C2", ["C4", "E4", "G4"]), "Am": ("A1", ["A3", "C4", "E4"]), "F": ("F1", ["F3", "A3", "C4"]),
    "G": ("G1", ["G3", "B3", "D4"]), "Bb": ("Bb1", ["Bb3", "D4", "F4"]), "D": ("D2", ["D4", "F#4", "A4"]), "Dm": ("D2", ["D4", "F4", "A4"]), "Em": ("E2", ["E3", "G3", "B3"]),
}

# ── the tune ───────────────────────────────────────────────────────────────
# Flat (note, beats) lists in C major; every 4 beats is one bar.
MOT = [("G4", 1), ("C5", 1), ("E5", 1.5), ("D5", .5), ("C5", 1), ("D5", 1), ("E5", 2),
       ("G5", 1), ("E5", 1), ("C5", 1.5), ("D5", .5), ("E5", 1), ("D5", 1), ("C5", 2)]       # over C Am F G
ANS = [("G4", 1), ("C5", 1), ("E5", 1), ("G5", 1), ("A5", 1.5), ("G5", .5), ("E5", 2),
       ("F5", 1), ("A5", 1), ("G5", 1), ("E5", 1), ("D5", 2), ("D5", 1), ("B4", 1)]        # over C Am F G
# Contrast themes, 8 bars each. Village/title B over F C G Am F C Dm G:
VB = [("A5", 1.5), ("C6", .5), ("A5", 1), ("F5", 1), ("G5", 1.5), ("E5", .5), ("G5", 2),
      ("B5", 1), ("D6", 1), ("B5", 1), ("G5", 1), ("E5", 1.5), ("A5", .5), ("C6", 2),
      ("C6", 1), ("A5", 1), ("F5", 1), ("A5", 1), ("G5", 1), ("E5", 1), ("C5", 1), ("E5", 1),
      ("D5", 1), ("F5", 1), ("A5", 1), ("D6", 1), ("C6", 1), ("B5", 1), ("A5", 1), ("G5", 1)]
TB = [("C6", 2), ("A5", 1), ("F5", 1), ("G5", 2), ("E5", 2), ("B5", 2), ("G5", 2),
      ("E5", 1.5), ("A5", .5), ("C6", 2), ("C6", 2), ("A5", 2), ("G5", 2), ("E5", 1), ("C5", 1),
      ("D5", 1), ("F5", 1), ("A5", 1), ("D6", 1), ("C6", 1), ("B5", 1), ("G5", 2)]
WB = [("A5", .5), ("A5", .5), ("C6", 1), ("A5", 1), ("F5", 1), ("G5", .5), ("G5", .5), ("E5", 1), ("G5", 2),
      ("B5", .5), ("B5", .5), ("D6", 1), ("B5", 1), ("G5", 1), ("A5", .5), ("A5", .5), ("C6", 1), ("E6", 2),
      ("C6", .5), ("C6", .5), ("A5", 1), ("F5", 1), ("A5", 1), ("G5", .5), ("E5", .5), ("C5", 1), ("E5", 1), ("G5", 1),
      ("D5", .5), ("F5", .5), ("A5", 1), ("D6", 2), ("C6", 1), ("B5", 1), ("A5", 1), ("G5", 1)]
# Battle B over C G Am F C G Am G:
BB = [("E5", .5), ("G5", .5), ("C6", 1.5), ("G5", .5), ("E5", 1), ("D5", .5), ("G5", .5), ("B5", 1.5), ("G5", .5), ("D5", 1),
      ("E5", .5), ("A5", .5), ("C6", 1.5), ("B5", .5), ("A5", 1), ("F5", .5), ("A5", .5), ("C6", 1), ("A5", 1), ("F5", 1),
      ("E5", 1), ("G5", 1), ("C6", 1), ("E6", 1), ("D6", 1.5), ("B5", .5), ("G5", 2),
      ("A5", 1), ("C6", 1), ("E6", 1), ("C6", 1), ("D6", 1), ("C6", .5), ("B5", .5), ("G5", 2)]
# Tender interlude over Am F C G Am F G G:
VC = [("E5", 2), ("C5", 2), ("A4", 1), ("C5", 1), ("F5", 2), ("G5", 2), ("E5", 1), ("C5", 1), ("D5", 2), ("B4", 2),
      ("C5", 1), ("E5", 1), ("A5", 2), ("A5", 1), ("G5", 1), ("F5", 2), ("D5", 1), ("G5", 1), ("B5", 2), ("D6", 3), ("r", 1)]

AC = ["C", "Am", "F", "G"] * 2
CB = ["F", "C", "G", "Am", "F", "C", "Dm", "G"]
CBB = ["C", "G", "Am", "F", "C", "G", "Am", "G"]
CC = ["Am", "F", "C", "G", "Am", "F", "G", "G"]
CBROAD = ["C", "C", "Am", "Am", "F", "F", "G", "G"]


def aug(notes, k=2.0):
    return [(n, d * k) for n, d in notes]


def up(notes, st=12):
    return [(n if n == "r" else midi(n) + st, d) for n, d in notes]


def _beats(notes):
    return sum(d for _, d in notes)


for _m, _b in ((MOT, 16), (ANS, 16), (VB, 32), (TB, 32), (WB, 32), (BB, 32), (VC, 32)):
    assert abs(_beats(_m) - _b) < 1e-9, (_beats(_m), _b)


# ── cached instrument calls (the same note recurs thousands of times) ───────
@lru_cache(maxsize=None)
def c_pluck(n, d, bright=0.9, decay=1.6):
    return pluck(n, d, bright, decay)


@lru_cache(maxsize=None)
def c_marimba(n, d):
    return marimba(n, d)


@lru_cache(maxsize=None)
def c_bell(n, d, decay=2.4):
    return bell(n, d, decay)


@lru_cache(maxsize=None)
def c_bass(n, d, decay=1.8):
    return bass(n, d, decay)


@lru_cache(maxsize=None)
def c_wood(n, d=0.12):
    return woodblock(n, d)


@lru_cache(maxsize=None)
def c_pad(notes, dur, attack, release, detune=0.006, dark=2.5):
    return pad(list(notes), dur, attack, release, detune, dark)


@lru_cache(maxsize=None)
def c_kick(v):
    return kick(0.3, 130, 44, 0.12)


@lru_cache(maxsize=None)
def c_snare(v):
    return snare(0.22, 200)


@lru_cache(maxsize=None)
def c_hat(v, open_=False):
    return hat(0.07, open_)


@lru_cache(maxsize=None)
def c_shaker(v):
    return shaker(0.09)


@lru_cache(maxsize=None)
def c_taiko(v, f0=64, dur=0.9):
    return taiko(dur, f0)


@lru_cache(maxsize=None)
def c_crash(v):
    n = int(1.6 * SR)
    return lowpass(highpass(noise(n), 3500), 9000, 1) * expdecay(n, 0.55) * 0.3


@lru_cache(maxsize=None)
def c_chug(n, d):
    """Palm-muted power chord (root, fifth, octave): the engine of the battle piece."""
    m = int(d * SR)
    t = np.arange(m) / SR
    x = saw_bl(hz(n), m, 14) + 0.8 * saw_bl(hz(n + 7), m, 14) + 0.6 * saw_bl(hz(n + 12), m, 14)
    x = lowpass(x, 1900, 2) * np.exp(-t / (d * 0.6)) * np.minimum(1, t / 0.004)
    return fade(x, 0, 0.01) * 0.5


@lru_cache(maxsize=None)
def c_sawbass(n, d):
    m = int(d * SR)
    t = np.arange(m) / SR
    x = lowpass(saw_bl(hz(n), m, 10), 700, 2) * np.exp(-t / (d * 1.2)) * np.minimum(1, t / 0.004)
    return fade(x, 0, 0.01)


@lru_cache(maxsize=None)
def c_hit(notes, d):
    """Orchestral stab: a short, hard chord."""
    m = int(d * SR)
    t = np.arange(m) / SR
    x = sum(saw_bl(hz(n), m, 14) + 0.4 * saw_bl(hz(n) * 1.004, m, 14) for n in notes)
    x = lowpass(x, 3200, 2) * np.exp(-t / (d * 0.5)) * np.minimum(1, t / 0.006)
    return fade(x, 0, 0.02) / len(notes)


@lru_cache(maxsize=None)
def c_stac(n, d):
    """Staccato string note: the march engine of 'expedition'."""
    m = int(d * SR)
    t = np.arange(m) / SR
    x = saw_bl(hz(n), m, 10) + 0.5 * saw_bl(hz(n) * 1.004, m, 10)
    x = lowpass(x, 2600, 2) * np.exp(-t / (d * 0.5)) * np.minimum(1, t / 0.004)
    return fade(x, 0, 0.01) * 0.5


def lydian(notes):
    """C major -> C lydian: every F becomes F# (the bright raised fourth)."""
    out = []
    for n, d in notes:
        if isinstance(n, str) and n[0] == "F" and "#" not in n and n != "r":
            n = n.replace("F", "F#", 1)
        out.append((n, d))
    return out


def riser(sc, stem, bar, nbars, gain=0.4, fc=1600):
    n = int(nbars * 4 * sc.beat * SR)
    t = np.arange(n) / SR
    wash = bandpass(noise(n), fc, 0.6) * (t / t[-1]) ** 2.2
    sc.place(stem, wash, bar, 0, gain, 0.0, human=False)


class Score:
    def __init__(self, bpm, shift, swing=0.0):
        self.beat = 60.0 / bpm
        self.shift = shift
        self.swing = swing
        self.chords = []
        self.bars = 0
        self.length = 0
        self.stems = {}
        self.rng = np.random.default_rng(99)

    def section(self, chords):
        start = len(self.chords)
        self.chords += chords
        return start

    def done(self):
        self.bars = len(self.chords)
        self.length = self.bars * 4 * self.beat

    def stem(self, name):
        if name not in self.stems:
            t = Track(self.length)
            t.buf = t.buf.astype(np.float32)
            self.stems[name] = t
        return self.stems[name]

    def n(self, note):
        return midi(note) + self.shift

    def place(self, name, mono, bar, beat, gain=1.0, p=0.0, human=True):
        t = (bar * 4 + beat) * self.beat
        if self.swing and abs((beat * 2) % 2 - 1) < 1e-6:
            t += self.swing * self.beat
        if human:
            t += float(self.rng.uniform(-0.006, 0.006))
            gain *= float(self.rng.uniform(0.9, 1.0))
        self.stem(name).add(mono, max(0.0, t), gain, p, wrap=True)

    def melody(self, name, inst, notes, start_bar, gain=1.0, p=0.0, tail=0.25, offset=0.0, **kw):
        pos = offset
        for note, d in notes:
            if note != "r":
                x = inst(self.n(note), d * self.beat + tail, **kw)
                self.place(name, x, start_bar, pos, gain, p, human=False)
            pos += d

    def tones(self, ch):
        return [midi(t) + self.shift for t in CH[ch][1]]

    def root(self, ch):
        return midi(CH[ch][0]) + self.shift


def render(sc, mix, wet=0.3, rev_s=2.4, target_db=-23.0, drive=0.6, lp=11000):
    n0 = sc.stems[next(iter(sc.stems))].n
    dry = np.zeros((n0, 2), dtype=np.float32)
    send = np.zeros_like(dry)
    for name, trk in sc.stems.items():
        g, s = mix.get(name, (1.0, 0.3))
        dry += trk.buf * g
        send += trk.buf * (g * s)
        print(f"   stem {name:9} rms {lufs_ish(trk.buf) + 20 * np.log10(g):6.1f} dB")
    w = reverb(send.astype(np.float64), 1.0, rev_s, 4500, loop=True).astype(np.float32)
    out = dry * (1 - wet * 0.4) + w * wet
    out = out.astype(np.float64)
    out = np.stack([lowpass(out[:, 0], lp, 1), lowpass(out[:, 1], lp, 1)], axis=1)
    out = np.tanh(out * drive) / np.tanh(drive)
    return match_rms(out, target_db, ceiling=0.85)


# ── layers shared by the pieces ────────────────────────────────────────────
def arps(sc, stem, bars, pattern, gain, p=0.0, step=0.5, inst="pluck", decay=1.6):
    for b in bars:
        t = [x for x in sc.tones(sc.chords[b])]
        t.append(t[0] + 12)
        for k, i in enumerate(pattern):
            n = t[i % len(t)]
            x = c_pluck(n, 0.9, 0.9, decay) if inst == "pluck" else c_marimba(n, 0.5)
            sc.place(stem, x, b, k * step, gain * (1.0 if k % 2 == 0 else 0.8), p)


def pads(sc, stem, bars, gain, attack=0.5, release=0.9, extra=0.4, dark=2.5):
    for b in bars:
        t = tuple(sc.tones(sc.chords[b]) + [sc.tones(sc.chords[b])[0] + 12])
        sc.place(stem, c_pad(t, 4 * sc.beat + extra, attack, release, 0.006, dark), b, 0, gain, 0, human=False)


def bass_roots(sc, stem, bars, gain, style="rf", inst=None):
    for b in bars:
        r = sc.root(sc.chords[b])
        fifth = r + 7
        if style == "rf":       # root, fifth, small pickup
            ev = [(r, 0, 1.6, 1.0), (fifth, 2, 0.7, 0.65), (r, 3.5, 0.5, 0.5)]
        elif style == "walk":   # bouncy quarter-note walk
            ev = [(r, 0, 0.5, 1.0), (fifth, 1, 0.5, 0.7), (r + 12, 2, 0.5, 0.8), (fifth, 3, 0.5, 0.7)]
        elif style == "drive":  # driving eighths
            ev = [(r + (12 if k in (2, 6) else 0) if k != 4 else fifth, k * 0.5, 0.3, 1.0 if k % 2 == 0 else 0.7) for k in range(8)]
        elif style == "gallop":  # sixteenths, octave pop on the off-beat
            ev = [(r + (12 if k % 8 == 6 else 0), k * 0.25, 0.2, 1.0 if k % 4 == 0 else 0.6) for k in range(16)]
        elif style == "long":   # whole-note support
            ev = [(r + 12, 0, 3.5, 1.0)]
        else:
            ev = []
        for n, beat, d, g in ev:
            dd = d * sc.beat * 1.1 + 0.1
            x = inst(n, dd) if inst else c_bass(n, dd, 1.8 if style != "long" else 0.6)
            sc.place(stem, x, b, beat, gain * g)


# ═══════════════════════════ VILLAGE — the tune, gentle ══════════════════════
def village():
    sc = Score(104, 0, swing=0.03)
    S = [sc.section(AC), sc.section(AC), sc.section(CB), sc.section(AC), sc.section(CC), sc.section(AC)]
    sc.done()
    R = lambda s: range(S[s], S[s] + 8)
    A = MOT + ANS
    mar = lambda n, d, **k: c_marimba(n, d)
    bel = lambda n, d, **k: c_bell(n, 1.2, 2.4)

    # S0: the tune alone on marimba over plucked arpeggios.
    sc.melody("marimba", mar, A, S[0], 0.55, -0.1)
    # S1: the flute takes the tune, marimba doubles.
    sc.melody("flute", flute, A, S[1], 0.6, 0.12, tail=0.2, breath=0.04)
    sc.melody("marimba", mar, A, S[1], 0.28, -0.1)
    # S2: the contrast theme, flute + bell.
    sc.melody("flute", flute, VB, S[2], 0.6, 0.1, tail=0.2, breath=0.04)
    sc.melody("bells", bel, up(VB, 12), S[2], 0.07, 0.35, tail=0)
    # S3: the tune again, flute with a bell countermelody an octave up.
    sc.melody("flute", flute, A, S[3], 0.6, 0.12, tail=0.2, breath=0.04)
    sc.melody("marimba", mar, A, S[3], 0.3, -0.1)
    sc.melody("bells", bel, up(A, 12), S[3], 0.07, 0.35, tail=0)
    # S4: tender interlude, plucked harp carries the theme.
    sc.melody("harp", lambda n, d, **k: c_pluck(n, d + 0.5, 1.0, 1.3), VC, S[4], 0.5, -0.15, tail=0.6)
    sc.melody("flute", flute, VC, S[4], 0.22, 0.2, tail=0.2, breath=0.03)
    # S5: finale: everything.
    sc.melody("flute", flute, A, S[5], 0.62, 0.12, tail=0.2, breath=0.04)
    sc.melody("marimba", mar, A, S[5], 0.34, -0.1)
    sc.melody("bells", bel, up(A, 12), S[5], 0.09, 0.35, tail=0)
    sc.melody("horn", horn, A, S[5], 0.16, 0.0, tail=0.25, bright=0.4)

    pat = [0, 1, 2, 3, 2, 1, 2, 1]
    for s in (0, 1, 2, 3, 5):
        arps(sc, "arp", R(s), pat, 0.20, -0.35)
    arps(sc, "arp", R(4), [0, 2, 1, 3, 1, 2, 1, 3], 0.12, -0.35, decay=1.2)
    for s in (1, 2, 3, 4, 5):
        pads(sc, "pad", R(s), 0.30 if s != 4 else 0.38)
    for s in (0, 1, 2, 3, 5):
        bass_roots(sc, "bass", R(s), 0.5, "rf")
    bass_roots(sc, "bass", R(4), 0.36, "long")
    for s in (1, 2, 3, 5):
        for b in R(s):
            for k in range(8):
                sc.place("perc", c_shaker(k % 3), b, k * 0.5, 0.32 if k % 2 else 0.18, 0.15)
            sc.place("perc", c_wood(sc.n("E5")), b, 1, 0.18, 0.2)
            sc.place("perc", c_wood(sc.n("C5")), b, 3, 0.15, 0.2)
            sc.place("perc", c_kick(b % 3), b, 0, 0.5)
    for b in R(0):
        sc.place("perc", c_kick(b % 3), b, 0, 0.3)
    for b in R(4):
        sc.place("perc", c_shaker(b % 3), b, 0, 0.2, 0.15)
        sc.place("perc", c_kick(b % 3), b, 0, 0.25)
    # Finale lift: a little drum roll into the loop point.
    for k in range(6):
        sc.place("perc", c_snare(k % 3), S[5] + 7, 2.0 + k * 0.33, 0.12 + 0.03 * k)
    return render(sc, {"marimba": (1, .35), "flute": (0.85, .45), "bells": (1, .6), "harp": (1, .5), "horn": (1, .4),
                       "arp": (1, .4), "pad": (1, .5), "bass": (1, .05), "perc": (1, .15)}, wet=0.3, rev_s=2.2)


# ═══════════════════════════ TITLE — the tune, broad ═════════════════════════
def title():
    sc = Score(88, 2)
    S = [sc.section(CBROAD), sc.section(CBROAD), sc.section(CB), sc.section(CBROAD), sc.section(CC), sc.section(CBROAD)]
    sc.done()
    R = lambda s: range(S[s], S[s] + 8)
    mot_b, ans_b = aug(MOT), aug(ANS)
    bel = lambda n, d, **k: c_bell(n, 2.0, 1.8)

    # S0 intro: harps rise, a bell hints at the first notes of the tune.
    sc.melody("bells", bel, [("G5", 4), ("C6", 4), ("E6", 8)], S[0] + 2, 0.12, 0.3, tail=0)
    # S1: horn states the tune BROAD.
    sc.melody("horn", horn, mot_b, S[1], 0.55, 0.0, tail=0.35, bright=0.45)
    # S2: contrast theme, flute with horn underneath.
    sc.melody("flute", flute, TB, S[2], 0.6, 0.1, tail=0.3, breath=0.03)
    sc.melody("horn", horn, TB, S[2], 0.28, -0.05, tail=0.35, bright=0.4)
    # S3: the tune broad again, octave flute on top.
    sc.melody("horn", horn, mot_b, S[3], 0.55, 0.0, tail=0.35, bright=0.5)
    sc.melody("flute", flute, up(mot_b, 12), S[3], 0.32, 0.2, tail=0.3, breath=0.03)
    # S4: tender interlude.
    sc.melody("harp", lambda n, d, **k: c_pluck(n, d + 0.6, 1.0, 1.2), VC, S[4], 0.5, -0.15, tail=0.7)
    sc.melody("flute", flute, VC, S[4], 0.3, 0.15, tail=0.3, breath=0.03)
    # S5: finale: the ANSWER broad, grandest voicing.
    sc.melody("horn", horn, ans_b, S[5], 0.6, 0.0, tail=0.35, bright=0.6)
    sc.melody("flute", flute, up(ans_b, 12), S[5], 0.36, 0.2, tail=0.3, breath=0.03)
    sc.melody("bells", bel, up(ans_b, 12), S[5], 0.08, 0.35, tail=0)

    for s in range(6):
        pads(sc, "strings", R(s), 0.40 if s != 4 else 0.46, attack=0.7, release=1.0, extra=0.8, dark=3.0)
        arps(sc, "harp", R(s), [0, 1, 2, 3, 2, 1, 0, 1], 0.16 if s else 0.2, -0.3, decay=1.3)
    for s in (1, 2, 3, 5):
        for b in R(s):
            r = sc.root(sc.chords[b])
            sc.place("cello", cello(r, 2 * sc.beat + 0.3), b, 0, 0.45)
            sc.place("cello", cello(r + 7, 2 * sc.beat + 0.3), b, 2, 0.38)
    for s in (1, 2, 3, 5):
        for b in R(s):
            sc.place("drums", c_taiko(b % 3, 64, 1.0), b, 0, 0.9 if (b - S[s]) % 4 == 0 else 0.55)
            sc.place("drums", c_taiko(b % 3, 76, 0.8), b, 2, 0.35)
            for k in range(8):
                sc.place("drums", c_shaker(k % 3), b, k * 0.5, 0.12 if k % 2 else 0.07, 0.2)
    for b in (S[5] + 6, S[5] + 7):
        for k in range(4):
            sc.place("drums", c_taiko(k % 3, 88 + 8 * k, 0.5), b, 2 + k * 0.5, 0.5)
    sc.place("drums", c_crash(0), S[1], 0, 0.35)
    sc.place("drums", c_crash(1), S[5], 0, 0.45)
    return render(sc, {"horn": (1.2, .5), "flute": (1, .5), "strings": (0.9, .55), "cello": (0.9, .2), "harp": (1, .45),
                       "drums": (0.9, .25), "bells": (1, .7)}, wet=0.34, rev_s=3.0)


# ═══════════════════════════ WILD — the tune, bouncy ═════════════════════════
def wild():
    sc = Score(120, 7, swing=0.07)
    S = [sc.section(AC), sc.section(CB), sc.section(AC), sc.section(CC), sc.section(AC), sc.section(CB)]
    sc.done()
    R = lambda s: range(S[s], S[s] + 8)
    A = MOT + ANS
    mar = lambda n, d, **k: c_marimba(n, d)
    bel = lambda n, d, **k: c_bell(n, 1.0, 3.0)

    sc.melody("marimba", mar, A, S[0], 0.55, -0.1)
    sc.melody("flute", flute, WB, S[1], 0.55, 0.12, tail=0.15, breath=0.06, vib_depth=0.002)
    sc.melody("marimba", mar, WB, S[1], 0.26, -0.15)
    sc.melody("flute", flute, A, S[2], 0.58, 0.12, tail=0.15, breath=0.06, vib_depth=0.003)
    sc.melody("marimba", mar, A, S[2], 0.3, -0.1)
    sc.melody("bells", bel, up(A, 12), S[2], 0.07, 0.35, tail=0)
    sc.melody("bells", lambda n, d, **k: c_bell(n, 1.6, 2.4), VC, S[3], 0.14, 0.2, tail=0)
    sc.melody("harp", lambda n, d, **k: c_pluck(n, d + 0.5, 1.0, 1.3), VC, S[3], 0.34, -0.2, tail=0.5)
    sc.melody("flute", flute, A, S[4], 0.6, 0.12, tail=0.15, breath=0.06, vib_depth=0.003)
    sc.melody("marimba", mar, A, S[4], 0.34, -0.1)
    sc.melody("horn", horn, A, S[4], 0.16, 0.0, tail=0.2, bright=0.4)
    sc.melody("bells", bel, up(A, 12), S[4], 0.08, 0.35, tail=0)
    sc.melody("flute", flute, WB, S[5], 0.58, 0.12, tail=0.15, breath=0.06, vib_depth=0.003)
    sc.melody("marimba", mar, WB, S[5], 0.32, -0.15)
    sc.melody("horn", horn, WB, S[5], 0.2, 0.0, tail=0.2, bright=0.5)

    for s in (1, 2, 4, 5):
        arps(sc, "arp", R(s), [0, 2, 1, 2, 0, 3, 2, 1], 0.2, -0.3, inst="marimba")
    for s in (0, 1, 2, 4, 5):
        bass_roots(sc, "bass", R(s), 0.5, "walk")
    bass_roots(sc, "bass", R(3), 0.3, "rf")
    for s in (2, 3, 4, 5):
        pads(sc, "pad", R(s), 0.26 if s != 3 else 0.34)
    for s in (0, 1, 2, 4, 5):
        for b in R(s):
            for k in range(8):
                sc.place("perc", c_shaker(k % 3), b, k * 0.5, 0.34 if k % 2 else 0.2, 0.15)
            sc.place("perc", c_wood(sc.n("E5")), b, 1, 0.22, 0.25)
            sc.place("perc", c_wood(sc.n("C5")), b, 3, 0.2, 0.25)
            sc.place("perc", c_kick(b % 3), b, 0, 0.6)
            sc.place("perc", c_kick((b + 1) % 3), b, 2, 0.35)
            if s in (4, 5):
                sc.place("perc", c_taiko(b % 3, 66, 0.7), b, 2.5, 0.4)
    for b in R(3):
        for k in range(4):
            sc.place("perc", c_shaker(k % 3), b, k, 0.2, 0.15)
    for s in (1, 5):
        sc.place("perc", c_crash(s), S[s], 0, 0.3)
    return render(sc, {"marimba": (1, .35), "flute": (0.8, .5), "bells": (1.2, .6), "harp": (1, .5), "horn": (1, .4),
                       "arp": (1, .35), "pad": (1, .5), "bass": (1, .05), "perc": (1.1, .15)}, wet=0.3, rev_s=2.2)


# ═══════════════════════════ BATTLE — the tune as a charge ════════════════════
# User 2026-11-30: "Kampf ist viel zu idyllisch". No marimba, flute, bells or harp
# here. Brass carries the tune over palm-muted power chords, a galloping saw bass,
# real drums and orchestral hits; the tender middle section became a build-up of
# pedal bass, snare roll and a rising wash. Still major: it charges, it does not mourn.
def battle():
    sc = Score(152, 3)
    CI = ["C", "C", "Bb", "Bb", "F", "F", "G", "G"]
    CT = ["Am", "Am", "F", "F", "Bb", "Bb", "G", "G"]
    S = [sc.section(CI), sc.section(AC), sc.section(CBB), sc.section(AC), sc.section(CT), sc.section(CBB),
         sc.section(AC), sc.section(AC)]
    sc.done()
    R = lambda k: range(S[k], S[k] + 8)
    A = MOT + ANS
    hr = dict(attack=0.02, release=0.07, bright=0.95)
    brass = lambda n, d, **k: horn(n, d, **{**hr, **k})

    # S0: the tune is only hinted, low, over the beat.
    sc.melody("horn", brass, up(MOT[:7], -12), S[0] + 4, 0.5, 0.0, tail=0.05)
    sc.melody("horn", brass, up(MOT[:7], -12), S[0] + 6, 0.55, 0.0, tail=0.05)
    # S1: the charge: brass states the tune, a second brass an octave down.
    sc.melody("horn", brass, A, S[1], 0.8, 0.0, tail=0.05)
    sc.melody("horn2", brass, up(A, -12), S[1], 0.45, 0.0, tail=0.05)
    # S2: the contrast theme.
    sc.melody("horn", brass, BB, S[2], 0.8, 0.0, tail=0.05)
    sc.melody("horn2", brass, up(BB, -12), S[2], 0.4, 0.0, tail=0.05)
    # S3: the tune again, trumpets an octave above.
    sc.melody("horn", brass, A, S[3], 0.8, 0.0, tail=0.05)
    sc.melody("horn2", brass, up(A, -12), S[3], 0.4, 0.0, tail=0.05)
    sc.melody("horn3", brass, up(A, 12), S[3], 0.3, 0.0, tail=0.05, bright=0.7)
    # S4: tension: only fragments of the tune, deep in the brass.
    sc.melody("horn2", brass, up(MOT[:7], -12), S[4] + 2, 0.6, 0.0, tail=0.05)
    sc.melody("horn2", brass, up(MOT[:7], -5), S[4] + 6, 0.7, 0.0, tail=0.05)
    # S5-S7: contrast theme big, the tune big, the tune biggest.
    sc.melody("horn", brass, BB, S[5], 0.82, 0.0, tail=0.05)
    sc.melody("horn2", brass, up(BB, -12), S[5], 0.45, 0.0, tail=0.05)
    sc.melody("horn3", brass, up(BB, 12), S[5], 0.28, 0.0, tail=0.05, bright=0.7)
    sc.melody("horn", brass, A, S[6], 0.85, 0.0, tail=0.05)
    sc.melody("horn2", brass, up(A, -12), S[6], 0.5, 0.0, tail=0.05)
    sc.melody("horn3", brass, up(A, 12), S[6], 0.32, 0.0, tail=0.05, bright=0.7)
    sc.melody("horn", brass, A, S[7], 0.9, 0.0, tail=0.05)
    sc.melody("horn2", brass, up(A, -12), S[7], 0.55, 0.0, tail=0.05)
    sc.melody("horn3", brass, up(A, 12), S[7], 0.36, 0.0, tail=0.05, bright=0.7)

    # Palm-muted power chords: eighths, accents on the beat.
    for s_ in (0, 1, 2, 3, 5, 6, 7):
        for bi, b in enumerate(R(s_)):
            if s_ == 0 and bi < 2:
                continue
            r = sc.root(sc.chords[b]) + 12
            for k in range(8):
                sc.place("chug", c_chug(r, 0.16), b, k * 0.5, 0.6 if k % 2 == 0 else 0.4)
    for b in R(4):  # tension: sixteenth pulse on the pedal
        r = sc.root(sc.chords[b]) + 12
        for k in range(16):
            sc.place("chug", c_chug(r, 0.1), b, k * 0.25, 0.3 + 0.01 * (b - S[4]) * 4)

    for s_ in (0, 1, 2, 3, 5, 6, 7):
        bass_roots(sc, "bass", R(s_), 0.8, "drive", inst=c_sawbass)
    bass_roots(sc, "bass", R(4), 0.8, "gallop", inst=c_sawbass)
    for s_ in (2, 5, 7):
        pads(sc, "pad", R(s_), 0.2, attack=0.3, release=0.5, extra=0.3, dark=2.2)

    # Drums: kick pushes, snare cracks, sixteenth hats, big taiko on the downbeat.
    for s_ in range(8):
        for bi, b in enumerate(R(s_)):
            if s_ == 4:
                sc.place("drums", c_kick(b % 3), b, 0, 0.7)
                sc.place("drums", c_kick((b + 1) % 3), b, 2, 0.5)
                sc.place("drums", c_taiko(b % 3, 58, 0.9), b, 0, 0.5 + 0.05 * bi)
                continue
            if s_ == 0 and bi < 2:
                sc.place("drums", c_taiko(b % 3, 60, 0.9), b, 0, 0.6)
                sc.place("drums", c_taiko((b + 1) % 3, 70, 0.7), b, 2, 0.4)
                continue
            for beat, g in ((0, 0.9), (1.5, 0.6), (2, 0.85), (3.25, 0.5)):
                sc.place("drums", c_kick(int(beat * 4 + b) % 3), b, beat, g)
            sc.place("drums", c_snare(b % 3), b, 1, 0.75)
            sc.place("drums", c_snare((b + 1) % 3), b, 3, 0.75)
            sc.place("drums", c_snare((b + 2) % 3), b, 3.75, 0.25)
            for k in range(16):
                sc.place("drums", c_hat(k % 3, k == 14), b, k * 0.25, 0.14 if k % 2 else 0.2, 0.2)
            if s_ in (2, 5, 7) or bi % 2 == 0:
                sc.place("drums", c_taiko(b % 3, 62, 0.9), b, 0, 0.55)
            sc.place("drums", c_taiko((b + 1) % 3, 74, 0.6), b, 2.5, 0.3)
        if s_ not in (0, 4):
            last = S[s_] + 7  # tom fill into the next section
            for k, f in enumerate([96, 90, 84, 78, 72, 66, 62, 58]):
                sc.place("drums", c_taiko(k % 3, f, 0.35), last, 2 + k * 0.25, 0.4 + 0.05 * k)
        if s_:
            sc.place("drums", c_crash(s_ % 3), S[s_], 0, 0.45)
    # S4: a snare roll that grows over the whole section, plus a rising wash.
    total = 8 * 4 * 4
    for k in range(total):
        sc.place("drums", c_snare(k % 3), S[4], k * 0.25, 0.1 + 0.4 * k / total, 0.0, human=False)
    n = int(8 * 4 * sc.beat * SR)
    tt = np.arange(n) / SR
    wash = bandpass(noise(n), 1600, 0.6) * (tt / tt[-1]) ** 2.2 * 0.5
    sc.place("riser", wash, S[4], 0, 0.7, 0.0, human=False)

    # Orchestral hits where a section starts and on the "and" of every fourth bar.
    for s_ in (1, 2, 3, 5, 6, 7):
        for nn in [sc.tones(sc.chords[S[s_]])]:
            sc.place("stab", c_hit(tuple(nn + [nn[0] + 12]), 0.5), S[s_], 0, 0.7)
        for bi in (3, 7):
            b = S[s_] + bi
            t3 = sc.tones(sc.chords[b])
            sc.place("stab", c_hit(tuple(t3 + [t3[0] + 12]), 0.3), b, 2.5, 0.45)
    return render(sc, {"horn": (1.25, .2), "horn2": (1.0, .2), "horn3": (1.0, .25), "chug": (1.0, .1), "bass": (0.9, .05),
                       "pad": (1, .3), "drums": (0.85, .12), "stab": (0.55, .3), "riser": (1, .3)},
                  wet=0.16, rev_s=1.4, target_db=-21.5, drive=1.0, lp=9000)


# ═══════════════════════════ EXPEDITION — the tune as a march ═════════════════
def expedition():
    sc = Score(116, 2)
    S = [sc.section(AC), sc.section(AC), sc.section(CB), sc.section(AC), sc.section(CC), sc.section(AC)]
    sc.done()
    R = lambda k: range(S[k], S[k] + 8)
    A = MOT + ANS
    hn = lambda n, d, **k: horn(n, d, attack=0.05, release=0.15, bright=0.6)
    fl = dict(tail=0.15, breath=0.05)
    pz = lambda n, d, **k: c_pluck(n, d + 0.3, 1.0, 2.0)

    sc.melody("horn", hn, up(MOT[:7], -12), S[0] + 4, 0.5, 0.0, tail=0.1)
    sc.melody("horn", hn, A, S[1], 0.65, 0.0, tail=0.1)
    sc.melody("flute", flute, up(A, 12), S[1], 0.22, 0.2, **fl)
    sc.melody("horn", hn, VB, S[2], 0.6, 0.0, tail=0.1)
    sc.melody("flute", flute, VB, S[2], 0.3, 0.15, **fl)
    sc.melody("horn", hn, A, S[3], 0.7, 0.0, tail=0.1)
    sc.melody("horn2", hn, up(A, -12), S[3], 0.35, 0.0, tail=0.1)
    sc.melody("flute", flute, up(A, 12), S[3], 0.26, 0.2, **fl)
    sc.melody("bells", lambda n, d, **k: c_bell(n, 1.0, 3.0), up(A, 12), S[3], 0.06, 0.35, tail=0)
    sc.melody("harp", pz, VC, S[4], 0.45, -0.15, tail=0.4)
    sc.melody("flute", flute, VC, S[4], 0.25, 0.15, tail=0.2, breath=0.04)
    sc.melody("horn", hn, A, S[5], 0.75, 0.0, tail=0.1)
    sc.melody("horn2", hn, up(A, -12), S[5], 0.4, 0.0, tail=0.1)
    sc.melody("flute", flute, up(A, 12), S[5], 0.3, 0.2, **fl)

    for k in (0, 1, 2, 3, 5):  # staccato strings on every eighth
        for b in R(k):
            t = sc.tones(sc.chords[b])
            for i, idx in enumerate([0, 1, 2, 1, 0, 1, 2, 1]):
                sc.place("strings", c_stac(t[idx], 0.13), b, i * 0.5, 0.3 if i % 2 == 0 else 0.2, -0.2)
        bass_roots(sc, "bass", R(k), 0.5, "rf")
    bass_roots(sc, "bass", R(4), 0.34, "long")
    for k in (1, 2, 3, 4, 5):
        pads(sc, "pad", R(k), 0.22 if k != 4 else 0.3, attack=0.4, release=0.7, extra=0.4, dark=3.0)
    for k in range(6):  # a march: kick on 1 and 3, snare on 2 and 4, rolls into each section
        for bi, b in enumerate(R(k)):
            if k == 4:
                sc.place("drums", c_wood(sc.n("E5")), b, 1, 0.3, 0.2)
                sc.place("drums", c_wood(sc.n("C5")), b, 3, 0.25, 0.2)
                continue
            sc.place("drums", c_kick(b % 3), b, 0, 0.6)
            sc.place("drums", c_kick((b + 1) % 3), b, 2, 0.5)
            sc.place("drums", c_snare(b % 3), b, 1, 0.42)
            sc.place("drums", c_snare((b + 1) % 3), b, 3, 0.42)
            sc.place("drums", c_snare((b + 2) % 3), b, 3.5, 0.22)
            if k in (3, 5) or bi % 2 == 0:
                sc.place("drums", c_taiko(b % 3, 64, 0.9), b, 0, 0.45)
        if k not in (4,):
            last = S[k] + 7
            for i in range(6):
                sc.place("drums", c_snare(i % 3), last, 2 + i * 0.33, 0.18 + 0.04 * i)
        if k in (1, 3, 5):
            sc.place("drums", c_crash(k % 3), S[k], 0, 0.4)
    return render(sc, {"horn": (1.15, .25), "horn2": (1.0, .25), "flute": (0.9, .45), "bells": (1, .6), "harp": (1, .5),
                       "strings": (1.8, .2), "bass": (0.9, .05), "pad": (1, .4), "drums": (0.85, .15)},
                  wet=0.22, rev_s=1.8)


# ═══════════════════════════ HORIZON — the tune, wide ═════════════════════════
def horizon():
    sc = Score(96, 9)
    S = [sc.section(CBROAD), sc.section(AC), sc.section(CB), sc.section(AC), sc.section(CC), sc.section(AC)]
    sc.done()
    R = lambda k: range(S[k], S[k] + 8)
    A = MOT + ANS
    vc = lambda n, d, **k: cello(n, d, 0.12, 0.3)
    hn = lambda n, d, **k: horn(n, d, attack=0.14, release=0.3, bright=0.5)
    fl = dict(tail=0.3, breath=0.03)
    bel = lambda n, d, **k: c_bell(n, 2.0, 2.0)

    sc.melody("horn", hn, [("G4", 2), ("C5", 2), ("E5", 4)], S[0] + 4, 0.4, 0.0, tail=0.4)
    sc.melody("cello", vc, A, S[1], 0.55, -0.05, tail=0.3)
    sc.melody("flute", flute, up(A, 12), S[1], 0.22, 0.2, **fl)
    sc.melody("flute", flute, TB, S[2], 0.55, 0.1, **fl)
    sc.melody("horn", hn, TB, S[2], 0.3, 0.0, tail=0.4)
    sc.melody("horn", hn, A, S[3], 0.6, 0.0, tail=0.3)
    sc.melody("cello", vc, up(A, -12), S[3], 0.4, 0.0, tail=0.3)
    sc.melody("flute", flute, up(A, 12), S[3], 0.3, 0.2, **fl)
    sc.melody("bells", bel, up(VC, 12), S[4], 0.1, 0.3, tail=0)
    sc.melody("harp", lambda n, d, **k: c_pluck(n, d + 0.6, 1.0, 1.2), VC, S[4], 0.45, -0.15, tail=0.7)
    sc.melody("horn", hn, A, S[5], 0.68, 0.0, tail=0.3)
    sc.melody("cello", vc, up(A, -12), S[5], 0.45, 0.0, tail=0.3)
    sc.melody("flute", flute, up(A, 12), S[5], 0.34, 0.2, **fl)
    sc.melody("bells", bel, up(A, 12), S[5], 0.07, 0.35, tail=0)

    for k in range(6):
        pads(sc, "strings", R(k), 0.42 if k != 4 else 0.5, attack=0.9, release=1.2, extra=1.0, dark=4.0)
        arps(sc, "harp2", R(k), [0, 1, 2, 3, 2, 1, 0, 1], 0.16, -0.3, decay=1.1)
    for k in (1, 2, 3, 5):
        for b in R(k):
            r = sc.root(sc.chords[b])
            sc.place("cello2", cello(r, 4 * sc.beat + 0.3), b, 0, 0.4)
    for k in (3, 5):  # timpani on the downbeat and a cymbal swell at the start
        for b in R(k):
            sc.place("drums", c_taiko(b % 3, 62, 1.0), b, 0, 0.7)
            sc.place("drums", c_taiko((b + 1) % 3, 74, 0.7), b, 2, 0.3)
        sc.place("drums", c_crash(k % 3), S[k], 0, 0.4)
    for k in (2, 4):  # swells that lead into the next section
        riser(sc, "riser", S[k] + 6, 2, 0.3, 1400)
    sc.place("drums", c_crash(1), S[1], 0, 0.3)
    return render(sc, {"cello": (1.0, .3), "horn": (1.1, .5), "flute": (0.9, .5), "bells": (1, .7), "harp": (1, .5),
                       "strings": (0.9, .55), "harp2": (1, .45), "cello2": (0.9, .2), "drums": (0.9, .25),
                       "riser": (1, .4)}, wet=0.34, rev_s=3.2)


# ═══════════════════════════ DRIFT — the tune, floating ═══════════════════════
def drift():
    sc = Score(112, 4)
    CLA = ["C", "D", "C", "G", "C", "D", "Am", "G"]
    CLB = ["D", "C", "G", "Am", "D", "C", "Em", "G"]
    CLC = ["Am", "D", "C", "G", "Am", "D", "G", "G"]
    S = [sc.section(CLA), sc.section(CLA), sc.section(CLB), sc.section(CLA), sc.section(CLC), sc.section(CLA)]
    sc.done()
    R = lambda k: range(S[k], S[k] + 8)
    A = lydian(MOT + ANS)
    B = lydian(VB)
    C_ = lydian(VC)
    mar = lambda n, d, **k: c_marimba(n, d)
    bel = lambda n, d, **k: c_bell(n, 1.4, 2.6)
    fl = dict(tail=0.2, breath=0.05)

    sc.melody("marimba", mar, lydian(MOT[:7]), S[0] + 4, 0.5, -0.1)
    sc.melody("flute", flute, A, S[1], 0.55, 0.1, **fl)
    sc.melody("echo", flute, A, S[1], 0.2, -0.3, offset=0.75, **fl)
    sc.melody("flute", flute, B, S[2], 0.55, 0.1, **fl)
    sc.melody("bells", bel, up(B, 12), S[2], 0.07, 0.35, tail=0)
    sc.melody("flute", flute, A, S[3], 0.55, 0.1, **fl)
    sc.melody("echo", flute, A, S[3], 0.22, -0.3, offset=0.75, **fl)
    sc.melody("horn", lambda n, d, **k: horn(n, d, attack=0.1, release=0.2, bright=0.4), A, S[3], 0.18, 0.0, tail=0.2)
    sc.melody("bells", bel, up(C_, 12), S[4], 0.12, 0.3, tail=0)
    sc.melody("harp", lambda n, d, **k: c_pluck(n, d + 0.5, 1.0, 1.3), C_, S[4], 0.42, -0.15, tail=0.6)
    sc.melody("flute", flute, A, S[5], 0.58, 0.1, **fl)
    sc.melody("echo", flute, A, S[5], 0.24, -0.3, offset=0.75, **fl)
    sc.melody("horn", lambda n, d, **k: horn(n, d, attack=0.1, release=0.2, bright=0.5), A, S[5], 0.24, 0.0, tail=0.2)
    sc.melody("bells", bel, up(A, 12), S[5], 0.08, 0.35, tail=0)

    # The engine: sixteenth-note arpeggios that ping-pong left and right.
    pat = [0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 2, 1, 2, 1]
    for k in range(6):
        g = 0.12 if k != 4 else 0.08
        for b in R(k):
            t = sc.tones(sc.chords[b])
            t.append(t[0] + 12)
            for i, idx in enumerate(pat):
                n = t[idx % len(t)]
                x = c_marimba(n, 0.4) if i % 2 else c_pluck(n, 0.5, 0.9, 2.2)
                sc.place("arp", x, b, i * 0.25, g * (1.0 if i % 4 == 0 else 0.75), -0.4 if i % 2 else 0.4)
    for k in (1, 2, 3, 4, 5):
        pads(sc, "pad", R(k), 0.26 if k != 4 else 0.34, attack=0.6, release=0.9, extra=0.5, dark=3.5)
    for k in range(6):
        bass_roots(sc, "bass", R(k), 0.45 if k != 4 else 0.3, "long")
    for k in (1, 2, 3, 5):
        for b in R(k):
            sc.place("perc", c_kick(b % 3), b, 0, 0.45)
            sc.place("perc", c_kick((b + 1) % 3), b, 2, 0.38)
            for i in range(8):
                sc.place("perc", c_shaker(i % 3), b, i * 0.5, 0.26 if i % 2 else 0.15, 0.2)
            sc.place("perc", c_wood(sc.n("E5")), b, 3, 0.16, 0.25)
        sc.place("perc", c_crash(k % 3), S[k], 0, 0.25)
    for b in R(4):
        sc.place("perc", c_shaker(b % 3), b, 0, 0.18, 0.2)
    riser(sc, "riser", S[4] + 6, 2, 0.3, 1800)
    return render(sc, {"flute": (0.9, .5), "echo": (1.0, .6), "marimba": (1, .35), "bells": (1.1, .6), "harp": (1, .5),
                       "horn": (1, .4), "arp": (1, .4), "pad": (1, .5), "bass": (1, .05), "perc": (1, .15),
                       "riser": (1, .4)}, wet=0.3, rev_s=2.4)


THEMES = {"village": village, "title": title, "wild": wild, "battle": battle,
          "expedition": expedition, "horizon": horizon, "drift": drift}
