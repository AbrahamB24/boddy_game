cd /c/Users/hirschi/Documents/GitHub/boddy_game/tool/blender
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
for id in storehouse trading_post combat_school caravanserai; do
  echo "== $id"
  "$B" -b -P make_building.py -- $id --sheet --samples 24 2>&1 | grep -E "Traceback|Error:|SHEET|line [0-9]+, in"
done
echo SHEETSDONE
