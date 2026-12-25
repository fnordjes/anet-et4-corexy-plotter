"""Splits a source SVG with one Inkscape layer per pen (uni-ball eye colours) into one plot SVG per pen:
<prefix>-<layer label>.svg, polylines only (gcode.py checks the Y flip from points=). Pieces under 1 mm are dropped
here, as gcode.py would drop them anyway (otherwise its Y-flip check sees different extremes). Empty layers are skipped.
Usage: python split_layers.py vortex/vortex-source.svg vortex/vortex"""
import math, re, sys
from pathlib import Path
src, prefix = Path(sys.argv[1]), sys.argv[2]
t = src.read_text(encoding='utf-8')
for m in re.finditer(r'<g [^>]*inkscape:label="([^"]*)"[^>]*stroke="([^"]*)"[^>]*>(.*?)</g>', t, re.S):
    polys = [[(float(x), float(y)) for x, y in re.findall(r'[ML]([-\d.]+),([-\d.]+)', p)] for p in re.findall(r' d="([^"]*)"', m[3])]
    polys = [q for q in polys if sum(math.dist(a, b) for a, b in zip(q, q[1:])) >= 1.0]
    paths = ''.join('<polyline points="' + ' '.join(f'{x:g},{y:g}' for x, y in q) + '"/>' for q in polys)
    if not paths:
        continue
    out = Path(f'{prefix}-{m[1]}.svg')
    out.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
                   f'<g fill="none" stroke="{m[2]}" stroke-width="0.5" stroke-linecap="round">{paths}</g></svg>')
    print(out.name, m[2], paths.count('<polyline'), 'paths')
