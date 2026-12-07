"""Blanket -> black fabric lines + marker highlights, as G-code and preview."""
import numpy as np, os, math, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, f"{H}/../../pipeline"); import plot
P = np.load(f"{H}/cloth.npy")
AREA = (2, 214, -9, 300)                  # machine mm, inside the corrected area
EL = math.radians(58); LIGHT = np.array([-.58, .05, .82]); LIGHT /= np.linalg.norm(LIGHT)
K = 6; HALF = 2.0                          # upsampling; marker pitch helper
def blur(a, n):
    for _ in range(n):
        for ax in (0, 1):
            b = np.concatenate([a.take([0], ax), a, a.take([-1], ax)], ax); m = a.shape[ax]
            a = .25*b.take(range(m), ax) + .5*a + .25*b.take(range(2, m+2), ax)
    return a
def up(a, ax, t):                          # Catmull-Rom at positions t
    n = a.shape[ax]; i = np.clip(np.floor(t).astype(int), 0, n-2); f = t - i; sh = [1]*a.ndim; sh[ax] = -1; f = f.reshape(sh)
    g = lambda o: a.take(np.clip(i+o, 0, n-1), ax)
    return .5*(2*g(0) + (g(1)-g(-1))*f + (2*g(-1)-5*g(0)+4*g(1)-g(2))*f**2 + (3*g(0)-g(-1)-3*g(1)+g(2))*f**3)
P = blur(P, 1); NX, NY = P.shape[:2]
ti = np.linspace(0, NX-1, (NX-1)*K+1); tj = np.linspace(0, NY-1, (NY-1)*K+1); Q = up(up(P, 0, ti), 1, tj)
N = np.cross(np.gradient(Q, axis=0), np.gradient(Q, axis=1)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
N = blur(N, 6); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
u = Q[..., 0]; v = Q[..., 1]*math.sin(EL) + Q[..., 2]*math.cos(EL); d = -Q[..., 1]*math.cos(EL) + Q[..., 2]*math.sin(EL)
W, T = AREA[1]-AREA[0], AREA[3]-AREA[2]; sc = min(W/np.ptp(u), T/np.ptp(v)); print("scale", round(sc, 3), "size", np.ptp(u)*sc, np.ptp(v)*sc)
u = (u - (u.min()+u.max())/2)*sc + (AREA[0]+AREA[1])/2; v = (v - (v.min()+v.max())/2)*sc + (AREA[2]+AREA[3])/2; d = d*sc
px = .7; ix = ((u+10)/px).astype(int); iy = ((v+40)/px).astype(int); Z = np.full((ix.max()+3, iy.max()+3), -1e9); np.maximum.at(Z, (ix, iy), d)
vis = d >= Z[ix, iy] - 2.2
VIEW = np.array([0, -math.cos(EL), math.sin(EL)]); facing = (N @ VIEW) > .04; vis &= facing
Hv = LIGHT + VIEW; Hv /= np.linalg.norm(Hv); diff = N @ LIGHT; spec = N @ Hv
print("diff pct", np.percentile(diff[vis], [5, 25, 50, 75, 95]).round(2), "spec", np.percentile(spec[vis], [50, 75, 90, 95]).round(3))
def runs(mask, gap, mn):
    idx = np.where(mask)[0]
    if not len(idx): return []
    sp = np.split(idx, np.where(np.diff(idx) > gap)[0] + 1); return [(s[0], s[-1]) for s in sp if s[-1]-s[0] >= mn]
def simp(p, e=.03):
    p = np.asarray(p); keep = [0, len(p)-1]; st = [(0, len(p)-1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        w = p[b]-p[a]; q = p[a+1:b]-p[a]; L = np.hypot(*w); dd = abs(w[0]*q[:, 1]-w[1]*q[:, 0])/L if L > 1e-6 else np.hypot(q[:, 0], q[:, 1])
        k = int(dd.argmax())
        if dd[k] > e: k += a+1; keep.append(k); st += [(a, k), (k, b)]
    return p[sorted(keep)]
pts = np.stack([u, v], -1)
STEP = 9                                   # fine rows per black line (K rows = 2 mm of cloth)
black = []; cur = None
for n, j in enumerate(range(0, pts.shape[1], STEP)):
    R = runs(vis[:, j], 5, 8); segs = [pts[a:b+1, j] for a, b in R]; ends = [(a, b) for a, b in R]
    if n % 2: segs = [s[::-1] for s in segs[::-1]]; ends = [(b, a) for a, b in ends[::-1]]
    for s in segs:
        if cur is not None and math.dist(cur[-1], s[0]) < 4.5 and (s is segs[0]): cur = np.vstack([cur, s])
        else:
            if cur is not None: black.append(cur)
            cur = s
black.append(cur)
dark = []                                  # shadows: extra lines half way between
for n, j in enumerate(range(STEP//2, pts.shape[1], STEP)):
    for a, b in runs(vis[:, j] & (diff[:, j] < .38), 3, 18): s = pts[a:b+1, j]; dark.append(s if n % 2 else s[::-1])
TH = .865
ns = {"__file__": f"{H}/cloth.py"}; src = open(f"{H}/cloth.py", encoding="utf-8").read().split("X, Y = np.meshgrid")[0]
exec(src.replace("[p[..., 2], body(p)]", "[body(p)]"), ns)   # the shapes without the floor
lift = (ns["sdf"](Q) < 4) & (Q[..., 2] > 20)
hi = []                                    # highlights: along the fabric lines
for n, j in enumerate(range(STEP, pts.shape[1], STEP*2)):
    for a, b in runs(vis[:, j] & (spec[:, j] > TH) & lift[:, j], 25, 36): s = pts[a:b+1, j]; hi.append(s if n % 2 else s[::-1])
def order(S):
    S = list(S); out = []; p = np.array([0, 297.])
    while S:
        k = min(range(len(S)), key=lambda i: min(math.dist(p, S[i][0]), math.dist(p, S[i][-1]))); s = S.pop(k)
        if math.dist(p, s[-1]) < math.dist(p, s[0]): s = s[::-1]
        out.append(s); p = s[-1]
    return out
black = order([simp(s) for s in black + dark]); hi = order([simp(s, .1) for s in hi])
def gcode(name, S, speed, dwell):
    g = ["G21", "G90", "M400", "M280 P0 S65", "G4 P350", "G28 X Y"]; L = tr = 0; p = (0, 297)
    for s in S:
        assert s[:, 0].min() >= 0 and s[:, 0].max() <= 216 and s[:, 1].min() >= -29 and s[:, 1].max() <= 302, name
        g += [f"G0 X{s[0][0]:.2f} Y{s[0][1]:.2f} F6000", "M400", "M280 P0 S95", f"G4 P{dwell}"] + [f"G1 X{x:.2f} Y{y:.2f} F{speed}" for x, y in s[1:]] + ["M400", "M280 P0 S65", f"G4 P{dwell}"]
        L += np.hypot(*np.diff(s, axis=0).T).sum(); tr += math.dist(p, s[0]); p = s[-1]
    g.append("G0 X0 Y297.0 F6000"); open(f"{H}/sleeper-{name}.gcode", "w").write(plot.prime_pen("\n".join(g)+"\n", 65, 95))
    print(name, "strokes", len(S), f"{L/1000:.1f} m ~{L/speed + tr/6000 + len(S)*(2*dwell/1000+.15)/60 + .3:.0f} min")
gcode("1-marker", hi, 1800, 350); gcode("2-black", black, 2400, 150)
def path(s): return "M" + "L".join(f"{x:.2f} {302-y:.2f}" for x, y in s)
o = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 216 331" width="864" height="1324"><rect width="216" height="331" fill="#fff"/>'
o += "".join(f'<path d="{path(s)}" fill="none" stroke="#eaff2e" stroke-width="3.5"/>' for s in hi) + "".join(f'<path d="{path(s)}" fill="none" stroke="#111" stroke-width=".4" stroke-linejoin="round"/>' for s in black)
open(f"{H}/preview.svg", "w").write(o + "</svg>")
import vpype_cli                           # title left, signature right, under the blanket
x0, x1 = (min(s[:, 0].min() for s in black), max(s[:, 0].max() for s in black)); BASE = -22
doc = vpype_cli.execute(f'text -f scripts -s 7mm -p {x0+1:.1f}mm 100mm -a left "Sleeper" text -f scripts -s 7mm -p {x1-1:.1f}mm 100mm -a right "claude" linemerge')
mm = 25.4/96; sign = order([np.array([[z.real*mm, BASE + 100 - z.imag*mm] for z in l]) for layer in doc.layers.values() for l in layer])
b = np.vstack(sign); print("sign X", b[:, 0].min().round(1), b[:, 0].max().round(1), "Y", b[:, 1].min().round(1), b[:, 1].max().round(1), "| blanket Y", min(s[:, 1].min() for s in black).round(1), max(s[:, 1].max() for s in black).round(1), "X", x0.round(1), x1.round(1), "| marker Y", min(s[:, 1].min() for s in hi).round(1))
gcode("3-sign", sign, 1200, 350)
o += "".join(f'<path d="{path(s)}" fill="none" stroke="#111" stroke-width=".4"/>' for s in sign)
open(f"{H}/preview.svg", "w").write(o + "</svg>")
