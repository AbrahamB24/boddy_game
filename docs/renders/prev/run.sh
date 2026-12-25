B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
cd /c/Users/hirschi/Documents/GitHub/boddy_game
for id in large_house breeding_hut training_grounds fish_shop building_plot castle gold_vault; do
  KIT_POSE=3 "$B" -b -P tool/blender/make_building.py -- $id --preview --samples 16 --out docs/renders/prev/$id.png > docs/renders/prev/$id.log 2>&1
  if grep -q Traceback docs/renders/prev/$id.log; then echo "FAIL $id"; grep -A6 Traceback docs/renders/prev/$id.log | head -10; else echo "ok $id"; fi
done
echo PREVDONE
