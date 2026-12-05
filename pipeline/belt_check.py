"""Belt-loop length check for the stacked CoreXY routing (global frame, mm).

Each loop is a chain of pulleys with a turning direction; the belt length is the sum of
tangent segments plus the arcs wrapped. A valid CoreXY loop has the same length at every
gantry position, and the belt fed past each motor follows A = X + Y, B = X - Y.

Run: python pipeline/belt_check.py
"""

from __future__ import annotations

import math

XR = -13.0  # belt X-run line, relative to the beam centre (gantry y)
NOSE_X = {"U": 30.0, "L": 30.0}  # pen-carriage belt posts (r 3) at x = pen_x -/+ NOSE_X, y = gantry + XR - 3;
# both loops wrap the same Ø6 posts (lower loop z 35, upper z 45) and are zip-tied to themselves


def tangent(p, q):
    """Outer tangent from circle p to circle q; p, q = (x, y, r, s), s = +1 CCW wrap, -1 CW."""
    (x1, y1, r1, s1), (x2, y2, r2, s2) = p, q
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy)
    # signed radii: belt leaves p on the side given by its wrap direction
    a1, a2 = -s1 * r1, -s2 * r2
    c = (a1 - a2) / d
    h = math.sqrt(max(0.0, 1 - c * c))
    ux, uy = dx / d, dy / d
    nx, ny = ux * c - uy * h, ux * h + uy * c  # unit normal of the tangent line
    t1 = (x1 + a1 * nx, y1 + a1 * ny)
    t2 = (x2 + a2 * nx, y2 + a2 * ny)
    return t1, t2


def loop_length(chain):
    """chain: list of (x, y, r, s); open chain from the first to the last element."""
    pts = []
    total = 0.0
    for i in range(len(chain) - 1):
        t1, t2 = tangent(chain[i], chain[i + 1])
        total += math.dist(t1, t2)
        pts.append((t1, t2))
    for i in range(1, len(chain) - 1):  # arcs on the inner pulleys
        x, y, r, s = chain[i]
        a_in = math.atan2(pts[i - 1][1][1] - y, pts[i - 1][1][0] - x)
        a_out = math.atan2(pts[i][0][1] - y, pts[i][0][0] - x)
        da = (a_out - a_in) * s
        da %= 2 * math.pi
        total += r * da
    return total


def loops(px, gy):
    yc = gy  # gantry (beam centre) y
    def posts(loop):
        return ((px - NOSE_X[loop], yc + XR - 3, 3.0), (px + NOSE_X[loop], yc + XR - 3, 3.0))
    # s = +1: pulley centre on the left of the belt (left turn) in chain order
    post_l, post_r = posts("U")
    U = [(*post_l, +1),
         (-183.9, yc - 21.1, 8.1, +1),    # left Y carriage, inner (ET4 16.2, belt back side)
         (-198.0, -210.0, 6.0, -1),       # front-left idler (toothed 12)
         (-197.635, 212.635, 6.365, -1),  # motor U pulley
         (195.9, 210.9, 6.0, -1),         # back-right idler (smooth 12)
         (195.9, yc - 7.0, 6.0, -1),      # right Y carriage, outer (toothed 12)
         (*post_r, +1)]
    post_l, post_r = posts("L")
    L = [(*post_r, -1),
         (183.9, yc - 21.1, 8.1, -1),     # right Y carriage, inner
         (198.0, -210.0, 6.0, +1),        # front-right idler
         (197.635, 245.035, 6.365, +1),   # motor L pulley
         (-195.9, 243.3, 6.0, +1),        # back-left idler
         (-195.9, yc - 7.0, 6.0, +1),     # left Y carriage, outer
         (*post_l, -1)]
    return U, L


def main() -> None:
    sheet_y0 = -39.45 - 148.5  # sheet front edge
    xs = [-105.0, 0.0, 105.0]
    ys = [sheet_y0 - 16, sheet_y0 + 148.5, sheet_y0 + 297 + 6]  # pen y range incl. margins
    ref = None
    worst = 0.0
    for px in xs:
        for py in ys:
            gy = py + 44.45  # pen sits 44.45 in front of the beam
            U, L = loops(px, gy)
            lu, ll = loop_length(U), loop_length(L)
            if ref is None:
                ref = (lu, ll)
            worst = max(worst, abs(lu - ref[0]), abs(ll - ref[1]))
            print(f"pen ({px:7.1f}, {py:7.1f})  U {lu:8.2f}  L {ll:8.2f}")
    print(f"max length change over the travel: {worst:.3f} mm")
    print(f"belt to buy: 2 loops ~ {ref[0] + ref[1]:.0f} mm + ~2 x 150 mm for the post wraps")


if __name__ == "__main__":
    main()
