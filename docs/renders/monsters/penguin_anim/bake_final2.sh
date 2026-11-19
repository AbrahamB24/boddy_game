#!/bin/bash
cd /c/Users/hirschi/Documents/GitHub/boddy_game
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
D=docs/renders/monsters/penguin_anim
"$B" --background --python tool/blender/penguin_anim.py -- --stage 1 --out $D/s1 --views front --samples 24 > $D/final2_front1.log 2>&1
"$B" --background --python tool/blender/penguin_anim.py -- --stage 1 --out $D/s1 --views back --only idle --samples 24 > $D/final2_back1.log 2>&1
"$B" --background --python tool/blender/penguin_anim.py -- --stage 2 --out $D/s2 --views front --samples 24 > $D/final2_front2.log 2>&1
"$B" --background --python tool/blender/penguin_anim.py -- --stage 2 --out $D/s2 --views back --only idle --samples 24 > $D/final2_back2.log 2>&1
"$B" --background --python tool/blender/penguin_anim.py -- --stage 2 --out $D/s2 --views map --samples 24 > $D/final2_map2.log 2>&1
echo done > $D/final2.done
