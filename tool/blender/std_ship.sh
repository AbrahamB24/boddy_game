#!/bin/bash
# Ship one baked monster-standard stage into the game (docs/monster_standard.md):
#   bash tool/blender/std_ship.sh <name> <stage> <asset folder>
#   e.g. bash tool/blender/std_ship.sh penguin 0 penguin   -> assets/images/monsters/penguin_s0/
# Source: docs/renders/monsters/<name>_std/s<stage>/ (written by std_bake_queue.sh, needs a DONE line).
# Copies {front,back}_{calm,idle,attack,hurt}.webp, {se,ne,nw,sw}_{calm,walk}.webp and fire.json;
# refuses when anything is missing. Old files in the target folder are kept (old wiring stays valid
# until monster_sheet.dart is switched to MonsterSheetSet.std / stdWalk).
set -e
R=C:/Users/hirschi/Documents/GitHub/boddy_game
name=$1; st=$2; folder=${3:-$1}
D=$R/docs/renders/monsters/${name}_std/s$st
T=$R/assets/images/monsters/${folder}_s$st
grep -q "DONE $name s$st" $R/docs/renders/monsters/standard_pass/queue_status.txt || { echo "not baked: $name s$st"; exit 1; }
files="fire.json"
for v in front back; do for c in calm idle attack hurt; do files="$files ${v}_$c.webp"; done; done
for h in se ne nw sw; do for c in calm walk; do files="$files ${h}_$c.webp"; done; done
for f in $files; do [ -f "$D/$f" ] || { echo "missing $D/$f"; exit 1; }; done
mkdir -p "$T"
for f in $files; do cp "$D/$f" "$T/$f"; done
echo "shipped $name s$st -> $T"
grep -o '"map_frame"[^]]*]' "$D/fire.json" || true
grep -q "assets/images/monsters/${folder}_s$st/" $R/pubspec.yaml || echo "pubspec: add - assets/images/monsters/${folder}_s$st/"
