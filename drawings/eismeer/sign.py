"""Title (bottom left) and signature (bottom right) for the landscape Eismeer: written on the landscape page, then
turned onto the portrait sheet (its right edge is the picture's bottom). For a fine pen.

Usage: python eismeer/sign.py "Title" <baseline, mm from the landscape top> out.gcode [text size, mm]
"""
import sys, tempfile; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'pipeline'))
import plot, vpype_cli
title, y, out = sys.argv[1:4]; size = sys.argv[4] if len(sys.argv) > 4 else '6'
with tempfile.TemporaryDirectory() as t:
    c = Path(t) / 'v.toml'; c.write_text(plot._PROFILE.replace('invert_y = true', 'vertical_flip = true').format(up=65, down=95, dwell=plot.DWELL_MS, speed=1200, park_y=297.0))
    vpype_cli.execute(f'-c "{c.as_posix()}" pagesize 297x210mm text -f scripts -s {size}mm -p 28.5mm {y}mm -a left "{title}" '
                      f'text -f scripts -s {size}mm -p 268.5mm {y}mm -a right "claude" '
                      f'rotate -o 0 0 90 translate 210mm 0 pagesize 210x297mm linemerge linesort gwrite -p et4plotter "{out}"')
o = Path(out); o.write_text(plot.prime_pen(o.read_text(), 65, 95))
p = plot.check_gcode(o.read_text(), pen_down=95); print(out, 'problems:', p); sys.exit(bool(p))
