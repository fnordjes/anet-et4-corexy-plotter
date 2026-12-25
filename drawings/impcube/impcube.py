"""Escher-style impossible cube: a frame of small cubes where one back beam
passes in FRONT of a front beam. Same hatch-shading style, A4, 8 pens."""
from pathlib import Path
import math, sys
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union, linemerge

W, H = 210, 297
PENS = [("1-black", "#1a1a1a"), ("2-violet", "#5b3a8c"), ("3-blue", "#1d4f9a"),
        ("4-light-blue", "#1fa3df"), ("5-green", "#1e8a47"), ("6-orange", "#ec6a24"),
        ("7-red", "#d41f2c"), ("8-pink", "#e0247a")]
BLACK, VIOLET, BLUE, LBLUE, GREEN, ORANGE, RED, PINK = range(8)
layers = {i: [] for i in range(8)}

# ---------- camera: orthographic, generic (not isometric) ---------------------
V = (1.0, 0.62, 0.78)                         # towards the viewer
n = math.sqrt(sum(c * c for c in V)); V = tuple(c / n for c in V)
RIGHT = (-V[1], V[0], 0.0); n = math.hypot(*RIGHT); RIGHT = tuple(c / n for c in RIGHT)
UP = (V[1] * RIGHT[2] - V[2] * RIGHT[1], V[2] * RIGHT[0] - V[0] * RIGHT[2], V[0] * RIGHT[1] - V[1] * RIGHT[0])
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
proj = lambda p: (dot(p, RIGHT), -dot(p, UP))


def faces3d(x, y, z):
    return {"top":   [(x, y, z + 1), (x + 1, y, z + 1), (x + 1, y + 1, z + 1), (x, y + 1, z + 1)],
            "xface": [(x + 1, y, z), (x + 1, y + 1, z), (x + 1, y + 1, z + 1), (x + 1, y, z + 1)],
            "yface": [(x, y + 1, z), (x + 1, y + 1, z), (x + 1, y + 1, z + 1), (x, y + 1, z + 1)]}


# ---------- the frame: 12 beams of cubes --------------------------------------
N = 12
cubes = {}
for x in range(N + 1):
    for y in range(N + 1):
        for z in range(N + 1):
            ends = [c in (0, N) for c in (x, y, z)]
            if sum(ends) >= 2:
                if sum(ends) == 3:
                    beam = "corner"
                else:
                    ax = ends.index(False)
                    beam = (ax,) + tuple(c for i, c in enumerate((x, y, z)) if i != ax)
                cubes[(x, y, z)] = beam

raw = [proj(p) for c in cubes for f in faces3d(*c).values() for p in f]
minx, maxx = min(p[0] for p in raw), max(p[0] for p in raw)
miny, maxy = min(p[1] for p in raw), max(p[1] for p in raw)
S = min(170 / (maxx - minx), 200 / (maxy - miny))
OX, OY = W / 2 - S * (minx + maxx) / 2, 148 - S * (miny + maxy) / 2
scr = lambda p: (OX + S * proj(p)[0], OY + S * proj(p)[1])

info = []
for c, beam in cubes.items():
    fs = {k: Polygon([scr(p) for p in v]) for k, v in faces3d(*c).items()}
    info.append((c, beam, fs, unary_union(list(fs.values())), dot((c[0] + .5, c[1] + .5, c[2] + .5), V)))

# beams overlapping in the picture without sharing a corner = crossing candidates
beams = sorted({b for _, b, *_ in info if b != "corner"})
beam_poly = {b: unary_union([i[3] for i in info if i[1] == b]) for b in beams}
cross = []
for i, a in enumerate(beams):
    for b in beams[i + 1:]:
        if beam_poly[a].intersection(beam_poly[b]).area > 1:
            cross.append((a, b))
if "--list" in sys.argv:
    for k, (a, b) in enumerate(cross):
        print(k, a, b, round(beam_poly[a].intersection(beam_poly[b]).area))
    sys.exit()
FLIP = cross[int(sys.argv[1]) if len(sys.argv) > 1 else 12]   # 12 = back vertical beam over top front beam


def in_front(a, b):
    if {a[1], b[1]} == set(FLIP):
        return a[4] < b[4]                     # the lie
    return a[4] > b[4]


visible = []
for b in info:
    occ = unary_union([a[3] for a in info if a is not b and in_front(a, b) and a[3].intersects(b[3])])
    for fname, poly in b[2].items():
        v = poly.difference(occ) if not occ.is_empty else poly
        if v.area > 0.05:
            visible.append((fname, v))
silhouette = unary_union([i[3] for i in info])


# ---------- drawing helpers -----------------------------------------------------
def hatch(geom, angle_deg, spacing):
    if geom.is_empty:
        return []
    a = math.radians(angle_deg)
    d, nn = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    x0, y0, x1, y1 = geom.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R = math.hypot(x1 - x0, y1 - y0) / 2 + 1
    out, k, t = [], 0, -R
    while t <= R:
        px, py = cx + nn[0] * t, cy + nn[1] * t
        seg = geom.intersection(LineString([(px - d[0] * R, py - d[1] * R), (px + d[0] * R, py + d[1] * R)]))
        parts = [seg] if seg.geom_type == "LineString" else list(getattr(seg, "geoms", []))
        parts = [list(p.coords) for p in parts if p.geom_type == "LineString" and p.length > 0.3]
        if k % 2:
            parts = [p[::-1] for p in parts[::-1]]
        out += parts
        t += spacing; k += 1
    return out


def outline(polys):
    lines = unary_union([p.boundary for p in polys])
    merged = linemerge(lines) if lines.geom_type != "LineString" else lines
    gs = [merged] if merged.geom_type == "LineString" else list(merged.geoms)
    return [list(g.coords) for g in gs if g.length > 0.2]


def edge_angle(axis):
    p0, p1 = scr((0, 0, 0)), scr(tuple(1 if i == axis else 0 for i in range(3)))
    return math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))


# each face hatched parallel to one of its own edges
SHADE = {"top": (LBLUE, edge_angle(0), 1.7), "yface": (BLUE, edge_angle(2), 1.05),
         "xface": (VIOLET, edge_angle(1), 0.8)}
for fname, poly in visible:
    pen, ang, sp = SHADE[fname]
    layers[pen] += hatch(poly.buffer(-0.45), ang, sp)
layers[BLACK] += outline([p for _, p in visible])

# ---------- background: Escher-ish rhombille stars radiating from the middle -----
FRAME = box(12, 12, W - 12, H - 12)
keep_out = silhouette.buffer(2.2)
free = FRAME.difference(keep_out)
free = unary_union([g for g in getattr(free, "geoms", [free]) if g.area > 120])  # skip slivers
C30 = math.cos(math.pi / 6)
s2 = 7.0
iso = lambda p: (W / 2 + s2 * (p[0] - p[1]) * C30, H / 2 + s2 * ((p[0] + p[1]) * .5 - p[2]))
bg = []
for a in range(-40, 41):
    for b in range(-40, 41):
        c = -(a + b)
        cx, cy = iso((a, b, c))
        if not (-15 < cx < W + 15 and -15 < cy < H + 15):
            continue
        for fname, pts in faces3d(a, b, c).items():
            poly = Polygon([iso(p) for p in pts]).intersection(free)
            if poly.area > 0.3:
                bg.append((fname, poly, math.hypot(cx - W / 2, cy - H / 2)))
for fname, poly, r in bg:
    # concentric bands: which face gets hatched rotates every ring -> blocks seem to flip
    ring = int(r / 22) % 3
    if fname == ("top", "xface", "yface")[ring]:
        layers[ORANGE] += hatch(poly.buffer(-0.4), 90, 1.3)
    elif fname == ("xface", "yface", "top")[ring]:
        layers[PINK] += hatch(poly.buffer(-0.4), 30, 1.7)
layers[GREEN] += outline([p for _, p, _ in bg])
for inset in (12, 10.2):
    layers[RED].append([(inset, inset), (W - inset, inset), (W - inset, H - inset), (inset, H - inset), (inset, inset)])


# ---------- output ------------------------------------------------------------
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
open(Path(__file__).with_name("impcube-source.svg"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" '
    'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="210mm" height="297mm" '
    'viewBox="0 0 210 297">\n' + "\n".join(parts) + "\n</svg>\n")
