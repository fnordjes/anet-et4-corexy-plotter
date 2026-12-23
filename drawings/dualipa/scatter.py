"""Micha's tile drawing with some of its hatch lines disturbed: a share of the lines is left out, another share is
shifted sideways (across its own direction) by part of the line spacing. Writes an A4 mm SVG like the plain version.

Usage: python scatter.py src.svg out.svg [share=0.2] [seed=1]
"""
import sys, re, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from strokes import dedup, chain
from hatchkit import write_svg

src, out = sys.argv[1:3]
share = float(sys.argv[3]) if len(sys.argv) > 3 else 0.2
rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1)

k = 25.4 / 96; W, H = 640 * k, 792 * k; ox, oy = (210 - W) / 2, (297 - H) / 2 - 6   # same placement as before
SP = 12                                                                            # hatch spacing in the source (px)

d = ' '.join(re.findall(r'\sd="([^"]+)"', Path(src).read_text()))
lines = []; gone = moved = 0
for m in re.finditer(r'M\s*([-\d.]+),([-\d.]+)((?:\s*L\s*[-\d.]+,[-\d.]+)+)', d):
    pts = [(float(m[1]), float(m[2]))] + [(float(a), float(b)) for a, b in re.findall(r'L\s*([-\d.]+),([-\d.]+)', m[3])]
    r = rng.random()
    if r < share / 2:                       # left out
        gone += 1; continue
    if r < share:                           # shifted across its direction by 0.3..0.6 of the spacing
        (x0, y0), (x1, y1) = pts[0], pts[-1]; L = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L; s = rng.choice((-1, 1)) * rng.uniform(.3, .6) * SP
        pts = [(x + nx * s, y + ny * s) for x, y in pts]; moved += 1
    lines.append([(x * k + ox, y * k + oy) for x, y in pts])

print(f'{len(lines) + gone} lines: {gone} left out, {moved} shifted')
write_svg(out, chain(dedup(lines, tol=.15, min_overlap=.6), tol=.08), 'black', .5)
