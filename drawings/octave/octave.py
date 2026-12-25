from pathlib import Path
import math

W, H = 210, 297
CX, CY = W / 2, 120

# Display colours only (approximate uni-ball set); each layer = one pen.
PENS = [
    ("1-black",      "#1a1a1a"),
    ("2-violet",     "#5b3a8c"),
    ("3-blue",       "#1d4f9a"),
    ("4-light-blue", "#1fa3df"),
    ("5-green",      "#1e8a47"),
    ("6-orange",     "#ec6a24"),
    ("7-red",        "#d41f2c"),
    ("8-pink",       "#e0247a"),
]
N = len(PENS)


def path_d(pts):
    s = [f"M{pts[0][0]:.2f},{pts[0][1]:.2f}"]
    s += [f"L{x:.2f},{y:.2f}" for x, y in pts[1:]]
    return "".join(s)


def band(k):
    """Annular guilloche braid: M phase-shifted sine rings between ri and ro."""
    ri = 12 + k * 9.6
    ro = ri + 8.4
    rm, amp = (ri + ro) / 2, (ro - ri) / 2
    n = max(6, round(2 * math.pi * rm / 10))
    M = 5
    out = []
    for j in range(M):
        ph = 2 * math.pi * j / M
        steps = max(600, n * 40)
        pts = []
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            r = rm + amp * math.sin(n * a + ph) * (0.75 + 0.25 * math.cos(3 * a + k))
            pts.append((CX + r * math.cos(a), CY + r * math.sin(a)))
        out.append(path_d(pts))
    # thin border circle on outside of band
    pts = [(CX + (ro + 0.9) * math.cos(2*math.pi*i/720), CY + (ro + 0.9) * math.sin(2*math.pi*i/720)) for i in range(721)]
    out.append(path_d(pts))
    return out


def waves(k):
    """Band of flowing lines at the bottom: each pen gets its slice."""
    out = []
    lines_per_pen = 4
    y_top = 236
    for j in range(lines_per_pen):
        idx = k * lines_per_pen + j
        y0 = y_top + idx * 0.95
        pts = []
        x0, x1 = 20, 190
        steps = 600
        for i in range(steps + 1):
            x = x0 + (x1 - x0) * i / steps
            u = (x - x0) / (x1 - x0)
            y = y0 + 6 * math.sin(2 * math.pi * (u * 2.5 + idx * 0.012)) * math.sin(math.pi * u)
            pts.append((x, y))
        if j % 2:  # boustrophedon: less pen travel
            pts.reverse()
        out.append(path_d(pts))
    return out


layers = []
for k, (name, col) in enumerate(PENS):
    paths = band(k) + waves(k)
    body = "\n    ".join(f'<path d="{d}"/>' for d in paths)
    layers.append(
        f'  <g inkscape:groupmode="layer" inkscape:label="{name}" id="pen{k+1}" '
        f'stroke="{col}" fill="none" stroke-width="0.5" stroke-linecap="round" stroke-linejoin="round">\n    {body}\n  </g>'
    )

svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"
     width="210mm" height="297mm" viewBox="0 0 210 297">
{chr(10).join(layers)}
</svg>
'''
open(Path(__file__).with_name("octave-source.svg"), "w", encoding="utf-8").write(svg)
print(len(svg) // 1024, "KB")
