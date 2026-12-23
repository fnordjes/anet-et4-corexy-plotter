"""Black line art of a CD label (a disc drawn in a square image) to one pen SVG on the alignment sheet's CD guide.

usage: python cdtrace.py <image> [name=cdtrace] [clear=20] [pen=0.35] [fit=squeeze|cut] [reach=58]

Finds the disc's edge and hole in the image (Hough circles), scales the disc to 120 mm and centres it on
105, 148.5 (the CD guide on the A4 sheet). The disc's own edge and hub circles are not drawn. Nothing is drawn
closer to the centre than `clear` mm (the CD's clear hub) or closer than 2 mm to the edge. fit=cut drops what
lies inside `clear`; fit=squeeze (default) moves everything outwards, from the drawing's innermost line to `clear`,
so nothing is lost (near the hub the drawing is stretched along the circle, at most by clear / that radius).
The image's hub circle is kept only where drawing lies right outside it (letters or figures it cuts off, as in
the image); free stretches of it go. Lines crossing it are bridged.
reach: the squeeze only moves what lies closer to the centre than this (mm); further out the drawing is untouched.
Thin lines become one stroke along their middle; solid black areas (pupils, noses, filled stars) are filled
with nested outlines `pen` mm apart.
"""
import math, sys
from pathlib import Path
import cv2, numpy as np
from scipy import ndimage
from hatchkit import write_svg
from rastertrace import trace_ink

src = sys.argv[1]
name = sys.argv[2] if len(sys.argv) > 2 else 'cdtrace'
CLEAR = float(sys.argv[3]) if len(sys.argv) > 3 else 20.0
PEN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.35
FIT = sys.argv[5] if len(sys.argv) > 5 else 'squeeze'
assert FIT in ('squeeze', 'cut'), 'fit is squeeze or cut'
REACH = float(sys.argv[6]) if len(sys.argv) > 6 else None
UP = 2                                                                     # trace at twice the size: smoother lines
CX, CY, R_DISC, EDGE = 105, 148.5, 60.0, 2.0

g = cv2.imread(src, cv2.IMREAD_GRAYSCALE)
g = cv2.resize(g, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
blur = cv2.medianBlur(g, 5)
def circle(lo, hi, near=None):
    """The strongest circle of radius lo..hi px; with near, the strongest one centred within 3 % of the disc radius."""
    c = cv2.HoughCircles(blur, cv2.HOUGH_GRADIENT, 1.5, 50 if near is None else 1, param1=120, param2=60, minRadius=lo, maxRadius=hi)
    c = [] if c is None else c[0]
    if near is not None: c = [q for q in c if math.dist(q[:2], near[:2]) < 0.03 * near[2]]
    return c[0] if len(c) else None
S = min(g.shape)
disc = circle(int(S * 0.40), int(S * 0.5)); assert disc is not None, 'no disc edge found'
ox, oy, r_out = disc                                                       # the disc's edge
hub = circle(int(r_out * 0.18), int(r_out * 0.35), near=disc)             # the hub circle round the hole
assert hub is not None, 'no hub circle round the centre'
hole = circle(int(r_out * 0.08), int(r_out * 0.16), near=disc)            # the hole, if the image draws it
r_hub, r_hole = hub[2], (hole[2] if hole is not None else 0)
mm = R_DISC / r_out                                                        # mm per px
print(f'disc centre {ox / UP:.0f},{oy / UP:.0f} radius {r_out / UP:.0f} px, hole radius {r_hole * mm:.1f} mm (0: not drawn), hub radius {r_hub * mm:.1f} mm')

ink = g < 128
yy, xx = np.mgrid[:g.shape[0], :g.shape[1]]
rr = np.hypot(xx - ox, yy - oy) * mm
rp = rr / mm                                                               # radius in px
T = 0.45 / mm                                                              # half the width of a thin circle line, px
# the hub ring may be drawn thick: its inner and outer edge are the radii where most angles are ink
def inked(r):
    t = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    y = np.clip(np.round(oy + r * np.sin(t)).astype(int), 0, g.shape[0] - 1); x = np.clip(np.round(ox + r * np.cos(t)).astype(int), 0, g.shape[1] - 1)
    return ink[y, x].mean() > 0.5
r_in = r_out_ring = r_hub
while r_out_ring < r_hub + 3 / mm and inked(r_out_ring + 1): r_out_ring += 1
while r_in > r_hub - 3 / mm and inked(r_in - 1): r_in -= 1
r_in, r_out_ring = min(r_in, r_hub - T), max(r_out_ring, r_hub + T)
print(f'hub ring {r_in * mm:.1f}..{r_out_ring * mm:.1f} mm')
band = (rp >= r_in - 2) & (rp <= r_out_ring + 2)                           # the hub ring
probe = cv2.dilate(ink.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
iy, ix = np.nonzero(band); a = np.arctan2(iy - oy, ix - ox)
def at(r): return probe[np.clip(np.round(oy + r * np.sin(a)).astype(int), 0, g.shape[0] - 1),
                        np.clip(np.round(ox + r * np.cos(a)).astype(int), 0, g.shape[1] - 1)]
# stretches of the hub circle with drawing right outside it (letters or figures it cuts off) stay; gaps up to
# 4 mm between such stretches are kept too, longer free stretches of the circle go
ring = np.zeros(720, bool)                                                 # half-degree steps
for r in np.arange(r_out_ring + 4, r_out_ring + 2 + 1.5 / mm, 1.0):
    for k, deg in enumerate(np.arange(720) / 2):
        t = math.radians(deg); y, x = int(round(oy + r * math.sin(t))), int(round(ox + r * math.cos(t)))
        if 0 <= y < g.shape[0] and 0 <= x < g.shape[1] and ink[y, x]: ring[k] = True
gap = int(math.degrees(4 / (r_hub * mm)) * 2)
ring = ndimage.binary_closing(np.r_[ring, ring, ring], np.ones(gap))[720:1440] if ring.any() else ring
keep = ring[(np.round(np.degrees(a) * 2).astype(int)) % 720]
thin = np.abs(rp[iy, ix] - r_hub) <= T                                    # a kept stretch is drawn as one thin arc
ink[iy, ix] = ink[iy, ix] & ((at(r_in - 5) & at(r_out_ring + 5)) | (keep & thin))
ink &= (rp >= r_in - 2) & (rr <= R_DISC - EDGE)                            # inside the ring (hole too) and the disc's edge go
R_IN = rr[ink].min()                                                       # the drawing's innermost line, mm
print(f'innermost line at {R_IN:.1f} mm')
if FIT == 'cut': ink &= rr >= CLEAR

w = PEN / mm                                                               # pen width in px
lines, fill = trace_ink(ink, w)

OUT = REACH or R_DISC - EDGE
def place(paths):
    def f(x, y):
        dx, dy = (x - ox) * mm, (y - oy) * mm; r = math.hypot(dx, dy)
        if FIT == 'squeeze' and R_IN < CLEAR and 0 < r < OUT: k = (CLEAR + (r - R_IN) * (OUT - CLEAR) / (OUT - R_IN)) / r; dx, dy = dx * k, dy * k
        return (CX + dx, CY + dy)
    return [[f(x, y) for x, y in p] for p in paths]
ls = place(lines) + place(fill)
out = Path(name); out.mkdir(exist_ok=True)
print(f'{len(lines)} lines, {len(fill)} fill outlines')
write_svg(out / f'{name}-1-black.svg', ls, '#222', PEN)
guide = (f'<circle cx="{CX}" cy="{CY}" r="{R_DISC}" stroke="#bbb"/><circle cx="{CX}" cy="{CY}" r="7.5" stroke="#bbb"/>'
         f'<circle cx="{CX}" cy="{CY}" r="{CLEAR}" stroke="#ddd" stroke-dasharray="1 1"/>')
body = ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls)
(out / f'{name}-preview.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="130mm" height="130mm" viewBox="{CX - 65} {CY - 65} 130 130" style="background:#fff"><g fill="none" stroke-width="0.4" stroke-linecap="round">{guide}<g stroke="#222" stroke-width="{PEN}">{body}</g></g></svg>')
