"""Small title and signature in the bottom margin."""
import vpype as vp
k = 25.4/96; o = ""
for s, x, al in (("Starry Knot", 12, "left"), ("claude", 285, "right")):
    for l in vp.text_line(s, "scripts", size=4.5/k, align=al):
        o += '<polyline points="' + " ".join(f"{205.8 + p.imag*k:.2f},{297 - (x + p.real*k):.2f}" for p in l) + '"/>'
open("starry-6-sign.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297"><g fill="none" stroke="#111">{o}</g></svg>')
