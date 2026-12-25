#!/bin/bash
# usage: runcopy.sh <name> <stage> [extra args]
SP=/c/Users/hirschi/AppData/Local/Temp/claude/s/696878946946/scratchpad
N=$1; ST=$2; shift; shift
true
cd $SP/mirror
OUT=C:/Users/hirschi/Documents/GitHub/boddy_game/docs/renders/monsters/$N
mkdir -p $OUT
"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --python tool/blender/owlplant_copy.py -- --out $OUT --stage $ST --cfg C:/Users/hirschi/Documents/GitHub/boddy_game/tool/blender/owlplant_fit_v24.json --noflora "$@" > $SP/$N.log 2>&1
echo done >> $SP/$N.log
