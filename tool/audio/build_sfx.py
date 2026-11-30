"""Render every new SFX into assets/sfx/*.wav (mono, 16 bit) and report levels.

    blender -b --python tool/audio/build_sfx.py -- [out_dir] [report_dir]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from synth import *
import sfx
import sfx2
import sfx3
import sfx4
import analyze

# Later passes override earlier ones (sfx3 = the 2026-11-30 warmth/one-gesture rework).
CUES = {**sfx.ALL, **sfx2.ALL, **sfx3.OVERRIDES, **sfx4.ALL}
# The six oldest UI cues are played through FeelEvent (WAV), not through the Sfx enum.
LEGACY = {"tap", "place", "success", "collect", "fanfare", "deny"}
# The three element swings that were missing; the game looks them up by element
# name (Feel.attackSound), so they are NOT part of the generated Sfx enum.
ELEMENT_SWINGS = {"ice_attack", "lightning_attack", "stone_attack"}


argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = argv[0] if argv else os.path.join(ROOT, "assets", "sfx")
REP = argv[1] if len(argv) > 1 else os.path.join(ROOT, "docs", "qa", "audio")
os.makedirs(OUT, exist_ok=True)
os.makedirs(REP, exist_ok=True)

def _ref_attack_db():
    """Mean RMS of the shipped element clips, so the new ones sit at the same level."""
    import aud
    vals = []
    for el in ("fire", "water", "plant", "light", "shadow", "neutral"):
        p = os.path.join(OUT, el + "_attack.mp3")
        if os.path.exists(p):
            d = aud.Sound.file(p).data()
            m = d.mean(axis=1) if d.ndim == 2 else d
            vals.append(analyze.stats(m)["rms_db"])
    return float(np.mean(vals)) if vals else -17.0


ATTACK_DB = _ref_attack_db()
print("reference element-attack RMS:", round(ATTACK_DB, 1), "dB")

# RMS target (dBFS) per category. The pre-existing UI cues sit at about -13 dB RMS,
# so everything is levelled to that family; jingles and big moments run hotter.
RMS = {"ui_": -20, "xp_": -21, "turn_": -19, "miss": -20, "hit_": -14, "coin": -18, "message": -18,
       "victory": -15, "defeat": -16, "levelup": -15, "evolve": -15, "hatch": -16, "catch_success": -16,
       "impact_": -16, "status_": -17, "debuff_": -18, "buff_": -17, "regen": -19, "drain": -17, "recoil": -16,
       "tick_": -20, "skip": -19, "effective": -17, "resisted": -18, "battle_start": -15, "ap_": -18,
       "switch": -18, "item_": -18, "flee": -18, "attack_wide": -16,
       "welcome": -17, "pvp_": -16, "energy_": -18, "page": -24, "paper": -22, "breed_": -18,
       "research": -16, "hospital_": -17,
       "tap": -19, "place": -18, "success": -17, "collect": -17, "fanfare": -15, "deny": -18}


WET = {  # room for the bell-ish ones; hits stay dry and punchy
    "welcome": 0.25, "research_done": 0.2, "hospital_done": 0.22, "hospital_revive": 0.25, "breed_start": 0.2,
    "levelup": 0.28, "evolve": 0.3, "heal": 0.25, "catch_success": 0.28, "hatch": 0.25, "victory": 0.22,
    "defeat": 0.3, "build_done": 0.18, "upgrade": 0.2, "coin": 0.15, "coins_big": 0.15, "message": 0.2,
    "status_sleep": 0.2, "status_freeze": 0.15, "battle_start": 0.2, "cry_light": 0.25, "cry_shadow": 0.25,
    "cry_stone": 0.2, "buff_armor": 0.15, "cry_large": 0.2, "cry_roar": 0.25, "buff": 0.15, "debuff": 0.15, "turn_start": 0.15,
}


# Low-pass roof per cue family (Hz). Noise-based cues (hits, throws, ticks) carry the
# most shimmer, so they get the lowest roof; tonal cues keep more air.
LP = {"hit_": 5200, "impact_": 5800, "tick_": 3500, "ice_attack": 5500, "lightning_attack": 6000,
      "stone_attack": 6000, "catch_throw": 5500, "attack_wide": 6000, "miss": 5000, "egg_crack": 6500,
      "flee": 5500, "status_": 7000, "cry_": 7500, "remove": 6000, "switch": 6500, "ui_": 7000, "drain": 6500,
      "tap": 6500, "page": 5000, "paper": 6000}


def lp_for(name):
    for k, v in LP.items():
        if name.startswith(k):
            return v
    return 9000


def rms_for(name):
    if name in ELEMENT_SWINGS:
        return ATTACK_DB
    for k, v in RMS.items():
        if name.startswith(k):
            return v
    return -17.0


def _camel(n):
    p = n.split("_")
    return p[0] + "".join(w.capitalize() for w in p[1:])


items = []
manifest = {}
print(f"{'name':16} {'dur':>5} {'peak':>7} {'rms':>7} {'clip':>4} {'tail':>7}  hf = share of energy above 5 kHz, dB")
for name, fn in CUES.items():
    x = fn()
    if name in WET:
        s = reverb(stereo_of(x), WET[name], 1.1, 4500)
        x = s.mean(axis=1)
    x = fade(x, 0.001, 0.02)
    # No saturation (it was adding the 'overdriven' edge) and a gentle roof at 9 kHz
    # (the 'blechern' part): everything stays warm, with headroom to 0.8.
    x = lowpass(x, lp_for(name), 2)
    x = match_rms(x, rms_for(name), ceiling=0.8)
    # trim trailing silence (keep 30 ms)
    keep = np.where(np.abs(x) > 0.002)[0]
    if len(keep):
        x = x[: min(len(x), keep[-1] + int(0.03 * SR))]
        x = fade(x, 0, 0.02)
    # Long clips ship as MP3 (a 4 s WAV is 350 KB on the web); short percussive
    # ones stay WAV so there is no encoder delay on the first sample.
    ext = "wav" if name in LEGACY else ("mp3" if (len(x) / SR > 0.9 or name in ELEMENT_SWINGS) else "wav")
    for old in (name + ".wav", name + ".mp3"):
        q = os.path.join(OUT, old)
        if os.path.exists(q):
            os.remove(q)
    if ext == "mp3":
        write_mp3(os.path.join(OUT, name + ".mp3"), stereo_of(x), 80)
    else:
        write_wav(os.path.join(OUT, name + ".wav"), x)
    if name not in ELEMENT_SWINGS and name not in LEGACY:  # looked up by element / FeelEvent, not via Sfx
        manifest[name] = ext
    st = analyze.stats(x)
    print(f"{name:16} {st['dur']:5.2f} {st['peak_db']:7.1f} {st['rms_db']:7.1f} {st['clip']:4d} {st['tail_db']:7.1f} hf {analyze.hf_db(x):6.1f}")
    items.append((name, x))

# Reference: existing clips, so we can compare loudness.
import wave
for ref in ["tap", "place", "success", "collect", "fanfare", "deny"]:
    p = os.path.join(OUT, ref + ".wav")
    if os.path.exists(p):
        w = wave.open(p)
        d = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float) / 32768
        if w.getnchannels() == 2:
            d = d.reshape(-1, 2).mean(axis=1)
        st = analyze.stats(d)
        print(f"[existing] {ref:8} {st['dur']:5.2f} {st['peak_db']:7.1f} {st['rms_db']:7.1f}")

for i in range(0, len(items), 12):
    analyze.contact_sheet(os.path.join(REP, f"sfx_sheet_{i // 12 + 1}.png"), items[i:i + 12], cols=2, height=60)
# ── variants: the cues heard hundreds of times get 2-3 slightly different takes ──
# (resampled a few percent up/down, +-1 dB), so repetition does not tire the ear.
VARIANTS = {"tap": 3, "ui_open": 2, "ui_close": 2, "ui_tab": 2, "hit_light": 3, "hit_heavy": 3, "hit_crit": 2,
            "miss": 2, "turn_start": 2, "coin": 2, "xp_tick": 2, "tick_burn": 2, "tick_poison": 2, "tick_generic": 2,
            "catch_shake": 3, "switch_in": 2, "impact_fire": 2, "impact_ice": 2, "impact_plant": 2,
            "impact_lightning": 2, "impact_water": 2, "impact_stone": 2, "impact_light": 2, "impact_shadow": 2,
            "place": 2, "collect": 2, "success": 2}
TAKES = [(0.955, -0.8), (1.045, 0.7), (0.985, -0.3)]
variants = {}
cache = {}
for name, x in items:
    cache[name] = x
for name, count in VARIANTS.items():
    base = cache.get(name)
    if base is None:
        continue
    ext = manifest.get(name) or "wav"
    paths = []
    for k in range(count):
        f, db = TAKES[k]
        idx = np.arange(0, len(base) - 1, f)
        v = np.interp(idx, np.arange(len(base)), base) * 10 ** (db / 20)
        v = fade(v, 0.001, 0.02)
        nm = f"{name}_v{k + 2}"
        if ext == "mp3":
            write_mp3(os.path.join(OUT, nm + ".mp3"), stereo_of(v), 80)
        else:
            write_wav(os.path.join(OUT, nm + ".wav"), v)
        paths.append(f"sfx/{nm}.{ext}")
    variants[name] = [f"sfx/{name}.{ext}"] + paths

# ── priority (what survives when too many cues play at once) and length ──
PRIORITY = {"victory": 5, "defeat": 5, "levelup": 5, "evolve": 5, "hatch": 5, "catch_success": 5, "battle_start": 5,
            "faint": 4, "cry_": 4, "build_": 4, "upgrade": 4, "coins_big": 4, "welcome": 4, "pvp_": 4, "research": 4,
            "hit_": 3, "impact_": 3, "status_": 3, "debuff": 3, "buff": 3, "drain": 3, "recoil": 3, "heal": 3,
            "effective": 3, "resisted": 3, "catch_": 3, "egg_": 3, "flee": 3, "remove": 3, "message": 3, "energy_": 3,
            "hospital_": 3, "breed_": 3, "turn_": 2, "coin": 2, "miss": 2, "regen": 2, "switch": 2, "item_": 2,
            "attack_wide": 2, "ui_": 1, "tap": 1, "tick_": 1, "ap_": 1, "skip": 1, "xp_": 1, "page": 1, "paper": 1}


def priority_of(n):
    if n in PRIORITY:
        return PRIORITY[n]
    best = max((k for k in PRIORITY if n.startswith(k)), key=len, default=None)
    return PRIORITY[best] if best else 2


lengths = {n: int(len(x) / SR * 1000) for n, x in items}

# Generated Dart manifest: one enum value per clip, so call sites cannot typo a name.
dart = ["// GENERATED by tool/audio/build_sfx.py - do not edit by hand.", "",
        "/// Every one-shot cue produced by tool/audio (played via Feel.sfx).", "enum Sfx {"]
dart += [f"  {_camel(n)}," for n in manifest]
dart += ["  ;", "", "  /// Asset path relative to assets/, as AssetSource expects (the first take)."]
dart += ["  String get asset => assets.first;", "", "  /// Every take of this cue (the frequent ones have 2-3 slightly different versions).",
         "  List<String> get assets => switch (this) {"]
for n, e in manifest.items():
    takes = variants.get(n, [f"sfx/{n}.{e}"])
    dart.append(f"    Sfx.{_camel(n)} => const [" + ", ".join(f"'{t}'" for t in takes) + "],")
dart += ["  };", "", "  /// 1 (background) to 5 (must be heard): what survives when too many cues play at once.",
         "  int get priority => switch (this) {"]
dart += [f"    Sfx.{_camel(n)} => {priority_of(n)}," for n in manifest]
dart += ["  };", "", "  /// Length of the clip, to know how long it occupies a voice.", "  int get lengthMs => switch (this) {"]
dart += [f"    Sfx.{_camel(n)} => {lengths[n]}," for n in manifest]
dart += ["  };", "}", ""]
dart += ["/// Takes of the cues played through FeelEvent / attackSound rather than through [Sfx].",
         "const Map<String, List<String>> kLegacyTakes = {"]
for n in sorted(LEGACY):
    takes = variants.get(n)
    if takes:
        dart.append(f"  '{n}': [" + ", ".join(f"'{t}'" for t in takes) + "],")
dart += ["};", "", "/// Lengths (ms) of the FeelEvent cues.", "const Map<String, int> kLegacyLengthMs = {"]
dart += [f"  '{n}': {lengths[n]}," for n in sorted(LEGACY)]
dart += ["};", ""]
open(os.path.join(ROOT, "lib", "core", "ui", "sfx.g.dart"), "w", encoding="utf-8").write("\n".join(dart))
print("manifest ->", len(manifest), "clips")
print("done ->", OUT)
