"""Coloured line art (e.g. a CD sleeve) to one pen SVG per colour, centred on the A4 sheet.

usage: python colortrace.py <image> [name=colortrace] [size=120] [pen=0.35]

The image is scaled to size x size mm (120: a CD case insert) and centred on 105, 148.5, with crop marks at its
corners. Every inked pixel is sorted by colour: black (dark or grey) or one of the hue bins below; each colour is
traced like cdtrace.py (thin lines along their middle, solid areas filled). Colours with almost no ink are left out.
Plot the colours in file order, black last, so black lines lie on top.
"""
import sys
from pathlib import Path
import cv2, numpy as np
from scipy import ndimage
from hatchkit import write_svg
from rastertrace import trace_ink

src = sys.argv[1]
name = sys.argv[2] if len(sys.argv) > 2 else 'colortrace'
SIZE = float(sys.argv[3]) if len(sys.argv) > 3 else 120.0
PEN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.35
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
black = ink & ((s < 70) | (v < 60))
masks = {c: ink & ~black & np.logical_or.reduce([(h >= a) & (h < b) for a, b in bins]) for c, bins in BINS.items()}
masks['black'] = black
mm = SIZE / max(im.shape[:2])                               # mm per px
w = PEN / mm
x0, y0 = CX - im.shape[1] * mm / 2, CY - im.shape[0] * mm / 2

def clean(m, least):
    """Drop specks (JPEG fringes along other colours' lines)."""
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    if not n: return m
    size = ndimage.sum(m, lab, range(1, n + 1))
    return np.isin(lab, 1 + np.nonzero(size >= least)[0])

out = Path(name); out.mkdir(exist_ok=True)
pens, i = {}, 0
for c, m in masks.items():
    m = clean(m, w * w / 2)                                 # small enough to keep umlaut dots and thin stripes
    if m.sum() < 50 * w * w: print(f'{c}: almost no ink, left out'); continue
    lines, fill = trace_ink(m, w)
    ls = [[(x0 + x * mm, y0 + y * mm) for x, y in p] for p in lines + fill]
    if c == 'black':                                        # crop marks, 1 mm outside the corners
        X0, Y0, X1, Y1 = x0, y0, x0 + im.shape[1] * mm, y0 + im.shape[0] * mm
        for X, sx in ((X0, -1), (X1, 1)):
            for Y, sy in ((Y0, -1), (Y1, 1)):
                ls += [[(X + sx * 1, Y), (X + sx * 6, Y)], [(X, Y + sy * 1), (X, Y + sy * 6)]]
    i += 1; pens[c] = ls
    write_svg(out / f'{name}-{i}-{c}.svg', ls, SHOW[c], PEN)
body = ''.join(f'<g stroke="{SHOW[c]}">' + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls) + '</g>'
               for c, ls in pens.items())
(out / f'{name}-preview.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE + 20}mm" height="{SIZE + 20}mm" '
    f'viewBox="{CX - SIZE / 2 - 10} {CY - SIZE / 2 - 10} {SIZE + 20} {SIZE + 20}" style="background:#fff"><g fill="none" '
    f'stroke-width="{PEN}" stroke-linecap="round">{body}</g></svg>')
