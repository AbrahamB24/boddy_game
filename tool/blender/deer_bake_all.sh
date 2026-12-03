#!/bin/bash
# Full bake of the deer line: per stage front (idle, attack, hurt), back (idle) at game resolution, map (walk, idle) at half size.
# usage: bash tool/blender/deer_bake_all.sh "1 0 2"      (stage order)   -> docs/renders/monsters/deer_anim/s<stage>
B="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
LOG=${LOG:-/tmp/deer_bake.log}
for s in ${1:-"1 0 2"}; do
  O=docs/renders/monsters/deer_anim/s$s
  echo "$(date +%T) stage $s front" >> $LOG
  "$B" --background --python tool/blender/deer_anim.py -- --stage $s --out $O --views front --only idle,attack,hurt --samples 32 > /dev/null 2>&1
  echo "$(date +%T) stage $s back" >> $LOG
  "$B" --background --python tool/blender/deer_anim.py -- --stage $s --out $O --views back --only idle --samples 32 > /dev/null 2>&1
  echo "$(date +%T) stage $s map" >> $LOG
  "$B" --background --python tool/blender/deer_anim.py -- --stage $s --out $O --views map --only walk,idle --samples 24 --scale 0.5 > /dev/null 2>&1
  echo "$(date +%T) stage $s DONE" >> $LOG
done
echo ALLDONE >> $LOG
