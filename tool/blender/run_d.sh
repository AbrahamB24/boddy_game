cd /c/Users/hirschi/Documents/GitHub/boddy_game/tool/blender
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
for id in hatchery2 breeding_hut2 builder_camp2; do
  echo "== $id"
  "$B" -b -P building_mockups.py -- $id ../../docs/renders/mockups/$id 2>&1 | grep -E "Traceback|Error:|FAILED|line [0-9]+, in"
done
echo DDONE
