# Stereo cube swarm (red/cyan anaglyph) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stereo (red/cyan anaglyph) rendering in the shape-scene editor, and a plotted stereo cube swarm in mini-plotter.

**Architecture:** The editor (`C:\Users\micha\cube-scene-editor\index.html`, single HTML file) gets the shape-scene editor, then an `eye` option in `buildSVG` (parallel cameras, off-axis shift). Its engine block is marked with `// ENGINE BEGIN` / `// ENGINE END` and extracted into `drawings/shapes-core.mjs` by a small script, so the plotter renders with exactly the editor's code. A node script renders both eyes as mm polylines; a Python script de-duplicates, chains and writes G-code through the existing `gcode.py`.

**Tech Stack:** three 0.170.0, clipper-lib 6.4.2 (npm, same as the editor's CDN), node:test (Node 26), Python + shapely + vpype (pipeline venv), pytest.

**Spec:** `docs/superpowers/specs/2026-12-09-stereo-anaglyph-design.md`

## Global Constraints

- Left eye = **cyan**, right eye = **red**. Plot order: cyan first (`stereo-1-cyan`), then red (`stereo-2-red`), then `stereo-3-sign`.
- Mono output of `buildSVG` (eye 0 / stereo off) must be byte-identical to the downloaded shape-scene editor's.
- Old scenes (`cubes` list, no `stereo` block) must load unchanged.
- Parallax on paper at most ±7 mm; picture about 180 × 250 mm portrait, centred on A4 (210 × 297).
- Lines only in stereo output: wire mode, shadows off, hidden lines off.
- G-code via `gcode.py` (shared origin, `vertical_flip`); pen up 65 / down 95.
- **Deviation from spec, decided while planning:** `drawings/core.mjs` stays as it is. The existing drawings index cube vertices by bit pattern (`so.verts[i]`, e.g. `dissolve.mjs`), which the shape engine's hull vertices do not keep, so replacing it would break them. The new engine goes into a new file `drawings/shapes-core.mjs`.
- Nothing is pushed to GitHub until Micha has seen the editor.

## Review Focus

- Stereo on, focus behind every shape (all shapes in front of the paper): readout and export still correct, no NaN. → test `focus beyond the scene` in Task 2.
- A scene saved in the old cube editor (has `cubes`, no `shapes`, no `stereo`) opened in the new editor with stereo switched on. → test `old cube scene renders in stereo` in Task 2.
- Shapes crossing the near plane for one eye only. → test `eye outside a shape` in Task 2: renders, no throw.
- Exported per-eye SVGs reopened in the editor: scene metadata intact, including `stereo`. → test `metadata round trip` in Task 2.
- The red and cyan G-code files land in the same frame on paper. → `gcode.py`'s flip assert plus the bounds check in Task 4.

---

### Task 1: Shape editor replaces the cube editor; engine extract

**Files:**
- Modify: `C:\Users\micha\cube-scene-editor\index.html` (replace with `C:\Users\micha\Downloads\Neuer Ordner\Neuer Ordner\shape-scene-editor.html`, then add the two marker comments)
- Create: `drawings/sync_engine.mjs`, `drawings/shapes-core.mjs` (generated), `drawings/tests/engine.test.mjs`, `drawings/tests/golden/mono-*.svg`
- Modify: `drawings/package.json` (add `clipper-lib` 6.4.2)

**Interfaces:**
- Produces: `drawings/shapes-core.mjs` exporting `DEFAULT_SCENE, mulberry32, randomShapes, randomCubes, shapesOf, cubeSolids, buildSVG, fitCamera, sceneFromSVG, mergeScene, lightVector`. `buildSVG(THREE, scene, {clipper, metadata}) -> {svg, stats}` (clipper = `require('clipper-lib')`).
- `node sync_engine.mjs [path-to-index.html]` (default `C:/Users/micha/cube-scene-editor/index.html`) rewrites `shapes-core.mjs` from the text between the markers, adds `import`-free header and the export line.

- [ ] Step 1: Copy the shape editor over `index.html`. Commit in the editor repo: "Replace the cube editor with the shape scene editor".
- [ ] Step 2: Put `// ENGINE BEGIN` before the `// ---- Shape scene -> two-tone SVG core` line and `// ENGINE END` after `sceneFromSVG`; move `mergeScene` (and the `clone` helper it needs) inside the markers if they sit outside. Nothing else changes. Commit.
- [ ] Step 3: Write `sync_engine.mjs`, run it, `npm install clipper-lib@6.4.2`.
- [ ] Step 4: Write `engine.test.mjs`: for three fixed scenes (default scene with seed 7; `breakout/breakout-scene.json` via `mergeScene`; a 30-shape mixed scene with `gen.types` of all shapes, `style.cubes='wire'`) render `buildSVG` and compare with golden files. Generate the goldens once from this unmodified engine (test writes them when missing, prints that it did). Run `node --test tests/` → PASS. Commit in mini-plotter.

### Task 2: Stereo in the engine

**Files:**
- Modify: `C:\Users\micha\cube-scene-editor\index.html` (inside the engine markers), regenerate `drawings/shapes-core.mjs`
- Create: `drawings/tests/stereo.test.mjs`

**Interfaces:**
- Consumes: Task 1 exports.
- Produces:
  - `DEFAULT_SCENE.stereo = { on: false, eye: 0.5, focus: 0 }`. `focus: 0` means “distance from camera to target”. `mergeScene` fills it.
  - `stereoCamera(THREE, scene, eye) -> THREE.PerspectiveCamera`, where eye is -1 (left), 0 or +1 (right). Position and target are moved by `eye * stereo.eye / 2` along the camera's right vector. The projection gets an off-axis x shift so that points at distance `focus` along the view axis have zero parallax. `eye 0` returns the exact camera `buildSVG` uses today.
  - `buildSVG(THREE, scene, {..., eye})` uses `stereoCamera` and is unchanged for eye 0 / missing.
  - `stereoParallax(THREE, scene) -> {min, max}` gives the horizontal parallax `xR - xL` over all shape vertices, as a fraction of the output width. Negative means in front of the paper.
  - `buildStereo(THREE, scene, opts) -> {left, right, preview}`: three SVG strings. Left and right are in wire mode with shadows and hidden lines off. Left gets stroke `#00a0d0` (cyan), right `#e0202a` (red), and both have the same viewBox. Each embeds metadata when `opts.metadata`. The preview is one SVG with a white background and both line layers under `mix-blend-mode:multiply`.

- [ ] Step 1: Write the failing tests in `stereo.test.mjs`:
  - `mono unchanged`: goldens from Task 1 still match with `stereo.on=true` but `eye` omitted.
  - `zero parallax at focus`: a point on the view axis at distance `focus` projects to the same x (±1e-6 of width) in both eyes, and to the same y for any point (no vertical parallax).
  - `near is crossed`: for a point nearer than focus, `xR - xL < 0`. For a farther one it's `> 0`.
  - `parallax grows with eye`: doubling `stereo.eye` doubles `stereoParallax` max (±1 %).
  - `focus beyond the scene`: with focus = 10 × the scene depth, `min < max < 0` and no NaN in the SVGs.
  - `old cube scene renders in stereo`: breakout scene + `stereo.on` gives `left` ≠ `right`, and both contain a wire path.
  - `eye outside a shape`: camera placed so that one eye sits inside a shape, and `buildStereo` doesn't throw.
  - `metadata round trip`: `sceneFromSVG(left).stereo` deep-equals the input `stereo`.
- [ ] Step 2: `node --test tests/` fails on the new tests.
- [ ] Step 3: Implement in the editor's engine block, then `node sync_engine.mjs`.
- [ ] Step 4: `node --test tests/` passes. Commit both repos ("Stereo cameras and red/cyan export in the engine").

### Task 3: Stereo UI in the editor

**Files:** Modify `C:\Users\micha\cube-scene-editor\index.html` (outside the engine block)

**Interfaces:** Consumes `stereoParallax`, `buildStereo`, `scene.stereo`.

- [ ] Step 1: A new `<details>` section "Stereo" after "Export" with:
  - checkbox "Red/cyan stereo"
  - range "Eye distance" from 0 to 3 in steps of 0.01
  - range "Focus depth" from 0.1 to 3 × the camera distance, plus a "Focus on centre" button that sets focus to the camera–target distance
  - a readout "Depth: X % in front … Y % behind of the picture width"
  - hint text: "Left eye cyan, right eye red. Keep depth within about ±4 % for comfortable viewing."
  All inputs go through `onChange` / `syncUI` like the other controls and are saved in `S.stereo`.
- [ ] Step 2: When stereo is on, `renderSVG` shows `buildStereo(...).preview` on the plate, and "Download SVG" saves `<stamp>-L-cyan.svg` and `<stamp>-R-red.svg`. A series uses `preview` for its tiles and puts both files of each scene in the zip.
- [ ] Step 3: Verify in a browser (Playwright, opening `file:///C:/Users/micha/cube-scene-editor/index.html`):
  - stereo off: the plate looks as it did before
  - stereo on: red and cyan overlap, the readout updates when you drag eye distance, and the download produces two files
  - an old scene from `drawings/breakout/breakout-scene.json` loads
  - the browser console shows no errors

  Take a screenshot. Commit in the editor repo ("Stereo section: preview and per-eye export").

### Task 4: The stereo swarm drawing

**Files:**
- Create: `drawings/stereo.mjs`, `drawings/stereo.py`, `drawings/stereo/stereo-scene.json` (written by `stereo.mjs`), `drawings/stereo/*.svg|gcode`, `drawings/stereo/preview.svg`
- Modify: `drawings/make.sh`, `drawings/README.md`

**Interfaces:**
- `node stereo.mjs <seed> build/stereo.json` builds the scene, writes `stereo/stereo-scene.json` and writes `{"cyan": [[[x,y],...],...], "red": [...]}` in mm on A4.
  - Scene: 40 cubes with sizes 0.6–1.8, spread `[3, 3, 9]` deep along the view axis. The camera is on the +z axis looking at the swarm centre, fov 30, output 1800 × 2500 px = 180 × 250 mm. `fitCamera` uses margin 1.15. Focus is the centre distance.
  - The script picks `stereo.eye` by bisection so that `max(|min|, |max|)` parallax × 180 mm = 7 mm (±0.2).
  - The lines come from the wire paths of `buildStereo(...).left/right` (parse `d`: M/L only), scaled by 0.1 and offset so the picture is centred at (105, 148.5).
- `python stereo.py build/stereo.json stereo` runs `strokes.dedup` and then `strokes.chain` per colour, and drops lines shorter than 1 mm. It writes `stereo/stereo-1-cyan.svg` and `stereo/stereo-2-red.svg` in the same form as `hatch_scene.py` (A4 viewBox, mm polylines), and prints the stroke counts and the bounds of each colour.

- [ ] Step 1: Write `stereo.mjs` and `stereo.py`, then run them with seed 1.
- [ ] Step 2: Check:
  - both colours' bounds lie inside x 15–195 and y 20–280
  - the largest horizontal offset between matching cube outlines is ≤ 7 mm
  - `python gcode.py stereo/stereo-1-cyan.svg stereo/stereo-2-red.svg` prints `problems: []` for both, and its Y-flip assert passes
- [ ] Step 3: `python sign.py "Stereo Swarm" 285 stereo/stereo-3-sign.gcode`, and then the preview: `python preview.py stereo/preview.svg "stereo/stereo-1-cyan.gcode=#00a0d0=1.3" "stereo/stereo-2-red.gcode=#e0202a=1.3" "stereo/stereo-3-sign.gcode=#111=.5"`.
- [ ] Step 4: Try seeds 1–6 and keep the one where cubes overlap least while still filling the depth. Show Micha the preview (also on screen with glasses). Add the drawing to `make.sh` and the README (plot order, pens, white paper).
- [ ] Step 5: Commit ("Add drawing: Stereo Swarm").

### Task 5: Pen test card

**Files:** Create `drawings/stereo/pentest.py`, `drawings/stereo/pentest-slot1..8.gcode`

- [ ] Step 1: `pentest.py` writes 8 G-code files. Slot n draws a 30 × 20 mm patch of serpentine hatching at 2 mm spacing, plus a 3 mm stroke-number tick mark. The patches sit in a 2 × 4 grid inside x 20–190, y 40–200 on A4, and the files go through `gcode.py`. Micha plots each slot with a different candidate pen and writes the pen names by hand.
- [ ] Step 2: Run it. Every file prints `problems: []`, and no two slot bounds overlap. Add one line to the README ("look through each lens: the right pen disappears behind its own colour's lens"). Commit.

### Task 6: Hand-over

- [ ] Run `node --test tests/` and `pytest tests/` in `drawings/`: all pass.
- [ ] Show Micha the editor screenshot and the preview, and ask before pushing the editor repo.
