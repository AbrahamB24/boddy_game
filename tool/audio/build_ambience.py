"""Render the quiet world loops to assets/ambience/*.mp3.

    blender -b --python tool/audio/build_ambience.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from synth import *
import analyze
import ambience

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "assets", "ambience")
os.makedirs(OUT, exist_ok=True)

for name, fn in ambience.ALL.items():
    x = fn()
    x = lowpass(x, 8000, 2)
    # Ambience is a bed, not an event: very low level, no peak ever near the effects.
    x = match_rms(x, -33.0, ceiling=0.5)
    st = analyze.stats(x)
    print(f"{name:14} {st['dur']:5.1f}s peak {st['peak_db']:6.1f} rms {st['rms_db']:6.1f} seam {analyze.seam(x):.1f}")
    s2 = reverb(stereo_of(x), 0.18, 1.2, 4000, loop=True)
    write_mp3(os.path.join(OUT, name + ".mp3"), s2, 64)
print("done ->", OUT)
