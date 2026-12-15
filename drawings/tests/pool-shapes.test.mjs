import test from 'node:test';
import assert from 'node:assert/strict';
import { isClosed, meshVolume } from '../pool/body.mjs';
import { makeShape, KINDS } from '../pool/shapes.mjs';

const OPTS = { step: 0.5, sample: 0.2, angle: 0 };
const sizeOf = (kind) => (kind === 'ring' ? [5, 1.2, 4] : [4, 3, 3.5]);
const VARIANTS = KINDS.flatMap((kind) => [false, true].map((puffed) => ({ kind, puffed })));
const label = ({ kind, puffed }) => `${puffed ? 'puffed' : 'plain'} ${kind}`;
const bodies = new Map(VARIANTS.map((v) => [label(v), makeShape(v.kind, { size: sizeOf(v.kind), puffed: v.puffed, ...OPTS })]));
const allLines = (b) => [...b.families.outline, ...b.families.surface, ...b.creases];
const samples = (line) => {
  const out = [];
  for (let i = 0; i < line.pts.length; i += 3) {
    out.push({ p: [line.pts[i], line.pts[i + 1], line.pts[i + 2]], n: [line.nrm[i], line.nrm[i + 1], line.nrm[i + 2]] });
  }
  return out;
};

// distance from point p to triangle abc (closest point by region, Ericson 5.1.5)
function pointTriangle(p, a, b, c) {
  const sub = (u, v) => [u[0] - v[0], u[1] - v[1], u[2] - v[2]];
  const dot = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
  const at = (o, u, s, w, t) => [o[0] + s * u[0] + t * w[0], o[1] + s * u[1] + t * w[1], o[2] + s * u[2] + t * w[2]];
  const ab = sub(b, a), ac = sub(c, a), ap = sub(p, a);
  const d1 = dot(ab, ap), d2 = dot(ac, ap);
  let q;
  if (d1 <= 0 && d2 <= 0) q = a;
  else {
    const bp = sub(p, b), d3 = dot(ab, bp), d4 = dot(ac, bp);
    const cp = sub(p, c), d5 = dot(ab, cp), d6 = dot(ac, cp);
    const vc = d1 * d4 - d3 * d2, vb = d5 * d2 - d1 * d6, va = d3 * d6 - d5 * d4;
    if (d3 >= 0 && d4 <= d3) q = b;
    else if (vc <= 0 && d1 >= 0 && d3 <= 0) q = at(a, ab, d1 / (d1 - d3), ac, 0);
    else if (d6 >= 0 && d5 <= d6) q = c;
    else if (vb <= 0 && d2 >= 0 && d6 <= 0) q = at(a, ab, 0, ac, d2 / (d2 - d6));
    else if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) {
      const w = (d4 - d3) / (d4 - d3 + (d5 - d6));
      q = [b[0] + w * (c[0] - b[0]), b[1] + w * (c[1] - b[1]), b[2] + w * (c[2] - b[2])];
    } else {
      const den = 1 / (va + vb + vc);
      q = at(a, ab, vb * den, ac, vc * den);
    }
  }
  return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
}

test('KINDS', () => {
  assert.deepEqual(KINDS, ['box', 'sphere', 'cylinder', 'cone', 'pyramid', 'ring']);
});

test('closed outward mesh, bbox equals size', () => {
  for (const v of VARIANTS) {
    const b = bodies.get(label(v)), size = sizeOf(v.kind);
    assert.ok(b.positions instanceof Float32Array && b.indices instanceof Uint32Array, label(v));
    assert.ok(isClosed(b.indices), `${label(v)} closed`);
    assert.ok(meshVolume(b.positions, b.indices) > 0, `${label(v)} volume`);
    for (let a = 0; a < 3; a++) {
      const ext = b.bbox.max[a] - b.bbox.min[a], mid = (b.bbox.max[a] + b.bbox.min[a]) / 2;
      assert.ok(Math.abs(ext - size[a]) <= 0.02 * size[a], `${label(v)} extent ${a}: ${ext}`);
      assert.ok(Math.abs(mid) <= 0.02 * size[a], `${label(v)} centre ${a}: ${mid}`);
    }
  }
});

test('families non-empty, unit outward normals, dense samples', () => {
  for (const v of VARIANTS) {
    const b = bodies.get(label(v));
    assert.ok(b.families.outline.length > 0, `${label(v)} outline`);
    assert.ok(b.families.surface.length > 0, `${label(v)} surface`);
    const [sx, sy, sz] = sizeOf(v.kind), rho = sy / 2, A = sx / 2 - rho, B = sz / 2 - rho;
    for (const line of allLines(b)) {
      assert.ok(Number.isInteger(line.k) && line.k >= 0);
      assert.equal(line.nrm.length, line.pts.length);
      assert.ok(line.pts.length >= 6);
      const s = samples(line);
      s.forEach(({ p, n }, i) => {
        assert.ok(Math.abs(Math.hypot(...n) - 1) < 1e-5, `${label(v)} unit normal`);
        if (v.kind === 'ring') {
          // p - rho·n lies on the centre ellipse
          const c = [p[0] - rho * n[0], p[1] - rho * n[1], p[2] - rho * n[2]];
          assert.ok(Math.abs(c[1]) < 1e-4 && Math.abs(Math.hypot(c[0] / A, c[2] / B) - 1) < 1e-3, `${label(v)} normal`);
        } else {
          assert.ok(n[0] * p[0] + n[1] * p[1] + n[2] * p[2] > 0, `${label(v)} outward at ${p}`);
        }
        if (i > 0) {
          const q = s[i - 1].p;
          assert.ok(Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]) <= OPTS.sample + 1e-6, `${label(v)} gap`);
        }
      });
    }
  }
});

test('hatch samples lie on the mesh', () => {
  for (const v of VARIANTS) {
    const b = bodies.get(label(v)), P = b.positions, I = b.indices;
    const tris = [];
    for (let t = 0; t < I.length; t += 3) tris.push([I[t], I[t + 1], I[t + 2]].map((i) => [P[3 * i], P[3 * i + 1], P[3 * i + 2]]));
    let worst = 0;
    for (const line of allLines(b)) {
      samples(line).forEach(({ p }, i) => {
        if (i % 3) return;
        let d = Infinity;
        for (const [a, c, e] of tris) d = Math.min(d, pointTriangle(p, a, c, e));
        worst = Math.max(worst, d);
      });
    }
    const limit = 0.02 * Math.min(...sizeOf(v.kind));
    assert.ok(worst < limit, `${label(v)} max distance ${worst} >= ${limit}`);
  }
});

test('plain box creases = 12 edges, puffed shapes have none', () => {
  assert.equal(bodies.get('plain box').creases.length, 12);
  assert.equal(bodies.get('plain pyramid').creases.length, 8);
  for (const kind of KINDS) assert.equal(bodies.get(`puffed ${kind}`).creases.length, 0, kind);
  assert.equal(bodies.get('plain sphere').creases.length, 0);
  assert.equal(bodies.get('plain ring').creases.length, 0);
});

test('puffed box volume lies between the plain box and the inscribed ellipsoid', () => {
  const [sx, sy, sz] = sizeOf('box');
  const b = bodies.get('puffed box'), vol = meshVolume(b.positions, b.indices);
  const box = sx * sy * sz, ellipsoid = (Math.PI / 6) * sx * sy * sz;
  assert.ok(vol > ellipsoid && vol < box, `volume ${vol} not in (${ellipsoid}, ${box})`);
  assert.ok(Math.abs(meshVolume(bodies.get('plain box').positions, bodies.get('plain box').indices) - box) < 1e-4);
});

test('box outline on a face', () => {
  const b = makeShape('box', { size: [4, 4, 4], puffed: false, step: 0.5, sample: 0.2 });
  const top = b.families.outline.filter((l) => samples(l).every(({ p }) => Math.abs(p[1] - 2) < 1e-6));
  const halves = top.map((l) => {
    const s = samples(l), h = Math.max(Math.abs(s[0].p[0]), Math.abs(s[0].p[2]));
    for (const { p, n } of s) {
      assert.ok(Math.abs(Math.max(Math.abs(p[0]), Math.abs(p[2])) - h) < 1e-5, 'square');
      assert.deepEqual([...n], [0, 1, 0]);
    }
    assert.ok(Math.hypot(s[0].p[0] - s.at(-1).p[0], s[0].p[2] - s.at(-1).p[2]) < 1e-6, 'closed');
    return { h, k: l.k };
  }).sort((p, q) => q.h - p.h);
  assert.equal(halves.length, 3);
  [1.5, 1.0, 0.5].forEach((h, k) => {
    assert.ok(Math.abs(halves[k].h - h) < 1e-5, `half-side ${halves[k].h}`);
    assert.equal(halves[k].k, k);
  });
});

test('box surface on a face: parallel lines at angle', () => {
  const b = makeShape('box', { size: [4, 4, 4], puffed: false, step: 0.5, sample: 0.2, angle: 0 });
  const top = b.families.surface.filter((l) => samples(l).every(({ p }) => Math.abs(p[1] - 2) < 1e-6));
  assert.equal(top.length, 7);
  const xs = top.map((l) => {
    for (const { p } of samples(l)) assert.ok(Math.abs(p[0] - l.pts[0]) < 1e-6);
    return l.pts[0];
  }).sort((p, q) => p - q);
  xs.forEach((x, i) => assert.ok(Math.abs(x - (-1.5 + 0.5 * i)) < 1e-6));
});

test('sphere outline rings lie in planes y = const', () => {
  for (const name of ['plain sphere', 'puffed sphere', 'puffed box']) {
    for (const l of bodies.get(name).families.outline) {
      for (const { p } of samples(l)) assert.ok(Math.abs(p[1] - l.pts[1]) <= 1e-6, name);
    }
  }
});

test('ring: torus with tube radius sy/2', () => {
  const b = bodies.get('plain ring');
  // surface family: circles around the tube, each at distance rho from a centre-ellipse point
  for (const l of b.families.surface) {
    const s = samples(l);
    const c = s.map(({ p, n }) => [p[0] - 0.6 * n[0], p[1] - 0.6 * n[1], p[2] - 0.6 * n[2]]);
    for (const q of c) assert.ok(Math.hypot(q[0] - c[0][0], q[1] - c[0][1], q[2] - c[0][2]) < 1e-4);
  }
  // outline family: constant tube angle -> constant y
  for (const l of b.families.outline) for (const { p } of samples(l)) assert.ok(Math.abs(p[1] - l.pts[1]) < 1e-6);
});
