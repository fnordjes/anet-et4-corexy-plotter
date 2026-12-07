# Build checklist: what's left for the owner

Each step lists its pass criterion. Write results in the **Result** column.

## 0. Measure and buy (plan Task 1)

| Step | Pass | Result |
|---|---|---|
| Caliper the wheel (OD, width), eccentric spacer OD, idler OD/bore, and the distance from a wheel's axle centre to the profile face it rolls on (`wheel_gap`). Put the values in `docs/parts-measured.md` | values recorded | |
| Roll each profile on a flat table | bow ≤ 0.3 mm (a bowed 358 mm 20×20 → use the 385 mm 20×40 as the beam) | OK: gaps close under light pressure; paper does not fit under the 20×20 beam | |
| Count drive pulleys vs idlers among the 4 pulleys | — | |
| Read the stepper-driver chips on the ET4-MB v1.1 (A4988-class or TMC2208) | — | |
| Measure your GT2 pulley: belt-centre to top of hub. CAD assumes 11 mm (`pul_off`) | — | |
| Buy: 5 m GT2 6 mm belt, 6 GT2 idlers for 6 mm belt, 5 mm bore: 4 toothed + 2 smooth, running Ø12, flange 18, 8.5 tall (on hand: 5 toothed, 10 smooth); the 2 ET4 Ø16 idlers go on the Y carriages' inner posts, 24 V 3–5 A PSU or a 19–20 V laptop supply (≥ 2 A, check polarity with a multimeter), buck converter to 5 V (≥ 1 A, input range covering your supply voltage), MG90S, M5 T-nuts and screws, M3 screws (4 × M3 × 10, 2 × M3 × 12, 1 × M3 × 10 thumb screw), 4 × LM3UU + 2 × 3 mm rods (on hand), zip ties, one flat base board, 18–19 mm thick (Multiplex, or a shelf board, owner uses a 50 × 80 cm Regalboden), at least 480 × 480 mm; the extra depth behind the motors holds the electronics (frame with motor corners 460 × 470; the drawing area alone is 260 × 350), 6 × M5 × 25 button/socket head + 6 large washers (5.3 × 15) + T-nuts for the rails, 4 feet ≥ 10 mm, 4 × 4 × 20 pan-head wood screws for the corners | — | |

If a measured value differs from the nominal one, tell Claude. The CAD parameters update and the STLs get re-exported.

## 1. Print (PETG or PLA, 0.2 mm layers, 4 perimeters, 40 % infill)

Either works indoors. PETG resists creep under belt tension and heat better; PLA is stiffer and easier to print. On the Prusa Mini, print PETG on the textured sheet (on smooth PEI use glue stick as a release layer).

| Part (`cad/stl/`) | Qty | Orientation |
|---|---|---|
| `y-carriage-left.stl` | 1 | plate down |
| `y-carriage-right.stl` | 1 | plate down |
| `wheel-spacer-7mm.stl` | 6 | wide end down, small 0.5 mm step on top |
| `idler-spacer-11mm.stl` | 2 | wide end down (under the upper idler on each Y carriage) |
| `front-corner-left.stl` | 1 | base down, no supports (counterbore of the rail bolt faces front) |
| `front-corner-right.stl` | 1 | base down, no supports |
| `motor-corner-left.stl` | 1 | base down (motor plate bridges, add supports under it) |
| `motor-corner-right.stl` | 1 | base down (supports under the motor plate) |
| `pen-carriage.stl` | 1 | standing upright on its bottom edge; supports everywhere (top post caps, X switch boss), 5 mm brim. Zip-tied belt posts again since 2026-12-05 (the toothed slots let the lower belt slip out) |
| `pen-head.stl` | 1 | standing on its bottom (shelf and back plate down, rod holes vertical); supports everywhere (top shelf, servo pads) |
| `pen-sled.stl` | 1 | upside down (flat top with the lift tab on the bed); no supports. Lift tab reaches 8 mm further forward since 2026-12-01 (the servo horn missed the old one by about 5 mm). Bearing pockets drawn Ø7.25 (owner's Mini prints holes 0.2–0.3 mm small: Ø7.0 came out 6.7–6.8): LM3UU go in with firm thumb pressure, never force them (the shell squeezes the balls) |
| `pen-holder.stl` | 1 | upside down (flange on the bed); no supports |
| `endstop-mount.stl` | 1 | flat (only for Y now; the X switch screws to the pen carriage) |

**Print one Y carriage first** and fit it on a rail offcut with the eccentric set. It must roll freely with no rocking you can feel when you twist it. If it doesn't, `wheel_gap` is off.

## 2. Assemble (plan Task 6)

| Step | Pass | Result |
|---|---|---|
| Rails (2 × 400 mm 20×40, lying flat) screwed to the base board from underneath: 3 × M5 × 25 (button or socket head) each with a large washer (5.3 × 15, DIN 9021) into T-nuts in the bottom slot, through Ø9 holes in the board for ±2 mm adjustment. Holes at x = ±185 ± 10 (one of the two bottom slots), y = −180, 0, 180 (frame centre = rail centre). Feet under the board (≥ 10 mm) clear the screw heads. **No cross members**: they would block the carriages' inner wheels. Use the two 330 mm profiles as loose spacers between the rails (front and back) while screwing down, then remove them | inner faces 330 mm apart at both ends; rail ends flush; diagonals across the rail ends equal within **1 mm**. If a screw bottoms in the slot before it tightens, add a second washer | |
| Drive pulleys on the motor shafts, **hub towards the motor**, pulley top 6.3 mm from the motor face (set screw on the shaft flat) | belt centre at 35 / 45 mm | |
| Motor corners onto the back rail ends: M5 into the rail's **inner** end hole (x = ±175, the one nearer the middle of the machine), then 2 × 4 × 20 wood screws through the base into the board. The hole at x = ±157 lies beside the rail (it was for the dropped cross member; on the left corner it now holds the Y endstop mount). Left corner printed after 2026-12-01: a third M5 hole at x = −195 goes into the rail's outer end hole as well (the right corner has none: its idler post sits behind that spot) | corner sits flat, no rocking when you pull the motor forward; the motor pulley lines up with the side runs (check again once belted) | |
| Y carriages (wheels + spacers), beam (358 mm 20×20) into the carriage seats: 2 × M5 into the beam's rear slot and 1 × M5 × 12 (button head, sunk in the end wall's Ø10.5 recess) into the beam's centre end hole (tap it M5 if it isn't). The third screw makes the joint stiff; 2 bolts alone left it floppy. Carriages printed before 2026-12-01: drill the end wall Ø6 at the beam's centre (10 mm above the plate top) and file the inside corners so the beam sits flat against plate and end wall | belts off: gantry slides front to back with no binding; beam parallel to the front cross member within **0.5 mm** at both ends | |
| Pen carriage on the beam (2 wheels on top, eccentric underneath, 7 mm printed spacers on the top wheels) | rolls freely, no play | |
| Idlers: Y carriages: outer post toothed Ø12, inner post ET4 Ø16 (left: outer on a 1 mm washer = lower loop, inner on the 11 mm spacer = upper loop; right the other way round). All from the top, nothing under the plate (only 2.25 mm above the rail): the posts are Ø4.5 blind holes (from 2026-12-01) that the M5 cuts its thread in. Lower idler: M5 × 16; upper idler (on the spacer): M5 × 25; longer ones hit the hole's floor. Carriages printed with the old Ø5.4 through hole: fill it with epoxy putty, drill Ø4.2 and tap M5 (same screw lengths; a longer screw would poke out underneath and hit the rail). **Bought Ø12 idlers** (their small bearings seize when a washer or nut presses on the outer ring): don't clamp them. Turn the screw in only until the idler spins freely with a hair of end play; in a tapped hole put medium threadlocker on the thread so it stays there. Back corners: smooth Ø12 on M5 × 25 from the top (it cuts its own thread in the post's Ø4.5 blind hole; no nut, the base sits on the board), 1.25 mm washer stack under the idler, 1 mm washer over it. Already printed with the old through hole (Ø5.4)? Push an M5 × 55–60 (right) / M5 × 45–50 (left) up from below before screwing the corner down, drill a Ø10 recess in the board as deep as the head, and put the nut on top over a washer. Front corners: toothed Ø12 on M5 × 25 from the top, 1 mm washer under and over. Front corners: M5 × 30 into the rail end's outer core hole, 2 × 4 × 20 wood screws | every idler turns freely by hand | |
| Belts (see `docs/parts-measured.md`, belt routing table). **Upper loop, 45 mm:** left post → left inner idler → front-left idler → back-left motor → back-right idler → right outer idler → right post. **Lower loop, 35 mm:** right post → right inner → front-right → back-right motor → back-left idler → left outer → left post. Teeth face the motor pulleys, the toothed idlers and the outer posts; the belt's back runs on the inner ET4 idlers. Ends wrap the Ø6 posts at both ends of the pen carriage (both loops on the same post: lower loop 35 mm, upper 45 mm): the belt comes in along the back, goes round the post with its back against it, and the tail runs back outward along the front of the post. Pull the tail until the belt is tight, then put a zip tie round both runs (incoming belt and tail) right next to the post, outboard of it, and pull it hard; add a second tie 8–10 mm further out. Zip-tie heads to the front, not towards the beam. Cut the tails about 5 mm past the second tie; keep everything within 15 mm of the post (more would reach the Y carriage at the end of travel). Fit the lower loop first. To retension, cut the ties and tie again. The aluminium clamps and the torsion springs are not used (springs make the belt elastic, so the pen lags at corners) | motors unpowered: pushing the gantry front to back and the pen carriage left to right moves them smoothly (the motors turn along); both belts give the same tone when plucked; pushing the pen carriage diagonally doesn't rotate the gantry | |
| Endstops. **Y:** `endstop-mount` standing upright against the front face of the back-left motor corner's rail flange, M5 × 16 (button head in front) through the corner's empty second M5 hole (x = −157, z = 10) with a nut behind. Switch in the slot at the top, lever pointing forward at the height of the Y carriage plate (22–30 mm above the board), so the carriage's back edge presses it. **X:** on the pen carriage, under the left belt anchor: switch lying flat, lever pointing left (towards the left Y carriage), plug at the back under the beam. 2 × M2 × 10–12 from below through the switch into the carriage (they cut their own thread). The left Y carriage plate presses the lever; its old M3 endstop holes stay empty | Y: pushing the gantry back by hand clicks the switch before anything else touches; the button head on the mount clears the inner wheel. X: pushing the pen carriage left clicks the switch before the carriage touches the Y carriage | |
| Pen head: test each LM3UU alone on a rod first (replace any that grinds), then press 2 into each sled pocket so they touch each other in the middle (the pocket is 24 mm, the bearings 2 × 10). Servo into the head from the front, shaft forward, ears on the pads, 2 × M2. Slide the sled between the shelves, push each 3 mm rod down through the top shelf and the bearings into the bottom shelf's seat (optional: cut the rods to 51 mm). The left rod's top hole is Ø4 (from 2026-12-01) so that rod can line up with the sled: two rods held tight at both ends are never quite parallel and pinch the sled. Older heads: drill that one hole to 3.5–4 mm. Pen holder onto the sled: 2 × M3 × 12 from the top. **Adjust the pen carriage's eccentric first**, then screw the head to the carriage: 4 × M3 × 10 from the front (they cut their own thread in the carriage) | sled with holder drops freely under its own weight from any height | |
| Pen into the holder's Ø12.4 bore, tip about 26 mm below the holder with the sled resting on it; snug the M3 thumb screw by hand | pen doesn't turn or slip | |

### Wiring

Both motors run from the **main board**. The X endstop and the servo signal go through the ET4's 20-pin ribbon to its head board **ET5_END(IFB)_V1.0**. Screw the head board down near the left back corner (it no longer moves). Only one cable runs to a moving part: servo (3 wires) and X endstop (2 wires) together to the pen carriage. Run it along the left Y carriage to the gantry, then in a loop to the pen carriage, with enough slack for full X and Y travel.

| Signal | Board, socket | Notes |
|---|---|---|
| Motor at the back-left corner (CoreXY "X" / A) | main board **Z1-M** | the firmware drives X from the ET4's Z driver (pins swapped by `apply_plotter_config.py`). Extend the cable if it doesn't reach |
| X endstop (pen carriage) | head board **S-X X-M**, the 2 endstop pins (the 4 motor pins stay empty) | firmware `X_STOP_PIN` PC13; bundled with the servo cable |
| Motor at the back-right corner (CoreXY "Y" / B) | main board **Y-M S-Y** (6-pin) | 4 pins motor, 2 pins Y endstop, like S-X X-M. Extend the cable if it doesn't reach |
| Y endstop (back-left motor corner) | main board **Y-M S-Y**, endstop pair | firmware homes Y to MAX (`Y_HOME_DIR 1`, `USE_YMAX_PLUG`, same pin PE12); short run along the back edge |
| Servo signal | head board **MAT** (2-pin: signal + GND) | firmware `SERVO0_PIN` PA2 (filament-sensor input). Fallback: **LV** (3-pin, probe input PC3), needs a firmware change |
| Connectors | board sockets: JST **XH** (2.5 mm pitch), motor plugs: JST **PH** 6-pin (2.0 mm), confirmed by the owner; ribbon: 20-pin IDC, 2.54 mm, 2 × 10 | make cables with XH housings + crimp contacts, or splice and solder |
| Servo + / − | 24 → 5 V buck converter | never the board's 5 V; buck − to board GND (MAT's GND pin). Buck IN+ from the head board's **FAN +** pin (permanent 24 V: continuity to PSU + measured by the owner 2026-12-06; the fan is switched on its − side, so never use FAN − as ground). Set the buck to 5.0 V before connecting the servo |
| Not used | head board X-M motor pins, E-M, TMP, FAN − (FAN + feeds the buck), S-Z, BL, END; main board Z2-M | |

Which corner motor ends up as A or B is checked in stage 3 (swap the plugs if X moves along Y).

## 3. Firmware and servo (plan Task 7)

Follow `firmware/build.md`: back up → OpenBLT → `out/firmware.srec` on the SD card → `M115`. Then:

| Step | Pass | Result |
|---|---|---|
| Servo on PA2, powered from the buck converter | `M280 P0 S<up>` / `S<down>` lift and drop the pen | 2026-12-06: OK; lower angle = pen up |
| Find the angles: pen tip ≥ 3 mm above the paper when up; the horn clears the collar when down | up = ___ down = ___ | up = **65** (≈ 5 mm lift, gap to the top shelf), down = **95** (horn first touches the tab at 85) |
| 20 fast up/down cycles, then `M115` | no reset, no USB disconnect | 2026-12-06: OK (also a 10 s free sweep 10–170°) |
| Driver current is fixed on this board (no Vref trimmers), already right for the ET4 motors. Check after 10 min of moving | motors hold, warm but touchable | |
| `M119`, then press each endstop by hand and run `M119` again | each switch reads `open` when released and `TRIGGERED` when pressed (else flip `X_MIN_ENDSTOP_INVERTING` / `Y_MAX_ENDSTOP_INVERTING`) | |
| **Before any homing:** gantry in the middle, `G91`, `G1 X10 F600`, then `G1 Y10 F600`, then `G90`. Each single-axis move turns **both** CoreXY motors, so it tests both | X moves right, Y moves back (away from you). Symptoms (CoreXY): X moves along Y (or Y along X) → **one motor reversed**: flip `INVERT_Y_DIR` (motor B), retest. Both X and Y reversed → flip both `INVERT_X_DIR` and `INVERT_Y_DIR`. X right but Y reversed → swap the two motor plugs. X reversed but Y right → swap the plugs and flip both. Diagonal movement → one motor isn't turning (wiring, plug). 2026-12-06: X moved +Y with the stock directions → `INVERT_Y_DIR true` | |
| Only then `G28 X Y` (keep a hand on the power switch) | X homes left, Y homes to the **back**; both stop on the switches. Then set `Y_MAX_POS` to the pen's real Y at the switch (move to the sheet's back edge, read `M114`) | 2026-12-06: `G28 X`, `G28 Y` OK, both switches trigger and release |
| Move the pen to the sheet corners and adjust `X/Y_MIN_POS` / `X/Y_MAX_POS` if needed | pen reaches (0, 0) and (210, 297) | 2026-12-06: tape the sheet to the pen at (210, 0) and (0, 0); (0, 297) and (210, 297) then spot on. Clearance at X 217: 2.5 mm right; at Y −16: 19 mm front → `Y_MIN_POS −31` for the next build |

## 4. Calibrate (plan Task 9)

```
python pipeline/plot.py pipeline/calibration.svg out/cal.gcode --up 65 --down 95
pronsole  →  connect COMx 115200  →  load out/cal.gcode  →  print
```

| Check | Pass | Result |
|---|---|---|
| Both 100 mm rulers | 100.0 ± 0.3 mm (else `M92 X<80·100/measured> Y<…>`, `M500`) | 2026-12-07: first plot X 99.5, frame 199 × 286 → `M92 X80.40 Y80.28` (from the frame sides, the longer base), now the firmware default; rulers and sides then right |
| Diagonals of the 200 × 287 frame | equal within 1 mm (else re-square the frame, even out belt tension, or use the firmware skew correction: `XY_DIAG_AC` = front-left → back-right, `XY_DIAG_BD` = back-left → front-right, fine-tune with `M852 I<factor>`, `M500`) | 2026-12-07: 351 / 348 (0.52°) → `SKEW_CORRECTION` (factor 0.009146); then 349 / 349 |
| 50 mm circle | closes | 2026-12-07: OK |
| Corner squares | sharp corners, no late starts, no drag lines between strokes (else raise the `G4` dwell or the up angle) | 2026-12-07: OK |
| First generative drawing of your choice | 🎉 | |
