#!/bin/bash
cd /c/Users/hirschi/Documents/GitHub/boddy_game
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
D=docs/renders/monsters/griffin_anim_v112
for t in .30 .52; do "$B" --background --python tool/blender/griffin_anim.py -- --stage 2 --still $D/n_s2_idle_$t.png --pose idle:$t --view sidel --samples 24 >/dev/null 2>&1; done
for t in .27 .45; do "$B" --background --python tool/blender/griffin_anim.py -- --stage 1 --still $D/n_s1_idle_$t.png --pose idle:$t --view sidel --samples 24 >/dev/null 2>&1; done
echo d > $D/stills2.done
