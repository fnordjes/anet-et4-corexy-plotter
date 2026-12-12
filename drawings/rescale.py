"""Scale finished plot G-code for a bigger sheet: every pen move is scaled about a centre and moved to a new centre;
homing and the final parking move stay as they are. Checks every move against the machine's travel and draws a
preview on the bigger sheet, placed as given.

Usage: python rescale.py scale cx cy new-cx new-cy sheet-w sheet-h sheet-left sheet-front out-dir preview.svg \
           file.gcode=colour=width[=dx,dy] ...
  cx cy: the centre of the drawing in the files; new-cx new-cy: where it goes (machine mm)
  sheet-left, sheet-front: machine x of the sheet's left edge, machine y of its front edge (negative: beyond the
  A4 corner mark)
  dx,dy: this file is not scaled, only moved by dx, dy (mm), e.g. a signature that would leave the travel if scaled
"""
import sys, re
from pathlib import Path

s, cx, cy, nx, ny, sw, sh, sl, sf = map(float, sys.argv[1:10]); out, prev = Path(sys.argv[10]), sys.argv[11]
TRAVEL = (0.0, 214.0, -28.0, 300.0)                      # 3 mm inside the homing positions (X -3, Y 303) and limits (X 217, Y -31): closer, the pen hit the limit at the left edge (Quarry A3, 2026-12-11)
MOVE = re.compile(r'^(G[01]) X([-\d.]+) Y([-\d.]+)(.*)$')
out.mkdir(parents=True, exist_ok=True); layers = []; bad = []
for spec in sys.argv[12:]:
    f, colour, width, *shift = spec.split('='); lines = Path(f).read_text().splitlines()
    park = max(i for i, l in enumerate(lines) if l.startswith('G0 '))   # the last G0 parks the pen: keep it
    res, down, segs, cur = [], False, [], None
    for i, l in enumerate(lines):
        if 'S95' in l: down = True
        elif 'M280' in l: down = False
        m = MOVE.match(l)
        if m and i != park:
            if shift: x, y = (float(v) + float(d) for v, d in zip((m[2], m[3]), shift[0].split(',')))
            else: x, y = nx + (float(m[2]) - cx) * s, ny + (float(m[3]) - cy) * s
            if not (TRAVEL[0] <= x <= TRAVEL[1] and TRAVEL[2] <= y <= TRAVEL[3]): bad.append(f'{f}:{i + 1} {x:.1f},{y:.1f}')
            l = f'{m[1]} X{x:.3f} Y{y:.3f}{m[4]}'
            if down and cur: segs.append((cur, (x, y)))
            cur = (x, y)
        res.append(l)
    name = Path(f).name.replace(Path(f).parent.name, Path(f).parent.name + '-a3', 1)
    (out / name).write_text('\n'.join(res) + '\n'); layers.append((segs, colour, width))
    print(out / name, len(segs), 'pen-down moves')
P = lambda p: (p[0] - sl, sh - (p[1] - sf))               # machine -> sheet, y from the top
open(prev, 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{sw}mm" height="{sh}mm" viewBox="0 0 {sw} {sh}">'
    f'<rect width="{sw}" height="{sh}" fill="#fff"/>' + ''.join(
    f'<g fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round">' + ''.join(
        '<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % (*P(a), *P(b)) for a, b in segs) + '</g>' for segs, c, w in layers) + '</svg>')
print('outside the travel:', bad[:5] if bad else 'none')
sys.exit(bool(bad))
