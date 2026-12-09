import json, re, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parents[1]


def run(tmp_path, data):
    j = tmp_path / 'in.json'; j.write_text(json.dumps(data))
    subprocess.run([sys.executable, str(H / 'stereo.py'), str(j), str(tmp_path / 'out')], check=True, cwd=H)
    return {c: re.findall(r'points="([^"]+)"', (tmp_path / f'out-{n}-{c}.svg').read_text()) for n, c in ((1, 'cyan'), (2, 'red'))}


def test_doubled_edges_are_drawn_once_and_chained(tmp_path):
    sq = [[[50, 50], [60, 50]], [[60, 50], [60, 60]], [[60, 60], [50, 60]], [[50, 60], [50, 50]], [[50, 50.1], [60, 50.1]]]
    out = run(tmp_path, {'cyan': sq, 'red': sq})
    assert len(out['cyan']) == 1 and len(out['red']) == 1          # one closed stroke per colour


def test_crumbs_are_dropped(tmp_path):
    out = run(tmp_path, {'cyan': [[[10, 10], [10.5, 10]], [[20, 20], [40, 20]]], 'red': [[[20, 20], [40, 20]]]})
    assert len(out['cyan']) == 1


def test_files_are_a4_with_the_right_ink(tmp_path):
    run(tmp_path, {'cyan': [[[20, 20], [40, 20]]], 'red': [[[20, 30], [40, 30]]]})
    c = (tmp_path / 'out-1-cyan.svg').read_text(); r = (tmp_path / 'out-2-red.svg').read_text()
    assert 'viewBox="0 0 210 297"' in c and 'viewBox="0 0 210 297"' in r
    assert 'stroke="#00a0d0"' in c and 'stroke="#e0202a"' in r
