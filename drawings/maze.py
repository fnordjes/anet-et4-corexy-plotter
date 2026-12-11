"""Maze: a circular (theta) maze. Rings around a centre cell; a ring is split into more cells whenever its cells would
get wider than they are deep, so the corridors stay about equally wide. A random depth-first walk carves a perfect
maze (exactly one route between any two cells), entered from the outer edge, the goal in the centre. Walls that meet
are joined into long strokes (strokes.chain), so the pen lifts rarely.

Usage: python maze.py seed out-prefix [rings]
Writes out-prefix-1-walls.svg and out-prefix-3-solution.svg (the route, optional, for a second pen).
"""
import sys, math, random
from strokes import chain

seed, pre = int(sys.argv[1]), sys.argv[2]; RINGS = int(sys.argv[3]) if len(sys.argv) > 3 else 15
CX, CY, R = 105, 140, 92                                  # centre and outer radius, mm
W = R / (RINGS + 1)                                       # ring depth (corridor width)
rnd = random.Random(seed)

n = [1]                                                   # cells per ring; ring 0 is the centre
for k in range(1, RINGS + 1):
    m = n[-1] if k > 1 else 6
    while 2 * math.pi * (k + .5) * W / m > 1.6 * W: m *= 2
    n.append(m)

def nbrs(k, i):
    out = []
    if k == 0: return [(1, j) for j in range(n[1])]
    out += [(k, (i - 1) % n[k]), (k, (i + 1) % n[k])]
    out.append((0, 0) if k == 1 else (k - 1, i * n[k - 1] // n[k]))
    if k < RINGS:
        f = n[k + 1] // n[k]; out += [(k + 1, i * f + j) for j in range(f)]
    return out

links = set(); seen = {(RINGS, 0)}; stack = [(RINGS, 0)]          # carve from the entrance cell
while stack:
    c = stack[-1]; free = [d for d in nbrs(*c) if d not in seen]
    if not free: stack.pop(); continue
    d = rnd.choice(free); links.add(frozenset((c, d))); seen.add(d); stack.append(d)
linked = lambda a, b: frozenset((a, b)) in links

P = lambda r, a: (round(CX + r * math.cos(a), 3), round(CY + r * math.sin(a), 3))
def arc(r, a0, a1):
    s = max(1, math.ceil(abs(a1 - a0) * r / 1.2)); return [P(r, a0 + (a1 - a0) * t / s) for t in range(s + 1)]
ang = lambda k, i: 2 * math.pi * i / n[k] - math.pi / 2  # cell i of ring k starts here (0 = up)

walls = []
for k in range(1, RINGS + 1):
    for i in range(n[k]):
        a0, a1 = ang(k, i), ang(k, i + 1)
        if not linked((k, i), (k, (i + 1) % n[k])): walls.append([P(k * W, a1), P((k + 1) * W, a1)])   # radial wall
        inner = (0, 0) if k == 1 else (k - 1, i * n[k - 1] // n[k])
        if not linked((k, i), inner): walls.append(arc(k * W, a0, a1))                                  # inner arc
        if k == RINGS and i != 0: walls.append(arc((k + 1) * W, a0, a1))                                 # outer rim
# each arc is a polyline: split into segments so chain can join at every shared point, then join
segs = [[l[j], l[j + 1]] for l in walls for j in range(len(l) - 1)]
strokes = chain(segs, tol=.01)

# the route: from outside the entrance to the centre, through cell middles
prev = {(RINGS, 0): None}; q = [(RINGS, 0)]
for c in q:
    for d in nbrs(*c):
        if d not in prev and linked(c, d): prev[d] = c; q.append(d)
path = []; c = (0, 0)
while c: path.append(c); c = prev[c]
path.reverse()
# the route: doorway to doorway, so it never doubles back. A doorway between ring neighbours sits on their shared
# radial wall at mid depth; one between rings sits on the boundary arc at the outer cell's middle angle. Inside a cell
# the line goes from its entry doorway to mid depth, along the arc to the exit's angle, and out to the exit doorway.
wrap = lambda d: (d + math.pi) % (2 * math.pi) - math.pi
cmid = lambda k, i: (ang(k, i) + ang(k, i + 1)) / 2
def door(c, d):                                           # (radius, angle) of the opening between cells c and d
    (k, i), (m, j) = c, d
    if k == m:                                            # ring neighbours: the radial wall they share
        edge = ang(k, i + 1) if (i + 1) % n[k] == j else ang(k, i)
        return (k + .5) * W, edge
    o = c if k > m else d                                 # between rings: the outer cell's middle angle
    return max(k, m) * W, cmid(*o)
doors = [((RINGS + 1) * W, cmid(RINGS, 0))] + [door(c, d) for c, d in zip(path, path[1:])]
route = [P((RINGS + 1.6) * W, cmid(RINGS, 0))]
for (k, i), (re, ae), x in zip(path, doors, doors[1:] + [None]):
    if k == 0: route += [P(re, ae), (CX, CY)]; break      # into the centre
    rm = (k + .5) * W; ax = x[1]
    route += [P(re, ae), P(rm, ae)] + arc(rm, ae, ae + wrap(ax - ae)) + [P(*x)]
route = [p for j, p in enumerate(route) if j == 0 or math.dist(p, route[j - 1]) > 1e-6]
# round the corners: resample the route every 0.25 mm and smooth it (Gaussian, SMOOTH mm), ends kept in place; the
# result is checked against the walls below
SMOOTH = 2.2
def smooth(pts, sigma, step=.25):
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    from shapely.geometry import LineString
    l = LineString(pts); d = np.linspace(0, l.length, max(2, int(l.length / step)))
    xy = np.array([l.interpolate(t).coords[0] for t in d])
    sm = np.stack([gaussian_filter1d(xy[:, j], sigma / step, mode='nearest') for j in (0, 1)], 1)
    sm[0], sm[-1] = xy[0], xy[-1]
    return list(map(tuple, np.array(LineString(sm).simplify(.03).coords)))
route = smooth(route, SMOOTH)
# check: no segment runs back over the one before it
back = sum(1 for p, q, r in zip(route, route[1:], route[2:])
           if math.dist(p, q) > 1e-6 and math.dist(q, r) > 1e-6 and
           ((q[0] - p[0]) * (r[0] - q[0]) + (q[1] - p[1]) * (r[1] - q[1])) / (math.dist(p, q) * math.dist(q, r)) < -.99)
from shapely.geometry import LineString, MultiLineString
gap = LineString(route).distance(MultiLineString(strokes))
print('route points', len(route), 'reversals', back, 'closest to a wall', round(gap, 2), 'mm (centre to centre)')

def svg(lines, colour, width, path):
    open(path, 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
        f'<g fill="none" stroke="{colour}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round">' +
        ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in lines) + '</g></svg>')
svg(strokes, '#111111', 1.3, pre + '-1-walls.svg'); svg([route], '#c0392b', 1.3, pre + '-3-solution.svg')
print('rings', RINGS, 'cells per ring', n, 'corridor', round(W, 1), 'mm, strokes', len(strokes), 'route cells', len(path))
