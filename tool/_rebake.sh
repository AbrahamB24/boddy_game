B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
R=C:/Users/hirschi/Documents/GitHub/boddy_game/docs/renders/monsters/tiger_anim
unset TIGER_SOFT
for s in 2 1 0; do
  echo "=== STAGE $s start $(date +%T)"
  "$B" -b -P tool/blender/tiger_anim.py -- --stage $s --out $R/bake2_s$s --views front,back,map --samples 64 2>&1 | tail -3
  "$B" -b -P tool/blender/deflicker.py -- $R/bake2_s$s --thr 0.10 --passes 3 > /dev/null 2>&1
  echo "=== STAGE $s flicker"; "$B" -b -P tool/blender/flicker_check.py -- $R/bake2_s$s 2>&1 | grep -E "FLICKER" | grep -E "<--|CLIPS"
  echo "=== STAGE $s done $(date +%T)"
done
echo REBAKEDONE
