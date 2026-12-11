"""SVG -> G-code for the A4/A5 CoreXY pen plotter (Marlin, servo pen lift on M280 P0).

Usage: python plot.py in.svg out.gcode --up 65 --down 95 [--paper a5] [--speed 3000]
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path

import vpype_cli

# Portrait, mm. Every sheet lies with its front-left corner at the machine's 0,0.
SHEETS = {"a4": (210.0, 297.0), "a5": (148.0, 210.0)}
SHEET = SHEETS["a4"]  # default
PARK_Y = 297.0  # park at the back left, clear of any sheet size
MARGIN = 5.0  # mm
DWELL_MS = 150  # after pen up: the pen clears the paper before the next travel
DWELL_DOWN_MS = 80  # after pen down: the servo needs about 50 ms for its 30 degrees

_PROFILE = """\
[gwrite.et4plotter]
unit = "mm"
invert_y = true
document_start = "G21\\nG90\\nM400\\nM280 P0 S{up}\\nG4 P{dwell}\\nG28 X Y\\n"
segment_first = "G0 X{{x:.3f}} Y{{y:.3f}}\\nM400\\nM280 P0 S{down}\\nG4 P""" + str(DWELL_DOWN_MS) + """\\n"
segment = "G1 X{{x:.3f}} Y{{y:.3f}} F{speed}\\n"
segment_last = "G1 X{{x:.3f}} Y{{y:.3f}} F{speed}\\nM400\\nM280 P0 S{up}\\nG4 P{dwell}\\n"
document_end = "M400\\nM280 P0 S{up}\\nG0 X0 Y{park_y}\\n"
"""
# M400 before every M280: Marlin executes M280 as soon as it is parsed (it only
# synchronises with POLARGRAPH), so without it the pen moves while queued moves still run.


def prime_pen(text: str, pen_up: int, pen_down: int) -> str:
    """Add one extra pen down and up where the first stroke starts: the first one is unreliable."""
    cycle = f"M400\nM280 P0 S{pen_down}\nG4 P500\nM400\nM280 P0 S{pen_up}\nG4 P500\n"
    first = f"M400\nM280 P0 S{pen_down}\n"
    return text.replace(first, cycle + first, 1)


def make_gcode(
    svg: Path, out: Path, pen_up: int, pen_down: int, speed: int = 3000, sheet: tuple[float, float] = SHEET
) -> Path:
    """Fit the SVG into the sheet (5 mm margin), optimise the path order and write G-code."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    profile = _PROFILE.format(up=pen_up, down=pen_down, dwell=DWELL_MS, speed=speed, park_y=PARK_Y)
    with tempfile.TemporaryDirectory() as tmp:
        cfg = Path(tmp) / "vpype.toml"
        cfg.write_text(profile)
        pipeline = (
            f'-c "{cfg.as_posix()}" read "{Path(svg).as_posix()}" '
            f"layout --fit-to-margins {MARGIN}mm {sheet[0]:g}x{sheet[1]:g}mm "
            f'linemerge linesort gwrite -p et4plotter "{out.as_posix()}"'
        )
        vpype_cli.execute(pipeline)
    out.write_text(prime_pen(out.read_text(), pen_up, pen_down))
    return out


_NUM = r"(-?\d+(?:\.\d+)?)"


def check_gcode(text: str, sheet: tuple[float, float] = SHEET, pen_down: int | None = None) -> list[str]:
    """Return a list of problems with the G-code; an empty list means it is safe to plot."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    problems: list[str] = []

    servo = [(i, int(float(m.group(1)))) for i, l in enumerate(lines) if (m := re.match(rf"M280 P0 S{_NUM}", l))]
    if pen_down is None:
        # A pen-down angle is one that is active while a G1 (drawing) move runs.
        downs = set()
        for n, (i, angle) in enumerate(servo):
            nxt = servo[n + 1][0] if n + 1 < len(servo) else len(lines)
            if any(l.startswith("G1 ") for l in lines[i + 1 : nxt]):
                downs.add(angle)
    else:
        downs = {pen_down}

    for n, l in enumerate(lines, 1):
        if n == len(lines) and l == f"G0 X0 Y{PARK_Y}":
            continue  # pen-up park move, may be off a small sheet
        if l.startswith(("G0 ", "G1 ")):
            for axis, limit in (("X", sheet[0]), ("Y", sheet[1])):
                m = re.search(rf"{axis}{_NUM}", l)
                if m and not 0.0 <= float(m.group(1)) <= limit:
                    problems.append(f"line {n}: {axis}{m.group(1)} outside 0..{limit:g} mm")

    for i, angle in servo:
        if not (i > 0 and lines[i - 1].startswith("M400")):
            problems.append(f"line {i + 1}: pen move without M400 before it (would run mid-move)")
        if angle in downs and not (i + 1 < len(lines) and lines[i + 1].startswith("G4 ")):
            problems.append(f"line {i + 1}: pen down without a G4 dwell after it")

    if servo and servo[-1][1] in downs:
        problems.append("file ends with the pen down")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("svg", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--up", type=int, required=True, help="servo angle with the pen lifted")
    ap.add_argument("--down", type=int, required=True, help="servo angle with the pen on the paper")
    ap.add_argument("--paper", type=str.lower, choices=sorted(SHEETS), default="a4", help="sheet size, portrait (default: a4)")
    ap.add_argument("--speed", type=int, default=3000, help="drawing feed rate, mm/min")
    a = ap.parse_args(argv)
    out = make_gcode(a.svg, a.out, a.up, a.down, a.speed, SHEETS[a.paper])
    problems = check_gcode(out.read_text(), SHEETS[a.paper], pen_down=a.down)
    for p in problems:
        print("PROBLEM:", p, file=sys.stderr)
    print(f"wrote {out}" if not problems else f"wrote {out} with {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
