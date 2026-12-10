# Omniscope Plate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A two-pen plotter plate showing the omniscope pinhole camera's exact projection of a few boxes: plan, section and developed film, tied together by an exact thin construction, with the boxes and the film image in bold.

**Architecture:** Pure maths in `drawings/omniscope_geom.py` (numpy, no I/O), the sheet layout and SVG writing in `drawings/omniscope.py`, the scene in `drawings/omniscope/scene.json`. Layers go through the existing `gcode.py` and `preview.py`; `make.sh` and the README get an entry.

**Tech Stack:** Python 3.11 in `../pipeline/.venv`, numpy, shapely 2.2, vpype (text and G-code via `gcode.py`), pytest.

**Spec:** `docs/superpowers/specs/2026-12-10-omniscope-plate-design.md`

## Global Constraints

- Camera = omniscope-120: film radius r = 28 mm, image band from 9.5 mm to 67 mm below the pinhole, film arc 310° (the 50° gap is where the film ends).
- Projection: P at azimuth φ, horizontal distance ρ, height H above the pinhole → film azimuth φ + 180°, depth d = r·H/ρ. Recorded only if 9.5 ≤ d ≤ 67 and the film azimuth lies on the 310° arc.
- The scene is modelled at drawing scale (mm on paper); the camera is drawn at scale k (film radius r·k on paper, depths ·k). k is one constant in the scene file.
- Construction and direct formula agree within 0.1 mm.
- Hidden lines removed in the bold film image: a point is visible if the segment from it to O hits no box.
- Exact construction only (no approximated transfers).
- Two layers: `omniscope-1-thin.svg` (construction, dots, labels), `omniscope-2-bold.svg` (box outlines in the plan, film strip outline, developed image); signature `omniscope-3-sign`. Page coordinates as Disassociate: 210 × 297 viewBox, drawing within 200 × 245 mm centred on (108, 142), 25 × 35 cm sheet placed as for Breakout.
- Line style: open circles (r ≈ 0.8 mm) for construction points, filled dots (small spiral, r ≈ 0.5 mm) for landing points; single-stroke labels (vpype `text_line`, font `futural`).

## Review Focus

- A box edge that crosses the band limit or the film gap: the image must stop exactly at the limit, not jump across the strip (film azimuth wrap-around at the cut).
- A box edge partly hidden behind another box: only the visible part is drawn, split at the right place.
- A box top corner directly opposite the cut (film azimuth near 0 or 310°): cycloid of length ≈ 0 or ≈ full arc must still land correctly.
- An edge whose image is a cosine arc must be sampled finely enough that the polyline stays within 0.05 mm of the true curve.
- Points straight above or very near the axis (ρ → 0): must not divide by zero; they lie outside the band anyway.

---

### Task 1: Projection maths

**Files:**
- Create: `drawings/omniscope_geom.py`
- Test: `drawings/tests/test_omniscope.py`

**Interfaces:**
- Produces:
  - `Camera(r=28.0, d0=9.5, d1=67.0, arc=310.0, cut=0.0)` (dataclass; `cut` = world azimuth in degrees at which the film starts, film runs with increasing azimuth)
  - `project(cam, P) -> (s, d)`: P = (x, y, z) with z up and the pinhole at the origin; returns arc length s along the film from the cut (mm, at film scale, 0 ≤ s < 2πr) and depth d (mm). Uses film azimuth = atan2(y, x) + 180°.
  - `recorded(cam, s, d) -> bool`: d0 ≤ d ≤ d1 and s ≤ r·arc (radians).

- [ ] **Step 1: Write the failing tests**

```python
def test_depth_is_r_H_over_rho():
    cam = Camera(); s, d = project(cam, (-40.0, 0.0, 30.0))   # azimuth 180° -> film azimuth 0° = cut
    assert abs(d - 28 * 30 / 40) < 1e-9 and abs(s) < 1e-9

def test_vertical_edge_is_vertical_line():
    cam = Camera(cut=10.0); pts = [project(cam, (30.0, 50.0, z)) for z in (20, 40, 60)]
    assert max(p[0] for p in pts) - min(p[0] for p in pts) < 1e-9

def test_horizontal_edge_is_cosine():
    cam = Camera(cut=-100.0); H, D = 40.0, 50.0             # line y = D at height H, nearest at azimuth 90°
    for x in (-60, -20, 0, 35, 80):
        s, d = project(cam, (x, D, H)); phi = math.atan2(D, x)
        assert abs(d - cam.r * H / D * math.cos(phi - math.pi / 2)) < 1e-9

def test_band_and_gap_limits():
    cam = Camera(); assert not recorded(cam, 10, 9.4) and recorded(cam, 10, 9.5) and not recorded(cam, 10, 67.1)
    assert not recorded(cam, cam.r * math.radians(311), 30)
```

- [ ] **Step 2: Run to verify they fail**

Run: `../pipeline/.venv/Scripts/python -m pytest -q tests/test_omniscope.py` (from `drawings/`)
Expected: collection error, `omniscope_geom` missing.

- [ ] **Step 3: Implement `Camera`, `project`, `recorded` in `drawings/omniscope_geom.py`**

Azimuths in radians internally; s = r · ((film azimuth − cut) mod 2π). ρ = 0 returns d = inf (never recorded).

- [ ] **Step 4: Run to verify they pass**

Same command. Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add drawings/omniscope_geom.py drawings/tests/test_omniscope.py
git commit -m "Omniscope plate: pinhole projection onto the cylindrical film"
```

### Task 2: Boxes, visibility and the developed image

**Files:**
- Modify: `drawings/omniscope_geom.py`
- Test: `drawings/tests/test_omniscope.py`

**Interfaces:**
- Consumes: `Camera`, `project`, `recorded` (Task 1).
- Produces:
  - `Box(cx, cy, z0, w, l, h, turn)`: footprint centre, bottom height (relative to the pinhole, usually negative), width (x), length (y), height, turn about the vertical in degrees.
  - `corners(box) -> list[8 × (x, y, z)]` (bottom four then top four, same order) and `edges(box) -> list[12 × (P, Q)]`.
  - `visible(P, boxes) -> bool`: the segment P→O (excluding a 1e-6 neighbourhood of P) does not cross any box (slab test in each box's turned frame).
  - `film_image(cam, boxes, step=0.25) -> list[list[(s, d)]]`: every edge sampled every `step` mm in 3D (finer where needed so consecutive image points are < 0.5 mm apart), each sample kept if visible and recorded, runs of kept samples become polylines. A run is broken where s jumps by more than half the film (the cut); the end of each run is refined by bisection to the exact band, gap or visibility limit (< 0.01 mm).

- [ ] **Step 1: Write the failing tests**

```python
def test_box_has_8_corners_12_edges():
    b = Box(50, 0, -20, 10, 20, 60, 30); assert len(corners(b)) == 8 and len(edges(b)) == 12

def test_far_box_hidden_behind_near_box():
    near = Box(40, 0, -30, 10, 40, 100, 0); far = Box(80, 0, -30, 10, 10, 50, 0)
    assert not visible((80, 0, 20), [near, far]) and visible((80, 0, 20), [far])

def test_image_stops_at_band_edge():
    cam = Camera(cut=0.0); b = Box(50, 0, -40, 10, 10, 120, 0)    # mid-film; vertical edges cross both band limits
    runs = film_image(cam, [b])
    ds = [d for run in runs for _, d in run]
    assert min(ds) >= 9.5 - 0.01 and max(ds) <= 67 + 0.01 and abs(min(ds) - 9.5) < 0.01

def test_edge_across_the_cut_splits():
    cam = Camera(cut=0.0); b = Box(-50, 0, 0, 10, 60, 30, 0)      # spans the cut direction
    for run in film_image(cam, [b]):
        assert all(abs(a[0] - b2[0]) < 5 for a, b2 in zip(run, run[1:]))
```

- [ ] **Step 2: Run to verify they fail** — same command; Expected: ImportError on `Box`.

- [ ] **Step 3: Implement `Box`, `corners`, `edges`, `visible`, `film_image`.**

- [ ] **Step 4: Run to verify they pass** — Expected: 8 passed.

- [ ] **Step 5: Commit** — `git commit -m "Omniscope plate: boxes, visibility, developed film image"` (both files).

### Task 3: The exact construction

**Files:**
- Modify: `drawings/omniscope_geom.py`
- Test: `drawings/tests/test_omniscope.py`

**Interfaces:**
- Consumes: Tasks 1–2.
- Produces (all in film-scale mm; the layout applies k and placement):
  - `plan_landing(cam, P) -> (x, y)`: where the ray from P through O meets the film circle, in plan coordinates (pinhole at origin).
  - `cycloid(cam, s, n=200) -> list[(x, y)]`: the path of the film point at arc length s while the circle (centre (0, r), touching the line y = 0 at the cut point (0, 0)) rolls along the line to the side that keeps the image orientation of the simulator's flat view; starts at that point's place on the circle, ends at (±s, 0).
  - `section_point(P) -> (ρ, H)` and `section_landing(cam, P) -> (−r, −d)` (the ray through O meets the film wall on the opposite side at depth d).
  - `strip_xy(cam, s, d) -> (x, y)`: developed film coordinates, x = ±s (same sign as the cycloid end), y = −d.

- [ ] **Step 1: Write the failing tests**

```python
def test_cycloid_lands_at_arc_length():
    cam = Camera()
    for s in (0.0, 5.0, 60.0, cam.r * math.radians(309)):
        end = cycloid(cam, s)[-1]; x, _ = strip_xy(cam, s, 10)
        assert abs(end[0] - x) < 1e-6 and abs(end[1]) < 1e-6

def test_cycloid_starts_on_the_film_circle_at_the_landing_point():
    cam = Camera(cut=25.0); P = (-30.0, 45.0, 40.0); s, _ = project(cam, P)
    start = cycloid(cam, s)[0]; lx, ly = plan_landing(cam, P)
    # plan is placed so the cut point sits at (0, 0) and the centre at (0, r): compare after that placement
    assert math.dist(start, to_rolling_frame(cam, (lx, ly))) < 0.01

def test_construction_meets_direct_formula():
    cam = Camera(cut=-40.0); P = (35.0, -50.0, 45.0); s, d = project(cam, P)
    x = cycloid(cam, s)[-1][0]; y = section_landing(cam, P)[1]
    assert math.dist((x, y), strip_xy(cam, s, d)) < 0.1
```

`to_rolling_frame(cam, xy)` is also produced here: the rigid rotation + shift of the plan that puts the film circle's cut point at (0, 0) and its centre at (0, r).

- [ ] **Step 2: Run to verify they fail** — Expected: ImportError on `cycloid`.

- [ ] **Step 3: Implement** the five functions. Before choosing the rolling direction and the sign of strip x, read the simulator's film layout (`../../pinhole-simulator/src/main.js` lines 200–320 and 545–640: CylinderGeometry UVs, the film's placement with pitch 90°, `uprightFlatView`) and pick the direction that makes the strip read like the simulator's flat view; write the reason in a comment.

- [ ] **Step 4: Run to verify they pass** — Expected: 11 passed.

- [ ] **Step 5: Commit** — `git commit -m "Omniscope plate: exact construction (plan rays, section, cycloid transfer)"`.

### Task 4: The plate

**Files:**
- Create: `drawings/omniscope/scene.json`, `drawings/omniscope.py`, `drawings/omniscope/sign.py`
- Modify: `drawings/make.sh`, `drawings/README.md`
- Test: `drawings/tests/test_omniscope.py`

**Interfaces:**
- Consumes: everything from Tasks 1–3.
- Produces: `python omniscope.py omniscope/scene.json omniscope/omniscope` writes `omniscope/omniscope-1-thin.svg` and `omniscope/omniscope-2-bold.svg` (210 × 297 viewBox, `<polyline>`s, stroke colours `#555` thin and `#111` bold) and prints stroke counts and lengths. `layout(scene) -> dict(thin=[polylines], bold=[polylines])` is importable for tests.

`scene.json`: `{"k": 1.0, "camera": {"cut": <deg>}, "boxes": [{"cx":…, "cy":…, "z0":…, "w":…, "l":…, "h":…, "turn":…}, …]}` with 3–4 boxes chosen so that most of every box top is recorded and at most one box crosses the gap or a band edge.

What the layout draws:
- **bold**: the box footprints (top outlines) in the plan; the film strip outline (0 ≤ s ≤ r·arc, band from d0 to d1, at scale k); the developed image `film_image`.
- **thin**: film circle with the gap marked; for each constructed corner (box corners whose image is recorded and visible): plan ray from the corner's footprint point through O to `plan_landing`, open circle at the corner, filled dot at the landing; its cycloid; in the section (left of the strip, wall next to the strip start, O on the strip's top line): the corner at (ρ, H), the ray through O to the wall, filled dot; the horizontal depth line from the wall to the image point; the pinhole level and band-limit lines; labels O, corner numbers (same number in plan, section, strip).
- Thin lines that would run under a bold line for > 1 mm are trimmed (`strokes.trim`, as in Disassociate).

- [ ] **Step 1: Write the failing test**

```python
def test_plate_fits_and_construction_meets_image():
    scene = json.load(open(HERE / 'omniscope' / 'scene.json')); L = layout(scene)
    xs = [x for l in L['thin'] + L['bold'] for x, _ in l]; ys = [y for l in L['thin'] + L['bold'] for _, y in l]
    assert 8 <= min(xs) and max(xs) <= 208 and 19.5 <= min(ys) and max(ys) <= 264.5
    assert L['corners'] >= 8                                  # enough constructed corners to read as a plate
```

(`layout` also returns `corners`, the number of constructed corners.)

- [ ] **Step 2: Run to verify it fails** — Expected: ImportError / missing scene.

- [ ] **Step 3: Implement** `scene.json`, `omniscope.py` and `omniscope/sign.py` (title "Omniscope" bottom left, "claude" bottom right, 4.5 mm script for the fineliner, after `disassociate/sign.py`).

- [ ] **Step 4: Run** the test (Expected: pass), then the build lines and look at the preview:

```bash
$PY omniscope.py omniscope/scene.json omniscope/omniscope
$PY gcode.py omniscope/omniscope-1-thin.svg omniscope/omniscope-2-bold.svg
$PY omniscope/sign.py && $PY build/gcode_fine.py omniscope/omniscope-3-sign.svg && sed -i 's/F2400/F1200/' omniscope/omniscope-3-sign.gcode
$PY preview.py omniscope/preview.svg "omniscope/omniscope-1-thin.gcode=#555=.4" "omniscope/omniscope-2-bold.gcode=#111=1" "omniscope/omniscope-3-sign.gcode=#111=.4"
```

Expected: every gcode line reports `problems: []`; the preview reads as a plate (render it to PNG with Playwright over `python -m http.server`, screenshot saved under `mini-plotter/`, and look). Adjust the scene and layout until it does.

- [ ] **Step 5: Add the four lines to `make.sh`**, a README paragraph (what it shows, pens: thin fineliner first, bold felt tip second, fineliner signature; 25 × 35 cm placed like Breakout) and the preview in the README table; commit all of `drawings/omniscope*`, `make.sh`, `README.md`, the test.

### Task 5: Cross-check with the pinhole simulator

**Files:**
- Create: `drawings/omniscope/equirect.py`

**Interfaces:**
- Consumes: `Box`, `edges`, `visible` and the scene file.
- Produces: `python omniscope/equirect.py omniscope/scene.json build/omniscope-equi.png` writes a 4096 × 2048 equirectangular panorama (white, box edges black, 3 px), seen from the pinhole, in the simulator's mapping (read `main.js` for its sphere orientation and the heading convention), PNG written with numpy + zlib (no PIL in the venv).

- [ ] **Step 1:** Implement, write the panorama.
- [ ] **Step 2:** Serve `../../pinhole-simulator/src` with `python -m http.server`, open it in Playwright, load the omniscope-120 preset and the panorama, export or screenshot the flat view, and compare it with the bold film image of the plate at the same scale (overlay or side by side). Expected: the box edges coincide; orientation identical. If they differ, the convention in Task 3 is wrong: fix it there (with a test) and rebuild.
- [ ] **Step 3:** Commit `equirect.py` (not the PNG) with the result of the comparison in the message.
