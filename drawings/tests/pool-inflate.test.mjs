import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import opentype from 'opentype.js';
import { textGlyphs } from '../pool/glyphs.mjs';
import { isClosed, meshVolume } from '../pool/body.mjs';
import { inflateGlyph } from '../pool/inflate.mjs';

const buf = fs.readFileSync('C:/Windows/Fonts/ariblk.ttf');
const font = opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));

const OPTS = { height: 1.6, radius: 1.2, step: 0.5, sample: 0.2, angle: 0 };
const CELL = Math.min(OPTS.radius / 6, OPTS.step / 2);
const RECT = [{ outer: [[-5, -2], [5, -2], [5, 2], [-5, 2]], holes: [] }];
const O = textGlyphs(font, 'O', 10)[0].polygons;

const rect = inflateGlyph(RECT, OPTS);
const oBody = inflateGlyph(O, OPTS);

// y values where the vertical line through (x, z) meets the mesh
function rayHits(body, x, z) {
  const P = body.positions, I = body.indices, ys = [];
  for (let t = 0; t < I.length; t += 3) {
    const [a, b, c] = [I[t], I[t + 1], I[t + 2]].map((i) => [P[3 * i], P[3 * i + 1], P[3 * i + 2]]);
    const det = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2]);
    if (Math.abs(det) < 1e-12) continue;
    const u = ((x - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (z - a[2])) / det;
    const v = ((b[0] - a[0]) * (z - a[2]) - (x - a[0]) * (b[2] - a[2])) / det;
    if (u < -1e-9 || v < -1e-9 || u + v > 1 + 1e-9) continue;
    ys.push(a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1]));
  }
  return ys;
}

const allLines = (b) => [...b.families.outline, ...b.families.surface, ...b.creases];

test('closed outward mesh', () => {
  for (const b of [rect, oBody]) {
    assert.ok(b.positions instanceof Float32Array && b.indices instanceof Uint32Array);
    assert.ok(isClosed(b.indices));
    assert.ok(meshVolume(b.positions, b.indices) > 0);
    // no collapsed triangles (e.g. from repeated outline points)
    const P = b.positions, I = b.indices;
    for (let t = 0; t < I.length; t += 3) {
      const [a, c, d] = [I[t], I[t + 1], I[t + 2]].map((i) => [P[3 * i], P[3 * i + 2]]);
      assert.ok(Math.abs((c[0] - a[0]) * (d[1] - a[1]) - (c[1] - a[1]) * (d[0] - a[0])) > 1e-9);
    }
  }
});

test('height profile', () => {
  const ys = [];
  for (let i = 1; i < rect.positions.length; i += 3) ys.push(rect.positions[i]);
  assert.ok(Math.abs(Math.max(...ys) - 1.6) <= 0.02 * 1.6);
  assert.ok(Math.abs(Math.min(...ys) + 0.96) <= 0.02 * 0.96);
  assert.ok(Math.abs(rect.bbox.max[1] - 1.6) <= 0.02 * 1.6);
  const top = Math.max(...rayHits(rect, 0, 0));
  assert.ok(Math.abs(top - 1.6) < 1e-3, `top at centre ${top}`);
  // vertices on the outline are the seam
  const P = rect.positions;
  let seam = 0;
  for (let i = 0; i < P.length; i += 3) {
    if (Math.abs(Math.abs(P[i]) - 5) < 1e-6 || Math.abs(Math.abs(P[i + 2]) - 2) < 1e-6) {
      assert.equal(P[i + 1], 0);
      seam++;
    }
  }
  assert.ok(seam > 4);
  assert.ok(rect.creases.length === 1);
  for (const c of rect.creases) for (let i = 1; i < c.pts.length; i += 3) assert.equal(c.pts[i], 0);
});

test('hole stays open', () => {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of O[0].holes[0]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  assert.equal(rayHits(oBody, cx, -cy).length, 0);
  // but the ring itself is solid: a point inside the stroke is hit twice (top and bottom)
  const [ox] = O[0].outer.reduce((m, p) => (p[0] > m[0] ? p : m));
  assert.equal(rayHits(oBody, (ox + x1) / 2, -cy).length, 2);
  assert.equal(oBody.creases.length, 2);
});

test('outline family', () => {
  const lines = rect.families.outline;
  for (const k of [0, 1, 2]) {
    const ofK = lines.filter((l) => l.k === k);
    assert.ok(ofK.length >= 1, `line k=${k} exists`);
    for (const l of ofK) {
      for (let i = 0; i < l.pts.length; i += 3) {
        const d = Math.min(5 - Math.abs(l.pts[i]), 2 - Math.abs(l.pts[i + 2]));
        assert.ok(Math.abs(d - 0.5 * (k + 1)) <= CELL, `k=${k} d=${d}`);
      }
    }
  }
  for (const l of lines) {
    assert.equal(l.nrm.length, l.pts.length);
    for (let i = 0; i < l.nrm.length; i += 3) {
      const [x, y, z] = [l.nrm[i], l.nrm[i + 1], l.nrm[i + 2]];
      assert.ok(Math.abs(Math.hypot(x, y, z) - 1) < 1e-5);
      assert.ok(y > 0);
    }
  }
});

test('surface family', () => {
  const lines = rect.families.surface;
  assert.ok(lines.length > 0);
  const xs = lines.map((l) => {
    for (let i = 0; i < l.pts.length; i += 3) assert.ok(Math.abs(l.pts[i] - l.pts[0]) <= 1e-6);
    return l.pts[0];
  }).sort((a, b) => a - b);
  for (let i = 1; i < xs.length; i++) assert.ok(Math.abs(xs[i] - xs[i - 1] - 0.5) <= 1e-6);
  // k counted from one end
  const ks = lines.map((l) => l.k);
  assert.deepEqual(ks, xs.map((_, i) => i));
  // sections reach the seam and the plateau
  for (const l of lines) {
    assert.equal(l.pts[1], 0);
    assert.equal(l.pts[l.pts.length - 2], 0);
  }
});

test('samples are dense', () => {
  for (const b of [rect, oBody]) {
    for (const l of allLines(b)) {
      assert.ok(l.pts.length >= 6);
      for (let i = 3; i < l.pts.length; i += 3) {
        const d = Math.hypot(l.pts[i] - l.pts[i - 3], l.pts[i + 1] - l.pts[i - 2], l.pts[i + 2] - l.pts[i - 1]);
        assert.ok(d <= OPTS.sample + 1e-6, `gap ${d}`);
      }
    }
  }
});
