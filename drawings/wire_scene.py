"""A wire SVG from the cube-scene editor (cubes: wire, shadows: outline) as plotter layers:
PREFIX-1-wire.svg (cube edges), PREFIX-2-outline.svg (shadow outlines) and PREFIX-2-hatch.svg
(shadow outlines with folded-line hatching). Where a cube edge runs along a shadow outline the
edge is cut, so the shadow line shows there (crossings stay whole). Fits the picture into 200 x 245 mm around the centre
of a 25 x 35 cm sheet placed as for Breakout.

Usage: python wire_scene.py editor.svg out-prefix
"""
import re, sys, math
from shapely.geometry import Polygon, LineString, MultiLineString, box
from shapely.ops import unary_union, linemerge
from strokes import trim
src, pre = sys.argv[1:3]; WMM, HMM, CX, CY = 200, 245, 108, 142
t = open(src, encoding='utf-8').read(); vw, vh = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', t).groups())
allp = [tuple(map(float, p.split())) for p in re.findall(r'[-\d.]+ [-\d.]+', ' '.join(re.findall(r' d="([^"]*)"', t)).replace('L', ' ').replace('M', ' '))]
bx0, by0 = min(p[0] for p in allp), min(p[1] for p in allp); bx1, by1 = max(p[0] for p in allp), max(p[1] for p in allp)
k = min(WMM/(bx1-bx0), HMM/(by1-by0)); X0, Y0 = CX-(bx0+bx1)/2*k, CY-(by0+by1)/2*k; T = lambda x, y: (X0+x*k, Y0+y*k)
def subpaths(d):
    out = []
    for m in re.finditer(r'M([^MZ]*)(Z?)', d):
        pts = [T(*map(float, p.split())) for p in re.findall(r'[-\d.]+ [-\d.]+', m.group(1).replace('L', ' L').replace('L', ''))]
        out.append((pts, bool(m.group(2))))
    return out
paths = {m.group(1): m.group(2) for m in re.finditer(r'stroke="(#[0-9a-f]+)"[^>]*d="([^"]*)"', t)}
shadow_col, wire_col = list(paths)[:2]
segs = {tuple(sorted((tuple(round(c, 3) for c in a), tuple(round(c, 3) for c in b)))) for pts, _ in subpaths(paths[wire_col]) for a, b in zip(pts, pts[1:]) if math.dist(a, b) > .05}
wires = linemerge(MultiLineString([list(s) for s in segs])); wires = list(getattr(wires, 'geoms', [wires]))
rings = [pts for pts, z in subpaths(paths[shadow_col]) if z and len(pts) > 2]
outline = [r + [r[0]] for r in rings if Polygon(r).area > 1.5]
region = unary_union([Polygon(r).buffer(0) for r in rings])
region = region.buffer(-.7).difference(unary_union([w.buffer(1.0) for w in wires]))
def hatch(reg, sp, ang):
    c = reg.centroid; out = []
    from shapely import affinity
    r = affinity.rotate(reg, -ang, origin=c); x0, y0, x1, y1 = r.bounds; rows = []
    y = y0 + sp/2; i = 0
    while y < y1:
        g = r.intersection(LineString([(x0-1, y), (x1+1, y)])); ls = [g] if g.geom_type == 'LineString' else [x for x in getattr(g, 'geoms', []) if x.geom_type == 'LineString']
        rows.append(sorted([list(l.coords) for l in ls if l.length > .3], key=lambda l: min(l[0][0], l[-1][0]))); y += sp
    # fold: join a row's segment to the next row's nearest segment when the link stays inside
    pool = [[i, s] for i, row in enumerate(rows) for s in row]; strokes = []
    inside = r.buffer(.25)
    while pool:
        i, s = pool.pop(0); cur = s[:] if len(strokes) % 2 == 0 else s[::-1]; row = i
        while True:
            end = cur[-1]; best = None
            for j, (ri, t2) in enumerate(pool):
                if ri != row+1: continue
                for cand in (t2, t2[::-1]):
                    if math.dist(end, cand[0]) < sp*2.2 and inside.contains(LineString([end, cand[0]])): best = (j, cand); break
                if best: break
            if not best: break
            j, cand = best; pool.pop(j); cur += cand; row += 1
        strokes.append(cur)
    return [list(affinity.rotate(LineString(s), ang, origin=c).coords) for s in strokes]
hl = []
for g in getattr(region, 'geoms', [region]):
    if g.geom_type == 'Polygon' and g.area > 2: hl += hatch(g, 2.0, 0)
def svg(name, col, ls):
    open(f'{pre}-{name}.svg', 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">' + f'<g fill="none" stroke="{col}" stroke-width=".5">' + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls) + '</g></svg>')
    print(name, len(ls), 'strokes', round(sum(LineString(l).length for l in ls)/1000, 2), 'm')
wires = [w for w in wires if w.length > 1.2]
wl = [l for l in trim([list(w.coords) for w in wires], outline, tol=.3, min_overlap=2.0) if LineString(l).length > 1.2]
svg('1-wire', wire_col, wl); svg('2-outline', shadow_col, outline); svg('2-hatch', shadow_col, outline + hl); print('colours', wire_col, shadow_col)
