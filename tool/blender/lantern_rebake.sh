#!/bin/sh
# usage: lantern_rebake.sh <out dir (abs, forward slashes)> [stages: default 2 0 1]
# Full lantern golem bake: battle (front, back) + map, lamp anchors, deflicker, flicker gate. Log + progress in the out dir.
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
R=C:/Users/hirschi/Documents/GitHub/boddy_game
O=$1; shift
ST=${*:-2 0 1}
mkdir -p "$O"
for s in $ST; do
  D=$O/s$s
  "$B" --background --python $R/tool/blender/lantern_anim.py -- --stage $s --out $D --views front,back --samples 48 > "$O/log_s$s.txt" 2>&1; echo "battle $s" >> "$O/progress.txt"
  "$B" --background --python $R/tool/blender/lantern_anim.py -- --stage $s --out $D --views map --samples 48 > "$O/log_map_s$s.txt" 2>&1; echo "map $s" >> "$O/progress.txt"
  "$B" --background --python $R/tool/blender/lantern_anim.py -- --stage $s --lamp $D/lamp.json > "$O/log_lamp_s$s.txt" 2>&1
  "$B" --background --python $R/tool/blender/lantern_anim.py -- --stage $s --lampmap $D/lamp.json >> "$O/log_lamp_s$s.txt" 2>&1
  "$B" --background --python $R/tool/blender/deflicker.py -- $D --thr 0.08 --passes 2 > "$O/log_defl_s$s.txt" 2>&1
  "$B" --background --python $R/tool/blender/flicker_check.py -- $D --thr 0.10 > "$O/flicker_s$s.txt" 2>&1
  echo "done $s" >> "$O/progress.txt"
done
echo ALL > "$O/done.txt"
