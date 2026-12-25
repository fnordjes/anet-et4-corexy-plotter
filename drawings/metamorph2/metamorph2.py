"""Metamorphosis II (after Escher), diagonal from top left to bottom right:
triangles -> curved interlocking tiles -> one half spins away, the other turns into a pinwheel
-> circles -> spirals. Eight uni-ball eye fine pens, white A4."""
from pathlib import Path
import math
from shapely.geometry import Polygon, Point, LineString, box
from shapely.affinity import rotate, scale
from shapely.ops import unary_union, linemerge

W, H = 210, 297
PENS = [("1-black", "#1a1a1a"), ("2-violet", "#5b3a8c"), ("3-blue", "#1d4f9a"),
        ("4-light-blue", "#1fa3df"), ("5-green", "#1e8a47"), ("6-orange", "#ec6a24"),
        ("7-red", "#d41f2c"), ("8-pink", "#e0247a")]
BLACK, VIOLET, BLUE, LBLUE, GREEN, ORANGE, RED, PINK = range(8)
layers = {i: [] for i in range(8)}
M = 14
FRAME = box(M, M, W - M, H - M)
INNER = FRAME.buffer(-0.8)                          # changing shapes stay clear of the frame line
smooth = lambda t: 0.0 if t <= 0 else 1.0 if t >= 1 else t * t * (3 - 2 * t)
ramp = lambda t, a, b: smooth((t - a) / (b - a))


def progress(x, y):
    """0 at the top-left corner, 1 at the bottom-right, with a gentle wave so the
    front of each change isn't a ruler-straight line."""
    u = ((x - M) / (W - 2 * M) * 0.42 + (y - M) / (H - 2 * M) * 0.58)
    return u + 0.035 * math.sin((x - y) / 23)


# ---------- triangle lattice with shared, curved edges ------------------------
a = 12.0
hgt = a * math.sqrt(3) / 2
vert = lambda i, j: (M - 2 * a + i * a + (j % 2) * a / 2, M - hgt + j * hgt)


def edge(p, q, n=14):
    """One curve per edge, shared by both triangles: an S-wave whose strength
    follows the progress at the edge's midpoint."""
    (x0, y0), (x1, y1) = (p, q) if p < q else (q, p)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    A = 0.2 * a * ramp(progress(mx, my), 0.04, 0.24)
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
    pts = []
    for k in range(n + 1):
        u = k / n
        o = A * (math.sin(2 * math.pi * u) + 0.25 * math.sin(4 * math.pi * u))
        pts.append((x0 + dx * u + nx * o, y0 + dy * u + ny * o))
    return pts if p < q else pts[::-1]


def tri(p, q, r):
    ring = edge(p, q)[:-1] + edge(q, r)[:-1] + edge(r, p)[:-1]
    return Polygon(ring).buffer(0)


cells = []
cols, rows = int(W / a) + 6, int(H / hgt) + 4
for j in range(rows):
    for i in range(cols):
        p, q = vert(i, j), vert(i + 1, j)
        # 'up' and 'down' triangles of this row
        if j % 2 == 0:
            up, dn = (p, q, vert(i, j + 1)), (q, vert(i + 1, j + 1), vert(i, j + 1))
        else:
            up, dn = (p, q, vert(i + 1, j + 1)), (p, vert(i + 1, j + 1), vert(i, j + 1))
        for kind, t3 in (("up", up), ("dn", dn)):
            P = tri(*t3)
            if P.is_empty or not P.intersects(FRAME.buffer(a)):
                continue
            cells.append((kind, P))


# ---------- helpers -------------------------------------------------------------------
def hatch(geom, angle_deg, spacing):
    if geom.is_empty:
        return []
    an = math.radians(angle_deg)
    d, n = (math.cos(an), math.sin(an)), (-math.sin(an), math.cos(an))
    x0, y0, x1, y1 = geom.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R = math.hypot(x1 - x0, y1 - y0) / 2 + 1
    out, k, t = [], 0, -R
    while t <= R:
        px, py = cx + n[0] * t, cy + n[1] * t
        seg = geom.intersection(LineString([(px - d[0] * R, py - d[1] * R), (px + d[0] * R, py + d[1] * R)]))
        parts = [seg] if seg.geom_type == "LineString" else list(getattr(seg, "geoms", []))
        parts = [list(p.coords) for p in parts if p.geom_type == "LineString" and p.length > 1.0]
        if k % 2:
            parts = [p[::-1] for p in parts[::-1]]
        out += parts
        t += spacing; k += 1
    return out


def rings(geom):
    gs = [geom] if geom.geom_type == "Polygon" else list(getattr(geom, "geoms", []))
    return [list(g.exterior.coords) for g in gs if g.geom_type == "Polygon" and g.area > 0.3]


def outline(polys):
    lines = unary_union([p.boundary for p in polys if not p.is_empty])
    merged = linemerge(lines) if lines.geom_type != "LineString" else lines
    gs = [merged] if merged.geom_type == "LineString" else list(merged.geoms)
    return [list(g.coords) for g in gs if g.length > 1.0]


def toward_circle(P, c, R, m, n=72):
    """Blend a star-shaped outline into a circle of radius R by angle."""
    pts = []
    for k in range(n):
        th = 2 * math.pi * k / n
        far = (c.x + 3 * a * math.cos(th), c.y + 3 * a * math.sin(th))
        hit = P.exterior.intersection(LineString([(c.x, c.y), far]))
        if hit.is_empty:
            rp = R
        else:
            hs = [hit] if hit.geom_type == "Point" else [g for g in getattr(hit, "geoms", []) if g.geom_type == "Point"]
            rp = max(math.hypot(h.x - c.x, h.y - c.y) for h in hs) if hs else R
        r = rp + (R - rp) * m
        pts.append((c.x + r * math.cos(th), c.y + r * math.sin(th)))
    return Polygon(pts).buffer(0)


GRAD = [RED, ORANGE, PINK, VIOLET, BLUE, LBLUE, GREEN]      # colour drifts along the way
pen_at = lambda t, shift=0: GRAD[max(0, min(len(GRAD) - 1, int(t * len(GRAD) + shift)))]

full, ups, dns = [], [], []
for kind, P in cells:
    c = P.centroid
    t = progress(c.x, c.y)
    spin = 70 * ramp(t, 0.24, 0.55) * (1 if kind == "up" else -1)
    if t < 0.24:                                      # stage 1: whole tiles, black edges
        Q = P.intersection(FRAME)
        if Q.is_empty:
            continue
        full.append(Q)
        if kind == "up":
            layers[pen_at(t)] += hatch(Q.buffer(-0.65), 60, 1.1)
        else:
            layers[pen_at(t, 1)] += hatch(Q.buffer(-0.65), -60, 1.7)
    elif kind == "dn":                                # stage 2: down tiles spin away
        f = 1 - ramp(t, 0.24, 0.5)
        if f > 0.12:
            S = rotate(scale(P, f * 0.92, f * 0.92, origin=c), spin, origin=c)
            dns.append((t, spin, S.buffer(-0.4).buffer(0.4)))
    else:
        ups.append((c, t, spin, P))

# up tiles: pinwheel -> circle -> spiral (kept 0.8 mm clear of the whole tiles and their outlines)
keep_clear = unary_union(full).buffer(0.8)
up_shapes = []
for c, t, spin, P in ups:
    sz = 1 - 0.28 * ramp(t, 0.24, 0.5)
    S = rotate(scale(P, sz, sz, origin=c), spin, origin=c)
    R = math.sqrt(S.area / math.pi)
    m = ramp(t, 0.48, 0.64)                           # how round it has become
    if m > 0:
        S = toward_circle(S, c, R, m)
    near = [u.buffer(0.8) for u in up_shapes if u.distance(S) < 0.8]   # tips of neighbours
    clear = unary_union([keep_clear] + near).union(INNER.exterior.buffer(0.01)).union(box(-50, -50, W + 50, H + 50).difference(INNER))
    if S.intersects(clear):
        S = S.difference(clear)
        S = max(getattr(S, "geoms", [S]), key=lambda g: g.area) if not S.is_empty else S
        if S.is_empty or S.area < 1.5:
            continue
    k = ramp(t, 0.66, 0.9)                            # how far it has unwound
    pen = pen_at(t)
    up_shapes.append(S)
    if k <= 0:
        fade = ramp(t, 0.56, 0.66)                    # the fill thins out before unwinding
        layers[pen] += rings(S)
        if fade < 0.45:
            layers[pen] += hatch(S.buffer(-0.45), 60 + spin, 1.1 + 0.5 * m + 3.5 * fade)
    else:
        turns = 1 + 2.8 * k
        sgn = 1 if (round(c.x / a * 2) + round(c.y / hgt)) % 2 else -1   # alternate the sense of the spirals
        N = int(90 * turns)
        sp = [(c.x + R * (1 - k + k * i / N) * math.cos(sgn * 2 * math.pi * turns * i / N),
               c.y + R * (1 - k + k * i / N) * math.sin(sgn * 2 * math.pi * turns * i / N)) for i in range(N + 1)]
        seg = LineString(sp).intersection(INNER)
        for g in ([seg] if seg.geom_type == "LineString" else list(getattr(seg, "geoms", []))):
            if g.geom_type == "LineString" and g.length > 1:
                layers[pen].append(list(g.coords))

# down tiles never touch the up tiles: cut away with a 0.8 mm gap
blocker = unary_union(up_shapes).buffer(0.8).union(keep_clear)
for t, spin, S in dns:
    S = S.difference(blocker).intersection(INNER)
    S = S.buffer(-0.3).buffer(0.3)
    if S.is_empty or S.area < 1.5:
        continue
    pen = pen_at(t, 1)
    layers[pen] += rings(S) + hatch(S.buffer(-0.45), -60 + spin, 1.7)

layers[BLACK] += outline(full)
layers[BLACK].append([(M, M), (W - M, M), (W - M, H - M), (M, H - M), (M, M)])


# ---------- output ----------------------------------------------------------------------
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
open(Path(__file__).with_name("metamorph2-source.svg"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" '
    'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="210mm" height="297mm" '
    'viewBox="0 0 210 297">\n' + "\n".join(parts) + "\n</svg>\n")
