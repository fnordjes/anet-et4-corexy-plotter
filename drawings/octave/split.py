"""Splits octave-source.svg (eight Inkscape pen layers, uni-ball eye colours) into one plot SVG per pen:
octave/octave-<n>-<colour>.svg. Usage: python octave/split.py"""
import re
from pathlib import Path
d = Path(__file__).parent; t = (d / 'octave-source.svg').read_text(encoding='utf-8')
for m in re.finditer(r'<g [^>]*inkscape:label="([^"]*)"[^>]*stroke="([^"]*)"[^>]*>(.*?)</g>', t, re.S):
    paths = ''.join('<polyline points="' + ' '.join(f'{x},{y}' for x, y in re.findall(r'[ML]([-\d.]+),([-\d.]+)', p)) + '"/>'
                    for p in re.findall(r' d="([^"]*)"', m[3]))     # polylines: gcode.py checks the Y flip from points=
    (d / f'octave-{m[1]}.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
        f'<g fill="none" stroke="{m[2]}" stroke-width="0.5" stroke-linecap="round">{paths}</g></svg>')
    print(f'octave-{m[1]}.svg', m[2], paths.count('<polyline'), 'paths')
