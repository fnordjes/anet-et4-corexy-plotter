import math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from strokes import dedup, chain, trim


def length(lines):
    return sum(math.dist(a, b) for l in lines for a, b in zip(l, l[1:]))


def test_dedup_removes_offset_copy():
    out = dedup([[(0, 0), (10, 0)], [(0, 0.2), (10, 0.2)]], tol=0.3)
    assert abs(length(out) - 10) < 0.5


def test_dedup_keeps_parallel_lines():
    out = dedup([[(0, 0), (10, 0)], [(0, 1), (10, 1)]], tol=0.3)
    assert abs(length(out) - 20) < 1e-6


def test_chain_square_is_one_stroke():
    sq = [(0, 0), (10, 0), (10, 10), (0, 10)]
    segs = [[sq[i], sq[(i + 1) % 4]] for i in range(4)]
    random.Random(3).shuffle(segs); segs = [s[::-1] if i % 2 else s for i, s in enumerate(segs)]
    out = chain(segs)
    assert len(out) == 1
    assert math.dist(out[0][0], out[0][-1]) < 1e-6


def test_chain_t_junction():
    out = chain([[(0, 0), (5, 0)], [(5, 0), (10, 0)], [(5, 0), (5, 5)]])
    assert len(out) == 2


def test_chain_keeps_length():
    segs = [[(0, 0), (5, 0)], [(5, 0), (10, 0)], [(5, 0), (5, 5)], [(20, 0), (20, 3)]]
    assert abs(length(chain(segs)) - length(segs)) < 1e-6


def test_chain_strokes_follow_the_original_lines():
    # two squares sharing a corner (figure eight) plus a tail: every step of a stroke must be an input segment
    pts = [(0, 0), (5, 0), (5, 5), (0, 5), (0, 0), (-5, 0), (-5, -5), (0, -5), (0, 0)]
    segs = [[a, b] for a, b in zip(pts, pts[1:])] + [[(5, 5), (9, 9)]]
    random.Random(7).shuffle(segs)
    allowed = {frozenset(map(tuple, s)) for s in segs}
    out = chain(segs)
    assert len(out) == 1
    steps = [frozenset((a, b)) for l in out for a, b in zip(l, l[1:])]
    assert sorted(map(sorted, steps)) == sorted(map(sorted, allowed))


def test_trim_cuts_stretch_along_cover():
    out = trim([[(0, 0), (20, 0)]], [[(5, 0.1), (12, 0.1)]], tol=0.3)
    assert abs(length(out) - 13) < 0.7
    assert len(out) == 2


def test_trim_keeps_line_crossing_cover():
    out = trim([[(0, 0), (20, 0)]], [[(10, -5), (10, 5)]], tol=0.3)
    assert len(out) == 1 and abs(length(out) - 20) < 1e-6


def test_trim_keeps_cover_untouched_lines():
    out = trim([[(0, 0), (20, 0)]], [[(0, 2), (20, 2)]], tol=0.3)
    assert abs(length(out) - 20) < 1e-6
