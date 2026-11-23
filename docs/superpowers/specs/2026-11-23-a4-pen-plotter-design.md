# A4 Pen Plotter — Design

Date: 2026-11-23
Status: draft, awaiting approval

## Intent

Build a flat-bed pen plotter that draws on an A4 sheet, mostly line art and
generative drawings, using parts salvaged from a Labists/Anet ET4 3D printer.
The project started as a mini plotter for a 5.5 cm paper roll built from CD/DVD
drive steppers. The owner dropped the roll so they can draw larger pictures.
The ET4 parts (aluminium profiles, V-wheels, NEMA 17 motors, 32-bit board)
make a precise A4 machine possible at little cost.

For line art, what matters most is clean, straight lines that land
repeatably and a consistent pen-down/pen-up. Speed matters less.

## Goals

- Draw anywhere on an A4 sheet (210 × 297 mm) laid flat and held still.
- Straight, repeatable lines with no visible wobble or backlash at normal
  plotting speed.
- Reliable pen lift: no dragging between strokes and even pen pressure across
  the whole sheet.
- Driven by G-code from standard tools, so drawings can come from SVG files and
  from code (generative work).
- Built mainly from the ET4 parts plus printed parts, with only a short list of
  cheap parts to buy.

## Non-goals

- A3 or larger. The frame is sized for A4 only (owner's decision).
- Paper rolls or automatic paper feed.
- Multiple pens or tool changing.
- Laser, cutting, or any non-pen tool.
- Reusing the CD/DVD linear steppers or the inkjet can-stack steppers. They
  stay as spares.

## Anti-goals (would count as failure even if it "works")

- Lines that visibly wobble, stair-step, or fail to close (shapes that should
  close don't meet).
- A pen that drags lines between strokes or skips at the start of a stroke.
- A frame that flexes or racks so drawings skew across the sheet.
- A pen-lift servo that resets or browns out the controller.

## Parts on hand (measured by the owner)

- **Aluminium profiles (ET4 frame, V-slot style for the wheels):**
  - 2 × 20×40, 400 mm
  - 1 × 20×40, 385 mm
  - 1 × 20×40, 330 mm
  - 1 × 20×20, ~358 mm
  - 1 × 20×20, 330 mm
- **10 V-wheels** (on eccentric/plain spacers, from the ET4 carriages). The
  green ET4 X carriage plate (3 wheels) and the black motor bracket (2 wheels)
  are on hand. They're useful as reference but too large/awkward to reuse as-is.
- **4 pulleys** (GT2 drive pulleys and/or idlers; exact split to be checked at
  the bench), including the ET4 idler on its green bracket.
- **2 × GT2 belts, 6 mm wide, ~70 cm each.**
- **4 × NEMA 17 steppers** (1.8°, 200 steps/rev). One has a GT2 20-tooth pulley
  fitted; one has an extruder drive gear, which isn't used.
- **Controller: ET4-MB v1.1** (STM32F407VGT6, onboard stepper drivers).
- **ST-Link programmer** (available).
- **SG90 micro servo** (for testing only; an MG90S is being ordered).
- **ET4 endstop switches.**
- **3D printer: Prusa Mini** (working). All custom parts are printed.
- **CAD: SolidCraft 0.47.0** (installed; design file `mini-plotter.sc` exists).
- **Missing: power supply.** The ET4 runs at 24 V.

## Approaches considered

1. **Flat CoreXY frame (chosen).** The paper lies flat in a rectangular frame.
   Both motors are fixed in the corners, and two crossed belt loops move a light
   pen carriage. It's the most rigid and precise option and Marlin supports it
   directly (`COREXY`). With the ET4 profiles and V-wheels, the profiles act as
   both the frame and the rails.
2. **Overhanging arm.** The mechanism sits beside the sheet and an arm reaches
   over it. It's compact and works on any sheet, but the arm must be very stiff
   or lines wobble at full reach.
3. **Hanging wall plotter (polargraph).** Two motors at the top corners of a
   board hold a pen holder on belts or cords. It has the fewest parts but is
   less precise and slower, which works against crisp line art.

Earlier options dropped with the roll: stacked DVD sleds (about 40 mm travel
limit) and CoreXY on inkjet can-stack motors (coarse steps, no matching
pulleys).

The owner chose **1, flat CoreXY**.

## Decided by the owner

- A4 drawing area only.
- Flat CoreXY.
- Built from the ET4 parts, with the ET4 board flashed with custom firmware.
- Paper is placed and fixed by hand, with no feed.
- Custom parts are designed in SolidCraft and printed on the Prusa Mini.

## Design (proposed calls, marked as such)

### Mechanics

- **Orientation (my call): portrait.** The sheet's long side (297 mm) runs along
  Y, on the two 400 mm rails. The short side (210 mm) runs along X, on the
  gantry beam. Landscape doesn't fit: the 385 mm beam would only give about
  290–300 mm of X travel once the carriage and end mounts are subtracted.
- **Target travel:** X ≥ 220 mm, Y ≥ 307 mm, which leaves about 5 mm of slack
  at each edge of the sheet.
- **Frame (my call):**
  - **Y rails:** the two 400 mm 20×40 profiles, running front to back.
    - Y travel ≈ 400 − Y carriage length (~60 mm) − end clearance (~20 mm)
      ≈ 320 mm, which covers 307 mm.
    - Motors and idlers mount on printed brackets at the rail ends, outside
      the travel.
  - **Cross members:** the 330 mm 20×40 and 330 mm 20×20 profiles join the
    rail ends front and back, giving a rectangle with equal-length ends that
    is easy to square.
  - **Gantry beam (X axis):** the 358 mm 20×20 (lighter) or the 385 mm 20×40
    (stiffer). It sits on the two Y carriages.
    - X travel ≈ beam span between carriages (~330 mm) − pen carriage width
      (~50 mm) − mount clearance ≈ 260 mm, which covers 220 mm.
    - Pick the profile in CAD. Prefer the 20×40 if the 20×20 visibly sags or
      twists under the pen carriage.
  - **Spare:** the 330 mm 20×40 can instead become a base or bed support if the
    cross members end up printed.
- **Carriages (printed):**
  - Two Y carriages, each with 3 V-wheels (two on one side of the profile, one
    on an eccentric spacer on the other side for preload).
  - One pen carriage on the gantry beam with 3 V-wheels.
  - That's 9 of the 10 wheels, leaving one spare.
- **Belts (my call):** GT2 6 mm, two independent loops in the standard CoreXY
  crossing arrangement.
  - Each loop is about 2 × (frame length + frame width) ≈ 2 × (0.42 + 0.37) m
    ≈ 1.6 m, so both together need about 3.2 m.
  - The two 70 cm belts are too short. **Buy 5 m of GT2 6 mm belt.**
- **Pulleys and idlers:**
  - 2 × GT2 20-tooth drive pulleys, one per motor. One is already fitted.
  - Standard CoreXY needs about 6–8 idlers (a mix of toothed and smooth, 3 or
    5 mm bore).
  - Use what's usable among the 4 pulleys and **buy a pack of GT2 idlers**
    (toothed and smooth, 6 mm belt) for the rest.
- **Bed:** a flat, stiff board (MDF/glass/acrylic) under the gantry, with the
  sheet held by tape, clips, or magnets.
  - It must be parallel to the X/Y plane within about 1 mm so pen pressure
    stays even.
  - Mount it on the frame, or set the frame on the board.

### Pen lift

- **Servo (owner's decision): MG90S** metal-gear micro servo on the pen
  carriage, controlled with Marlin's `M280`.
  - The SG90 shares the same mount and is used for testing until the MG90S
    arrives.
  - The MG996R was rejected: too heavy for the moving carriage (~55 g), high
    stall current, and prone to jitter.
- **Pen holder (my call):** the pen sits in a holder that slides freely on its
  own, with gravity providing the downward pressure (optionally a light extra
  weight).
  - The servo only lifts the pen and never pushes it down, which keeps
    pressure the same across the sheet and tolerates a slightly uneven bed.
  - The holder clamps common pens and markers, about 8–12 mm in diameter.
- **Servo power (my call):** feed the servo from a separate 5 V supply, such as a
  small 24 V → 5 V buck converter, with grounds shared with the board.
  - This keeps a servo stall from resetting the board (anti-goal).

### Electronics and firmware

- **Board:** ET4-MB v1.1 (STM32F407VGT6).
- **Power (to buy):** a 24 V supply.
  - Without heaters the plotter draws well under 3 A, so a 24 V / 3–5 A
    supply is plenty.
- **Bootloader:** use the ST-Link once over SWD (GND, SWCLK, SWDIO) to install
  the OpenBLT bootloader.
  - After that, Marlin updates go on the SD card (`Anet_ET4_OpenBLT` build
    environment).
  - The stock bootloader won't accept custom firmware.
  - Back up the stock firmware with the ST-Link first if possible.
- **Firmware (my call):** Marlin 2.1.x, `MOTHERBOARD BOARD_ANET_ET4`, starting
  from Marlin's `Anet/ET4` example configuration.
  - `COREXY` enabled.
  - Hotend and bed disabled: `EXTRUDERS 0`, `TEMP_SENSOR_0 0`,
    `TEMP_SENSOR_BED 0`.
  - `NUM_SERVOS 1`, with the servo on a free pin. Check `pins_ANET_ET4.h` for
    a servo/probe pin or a free header pin.
  - The touchscreen is optional. Plotting runs over USB.
- **Motion:** GT2 with a 20-tooth pulley gives **80 steps/mm at 1/16
  microstepping**.
  - Confirm the driver type and microstepping on the ET4 board when
    configuring.
  - Set motor current low to moderate. Plotting is a light load.
- **Homing:** reuse the ET4 X/Y endstop switches at the frame's min corner,
  mounted on printed brackets.
  - No Z axis: disable Z homing and don't require it before moves.

### Software pipeline (left to the builder, suggestion)

- Drawings come in as SVG, either exported from drawing tools or written by
  generative code.
- Convert SVG to G-code with `G0`/`G1` moves and `M280` pen-up/down commands
  (for example vpype with a G-code output profile, or an Inkscape G-code
  extension).
  - Pen-up/down angles and a short dwell (`G4`) after each lift/drop are
    configurable.
- Send the file over USB with a G-code sender such as Printrun/Pronterface.

## Shopping list

- GT2 6 mm belt, 5 m
- GT2 idler pack (toothed + smooth, 6 mm belt), about 6–8 pieces
- 24 V power supply, 3–5 A
- Small 24 V → 5 V buck converter (for the servo), 1 A or more
- MG90S micro servo (owner is ordering it)
- M5/M3 screws and T-nuts for the profiles and printed parts (as needed)
- Bed board (MDF/acrylic, about 260 × 350 mm or larger)

## Left to the builder

- Exact frame dimensions and the profile chosen for the gantry beam, settled
  in CAD.
- The idler layout, as long as each belt run stays parallel to its rail.
- The printed part designs (carriages, motor and idler brackets, endstop
  mounts, pen holder).
- Servo pin choice after reading the Marlin pin map.
- The SVG → G-code tool.
