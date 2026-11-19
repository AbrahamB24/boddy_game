#!/bin/bash
cd /c/Users/hirschi/Documents/GitHub/boddy_game
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
D=docs/renders/monsters/penguin_anim
"$B" --background --python tool/blender/penguin_anim.py -- --stage 2 --out $D/s2 --views front,map --samples 24 > $D/final_s2.log 2>&1
"$B" --background --python tool/blender/penguin_anim.py -- --stage 2 --out $D/s2 --views back --only idle --samples 24 > $D/final_back2.log 2>&1
for s in 0 1; do
  "$B" --background --python tool/blender/penguin_anim.py -- --stage $s --out $D/s$s --views front --samples 24 > $D/final_front$s.log 2>&1
  "$B" --background --python tool/blender/penguin_anim.py -- --stage $s --out $D/s$s --views back --only idle --samples 24 > $D/final_back$s.log 2>&1
done
echo done > $D/final.done
