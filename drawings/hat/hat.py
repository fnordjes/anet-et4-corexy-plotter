"""Hat tiling: the 'einstein' of Smith, Myers, Kaplan and Goodman-Strauss (2023), one shape that covers the plane but
never periodically. Built with their substitution of four clusters (H, T, P, F) that group into larger copies of
themselves. About one hat in seven is a mirror image (red), always next to three orange ones of its cluster.
Every hat is hatched in folded strokes, turned with the hat. A4, 8 pens."""
from pathlib import Path
import math, sys
from shapely.geometry import Polygon, box
from shapely.ops import unary_union, linemerge
from shapely import set_precision, union_all
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hatchkit
from strokes import chain

W, H = 210, 297
INSET = 0.7                                   # hatching to outline, and outlines to the frame (mm)
UNIT = 4.3                                    # mm; a hat is about 5 units across
CENTRE = (0.0, 0.0)                           # shifts the window over the tiling (units)
PENS = [("1-black", "#1a1a1a"), ("2-violet", "#5b3a8c"), ("3-blue", "#1d4f9a"),
        ("4-light-blue", "#1fa3df"), ("5-green", "#1e8a47"), ("6-orange", "#ec6a24"),
        ("7-red", "#d41f2c"), ("8-pink", "#e0247a")]
BLACK, VIOLET, BLUE, LBLUE, GREEN, ORANGE, RED, PINK = range(8)
layers = {i: [] for i in range(8)}

# ---------- plane maps (a b c / d e f) ------------------------------------------------
R3 = math.sqrt(3) / 2
mul = lambda A, B: (A[0]*B[0]+A[1]*B[3], A[0]*B[1]+A[1]*B[4], A[0]*B[2]+A[1]*B[5]+A[2],
                    A[3]*B[0]+A[4]*B[3], A[3]*B[1]+A[4]*B[4], A[3]*B[2]+A[4]*B[5]+A[5])
app = lambda M, p: (M[0]*p[0]+M[1]*p[1]+M[2], M[3]*p[0]+M[4]*p[1]+M[5])
add = lambda p, q: (p[0]+q[0], p[1]+q[1])
sub = lambda p, q: (p[0]-q[0], p[1]-q[1])
rot = lambda t: (math.cos(t), -math.sin(t), 0, math.sin(t), math.cos(t), 0)
shift = lambda p: (1, 0, p[0], 0, 1, p[1])
about = lambda p, t: mul(shift(p), mul(rot(t), shift((-p[0], -p[1]))))


def match(p1, q1, p2, q2):
    """The similarity that takes p1 to p2 and q1 to q2."""
    a, b = complex(*sub(q1, p1)), complex(*sub(q2, p2)); k = b / a
    t = complex(*p2) - k * complex(*p1)
    return (k.real, -k.imag, t.real, k.imag, k.real, t.imag)


def meet(p1, q1, p2, q2):
    d = (q2[1]-p2[1])*(q1[0]-p1[0]) - (q2[0]-p2[0])*(q1[1]-p1[1])
    u = ((q2[0]-p2[0])*(p1[1]-p2[1]) - (q2[1]-p2[1])*(p1[0]-p2[0])) / d
    return (p1[0]+u*(q1[0]-p1[0]), p1[1]+u*(q1[1]-p1[1]))


# ---------- the hat and the four clusters ---------------------------------------------
hx = lambda x, y: (x + .5 * y, R3 * y)
HAT = [hx(*p) for p in ((0, 0), (-1, -1), (0, -2), (2, -2), (2, -1), (4, -2), (5, -1), (4, 0), (3, 0), (2, 2),
                        (0, 3), (0, 2), (-1, 2))]


class Cluster:
    """shape: outline used for matching; kids: (map, Cluster or hat label)"""
    def __init__(self, shape, kids): self.shape, self.kids = shape, kids

    def hats(self, M=(1, 0, 0, 0, 1, 0)):
        for T, k in self.kids:
            if isinstance(k, str): yield mul(M, T), k
            else: yield from k.hats(mul(M, T))


def first():
    h = [(0, 0), (4, 0), (4.5, R3), (2.5, 5*R3), (1.5, 5*R3), (-.5, R3)]
    half = (.5, 0, 0, 0, .5, 0)
    pf = [((.5, 0, 1.5, 0, .5, R3), "%s1"), (mul(shift((0, 2*R3)), mul((.5, R3, 0, -R3, .5, 0), half)), "%s2")]
    return {"H": Cluster(h, [(match(HAT[5], HAT[7], h[5], h[0]), "H"), (match(HAT[9], HAT[11], h[1], h[2]), "H"),
                             (match(HAT[5], HAT[7], h[3], h[4]), "H"),
                             (mul(shift((2.5, R3)), mul((-.5, -R3, 0, R3, -.5, 0), (.5, 0, 0, 0, -.5, 0))), "mirror")]),
            "T": Cluster([(0, 0), (3, 0), (1.5, 3*R3)], [((.5, 0, .5, 0, .5, R3), "T")]),
            "P": Cluster([(0, 0), (4, 0), (3, 2*R3), (-1, 2*R3)], [(m, k % "P") for m, k in pf]),
            "F": Cluster([(0, 0), (3, 0), (3.5, R3), (3, 2*R3), (-1, 2*R3)], [(m, k % "F") for m, k in pf])}


RULES = [("H",), (0, 0, "P", 2), (1, 0, "H", 2), (2, 0, "P", 2), (3, 0, "H", 2), (4, 4, "P", 2), (0, 4, "F", 3),
         (2, 4, "F", 3), (4, 1, 3, 2, "F", 0), (8, 3, "H", 0), (9, 2, "P", 0), (10, 2, "H", 0), (11, 4, "P", 2),
         (12, 0, "H", 2), (13, 0, "F", 3), (14, 2, "F", 1), (15, 3, "H", 4), (8, 2, "F", 1), (17, 3, "H", 0),
         (18, 2, "P", 0), (19, 2, "H", 2), (20, 4, "F", 3), (20, 0, "P", 2), (22, 0, "H", 2), (23, 4, "F", 3),
         (23, 0, "F", 3), (16, 0, "P", 2), (9, 4, 0, 2, "T", 2), (4, 0, "F", 3)]


def patch(c):
    kids = []
    corner = lambda k, i: app(kids[k][0], kids[k][1].shape[i % len(kids[k][1].shape)])
    for r in RULES:
        if len(r) == 1: kids.append(((1, 0, 0, 0, 1, 0), c[r[0]])); continue
        if len(r) == 4: P, Q, new, e = corner(r[0], r[1] + 1), corner(r[0], r[1]), c[r[2]], r[3]
        else: P, Q, new, e = corner(r[2], r[3]), corner(r[0], r[1]), c[r[4]], r[5]
        kids.append((match(new.shape[e], new.shape[(e + 1) % len(new.shape)], P, Q), new))
    return kids, corner


def grow(c):
    """The next larger H, T, P, F, cut out of one patch."""
    kids, at = patch(c); sixth = rot(-math.pi / 3)
    b1, b2, p72, p252 = at(8, 2), at(21, 2), at(7, 2), at(25, 2)
    llc = meet(b1, app(about(b1, -2 * math.pi / 3), b2), at(6, 2), p72)
    w = app(sixth, sub(at(6, 2), llc)); h = [llc, b1, add(b1, w), at(14, 2)]
    w = app(sixth, w); h += [sub(h[3], w), at(6, 2)]
    a, b = h[2], add(h[1], sub(h[4], h[5]))
    pick = lambda shape, ids: Cluster(shape, [kids[i] for i in ids])
    return {"H": pick(h, (0, 9, 16, 27, 26, 6, 1, 8, 10, 15)),
            "P": pick([p72, add(p72, sub(b1, llc)), b1, llc], (7, 2, 3, 4, 28)),
            "F": pick([b2, at(24, 2), at(25, 0), p252, add(p252, sub(llc, b1))], (21, 20, 22, 23, 24, 25)),
            "T": pick([b, app(about(b, -math.pi / 3), a), a], (11,))}


clusters = first()
for _ in range(3):
    clusters = grow(clusters)
hats = list(clusters["H"].hats())

# ---------- place it on the sheet -------------------------------------------------------
FRAME = box(12, 12, W - 12, H - 12)
pts = [app(M, (0, 0)) for M, _ in hats]
mid = (sum(p[0] for p in pts) / len(pts) + CENTRE[0], sum(p[1] for p in pts) / len(pts) + CENTRE[1])
SCALE = 2 * UNIT                              # the clusters hold the hats at half size
scr = lambda p: (W / 2 + SCALE * (p[0] - mid[0]), H / 2 + SCALE * (p[1] - mid[1]))
tiles = []                                    # (label, polygon, turn in degrees)
for M, label in hats:
    c = scr(app(M, HAT[0]))
    if -40 < c[0] < W + 40 and -40 < c[1] < H + 40:
        pg = Polygon([scr(app(M, p)) for p in HAT])
        if pg.intersects(FRAME): tiles.append((label, pg, math.degrees(math.atan2(M[3], M[0]))))
area = sum(p.area for _, p, _ in tiles); cover = unary_union([p.buffer(1e-6) for _, p, _ in tiles])
overlap = area - cover.area
hole = FRAME.difference(cover).area
print(f"{len(tiles)} hats in the frame, {sum(l == 'mirror' for l, *_ in tiles)} mirrored; "
      f"overlap {abs(overlap):.4f} mm2, uncovered {hole:.4f} mm2")
assert abs(overlap) < 0.1 and hole < 0.01, "not a tiling"

# ---------- pens --------------------------------------------------------------------------
# spacing in mm; the lines run along one of the hat's own edges
SHADE = {"mirror": (RED, 0.9), "H": (ORANGE, 1.4), "T": (VIOLET, 1.2), "P1": (GREEN, 1.6), "P2": (GREEN, 1.6),
         "F1": (LBLUE, 1.6), "F2": (BLUE, 1.6)}
for label, pg, turn in tiles:
    pen, sp = SHADE[label]
    layers[pen] += hatchkit.hatch(pg.intersection(FRAME), sp, turn, INSET)
edges = union_all([set_precision(p.intersection(FRAME).boundary, 1e-3) for _, p, _ in tiles], grid_size=1e-3)
edges = linemerge(edges.difference(FRAME.boundary.buffer(INSET)))
layers[BLACK] += chain([list(g.coords) for g in edges.geoms])
for inset in (12, 10.2):
    layers[PINK].append([(inset, inset), (W - inset, inset), (W - inset, H - inset), (inset, H - inset), (inset, inset)])


# ---------- output ------------------------------------------------------------------
def order(paths):
    out, cur, rest = [], (0, 0), paths[:]
    while rest:
        bi, rev, best = 0, False, 1e18
        for i, p in enumerate(rest):
            for r, e in ((False, p[0]), (True, p[-1])):
                d = (e[0] - cur[0]) ** 2 + (e[1] - cur[1]) ** 2
                if d < best:
                    best, bi, rev = d, i, r
        p = rest.pop(bi); p = p[::-1] if rev else p
        out.append(p); cur = p[-1]
    return out


parts = []
for i, (name, col) in enumerate(PENS):
    paths = order(layers[i])
    body = "\n    ".join('<path d="M' + "L".join(f"{x:.2f},{y:.2f}" for x, y in p) + '"/>' for p in paths)
    parts.append(f'  <g inkscape:groupmode="layer" inkscape:label="{name}" stroke="{col}" fill="none" '
                 f'stroke-width="0.5" stroke-linecap="round" stroke-linejoin="round">\n    {body}\n  </g>')
    L = sum(math.dist(p[k], p[k + 1]) for p in paths for k in range(len(p) - 1))
    print(f"{name:13s} {len(paths):5d} paths {L/1000:6.1f} m")
open(Path(__file__).with_name("hat-source.svg"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" '
    'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="210mm" height="297mm" '
    'viewBox="0 0 210 297">\n' + "\n".join(parts) + "\n</svg>\n")
