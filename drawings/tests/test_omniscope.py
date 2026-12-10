import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from omniscope_geom import Camera, project, recorded


def test_depth_is_r_H_over_rho():
    cam = Camera(); s, d = project(cam, (-40.0, 0.0, 30.0))   # azimuth 180° -> film azimuth 0° = cut
    assert abs(d - 28 * 30 / 40) < 1e-9 and abs(s) < 1e-9


def test_vertical_edge_is_vertical_line():
    cam = Camera(cut=10.0); pts = [project(cam, (30.0, 50.0, z)) for z in (20, 40, 60)]
    assert max(p[0] for p in pts) - min(p[0] for p in pts) < 1e-9


def test_horizontal_edge_is_cosine():
    cam = Camera(cut=-100.0); H, D = 40.0, 50.0             # line y = D at height H, nearest at azimuth 90°
    for x in (-60, -20, 0, 35, 80):
        s, d = project(cam, (x, D, H)); phi = math.atan2(D, x)
        assert abs(d - cam.r * H / D * math.cos(phi - math.pi / 2)) < 1e-9


def test_band_and_gap_limits():
    cam = Camera(); assert not recorded(cam, 10, 9.4) and recorded(cam, 10, 9.5) and not recorded(cam, 10, 67.1)
    assert not recorded(cam, cam.r * math.radians(311), 30)
