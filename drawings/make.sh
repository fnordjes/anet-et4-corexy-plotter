#!/usr/bin/env bash
# Rebuild every drawing. Once before: npm install, and the pipeline's venv with its requirements.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p build
PY=../pipeline/.venv/Scripts/python; [ -x "$PY" ] || PY=../pipeline/.venv/bin/python
draw() { # name, title, baseline, pens (file suffixes), preview colours, scene arguments...
  local n=$1 t=$2 y=$3 a=$4 b=$5 ca=$6 cb=$7 seed=$8 variant=${9:-}
  node $n.mjs $seed build/$n.json $variant
  if [ -f build/$n-scene.json ]; then cp build/$n-scene.json $n/; fi  # Aerial starts from its scene file
  $PY hatch_$n.py build/$n.json build/$n
  mv build/$n-$a.svg build/$n-$b.svg $n/
  $PY gcode.py $n/$n-$a.svg $n/$n-$b.svg
  $PY sign.py "$t" $y $n/$n-3-sign.gcode
  $PY preview.py $n/preview.svg "$n/$n-$a.gcode=$ca=1.3" "$n/$n-$b.gcode=$cb=1.3" "$n/$n-3-sign.gcode=#111=.5"
}
draw dissolve Dissolve 268 1-red 2-blue '#ee6a1f' '#2c5bb0' 7
draw summit Summit 277 1-yellow 2-green '#f4c300' '#1f8a46' 5 2
draw drift Drift 285 1-light 2-dark '#f0a050' '#4a3a80' 2
draw bloom Bloom 287 1-light 2-dark '#f0a050' '#4a3a80' 2
draw aerial Aerial 281 1-orange 2-dark '#ff6b35' '#2a1e3b' 0 aerial/aerial-scene.json
draw quarry Quarry 281 1-orange 2-blue '#f47a20' '#1f4fa8' 4
$PY rescale.py 1.13 105 147.1 107 145 297 420 -41.5 -65 quarry/a3 quarry/a3/preview.svg "quarry/quarry-1-orange.gcode=#f47a20=1.3" "quarry/quarry-2-blue.gcode=#1f4fa8=1.3" "quarry/quarry-3-sign.gcode=#111=.4"   # Quarry on A3
# Pipes: three pipes through a 3D grid, ray-cast hidden lines; green, orange, blue felt tips, fine-pen signature, on A3
$PY pipes.py 5 pipes/pipes
$PY gcode.py pipes/pipes-1-green.svg pipes/pipes-2-orange.svg pipes/pipes-3-blue.svg
$PY sign.py "Pipes" 285 pipes/pipes-4-sign.gcode
$PY rescale.py 1.12 105.4 145.5 107 141 297 420 -41.5 -65 pipes/a3 pipes/a3/preview.svg "pipes/pipes-1-green.gcode=#8ccf5a=1.3" "pipes/pipes-2-orange.gcode=#f47a20=1.3" "pipes/pipes-3-blue.gcode=#1f4fa8=1.3" "pipes/pipes-4-sign.gcode=#111=.4"
$PY sleeper/cloth.py   # blanket simulation, about 2 minutes
$PY sleeper/render.py
$PY graphomat/graphomat.py
$PY preview.py graphomat/preview.svg "graphomat/graphomat.gcode=#111=.4"
$PY knot/knot.py
$PY sign.py "Good Knot" 281 knot/knot-3-sign.gcode
$PY preview.py knot/preview.svg "knot/knot-1-lilac.gcode=#c9a2ee=2.5" "knot/knot-2-black.gcode=#111=.4" "knot/knot-3-sign.gcode=#111=.4"
# Breakout: a cube-scene-editor scene on a centred 25 x 35 cm sheet, one pen
node aerial.mjs 0 build/breakout.json breakout/breakout-scene.json
$PY hatch_scene.py build/breakout.json build/breakout breakout/breakout-scene.json 200 108 142
mv build/breakout-1-1a2142.svg breakout/breakout-1-red.svg
$PY gcode.py breakout/breakout-1-red.svg
$PY breakout/sign.py
sed 's/filter --min-length 1mm //; s/linesimplify -t 0.02mm //; s/parents\[1\]/parents[2]/' gcode.py > build/gcode_fine.py
$PY build/gcode_fine.py breakout/breakout-2-sign.svg && sed -i 's/F2400/F1200/' breakout/breakout-2-sign.gcode
$PY preview.py breakout/preview.svg "breakout/breakout-1-red.gcode=#8a1c1c=1.1" "breakout/breakout-2-sign.gcode=#8a1c1c=1.1"
# Disassociate: a wire scene from the editor, grey shadow outlines first, then light green edges (pink until 2026-12-11)
$PY wire_scene.py disassociate/disassociate-scene.svg build/disassociate
mv build/disassociate-2-outline.svg disassociate/disassociate-1-grey.svg; mv build/disassociate-1-wire.svg disassociate/disassociate-2-green.svg
# ...then hand-cleaned in Inkscape (disassociate/cleanup.svg): the plot layers come from that
$PY disassociate/from_cleanup.py
$PY gcode.py disassociate/disassociate-1-grey.svg disassociate/disassociate-2-green.svg
$PY disassociate/sign.py
$PY build/gcode_fine.py disassociate/disassociate-3-sign.svg && sed -i 's/F2400/F1200/' disassociate/disassociate-3-sign.gcode
$PY preview.py disassociate/preview.svg "disassociate/disassociate-1-grey.gcode=#797283=1" "disassociate/disassociate-2-green.gcode=#8ccf5a=1" "disassociate/disassociate-3-sign.gcode=#797283=.4"
# Disassociate on white A3: the line version 5 % larger (the width is the limit), and a hatched version from the editor scene
# (hatched, as plotted 2026-12-12: shadows green, lit sides orange, signature black)
$PY rescale.py 1.05 108 155 107 155 297 420 -41.5 -65 disassociate/a3 disassociate/a3/preview.svg "disassociate/disassociate-1-grey.gcode=#797283=1" "disassociate/disassociate-2-green.gcode=#8ccf5a=1" "disassociate/disassociate-3-sign.gcode=#797283=.4=-1,-10"
node aerial.mjs 0 build/disassociate-hatch.json disassociate/hatch/scene.json
$PY hatch_scene.py build/disassociate-hatch.json build/dh disassociate/hatch/scene.json 280 107 154
sed 's/#f04c6d/#f47a20/' build/dh-1-f04c6d.svg > disassociate/hatch/disassociate-hatched-2-orange.svg; sed 's/#797283/#8ccf5a/' build/dh-2-797283.svg > disassociate/hatch/disassociate-hatched-1-green.svg
cp disassociate/hatch/disassociate-hatched-[12]-*.svg build/; $PY gcode.py build/disassociate-hatched-1-green.svg build/disassociate-hatched-2-orange.svg
cp disassociate/disassociate-3-sign.gcode build/disassociate-hatched-3-sign.gcode
$PY rescale.py 1 0 0 0 0 297 420 -41.5 -65 disassociate/hatch disassociate/hatch/preview.svg "build/disassociate-hatched-1-green.gcode=#8ccf5a=1.2" "build/disassociate-hatched-2-orange.gcode=#f47a20=1.2" "build/disassociate-hatched-3-sign.gcode=#111=.4=-1,-5"
# Stereo Swarm: red/cyan anaglyph from the shape editor's engine (shapes-core.mjs), white A4, cyan first
node stereo.mjs 5 build/stereo.json
$PY stereo.py build/stereo.json stereo/stereo
$PY gcode.py stereo/stereo-1-cyan.svg stereo/stereo-2-red.svg
$PY sign.py "Stereo Swarm" 285 stereo/stereo-3-sign.gcode
$PY preview.py stereo/preview.svg "stereo/stereo-1-cyan.gcode=#00a0d0=1.3" "stereo/stereo-2-red.gcode=#e0202a=1.3" "stereo/stereo-3-sign.gcode=#111=.5"
sed -i 's/<path /<path style="mix-blend-mode:multiply" /g' stereo/preview.svg
$PY stereo/pentest.py
$PY rescale.py 1.4 105 140.4 107 155 297 420 -41.5 -65 stereo/a3 stereo/a3/preview.svg "stereo/stereo-1-cyan.gcode=#00a0d0=1.3" "stereo/stereo-2-red.gcode=#e0202a=1.3" "stereo/stereo-3-sign.gcode=#111=.4=2,-18"   # Stereo Swarm on A3: signature moved, not scaled
sed -i 's/<g fill/<g style="mix-blend-mode:multiply" fill/g' stereo/a3/preview.svg
# Blueprint: one white pen on blue A4, light as hatch density, cast shadows left blue
node blueprint.mjs 3 build/blueprint.json; cp build/blueprint-scene.json blueprint/
$PY hatch_blueprint.py build/blueprint.json blueprint/blueprint
$PY gcode.py blueprint/blueprint-1-white.svg
$PY sign.py "Blueprint" 285 blueprint/blueprint-2-sign.gcode 9
$PY preview.py blueprint/preview.svg "blueprint/blueprint-1-white.gcode=#fff=2" "blueprint/blueprint-2-sign.gcode=#fff=1"
sed -i 's/fill="#fff"\/>/fill="#1d4f91"\/>/' blueprint/preview.svg
# Stack: one black felt tip (pen 68) on light A4, ink as shade, a long crosshatched shadow
node stack.mjs 0 build/stack.json stack/stack-scene.json      # the scene: edit it in the cube-scene editor
$PY hatch_stack.py build/stack.json stack/stack
$PY gcode.py stack/stack-1-black.svg
$PY sign.py "Stack" 285 stack/stack-2-sign.gcode 9
$PY preview.py stack/preview.svg "stack/stack-1-black.gcode=#111=1.3" "stack/stack-2-sign.gcode=#111=1.3"
sed -i 's/fill="#fff"\/>/fill="#f4ecd8"\/>/' stack/preview.svg
# Topple: a series of three, a block tower seen from low and close (standing, played, falling); pen 68 on light A4.
# All three are framed alike (fitted to the falling tower). topple.mjs regenerates the scenes: skip it to keep edited ones
node topple.mjs 1 topple
for s in falling standing played; do node stack.mjs 0 build/topple-$s.json topple/$s-scene.json; done
n=0; for s in standing played falling; do n=$((n+1))
  $PY hatch_stack.py build/topple-$s.json topple/$s 165 240 105 145 build/topple-falling.json
  $PY gcode.py topple/$s-1-black.svg
  $PY sign.py "Topple $n" 285 topple/$s-2-sign.gcode 9
  $PY preview.py topple/$s-preview.svg "topple/$s-1-black.gcode=#111=1.3" "topple/$s-2-sign.gcode=#111=1.3"
  sed -i 's/fill="#fff"\/>/fill="#f4ecd8"\/>/' topple/$s-preview.svg
done
# Eismeer: after Caspar David Friedrich's "Das Eismeer", traced as flat shapes (eismeer/shapes.py); landscape on
# portrait A4, pen 68 for the hatching, a fine pen for the signature
$PY eismeer/hatch.py eismeer/eismeer-1-black.svg
# untried variants for a 1 mm white pen on grey paper: outlines only, and outlines + white hatching (snow white)
for v in outline light; do $PY eismeer/hatch.py eismeer/eismeer-$v-1-white.svg $v; $PY gcode.py eismeer/eismeer-$v-1-white.svg; done
$PY gcode.py eismeer/eismeer-1-black.svg
$PY eismeer/sign.py "Eismeer, nach C. D. Friedrich" 200 eismeer/eismeer-2-sign.gcode
$PY preview.py eismeer/preview.svg "eismeer/eismeer-1-black.gcode=#111=1.3" "eismeer/eismeer-2-sign.gcode=#111=.4"
sed -i 's/fill="#fff"\/>/fill="#f4ecd8"\/>/' eismeer/preview.svg
# Maze: a circular maze, pen 68 walls, fine-pen signature, the solution as an optional second pen
$PY maze.py 1 maze/maze
$PY gcode.py maze/maze-1-walls.svg
$PY sign.py "Maze" 285 maze/maze-2-sign.gcode
$PY gcode.py maze/maze-3-solution.svg
$PY preview.py maze/preview.svg "maze/maze-1-walls.gcode=#111=1.3" "maze/maze-2-sign.gcode=#111=.4"
sed -i 's/fill="#fff"\/>/fill="#f4ecd8"\/>/' maze/preview.svg
# Omniscope: construction plate of the omniscope pinhole camera; thin fineliner first, bold felt tip, then the signature
$PY omniscope.py omniscope/scene.json omniscope/omniscope
$PY gcode.py omniscope/omniscope-1-thin.svg omniscope/omniscope-2-bold.svg
$PY omniscope/sign.py && $PY build/gcode_fine.py omniscope/omniscope-3-sign.svg && sed -i 's/F2400/F1200/' omniscope/omniscope-3-sign.gcode
$PY preview.py omniscope/preview.svg "omniscope/omniscope-1-thin.gcode=#555=.4" "omniscope/omniscope-2-bold.gcode=#111=1" "omniscope/omniscope-3-sign.gcode=#111=.4"
$PY template.py
# Blocks (A4), and Blocks on A3: drawn with spacings divided by 1.24, then scaled 1.24 onto the A3 sheet
$PY blocks.py 5 blocks/blocks && $PY gcode.py blocks/blocks-1-teal.svg blocks/blocks-2-red.svg blocks/blocks-3-black.svg && $PY sign.py "Blocks" 272 blocks/blocks-4-sign.gcode 4.5
$PY blocks.py 5 build/blocks-a3src 1.24 && $PY gcode.py build/blocks-a3src-1-teal.svg build/blocks-a3src-2-red.svg build/blocks-a3src-3-black.svg
$PY rescale.py 1.24 105 157 107 145 297 420 -41.5 -65 blocks/a3 blocks/a3/preview.svg "build/blocks-a3src-1-teal.gcode=#1f8a8a=.35" "build/blocks-a3src-2-red.gcode=#c0392b=.35" "build/blocks-a3src-3-black.gcode=#111=.35" "blocks/blocks-4-sign.gcode=#111=.35=2,-14"
for f in blocks/a3/blocks-a3src-*; do mv "$f" "${f/a3src/a3}"; done
# Interference on A3: drawn with spacings divided by 1.24, scaled 1.24; 7 mm signature moved, not scaled
$PY interference.py build/interference-a3src 1.24 && $PY gcode.py build/interference-a3src-1-orange.svg build/interference-a3src-2-blue.svg && $PY sign.py "Interference" 272 build/interference-a3src-3-sign.gcode 7
$PY rescale.py 1.24 105 156 107 145 297 420 -41.5 -65 interference/a3 interference/a3/preview.svg "build/interference-a3src-1-orange.gcode=#f47a20=1.3" "build/interference-a3src-2-blue.gcode=#1f4fa8=1.3" "build/interference-a3src-3-sign.gcode=#111=.4=2,-37"
for f in interference/a3/interference-a3src-*; do mv "$f" "${f/a3src/a3}"; done
# Herzkurve, the Graphomat companion (A4), and on A3 (scaled 1.15: the square just fits the travel)
$PY graphomat/herzkurve.py && $PY preview.py graphomat/preview-herzkurve.svg graphomat/herzkurve.gcode=#111=.4
$PY rescale.py 1.15 105 146 107 145 297 420 -41.5 -65 graphomat/a3 graphomat/a3/preview-herzkurve.svg "graphomat/herzkurve.gcode=#111=.4" && mv -f graphomat/a3/herzkurve.gcode graphomat/a3/herzkurve-a3.gcode
# The eight-pen series (uni-ball eye fine set, white A4): generator -> 8-layer source -> one SVG and G-code per pen
for n in octave vortex smileys tribar impcube stairs metamorph metamorph2; do
  $PY $n/$n.py >/dev/null
  $PY split_layers.py $n/$n-source.svg $n/$n
  $PY gcode.py $n/$n-[1-8]-*.svg
  $PY preview.py $n/preview.svg $(for s in $n/$n-[1-8]-*.svg; do echo "${s%.svg}.gcode=$(grep -o 'stroke="#[0-9a-f]*"' $s | head -1 | cut -d'"' -f2)=.5"; done)
done
