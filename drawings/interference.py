"""Interference: two families of concentric rings overlap; the cells where both ring numbers are even are hatched
blue, where both are odd orange, the rest stays paper, so a curved checkerboard bends between the two centres.
Each cell is hatched in arcs around its own family's centre (blue around one, orange around the other), one folded line
per cell where possible, with a small gap of paper between cells. For two felt tips (pen 68) on white A4.

Usage: python interference.py out-prefix [scale]      writes <out-prefix>-1-orange.svg and -2-blue.svg
  scale: the drawing will be scaled by this later (rescale.py, for A3); spacings are given as plotted and divided by it
"""
import sys
from shapely.geometry import Point, box
from hatchkit import fold, lines, polys, write_svg

pre = sys.argv[1]; SCALE = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
FRAME = box(22, 28, 188, 254)                               # the picture, mm on the sheet
CA, CB = (48, 92), (168, 214)                             # centres of the two ring families
W = 15.0                                                    # ring width, mm
SP = 2.3 / SCALE                                                    # hatch spacing (pen 68 draws about 1.3 mm)
INSET = 1.1 / SCALE                                                 # half the line plus a gap of paper between cells

ring = lambda c, i: Point(c).buffer((i + 1) * W, 256).difference(Point(c).buffer(i * W, 256))
N = 40
A = [ring(CA, i).intersection(FRAME) for i in range(N)]
B = [ring(CB, j).intersection(FRAME) for j in range(N)]
out = {'blue': [], 'orange': []}
for i, a in enumerate(A):
    if a.is_empty: continue
    for j, b in enumerate(B):
        if (i + j) % 2 or b.is_empty or not a.intersects(b): continue
        col = 'blue' if i % 2 == 0 else 'orange'
        c, r0 = (CA, i * W) if col == 'blue' else (CB, j * W)
        for pg in polys(a.intersection(b).buffer(-INSET), 2):
            ring_lines = [lines(Point(c).buffer(r, 512).exterior.intersection(pg), 1.5)
                          for r in [r0 + INSET + SP / 2 + k * SP for k in range(int((W - 2 * INSET) / SP) + 1)]]
            out[col] += fold(ring_lines, pg, SP * 2.0)
write_svg(pre + '-1-orange.svg', out['orange'], '#f47a20', 1.3)
write_svg(pre + '-2-blue.svg', out['blue'], '#1f4fa8', 1.3)
