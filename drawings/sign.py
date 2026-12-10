"""Title (bottom left) and signature (bottom right) in single-stroke script.

Usage: python sign.py "Title" <baseline, mm from the back edge> out.gcode [text size, mm (default 7)]
"""
import sys,tempfile; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
import plot,vpype_cli
title,y,out=sys.argv[1:4]; size=sys.argv[4] if len(sys.argv)>4 else "7"
with tempfile.TemporaryDirectory() as t:
    c=Path(t)/'v.toml'; c.write_text(plot._PROFILE.replace('invert_y = true','vertical_flip = true').format(up=65,down=95,dwell=plot.DWELL_MS,speed=1200,park_y=297.0))
    vpype_cli.execute(f'-c "{c.as_posix()}" pagesize 210x297mm text -f scripts -s {size}mm -p 15mm {y}mm -a left "{title}" text -f scripts -s {size}mm -p 194mm {y}mm -a right "claude" linemerge linesort gwrite -p et4plotter "{out}"')
o=Path(out); o.write_text(plot.prime_pen(o.read_text(),65,95))
p=plot.check_gcode(Path(out).read_text(),pen_down=95); print(out,'problems:',p); sys.exit(bool(p))
