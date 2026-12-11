"""Hatch the traced Eismeer shapes for one felt tip (pen 68, 1.3 mm), landscape across
a portrait A4 sheet (turn the sheet so its right edge is at the bottom): each visible part of a shape is one folded line
running along the shape's chosen edge, closer for darker tones; the darkest is crosshatched. A frame line holds the
bare snow at the picture's edges.

Usage: python eismeer/hatch.py out.svg [mode [width-mm left-mm top-mm]]   (on the landscape page, 297 x 210)
mode: hatch   dark ink on light paper, darker tones hatched closer (default)
      outline the visible edge of every shape, for a 1 mm pen
      light   outlines plus light ink on dark paper: bare (snow, light ice) hatched closest, dark faces left bare
"""
import sys, math
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, str(Path(__file__).parent)); from shapes import SHAPES, SOFT

dst = sys.argv[1]; MODE = sys.argv[2] if len(sys.argv) > 2 else 'hatch'
WIDTH, LEFT, TOP = map(float, sys.argv[3:6]) if len(sys.argv) > 5 else (240, 28.5, 10)
SPACING = [None, 3.6, 2.5, 1.75, 1.75]       # mm per tone (0 = bare); tone 4 is crosshatched
LIGHT = [1.9, 2.9, 4.4, None, None]         # light ink: mm per tone; the snow around the shapes counts as tone 0
INS = .75 if MODE == 'hatch' else .9        # keep the line inside its shape (and off the outlines)
k = WIDTH / 1000; T = lambda p: (LEFT + p[0] * k, TOP + p[1] * k)


def polys(g):
    return [x for x in getattr(g, 'geoms', [g]) if x.geom_type == 'Polygon' and x.area > 2]
def lines(g):
    return [x for x in getattr(g, 'geoms', [g]) if x.geom_type == 'LineString' and x.length > 1.0]

def fold(segs_by_line, reg, maxgap):
    """Serpentine: join each hatch line to the next one along the region's edge."""
    cover = reg.buffer(.08); out = []; cur = None; last = -9
    pool = [[i, list(s.coords)] for i, ss in enumerate(segs_by_line) for s in ss]
    while pool:
        pick = None
        if cur:
            e = cur[-1]
            for j, (i, c) in enumerate(pool):
                if i != last + 1: continue
                for r in (0, 1):
                    s = c[-1] if r else c[0]; d = math.dist(e, s)
                    if d < maxgap and (pick is None or d < pick[0]) and cover.covers(LineString([e, s])): pick = (d, j, r)
        if pick:
            i, c = pool.pop(pick[1]); cur += c[::-1] if pick[2] else c; last = i
        else:
            if cur: out.append(cur)
            i, c = pool.pop(0); cur = list(c); last = i
    if cur: out.append(cur)
    return out

def linehatch(reg, sp, a):
    res = []
    for pg in polys(reg):
        r = affinity.rotate(pg, -a, origin=(0, 0), use_radians=True).buffer(-INS)
        if r.is_empty: continue
        x0, y0, x1, y1 = r.bounds
        sl = [lines(LineString([(x0 - 1, y), (x1 + 1, y)]).intersection(r)) for y in np.arange(y0 + sp / 2, y1, sp)]
        res += [list(affinity.rotate(LineString(l), a, origin=(0, 0), use_radians=True).coords) for l in fold(sl, r, sp * 2.8)]
    return res

frame = box(LEFT, TOP, LEFT + 1000 * k, TOP + 748 * k)
shapes = [(i, t, e, [T(p) for p in pts]) for i, (t, e, pts) in enumerate(SHAPES)]
out = []; front = Polygon(); edges = []
for i, t, e, pts in reversed(shapes):                                       # front to back: each sees what is not covered
    pg = Polygon(pts).buffer(0); vis = pg.difference(front).intersection(frame.buffer(-1.2))
    if i not in SOFT: edges += lines(pg.exterior.difference(front.buffer(.3)).intersection(frame.buffer(-.5)))
    front = unary_union([front, pg])
    if vis.is_empty: continue
    if e is None: a = 0
    else: q, r = pts[e % len(pts)], pts[(e + 1) % len(pts)]; a = math.atan2(r[1] - q[1], r[0] - q[0])
    sp = SPACING[t] if MODE == 'hatch' else LIGHT[t] if MODE == 'light' else None
    if sp is None: continue
    out += linehatch(vis, sp, a)
    if t == 4 and MODE == 'hatch': out += linehatch(vis, sp, a + math.pi / 2)
if MODE == 'light': out += linehatch(frame.buffer(-1.2).difference(front), LIGHT[0], 0)   # the open snow
if MODE != 'hatch': out += [list(l.coords) for l in edges]
out = [l for l in out if LineString(l).length > 1.5] + [list(frame.exterior.coords)]
out = [[(210 - y, x) for x, y in l] for l in out]                       # landscape page -> portrait sheet
open(dst, 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
    '<g fill="none" stroke="' + ('#111111" stroke-width="1.3">' if MODE == 'hatch' else '#ffffff" stroke-width="1">') + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in out) + '</g></svg>')
print('strokes', len(out), round(sum(LineString(l).length for l in out) / 1000, 1), 'm, picture', WIDTH, 'x', round(748 * k, 1), 'mm')
