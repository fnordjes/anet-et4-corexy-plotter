"""Pen alignment marks for plots with several pens: the first pen draws a small box for every other pen (two rows:
first try, second try), then each pen draws a cross into its own box before its layer is sent. A cross off centre
means the pen sits differently in the holder: reseat it and use the "-again" file, or shift that layer.

Usage: python penmarks.py prefix x y first-pen pen pen ...      x y: top left of the first box (machine mm)
Writes <prefix>-test-1-<first-pen>.gcode, <prefix>-test-<n>-<pen>.gcode and <prefix>-test-<n>-<pen>-again.gcode"""
import sys
prefix, X, Y, first, *pens = sys.argv[1:]; X, Y = float(X), float(Y)
BOX, PITCH, ARM = 4.0, 6.0, 1.2
TRAVEL = (0.0, 214.0, -28.0, 300.0)                      # as in rescale.py
UP, DOWN = ['M400', 'M280 P0 S65', 'G4 P150'], ['M400', 'M280 P0 S95', 'G4 P80']


def write(name, strokes):
    out = ['G21', 'G90', *UP, 'G28 X Y']
    for st in strokes:
        assert all(TRAVEL[0] <= x <= TRAVEL[1] and TRAVEL[2] <= y <= TRAVEL[3] for x, y in st), 'outside the travel'
        out += ['G0 X%.3f Y%.3f F2400' % st[0], *DOWN, *('G1 X%.3f Y%.3f F2400' % p for p in st[1:]), *UP]
    open(name, 'w').write('\n'.join(out + ['G0 X0.000 Y297.000', 'M400']) + '\n'); print(name)


def cell(i, row):
    return X + i * PITCH, Y - row * PITCH


def cross(i, row):
    x, y = cell(i, row); x += BOX / 2; y -= BOX / 2
    return [[(x - ARM, y), (x + ARM, y)], [(x, y + ARM), (x, y - ARM)]]


def square(i, row):
    x, y = cell(i, row)
    return [(x, y), (x + BOX, y), (x + BOX, y - BOX), (x, y - BOX), (x, y)]


write(f'{prefix}-test-1-{first}.gcode', [square(i, row) for row in (0, 1) for i in range(len(pens))])
for i, pen in enumerate(pens):
    write(f'{prefix}-test-{i + 2}-{pen}.gcode', cross(i, 0))
    write(f'{prefix}-test-{i + 2}-{pen}-again.gcode', cross(i, 1))
