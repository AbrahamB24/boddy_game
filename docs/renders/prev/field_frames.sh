B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
cd /c/Users/hirschi/Documents/GitHub/boddy_game
mkdir -p docs/renders/prev/ff
for p in $(seq 0 29); do
  KIT_POSE=$p BUILD_RENDER_SCALE=3 "$B" -b -P tool/blender/make_building.py -- fountain_field --preview --samples 12 --out docs/renders/prev/ff/f$(printf %02d $p).png > docs/renders/prev/ff/f$p.log 2>&1
  if grep -q Traceback docs/renders/prev/ff/f$p.log; then echo "FAIL $p"; else echo "ok $p"; fi
done
echo FFDONE
