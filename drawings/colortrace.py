"""Coloured line art (e.g. a CD sleeve) to one pen SVG per colour, centred on the A4 sheet.

usage: python colortrace.py <image> [name=colortrace] [size=120] [pen=0.35] [merge, e.g. pink=red,purple=blue]

The image is scaled to size x size mm (120: a CD case insert) and centred on 105, 148.5, with crop marks at its
corners. Every inked pixel is sorted by colour: black (dark or grey) or one of the hue bins below; each colour is
traced like cdtrace.py (thin lines along their middle, solid areas filled). Colours with almost no ink are left out.
Plot the colours in file order, black last, so black lines lie on top. merge draws a colour with another pen.
Strokes shorter than SHORT mm are drawn twice (there and back, dots twice round): a ballpoint often needs a few mm
of rolling before the ink flows.
Specks right next to a larger line of any colour are dropped (JPEG fringes, which a felt tip turns into blots);
freestanding small dots (umlauts) stay. In the colours, areas over 1.2 mm wide, solid or shaded with very fine
hatching (Gemini's striped arrows), are redrawn as an outline with even hatching; black keeps its traced fills
(pupils) and curls. Line pieces whose ends come within 0.3 mm are joined into one stroke
(another colour's line crossing a black line cuts it, and every extra pen-down leaves a blot with felt tips).
"""
import sys, math
from pathlib import Path
import cv2, numpy as np
from scipy import ndimage
from hatchkit import hatch, write_svg
from shapely.geometry import Polygon
from shapely.ops import unary_union
from rastertrace import trace_ink
from strokes import chain

src = sys.argv[1]
name = sys.argv[2] if len(sys.argv) > 2 else 'colortrace'
SIZE = float(sys.argv[3]) if len(sys.argv) > 3 else 120.0
PEN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.35
MERGE = dict(kv.split('=') for kv in sys.argv[5].split(',')) if len(sys.argv) > 5 and sys.argv[5] else {}
CX, CY, UP = 105, 148.5, 2
# OpenCV hue (0..180) bins, in plotting order; black comes last
BINS = {'pink': [(150, 172)], 'orange': [(8, 22)], 'red': [(0, 8), (172, 180)], 'green': [(35, 90)],
        'blue': [(90, 118)], 'purple': [(118, 150)]}
SHOW = {'pink': '#e0409a', 'orange': '#f08020', 'red': '#d02020', 'green': '#208040', 'blue': '#2060d0',
        'purple': '#7030a0', 'black': '#222'}

im = cv2.imread(src)
im = cv2.resize(im, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
h, s, v = cv2.split(cv2.cvtColor(im, cv2.COLOR_BGR2HSV))
ink = im.min(axis=2) < 150                                  # dark or strongly coloured
black = ink & ((s < 50) | (v < 60))                        # pale purple line edges reach s 60-70; black stays < 25
masks = {c: ink & ~black & np.logical_or.reduce([(h >= a) & (h < b) for a, b in bins]) for c, bins in BINS.items()}
masks['black'] = black
for a, b in MERGE.items():
    assert a in masks and b in masks, f'merge {a}={b}: colours are {", ".join(masks)}'
    masks[b] = masks[b] | masks.pop(a)
mm = SIZE / max(im.shape[:2])                               # mm per px
w = PEN / mm
x0, y0 = CX - im.shape[1] * mm / 2, CY - im.shape[0] * mm / 2

def parts(m):
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    return lab, (ndimage.sum(m, lab, range(1, n + 1)) if n else np.zeros(0))
DOT = (2 * w) ** 2                                          # smaller than this (px): a dot or a speck
big = np.zeros_like(black)
for m in masks.values():
    lab, size = parts(m); big |= np.isin(lab, 1 + np.nonzero(size >= DOT)[0])
near = cv2.distanceTransform((~big).astype(np.uint8), cv2.DIST_L2, 3) < 0.6 * w   # touching a larger line

def clean(m, least):
    """Drop specks: tiny bits, and small bits lying right next to a larger line (JPEG fringes)."""
    lab, size = parts(m)
    if not len(size): return m
    keep = size >= least
    objs = ndimage.find_objects(lab)
    for i in np.nonzero(keep & (size < DOT))[0]:
        sl = objs[i]
        compact = max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) <= 2 * w   # a speck, not a thin stripe
        if compact and near[sl][lab[sl] == i + 1].any(): keep[i] = False
    return np.isin(lab, 1 + np.nonzero(keep)[0])

SHORT = 3.0

def twice(l):
    """A short stroke drawn there and back (a closed one twice round), so the ink has time to start."""
    if sum(math.dist(a, b) for a, b in zip(l, l[1:])) >= SHORT: return l
    return l + l[1:] if math.dist(l[0], l[-1]) < 0.05 else l + l[-2::-1]

out = Path(name); out.mkdir(exist_ok=True)
pens, i = {}, 0
def disk(r_mm): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(r_mm / mm) + 1,) * 2)

def shaded(m):
    """Solid or finely hatched areas (lines closer than about 0.4 mm), at least 1.2 mm across."""
    m8 = m.astype(np.uint8)
    t = cv2.morphologyEx(cv2.morphologyEx(m8, cv2.MORPH_CLOSE, disk(0.2)), cv2.MORPH_OPEN, disk(0.6)) > 0
    lab, size = parts(t)
    return np.isin(lab, 1 + np.nonzero(size >= (2 / mm) ** 2)[0])

def polygons(mask):
    """Mask -> shapely polygons in mm (outer contours with their holes)."""
    cs, hier = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for i, c in enumerate(cs):
        if hier[0][i][3] != -1 or len(c) < 3: continue
        holes, j = [], hier[0][i][2]
        while j != -1:
            if len(cs[j]) >= 3: holes.append([(x0 + x * mm, y0 + y * mm) for x, y in cs[j][:, 0]])
            j = hier[0][j][0]
        out.append(Polygon([(x0 + x * mm, y0 + y * mm) for x, y in c[:, 0]], holes).buffer(0))
    return out

ANGLE = {'pink': 30, 'orange': 60, 'red': -45, 'green': 45, 'blue': 45, 'purple': -30}
for c, m in masks.items():
    m = clean(m, w * w / 2)                                 # small enough to keep umlaut dots and thin stripes
    if m.sum() < 50 * w * w: print(f'{c}: almost no ink, left out'); continue
    ls = []
    if c != 'black':                                        # solid or finely hatched areas: even hatching
        t = shaded(m)
        if t.any():
            reg = unary_union(polygons(t)).simplify(0.05)
            ls += [list(r.coords) for g in getattr(reg, 'geoms', [reg]) for r in [g.exterior, *g.interiors]]
            ls += hatch(reg, 0.5, ANGLE[c], inset=0.15, min_len=0.5)
            m = m & ~cv2.dilate(t.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
            m = clean(m, w * w / 2)
    lines, fill = trace_ink(m, w)
    ls += chain([[(x0 + x * mm, y0 + y * mm) for x, y in p] for p in lines], 0.3) + [[(x0 + x * mm, y0 + y * mm) for x, y in p] for p in fill]
    if c == 'black':                                        # crop marks, 1 mm outside the corners
        X0, Y0, X1, Y1 = x0, y0, x0 + im.shape[1] * mm, y0 + im.shape[0] * mm
        for X, sx in ((X0, -1), (X1, 1)):
            for Y, sy in ((Y0, -1), (Y1, 1)):
                ls += [[(X + sx * 1, Y), (X + sx * 6, Y)], [(X, Y + sy * 1), (X, Y + sy * 6)]]
    i += 1; pens[c] = ls
    ls = [twice(l) for l in ls]
    write_svg(out / f'{name}-{i}-{c}.svg', ls, SHOW[c], PEN)
body = ''.join(f'<g stroke="{SHOW[c]}">' + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls) + '</g>'
               for c, ls in pens.items())
(out / f'{name}-preview.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE + 20}mm" height="{SIZE + 20}mm" '
    f'viewBox="{CX - SIZE / 2 - 10} {CY - SIZE / 2 - 10} {SIZE + 20} {SIZE + 20}" style="background:#fff"><g fill="none" '
    f'stroke-width="{PEN}" stroke-linecap="round">{body}</g></svg>')
