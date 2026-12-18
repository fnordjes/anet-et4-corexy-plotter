import { test } from 'node:test';
import assert from 'node:assert/strict';
import { newDrawing, layout } from '../model.mjs';
import { penPolylines, exportFiles } from '../export.mjs';

const drawing = (strokes) => { const d = newDrawing(); d.strokes = strokes; return d; };
const len = (lines) => lines.reduce((s, l) => s + l.slice(1).reduce((t, q, k) => t + Math.hypot(q[0] - l[k][0], q[1] - l[k][1]), 0), 0);

test('the same edges twice in one pen are exported once', () => {
  const d = drawing([
    { id: 'a', pen: 'teal', points: [[0, 0], [3, 0]] },
    { id: 'b', pen: 'teal', points: [[3, 0], [0, 0]] },
  ]);
  const { lines } = penPolylines(d, 'teal');
  assert.equal(len(lines), 3);
});

test('a diagonal and straight union keeps its length', () => {
  const d = drawing([
    { id: 'a', pen: 'teal', points: [[0, 0], [2, 2]] },
    { id: 'b', pen: 'teal', points: [[1, 1], [2, 2], [4, 2]] },
  ]);
  assert.ok(Math.abs(len(penPolylines(d, 'teal').lines) - (2 * Math.SQRT2 + 2)) < 1e-9);
});

test('the same edge in two pens is kept in both', () => {
  const d = drawing([
    { id: 'a', pen: 'teal', points: [[0, 0], [2, 0]] },
    { id: 'b', pen: 'black', points: [[0, 0], [2, 0]] },
  ]);
  assert.equal(len(penPolylines(d, 'teal').lines), 2);
  assert.equal(len(penPolylines(d, 'black').lines), 2);
});

test('a single-point stroke exports nothing', () => {
  const d = drawing([{ id: 'a', pen: 'teal', points: [[5, 5]] }]);
  assert.equal(penPolylines(d, 'teal').lines.length, 0);
  assert.equal(exportFiles(d, 'x').files.filter((f) => /-\d+-/.test(f.filename)).length, 0);
});

test('strokes beyond a shrunk grid are clipped and counted', () => {
  const d = drawing([
    { id: 'a', pen: 'teal', points: [[50, 0], [60, 0]] },   // I = 54: 4 edges inside, 6 outside
    { id: 'b', pen: 'teal', points: [[0, 0], [1, 0]] },
  ]);
  const { lines, clipped } = penPolylines(d, 'teal');
  assert.equal(clipped, 1);
  assert.equal(len(lines), 5);
});

test('an L-shaped stroke chains into one polyline', () => {
  const d = drawing([{ id: 'a', pen: 'teal', points: [[0, 0], [2, 0], [2, 2]] }]);
  assert.equal(penPolylines(d, 'teal').lines.length, 1);
});

test('exportFiles: one file per pen with lines, numbered by pen order, plus a preview', () => {
  const d = drawing([
    { id: 'a', pen: 'teal', points: [[0, 0], [54, 78]] },
    { id: 'b', pen: 'black', points: [[0, 78], [54, 78]] },
  ]);
  const { files, clipped } = exportFiles(d, 'x');
  assert.equal(clipped, 0);
  assert.deepEqual(files.map((f) => f.filename), ['x-1-teal.svg', 'x-6-black.svg', 'x-preview.svg']);
  const teal = files[0].text;
  assert.match(teal, /stroke="#1aa3a3"/);
  assert.match(teal, /viewBox="0 0 210 297"/);
  const L = layout(d);
  const nums = [...teal.matchAll(/(-?[\d.]+),(-?[\d.]+)/g)].map((m) => [Number(m[1]), Number(m[2])]);
  assert.ok(nums.length > 0);
  for (const [x, y] of nums) {
    assert.ok(x >= L.x0 - 0.01 && x <= L.x0 + L.cols * L.tile + 0.01, `${x}`);
    assert.ok(y >= L.y0 - 0.01 && y <= L.y0 + L.rows * L.tile + 0.01, `${y}`);
  }
  assert.match(files[2].text, /<metadata>/);
});
