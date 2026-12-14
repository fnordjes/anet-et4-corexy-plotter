# Pool Editor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A browser editor in `drawings/pool/` for inflatable letters and puffed/plain shapes floating on wavy
water, exporting hatched, hidden-line, one-SVG-per-pen plotter drawings.

**Architecture:** Plain ES modules (`.mjs`) that run both in the browser and in Node: font → glyph polygons →
inflated bodies / parametric shapes (mesh + hatch line families in local coordinates) → floating pose on a
sine-wave height field → projection onto the sheet → light-based line thinning → visibility against a **CPU**
depth/ID buffer (testable in Node, no WebGL) with a 1.8 mm gap → polylines per pen → SVG. The page
(`index.html` + `ui.mjs`) uses three.js only for the shaded placing view; the line preview and the export call
the same `renderScene`. A Node CLI renders a saved scene the same way.

**Tech Stack:** JavaScript ES modules, three.js 0.170.0 (math + editor view), opentype.js 1.3.4, `node:test`.
Browser loads both via an import map from jsdelivr (as cube-scene-editor does); Node from `drawings/node_modules`.

**Spec:** `docs/superpowers/specs/2026-12-14-pool-editor-design.md`

## Global Constraints

- World: three.js convention, **Y up**, water is the XZ plane at rest; height y = h(x, z).
- Paper units mm. Sheets: A4 210×297, A3 297×420, portrait/landscape, margin (default 15 mm).
- Hatch spacing on paper: finest 0.6 mm (in shadow) up to 4× that (2.4 mm) in light; none in the highlight.
- Gap: lines stop **1.8 mm** (default, `scene.hatch.gap`) short of a different object in front of them. No gap
  at the waterline (water id 0 never causes a gap on an object); ripple lines keep the full gap to every object.
- Strokes shorter than 1 mm (`scene.hatch.minStroke`) are dropped; projected samples ≤ 0.3 mm apart.
- SVG format exactly like existing drawings (`helgaline/helgaline-1-front.svg`): `<svg xmlns width="210mm"
  height="297mm" viewBox="0 0 210 297">`, one `<g fill="none" stroke="<color>" stroke-width="0.5"
  stroke-linecap="round">`, `<polyline points="x,y x,y …"/>`, 2 decimals; must pass `python gcode.py`.
- Letters lie flat, face up. Open water, no pool edge. One object per glyph.
- Non-goals: cast shadows, reflections, physics, G-code in the editor, changes to cube-scene-editor.
- Tests: `node --test tests/` from `drawings/`; new test files `drawings/tests/pool-*.test.mjs`.
- Test font: `C:/Windows/Fonts/ariblk.ttf` (Arial Black, used by `letters3d.py`).
- The page is served, not opened from file:// (ES modules): `python -m http.server 8000` in `drawings/`, open
  `http://localhost:8000/pool/`.

## Review Focus

1. Glyphs with holes and several contours ("B", "8", "%", "i"), and fonts whose contour direction is reversed
   (CFF/OTF): holes must be found by nesting, not winding — test in Task 2.
2. Spaces and characters missing from the font in the typed text: they advance the row but make no object, no
   crash — test in Task 2.
3. Two objects overlapping or interpenetrating (letters pushed together): visibility and gap still correct —
   test in Task 6.
4. Camera low enough that the horizon is in the frame: water sections far away must not wrap around through
   points behind the camera (w ≤ 0) — test in Task 6.
5. An object pushed fully under water (large negative float or big waves): produces no lines and no error; an
   object fully above water: no waterline — test in Task 6.

---

## File Structure (all under `drawings/`)

| File | Responsibility |
|---|---|
| `pool/scene.mjs` | scene schema, defaults, `mergeScene`, pens lookup |
| `pool/water.mjs` | seeded sine-wave height field |
| `pool/glyphs.mjs` | font + text → per-glyph polygons with holes |
| `pool/body.mjs` | the `Body` type helpers (mesh building, line sampling, bbox) |
| `pool/inflate.mjs` | glyph polygons → inflated letter `Body` |
| `pool/shapes.mjs` | box/sphere/cylinder/cone/pyramid/ring, puffed or plain → `Body` |
| `pool/float.mjs` | floating pose of an object on the water |
| `pool/density.mjs` | light vector, darkness, which hatch lines survive |
| `pool/raster.mjs` | CPU depth + ID buffer, occluding-boundary distance transform |
| `pool/render.mjs` | whole scene → polylines per pen (mm) |
| `pool/svg.mjs` | polylines → SVG files |
| `pool/cli.mjs` | Node: scene.json + font → SVG files |
| `pool/index.html`, `pool/ui.mjs` | the editor page |
| `tests/pool-*.test.mjs` | tests |

### Shared types (defined once, used everywhere)

```js
// Line: one hatch line or crease, in local coordinates
// { k: int,              // index of the line within its family (0,1,2,… at the finest spacing), for density
//   pts: Float32Array,   // x,y,z,x,y,z,…  (consecutive samples at most `sample` apart)
//   nrm: Float32Array }  // outward unit normal per sample (same length as pts)
// Body:
// { positions: Float32Array, indices: Uint32Array,   // closed triangle mesh, outward-facing (CCW from outside)
//   families: { outline: Line[], surface: Line[] },
//   creases: Line[],                                // seams and sharp edges (k = 0), drawn with the outline stroke
//   bbox: { min:[x,y,z], max:[x,y,z] } }
// Polylines (output): Array<Float64Array>  — x0,y0,x1,y1,… in sheet mm, y down
```

---

### Task 1: Scene model and water

**Files:**
- Create: `drawings/pool/scene.mjs`, `drawings/pool/water.mjs`, `drawings/tests/pool-scene.test.mjs`
- Modify: `drawings/package.json` (add `"opentype.js": "1.3.4"`, run `npm install`)

**Interfaces:**
- Produces:
  - `DEFAULT_SCENE` and `mergeScene(partial) -> Scene` (deep merge onto a clone of the defaults; `objects` and
    `pens` replaced, not merged).
  - `sheetSize(sheet) -> {w, h}` in mm.
  - `penOf(scene, penId) -> {id, name, color}` (falls back to the first pen).
  - `makeWater(water) -> { height(x, z) -> number, normal(x, z) -> [nx, ny, nz] }` (unit normal, ny > 0).

Scene defaults (exact):

```js
{ version: 1,
  sheet: { size: 'A4', orientation: 'portrait', margin: 15 },
  camera: { fov: 35, position: [0, 28, 55], target: [0, 0, 0] },
  light: { azimuth: 135, elevation: 45 },
  hatch: { spacing: 0.6, gap: 1.8, minStroke: 1 },
  water: { seed: 1, waves: 3, amp: 0.5, length: 16, dir: 0, follow: 1,
           ripples: true, rippleStep: 1.5, rings: 0, ringStep: 1.2, pen: 'p1' },
  font: { name: '' },
  pens: [ { id: 'p1', name: 'black', color: '#222222' } ],
  objects: [] }
// glyph object: { id, type: 'glyph', char, size: 10, x, z, turn: 0, tilt: [0, 0], float: 1,
//                 puff: { height: 1.6, radius: 1.2 }, hatch: 'outline', angle: 45, outline: true, pen: 'p1' }
// shape object: { id, type: 'shape', kind: 'box'|'sphere'|'cylinder'|'cone'|'pyramid'|'ring',
//                 size: [4, 4, 4], puffed: true, puff: 0.35, x, z, turn: 0, tilt: [0, 0], float: 0.8,
//                 hatch: 'outline', angle: 45, outline: true, pen: 'p1' }
```

Water: `waves` sine components from `mulberry32(seed)` (copy the 8-line function from `shapes-core.mjs`):
direction `dir ± 30°`, wavelength `length × (0.6…1.4)`, amplitude `amp × (0.5…1)`, phase `0…2π`;
`h = Σ aᵢ sin(kᵢ·(x cosθᵢ + z sinθᵢ) + φᵢ)` with `kᵢ = 2π/λᵢ`; normal from the analytic gradient.

- [ ] **Step 1: Write failing tests** in `tests/pool-scene.test.mjs`:
  - `mergeScene keeps defaults`: `mergeScene({}).hatch.gap === 1.8`; `mergeScene({water:{amp:2}}).water.seed === 1`
    and `.water.amp === 2`; `mergeScene({objects:[o]}).objects.length === 1`; defaults object not mutated.
  - `sheetSize`: A4 portrait `{w:210,h:297}`, A3 landscape `{w:420,h:297}`.
  - `water is deterministic and bounded`: same seed → same `height(3.1, -7.2)`; different seed → different;
    over a 50×50 grid `|h| ≤ waves × amp`.
  - `water normal matches the slope`: at 20 random points, `normal` equals the normalised
    `(-∂h/∂x, 1, -∂h/∂z)` from central differences (ε=1e-4) to 1e-3; `amp: 0` → normal `[0,1,0]`.
- [ ] **Step 2: Run** `node --test tests/pool-scene.test.mjs` — expected FAIL (module not found).
- [ ] **Step 3: Implement** `pool/scene.mjs` and `pool/water.mjs` as specified; add opentype.js to `package.json`, `npm install`.
- [ ] **Step 4: Run** `node --test tests/pool-scene.test.mjs` — expected PASS; `node --test tests/` — existing tests still PASS.
- [ ] **Step 5: Commit** `git add pool/scene.mjs pool/water.mjs tests/pool-scene.test.mjs package.json package-lock.json` —
  "Pool editor: scene model and wave height field".

### Task 2: Glyph polygons from a font

**Files:**
- Create: `drawings/pool/glyphs.mjs`, `drawings/tests/pool-glyphs.test.mjs`

**Interfaces:**
- Consumes: an opentype.js `Font` (`opentype.parse(arrayBuffer)`), passed in (the module does not import opentype).
- Produces: `textGlyphs(font, text, size, tol = size/400) -> Glyph[]` where
  `Glyph = { char, origin: [x, y], polygons: [{ outer: [[x,y],…], holes: [[[x,y],…],…] }] }`;
  `size` is the em size in world units; each glyph's polygons are centred on their own bbox centre and
  `origin` is that centre in the text row (baseline y = 0, y up, advance widths + kerning from the font).
  Characters with no contours (space, missing glyph → `.notdef`) yield no `Glyph` but still advance.
  Also `ringsToPolygons(rings) -> polygons` (exported for tests).

Approach: flatten each glyph's path commands (`glyph.getPath(0, 0, size)`, Q/C curves subdivided until within
`tol`), flip y to up, drop rings with < 3 points or zero area. **Nesting, not winding**: a ring's depth = number
of other rings containing its first point; even depth → outer, odd → hole of the smallest containing even ring;
then orient outers CCW, holes CW.

- [ ] **Step 1: Write failing tests** (load the font with `fs.readFileSync('C:/Windows/Fonts/ariblk.ttf')`):
  - `"O" has one outer and one hole`; `"B"` has one outer and two holes; `"i"` has two outers and no holes;
    `"%"` has two holes in total.
  - `holes by nesting not winding`: `ringsToPolygons` on two concentric squares with the *same* orientation, and
    again with both reversed, gives one outer + one hole both times; outer area > 0 (CCW), hole area < 0.
  - `spaces advance but make no glyph`: `textGlyphs(font, 'A A', 10)` → 2 glyphs; second origin x − first origin
    x > advance of 'A' (scaled); `textGlyphs(font, '\u0378', 10)` (unassigned) → `[]` without throwing.
  - `size scales`: bbox height of "H" at size 20 = 2 × at size 10 (±1%).
- [ ] **Step 2: Run** `node --test tests/pool-glyphs.test.mjs` — expected FAIL.
- [ ] **Step 3: Implement** `pool/glyphs.mjs`.
- [ ] **Step 4: Run** `node --test tests/pool-glyphs.test.mjs` — expected PASS.
- [ ] **Step 5: Commit** — "Pool editor: glyph polygons with holes from a font".

### Task 3: Body helpers and inflated letters

**Files:**
- Create: `drawings/pool/body.mjs`, `drawings/pool/inflate.mjs`, `drawings/tests/pool-inflate.test.mjs`

**Interfaces:**
- Consumes: `Glyph.polygons` (Task 2).
- Produces:
  - `body.mjs`: `bboxOf(positions) -> {min,max}`; `resample(pts, nrmFn, sample) -> Line` helper;
    `meshVolume(positions, indices) -> number` (signed, > 0 for outward meshes; used by tests);
    `isClosed(indices) -> boolean` (every edge shared by exactly two triangles).
  - `inflate.mjs`: `inflateGlyph(polygons, { height, radius, step, sample, angle }) -> Body`.

Geometry: glyph plane maps to local `(x = gx, z = −gy)`, seam at y = 0. Distance field d (inside, to the
outline) on a grid of cell `min(radius/6, step/2)`. Top surface `y = height · f(min(d/radius, 1))` with
`f(t) = sqrt(1 − (1 − t)²)` (vertical at the rim, flat plateau inside); underside mirrored at `0.6 ×` that.
Rim vertices lie exactly on the (flattened) outline so the mesh is closed. Normals from the surface gradient.
- `families.outline`: iso-lines of d at `d = step·(k+1)`, k = 0,1,2,… while inside, top surface only (the
  underside is under water), lifted to the surface, resampled to `sample`.
- `families.surface`: sections of the top surface by vertical planes at `step` spacing, perpendicular to the
  direction `angle` (degrees in the glyph plane), k counted from one end.
- `creases`: the seam (outline rings at y = 0).

- [ ] **Step 1: Write failing tests** (polygons from `textGlyphs(font,'O',10)` and a synthetic 10×4 rectangle):
  - `closed outward mesh`: `isClosed(indices)`; `meshVolume > 0`.
  - `height profile`: rectangle with height 1.6, radius 1.2 → max y ≈ 1.6 (±2%), min y ≈ −0.96; point at the
    centre has y ≈ 1.6; seam vertices at y = 0.
  - `hole stays open`: for "O", the surface y at the centre of the counter is not on the body (a vertical ray
    at the hole centre hits no triangle).
  - `outline family`: rectangle with step 0.5 → lines k = 0,1,2,3 exist (d = 0.5…2.0 < 2 = half width), all
    points of line k at distance `0.5(k+1)` from the rectangle outline in the plane (±cell); every normal is unit
    with y > 0.
  - `surface family`: angle 0 on the rectangle → lines are at constant x (±1e-6) spaced 0.5.
  - `samples are dense`: consecutive points of every line ≤ `sample` apart.
- [ ] **Step 2: Run** `node --test tests/pool-inflate.test.mjs` — expected FAIL.
- [ ] **Step 3: Implement** `pool/body.mjs` and `pool/inflate.mjs`.
- [ ] **Step 4: Run** — expected PASS.
- [ ] **Step 5: Commit** — "Pool editor: inflated letters (mesh, outline and surface hatch lines, seam)".

### Task 4: Shapes, puffed or plain

**Files:**
- Create: `drawings/pool/shapes.mjs`, `drawings/tests/pool-shapes.test.mjs`

**Interfaces:**
- Consumes: `body.mjs` helpers (Task 3).
- Produces: `makeShape(kind, { size: [sx, sy, sz], puffed, puff, step, sample, angle }) -> Body`, centred on the
  origin, y up; `KINDS = ['box','sphere','cylinder','cone','pyramid','ring']`.

Geometry (local, size = bbox extents):
- **Plain**: box 6 faces; pyramid square base + 4 triangles; cone side + base disc; cylinder side + 2 discs;
  sphere = ellipsoid; ring = torus (tube radius `sy/2`, centred in the xz extents). Sharp edges go in `creases`.
- **Puffed** (`puff` 0…1 rounds more): box → superellipsoid with exponent `2 + 8·(1 − puff)`; cylinder/cone/
  pyramid → their profile rounded by the same superellipse blend so edges become pillowy; sphere and ring
  unchanged. Puffed shapes have no `creases` except the cone/pyramid apex is allowed to stay a point.
- `outline` family: lines parallel to the base/rim — latitude rings around y (sphere, puffed box, cylinder side,
  cone side, pyramid sides as horizontal sections, torus circles of constant tube angle); on a flat face of a
  plain shape, inset copies of that face's own edge polygon at `step·(k+1)`.
- `surface` family: meridians (sphere, puffed box), lines along the axis (cylinder), generators (cone),
  rings around the tube (torus); on flat faces parallel lines at `angle`.

- [ ] **Step 1: Write failing tests**, for every kind × {plain, puffed}:
  - `closed outward mesh` (`isClosed`, `meshVolume > 0`), bbox equals `size` (±2%, centred).
  - `families non-empty` for both `outline` and `surface`; unit normals; normals point outward (dot with the
    vector from the centroid > 0 for sphere/box samples).
  - `plain box creases` = 12 edges; `puffed box` has 0 creases; puffed box volume lies between the plain box and
    the inscribed ellipsoid.
  - `box outline on a face`: plain box 4×4×4, step 0.5 → the top face carries inset squares with half-sides
    1.5, 1.0, 0.5.
  - `sphere outline rings` lie in planes y = const (±1e-6).
- [ ] **Step 2: Run** `node --test tests/pool-shapes.test.mjs` — expected FAIL.
- [ ] **Step 3: Implement** `pool/shapes.mjs`.
- [ ] **Step 4: Run** — expected PASS.
- [ ] **Step 5: Commit** — "Pool editor: puffed and plain shapes with hatch line families".

### Task 5: Floating pose and light density

**Files:**
- Create: `drawings/pool/float.mjs`, `drawings/pool/density.mjs`, `drawings/tests/pool-float.test.mjs`

**Interfaces:**
- Consumes: `makeWater` (Task 1), `Body.bbox`.
- Produces:
  - `poseObject(obj, bbox, water, follow) -> THREE.Matrix4` (local → world). Order: tilt by the water normal
    averaged over a 3×3 grid of the footprint (bbox xz, after `turn`) and slerped from up by `follow`, then the
    manual `tilt` [about x, about z] in degrees, then `turn` (degrees about y), then translate so the local origin
    sits at `(x, height(x, z) + float, z)`.
  - `lightVector(azimuth, elevation) -> [x, y, z]` unit, pointing towards the light (azimuth from +x towards +z).
  - `darkness(n, L) -> number` = `clamp((0.8 − dot(n, L)) / 1.6, 0, 1)` (highlight dot ≥ 0.8 → 0).
  - `rankOf(k) -> 0|1|2` = 2 if k % 4 == 0, 1 if k % 2 == 0, else 0.
  - `THRESHOLD = [0.7, 0.45, 0.2]` indexed by rank; a sample of line k survives where `darkness ≥ THRESHOLD[rankOf(k)]`.

- [ ] **Step 1: Write failing tests**:
  - `flat water`: amp 0, obj at (3, −2), float 1, turn 90 → matrix maps (0,0,0) → (3,1,−2) and (1,0,0) → (3,1,−3).
  - `follows the slope`: single wave with slope; follow 1 → transformed up vector equals the averaged water
    normal (±1e-3); follow 0 → up stays (0,1,0).
  - `density`: `darkness` at n = L is 0; at n = −L is 1; `rankOf(0..7)` = `[2,0,1,0,2,0,1,0]`; with darkness 0.5
    only lines with k % 2 == 0 survive; darkness 0.25 → only k % 4 == 0; darkness 0.1 → none.
- [ ] **Step 2: Run** `node --test tests/pool-float.test.mjs` — expected FAIL.
- [ ] **Step 3: Implement** `pool/float.mjs`, `pool/density.mjs`.
- [ ] **Step 4: Run** — expected PASS.
- [ ] **Step 5: Commit** — "Pool editor: floating pose on the waves, hatch density by light".

### Task 6: Depth/ID buffer and the scene renderer

**Files:**
- Create: `drawings/pool/raster.mjs`, `drawings/pool/render.mjs`, `drawings/tests/pool-render.test.mjs`

**Interfaces:**
- Consumes: everything above; `THREE.PerspectiveCamera` for the projection.
- Produces:
  - `raster.mjs`: `class DepthIdBuffer(w, h)` with `drawTriangle(ax,ay,az, bx,by,bz, cx,cy,cz, id)`
    (pixel coords, z = view depth, smaller is nearer, `id` ≥ 0, water = 0), `finish()`,
    `visible(x, y, z, id, tol) -> boolean` (own id at the pixel or any of its 8 neighbours within `tol` depth —
    neighbours make silhouette and crease samples survive), `gapHidden(x, y, id, gapPx) -> boolean`.
  - `render.mjs`: `makeProjector(scene) -> { project([x,y,z]) -> [sx, sy, depth] | null, pxPerMm }` (null when
    behind the near plane), and `renderScene(scene, { font, glyphCache }) -> { sheet: {w,h}, pens: { [penId]: Polylines } }`.

Gap rule (in `finish()`): mark **occluding-boundary pixels** — a pixel whose 4-neighbour has a different id and
greater depth. Compute an exact Euclidean distance transform with nearest-feature labels (Felzenszwalb–
Huttenlocher, 2 passes) over those pixels. `gapHidden` is true when the nearest boundary pixel is within
`gapPx` and its id ∉ {own id, 0}. Water boundaries (id 0) thus never cut object lines (no gap at the
waterline), and for ripples (id 0) every object boundary within the gap cuts.

`renderScene` pipeline:
1. Bodies: glyphs via `textGlyphs`/`inflateGlyph` (cache by char+size+puff), shapes via `makeShape`; `step` in
   world = `hatch.spacing` mm ÷ the object's projected mm-per-world-unit at its centre; `sample` = 0.3 mm the
   same way.
2. Pose with `poseObject`; transform mesh, lines and normals to world.
3. Buffer at `pxPerMm = 10` over the sheet; draw the water as a grid mesh (id 0) covering the camera's ground
   footprint out to 40 × wave length (skip triangles with a vertex behind the near plane); draw every object
   mesh (ids 1…n).
4. Object lines: hatch family `obj.hatch`, per sample drop if below water (`y < height(x,z)`), if
   `darkness < THRESHOLD[rankOf(k)]`, if not `visible`, or if `gapHidden`. Outline stroke (`obj.outline`):
   creases + mesh silhouette edges (triangle front/back change seen from the camera) + **waterline**
   (marching triangles on `y − height(x,z)` over the world mesh), each with the visibility tests but no density.
5. Ripples (`water.ripples`): sections of the height field at constant world distance from the camera along
   its horizontal forward direction, `rippleStep` apart, sampled every ≤ 0.3 mm projected; rings
   (`water.rings`) around each object at radius `footprint + i·ringStep`; both with `visible(…, 0)` and
   `gapHidden(…, 0, gap)`.
6. Clip everything to the sheet minus margin; split at dropped samples; drop strokes < `minStroke`; simplify
   with tolerance 0.05 mm; group by pen.

- [ ] **Step 1: Write failing tests** (`pool-render.test.mjs`, flat water unless stated, font from Task 2):
  - `buffer gap`: two overlapping squares (id 1 nearer, id 2 behind) → a point of id 2 at 10 px from id 1's
    edge with gapPx 18 is `gapHidden`; at 25 px it is not; id 1's own points near the edge are not hidden;
    a square of id 0 (water) in front of id 2 never hides id 2 by gap.
  - `single sphere`: sphere at origin, ripples off → pen p1 has polylines; all inside the margin box; no stroke
    shorter than 1 mm; the side towards the light has fewer polyline points than the side away from it.
  - `overlap`: two boxes interpenetrating, different pens → no sample of the farther one's pen within 1.7 mm of
    any visible point of the nearer one's pen where it is in front (check against the nearer box's projected
    silhouette polygon offset by 1.7 mm).
  - `same pen still gets the gap`: same two boxes, same pen → the farther box's lines stop ≥ 1.7 mm short of
    the nearer box's silhouette.
  - `submerged`: sphere with float −10 → no lines at all; sphere with float 10 → lines but no waterline points
    (no point within 0.1 of the water height).
  - `horizon in frame`: camera at [0, 3, 40] looking at [0, 2, 0], ripples on → renders without throwing, every
    ripple point inside the sheet, no ripple segment longer than 5 mm crossing the horizon line (wrap-around check).
  - `letters`: text "HI" as two glyph objects → each glyph id contributes lines; deterministic (two renders
    produce identical output).
- [ ] **Step 2: Run** `node --test tests/pool-render.test.mjs` — expected FAIL.
- [ ] **Step 3: Implement** `pool/raster.mjs` (`DepthIdBuffer`, half-space triangle rasteriser with
  perspective-correct depth, EDT with labels).
- [ ] **Step 4: Implement** `pool/render.mjs` (`makeProjector`, `renderScene`).
- [ ] **Step 5: Run** `node --test tests/pool-render.test.mjs` — expected PASS; a sphere scene on A4 renders in
  under 10 s (print the time).
- [ ] **Step 6: Commit** — "Pool editor: CPU depth/ID buffer with gap, scene renderer (hatching, waterline, ripples)".

### Task 7: SVG export and the command line

**Files:**
- Create: `drawings/pool/svg.mjs`, `drawings/pool/cli.mjs`, `drawings/tests/pool-svg.test.mjs`

**Interfaces:**
- Consumes: `renderScene` result, `penOf`, `sheetSize`.
- Produces:
  - `penSVG(polylines, pen, sheet) -> string` in the Global Constraints format.
  - `exportFiles(result, scene, name) -> [{ filename, text }]`: one file per pen *with lines*, named
    `${name}-${i}-${pen.name}.svg` with i = 1-based pen order in `scene.pens`; plus `${name}-preview.svg`
    with all pens (one `<g>` each) and the scene JSON in a `<metadata>` element.
  - CLI: `node pool/cli.mjs <scene.json> <font.ttf> [outdir]` writes `exportFiles` into `outdir` (default: a folder
    named after the scene next to it) and prints file names with stroke counts.

- [ ] **Step 1: Write failing tests**:
  - `pen svg format`: header exactly `<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">`
    for A4 portrait; one `<g … stroke="#222222" stroke-width="0.5" stroke-linecap="round">`; points with 2 decimals.
  - `files per pen`: scene with pens p1, p2 where only p2 has lines → files `x-2-<name>.svg` and `x-preview.svg` only.
  - `preview round-trips the scene`: the scene parsed from the preview `<metadata>` deep-equals the input.
- [ ] **Step 2: Run** `node --test tests/pool-svg.test.mjs` — expected FAIL.
- [ ] **Step 3: Implement** `pool/svg.mjs` and `pool/cli.mjs`; add `pool/example-scene.json` (text "POOL" in four
  glyph objects, one puffed ring, one plain box, two pens, ripples on).
- [ ] **Step 4: Run** tests — PASS. Then `node pool/cli.mjs pool/example-scene.json C:/Windows/Fonts/ariblk.ttf`
  and `python gcode.py pool/example-scene/example-scene-1-*.svg` — expected: G-code written, `problems: []`, no
  "Y flip is wrong" assertion.
- [ ] **Step 5: Commit** (svg.mjs, cli.mjs, test, example-scene.json and its output folder) —
  "Pool editor: SVG export per pen and a command line renderer".

### Task 8: The editor page

**Files:**
- Create: `drawings/pool/index.html`, `drawings/pool/ui.mjs`

**Interfaces:**
- Consumes: all modules; import map `three` → `https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js`,
  `three/addons/` → `…/examples/jsm/`, `opentype.js` → `https://cdn.jsdelivr.net/npm/opentype.js@1.3.4/dist/opentype.module.js`.
  (`glyphs.mjs` must not import opentype itself — the page and the CLI pass the parsed font.)

Behaviour:
- Left panel: font file picker (bytes kept in IndexedDB under the file name; on loading a scene whose font is
  not cached, show "choose <name>"); text field + "Add letters" (one glyph object each, laid out as a row from
  `Glyph.origin`, centred at the view target); shape buttons for the six kinds; object list (click selects;
  delete); properties of the selection (pen, puffed/plain or puff height/radius, size, hatch outline/surface,
  angle, outline stroke, float, turn, tilt); water (seed, waves, amp, length, dir, follow, ripples on/off,
  ripple step, rings, ring step, pen); light; camera fov; sheet size/orientation/margin; hatch spacing/gap;
  pens (add, rename, colour).
- Main view, two modes: **Shaded** — three.js meshes from the same Bodies and poses, water as a shaded mesh,
  OrbitControls writes back `scene.camera`; drag a selected object to move it on the water (ray onto y = 0),
  Shift+drag turns it. A frame shows the sheet's drawing area. **Lines** — `renderScene` result drawn as SVG at
  sheet aspect, recomputed on entering the mode and after edits (debounced 400 ms), with a "rendering…" note.
- Buttons: Save scene (download `<name>.json`), Load scene (file picker), Export SVGs (downloads `exportFiles`).

- [ ] **Step 1: Implement** `index.html` and `ui.mjs`.
- [ ] **Step 2: Verify in the browser (Playwright)**: serve `drawings/` with `python -m http.server 8000`, open
  `http://localhost:8000/pool/`; load `ariblk.ttf`, add "POOL", add a puffed ring, move one letter by dragging,
  switch to Lines — screenshot shows hatched letters, waterlines, ripples stopping short of the objects; no
  console errors.
- [ ] **Step 3: Verify export parity**: Save scene, Export SVGs; run `node pool/cli.mjs` on the saved JSON — the
  pen SVGs are byte-identical to the downloaded ones.
- [ ] **Step 4: Commit** — "Pool editor: the editor page (placing view, line preview, save/load, export)".

### Task 9: README

**Files:**
- Modify: `drawings/README.md` (a **Pool editor** paragraph in the existing style: what it draws, how to serve
  and open it, the CLI, that each pen's SVG goes through `gcode.py` and A3 through `rescale.py`).

- [ ] **Step 1: Write the paragraph.**
- [ ] **Step 2: Run** `node --test tests/` — all PASS.
- [ ] **Step 3: Commit** — "README: Pool editor".
