#!/bin/bash
# Bakes the frost otter (body + claws only; crystals/whiskers are live) stage by stage. Usage: bash tool/blender/otter_bake_all.sh [stages]
B="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
ROOT="$(cd "$(dirname "$0")/../.." && pwd -W)"
for s in ${1:-0 1 2}; do
  OTTER_LIVE=1 "$B" --background --python tool/blender/otter_anim.py -- --stage $s --out "$ROOT/docs/renders/monsters/otter_anim/s$s" \
    --views front,back,map --samples 64 > "$ROOT/docs/renders/monsters/otter_anim/bake_s$s.log" 2>&1
  echo "stage $s finished $(date)" >> "$ROOT/docs/renders/monsters/otter_anim/bake_status.txt"
done
