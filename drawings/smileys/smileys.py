"""Hand-drawn smiley crowd for an 8-pen plotter (uni-ball eye fine set), A4."""
from pathlib import Path
import math, random

random.seed(25)
W, H, MARGIN, GAP = 210, 297, 10, 2.2

PENS = [("1-black", "#1a1a1a"), ("2-violet", "#5b3a8c"), ("3-blue", "#1d4f9a"),
        ("4-light-blue", "#1fa3df"), ("5-green", "#1e8a47"), ("6-orange", "#ec6a24"),
        ("7-red", "#d41f2c"), ("8-pink", "#e0247a")]
layers = {i: [] for i in range(8)}


# ---------- hand-drawn primitives (all in local face coords, unit = R) -------
class Wobble:
    """Smooth 1D noise from a few random sines -> natural hand tremor."""
    def __init__(self, amp):
        self.t = [(random.uniform(1, 4), random.uniform(0, 6.3), random.uniform(.4, 1))
                  for _ in range(3)]
        self.amp = amp

    def __call__(self, u):
        return self.amp * sum(a * math.sin(f * u + p) for f, p, a in self.t) / 2


def hcircle(cx, cy, r, overshoot=0.35, wob=0.035, n=None):
    w = Wobble(wob * r)
    a0 = random.uniform(0, 6.28)
    span = 2 * math.pi + random.uniform(0.1, overshoot)
    n = n or max(24, int(r * 6))
    drift = random.uniform(-0.04, 0.04) * r       # end doesn't meet start exactly
    pts = []
    for i in range(n + 1):
        u = i / n
        a = a0 + span * u
        rr = r + w(a * 1.3) + drift * u
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def harc(cx, cy, r, a0, a1, wob=0.04, n=30):
    w = Wobble(wob * r)
    return [(cx + (r + w(a0 + (a1 - a0) * i / n)) * math.cos(a0 + (a1 - a0) * i / n),
             cy + (r + w(a0 + (a1 - a0) * i / n)) * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


def hline(pts_ctrl, wob=0.02, n=24):
    """Polyline through control points, resampled with perpendicular jitter."""
    out = []
    w = Wobble(wob)
    total = 0
    for (x0, y0), (x1, y1) in zip(pts_ctrl, pts_ctrl[1:]):
        for i in range(n):
            u = i / n
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            l = math.hypot(x1 - x0, y1 - y0) or 1
            j = w(total + u * 1.2)
            out.append((x - (y1 - y0) / l * j, y + (x1 - x0) / l * j))
        total += 1.2
    out.append(pts_ctrl[-1])
    return out


CUR_R = [10.0]
def dot(cx, cy, r):
    """Filled pupil: tight spiral (~0.3 mm pitch at plot scale)."""
    r = min(r, 2.0 / CUR_R[0])            # cap pupil at 2 mm radius
    turns = max(1.5, r * CUR_R[0] / 0.3)
    n = int(turns * 16)
    return [(cx + r * (i / n) * math.cos(i / n * turns * 6.283),
             cy + r * (i / n) * math.sin(i / n * turns * 6.283)) for i in range(n + 1)]


def hatch_blob(cx, cy, rx, ry, step):
    """Blush: zig-zag hatch inside an ellipse."""
    pts, k = [], 0
    y = -ry
    while y <= ry:
        hw = rx * math.sqrt(max(0, 1 - (y / ry) ** 2))
        xs = (-hw, hw) if k % 2 == 0 else (hw, -hw)
        pts += [(cx + xs[0], cy + y), (cx + xs[1], cy + y + step / 2)]
        y += step; k += 1
    return pts


def bezier(p0, p1, p2, n=24):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (i / n for i in range(n + 1))]


# ---------- expressions (unit face, R=1, y down) ----------------------------
def eyes_dots(R, sep=0.36, y=-0.22, size=0.11):
    s = max(size * R, 0.35) / R
    return [dot(-sep, y, s), dot(sep, y, s)]


def happy(R):
    strokes = []
    style = random.random()
    if style < 0.4:      # ^ ^ eyes
        for sx in (-1, 1):
            strokes.append(hline([(sx * 0.36 - 0.14, -0.18), (sx * 0.36, -0.34),
                                  (sx * 0.36 + 0.14, -0.18)], wob=0.015))
    else:
        strokes += eyes_dots(R)
    if random.random() < 0.5:   # big open grin with tongue
        m = harc(0, 0.08, 0.5, 0.25, math.pi - 0.25, n=34)
        strokes.append(m + [m[0]])
        strokes.append(harc(0, 0.66, 0.17, math.pi + 0.55, 2 * math.pi - 0.55, n=14))
    else:
        strokes.append(harc(0, 0.0, 0.55, 0.45, math.pi - 0.45, n=34))
        for sx in (-1, 1):  # dimples
            strokes.append(harc(sx * 0.52, 0.30, 0.08, -1.2 if sx > 0 else 1.9,
                                0.6 if sx > 0 else 3.7, n=8))
    return strokes, "blush"


def surprised(R):
    strokes = []
    for sx in (-1, 1):
        strokes.append(hcircle(sx * 0.33, -0.2, 0.17, overshoot=0.2))
        strokes.append(dot(sx * 0.33, -0.18, max(0.06, 0.35 / R)))
        strokes.append(harc(sx * 0.33, -0.32, 0.27, math.pi * 1.2, math.pi * 1.8, n=14))
    strokes.append(hcircle(0, 0.42, 0.16 + random.uniform(0, 0.07), overshoot=0.25))
    return strokes, "bang"


def confused(R):
    strokes = eyes_dots(R, size=0.1)
    strokes.append(hline([(-0.5, -0.52), (-0.18, -0.40)], wob=0.01))            # tilted brow
    strokes.append(harc(0.36, -0.36, 0.17, math.pi * 1.15, math.pi * 1.85, n=12))  # raised
    if random.random() < 0.5:   # squiggle mouth
        pts = [(-0.38 + 0.76 * i / 40, 0.42 + 0.07 * math.sin(i / 40 * 4 * math.pi))
               for i in range(41)]
        strokes.append(pts)
    else:                        # lopsided mouth
        strokes.append(bezier((-0.35, 0.48), (0.05, 0.30), (0.40, 0.38)))
    return strokes, "question"


# ---------- decorations outside / beside the face ---------------------------
def bang():
    return [hline([(0.88, -0.88), (0.96, -0.62)], wob=0.008), dot(0.99, -0.49, 0.035)]


def question():
    q = harc(0.96, -0.86, 0.09, math.pi, 2.4 * math.pi, n=18)
    q += bezier(q[-1], (0.96, -0.72), (0.97, -0.66), n=8)
    return [q, dot(0.98, -0.57, 0.03)]


def place(stroke, cx, cy, R, rot):
    c, s = math.cos(rot), math.sin(rot)
    return [(cx + R * (x * c - y * s), cy + R * (x * s + y * c)) for x, y in stroke]


# ---------- circle packing ----------------------------------------------------
faces = []
def fits(x, y, r, pad):
    if x - r * pad < MARGIN or x + r * pad > W - MARGIN or y - r * pad < MARGIN or y + r * pad > H - MARGIN:
        return False
    return all(math.hypot(x - fx, y - fy) > r * pad + fr * fp + GAP for fx, fy, fr, fp in faces)


for target in [44, 36, 30, 25, 21, 17, 14, 12, 10, 8.5, 7, 6, 5, 4.2]:
    tries = 4000 if target > 10 else 12000
    for _ in range(tries):
        r = target * random.uniform(0.85, 1.1)
        x, y = random.uniform(MARGIN, W - MARGIN), random.uniform(MARGIN, H - MARGIN)
        pad = 1.36 if r > 9 else 1.0        # room for ! / ? on bigger faces
        if fits(x, y, r, pad):
            faces.append((x, y, r, pad))

colours = list(range(8))
for x, y, r, pad in faces:
    rot = random.uniform(-0.45, 0.45)
    col = random.choice(colours)
    feat_col = col if random.random() < 0.7 else 0
    mood = random.choices([happy, surprised, confused], [0.45, 0.28, 0.27])[0]
    CUR_R[0] = r
    feats, deco = mood(r)
    layers[col].append(hcircle(x, y, r))
    if r > 14 and random.random() < 0.35:                      # sketchy double outline
        layers[col].append(hcircle(x, y, r * 0.965, overshoot=0.6))
    for st in feats:
        layers[feat_col].append(place(st, x, y, r, rot))
    if r > 9:
        if deco == "blush" and random.random() < 0.6:
            bcol = 7 if col != 7 else 6
            for sx in (-1, 1):
                layers[bcol].append(place(hatch_blob(sx * 0.66, 0.0, 0.12, 0.07, 0.8 / r),
                                          x, y, r, rot))
        elif deco == "bang":
            for st in bang():
                layers[col].append(place(st, x, y, r, rot))
        elif deco == "question":
            for st in question():
                layers[col].append(place(st, x, y, r, rot))


# ---------- sparkles & stars in leftover gaps -------------------------------
def star(cx, cy, r, k):
    if k == 0:   # 4-ray sparkle
        return [hline([(cx - r, cy), (cx + r, cy)], wob=0.05),
                hline([(cx, cy - r), (cx, cy + r)], wob=0.05)]
    pts = []      # 5-point doodle star, one stroke
    for i in range(11):
        a = -math.pi / 2 + i * 4 * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return [hline(pts, wob=0.05, n=6)]

for _ in range(20000):
    r = random.uniform(1.6, 3.2)
    x, y = random.uniform(MARGIN, W - MARGIN), random.uniform(MARGIN, H - MARGIN)
    if fits(x, y, r, 1.0):
        faces.append((x, y, r, 1.0))
        for st in star(x, y, r, random.randint(0, 1)):
            layers[random.randint(1, 7)].append(st)


# ---------- write SVG -------------------------------------------------------
def order(paths):
    out, cur, rest = [], (0, 0), paths[:]
    while rest:
        bi = min(range(len(rest)), key=lambda i: min(
            (rest[i][0][0] - cur[0]) ** 2 + (rest[i][0][1] - cur[1]) ** 2,
            (rest[i][-1][0] - cur[0]) ** 2 + (rest[i][-1][1] - cur[1]) ** 2))
        p = rest.pop(bi)
        if (p[-1][0] - cur[0]) ** 2 + (p[-1][1] - cur[1]) ** 2 < (p[0][0] - cur[0]) ** 2 + (p[0][1] - cur[1]) ** 2:
            p = p[::-1]
        out.append(p); cur = p[-1]
    return out


parts = []
for i, (name, colr) in enumerate(PENS):
    body = "\n    ".join('<path d="M' + "L".join(f"{x:.2f},{y:.2f}" for x, y in p) + '"/>'
                         for p in order(layers[i]))
    parts.append(f'  <g inkscape:groupmode="layer" inkscape:label="{name}" stroke="{colr}" fill="none" '
                 f'stroke-width="0.5" stroke-linecap="round" stroke-linejoin="round">\n    {body}\n  </g>')
    print(name, len(layers[i]))
print(len(faces), "faces")
open(Path(__file__).with_name("smileys-source.svg"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" '
    'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="210mm" height="297mm" '
    'viewBox="0 0 210 297">\n' + "\n".join(parts) + "\n</svg>\n")
