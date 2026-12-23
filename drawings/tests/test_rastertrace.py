import math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rastertrace import skeleton_paths


def test_straight_bar_gives_one_line_along_its_middle():
    m = np.zeros((40, 100), bool); m[18:23, 10:90] = True          # 5 px thick bar
    paths = skeleton_paths(m)
    assert len(paths) == 1
    xs = [p[0] for p in paths[0]]; ys = [p[1] for p in paths[0]]
    assert max(xs) - min(xs) > 70 and all(abs(y - 20) <= 1 for y in ys)


def test_ring_gives_one_closed_loop():
    yy, xx = np.mgrid[:100, :100]; r = np.hypot(xx - 50, yy - 50)
    paths = skeleton_paths((r > 27) & (r < 33))
    assert len(paths) == 1
    p = paths[0]
    assert math.dist(p[0], p[-1]) < 2                                   # closed
    assert all(abs(math.dist(q, (50, 50)) - 30) < 2 for q in p)


def test_cross_keeps_all_four_arms_connected():
    m = np.zeros((60, 60), bool); m[28:32, 5:55] = True; m[5:55, 28:32] = True
    paths = skeleton_paths(m)
    total = sum(sum(math.dist(a, b) for a, b in zip(p, p[1:])) for p in paths)
    assert 85 < total < 110                                             # both bars, nothing drawn twice
    pts = [q for p in paths for q in p]
    for tip in ((5, 29.5), (54, 29.5), (29.5, 5), (29.5, 54)):          # every arm reaches its end
        assert min(math.dist(q, tip) for q in pts) < 4
    if len(paths) > 1:                                                  # and the strokes touch at the centre
        assert any(math.dist(a, b) < 1.5 for a in paths[0] for b in paths[1])


def test_small_dot_kept_as_tiny_loop():
    m = np.zeros((30, 30), bool); m[13:17, 13:17] = True
    paths = skeleton_paths(m, dot=3.0)
    assert len(paths) == 1 and all(math.dist(q, (14.5, 14.5)) < 4 for q in paths[0])


def test_pupil_sized_blob_is_filled_not_traced():
    from rastertrace import trace_ink
    yy, xx = np.mgrid[:60, :60]
    m = np.hypot(xx - 30, yy - 30) <= 8                                 # 16 px blob, pen 6 px: a pupil
    lines, fill = trace_ink(m, 6)
    assert fill and not lines


def test_outline_as_wide_as_a_pupil_stays_one_line():
    from rastertrace import trace_ink
    m = np.zeros((60, 200), bool); m[25:35, 10:190] = True              # 10 px wide stroke, pen 6 px
    lines, fill = trace_ink(m, 6)
    assert len(lines) == 1 and not fill
