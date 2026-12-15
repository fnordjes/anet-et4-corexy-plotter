// Box, sphere, cylinder, cone, pyramid and ring, puffed or plain -> Body (centred on the origin, y up).
//
// All kinds but the ring are a cross-section curve (cx, cz) in the xz plane swept along a profile (r, y) that
// runs from the bottom pole (r = 0, y = -1) to the top pole: point = (a·cx·r, hy·y, b·cz·r) with
// (a, hy, b) = size / 2. Both curves are lists of pieces (straight edges or smooth arcs) tabulated by arc length.
// The ring is a tube of radius sy/2 around an ellipse in the xz plane.
import { bboxOf, resample } from './body.mjs';

export const KINDS = ['box', 'sphere', 'cylinder', 'cone', 'pyramid', 'ring'];

const DENSE = 2048; // points per smooth curve table
const MAX_SEG = 256; // mesh segments per smooth piece, at most

const norm = (v) => { const l = Math.hypot(...v) || 1; return v.map((x) => x / l); };

// ---- 2D curve tables -----------------------------------------------------------------------------
// pts: unit-space points; outward normal = tangent turned clockwise (tangent (tx, ty) -> (ty, -tx));
// arc length measured with coordinates scaled by `metric`. at(s) -> { p, n }.

function table(pts, metric, closed) {
  const n = pts.length, get = (i) => (closed ? pts[(i + n) % n] : pts[Math.min(Math.max(i, 0), n - 1)]);
  const nrm = pts.map((_, i) => { const p = get(i - 1), q = get(i + 1); return norm([q[1] - p[1], p[0] - q[0]]); });
  const P = closed ? [...pts, pts[0]] : pts, N = closed ? [...nrm, nrm[0]] : nrm;
  const len = [0];
  for (let i = 1; i < P.length; i++) {
    len.push(len[i - 1] + Math.hypot((P[i][0] - P[i - 1][0]) * metric[0], (P[i][1] - P[i - 1][1]) * metric[1]));
  }
  const L = len[len.length - 1];
  function at(s) {
    let lo = 0, hi = P.length - 1;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (len[mid] <= s) lo = mid; else hi = mid; }
    const t = len[hi] > len[lo] ? Math.min(Math.max((s - len[lo]) / (len[hi] - len[lo]), 0), 1) : 0;
    const p = [P[lo][0] + t * (P[hi][0] - P[lo][0]), P[lo][1] + t * (P[hi][1] - P[lo][1])];
    return { p, n: norm([N[lo][0] + t * (N[hi][0] - N[lo][0]), N[lo][1] + t * (N[hi][1] - N[lo][1])]) };
  }
  return { L, at, straight: pts.length === 2 };
}

const straight = (p, q, metric) => table([p, q], metric, false);
const dense = (f, a0, a1, count = DENSE) => Array.from({ length: count + 1 }, (_, i) => f(a0 + ((a1 - a0) * i) / count));
const superellipse = (e) => (t) => {
  const c = Math.cos(t), s = Math.sin(t), k = (Math.abs(c) ** e + Math.abs(s) ** e) ** (1 / e);
  return [c / k, s / k];
};

// closed curve in the xz plane (CCW from +x towards +z), made of pieces
function loop(pieces) {
  const starts = [];
  let L = 0;
  for (const p of pieces) { starts.push(L); L += p.L; }
  const at = (s) => {
    s = ((s % L) + L) % L;
    let i = pieces.length - 1;
    while (i > 0 && starts[i] > s) i--;
    return pieces[i].at(s - starts[i]);
  };
  return { pieces, L, at, polygonal: pieces.every((p) => p.straight) };
}

function crossSection(kind, puffed, e, metric) {
  if (!puffed && (kind === 'box' || kind === 'pyramid')) {
    const c = [[1, -1], [1, 1], [-1, 1], [-1, -1]];
    return loop(c.map((p, i) => straight(p, c[(i + 1) % 4], metric)));
  }
  const curve = puffed && (kind === 'box' || kind === 'pyramid') ? superellipse(e) : (t) => [Math.cos(t), Math.sin(t)];
  const pts = dense(curve, 0, 2 * Math.PI);
  pts.pop(); // closed: the last point repeats the first
  return loop([table(pts, metric, true)]);
}

// puffed cone/pyramid profile: cone side r = (1 - y)/2 blended with the base y = -1 by an Lp norm,
// found on rays from the origin and rescaled to max r = 1; the apex stays a point
function puffedConeProfile(e) {
  const F = (r, y) => (y >= 1 ? (r > 0 || y > 1 ? Infinity : 0) : (2 * r / (1 - y)) ** e + Math.max(0, -y) ** e);
  const pts = dense((t) => {
    const c = Math.cos(t), s = Math.sin(t);
    let lo = 0, hi = 2;
    for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; if (F(m * c, m * s) <= 1) lo = m; else hi = m; }
    return [Math.max(0, lo * c), lo * s];
  }, -Math.PI / 2, Math.PI / 2);
  pts[0] = [0, -1];
  pts[pts.length - 1] = [0, 1];
  const rmax = Math.max(...pts.map((p) => p[0]));
  return pts.map(([r, y]) => [r / rmax, y]);
}

// profile pieces, bottom pole to top pole; a cap is a flat horizontal piece of a plain shape
function profileOf(kind, puffed, e, metric) {
  const piece = (p, q) => Object.assign(straight(p, q, metric), { cap: p[1] === q[1] });
  const smooth = (pts) => Object.assign(table(pts, metric, false), { cap: false });
  const half = (f) => { const pts = dense(f, -Math.PI / 2, Math.PI / 2); pts[0] = [0, -1]; pts[pts.length - 1] = [0, 1]; return pts; };
  if (kind === 'sphere') return [smooth(half((t) => [Math.cos(t), Math.sin(t)]))];
  const pointed = kind === 'cone' || kind === 'pyramid';
  if (puffed) return [smooth(pointed ? puffedConeProfile(e) : half(superellipse(e)))];
  if (pointed) return [piece([0, -1], [1, -1]), piece([1, -1], [0, 1])];
  return [piece([0, -1], [1, -1]), piece([1, -1], [1, 1]), piece([1, 1], [0, 1])];
}

// ---- lines ---------------------------------------------------------------------------------------

// f(t), t in [0, 1] -> { p, n }; bisect until consecutive samples are at most `sample` apart
function curveLine(f, sample, k, n0 = 16) {
  const pts = [], nrm = [];
  const push = (e) => { pts.push(...e.p); nrm.push(...e.n); };
  const refine = (t0, e0, t1, e1, depth) => {
    if (depth > 30 || Math.hypot(e1.p[0] - e0.p[0], e1.p[1] - e0.p[1], e1.p[2] - e0.p[2]) <= sample * 0.999) { push(e1); return; }
    const tm = (t0 + t1) / 2, em = f(tm);
    refine(t0, e0, tm, em, depth + 1);
    refine(tm, em, t1, e1, depth + 1);
  };
  let prev = f(0);
  push(prev);
  for (let j = 1; j <= n0; j++) { const e = f(j / n0); refine((j - 1) / n0, prev, j / n0, e, 0); prev = e; }
  return { k, pts: new Float32Array(pts), nrm: new Float32Array(nrm) };
}

// centred positions at spacing `step` strictly inside (0, L)
function centred(L, step) {
  const n = Math.floor(L / step - 1e-9);
  return Array.from({ length: n }, (_, k) => (L - (n - 1) * step) / 2 + k * step);
}

// ---- flat faces (plain shapes) -------------------------------------------------------------------

const area2 = (q) => q.reduce((s, p, i) => { const r = q[(i + 1) % q.length]; return s + p[0] * r[1] - r[0] * p[1]; }, 0) / 2;

// convex polygon (CCW) shrunk by d: clip by each edge's half-plane moved inwards
function inset(poly, d) {
  let out = poly;
  for (let i = 0; i < poly.length && out.length; i++) {
    const a = poly[i], b = poly[(i + 1) % poly.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (l < 1e-12) continue;
    const nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l; // inward (left) normal
    const side = (p) => (p[0] - a[0]) * nx + (p[1] - a[1]) * ny - d;
    const next = [];
    out.forEach((p, j) => {
      const q = out[(j + 1) % out.length], sp = side(p), sq = side(q);
      if (sp >= 0) next.push(p);
      if ((sp >= 0) !== (sq >= 0)) { const t = sp / (sp - sq); next.push([p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])]); }
    });
    out = next.filter((p, j) => { const q = next[(j + 1) % next.length]; return Math.hypot(p[0] - q[0], p[1] - q[1]) > 1e-9; });
  }
  return out.length >= 3 && area2(out) > 1e-9 ? out : null;
}

// lines {x·U = c} at c = cmin + step·(k + 1), U = (cos a, sin a), clipped to the convex polygon
function parallels(poly, a, step) {
  const U = [Math.cos(a), Math.sin(a)], V = [-U[1], U[0]];
  const us = poly.map((p) => p[0] * U[0] + p[1] * U[1]), cmin = Math.min(...us), cmax = Math.max(...us);
  const out = [];
  for (let k = 0; cmin + step * (k + 1) < cmax - 1e-9; k++) {
    const c = cmin + step * (k + 1), vs = [];
    poly.forEach((p, i) => {
      const j = (i + 1) % poly.length, q = poly[j];
      if ((us[i] < c) === (us[j] < c)) return;
      const t = (c - us[i]) / (us[j] - us[i]);
      vs.push((p[0] + t * (q[0] - p[0])) * V[0] + (p[1] + t * (q[1] - p[1])) * V[1]);
    });
    if (vs.length < 2) continue;
    const v0 = Math.min(...vs), v1 = Math.max(...vs);
    if (v1 - v0 > 1e-9) out.push({ k, seg: [[c * U[0] + v0 * V[0], c * U[1] + v0 * V[1]], [c * U[0] + v1 * V[0], c * U[1] + v1 * V[1]]] });
  }
  return out;
}

// world polygon with outward unit normal N -> outline and surface lines on that face.
// Face frame: horizontal faces u = x, v = -z (as the letters' glyph plane); others u = y × N, v = N × u.
// outline: 'inset' (copies of the face's edge polygon) or 'sections' (parallel to the face's lowest edge).
function flatFace(verts, N, mode, { step, sample, angle }, outline, surface) {
  let u, v;
  if (Math.abs(N[1]) > 0.999) { u = [1, 0, 0]; v = [0, 0, -1]; } else {
    u = norm([N[2], 0, -N[0]]);
    v = [N[1] * u[2] - N[2] * u[1], N[2] * u[0] - N[0] * u[2], N[0] * u[1] - N[1] * u[0]];
  }
  const dot = (p, w) => p[0] * w[0] + p[1] * w[1] + p[2] * w[2];
  const w = dot(verts[0], N);
  let poly = verts.map((p) => [dot(p, u), dot(p, v)]);
  if (area2(poly) < 0) poly = poly.reverse();
  const lift = ([x, y]) => [x * u[0] + y * v[0] + w * N[0], x * u[1] + y * v[1] + w * N[1], x * u[2] + y * v[2] + w * N[2]];
  const nrm = () => N;
  if (mode === 'inset') {
    for (let k = 0; ; k++) {
      const q = inset(poly, step * (k + 1));
      if (!q) break;
      outline.push(resample([...q, q[0]].map(lift), nrm, sample, k));
    }
  } else {
    for (const { k, seg } of parallels(poly, Math.PI / 2, step)) outline.push(resample(seg.map(lift), nrm, sample, k));
  }
  for (const { k, seg } of parallels(poly, (angle * Math.PI) / 180, step)) surface.push(resample(seg.map(lift), nrm, sample, k));
}

// ---- swept shapes --------------------------------------------------------------------------------

const segments = (piece, cell, multiple) => {
  if (piece.straight) return 1;
  const n = Math.min(Math.max(Math.ceil(piece.L / cell), 16), MAX_SEG);
  return Math.ceil(n / multiple) * multiple;
};

function swept(kind, size, puffed, e, opts, cell) {
  const [a, hy, b] = size.map((s) => s / 2);
  const cross = crossSection(kind, puffed, e, [a, b]);
  const profile = profileOf(kind, puffed, e, [(a + b) / 2, hy]);
  const plain = !puffed && kind !== 'sphere';

  const point = (pr, cr) => [a * cr.p[0] * pr.p[0], hy * pr.p[1], b * cr.p[1] * pr.p[0]];
  // unit-space normal (nr/h·nx, ny, nr/h·nz), h = support of the cross-section; then inverse-scaled
  const normal = (pr, cr) => {
    const h = cr.n[0] * cr.p[0] + cr.n[1] * cr.p[1], f = pr.n[0] / h;
    return norm([(f * cr.n[0]) / a, pr.n[1] / hy, (f * cr.n[1]) / b]);
  };
  const at = (pr, cr) => ({ p: point(pr, cr), n: normal(pr, cr) });

  // ---- mesh: rows along the profile, columns around the cross-section; poles collapse to one vertex
  const rows = [], cols = [];
  profile.forEach((pc, i) => {
    const n = segments(pc, cell, 2);
    for (let j = i ? 1 : 0; j <= n; j++) rows.push(pc.at((pc.L * j) / n).p);
  });
  for (const pc of cross.pieces) {
    const n = segments(pc, cell, 4);
    for (let j = 0; j < n; j++) cols.push(pc.at((pc.L * j) / n).p);
  }
  const pos = [], idx = [];
  const ids = rows.map(([r, y]) => {
    if (r < 1e-9) { pos.push(0, hy * y, 0); return pos.length / 3 - 1; }
    return cols.map(([cx, cz]) => { pos.push(a * cx * r, hy * y, b * cz * r); return pos.length / 3 - 1; });
  });
  for (let j = 0; j + 1 < ids.length; j++) {
    const A = ids[j], B = ids[j + 1];
    for (let i = 0; i < cols.length; i++) {
      const i1 = (i + 1) % cols.length;
      if (typeof A === 'number') idx.push(A, B[i], B[i1]);
      else if (typeof B === 'number') idx.push(A[i], B, A[i1]);
      else idx.push(A[i], B[i1], A[i1], A[i], B[i], B[i1]);
    }
  }
  // the end of a cap piece away from the pole
  const rimOf = (pc) => (pc.at(0).p[0] > pc.at(pc.L).p[0] ? pc.at(0) : pc.at(pc.L));

  // ---- hatch families
  const outline = [], surface = [], creases = [];
  for (const pc of profile) {
    if (plain && pc.cap) {
      const rim = rimOf(pc);
      flatFace(cols.map((c) => point(rim, { p: c })), [0, Math.sign(pc.at(0).n[1]), 0], 'inset', opts, outline, surface);
      continue;
    }
    if (plain && cross.polygonal) {
      const p0 = pc.at(0), p1 = pc.at(pc.L), pm = pc.at(pc.L / 2);
      for (const cp of cross.pieces) {
        const c0 = cp.at(0), c1 = cp.at(cp.L);
        const verts = [point(p0, c0), point(p0, c1), point(p1, c1), point(p1, c0)]
          .filter((p, i, all) => { const q = all[(i + 1) % all.length]; return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]) > 1e-9; });
        flatFace(verts, normal(pm, cp.at(cp.L / 2)), kind === 'pyramid' ? 'sections' : 'inset', opts, outline, surface);
      }
      continue;
    }
    // curved: rings at constant profile position, meridians (generators, axis lines) at constant cross position
    centred(pc.L, opts.step).forEach((s, k) => {
      const pr = pc.at(s);
      if (pr.p[0] > 1e-9) outline.push(curveLine((t) => at(pr, cross.at(t * cross.L)), opts.sample, k));
    });
    const nm = Math.max(3, Math.round(cross.L / opts.step));
    for (let k = 0; k < nm; k++) {
      const cr = cross.at((k * cross.L) / nm);
      surface.push(curveLine((t) => at(pc.at(t * pc.L), cr), opts.sample, k));
    }
  }

  // ---- creases (plain): rings where profile pieces meet, edges where cross-section pieces meet
  if (plain) {
    for (let i = 0; i + 1 < profile.length; i++) {
      const end = profile[i].at(profile[i].L), start = profile[i + 1].at(0);
      if (end.p[0] < 1e-9) continue;
      const pr = { p: end.p, n: norm([end.n[0] + start.n[0], end.n[1] + start.n[1]]) };
      for (const cp of cross.pieces) creases.push(curveLine((t) => at(pr, cp.at(t * cp.L)), opts.sample, 0));
    }
    if (cross.polygonal) {
      cross.pieces.forEach((cp, j) => {
        const end = cp.at(cp.L), start = cross.pieces[(j + 1) % cross.pieces.length].at(0);
        const cr = { p: end.p, n: norm([end.n[0] + start.n[0], end.n[1] + start.n[1]]) };
        for (const pc of profile) if (!pc.cap) creases.push(curveLine((t) => at(pc.at(t * pc.L), cr), opts.sample, 0));
      });
    }
  }

  const positions = new Float32Array(pos);
  return { positions, indices: new Uint32Array(idx), families: { outline, surface }, creases, bbox: bboxOf(positions) };
}

// ---- ring: tube of radius sy/2 around an ellipse with semi-axes sx/2 - sy/2, sz/2 - sy/2 ----------

function ring([sx, sy, sz], opts, cell) {
  // around the ellipse the sag is set by its (larger) radii, not by the tube's
  const cellAround = Math.max(cell, Math.min(opts.step / 2, Math.min(sx, sz) / 16));
  const rho = sy / 2, A = Math.max(sx / 2 - rho, 1e-6), B = Math.max(sz / 2 - rho, 1e-6);
  const pts = dense((t) => [Math.cos(t), Math.sin(t)], 0, 2 * Math.PI);
  pts.pop();
  const centre = table(pts, [A, B], true), tubeL = 2 * Math.PI * rho;
  const at = (s, psi) => {
    const c = centre.at(s), [nx, nz] = norm([c.n[0] / A, c.n[1] / B]);
    const n = [Math.cos(psi) * nx, Math.sin(psi), Math.cos(psi) * nz];
    return { p: [A * c.p[0] + rho * n[0], rho * n[1], B * c.p[1] + rho * n[2]], n };
  };

  const round4 = (n, lo, hi) => Math.ceil(Math.min(Math.max(n, lo), hi) / 4) * 4;
  const nt = round4(Math.ceil((centre.L + tubeL) / cellAround), 16, MAX_SEG), np = round4(Math.ceil(tubeL / cell), 12, MAX_SEG / 2);
  const pos = [], idx = [];
  for (let j = 0; j < np; j++) for (let i = 0; i < nt; i++) pos.push(...at((centre.L * i) / nt, (2 * Math.PI * j) / np).p);
  const id = (i, j) => (j % np) * nt + (i % nt);
  for (let j = 0; j < np; j++) {
    for (let i = 0; i < nt; i++) idx.push(id(i, j), id(i + 1, j + 1), id(i + 1, j), id(i, j), id(i, j + 1), id(i + 1, j + 1));
  }

  const outline = [], surface = [];
  const no = Math.max(4, Math.round(tubeL / opts.step));
  for (let k = 0; k < no; k++) outline.push(curveLine((t) => at(t * centre.L, (2 * Math.PI * k) / no), opts.sample, k));
  const ns = Math.max(3, Math.round(centre.L / opts.step));
  for (let k = 0; k < ns; k++) surface.push(curveLine((t) => at((k * centre.L) / ns, 2 * Math.PI * t), opts.sample, k));

  const positions = new Float32Array(pos);
  return { positions, indices: new Uint32Array(idx), families: { outline, surface }, creases: [], bbox: bboxOf(positions) };
}

// ---- entry ---------------------------------------------------------------------------------------

export function makeShape(kind, { size, puffed = false, puff = 0.5, step, sample, angle = 0 }) {
  if (!KINDS.includes(kind)) throw new Error(`unknown shape kind: ${kind}`);
  const cell = Math.min(step / 2, Math.min(...size) / 16);
  const opts = { step, sample, angle };
  if (kind === 'ring') return ring(size, opts, cell);
  const e = 2 + 8 * (1 - Math.min(Math.max(puff, 0), 1));
  return swept(kind, size, puffed, e, opts, cell);
}
