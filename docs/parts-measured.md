# Parts — measured values

Values marked **nominal** are placeholders until measured with calipers (Task 1).
They are SolidCraft parameters of the same name; change them with
`set_parameter` and the CAD follows.

| Parameter | Value | Status | What it is |
|---|---|---|---|
| `wheel_od` | 24.0 | nominal | V-wheel outer diameter |
| `wheel_w` | 11.0 | nominal | V-wheel width |
| `wheel_gap` | 9.85 | nominal | wheel axle centre to the profile face it runs on |
| `ecc_d` | 7.1 | nominal | eccentric spacer outer diameter |
| `slot_w` | 6.0 | nominal | profile slot opening |
| `idler_od` | 18.0 | nominal | idler outer diameter |
| `idler_bore` | 3.0 | nominal | idler bore |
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
| `ycar_w` | 2·(20 + wheel_gap) + 14 = 73.7 mm (layout assumed 70 → X travel 246 mm, still ≥ 220) |
| plate | 8 mm, 2 mm above the rail top |
| wheels | 2 fixed on the inner side at y = ±18 (M5 button head, counterbored), 1 eccentric on the outer side at y = 0 (7.4 mm hole) |
| wheel spacer | separate printed tube 12 × 6.5 mm (prints flat; 4 needed) — fits between plate and wheel |
| `belt_z1` | **15 mm** above rail top (lower loop); upper loop at 15 + `belt_dz` = **25 mm** |
| `belt_dz` | **10 mm** (not 8: a flanged GT2 idler is ~8.5 mm tall) |
| idler post | M3 through the plate at (−10, −3); both idlers stacked on it |
| belt X-runs | in front of the beam at y = −12 (beam front face −10) |
| belt Y-runs | above the rail at x = −19 |
| beam seat | beam end at x = 6, back wall with 2 × M5 into the beam's rear slot (x = 10, 18; z = 20) |
| X endstop | 2 × M3 at (12, −22) and (21.5, −22) |
