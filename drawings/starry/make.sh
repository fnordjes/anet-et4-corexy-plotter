#!/usr/bin/env bash
# Rebuild Starry Knot. The house model is not in this repo: bash make.sh path/to/house-3d.html
set -euo pipefail
model=$(realpath "$1"); cd "$(dirname "$0")"; mkdir -p ../build
PY=../../pipeline/.venv/Scripts/python; [ -x "$PY" ] || PY=../../pipeline/.venv/bin/python
node export.mjs "$(cygpath -m "$model" 2>/dev/null || echo "$model")" ../build/house.json
$PY crazy.py ../build/house.json ../build/house.svg
$PY rotate.py ../build/house.svg
$PY sign.py
$PY ../gcode.py starry-1-black.svg starry-2-yellow.svg starry-3-red.svg starry-4-lilac.svg starry-5-green.svg
sed -i 's/^G4 P350/G4 P200/' starry-1-black.gcode
# the lettering is too small for gcode.py's simplification
sed 's/filter --min-length 1mm //; s/linesimplify -t 0.02mm //; s/parents\[1\]/parents[2]/' ../gcode.py > ../build/gcode_fine.py
$PY ../build/gcode_fine.py starry-6-sign.svg
sed -i 's/F2400/F1200/' starry-6-sign.gcode
$PY ../preview.py preview.svg "starry-2-yellow.gcode=#ffd400=1.3" "starry-3-red.gcode=#e0604a=1.3" "starry-4-lilac.gcode=#a884e0=1.3" "starry-5-green.gcode=#3aa550=1.3" "starry-1-black.gcode=#111=.35" "starry-6-sign.gcode=#111=.35"
# turn the preview upright
sed -i 's|viewBox="0 0 210 297" width="630" height="891">|viewBox="0 0 297 210" width="891" height="630"><g transform="matrix(0 1 -1 0 297 0)">|; s|</svg>|</g></svg>|' preview.svg
