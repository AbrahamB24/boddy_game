"""Objective checks for audio we cannot listen to: levels, clipping, DC, tail
silence, loop seam, and a spectrogram PNG (numpy + zlib only)."""
import struct
import zlib
import numpy as np
from synth import SR


def stats(x):
    mono = x.mean(axis=1) if x.ndim == 2 else x
    pk = float(np.max(np.abs(mono)) + 1e-12)
    act = mono[np.abs(mono) > 0.02 * pk]
    rms = float(np.sqrt(np.mean(act ** 2)) + 1e-12) if len(act) else 1e-12
    return {
        "dur": len(mono) / SR,
        "peak_db": 20 * np.log10(pk),
        "rms_db": 20 * np.log10(rms),
        "dc": float(np.mean(mono)),
        "clip": int(np.sum(np.abs(mono) >= 0.999)),
        "tail_db": 20 * np.log10(float(np.max(np.abs(mono[-int(0.02 * SR):])) + 1e-12)),
    }


def seam(x, win=0.01):
    """Click risk at a loop point: jump between last and first sample vs. local slope."""
    mono = x.mean(axis=1) if x.ndim == 2 else x
    jump = abs(float(mono[0] - mono[-1]))
    slope = float(np.mean(np.abs(np.diff(mono[: int(win * SR)]))) + 1e-9)
    return jump / slope


def _png(path, rgb):
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)


def spectrogram_rgb(x, width=520, height=120, fmax=12000):
    mono = x.mean(axis=1) if x.ndim == 2 else x
    n_fft = 1024
    hop = max(1, (len(mono) - n_fft) // width)
    win = np.hanning(n_fft)
    cols = []
    for i in range(width):
        seg = mono[i * hop:i * hop + n_fft]
        if len(seg) < n_fft:
            seg = np.pad(seg, (0, n_fft - len(seg)))
        cols.append(np.abs(np.fft.rfft(seg * win)))
    S = np.array(cols).T
    kmax = int(fmax / (SR / 2) * S.shape[0])
    S = S[:kmax][::-1]
    S = 20 * np.log10(S + 1e-6)
    S = np.clip((S - (S.max() - 70)) / 70, 0, 1)
    idx = np.linspace(0, S.shape[0] - 1, height).astype(int)
    S = S[idx]
    r = np.clip(S * 2.2, 0, 1)
    g = np.clip(S * 2.2 - 0.8, 0, 1)
    b = np.clip(0.35 + S * 0.9 - S ** 2 * 0.5, 0, 1) * (S > 0.02)
    img = np.stack([r, g, b], axis=2)
    # waveform strip
    wave_h = 28
    strip = np.zeros((wave_h, width, 3))
    env = np.array([np.max(np.abs(mono[i * (len(mono) // width):(i + 1) * (len(mono) // width)] if len(mono) >= width else mono))
                    for i in range(width)])
    env = env / (env.max() + 1e-9)
    for xcol, e in enumerate(env):
        hh = int(e * (wave_h // 2))
        strip[wave_h // 2 - hh:wave_h // 2 + hh + 1, xcol] = (0.4, 0.8, 0.4)
    return (np.vstack([strip, img]) * 255).astype(np.uint8)


def contact_sheet(path, items, cols=2, width=520, height=90):
    """items: [(name, array)] -> one PNG, spectrogram per item with a gap."""
    tiles = [spectrogram_rgb(x, width, height) for _, x in items]
    rows = []
    gap = np.full((6, width * cols + 6 * (cols - 1), 3), 20, np.uint8)
    for i in range(0, len(tiles), cols):
        row = tiles[i:i + cols]
        while len(row) < cols:
            row.append(np.zeros_like(tiles[0]))
        parts = []
        for j, t in enumerate(row):
            parts.append(t)
            if j < cols - 1:
                parts.append(np.full((t.shape[0], 6, 3), 20, np.uint8))
        rows.append(np.hstack(parts))
        rows.append(gap)
    _png(path, np.vstack(rows))


def hf_db(x, cutoff=5000):
    """Share of the energy above `cutoff`, in dB relative to the whole clip.
    The number behind 'klingt blechern': shiny clips sit near -10 dB or higher,
    warm ones below about -25 dB."""
    mono = x.mean(axis=1) if x.ndim == 2 else x
    spec = np.abs(np.fft.rfft(mono)) ** 2
    f = np.fft.rfftfreq(len(mono), 1 / SR)
    return 10 * np.log10(spec[f > cutoff].sum() / (spec.sum() + 1e-12) + 1e-12)
