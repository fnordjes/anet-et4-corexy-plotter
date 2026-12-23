"""Raster lines to pen strokes: the centre line of every stroke in a mask, as polylines in pixel coordinates.

skeleton_paths(mask) thins the mask to one-pixel lines, walks them into polylines (x = column, y = row),
drops short spurs that thinning leaves at stroke ends, and simplifies. Lines that meet share an end point,
so vpype's linemerge or strokes.chain can join them into longer strokes.
"""
import math
import cv2
import numpy as np
from scipy import ndimage
from shapely.geometry import LineString
from skimage.morphology import skeletonize

_N4 = [(0, 1), (1, 0), (0, -1), (-1, 0)]
_N8 = _N4 + [(1, 1), (1, -1), (-1, 1), (-1, -1)]


def _length(p): return sum(math.dist(a, b) for a, b in zip(p, p[1:]))


def skeleton_paths(mask, spur=5.0, simplify=0.6, dot=0.0):
    """Centre lines of the strokes in a boolean mask.

    spur: branches shorter than this (px) that end freely are dropped.
    simplify: Douglas-Peucker tolerance in px.
    dot: if > 0, blobs no larger than 3*dot px across become a small circle of radius dot/2 (e.g. umlaut dots),
         otherwise they are dropped.
    """
    mask = np.asarray(mask, bool)
    lab, n = ndimage.label(mask, structure=np.ones((3, 3)))
    small = set()
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if max(h, w) <= 3 * max(dot, 1.0):
            small.add(i)
            if dot > 0:
                ys, xs = np.nonzero(lab[sl] == i); cx, cy = xs.mean() + sl[1].start, ys.mean() + sl[0].start
                r = dot / 2
                out.append([(cx + r * math.cos(2 * math.pi * k / 8), cy + r * math.sin(2 * math.pi * k / 8)) for k in range(9)])
    keep = mask & ~np.isin(lab, list(small)) if small else mask
    sk = skeletonize(keep)
    pix = set(zip(*np.nonzero(sk)))                      # (row, col)

    def nb(p, ring=_N8):
        return [(p[0] + dr, p[1] + dc) for dr, dc in ring if (p[0] + dr, p[1] + dc) in pix]

    deg = {p: len(nb(p)) for p in pix}
    seen = set()

    def walk(cur):
        steps = []
        while True:
            free = [q for q in nb(cur, _N4) if q not in seen] or [q for q in nb(cur) if q not in seen]
            if not free: return steps
            cur = free[0]; seen.add(cur); steps.append(cur)

    def attach(path):
        """Extend a path's ends to an already drawn neighbour, so lines meeting at a junction touch."""
        for end, prev in ((path[-1], path[-2] if len(path) > 1 else None), (path[0], path[1] if len(path) > 1 else None)):
            near = [q for q in nb(end) if q not in (prev,) and q in seen and q not in path[-3:] + path[:3]]
            if near:
                if end is path[-1]: path.append(near[0])
                else: path.insert(0, near[0])
        if len(path) > 3 and math.dist(path[0], path[-1]) < 1.5 and path[0] != path[-1]:
            path.append(path[0])                          # a loop closes on its start
        return path

    starts = sorted(pix, key=lambda p: (deg[p] != 1, deg[p] < 3, p))   # end points, then junctions, then loops
    paths = []
    for s in starts:
        if s in seen: continue
        seen.add(s)
        a = walk(s); b = walk(s)
        path = attach(list(reversed(b)) + [s] + a)
        free_end = deg[path[0]] == 1 or deg[path[-1]] == 1
        if len(path) < 2 or (free_end and _length(path) < spur and len(path) < len(pix)): continue
        paths.append(path)
    for p in paths:
        ls = LineString([(c, r) for r, c in p]).simplify(simplify) if len(p) > 2 else LineString([(c, r) for r, c in p])
        out.append([tuple(map(float, q)) for q in ls.coords])
    return out


def trace_ink(ink, w):
    """Pen strokes for a mask of ink, with a pen w px wide: (lines, fills).

    Areas wider than three pen widths, and small round blobs wider than 2.6 (pupils), are solid: they are filled
    with nested outlines one pen width apart. A shape that is mostly thinner (a bold letter, thick only in a
    stretch of its stem) is traced as a line instead, and so is a pupil-sized spot with a thick stroke going on
    from it.
    Everything else is traced along its middle (skeleton_paths); small dots become tiny circles.
    """
    ink = np.asarray(ink, bool)
    dt = cv2.distanceTransform(ink.astype(np.uint8), cv2.DIST_L2, 3)
    core = dt > 1.5 * w
    # small round blobs (pupils, noses) are solid too: their middle is a compact spot, while a line of the
    # same width has a long thin middle
    lab, n = ndimage.label(dt > 1.3 * w, structure=np.ones((3, 3)))
    compact = [i for i, sl in enumerate(ndimage.find_objects(lab), 1)
               if max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) <= 2 * w]
    def grow(m, r): return cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * r) + 1,) * 2)) > 0
    # a blob's middle (dt > 1.3 w) lies a little further from its edge than a big area's: grow it 3 px more
    solid = grow(core, w) & ink
    # a shape that is only thick in a few places (a bold letter's stem) is traced as a line all along: filling
    # just the thick stretch leaves loops in the middle of the stroke
    clab, cn = ndimage.label(ink, structure=np.ones((3, 3)))
    if cn:
        frac = ndimage.sum(solid, clab, range(1, cn + 1)) / ndimage.sum(ink, clab, range(1, cn + 1))
        solid &= np.isin(clab, 1 + np.nonzero(frac >= 0.5)[0])
    # likewise a pupil-sized spot from which a thick stroke carries on is part of that stroke; a pupil only
    # touches thin outlines
    for i in compact:
        blob = grow(lab == i, w + 3) & ink
        ring = grow(blob, w) & ink & ~blob
        if not ring.any() or dt[ring].max() <= w: solid |= blob
    lines = skeleton_paths(ink & ~solid, dot=max(2.0, w))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    fill, cur = [], cv2.erode(solid.astype(np.uint8), k, iterations=max(1, round(w / 2)))
    while cur.any():
        for c in cv2.findContours(cur, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]:
            p = [tuple(map(float, q[0])) for q in c]
            if len(p) > 2: fill.append(p + [p[0]])
        cur = cv2.erode(cur, k, iterations=max(1, round(w)))
    return lines, fill
