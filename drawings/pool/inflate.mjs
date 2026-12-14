// Glyph polygons -> inflated letter Body (pool toy puffed up from the outline).
// Glyph plane (gx, gy) maps to local (x = gx, z = -gy); the seam lies at y = 0.
import * as THREE from 'three';
import { bboxOf, resample } from './body.mjs';

const ringArea = (r) => {
  let a = 0;
  for (let i = 0; i < r.length; i++) {
    const p = r[i], q = r[(i + 1) % r.length];
    a += p[0] * q[1] - q[0] * p[1];
  }
  return a / 2;
};
// outer CCW, holes CW: the solid is always on the left of travel
const orient = (r, ccw) => ((ringArea(r) > 0) === ccw ? r : r.slice().reverse());
// drop (nearly) repeated consecutive points, including last == first: they would become zero-length rim edges
const dedupe = (r, tol) => r.filter((p, i) => {
  const q = r[(i + 1) % r.length];
  return Math.hypot(p[0] - q[0], p[1] - q[1]) > tol;
});

// ---- exact distance to the outline -------------------------------------------------------------

function makeOutline(rings) {
  const n = rings.reduce((s, r) => s + r.length, 0);
  const ax = new Float64Array(n), ay = new Float64Array(n), bx = new Float64Array(n), by = new Float64Array(n);
  let s = 0;
  for (const r of rings) {
    for (let i = 0; i < r.length; i++, s++) {
      const p = r[i], q = r[(i + 1) % r.length];
      ax[s] = p[0]; ay[s] = p[1]; bx[s] = q[0]; by[s] = q[1];
    }
  }
  const res = { d: 0, gx: 0, gy: 0 }; // d >= 0, (gx, gy) = unit gradient of d (points inwards)
  // distance from (px, py) to the outline, with the direction away from the nearest outline point
  function nearest(px, py) {
    let best = Infinity, qx = 0, qy = 0, seg = 0;
    for (let i = 0; i < n; i++) {
      const ex = bx[i] - ax[i], ey = by[i] - ay[i], l2 = ex * ex + ey * ey;
      let t = l2 > 0 ? ((px - ax[i]) * ex + (py - ay[i]) * ey) / l2 : 0;
      t = t < 0 ? 0 : t > 1 ? 1 : t;
      const x = ax[i] + t * ex, y = ay[i] + t * ey;
      const d2 = (px - x) * (px - x) + (py - y) * (py - y);
      if (d2 < best) { best = d2; qx = x; qy = y; seg = i; }
    }
    const d = Math.sqrt(best);
    res.d = d;
    if (d > 1e-9) { res.gx = (px - qx) / d; res.gy = (py - qy) / d; }
    else { // on the outline: inward normal of the segment (left of travel)
      const ex = bx[seg] - ax[seg], ey = by[seg] - ay[seg], l = Math.hypot(ex, ey) || 1;
      res.gx = -ey / l; res.gy = ex / l;
    }
    return res;
  }
  function inside(px, py) {
    let c = false;
    for (let i = 0; i < n; i++) {
      if ((ay[i] > py) !== (by[i] > py) && px < ax[i] + ((py - ay[i]) * (bx[i] - ax[i])) / (by[i] - ay[i])) c = !c;
    }
    return c;
  }
  return { n, ax, ay, bx, by, nearest, inside };
}

// ---- constrained Delaunay triangulation of the region with extra points ------------------------
// Triangles are CCW; tri.n[i] is the neighbour across the edge opposite tri.v[i] (-1 on the outline).

function makeTriangulation(polygons, eps) {
  const P = [], T = [];
  for (const poly of polygons) {
    const contour = poly.outer.map(([x, y]) => new THREE.Vector2(x, y));
    const holes = poly.holes.map((h) => h.map(([x, y]) => new THREE.Vector2(x, y)));
    const faces = THREE.ShapeUtils.triangulateShape(contour, holes);
    const base = P.length;
    for (const v of [contour, ...holes].flat()) P.push([v.x, v.y]);
    for (const f of faces) {
      const [a, b, c] = f.map((i) => i + base);
      T.push({ v: orientOf(P[a], P[b], P[c]) > 0 ? [a, b, c] : [a, c, b], n: [-1, -1, -1] });
    }
  }
  const edges = new Map();
  T.forEach((t, ti) => { for (let i = 0; i < 3; i++) edges.set(`${t.v[(i + 1) % 3]},${t.v[(i + 2) % 3]}`, [ti, i]); });
  T.forEach((t) => {
    for (let i = 0; i < 3; i++) {
      const o = edges.get(`${t.v[(i + 2) % 3]},${t.v[(i + 1) % 3]}`);
      if (o) t.n[i] = o[0];
    }
  });

  const used = new Set(T.flatMap((t) => t.v));
  const relink = (t, from, to) => { if (t >= 0) { const n = T[t].n; n[n.indexOf(from)] = to; } };
  const inCircle = (a, b, c, d) => {
    const [adx, ady] = [a[0] - d[0], a[1] - d[1]], [bdx, bdy] = [b[0] - d[0], b[1] - d[1]], [cdx, cdy] = [c[0] - d[0], c[1] - d[1]];
    return (adx * adx + ady * ady) * (bdx * cdy - cdx * bdy) - (bdx * bdx + bdy * bdy) * (adx * cdy - cdx * ady)
      + (cdx * cdx + cdy * cdy) * (adx * bdy - bdx * ady);
  };
  const circleEps = eps * eps * 1e-6;

  // Lawson flips: make the edge opposite the new point in triangle t (index i) locally Delaunay
  function legalize(stack) {
    while (stack.length) {
      const [t, i] = stack.pop();
      const tr = T[t], o = tr.n[i];
      if (o < 0) continue; // outline edges stay
      const p = tr.v[i], b = tr.v[(i + 1) % 3], c = tr.v[(i + 2) % 3];
      const ot = T[o], j = ot.n.indexOf(t), q = ot.v[j];
      if (inCircle(P[p], P[b], P[c], P[q]) <= circleEps) continue;
      const tb = tr.n[(i + 1) % 3], tc = tr.n[(i + 2) % 3];
      const ob = ot.n[(j + 1) % 3], oc = ot.n[(j + 2) % 3];
      T[t] = { v: [p, b, q], n: [ob, o, tc] };
      T[o] = { v: [p, q, c], n: [oc, tb, t] };
      relink(ob, o, t); relink(tb, t, o);
      stack.push([t, 0], [o, 0]);
    }
  }

  // split the edge opposite tr.v[i] at point p (interior edge: both sides; outline edge: one side)
  function splitEdge(t, i, p) {
    const tr = T[t], a = tr.v[i], b = tr.v[(i + 1) % 3], c = tr.v[(i + 2) % 3];
    const tb = tr.n[(i + 1) % 3], tc = tr.n[(i + 2) % 3], o = tr.n[i];
    const t2 = T.length;
    if (o < 0) {
      T[t] = { v: [a, b, p], n: [-1, t2, tc] };
      T.push({ v: [a, p, c], n: [-1, tb, t] });
      relink(tb, t, t2);
      return [[t, 2], [t2, 1]];
    }
    const ot = T[o], j = ot.n.indexOf(t), q = ot.v[j];
    const ob = ot.n[(j + 1) % 3], oc = ot.n[(j + 2) % 3], o2 = t2 + 1;
    T[t] = { v: [a, b, p], n: [o2, t2, tc] };
    T.push({ v: [a, p, c], n: [o, tb, t] });
    T[o] = { v: [q, c, p], n: [t2, o2, oc] };
    T.push({ v: [q, p, b], n: [t, ob, o] });
    relink(tb, t, t2); relink(ob, o, o2);
    return [[t, 2], [t2, 1], [o, 2], [o2, 1]];
  }

  function splitTriangle(t, p) {
    const [a, b, c] = T[t].v, [na, nb, nc] = T[t].n;
    const t1 = T.length, t2 = t1 + 1;
    T[t] = { v: [p, b, c], n: [na, t1, t2] };
    T.push({ v: [p, c, a], n: [nb, t2, t] });
    T.push({ v: [p, a, b], n: [nc, t, t1] });
    relink(nb, t, t1); relink(nc, t, t2);
    return [[t, 0], [t1, 0], [t2, 0]];
  }

  const areaEps = eps * eps * 1e-9;
  const weights = (t, x, y) => {
    const [a, b, c] = T[t].v.map((i) => P[i]), p = [x, y];
    return [orientOf(b, c, p), orientOf(c, a, p), orientOf(a, b, p)];
  };
  let last = 0;
  function locate(x, y) {
    let t = last;
    for (let steps = 0; steps < T.length; steps++) {
      const w = weights(t, x, y);
      let k = -1;
      for (let i = 0; i < 3; i++) if (w[i] < -areaEps && (k < 0 || w[i] < w[k])) k = i;
      if (k < 0) return t;
      if (T[t].n[k] < 0) break;
      t = T[t].n[k];
    }
    for (let s = 0; s < T.length; s++) if (weights(s, x, y).every((w) => w >= -areaEps)) return s;
    return -1;
  }

  // insert an interior point; points on an existing vertex or outside are skipped
  function insert(x, y) {
    const t = locate(x, y);
    if (t < 0) return;
    const w = weights(t, x, y);
    const flat = [0, 1, 2].filter((i) => Math.abs(w[i]) <= areaEps);
    if (flat.length > 1) return;
    const p = P.push([x, y]) - 1;
    last = t;
    legalize(flat.length ? splitEdge(t, flat[0], p) : splitTriangle(t, p));
  }

  // insert point (x, y) on the outline edge that starts at vertex `from`
  function insertOnOutline(from, x, y) {
    for (let t = 0; t < T.length; t++) {
      for (let i = 0; i < 3; i++) {
        if (T[t].n[i] < 0 && T[t].v[(i + 1) % 3] === from) {
          const p = P.push([x, y]) - 1;
          legalize(splitEdge(t, i, p));
          return p;
        }
      }
    }
    return -1;
  }

  // An interior edge with both ends on the outline would pinch top and bottom together: split it.
  function splitChords(isRim) {
    for (let t = 0; t < T.length; t++) {
      for (let i = 0; i < 3; i++) {
        const o = T[t].n[i], b = T[t].v[(i + 1) % 3], c = T[t].v[(i + 2) % 3];
        if (o >= 0 && isRim[b] && isRim[c]) {
          const p = P.push([(P[b][0] + P[c][0]) / 2, (P[b][1] + P[c][1]) / 2]) - 1;
          isRim[p] = false;
          splitEdge(t, i, p);
        }
      }
    }
  }

  return { P, T, used, insert, insertOnOutline, splitChords };
}

function orientOf(a, b, c) {
  return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
}

// ---- marching squares: iso-lines of a grid field, chained into closed polylines ---------------

function isoLines(grid, nx, ny, x0, y0, cell, level) {
  const id = (i, j) => j * nx + i;
  const point = new Map(), adj = new Map();
  const edgePoint = (e, ia, ib, xa, ya, xb, yb) => {
    if (!point.has(e)) {
      const t = (level - grid[ia]) / (grid[ib] - grid[ia]);
      point.set(e, [xa + t * (xb - xa), ya + t * (yb - ya)]);
    }
    return e;
  };
  const link = (a, b) => {
    if (!adj.has(a)) adj.set(a, []);
    if (!adj.has(b)) adj.set(b, []);
    adj.get(a).push(b); adj.get(b).push(a);
  };
  for (let j = 0; j + 1 < ny; j++) {
    for (let i = 0; i + 1 < nx; i++) {
      const c = [id(i, j), id(i + 1, j), id(i + 1, j + 1), id(i, j + 1)]; // 00, 10, 11, 01
      const ins = c.map((k) => grid[k] >= level);
      const n = ins.filter(Boolean).length;
      if (n === 0 || n === 4) continue;
      const X = x0 + i * cell, Y = y0 + j * cell;
      // edges: bottom (00-10), right (10-11), top (01-11), left (00-01)
      const E = [
        () => edgePoint(2 * c[0], c[0], c[1], X, Y, X + cell, Y),
        () => edgePoint(2 * c[1] + 1, c[1], c[2], X + cell, Y, X + cell, Y + cell),
        () => edgePoint(2 * c[3], c[3], c[2], X, Y + cell, X + cell, Y + cell),
        () => edgePoint(2 * c[0] + 1, c[0], c[3], X, Y, X, Y + cell),
      ];
      const crossed = [0, 1, 2, 3].filter((e) => ins[[0, 1, 3, 0][e]] !== ins[[1, 2, 2, 3][e]]);
      if (crossed.length === 2) { link(E[crossed[0]](), E[crossed[1]]()); continue; }
      // saddle: cut off the corners on the side the centre is not on
      const centreIn = (grid[c[0]] + grid[c[1]] + grid[c[2]] + grid[c[3]]) / 4 >= level;
      const cornerEdges = [[0, 3], [0, 1], [1, 2], [2, 3]];
      for (let k = 0; k < 4; k++) {
        if (ins[k] !== centreIn) link(E[cornerEdges[k][0]](), E[cornerEdges[k][1]]());
      }
    }
  }
  const lines = [], seen = new Set();
  for (const start of adj.keys()) {
    if (seen.has(start)) continue;
    // walk one way, then the other, to cover open chains as well as loops
    const walk = (from, to) => {
      const out = [];
      let prev = from, cur = to;
      while (cur !== undefined && !seen.has(cur)) {
        seen.add(cur); out.push(cur);
        const next = adj.get(cur).find((e) => e !== prev && !seen.has(e));
        prev = cur; cur = next;
      }
      return out;
    };
    seen.add(start);
    const nb = adj.get(start);
    const fwd = walk(start, nb[0]);
    const closed = fwd.length > 1 && adj.get(fwd[fwd.length - 1]).includes(start);
    const bwd = closed ? [] : walk(start, nb[1]);
    const chain = [...bwd.reverse(), start, ...fwd];
    if (closed) chain.push(start);
    if (chain.length >= 2) lines.push(chain.map((e) => point.get(e)));
  }
  return lines;
}

// ---- the body ----------------------------------------------------------------------------------

export function inflateGlyph(polygons, { height, radius, step, sample, angle = 0 }) {
  const cell = Math.min(radius / 6, step / 2);
  const clean = (r, ccw) => orient(dedupe(r, cell * 1e-6), ccw);
  const polys = polygons.map((p) => ({ outer: clean(p.outer, true), holes: p.holes.map((h) => clean(h, false)) }));
  const rings = polys.flatMap((p) => [p.outer, ...p.holes]);
  const outline = makeOutline(rings);

  const profile = (d) => { const t = Math.min(Math.max(d, 0) / radius, 1); return height * Math.sqrt(1 - (1 - t) * (1 - t)); };
  // outward unit normal of the top surface at glyph point (gx, gy)
  const topNormal = (gx, gy) => {
    const r = outline.nearest(gx, gy);
    const t = Math.min(r.d / radius, 1), s = Math.sqrt(1 - (1 - t) * (1 - t)), k = (height / radius) * (1 - t);
    const nx = -k * r.gx, ny = s, nz = k * r.gy, l = Math.hypot(nx, ny, nz);
    return [nx / l, ny / l, nz / l];
  };
  const nrmAt = (p) => topNormal(p[0], -p[2]);

  // signed distance on the grid (positive inside)
  let bx0 = Infinity, by0 = Infinity, bx1 = -Infinity, by1 = -Infinity;
  for (const r of rings) for (const [x, y] of r) {
    bx0 = Math.min(bx0, x); bx1 = Math.max(bx1, x); by0 = Math.min(by0, y); by1 = Math.max(by1, y);
  }
  const x0 = bx0 - cell, y0 = by0 - cell;
  const nx = Math.ceil((bx1 - bx0) / cell) + 3, ny = Math.ceil((by1 - by0) / cell) + 3;
  const grid = new Float64Array(nx * ny);
  let maxD = 0;
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      const x = x0 + i * cell, y = y0 + j * cell, d = outline.nearest(x, y).d;
      grid[j * nx + i] = outline.inside(x, y) ? d : -d;
      if (grid[j * nx + i] > maxD) maxD = grid[j * nx + i];
    }
  }

  // ---- mesh: triangulate the region (outline densified to `cell`, grid points inside), lift top and bottom
  const tri = makeTriangulation(polys, cell);
  let base = 0;
  for (const r of rings) {
    const ids = r.map((_, i) => base + i);
    base += r.length;
    const s0 = ids.findIndex((v) => tri.used.has(v));
    if (s0 < 0) continue;
    let cur = ids[s0];
    for (let m = 0; m < r.length; m++) {
      const ia = (s0 + m) % r.length, ib = (ia + 1) % r.length, a = r[ia], b = r[ib];
      const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / cell);
      for (let j = 1; j < n; j++) {
        const p = tri.insertOnOutline(cur, a[0] + ((b[0] - a[0]) * j) / n, a[1] + ((b[1] - a[1]) * j) / n);
        if (p >= 0) cur = p;
      }
      if (tri.used.has(ids[ib])) cur = ids[ib];
      else { const p = tri.insertOnOutline(cur, b[0], b[1]); if (p >= 0) cur = p; }
    }
  }
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) if (grid[j * nx + i] >= cell / 2) tri.insert(x0 + i * cell, y0 + j * cell);
  }
  const { P, T } = tri;
  const isRim = new Array(P.length).fill(false);
  for (const t of T) for (let i = 0; i < 3; i++) if (t.n[i] < 0) { isRim[t.v[(i + 1) % 3]] = true; isRim[t.v[(i + 2) % 3]] = true; }
  tri.splitChords(isRim);

  const pos = [], topId = new Int32Array(P.length).fill(-1), botId = new Int32Array(P.length).fill(-1);
  for (const t of T) {
    for (const v of t.v) {
      if (topId[v] >= 0) continue;
      const [gx, gy] = P[v];
      if (isRim[v]) { topId[v] = botId[v] = pos.length / 3; pos.push(gx, 0, -gy); continue; }
      const h = profile(outline.nearest(gx, gy).d);
      topId[v] = pos.length / 3; pos.push(gx, h, -gy);
      botId[v] = pos.length / 3; pos.push(gx, -0.6 * h, -gy);
    }
  }
  const idx = [];
  for (const t of T) {
    const [a, b, c] = t.v;
    idx.push(topId[a], topId[b], topId[c], botId[a], botId[c], botId[b]);
  }
  const positions = new Float32Array(pos);

  // ---- outline family: iso-lines of d on the top surface
  const outlineLines = [];
  for (let k = 0; step * (k + 1) < maxD; k++) {
    const level = step * (k + 1), y = profile(level);
    for (const line of isoLines(grid, nx, ny, x0, y0, cell, level)) {
      outlineLines.push(resample(line.map(([gx, gy]) => [gx, y, -gy]), nrmAt, sample, k));
    }
  }

  // ---- surface family: vertical sections at `step` spacing, perpendicular to `angle`
  const a = (angle * Math.PI) / 180, ca = Math.cos(a), sa = Math.sin(a);
  const at = (u, v) => [u * ca - v * sa, u * sa + v * ca];
  const lift = (u, v, rim) => {
    const [gx, gy] = at(u, v);
    return [gx, rim ? 0 : profile(outline.nearest(gx, gy).d), -gy];
  };
  const dist = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
  let umin = Infinity, umax = -Infinity;
  for (const r of rings) for (const [x, y] of r) { const u = x * ca + y * sa; umin = Math.min(umin, u); umax = Math.max(umax, u); }
  const { ax, ay, bx, by } = outline;
  const surfaceLines = [];
  for (let k = 0; umin + step * (k + 1) < umax; k++) {
    const u = umin + step * (k + 1), vs = [];
    for (let s = 0; s < outline.n; s++) {
      const ua = ax[s] * ca + ay[s] * sa, ub = bx[s] * ca + by[s] * sa;
      if ((ua < u) === (ub < u)) continue;
      const va = -ax[s] * sa + ay[s] * ca, vb = -bx[s] * sa + by[s] * ca;
      vs.push(va + ((u - ua) / (ub - ua)) * (vb - va));
    }
    vs.sort((p, q) => p - q);
    for (let m = 0; m + 1 < vs.length; m += 2) {
      const v0 = vs[m], v1 = vs[m + 1];
      if (v1 - v0 < 1e-9) continue;
      const pts = [lift(u, v0, true)];
      // refine by bisection until the chord on the surface is at most `sample`
      const refine = (va, pa, vb, pb, depth) => {
        if (depth > 40 || dist(pa, pb) <= sample) { pts.push(pb); return; }
        const vm = (va + vb) / 2, pm = lift(u, vm, false);
        refine(va, pa, vm, pm, depth + 1);
        refine(vm, pm, vb, pb, depth + 1);
      };
      const n = Math.ceil((v1 - v0) / sample);
      for (let j = 1; j <= n; j++) {
        const va = v0 + ((v1 - v0) * (j - 1)) / n, vb = j === n ? v1 : v0 + ((v1 - v0) * j) / n;
        refine(va, pts[pts.length - 1], vb, lift(u, vb, j === n), 0);
      }
      surfaceLines.push(resample(pts, nrmAt, sample, k));
    }
  }

  // ---- creases: the seam, outward horizontal normals per outline segment
  const creases = rings.map((r) => {
    const pts = [...r, r[0]].map(([gx, gy]) => [gx, 0, -gy]);
    return resample(pts, (_, s) => {
      const ex = r[(s + 1) % r.length][0] - r[s][0], ey = r[(s + 1) % r.length][1] - r[s][1], l = Math.hypot(ex, ey) || 1;
      return [ey / l, 0, ex / l]; // right of travel (ey, -ex) in the glyph plane -> local (ey, 0, ex)
    }, sample, 0);
  });

  return {
    positions,
    indices: new Uint32Array(idx),
    families: { outline: outlineLines, surface: surfaceLines },
    creases,
    bbox: bboxOf(positions),
  };
}
