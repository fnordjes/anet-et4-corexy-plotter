"""House model (export.mjs) -> line drawing as SVG: hidden lines removed, cladding, roof lines, sun shadows.

Usage: python draw.py house.json out.svg
"""
import json, math, sys
import numpy as np

EYE, TARGET, FOV = np.array([-12, 10, 19.]), np.array([6.9, 2.95, 3.6]), 33.0   # the page's default viewpoint, closer
SUN = np.array([-18, 26, 20.]); SUN /= np.linalg.norm(SUN)
PW, PH, MG, S = 297.0, 210.0, 10.0, 10                 # A4 landscape, margin, pixels per mm
W, H = int((PW - 2*MG)*S), int((PH - 2*MG)*S)
unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
D = json.load(open(sys.argv[1]))

f = unit(TARGET - EYE); r = unit(np.cross(f, [0, 1., 0])); u = np.cross(r, f); F = H/2/math.tan(math.radians(FOV/2))
def cam(p): q = np.asarray(p, float) - EYE; return np.stack([q @ r, q @ u, q @ f], -1)
def proj(c): return np.stack([W/2 + F*c[..., 0]/c[..., 2], H/2 - F*c[..., 1]/c[..., 2]], -1)

tris, mats, owner = [], [], []
for k, m in enumerate(D["meshes"]):
    t = np.array(m["tri"]).reshape(-1, 3, 3); tris.append(t); mats += [m["mat"]]*len(t); owner += [k]*len(t)
tris = np.vstack(tris); owner = np.array(owner); names = sorted(set(mats)); mat = np.array([names.index(x) for x in mats])
nrm = np.cross(tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0]); ok = np.linalg.norm(nrm, axis=1) > 1e-9
tris, owner, mat, nrm = tris[ok], owner[ok], mat[ok], unit(nrm[ok]); off = (nrm*tris[:, 0]).sum(1)

def raster(P2, val, w, h, buf, ids, tid):              # val is linear on screen; larger = nearer
    x0, y0 = np.floor(P2.min(0)).astype(int); x1, y1 = np.ceil(P2.max(0)).astype(int)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w-1), min(y1, h-1)
    if x1 < x0 or y1 < y0: return
    (ax, ay), (bx, by), (cx, cy) = P2; d = (bx-ax)*(cy-ay) - (cx-ax)*(by-ay)
    if abs(d) < 1e-9: return
    X, Y = np.meshgrid(np.arange(x0, x1+1)+.5, np.arange(y0, y1+1)+.5)
    b = ((X-ax)*(cy-ay) - (cx-ax)*(Y-ay))/d; c = ((bx-ax)*(Y-ay) - (X-ax)*(by-ay))/d; a = 1-b-c
    v = a*val[0] + b*val[1] + c*val[2]; B = buf[y0:y1+1, x0:x1+1]; m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6) & (v > B)
    B[m] = v[m]
    if ids is not None: ids[y0:y1+1, x0:x1+1][m] = tid

# what each pixel shows; tid -1 = sky, -2 = lawn
yy, xx = np.mgrid[0:H, 0:W]; rays = f + ((xx+.5-W/2)/F)[..., None]*r - ((yy+.5-H/2)/F)[..., None]*u
iw = np.where(rays[..., 1] < -1e-6, -rays[..., 1]/EYE[1], 0.); ids = np.where(iw > 1/120, -2, -1); iw[ids == -1] = 0
for i, t in enumerate(tris):
    c = cam(t); poly = [c[k] for k in range(3)]; n = []     # near-plane clipping
    for p, q in zip(poly, poly[1:] + poly[:1]):
        if p[2] > .2: n.append(p)
        if (p[2] > .2) != (q[2] > .2): n.append(p + (q-p)*(.2-p[2])/(q[2]-p[2]))
    for k in range(1, len(n)-1):
        g = np.array([n[0], n[k], n[k+1]]); raster(proj(g), 1/g[:, 2], W, H, iw, ids, i)
with np.errstate(divide="ignore"): depth = np.where(iw > 0, 1/iw, 1e9)
far = depth.copy()                                     # farthest depth in the 3 x 3 neighbourhood
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1): far = np.maximum(far, np.roll(depth, (dy, dx), (0, 1)))

def runs(mask, gap):
    i = np.where(mask)[0]
    return [(a[0], a[-1]) for a in np.split(i, np.where(np.diff(i) > gap)[0]+1)] if len(i) else []
def sample(a, b):                                      # pixel and depth about every pixel along a 3D line
    a, b = np.asarray(a, float), np.asarray(b, float); ca, cb = cam(a), cam(b)
    if ca[2] < .3 and cb[2] < .3: return None
    if ca[2] < .3: ca = cb + (ca-cb)*(cb[2]-.3)/(cb[2]-ca[2])
    if cb[2] < .3: cb = ca + (cb-ca)*(ca[2]-.3)/(ca[2]-cb[2])
    pa, pb = proj(ca), proj(cb); n = int(min(6000, np.hypot(*(pb-pa)))) + 2; t = np.linspace(0, 1, n)[:, None]
    return pa + (pb-pa)*t, 1/(1/ca[2] + (1/cb[2]-1/ca[2])*t[:, 0])
def inside(p): return (p[:, 0] >= 1) & (p[:, 0] < W-1) & (p[:, 1] >= 1) & (p[:, 1] < H-1)
def px(p): q = p.astype(int); return np.clip(q[:, 1], 0, H-1), np.clip(q[:, 0], 0, W-1)

# candidate outlines: mesh edges, plus lines where solids pass through each other or the lawn
seen = set(owner[np.unique(ids[ids >= 0])]); cand = []
for k in seen:
    e = np.array(D["meshes"][k]["edge"]).reshape(-1, 2, 3); cand += list(e)
T = [i for i in range(len(tris)) if owner[i] in seen and not (D["meshes"][owner[i]]["mat"] == "leaves")]
lo, hi = tris.min(1), tris.max(1)
def cutplane(t, n, d):
    s = t @ n - d; pts = [t[a] + (t[b]-t[a])*s[a]/(s[a]-s[b]) for a, b in ((0, 1), (1, 2), (2, 0)) if (s[a] > 0) != (s[b] > 0)]
    return pts if len(pts) == 2 else None
for ii, i in enumerate(T):
    if lo[i, 1] < 0 < hi[i, 1]:
        s = cutplane(tris[i], np.array([0, 1., 0]), .001)
        if s: cand.append(np.array(s))
    J = np.array(T[ii+1:], int)
    if not len(J): continue
    J = J[(owner[J] != owner[i]) & (lo[J] <= hi[i]+1e-4).all(1) & (hi[J] >= lo[i]-1e-4).all(1)]
    for j in J:
        l = np.cross(nrm[i], nrm[j])
        if l @ l < 1e-4: continue
        a, b = cutplane(tris[i], nrm[j], off[j]), cutplane(tris[j], nrm[i], off[i])
        if not a or not b: continue
        l = unit(l); o = a[0]; A = sorted((p-o) @ l for p in a); B = sorted((p-o) @ l for p in b); s, e = max(A[0], B[0]), min(A[1], B[1])
        if e - s > .02: cand.append(np.array([o + l*s, o + l*e]))
print("candidate edges", len(cand))

lines = {"outline": [], "texture": [], "shadow": []}; drawn = [np.zeros((H, W), bool) for _ in range(12)]
def same(p, q):                                        # both pixels on one continuous surface
    a, b = ids[px(p)], ids[px(q)]; s = (a == b); m = (a >= 0) & (b >= 0) & ~s
    ia, ib = a[m], b[m]; d = (nrm[ia]*nrm[ib]).sum(1); s[m] = (mat[ia] == mat[ib]) & (abs(d) > .995) & (abs(off[ia] - np.sign(d)*off[ib]) < .04)
    return s
cand.sort(key=lambda e: -np.hypot(*(proj(cam(e[1]))-proj(cam(e[0])))) if cam(e[0])[2] > .3 and cam(e[1])[2] > .3 else -1e4)
for e in cand:
    z = sample(*e)
    if z is None: continue
    p, w = z; m = inside(p)
    if not m.any(): continue
    d = p[-1]-p[0]; L = np.hypot(*d)
    if L < 3: continue
    nv = np.array([-d[1], d[0]])/L*2.6
    vis = m & (w <= far[px(p)]*1.0008 + .012) & ~same(p+nv, p-nv)
    b = int(round(math.atan2(d[1], d[0])/math.pi*12)) % 12
    dup = np.zeros(len(p), bool); y, x = px(p)
    for k in (-1, 0, 1): dup |= drawn[(b+k) % 12][y, x]
    for i, j in runs(vis & ~dup, 16):
        if j - i < 10: continue
        lines["outline"].append(p[[i, j]])
        q = p[i:j+1].astype(int)
        for dy in range(-4, 5):
            for dx in range(-4, 5): drawn[b][np.clip(q[:, 1]+dy, 0, H-1), np.clip(q[:, 0]+dx, 0, W-1)] = True
for s in D["spheres"]:                                 # tree outlines, scalloped like foliage
    c = np.array(s["c"]); v = EYE-c; dist = np.linalg.norm(v); n = v/dist; a1 = unit(np.cross(n, [0, 1., 0])); a2 = np.cross(a1, n)
    t = np.linspace(0, 2*np.pi, 721); R = s["r"]; rad = R*(1 + .045*abs(np.sin(t*8.5)))
    q = c + n*R*R/dist + rad[:, None]*(np.cos(t)[:, None]*a1 + np.sin(t)[:, None]*a2); cc = cam(q); p = proj(cc); m = inside(p)
    for i, j in runs(m & (cc[:, 2] <= far[px(p)]*1.001 + .25), 3):
        if j-i > 5: lines["outline"].append(p[i:j+1])

def texture(a, b):                                     # only where the 3D line really is the visible surface
    z = sample(a, b)
    if z is None: return
    p, w = z; m = inside(p) & (abs(w - depth[px(p)]) < .02 + w*.0008)
    for i, j in runs(m, 3):
        if j-i > 28: lines["texture"].append(p[[i, j]])
for y in np.arange(-.065+.25, 7.9, .25): texture((-.001, 0, y), (-.001, 8.3-1.334*abs(y-3.92), y))          # larch boards: gable
for x in np.arange(.25, 4.0, .25): texture((x, 0, 7.906), (x, 3.45, 7.906))               # garden side
for x in np.arange(8.3, 10.9, .25): texture((x, 3.9, 7.341), (x, 5.85, 7.341))            # dormer
for y in np.arange(4.1, 7.34, .25):
    for x in (8.099, 10.901): texture((x, 4.2, y), (x, 8.6, y))
for x in np.arange(-.3, 18.33, .33): texture((x, 8.751, 3.92), (x, 3.321, 7.99)); texture((x, 3.321, 7.99), (x, 3.081, 8.39))   # roof tiles
for z in np.arange(8.1, 10.6, .25): texture((4.37, .121, z), (10.9, .121, z))             # terrace
for x in np.arange(8.05, 10.98, .33): texture((x, 8.801, 3.92), (x, 5.751, 7.45))

# shadows: the same scene seen from the sun
sr = unit(np.cross(SUN, [0, 1., 0])); su = np.cross(sr, SUN); SS = 40; SN = 2600
sp = lambda q: np.stack([(q @ sr)*SS + SN/2, (q @ su)*SS + SN/2], -1)
smap = np.full((SN, SN), -1e9)
for i, t in enumerate(tris): raster(sp(t), t @ SUN, SN, SN, smap, None, 0)
P3 = EYE + rays*np.where(depth < 1e8, depth, 0)[..., None]; q = sp(P3).astype(int); inb = (q >= 0).all(-1) & (q < SN).all(-1); q = np.clip(q, 0, SN-1)
shade = inb & (ids != -1) & (smap[q[..., 1], q[..., 0]] > P3 @ SUN + .16)
nn = np.zeros((H, W, 3)); nn[ids == -2] = (0, 1, 0); m = ids >= 0; nn[m] = nrm[ids[m]]; nn *= np.where((nn*rays).sum(-1, keepdims=True) > 0, -1, 1)
shade &= ids >= 0                                      # none on the lawn
shade |= (ids >= 0) & ((nn @ SUN) < .02)
pitch = 1.5*S
for c in np.arange(-H, W, pitch):                      # diagonal hatch
    t = np.arange(0, H); x = c + t*1.0; ok = (x >= 1) & (x < W-1); mask = np.zeros(H, bool); mask[ok] = shade[t[ok], x[ok].astype(int)]
    cut = np.zeros(H, bool); cut[ok] = True
    for i, j in runs(mask, 3):
        if j-i > 10: lines["shadow"].append(np.array([[x[i], t[i]], [x[j], t[j]]]))

tot = 0; o = f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="{PW:g}mm" height="{PH:g}mm" viewBox="0 0 {PW:g} {PH:g}">\n<title>House</title>\n'
for k, (lay, w) in enumerate((("shadow", .2), ("texture", .2), ("outline", .4)), 1):
    o += f'<g id="{lay}" inkscape:groupmode="layer" inkscape:label="{k} {lay}" fill="none" stroke="#111" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round">\n'
    for l in lines[lay]:
        l = l/S + MG; tot += np.hypot(*np.diff(l, axis=0).T).sum(); o += '<polyline points="' + " ".join(f"{x:.2f},{y:.2f}" for x, y in l) + '"/>\n'
    o += "</g>\n"
open(sys.argv[2], "w").write(o + "</svg>\n"); print({k: len(v) for k, v in lines.items()}, f"{tot/1000:.1f} m")
