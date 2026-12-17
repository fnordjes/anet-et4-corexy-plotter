"""Ringed: a ringed planet for white pens on dark (blue) A4. White is light: the planet is drawn with its circles of
latitude in the 2 mm white pen, all of them where the sun is strong, every second one in half light, every fourth
near the terminator, none on the night side. The rings, the lit limb and the stars are the 1 mm white pen; the
rings break behind the planet, and the planet breaks behind the front of the rings.

Usage: python ringed.py out-prefix      writes <out-prefix>-1-white2.svg (2 mm pen) and -2-white1.svg (1 mm pen)
"""
import math, random, sys
import numpy as np
from shapely.geometry import Point, Polygon, LineString, box
from hatchkit import runs, write_svg

pre = sys.argv[1]
rng = random.Random(7)
CX, CY, R = 104.0, 126.0, 40.0                            # planet centre on the sheet (y down) and radius, mm
unit = lambda v: v / np.linalg.norm(v)
roll, open_ = math.radians(-20), .30                     # ring tilt on the page; ring ellipse minor/major
Nr = np.array([0, math.sqrt(1 - open_ ** 2), open_])     # ring-plane normal (x right, y up, z to the viewer)
rot = np.array([[math.cos(roll), -math.sin(roll), 0], [math.sin(roll), math.cos(roll), 0], [0, 0, 1]])
N = rot @ Nr; E1 = unit(np.cross(N, [0, 0, 1.])); E2 = np.cross(N, E1)
L = unit(np.array([-.45, .40, .80]))                     # towards the sun: upper left, mostly in front
BASE = 3.0                                               # spacing of all circles, mm (2 mm pen)
LEVELS = lambda k: (-.05 if k % 4 == 0 else .2 if k % 4 == 2 else .5)   # a circle shows where lum > this
RINGS = [(1.32, 1.72), (1.82, 2.12)]                     # ring bands, in planet radii (a gap between them)
RSP = 2.1                                                 # ring line spacing, mm (1 mm pen)
GAP = 1.6                                                 # mm of dark paper where one thing passes behind another

page = lambda p: (CX + p[0], CY - p[1])
def ellipse(rho, n=720):
    t = np.linspace(0, 2 * math.pi, n)
    return rho * (np.cos(t)[:, None] * E1 + np.sin(t)[:, None] * E2)

# the front halves of the ring bands, as page polygons: they hide the planet
front = Polygon()
for a, b in RINGS:
    outer, inner = Polygon([page(p) for p in ellipse(b * R)]), Polygon([page(p) for p in ellipse(a * R)])
    half = ellipse(b * R * 1.2, 4)                       # E1 axis splits front (z > 0) from back
    s = np.sign(E2[2])
    hp = Polygon([page(1.3 * b * R * (E1 * u + s * E2 * v)) for u, v in ((-1, 0), (1, 0), (1, 1), (-1, 1))])
    front = front.union(outer.difference(inner).intersection(hp))
front_gap = front.buffer(GAP)

# planet: circles of latitude about the ring-plane normal
W2 = []
hs = np.arange(-R + BASE / 2, R, BASE / math.hypot(N[0], N[1]))
for k, h in enumerate(hs):
    rr = math.sqrt(max(R * R - h * h, 0))
    pts = h * N + ellipse(rr, 900)
    nrm = pts / R
    ok = (nrm[:, 2] > .02) & (nrm @ L > LEVELS(k))
    for run in runs(list(range(len(pts))), lambda i: ok[i]):
        line = LineString([page(pts[i]) for i in run]).difference(front_gap)
        for g in getattr(line, 'geoms', [line]):
            if g.length > 2: W2.append(list(g.coords))

# rings: each line breaks behind the planet
W1 = []
for a, b in RINGS:
    n = int((b - a) * R / RSP) + 1
    for rho in np.linspace(a * R + .6, b * R - .6, n):
        pts = ellipse(rho, 1400)
        d2 = np.hypot(pts[:, 0], pts[:, 1])
        behind = (pts[:, 2] < 0) & (d2 < R + GAP)
        ok = ~behind
        for run in runs(list(range(len(pts))), lambda i: ok[i]):
            if len(run) > 3: W1.append([page(pts[i]) for i in run])
# the lit limb, where it is not behind the rings
t = np.linspace(0, 2 * math.pi, 900); limb = np.stack([np.cos(t), np.sin(t), 0 * t], 1)
ok = limb @ L > .05
for run in runs(list(range(len(t))), lambda i: ok[i]):
    line = LineString([page(R * limb[i]) for i in run]).difference(front_gap)
    for g in getattr(line, 'geoms', [line]):
        if g.length > 2: W1.append(list(g.coords))

# stars: dots and a few small crosses, clear of the planet and rings
keep_out = Polygon([page(p) for p in ellipse(RINGS[-1][1] * R + 6)]).union(Point(CX, CY).buffer(R + 8))
SKY = box(16, 18, 194, 262); stars = []
while len(stars) < 52:
    p = (rng.uniform(SKY.bounds[0], SKY.bounds[2]), rng.uniform(SKY.bounds[1], SKY.bounds[3]))
    if keep_out.contains(Point(p)) or any(math.dist(p, q) < 9 for q in stars): continue
    stars.append(p)
for i, (x, y) in enumerate(stars):
    if i % 9 == 0: W1 += [[(x - 1.8, y), (x + 1.8, y)], [(x, y - 1.8), (x, y + 1.8)]]
    else:                                                # a tiny circle: a round dot with the 1 mm pen
        r = .35 if i % 3 else .75
        W1.append([(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)])

write_svg(pre + '-1-white2.svg', W2, '#ffffff', 2.0)
write_svg(pre + '-2-white1.svg', W1, '#ffffff', 1.0)
