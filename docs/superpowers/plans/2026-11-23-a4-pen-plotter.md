# A4 Pen Plotter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A flat CoreXY pen plotter that draws line art on a portrait A4 sheet,
built from Labists/Anet ET4 parts, printed parts and Marlin on the ET4-MB v1.1.

**Architecture:**
- **Mechanics:** the ET4 aluminium profiles form a 400 × 410 mm frame that also
  serves as the rails.
  - Two Y carriages and one pen carriage ride on V-wheels.
  - Two NEMA 17 motors at the back corners drive two crossed GT2 belt loops.
- **Electronics:** the ET4 board runs Marlin with `COREXY`, and an MG90S
  servo lifts a pen that presses down by gravity.
- **Software:** SVG drawings are turned into G-code by a small vpype-based
  script and streamed over USB.

**Tech Stack:** SolidCraft 0.47.0 (MCP), PrusaSlicer + Prusa Mini (PETG),
Marlin 2.1.2.x + PlatformIO, STM32CubeProgrammer + ST-Link, Python 3.11+,
vpype ≥ 1.14, pytest, Printrun (pronsole).

**Spec:** `docs/superpowers/specs/2026-11-23-a4-pen-plotter-design.md`

## Global Constraints

- **Sheet:** A4 portrait, 210 (X) × 297 (Y) mm. Required travel X ≥ 220 mm,
  Y ≥ 307 mm.
- **Profiles:**
  - Y rails: 2 × 20×40 × 400 mm, lying flat (40 mm wide, 20 mm tall).
  - Cross members: 20×40 × 330 mm (back) and 20×20 × 330 mm (front), butted
    between the rails.
  - Gantry beam: 20×20 × 358 mm. Fallback: 20×40 × 385 mm if the beam sags or
    twists.
- **Frame geometry:** rail centre spacing 370 mm. Origin of all CAD and
  firmware coordinates is the front-left corner of the sheet.
- **Wheels:** 3 V-wheels per carriage, with an eccentric spacer on the single
  wheel. That's 9 of the 10 on hand.
- **Belts and pulleys:** GT2 6 mm belt, two loops stacked ≥ 8 mm apart in
  height. GT2 20-tooth drive pulleys. **80.00 steps/mm** at 1/16
  microstepping.
- **Pen lift:**
  - Servo: MG90S on Marlin servo 0, pin **PC3** (`SERVO0_PIN` in
    `pins_ANET_ET4.h`, the probe connector).
  - Servo power: a separate 24 V → 5 V buck converter rated ≥ 1 A, with its
    ground shared with the board.
  - Pen: gravity provides the downward pressure. The servo only lifts.
- **Power:** 24 V, 3–5 A.
- **Firmware:** Marlin 2.1.2.x, `MOTHERBOARD BOARD_ANET_ET4`, PlatformIO env
  `Anet_ET4_OpenBLT`.
  - Options: `COREXY`, `EXTRUDERS 0`, `TEMP_SENSOR_0 0`, `TEMP_SENSOR_BED 0`,
    `NUM_SERVOS 1`.
  - Homing: no Z homing.
- **Printed parts:** PETG, 0.2 mm layers, 4 perimeters, 40 % infill.
  - Hole clearance: +0.3 mm on M3/M5 holes, +0.2 mm on 5 mm motor shafts.
  - Every part must fit the Prusa Mini bed (180 × 180 mm).

## Review Focus

1. **SVG in pixels or larger than A4** is scaled and centred into the 200 ×
   287 mm area inside a 5 mm margin. It must never produce coordinates outside
   0–210 × 0–297. Test: `test_oversize_svg_is_fitted` (Task 8).
2. **SVG Y axis points down and the plotter's points up**, so the drawing must
   not come out mirrored. Test: `test_y_axis_not_mirrored` (Task 8).
3. **Pen-down dwell too short** makes stroke starts go missing. Every pen-down
   is followed by `G4 P150` before the first `G1`. Test:
   `test_every_stroke_has_pen_down_dwell` (Task 8).
4. **The servo browns out the board** (anti-goal). The servo is powered only
   from the buck converter, and 20 rapid up/down cycles must not reset the
   board. Check: Task 7 Step 6.
5. **Belt tension or a racked frame skews drawings.** The diagonals of the
   200 × 287 mm calibration rectangle must match within 1 mm. Check: Task 9
   Step 3.

---

### Task 1: Measure the parts and set up the project

**Files:**
- Create: `docs/parts-measured.md`
- Create: `.gitignore` (`*.stl`, `*.3mf`, `firmware/Marlin/`, `.~*.lock`,
  `pipeline/.venv/`, `backup/`)

**Interfaces:**
- **Produces:** `docs/parts-measured.md`, which lists the following values
  (tasks 2–5 use these names as SolidCraft parameters):
  - `wheel_od`: wheel outer diameter, about 24
  - `wheel_w`: wheel width, about 11
  - `wheel_gap`: the distance a wheel's centre sits from the face its V
    sits against, about 9.85
  - `ecc_d`: eccentric spacer outer diameter, about 7.1
  - `slot_w`: profile slot opening, about 6
  - `idler_od`: idler outer diameter
  - `idler_bore`: idler bore
  - `pulley_count_drive` / `pulley_count_idler`: how many of each

- [ ] **Step 1:** Initialise git in the project root (`git init`) and add
  `.gitignore`.
- [ ] **Step 2:** Measure each value listed above with calipers.
  - For `wheel_gap`, mount a wheel on a profile offcut with a plain spacer.
    Measure from the wheel axle centre to the profile face it runs against.
  - Record everything in `docs/parts-measured.md`, together with each profile's
    exact length.
- [ ] **Step 3:** Roll each profile on a flat table and record any bow over
  0.3 mm. A bowed 358 mm 20×20 profile switches the beam to the 385 mm 20×40
  now.
- [ ] **Step 4:** Read the stepper driver chips on the ET4-MB v1.1 and record
  them (TMC2208 or A4988-class).
- [ ] **Step 5:** Commit: `git add -A && git commit -m "docs: measured ET4 parts"`

### Task 2: Frame layout in SolidCraft (travel check)

**Files:**
- Modify: `mini-plotter.sc` (the existing design, used as the layout and
  assembly reference)

**Interfaces:**
- **Consumes:** `docs/parts-measured.md` values.
- **Produces:** these parameters in `mini-plotter.sc`, which every part task
  reuses:
  - `rail_l=400`, `rail_pitch=370`
  - `beam_l=358`, `beam_w=20`
  - `ycar_l=60`, `ycar_w=70`, `pcar_w=50`
  - `end_clear=10`, `sheet_x=210`, `sheet_y=297`
  - and the measured values

- [ ] **Step 1:** Follow `skill_reference solidcraft-modeling`.
  - Run `inspect_design` on `mini-plotter.sc` first.
  - Then build boxes in one batch as stand-ins, centred on X = 0:
    - two rails `40 × rail_l × 20` at X = ±rail_pitch/2
    - the two cross members
    - the beam `beam_l × 20 × 20` resting on the carriage stand-ins
    - two Y carriage blocks `ycar_w × ycar_l × 8`
    - a pen carriage block `pcar_w × 40 × 8`
    - an A4 sheet `210 × 297 × 0.1` on a bed plane 0.1 mm thick
- [ ] **Step 2:** Verify with `measure` and record the results in
  `docs/parts-measured.md`.
  - **X travel** = 2·(rail_pitch/2 − ycar_w/2) − pcar_w. With the defaults
    that's 2·(185 − 35) − 50 = **250**, and it must be ≥ 220.
  - **Y travel** = rail_l − ycar_l − 2·end_clear = **320**, and it must be
    ≥ 307.
  - Expected frame bbox: 410 × 400 mm.
- [ ] **Step 3:** Run `check_parameters {"set":{"ycar_w":"80 mm"}}`. X travel
  must still be ≥ 220, which shows the design has margin.
- [ ] **Step 4:** Save, take an iso screenshot to `docs/img/layout.png`, and
  commit.

### Task 3: Y carriages (×2, mirrored)

**Files:**
- Create: `cad/y-carriage.sc`
- Export: `cad/stl/y-carriage-left.stl`, `cad/stl/y-carriage-right.stl`

**Interfaces:**
- **Consumes:** parameters from Task 2 and the measured values.
- **Produces:**
  - Parameter `belt_z1`: the height of the lower belt loop above the rail's
    top face, chosen so it clears the beam (start at 14 mm). Record it in
    `docs/parts-measured.md`.
  - Beam clamp seat: the beam end rests in a 20.4 × 20.4 mm channel and is
    held with 2 × M5 into the beam's end tapping or T-nuts.
  - The carriage top surface height `ycar_top`, recorded in
    `docs/parts-measured.md`.

- [ ] **Step 1:** Build an 8 mm plate, `ycar_w × ycar_l`.
  - Three wheel bosses, each with an M5 + 0.3 clearance hole:
    - two on the outer side at Y = ±(ycar_l/2 − 12)
    - one on the inner side at Y = 0, with an `ecc_d + 0.3` hole
  - The wheel centres across the profile are 40 + 2·`wheel_gap` apart.
  - Add the beam channel on top, offset inward so the beam end sits 6 mm
    inside the plate's inner edge.
  - Add a belt-anchor boss for idlers on each side of the channel at two
    heights, `belt_z1` and `belt_z1 + 8`.
- [ ] **Step 2:** Verify the build against your numbers.
  - `measure`: volume within 5 % of your hand calculation, and the bbox is
    `ycar_w × ycar_l × (8 + channel height)`.
  - `body_topology cylinders`: the wheel hole spacing equals
    `40 + 2*wheel_gap` within 0.05 mm.
- [ ] **Step 3:** Mirror for the right-hand carriage and export both STLs.
- [ ] **Step 4:** Print one carriage and fit it on a rail offcut.
  - **Pass:** with the eccentric set, it rolls freely with no rocking you can
    feel when you twist it.
  - **If it fails:** adjust `wheel_gap` and reprint. Then print the second
    carriage.
- [ ] **Step 5:** Commit the `.sc` and the measured-value update.

### Task 4: Corner brackets (motor ×2 at the back, idler ×2 at the front)

**Files:**
- Create: `cad/motor-corner.sc` (mirrored left/right)
- Create: `cad/idler-corner.sc` (mirrored left/right)
- Export: `cad/stl/motor-corner-{left,right}.stl`,
  `cad/stl/idler-corner-{left,right}.stl`

**Interfaces:**
- **Consumes:** `rail_pitch`, `belt_z1`, the idler dimensions, and the
  carriage height from Task 3.
- **Produces:** the belt paths.
  - Each loop's belt runs parallel to the rails within 0.5° at the heights
    `belt_z1` and `belt_z1 + 8`.
  - The pulley pitch diameter is 12.73 mm. Place the idlers tangent to the same
    line as the pulley.

- [ ] **Step 1:** Build the **motor corner**.
  - NEMA 17 face plate: 31 mm hole square, M3 + 0.3 holes, 22.5 mm central
    boss clearance.
  - The motor sits pointing down, with the pulley at the height of its loop.
  - Mount to the end of the rail and the back cross member with 2 × M5 into
    T-nuts.
  - Add one idler post for the crossing.
- [ ] **Step 2:** Build the **idler corner**.
  - Two idler posts at the two loop heights, with `idler_bore` + 0.2 holes.
  - Mount to the end of the rail and the front cross member.
- [ ] **Step 3:** Check the belt paths in `mini-plotter.sc`.
  - Insert the corner and carriage bodies.
  - Sketch each belt path as polylines.
  - **Pass:** the straight runs are parallel to the rails, and no run crosses a
    body (screenshot, top view).
- [ ] **Step 4:** Build `cad/endstop-mount.sc`.
  - A clip for the ET4 endstop switch with an M5 T-nut slot, used once for X
    (on the left Y carriage) and once for Y (on the front left idler corner).
  - Export it.
- [ ] **Step 5:** Export, print, and fit-check one corner with a motor on the
  frame. Commit.

### Task 5: Pen carriage with MG90S lift and gravity pen slide

**Files:**
- Create: `cad/pen-carriage.sc`
- Export: `cad/stl/pen-carriage.stl`, `cad/stl/pen-slide.stl`

**Interfaces:**
- **Consumes:**
  - `beam_w=20`
  - the wheel values
  - the belt heights, with belt clamp teeth matching GT2 (2 mm pitch)
- **Produces:**
  - The pen tip offset from the carriage centre, `pen_dx`, `pen_dy`, recorded
    in `docs/parts-measured.md`. The firmware (Task 7) uses it to set the home
    offset.
  - The servo horn angles for pen up and pen down, also recorded there, after
    Step 4.

- [ ] **Step 1:** Build the carriage plate.
  - 3 V-wheels on the 20 mm beam, spaced 20 + 2·`wheel_gap` apart.
  - Two belt clamps with GT2 teeth at the two loop heights.
  - An X endstop striker on the left edge.
- [ ] **Step 2:** Build the pen slide.
  - A vertical sleeve guide: two 8 mm rails or a printed dovetail, 15 mm of
    travel.
  - A pen clamp for 8–12 mm pens with an M3 thumb screw.
  - Body mass target with the pen at least 20 g, so gravity gives the pressure.
- [ ] **Step 3:** Add the MG90S pocket: 23.0 × 12.5 mm, with mounting ears at
  28.5 mm spacing.
  - The horn lifts the slide by a tab from underneath.
  - The pocket must also accept the SG90 (same footprint).
- [ ] **Step 4:** Print and assemble. Check the slide by hand.
  - **Pass:** it drops freely under its own weight from any position.
  - **Pass:** with the horn holding it up, the pen tip is ≥ 3 mm above the
    sheet.
  - Record the up and down angles found with the servo tester or `M280`
    (Task 7).
- [ ] **Step 5:** Commit.

### Task 6: Mechanical assembly

**Files:**
- Create: `docs/assembly.md` (the order of steps and the measured results)

**Interfaces:**
- **Consumes:** all printed parts and the profiles.
- **Produces:** a square frame with both carriages moving freely and belts
  tensioned.

- [ ] **Step 1:** Assemble the rails, cross members and corners on a flat bed
  board.
  - **Pass:** the frame diagonals (corner to corner) match within 1 mm.
- [ ] **Step 2:** Mount the Y carriages and beam, and the pen carriage on the
  beam.
  - **Pass:** with the belts off, the gantry slides front to back by hand with
    no binding.
  - **Pass:** the beam stays parallel to the front cross member within 0.5 mm,
    measured at both ends.
- [ ] **Step 3:** Thread both belt loops and tension them equally.
  - Pluck each belt in the middle of its longest run. Both should give the same
    tone.
  - **Pass:** pushing the pen carriage diagonally doesn't rotate the gantry.
- [ ] **Step 4:** Fit the endstops: X on the left Y carriage, Y on the front
  left idler corner. Record the results in `docs/assembly.md` and commit.

### Task 7: Firmware — OpenBLT, Marlin config, flash

**Files:**
- Create: `firmware/Configuration.h`, `firmware/Configuration_adv.h` (copied
  from Marlin 2.1.2.x `config/examples/Anet/ET4/`, then modified)
- Create: `firmware/build.md` (versions, commands, the backup's SHA-256)
- Create: `backup/et4-stock.bin` (git-ignored)

**Interfaces:**
- **Consumes:**
  - the driver type (Task 1)
  - `pen_dx`/`pen_dy` and the servo angles (Task 5)
  - `docs/assembly.md` (Task 6): the endstop positions
- **Produces:** a board that accepts G-code over USB.
  - `M280 P0 S<up>` / `S<down>` lift and drop the pen.
  - `G28 X Y` homes to the pen tip at sheet (0, 0) − 5 mm.

- [ ] **Step 1:** Back up the stock firmware.
  - Connect the ST-Link to SWD (GND, SWCLK, SWDIO).
  - Read the full flash with STM32CubeProgrammer:
    `STM32_Programmer_CLI -c port=SWD -r32 0x08000000 0x100000 backup/et4-stock.bin`
  - **Expected:** a 1,048,576-byte file. Record its SHA-256.
- [ ] **Step 2:** Flash the OpenBLT ET4 binary from davidtgbe/openblt at
  0x08000000.
  - **Expected:** "File download complete", and the board no longer boots the
    stock UI.
- [ ] **Step 3:** In Marlin 2.1.2.x, copy the ET4 example configs into
  `Marlin/` and apply these settings:
  - `COREXY`
  - `EXTRUDERS 0`, `TEMP_SENSOR_0 0`, `TEMP_SENSOR_BED 0`
  - Z homing disabled
  - `NUM_SERVOS 1`
  - `DEFAULT_AXIS_STEPS_PER_UNIT {80, 80, 400}`
  - `X_BED_SIZE 220`, `Y_BED_SIZE 307`
  - `X_MIN_POS`/`Y_MIN_POS -5` minus the `pen_dx`/`pen_dy` offsets
  - `*_DRIVER_TYPE` set to the Task 1 result
  - Keep only the settings the plotter needs. Mirror the edited files into
    `firmware/`.
- [ ] **Step 4:** Build with `pio run -e Anet_ET4_OpenBLT`.
  - **Expected:** SUCCESS and a `firmware.srec`. Copy it to the SD card and
    boot.
  - `M115` reports Marlin 2.1.2.x.
- [ ] **Step 5:** Wire the servo: signal from PC3, + and − from the 5 V buck
  converter, and the buck converter's ground tied to the board's ground.
  - Run `M280 P0 S<up>` and `M280 P0 S<down>`.
  - **Pass:** the pen lifts and drops.
- [ ] **Step 6 (Review Focus 4):** Send 20 cycles of
  `M280 P0 S<up>`/`G4 P100`/`M280 P0 S<down>`/`G4 P100`, then `M115`.
  - **Pass:** no reset and no reconnect.
- [ ] **Step 7:** Set motor current low to moderate, then home with
  `G28 X Y` and run `G1 X100 Y100 F3000`.
  - **Pass:** the pen moves diagonally up and to the right. If an axis is
    swapped or inverted, fix it with `INVERT_*_DIR` or by swapping motor
    connectors.
  - Commit `firmware/`.

### Task 8: SVG → G-code pipeline

**Files:**
- Create: `pipeline/plot.py`
- Create: `pipeline/vpype.toml`
- Create: `pipeline/requirements.txt` (`vpype>=1.14`, `pytest`, `printrun`)
- Test: `pipeline/tests/test_plot.py`, with fixtures in `pipeline/tests/fixtures/`:
  - `square_px.svg`: a 1000 × 1000 px square
  - `arrow_up.svg`: an arrow pointing to the top of the page
  - `two_strokes.svg`

**Interfaces:**
- **Produces:**
  - `make_gcode(svg: Path, out: Path, pen_up: int, pen_down: int, speed: int = 3000) -> Path`
  - `check_gcode(text: str, sheet=(210, 297)) -> list[str]`, which returns
    problems and is empty when the G-code is OK.
  - CLI: `python pipeline/plot.py in.svg out.gcode --up 90 --down 40`
- **Consumes:** the servo angles (Task 5).

- [ ] **Step 1: Write the failing tests.**

```python
def test_oversize_svg_is_fitted(tmp_path):
    g = make_gcode(FIX / "square_px.svg", tmp_path / "o.gcode", 90, 40).read_text()
    xs, ys = coords(g)
    assert min(xs) >= 5 and max(xs) <= 205 and min(ys) >= 5 and max(ys) <= 292
    assert check_gcode(g) == []

def test_y_axis_not_mirrored(tmp_path):
    g = make_gcode(FIX / "arrow_up.svg", tmp_path / "o.gcode", 90, 40).read_text()
    tip = max(coords(g)[1])            # arrow tip is the highest Y in machine coords
    assert tip > 250

def test_every_stroke_has_pen_down_dwell(tmp_path):
    lines = make_gcode(FIX / "two_strokes.svg", tmp_path / "o.gcode", 90, 40).read_text().splitlines()
    downs = [i for i, l in enumerate(lines) if l.startswith("M280 P0 S40")]
    assert len(downs) == 2
    assert all(lines[i + 1].startswith("G4 P150") for i in downs)
    assert lines[-2].startswith("M280 P0 S90")   # ends pen up

def test_check_gcode_flags_out_of_sheet():
    assert check_gcode("G1 X215 Y10\n") != []
```

`coords(g)` is a test helper that parses X/Y from `G0`/`G1` lines.

- [ ] **Step 2:** Run `pytest pipeline/tests -v`.
  - **Expected:** FAIL (`plot` module not found).
- [ ] **Step 3:** Implement `make_gcode` by running the vpype pipeline:
  `read <svg> scaleto 200mm 287mm layout -m 5mm 210x297mm linemerge linesort gwrite -p et4plotter <out>`
  - Put the `et4plotter` profile in `vpype.toml`:
    - `unit = "mm"` and `invert_y = true`
    - `document_start`: `G21 G90`, `G28 X Y`, pen up
    - `segment_first`: `G0` to the point, then pen down, then `G4 P150`
    - `segment`: `G1 ... F{speed}`
    - `segment_last`: pen up, then `G4 P150`
    - `document_end`: pen up, then `G0 X0 Y297`
  - Pass the servo angles in as template variables.
  - `check_gcode` checks the following and returns a problem for each one
    that fails:
    - every coordinate is within the sheet
    - each `M280 S<down>` is followed by `G4`
    - the file ends pen up
- [ ] **Step 4:** Run `pytest pipeline/tests -v`.
  - **Expected:** 4 passed.
- [ ] **Step 5:** Commit.

### Task 9: Calibration and first drawing

**Files:**
- Create: `pipeline/calibration.svg` (A4 portrait):
  - a 200 × 287 mm rectangle with both diagonals
  - 10 mm squares at the four corners
  - a 50 mm circle in the centre
  - a 100 mm ruler line along X and along Y
- Modify: `docs/assembly.md` (results)

**Interfaces:**
- **Consumes:** Task 7 (the board), Task 8 (`plot.py`).
- **Produces:** a calibrated machine, with its results recorded.

- [ ] **Step 1:** Run `python pipeline/plot.py pipeline/calibration.svg out/cal.gcode --up <up> --down <down>`.
  - **Expected:** `check_gcode` reports no problems.
  - Stream the file with `pronsole` (`connect COM? 115200`, `load`, `print`).
- [ ] **Step 2:** Check the scale.
  - Measure both ruler lines with calipers.
  - **Pass:** 100.0 ± 0.3 mm.
  - **If it fails:** correct the steps/mm with
    `M92 X<80·100/measured> Y<...>` and save with `M500`.
- [ ] **Step 3 (Review Focus 5):** Check squareness.
  - Measure the rectangle's diagonals.
  - **Pass:** they match within 1 mm.
  - **If it fails:** re-square the frame (Task 6 Step 1) and even out the belt
    tension.
- [ ] **Step 4:** Check line quality.
  - **Pass:** the 50 mm circle closes, the corner squares have sharp corners
    and no stroke starts late, and there are no drag lines between strokes.
  - **If it fails:** adjust the `G4` dwell or the servo up angle.
- [ ] **Step 5:** Draw one generative SVG of your own choosing on a fresh
  sheet. Record the results in `docs/assembly.md` and commit.
