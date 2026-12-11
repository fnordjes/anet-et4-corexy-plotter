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
mid = lambda k, i: (0 if k == 0 else (k + .5) * W, (ang(k, i) + ang(k, i + 1)) / 2 if k else None)
route = [P((RINGS + 1.6) * W, mid(RINGS, 0)[1])]
wrap = lambda d: (d + math.pi) % (2 * math.pi) - math.pi
for (k, i), nxt in zip(path, path[1:]):
    r, a = mid(k, i)
    if nxt == (0, 0): route += [P(r, a), (CX, CY)]; break
    rb, b = mid(*nxt)
    if nxt[0] == k: route += arc(r, a, a + wrap(b - a))                     # along the ring
    elif nxt[0] < k: route += [P(r, a), P(rb, a)]                          # inwards at this angle (inside the parent)
    else: route += arc(r, a, a + wrap(b - a)) + [P(rb, b)]                # round to the child's angle, then outwards
route = [p for j, p in enumerate(route) if j == 0 or p != route[j - 1]]

def svg(lines, colour, width, path):
    open(path, 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
        f'<g fill="none" stroke="{colour}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round">' +
        ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in lines) + '</g></svg>')
svg(strokes, '#111111', 1.3, pre + '-1-walls.svg'); svg([route], '#c0392b', 1.3, pre + '-3-solution.svg')
print('rings', RINGS, 'cells per ring', n, 'corridor', round(W, 1), 'mm, strokes', len(strokes), 'route cells', len(path))
