#!/bin/bash
# usage: og.sh <outname> <stages> [views] [size]   (voxelise + cached render)
SP=/c/Users/hirschi/AppData/Local/Temp/claude/s/696878946946/scratchpad
cp /c/Users/hirschi/Documents/GitHub/boddy_game/tool/blender/owlgriffin.py /c/Users/hirschi/Documents/GitHub/boddy_game/tool/blender/owlplant.py $SP/mirror/tool/blender/
cd $SP/mirror
OUT=C:/Users/hirschi/Documents/GitHub/boddy_game/docs/renders/monsters/$1
mkdir -p $OUT
BL="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
VW=${3:-front,q,side,back}; SZ=${4:-640}
for s in ${2//,/ }; do
 ( "$BL" --background --python tool/blender/owlgriffin.py -- --out $OUT --stages $s --views none > $SP/$1_v$s.log 2>&1
   "$BL" --background --python tool/blender/owlgriffin.py -- --out $OUT --stages $s --views $VW --size $SZ --samples 12 --cached > $SP/$1_r$s.log 2>&1
   echo done >> $SP/$1_r$s.log ) &
done
wait
