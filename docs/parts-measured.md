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
