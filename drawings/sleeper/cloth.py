"""Drop a blanket over a sleeping person (position-based dynamics). x right, y back, z up, mm."""
import numpy as np, os
H = os.path.dirname(os.path.abspath(__file__))
NX, NY, D = 125, 251, 2.0
def box(p, cx, cy, hx, hy, h, a):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); x, y = p[..., 0] - cx, p[..., 1] - cy
    q = np.stack([abs(c*x + s*y) - hx, abs(-s*x + c*y) - hy, abs(p[..., 2] - h/2) - h/2], -1)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0)
def sph(p, cx, cy, cz, r): return np.linalg.norm(p - np.array([cx, cy, cz]), axis=-1) - r
def cone(p, cx, cy, r, h):
    l = np.hypot(r, h); q = np.hypot(p[..., 0] - cx, p[..., 1] - cy)
    return np.maximum((q - r*(1 - p[..., 2]/h)) * h/l, -p[..., 2])
def cyl(p, cx, cy, r, h):
    a, b = np.hypot(p[..., 0] - cx, p[..., 1] - cy) - r, abs(p[..., 2] - h/2) - h/2
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0)
def limb(p, a, b):                         # tapered capsule between (x, y, z, r) and (x, y, z, r)
    A, B = np.array(a[:3], float), np.array(b[:3], float); w = B - A
    t = np.clip(((p - A) @ w)/(w @ w), 0, 1); return np.linalg.norm(p - A - t[..., None]*w, axis=-1) - (a[3] + (b[3]-a[3])*t)
CHAINS = [  # asleep on the side, head at the back, facing right
    [(-6, 190, 36, 29), (2, 172, 35, 25)], [(26, 176, 36, 6), (24, 178, 36, 7)],                 # head, nose
    [(-6, 165, 36, 15), (-18, 128, 38, 17)],                                                       # neck
    [(-24, 108, 44, 35), (-36, 45, 32, 27), (-28, -8, 44, 38)],                                    # trunk
    [(-14, 110, 66, 16), (40, 66, 34, 13), (66, 120, 18, 10), (64, 136, 14, 10)],                  # arm, hand
    [(-18, -14, 54, 29), (72, -52, 38, 20), (4, -150, 24, 14), (34, -172, 16, 11)],                # upper leg
    [(-22, -18, 28, 27), (44, -100, 20, 18), (-30, -196, 17, 12), (-4, -216, 14, 11)]]             # lower leg
def body(p):
    k = 5.0; e = sum(np.exp(-np.clip(limb(p, a, b), -60, 300)/k) for c in CHAINS for a, b in zip(c, c[1:]))
    return -k*np.log(e + 1e-40)
def sdf(p): return np.minimum.reduce([p[..., 2], body(p)]) - 1.5
X, Y = np.meshgrid((np.arange(NX) - NX//2)*D, (np.arange(NY) - NY//2)*D, indexing="ij")
rng = np.random.default_rng(4)
P = np.stack([X, Y, 92 + rng.normal(0, .15, X.shape)], -1).astype(np.float64); V = np.zeros_like(P)
def pairs(di, dj, k):
    i, j = np.meshgrid(np.arange(NX), np.arange(NY), indexing="ij"); i, j = i.ravel(), j.ravel()
    ok = (i+di < NX) & (j+dj < NY) & (j+dj >= 0); i, j = i[ok], j[ok]
    key = (i//max(di, 1)) % 2 if di else (j//dj) % 2
    for c in (0, 1):
        m = key == c; yield i[m]*NY + j[m], (i[m]+di)*NY + j[m]+dj, D*np.hypot(di, dj), k
C = [c for a in ((1, 0, .5), (0, 1, .5), (1, 1, .25), (1, -1, .25), (2, 0, .05), (0, 2, .05)) for c in pairs(*a)]
F = P.reshape(-1, 3); VF = V.reshape(-1, 3); dt = 1/60
STEPS = 200
for s in range(STEPS):
    VF[:, 2] -= 1500*dt; VF *= .985; old = F.copy(); F += VF*dt
    for it in range(12):
        for a, b, L, k in C:
            d = F[b] - F[a]; n = np.sqrt((d*d).sum(1)) + 1e-9; q = (.5*k*(n - L)/n)[:, None]*d
            F[a] += q; F[b] -= q
        if it % 4 == 3:
            f = sdf(F); m = np.where(f < 0)[0]
            if len(m):
                p = F[m]; e = .05; g = np.stack([sdf(p + np.eye(3)[t]*e) - sdf(p - np.eye(3)[t]*e) for t in range(3)], -1)
                g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9; F[m] = p - g*f[m, None]
                mv = F[m] - old[m]; F[m] -= .2*(mv - (mv*g).sum(1, keepdims=True)*g)
    VF[:] = (F - old)/dt
    sp = np.linalg.norm(VF, axis=1, keepdims=True); VF *= np.minimum(1, 400/(sp + 1e-9))
    if s % 60 == 59: print(s + 1, "z", F[:, 2].min().round(1), F[:, 2].max().round(1), "speed", sp.mean().round(1), flush=True)
np.save(f"{H}/cloth.npy", P)
