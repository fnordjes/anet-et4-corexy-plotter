"""A painted cover (full colour, no line art) as a hatched pen drawing, one SVG per pen, centred on the A4 sheet.

usage: python covertrace.py <image> [name=covertrace] [size=120] [sun=0.51,0.39]

Outlines: an XDoG filter (a soft difference of Gaussians) turns the painting's edges and drawn lines into line art,
traced in black along the middle of each line. Colour: the image is smoothed (mean shift) and every pixel gets the
nearest reference colour in COLOURS (Lab distance), which names a pen and a hatch spacing (None: paper). Areas of
a colour at least WIDE mm across are hatched (serpentine strokes, one angle per pen); smaller bits are left to
the outlines. Colours marked 'radial' (the cover's rays) are hatched with lines through the sun point (a fraction
of the image's width and height) instead. The result is size x size mm with crop marks; plot the pens in PENS order, black last.
"""
import sys
from pathlib import Path
import cv2, numpy as np
from scipy import ndimage
from shapely.geometry import Polygon
from shapely.ops import unary_union
from hatchkit import hatch, fold, lines as hk_lines, write_svg
from shapely.geometry import LineString
import math
from rastertrace import skeleton_paths
from strokes import chain

src = sys.argv[1]
name = sys.argv[2] if len(sys.argv) > 2 else 'covertrace'
SIZE = float(sys.argv[3]) if len(sys.argv) > 3 else 120.0
SUN = [float(v) for v in (sys.argv[4] if len(sys.argv) > 4 else '0.51,0.39').split(',')]
CX, CY = 105, 148.5
PX = 0.1                                                    # mm per px of the colour image
LPX = 0.05                                                  # mm per px of the outline image
WIDE = 1.5                                                  # narrower colour areas are not hatched
PEN = 0.35                                                  # ballpoint line, mm
# reference colour (RGB) -> (pen, hatch spacing mm); spacing None = paper
COLOURS = {
    'yellow':      ((250, 200, 40),  None),
    'ray':         ((240, 160, 25),  ('orange', 1.6, 'radial')),
    'hair':        ((235, 165, 80),  ('orange', 1.6)),
    'cream':       ((248, 232, 190), None),
    'white':       ((250, 250, 248), None),
    'skin':        ((245, 205, 175), None),
    'grey':        ((170, 170, 175), ('black', 2.2)),
    'dark':        ((30, 35, 40),    ('black', 0.7)),
    'darkbrown':   ((70, 45, 40),    ('black', 1.0)),
    'brown':       ((150, 85, 60),   ('red', 1.3)),
    'teal':        ((40, 170, 135),  ('teal', 0.6)),
    'green':       ((90, 140, 90),   ('teal', 1.1)),     # only a few bits: drawn with the teal pen
    'pink':        ((225, 55, 140),  ('red', 0.9)),
    'red':         ((200, 40, 45),   ('red', 0.8)),
    'lightblue':   ((160, 205, 230), ('blue', 1.8)),
    'purple':      ((110, 70, 150),  ('blue', 1.0)),
}
PENS = {'orange': (45, '#f08020'), 'red': (-45, '#d02020'), 'teal': (0, '#1aa3a3'), 'green': (90, '#208040'),
        'blue': (30, '#2060d0'), 'black': (60, '#222')}

im = cv2.imread(src)
n = round(SIZE / PX)
im = cv2.resize(im, (n, n), interpolation=cv2.INTER_AREA)
smooth = cv2.pyrMeanShiftFiltering(im, 6, 28)
lab = cv2.cvtColor(smooth, cv2.COLOR_BGR2LAB).astype(np.float32)
names = list(COLOURS)
ref = cv2.cvtColor(np.uint8([[c[::-1] for c, _ in COLOURS.values()]]), cv2.COLOR_BGR2LAB).astype(np.float32)[0]
cls = np.argmin(((lab[:, :, None, :] - ref[None, None]) ** 2).sum(-1), axis=2).astype(np.uint8)
cls = cv2.medianBlur(cls, 5)                                # tidy the boundaries, drop single-pixel noise

def to_mm(x, y): return (CX - SIZE / 2 + x * PX, CY - SIZE / 2 + y * PX)

def polygons(mask):
    """Mask -> shapely polygons in mm (outer contours with their holes)."""
    cs, hier = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    if hier is None: return out
    for i, c in enumerate(cs):
        if hier[0][i][3] != -1 or len(c) < 3: continue
        holes = []; j = hier[0][i][2]
        while j != -1:
            if len(cs[j]) >= 3: holes.append([to_mm(*p[0]) for p in cs[j]])
            j = hier[0][j][0]
        p = Polygon([to_mm(*q[0]) for q in c], holes).buffer(0)
        if p.area > 0.5: out.append(p)
    return out

def radial(reg, sp):
    """Lines through the sun point, sp apart at 40 mm from it, each piece of the region folded into strokes."""
    sx, sy = CX - SIZE / 2 + SUN[0] * SIZE, CY - SIZE / 2 + SUN[1] * SIZE
    n = int(2 * math.pi * 40 / sp); res = []
    for part in getattr(reg.buffer(-0.3), 'geoms', [reg.buffer(-0.3)]):
        if part.is_empty or part.area < 1: continue
        segs = [hk_lines(LineString([(sx, sy), (sx + 200 * math.cos(2 * math.pi * k / n), sy + 200 * math.sin(2 * math.pi * k / n))]).intersection(part), 0.6)
                for k in range(n)]
        res += fold(segs, part, sp * 3)
    return res

layers = {p: [] for p in PENS}
# outlines (XDoG): fine drawn lines and edges between colours
g = cv2.cvtColor(cv2.imread(src), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
g = cv2.resize(g, (round(SIZE / LPX),) * 2, interpolation=cv2.INTER_CUBIC)
a, b = cv2.GaussianBlur(g, (0, 0), 1.2), cv2.GaussianBlur(g, (0, 0), 1.2 * 1.6)
d = 21 * a - 20 * b
line = d < -0.02                                            # XDoG with a hard threshold
lab_l, nl = ndimage.label(line, structure=np.ones((3, 3)))
size_l = ndimage.sum(line, lab_l, range(1, nl + 1))
line = np.isin(lab_l, 1 + np.nonzero(size_l >= (0.45 / LPX) ** 2)[0])  # specks of the painted texture (umlaut dots stay)
layers['black'] += [[(CX - SIZE / 2 + x * LPX, CY - SIZE / 2 + y * LPX) for x, y in p] for p in skeleton_paths(line, spur=0.5 / LPX)]
# solid dark dots (umlauts, freckles): very dark small round blobs of the original, drawn as small circles
lab_d, nd = ndimage.label(g < 0.25, structure=np.ones((3, 3)))
for sl in ndimage.find_objects(lab_d):
    hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    if 0.35 / LPX <= max(hh, ww) <= 1.2 / LPX and min(hh, ww) >= 0.6 * max(hh, ww):
        x, y = CX - SIZE / 2 + (sl[1].start + ww / 2) * LPX, CY - SIZE / 2 + (sl[0].start + hh / 2) * LPX
        r = max(0.18, max(hh, ww) * LPX / 2 - 0.2)          # >= 1.1 mm round: gcode.py drops shorter strokes
        layers['black'].append([(x + r * math.cos(t * math.pi / 4), y + r * math.sin(t * math.pi / 4)) for t in range(9)])
narrow_px = round(WIDE / PX)
for k, (cname, (_, spec)) in enumerate(COLOURS.items()):
    if spec is None: continue
    pen, sp = spec[:2]
    m = cls == k
    m = ndimage.binary_opening(m, np.ones((2, 2)))          # specks
    wide = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (narrow_px,) * 2)) > 0
    reg = unary_union(polygons(wide)).simplify(0.05)
    if reg.is_empty: pass
    elif 'radial' in spec: layers[pen] += radial(reg, sp)
    else: layers[pen] += hatch(reg, sp, PENS[pen][0], inset=0.3, min_len=0.6)
    print(f'{cname:10s} {pen:6s} {sp} mm: {m.mean() * 100:4.1f} % of the picture')

out = Path(name); out.mkdir(exist_ok=True)
X0, Y0, X1, Y1 = CX - SIZE / 2, CY - SIZE / 2, CX + SIZE / 2, CY + SIZE / 2
for X, sx in ((X0, -1), (X1, 1)):                           # crop marks
    for Y, sy in ((Y0, -1), (Y1, 1)):
        layers['black'] += [[(X + sx * 1, Y), (X + sx * 6, Y)], [(X, Y + sy * 1), (X, Y + sy * 6)]]
i, body = 0, ''
for pen, ls in layers.items():
    if not ls: continue
    ls = [l for l in chain(ls, 0.15) if sum(math.dist(a, b) for a, b in zip(l, l[1:])) >= 1.0]   # gcode.py drops shorter ones
    i += 1
    write_svg(out / f'{name}-{i}-{pen}.svg', ls, PENS[pen][1], PEN)
    body += f'<g stroke="{PENS[pen][1]}">' + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls) + '</g>'
(out / f'{name}-preview.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE + 20}mm" height="{SIZE + 20}mm" '
    f'viewBox="{X0 - 10} {Y0 - 10} {SIZE + 20} {SIZE + 20}" style="background:#fff"><g fill="none" stroke-width="{PEN}" '
    f'stroke-linecap="round">{body}</g></svg>')
cv2.imwrite(str(out / f'{name}-classes.png'), np.uint8([c[::-1] for c, _ in COLOURS.values()])[cls])
