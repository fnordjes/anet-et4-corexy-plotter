"""Small shared helpers for the hatched drawings of 2026-12-17 (interference, blocks, spheres, ringed):
folded parallel hatching of a region, splitting polylines into visible runs, and writing a pen's SVG.

All coordinates are mm on a portrait A4 sheet, y down (as in the SVGs that gcode.py reads).
"""
import math
from shapely import affinity
from shapely.geometry import LineString, Polygon


def polys(g, min_area=1.0):
    return [x for x in getattr(g, 'geoms', [g]) if x.geom_type == 'Polygon' and x.area > min_area]


def lines(g, min_len=0.5):
    out = []
    for x in getattr(g, 'geoms', [g]):
        if x.geom_type == 'LineString' and x.length > min_len: out.append(x)
        elif x.geom_type == 'MultiLineString': out += lines(x, min_len)
    return out


def fold(segs_by_line, reg, maxgap):
    """Serpentine: join each hatch line to the next one along the region's edge (from hatch_stack.py)."""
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


def hatch(reg, sp, ang_deg, inset=0.8, min_len=1.0):
    """Parallel lines sp apart at ang_deg (on the paper), each region piece folded into as few strokes as possible.
    inset keeps the pen's line inside the region (about half the line width plus a little)."""
    res = []
    for pg in polys(reg):
        r = affinity.rotate(pg, -ang_deg, origin=(0, 0)).buffer(-inset)
        if r.is_empty: continue
        for part in polys(r, 0.2):
            x0, y0, x1, y1 = part.bounds
            n = int((y1 - y0) / sp) + 1; off = ((y1 - y0) - (n - 1) * sp) / 2
            sl = [lines(LineString([(x0 - 1, y), (x1 + 1, y)]).intersection(part), min_len)
                  for y in [y0 + off + i * sp for i in range(n)]]
            res += [list(affinity.rotate(LineString(l), ang_deg, origin=(0, 0)).coords) for l in fold(sl, part, sp * 2.8)]
    return res


def runs(pts, ok):
    """Split a polyline into the runs of consecutive points where ok(point) holds."""
    out, cur = [], []
    for p in pts:
        if ok(p): cur.append(p)
        else:
            if len(cur) > 1: out.append(cur)
            cur = []
    if len(cur) > 1: out.append(cur)
    return out


def length(ls):
    return sum(math.dist(a, b) for l in ls for a, b in zip(l, l[1:]))


def write_svg(path, ls, colour, width):
    with open(path, 'w') as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
                f'<g fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="round">'
                + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls if len(l) > 1)
                + '</g></svg>')
    print(path, len(ls), 'strokes', f'{length(ls) / 1000:.1f} m')
