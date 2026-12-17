"""The house from Starry Knot (same model and view, starry/draw.py), as outline plus hatching: warm light, cool shade.
Fine black outline on top; under it two felt tips: orange on the surfaces the sun only grazes, blue on everything in
shade (dense on the house, sparser on its cast shadow on the lawn). Faces in full sun and the sky stay paper.
Each hatched patch is folded into as few strokes as possible and stays clear of the outlines.

Usage: python house_hatch.py ../build/house.json out-prefix
writes <out-prefix>-1-orange.svg, -2-blue.svg, -3-black.svg, on a portrait A4 sheet (picture landscape, top on the left)
"""
import math, os, sys
import numpy as np
src, pre = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], src, os.path.join(HERE, '..', 'build', 'house-lines.svg')]
SUN_DIR = [float(v) for v in os.environ.get('HOUSE_SUN', '18,10,8').split(',')]   # towards the sun: low evening sun from the right
exec(open(os.path.join(HERE, '..', 'starry', 'draw.py'), encoding='utf-8').read().replace('SUN = np.array([-18, 26, 20.])', 'SUN = np.array(SUN_DIR)'))   # ids, nn, shade, lines, S, MG ...

GAP = 9                                                  # px (0.9 mm): felt line centres stay this far from any edge
def erode(m, n):
    for _ in range(n):
        for ax in (0, 1):
            for d in (1, -1): m = m & np.roll(m, d, ax)
    return m

lum = (nn @ SUN)
house = ids >= 0
lawnshade = inb & (ids == -2) & (smap[q[..., 1], q[..., 0]] > P3 @ SUN + .16)
blue_house = shade & house
tn = np.array(names)[mat]; glass = np.zeros((H, W), bool); glass[house] = tn[ids[house]] == 'glass'
orange = house & ~shade & ~glass
blue_house &= ~glass                                     # windows stay paper: they catch the evening light
# keep each patch to one surface: an edge in the id map splits patches
face = np.where(house, ids, -1); edge = np.zeros((H, W), bool)
for ax in (0, 1):
    a, b = face, np.roll(face, 1, ax)
    same = (a == b)
    m = (a >= 0) & (b >= 0) & ~same
    ia, ib = a[m], b[m]; d = (nrm[ia] * nrm[ib]).sum(1)
    same[m] = (mat[ia] == mat[ib]) & (abs(d) > .995) & (abs(off[ia] - np.sign(d) * off[ib]) < .04)
    edge |= ~same
outl = np.zeros((H, W), bool)                            # the drawn outlines, so hatching keeps off them
for l in lines['outline']:
    l = np.asarray(l); n = int(max(2, np.hypot(*(l[-1] - l[0])) + 2)) if len(l) == 2 else 0
    pts = np.vstack([l[0] + (l[1] - l[0]) * t for t in np.linspace(0, 1, n)[:, None]]) if n else l
    y, x = np.clip(pts[:, 1].astype(int), 0, H - 1), np.clip(pts[:, 0].astype(int), 0, W - 1); outl[y, x] = True
keep = ~edge
for _ in range(2): keep = keep & np.roll(keep, 1, 0) & np.roll(keep, -1, 0) & np.roll(keep, 1, 1) & np.roll(keep, -1, 1)
for _ in range(GAP):
    outl = outl | np.roll(outl, 1, 0) | np.roll(outl, -1, 0) | np.roll(outl, 1, 1) | np.roll(outl, -1, 1)


def mhatch(mask, sp_mm, ang_deg, foldgap_mm):
    """Parallel lines sp_mm apart across a pixel mask, folded where the turn stays inside the mask. Returns mm polylines."""
    a = math.radians(ang_deg); d = np.array([math.cos(a), math.sin(a)]); nv = np.array([-d[1], d[0]])
    corners = np.array([[0, 0], [W, 0], [0, H], [W, H]]); cs = corners @ nv; ts = corners @ d
    t = np.arange(ts.min(), ts.max(), 1.0); rows = []
    for c in np.arange(cs.min(), cs.max(), sp_mm * S):
        p = c * nv + t[:, None] * d; ok = (p[:, 0] >= 0) & (p[:, 0] < W) & (p[:, 1] >= 0) & (p[:, 1] < H)
        mk = np.zeros(len(t), bool); pi = p[ok].astype(int); mk[ok] = mask[pi[:, 1], pi[:, 0]]
        rows.append([p[[i, j]] for i, j in runs(mk, 1) if j - i > 12])
    wide = mask | np.roll(mask, 1, 0) | np.roll(mask, -1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)
    def inside_mask(p0, p1):
        n = int(np.hypot(*(p1 - p0))) + 2; s = p0 + (p1 - p0) * np.linspace(0, 1, n)[:, None]
        s = s.astype(int)
        return ((s[:, 0] >= 0) & (s[:, 0] < W) & (s[:, 1] >= 0) & (s[:, 1] < H)).all() and wide[s[:, 1], s[:, 0]].all()
    open_, out = [], []
    for segs in rows:
        nxt = []
        for seg in segs:
            best = None
            for o in open_:
                for e in (seg, seg[::-1]):
                    dd = math.dist(o[-1][-1], e[0])
                    if dd < foldgap_mm * S and (best is None or dd < best[0]) and inside_mask(o[-1][-1], e[0]): best = (dd, o, e)
            if best: open_ = [o for o in open_ if o is not best[1]]; best[1].append(best[2]); nxt.append(best[1])
            else: nxt.append([seg])
        out += open_; open_ = nxt
    return [np.vstack(o) / S + MG for o in out + open_]


def clean(m): return erode(m & keep, GAP) & ~outl
OR = mhatch(clean(orange & (lum >= .45)), 3.6, -38, 9) + mhatch(clean(orange & (lum < .45)), 2.4, -38, 6.5)
BL = mhatch(clean(blue_house), 2.0, 52, 5.0) + mhatch(clean(lawnshade), 3.6, 52, 9.0)
plen = lambda l: np.hypot(*np.diff(l, axis=0).T).sum()
OR = [l for l in OR if plen(l) > 3]; BL = [l for l in BL if plen(l) > 3]
x0, y0, x1, y1 = MG, MG, PW - MG, PH - MG - 7            # a thin frame holds the lawn shadow; room below it to sign
from shapely.geometry import LineString, box
def clip(ls, inset):
    fr = box(x0 + inset, y0 + inset, x1 - inset, y1 - inset); out = []
    for l in ls:
        g = LineString(l).intersection(fr)
        out += [np.array(p.coords) for p in getattr(g, 'geoms', [g]) if p.geom_type == 'LineString' and p.length > 1]
    return out
OR, BL = clip(OR, 1.2), clip(BL, 1.2)
BK = clip([np.asarray(l) / S + MG for l in lines['outline']], 0) + [np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])]

def portrait(ls):                                        # landscape mm -> portrait sheet, picture top on the left
    return [[(y, 297 - x) for x, y in l] for l in ls]
sys.path.insert(0, os.path.join(HERE, '..'))
from hatchkit import write_svg
write_svg(pre + '-1-orange.svg', portrait(OR), '#f47a20', 1.3)
write_svg(pre + '-2-blue.svg', portrait(BL), '#1f4fa8', 1.3)
write_svg(pre + '-3-black.svg', portrait(BK), '#111111', .35)
