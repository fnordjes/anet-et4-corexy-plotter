# Anet ET4 CoreXY pen plotter

An A4 pen plotter built from the parts of a Labists/Anet ET4 3D printer: its
aluminium profiles, V-wheels, stepper motors, drive pulleys and the ET4-MB v1.1
main board. A few bought parts and 3D-printed brackets complete it.

![frame layout](docs/img/layout.png)

## Overview

| | |
|---|---|
| Kinematics | CoreXY, two stacked belt loops (35 mm and 45 mm above the board), one front idler per loop, so the loop length stays constant over the whole travel |
| Frame | 2 × 400 mm 20×40 rails screwed to an 18 mm base board (no cross members), 358 mm 20×20 beam on two printed Y carriages |
| Drawing area | A4 portrait (210 × 297 mm); pen reach about X −3…217, Y −16…303 |
| Pen | on a sled with 2 × 3 mm rods and 4 × LM3UU bearings; it rests on the paper by its own weight, an MG90S servo lifts it |
| Electronics | ET4-MB v1.1 with Marlin 2.1.2.5 (CoreXY, 2 axes, servo on the filament-sensor pin), driven over USB or from the SD card via the touchscreen (Marlin Classic UI, with a Plotter menu for pen up/down) |
| Software | SVG → G-code with [vpype](https://github.com/abey79/vpype) and vpype-gcode |

## Repository

| Path | Contents |
|---|---|
| `docs/assembly.md` | **Start here.** Build checklist: buy, print, assemble, wire, flash, calibrate, each step with a pass criterion |
| `docs/parts-measured.md` | Measured part dimensions and the reasoning behind each design value (belt routing, clearances, endstops) |
| `docs/assembly-sketch.html` | Assembly sketch |
| `cad/` | CAD sources (SolidCraft `.sc`): `y-carriage`, `corners` (motor and front corners, endstop mount), `pen-carriage` (carriage, pen head, sled, pen holder) |
| `mini-plotter.sc` | Frame layout |
| `firmware/` | Plotter changes to Marlin's ET4 example config, `apply_plotter_config.py`, and `build.md` (build and flashing) |
| `pipeline/plot.py` | SVG → G-code: fits the drawing on the sheet, optimises the path order, adds the pen-lift commands |
| `pipeline/belt_check.py` | Checks that both belt loops keep a constant length over the whole travel |
| `pipeline/calibration.svg` | Calibration drawing: rulers, frame diagonals, circle, corner squares |

STL files (`cad/stl/`) and the built firmware (`out/`) are generated and not in the repository:
export the STLs from the `.sc` files, and build the firmware as described in `firmware/build.md`.

## Quick start

1. Work through `docs/assembly.md` from the top. It lists what to measure and buy, which
   parts to print (PLA or PETG, orientations given), and the assembly order.
2. Build and flash the firmware: `firmware/build.md`.
3. Plot:

   ```bash
   cd pipeline
   pip install -r requirements.txt
   python plot.py drawing.svg ../out/drawing.gcode --up 65 --down 95 --speed 3000
   ```

   Add `--paper a5` for A5 (A4 is the default). Either way the sheet lies in portrait with its
   front-left corner at the machine's 0,0.

   Send the G-code over USB at 115200 baud (e.g. with Pronterface/pronsole), or copy it to the
   SD card and start it from the touchscreen (Print from media). Find your
   servo's `--up` / `--down` angles with `M280 P0 S<angle>` first.

## Status

Built and assembled; firmware set-up and calibration are in progress. The X/Y limits in the
firmware come from the CAD and are to be re-measured on the machine (see `docs/assembly.md`,
section 3).

## License

[MIT](LICENSE), except the `firmware/` folder: it contains configuration files from
[Marlin](https://github.com/MarlinFirmware/Marlin) and is under the [GPL v3](firmware/LICENSE).
