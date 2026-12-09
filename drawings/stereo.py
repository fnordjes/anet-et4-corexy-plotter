"""Stereo Swarm: the two eyes' lines from stereo.mjs as plotter layers. Every edge once, chained into long strokes.

Usage: python stereo.py build/stereo.json out-prefix   (writes out-prefix-1-cyan.svg and out-prefix-2-red.svg)
"""
import json, math, sys
from strokes import dedup, chain
INK = {'cyan': '#00a0d0', 'red': '#e0202a'}
src, pre = sys.argv[1:3]; data = json.load(open(src))
length = lambda l: sum(math.dist(a, b) for a, b in zip(l, l[1:]))
for n, c in ((1, 'cyan'), (2, 'red')):
    ls = [l for l in chain(dedup(data[c], tol=0.3), tol=0.15) if length(l) >= 1]
    open(f'{pre}-{n}-{c}.svg', 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
        + f'<g fill="none" stroke="{INK[c]}" stroke-width="1" stroke-linecap="round" stroke-linejoin="round">'
        + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls) + '</g></svg>')
    xs = [p[0] for l in ls for p in l]; ys = [p[1] for l in ls for p in l]
    print(f'{c}: {len(ls)} strokes, {sum(map(length, ls)) / 1000:.1f} m, X {min(xs):.1f}..{max(xs):.1f} Y {min(ys):.1f}..{max(ys):.1f}')
