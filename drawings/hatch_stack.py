"""Stack: hatch stack.mjs geometry for one black felt tip (pen 68) on light paper. Ink is shade: lit faces stay
bare paper (tops), the half-dark side sparse, the dark side and shadows on faces dense; the floor is not drawn, only the cast
shadows on it, crosshatched. Each face region is one folded line where possible.

Usage: python hatch_stack.py geometry.json out-prefix [width height centre-x centre-y [fit.json]]
(the picture's box, mm; fit.json: fit another geometry's faces instead, to frame a series alike)
"""
import json, sys, math
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
src, pre = sys.argv[1], sys.argv[2]; BW, BH, CX, CY = map(float, sys.argv[3:7]) if len(sys.argv) > 6 else (150, 175, 100, 120)
INS = .8                                                    # keep the 1.3 mm line inside the face
SPARSE, DENSE = 3.2, 1.7                                    # hatch spacing, mm (pen 68, bold)
G = json.load(open(src))
pts = [p for f in json.load(open(sys.argv[7]) if len(sys.argv) > 7 else G)["faces"] for p in f["q"]]                 # fit the stack; its shadow may run to the frame
x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
k = min(BW / (x1 - x0), BH / (y1 - y0)); T = lambda p: [CX + (p[0] - (x0 + x1) / 2) * k, CY + (p[1] - (y0 + y1) / 2) * k]
G['ground'] = [[T(p) for p in q] for q in G['ground']]; G['floor']['q'] = [T(p) for p in G['floor']['q']]
for f in G['faces']: f['q'] = [T(p) for p in f['q']]; f['shadows'] = [[T(p) for p in q] for q in f['shadows']]
for o in G['order']: o['p'] = [T(p) for p in o['p']]
FRAME = box(15, 22, 195, 258)                               # the picture's edge on the A4 sheet


def poly(p):
    q = Polygon(p); return q if q.is_valid else q.buffer(0)
def polys(g):
    return [x for x in getattr(g, 'geoms', [g]) if x.geom_type == 'Polygon' and x.area > 3]
def lines(g):
    return [x for x in getattr(g, 'geoms', [g]) if x.geom_type == 'LineString' and x.length > 1.0]


def fold(segs_by_line, reg, maxgap):
    """Serpentine: join each hatch line to the next one along the region's edge."""
    cover = reg.buffer(.08); out = []; cur = None; last = -9
    pool = [[i, list(s.coords)] for i, ss in enumerate(segs_by_line) for s in ss]
    while pool:
        pick = None
        if cur:
            e = cur[-1]
            for j, (i, c) in enumerate(pool):
                if i != last + 1: continue
                for r in (0, 1):
                    s = c[-1] if r else c[0]; d = math.dist(e, s)
                    if d < maxgap and (pick is None or d < pick[0]) and cover.covers(LineString([e, s])): pick = (d, j, r)
        if pick:
            i, c = pool.pop(pick[1]); cur += c[::-1] if pick[2] else c; last = i
        else:
            if cur: out.append(cur)
            i, c = pool.pop(0); cur = list(c); last = i
    if cur: out.append(cur)
    return out


def facehatch(f, reg, sp, along):
    """Hatch lines run parallel to one pair of the face's edges, in perspective."""
    a, b, c, d = f['q']
    up = lambda i, j: abs(f['v'][i][1] - f['v'][j][1])
    vert = up(0, 3) > up(0, 1)
    if (along != vert) if abs(f['ny']) < .5 else along: a, b, c, d = b, c, d, a
    w = poly(f['q']).area / max(.1, (math.dist(a, d) + math.dist(b, c)) / 2); n = max(2, round(w / sp))
    res = []
    for pg in polys(reg):
        in_ = pg.buffer(-INS); sl = []
        for i in range(n):
            t = (i + .5) / n
            l = LineString([(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), (d[0] + (c[0] - d[0]) * t, d[1] + (c[1] - d[1]) * t)])
            sl.append(lines(l.intersection(in_)))
        res += fold(sl, in_, sp * 2.8)
    return res


front = Polygon(); vis = {}
for o in reversed(G['order']):
    p = poly(o['p']); vis.setdefault(o['f'], []).append(p.difference(front)); front = unary_union([front, p.buffer(.002)])
out = []
for i, vs in vis.items():
    f = G['faces'][i]; v = unary_union([x.buffer(.004) for x in vs])
    sh = unary_union([poly(s) for s in f['shadows']]).intersection(v) if f['shadows'] and f['lum'] > 1e-6 else Polygon()
    lit = v.difference(sh)
    if f['lum'] <= -.5: out += facehatch(f, lit, DENSE, f['ny'] > .5)
    elif f['lum'] <= 0: out += facehatch(f, lit, SPARSE, f['ny'] > .5)
    if not sh.is_empty: out += facehatch(f, sh, DENSE, True)
shadow = unary_union([poly(p) for p in G['ground']]).intersection(FRAME).difference(front.buffer(INS))
def linehatch(reg, sp, ang):
    """Parallel lines at angle ang (radians, on the paper), folded into one line per region where possible."""
    from shapely import affinity
    res = []
    for pg in polys(reg):
        r = affinity.rotate(pg, -ang, origin=(0, 0), use_radians=True).buffer(-INS); x0, y0, x1, y1 = r.bounds if not r.is_empty else (0, 0, 0, 0)
        sl = [lines(LineString([(x0 - 1, y), (x1 + 1, y)]).intersection(r)) for y in [y0 + sp / 2 + i * sp for i in range(int((y1 - y0) / sp) + 1)]]
        res += [list(affinity.rotate(LineString(l), ang, origin=(0, 0), use_radians=True).coords) for l in fold(sl, r, sp * 2.8)]
    return res
for a in G['axes']: out += linehatch(shadow, DENSE, a)                # crosshatched along the floor's two directions
out = [l for l in out if LineString(l).length > 2]
open(pre + '-1-black.svg', 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
    '<g fill="none" stroke="#111111" stroke-width="1.3">' + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in out) + '</g></svg>')
print('black', len(out), 'strokes', round(sum(LineString(l).length for l in out) / 1000, 1), 'm')
