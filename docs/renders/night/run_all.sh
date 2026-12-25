#!/bin/bash
# Night run: bake EVERY building (all 4 turns, anim atlas, tables). One log per building; a failure only skips that one.
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
cd /c/Users/hirschi/Documents/GitHub/boddy_game
LIST="${@:-small_house large_house small_wood_camp small_quarry storehouse fish_shop hatchery breeding_hut healing_hut builder_camp scout_post trading_post training_grounds gold_vault guild_hall castle building_plot}"
for id in $LIST; do
  echo "=== $id start $(date +%T)"
  "$B" -b -P tool/blender/make_building.py -- $id --samples 96 > docs/renders/night/$id.log 2>&1
  if grep -q "Traceback" docs/renders/night/$id.log; then echo "!!! $id FAILED"; grep -m3 -A3 "Traceback" docs/renders/night/$id.log | head -8; else echo "=== $id ok $(date +%T)"; fi
done
echo NIGHTDONE
