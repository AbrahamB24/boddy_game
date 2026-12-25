B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
cd /c/Users/hirschi/Documents/GitHub/boddy_game
for i in 0 1 2 3 4 5; do
  ph=$(awk "BEGIN{print $i/6}")
  SHOWCASE_PHASE=$ph BUILD_RENDER_SCALE=6 "$B" -b -P tool/blender/make_building.py -- showcase --preview --samples 32 --out C:/Users/hirschi/Documents/GitHub/boddy_game/docs/renders/showcase/f$i.png > docs/renders/showcase/_log$i.txt 2>&1
  echo "frame $i done $(date +%T)"
done
echo ALLDONE
