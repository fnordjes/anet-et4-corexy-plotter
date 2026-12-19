"""Blocks: a small city of square columns on a grid, in isometric view, for fine ballpoints (uni-ball Eye).
Light from the left: the tops stay paper, the left faces are hatched upright in one colour (medium), the right
faces along their slope in the other (dense), and every visible edge is drawn once in black on top.
Hatching keeps a hair's gap from the edges, so the black line sits on clean paper.

Usage: python blocks.py seed out-prefix [scale]      writes <out-prefix>-1-teal.svg, -2-red.svg, -3-black.svg
  scale: the drawing will be scaled by this later (rescale.py, for A3); spacings are given as plotted and divided by it
"""
import math, random, sys
from shapely.geometry import Polygon
from shapely.ops import unary_union
from hatchkit import hatch, polys, write_svg
from strokes import dedup, chain

seed, pre = int(sys.argv[1]), sys.argv[2]; SCALE = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
rng = random.Random(seed)
N = 8                                                      # grid cells per side
MED, DENSE = 1.5 / SCALE, 0.85 / SCALE                     # hatch spacing as plotted, mm (uni-ball Eye, line about 0.35 mm)
INSET = 0.45 / SCALE
C30, S30 = math.cos(math.radians(30)), .5

# heights: a few towers, many low blocks, some empty plots; taller towards the back
H = {}
for i in range(N):
    for j in range(N):
        r = rng.random()
        if r < .16: continue
        back = (2 * N - 2 - i - j) / (2 * N - 2)
        H[i, j] = round(rng.choice([.5, 1, 1, 1.5, 2, 3]) * (1 + 1.6 * back * (rng.random() < .45)) * 2) / 2

pr = lambda x, y, z: ((x - y) * C30, (x + y) * S30 - z)   # y down on the page; larger x + y is nearer
faces = []                                                  # (depth, kind, polygon)
for (i, j), h in H.items():
    top = [pr(i, j, h), pr(i + 1, j, h), pr(i + 1, j + 1, h), pr(i, j + 1, h)]
    right = [pr(i + 1, j, 0), pr(i + 1, j + 1, 0), pr(i + 1, j + 1, h), pr(i + 1, j, h)]    # x = i+1, faces +x
    left = [pr(i, j + 1, 0), pr(i + 1, j + 1, 0), pr(i + 1, j + 1, h), pr(i, j + 1, h)]     # y = j+1, faces +y
    faces.append((i + j, (i, j), [('top', Polygon(top)), ('right', Polygon(right)), ('left', Polygon(left))]))
faces.sort(key=lambda f: -f[0])                             # front to back

# fit into the sheet
allp = [p for _, _, fs in faces for _, pg in fs for p in pg.exterior.coords]
x0, x1 = min(p[0] for p in allp), max(p[0] for p in allp); y0, y1 = min(p[1] for p in allp), max(p[1] for p in allp)
BOX = (22, 30, 188, 250)
k = min((BOX[2] - BOX[0]) / (x1 - x0), (BOX[3] - BOX[1]) / (y1 - y0))
cx, cy = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2
from shapely import affinity
T = lambda g: affinity.translate(affinity.scale(g, k, k, origin=((x0 + x1) / 2, (y0 + y1) / 2)), cx - (x0 + x1) / 2, cy - (y0 + y1) / 2)

front = Polygon(); vis = {'top': [], 'right': [], 'left': []}
for _, _, fs in faces:
    col = []
    for kind, pg in fs:
        pg = T(pg)
        if pg.area < 1e-6: continue
        v = pg.difference(front)
        if not v.is_empty: vis[kind].append(v)
        col.append(pg)
    front = unary_union([front] + [c.buffer(.001) for c in col])

teal = [l for v in vis['left'] for l in hatch(v, MED, 90, INSET, .8)]
ang = math.degrees(math.atan2(S30, -C30))                  # the slope of the right faces' horizontal edges (along y)
red = [l for v in vis['right'] for l in hatch(v, DENSE, ang, INSET, .8)]
edges = []
for kind in vis:
    for v in vis[kind]:
        for pg in polys(v, .05):
            edges.append(list(pg.exterior.coords))
            edges += [list(r.coords) for r in pg.interiors]
edges = chain(dedup(edges, tol=.15, min_overlap=.6), tol=.08)
write_svg(pre + '-1-teal.svg', teal, '#1f8a8a', .35)
write_svg(pre + '-2-red.svg', red, '#c0392b', .35)
write_svg(pre + '-3-black.svg', edges, '#111111', .35)
