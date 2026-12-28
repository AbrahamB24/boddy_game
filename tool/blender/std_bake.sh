#!/bin/sh
# usage: tool/blender/std_bake.sh <monster: dragon|owl|griffin|gorilla> <out dir (abs, forward slashes)> [stages, default 0 1 2]
# Monster-standard bake (docs/monster_standard.md section 5) for the lines on std_anim.py: battle front+back (calm, idle, attack,
# hurt), map (walk, calm, walk_in, walk_out in 4 headings), aura anchors, deflicker (thr .10, ONE pass, originals in _orig),
# flicker gate (limit 1.2 %). Samples: $SAMPLES (default 64). Logs + progress.txt in the out dir, done_s<N>.txt per stage.
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
R=C:/Users/hirschi/Documents/GitHub/boddy_game
M=$1; O=$2; shift; shift
ST=${*:-0 1 2}
SM=${SAMPLES:-64}
mkdir -p "$O"
for s in $ST; do
  D=$O/s$s
  "$B" --background --python $R/tool/blender/${M}_anim.py -- --stage $s --out $D --views front,back --samples $SM > "$O/log_s$s.txt" 2>&1; echo "battle $s $(date +%H:%M)" >> "$O/progress.txt"
  "$B" --background --python $R/tool/blender/${M}_anim.py -- --stage $s --out $D --views map --samples $SM > "$O/log_map_s$s.txt" 2>&1; echo "map $s $(date +%H:%M)" >> "$O/progress.txt"
  "$B" --background --python $R/tool/blender/${M}_anim.py -- --stage $s --aura $D/aura.json > "$O/log_aura_s$s.txt" 2>&1
  "$B" --background --python $R/tool/blender/deflicker.py -- $D --thr 0.10 --passes 1 > "$O/log_defl_s$s.txt" 2>&1
  "$B" --background --python $R/tool/blender/flicker_check.py -- $D --thr 0.10 > "$O/flicker_s$s.txt" 2>&1
  echo "done $s $(date +%H:%M)" >> "$O/progress.txt"
  echo ok > "$O/done_s$s.txt"
done
