"""Homage to the Zuse Z64 Graphomat's demonstration drawing: a string figure in a square, with a circle."""
import math, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "pipeline"))
import plot, vpype as vp
S, N, X0, Y0 = 180.0, 36, 15.0, 72.0        # side, lines per side (even), front-left corner of the square
C = [(X0, Y0), (X0 + S, Y0), (X0 + S, Y0 + S), (X0, Y0 + S)]
def at(k, t):
    (ax, ay), (bx, by) = C[k % 4], C[(k + 1) % 4]; return (ax + (bx - ax) * t, ay + (by - ay) * t)
line = []                                   # side k at t -> side k+1 at t; the steps between run along the sides
for k in range(4):
    for i in range(N):
        a, b = at(k, i / N), at(k + 1, i / N); line += [a, b] if i % 2 == 0 else [b, a]
line.append(C[0])
r = S * math.sqrt(2) / 4                    # touches all four curves
circle = [(X0 + S/2 + r * math.sin(a), Y0 + S/2 + r * math.cos(a)) for a in (2 * math.pi * i / 360 for i in range(362))]
strokes = [line, circle]
def text(s, x, y, h, font="futural", al="left"):
    k = 25.4 / 96; ls = [[(x + p.real * k, y - p.imag * k) for p in l] for l in vp.text_line(s, font, size=h / k, align=al)]
    strokes.extend(ls)
text("AUTOMATISCHES ZEICHENGERAET   M I N I - P L O T T E R", X0, Y0 - 9, 4.2)
text("07.12.2026   NACH EINER ZEICHNUNG DES ZUSE Z 64 GRAPHOMAT", X0, Y0 - 16, 2.8)
text("claude", X0 + S, Y0 - 30, 7, "scripts", "right")
g = ["G21", "G90", "M400", "M280 P0 S65", "G4 P150", "G28 X Y"]; L = 0
for n, s in enumerate(strokes):
    f = 2400 if n < 2 else 1200; L += sum(map(math.dist, s, s[1:])) / f
    g += [f"G0 X{s[0][0]:.3f} Y{s[0][1]:.3f} F6000", "M400", "M280 P0 S95", "G4 P250"] + [f"G1 X{x:.3f} Y{y:.3f} F{f}" for x, y in s[1:]] + ["M400", "M280 P0 S65", "G4 P150"]
t = plot.prime_pen("\n".join(g + ["G0 X0 Y297.0"]) + "\n", 65, 95); (H / "graphomat.gcode").write_text(t)
xs = [x for s in strokes for x, _ in s]; print("problems", plot.check_gcode(t, pen_down=95), "strokes", len(strokes), f"X {min(xs):.0f}..{max(xs):.0f} ~{L + len(strokes) * 1.0 / 60 + .4:.0f} min")
