B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
R=C:/Users/hirschi/Documents/GitHub/boddy_game/docs/renders/monsters/tiger_anim
for s in 1 0; do
  "$B" -b -P tool/blender/deflicker.py -- $R/bake2_s$s --thr 0.10 --passes 3 > /dev/null 2>&1
  echo "== bake2_s$s"; "$B" -b -P tool/blender/flicker_check.py -- $R/bake2_s$s 2>&1 | grep FLICKER | grep -E "<--|CLIPS"
done
echo D2DONE
