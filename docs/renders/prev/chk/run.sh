B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
cd /c/Users/hirschi/Documents/GitHub/boddy_game
for id in scout_post training_grounds gold_vault trading_post builder_camp healing_hut fish_shop large_house hatchery castle gold_wagon; do
  KIT_POSE=3 BUILD_RENDER_SCALE=3 "$B" -b -P tool/blender/make_building.py -- $id --preview --samples 12 --out docs/renders/prev/chk/$id.png > docs/renders/prev/chk/$id.log 2>&1
  if grep -q Traceback docs/renders/prev/chk/$id.log; then echo "FAIL $id"; grep -A6 Traceback docs/renders/prev/chk/$id.log | tail -8; else echo "ok $id"; fi
done
echo CHKDONE
