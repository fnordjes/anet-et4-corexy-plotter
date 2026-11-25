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
| drive pulleys / idlers | ? / ? | to count | of the 4 pulleys on hand |
| driver chips | ? | to read | on the ET4-MB v1.1 |

## Profiles (owner, 2026-11-23)

2 × 20×40 × 400, 1 × 20×40 × 385, 1 × 20×40 × 330, 1 × 20×20 × ~358, 1 × 20×20 × 330.
Straightness: not yet checked.

## Frame layout (Task 2, `mini-plotter.sc`)

Frame centred on the origin; X across, Y front→back, Z up. Rails at X = ±185.

| Check | Value | Needed |
|---|---|---|
| X travel = rail_pitch − ycar_w − pcar_w | 250 mm | ≥ 220 |
| X travel with ycar_w = 80 | 240 mm | ≥ 220 |
| Y travel = rail_l − ycar_l − 2·end_clear | 320 mm | ≥ 307 |
| Frame footprint (incl. carriages) | 440 × 400 mm | — |

![layout](img/layout.png)

## Y carriage (Task 3, `cad/y-carriage.sc`)

Local frame: rail centre at x = 0, **rail top face at z = 0**, inner side (towards the sheet) is +x for the left carriage.

| Value | Setting |
|---|---|
| `ycar_w` | 2·(20 + wheel_gap) + 14 = 74.6 mm (layout assumed 70 → X travel 245 mm, still ≥ 220) |
| plate | 8 mm, `plate_z0` = ecc_h + wheel_w/2 − 10 = 2.25 mm above the rail top (wheel mid-plane on the groove) |
| wheels | 2 fixed on the inner side at y = ±18 (M5 button head, counterbored), 1 eccentric on the outer side at y = 0 (7.3 mm hole for the 7.0 collar) |
| wheel spacer | separate printed part copying the eccentric: Ø12 × 6.5 mm + Ø7 × 0.5 mm step that touches only the bearing inner race (7.0 mm total; 4 needed) |
| `belt_z1` | **15 mm** above rail top (lower loop); upper loop at 15 + `belt_dz` = **25 mm** |
| `belt_dz` | **10 mm** (not 8: a flanged GT2 idler is ~8.5 mm tall) |
| idler post | M5 (Ø5.4 hole) at (belt_yrun_x + idler_od/2, belt_xrun_y + idler_od/2) = (−10.9, −3.9), in a Ø23 × 0.75 mm recess. Stack from the plate: washer, lower idler, washer, upper idler, washer, nut (M5 × ~35 from below) |
| belt X-runs | in front of the beam at y = −12 (beam front face −10) |
| belt Y-runs | above the rail at x = −19 |
| beam seat | beam end at x = 6, back wall with 2 × M5 into the beam's rear slot (x = 10, 18; z = 20) |
| X endstop | 2 × M3 at (12, −22) and (21.5, −22) |

## Back corners and belt routing (Task 4, `cad/corners.sc`)

Global frame (same as `mini-plotter.sc`): rails at x = ±185, rail ends at y = ±200, table at z = 0, rail top z = 20.
Stacked, uncrossed CoreXY. No front idlers.

| Loop | Height (belt centre) | Left back corner | Right back corner | Back run |
|---|---|---|---|---|
| U (upper) | z = 45 | **motor U** pulley at (−197.6, 212.6), shaft down | idler U at (195, 210) | y = 219 |
| L (lower) | z = 35 | idler L at (−195, 242.4) | **motor L** pulley at (197.6, 245.0), shaft down | y = 251.4 |

- Side runs on x = ±204 (just outside the rails, over the rail's outer edge).
- Motor plates: left at z 56–61 (motor face on top at 61), right at z 46–51. Pulley: 20T GT2, hub above the teeth (`pul_off` = 11 mm from belt centre to plate underside — **check against your pulley**).
- Each corner bolts to the rail end (M5 into the profile's end hole at x = ±175) and to the back cross member (M5 + T-nut at x = ±157).
- Interference check (belts, idlers, pulleys, motors vs brackets): **no collisions**; the only overlaps are belts wrapping their own pulleys.
- Endstop mount: 40 × 14 × 4 plate, M5 T-nut hole + 3.4 mm slot for switch boards with 9.5–19 mm hole spacing.

![belt paths](img/belt-paths-top.png)

## Pen carriage (Task 5, `cad/pen-carriage.sc`)

Global frame; beam centre at (x, 0, 40), beam 2020 spans y −10…10, z 30…50.

| Value | Setting |
|---|---|
| wheels | 2 fixed on top of the beam at x = ±15, z = 59.85; 1 eccentric underneath at x = 0, z = 20.15 (centres 40 ± (10 + wheel_gap)); 1 mm washer between plate and wheel |
| belt anchors | vertical Ø6 posts at x = ±30, y = −17.5 between caps; belt wraps the post and is zip-tied to itself; both loops on the same post (z 35 / 45) |
| pen axis | **`pen_dx` = 0, `pen_dy` = −30 mm** (30 mm in front of the beam centreline) |
| pen slide | sleeve OD 17.5 / ID 12.4 in an Ø18 bore, 54 mm long; lift collar Ø30 at the top; M3 thumb screw (tap 2.5 mm) near the bottom; ~8.1 cm³ (~10 g PETG) + pen ≈ 20 g pressing down |
| servo | MG90S/SG90 pocket 12.5 × 23.1 mm, shaft pointing back (+y) at about (22.1, −33, 52); horn lies under the collar; ears screwed with M2 at 28.5 mm spacing |
| carriage width | 68 mm (with anchors) → pen X range ±114 mm (sheet needs ±105) |

**Sheet position:** because the pen sits 30 mm in front of the beam, the sheet is centred at **y = −25** in the frame (pen Y range −190…130, sheet −173.5…123.5).

**Printing:** pen carriage on its flat back face (the side against the beam), supports on for the Ø18 bore. Pen slide standing on its collar.

![pen carriage](img/pen-carriage.png)
