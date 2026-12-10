"""The omniscope pinhole camera: exact projection, boxes, visibility, and the construction of the plate.

Coordinates: mm, z up, the pinhole O at the origin. The camera looks straight up; the film is a cylinder of
radius r around the z axis below the pinhole, recording the band from d0 to d1 below it, over an arc of `arc`
degrees starting at world azimuth `cut` (the film runs with increasing azimuth).

A point P at azimuth phi, horizontal distance rho and height H above the pinhole sends its ray through O to the
film at azimuth phi + 180 deg and depth d = r*H/rho. On the developed film it sits at arc length s (from the cut)
and depth d.
"""
import math
from dataclasses import dataclass

TAU = 2 * math.pi


@dataclass
class Camera:
    r: float = 28.0      # film radius
    d0: float = 9.5      # band starts this far below the pinhole
    d1: float = 67.0     # ... and ends here
    arc: float = 310.0   # film arc, degrees
    cut: float = 0.0     # world azimuth (degrees) where the film starts

    @property
    def length(self):
        return self.r * math.radians(self.arc)


def project(cam, P):
    """(s, d): arc length along the film from the cut, and depth below the pinhole, of the image of P."""
    x, y, z = P; rho = math.hypot(x, y)
    film_az = math.atan2(y, x) + math.pi
    s = cam.r * ((film_az - math.radians(cam.cut)) % TAU)
    d = cam.r * z / rho if rho > 0 else math.inf
    return s, d


def recorded(cam, s, d):
    return cam.d0 <= d <= cam.d1 and 0 <= s <= cam.length


@dataclass
class Box:
    cx: float            # footprint centre
    cy: float
    z0: float            # bottom, relative to the pinhole (usually negative)
    w: float             # size along its own x
    l: float             # size along its own y
    h: float             # height
    turn: float = 0.0    # degrees about the vertical

    def to_local(self, P):
        t = math.radians(self.turn); c, s = math.cos(t), math.sin(t)
        x, y = P[0] - self.cx, P[1] - self.cy
        return (c * x + s * y, -s * x + c * y, P[2])

    def to_world(self, p):
        t = math.radians(self.turn); c, s = math.cos(t), math.sin(t)
        return (self.cx + c * p[0] - s * p[1], self.cy + s * p[0] + c * p[1], p[2])


def corners(b):
    """Bottom four, then top four (same order), counter-clockwise seen from above."""
    q = [(-b.w / 2, -b.l / 2), (b.w / 2, -b.l / 2), (b.w / 2, b.l / 2), (-b.w / 2, b.l / 2)]
    return [b.to_world((x, y, z)) for z in (b.z0, b.z0 + b.h) for x, y in q]


def edges(b):
    c = corners(b)
    return [(c[i], c[(i + 1) % 4]) for i in range(4)] + [(c[4 + i], c[4 + (i + 1) % 4]) for i in range(4)] \
        + [(c[i], c[4 + i]) for i in range(4)]


def _hits(b, P, eps=1e-6, shrink=1e-7):
    """Does the segment from P (excluded: the first eps of it) to O pass through the inside of box b?"""
    p = b.to_local(P); o = b.to_local((0.0, 0.0, 0.0)); d = [o[i] - p[i] for i in range(3)]
    lo = (-b.w / 2 + shrink, -b.l / 2 + shrink, b.z0 + shrink); hi = (b.w / 2 - shrink, b.l / 2 - shrink, b.z0 + b.h - shrink)
    t0, t1 = eps, 1.0
    for i in range(3):
        if abs(d[i]) < 1e-15:
            if not lo[i] < p[i] < hi[i]: return False
            continue
        a, c = (lo[i] - p[i]) / d[i], (hi[i] - p[i]) / d[i]
        t0, t1 = max(t0, min(a, c)), min(t1, max(a, c))
        if t0 >= t1: return False
    return True


def visible(P, boxes):
    return not any(_hits(b, P) for b in boxes)


def film_image(cam, boxes, step=0.25, draw=None):
    """The developed film image of the edges of `draw` (default: all boxes), hidden by all `boxes`: polylines of (s, d), hidden parts and parts off the film
    left out, every run ending exactly (by bisection) at the limit that ends it."""
    def at(P, Q, t): return tuple(P[i] + (Q[i] - P[i]) * t for i in range(3))
    def keep(X):
        s, d = project(cam, X); return recorded(cam, s, d) and visible(X, boxes)
    def limit(P, Q, ta, tb):                     # ta kept, tb not: the boundary, on the kept side
        for _ in range(40):
            tm = (ta + tb) / 2
            if keep(at(P, Q, tm)): ta = tm
            else: tb = tm
        return ta
    runs = []
    for b in (boxes if draw is None else draw):
        for P, Q in edges(b):
            n = max(2, math.ceil(math.dist(P, Q) / step)); ts = [i / n for i in range(n + 1)]
            ks = [keep(at(P, Q, t)) for t in ts]; cur = []
            for i, t in enumerate(ts):
                if ks[i]:
                    if not cur and i > 0: cur.append(project(cam, at(P, Q, limit(P, Q, t, ts[i - 1]))))
                    pt = project(cam, at(P, Q, t))
                    if cur and abs(pt[0] - cur[-1][0]) > cam.length / 2:   # jumped across the cut
                        runs.append(cur); cur = []
                    cur.append(pt)
                    if i + 1 < len(ts) and not ks[i + 1]:
                        cur.append(project(cam, at(P, Q, limit(P, Q, t, ts[i + 1]))))
                        runs.append(cur); cur = []
            if cur: runs.append(cur)
    return [r for r in runs if len(r) > 1]


# --- The construction. All in camera-scale mm with y up; the layout scales by k, places and flips for SVG. ---
#
# Orientation (checked against pinhole-simulator/src/main.js): there the cylinder's UV u grows clockwise seen
# from above, and the depth coordinate grows away from the pinhole; the omniscope presets show the flat view with
# uprightFlatView on (turned 180 deg), so u then reads counter-clockwise from above, and depth grows downward.
# Our s also grows counter-clockwise from above, so the strip is x = s, y = -d.

def plan_landing(cam, P):
    """Where the ray from P through O meets the film circle (plan, pinhole at the origin)."""
    phi = math.atan2(P[1], P[0])
    return (-cam.r * math.cos(phi), -cam.r * math.sin(phi))


def to_rolling_frame(cam, xy):
    """Plan coordinates -> the frame in which the film circle stands on the strip's top line: centre (0, r),
    the cut point at (0, 0), s growing counter-clockwise from it."""
    a = -math.radians(cam.cut) - math.pi / 2; c, s = math.cos(a), math.sin(a)
    return (c * xy[0] - s * xy[1], s * xy[0] + c * xy[1] + cam.r)


def cycloid(cam, s, n=200):
    """The path of the film point at arc length s while the circle rolls along y = 0 to the right
    (turning clockwise) until that point touches the line, at (s, 0)."""
    r, a = cam.r, s / cam.r; out = []
    for i in range(n + 1):
        u = s * i / n; th = -math.pi / 2 + a - u / r
        out.append((u + r * math.cos(th), r + r * math.sin(th)))
    return out


def section_point(P):
    """P turned about the axis into the section plane: (horizontal distance, height)."""
    return (math.hypot(P[0], P[1]), P[2])


def section_landing(cam, P):
    """Where the ray from P (in the section) through O meets the film wall on the other side."""
    rho, H = section_point(P)
    return (-cam.r, -cam.r * H / rho)


def strip_xy(cam, s, d):
    """Developed film: along the strip's top line (the pinhole level), depth downward."""
    return (s, -d)
