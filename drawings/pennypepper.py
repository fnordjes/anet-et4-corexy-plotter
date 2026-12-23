"""CD label for Penny Pepper, Teil 12: the title lettering traced from Micha's cut-out, a striped ring
round the hole, and 'Teil 12 CD 1' along the rim.

usage: python pennypepper.py <cut-out.xcf> [label='Teil 12 CD 1'] [name=pennypepper]

The XCF's last layer holds the title, cut out from the cover with the yellow background removed. The drawing
sits on the alignment sheet's CD guide (centre 105, 148.5 on the A4 sheet). One SVG per pen:
  -1-pink: ring and magnifying glass, -2-teal: 'Penny Pepper', -3-black: subtitle and label.
"""
import math, subprocess, sys, tempfile
from pathlib import Path
import cv2, numpy as np, vpype as vp
from scipy import ndimage
from hatchkit import write_svg
from rastertrace import skeleton_paths

src = sys.argv[1]; label = sys.argv[2] if len(sys.argv) > 2 else 'Teil 12 CD 1'
name = sys.argv[3] if len(sys.argv) > 3 else 'pennypepper'
CX, CY = 105, 148.5                       # CD centre on the A4 sheet (SVG, y down)
R_DISC, R_HUB = 60, 20                     # disc radius; nothing is drawn inside the clear hub
RING = (21.0, 24.0)                        # striped ring round the hole
TITLE_W = 44                               # width of the title block, mm
GAP = 3                                    # from the ring to the title and the subtitle, mm
LABEL_H, LABEL_R = 4.5, 55                 # label cap height and baseline radius, mm

with tempfile.TemporaryDirectory() as t:
    png = Path(t) / 'title.png'
    n = int(subprocess.run(['magick', 'identify', '-format', '%n\n', src], capture_output=True, text=True).stdout.split()[0])
    subprocess.run(['magick', f'{src}[{n - 1}]', '+repage', str(png)], check=True)
    im = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)
bgr, alpha = im[..., :3], im[..., 3] > 128
h, s, v = cv2.split(cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV))
dark = alpha & (v < 120)
pink = alpha & ((h > 150) | (h < 8)) & (s > 90) & (v < 235)
ink = cv2.morphologyEx((dark | pink).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0

# the parts: big components are letters; the magnifier is whatever touches pink; the subtitle lies below the
# widest empty band of rows between the title and the subtitle
lab, nlab = ndimage.label(ink, structure=np.ones((3, 3)))
size = ndimage.sum(ink, lab, range(1, nlab + 1))
big = np.isin(lab, 1 + np.nonzero(size > 150)[0])
pinkfrac = ndimage.sum(pink, lab, range(1, nlab + 1)) / np.maximum(size, 1)
glass = np.isin(lab, 1 + np.nonzero((size > 150) & (pinkfrac > 0.6))[0])   # letter edges are a little reddish too
rows = np.nonzero(big.any(1))[0]
gaps = [(b - a, a, b) for a, b in zip(rows, rows[1:]) if b - a > 1]
_, g0, g1 = max(g for g in gaps if rows[0] + 0.25 * np.ptp(rows) < g[1] < rows[-1] - 0.2 * np.ptp(rows))
def crop(m, keep):
    ys, xs = np.nonzero(keep); y0, y1, x0, x1 = ys.min() - 4, ys.max() + 5, xs.min() - 4, xs.max() + 5
    out = np.zeros_like(m); out[y0:y1, x0:x1] = m[y0:y1, x0:x1]; return out
rowsel = np.zeros_like(ink); rowsel[:g0 + 1] = True
title = crop(ink & ~glass & rowsel, big & ~glass & rowsel)
sub = crop(ink & ~rowsel, big & ~rowsel)                      # keeps the umlaut dots, drops specks outside
glass = ink & glass

tx0, tx1 = np.nonzero((big & rowsel).any(0))[0][[0, -1]]      # title block incl. the magnifier
sc = TITLE_W / (tx1 - tx0)                                     # mm per px
ty1 = np.nonzero((big & rowsel).any(1))[0][-1]
sy0 = np.nonzero((big & ~rowsel).any(1))[0][0]
sx = np.nonzero((big & ~rowsel).any(0))[0]
def place(paths, ox, oy, X, Y):                                # px (ox, oy) goes to SVG (X, Y)
    return [[(X + (x - ox) * sc, Y + (y - oy) * sc) for x, y in p] for p in paths]
tcx = (tx0 + tx1) / 2
title_l = place(skeleton_paths(title), tcx, ty1, CX, CY - RING[1] - GAP)
glass_l = place(skeleton_paths(glass), tcx, ty1, CX, CY - RING[1] - GAP)
sub_l = place(skeleton_paths(sub, dot=6), (sx[0] + sx[-1]) / 2, sy0, CX, CY + RING[1] + GAP)

# striped ring: two circles and slanted bars, like the cover's candy-striped hoop
def circle(r, n=144): return [(CX + r * math.cos(2 * math.pi * i / n), CY + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
ring = [circle(RING[0]), circle(RING[1])]
for k in range(40):
    a = 2 * math.pi * k / 40
    ring.append([(CX + RING[0] * math.cos(a), CY + RING[0] * math.sin(a)), (CX + RING[1] * math.cos(a + 0.09), CY + RING[1] * math.sin(a + 0.09))])

# label along the bottom rim, upright, reading left to right
k = 25.4 / 96
glyphs = [[(p.real * k, -p.imag * k) for p in l] for l in vp.text_line(label, 'futural', size=LABEL_H / 0.7 / k, align='center')]
def bend(x, y):                                                # y up from the baseline, towards the centre
    r = LABEL_R - y; a = math.pi / 2 - x / LABEL_R            # SVG y down: the bottom of the disc is +90 deg
    return (CX + r * math.cos(a), CY + r * math.sin(a))
label_l = [[bend(x, y) for x, y in g] for g in glyphs]

pens = {'1-pink': (ring + glass_l, '#e0408a'), '2-teal': (title_l, '#1aa3a3'), '3-black': (sub_l + label_l, '#222')}
out = Path(name); out.mkdir(exist_ok=True)
for i, (pen, (ls, col)) in enumerate(pens.items()):
    worst = max(math.dist(q, (CX, CY)) for l in ls for q in l); inner = min(math.dist(q, (CX, CY)) for l in ls for q in l)
    print(f'{pen}: {len(ls)} lines, radius {inner:.1f}..{worst:.1f} mm')
    assert R_HUB <= inner and worst <= R_DISC - 2, 'outside the label area'
    write_svg(out / f'{name}-{pen}.svg', ls, col, 0.5)
guide = f'<circle cx="{CX}" cy="{CY}" r="{R_DISC}" stroke="#bbb"/><circle cx="{CX}" cy="{CY}" r="7.5" stroke="#bbb"/><circle cx="{CX}" cy="{CY}" r="{R_HUB}" stroke="#ddd" stroke-dasharray="1 1"/>'
body = ''.join(f'<g stroke="{col}">' + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls) + '</g>' for ls, col in pens.values())
(out / f'{name}-preview.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="130mm" height="130mm" viewBox="{CX - 65} {CY - 65} 130 130" style="background:#fff"><g fill="none" stroke-width="0.4" stroke-linecap="round">{guide}{body}</g></svg>')
