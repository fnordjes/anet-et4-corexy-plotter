import subprocess, sys
from pathlib import Path

RESCALE = Path(__file__).resolve().parents[1] / 'rescale.py'
GCODE = "G28\nM280 P0 S65\nG0 X10 Y20\nM280 P0 S95\nG1 X30 Y20\nM280 P0 S65\nG0 X0 Y297\n"


def run(tmp_path, *files):
    src = tmp_path / 'art'; src.mkdir(exist_ok=True)
    (src / 'art-1-a.gcode').write_text(GCODE); (src / 'art-2-sign.gcode').write_text(GCODE)
    r = subprocess.run([sys.executable, str(RESCALE), '2', '20', '20', '100', '100', '297', '420', '-41.5', '-65',
                        str(tmp_path / 'a3'), str(tmp_path / 'p.svg'), *[str(src / f) for f in files]],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return tmp_path / 'a3'


def test_files_are_scaled_about_the_centre(tmp_path):
    out = run(tmp_path, 'art-1-a.gcode=#000=1')
    text = (out / 'art-a3-1-a.gcode').read_text()
    assert 'G0 X80.000 Y100.000' in text and 'G1 X120.000 Y100.000' in text
    assert 'G0 X0 Y297' in text                                   # the park move stays


def test_a_shift_moves_a_file_without_scaling_it(tmp_path):
    out = run(tmp_path, 'art-1-a.gcode=#000=1', 'art-2-sign.gcode=#111=.4=5,-18')
    text = (out / 'art-a3-2-sign.gcode').read_text()
    assert 'G0 X15.000 Y2.000' in text and 'G1 X35.000 Y2.000' in text
    assert 'G0 X0 Y297' in text
