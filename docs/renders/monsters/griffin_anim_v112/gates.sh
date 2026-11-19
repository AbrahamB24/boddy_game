#!/bin/bash
cd /c/Users/hirschi/Documents/GitHub/boddy_game
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
D=docs/renders/monsters/griffin_anim_v112
W=$(pwd -W)/$D
SEL=0,2,4,6,8,10,12,14,16,18,20,22,24,26,28,30,32,34,36,38
"$B" --background --python $D/s0_montage.py -- $W/s1/front_idle.webp $W/s1_idle_montage.png $SEL > $D/m3.log 2>&1
"$B" --background --python $D/s0_montage.py -- $W/s2/front_idle.webp $W/s2_idle_montage.png $SEL > $D/m4.log 2>&1
for s in 0 1 2; do "$B" --background --python tool/blender/griffin_anim.py -- --stage $s --ground 2>&1 | grep "BELOW" > $D/ground_$s.txt; done
echo d > $D/gates.done
