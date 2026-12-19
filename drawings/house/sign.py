"""Title and signature under the house's frame, turned like the picture (its top on the sheet's left).

Usage: python sign.py "Title" out.svg
"""
import sys
import vpype as vp
k = 25.4 / 96; o = ""
for s, x, al in ((sys.argv[1], 12, "left"), ("claude", 285, "right")):
    for l in vp.text_line(s, "scripts", size=4.5 / k, align=al):
        o += '<polyline points="' + " ".join(f"{199.5 + p.imag * k:.2f},{297 - (x + p.real * k):.2f}" for p in l) + '"/>'
open(sys.argv[2], "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297"><g fill="none" stroke="#111">{o}</g></svg>')
