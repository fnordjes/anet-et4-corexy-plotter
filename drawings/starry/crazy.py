"""The house in a starry night: swirling sky, moon and stars, rolling grass, wobbly roof.

Usage: python crazy.py house.json scratch.svg
"""
import os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "colour.py"), encoding="utf-8").read())

rng = np.random.default_rng(1889)
free = erode(ids < 0, 16)                                      # background, 1.6 mm clear of the house
wmm, hmm = W/S, H/S                                            # everything below in mm inside the margin
def is_free(x, y): return 0.6 < x < wmm-.6 and 0.6 < y < hmm-.6 and free[int(y*S), int(x*S)]
def horizon(x): return 118 - 14*x/wmm + 4*math.sin(x/21) + 2*math.sin(x/9+1)
# x, y, outer ring radius, spin
MOON = (252, 24, 15, 1)
STARS = [MOON, (22, 24, 9, -1), (52, 52, 6.5, 1), (106, 12, 7.5, -1), (18, 80, 6.5, 1), (205, 9.5, 5, 1), (264, 66, 7.5, -1)]
WHIRL = [(36, 100, 15, 1), (80, 30, 13, -1)]                   # swirls without a star

def vortex(x, y, c):
    dx, dy = x-c[0], y-c[1]; r = math.hypot(dx, dy) + 1e-6; g = math.exp(-(r/(c[2]*1.9))**2)*3.2*c[3]
    return -dy/r*g, dx/r*g
def sky(x, y):
    a = .38*math.sin(x/30 + y/24) + .2*math.sin(y/11); vx, vy = math.cos(a), math.sin(a)
    for c in STARS + WHIRL:
        p = vortex(x, y, c); vx += p[0]; vy += p[1]
        if c in WHIRL:                                         # spiral inwards a little
            dx, dy = c[0]-x, c[1]-y; r = math.hypot(dx, dy)+1e-6; g = math.exp(-(r/(c[2]*1.3))**2)*.45; vx += dx/r*g; vy += dy/r*g
    return vx, vy
HUMPS = [(30, 160, 14, 1), (75, 174, 12, -1), (205, 168, 15, -1), (250, 135, 14, 1), (160, 183, 9, 1)]
def grass(x, y):
    a = .55*math.sin(x/13 + y/19); vx, vy = math.cos(a), math.sin(a)
    for c in HUMPS: p = vortex(x, y, c); vx += p[0]*.75; vy += p[1]*.75
    return vx, vy

CELL = .25; GW, GH = int(wmm/CELL)+2, int(hmm/CELL)+2
def stamp(grid, pts, rad):
    k = int(rad/CELL)+1; oy, ox = np.mgrid[-k:k+1, -k:k+1]; disc = np.hypot(ox, oy)*CELL <= rad; oy, ox = oy[disc], ox[disc]
    for x, y in pts: grid[np.clip((int(y/CELL)+oy), 0, GH-1), np.clip((int(x/CELL)+ox), 0, GW-1)] = True
def streamlines(field, region, sep, blocked=()):
    seedg, stepg = np.zeros((GH, GW), bool), np.zeros((GH, GW), bool); out = []
    for pts, r in blocked: stamp(seedg, pts, r); stamp(stepg, pts, r)
    dt = sep*.62; st = .4
    seeds = [(x, y) for x in np.arange(1, wmm, 1.6) for y in np.arange(1, hmm, 1.6)]; rng.shuffle(seeds)
    for x0, y0 in seeds:
        if seedg[int(y0/CELL), int(x0/CELL)] or not region(x0, y0): continue
        both = []
        for sg in (1, -1):
            x, y, pts = x0, y0, []
            for n in range(600):
                vx, vy = field(x, y); v = math.hypot(vx, vy)
                if v < .05: break
                mx, my = x+sg*vx/v*st/2, y+sg*vy/v*st/2; vx, vy = field(mx, my); v = math.hypot(vx, vy)+1e-9
                x, y = x+sg*vx/v*st, y+sg*vy/v*st
                if not region(x, y) or stepg[int(y/CELL), int(x/CELL)]: break
                own = (both[0] if both else []) + pts
                if len(own) > 26 and n > 13:
                    q = np.array(pts[:-13] + (both[0][13:] if both else []))
                    if len(q) and (np.hypot(q[:, 0]-x, q[:, 1]-y) < dt).any(): break
                pts.append((x, y))
            both.append(pts)
        l = both[1][::-1] + [(x0, y0)] + both[0]
        if len(l)*st < 9: continue
        out.append(np.array(l)); stamp(seedg, l, sep); stamp(stepg, l, dt)
    return out

def ring(c, r):
    t = np.linspace(0, 2*np.pi, max(24, int(r*14))); p = np.stack([c[0]+r*np.cos(t), c[1]+r*np.sin(t)], -1)
    ok = np.array([is_free(*q) for q in p]); return [p[a:b+1] for a, b in runs(ok, 1) if b-a > 4]
rings, block = [], []
for c in STARS:
    rad_ = c[2]
    while rad_ > 1:
        rings += ring(c, rad_); rad_ -= 2.5
    t = np.linspace(0, 2*np.pi, 200)
    for rr in np.arange(0, c[2]+.1, .5): block += list(zip(np.clip(c[0]+rr*np.cos(t), 0, wmm), np.clip(c[1]+rr*np.sin(t), 0, hmm)))
lilac = streamlines(sky, lambda x, y: is_free(x, y) and y < horizon(x), 3.3, [(block, 2.2)])
green2 = streamlines(grass, lambda x, y: is_free(x, y) and y > horizon(x) + 3, 3.6)

def wavy(x, z0, y0, z1, y1, amp, waves, phase):                # roof line that snakes across the tiles
    t = np.linspace(0, 1, 160); p3 = np.stack([x + amp*np.sin(t*waves*2*np.pi + phase), y0 + (y1-y0)*t, z0 + (z1-z0)*t], -1); c = cam(p3); p = proj(c)
    m = inside(p) & (abs(c[:, 2] - depth[px(p)]) < .05 + c[:, 2]*.0012) & roofpx[px(p)]
    return [p[a:b+1] for a, b in runs(m, 2) if b-a > 8]
red = fold([wavy(x, 3.92, 8.751, 7.99, 3.321, .24, 3.5, x*.55) for x in np.arange(.15, 11.0, .47)], 110)
red += fold([wavy(x, 3.92, 8.801, 7.45, 5.751, .12, 3, x*.6) for x in np.arange(8.3, 10.9, .40)], 90)

topx = lambda ls: [l*S for l in ls]
yellow2 = yellow + topx(rings)
for name, col, ls in (("starry-2-yellow", "#ffd400", yellow2), ("starry-3-red", "#d8402a", red), ("starry-4-lilac", "#9a6fd8", topx(lilac)), ("starry-5-green", "#2f9a45", topx(green2))):
    ls = [l for l in ls if len(l) > 1]
    o = "".join('<polyline points="' + " ".join(f"{y/S+MG:.2f},{297-(x/S+MG):.2f}" for x, y in l) + '"/>' for l in ls)
    open(f"{H0}/{name}.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297"><g fill="none" stroke="{col}" stroke-width="1.2" stroke-linejoin="round" stroke-linecap="round">{o}</g></svg>')
    print(name, len(ls), "strokes", round(sum(np.hypot(*np.diff(l, axis=0).T).sum() for l in ls)/S/1000, 1), "m")
