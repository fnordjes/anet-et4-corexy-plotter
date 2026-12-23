"""A simple lettered CD label, one pen: author and title above the hole, the subtitle below it, a few stars at the
sides and the CD number along the bottom rim (Freddy + Flo 4: three CDs).

usage: python freddyflo.py [cd=1] [name=freddyflo-cd<cd>]

Centred on the alignment sheet's CD guide (105, 148.5 on the A4 sheet); everything stays between the 20 mm clear
hub and 2 mm inside the disc's edge.
"""
import math, sys
from pathlib import Path
import vpype as vp
from hatchkit import write_svg

CD = sys.argv[1] if len(sys.argv) > 1 else '1'
name = sys.argv[2] if len(sys.argv) > 2 else f'freddyflo-cd{CD}'
CX, CY = 105, 148.5
R_DISC, R_HUB, R_MAX = 60, 20, 57.5
K = 25.4 / 96                                                   # vpype px -> mm


def text(s, font, cap, x, y, cap_ratio=0.7):
    """Single-stroke text, centred on x, baseline at y (SVG mm, y down); cap = capital height in mm."""
    size = cap / cap_ratio / K
    return [[(x + p.real * K, y + p.imag * K) for p in l] for l in vp.text_line(s, font, size=size, align='center')]


def fit(lines, r=R_MAX):
    """Shrink a text block about its own centre until it lies inside radius r."""
    xs = [q[0] for l in lines for q in l]; ys = [q[1] for l in lines for q in l]
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    s = 1.0
    while max(math.dist((mx + (x - mx) * s, my + (y - my) * s), (CX, CY)) for l in lines for x, y in l) > r: s -= 0.01
    return [[(mx + (x - mx) * s, my + (y - my) * s) for x, y in l] for l in lines], s


def star(x, y, r, rot=0.0):
    pts = [(x + (r if i % 2 == 0 else r * 0.42) * math.sin(rot + i * math.pi / 5),
            y - (r if i % 2 == 0 else r * 0.42) * math.cos(rot + i * math.pi / 5)) for i in range(10)]
    return pts + [pts[0]]


author = text('Maria Kling', 'scripts', 4.2, CX, CY - 46)
title, s_title = fit(text('Freddy + Flo', 'timesrb', 8.5, CX, CY - 30))
sub = text('Advent, Advent,', 'futural', 4.2, CX, CY + 30) + text('der Wichtel rennt!', 'futural', 4.2, CX, CY + 37.5)
sub, s_sub = fit(sub)

# CD number along the bottom rim, upright, reading left to right
LABEL_R = 53.5
glyphs = text(f'Teil 4  -  CD {CD} von 3', 'futural', 3.6, 0, 0)
def bend(x, y):                                                 # y down = away from the centre
    r = LABEL_R + y; a = math.pi / 2 - x / LABEL_R
    return (CX + r * math.cos(a), CY + r * math.sin(a))
rim = [[bend(x, y) for x, y in g] for g in glyphs]

# a few stars at both sides of the hole, like the cover's garland
stars = [star(CX + sx * dx, CY + dy, r, rot) for sx in (-1, 1)
         for dx, dy, r, rot in ((34, -6, 3.2, 0.1), (44, 6, 2.4, -0.2), (29, 11, 1.8, 0.3))]

ls = author + title + sub + rim + stars
inner = min(math.dist(q, (CX, CY)) for l in ls for q in l); outer = max(math.dist(q, (CX, CY)) for l in ls for q in l)
print(f'{name}: {len(ls)} lines, radius {inner:.1f}..{outer:.1f} mm, title scaled {s_title:.2f}, subtitle {s_sub:.2f}')
assert R_HUB <= inner and outer <= R_DISC - 2, 'outside the label area'
out = Path(name); out.mkdir(exist_ok=True)
write_svg(out / f'{name}-1-black.svg', ls, '#222', 0.5)
guide = (f'<circle cx="{CX}" cy="{CY}" r="{R_DISC}" stroke="#bbb"/><circle cx="{CX}" cy="{CY}" r="7.5" stroke="#bbb"/>'
         f'<circle cx="{CX}" cy="{CY}" r="{R_HUB}" stroke="#ddd" stroke-dasharray="1 1"/>')
body = '<g stroke="#222">' + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls) + '</g>'
(out / f'{name}-preview.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="130mm" height="130mm" '
    f'viewBox="{CX - 65} {CY - 65} 130 130" style="background:#fff"><g fill="none" stroke-width="0.4" '
    f'stroke-linecap="round">{guide}{body}</g></svg>')
