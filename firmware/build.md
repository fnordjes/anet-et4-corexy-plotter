# Firmware: Marlin for the ET4-MB v1.1 plotter

- Marlin **2.1.2.5** (tag `2.1.2.5`), started from `config/examples/Anet/ET4` of
  MarlinFirmware/Configurations `release-2.1.2.5`.
- The stock example files are committed first (commit "stock Marlin 2.1.2.5 Anet ET4
  example configs"), so `git diff` on `firmware/Configuration*.h` shows exactly what the
  plotter changes.
- Build: `Anet_ET4_OpenBLT` → **SUCCESS**, flash 82,416 B (7.9 %), RAM 10,124 B (7.7 %),
  output `firmware.srec`. Rebuilt 2026-12-06 (Y_MIN_POS −31, servo 65/95): flash 125,080 B (11.9 %), RAM 13,344 B (10.2 %). `GcodeSuite::M280` and `servo_init` are linked.

## What the plotter config changes

| Area | Setting |
|---|---|
| Kinematics | `COREXY`, two axes only (`Z_DRIVER_TYPE` and `E0_DRIVER_TYPE` off, `EXTRUDERS 0`) |
| Heaters | `TEMP_SENSOR_0 0`, `TEMP_SENSOR_BED 0`, PID and thermal protection off |
| Motion | 80.40 / 80.28 steps/mm (GT2 20T, 1/16; calibrated 2026-12-07), max 200 mm/s, accel 2000 / print 800, homing 40 mm/s |
| Skew | `SKEW_CORRECTION` from the calibration frame: `XY_DIAG_AC` 351 (front-left → back-right), `XY_DIAG_BD` 348, `XY_SIDE_AD` 200 → factor 0.009146 (0.52°); diagonals then 349 / 349. `SKEW_CORRECTION_GCODE`: adjust with `M852 I<factor>`, save with `M500`. Marlin 2.1.2.5 doesn't compile skew without a Z axis: `apply_plotter_config.py` patches `planner.h` (pass it the `Marlin/Marlin` directory). Points whose corrected X would leave the travel limits are not corrected (only at the far left near the back) |
| Work area | origin = **front-left corner of the A4 sheet**; X −3…217, Y −31…303 (checked 2026-12-06: corners of a taped A4 sheet spot on; 2.5 mm right at X 217, 19 mm front at Y −16 → −31) |
| Homing | X to MIN (left; switch on the pen carriage, `X_MIN_POS` −3 estimated, re-measure), **Y to MAX (back)**: Y switch on the back-left motor corner, `Y_HOME_DIR 1`, `USE_YMAX_PLUG`, `Y_MAX_ENDSTOP_INVERTING true`. Home position = `Y_MAX_POS` (303 from CAD; set to the measured value) |
| Pen lift | `NUM_SERVOS 1`, `SERVO0_PIN PA2` (filament-sensor connector) |
| Motor pins | `pins_ANET_ET4.h`: X and Z stepper pins swapped, so motor A (Marlin X) runs on the Z driver from the main board's **Z1-M** socket. The head board carries only the X endstop and the servo |
| Off | probe, bed levelling, runout sensor, power-loss recovery, babystepping, pause, nozzle park |
| Touchscreen | `TFT_CLASSIC_UI` + `TOUCH_SCREEN` (the colour UI needs a Z axis and an extruder and doesn't compile). Main menu **Plotter**: Pen up (`M280 P0 S65`), Pen down (`S95`), Home X Y, Pen up + go to 0,0, Motors off. Angles measured 2026-12-06 (lower angle = pen up); to change them, edit `apply_plotter_config.py` and `Configuration_adv.h` and rebuild |

Plot over USB, or put the G-code on the SD card and start it with **Print from media**.
On first start the screen may ask for touch calibration (tap the four corners); `M995` repeats it.

## Rebuild

```bash
cd firmware
python -m venv .venv && .venv/Scripts/pip install platformio
git clone --depth 1 --branch 2.1.2.5 https://github.com/MarlinFirmware/Marlin.git Marlin
cp Configuration.h Configuration_adv.h Marlin/Marlin/
python apply_plotter_config.py Marlin/Marlin   # configs already edited: swaps the X/Z stepper pins, patches planner.h for skew
cd Marlin && ../.venv/Scripts/pio run -e Anet_ET4_OpenBLT
# -> Marlin/.pio/build/Anet_ET4_OpenBLT/firmware.srec
```

## Flashing (owner, with the ST-Link) — do in this order

1. **Back up the stock firmware first.**
   Connect the ST-Link to the board's SWD header: GND, SWCLK, SWDIO. Power the board from
   24 V. Then run (STM32CubeProgrammer CLI):
   ```
   STM32_Programmer_CLI -c port=SWD freq=1000 mode=HOTPLUG -u 0x08000000 0x100000 backup/et4-stock.bin
   ```
   Expected: a 1,048,576-byte file. Record its SHA-256 below. (`backup/` is git-ignored.)
   The board must be on (24 V); the ST-Link's 3.3 V stays unconnected. "No STM32 target found"
   = board off, or SWCLK/SWDIO swapped. (`-r32` reads at most 32 KB; use `-u`.)
2. **Flash OpenBLT** (the ET4 build from https://github.com/davidtgbe/openblt releases) at
   `0x08000000`:
   ```
   STM32_Programmer_CLI -c port=SWD freq=1000 mode=NORMAL reset=SWrst -e all
   STM32_Programmer_CLI -c port=SWD freq=1000 mode=NORMAL reset=SWrst -w openblt_et4.bin 0x08000000 -v
   ```
   Expected: "File download complete" and the board no longer boots the stock UI.
3. **Copy `firmware.srec` to the SD card root** and power the board up. OpenBLT flashes it.
4. Connect USB, 115200 baud: `M115` must report Marlin 2.1.2.5.

To go back to stock: write `backup/et4-stock.bin` to `0x08000000` with the ST-Link.

## Servo wiring and test

- Servo signal → **PA2** (filament-sensor connector, signal pin).
- Servo + and − → the **24 V → 5 V buck converter**, never the board's 5 V.
- Buck converter − tied to the board's GND (MAT GND); its IN+ from the head board's FAN + (permanent 24 V).

Test: `M280 P0 S65` (up), then `M280 P0 S95` (down). The horn must move both times. Then run 20 cycles
(Review Focus 4):

```
M280 P0 S65
G4 P100
M280 P0 S95
G4 P100
```

Then send `M115`. The board must not reset or drop the USB connection.

**If the servo twitches or doesn't move:** the connector's input filter (pull-up plus
capacitor) may be rounding off the pulse. Try the probe port instead: set
`SERVO0_PIN PC3`, rebuild, and move the signal wire. Marlin's own note says the probe
port may need its RC filter removed for servo use.

## Stock firmware backup

- 2026-12-05: STM32F407, RDP level 0. Read twice, identical.
- SHA-256: `25B56740D243FC363416BE2B0E797CB6591730DB0C724F45957A005A16AEB980`
- 2026-12-06: OpenBLT v1.0 (`openblt_et4.bin`, 45,776 B, SHA-256 `6b688162…d93ecc`) flashed and verified.
  Mass erase fails in hot-plug mode (stock firmware running): use `mode=NORMAL`.
- Copies: `backup/et4-stock.bin` and `%USERPROFILE%\Documents\ET4-stock-firmware-backup\`
