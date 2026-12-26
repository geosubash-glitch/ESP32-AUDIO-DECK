#!/bin/sh
# Renders every screen from firmware-proposals/fr4_v2/ui_draw.cpp to PNG.
# Usage: build.sh <path to Adafruit-GFX-Library/src>
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
FW="$HERE/../../../../firmware-proposals/fr4_v2"
G="$1"
OUT=$(mktemp -d)
g++ -std=c++17 -O1 -DARDUINO=100 -I"$HERE/stub" -I"$G" -I"$FW" "$HERE/render.cpp" "$FW/ui_draw.cpp" "$G/Adafruit_GFX.cpp" -o "$OUT/render"
"$OUT/render" "$OUT"
python3 "$HERE/topng.py" "$OUT" "$HERE/.."
