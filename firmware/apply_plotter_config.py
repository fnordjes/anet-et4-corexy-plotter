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
c = sub(c, r"^#define DEFAULT_AXIS_STEPS_PER_UNIT .*$", "#define DEFAULT_AXIS_STEPS_PER_UNIT   { 80, 80 }", path=P)
c = sub(c, r"^#define DEFAULT_MAX_FEEDRATE .*$", "#define DEFAULT_MAX_FEEDRATE          { 200, 200 }", path=P)
c = sub(c, r"^#define DEFAULT_MAX_ACCELERATION .*$", "#define DEFAULT_MAX_ACCELERATION      { 2000, 2000 }", path=P)
c = sub(c, r"^#define HOMING_FEEDRATE_MM_M .*$", "#define HOMING_FEEDRATE_MM_M { (40*60), (40*60) }", path=P)
# Work area: origin = front-left corner of the A4 sheet (portrait). Pen reach from the CAD
# layout: X -9..219, Y -16.5..303.5 (re-measure after assembly and adjust).
c = sub(c, r"^#define X_BED_SIZE 220\b", "#define X_BED_SIZE 210", path=P)
c = sub(c, r"^#define Y_BED_SIZE 220\b", "#define Y_BED_SIZE 297", path=P)
c = sub(c, r"^#define X_MIN_POS 0\b", "#define X_MIN_POS -3", path=P)  # X switch on the pen carriage triggers ~6 mm before the hard stop
c = sub(c, r"^#define Y_MIN_POS 0\b", "#define Y_MIN_POS -16", path=P)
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
# Marlin's TFT UI needs a Z axis and an extruder; the plotter is driven over USB.
for name in ("ANET_ET4_TFT28", "TFT_COLOR_UI", "TOUCH_SCREEN"):
    c = disable(c, name, P)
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
adv.write_text(a, encoding="utf-8")
print("Configuration_adv.h edited")
