#!/bin/bash
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; D="/c/Users/hirschi/Documents/GitHub/boddy_game/docs/renders/monsters/otter_anim"
for s in 0 1 2; do
  "$B" --background --python tool/blender/deflicker.py -- "$D/s$s" --thr 0.10 --passes 1 > "$D/defl_s$s.log" 2>&1
  "$B" --background --python tool/blender/flicker_check.py -- "$D/s$s" --thr 0.10 > "$D/flick_s$s.log" 2>&1
done
echo done > "$D/post_done.txt"
