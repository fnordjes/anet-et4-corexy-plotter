// Whole scene -> hatched, hidden-line polylines per pen (sheet mm, y down).
import * as THREE from 'three';
import { sheetSize, penOf } from './scene.mjs';
import { makeWater } from './water.mjs';
import { textGlyphs } from './glyphs.mjs';
import { inflateGlyph } from './inflate.mjs';
import { makeShape } from './shapes.mjs';
import { poseObject } from './float.mjs';
import { lightVector, darkness, rankOf, THRESHOLD } from './density.mjs';
import { DepthIdBuffer } from './raster.mjs';

const PX_PER_MM = 10;
const SAMPLE_MM = 0.3; // projected sample spacing
const SIMPLIFY_MM = 0.05;
const JUMP_MM = 3; // consecutive samples further apart than this never join
const NEAR = 0.1;
const WATER_SEGMENTS = 360; // angular segments of the water grid around the camera

// ---- projection ----------------------------------------------------------------------------------

export function makeProjector(scene) {
  const sheet = sheetSize(scene.sheet);
  const { fov, position, target } = scene.camera;
  const camera = new THREE.PerspectiveCamera(fov, sheet.w / sheet.h, NEAR, 1e7);
  camera.position.set(position[0], position[1], position[2]);
  camera.up.set(0, 1, 0);
  camera.lookAt(target[0], target[1], target[2]);
  camera.updateMatrixWorld(true);
  camera.updateProjectionMatrix();
  const V = camera.matrixWorldInverse.elements, P = camera.projectionMatrix.elements;
  const tanV = Math.tan((fov * Math.PI) / 360);

  function project(p) {
    const x = p[0], y = p[1], z = p[2];
    const vx = V[0] * x + V[4] * y + V[8] * z + V[12];
    const vy = V[1] * x + V[5] * y + V[9] * z + V[13];
    const vz = V[2] * x + V[6] * y + V[10] * z + V[14];
    const depth = -vz;
    if (!(depth >= NEAR)) return null;
    const cx = P[0] * vx + P[4] * vy + P[8] * vz + P[12];
    const cy = P[1] * vx + P[5] * vy + P[9] * vz + P[13];
    return [((cx / depth + 1) / 2) * sheet.w, ((1 - cy / depth) / 2) * sheet.h, depth];
  }
  // sheet mm per world unit across the view at a given view depth
  const mmPerWorld = (depth) => sheet.h / (2 * Math.max(depth, NEAR) * tanV);
  return { project, pxPerMm: PX_PER_MM, sheet, camera, mmPerWorld };
}

// ---- small geometry helpers ------------------------------------------------------------------------

// floor to a 2^(1/16) grid: stable cache keys, never larger than asked
const quantize = (v) => 2 ** (Math.floor(Math.log2(v) * 16) / 16);

function resamplePolyline(pts, step) {
  const out = [];
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = pts[i], b = pts[i + 1];
    const n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) / step));
    for (let j = 0; j < n; j++) {
      const t = j / n;
      out.push([a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])]);
    }
  }
  if (pts.length) out.push(pts[pts.length - 1]);
  return out;
}

// Chains segments [u, v] (node keys) into node sequences; a closed chain repeats its first node.
function chainSegments(segs) {
  const adj = new Map();
  segs.forEach(([u, v], s) => {
    if (!adj.has(u)) adj.set(u, []);
    if (!adj.has(v)) adj.set(v, []);
    adj.get(u).push(s); adj.get(v).push(s);
  });
  const used = new Uint8Array(segs.length), chains = [];
  const walk = (node) => {
    const out = [];
    for (;;) {
      const s = adj.get(node).find((e) => !used[e]); // at a branch, continue along the first free segment
      if (s === undefined) break;
      used[s] = 1;
      node = segs[s][0] === node ? segs[s][1] : segs[s][0];
      out.push(node);
    }
    return out;
  };
  segs.forEach(([u, v], s) => {
    if (used[s]) return;
    used[s] = 1;
    const fwd = walk(v);
    const bwd = fwd.length && fwd[fwd.length - 1] === u ? [] : walk(u);
    chains.push([...bwd.reverse(), u, v, ...fwd]);
  });
  return chains;
}

// Mesh edges between a triangle facing the camera and one facing away, chained -> world polylines.
function silhouettes(P, I, cam) {
  const nt = I.length / 3, facing = new Int8Array(nt), nv = P.length / 3;
  for (let t = 0; t < nt; t++) {
    const a = 3 * I[3 * t], b = 3 * I[3 * t + 1], c = 3 * I[3 * t + 2];
    const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2];
    const vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    facing[t] = nx * (cam[0] - P[a]) + ny * (cam[1] - P[a + 1]) + nz * (cam[2] - P[a + 2]) > 0 ? 1 : -1;
  }
  const first = new Map(), segs = [];
  for (let t = 0; t < nt; t++) {
    for (let i = 0; i < 3; i++) {
      const u = I[3 * t + i], v = I[3 * t + ((i + 1) % 3)];
      const key = u < v ? u * nv + v : v * nv + u;
      const o = first.get(key);
      if (o === undefined) first.set(key, t);
      else if (facing[o] !== facing[t]) segs.push(u < v ? [u, v] : [v, u]);
    }
  }
  return chainSegments(segs).map((ch) => ch.map((v) => [P[3 * v], P[3 * v + 1], P[3 * v + 2]]));
}

// Waterline: marching triangles on f = y - height(x, z) over a world mesh, resampled at most `step` apart,
// every sample moved within its triangle's plane onto the true water surface (a straight chord across a big
// flat face would cut through the waves). -> flat Float64Array polylines (x,y,z,…).
export function waterline(P, I, water, step = Infinity) {
  const nv = P.length / 3, f = new Float64Array(nv);
  for (let v = 0; v < nv; v++) f[v] = P[3 * v + 1] - water.height(P[3 * v], P[3 * v + 2]);
  const point = new Map(), segs = [], segNormal = new Map();
  const pair = (a, b) => (a < b ? `${a},${b}` : `${b},${a}`);
  const cross = (u, v) => {
    const key = u < v ? u * nv + v : v * nv + u;
    if (!point.has(key)) {
      const t = f[u] / (f[u] - f[v]);
      point.set(key, [0, 1, 2].map((a) => P[3 * u + a] + t * (P[3 * v + a] - P[3 * u + a])));
    }
    return key;
  };
  for (let t = 0; t < I.length; t += 3) {
    const vs = [I[t], I[t + 1], I[t + 2]], up = vs.map((v) => f[v] >= 0);
    if (up[0] === up[1] && up[1] === up[2]) continue;
    const ks = [];
    for (let i = 0; i < 3; i++) if (up[i] !== up[(i + 1) % 3]) ks.push(cross(vs[i], vs[(i + 1) % 3]));
    if (ks[0] === ks[1]) continue;
    segs.push(ks);
    const [a, b, c] = vs.map((v) => [P[3 * v], P[3 * v + 1], P[3 * v + 2]]);
    const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], w = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
    n.reach = Math.max(Math.hypot(...u), Math.hypot(...w), Math.hypot(c[0] - b[0], c[1] - b[1], c[2] - b[2]));
    segNormal.set(pair(ks[0], ks[1]), n);
  }
  // move p within the plane with normal n (no further than the triangle's size) onto y = height(x, z)
  const onWater = (p, n) => {
    const reach = n.reach;
    const nl = Math.hypot(n[0], n[1], n[2]) || 1, ny = n[1] / nl;
    let d = [-ny * n[0] / nl, 1 - ny * ny, -ny * n[2] / nl]; // world up projected into the triangle's plane
    const dl = Math.hypot(d[0], d[1], d[2]);
    if (dl < 1e-6) return p;
    d = d.map((x) => x / dl);
    const q = [...p];
    let moved = 0;
    for (let it = 0; it < 4; it++) {
      const g = q[1] - water.height(q[0], q[2]), wn = water.normal(q[0], q[2]);
      const slope = d[1] + (wn[0] * d[0] + wn[2] * d[2]) / wn[1]; // d/dt of y - h along d
      if (!(Math.abs(slope) > 1e-6)) break;
      const t = -g / slope;
      if (Math.abs(moved + t) > reach) break;
      moved += t;
      for (let a = 0; a < 3; a++) q[a] += t * d[a];
    }
    return q;
  };
  return chainSegments(segs).map((ch) => {
    const out = [];
    for (let i = 0; i + 1 < ch.length; i++) {
      const a = point.get(ch[i]), b = point.get(ch[i + 1]), n = segNormal.get(pair(ch[i], ch[i + 1]));
      const m = Number.isFinite(step) ? Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) / step)) : 1;
      for (let j = 0; j < m; j++) {
        const t = j / m;
        out.push(...onWater([a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])], n));
      }
      if (i + 2 === ch.length) out.push(...onWater(b, n));
    }
    return Float64Array.from(out);
  });
}

// Douglas–Peucker on [x, y] points (segment distance), iterative.
function simplify(pts, tol) {
  const n = pts.length;
  if (n < 3) return pts;
  const keep = new Uint8Array(n);
  keep[0] = keep[n - 1] = 1;
  const stack = [[0, n - 1]];
  while (stack.length) {
    const [a, b] = stack.pop();
    const [ax, ay] = pts[a], ex = pts[b][0] - ax, ey = pts[b][1] - ay, ll = ex * ex + ey * ey;
    let best = -1, bi = -1;
    for (let i = a + 1; i < b; i++) {
      const px = pts[i][0] - ax, py = pts[i][1] - ay;
      const t = ll > 0 ? Math.max(0, Math.min(1, (px * ex + py * ey) / ll)) : 0;
      const d = Math.hypot(px - t * ex, py - t * ey);
      if (d > best) { best = d; bi = i; }
    }
    if (best > tol) { keep[bi] = 1; stack.push([a, bi], [bi, b]); }
  }
  return pts.filter((_, i) => keep[i]);
}

// Collects kept samples into strokes: splits at dropped samples, leaves the margin box, and big jumps.
function makeStroker(out, box, minStroke) {
  let cur = [];
  const flush = () => {
    if (cur.length >= 2) {
      const s = simplify(cur, SIMPLIFY_MM);
      let len = 0;
      for (let i = 1; i < s.length; i++) len += Math.hypot(s[i][0] - s[i - 1][0], s[i][1] - s[i - 1][1]);
      if (len >= minStroke) out.push(Float64Array.from(s.flat()));
    }
    cur = [];
  };
  return {
    add(p) {
      if (!p || p[0] < box.x0 || p[0] > box.x1 || p[1] < box.y0 || p[1] > box.y1) { flush(); return; }
      const last = cur[cur.length - 1];
      if (last && Math.hypot(p[0] - last[0], p[1] - last[1]) > JUMP_MM) flush();
      cur.push([p[0], p[1]]);
    },
    end: flush,
  };
}

// ---- the frame: bodies, poses and the depth/ID buffer ---------------------------------------------------

function buildBody(obj, step, sample, font, glyphCache) {
  if (obj.type === 'glyph') {
    const { height, radius } = obj.puff || {};
    if (!font || !(obj.size > 0) || !(height > 0) || !(radius > 0)) return null;
    const key = [obj.char, obj.size, height, radius, step, sample, obj.angle || 0].join('|');
    if (glyphCache && glyphCache.has(key)) return glyphCache.get(key);
    const g = textGlyphs(font, obj.char, obj.size)[0];
    const body = g ? inflateGlyph(g.polygons, { height, radius, step, sample, angle: obj.angle || 0 }) : null;
    if (glyphCache) glyphCache.set(key, body);
    return body;
  }
  if (!Array.isArray(obj.size) || !obj.size.every((s) => s > 0)) return null;
  return makeShape(obj.kind, { size: obj.size, puffed: obj.puffed, puff: obj.puff, step, sample, angle: obj.angle || 0 });
}

function buildItem(obj, id, frame, font, glyphCache) {
  const { scene, proj, water } = frame;
  const c = proj.project([obj.x, water.height(obj.x, obj.z), obj.z]);
  if (!c) return null; // behind the camera
  const ext = obj.type === 'glyph' ? obj.size : Math.max(...(obj.size || [0]));
  if (!(ext > 0)) return null;
  const mpw = proj.mmPerWorld(c[2]);
  const want = (mm) => (mm > 0 && Number.isFinite(mm / mpw) ? quantize(mm / mpw) : 0);
  // floors only guard against zero / non-finite values and absurd close-ups (an object over ~600 mm wide on
  // paper); below that the finest spacing on paper is exactly hatch.spacing (quantize only rounds down)
  const step = Math.max(want(scene.hatch.spacing), ext / 1000);
  const sample = Math.max(want(SAMPLE_MM), ext / 10000);
  const body = buildBody(obj, step, sample, font, glyphCache);
  if (!body || !body.positions.length || !body.indices.length) return null;

  const e = poseObject(obj, body.bbox, water, scene.water.follow).elements;
  const toWorld = (p) => [
    e[0] * p[0] + e[4] * p[1] + e[8] * p[2] + e[12],
    e[1] * p[0] + e[5] * p[1] + e[9] * p[2] + e[13],
    e[2] * p[0] + e[6] * p[1] + e[10] * p[2] + e[14],
  ];
  const normalToWorld = (n) => [
    e[0] * n[0] + e[4] * n[1] + e[8] * n[2],
    e[1] * n[0] + e[5] * n[1] + e[9] * n[2],
    e[2] * n[0] + e[6] * n[1] + e[10] * n[2],
  ];
  const L = body.positions, W = new Float64Array(L.length);
  for (let i = 0; i < L.length; i += 3) {
    const [x, y, z] = toWorld([L[i], L[i + 1], L[i + 2]]);
    W[i] = x; W[i + 1] = y; W[i + 2] = z;
  }
  const { min, max } = body.bbox;
  // own-surface depth tolerance: a fraction of the object's smallest extent (hatch samples may sit off the
  // coarse mesh, e.g. at the rim of an inflated letter); a few pixels are added per sample in `visibleAt`
  const tolBase = 0.1 * Math.min(max[0] - min[0], max[1] - min[1], max[2] - min[2]);
  return {
    obj, id, body, step, sample, toWorld, normalToWorld, tolBase,
    pen: (penOf(scene, obj.pen) || { id: obj.pen }).id,
    world: { positions: W },
  };
}

function drawMesh(buf, proj, P, I, id) {
  const n = P.length / 3, S = new Float64Array(P.length), ok = new Uint8Array(n);
  for (let v = 0; v < n; v++) {
    const s = proj.project([P[3 * v], P[3 * v + 1], P[3 * v + 2]]);
    if (!s) continue;
    ok[v] = 1;
    S[3 * v] = s[0] * PX_PER_MM; S[3 * v + 1] = s[1] * PX_PER_MM; S[3 * v + 2] = s[2];
  }
  for (let t = 0; t < I.length; t += 3) {
    const a = I[t], b = I[t + 1], c = I[t + 2];
    if (!ok[a] || !ok[b] || !ok[c]) continue;
    buf.drawTriangle(S[3 * a], S[3 * a + 1], S[3 * a + 2], S[3 * b], S[3 * b + 1], S[3 * b + 2],
      S[3 * c], S[3 * c + 1], S[3 * c + 2], id);
  }
}

// The water as a polar grid around the camera's ground point, rings geometrically spaced (square cells),
// out to 40 wave lengths.
function waterMesh(scene, water) {
  const [cx, , cz] = scene.camera.position;
  const R = 40 * Math.max(scene.water.length, 1e-3), N = WATER_SEGMENTS, q = 1 + (2 * Math.PI) / N;
  const rings = Math.ceil(Math.log(R / 0.25) / Math.log(q));
  const pos = [cx, water.height(cx, cz), cz], idx = [];
  for (let k = 0; k <= rings; k++) {
    const r = R * q ** (k - rings);
    for (let j = 0; j < N; j++) {
      const a = (2 * Math.PI * j) / N, x = cx + r * Math.cos(a), z = cz + r * Math.sin(a);
      pos.push(x, water.height(x, z), z);
    }
  }
  const at = (k, j) => 1 + k * N + (j % N);
  for (let j = 0; j < N; j++) idx.push(0, at(0, j), at(0, j + 1));
  for (let k = 0; k < rings; k++) {
    for (let j = 0; j < N; j++) idx.push(at(k, j), at(k + 1, j), at(k + 1, j + 1), at(k, j), at(k + 1, j + 1), at(k, j + 1));
  }
  return { positions: new Float64Array(pos), indices: new Uint32Array(idx) };
}

export function buildFrame(scene, { font, glyphCache } = {}) {
  const proj = makeProjector(scene);
  const water = makeWater(scene.water);
  const frame = {
    scene, proj, water, sheet: proj.sheet,
    L: lightVector(scene.light.azimuth, scene.light.elevation),
    gapPx: scene.hatch.gap * PX_PER_MM,
    items: [],
  };
  scene.objects.forEach((obj, i) => {
    const item = buildItem(obj, i + 1, frame, font, glyphCache);
    if (item) frame.items.push(item);
  });
  const buf = new DepthIdBuffer(Math.round(proj.sheet.w * PX_PER_MM), Math.round(proj.sheet.h * PX_PER_MM));
  const wm = waterMesh(scene, water);
  drawMesh(buf, proj, wm.positions, wm.indices, 0);
  for (const it of frame.items) drawMesh(buf, proj, it.world.positions, it.body.indices, it.id);
  buf.finish();
  frame.buf = buf;
  return frame;
}

// How far a point on the height field may lie behind the water mesh: a small base, plus the mesh's chord error
// (a·(k·cell)²/8 for the shortest wave length 0.6 · length) for the grid cell at its distance from the camera.
function waterTolerance(scene, p) {
  const ws = scene.water, A = Math.abs(ws.amp) * ws.waves, [cx, , cz] = scene.camera.position;
  const cell = Math.hypot(p[0] - cx, p[2] - cz) * ((2 * Math.PI) / WATER_SEGMENTS);
  const k = (2 * Math.PI) / (0.6 * Math.max(ws.length, 1e-3));
  return 0.05 + 0.1 * A + Math.min(2 * A, (A * (k * cell) ** 2) / 8);
}

// Projected sample [sx, sy, depth] when the world point p of `item` (or of the water, item = null) is visible
// and not in the gap of an object in front; otherwise null.
function visibleAt(frame, item, p) {
  const s = frame.proj.project(p);
  if (!s) return null;
  const x = s[0] * PX_PER_MM, y = s[1] * PX_PER_MM, id = item ? item.id : 0;
  const px = 3 / (frame.proj.mmPerWorld(s[2]) * PX_PER_MM); // three pixels in world units at this depth
  const tol = (item ? item.tolBase : waterTolerance(frame.scene, p)) + px;
  if (!frame.buf.visible(x, y, s[2], id, tol) || frame.buf.gapHidden(x, y, id, frame.gapPx)) return null;
  return s;
}

export function sampleVisible(frame, item, p) {
  return visibleAt(frame, item, p) !== null;
}

// ---- lines --------------------------------------------------------------------------------------------

// Screen-space occupancy at 0.1 mm: which line drew each cell. A sample is crowded when a different line was
// drawn within `radius` of it; lines drawn later give way, so dense hatch never merges into a solid fill where
// lines converge (poles, apexes, the inside of a ring) or run along an outline.
const OCC_CELL = 0.1;
function makeOccupancy() {
  const cells = new Map(), discs = new Map();
  const discOf = (radius) => {
    const R = Math.ceil(radius / OCC_CELL);
    if (!discs.has(R)) {
      const d = [];
      for (let a = -R; a <= R; a++) for (let b = -R; b <= R; b++) if (a * a + b * b <= R * R) d.push([a, b]);
      discs.set(R, d);
    }
    return discs.get(R);
  };
  const key = (i, j) => i * 100000 + j;
  return {
    crowded(s, line, radius) {
      const i = Math.floor(s[0] / OCC_CELL), j = Math.floor(s[1] / OCC_CELL);
      for (const [a, b] of discOf(radius)) {
        const o = cells.get(key(i + a, j + b));
        if (o !== undefined && o !== line) return true;
      }
      return false;
    },
    // marks the segment a -> b (a = null: the point b) as drawn by `line`
    stamp(a, b, line) {
      const q = a && Math.hypot(b[0] - a[0], b[1] - a[1]) <= JUMP_MM ? a : b;
      const n = Math.max(1, Math.ceil(Math.hypot(b[0] - q[0], b[1] - q[1]) / OCC_CELL));
      for (let t = 0; t <= n; t++) {
        cells.set(key(Math.floor((q[0] + ((b[0] - q[0]) * t) / n) / OCC_CELL),
          Math.floor((q[1] + ((b[1] - q[1]) * t) / n) / OCC_CELL)), line);
      }
    },
  };
}

function objectLines(frame, item, sk) {
  const { water, L, scene } = frame, cam = scene.camera.position, { body, obj } = item;
  const above = (p, eps = 1e-6) => p[1] >= water.height(p[0], p[2]) - eps;
  const occ = makeOccupancy(), hatchRadius = 0.75 * scene.hatch.spacing;
  // creases and silhouettes count as one line; the waterline gives way to them where it runs along them (it
  // meets a round silhouette at a tangent), close enough to still look joined where it crosses one
  const OUTLINE = -1, WATERLINE = -2, WATERLINE_RADIUS = 0.2;
  let prev = null;
  const draw = (s, line = OUTLINE) => { // an outline sample
    if (s && line === WATERLINE && occ.crowded(s, line, WATERLINE_RADIUS)) s = null;
    if (s) occ.stamp(prev, s, line);
    prev = s;
    sk.add(s);
  };
  const end = () => { prev = null; sk.end(); };

  if (obj.outline) {
    // creases; their visible points shield coinciding silhouette edges from being drawn twice
    const CELL = 0.25, drawn = new Set(), cellKey = (x, y) => Math.floor(x / CELL) * 1e5 + Math.floor(y / CELL);
    for (const line of body.creases) {
      for (let i = 0; i < line.pts.length; i += 3) {
        const p = item.toWorld([line.pts[i], line.pts[i + 1], line.pts[i + 2]]);
        const s = above(p) ? visibleAt(frame, item, p) : null;
        if (s) drawn.add(cellKey(s[0], s[1]));
        draw(s);
      }
      end();
    }
    const nearCrease = (s) => {
      const i = Math.floor(s[0] / CELL), j = Math.floor(s[1] / CELL);
      for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) if (drawn.has((i + a) * 1e5 + j + b)) return true;
      return false;
    };
    for (const pl of silhouettes(item.world.positions, body.indices, cam)) {
      for (const p of resamplePolyline(pl, item.sample)) {
        const s = above(p) ? visibleAt(frame, item, p) : null;
        draw(s && !nearCrease(s) ? s : null);
      }
      end();
    }
    // the waterline counts as visible where the surface just above it is (the water mesh is coarser than the
    // height field the line lies on)
    for (const wl of waterline(item.world.positions, body.indices, water, item.sample)) {
      for (let i = 0; i < wl.length; i += 3) {
        const p = [wl[i], wl[i + 1], wl[i + 2]], s = frame.proj.project(p);
        const lift = s ? 0.05 + 3 / (frame.proj.mmPerWorld(s[2]) * PX_PER_MM) : 0;
        draw(s && visibleAt(frame, item, [p[0], p[1] + lift, p[2]]) ? s : null, WATERLINE);
      }
      end();
    }
  }

  // hatch, the widest-spaced lines (rank 2) first: they stay where lines converge
  const family = body.families[obj.hatch === 'surface' ? 'surface' : 'outline'] || [];
  const order = family.map((line, i) => i).sort((a, b) => rankOf(family[b].k) - rankOf(family[a].k) || a - b);
  for (const li of order) {
    const line = family[li], thr = THRESHOLD[rankOf(line.k)];
    for (let i = 0; i < line.pts.length; i += 3) {
      const p = item.toWorld([line.pts[i], line.pts[i + 1], line.pts[i + 2]]);
      const n = item.normalToWorld([line.nrm[i], line.nrm[i + 1], line.nrm[i + 2]]);
      const v = [cam[0] - p[0], cam[1] - p[1], cam[2] - p[2]];
      const facing = n[0] * v[0] + n[1] * v[1] + n[2] * v[2] >= -0.05 * Math.hypot(v[0], v[1], v[2]);
      let s = above(p) && facing && darkness(n, L) >= thr ? visibleAt(frame, item, p) : null;
      if (s && occ.crowded(s, li, hatchRadius)) s = null;
      if (s) occ.stamp(prev, s, li);
      prev = s;
      sk.add(s);
    }
    end();
  }
}

// Water samples along a curve point(t), t in [t0, t1], stepped so that projected samples are <= 0.3 mm apart.
// Samples where the camera looks along the water (behind a crest seen edge-on) are dropped: there the curve's
// projection would run along the crest's outline, where its neighbours do too, and pile up into a thick band.
// The curves of one family share an occupancy grid (drawn near to far): a sample within half the hatch
// spacing of an earlier curve is dropped as well.
const GRAZING = 0.1; // minimum cosine between the water normal and the direction to the camera
function waterCurve(frame, sk, point, t0, t1, worldPerT, occ, line) {
  const radius = 0.5 * frame.scene.hatch.spacing;
  let prev = null;
  const { proj, water } = frame, cam = frame.scene.camera.position, MAX = 200000;
  const grazing = (p) => {
    const n = water.normal(p[0], p[2]), v = [cam[0] - p[0], cam[1] - p[1], cam[2] - p[2]];
    return n[0] * v[0] + n[1] * v[1] + n[2] * v[2] < GRAZING * Math.hypot(v[0], v[1], v[2]);
  };
  let t = t0;
  for (let n = 0; n < MAX; n++) {
    const p = point(Math.min(t, t1));
    const s = proj.project(p);
    let v = s && !grazing(p) ? visibleAt(frame, null, p) : null;
    if (v && occ.crowded(v, line, radius)) v = null;
    if (v) occ.stamp(prev, v, line);
    prev = v;
    sk.add(v);
    if (t >= t1) break;
    const depth = s ? s[2] : 0;
    t += Math.max((0.95 * SAMPLE_MM) / proj.mmPerWorld(depth) / worldPerT, 1e-9);
  }
  sk.end();
}

// Sections of the height field at constant distance along the camera's horizontal forward direction.
function rippleLines(frame, sk) {
  const { scene, proj, water } = frame, ws = scene.water, cam = scene.camera.position, tgt = scene.camera.target;
  const step = ws.rippleStep;
  if (!(step > 0)) return;
  let fx = tgt[0] - cam[0], fz = tgt[2] - cam[2];
  if (Math.hypot(fx, fz) < 1e-9) { const e = proj.camera.matrixWorld.elements; fx = e[4]; fz = e[6]; }
  const fl = Math.hypot(fx, fz) || 1;
  fx /= fl; fz /= fl;
  const rx = -fz, rz = fx;
  const R = 40 * ws.length, A = Math.abs(ws.amp) * ws.waves;
  const cam3 = proj.camera;
  const frustum = new THREE.Frustum().setFromProjectionMatrix(
    new THREE.Matrix4().multiplyMatrices(cam3.projectionMatrix, cam3.matrixWorldInverse));
  const point = (d, s) => {
    const x = cam[0] + d * fx + s * rx, z = cam[2] + d * fz + s * rz;
    return [x, water.height(x, z), z];
  };
  const nMax = Math.floor(R / step), occ = makeOccupancy();
  for (let i = -nMax; i <= nMax; i++) {
    const d = i * step;
    // the part of the section inside the view frustum (water within +-A of y = 0)
    let s0 = -R, s1 = R;
    const c0 = [cam[0] + d * fx, 0, cam[2] + d * fz];
    for (const pl of frustum.planes) {
      const n = pl.normal, a = n.x * rx + n.z * rz;
      const b = n.x * c0[0] + n.z * c0[2] + pl.constant + A * Math.abs(n.y);
      if (Math.abs(a) < 1e-12) { if (b < 0) s1 = -Infinity; continue; }
      if (a > 0) s0 = Math.max(s0, -b / a); else s1 = Math.min(s1, -b / a);
    }
    if (!(s0 < s1)) continue;
    // too crowded towards the horizon: closer than the finest hatch spacing to the next section, measured on the
    // mean water plane (on the waves it would skip sections at random)
    const flat = (dd, s) => [cam[0] + dd * fx + s * rx, 0, cam[2] + dd * fz + s * rz];
    const sm = (s0 + s1) / 2, pa = proj.project(flat(d, sm)), pb = proj.project(flat(d + step, sm));
    if (pa && pb && Math.hypot(pb[0] - pa[0], pb[1] - pa[1]) < scene.hatch.spacing) continue;
    waterCurve(frame, sk, (s) => point(d, s), s0, s1, 1, occ, i);
  }
}

function ringLines(frame, sk) {
  const { scene, water } = frame, ws = scene.water;
  if (!(ws.rings > 0) || !(ws.ringStep > 0)) return;
  for (const item of frame.items) {
    const { x, z } = item.obj;
    let foot = -1;
    for (const wl of waterline(item.world.positions, item.body.indices, water)) {
      for (let i = 0; i < wl.length; i += 3) foot = Math.max(foot, Math.hypot(wl[i] - x, wl[i + 2] - z));
    }
    if (foot < 0) continue; // not in the water
    const occ = makeOccupancy(); // the rings of one object
    for (let i = 1; i <= ws.rings; i++) {
      const r = foot + i * ws.ringStep;
      const point = (a) => { const px = x + r * Math.cos(a), pz = z + r * Math.sin(a); return [px, water.height(px, pz), pz]; };
      waterCurve(frame, sk, point, 0, 2 * Math.PI, r, occ, i);
    }
  }
}

export function renderScene(scene, { font, glyphCache } = {}) {
  const frame = buildFrame(scene, { font, glyphCache });
  const { sheet } = frame, m = scene.sheet.margin;
  const box = { x0: m, y0: m, x1: sheet.w - m, y1: sheet.h - m };
  const pens = {};
  for (const p of scene.pens) pens[p.id] = [];
  const strokers = new Map();
  const strokerFor = (penId) => {
    if (!strokers.has(penId)) {
      if (!pens[penId]) pens[penId] = [];
      strokers.set(penId, makeStroker(pens[penId], box, scene.hatch.minStroke));
    }
    return strokers.get(penId);
  };
  for (const item of frame.items) objectLines(frame, item, strokerFor(item.pen));
  const waterPen = (penOf(scene, scene.water.pen) || { id: scene.water.pen }).id;
  if (scene.water.ripples) rippleLines(frame, strokerFor(waterPen));
  ringLines(frame, strokerFor(waterPen));
  return { sheet: { w: sheet.w, h: sheet.h }, pens };
}
