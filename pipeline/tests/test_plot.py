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


CAL = Path(__file__).parents[1] / "calibration.svg"


def test_calibration_svg_keeps_true_scale(tmp_path):
    g = make_gcode(CAL, tmp_path / "cal.gcode", 90, 40).read_text()
    assert check_gcode(g, pen_down=40) == []
    xs, ys = drawn_coords(g)
    # The 200 x 287 frame fills the 5 mm margin box exactly, so nothing is rescaled.
    assert abs(min(xs) - 5) < 0.01 and abs(max(xs) - 205) < 0.01
    assert abs(min(ys) - 5) < 0.01 and abs(max(ys) - 292) < 0.01
    # Both 100 mm ruler strokes are present at true length.
    lines = g.splitlines()
    strokes = []
    for i, l in enumerate(lines):
        if l.startswith("G0 "):
            x0, y0 = coords(l)[0][0], coords(l)[1][0]
            nxt = [m for m in lines[i + 1 : i + 5] if m.startswith("G1 ")]
            if nxt:
                x1, y1 = coords(nxt[0])[0][0], coords(nxt[0])[1][0]
                strokes.append(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5)
    assert sum(1 for s in strokes if abs(s - 100) < 0.01) >= 2


def test_every_pen_move_waits_for_motion_to_finish(tmp_path):
    # Marlin runs M280 as soon as it is parsed (it only synchronises with POLARGRAPH),
    # so each pen move must be preceded by M400 or the pen drops/lifts mid-move.
    lines = make_gcode(FIX / "two_strokes.svg", tmp_path / "o.gcode", 90, 40).read_text().splitlines()
    pen = [i for i, l in enumerate(lines) if l.startswith("M280")]
    assert pen
    assert all(i > 0 and lines[i - 1].startswith("M400") for i in pen)


def test_pen_is_lifted_before_homing(tmp_path):
    lines = make_gcode(FIX / "two_strokes.svg", tmp_path / "o.gcode", 90, 40).read_text().splitlines()
    home = next(i for i, l in enumerate(lines) if l.startswith("G28"))
    assert any(l.startswith("M280 P0 S90") for l in lines[:home])


def test_check_gcode_flags_pen_move_without_m400():
    g = "M400\nM280 P0 S90\nG0 X10 Y10\nM280 P0 S40\nG4 P150\nG1 X20 Y10\nM400\nM280 P0 S90\n"
    assert check_gcode(g, pen_down=40) != []
