"""Impossible Reutersvärd/Penrose cube triangle on a tumbling-blocks field. A4, 8 pens."""
from pathlib import Path
import math
from shapely.geometry import Polygon, LineString, MultiLineString, box
from shapely.ops import unary_union, linemerge

W, H = 210, 297
C30 = math.cos(math.pi / 6)

PENS = [("1-black", "#1a1a1a"), ("2-violet", "#5b3a8c"), ("3-blue", "#1d4f9a"),
        ("4-light-blue", "#1fa3df"), ("5-green", "#1e8a47"), ("6-orange", "#ec6a24"),
        ("7-red", "#d41f2c"), ("8-pink", "#e0247a")]
BLACK, VIOLET, BLUE, LBLUE, GREEN, ORANGE, RED, PINK = range(8)
layers = {i: [] for i in range(8)}


def iso(p):
    x, y, z = p
    # isometric, then turned 90° so the triangle stands on its base
    return ((x + y) * 0.5 - z, -(x - y) * C30)


def faces3d(x, y, z):
    return {
        "top":   [(x, y, z + 1), (x + 1, y, z + 1), (x + 1, y + 1, z + 1), (x, y + 1, z + 1)],
        "right": [(x + 1, y, z), (x + 1, y + 1, z), (x + 1, y + 1, z + 1), (x + 1, y, z + 1)],
        "left":  [(x, y + 1, z), (x + 1, y + 1, z), (x + 1, y + 1, z + 1), (x, y + 1, z + 1)],
    }


# ---------- the impossible loop ----------------------------------------------
N = 6
cubes = [("x", (i, 0, 0)) for i in range(N + 1)]
cubes += [("y", (N, j, 0)) for j in range(1, N + 1)]
cubes += [("z", (N, N, k)) for k in range(1, N)]
# (N,N,N) projects exactly onto (0,0,0): the loop "closes" in the picture only.

raw = [iso(p) for _, c in cubes for f in faces3d(*c).values() for p in f]
minx, maxx = min(p[0] for p in raw), max(p[0] for p in raw)
miny, maxy = min(p[1] for p in raw), max(p[1] for p in raw)
S = 158 / (maxx - minx)                      # mm per cube edge
OX = W / 2 - S * (minx + maxx) / 2
OY = 150 - S * (miny + maxy) / 2


def scr(p, s=S, ox=None, oy=None):
    X, Y = iso(p)
    return (( OX if ox is None else ox) + s * X, (OY if oy is None else oy) + s * Y)


cube_faces = []
for name, c in cubes:
    fs = {k: Polygon([scr(p) for p in v]) for k, v in faces3d(*c).items()}
    cube_faces.append((name, c, fs, unary_union(list(fs.values()))))


def in_front(a, b):
    (na, ca, _, _), (nb, cb, _, _) = a, b
    a0, b0 = (na == "x" and ca[0] <= 1), (nb == "x" and cb[0] <= 1)
    if a0 and nb == "z":   # the lie: the first cubes are in front of the far end
        return True
    if b0 and na == "z":
        return False
    return sum(ca) > sum(cb)


visible = []          # (facename, polygon)
for b in cube_faces:
    occ = unary_union([a[3] for a in cube_faces if a is not b and in_front(a, b)])
    for fname, poly in b[2].items():
        v = poly.difference(occ) if not occ.is_empty else poly
        if v.area > 0.05:
            visible.append((fname, v))
silhouette = unary_union([c[3] for c in cube_faces])


# ---------- hatching ------------------------------------------------------------
def hatch(geom, angle_deg, spacing):
    if geom.is_empty:
        return []
    a = math.radians(angle_deg)
    d, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    x0, y0, x1, y1 = geom.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R = math.hypot(x1 - x0, y1 - y0) / 2 + 1
    out, k = [], 0
    t = -R
    while t <= R:
        px, py = cx + n[0] * t, cy + n[1] * t
        ln = LineString([(px - d[0] * R, py - d[1] * R), (px + d[0] * R, py + d[1] * R)])
        seg = geom.intersection(ln)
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


# triangle: shaded by direction, like Escher's lithographs
SHADE = {"top": (LBLUE, 60, 1.7), "left": (BLUE, -60, 1.05), "right": (VIOLET, 0, 0.8)}
for fname, poly in visible:
    pen, ang, sp = SHADE[fname]
    layers[pen] += hatch(poly.buffer(-0.45), ang, sp)
layers[BLACK] += outline([p for _, p in visible])

# ---------- tumbling-blocks background (reads as cubes up OR down) ----------
FRAME = box(12, 12, W - 12, H - 12)
keep_out = silhouette.buffer(3.0)
s2 = 7.0
bg_faces = []
for a in range(-40, 41):
    for b in range(-40, 41):
        c = -(a + b)
        cx, cy = scr((a, b, c), s=s2, ox=W / 2, oy=H / 2)
        if not (-15 < cx < W + 15 and -15 < cy < H + 15):
            continue
        for fname, pts in faces3d(a, b, c).items():
            poly = Polygon([scr(p, s=s2, ox=W / 2, oy=H / 2) for p in pts])
            poly = poly.intersection(FRAME).difference(keep_out)
            if poly.area > 0.3:
                bg_faces.append((fname, poly))

for fname, poly in bg_faces:
    if fname == "top":
        layers[ORANGE] += hatch(poly.buffer(-0.4), 60, 1.3)
    elif fname == "left":
        layers[PINK] += hatch(poly.buffer(-0.4), -60, 1.6)
layers[GREEN] += outline([p for _, p in bg_faces])

# double frame
for inset in (12, 10.2):
    layers[RED].append([(inset, inset), (W - inset, inset), (W - inset, H - inset),
                        (inset, H - inset), (inset, inset)])


# ---------- output --------------------------------------------------------------
def order(paths):
    out, cur, rest = [], (0, 0), paths[:]
    while rest:
        bi, rev, best = 0, False, 1e18
        for i, p in enumerate(rest):
            for r, e in ((False, p[0]), (True, p[-1])):
                d = (e[0] - cur[0]) ** 2 + (e[1] - cur[1]) ** 2
                if d < best:
                    best, bi, rev = d, i, r
        p = rest.pop(bi)
        p = p[::-1] if rev else p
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
open(Path(__file__).with_name("tribar-source.svg"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" '
    'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="210mm" height="297mm" '
    'viewBox="0 0 210 297">\n' + "\n".join(parts) + "\n</svg>\n")
