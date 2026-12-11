import re
from pathlib import Path

from plot import SHEETS, check_gcode, main, make_gcode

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
    assert len(downs) == 3  # two strokes and the extra first pen-down
    assert all(lines[i + 1].startswith("G4 ") for i in downs)
    pen_cmds = [l for l in lines if l.startswith("M280")]
    assert pen_cmds[-1].startswith("M280 P0 S90")  # ends pen up


def test_pen_goes_down_and_up_once_where_the_first_stroke_starts(tmp_path):
    # The first pen-down after a pen change is unreliable.
    lines = make_gcode(FIX / "two_strokes.svg", tmp_path / "o.gcode", 90, 40).read_text().splitlines()
    first = next(i for i, l in enumerate(lines) if l.startswith("G0 "))
    g1 = next(i for i, l in enumerate(lines) if l.startswith("G1 "))
    assert [l for l in lines[first + 1 : g1] if l.startswith("M280")] == ["M280 P0 S40", "M280 P0 S90", "M280 P0 S40"]
    assert not any(l.startswith("G0 ") for l in lines[first + 1 : g1])
    assert check_gcode("\n".join(lines), pen_down=40) == []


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


def test_a5_drawing_is_fitted_to_a5_at_the_origin(tmp_path):
    g = make_gcode(CAL, tmp_path / "o.gcode", 90, 40, sheet=SHEETS["a5"]).read_text()
    xs, ys = drawn_coords(g)
    # 200 x 287 scaled to the 138 mm wide margin box, centred on the sheet whose front-left corner is 0,0
    assert abs(min(xs) - 5) < 0.01 and abs(max(xs) - 143) < 0.01
    assert min(ys) >= 5 and max(ys) <= 205
    assert abs((min(ys) + max(ys)) / 2 - 105) < 0.01
    assert check_gcode(g, sheet=SHEETS["a5"], pen_down=40) == []


def test_a5_still_parks_at_the_back_of_the_machine(tmp_path):
    g = make_gcode(CAL, tmp_path / "o.gcode", 90, 40, sheet=SHEETS["a5"]).read_text()
    assert g.splitlines()[-1] == "G0 X0 Y297.0"


def test_check_gcode_flags_a4_drawing_on_a5(tmp_path):
    g = make_gcode(CAL, tmp_path / "o.gcode", 90, 40).read_text()
    assert check_gcode(g, sheet=SHEETS["a5"], pen_down=40) != []


def test_check_gcode_only_exempts_the_final_park_move():
    park = "M400\nM280 P0 S90\nG0 X0 Y297.0\n"
    assert check_gcode(park, sheet=SHEETS["a5"], pen_down=40) == []
    assert check_gcode(park + "M400\nM280 P0 S40\nG4 P150\nG1 X5 Y5\nM400\nM280 P0 S90\n", sheet=SHEETS["a5"], pen_down=40) != []


def test_paper_option(tmp_path):
    out = tmp_path / "o.gcode"
    assert main([str(CAL), str(out), "--up", "90", "--down", "40", "--paper", "a5"]) == 0
    assert max(drawn_coords(out.read_text())[0]) < 148
    assert main([str(CAL), str(out), "--up", "90", "--down", "40"]) == 0  # A4 stays the default
    assert max(drawn_coords(out.read_text())[0]) > 200


def test_pen_down_pause_is_shorter_than_pen_up(tmp_path):
    # the pen-down pause only waits for the servo; pen up keeps the longer pause so the pen clears the paper
    from plot import DWELL_DOWN_MS, DWELL_MS
    lines = make_gcode(FIX / "two_strokes.svg", tmp_path / "o.gcode", 90, 40).read_text().splitlines()
    after = lambda s: [lines[i + 1] for i, l in enumerate(lines) if l == f"M280 P0 S{s}" and i + 1 < len(lines) and lines[i + 1].startswith("G4 ")]
    assert DWELL_DOWN_MS == 80 and DWELL_MS == 150
    # the first stroke after a pen change primes the pen (down, up, down) with 500 ms pauses: left as it is
    assert after(40) == ["G4 P500", "G4 P80", "G4 P80"]
    assert set(after(90)) == {"G4 P500", "G4 P150"} and after(90).count("G4 P150") == 3
