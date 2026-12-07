"""Apply the plotter settings to Marlin's ET4 example Configuration.h / _adv.h (in place)."""
import re
import sys
from pathlib import Path

d = Path(sys.argv[1])
cfg = d / "Configuration.h"
adv = d / "Configuration_adv.h"


def sub(text, pattern, repl, count=1, path=""):
    new, n = re.subn(pattern, repl, text, count=count, flags=re.M)
    if n == 0:
        raise SystemExit(f"{path}: pattern not found: {pattern}")
    return new


def enable(text, name, path):
    return sub(text, rf"^(\s*)//\s*#define {name}\b", rf"\1#define {name}", path=path)


def disable(text, name, path):
    return sub(text, rf"^(\s*)#define {name}\b", rf"\1//#define {name}", path=path)


c = cfg.read_text(encoding="utf-8")
P = "Configuration.h"
DONE = "(A4 pen plotter, CoreXY)" in c  # configs already edited (e.g. copied from this folder)
if DONE:
    print("Configuration*.h already plotter configs, skipped")
if not DONE:
    c = sub(c, r'^#define STRING_CONFIG_H_AUTHOR .*$', '#define STRING_CONFIG_H_AUTHOR "(A4 pen plotter, CoreXY)"', path=P)
    # Axes: X/Y only, no extruder
    c = disable(c, "Z_DRIVER_TYPE", P)
    c = disable(c, "E0_DRIVER_TYPE", P)
    c = sub(c, r"^#define EXTRUDERS 1\b", "#define EXTRUDERS 0", path=P)
    c = sub(c, r"^#define TEMP_SENSOR_0 1\b", "#define TEMP_SENSOR_0 0", path=P)
    c = sub(c, r"^#define TEMP_SENSOR_BED 1\b", "#define TEMP_SENSOR_BED 0", path=P)
    for name in ("PIDTEMP", "PIDTEMPBED", "PREVENT_COLD_EXTRUSION", "THERMAL_PROTECTION_HOTENDS",
                 "THERMAL_PROTECTION_BED", "FIX_MOUNTED_PROBE", "AUTO_BED_LEVELING_BILINEAR",
                 "RESTORE_LEVELING_AFTER_G28", "Z_SAFE_HOMING", "FILAMENT_RUNOUT_SENSOR",
                 "MIN_SOFTWARE_ENDSTOP_Z"):
        c = disable(c, name, P)
    c = enable(c, "COREXY", P)
    # Motion: GT2 20T, 1/16 microstepping
    # Steps/mm calibrated 2026-12-07 (200 mm frame drew 199, 287 drew 286).
    c = sub(c, r"^#define DEFAULT_AXIS_STEPS_PER_UNIT .*$", "#define DEFAULT_AXIS_STEPS_PER_UNIT   { 80.40, 80.28 }", path=P)
    # XY skew from the calibration plot 2026-12-07 (frame 200 x 287): diagonals A-C (front-left ->
    # back-right) 351, B-D (back-left -> front-right) 348 -> 0.52 deg. Tune at runtime with M852 S<factor>.
    c = enable(c, "SKEW_CORRECTION", P)
    c = sub(c, r"^(\s*)#define XY_DIAG_AC .*$", "  #define XY_DIAG_AC 351", path=P)
    c = sub(c, r"^(\s*)#define XY_DIAG_BD .*$", "  #define XY_DIAG_BD 348", path=P)
    c = enable(c, "SKEW_CORRECTION_GCODE", P)
    c = sub(c, r"^#define DEFAULT_MAX_FEEDRATE .*$", "#define DEFAULT_MAX_FEEDRATE          { 200, 200 }", path=P)
    c = sub(c, r"^#define DEFAULT_MAX_ACCELERATION .*$", "#define DEFAULT_MAX_ACCELERATION      { 2000, 2000 }", path=P)
    c = sub(c, r"^#define HOMING_FEEDRATE_MM_M .*$", "#define HOMING_FEEDRATE_MM_M { (40*60), (40*60) }", path=P)
    # CoreXY motor directions (INVERT_X_DIR = motor A, INVERT_Y_DIR = motor B). Direction test
    # 2026-12-06: X +10 moved the pen +Y (one motor reversed) with the stock values -> flip B.
    c = sub(c, r"^#define INVERT_Y_DIR false\b", "#define INVERT_Y_DIR true", path=P)
    # Work area: origin = front-left corner of the A4 sheet (portrait). Pen reach from the CAD
    # layout: X -9..219, Y -16.5..303.5 (re-measure after assembly and adjust).
    c = sub(c, r"^#define X_BED_SIZE 220\b", "#define X_BED_SIZE 210", path=P)
    c = sub(c, r"^#define Y_BED_SIZE 220\b", "#define Y_BED_SIZE 297", path=P)
    c = sub(c, r"^#define X_MIN_POS 0\b", "#define X_MIN_POS -3", path=P)  # X switch on the pen carriage triggers ~6 mm before the hard stop
    c = sub(c, r"^#define Y_MIN_POS 0\b", "#define Y_MIN_POS -31", path=P)  # measured 2026-12-06: 19 mm front clearance at -16 -> 15 mm more, ~4 mm left
    c = sub(c, r"^#define X_MAX_POS X_BED_SIZE\b", "#define X_MAX_POS 217", path=P)  # right belt anchor cap 1.7 mm from the right Y carriage plate
    c = sub(c, r"^#define Y_MAX_POS Y_BED_SIZE\b", "#define Y_MAX_POS 303", path=P)
    # Y homes to the BACK (switch on the back-left motor corner, short cable to the board).
    # The ET4 has one Y_STOP_PIN (PE12); with Y_HOME_DIR 1 Marlin uses it as Y_MAX.
    c = sub(c, r"^#define Y_HOME_DIR -1\b", "#define Y_HOME_DIR 1", path=P)
    c = disable(c, "USE_YMIN_PLUG", P)
    c = enable(c, "USE_YMAX_PLUG", P)
    c = sub(c, r"^#define Y_MAX_ENDSTOP_INVERTING false\b", "#define Y_MAX_ENDSTOP_INVERTING true ", path=P)
    # Pen-lift servo on the filament-sensor connector (PA2); PC3 (probe port) is the fallback.
    c = sub(c, r"^//#define NUM_SERVOS 3\b.*$",
            "#define NUM_SERVOS 1 // Pen lift (MG90S). M280 P0 S<angle>\n"
            "#define SERVO0_PIN PA2 // filament-sensor connector; fallback PC3 (probe port, may need its RC filter removed)",
            path=P)
    c = disable(c, "LCD_BED_LEVELING", P)
    c = disable(c, "NOZZLE_PARK_FEATURE", P)
    c = disable(c, "LCD_BED_TRAMMING", P)
    # Touchscreen: the colour UI needs a Z axis and an extruder; the Classic UI (Marlin's
    # generic menus drawn on the TFT, touch buttons) handles a 2-axis machine.
    c = disable(c, "TFT_COLOR_UI", P)
    c = enable(c, "TFT_CLASSIC_UI", P)
    cfg.write_text(c, encoding="utf-8")
    print("Configuration.h edited")

    a = adv.read_text(encoding="utf-8")
    P = "Configuration_adv.h"
    a = sub(a, r"^#define AXIS_RELATIVE_MODES .*$", "#define AXIS_RELATIVE_MODES { false, false }", path=P)
    a = sub(a, r"^#define HOMING_BUMP_MM .*$", "#define HOMING_BUMP_MM      { 5, 5 }       // (mm) Backoff from endstops after first bump", path=P)
    a = sub(a, r"^#define HOMING_BUMP_DIVISOR .*$", "#define HOMING_BUMP_DIVISOR { 2, 2 }       // Re-Bump Speed Divisor", path=P)
    a = sub(a, r"^(\s*)#define MANUAL_FEEDRATE .*$", r"\1#define MANUAL_FEEDRATE { 50*60, 50*60 } // (mm/min) Feedrates for manual moves along X, Y", path=P)
    for name in ("HOTEND_IDLE_TIMEOUT", "POWER_LOSS_RECOVERY", "BABYSTEPPING", "ADVANCED_PAUSE_FEATURE"):
        a = disable(a, name, P)
    # "Plotter" menu on the touchscreen. Pen angles = plot.py's example values; set them to
    # the measured up/down angles and rebuild.
    a = enable(a, "CUSTOM_MENU_MAIN", P)
    a = sub(a, r'^\s*//#define CUSTOM_MENU_MAIN_TITLE .*$', '  #define CUSTOM_MENU_MAIN_TITLE "Plotter"', path=P)
    a = sub(a, r'^(\s*)#define CUSTOM_MENU_MAIN_SCRIPT_DONE .*$', r'\1#define CUSTOM_MENU_MAIN_SCRIPT_DONE "M117 Done"', path=P)
    a = disable(a, "CUSTOM_MENU_MAIN_SCRIPT_AUDIBLE_FEEDBACK", P)
    a = enable(a, "CUSTOM_MENU_MAIN_SCRIPT_RETURN", P)
    items = [("Pen up", "M280 P0 S65"), ("Pen down", "M280 P0 S95"), ("Home X Y", "M280 P0 S65\\nG28 X Y"),
             ("Pen up, go to 0,0", "M280 P0 S65\\nG0 X0 Y0 F6000"), ("Motors off", "M18")]
    for i, (desc, gcode) in enumerate(items, 1):
        a = sub(a, rf'^\s*(//)?#define MAIN_MENU_ITEM_{i}_DESC .*$', f'  #define MAIN_MENU_ITEM_{i}_DESC "{desc}"', path=P)
        a = sub(a, rf'^\s*(//)?#define MAIN_MENU_ITEM_{i}_GCODE .*$', f'  #define MAIN_MENU_ITEM_{i}_GCODE "{gcode.replace(chr(92), chr(92) * 2)}"', path=P)  # keep \n literal through re.sub
    adv.write_text(a, encoding="utf-8")
    print("Configuration_adv.h edited")

# Both motors on the main board: CoreXY motor A (Marlin X) plugs into Z1-M and runs on the
# ET4's Z driver; the X driver (whose output goes through the ribbon to the head board's
# S-X X-M) is left unused. Swap the X and Z stepper pins. Endstops are unchanged.
pins = d / "src" / "pins" / "stm32f4" / "pins_ANET_ET4.h"
if pins.exists():
    p = pins.read_text(encoding="utf-8")
    P = "pins_ANET_ET4.h"
    if "PLOTTER: X on Z driver" not in p:
        for sig, x_pin, z_pin in (("STEP", "PB6", "PA12"), ("DIR", "PB5", "PA11"), ("ENABLE", "PB7", "PA15")):
            p = sub(p, rf"^#define X_{sig}_PIN(\s+){x_pin}\b", rf"#define X_{sig}_PIN\g<1>{z_pin}", path=P)
            p = sub(p, rf"^#define Z_{sig}_PIN(\s+){z_pin}\b", rf"#define Z_{sig}_PIN\g<1>{x_pin}", path=P)
        p = sub(p, r"^// Steppers$", "// Steppers (PLOTTER: X on Z driver, motor A in Z1-M)", path=P)
        pins.write_text(p, encoding="utf-8")
    print("pins_ANET_ET4.h edited")
else:
    print(f"note: {pins} not found; pass the Marlin/Marlin directory to swap the X/Z stepper pins")

# SKEW_CORRECTION without a Z axis: Marlin 2.1.2.5's planner.h passes raw.z, which xyz_pos_t
# lacks when there is no Z axis (fixed in later Marlin). Pass 0 instead.
planner = d / "src" / "module" / "planner.h"
if planner.exists():
    t = planner.read_text(encoding="utf-8")
    for fn in ("skew", "unskew"):
        t = t.replace(f"{fn}(raw.x, raw.y, raw.z); }}", f"{fn}(raw.x, raw.y, TERN0(HAS_Z_AXIS, raw.z)); }}")
    planner.write_text(t, encoding="utf-8")
    print("planner.h: skew without Z" if "TERN0(HAS_Z_AXIS, raw.z)" in t else "note: planner.h skew pattern not found")
