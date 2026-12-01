# Parts — measured values

Values marked **nominal** are placeholders until measured with calipers (Task 1).
They are SolidCraft parameters of the same name; change them with
`set_parameter` and the CAD follows.

| Parameter | Value | Status | What it is |
|---|---|---|---|
| `wheel_od` | 24.0 | measured | V-wheel outer diameter |
| `wheel_w` | 10.5 | measured | V-wheel width |
| `wheel_gap` | 10.3 | measured | wheel axle centre to the profile face it runs on (H 42.3 − 20 − 24/2) |
| `ecc_d` | 7.0 | measured | eccentric spacer collar diameter (round part, not the hex) |
| eccentric heights | 2 / 6.5 / 0.5 | measured | collar into the plate 2 mm, hex 6.5 mm, small shoulder towards the wheel 0.5 mm (9 mm overall), shoulder Ø7.0: wheel sits **7.0 mm** from the plate |
| `slot_w` | 6.0 | nominal | profile slot opening |
| `idler_od` | 16.2 | measured | idler running-surface diameter (smooth, flange Ø20, height 9) |
| `idler_bore` | 5.0 | measured | idler bore (ET4 mounted it on a plain M5 button-head screw) |
| drive pulleys / idlers | 2 / 2 | counted | buy 4 more idlers (6 needed) |
| drive pulley | 16 / 7.5 / 7.2 | measured | length / hub / teeth; flange Ø16; motor shaft 22.2 from the face, ring 1.3 |
| hole shrinkage | 0.2–0.3 mm | measured | owner's Prusa Mini, PLA: Ø7.0 printed 6.7–6.8. Fits that matter are drawn oversize by 0.25 mm |
| driver chips | A4988-class | read from the board | ET4-MB v1.1 (not the ET4P-MB, which has TMC2208); chips under heatsinks, no Vref trimmers visible: current fixed by the board, set for these same ET4 motors. Firmware `X/Y_DRIVER_TYPE A4988` matches |

## Profiles (owner, 2026-11-23)

2 × 20×40 × 400, 1 × 20×40 × 385, 1 × 20×40 × 330, 1 × 20×20 × ~358, 1 × 20×20 × 330.
Straightness (owner, 2026-11-26): 20×20 beam: printer paper does not fit under it (< 0.1 mm). All profiles checked pairwise against each other, each in 4 orientations. Light gap < 1 mm in places, closes under light hand pressure: a slight elastic bow, no kinks. Rails get pulled flat by the base board. On the beam, a vertical bow does no harm (the pen floats); a sideways bow shows up 1:1 as line waviness in Y, so mount any bow vertically.

## Frame layout (Task 2, `mini-plotter.sc`)

Frame centred on the origin; X across, Y front→back, Z up. Rails at X = ±185.

| Check | Value | Needed |
|---|---|---|
| X travel = rail_pitch − ycar_w − pcar_w | 250 mm | ≥ 220 |
| X travel with ycar_w = 80 | 240 mm | ≥ 220 |
| Y travel = rail_l − ycar_l − 2·end_clear | 320 mm | ≥ 307 |
| Frame footprint (incl. carriages) | 440 × 400 mm | — |

**Change 2026-11-27: no cross members.** Butted between the rails, they would sit where the Y carriages' inner wheels run (the wheel reaches 22 mm in from the rail's inner face) and limit Y travel to about 280 mm. The rails are screwed to an 18 mm Multiplex board instead, which also keeps them square. Footprint with the motor corners: x −229.6…229.6, y −200…269 → board ≥ 480 × 480 mm.

![layout](img/layout.png)

## Y carriage (Task 3, `cad/y-carriage.sc`)

Local frame: rail centre at x = 0, **rail top face at z = 0**, inner side (towards the sheet) is +x for the left carriage.

| Value | Setting |
|---|---|
| `ycar_w` | 2·(20 + wheel_gap) + 14 = 74.6 mm (layout assumed 70 → X travel 245 mm, still ≥ 220) |
| plate | 8 mm, `plate_z0` = ecc_h + wheel_w/2 − 10 = 2.25 mm above the rail top (wheel mid-plane on the groove) |
| wheels | 2 fixed on the inner side at y = ±18 (M5 button head, counterbored), 1 eccentric on the outer side at y = 0 (7.3 mm hole for the 7.0 collar) |
| wheel spacer | separate printed part copying the eccentric: Ø12 × 6.5 mm + Ø7 × 0.5 mm step that touches only the bearing inner race (7.0 mm total; 6 needed: 2 per Y carriage, 2 on the pen carriage) |
| `belt_z1` | **15 mm** above rail top (lower loop); upper loop at 15 + `belt_dz` = **25 mm** |
| `belt_dz` | **10 mm** |
| outer post | M5 (Ø4.5 blind, 7 deep from the plate top, 1 mm floor; Ø5.4 through before 2026-12-01) at (−10.9, −7), Ø23 × 0.75 recess: **toothed Ø12** idler (teeth side), turns the X-run into the side run to the back idler |
| inner post (new, 2026-11-29) | M5 (Ø4.5 blind, as the outer post) at (1.1, −21.1), Ø22 × 0.75 recess: **ET4 Ø16.2 smooth** idler (belt back side), turns the return run from the front idler into the X-run. Flange 1.1 mm clear of the beam's front face |
| stacks | all from the top, screw cutting its thread in the post hole (a head or nut under the plate hits the rail: only 2.25 mm clearance, found by the owner 2026-12-01). Lower idler: 1 mm washer in the recess, idler, washer, M5 × 16. Upper idler: printed `idler-spacer-11mm` (Ø10 + Ø7 step) in the recess, idler, washer, M5 × 25. The bought Ø12 idlers' bearings seize when clamped: set the screw so the idler just spins free. Left carriage: outer = lower loop, inner = upper loop; right carriage the other way round |
| belt X-runs | in front of the beam at y = **−13** (beam front face −10) |
| belt Y-runs | side run to the back idler at x = −16.9; side run motor → front idler at x = −19 (passes outside the posts, ≥ 2.8 mm clear of the nut) |
| beam seat | beam end at x = 6, back wall with 2 × M5 into the beam's rear slot (x = 10, 18; z = 20). Added 2026-12-01 (owner found the 2-bolt joint floppy): Ø6 hole through the end wall into the beam's centre end hole (y 0, z 20.25), Ø10.5 × 3 recess for the button head (it would otherwise rub the outer idler's flange); 1.2 mm relief grooves in the three inside corners so the printed corner radius doesn't push the beam off |
| X endstop | 2 × M3 at (12, −22) and (21.5, −22): **no longer used** (X switch moved to the pen carriage 2026-11-29). The inner plate edge (x = 37.3, z 2.25…10.25) is now the X switch's striker |

## Back corners and belt routing (Task 4, `cad/corners.sc`)

Global frame (same as `mini-plotter.sc`): rails at x = ±185, rail ends at y = ±200, table at z = 0, rail top z = 20.
Stacked, uncrossed CoreXY **with one front idler per loop**.

**Correction 2026-11-29:** the first routing (no front idlers, both side runs of a loop running from the Y carriages to the back) locked the gantry in Y: the loop would have to shorten by 2 mm per mm of Y travel. Found by the owner. Each loop now runs motor → front idler → back to the Y carriage on one side, and Y carriage → back idler → motor on the other, so the two side runs change length in opposite directions. `pipeline/belt_check.py` checks this: the loop length is constant over the whole travel (0.000 mm), and the motor feed is A = X + Y, B = X − Y.

| Loop | Height | Motor (back) | Front idler | Y carriage, motor side | Y carriage, other side | Back idler |
|---|---|---|---|---|---|---|
| U (upper) | z = 45 | back-left (−197.6, 212.6) | front-left (−198, −210), toothed Ø12 | left inner, ET4 Ø16.2 | right outer, toothed Ø12 | back-right (195.9, 210.9), smooth Ø12 |
| L (lower) | z = 35 | back-right (197.6, 245.0) | front-right (198, −210), toothed Ø12 | right inner, ET4 Ø16.2 | left outer, toothed Ø12 | back-left (−195.9, 243.3), smooth Ø12 |

Idlers: 8 in total (2 ET4 smooth Ø16.2 on the Y carriages' inner posts; 4 toothed and 2 smooth bought ones: running Ø12, flange 18, height 8.5, bore 5). Belt: about 1.6 + 1.7 m for the two loops plus about 15 cm per loop for wrapping the posts, so roughly 3.6 m.

- Full side runs motor → front idler on x = ±204 (the motor pulley tangent). Side runs Y carriage → back idler on x = ±201.9 (Ø12 back idler). Return runs front idler → Y carriage on x = ±192.
- Front corners: tower on the board in front of each rail end, M5 × 30 with counterbore into the rail end's outer core hole (x = ±195, z = 10), 2 × 4 × 20 wood screws (x = ±218 and ±177, y = −211). Idler on M5 × 25 from the top, cutting its own thread in a Ø4.5 hole: tower top at z 39.75 (left, upper loop) or 29.75 (right, lower loop), 1 mm washer, idler, washer, screw head. Interference check with belts and idlers: clear.
- Back corners unchanged. The bought back idlers are 0.5 mm lower than the ET4 ones: use a 1.25 mm washer stack under them (or accept the belt 0.25 mm low).
- Motor plates: left at z 57.25–62.25 (motor face on top), right at z 47.25–52.25. Pulley **hub up, towards the motor**, its top 0.5 mm below the plate (6.3 mm from the motor face): `pul_off` = 0.5 + 7.5 + 0.65 + 3.6 = 12.25 mm from plate underside to belt centre. The pulley's far end is then 21.5 mm from the motor face (shaft 22.2).
- Idlers on M5 × 25 from the top into a Ø4.5 × 20 blind hole in the Ø12 posts (self-tapping, like the front corners; changed 2026-11-29, the old Ø5.4 through hole needed a nut under the base, which sits on the board); a 1 mm washer between post and idler. The right motor plate starts 1 mm further back so it clears idler U's Ø20 flange.
- Each corner bolts to the rail end (M5 into the profile's inner end hole at x = ±175; the left corner also into the outer end hole at x = −195 since 2026-12-01, with the flange widened to x −204; on the right the idler post blocks that spot) and is screwed to the base board with 2 × 4 × 20 wood screws (Ø4.5 holes: R at (171, 217) and (216, 214), L at (−176, 248) and (−216, 248), all with straight screwdriver access past the motor plate and idler). The hole at x = ±157 was for the dropped back cross member and stays empty.
- Interference check (belts, idlers, pulleys, motors vs brackets): **no collisions**; the only overlaps are belts wrapping their own pulleys.
- Endstop mount: 40 × 14 × 4 plate, M5 T-nut hole + 3.4 mm slot for switch boards with 9.5–19 mm hole spacing.
- **Y endstop (2026-11-29): at the back-left motor corner** instead of the front-left rail (the front corner now sits there, and the cable to the main board gets short). The mount stands upright against the rail flange's front face (y = 196…200, x = −164…−150), bolted with M5 through the corner's empty second hole (x = −157, z = 10), so the slot spans z ≈ 22…40. The switch lever points forward at z 22…30 and is pressed by the Y carriage plate's back edge (z 22.25…30.25, x −222…−148). The carriage's back edge is at y 189.5 at Y = 303, so the switch sits about 6 mm behind the planned maximum. The M5 head at y 193…196, z 10 is about 4 mm behind the inner wheel at the trigger point. Firmware homes Y to MAX.

![belt paths](img/belt-paths-top.png)

## Pen carriage (Task 5, `cad/pen-carriage.sc`)

Global frame; beam centre at (x, 0, 40), beam 2020 spans y −10…10, z 30…50.

| Value | Setting |
|---|---|
| wheels | 2 fixed on top of the beam at x = ±15, z = 60.3; 1 eccentric underneath at x = 0, z = 19.7 (centres 40 ± (10 + wheel_gap)); 7 mm printed spacers (fixed) / the eccentric (bottom) between plate and wheel |
| plate | back face at `plate_y` = −(wheel_w/2 + ecc_h) = −12.25, 2.25 mm clear of the beam (the first version overlapped the beam by 3.5 mm) |
| belt anchors (toothed slots, 2026-11-29) | replace the zip-tied Ø6 posts. Each end: belt comes in on the line y = −13 (back towards the front), wraps a Ø6 nose (centre y −16) with its back, and the tail runs outward in a 1.6 mm slot (y −20.6…−19) against 5 ribs (0.9 wide, 0.7 deep, 2 mm pitch) in a 2.15 mm front wall. Lower loop: nose x ±31, slot ±31…±41, floor z 32. Upper loop: nose x ±41, slot ±41…±51, floor z 42. Both slots open at the top. Structure: cap z 27…32 at x ±22…±34 (kept inside ±34, so it clears the Y carriage plate), 1 mm floor at z 31 beyond (0.75 mm above the plate top), a 3 mm web at x ±22…±25 joining the front wall to the plate. Checked with belt bodies: no interference with plate, beam, head, servo or switch; ribs 0.27 mm clear of the belt land. `pipeline/belt_check.py` updated (noses at 31 / 41): loop length still constant |
| tool head | separate module screwed to the plate front with 4 × M3 at (±19, z 23 / 36) into Ø2.5 holes in the plate, so other tools (laser, rotary tool) can get their own head later. The wheel bolts' front heads sit in Ø11.5 holes in the head's back plate; adjust the eccentric before fitting the head |
| pen guide | 2 × Ø3 rods at x = ±10, y = −30.25, from the bottom shelf (blind seat, z 15) through the top shelf (z 60–66); the sled (32 × 12 × 24) runs on 4 × LM3UU (2 per rod, pressed into Ø7.25 pockets), travel z 20…60. Rod seats Ø3.2 (snug), top-shelf rod holes Ø3.3 (slip); the left one Ø4.0 since 2026-12-01 so that rod floats (installed rods were not parallel and pinched the sled) |
| pen holder | screwed to the top of the sled with 2 × M3 (x = 0, y = −27.5 / −33); Ø12.65 pen bore (prints about Ø12.4) at **`pen_dy` = −44.45** (44.45 mm in front of the beam centreline); M3 thumb screw from the front. Sled + holder ≈ 14 cm³ (~18 g) + bearings + pen press the pen down |
| servo | MG90S on the right of the sled, shaft pointing forward at about (28, −50, 45.35), body against the head's back plate, ears on two pads (M2, 28.5 mm spacing). The horn lifts the sled's tab (x 13…20, y −61…−24.25, z 46…50; lengthened from y −53 on 2026-12-01, the horn missed it by about 5 mm); the top shelf stops the sled after about 6 mm of lift |
| X endstop (2026-11-29) | measured switch 20 × 10 × 6.5, holes 9.5 apart about 5.2 mm from each end and 3 mm from the back edge; small board with a JST XH plug along the back edge, the plug past the lever's hinge end. Lies flat under the left anchor: body x −37.5…−27.5, y −30.8…−10.8, z 20.5…27; lever side at x −37.5 facing the left Y carriage; plug at the back (y −10.8…−2.8, under the beam, 2 mm below it). 2 × Ø1.8 pilot holes for M2 at (−30.5, −16) into the left belt cap and lower nose, and (−30.5, −25.6) into a 7 × 8 × 5 boss in front of the anchor (front face 0.6 mm in front of the belt wrapped round the post). The lever is pressed by the left Y carriage plate edge (z 22.25…30.25) at about x −40, so the switch triggers about 6 mm before the anchor would touch: `X_MIN_POS` ≈ −3. Interference check with head, servo, beam and sled: clear |
| anchor caps | trimmed to y −21…−11 (2026-11-29): they used to reach y −6.5 and sat flush on the beam's top and bottom faces (0 mm gap), so they would have rubbed. Now 1 mm in front of the beam |
| carriage width | 102 mm with the belt slots (x ±51, above the Y carriage plates). Below the plate top (z ≤ 30.25) it stays within x ±34: at `X_MAX_POS` 219 the right cap would have overlapped the right Y carriage plate by 0.3 mm, so `X_MAX_POS` is now 217 (1.7 mm clear) |

**Sheet position:** the pen sits 44.45 mm in front of the beam, so the sheet is centred at **y = −39.45** in the frame (pen Y range −204.45…115.55, sheet −187.95…109.05). Margins to the pen's reach are unchanged, so the firmware limits stay as they are.

**Printing:** carriage plate standing upright on its bottom edge, supports everywhere, 5 mm brim. Head standing on its bottom, supports everywhere. Sled and pen holder upside down, no supports.

![pen carriage](img/pen-carriage.png)
