"""Disassociate's plot layers from a hand-cleaned preview (disassociate/cleanup.svg, edited in Inkscape):
the grey paths are the shadow layer, the pink paths the edge layer (plotted light green since 2026-12-11); the sign (grey, below y = SIGN_Y) is ignored.
The clean-up was made on the output of wire_scene.py: if that changes, redo the clean-up.

Usage: python disassociate/from_cleanup.py
"""
import sys
from pathlib import Path
here = Path(__file__).resolve().parent; sys.path.insert(0, str(here.parent))
from svgelements import SVG, Path as SPath
from strokes import chain, snap, dedup
GREY, PINK = '#797283', '#f04c6d'                         # the colours in cleanup.svg
GREEN = '#8ccf5a'                                          # the edge layer's pen now: light green
SIGN_Y = 262                                               # mm: the signature lies entirely below this
SNAP = 0.5                                                 # mm: corner gaps up to this are closed
svg = SVG.parse(str(here / 'cleanup.svg'))
k = 210 / svg.width                                         # px -> mm (viewBox 0 0 210 297)
paths = [e for e in svg.elements() if isinstance(e, SPath) and e.stroke is not None and e.stroke.value is not None]
def lines(col):
    out = []
    for e in paths:
        if e.stroke.hexrgb != col or e.bbox()[1] * k > SIGN_Y: continue
        for sp in e.as_subpaths():
            pts = [(s.end.x * k, s.end.y * k) for s in sp if s.end is not None]
            if len(pts) > 1: out.append(pts)
    return chain(snap(dedup(out, tol=0.3, min_overlap=1.0), SNAP))
layers = {'1-grey': lines(GREY), '2-green': lines(PINK)}
for name, ls in layers.items():
    col = GREY if 'grey' in name else GREEN
    (here / f'disassociate-{name}.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">' + f'<g fill="none" stroke="{col}" stroke-width=".5">' + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls) + '</g></svg>')
    print(name, len(ls), 'strokes')
