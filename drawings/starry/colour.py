"""Lit windows and the visible roof of our half. Used by crazy.py."""
import sys, math, os
H0 = os.path.dirname(os.path.abspath(__file__))
exec(open(f"{H0}/draw.py", encoding="utf-8").read())          # ids, depth, sample(), px(), runs() ...

def erode(m, n):
    for _ in range(n):
        for ax in (0, 1):
            for d in (1, -1): m = m & np.roll(m, d, ax)
    return m
def fold(rows, gap):                                           # rows: list of lists of polylines, joined at alternating ends
    open_, out = [], []
    for c, segs in enumerate(rows):
        nxt = []
        for seg in segs:
            best = None
            for o in open_:
                for e in (seg, seg[::-1]):
                    d = math.dist(o[-1][-1], e[0])
                    if d < gap and (best is None or d < best[0]): best = (d, o, e)
            if best: open_ = [o for o in open_ if o is not best[1]]; best[1].append(best[2]); nxt.append(best[1])
            else: nxt.append([seg if c % 2 else seg[::-1]])
        out += open_; open_ = nxt
    return [np.vstack(o) for o in out + open_]

grp = np.array([m["group"] for m in D["meshes"]]); tname = np.array(names)[mat]
pane_tri = (tname == "glass") | ((tname == "frameDark") & (grp[owner] == "roof"))
hit = ids >= 0; pane = np.zeros((H, W), bool); pane[hit] = pane_tri[ids[hit]]
pane = erode(pane, 7); rows = []
for x in range(0, W, 19):
    rows.append([np.array([[x, a], [x, b]], float) for a, b in runs(pane[:, x], 2) if b - a > 12])
yellow = fold(rows, 70)

roofpx = np.zeros((H, W), bool); roofpx[hit] = (tname[ids[hit]] == "roof"); roofpx = erode(roofpx, 5)
def roofrow(*pts):
    P, M_ = [], []
    for a, b in zip(pts, pts[1:]):
        z = sample(a, b)
        if z is None: continue
        p, w = z; P.append(p); M_.append(inside(p) & (abs(w - depth[px(p)]) < .03 + w*.001) & roofpx[px(p)])
    p, m = np.vstack(P), np.concatenate(M_)
    return [p[np.r_[a:b:25, b]] for a, b in runs(m, 5) if b - a > 40]
red = fold([roofrow((x, 8.751, 3.92), (x, 3.321, 7.99)) for x in np.arange(-.135, 11.1, .33)], 75)
red += fold([roofrow((x, 8.801, 3.92), (x, 5.751, 7.45)) for x in np.arange(8.215, 10.98, .33)], 60)
