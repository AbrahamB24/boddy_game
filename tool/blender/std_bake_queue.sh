#!/bin/bash
# Monster-standard bake queue (docs/monster_standard.md): for every item "<anim script>:<name>:<stage>" in order
#   battle front+back (calm, idle, attack, hurt) -> map (walk, walk_in, walk_out, calm in 4 headings) -> live anchors fire.json
#   -> deflicker (thr .10, 1 pass, originals in _orig) -> flicker_check (limit 1.2 %).
# Output: docs/renders/monsters/<name>_std/s<stage>/ ; progress in docs/renders/monsters/standard_pass/queue_status.txt
# Nothing is copied into assets/: shipping goes with the Flutter wiring (tool/blender/std_ship.sh).
#   bash tool/blender/std_bake_queue.sh            reads items line by line from docs/renders/monsters/standard_pass/queue.txt
#   (append lines while it runs; a line END stops it; an item that has a DONE line in the status file is skipped)
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
R=C:/Users/hirschi/Documents/GitHub/boddy_game
S=$R/docs/renders/monsters/standard_pass/queue_status.txt
SAMPLES=${STD_SAMPLES:-64}
mkdir -p "$R/docs/renders/monsters/standard_pass"
Q=$R/docs/renders/monsters/standard_pass/queue.txt
i=0
while true; do
  it=$(sed -n "$((i+1))p" "$Q" 2>/dev/null | tr -d "\r")
  if [ -z "$it" ]; then sleep 60; continue; fi
  i=$((i+1))
  [ "$it" = END ] && break
  IFS=: read -r py name st <<< "$it"
  grep -q "DONE $name s$st" "$S" 2>/dev/null && continue
  D=$R/docs/renders/monsters/${name}_std/s$st
  mkdir -p "$D"
  echo "$(date '+%F %T') START $name s$st" >> "$S"
  if [ ! -f "$D/battle.ok" ]; then
    "$B" --background --python $R/tool/blender/$py -- --stage $st --out $D --views front,back --samples $SAMPLES > "$D/log_battle.txt" 2>&1
    if grep -qE "Traceback|EXCEPTION|Malloc returns null" "$D/log_battle.txt" || ! grep -q "^done" "$D/log_battle.txt"; then
      echo "$(date '+%F %T') FAIL battle $name s$st" >> "$S"; continue
    fi
    touch "$D/battle.ok"; echo "$(date '+%F %T') battle $name s$st" >> "$S"
  fi
  if [ ! -f "$D/map.ok" ]; then
    "$B" --background --python $R/tool/blender/$py -- --stage $st --out $D --views map --samples $SAMPLES > "$D/log_map.txt" 2>&1
    if grep -qE "Traceback|EXCEPTION|Malloc returns null" "$D/log_map.txt" || ! grep -q "^done" "$D/log_map.txt"; then
      echo "$(date '+%F %T') FAIL map $name s$st" >> "$S"; continue
    fi
    touch "$D/map.ok"; echo "$(date '+%F %T') map $name s$st" >> "$S"
  fi
  "$B" --background --python $R/tool/blender/$py -- --stage $st --fire $D/fire.json > "$D/log_fire.txt" 2>&1
  "$B" --background --python $R/tool/blender/deflicker.py -- $D --thr 0.10 --passes 1 > "$D/log_defl.txt" 2>&1
  "$B" --background --python $R/tool/blender/flicker_check.py -- $D --thr 0.10 > "$D/log_flicker.txt" 2>&1
  echo "$(date '+%F %T') DONE $name s$st $(grep -iE 'worst|fail' "$D/log_flicker.txt" | tail -2 | tr '\n' ' ')" >> "$S"
done
echo "$(date '+%F %T') QUEUE END" >> "$S"
