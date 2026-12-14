import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import opentype from 'opentype.js';
import { textGlyphs, ringsToPolygons } from '../pool/glyphs.mjs';

const buf = fs.readFileSync('C:/Windows/Fonts/ariblk.ttf');
const font = opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));

const area = (r) => { let a = 0; for (let i = 0; i < r.length; i++) { const p = r[i], q = r[(i + 1) % r.length]; a += p[0] * q[1] - q[0] * p[1]; } return a / 2; };
const counts = (g) => ({
  outers: g.reduce((n, x) => n + x.polygons.length, 0),
  holes: g.reduce((n, x) => n + x.polygons.reduce((m, p) => m + p.holes.length, 0), 0),
});

test('O has one outer and one hole', () => {
  assert.deepEqual(counts(textGlyphs(font, 'O', 10)), { outers: 1, holes: 1 });
});
test('B has one outer and two holes', () => {
  assert.deepEqual(counts(textGlyphs(font, 'B', 10)), { outers: 1, holes: 2 });
});
test('i has two outers and no holes', () => {
  assert.deepEqual(counts(textGlyphs(font, 'i', 10)), { outers: 2, holes: 0 });
});
test('% has two holes in total', () => {
  assert.equal(counts(textGlyphs(font, '%', 10)).holes, 2);
});
test('holes by nesting not winding', () => {
  const sq = (s) => [[-s, -s], [s, -s], [s, s], [-s, s]];
  for (const flip of [false, true]) {
    const f = (r) => (flip ? r.slice().reverse() : r);
    const polys = ringsToPolygons([f(sq(2)), f(sq(1))]);
    assert.equal(polys.length, 1);
    assert.equal(polys[0].holes.length, 1);
    assert.ok(area(polys[0].outer) > 0);
    assert.ok(area(polys[0].holes[0]) < 0);
  }
});
test('spaces advance but make no glyph', () => {
  const g = textGlyphs(font, 'A A', 10);
  assert.equal(g.length, 2);
  const adv = font.charToGlyph('A').advanceWidth * 10 / font.unitsPerEm;
  assert.ok(g[1].origin[0] - g[0].origin[0] > adv);
  assert.deepEqual(textGlyphs(font, '\u0378', 10), []);
});
test('size scales', () => {
  const h = (s) => {
    const ys = textGlyphs(font, 'H', s)[0].polygons.flatMap((p) => p.outer.map((q) => q[1]));
    return Math.max(...ys) - Math.min(...ys);
  };
  assert.ok(Math.abs(h(20) / h(10) - 2) < 0.02);
});
