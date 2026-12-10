"""Line clean-up for the plotter: remove lines drawn twice, then join lines into as few strokes as possible.

Lines are lists of (x, y) points in mm.
"""
import math
from collections import defaultdict
from shapely.geometry import LineString
from shapely.ops import substring


def _free(g, near, tol, min_overlap):
    """The stretches of g (as LineStrings) that do not run within tol of any line in near for longer than min_overlap."""
    cut = []                                               # covered intervals along g, as distances
    for k in near:
        cov = g.intersection(k.buffer(tol, cap_style=2))
        for piece in getattr(cov, 'geoms', [cov]):
            if piece.geom_type == 'LineString' and piece.length >= min_overlap:
                a, b = sorted((g.project(piece.interpolate(0)), g.project(piece.interpolate(piece.length))))
                if b - a >= min_overlap: cut.append((a, b))
    cut.sort(); free = []; pos = 0.0
    for a, b in cut:
        if a > pos: free.append((pos, a))
        pos = max(pos, b)
    if pos < g.length: free.append((pos, g.length))
    out = []
    for a, b in free:
        if b - a > 1e-9:
            s = substring(g, a, b)
            if s.length > 1e-9: out.append(s)
    return out


class _Grid:
    def __init__(self, tol):
        self.tol, self.cell, self.g = tol, max(5.0, 4 * tol), defaultdict(list)
    def cells(self, g):
        x0, y0, x1, y1 = g.bounds; t, c = self.tol, self.cell
        return [(i, j) for i in range(int((x0 - t) // c), int((x1 + t) // c) + 1)
                for j in range(int((y0 - t) // c), int((y1 + t) // c) + 1)]
    def add(self, g):
        for c in self.cells(g): self.g[c].append(g)
    def near(self, g):
        return {id(k): k for c in self.cells(g) for k in self.g[c]}.values()


def dedup(lines, tol=0.3, min_overlap=1.0):
    """Drop every stretch of a line that runs within tol of a line already kept (longest lines are kept first).
    Only stretches longer than min_overlap are dropped, so lines still meet at corners and junctions."""
    geoms = sorted((LineString(l) for l in lines if len(l) > 1), key=lambda g: -g.length)
    grid = _Grid(tol); kept = []
    for g in geoms:
        if g.length == 0: continue
        for s in _free(g, grid.near(g), tol, min_overlap):
            kept.append(s); grid.add(s)
    return [list(k.coords) for k in kept]


def trim(lines, cover, tol=0.3, min_overlap=1.0):
    """Cut every stretch of lines that runs within tol of a cover line for longer than min_overlap,
    so the cover line (plotted in another pen) shows there. Crossings stay whole."""
    grid = _Grid(tol)
    for l in cover:
        if len(l) > 1: grid.add(LineString(l))
    out = []
    for l in lines:
        if len(l) < 2: continue
        g = LineString(l)
        if g.length == 0: continue
        out += [list(s.coords) for s in _free(g, grid.near(g), tol, min_overlap)]
    return out


def chain(lines, tol=0.05):
    """Join lines whose ends meet (within tol) into as few continuous strokes as possible:
    an Euler walk per connected part, with pen lifts only where an odd number of lines meet."""
    nodes, index = [], {}
    def node(p):
        key = (round(p[0] / tol), round(p[1] / tol))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                n = index.get((key[0] + dx, key[1] + dy))
                if n is not None and math.dist(nodes[n], p) <= tol: return n
        index[key] = len(nodes); nodes.append(tuple(p)); return len(nodes) - 1
    edges, adj = [], defaultdict(list)                     # edge: (u, v, points from u to v, virtual?)
    for l in lines:
        if len(l) < 2: continue
        u, v = node(l[0]), node(l[-1]); e = len(edges); edges.append((u, v, [tuple(p) for p in l], False))
        adj[u].append(e); adj[v].append(e)
    seen, comps = set(), []
    for s in list(adj):
        if s in seen: continue
        comp, todo = [], [s]; seen.add(s)
        while todo:
            n = todo.pop(); comp.append(n)
            for e in adj[n]:
                for m in edges[e][:2]:
                    if m not in seen: seen.add(m); todo.append(m)
        comps.append(comp)
    strokes = []
    for comp in comps:
        odd = [n for n in comp if len(adj[n]) % 2]
        for a, b in zip(odd[0::2], odd[1::2]):              # pair odd nodes with virtual edges (pen lifts)
            e = len(edges); edges.append((a, b, None, True)); adj[a].append(e); adj[b].append(e)
        used, ptr = set(), defaultdict(int)
        stack, path = [(comp[0], None)], []                  # Hierholzer: path of (node, edge used to get there)
        while stack:
            n, via = stack[-1]
            while ptr[n] < len(adj[n]) and adj[n][ptr[n]] in used: ptr[n] += 1
            if ptr[n] < len(adj[n]):
                e = adj[n][ptr[n]]; used.add(e); u, v = edges[e][:2]; stack.append((v if u == n else u, e))
            else:
                path.append(stack.pop())
        path.reverse()                                      # circuit: path[0] node, then (node, edge) steps
        steps = [(path[i - 1][0], path[i][1]) for i in range(1, len(path))]
        if any(edges[e][3] for _, e in steps):              # start right after a virtual edge
            k = next(i for i, (_, e) in enumerate(steps) if edges[e][3]); steps = steps[k + 1:] + steps[:k + 1]
        cur = []
        for frm, e in steps:
            u, v, pts, virtual = edges[e]
            if virtual:
                if cur: strokes.append(cur); cur = []
                continue
            seg = pts if u == frm else pts[::-1]
            cur = cur + (seg[1:] if cur else seg)
        if cur: strokes.append(cur)
    return strokes
