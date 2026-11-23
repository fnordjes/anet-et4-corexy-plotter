import re
from pathlib import Path

from plot import check_gcode, make_gcode

FIX = Path(__file__).parent / "fixtures"


def coords(g):
    xs, ys = [], []
    for line in g.splitlines():
        if line.startswith(("G0 ", "G1 ")):
            x = re.search(r"X(-?[\d.]+)", line)
            y = re.search(r"Y(-?[\d.]+)", line)
            if x and y:
                xs.append(float(x.group(1)))
                ys.append(float(y.group(1)))
    return xs, ys


def drawn_coords(g):
    """Coordinates of the moves made with the pen down (excludes the final park move)."""
    lines = g.splitlines()
    end = max(i for i, l in enumerate(lines) if l.startswith("G1 "))
    return coords("\n".join(lines[: end + 1]))


def test_oversize_svg_is_fitted(tmp_path):
    g = make_gcode(FIX / "square_px.svg", tmp_path / "o.gcode", 90, 40).read_text()
    xs, ys = drawn_coords(g)
    assert min(xs) >= 5 and max(xs) <= 205 and min(ys) >= 5 and max(ys) <= 292
    assert check_gcode(g) == []


def test_y_axis_not_mirrored(tmp_path):
    g = make_gcode(FIX / "arrow_up.svg", tmp_path / "o.gcode", 90, 40).read_text()
    xs, ys = drawn_coords(g)
    tip_y = max(ys)  # arrow tip (top of the page) must be the highest machine Y
    shaft_bottom_y = min(ys)
    assert tip_y > 250
    assert shaft_bottom_y < 50


def test_every_stroke_has_pen_down_dwell(tmp_path):
    lines = make_gcode(FIX / "two_strokes.svg", tmp_path / "o.gcode", 90, 40).read_text().splitlines()
    downs = [i for i, l in enumerate(lines) if l.startswith("M280 P0 S40")]
    assert len(downs) == 2
    assert all(lines[i + 1].startswith("G4 P150") for i in downs)
    pen_cmds = [l for l in lines if l.startswith("M280")]
    assert pen_cmds[-1].startswith("M280 P0 S90")  # ends pen up


def test_check_gcode_flags_out_of_sheet():
    assert check_gcode("M280 P0 S90\nG1 X215 Y10\n") != []


def test_check_gcode_flags_missing_dwell():
    assert check_gcode("M280 P0 S40\nG1 X10 Y10\nM280 P0 S90\n", pen_down=40) != []


def test_check_gcode_flags_ending_pen_down():
    assert check_gcode("M280 P0 S40\nG4 P150\nG1 X10 Y10\n", pen_down=40) != []
