"""Metamorphosis (after Escher): squares -> interlocking tiles -> dissolve to dots
-> regrow as hexagons -> fold into cubes.  A4 portrait, 8 pens, hatch-shaded."""
from pathlib import Path
import math
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union, linemerge

W, H = 210, 297
PENS = [("1-black", "#1a1a1a"), ("2-violet", "#5b3a8c"), ("3-blue", "#1d4f9a"),
        ("4-light-blue", "#1fa3df"), ("5-green", "#1e8a47"), ("6-orange", "#ec6a24"),
        ("7-red", "#d41f2c"), ("8-pink", "#e0247a")]
BLACK, VIOLET, BLUE, LBLUE, GREEN, ORANGE, RED, PINK = range(8)
layers = {i: [] for i in range(8)}
X0, X1 = 14, W - 14
FRAME = box(X0, 14, X1, H - 14)

# band boundaries (mm, top to bottom)
Y_TOP, Y_WAVE, Y_DOT, Y_HEX, Y_CUBE, Y_BOT = 14, 70, 118, 140, 215, H - 14
smooth = lambda t: 0 if t <= 0 else 1 if t >= 1 else t * t * (3 - 2 * t)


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
        parts = [list(p.coords) for p in parts if p.geom_type == "LineString" and p.length > 0.25]
        if k % 2:
            parts = [p[::-1] for p in parts[::-1]]
        out += parts
        t += spacing; k += 1
    return out


def rings(geom):
    gs = [geom] if geom.geom_type == "Polygon" else list(getattr(geom, "geoms", []))
    return [list(g.exterior.coords) for g in gs if g.geom_type == "Polygon" and g.area > 0.05]


def outline(polys):
    lines = unary_union([p.boundary for p in polys])
    merged = linemerge(lines) if lines.geom_type != "LineString" else lines
    gs = [merged] if merged.geom_type == "LineString" else list(merged.geoms)
    return [list(g.coords) for g in gs if g.length > 0.2]


# =============== part 1: squares -> interlocking tiles -> dissolve ===============
s = 11.0                                     # square size
cols = int((X1 - X0) // s) + 2
rows = int((Y_HEX - Y_TOP) // s) + 2
gx0 = W / 2 - cols * s / 2


def amp(yy):                                 # edge-bending strength by height
    return 0.2 * s * smooth((yy - Y_TOP - 8) / (Y_WAVE - Y_TOP - 8))


def F(u, v):
    """Grid coords -> page. Horizontal edges get an S-wave, vertical edges a
    phase-shifted one; every tile edge is shared, so tiles always interlock."""
    x, y = gx0 + u * s, Y_TOP + v * s
    a = amp(y)
    fu, fv = u - math.floor(u), v - math.floor(v)
    gy = math.sin(2 * math.pi * fu) + 0.35 * math.sin(4 * math.pi * fu)   # bump + hook
    gx = math.sin(2 * math.pi * fv + math.pi) - 0.35 * math.sin(4 * math.pi * fv)
    return (x + a * 0.9 * gx * (1 if fv else 0), y + a * gy * (1 if fu else 0))


def cell(i, j, n=24):
    pts = []
    for k in range(n): pts.append(F(i + k / n, j))
    for k in range(n): pts.append(F(i + 1, j + k / n))
    for k in range(n): pts.append(F(i + 1 - k / n, j + 1))
    for k in range(n): pts.append(F(i, j + 1 - k / n))
    return Polygon(pts).buffer(0)


full_cells, blobs = [], []
for j in range(rows):
    for i in range(cols):
        P = cell(i, j)
        cy = P.centroid.y
        if cy > Y_HEX - 4:
            continue
        t = (cy - Y_WAVE) / (Y_DOT - Y_WAVE)          # 0..1 dissolve, >1 = gone
        par = (i + j) % 2
        if t <= 0:
            full_cells.append((par, P))
        else:
            if t >= 1.35:
                continue
            tt = smooth(min(t, 1))
            c = P.centroid
            B = P.buffer(-3.6 * tt).buffer(-1.6 * tt).buffer(1.6 * tt)   # shrink + round
            if B.is_empty or t > 1:                                     # last: dots shrinking
                rad = 1.9 * (1 - smooth((t - 0.9) / 0.45)) + 0.45
                B = Point(c.x, c.y).buffer(rad, 20) if B.is_empty or B.area < math.pi * rad * rad else B
            if B.geom_type != "Polygon":
                B = max(B.geoms, key=lambda g: g.area)
            blobs.append((par, B))

for par, P in full_cells:
    Q = P.intersection(FRAME)
    if par == 0:
        layers[RED] += hatch(Q.buffer(-0.45), 45, 1.1)
    else:
        layers[BLUE] += hatch(Q.buffer(-0.45), -45, 1.6)
layers[BLACK] += outline([P.intersection(FRAME) for _, P in full_cells])
for par, B in blobs:
    B = B.intersection(FRAME)
    pen = RED if par == 0 else BLUE
    layers[pen] += rings(B)
    layers[pen] += hatch(B.buffer(-0.45), 45 if par == 0 else -45, 1.1 if par == 0 else 1.6)

# =============== part 2: dots regrow as hexagons -> fold into cubes ===============
R = 7.0                                      # hex circumradius (pointy-top)
hw = math.sqrt(3) * R
HEXC = [GREEN, ORANGE, VIOLET]
hexes = []
for row in range(0, int((Y_BOT - Y_HEX) / (1.5 * R)) + 3):
    cy = Y_HEX + 2 + row * 1.5 * R
    off = (row % 2) * hw / 2
    for col in range(-2, int((X1 - X0) / hw) + 3):
        cx = X0 + col * hw + off
        q = col - (row - (row & 1)) // 2              # odd-r offset -> axial
        hexes.append((cx, cy, (q - row) % 3))         # proper 3-colouring


def hexagon(cx, cy, r):
    return Polygon([(cx + r * math.cos(math.radians(90 + 60 * k)), cy + r * math.sin(math.radians(90 + 60 * k)))
                    for k in range(6)])


cube_faces = []
for cx, cy, c3 in hexes:
    if cy > Y_BOT + R:
        continue
    g = smooth((cy - Y_HEX) / (Y_CUBE - 25 - Y_HEX))        # dot -> hexagon
    f = smooth((cy - (Y_CUBE - 18)) / 30)                   # hexagon -> cube
    if f <= 0:
        # growing dot: circle clipped by a hexagon with a gap that closes as it grows
        rad = 0.6 + g * (R * 1.2)
        shape = Point(cx, cy).buffer(rad, 24).intersection(hexagon(cx, cy, R - 0.9 * (1 - g) - 0.7))
        shape = shape.intersection(FRAME)
        if shape.is_empty or shape.area < 0.2:
            continue
        pen = HEXC[c3]
        layers[pen] += rings(shape)
        layers[pen] += hatch(shape.buffer(-0.45), (0, 60, 120)[c3], (1.0, 1.4, 0.8)[c3])
    else:
        # cube: the hexagon splits into 3 rhombi; the inner 'Y' grows out from the centre
        hx = hexagon(cx, cy, R)
        v = list(hx.exterior.coords)[:6]                      # v0 bottom(90deg) ... clockwise in screen
        top = Polygon([(cx, cy), v[2], v[3], v[4]])
        left = Polygon([(cx, cy), v[0], v[1], v[2]])
        right = Polygon([(cx, cy), v[4], v[5], v[0]])
        early = f < 0.45                                      # first rows keep the hex colour
        for poly, pen, ang, sp in ((top, HEXC[c3] if early else LBLUE, 0, 1.6 + 1.0 * (1 - f)),
                                   (left, HEXC[c3] if early else PINK, 60, 1.1 + 1.0 * (1 - f)),
                                   (right, HEXC[c3] if early else VIOLET, 120, 0.8 + 1.0 * (1 - f))):
            Q = poly.intersection(FRAME)
            if not Q.is_empty:
                layers[pen] += hatch(Q.buffer(-0.45), ang, sp)
        cube_faces.append(hx.intersection(FRAME))
        for k in (0, 2, 4):                                   # the growing Y
            ex, ey = v[k]
            seg = LineString([(cx, cy), (cx + (ex - cx) * f, cy + (ey - cy) * f)]).intersection(FRAME)
            if not seg.is_empty and seg.length > 0.2:
                layers[BLACK].append(list(seg.coords))
layers[BLACK] += outline([p for p in cube_faces if not p.is_empty])

# outer frame
layers[BLACK].append([(X0, 14), (X1, 14), (X1, H - 14), (X0, H - 14), (X0, 14)])


# ---------- output --------------------------------------------------------------
def order(paths):
    out, cur, rest = [], (0, 0), [p for p in paths if len(p) > 1]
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
open(Path(__file__).with_name("metamorph-source.svg"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" '
    'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="210mm" height="297mm" '
    'viewBox="0 0 210 297">\n' + "\n".join(parts) + "\n</svg>\n")
