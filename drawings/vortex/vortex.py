from pathlib import Path
import math, random

random.seed(7)
W, H = 210, 297
M = 12                      # margin
DSEP, DTEST, STEP = 1.15, 0.55, 0.35

PENS = [  # rainbow order; black is used for the vortex cores
    ("1-violet", "#5b3a8c"), ("2-blue", "#1d4f9a"), ("3-light-blue", "#1fa3df"),
    ("4-green", "#1e8a47"), ("5-orange", "#ec6a24"), ("6-red", "#d41f2c"),
    ("7-pink", "#e0247a"), ("8-black", "#1a1a1a"),
]

# --- field: burst + vortices + wobble ---------------------------------------
BX, BY = 118, 168
vort = [(random.uniform(30, 180), random.uniform(30, 270),
         random.choice([-1, 1]) * random.uniform(500, 1400)) for _ in range(9)]
waves = [(random.uniform(0.02, 0.07), random.uniform(0.02, 0.07),
          random.uniform(0, 6.28), random.uniform(0.3, 0.7)) for _ in range(5)]


def field(x, y):
    dx, dy = x - BX, y - BY
    r2 = dx * dx + dy * dy + 40
    vx, vy = 900 * dx / r2, 900 * dy / r2            # radial burst
    vx += -700 * dy / r2; vy += 700 * dx / r2         # global spin
    for cx, cy, s in vort:
        ex, ey = x - cx, y - cy
        q = ex * ex + ey * ey + 25
        f = s / q * math.exp(-q / 3500)
        vx += -ey * f; vy += ex * f
    a = math.atan2(vy, vx)
    for fx, fy, p, amp in waves:
        a += amp * math.sin(fx * x + fy * y + p)
    return math.cos(a), math.sin(a)


# --- evenly spaced streamlines (Jobard & Lefer) ------------------------------
CELL = DSEP
GW, GH = int(W / CELL) + 1, int(H / CELL) + 1
grid = {}


def near(x, y, d, own=None):
    gx, gy = int(x / CELL), int(y / CELL)
    for i in range(gx - 1, gx + 2):
        for j in range(gy - 1, gy + 2):
            for (px, py, sid, k) in grid.get((i, j), ()):
                if own is not None and sid == own[0] and abs(k - own[1]) < 8:
                    continue
                if (px - x) ** 2 + (py - y) ** 2 < d * d:
                    return True
    return False


def inside(x, y):
    return M < x < W - M and M < y < H - M


def trace(x, y, sid, maxlen=2200):
    halves = []
    for sgn in (1, -1):
        pts, px, py = [], x, y
        for k in range(maxlen):
            ux, uy = field(px, py)
            mx, my = px + sgn * ux * STEP / 2, py + sgn * uy * STEP / 2   # RK2
            ux, uy = field(mx, my)
            nx, ny = px + sgn * ux * STEP, py + sgn * uy * STEP
            if not inside(nx, ny) or near(nx, ny, DTEST, (sid, sgn * (k + 1))):
                break
            if math.hypot(nx - BX, ny - BY) < 4:
                break
            pts.append((nx, ny)); px, py = nx, ny
            grid.setdefault((int(nx / CELL), int(ny / CELL)), []).append((nx, ny, sid, sgn * (k + 1)))
        halves.append(pts)
    return halves[1][::-1] + [(x, y)] + halves[0]


lines, queue = [], []
seeds = [(random.uniform(M, W - M), random.uniform(M, H - M)) for _ in range(60)]
for (sx, sy) in seeds:
    queue.append((sx, sy))
while queue:
    sx, sy = queue.pop()
    if not inside(sx, sy) or near(sx, sy, DSEP):
        continue
    sid = len(lines)
    pts = trace(sx, sy, sid)
    if len(pts) < 12:
        continue
    grid.setdefault((int(sx / CELL), int(sy / CELL)), []).append((sx, sy, sid, 0))
    # fix index for self-avoid: store signed position along line
    lines.append(pts)
    for k in range(0, len(pts) - 1, 3):
        (ax, ay), (bx, by) = pts[k], pts[k + 1]
        dx, dy = bx - ax, by - ay
        l = math.hypot(dx, dy) or 1
        nx, ny = -dy / l * DSEP, dx / l * DSEP
        queue.append((ax + nx, ay + ny)); queue.append((ax - nx, ay - ny))
    random.shuffle(queue) if len(lines) % 50 == 0 else None

# --- colour per point: heat gradient from the burst, black vortex eyes -------
def ci(x, y):
    for cx, cy, st in vort:
        if math.hypot(x - cx, y - cy) < 7 + abs(st) / 250:
            return 7
    d = math.hypot(x - BX, y - BY)
    a = math.atan2(y - BY, x - BX)
    t = (d / 165) ** 0.62 - 0.05 + 0.10 * math.sin(3 * a + d / 25)
    return max(0, min(6, int(t * 7)))


layers = [[] for _ in PENS]
for pts in lines:
    cs = [ci(x, y) for x, y in pts]
    # absorb tiny runs (< 6 pts) into the previous colour to avoid confetti
    runs, start = [], 0
    for i in range(1, len(pts) + 1):
        if i == len(pts) or cs[i] != cs[start]:
            runs.append([cs[start], start, i]); start = i
    merged = []
    for r in runs:
        if merged and r[2] - r[1] < 6:
            merged[-1][2] = r[2]
        else:
            merged.append(r)
    for c, s0, s1 in merged:
        seg = pts[max(0, s0 - 1):s1]          # overlap one point -> no gaps
        if len(seg) >= 2:
            layers[c].append(seg)


def order(paths):                      # greedy nearest-neighbour, may reverse
    out, cur, rest = [], (0, 0), paths[:]
    while rest:
        best, bi, rev = 1e18, 0, False
        for i, p in enumerate(rest):
            for r, e in ((False, p[0]), (True, p[-1])):
                d = (e[0] - cur[0]) ** 2 + (e[1] - cur[1]) ** 2
                if d < best:
                    best, bi, rev = d, i, r
        p = rest.pop(bi)
        p = p[::-1] if rev else p
        out.append(p); cur = p[-1]
    return out


def d_of(p):
    # thin out points: keep every 2nd point (0.7 mm segments)
    q = p[::2] + ([p[-1]] if (len(p) - 1) % 2 else [])
    return "M" + "L".join(f"{x:.2f},{y:.2f}" for x, y in q)


parts = []
for (name, col), paths in zip(PENS, layers):
    body = "\n    ".join(f'<path d="{d_of(p)}"/>' for p in order(paths))
    parts.append(f'  <g inkscape:groupmode="layer" inkscape:label="{name}" stroke="{col}" '
                 f'fill="none" stroke-width="0.5" stroke-linecap="round" stroke-linejoin="round">\n    {body}\n  </g>')
    print(name, len(paths), "paths", f"{sum(len(p) for p in paths) * STEP / 1000:.1f} m")

svg = ('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" '
       'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="210mm" height="297mm" '
       'viewBox="0 0 210 297">\n' + "\n".join(parts) + "\n</svg>\n")
open(Path(__file__).with_name("vortex-source.svg"), "w", encoding="utf-8").write(svg)
