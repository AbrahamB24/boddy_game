#!/bin/bash
cd /c/Users/hirschi/Documents/GitHub/boddy_game
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
D=docs/renders/monsters/griffin_anim_v112
for s in 0 1 2; do "$B" --background --python tool/blender/griffin_anim.py -- --stage $s --out $D/s$s --views front,map > $D/bake_s$s.log 2>&1; done
echo d > $D/bake.done
