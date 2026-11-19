#!/bin/bash
cd /c/Users/hirschi/Documents/GitHub/boddy_game
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
D=docs/renders/monsters/penguin_anim
while [ ! -f $D/bake.done ]; do sleep 30; done
for s in 0 1; do
  "$B" --background --python tool/blender/penguin_anim.py -- --stage $s --out $D/s$s --views front --samples 24 > $D/rebake_front$s.log 2>&1
  "$B" --background --python tool/blender/penguin_anim.py -- --stage $s --out $D/s$s --views back --only idle --samples 24 > $D/rebake_back$s.log 2>&1
done
echo done > $D/rebake.done
