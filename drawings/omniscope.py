"""Omniscope: a construction plate of the omniscope pinhole camera (after R. Schmidt, Lehre der Perspektive,
Abb. 108). Plan, section and developed film; the thin pen draws the exact construction, the bold pen the boxes
and the image the camera records. The maths is in omniscope_geom.py.

Plate frame (mm, y up): the strip's top line is y = 0 (the pinhole level), the film runs from x = 0 to the film
length, depth downward. A copy of the plan's film circle stands on that line at x = 0 and rolls to the right
(cycloids carry each landing point to the strip). The plan sits above, shifted by (plan_dx, plan_dy): parallel
transfer lines link its film circle to the copy. The section sits left of the strip, mirrored (corners to the
left of its pinhole, film wall to the right), so its depths run straight across into the strip.

Usage: python omniscope.py omniscope/scene.json out-prefix
"""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import vpype as vp
from omniscope_geom import (Camera, Box, corners, edges, project, recorded, visible, film_image, plan_landing,
                            to_rolling_frame, cycloid, section_point, section_landing, strip_xy)
from strokes import trim

CX, CY, WMM, HMM = 108, 142, 200, 245            # drawing box on the page (as Disassociate, 25 x 35 cm sheet)
THIN, BOLD = '#555', '#111'


def circle(c, r, n=24):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]


def dot(c, r=.5):
    """A filled dot: a small spiral."""
    return [(c[0] + r * t / 12 * math.cos(t), c[1] + r * t / 12 * math.sin(t)) for t in [i * .5 for i in range(25)]]


def label(text, at, size=2.6):
    k = 25.4 / 96; out = []
    for l in vp.text_line(text, 'futural', size=size / k, align='center'):
        out.append([(at[0] + p.real * k, at[1] - p.imag * k + size / 2) for p in l])   # y up: flip the glyphs
    return out


def layout(scene):
    k = scene['k']; L0 = scene['layout']
    cam = Camera(r=28 * k, d0=9.5 * k, d1=67 * k, cut=scene['camera']['cut'])
    boxes = [Box(**b) for b in scene['boxes']]
    r, Lf = cam.r, cam.length
    thin, bold = [], []
    plan_off = (L0['plan_dx'], cam.r + L0['plan_dy'])         # plan centre, in the plate frame
    roll_c = (0.0, cam.r)                                      # centre of the copy standing on the line
    def plan(xy):                                              # scene plan -> plate frame
        x, y = to_rolling_frame(cam, xy); return (x + plan_off[0], y - cam.r + plan_off[1])
    O_s = (-L0['section_gap'] - r, 0.0)                         # section pinhole: its wall is section_gap left of the strip
    def sec(rho, H): return (O_s[0] - rho, H)                  # mirrored section

    # --- bold: plan footprints, strip outline, the developed image ---
    for b in boxes:
        c = corners(b)[4:]; bold.append([plan(p[:2]) for p in c + c[:1]])
    bold.append([(0, -cam.d0), (Lf, -cam.d0), (Lf, -cam.d1), (0, -cam.d1), (0, -cam.d0)])
    for run in film_image(cam, boxes):
        bold.append([strip_xy(cam, s, d) for s, d in run])

    # --- thin: the two film circles (310 deg arcs), the gap ends, the pinholes, the section's camera ---
    for centre, place in ((plan_off, plan), (roll_c, None)):
        arc = []
        for i in range(311):
            s = Lf * i / 310; a = -math.pi / 2 + s / r
            arc.append((centre[0] + r * math.cos(a), centre[1] + r * math.sin(a)))
        thin.append(arc)
        for a in (-math.pi / 2, -math.pi / 2 + math.radians(cam.arc)):          # film ends: short ticks
            thin.append([(centre[0] + (r - 1.5) * math.cos(a), centre[1] + (r - 1.5) * math.sin(a)),
                         (centre[0] + (r + 1.5) * math.cos(a), centre[1] + (r + 1.5) * math.sin(a))])
    thin.append(circle(plan_off, .8)); thin += label('O', (plan_off[0] + 2.5, plan_off[1] + 2.5))
    thin.append(circle(O_s, .8)); thin += label('O', (O_s[0] - 1, O_s[1] + 3))
    wall_x = O_s[0] + r
    thin.append([(wall_x, 0), (wall_x, -cam.d1)])                                   # film wall in the section
    thin.append([(O_s[0], 0), (Lf, 0)])                                             # pinhole level = strip top line
    for d in (cam.d0, cam.d1): thin.append([(wall_x, -d), (0, -d)])                 # band limits into the strip

    # --- the constructed corners: visible top corners that the film records ---
    n = 0; images = []
    for b in boxes:
        for P in corners(b)[4:]:
            s, d = project(cam, P)
            if not (recorded(cam, s, d) and visible(P, boxes)): continue
            n += 1; num = str(n)
            # plan: corner, ray through O to the far side of the film circle
            pc = plan(P[:2]); pl = plan(plan_landing(cam, P))
            thin += [[pc, pl], circle(pc, .8), dot(pl)] + label(num, (pc[0] + 2.2, pc[1] + 1.5))
            # transfer to the copy, then roll it onto the strip
            cyc = cycloid(cam, s)
            thin += [[pl, cyc[0]], dot(cyc[0]), cyc]
            # section: corner turned into the plane, ray through O to the wall, depth across to the strip
            rho, H = section_point(P); sc = sec(rho, H); wl = (wall_x, section_landing(cam, P)[1])
            thin += [[sc, O_s, wl], circle(sc, .8), dot(wl)] + label(num, (sc[0] - 2.2, sc[1] + 1.5))
            img = strip_xy(cam, s, d); images.append((cyc[-1][0], wl[1]))   # where the construction meets
            thin += [[wl, img], [cyc[-1], img], dot(cyc[-1]), circle(img, .8)] + label(num, (img[0] + 2.2, img[1] - 2.5))

    thin = trim(thin, bold, tol=.3, min_overlap=1.0)

    # --- place on the page: centre the plate in the drawing box, y down ---
    pts = [p for l in thin + bold for p in l]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    ox, oy = CX - (x0 + x1) / 2, CY + (y0 + y1) / 2
    page = lambda ls: [[(ox + x, oy - y) for x, y in l] for l in ls if len(l) > 1]
    return dict(thin=page(thin), bold=page(bold), corners=n, size=(x1 - x0, y1 - y0),
                images=[(ox + x, oy - y) for x, y in images])


def svg(path, col, lines, width):
    Path(path).write_text('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
                          f'<g fill="none" stroke="{col}" stroke-width="{width}">' + ''.join(
                              '<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in l) + '"/>' for l in lines)
                          + '</g></svg>')


if __name__ == '__main__':
    src, pre = sys.argv[1:3]
    L = layout(json.load(open(src)))
    svg(f'{pre}-1-thin.svg', THIN, L['thin'], .3); svg(f'{pre}-2-bold.svg', BOLD, L['bold'], .8)
    for name in ('thin', 'bold'):
        print(name, len(L[name]), 'lines', round(sum(math.dist(a, b) for l in L[name] for a, b in zip(l, l[1:])) / 1000, 2), 'm')
    print('corners', L['corners'], '| plate size %.0f x %.0f mm' % L['size'])
