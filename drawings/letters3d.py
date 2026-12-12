"""A word as solid 3D letters: the font outline is the front face, the depth recedes toward a vanishing point
(one-point perspective), hidden lines removed. Two plot layers: PREFIX-1-front.svg (the front faces' outlines)
and PREFIX-2-depth.svg (the edges running back and the visible back edges). letters3d_hatch.py hatches instead.

Hidden lines: a point of the solid lying t of the way back from a front outline point e (toward the vanishing
point) is hidden exactly when the screen segment from e to that point enters the front face. So an edge running
back is drawn up to where it first enters a letter, and the back outline is drawn outside the region the front
faces sweep while receding.

Usage: python letters3d.py WORD out-prefix [vx vy back-scale width-mm centre-y font.ttf]
"""
import sys, math
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely import affinity
from ttf import Font

DEFAULTS = (150, -60, .95, 180, 160)
ARIAL_BLACK = 'C:/Windows/Fonts/ariblk.ttf'


def word_polygon(word, width, cy, font=ARIAL_BLACK, cx=105):
    """The word's front faces in mm (y down), `width` wide, centred on (cx, cy)."""
    f = Font(font); x = 0; glyphs = []
    for ch in word:
        cs, adv = f.glyph(ch); g = None
        for c in cs:
            p = Polygon(c).buffer(0); g = p if g is None else g.symmetric_difference(p)
        if g is not None: glyphs.append(affinity.translate(g, x, 0))
        x += adv
    w = unary_union(glyphs); x0, y0, x1, y1 = w.bounds; s = width / (x1 - x0)
    return affinity.affine_transform(w, [s, 0, 0, -s, cx - s * (x0 + x1) / 2, cy + s * (y0 + y1) / 2])


def rings(g):
    for p in getattr(g, 'geoms', [g]):
        yield list(p.exterior.coords)[:-1]
        for r in p.interiors: yield list(r.coords)[:-1]


def towards(V, k):
    return lambda q, kk=k: (V[0] + kk * (q[0] - V[0]), V[1] + kk * (q[1] - V[1]))


def ruling(P, inner, e, back):
    """The visible part of the line from front outline point e back to back(e): up to where it enters a letter."""
    seg = LineString([e, back(e)]).difference(inner)
    for piece in getattr(seg, 'geoms', [seg]):
        if piece.length > .3 and Point(piece.coords[0]).distance(Point(e)) < .05: return piece
    return None


def lines(g):
    for x in getattr(g, 'geoms', [g]):
        if x.geom_type == 'LineString' and x.length > .3: yield list(x.coords)
        elif hasattr(x, 'geoms'): yield from lines(x)


def svg(name, colour, ls):
    body = ''.join('<polyline points="' + ' '.join('%.2f,%.2f' % p for p in l) + '"/>' for l in ls)
    open(name, 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
                          f'<g fill="none" stroke="{colour}" stroke-width="0.5" stroke-linecap="round">{body}</g></svg>')
    print(name, len(ls), 'lines, %.2f m' % (sum(LineString(l).length for l in ls) / 1000))


if __name__ == '__main__':
    a = sys.argv
    WORD, PRE = a[1], a[2]
    VX, VY, K, WIDTH, CY = (float(v) for v in (a[3:8] if len(a) > 7 else DEFAULTS))
    SHARP = math.radians(20)          # a corner sharper than this gets an edge running back
    V = (VX, VY); P = word_polygon(WORD, WIDTH, CY, a[8] if len(a) > 8 else ARIAL_BLACK); back = towards(V, K)
    # the region the front faces sweep on their way back, stopped just short of the back face
    k2 = K + 1e-3; sweep = [P, affinity.scale(P, k2, k2, origin=V)]
    for r in rings(P):
        for p, q in zip(r, r[1:] + r[:1]): sweep.append(Polygon([p, q, back(q, k2), back(p, k2)]).buffer(0))
    back_outline = affinity.scale(P, K, K, origin=V).boundary.difference(unary_union(sweep))
    inner = P.buffer(-.02); depth = []
    for r in rings(P):
        n = len(r)
        for i, e in enumerate(r):
            pv, nx = r[i - 1], r[(i + 1) % n]
            d1 = (e[0] - pv[0], e[1] - pv[1]); d2 = (nx[0] - e[0], nx[1] - e[1])
            turn = abs(math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1]))
            tv = (V[0] - e[0], V[1] - e[1])
            side = lambda d: d[0] * tv[1] - d[1] * tv[0]
            if turn < SHARP and side(d1) * side(d2) > 0: continue            # smooth and not on the silhouette
            piece = ruling(P, inner, e, back)
            if piece is not None: depth.append(piece)
    svg(PRE + '-1-front.svg', '#1a1a1a', [list(r) + [r[0]] for r in rings(P)])
    svg(PRE + '-2-depth.svg', '#1d4f9a', list(lines(back_outline)) + [list(p.coords) for p in depth])
    print('front faces x %.1f..%.1f y %.1f..%.1f' % (P.bounds[0], P.bounds[2], P.bounds[1], P.bounds[3]))
