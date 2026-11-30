#!/usr/bin/env bash
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
out="$1"
test ! -e "$out"
mkdir -m 700 "$out"
g++ -std=c++17 -O2 -fPIC -fvisibility=hidden -shared -Wl,-Bsymbolic -pthread \
  "$src/layer.cpp" -o "$out/libgt_fire34_draw.so"
cp "$src/VkLayer_GT_fire34_draw.json" "$out/"
test -s "$out/libgt_fire34_draw.so"
