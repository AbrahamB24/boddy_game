"""Render the background themes to assets/music/*.mp3 + loop-seam report.

    blender -b --python tool/audio/build_music.py -- [out_dir] [report_dir] [theme ...]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from synth import *
import analyze
import music

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = argv[0] if argv else os.path.join(ROOT, "assets", "music")
REP = argv[1] if len(argv) > 1 else os.path.join(ROOT, "docs", "qa", "audio")
only = argv[2:]
os.makedirs(OUT, exist_ok=True)
os.makedirs(REP, exist_ok=True)

items = []
for name, fn in music.THEMES.items():
    if only and name not in only:
        continue
    print("rendering", name)
    x = fn()
    st = analyze.stats(x)
    print(f"  dur {st['dur']:.1f}s peak {st['peak_db']:.1f} rms {st['rms_db']:.1f} clip {st['clip']} "
          f"dc {st['dc']:+.5f} seam-ratio {analyze.seam(x):.1f}")
    write_mp3(os.path.join(OUT, f"theme_{name}.mp3"), x, 96)
    items.append((name, x))
analyze.contact_sheet(os.path.join(REP, "music_sheet.png"), items, cols=1, width=900, height=110)
print("done ->", OUT)
