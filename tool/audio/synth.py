"""Tiny offline synth toolkit for Boddy Builder's sound (numpy only).

Runs inside Blender's bundled Python (no system Python on the dev box):

    blender -b --python tool/audio/build_all.py

Everything renders to float32 stereo arrays shaped (N, 2) at SR. Nothing here
needs scipy: filters are FFT magnitude curves (offline, so phase is irrelevant),
reverb is an FFT convolution with a decaying-noise impulse response.
"""
import numpy as np

SR = 44100
RNG = np.random.default_rng(20261130)


# ── helpers ────────────────────────────────────────────────────────────────
def midi(note):
    """'C4' / 'F#3' / 'Bb2' / int -> MIDI number. 'r' -> None."""
    if isinstance(note, (int, float)):
        return int(note)
    if note in ("r", None):
        return None
    names = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    n = names[note[0]]
    i = 1
    while i < len(note) and note[i] in "#b":
        n += 1 if note[i] == "#" else -1
        i += 1
    return 12 * (int(note[i:]) + 1) + n


def hz(note):
    return 440.0 * 2 ** ((midi(note) - 69) / 12.0)


def tarr(dur):
    return np.arange(int(dur * SR)) / SR


def adsr(n, a=0.01, d=0.1, s=0.7, r=0.1):
    """Envelope of exactly n samples; the release lives INSIDE n."""
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    a_n = max(1, min(a_n, n))
    r_n = min(r_n, max(0, n - a_n))
    d_n = min(d_n, max(0, n - a_n - r_n))
    env = np.full(n, s, dtype=np.float64)
    env[:a_n] = np.linspace(0, 1, a_n, endpoint=False)
    if d_n:
        env[a_n:a_n + d_n] = np.linspace(1, s, d_n)
    if r_n:
        start = env[n - r_n - 1] if n - r_n - 1 >= 0 else s
        env[n - r_n:] = np.linspace(start, 0, r_n)
    return env


def expdecay(n, tau):
    return np.exp(-np.arange(n) / SR / tau)


def fade(x, fin=0.002, fout=0.01):
    x = x.copy()
    n = len(x)
    a, b = int(fin * SR), int(fout * SR)
    if a:
        x[:a] *= np.linspace(0, 1, min(a, n))
    if b:
        x[-b:] *= np.linspace(1, 0, min(b, n))
    return x


# ── oscillators ────────────────────────────────────────────────────────────
def phase_of(freq, n):
    """freq: scalar or per-sample array (glide/vibrato) -> phase in cycles."""
    f = np.full(n, freq, dtype=np.float64) if np.isscalar(freq) else np.asarray(freq, dtype=np.float64)
    return np.cumsum(f) / SR


def sine(freq, n):
    return np.sin(2 * np.pi * phase_of(freq, n))


def saw_bl(freq, n, max_h=24):
    """Band-limited saw (additive, harmonics under Nyquist for a scalar freq)."""
    ph = phase_of(freq, n)
    f0 = freq if np.isscalar(freq) else float(np.max(freq))
    h = int(max(1, min(max_h, (SR / 2 - 200) // max(f0, 1))))
    out = np.zeros(n)
    for k in range(1, h + 1):
        out += np.sin(2 * np.pi * k * ph) / k
    return out * (2 / np.pi)


def square_bl(freq, n, max_h=24):
    ph = phase_of(freq, n)
    f0 = freq if np.isscalar(freq) else float(np.max(freq))
    h = int(max(1, min(max_h, (SR / 2 - 200) // max(f0, 1))))
    out = np.zeros(n)
    for k in range(1, h + 1, 2):
        out += np.sin(2 * np.pi * k * ph) / k
    return out * (4 / np.pi) * 0.5


def tri(freq, n):
    ph = phase_of(freq, n)
    return 2 * np.abs(2 * (ph - np.floor(ph + 0.5))) - 1


def noise(n):
    return RNG.standard_normal(n)


def pink(n):
    w = noise(n)
    spec = np.fft.rfft(w)
    f = np.arange(len(spec))
    f[0] = 1
    spec /= np.sqrt(f)
    out = np.fft.irfft(spec, n)
    return out / (np.max(np.abs(out)) + 1e-9)


# ── filters (zero-phase FFT magnitude curves) ──────────────────────────────
def _fft_filter(x, curve_fn):
    n = len(x)
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    return np.fft.irfft(spec * curve_fn(f), n)


def lowpass(x, fc, order=2):
    return _fft_filter(x, lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order)))


def highpass(x, fc, order=2):
    return _fft_filter(x, lambda f: 1 / np.sqrt(1 + (fc / np.maximum(f, 1e-3)) ** (2 * order)))


def bandpass(x, fc, q=2.0):
    return _fft_filter(x, lambda f: 1 / np.sqrt(1 + (q * (f / fc - fc / np.maximum(f, 1e-3))) ** 2))


def formant(x, freqs_q_gains):
    """Parallel resonant bands -> vocal-ish vowels."""
    out = np.zeros_like(x)
    for fc, q, g in freqs_q_gains:
        out += g * bandpass(x, fc, q)
    return out


def sweep_lowpass(x, f_start, f_end, steps=24, order=2):
    """Time-varying lowpass by crossfading a bank of static ones."""
    n = len(x)
    fcs = np.geomspace(f_start, f_end, steps)
    out = np.zeros(n)
    pos = np.linspace(0, steps - 1, n)
    for i, fc in enumerate(fcs):
        w = np.clip(1 - np.abs(pos - i), 0, 1)
        if w.any():
            out += lowpass(x, fc, order) * w
    return out


# ── instruments (each returns mono float array of exactly dur seconds) ─────
def pluck(note, dur, bright=1.0, decay=1.4):
    """Harp / kalimba-ish: additive partials, high ones die first."""
    f0 = hz(note)
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k in range(1, 14):
        fk = f0 * k * (1 + 0.0004 * k * k)  # a hair of stiffness-inharmonicity
        if fk > SR / 2 - 500:
            break
        amp = (1.0 / k ** 1.25) * (bright ** (k - 1))
        out += amp * np.sin(2 * np.pi * fk * t) * np.exp(-t * (decay + 0.9 * (k - 1)))
    out *= np.minimum(1, t / 0.003)  # kill the click
    return fade(out, 0, 0.01)


def bell(note, dur, decay=2.2):
    """Glockenspiel / chime: inharmonic partials."""
    f0 = hz(note)
    while f0 > 1800:  # nothing above ~A6: higher bells read as tinny
        f0 /= 2
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for ratio, amp, dk in [(1, 1, 1), (2.0, .32, 1.2), (2.76, .26, 1.4), (4.1, .09, 2.3), (5.4, .04, 3.2)]:
        out += amp * np.sin(2 * np.pi * f0 * ratio * t) * np.exp(-t * decay * dk)
    out *= np.minimum(1, t / 0.002)
    return fade(out, 0, 0.01)


def marimba(note, dur):
    f0 = hz(note)
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.sin(2 * np.pi * f0 * t) * np.exp(-t * 5.5)
    out += 0.35 * np.sin(2 * np.pi * f0 * 3.93 * t) * np.exp(-t * 14)
    out += 0.12 * np.sin(2 * np.pi * f0 * 9.2 * t) * np.exp(-t * 30)
    out *= np.minimum(1, t / 0.002)
    return fade(out, 0, 0.01)


def flute(note, dur, vib=5.0, vib_depth=0.004, breath=0.05, attack=0.07, release=0.12):
    f0 = hz(note)
    n = int(dur * SR)
    t = np.arange(n) / SR
    vib_amt = vib_depth * np.minimum(1, t / 0.35)  # vibrato blooms in
    f = f0 * (1 + vib_amt * np.sin(2 * np.pi * vib * t))
    ph = phase_of(f, n)
    out = np.sin(2 * np.pi * ph) + 0.28 * np.sin(4 * np.pi * ph) + 0.1 * np.sin(6 * np.pi * ph)
    br = bandpass(noise(n), f0 * 2, 1.2) * breath * 3
    out = (out + br) * adsr(n, attack, 0.05, 0.9, release)
    return out * 0.6


def horn(note, dur, attack=0.12, release=0.2, bright=0.55):
    """Warm brass-ish: saw through a lowpass that opens with the note."""
    f0 = hz(note)
    n = int(dur * SR)
    x = saw_bl(f0, n, 18) + 0.5 * saw_bl(f0 * 1.004, n, 18)
    x = sweep_lowpass(x, f0 * 2.2, f0 * (4 + 6 * bright), steps=8)
    return x * adsr(n, attack, 0.15, 0.85, release) * 0.5


def pad(notes, dur, attack=0.6, release=0.8, detune=0.006, dark=2.5):
    """Lush string-ish pad for a chord (list of notes)."""
    n = int(dur * SR)
    out = np.zeros(n)
    for nt in notes:
        f0 = hz(nt)
        for d in (-detune, 0, detune):
            out += saw_bl(f0 * (1 + d), n, 14) * 0.18
        out += sine(f0 * 0.5, n) * 0.05
    out = lowpass(out, hz(max(notes, key=midi)) * dark, 2)
    return out * adsr(n, attack, 0.3, 0.9, release)


def bass(note, dur, decay=1.8):
    f0 = hz(note)
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.sin(2 * np.pi * f0 * t) + 0.45 * np.sin(4 * np.pi * f0 * t) * np.exp(-t * 4)
    out += 0.2 * np.sin(6 * np.pi * f0 * t) * np.exp(-t * 7)
    return out * np.exp(-t * decay) * np.minimum(1, t / 0.006) * adsr(n, 0.004, 0.1, 1, 0.05) * 0.8


def cello(note, dur, attack=0.1, release=0.2):
    f0 = hz(note)
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.003 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.4))
    x = saw_bl(f, n, 16) + 0.6 * saw_bl(f * 1.003, n, 16)
    x = lowpass(x, f0 * 5, 2)
    return x * adsr(n, attack, 0.2, 0.85, release) * 0.5


# ── percussion ─────────────────────────────────────────────────────────────
def kick(dur=0.35, f_hi=140, f_lo=42, body=0.14):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f_lo + (f_hi - f_lo) * np.exp(-t / 0.035)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / body)
    x += 0.15 * lowpass(noise(n), 1500) * np.exp(-t / 0.01)
    return fade(x, 0, 0.01)


def taiko(dur=0.9, f0=70):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.8 * np.exp(-t / 0.05))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.28)
    x += 0.35 * lowpass(noise(n), 900) * np.exp(-t / 0.03)
    x += 0.25 * np.sin(2 * np.pi * f0 * 1.6 * t) * np.exp(-t / 0.12)
    return fade(x, 0, 0.02)


def snare(dur=0.25, tone=190):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = highpass(noise(n), 1200) * np.exp(-t / 0.07) * 0.7
    x += np.sin(2 * np.pi * tone * t) * np.exp(-t / 0.05) * 0.5
    return fade(x, 0, 0.01)


def hat(dur=0.08, open_=False):
    n = int((0.35 if open_ else dur) * SR)
    t = np.arange(n) / SR
    x = lowpass(highpass(noise(n), 5000), 9500, 1) * np.exp(-t / (0.12 if open_ else 0.022))
    return fade(x, 0, 0.005) * 0.34


def shaker(dur=0.12):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = bandpass(noise(n), 5200, 0.9) * np.minimum(1, t / 0.02) * np.exp(-t / 0.04)
    return fade(x, 0, 0.01) * 0.42


def woodblock(note="E5", dur=0.15):
    f0 = hz(note)
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f0 * t) * np.exp(-t / 0.025) + 0.4 * np.sin(2 * np.pi * f0 * 2.4 * t) * np.exp(-t / 0.015)
    return fade(x, 0, 0.01) * 0.7


# ── spatial ────────────────────────────────────────────────────────────────
def reverb_ir(seconds=1.8, damp=5000, seed=1):
    r = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = np.stack([r.standard_normal(n), r.standard_normal(n)], axis=1)
    ir *= np.exp(-t * (6.9 / seconds))[:, None]
    for c in range(2):
        ir[:, c] = lowpass(ir[:, c], damp, 1)
    ir[:int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))[:, None]
    return ir / (np.sqrt((ir ** 2).sum()) + 1e-9)


def fft_conv(x, ir):
    n = len(x) + len(ir) - 1
    size = 1 << (n - 1).bit_length()
    X = np.fft.rfft(x, size)
    out = np.zeros((n, 2))
    for c in range(2):
        out[:, c] = np.fft.irfft(X * np.fft.rfft(ir[:, c], size), size)[:n]
    return out


def reverb(stereo, wet=0.25, seconds=1.8, damp=5000, loop=False):
    """loop=True folds the tail back onto the start so the clip loops seamlessly."""
    ir = reverb_ir(seconds, damp)
    mono = stereo.mean(axis=1)
    w = fft_conv(mono, ir) * 6.0
    n = len(stereo)
    if loop:
        out_w = np.zeros((n, 2))
        for i in range(0, len(w), n):
            seg = w[i:i + n]
            out_w[:len(seg)] += seg
    else:
        pad_n = len(w) - n
        stereo = np.vstack([stereo, np.zeros((pad_n, 2))])
        out_w = w
    return stereo * (1 - wet * 0.5) + out_w * wet


def pan(mono, p=0.0):
    """p in [-1, 1], equal-power."""
    a = (p + 1) * np.pi / 4
    return np.stack([mono * np.cos(a), mono * np.sin(a)], axis=1)


def echo(stereo, delay=0.3, fb=0.35, taps=4, tone=3500):
    out = stereo.copy()
    d = int(delay * SR)
    cur = stereo
    for i in range(1, taps + 1):
        cur = np.vstack([np.zeros((d, 2)), cur])[:len(stereo)] * fb
        cur = np.stack([lowpass(cur[:, 0], tone, 1), lowpass(cur[:, 1], tone, 1)], axis=1)
        out += np.roll(cur, 0, axis=0) if i % 2 else cur[:, ::-1]
    return out


# ── mixing ─────────────────────────────────────────────────────────────────
class Track:
    """Stereo accumulation buffer with note placement in seconds."""

    def __init__(self, seconds):
        self.n = int(seconds * SR)
        self.buf = np.zeros((self.n, 2))

    def add(self, mono, t, gain=1.0, p=0.0, wrap=False):
        i = int(t * SR)
        st = pan(mono, p) * gain
        if wrap:
            for k in range(0, len(st), self.n):
                seg = st[k:k + self.n]
                j = (i + k) % self.n
                m = min(len(seg), self.n - j)
                self.buf[j:j + m] += seg[:m]
                if m < len(seg):
                    self.buf[:len(seg) - m] += seg[m:]
            return
        if i >= self.n:
            return
        m = min(len(st), self.n - i)
        self.buf[i:i + m] += st[:m]


def normalize(x, peak=0.89, ceiling_soft=True):
    x = x.copy()
    if ceiling_soft:
        x = np.tanh(x * 0.9) / np.tanh(0.9)  # gentle glue
    m = np.max(np.abs(x)) + 1e-9
    return x * (peak / m)


def lufs_ish(x):
    """RMS in dBFS over the non-silent part — good enough to level music vs sfx."""
    mono = x.mean(axis=1) if x.ndim == 2 else x
    w = mono[np.abs(mono) > 0.01 * np.max(np.abs(mono) + 1e-9)]
    return 20 * np.log10(np.sqrt(np.mean(w ** 2)) + 1e-9)


def match_rms(x, target_db, ceiling=0.95):
    cur = lufs_ish(x)
    g = 10 ** ((target_db - cur) / 20)
    y = x * g
    pk = np.max(np.abs(y))
    if pk > ceiling:
        y *= ceiling / pk
    return y


# ── output ─────────────────────────────────────────────────────────────────
def write_wav(path, x, mono=True):
    import wave
    a = x.mean(axis=1) if (x.ndim == 2 and mono) else x
    pcm = (np.clip(a, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1 if a.ndim == 1 else 2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def write_mp3(path, x, bitrate=128):
    import aud
    import os
    import tempfile
    tmp = os.path.join(tempfile.gettempdir(), "boddy_tmp_audio.wav")
    write_wav(tmp, x, mono=False)
    s = aud.Sound.file(tmp)
    s.write(path, SR, 2, aud.FORMAT_S16, aud.CONTAINER_MP3, aud.CODEC_MP3, bitrate)
    os.remove(tmp)


def stereo_of(mono):
    return np.stack([mono, mono], axis=1)


# ── continuous gestures: ONE sound that moves, instead of notes laid end to end ──
def glide_curve(f0, f1, n, shape=1.0):
    t = np.linspace(0, 1, n) ** shape
    return f0 * (f1 / f0) ** t


def harmonic_tone(freq, n, harms=(1, .4, .2, .1)):
    """Additive voice following a per-sample frequency curve (or a scalar)."""
    ph = phase_of(freq, n)
    out = np.zeros(n)
    for k, a in enumerate(harms, 1):
        out += a * np.sin(2 * np.pi * k * ph)
    return out


def swell_env(n, attack, hold, tau):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(attack, 1e-4))
    return e * np.where(t < attack + hold, 1.0, np.exp(-(t - attack - hold) / tau))


def lowpass_sweep(x, f0, f1, steps=10, order=2):
    return sweep_lowpass(x, f0, f1, steps, order)
