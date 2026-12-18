"""Herzkurve: a companion to Graphomat, in the manner of the Zuse Z64 Graphomat's demonstration drawings.
One closed line of 144 chords on a circle, each from point i to point 2i; the steps between chords run along the
circle, so the circle draws itself and the chords' envelope is a cardioid. In a square, with the label below.
One pen (black ballpoint), machine coordinates on A4 (front-left corner of the sheet at 0,0); A3 via rescale.py.
"""
import math, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1] / "pipeline"))
import plot, vpype as vp
S, X0, Y0 = 180.0, 15.0, 72.0               # square side and its front-left corner (as in Graphomat)
N, M = 144, 2                               # points on the circle; chord i -> M*i
R = S / 2 - 6; CX, CY = X0 + S / 2, Y0 + S / 2
P = lambda k: (CX + R * math.sin(2 * math.pi * k / N), CY - R * math.cos(2 * math.pi * k / N))   # from the bottom, so the heart stands upright

def arc(a, b):                              # along the circle from point a forward to point b (b >= a), small steps
    n = max(1, round((b - a) * 4)); return [P(a + (b - a) * j / n) for j in range(1, n + 1)]
line = [P(0)]                               # chords alternate direction, so every step between them runs forward:
for i in range(N):                          # even i: i -> 2i, then 2 steps on to 2i+2; odd i: 2i -> i, then 1 step on to i+1
    if i % 2 == 0:
        line.append(P(M * i)); line += arc(M * i, M * (i + 1))
    else:
        line.append(P(i)); line += arc(i, i + 1)
square = [(X0, Y0), (X0 + S, Y0), (X0 + S, Y0 + S), (X0, Y0 + S), (X0, Y0)]
strokes = [line, square]
def text(s, x, y, h, font="futural", al="left"):
    k = 25.4 / 96; strokes.extend([[(x + p.real * k, y - p.imag * k) for p in l] for l in vp.text_line(s, font, size=h / k, align=al)])
text("AUTOMATISCHES ZEICHENGERAET   M I N I - P L O T T E R", X0, Y0 - 9, 4.2)
text(f"18.12.2026   HERZKURVE AUS {N} SEHNEN  K -> {M} K   NACH ART DES ZUSE Z 64 GRAPHOMAT", X0, Y0 - 16, 2.8)
text("claude", X0 + S, Y0 - 30, 7, "scripts", "right")

g = ["G21", "G90", "M400", "M280 P0 S65", f"G4 P{plot.DWELL_MS}", "G28 X Y"]; L = 0
for n, s in enumerate(strokes):
    f = 2400 if n < 2 else 1200; L += sum(map(math.dist, s, s[1:])) / f
    g += [f"G0 X{s[0][0]:.3f} Y{s[0][1]:.3f} F6000", "M400", "M280 P0 S95", f"G4 P{plot.DWELL_DOWN_MS}"] + \
         [f"G1 X{x:.3f} Y{y:.3f} F{f}" for x, y in s[1:]] + ["M400", "M280 P0 S65", f"G4 P{plot.DWELL_MS}"]
t = "\n".join(g + ["G0 X0 Y297.0"]) + "\n"; (H / "herzkurve.gcode").write_text(t)
xs = [x for s in strokes for x, _ in s]; ys = [y for s in strokes for _, y in s]
print("problems", plot.check_gcode(t, pen_down=95), "strokes", len(strokes), "line points", len(line),
      f"X {min(xs):.0f}..{max(xs):.0f} Y {min(ys):.0f}..{max(ys):.0f} ~{L + len(strokes) * .5 / 60 + .4:.0f} min")
