# Grid Editor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A browser editor for abstract plotter drawings whose strokes run on a two-level grid (tiles, each divided
into a fine grid), with hand-placed and random strokes, one pen per colour, and per-pen SVG export.

**Architecture:** Plain ES modules with no build step, like `drawings/pool/`. The pure logic (`model.mjs`,
`random.mjs`, `export.mjs`) runs in Node and the browser and is tested with `node --test`. `index.html` + `ui.mjs`
hold the SVG view and the controls.

**Tech Stack:** Vanilla JS (ES modules), SVG, Node 26 test runner. No dependencies.

**Spec:** `docs/superpowers/specs/2026-12-18-grid-editor-design.md`

## Global Constraints

- All points are integer lattice coordinates `[i, j]` (i to the right, j downwards, `[0,0]` = top-left grid
  corner); moves are horizontal, vertical or 45° diagonal, one lattice step at a time. Nothing leaves the lattice.
- Sheets in mm: A4 = 210 × 297, A3 = 297 × 420; landscape swaps. Defaults: A4 portrait, margin 15, tile 20, n 6.
- Export SVG format exactly as `drawings/pool/svg.mjs`: `<svg ... width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">`,
  one `<g fill="none" stroke="{colour}" stroke-width="0.5" stroke-linecap="round">` of `<polyline>`s, numbers with
  2 decimals. File names `<name>-<k>-<pen>.svg` (k = 1-based pen order, only pens with lines) and `<name>-preview.svg`.
- No same-pen edge is exported twice. Different pens on the same edge are both kept.
- Random strokes are deterministic for the same drawing grid, params and seed.

## Review Focus

- A grid that doesn't fit the sheet (tile larger than the usable area, n = 1): layout returns ≥ 1 tile per axis or
  an explicit error the UI shows; never NaN coordinates. (Test in Task 1.)
- Two consecutive identical clicked points, or a stroke of a single point: path has no zero-length moves; a
  single-point stroke exports nothing. (Tests in Tasks 1 and 3.)
- Grid shrunk after drawing: strokes outside are clipped on export and the count is reported. (Test in Task 3.)
- Random stroke in a 1 × 1 tile grid or with more tiles requested than exist: terminates, stays inside. (Test in Task 2.)
- Loading a JSON from an older/other file (missing `pens` or `params`): falls back to defaults instead of crashing.
  (Test in Task 1 via `normalize`.)

---

### Task 1: Drawing model and lattice paths

**Files:**
- Create: `drawings/grid/model.mjs`
- Test: `drawings/grid/test/model.test.mjs`

**Interfaces:**
- Produces:
  - `SHEETS = {A4: [210, 297], A3: [297, 420]}`
  - `DEFAULT_PENS`: array of `{id, name, colour}`: teal `#1aa3a3`, red `#d8322a`, orange `#f47a20`,
    blue `#1f4fa8`, green `#8ccf5a`, black `#111111`.
  - `newDrawing() -> Drawing` with `{sheet: {size: 'A4', orient: 'portrait', margin: 15}, grid: {tile: 20, n: 6}, pens: DEFAULT_PENS copy, strokes: []}`
  - `normalize(obj) -> Drawing`: fills missing fields with defaults; keeps known ones.
  - `layout(drawing) -> {w, h, cols, rows, f, x0, y0, I, J}`: sheet size in mm; tile count per axis
    `cols = max(1, floor((w - 2*margin) / tile))`, same for rows; `f = tile / n`; grid centred (`x0, y0` = mm of
    lattice `[0,0]`); `I = cols*n`, `J = rows*n` are the largest lattice indices.
  - `toMm(L, [i, j]) -> [x, y]`
  - `snap(L, [x, y]) -> [i, j]`: nearest lattice point, clamped to `0..I`, `0..J`.
  - `pathBetween(a, b) -> [[i,j], ...]`: every lattice point from a to b inclusive; diagonal steps first while
    both di and dj are non-zero, then straight steps. `pathBetween(a, a) = [a]`.
  - `strokePath(stroke) -> [[i,j], ...]`: joins `pathBetween` of consecutive `stroke.points`, without repeating
    the shared points.
  - `inGrid(L, [i,j]) -> boolean`

- [ ] **Step 1: Write failing tests** in `model.test.mjs`:
  - `layout(newDrawing())` → `cols 9, rows 13, f ≈ 3.333, I 54, J 78`, `x0 = (210-180)/2 = 15`, `y0 = (297-260)/2 = 18.5`.
  - A3 landscape → `w 420, h 297`.
  - tile 500 → `cols 1, rows 1`, all values finite.
  - `pathBetween([0,0],[3,1])` → `[[0,0],[1,1],[2,1],[3,1]]`; `pathBetween([2,2],[2,0])` → `[[2,2],[2,1],[2,0]]`;
    `pathBetween([1,1],[1,1])` → `[[1,1]]`.
  - every consecutive pair in `strokePath({points: [[0,0],[4,2],[4,2],[1,5]]})` differs by max(|di|,|dj|) = 1.
  - `snap` of a point far outside the sheet is clamped to the grid corner.
  - `normalize({strokes: [{points: [[0,0],[1,1]]}]})` has `sheet`, `grid` and `pens` defaults and the stroke kept.
- [ ] **Step 2:** `cd drawings/grid && node --test` → fails (module missing).
- [ ] **Step 3:** Implement `model.mjs` with the interfaces above.
- [ ] **Step 4:** `node --test` → all pass.
- [ ] **Step 5:** Commit `Grid Editor: model and lattice paths`.

### Task 2: Random stroke

**Files:**
- Create: `drawings/grid/random.mjs`
- Test: `drawings/grid/test/random.test.mjs`

**Interfaces:**
- Consumes: `layout`, `pathBetween`, `inGrid` from `model.mjs`.
- Produces:
  - `DEFAULT_RANDOM = {tiles: 8, fillMin: 0.3, fillMax: 1.0, steps: [1, 2], dirs: ['h', 'v', 'd'], seed: 1}`
  - `randomStroke(L, params) -> [[i,j], ...]` (a full lattice path, each step one lattice move).
  - `rng(seed) -> () => number` (mulberry32).

Algorithm (from the spec; details the tests don't fix are the implementer's):
1. Start in a random tile. Walk: next tile is a random 8-neighbour inside the grid, preferring unvisited ones;
   stop after `params.tiles` tiles or when no neighbour exists (1 × 1 grid).
2. Per tile pick `fill ∈ [fillMin, fillMax]`, `step ∈ steps`, `dir ∈ dirs` (`d` picks / or \ at random).
3. Hatch lines of the tile in that direction, spaced `step` fine units, clipped to the tile square; keep
   `ceil(fill × count)` consecutive lines, chosen so the run starts on the entry side and progresses towards the
   exit edge (the edge or corner shared with the next tile).
4. Serpentine: draw line 1, move along the lattice to the nearer end of line 2, draw it, … Connect with
   `pathBetween`; enter the tile from the current point and finish at a lattice point on the shared edge with the
   next tile, also with `pathBetween`.
5. Drop consecutive duplicate points.

- [ ] **Step 1: Write failing tests:**
  - same `L`, params and seed → identical output; seed 2 → different output.
  - every point satisfies `inGrid`; every consecutive pair is one lattice move (max(|di|,|dj|) = 1, not 0).
  - with default grid and `tiles: 8`, the path touches the interiors of ≥ 6 distinct tiles (tile of a point =
    `[floor(i/n), floor(j/n)]` for points not on a tile border).
  - a 1 × 1 grid (tile 500) with `tiles: 20` terminates and returns a non-empty path.
  - `dirs: ['h']` → no diagonal or vertical run longer than the connection moves: at least 70% of the moves are
    horizontal.
- [ ] **Step 2:** `node --test` → new tests fail.
- [ ] **Step 3:** Implement `random.mjs`.
- [ ] **Step 4:** `node --test` → all pass.
- [ ] **Step 5:** Commit `Grid Editor: random stroke`.

### Task 3: Export

**Files:**
- Create: `drawings/grid/export.mjs`
- Test: `drawings/grid/test/export.test.mjs`

**Interfaces:**
- Consumes: `layout`, `strokePath`, `toMm`, `inGrid` from `model.mjs`.
- Produces:
  - `penPolylines(drawing, penId) -> {lines: [[[i,j],...], ...], clipped: number}`: all strokes of that pen →
    unit edges (undirected, keyed `"i,j|i,j"` with the smaller point first), edges with an end outside the grid
    dropped (`clipped` = number of strokes that lost at least one edge), duplicates removed, then chained into
    polylines: repeatedly start at an odd-degree point if any remains, else any point, and walk unused edges,
    preferring to continue straight (same direction) at junctions.
  - `exportFiles(drawing, name) -> {files: [{filename, text}], clipped: number}` per the Global Constraints;
    the preview contains every pen's group and the drawing JSON in `<metadata>` (escaped as in `pool/svg.mjs`).
  - `safeName(s)` like `pool/scene.mjs` (lowercase, non-alphanumerics → `-`).

- [ ] **Step 1: Write failing tests:**
  - two strokes of the same pen over the same 3 edges → 3 unique edges exported; total exported length (lattice
    units, diagonal = √2) equals the union of edges.
  - the same edge in two pens → present in both pens' output.
  - a single-point stroke → no lines, no file for that pen.
  - a stroke with points beyond `I`/`J` (grid shrunk) → its outside edges are gone and `clipped === 1`.
  - an L-shaped stroke of 2 + 2 edges chains into exactly 1 polyline.
  - `exportFiles` of a drawing with teal and black strokes → filenames `x-1-teal.svg`, `x-6-black.svg`,
    `x-preview.svg`; teal file contains `stroke="#1aa3a3"` and `viewBox="0 0 210 297"`; coordinates within
    `[x0, x0 + cols·tile]`.
- [ ] **Step 2:** `node --test` → new tests fail.
- [ ] **Step 3:** Implement `export.mjs`.
- [ ] **Step 4:** `node --test` → all pass.
- [ ] **Step 5:** Commit `Grid Editor: per-pen export`.

### Task 4: Editor page

**Files:**
- Create: `drawings/grid/index.html`, `drawings/grid/ui.mjs`

**Interfaces:**
- Consumes: everything above.

Behaviour (spec "Interaction"):
- Left: the sheet as an SVG in mm (`viewBox` = sheet), tile borders as faint guides, fine grid fainter, strokes
  drawn from `strokePath` in their pen colour at 0.5 mm, selected stroke highlighted. Cursor shows the snapped
  lattice point; while drawing, a rubber-band preview of the path to the cursor.
- Right panel: sheet (A4/A3, portrait/landscape, margin), grid (tile mm, n), pens (buttons; active pen for new
  strokes; clicking a pen with a selection recolours it), random stroke (tiles, fill min/max, steps, directions,
  seed, "Add random", "Re-roll" on a selected random stroke), name, Save JSON, Load JSON, Export, Undo/Redo, a
  status line (stroke count, clipped strokes, grid size in tiles and fine spacing in mm).
- Keys: click adds a point; double-click or Enter ends the stroke (needs ≥ 2 distinct points); Esc cancels;
  Backspace removes the last point; click on a stroke when not drawing selects it (hit test: distance to its
  path < 1.5 mm), click on empty paper starts a new stroke; Delete removes the selection; Ctrl+Z / Ctrl+Y.
- Undo: stack of JSON snapshots of the drawing.
- Save/Export: downloads (`<name>.json`; export files as separate downloads). Load: file input → `normalize`.
- Opens via `npx http-server drawings/grid` or any static server (ES modules need http).

- [ ] **Step 1:** Write `index.html` and `ui.mjs`.
- [ ] **Step 2:** Serve and check in a browser (Playwright): draw a 3-point stroke, add 2 random strokes in
  different pens, select and recolour one, delete one, undo, change n from 6 to 4, export. Expect no console
  errors and the exported SVG files to open.
- [ ] **Step 3:** Commit `Grid Editor: editor page`.

### Task 5: Example and pipeline check

**Files:**
- Create: `drawings/grid/example.json`, `drawings/grid/example/` (exported SVGs + G-code + preview)
- Modify: `drawings/README.md` (a section for the Grid Editor: how to open, export, run `gcode.py`/`rescale.py`)

- [ ] **Step 1:** Make an example with a few hand strokes and 3–4 random strokes in two pens; export.
- [ ] **Step 2:** `../pipeline/.venv/Scripts/python gcode.py grid/example/example-*-*.svg` (skip the preview) →
  `problems: []` for each file.
- [ ] **Step 3:** Commit `Grid Editor: example and README`.
