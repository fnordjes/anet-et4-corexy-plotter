# Stereo cube swarm (red/cyan anaglyph) — design

Date: 2026-12-09

## Intent

A plotted drawing that shows **real depth through red/cyan 3D glasses**: a swarm of tumbling cubes
rendered from two camera positions (left eye, right eye), one view in red, one in cyan, plotted on top
of each other on one sheet. Success: with glasses on, cubes clearly float in front of and sink behind
the paper, and the image fuses comfortably.

The stereo rendering lives in the scene editor (github.com/fnordjes/cube-scene-editor), so any future
scene can be made stereo, not just this one.

## Goals

- Editor: replace the cube editor with the new shape-scene editor, then add stereo to it.
- Editor: stereo settings, on-screen red/cyan preview, export of one SVG per eye in the same frame.
- Plotter repo: copy the updated engine into `drawings/core.mjs`, add the drawing "stereo swarm"
  with two G-code files that line up, plus a pen test card.

## Non-goals

- Hatching, filled faces, cast shadows in the stereo drawing (two colours of dense ink go muddy and
  ruin the filtering). Lines only.
- Other stereo methods (side-by-side, wiggle, random-dot).
- Red/green glasses (red/cyan for now; the pen choice is checked with the test card before plotting).

## Anti-goals (a failure even if it works)

- Depth that hurts to look at: too much parallax, or vertical offsets between the eyes.
- Ghosting: an ink that still shows through the wrong lens.
- Old cube scenes (Dissolve, Breakout, …) no longer opening in the editor, or `drawings/` builds
  changing their output after the engine update.
- The two colours misaligned on paper.

## Constraints

- Felt tips (Stabilo pen 68) draw ~1.3 mm lines: avoid tiny cubes and edge clutter; white paper only
  (coloured paper breaks the filtering).
- Every pen-down leaves a dot and every double stroke a dark line: chain edges into long strokes, no
  edge drawn twice (`strokes.py` dedup/join), short pen-down pause.
- Two colours must share one origin: `gcode.py` with `vertical_flip`, no per-file fitting (`plot.py`
  is single-colour only).
- Plotter drawing area 216 × 331 mm; generous margins because the sheet is placed by hand.

## Approaches

- **A. Stereo in the existing engine (chosen by Micha).** The editor's engine already has random shapes,
  a perspective camera and exact BSP hidden-surface ordering; add a stereo camera rig there and reuse
  the plotter pipeline (`strokes.py`, `gcode.py`).
- B. A standalone Python renderer (numpy + shapely). Rejected: rewrites hidden-line removal the engine
  already does reliably, more risk, no visible gain.

Within A: **parallel cameras with an off-axis (shifted) frustum**, not toe-in. Toe-in causes vertical
parallax at the picture edges, which strains the eyes.

Micha also chose: the shape-scene editor **replaces** `index.html` (it reads old `cubes` scenes as
`shapes`); scene: **cube swarm** (option 1 of 3).

## Design

### Editor (cube-scene-editor repo)

1. `index.html` ← `shape-scene-editor.html` from Downloads (title "Shape Scene Editor"). Commit as its own
   step before any stereo change.
2. Scene gets a `stereo` block: `{ on: false, eye: <scene units>, focus: <distance along view axis> }`.
   `mergeScene` fills defaults, so old scenes load unchanged.
3. `buildSVG` takes an eye option (`-1` left, `+1` right, `0` mono). For an eye, the camera and its target
   both move by `eye · stereo.eye / 2` along the camera's right vector (parallel axes), and the projection
   is shifted horizontally so points at distance `focus` land in the same place for both eyes (off-axis
   frustum, e.g. via `projectionMatrix.elements[8]`). Hidden lines are removed per eye. Mono output must
   be byte-identical to today's.
4. UI: a "Stereo" section with on/off, eye distance, focus depth (default: distance to the scene centre,
   with a "focus on centre" button), and a readout of the largest parallax in % of picture width.
5. Preview: when stereo is on, the SVG plate shows both eyes overlaid, **left eye in cyan, right eye in
   red** (standard glasses have the red lens on the left; through it the cyan lines look dark and the red
   lines vanish, and the other way round), blended with `mix-blend-mode: multiply`.
6. Export: with stereo on, "Download SVG" saves `<name>-L-cyan.svg` and `<name>-R-red.svg`, identical
   viewBox and frame, wire mode lines only. Embedded scene metadata is kept, so either file reopens the
   scene. Series generation honours stereo.

### Plotter repo (mini-plotter)

1. `drawings/core.mjs` ← the engine part of the new `index.html` (same exports as now, plus stereo).
   Check: every existing drawing rebuilt via `make.sh` gives the same G-code as before (or the
   differences are understood and accepted).
2. `drawings/stereo/`: scene JSON (cube swarm, stereo on), a build script that renders both eyes, runs
   `strokes.py` (dedup, join), and writes `stereo-1-cyan.gcode`, `stereo-2-red.gcode`, `stereo-3-sign.gcode`
   through `gcode.py`, plus `preview.svg` (red/cyan, multiply) for checking with glasses on screen.
3. Pen test card `drawings/stereo/pentest.gcode`: a few short red and cyan line patches plus a small stereo
   test, to pick the two pens that vanish best through the opposite lens.
4. README entry and preview, like the other drawings.

### Defaults (my calls, adjustable)

- Scene: ~40 cubes, sizes varied, deep spread along the view axis (depth ≥ 2 × width) so cubes pass both
  in front of and behind the paper; focus at the swarm centre.
- Parallax on paper: at most about ±7 mm (≈1° at 40 cm viewing distance) for the nearest and farthest
  cubes.
- Picture ≈ 180 × 250 mm portrait on white A4, centred; signature 8–9 mm in black or grey.
- Plot order: cyan first, then red, sheet not moved in between.

## Left to the builder

- Exact off-axis maths and where the eye option threads through `buildSVG` / `fitCamera`.
- How the preview overlay is composed in the DOM.
- Stroke order and dedup tolerance within each eye.

## Process

Commit locally in both repos; push the editor to GitHub only after Micha has seen and approved it.
