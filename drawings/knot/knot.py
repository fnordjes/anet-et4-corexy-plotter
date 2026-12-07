"""Good Knot: a trefoil rope in folded black lines, with lilac highlights. Seen from above, A4 portrait."""
import math, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "pipeline"))
import plot
R, PITCH, CX, CY = 21.5, 1.9, 105.0, 161.0          # rope radius, line spacing, centre on the sheet (mm)
unit = lambda a: a / np.linalg.norm(a, axis=-1, keepdims=True)
t = np.linspace(0, 2 * np.pi, 40001) + np.pi / 4
P = np.stack([(2 + np.cos(3*t)) * np.cos(2*t) * 26, (2 + np.cos(3*t)) * np.sin(2*t) * 32, -np.sin(3*t) * 32], -1)
s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
def rope(n, m):                                      # n rings, m points over the half that faces up
    q = np.linspace(0, s[-1], n, endpoint=False); C = np.stack([np.interp(q, s, P[:, k]) for k in range(3)], -1)
    T = unit(np.roll(C, -1, 0) - np.roll(C, 1, 0)); side = unit(np.cross(T, [0, 0, 1.])); up = np.cross(side, T)
    f = np.linspace(.0, np.pi, m); N = np.cos(f)[None, :, None] * side[:, None] + np.sin(f)[None, :, None] * up[:, None]
    return C[:, None] + R * N, N
mid = (P[:, :2].min(0) + P[:, :2].max(0)) / 2
px = .5; big, _ = rope(4000, 300); g = lambda a: (((a[..., :2] - mid + 160) / px).astype(int))
Z = np.full((640, 640), -1e9); k = g(big); np.maximum.at(Z, (k[..., 0], k[..., 1]), big[..., 2])
near = Z.copy()                                      # highest rope within about 6 mm: contact shadow
for _ in range(12):
    near = np.maximum.reduce([near] + [np.roll(near, d, a) for a in (0, 1) for d in (1, -1)])
n = round(s[-1] / PITCH); n += n % 2; M = 181
Q, N = rope(2 * n, M); k = g(Q); z = Q[..., 2]       # even rings = lines, odd = extra lines in the shade
vis = z >= Z[k[..., 0], k[..., 1]] - 4.5
light = unit(np.array([-.55, .5, .67])); half = unit(light + [0, 0, 1.])
diff = N @ light; spec = N @ half
dark = (diff < .12) | (near[k[..., 0], k[..., 1]] > z + 14)
xy = Q[..., :2] - mid + [CX, CY]
step = np.roll(xy, -2, 0) - xy; along = np.gradient(xy, axis=1); along /= np.linalg.norm(along, axis=-1, keepdims=True) + 1e-9
gap = abs(step[..., 0] * along[..., 1] - step[..., 1] * along[..., 0])   # distance to the next line on paper
ink = np.ones_like(vis)                              # leave lines out where they would merge into a blot
for r in range(2 * n):
    need = .0 if r % 16 == 0 else .12 if r % 8 == 0 else .28 if r % 4 == 0 else .55 if r % 2 == 0 else 1.15
    ink[r] = gap[r] >= need
def runs(mask, mn):
    i = np.where(mask)[0]
    return [(a[0], a[-1]) for a in np.split(i, np.where(np.diff(i) > 4)[0] + 1) if len(a) >= mn] if len(i) else []
def fold(rows, mask, mn, gap):                       # join neighbouring lines at alternating ends
    open_, out = [], []
    for c, r in enumerate(rows):
        nxt = []
        for a, b in runs(mask[r], mn):
            seg = xy[r, a:b+1]; best = None
            for o in open_:
                for e in (seg, seg[::-1]):
                    d = math.dist(o[-1][-1], e[0])
                    if d < gap and (best is None or d < best[0]): best = (d, o, e)
            if best: open_ = [o for o in open_ if o is not best[1]]; best[1].append(best[2]); nxt.append(best[1])
            else: nxt.append([seg if c % 2 else seg[::-1]])
        out += open_; open_ = nxt
    return [np.vstack(o) for o in out + open_]
start = int(np.argmin(z[::2].max(1))) * 2            # begin at the lowest, hidden part of the rope
rows = [(start + 2*i) % (2*n) for i in range(n)]
black = fold(rows, vis & ink, 6, 5.5) + fold([r + 1 for r in rows], vis & ink & dark, 10, 0)
lilac = fold(rows[::2], vis & (spec > .93) & ~dark, 12, 9)
def simp(p, e):
    keep, st = {0, len(p)-1}, [(0, len(p)-1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        w = p[b]-p[a]; q = p[a+1:b]-p[a]; L = np.hypot(*w); d = abs(w[0]*q[:, 1]-w[1]*q[:, 0])/L if L > 1e-6 else np.hypot(q[:, 0], q[:, 1]); i = int(d.argmax())
        if d[i] > e: i += a+1; keep.add(i); st += [(a, i), (i, b)]
    return p[sorted(keep)]
def order(S):
    S, out, p = list(S), [], (0, 297)
    while S:
        i = min(range(len(S)), key=lambda i: min(math.dist(p, S[i][0]), math.dist(p, S[i][-1]))); a = S.pop(i)
        if math.dist(p, a[-1]) < math.dist(p, a[0]): a = a[::-1]
        out.append(a); p = a[-1]
    return out
def gcode(name, S, speed, dwell):
    S = order([simp(a, .03) for a in S]); L = sum(np.hypot(*np.diff(a, axis=0).T).sum() for a in S)
    o = ["G21", "G90", "M400", "M280 P0 S65", "G4 P350", "G28 X Y"]
    for a in S:
        o += [f"G0 X{a[0][0]:.2f} Y{a[0][1]:.2f} F6000", "M400", "M280 P0 S95", f"G4 P{dwell}"] + [f"G1 X{x:.2f} Y{y:.2f} F{speed}" for x, y in a[1:]] + ["M400", "M280 P0 S65", f"G4 P{dwell}"]
    x = plot.prime_pen("\n".join(o + ["G0 X0 Y297.0"]) + "\n", 65, 95); (H / f"{name}.gcode").write_text(x); b = np.vstack(S)
    print(name, plot.check_gcode(x, pen_down=95), len(S), "strokes", f"{L/1000:.1f} m", "X %.0f..%.0f Y %.0f..%.0f" % (b[:, 0].min(), b[:, 0].max(), b[:, 1].min(), b[:, 1].max()), f"~{L/speed + len(S)*(dwell*2+500)/60000 + .4:.0f} min")
gcode("knot-1-lilac", lilac, 1800, 250); gcode("knot-2-black", black, 2400, 200)
