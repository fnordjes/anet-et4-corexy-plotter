"""A word as solid 3D letters in folded hatching (no outlines), geometry and hidden-line rule from letters3d.py.
PREFIX-1-front.svg: the front faces, folded horizontal lines. PREFIX-2-walls.svg: the visible walls, hatched with
lines running back toward the vanishing point, denser where the wall turns away from the light (upper left).

The whole picture (depth included) is centred on x 105 and the given centre-y. Spacings are for fine pens
(uni-ball Eye).

Usage: python letters3d_hatch.py WORD out-prefix [vx vy back-scale width-mm centre-y [front-colour wall-colour]]
"""
import sys, math
from shapely.geometry import LineString, Point
from shapely.geometry.polygon import orient
from letters3d import DEFAULTS, word_polygon, rings, towards, ruling, lines, svg

INS = .4                         # gap between hatched areas
SP_FRONT = 1.0                   # front faces
SP_DARK, SP_LIGHT = .7, 1.6     # walls facing away from / toward the light
LIGHT = (-.6, -.8)               # on paper: from the upper left


def chain(segs_by_line, reg, maxgap):
    """Serpentine: join neighbouring hatch lines along the region edge (as in hatch_scene.py)."""
    cover = reg.buffer(.08); out = []; cur = None; last = -9
    pool = [[i, list(s.coords)] for i, ss in enumerate(segs_by_line) for s in ss]
    while pool:
        pick = None
        if cur:
            e = cur[-1]
            for k, (i, c) in enumerate(pool):
                if i != last + 1: continue
                for r in (0, 1):
                    s = c[-1] if r else c[0]; d = math.dist(e, s)
                    if d < maxgap and (pick is None or d < pick[0]) and cover.covers(LineString([e, s])): pick = (d, k, r)
        if pick:
            i, c = pool.pop(pick[1]); cur += c[::-1] if pick[2] else c; last = i
        else:
            if cur: out.append(cur)
            i, c = pool.pop(0); cur = list(c); last = i
    if cur: out.append(cur)
    return out


def front_hatch(P, sp):
    res = []
    for pg in getattr(P, 'geoms', [P]):
        reg = pg.buffer(-INS)
        for part in getattr(reg, 'geoms', [reg]):
            if part.is_empty: continue
            x0, y0, x1, y1 = part.bounds; k = math.ceil(y0 / sp); sl = []
            while k * sp < y1:
                g = LineString([(x0 - 1, k * sp), (x1 + 1, k * sp)]).intersection(part)
                sl.append([LineString(c) for c in lines(g)]); k += 1
            res += chain(sl, part, sp * 2.8)
    return res


def wall_hatch(P, V, back):
    inner = P.buffer(-.02); keep_off = P.buffer(INS); out = []
    for pg in getattr(P, 'geoms', [P]):
        for r in rings(orient(pg, 1.0)):
            run = []; carry = 0.0                       # rulings of the current visible stretch, in order
            def flush():
                nonlocal run
                cur = None
                for j, (l, sp) in enumerate(run):
                    l = l if j % 2 == 0 else l[::-1]
                    if cur and math.dist(cur[-1], l[0]) < 3 * sp and abs(LineString(l).length - LineString(prev).length) < 1.5 * sp \
                            and not LineString([cur[-1], l[0]]).intersects(P.buffer(INS * .5)):
                        cur += l
                    else:
                        if cur: out.append(cur)
                        cur = list(l)
                    prev = l
                if cur: out.append(cur)
                run = []
            for a, b in zip(r, r[1:] + r[:1]):
                L = math.dist(a, b)
                if L < 1e-6: continue
                d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); n = (d[1], -d[0])
                tv = (V[0] - a[0], V[1] - a[1]); tl = math.hypot(*tv); u = (tv[0] / tl, tv[1] / tl)
                facing = n[0] * u[0] + n[1] * u[1]; across = abs(d[0] * u[1] - d[1] * u[0])
                if facing < .05 or across < .1: flush(); carry = 0.0; continue        # turned away, or edge-on
                lum = max(0.0, n[0] * LIGHT[0] + n[1] * LIGHT[1]); sp = SP_DARK + (SP_LIGHT - SP_DARK) * lum
                s = carry
                while s < L:
                    e = (a[0] + d[0] * s, a[1] + d[1] * s); vis = ruling(P, inner, e, back)
                    if vis is None: flush()
                    else:
                        g = vis.difference(keep_off); pcs = [p for p in getattr(g, 'geoms', [g]) if p.length > 1.0]
                        if pcs: run.append((list(min(pcs, key=lambda p: Point(p.coords[0]).distance(Point(e))).coords), sp))
                        else: flush()
                    s += sp / across
                carry = s - L
            flush()
    return out


if __name__ == '__main__':
    a = sys.argv
    WORD, PRE = a[1], a[2]
    VX, VY, K, WIDTH, CY = (float(v) for v in (a[3:8] if len(a) > 7 else DEFAULTS))
    FC, WC = (a[8], a[9]) if len(a) > 9 else ('#f47a20', '#1f4fa8')
    V = (VX, VY); P = word_polygon(WORD, WIDTH, CY); back = towards(V, K)
    fr, wa = front_hatch(P, SP_FRONT), wall_hatch(P, V, back)
    xs = [p[0] for l in fr + wa for p in l]; ys = [p[1] for l in fr + wa for p in l]
    dx, dy = 105 - (min(xs) + max(xs)) / 2, CY - (min(ys) + max(ys)) / 2      # centre the whole picture, depth included
    move = lambda ls: [[(x + dx, y + dy) for x, y in l] for l in ls]
    svg(PRE + '-1-front.svg', FC, move(fr)); svg(PRE + '-2-walls.svg', WC, move(wa))
    print('picture x %.1f..%.1f y %.1f..%.1f' % (min(xs) + dx, max(xs) + dx, min(ys) + dy, max(ys) + dy))
