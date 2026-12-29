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
def c_gtr(n, d):
    """Singing lead guitar: scoops up into the note from a semitone below, vibrato that
    grows over the held note, a little tube-style distortion on top."""
    m = int(d * SR)
    t = np.arange(m) / SR
    f0 = hz(n)
    scoop = 2.0 ** (-1.0 / 12.0 * np.exp(-t / 0.05))
    vib = 1.0 + 0.012 * np.clip((t - 0.18) / 0.35, 0, 1) * np.sin(2 * np.pi * 5.6 * t)
    ph = 2 * np.pi * np.cumsum(f0 * scoop * vib) / SR
    x = sum(np.sin(k * ph) / k ** 0.9 for k in range(1, 9) if f0 * k < 7000)
    x = np.tanh(2.6 * x)
    x = lowpass(x, 3300, 2)
    env = np.minimum(1, t / 0.012) * (0.75 + 0.25 * np.exp(-t / 0.5))
    return fade(x * env, 0, 0.06) * 0.35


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
    def __init__(self, bpm, shift, swing=0.0, reprise=False):
        self.reprise = reprise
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
        if self.reprise:  # two extra sections: the contrast again, the finale again
            self.base = len(self.chords)
            self.chords += self.chords[16:24] + self.chords[40:48]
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


RHYTHM = ("perc", "drums", "riser", "bass")


def _reprise(sc):
    """Copies section 2 -> bars base..+8 and section 5 -> base+8..+16. The first four
    bars of the first copy drop the rhythm stems: a breather before the finale returns."""
    if not getattr(sc, "reprise", False):
        return
    bar = 4 * sc.beat * SR
    for name, trk in sc.stems.items():
        for src, dst in ((16, sc.base), (40, sc.base + 8)):
            for k in range(8):
                if dst == sc.base and k < 4 and name in RHYTHM:
                    continue
                a, b = int((src + k) * bar), int((src + k + 1) * bar)
                c = int((dst + k) * bar)
                seg = trk.buf[a:b].copy()
                m = min(len(seg), trk.n - c)
                if m > 0:
                    trk.buf[c:c + m] += seg[:m]


def render(sc, mix, wet=0.3, rev_s=2.4, target_db=-23.0, drive=0.6, lp=11000):
    _reprise(sc)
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
    sc = Score(104, 0, swing=0.03, reprise=True)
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


# ═══════════════ spec-driven pieces (own melodies) ═══════════════
_AC, _CB, _CC, _BR = AC, CB, CC, CBROAD


def _mar(n, d, **k):
    return c_marimba(n, d)


def _harp(n, d, **k):
    return c_pluck(n, d + 0.5, 1.0, 1.3)


def _bel(n, d, **k):
    return c_bell(n, 1.4, 2.6)


def _horn_soft(n, d, **k):
    return horn(n, d, attack=0.1, release=0.25, bright=0.45)


def _cello(n, d, **k):
    return cello(n, d, 0.12, 0.3)


def _flute(n, d, **k):
    return flute(n, d, breath=0.04)


def spec_piece(bpm, shift, swing, secs, mix, wet=0.3, rev_s=2.4, arp=None, bass="rf", perc_kind="soft", pad_dark=2.8, taiko=False, arp_step=0.5, march=False):
    """secs: list of (chords, [(stem, inst, notes, gain, pan, tail)], rhythm_level)."""
    sc = Score(bpm, shift, swing=swing)
    S = [sc.section(c) for c, _, _ in secs]
    sc.done()
    R = lambda k: range(S[k], S[k] + 8)
    for k, (_, layers, lvl) in enumerate(secs):
        for stem, inst, notes, g, p, tail in layers:
            sc.melody(stem, inst, notes, S[k], g, p, tail=tail)
        pads(sc, "pad", R(k), 0.30 if lvl < 2 else 0.24, attack=0.6, release=0.9, extra=0.5, dark=pad_dark)
        if arp and lvl >= 1:
            arps(sc, "arp", R(k), arp, 0.17 if lvl == 1 else 0.2, -0.3, step=arp_step, decay=1.3)
        bass_roots(sc, "bass", R(k), 0.42 if lvl else 0.34, bass if lvl else "long")
        for b in R(k):
            if lvl >= 1:
                sc.place("perc", c_kick(b % 3), b, 0, 0.32 if lvl == 1 else 0.5)
                for i in range(8):
                    sc.place("perc", c_shaker(i % 3), b, i * 0.5, (0.2 if i % 2 else 0.12) * lvl, 0.15)
            if lvl == 2:
                sc.place("perc", c_kick((b + 1) % 3), b, 2, 0.36)
                sc.place("perc", c_wood(sc.n("E5")), b, 1, 0.18, 0.2)
                sc.place("perc", c_wood(sc.n("C5")), b, 3, 0.15, 0.2)
                if march:
                    sc.place("perc", c_snare(b % 3), b, 1, 0.4)
                    sc.place("perc", c_snare((b + 1) % 3), b, 3, 0.4)
                if taiko:
                    sc.place("perc", c_taiko(b % 3, 64, 0.7), b, 2.5, 0.35)
        if k:
            sc.place("perc", c_crash(k % 3), S[k], 0, 0.22 if lvl < 2 else 0.32)
    return render(sc, mix, wet=wet, rev_s=rev_s)


_MIX = {"marimba": (1, .35), "flute": (0.85, .45), "bells": (1, .6), "harp": (1, .5), "horn": (1, .4), "cello": (0.9, .25),
        "arp": (1, .4), "pad": (1, .5), "bass": (1, .05), "perc": (1, .15), "mar2": (1, .35), "fl2": (0.8, .5)}
_A = MOT + ANS


# ═══════ NINE OWN MELODIES (user 2026-12-12: "immer die gleiche Melodie" → different tunes) ═══════
# Only village and battle keep the leitmotif. Every other piece has its OWN A / B / C tunes
# (8 bars each, written in C major, transposed by Score.shift).
def P(s):
    out = []
    for tok in s.replace("|", " ").split():
        n, d = tok.split(":")
        out.append((n, float(d)))
    assert abs(sum(d for _, d in out) - 32) < 1e-9, (s, sum(d for _, d in out))
    return out


MEL = {
    # Every tune is built on a HOOK: a 2-bar cell with its own rhythm that comes back (sequence / answer)
    # so it sticks. Title = repeated-note fanfare; wild = pickup bounce; expedition = dotted minor march;
    # horizon = open fifth + answer; drift = syncopated rising cell; harbor = shanty pickup;
    # lanterns = rocking lullaby; festival = octave-leap jig; dawn = long arc + answer.
    "title": dict(
        ch=(["C", "C", "C", "C", "Am", "Am", "G", "C"], ["F", "C", "F", "C", "G", "C", "G", "G"], ["Am", "Am", "Am", "Am", "G", "G", "C", "G"]),
        A=P("G5:1 G5:1 C6:2 | B5:1 A5:1 G5:2 | G5:1 G5:1 D6:2 | C6:1 B5:1 C6:2 | A5:1 A5:1 E6:2 | D6:1 C6:1 A5:2 | G5:1 A5:1 B5:1 D6:1 | C6:4"),
        B=P("C6:2 A5:1 F5:1 | G5:2 E5:2 | C6:2 A5:1 F5:1 | G5:2 E5:2 | D6:2 B5:1 G5:1 | E6:2 C6:2 | D6:1 C6:1 B5:1 A5:1 | G5:3 r:1"),
        C=P("E5:1 E5:1 A5:2 | G5:1 F5:1 E5:2 | E5:1 E5:1 A5:2 | G5:1 F5:1 E5:2 | D5:1 D5:1 G5:2 | F5:1 E5:1 D5:2 | C5:1 E5:1 G5:1 C6:1 | B4:3 r:1")),
    "wild": dict(
        ch=(["C", "Dm", "C", "G", "C", "Am", "G", "C"], ["C", "F", "C", "G", "C", "G", "C", "C"], ["C", "Dm", "G", "C", "C", "Dm", "G", "C"]),
        A=P("C5:.5 C5:.5 E5:1 G5:1 E5:1 | D5:.5 D5:.5 F5:1 A5:1 F5:1 | E5:.5 E5:.5 G5:1 C6:1 G5:1 | D6:1 B5:1 G5:2 | C5:.5 C5:.5 E5:1 G5:1 E5:1 | A5:.5 A5:.5 C6:1 E6:1 C6:1 | D6:.5 D6:.5 B5:1 G5:1 D5:1 | C5:1 E5:1 G5:2"),
        B=P("G5:.5 G5:.5 r:.5 G5:.5 C6:2 | A5:.5 A5:.5 r:.5 A5:.5 F6:2 | E6:.5 E6:.5 r:.5 E6:.5 C6:2 | D6:1 B5:1 G5:2 | G5:.5 G5:.5 r:.5 G5:.5 E6:2 | D6:.5 D6:.5 r:.5 D6:.5 B5:2 | C6:1 E6:1 G6:1 E6:1 | C6:4"),
        C=P("E5:1 G5:1 E5:1 C5:1 | F5:1 A5:1 F5:1 D5:1 | G5:1 B5:1 G5:1 D5:1 | E5:2 C5:2 | E5:1 G5:1 E5:1 C5:1 | F5:1 A5:1 F5:1 D5:1 | G5:1 B5:1 D6:1 B5:1 | C6:4")),
    "expedition": dict(   # minor march
        ch=(["Am", "Am", "F", "G", "Am", "Am", "G", "Am"], ["Am", "Am", "F", "G", "Am", "G", "Am", "Am"], ["Am", "Am", "F", "G", "Am", "Am", "G", "Am"]),
        A=P("A4:1.5 A4:.5 C5:1 E5:1 | A5:2 G5:1 E5:1 | F5:1.5 F5:.5 A5:1 C6:1 | B5:2 G5:2 | A4:1.5 A4:.5 C5:1 E5:1 | A5:2 C6:1 A5:1 | G5:1.5 B5:.5 D6:1 B5:1 | A5:4"),
        B=P("C6:1 B5:1 A5:1 E5:1 | C6:1 B5:1 A5:1 G5:1 | F5:1 A5:1 C6:1 A5:1 | G5:2 B5:2 | C6:1 B5:1 A5:1 E5:1 | D6:1 C6:1 B5:1 G5:1 | A5:1 C6:1 E6:1 C6:1 | A5:4"),
        C=P("E5:2 E5:1 F5:1 | E5:2 D5:2 | C5:2 C5:1 D5:1 | C5:2 B4:2 | A4:2 A4:1 B4:1 | C5:2 E5:2 | D5:1 E5:1 F5:1 G5:1 | E5:4")),
    "horizon": dict(
        ch=(["C", "C", "C", "G", "F", "F", "C", "C"], ["C", "G", "Am", "C", "C", "Dm", "G", "C"], ["Am", "Am", "F", "F", "Dm", "Dm", "G", "C"]),
        A=P("C5:2 G5:2 | A5:1 G5:1 E5:2 | C5:2 G5:2 | A5:1 G5:1 D5:2 | F5:2 C6:2 | D6:1 C6:1 A5:2 | G5:2 E5:1 D5:1 | C5:4"),
        B=P("E6:3 C6:1 | D6:3 B5:1 | C6:3 A5:1 | G5:4 | E6:3 C6:1 | F6:3 D6:1 | E6:2 D6:1 C6:1 | C6:4"),
        C=P("A4:2 E5:2 | A5:3 G5:1 | F5:2 C5:2 | F5:3 E5:1 | D5:2 A4:2 | D5:2 F5:2 | G5:2 B5:2 | C6:4")),
    "drift": dict(
        ch=(["G", "C", "Em", "G", "G", "C", "G", "D"], ["G", "C", "G", "D", "G", "C", "D", "G"], ["G", "Em", "D", "D", "G", "C", "D", "G"]),
        A=P("G5:.5 A5:.5 B5:1 D6:2 | C6:.5 B5:.5 A5:1 F#5:2 | G5:.5 A5:.5 B5:1 E6:2 | D6:1 B5:1 G5:2 | G5:.5 A5:.5 B5:1 D6:2 | E6:.5 D6:.5 C6:1 A5:2 | B5:1 D6:1 G6:2 | D6:4"),
        B=P("D6:1 B5:1 G5:1 B5:1 | C6:1 A5:1 E5:1 A5:1 | B5:1 G5:1 D5:1 G5:1 | A5:2 F#5:2 | D6:1 B5:1 G5:1 B5:1 | E6:1 C6:1 G5:1 C6:1 | D6:1 B5:1 A5:1 F#5:1 | G5:4"),
        C=P("B4:2 D5:2 | E5:2 G5:2 | F#5:4 | D5:4 | B4:2 D5:2 | C5:2 E5:2 | D5:2 F#5:2 | G5:4")),
    "harbor": dict(
        ch=(["G", "C", "G", "G", "C", "G", "Am", "G"], ["G", "C", "G", "D", "G", "C", "G", "G"], ["G", "Am", "G", "D", "G", "C", "G", "G"]),
        A=P("G5:1 G5:.5 A5:.5 B5:1 D6:1 | C6:1.5 B5:.5 A5:2 | G5:1 G5:.5 A5:.5 B5:1 D6:1 | E6:1.5 D6:.5 B5:2 | C6:1 C6:.5 D6:.5 E6:1 C6:1 | B5:1.5 A5:.5 G5:2 | A5:1 B5:1 C6:1 A5:1 | G5:4"),
        B=P("D6:1 D6:.5 D6:.5 B5:1 G5:1 | E6:1 E6:.5 E6:.5 C6:1 G5:1 | D6:1 D6:.5 D6:.5 B5:1 G5:1 | A5:2 D6:2 | B5:1 B5:.5 B5:.5 G5:1 D5:1 | C6:1 C6:.5 C6:.5 A5:1 E5:1 | D5:1 G5:1 B5:1 D6:1 | G5:4"),
        C=P("B5:2 G5:2 | A5:2 E5:2 | B5:2 G5:2 | A5:2 D5:2 | G5:1 B5:1 D6:2 | C6:2 A5:2 | B5:2 D6:2 | G5:4")),
    "lanterns": dict(
        ch=(["C", "F", "C", "F", "F", "G", "C", "G"], ["F", "F", "Dm", "Dm", "F", "G", "C", "C"], ["C", "C", "F", "F", "G", "G", "C", "C"]),
        A=P("C5:1 E5:1 G5:2 | A5:2 G5:2 | C5:1 E5:1 G5:2 | F5:2 E5:2 | F5:1 A5:1 C6:2 | B5:2 A5:2 | G5:2 E5:2 | D5:2 C5:2"),
        B=P("A5:3 G5:1 | F5:3 E5:1 | D5:3 E5:1 | F5:4 | A5:3 C6:1 | B5:3 G5:1 | C6:2 G5:2 | C5:4"),
        C=P("G5:2 E5:2 | G5:2 C6:2 | A5:2 F5:2 | A5:2 C6:2 | B5:2 G5:2 | D6:2 B5:2 | C6:2 G5:2 | C5:4")),
    "festival": dict(
        ch=(["C", "G", "C", "F", "C", "G", "F", "C"], ["Am", "G", "F", "C", "Am", "G", "C", "C"], ["C", "G", "F", "C", "C", "G", "F", "C"]),
        A=P("C5:1 C6:1 G5:1 E5:1 | D5:1 D6:1 B5:1 G5:1 | C5:1 C6:1 G5:1 E5:1 | F5:1 A5:1 C6:2 | E5:1 E6:1 C6:1 G5:1 | D5:1 D6:1 B5:1 G5:1 | C6:1 B5:1 A5:1 F5:1 | E5:2 C5:2"),
        B=P("A5:.5 A5:.5 A5:1 C6:1 A5:1 | G5:.5 G5:.5 G5:1 B5:1 G5:1 | F5:.5 F5:.5 F5:1 A5:1 C6:1 | E6:2 C6:2 | A5:.5 A5:.5 A5:1 C6:1 A5:1 | G5:.5 G5:.5 G5:1 B5:1 D6:1 | E6:1 D6:1 C6:1 G5:1 | C6:4"),
        C=P("E5:1 G5:1 C6:2 | D5:1 G5:1 B5:2 | C5:1 F5:1 A5:2 | G5:2 E5:2 | E5:1 G5:1 C6:2 | D5:1 G5:1 B5:2 | A5:1 C6:1 F6:2 | E6:4")),
    "dawn": dict(
        ch=(["C", "C", "Am", "C", "C", "G", "G", "G"], ["F", "F", "C", "C", "F", "Dm", "G", "C"], ["Am", "Am", "Dm", "Dm", "G", "G", "C", "C"]),
        A=P("E5:3 G5:1 | C6:3 B5:1 | A5:2 G5:2 | E5:4 | E5:3 G5:1 | D6:3 C6:1 | B5:2 A5:2 | G5:4"),
        B=P("F5:2 A5:2 | C6:3 A5:1 | G5:2 E5:2 | C5:4 | F5:2 A5:2 | D6:3 C6:1 | B5:2 G5:2 | C6:4"),
        C=P("A4:4 | C5:3 E5:1 | D5:4 | F5:3 A5:1 | G5:4 | B5:3 D6:1 | C6:2 G5:2 | E5:4")),
    # "Bliib no chli" (user 2026-12-16, after Jeans for Jesus "Wosch no chli blibä": ~135 bpm, Bern alt-pop-rock,
    # chords Cm-Bb-Eb = Am-G-C in C; own tune). Hook = the syncopated pickup "wosch-no-chli-blibä" on a repeated
    # note, answered by a falling line; the chorus lifts it up and sings it over F C G Am.
    "stay": dict(
        ch=(["Am", "G", "C", "C", "Am", "G", "C", "G"], ["F", "C", "G", "Am", "F", "C", "G", "G"], ["Am", "Am", "F", "F", "C", "C", "G", "G"]),
        A=P("r:.5 E5:.5 E5:.5 E5:.5 A5:1 G5:1 | E5:1.5 D5:.5 B4:2 | r:.5 G5:.5 G5:.5 G5:.5 C6:1 B5:1 | G5:2.5 E5:1.5 | r:.5 E5:.5 E5:.5 E5:.5 A5:1 G5:1 | D6:1.5 B5:.5 G5:2 | E5:.5 G5:.5 C6:1 B5:1 G5:1 | A5:2 B5:1 r:1"),
        B=P("A5:1 A5:.5 C6:.5 A5:1 F5:1 | G5:1 G5:.5 C6:.5 G5:1 E5:1 | B5:1 B5:.5 D6:.5 B5:1 G5:1 | C6:3 r:1 | A5:1 C6:.5 F6:.5 E6:1 C6:1 | E6:1 E6:.5 G6:.5 E6:1 C6:1 | D6:1 D6:.5 B5:.5 D6:1 G5:1 | G5:3 r:1"),
        C=P("E5:2 A5:2 | E5:2 C6:2 | F5:2 A5:2 | C6:4 | G5:2 E5:2 | G5:2 C6:2 | B5:3 D6:1 | G5:4")),
    # "Herdfeuer" (2026-12-29, village, general): fully own tune and own chords. A = a rising step-and-leap
    # phrase that sinks back; B = the bridge climbing to a high C; C = tender; S = the SOLO, one long soaring
    # line on the horn (Dm F C Em Dm F G G): held notes, a climb to A6, then a slow fall home.
    "hearth": dict(
        ch=(["C", "Em", "F", "C", "Am", "Dm", "F", "G"], ["F", "G", "Em", "Am", "Dm", "G", "C", "C"], ["Dm", "Dm", "F", "F", "C", "C", "G", "G"]),
        A=P("D5:1 E5:1 G5:2 | B5:1.5 A5:.5 G5:2 | A5:1 C6:1 A5:1 F5:1 | E5:3 G5:1 | A5:1 G5:.5 E5:.5 C5:2 | D5:1 F5:1 A5:2 | C6:1.5 A5:.5 F5:2 | G5:3 B4:1"),
        B=P("C6:2 A5:1 F5:1 | B5:2 G5:1 D5:1 | G5:1 B5:1 E6:2 | C6:1.5 B5:.5 A5:2 | A5:1 D6:1 C6:1 A5:1 | B5:1 D6:1 G6:2 | E6:2 C6:1 G5:1 | C6:4"),
        C=P("A4:2 D5:2 | F5:3 E5:1 | A5:2 C6:2 | A5:4 | G5:2 E5:2 | C5:2 E5:2 | D5:3 B4:1 | G4:4"),
        S=P("A5:3 D6:1 | C6:3 A5:1 | G5:1 E6:3 | D6:2 B5:1 G5:1 | A5:.5 D6:.5 F6:1 E6:1 D6:1 | C6:1 F6:1 A6:2 | G6:2 D6:1 B5:1 | G5:3 r:1"),
        S2=P("A5:1 C6:1 F6:2 | E6:3 D6:1 | C6:1 E6:1 A6:2 | G6:2 E6:1 B5:1 | F6:2 A6:2 | G6:1.5 F6:.5 C6:2 | D6:1 G6:1 B6:2 | G6:2 E6:1 C6:1")),
}


MEL["drift"].update({k: lydian(MEL["drift"][k]) for k in "ABC"})


def form(key, lead, second, color, lv, sec_notes=None):
    """Eight sections: tender C (quiet) | A | B | A+ | C | B+ | A (second voice leads) | A full.
    lead/second/color = (stem, instrument). lv = rhythm level of the loud sections."""
    m = MEL[key]
    cA, cB, cC = m["ch"]
    A, B, C = m["A"], m["B"], m["C"]
    L, S, K = lead, second, color
    ly = lambda v, notes, g, p=0.0, tail=0.25: (v[0], v[1], notes, g, p, tail)
    return [
        (cC, [ly(S, C, 0.4, 0.1, 0.3), ly(K, up(C, 12), 0.08, 0.3, 0)], 0),
        (cA, [ly(L, A, 0.6, 0.05)], 1),
        (cB, [ly(L, B, 0.58, 0.08), ly(S, B, 0.26, -0.12)], lv),
        (cA, [ly(L, A, 0.6, 0.05), ly(S, up(A, 12), 0.28, 0.2), ly(K, up(A, 12), 0.07, 0.35, 0)], lv),
        (cC, [ly(S, C, 0.5, -0.15, 0.6), ly(L, C, 0.24, 0.15)], 0),
        (cB, [ly(L, B, 0.6, 0.05), ly(S, B, 0.3, -0.12), ly(K, up(B, 12), 0.07, 0.35, 0)], lv),
        (cA, [ly(S, A, 0.55, -0.1), ly(L, up(A, 12), 0.3, 0.2), ly(K, up(A, 12), 0.07, 0.35, 0)], lv),
        (cA, [ly(L, A, 0.65, 0.05), ly(S, up(A, 12), 0.34, 0.2), ly(L, up(A, -12), 0.3, 0.0), ly(K, up(A, 12), 0.09, 0.35, 0)], lv),
    ]


def _gtr(n, d, **k):
    return c_gtr(n, d)


FL, MA, BE, HA, HO, CE = ("flute", _flute), ("marimba", _mar), ("bells", _bel), ("harp", _harp), ("horn", _horn_soft), ("cello", _cello)
GT = ("gtr", _gtr)


def title():     # D major, broad anthem
    return spec_piece(88, 2, 0.0, form("title", HO, FL, BE, 2), dict(_MIX, horn=(1.2, .5)), wet=0.34, rev_s=3.0, arp=[0, 1, 2, 3, 2, 1, 0, 1], bass="long", pad_dark=3.0, taiko=True)


def wild():      # G major, bouncy
    return spec_piece(124, 7, 0.07, form("wild", FL, MA, BE, 2), _MIX, arp=[0, 2, 1, 2, 0, 3, 2, 1], bass="walk")


def expedition():  # D major, march
    return spec_piece(126, 2, 0.0, form("expedition", HO, FL, HA, 2), _MIX, wet=0.22, rev_s=1.8, arp=[0, 1, 2, 1, 0, 1, 2, 1], arp_step=0.5, bass="drive", march=True, taiko=True)


def horizon():   # A major, wide
    return spec_piece(96, 9, 0.0, form("horizon", CE, HO, FL, 1), dict(_MIX, cello=(1.0, .3)), wet=0.34, rev_s=3.2, arp=[0, 1, 2, 3, 2, 1, 0, 1], bass="long", pad_dark=4.0, taiko=True)


def drift():     # E lydian, floating 16ths
    return spec_piece(116, 4, 0.0, form("drift", FL, MA, BE, 2), _MIX, arp=[0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 2, 1, 2, 1], arp_step=0.25, bass="long")


def harbor():    # B-flat, shanty shuffle
    return spec_piece(112, 10, 0.1, form("harbor", FL, MA, BE, 2), _MIX, arp=[0, 2, 1, 2, 0, 3, 2, 1], bass="walk")


def lanterns():  # G major, lullaby
    return spec_piece(76, 7, 0.0, form("lanterns", HA, FL, BE, 1), dict(_MIX, bells=(1, .7)), wet=0.36, rev_s=3.2, arp=[0, 1, 2, 3, 2, 1, 0, 1], bass="long", pad_dark=3.5)


def festival():  # D major, fair
    return spec_piece(132, 2, 0.05, form("festival", MA, HO, BE, 2), _MIX, wet=0.26, rev_s=2.0, arp=[0, 2, 1, 2, 0, 3, 2, 1], bass="walk", taiko=True)


def dawn():      # F major, sunrise
    return spec_piece(84, 5, 0.0, form("dawn", CE, HO, FL, 2), dict(_MIX, pad=(1.1, .55)), wet=0.34, rev_s=3.0, arp=[0, 1, 2, 3, 2, 1, 0, 1], bass="long", pad_dark=3.2)


def stay():      # E-flat major, 135 bpm alt-pop-rock
    return spec_piece(135, 3, 0.0, form("stay", MA, FL, BE, 2), _MIX, wet=0.2, rev_s=1.8, arp=[0, 1, 2, 1, 0, 1, 2, 1], arp_step=0.5, bass="drive", march=True)


def hearth():    # F major, 92 bpm, village ballad with a horn solo in the middle
    m = MEL["hearth"]
    cA, cB, cC = m["ch"]
    cS = ["Dm", "F", "C", "Em", "Dm", "F", "G", "G"]
    A, B, C, S_, S2 = m["A"], m["B"], m["C"], m["S"], m["S2"]
    cS2 = ["F", "G", "Am", "Em", "Dm", "F", "G", "C"]
    ly = lambda v, notes, g, p=0.0, tail=0.25: (v[0], v[1], notes, g, p, tail)
    secs = [
        (cC, [ly(FL, C, 0.4, 0.1, 0.3), ly(BE, up(C, 12), 0.08, 0.3, 0)], 0),
        (cA, [ly(MA, A, 0.6, 0.05), ly(FL, up(A, 12), 0.18, 0.2)], 1),
        (cB, [ly(MA, B, 0.58, 0.08), ly(FL, B, 0.28, -0.12)], 2),
        (cA, [ly(FL, A, 0.6, 0.05), ly(MA, up(A, 12), 0.28, 0.2), ly(BE, up(A, 12), 0.07, 0.35, 0)], 2),
        # solo 1: the guitar sings the first line, horn underneath, cello holds it from below
        (cS, [ly(GT, S_, 0.62, 0.0, 0.6), ly(HO, up(S_, -12), 0.2, -0.15, 0.4), ly(CE, up(S_, -12), 0.18, -0.1, 0.4)], 2),
        # solo 2: a second, higher line over new chords, the climax; flute doubles it an octave up
        (cS2, [ly(GT, S2, 0.68, 0.0, 0.8), ly(FL, up(S2, 12), 0.16, 0.2, 0.5), ly(HO, up(S2, -12), 0.2, -0.15, 0.4)], 2),
        (cB, [ly(MA, B, 0.6, 0.05), ly(HO, B, 0.3, -0.12), ly(BE, up(B, 12), 0.07, 0.35, 0)], 2),
        (cA, [ly(FL, A, 0.55, -0.1), ly(MA, up(A, 12), 0.3, 0.2)], 1),
        (cC, [ly(FL, C, 0.5, -0.15, 0.6), ly(HA, up(C, 12), 0.2, 0.15, 0.5)], 0),
    ]
    return spec_piece(128, 5, 0.0, secs, dict(_MIX, gtr=(1.0, .3)), wet=0.24, rev_s=2.0, arp=[0, 1, 2, 1, 0, 1, 2, 1], arp_step=0.5, bass="drive", pad_dark=3.0, march=True)


# ═══════ TWO MORE FIGHT PIECES (user 2026-12-12) ═══════
BMEL = {
    "clash": dict(   # minor, hammering
        ch=(["Am", "Am", "Am", "Am", "F", "Am", "G", "Am"], ["Am", "F", "Am", "G", "Am", "C", "Dm", "Am"]),
        A=P("A5:.5 A5:.5 C6:1 E6:1.5 D6:.5 | C6:.5 C6:.5 E6:1 A6:1.5 G6:.5 | A5:.5 A5:.5 C6:1 E6:1.5 D6:.5 | C6:1 B5:1 A5:2 | F5:.5 F5:.5 A5:1 C6:1.5 B5:.5 | A5:.5 A5:.5 C6:1 E6:2 | D6:1 C6:1 B5:1 G5:1 | A5:4"),
        B=P("E6:1 E6:.5 D6:.5 C6:1 A5:1 | C6:1 C6:.5 B5:.5 A5:1 F5:1 | E6:1 E6:.5 D6:.5 C6:1 A5:1 | B5:2 G5:2 | A5:.5 C6:.5 E6:1 A6:2 | G6:1 E6:1 C6:2 | D6:1 F6:1 A6:1 F6:1 | E6:4")),
    "siege": dict(   # heavy half-time
        ch=(["Dm", "Dm", "F", "G", "Dm", "Dm", "F", "Dm"], ["Dm", "Dm", "F", "G", "Am", "F", "G", "G"]),
        A=P("D5:2 D5:1 F5:1 | A5:3 G5:1 | F5:2 F5:1 A5:1 | C6:3 B5:1 | D5:2 D5:1 F5:1 | A5:2 D6:2 | C6:2 A5:1 G5:1 | F5:4"),
        B=P("A5:2 F5:2 | A5:2 D6:2 | C6:2 A5:2 | B5:2 D6:2 | E6:2 D6:2 | C6:2 A5:2 | G5:1 A5:1 B5:1 D6:1 | D6:4")),
}


def charge(key, bpm, shift, stomp=False):
    """Fight piece with its OWN tune: brass over palm-muted chords, saw bass and drums.
    stomp=True is the heavy half-time version (long brass, snare only on 3, thudding taiko)."""
    m = BMEL[key]
    cA, cB = m["ch"]
    A, B = m["A"], m["B"]
    CT = ["Am", "Am", "F", "F", "Bb", "Bb", "G", "G"]
    sc = Score(bpm, shift)
    S = [sc.section(cA), sc.section(cA), sc.section(cB), sc.section(cA), sc.section(CT), sc.section(cB), sc.section(cA), sc.section(cA)]
    sc.done()
    R = lambda k: range(S[k], S[k] + 8)
    hr = dict(attack=0.02, release=0.07, bright=0.95)
    brass = lambda n, d, **k: horn(n, d, **{**hr, **k})

    sc.melody("horn", brass, up(A[:7], -12), S[0] + 4, 0.55, 0.0, tail=0.05)
    for k, mel, g in ((1, A, 0.8), (2, B, 0.8), (3, A, 0.8), (5, B, 0.82), (6, A, 0.85), (7, A, 0.9)):
        sc.melody("horn", brass, mel, S[k], g, 0.0, tail=0.05)
        sc.melody("horn2", brass, up(mel, -12), S[k], 0.45, 0.0, tail=0.05)
        if k in (3, 5, 6, 7):
            sc.melody("horn3", brass, up(mel, 12), S[k], 0.3, 0.0, tail=0.05, bright=0.7)
    sc.melody("horn2", brass, up(A[:7], -12), S[4] + 2, 0.6, 0.0, tail=0.05)
    sc.melody("horn2", brass, up(A[:7], -5), S[4] + 6, 0.7, 0.0, tail=0.05)

    step, dd = (1.0, 0.3) if stomp else (0.5, 0.16)
    for k in (0, 1, 2, 3, 5, 6, 7):
        for bi, b in enumerate(R(k)):
            if k == 0 and bi < 2:
                continue
            r = sc.root(sc.chords[b]) + 12
            for i in range(int(4 / step)):
                sc.place("chug", c_chug(r, dd), b, i * step, 0.6 if i % 2 == 0 else 0.4)
    for b in R(4):
        r = sc.root(sc.chords[b]) + 12
        for i in range(16):
            sc.place("chug", c_chug(r, 0.1), b, i * 0.25, 0.3 + 0.01 * (b - S[4]) * 4)
    for k in (0, 1, 2, 3, 5, 6, 7):
        bass_roots(sc, "bass", R(k), 0.8, "long" if stomp else "drive", inst=c_sawbass)
    bass_roots(sc, "bass", R(4), 0.8, "gallop", inst=c_sawbass)
    for k in (2, 5, 7):
        pads(sc, "pad", R(k), 0.2, attack=0.3, release=0.5, extra=0.3, dark=2.2)

    for k in range(8):
        for bi, b in enumerate(R(k)):
            if k == 4:
                sc.place("drums", c_kick(b % 3), b, 0, 0.7)
                sc.place("drums", c_kick((b + 1) % 3), b, 2, 0.5)
                sc.place("drums", c_taiko(b % 3, 58, 0.9), b, 0, 0.5 + 0.05 * bi)
                continue
            if k == 0 and bi < 2:
                sc.place("drums", c_taiko(b % 3, 60, 0.9), b, 0, 0.6)
                sc.place("drums", c_taiko((b + 1) % 3, 70, 0.7), b, 2, 0.4)
                continue
            if stomp:   # half-time: kick on 1 and the "and" of 3, ONE snare on 3, taiko thud on every bar
                sc.place("drums", c_kick(b % 3), b, 0, 0.95)
                sc.place("drums", c_kick((b + 1) % 3), b, 2.5, 0.7)
                sc.place("drums", c_snare(b % 3), b, 2, 0.9)
                sc.place("drums", c_taiko(b % 3, 56, 1.1), b, 0, 0.75)
                for i in range(8):
                    sc.place("drums", c_hat(i % 3, i == 7), b, i * 0.5, 0.15 if i % 2 else 0.2, 0.2)
            else:       # gallop: double kick, backbeat, sixteenth hats
                for beat, g in ((0, 0.9), (0.5, 0.5), (1.75, 0.55), (2, 0.85), (2.5, 0.5), (3.25, 0.5)):
                    sc.place("drums", c_kick(int(beat * 4 + b) % 3), b, beat, g)
                sc.place("drums", c_snare(b % 3), b, 1, 0.75)
                sc.place("drums", c_snare((b + 1) % 3), b, 3, 0.75)
                for i in range(16):
                    sc.place("drums", c_hat(i % 3, i == 14), b, i * 0.25, 0.14 if i % 2 else 0.2, 0.2)
                if k in (2, 5, 7) or bi % 2 == 0:
                    sc.place("drums", c_taiko(b % 3, 62, 0.9), b, 0, 0.55)
        if k not in (0, 4):
            last = S[k] + 7
            for i, f in enumerate([96, 90, 84, 78, 72, 66, 62, 58]):
                sc.place("drums", c_taiko(i % 3, f, 0.35), last, 2 + i * 0.25, 0.4 + 0.05 * i)
        if k:
            sc.place("drums", c_crash(k % 3), S[k], 0, 0.45)
    total = 8 * 4 * 4
    for i in range(total):
        sc.place("drums", c_snare(i % 3), S[4], i * 0.25, 0.1 + 0.4 * i / total, 0.0, human=False)
    n = int(8 * 4 * sc.beat * SR)
    tt = np.arange(n) / SR
    sc.place("riser", bandpass(noise(n), 1600, 0.6) * (tt / tt[-1]) ** 2.2 * 0.5, S[4], 0, 0.7, 0.0, human=False)
    for k in (1, 2, 3, 5, 6, 7):
        nn = sc.tones(sc.chords[S[k]])
        sc.place("stab", c_hit(tuple(nn + [nn[0] + 12]), 0.5), S[k], 0, 0.7)
        for bi in (3, 7):
            b = S[k] + bi
            t3 = sc.tones(sc.chords[b])
            sc.place("stab", c_hit(tuple(t3 + [t3[0] + 12]), 0.3), b, 2.5, 0.45)
    return render(sc, {"horn": (1.25, .2), "horn2": (1.0, .2), "horn3": (1.0, .25), "chug": (1.0, .1), "bass": (0.9, .05),
                       "pad": (1, .3), "drums": (0.85, .12), "stab": (0.55, .3), "riser": (1, .3)},
                  wet=0.16, rev_s=1.4, target_db=-21.5, drive=1.0, lp=9000)


def clash():
    return charge("clash", 140, 9)


def siege():
    return charge("siege", 118, 7, stomp=True)


THEMES = {"village": village, "title": title, "wild": wild, "battle": battle, "clash": clash, "siege": siege,
          "expedition": expedition, "horizon": horizon, "drift": drift,
          "harbor": harbor, "lanterns": lanterns, "festival": festival, "dawn": dawn, "stay": stay, "hearth": hearth}
