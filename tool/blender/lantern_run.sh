#!/bin/sh
# usage: lantern_run.sh vN [stages] [samples]  -> render + compare (cmp/ov/iou) into docs/renders/monsters/lantern_vN
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
R=C:/Users/hirschi/Documents/GitHub/boddy_game
V=$1; ST=${2:-0,1,2}; SM=${3:-12}
"$B" --background --python $R/tool/blender/lantern.py -- --out $R/docs/renders/monsters/lantern_$V --stages $ST --samples $SM --size 330 $4 $5 2>&1 | grep -i "fail\|error\|Traceback" 
"$B" --background --python $R/tool/blender/lantern_cmp.py -- $R/docs/renders/monsters/lantern_$V $R/docs/renders/monsters/lantern_$V/c $ST front,q,side,back 230 2>&1 | grep IoU
