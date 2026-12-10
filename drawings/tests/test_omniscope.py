import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from omniscope_geom import (Camera, project, recorded, Box, corners, edges, visible, film_image,
                            plan_landing, cycloid, section_point, section_landing, strip_xy, to_rolling_frame)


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


def test_box_has_8_corners_12_edges():
    b = Box(50, 0, -20, 10, 20, 60, 30); assert len(corners(b)) == 8 and len(edges(b)) == 12


def test_far_box_hidden_behind_near_box():
    near = Box(40, 0, -30, 10, 40, 100, 0); far = Box(80, 0, -30, 10, 10, 50, 0)
    assert not visible((75, 0, 20), [near, far]) and visible((75, 0, 20), [far])   # near top edge of far


def test_image_stops_at_band_edge():
    cam = Camera(cut=0.0); b = Box(50, 0, -40, 10, 10, 120, 0)    # mid-film; vertical edges cross both band limits
    runs = film_image(cam, [b])
    ds = [d for run in runs for _, d in run]
    assert min(ds) >= 9.5 - 0.01 and max(ds) <= 67 + 0.01 and abs(min(ds) - 9.5) < 0.01


def test_edge_across_the_cut_splits():
    cam = Camera(cut=0.0); b = Box(-50, 0, 0, 10, 60, 30, 0)      # spans the cut direction
    for run in film_image(cam, [b]):
        assert all(abs(a[0] - b2[0]) < 5 for a, b2 in zip(run, run[1:]))


def test_cycloid_lands_at_arc_length():
    cam = Camera()
    for s in (0.0, 5.0, 60.0, cam.r * math.radians(309)):
        end = cycloid(cam, s)[-1]; x, _ = strip_xy(cam, s, 10)
        assert abs(end[0] - x) < 1e-6 and abs(end[1]) < 1e-6


def test_cycloid_starts_on_the_film_circle_at_the_landing_point():
    cam = Camera(cut=25.0); P = (-30.0, 45.0, 40.0); s, _ = project(cam, P)
    start = cycloid(cam, s)[0]; lx, ly = plan_landing(cam, P)
    # plan is placed so the cut point sits at (0, 0) and the centre at (0, r): compare after that placement
    assert math.dist(start, to_rolling_frame(cam, (lx, ly))) < 0.01


def test_construction_meets_direct_formula():
    cam = Camera(cut=-40.0); P = (35.0, -50.0, 45.0); s, d = project(cam, P)
    x = cycloid(cam, s)[-1][0]; y = section_landing(cam, P)[1]
    assert math.dist((x, y), strip_xy(cam, s, d)) < 0.1
    rho, H = section_point(P); assert abs(rho - math.hypot(35, 50)) < 1e-9 and H == 45.0


def test_plate_fits_and_construction_meets_image():
    from omniscope import layout
    scene = json.load(open(HERE / 'omniscope' / 'scene.json')); L = layout(scene)
    xs = [x for l in L['thin'] + L['bold'] for x, _ in l]; ys = [y for l in L['thin'] + L['bold'] for _, y in l]
    assert 8 <= min(xs) and max(xs) <= 208 and 19.5 <= min(ys) and max(ys) <= 264.5
    assert L['corners'] >= 8                                  # enough constructed corners to read as a plate


def test_constructed_corners_lie_on_the_bold_image():
    from omniscope import layout
    L = layout(json.load(open(HERE / 'omniscope' / 'scene.json')))
    ends = [l[k] for l in L['bold'] for k in (0, -1)]           # image corners are where bold edges end
    assert len(L['images']) == L['corners']
    assert max(min(math.dist(p, e) for e in ends) for p in L['images']) < 0.01


def test_partly_hidden_edge_splits_where_the_near_box_ends():
    cam = Camera(cut=90.0)
    near = Box(40, 0, -30, 10, 10, 80); far = Box(80, 0, -30, 10, 40, 100)
    ends = [run[k][0] for run in film_image(cam, [near, far], draw=[far]) for k in (0, -1)]
    for s in (40.0092, 47.9554):                               # analytic: the near box's silhouette
        assert min(abs(e - s) for e in ends) < 0.01


def test_run_ends_exactly_at_the_cut():
    cam = Camera(cut=0.0); b = Box(-50, 0.13, 0, 10, 60, 30, 0)     # off-centre: no sample falls on the cut
    ends = [run[k][0] for run in film_image(cam, [b]) for k in (0, -1)]
    assert min(ends) < 1e-3
