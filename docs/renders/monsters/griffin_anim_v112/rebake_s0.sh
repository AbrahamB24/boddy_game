#!/bin/bash
cd /c/Users/hirschi/Documents/GitHub/boddy_game
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
D=docs/renders/monsters/griffin_anim_v112
while [ ! -f $D/bake.done ]; do sleep 10; done
"$B" --background --python tool/blender/griffin_anim.py -- --stage 0 --out $D/s0b --views front,map --only idle > $D/bake_s0b.log 2>&1
echo d > $D/s0b.done
