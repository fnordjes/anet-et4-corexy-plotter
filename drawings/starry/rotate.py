"""A4 landscape drawing -> portrait sheet, top of the picture on the left."""
import re, sys
s = open(sys.argv[1]).read(); o = []
for p in re.findall(r'<polyline points="([^"]+)"', s):
    o.append('<polyline points="' + " ".join(f"{float(y):.2f},{297 - float(x):.2f}" for x, y in (q.split(",") for q in p.split())) + '"/>')
open("starry-1-black.svg", "w").write('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297"><g fill="none" stroke="#111" stroke-width=".3">' + "".join(o) + "</g></svg>"); print(len(o), "lines")
