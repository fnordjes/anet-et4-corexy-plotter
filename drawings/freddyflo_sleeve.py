"""A simple drawn CD sleeve (120 x 120 mm with crop marks, centred on the A4 sheet) for Freddy + Flo 4, in the
style of the CD labels (freddyflo.py): a garland with lights, baubles and stars along the top, the lettering, and
the cover's round window with a cross and falling snow. One SVG per ballpoint, plotted in file order:
orange, red, green, blue, black.

usage: python freddyflo_sleeve.py [name=freddyflo-sleeve]

Short strokes (lights, snow, small stars) are drawn twice round: ballpoints often skip on a short stroke.
"""
import math, random, sys
from pathlib import Path
import vpype as vp
from hatchkit import write_svg

name = sys.argv[1] if len(sys.argv) > 1 else 'freddyflo-sleeve'
CX, CY, SIZE = 105, 148.5, 120
X0, Y0 = CX - SIZE / 2, CY - SIZE / 2
K = 25.4 / 96
rng = random.Random(4)
PENS = {'orange': '#f08020', 'red': '#d02020', 'green': '#208040', 'blue': '#2060d0', 'black': '#222'}
layers = {p: [] for p in PENS}


def P(x, y): return (X0 + x, Y0 + y)                                   # sleeve mm (0..120) -> sheet mm


def text(s, font, cap, x, y):
    return [[P(x + p.real * K, y + p.imag * K) for p in l] for l in vp.text_line(s, font, size=cap / 0.7 / K, align='center')]


def circle(x, y, r, n=None, turns=1):
    n = n or max(8, int(2 * math.pi * r / 0.6))
    return [P(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n * turns + 1)]


def star(x, y, r, rot=0.0, turns=1):
    pts = [P(x + (r if i % 2 == 0 else r * 0.42) * math.sin(rot + i * math.pi / 5),
             y - (r if i % 2 == 0 else r * 0.42) * math.cos(rot + i * math.pi / 5)) for i in range(10)]
    return (pts * turns) + [pts[0]]


# garland: two swags across the top, a needle zigzag drawn as one stroke along each swag
def swag(t, xa, xb, ya, sag): x = xa + (xb - xa) * t; return x, ya + sag * 4 * t * (1 - t)
for xa, xb in ((-2, 60), (60, 122)):
    pts = []
    for i in range(121):
        t = i / 120; x, y = swag(t, xa, xb, 6, 9)
        dx, dy = swag(min(1, t + 0.01), xa, xb, 6, 9)[0] - swag(max(0, t - 0.01), xa, xb, 6, 9)[0], \
                 swag(min(1, t + 0.01), xa, xb, 6, 9)[1] - swag(max(0, t - 0.01), xa, xb, 6, 9)[1]
        L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L; s = 1.6 if i % 2 else -1.6
        if 0 <= x <= 120: pts.append(P(x + nx * s, y + ny * s))
    layers['green'].append(pts)
    for t in (0.08, 0.22, 0.36, 0.5, 0.64, 0.78, 0.92):                 # fairy lights
        x, y = swag(t, xa, xb, 6, 9)
        if 1 < x < 119: layers['orange'].append(circle(x, y + 2.6, 0.45, turns=2))
    x, y = swag(0.5, xa, xb, 6, 9)                                     # bauble on a string at the low point
    layers['black'].append([P(x, y + 1.5), P(x, y + 7)])
    layers['red'].append(circle(x, y + 10, 3.0))
    layers['red'].append([P(x - 1.2, y + 7.2), P(x + 1.2, y + 7.2)])
for x, y, r, rot in ((60, 7, 3.6, 0.0), (8, 20, 2.6, 0.2), (112, 20, 2.6, -0.2), (20, 70, 2.2, 0.1), (100, 70, 2.2, -0.15), (14, 96, 1.8, -0.1), (106, 96, 1.8, 0.2)):
    layers['orange'].append(star(x, y, r, rot, turns=2 if r < 3 else 1))

# lettering
layers['black'] += text('Maria Kling', 'scripts', 5.0, 60, 30)
title = text('Freddy + Flo', 'timesrb', 11.0, 60, 46)
layers['red'] += title + [[(x + 0.25, y + 0.1) for x, y in l] for l in title]   # drawn twice, slightly offset: bolder
layers['black'] += text('Advent, Advent, der Wichtel rennt!', 'futural', 3.4, 60, 59.5)

# the round window: frame, cross bars, snow (inside only), a drift along the bottom
WX, WY, WR = 60, 89, 23
layers['blue'] += [circle(WX, WY, WR), circle(WX, WY, WR + 1.2)]
for a, b in (((WX - 0.8, WY - WR), (WX - 0.8, WY + WR)), ((WX + 0.8, WY - WR), (WX + 0.8, WY + WR))):
    layers['black'].append([P(*a), P(*b)])
h = math.sqrt(WR ** 2 - 4 ** 2)
for yy in (WY - 4 - 0.8, WY - 4 + 0.8):
    w = math.sqrt(WR ** 2 - (yy - WY) ** 2); layers['black'].append([P(WX - w, yy), P(WX + w, yy)])
drift = [P(WX - 18.5 + i * 0.5, WY + 13 + 1.5 * math.sin(i / 9) - 2.5 * math.sin(math.pi * i / 74)) for i in range(75)]
layers['blue'].append(drift)
flakes = []
while len(flakes) < 26:
    x, y = rng.uniform(WX - WR + 2, WX + WR - 2), rng.uniform(WY - WR + 2, WY + 11)
    if math.hypot(x - WX, y - WY) < WR - 2.5 and abs(x - WX) > 2 and abs(y - (WY - 4)) > 2 and \
       all(math.dist((x, y), f) > 4 for f in flakes): flakes.append((x, y))
layers['blue'] += [circle(x, y, 0.5, turns=2) for x, y in flakes]
layers['black'] += text('Teil 4', 'futural', 3.4, 60, 117)

# crop marks, 1..6 mm outside the corners
for X, sx in ((X0, -1), (X0 + SIZE, 1)):
    for Y, sy in ((Y0, -1), (Y0 + SIZE, 1)):
        layers['black'] += [[(X + sx * 1, Y), (X + sx * 6, Y)], [(X, Y + sy * 1), (X, Y + sy * 6)]]

out = Path(name); out.mkdir(exist_ok=True)
body = ''
for i, (pen, ls) in enumerate(layers.items(), 1):
    inside = [q for l in ls for q in l if not (X0 - 7 <= q[0] <= X0 + SIZE + 7 and Y0 - 7 <= q[1] <= Y0 + SIZE + 7)]
    assert not inside, f'{pen}: drawn outside the sleeve'
    write_svg(out / f'{name}-{i}-{pen}.svg', ls, PENS[pen], 0.35)
    body += f'<g stroke="{PENS[pen]}">' + ''.join('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in ls) + '</g>'
(out / f'{name}-preview.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE + 20}mm" height="{SIZE + 20}mm" '
    f'viewBox="{X0 - 10} {Y0 - 10} {SIZE + 20} {SIZE + 20}" style="background:#fff"><g fill="none" stroke-width="0.35" '
    f'stroke-linecap="round"><rect x="{X0}" y="{Y0}" width="{SIZE}" height="{SIZE}" stroke="#ddd"/>{body}</g></svg>')
