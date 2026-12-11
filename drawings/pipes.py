"""Pipes: three pipes grow through an invisible 3D grid, each in its own felt-tip colour, turning at right angles with
a ball at every bend, tangled in front of and behind each other. Seen in perspective, ray-cast for hidden lines.

Roundness comes from lines on the surface: along each pipe (constant angle around it) and in rings around each ball
(about the axis halfway between the light and the eye, so the rings centre on the highlight and are seen nearly round). Lines are tight in shadow, wide in half-light, absent in the highlight; the silhouettes
are always drawn. A line stops GAP short of anything in front of it, so no colour runs over another.

Drawn in A4 coordinates (box below, signature at baseline 285) and then scaled by A3 = 1.12 onto the A3 sheet with
rescale.py; spacings and the gap are given as plotted and divided by that.

Usage: python pipes.py seed out-prefix      writes <out-prefix>-1-green.svg, -2-orange.svg, -3-blue.svg
"""
import sys, json, math, random
import numpy as np

seed, pre = int(sys.argv[1]), sys.argv[2]
rng = random.Random(seed)
A3 = 1.12                                                    # the later scale onto A3
BOX = (10, 14, 200, 270)                                     # x0 y0 x1 y1, mm on the A4 page
PX = .1                                                      # ray-cast pixel, mm
N = (5, 7, 5)                                                # grid cells x (right), y (up), z (towards the viewer)
R_PIPE, R_BALL = .24, .34                                    # in cells
STEPS = 24                                                   # cells per pipe at most
LIGHT = np.array([-.45, .75, .5]); LIGHT /= np.linalg.norm(LIGHT)
TIGHT, WIDE, HIGH = 1.9, 3.8, .88                            # plotted spacing in full shadow / at lum HIGH; above HIGH none
GAP = 1.8                                                    # plotted gap to anything in front (pen 68 is 1.3 mm wide)
COLOURS = [('1-green', '#8ccf5a'), ('2-orange', '#f47a20'), ('3-blue', '#1f4fa8')]

# ---- the pipes: random walks through the grid, never sharing a cell
DIRS = [np.array(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
used = set()
free = lambda c: all(0 <= c[i] < N[i] for i in range(3)) and tuple(c) not in used
pipes = []
for p in range(3):
    while True:
        c = np.array([rng.randrange(n) for n in N])
        if free(c): break
    used.add(tuple(c)); nodes = [c.copy()]; d = rng.choice(DIRS); cells = 1
    while cells < STEPS:
        opts = [e for e in DIRS if abs(e @ d) == 0 and free(c + e)]
        if free(c + d) and (rng.random() < .6 or not opts): e = d
        elif opts: e = rng.choice(opts)
        else: break
        run = rng.randint(1, 3) if e is not d else 1
        moved = False
        for _ in range(run):
            if not free(c + e) or cells >= STEPS: break
            c = c + e; used.add(tuple(c)); cells += 1; moved = True
        if not moved: break
        if e is not d or len(nodes) == 1: nodes.append(c.copy())
        else: nodes[-1] = c.copy()
        d = e
    pipes.append([n.astype(float) for n in nodes])
print('pipe cells', [sum(int(np.abs(b - a).sum()) for a, b in zip(q, q[1:])) + 1 for q in pipes], 'bends', [len(q) - 2 for q in pipes])

# primitives: ('c', pipe, a, b) cylinders between bends, ('s', pipe, centre) balls at bends and ends
prims = []
for p, q in enumerate(pipes):
    for i, n in enumerate(q):
        prims.append(('s', p, n))
        if i: prims.append(('c', p, q[i - 1], n))
adj = [set() for _ in prims]                                  # touching parts of the same pipe: no gap between them
for i, a in enumerate(prims):
    for j, b in enumerate(prims):
        if a[1] == b[1] and abs(i - j) <= 1: adj[i].add(j)

# ---- camera: perspective, a little from the left and above
centre = (np.array(N) - 1) / 2
CAM = centre + np.array([-1.6, 2.2, 13.0])
fwd = centre - CAM; fwd /= np.linalg.norm(fwd)
right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right); up = np.cross(right, fwd)
def proj(P):                                                  # world -> normalised screen (x right, y down)
    v = P - CAM; z = v @ fwd
    return np.stack([(v @ right) / z, -(v @ up) / z], -1), z
ext = []
for pr in prims:
    pts = [pr[2]] if pr[0] == 's' else [pr[2], pr[3]]
    for c in pts:
        for e in DIRS: ext.append(c + e * R_BALL)
ext = proj(np.array(ext))[0]
lo, hi = ext.min(0), ext.max(0)
K = min((BOX[2] - BOX[0]) / (hi[0] - lo[0]), (BOX[3] - BOX[1]) / (hi[1] - lo[1]))
OFF = np.array([(BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2]) - K * (lo + hi) / 2
mm = lambda P: (lambda s: (s[0] * K + OFF, s[1]))(proj(P))    # world -> (page mm, depth)

# ---- ray cast: depth (distance from the camera) and part index per pixel
W, H = int(210 / PX), int(297 / PX)
Z = np.full((H, W), np.inf, np.float32); ID = np.full((H, W), -1, np.int16)
for k, pr in enumerate(prims):
    if pr[0] == 's': box_pts = np.array([pr[2] + e * R_BALL for e in DIRS])
    else: box_pts = np.array([c + e * R_PIPE * 1.2 for c in (pr[2], pr[3]) for e in DIRS])
    b = mm(box_pts)[0]
    x0, y0 = np.floor(b.min(0) / PX).astype(int) - 2; x1, y1 = np.ceil(b.max(0) / PX).astype(int) + 2
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W), min(y1, H)
    if x0 >= x1 or y0 >= y1: continue
    gx, gy = np.meshgrid((np.arange(x0, x1) + .5) * PX, (np.arange(y0, y1) + .5) * PX)
    sx, sy = (gx - OFF[0]) / K, (gy - OFF[1]) / K
    D = fwd + sx[..., None] * right - sy[..., None] * up; D /= np.linalg.norm(D, axis=-1, keepdims=True)
    if pr[0] == 's':
        oc = CAM - pr[2]; bb = D @ oc; cc = oc @ oc - R_BALL ** 2; disc = bb * bb - cc
        t = np.where(disc > 0, -bb - np.sqrt(np.maximum(disc, 0)), np.inf)
    else:
        A, B = pr[2], pr[3]; u = (B - A) / np.linalg.norm(B - A); h = np.linalg.norm(B - A)
        oc = CAM - A; dp = D - (D @ u)[..., None] * u; op = oc - (oc @ u) * u
        a = (dp * dp).sum(-1); bb = dp @ op; cc = op @ op - R_PIPE ** 2; disc = bb * bb - a * cc
        t = np.where((disc > 0) & (a > 1e-9), (-bb - np.sqrt(np.maximum(disc, 0))) / np.maximum(a, 1e-9), np.inf)
        s = (oc @ u) + t * (D @ u); t = np.where((s >= 0) & (s <= h), t, np.inf)
    zs, ids = Z[y0:y1, x0:x1], ID[y0:y1, x0:x1]
    m = t < zs; zs[m] = t[m]; ids[m] = k
print('covered %.0f %%' % (100 * np.isfinite(Z).mean()))

# ---- visibility of points on part k: hidden if a part in front covers the point, or comes within GAP of it
g = GAP / A3 / PX; OFFS = [(0, 0)] + [(round(g * math.cos(a) * f), round(g * math.sin(a) * f)) for f in (.5, 1) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
ADJ = [np.array(sorted(a)) for a in adj]
def visible(P, k):
    s, _ = mm(P); dist = np.linalg.norm(P - CAM, axis=-1)
    ix, iy = (s[:, 0] / PX).astype(int), (s[:, 1] / PX).astype(int); ok = np.ones(len(P), bool)
    for n, (dx, dy) in enumerate(OFFS):
        jx, jy = np.clip(ix + dx, 0, W - 1), np.clip(iy + dy, 0, H - 1)
        z, i = Z[jy, jx], ID[jy, jx]
        if n == 0: ok &= ~((i != k) & (z < dist - .01))                 # anything in front at the point itself
        else: ok &= ~(~np.isin(i, ADJ[k]) & (i >= 0) & (z < dist - .05))  # other parts in front, near it
    return ok, s

def runs(P, k):
    ok, s = visible(P, k); out = []; cur = []
    for v, q in zip(ok, s):
        if v: cur.append(q)
        elif cur: out.append(cur); cur = []
    if cur: out.append(cur)
    return [r for r in out if len(r) > 1 and np.linalg.norm(np.diff(np.array(r), axis=0), axis=1).sum() * A3 > 1.2]

def spacing(l):                                               # plotted spacing for a lit fraction, None in the highlight
    return None if l > HIGH else TIGHT + (WIDE - TIGHT) * max(l, 0) / HIGH

def basis(u):
    a = np.cross(u, [0, 1, 0] if abs(u[1]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); return a, np.cross(u, a)

lines = {p: [] for p in range(3)}
for k, pr in enumerate(prims):
    if pr[0] == 'c':
        A, B = pr[2], pr[3]; h = np.linalg.norm(B - A); u = (B - A) / h; e1, e2 = basis(u)
        mid = (A + B) / 2; V = CAM - mid; Vp = V - (V @ u) * u; Vp /= np.linalg.norm(Vp)
        kmm = K / ((mid - CAM) @ fwd)                         # page mm per world unit here
        tv = math.atan2(Vp @ e2, Vp @ e1); edge = math.pi / 2 - .06
        n_s = max(2, int(h * kmm / .35))
        th = tv - edge; done = False
        while not done:
            if th >= tv + edge: th, done = tv + edge, True
            n = math.cos(th) * e1 + math.sin(th) * e2; l = float(n @ LIGHT); cv = max(float(n @ Vp), .15)
            sp = spacing(l); silhouette = done or abs(th - (tv - edge)) < 1e-9
            if sp is not None or silhouette:
                P = A + np.outer(np.linspace(0, h, n_s), u) + R_PIPE * n
                lines[pr[1]] += runs(P, k)
            th += (sp or WIDE) / A3 / (kmm * R_PIPE * cv)
    else:
        c = pr[2]; kmm = K / ((c - CAM) @ fwd)
        w = CAM - c; dcam = np.linalg.norm(w); w /= dcam; wa, wb = basis(w)
        hx = LIGHT + w; hx /= np.linalg.norm(hx); a, b = basis(hx)    # rings about the highlight
        ps = np.linspace(0, 2 * math.pi, max(24, int(2 * math.pi * R_BALL * kmm / .35)))
        phi = .25
        while phi < math.pi / 2 + .6:
            ring = c + R_BALL * (math.cos(phi) * hx + math.sin(phi) * (np.outer(np.cos(ps), a) + np.outer(np.sin(ps), b)))
            nrm = (ring - c) / R_BALL; l = float(np.clip(nrm @ LIGHT, 0, 1).mean()); sp = spacing(l)
            facing = max(float(np.clip(nrm @ w, 0, 1).mean()), .2)            # rings seen edge-on near the outline
            if sp is not None: lines[pr[1]] += runs(ring, k)
            phi += (sp or WIDE) / A3 / (kmm * R_BALL * facing)
        cs = R_BALL / dcam + .03; ss = math.sqrt(1 - cs * cs)  # the outline, a hair inside the silhouette
        P = c + R_BALL * (cs * w + ss * (np.outer(np.cos(ps), wa) + np.outer(np.sin(ps), wb)))
        lines[pr[1]] += runs(P, k)

for p, (name, col) in enumerate(COLOURS):
    ls = lines[p]
    open(f'{pre}-{name}.svg', 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
        f'<g fill="none" stroke="{col}" stroke-width=".5">' + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls) + '</g></svg>')
    print(name, len(ls), 'lines, %.1f m' % (sum(np.linalg.norm(np.diff(np.array(l), axis=0), axis=1).sum() for l in ls) / 1000))
