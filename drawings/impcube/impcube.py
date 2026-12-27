"""Escher-style impossible cube standing on a corner: a frame of small cubes where one back beam
passes in FRONT of a front beam. Same folded hatching as tribar.py, A4, 8 pens.

Usage: python impcube.py [crossing]     --list shows the beam pairs that cross in the picture"""
from pathlib import Path
import math, sys
from shapely.geometry import Polygon, box
from shapely.ops import unary_union, linemerge
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hatchkit
from strokes import chain

INSET = 0.7                                   # hatching to outline, and background to the frame (mm)
W, H = 210, 297
PENS = [("1-black", "#1a1a1a"), ("2-violet", "#5b3a8c"), ("3-blue", "#1d4f9a"),
        ("4-light-blue", "#1fa3df"), ("5-green", "#1e8a47"), ("6-orange", "#ec6a24"),
        ("7-red", "#d41f2c"), ("8-pink", "#e0247a")]
BLACK, VIOLET, BLUE, LBLUE, GREEN, ORANGE, RED, PINK = range(8)
layers = {i: [] for i in range(8)}

# ---------- camera: orthographic, the cube's space diagonal (1,1,1) points up ----
AZ, EL = 0.0, math.radians(5)                 # turn around the diagonal (0: left and right mirror each other); height of the eye
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
mix = lambda s, a, t, b: tuple(s * p + t * q for p, q in zip(a, b))
DIAG = (1 / math.sqrt(3),) * 3
H1, H2 = (1 / math.sqrt(6), 1 / math.sqrt(6), -2 / math.sqrt(6)), (1 / math.sqrt(2), -1 / math.sqrt(2), 0.0)
LEVEL = mix(math.cos(AZ), H1, math.sin(AZ), H2)
V = mix(math.cos(EL), LEVEL, math.sin(EL), DIAG)       # towards the viewer
UP = mix(-math.sin(EL), LEVEL, math.cos(EL), DIAG)
RIGHT = (UP[1] * V[2] - UP[2] * V[1], UP[2] * V[0] - UP[0] * V[2], UP[0] * V[1] - UP[1] * V[0])
proj = lambda p: (dot(p, RIGHT), -dot(p, UP))
AXES = ("xface", "yface", "zface")


def faces3d(x, y, z, view=V):
    """The three faces of a unit cube that look towards the viewer."""
    out = {}
    for i, name in enumerate(AXES):
        j, k = [a for a in range(3) if a != i]
        pts = []
        for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
            q = [x, y, z]; q[i] += view[i] > 0; q[j] += u; q[k] += v
            pts.append(tuple(q))
        out[name] = pts
    return out


# ---------- the frame: 12 beams of cubes --------------------------------------
N = 12                                        # with this view no window is too small for the background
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
S = min(172 / (maxx - minx), 235 / (maxy - miny))
OX, OY = W / 2 - S * (minx + maxx) / 2, H / 2 - S * (miny + maxy) / 2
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
FLIP = cross[int(sys.argv[1]) if len(sys.argv) > 1 else 2]    # 2 = back beam over the front beam on the left, 6 = on the right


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
def outline(polys, clear=None):
    """Every edge once, joined into long strokes; clear is an area the lines stay out of."""
    lines = unary_union([p.boundary for p in polys])
    if clear is not None:
        lines = lines.difference(clear)
    merged = linemerge(lines) if lines.geom_type != "LineString" else lines
    gs = [merged] if merged.geom_type == "LineString" else list(merged.geoms)
    return chain([list(g.coords) for g in gs])


def fit(face, axis, spacing):
    """Hatch angle along the face's edge in direction axis, and the spacing nearest to the wanted one
    whose rows exactly fill a whole face."""
    p0, p1 = scr((0, 0, 0)), scr(tuple(1 if i == axis else 0 for i in range(3)))
    height = Polygon([scr(p) for p in faces3d(0, 0, 0)[face]]).area / math.dist(p0, p1) - 2 * INSET
    return (math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])),
            0.999 * height / max(1, round(height / spacing)))


# each face is one folded stroke, parallel to one of its own edges
# warm cube on a cool background: the counterpart of tribar.py
SHADE = {"zface": (ORANGE, *fit("zface", 0, 1.7)), "yface": (PINK, *fit("yface", 2, 1.05)),
         "xface": (RED, *fit("xface", 2, 0.8))}
for fname, poly in visible:
    pen, ang, sp = SHADE[fname]
    layers[pen] += hatchkit.hatch(poly, sp, ang, INSET)
layers[BLACK] += outline([p for _, p in visible])

# ---------- background: Escher-ish rhombille stars radiating from the middle -----
FRAME = box(12, 12, W - 12, H - 12)
keep_out = silhouette.buffer(2.2)
free = FRAME.difference(keep_out)
free = unary_union([g for g in getattr(free, "geoms", [free]) if g.area > 15])  # skip slivers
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
        for fname, pts in faces3d(a, b, c, (1, 1, 1)).items():
            poly = Polygon([iso(p) for p in pts]).intersection(free)
            if poly.area > 1e-3:
                bg.append((fname, poly, math.hypot(cx - W / 2, cy - H / 2)))
for fname, poly, r in bg:
    # concentric bands: which face gets hatched rotates every ring -> blocks seem to flip
    ring = int(r / 22) % 3
    if fname == ("zface", "xface", "yface")[ring]:
        layers[LBLUE] += hatchkit.hatch(poly, 1.16, -30 if fname == "zface" else 90, INSET)    # 5 rows fill a whole face
    elif fname == ("xface", "yface", "zface")[ring]:
        layers[GREEN] += hatchkit.hatch(poly, 1.55, -30 if fname == "xface" else 30, INSET)    # 4 rows
# the violet frame is the background's edge, so blue stops short of it
layers[BLUE] += outline([p for _, p, _ in bg], FRAME.boundary.buffer(INSET))
for inset in (12, 10.2):
    layers[VIOLET].append([(inset, inset), (W - inset, inset), (W - inset, H - inset), (inset, H - inset), (inset, inset)])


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
