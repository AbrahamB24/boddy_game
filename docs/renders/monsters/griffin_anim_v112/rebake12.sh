#!/bin/bash
cd /c/Users/hirschi/Documents/GitHub/boddy_game
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
D=docs/renders/monsters/griffin_anim_v112
W=$(pwd -W)/$D
SEL=0,2,4,6,8,10,12,14,16,18,20,22,24,26,28,30,32,34
"$B" --background --python tool/blender/griffin_anim.py -- --stage 2 --ground 2>&1 | grep -E "BELOW|idle" > $D/ground_new2.txt
"$B" --background --python tool/blender/griffin_anim.py -- --stage 1 --ground 2>&1 | grep -E "BELOW|idle" > $D/ground_new1.txt
"$B" --background --python tool/blender/griffin_anim.py -- --stage 1 --out $D/s1b --views front,map --only idle > $D/bake_s1b.log 2>&1
"$B" --background --python tool/blender/griffin_anim.py -- --stage 2 --out $D/s2b --views front,map --only idle > $D/bake_s2b.log 2>&1
"$B" --background --python $D/s0_montage.py -- $W/s1b/front_idle.webp $W/s1b_idle_montage.png $SEL > $D/m5.log 2>&1
"$B" --background --python $D/s0_montage.py -- $W/s2b/front_idle.webp $W/s2b_idle_montage.png $SEL > $D/m6.log 2>&1
echo d > $D/rebake12.done
