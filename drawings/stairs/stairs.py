"""Penrose stairs (Escher, 'Ascending and Descending'): 28 steps, always upwards,
yet back at the start. Hatch-shaded like the triangle & cube, new colours. A4."""
from pathlib import Path
import math
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union, linemerge

W, H = 210, 297
C30 = math.cos(math.pi / 6)
PENS = [("1-black", "#1a1a1a"), ("2-violet", "#5b3a8c"), ("3-blue", "#1d4f9a"),
        ("4-light-blue", "#1fa3df"), ("5-green", "#1e8a47"), ("6-orange", "#ec6a24"),
        ("7-red", "#d41f2c"), ("8-pink", "#e0247a")]
BLACK, VIOLET, BLUE, LBLUE, GREEN, ORANGE, RED, PINK = range(8)
layers = {i: [] for i in range(8)}

iso = lambda p: ((p[0] - p[1]) * C30, (p[0] + p[1]) * 0.5 - p[2])


def box_faces(x, y, z0, z1):
    return {"top":   [(x, y, z1), (x + 1, y, z1), (x + 1, y + 1, z1), (x, y + 1, z1)],
            "xface": [(x + 1, y, z0), (x + 1, y + 1, z0), (x + 1, y + 1, z1), (x + 1, y, z1)],
            "yface": [(x, y + 1, z0), (x + 1, y + 1, z0), (x + 1, y + 1, z1), (x, y + 1, z1)]}


# ---------- the staircase ----------------------------------------------------------
# flights: +x a, +y b, -x c, -y d.  Image closes when the loop's 3D gap points
# along (1,1,1), the direction the isometric view can't see:
#   a-c = b-d = k  and  rise * (a+b+c+d) = k
A, B, Cc, D = 12, 12, 5, 5
K = A - Cc
NSTEP = A + B + Cc + D
RISE = K / NSTEP
T = 1.3                                     # wall depth under each step
path, x, y = [(0, 0)], 0, 0
for dx, dy, n in ((1, 0, A), (0, 1, B), (-1, 0, Cc), (0, -1, D)):
    for _ in range(n):
        x += dx; y += dy; path.append((x, y))
path = path[:NSTEP]                         # the last one coincides with the first
steps = [(px, py, i * RISE) for i, (px, py) in enumerate(path)]

raw = [iso(p) for (px, py, h) in steps for f in box_faces(px, py, h - T, h).values() for p in f]
minx, maxx = min(p[0] for p in raw), max(p[0] for p in raw)
miny, maxy = min(p[1] for p in raw), max(p[1] for p in raw)
S = min(184 / (maxx - minx), 200 / (maxy - miny))
OX, OY = W / 2 - S * (minx + maxx) / 2, 140 - S * (miny + maxy) / 2
scr = lambda p: (OX + S * iso(p)[0], OY + S * iso(p)[1])

blocks = []
for i, (px, py, h) in enumerate(steps):
    fs = {k: Polygon([scr(p) for p in v]) for k, v in box_faces(px, py, h - T, h).items()}
    blocks.append((i, fs, unary_union(list(fs.values()))))


def depth(i, rel):
    """Depth of step i as seen from step rel: unwrap the loop so that every
    step is compared with its *neighbouring* copy -> locally consistent lie."""
    j = i
    if j - rel > NSTEP / 2:
        j -= NSTEP
    elif rel - j > NSTEP / 2:
        j += NSTEP
    w, r = divmod(j, NSTEP)
    px, py, h = steps[r]
    return (px + w * K) + (py + w * K) + (h + w * K) + 0.5 * 3 - T / 2


visible = []
for i, fs, u in blocks:
    occ = unary_union([u2 for j, _, u2 in blocks
                       if j != i and u2.intersects(u) and depth(j, i) > depth(i, i)])
    for fname, poly in fs.items():
        v = poly.difference(occ) if not occ.is_empty else poly
        if v.area > 0.05:
            visible.append((fname, v))
silhouette = unary_union([u for _, _, u in blocks])


# ---------- helpers (same as before) -------------------------------------------------
def hatch(geom, angle_deg, spacing):
    if geom.is_empty:
        return []
    a = math.radians(angle_deg)
    d, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    x0, y0, x1, y1 = geom.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R = math.hypot(x1 - x0, y1 - y0) / 2 + 1
    out, k, t = [], 0, -R
    while t <= R:
        px, py = cx + n[0] * t, cy + n[1] * t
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


# new colour scheme: warm stairs, cool world
SHADE = {"top": (ORANGE, 30, 1.6), "yface": (RED, 90, 1.0), "xface": (VIOLET, 150, 0.8)}
for fname, poly in visible:
    pen, ang, sp = SHADE[fname]
    layers[pen] += hatch(poly.buffer(-0.45), ang, sp)
layers[BLACK] += outline([p for _, p in visible])

# ---------- background: an isometric checkerboard floor that also reads as cubes -----
FRAME = box(12, 12, W - 12, H - 12)
free = FRAME.difference(silhouette.buffer(2.2))
free = unary_union([g for g in getattr(free, "geoms", [free]) if g.area > 120])
s2 = 9.0
bgiso = lambda p: (W / 2 + s2 * iso(p)[0], H / 2 + s2 * iso(p)[1])
tiles = []
for a in range(-45, 46):
    for b in range(-45, 46):
        cx, cy = bgiso((a + .5, b + .5, 0))
        if not (-10 < cx < W + 10 and -10 < cy < H + 10):
            continue
        poly = Polygon([bgiso(p) for p in ((a, b, 0), (a + 1, b, 0), (a + 1, b + 1, 0), (a, b + 1, 0))])
        poly = poly.intersection(free)
        if poly.area > 0.3:
            tiles.append(((a + b) % 2, (a // 3 + b // 3) % 2, poly))
for par, big, poly in tiles:
    if par == 0:   # checkerboard; colour and hatch angle swap on 3x3 super-tiles
        layers[LBLUE if big else GREEN] += hatch(poly.buffer(-0.4), 30 if big else 150, 1.8)
layers[BLUE] += outline([p for _, _, p in tiles])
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
open(Path(__file__).with_name("stairs-source.svg"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" '
    'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="210mm" height="297mm" '
    'viewBox="0 0 210 297">\n' + "\n".join(parts) + "\n</svg>\n")
