"""Spectre tiling (Smith, Myers, Kaplan, Goodman-Strauss, 2023): like the hat one shape that never repeats, but
without any mirror images; its curved edges make a mirrored copy impossible to fit in. Built with their substitution
of nine clusters. Each direction a spectre can face has its own pen; the odd ones, turned by 30 degrees against all
the others, are red. Every spectre is filled by a line that spirals inwards along its outline. A4, 8 pens."""
from pathlib import Path
import math, sys
from shapely.geometry import LineString, Polygon, box
from shapely.ops import substring
from shapely.ops import unary_union, linemerge
from shapely import set_precision, union_all
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hatchkit import polys
from strokes import chain

W, H = 210, 297
INSET = 0.7                                   # spiral to outline, and outlines to the frame (mm)
UNIT = 7.6                                    # edge length of a spectre (mm)
CURVE = 0.13                                  # how far the edges swing out (edge lengths); 0 = straight
PENS = [("1-black", "#1a1a1a"), ("2-violet", "#5b3a8c"), ("3-blue", "#1d4f9a"),
        ("4-light-blue", "#1fa3df"), ("5-green", "#1e8a47"), ("6-orange", "#ec6a24"),
        ("7-red", "#d41f2c"), ("8-pink", "#e0247a")]
BLACK, VIOLET, BLUE, LBLUE, GREEN, ORANGE, RED, PINK = range(8)
layers = {i: [] for i in range(8)}

# ---------- plane maps (a b c / d e f) ------------------------------------------------
mul = lambda A, B: (A[0]*B[0]+A[1]*B[3], A[0]*B[1]+A[1]*B[4], A[0]*B[2]+A[1]*B[5]+A[2],
                    A[3]*B[0]+A[4]*B[3], A[3]*B[1]+A[4]*B[4], A[3]*B[2]+A[4]*B[5]+A[5])
app = lambda M, p: (M[0]*p[0]+M[1]*p[1]+M[2], M[3]*p[0]+M[4]*p[1]+M[5])
rot = lambda deg: (math.cos(math.radians(deg)), -math.sin(math.radians(deg)), 0,
                   math.sin(math.radians(deg)), math.cos(math.radians(deg)), 0)
shift = lambda p: (1, 0, p[0], 0, 1, p[1])
ID = (1, 0, 0, 0, 1, 0)

# ---------- the spectre: 14 equal edges ------------------------------------------------
R3 = math.sqrt(3) / 2
CORNERS = [(0, 0), (1, 0), (1.5, -R3), (1.5+R3, .5-R3), (1.5+R3, 1.5-R3), (2.5+R3, 1.5-R3), (3+R3, 1.5), (3, 2),
           (3-R3, 1.5), (2.5-R3, 1.5+R3), (1.5-R3, 1.5+R3), (.5-R3, 1.5+R3), (-R3, 1.5), (0, 1)]


def outline(n=12):
    """Every edge is the same S curve; turned by 180 degrees it is itself, so neighbours fit."""
    out = []
    for (x0, y0), (x1, y1) in zip(CORNERS, CORNERS[1:] + CORNERS[:1]):
        for k in range(n):
            t = k / n; s = CURVE * math.sin(2 * math.pi * t)
            out.append((x0 + t * (x1 - x0) - s * (y1 - y0), y0 + t * (y1 - y0) + s * (x1 - x0)))
    return out


SPECTRE = outline()

# ---------- substitution: clusters are (four key points, [(map, cluster)] or None for a single spectre) ---------
RULES = {"Gamma": "Pi Delta - Theta Sigma Xi Phi Gamma", "Delta": "Xi Delta Xi Phi Sigma Pi Phi Gamma",
         "Theta": "Psi Delta Pi Phi Sigma Pi Phi Gamma", "Lambda": "Psi Delta Xi Phi Sigma Pi Phi Gamma",
         "Xi": "Psi Delta Pi Phi Sigma Psi Phi Gamma", "Pi": "Psi Delta Xi Phi Sigma Psi Phi Gamma",
         "Sigma": "Xi Delta Xi Phi Sigma Pi Lambda Gamma", "Phi": "Psi Delta Psi Phi Sigma Pi Phi Gamma",
         "Psi": "Psi Delta Psi Phi Sigma Psi Phi Gamma"}


def grow(quad, tiles):
    maps, total = [ID], 0
    for turn, a, b in ((60, 3, 1), (0, 2, 0), (60, 3, 1), (60, 3, 1), (0, 2, 0), (60, 3, 1), (-120, 3, 3)):
        total += turn
        p, q = app(rot(total), quad[b]), app(maps[-1], quad[a])
        maps.append(mul(shift((q[0] - p[0], q[1] - p[1])), rot(total)))
    maps = [mul((-1, 0, 0, 0, 1, 0), m) for m in maps]          # every generation is mirrored as a whole
    new = {name: [(m, tiles[k]) for m, k in zip(maps, rule.split()) if k != "-"] for name, rule in RULES.items()}
    return [app(maps[6], quad[2]), app(maps[5], quad[1]), app(maps[3], quad[2]), app(maps[0], quad[1])], new


def spectres(M, cluster):
    for m, k in cluster:
        if isinstance(k, str): yield mul(M, m), k
        else: yield from spectres(mul(M, m), k)


quad = [CORNERS[i] for i in (3, 5, 7, 11)]
tiles = {name: [(ID, "even")] for name in RULES}
tiles["Gamma"] = [(ID, "even"), (mul(shift(CORNERS[8]), rot(30)), "odd")]      # a pair of spectres, the "mystic"
for _ in range(4):
    quad, tiles = grow(quad, tiles)
found = list(spectres(ID, tiles["Delta"]))

# ---------- place it on the sheet -------------------------------------------------------
FRAME = box(12, 12, W - 12, H - 12)
pts = [app(M, (1.5, 1)) for M, _ in found]
mid = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
scr = lambda p: (W / 2 + UNIT * (p[0] - mid[0]), H / 2 + UNIT * (p[1] - mid[1]))
shown = []                                    # (label, polygon, turn in degrees)
for M, label in found:
    c = scr(app(M, (1.5, 1)))
    if -40 < c[0] < W + 40 and -40 < c[1] < H + 40:
        pg = Polygon([scr(app(M, p)) for p in SPECTRE])
        assert M[0] * M[4] - M[1] * M[3] > 0, "a mirrored spectre"
        if pg.intersects(FRAME): shown.append((label, pg, round(math.degrees(math.atan2(M[3], M[0]))) % 360))
cover = unary_union([p.buffer(1e-6) for _, p, _ in shown])
overlap, hole = abs(sum(p.area for _, p, _ in shown) - cover.area), FRAME.difference(cover).area
print(f"{len(shown)} spectres in the frame, {sum(l == 'odd' for l, *_ in shown)} odd; "
      f"overlap {overlap:.4f} mm2, uncovered {hole:.4f} mm2; directions {sorted({t for *_, t in shown})}")
assert overlap < 0.1 and hole < 0.01, "not a tiling"

# ---------- filling -----------------------------------------------------------------------
def spiral(region, sp):
    """Rings sp apart, parallel to the outline, joined into one inward stroke; a new stroke starts only where the
    rings split into two islands."""
    strokes = []

    def ring(pg, stroke, back):
        line = LineString(pg.exterior.coords)
        if stroke:                             # start at the point nearest to where the last ring stopped
            a = line.project(back)
            line = LineString([*substring(line, a, line.length).coords, *list(substring(line, 0, a).coords)[1:]])
        if line.length > 4 * sp:               # stop one spacing early and step inwards from there
            line = substring(line, 0, line.length - sp)
        stroke += [c for c in line.coords if not stroke or math.dist(c, stroke[-1]) > 1e-6]
        end = line.interpolate(line.length)
        inner = sorted(polys(pg.buffer(-sp), 0.4), key=lambda q: q.exterior.distance(end))
        for i, q in enumerate(inner):
            if i == 0 and q.exterior.distance(end) < 1.8 * sp: ring(q, stroke, end)
            else:
                strokes.append([]); ring(q, strokes[-1], None)

    for pg in polys(region.buffer(-INSET), 0.4):
        strokes.append([]); ring(pg, strokes[-1], None)
    return [list(LineString(s).simplify(0.02).coords) for s in strokes]


# ---------- pens --------------------------------------------------------------------------
even = sorted({t for l, _, t in shown if l == "even"})
assert len(even) <= 6
WHEEL = [LBLUE, BLUE, VIOLET, PINK, ORANGE, GREEN]     # neighbouring directions have neighbouring colours
for label, pg, turn in shown:
    pen, sp = (RED, 0.95) if label == "odd" else (WHEEL[even.index(turn)], 1.5)
    layers[pen] += spiral(pg.intersection(FRAME), sp)
edges = union_all([set_precision(p.intersection(FRAME).boundary, 1e-3) for _, p, _ in shown], grid_size=1e-3)
edges = linemerge(edges.difference(FRAME.boundary.buffer(INSET)))
layers[BLACK] += chain([list(g.coords) for g in edges.geoms])
for inset in (12, 10.2):
    layers[BLACK].append([(inset, inset), (W - inset, inset), (W - inset, H - inset), (inset, H - inset), (inset, inset)])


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
open(Path(__file__).with_name("spectre-source.svg"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" '
    'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="210mm" height="297mm" '
    'viewBox="0 0 210 297">\n' + "\n".join(parts) + "\n</svg>\n")
