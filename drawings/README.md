# Drawings

Two-colour drawings, and Graphomat in black only. Dissolve, Summit, Drift, Bloom, Aerial and Quarry are for felt tips (lines about 1.3 mm wide) on A4; their scenes come from
the engine of [cube-scene-editor](https://github.com/fnordjes/cube-scene-editor), and the
`*-scene.json` files open there. Nearly every face is hatched as one continuous folded line.

| Dissolve | Summit | Drift | Sleeper | Bloom | Aerial | Graphomat | Quarry | Good Knot | Starry Knot | Breakout | Disassociate | Stereo Swarm | Blueprint | Stack | Topple | Eismeer | Maze | Omniscope | Pipes | Interference | Blocks | Ringed | Evening House | Octave | Vortex Burst | Smiley Crowd | Tribar | Impossible Cube | Penrose Stairs | Hats | Spectres | Metamorphosis | Metamorphosis II |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ![Dissolve](dissolve/preview.svg) | ![Summit](summit/preview.svg) | ![Drift](drift/preview.svg) | ![Sleeper](sleeper/preview.svg) | ![Bloom](bloom/preview.svg) | ![Aerial](aerial/preview.svg) | ![Graphomat](graphomat/preview.svg) | ![Quarry](quarry/preview.svg) | ![Good Knot](knot/preview.svg) | ![Starry Knot](starry/preview.svg) | ![Breakout](breakout/preview.svg) | ![Disassociate](disassociate/preview.svg) | ![Stereo Swarm](stereo/preview.svg) | ![Blueprint](blueprint/preview.svg) | ![Stack](stack/preview.svg) | ![Topple](topple/falling-preview.svg) | ![Eismeer](eismeer/preview.svg) | ![Maze](maze/preview.svg) | ![Omniscope](omniscope/preview.svg) | ![Pipes](pipes/a3/preview.svg) | ![Interference](interference/preview.svg) | ![Blocks](blocks/preview.svg) | ![Ringed](ringed/preview.svg) | ![Evening House](house/preview.svg) | ![Octave](octave/preview.svg) | ![Vortex Burst](vortex/preview.svg) | ![Smiley Crowd](smileys/preview.svg) | ![Tribar](tribar/preview.svg) | ![Impossible Cube](impcube/preview.svg) | ![Penrose Stairs](stairs/preview.svg) | ![Hats](hat/preview.svg) | ![Spectres](spectre/preview.svg) | ![Metamorphosis](metamorph/preview.svg) | ![Metamorphosis II](metamorph2/preview.svg) |

**Aerial** is a scene made in the editor: orange outlines (a finer pen is crisper), with the shadows as
dark folded lines.

**Graphomat** is a homage to the drawing on a
[Zuse Z64 Graphomat](https://de.wikipedia.org/wiki/Graphomat_Z64): a string figure drawn as one closed
line, plus a circle. One file, black ballpoint on A4.

**Herzkurve** (`graphomat/herzkurve.py`) is Graphomat's companion: one closed line of 144 chords on a circle, each
from point *k* to point *2k*, with the steps between chords running along the circle, so the circle draws itself and
the chords' envelope is a cardioid. Same square and lettering. Black ballpoint; `graphomat/herzkurve.gcode` for A4,
`graphomat/a3/herzkurve-a3.gcode` for A3 placed like Quarry on A3 (scaled 1.15, the most the square allows).

**Good Knot** is an endless rope in a trefoil knot: lilac highlights, then black uni-ball, on A4.

**Starry Knot** is a house from a 3D model on a Van Gogh night: black, then four felt tips. The first one
was plotted with pink, lilac, blue and green instead of the colours in the file names. The picture is
landscape but plotted sideways on a portrait A4 sheet. The 3D model isn't in this repository.

**Quarry on A3** (`quarry/a3/`): the same plot 13 % larger, for a portrait A3 sheet, made by `rescale.py` from the
A4 files. Lay the sheet with its left edge 41.5 mm left of the A4 corner mark and its front edge 65 mm in front of it;
the drawing then sits centred with about 42 mm margins at the sides and 57 mm top and bottom. (The first A3 plot, at 15 %, came within 1.7 mm of the X homing position and the pen hit the limit at the left edge; rescale.py now keeps 3 mm clear of every limit.)

**Pipes** (`pipes.py`, seed 5) is for white A3: three pipes grow through an invisible 5 x 7 x 5 grid, turning at
right angles with a ball at every bend, each in its own felt tip (light green, orange, blue). Hidden lines come from
a ray cast; lines run along the pipes, tight on the shadow side and at the outline, none in the highlight, and in rings
around the balls centred on the highlight. Every line stops 1.8 mm short of anything in front of it, so no colour runs
over another. Drawn on A4 and scaled 1.12 onto A3 by `rescale.py`: lay the sheet like Quarry on A3 and plot
`pipes/a3/pipes-a3-1-green`, `-2-orange`, `-3-blue`, then `-4-sign` with a fine pen.

**Breakout** is a scene from the cube-scene editor, hatched by `hatch_scene.py` (any editor scene: the
lightest colour is the paper, every other colour a pen). One dark red pen 68 on yellow 25 × 35 cm paper,
placed centred: left edge 17 mm left of the A4 mark, front edge 20 mm in front of it.

**Disassociate** is a tower of tumbling boxes drawn as a wire scene in the cube-scene editor and
converted by `wire_scene.py` (which can also hatch the shadows). Grey pen 68 shadow outlines, then light green
edges (pink in the first version), on cream 25 × 35 cm paper placed like Breakout; signed with a thin grey fineliner (or ballpoint). The plot layers come from a hand-cleaned preview
(`disassociate/cleanup.svg`, edited in Inkscape) via `disassociate/from_cleanup.py`, which also drops
lines drawn twice and closes corner gaps up to 0.5 mm. **On white A3** (placed like Quarry): `disassociate/a3/` is the line version 5 % larger, and
`disassociate/hatch/` the same scene in folded hatching (`hatch_scene.py`). The line version: grey, green, then
the signature with a thin grey pen. The hatched one was planned grey and green, but plotted with a green pen first by
mistake, and it suited the title: shadows green, lit sides orange, signature black (fine pen).

**Blueprint** is for white pens on blue A4: three upright cubes on a floor (`blueprint.mjs`, hatched by
`hatch_blueprint.py`). The light is the density of the white: lit tops dense (3.0 mm), lit sides medium (4.4 mm),
shaded sides sparse (6.4 mm), the floor light (5.6 mm), and the cast shadows on the floor left bare blue. Spacings
are for a 2 mm white pen: plot `blueprint-1-white` with it, then `blueprint-2-sign` (9 mm script) with a 1 mm white
pen.

**Stack** is for one black felt tip (Stabilo pen 68) on light A4: a stack of six slabs of mixed sizes, in no size
order, in low light from behind (`stack.mjs`, hatched by `hatch_stack.py`). Ink is shade: the lit tops stay bare paper, the half-dark
side is hatched medium (3.2 mm), the dark side tight (1.7 mm), and the long cast shadow on the floor is crosshatched
tight, so both read nearly black. The floor itself is not drawn. The scene is `stack/stack-scene.json`: it opens in
the cube-scene editor, and an edited one is drawn as it is. Plot `stack-1-black`, then `stack-2-sign` (9 mm) with the
same pen.

**Topple** is a series of three: a tower of wooden blocks (three per layer, layers crossed) seen from low and close,
looking up. *Topple 1* (`standing`) is the complete tower; *Topple 2* (`played`) has eleven blocks pulled out of the
middle and stacked on top, as in the game; *Topple 3* (`falling`) is that tower in the moment it collapses: the weak
layer has only one block left, the whole upper tower tilts as one body around that block's inner edge (17°, as far as
it can before its far corner meets the layer below), and it comes apart towards the top. `topple.mjs` writes the
three scenes, `stack.mjs` and `hatch_stack.py` draw them like Stack, all framed alike. One black pen 68 on light A4
each: plot `<name>-1-black`, then `<name>-2-sign` with the same pen.

**Eismeer** is after Caspar David Friedrich's *Das Eismeer* (1823/24, Hamburger Kunsthalle): the painting traced
by hand as 36 flat shapes (`eismeer/shapes.py`, each with a tone and the edge its hatching runs along), hatched by
`eismeer/hatch.py` with one folded line per visible shape. Snow and light ice stay bare paper; a frame line holds the
picture. It is landscape (240 x 180 mm) across a portrait A4 sheet: the sheet's right edge is the picture's bottom.
Plot `eismeer-1-black` with a pen 68, then `eismeer-2-sign` with a fine pen.
Two variants for a 1 mm white pen on grey paper are saved but not tried: `eismeer-outline-1-white` (the outlines
only) and `eismeer-light-1-white` (outlines, with snow and lit ice hatched white and the shaded faces left grey; the
sky could be sparser so the horizon reads).

**Maze** is a circular maze (`maze.py`): 15 rings around a centre, each ring split into more cells as it grows, so
the corridors stay about 6 mm wide; a random walk carves it so there is exactly one route from the entrance at the top
to the centre. Walls that meet are joined into long strokes. Plot `maze-1-walls` with a pen 68, then `maze-2-sign`
with a fine pen. `maze-3-solution` draws the route, for a second sheet or a second pen if you want it solved.

**Omniscope** is a construction plate in the style of R. Schmidt, *Lehre der Perspektive* (Abb. 108): four
boxes seen by the omniscope pinhole camera (pinhole on top, film wrapped as a cylinder below it). Plan, section
and developed film; the thin pen draws the exact construction (rays through the pinhole O, the film circle copied
down by parallel lines and rolled onto the strip along cycloids, depths carried across from the section), the
bold pen the boxes and the image the camera records: vertical edges stay straight, horizontal edges become cosine
arcs. `omniscope.py` (maths in `omniscope_geom.py`, scene in `omniscope/scene.json`). 25 × 35 cm placed like
Breakout: `omniscope-1-thin` with a fineliner, `omniscope-2-bold` with a felt tip, `omniscope-3-sign` with the
fineliner.

**Interference** (`interference.py`) is for two felt tips (pen 68) on white A4: two families of concentric rings
overlap, and where both ring numbers are even the cell is hatched blue, both odd orange, the rest stays paper. Each
cell is hatched in arcs around its own family's centre, so the two colours weave across each other. Plot
`interference-1-orange`, `-2-blue`, then `-3-sign` with a fine black pen.

**Blocks** (`blocks.py`, seed 5) is for fine ballpoints (uni-ball Eye) on white A4: a city of square columns in
isometric view. Tops stay paper, the left faces are hatched upright in teal (1.5 mm), the right faces along their slope
in red (0.85 mm), and every visible edge is drawn once in black on top (`strokes.dedup` + `chain`). Plot
`blocks-1-teal`, `-2-red`, `-3-black`, then `-4-sign` in black. **On A3** (`blocks/a3/`, placed like Quarry on A3): drawn
with the spacings divided by 1.24 and scaled 1.24, so the hatching is as fine as on A4; plot `blocks-a3-1-teal`, `-2-red`,
`-3-black`, `-4-sign`.

**Ringed** (`ringed.py`) is for the white pens on blue A4: a ringed planet. White is light: its circles of latitude
(2 mm pen) are all drawn where the sun is strong, every second one in half light, every fourth near the terminator,
none on the night side. Rings, the lit limb and the stars (round dots) are the 1 mm pen; the rings break behind the
planet, the planet behind the front of the rings. Plot `ringed-1-white2` with the 2 mm pen, then `-2-white1` and
`-3-sign` (9 mm script) with the 1 mm pen.

**Evening House** (`house/house_hatch.py`) is the house from Starry Knot (same model and view, `starry/draw.py`) in
a low evening sun from the right: fine black outline on top of felt-tip hatching, orange on the sunlit sides (sparse
where the sun is strong), blue on everything in shade and on the house's shadow across the lawn; windows stay paper.
A thin frame holds the shadow. Landscape across portrait A4 like Starry Knot. It needs `build/house.json` (made by
`starry/export.mjs` from the house model, which isn't in this repository). Plot `house-1-orange`, `-2-blue` (pen 68),
then `-3-black` and `-4-sign` with a fine black pen.

**Pool editor** (`pool/`) is a browser editor for inflatable letters and shapes floating on water, drawn as hatched
lines: hatching follows each body's shading, with a waterline and ripples around it. Serve the folder with
`python -m http.server 8000` in `drawings/` and open http://localhost:8000/pool/ (three.js and opentype.js load from a CDN,
so it needs internet). Pick a font file (for example `C:/Windows/Fonts/ariblk.ttf`), place the objects in the
shaded view, and the line preview follows. Scenes autosave in the browser and save and load as JSON. **Export SVGs**
downloads `<name>-<n>-<pen>.svg` for each pen that has lines, plus `<name>-preview.svg` with every pen in its colour.
`node pool/cli.mjs <scene.json> <font.ttf> [outdir]` writes the same files byte for byte; the example is
`pool/example-scene.json`, with its output in `pool/example-scene/`. Each pen's SVG goes through `gcode.py` (use
`../pipeline/.venv/Scripts/python.exe`), and for an A3 sheet the G-code then goes through `rescale.py`, as for Quarry.

**Grid editor** (`grid/`) is a browser editor for abstract drawings on a two-level grid: the sheet is divided into
tiles, each tile into a fine grid, and every stroke runs along that lattice (horizontal, vertical, 45°). Click points
to draw a stroke (double-click or Enter ends it); **Add random** adds one continuous stroke that walks from tile to
tile and zig-zags through part of each, with its own fill, spacing and direction per tile. Each stroke has a pen.
Serve `drawings/` with `python -m http.server 8000` and open http://localhost:8000/grid/ (no internet needed).
Drawings autosave in the browser and save/load as JSON; **Export SVGs** downloads `<name>-<n>-<pen>.svg` per pen
(lines a pen draws twice are dropped, strokes outside a shrunk grid are clipped) plus `<name>-preview.svg`. The example
is `grid/example.json` with its files in `grid/example/`. Tests: `node --test grid/test/`. Micha's first two drawings with
it are in `grid/grid-1/` (teal + orange) and `grid/grid-2/` (red + blue), each with A3 G-code in `a3/` (plotted
2026-12-19 with ballpoints, scaled 1.15:
`python rescale.py 1.15 105 148.5 107 145 297 420 -41.5 -65 <out-dir> <preview.svg> <pen.gcode=colour=width> ...`).
**Zigzag** (`grid/zigzag-fill.mjs`, `node grid/zigzag-fill.mjs [name] [seed] [lane]`) builds a Grid Editor drawing
by script: one wide orange zigzag across the sheet, and teal small zigzags filling every tile, with their direction
and size chosen per tile, leaving a free lane of `lane` grid steps around the orange line. It writes
`grid/zigzag.json` (opens in the editor) and `grid/zigzag/`. Plotted on A3 with ballpoints on 2026-12-19 (teal 476 s,
then orange drawn twice) from `grid/zigzag/a3/`. `grid/zigzag-2/` is seed 2 with lane 0 (teal runs up to the orange
line), not plotted. `grid/grid-3/` is Micha's third editor drawing (three random strokes, blue + orange), plotted on A3
on 2026-12-19, orange first (203 s), then blue (474 s). `grid/grid-4/` is the fourth (16 random strokes, a green
structure with short red accents), plotted on A3 the same day, green first (322 s), then red (63 s).
**Dissolve** (`grid/dissolve.mjs`, `node grid/dissolve.mjs [name] [seed]`) is a scripted Grid Editor drawing on a finer
grid (n = 12, 1.67 mm): every tile is hatched inside only (horizontal, vertical or either diagonal), fully at the top
left and less and less towards the bottom right; where the hatching thins out, two or three sides of the tile's square
appear in orange. Plotted on A3 with ballpoints on 2026-12-20 from `grid/dissolve/a3/`, blue (565 s) then orange
(83 s); the 1.2 mm diagonal hatching came out clean. `node grid/dissolve.mjs [name] [seed] [corner|centre] [hatch-pen]
[frame-pen]`: **Dissolve 2** (`grid/dissolve-2/`, `dissolve-2 2 centre teal red`) has the dense core in the middle,
dissolving towards the edges, with the frames around the outside; plotted on A3 on 2026-12-21, teal (448 s) then red
(82 s).

**Stereo Swarm** is a red/cyan anaglyph for 3D glasses: 40 tumbling cubes spread deep along the view
axis, rendered for the left eye (cyan) and the right eye (red) by the stereo engine of the shape scene
editor (`shapes-core.mjs`, copied from the editor by `sync_engine.mjs`). The eyes are at most 7 mm apart on
paper; the middle of the swarm sits on the paper plane. White A4 only (coloured paper breaks the filtering).
Plot `stereo-1-cyan`, change the pen without moving the sheet, `stereo-2-red`, then `stereo-3-sign` in
black. **Pens:** plot `stereo/pentest-slot1..8.gcode`, one candidate pen per slot, and look through each
lens: the right cyan disappears behind the cyan lens and shows dark behind the red one, and the other way
round for the red pen.

**Sleeper** is a person asleep under a blanket, from a cloth simulation (`sleeper/cloth.py`). The
highlights are text marker (plotted twice for a stronger colour), the fabric is black uni-ball. It
uses nearly the full drawing area, so it needs paper larger than A4, such as A3.

**The eight-pen series** is for a set of eight uni-ball eye fine rollerballs (UB-157: black, violet, blue,
light blue, green, orange, red, pink) on white A4, 120 g/m² or heavier. Each folder holds the generator
(`<name>/<name>.py`, deterministic), its eight-layer source (`<name>-source.svg`, one Inkscape layer per pen, made in a
Claude chat), and `split_layers.py` turns that into one plot SVG per pen, `<name>-<n>-<colour>`. No two colours
overlap or cross, so the order of the pens doesn't matter for smearing; plot the dark pens last. Filled areas are
hatched 0.8 to 1.8 mm apart, dots are tight spirals of at most 2 mm radius, so the liquid ink doesn't pool. Liquid ink
skips when it is pushed hard: if lines break up, plot slower than F2400. Shapely is needed (`pip install shapely`).
- **Octave** (`octave/octave.py`): eight nested guilloché braids, one per pen, over a band of flowing waves.
- **Vortex Burst** (`vortex/vortex.py`, seed 7): evenly spaced streamlines (Jobard–Lefer, 1.15 mm apart) in a field of a
  burst plus nine vortices; each line changes pen with its distance from the burst, black only in the vortex eyes.
- **Smiley Crowd** (`smileys/smileys.py`, seed 25): 93 circle-packed, hand-drawn smileys, happy, surprised (!) or
  confused (?), with doodled stars in the gaps; every line has a slight tremor and circles overshoot their start.
- **Tribar** (`tribar/tribar.py`): a Reutersvärd/Penrose triangle of 19 isometric cubes on tumbling blocks. Visible
  faces are worked out pairwise (face minus every block in front of it), and the lie is one exception in that rule:
  the first two cubes of one bar count as in front of the far end of the third. Faces are hatched by direction
  (light blue, blue, violet), outlines black, background green with orange and pink, frame red.
  All faces are one folded stroke each; hatching and the red frame keep 0.7 mm from the outlines. About 50 min
  of plotting plus the pen changes. **On A3** (`tribar/a3/`, 12 % larger, the most the travel
  allows): lay the sheet like Quarry on A3; margins about 42 mm at the sides, 55 mm top and bottom.
  Plotted on A3 on 2026-12-27 in 46 min. Seat every pen the same way in the holder: a small offset uses up the gap.
- **Impossible Cube** (`impcube/impcube.py`): Escher's cube as a frame of 12 beams of small cubes, standing on a
  corner and seen straight at one edge, so its left and right halves mirror each other. The beams cross twice beside
  the middle; on the left the back beam passes in front. `--list` shows the beam pairs that cross in the picture; the
  number of the one to flip is the argument (default 2, 6 for the right side). The view (`AZ`, `EL`) is chosen so
  that every window is big enough for the background. Folded hatching as on Tribar, colours the other way round:
  a warm cube (red, pink, orange) on cool blocks (blue lines, light blue and green), frame violet. The background's
  hatched face turns with each 22 mm ring, so the blocks seem to flip. About 1 h of plotting. **On A3**
  (`impcube/a3/`, 12 % larger): lay the sheet like Quarry on A3. Pens in the order violet, orange, pink, light blue,
  green, red, blue, black. `penmarks.py` made the `-test-` files, marks in the margin below the frame: violet draws
  boxes, then every pen draws a cross in its own box before its layer. If it is off centre, reseat the pen and send
  the `-again` file, which uses the second row. Plotted on A3 on 2026-12-27 in 56 min.
- **Hats** (`hat/hat.py`): the "einstein" tile of Smith, Myers, Kaplan and Goodman-Strauss (2023), one shape that
  covers the plane but never periodically, built with their substitution of four clusters. Red hats are the mirror
  images (32 of 243), each with three orange hats of its cluster; the other clusters are green, light blue with blue,
  and violet; black outlines, pink frame. The script stops if the hats leave a gap or overlap. **On A3** (`hat/a3/`,
  12 % larger): lay the sheet like Quarry on A3. Pens in the order pink,
  orange, light blue, green, red, violet, blue, black, with test marks as on the Impossible Cube (pink draws the boxes).
- **Spectres** (`spectre/spectre.py`): the hat's stricter relative (same authors, 2023), which never repeats and needs
  no mirror images; the curved edges (`CURVE`) make a mirrored copy impossible to fit in. Each direction a spectre
  faces has its own pen; the 16 odd ones, turned by 30 degrees against the rest, are red. Every spectre is filled by
  a line spiralling inwards along its outline; outlines and frame black. **On A3** (`spectre/a3/`, 12 % larger): sheet,
  pen order and test marks as for the Hats.
- **Penrose Stairs** (`stairs/stairs.py`): 34 steps around a ring, always up. The loop's gap in 3D points along
  (1,1,1), which an isometric view can't see; depth is compared between neighbouring copies around the loop. The
  rise per step is fixed by the flights, (a−c)/(2(a+c)), so steeper steps mean a smaller courtyard. Orange treads,
  red and violet sides, black outlines, on a blue checkerboard floor hatched light blue and green, pink frame.
- **Metamorphosis** (`metamorph/metamorph.py`), after Escher: red/blue squares bend into interlocking tiles,
  dissolve into dots, regrow as green/orange/violet hexagons (properly three-coloured) and fold into cubes.
- **Metamorphosis II** (`metamorph2/metamorph2.py`), diagonally from the top left: a triangle grid bends into
  interlocking tiles (shared S-curved edges), the downward tiles spin away and vanish, the upward ones turn into a
  pinwheel, round off into circles and unwind into spirals of alternating sense; the colour drifts red, orange,
  pink, violet, blue, light blue, green. Changing shapes keep 0.8 mm from each other, the whole tiles and the frame.

**To plot one:** send `*-1-….gcode` (lighter pen), change the pen without moving the sheet, send
`*-2-….gcode` (darker pen), then `*-3-sign.gcode` (black ballpoint). The files use pen up 65 / down 95.

**Alignment sheet:** `template/template.gcode` (`python template.py`) draws the largest safe drawing area
(X 0…214, Y −28…300, the travel `rescale.py` checks), corner marks for A4 and A5 portrait, both with their
front-left corner at 0,0, and a CD guide: a 120 mm circle for the disc's edge, the 15 mm hole and a cross,
centred on the A4 sheet at 105, 148.5. It needs paper larger than A4 (A3).

**CD labels and sleeves from line art:** `rastertrace.py` turns a black-and-white mask into pen strokes (one
line along the middle of each stroke, small dots as tiny circles, solid areas and pupils filled with nested
outlines; a shape that is only thick in places, like a bold letter, stays a line). Three scripts use it, all placing the result on the alignment sheet's CD guide:
- `cdtrace.py <image> [name] [clear=20] [pen=0.35] [fit=squeeze|cut] [reach]`: a round CD drawing (black line
  art, the disc drawn in a square image) scaled to 120 mm. `cut` drops what lies inside the clear hub; `squeeze`
  moves it outwards instead.
- `colortrace.py <image> [name] [size=120] [pen=0.35] [merge]`: coloured line art (a CD case insert, 120 x 120 mm
  with crop marks), one SVG per colour, black last. `merge` (e.g. `pink=red,purple=blue`) draws a colour with
  another pen. Wide coloured areas are hatched evenly, and strokes under 3 mm are drawn there and back, because a
  ballpoint often skips on short strokes (felt tips bleed: ballpoints give the cleaner lines).
- `covertrace.py <image> [name] [size=120] [sun]`: the original painted cover instead of line art: outlines
  from an XDoG filter in black, the colours sorted to pens and hatched (the rays radially, from the sun point).
- `pennypepper.py <cut-out.xcf>`: a title lettering cut out in GIMP, a striped ring round the hole and a label
  along the rim.

Their output folders (`pennypepper*/`) trace a published cover and are kept out of the repository (`.gitignore`).
Real plot times of these many-short-stroke traces are about twice `gcode.py`'s estimate.

**To rebuild everything:** `npm install`, set up `pipeline/.venv`, then `bash make.sh`.

Two colours only line up if both files keep the same origin, so `gcode.py` doesn't fit them to the
page and flips them around the sheet (`vertical_flip`). `plot.py` is made for single-colour drawings.
