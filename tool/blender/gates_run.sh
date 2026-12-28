#!/bin/bash
# usage: gates_run.sh <name>_anim.py "<stages>" "<gate flags>"  -> runs every gate per stage, prints a summary line per gate
# e.g. bash tool/blender/gates_run.sh turtle_anim.py "0 1 2" "--seams --ground --clearance"
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
R=C:/Users/hirschi/Documents/GitHub/boddy_game
for s in $2; do
  for g in $3; do
    out=$("$B" --background --python $R/tool/blender/$1 -- --stage $s $g 2>&1)
    sum=$(echo "$out" | grep -E "WORST|BELOW GROUND|CLEARANCE|DETACHED|SLIDE|Traceback|Error" | tr '\n' ' ' | cut -c1-300)
    echo "$1 s$s $g: $sum"
  done
done
