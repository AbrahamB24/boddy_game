#!/bin/bash
# copies the baked + deflickered otter sheets and the live-ice anchors into the app (stage numbers = code s0..s2)
cd "$(dirname "$0")/../.."
for s in "$@"; do
  src=docs/renders/monsters/otter_anim/s$s; dst=assets/images/monsters/otter_s$s
  mkdir -p $dst
  for v in front back; do for c in calm idle attack hurt; do cp $src/${v}_$c.webp $dst/; done; done
  for h in se ne nw sw; do for c in calm walk; do cp $src/${h}_$c.webp $dst/; done; done
  cp docs/renders/monsters/otter_anim/live/live_s$s.json $dst/ice.json
done
