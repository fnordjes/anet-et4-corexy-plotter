"""Title and signature 1 cm below the picture, in the dark red."""
import vpype as vp
k = 25.4/96; o = ""
for s, x, al in (("Breakout", 8, "left"), ("claude", 208, "right")):
    for l in vp.text_line(s, "scripts", size=6/k, align=al):
        o += '<polyline points="' + " ".join(f"{x + p.real*k:.2f},{252 + p.imag*k:.2f}" for p in l) + '"/>'
open("breakout/breakout-2-sign.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297"><g fill="none" stroke="#8a1c1c">{o}</g></svg>')
