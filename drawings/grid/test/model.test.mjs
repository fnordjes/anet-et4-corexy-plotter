import { test } from 'node:test';
import assert from 'node:assert/strict';
import { newDrawing, normalize, layout, toMm, snap, pathBetween, strokePath, inGrid, DEFAULT_PENS } from '../model.mjs';

const step1 = (path) => path.slice(1).every((p, k) => Math.max(Math.abs(p[0] - path[k][0]), Math.abs(p[1] - path[k][1])) === 1);

test('default layout: A4 portrait, 9 x 13 tiles of 20 mm, centred', () => {
  const L = layout(newDrawing());
  assert.equal(L.w, 210); assert.equal(L.h, 297);
  assert.equal(L.cols, 9); assert.equal(L.rows, 13);
  assert.ok(Math.abs(L.f - 20 / 6) < 1e-9);
  assert.equal(L.I, 54); assert.equal(L.J, 78);
  assert.equal(L.x0, 15); assert.equal(L.y0, 18.5);
});

test('A3 landscape swaps the sheet', () => {
  const d = newDrawing(); d.sheet = { size: 'A3', orient: 'landscape', margin: 15 };
  const L = layout(d);
  assert.equal(L.w, 420); assert.equal(L.h, 297);
});

test('a tile bigger than the sheet still gives one finite tile', () => {
  const d = newDrawing(); d.grid.tile = 500;
  const L = layout(d);
  assert.equal(L.cols, 1); assert.equal(L.rows, 1);
  for (const v of Object.values(L)) assert.ok(Number.isFinite(v), `${v}`);
});

test('pathBetween: diagonal first, then straight', () => {
  assert.deepEqual(pathBetween([0, 0], [3, 1]), [[0, 0], [1, 1], [2, 1], [3, 1]]);
  assert.deepEqual(pathBetween([2, 2], [2, 0]), [[2, 2], [2, 1], [2, 0]]);
  assert.deepEqual(pathBetween([1, 1], [1, 1]), [[1, 1]]);
});

test('strokePath makes single lattice moves, also over a repeated point', () => {
  const p = strokePath({ points: [[0, 0], [4, 2], [4, 2], [1, 5]] });
  assert.deepEqual(p[0], [0, 0]); assert.deepEqual(p.at(-1), [1, 5]);
  assert.ok(step1(p));
});

test('toMm and snap are inverse on the lattice; snap clamps', () => {
  const L = layout(newDrawing());
  assert.deepEqual(toMm(L, [0, 0]), [15, 18.5]);
  assert.deepEqual(snap(L, toMm(L, [7, 11])), [7, 11]);
  assert.deepEqual(snap(L, [1000, 1000]), [54, 78]);
  assert.deepEqual(snap(L, [-50, -50]), [0, 0]);
  assert.ok(inGrid(L, [54, 78])); assert.ok(!inGrid(L, [55, 0]));
});

test('normalize fills defaults and keeps strokes', () => {
  const d = normalize({ strokes: [{ points: [[0, 0], [1, 1]] }] });
  assert.equal(d.sheet.size, 'A4'); assert.equal(d.grid.n, 6);
  assert.equal(d.pens.length, DEFAULT_PENS.length);
  assert.equal(d.strokes.length, 1);
  assert.ok(d.strokes[0].id); assert.equal(d.strokes[0].pen, DEFAULT_PENS[0].id);
});

test('a tile bigger than the usable area shrinks to fit inside the margin', () => {
  for (const tile of [200, 300]) {
    const d = newDrawing(); d.grid.tile = tile;
    const L = layout(d);
    assert.ok(L.x0 >= 15 - 1e-9 && L.y0 >= 15 - 1e-9, `tile ${tile}: x0 ${L.x0} y0 ${L.y0}`);
    assert.ok(L.x0 + L.cols * L.tile <= 210 - 15 + 1e-9, `tile ${tile}: right edge`);
  }
});

test('normalize clamps sizes, drops broken points and doubled pen ids', () => {
  const d = normalize({
    grid: { tile: 0.01, n: 100000 }, sheet: { margin: 500 },
    pens: [{ id: 'a', colour: '#000' }, { id: 'a', colour: '#f00' }],
    strokes: [{ pen: 'a', points: [[0, 0], [3], [2, 'x'], [4, 4]] }],
  });
  assert.equal(d.grid.tile, 2); assert.equal(d.grid.n, 40); assert.equal(d.sheet.margin, 80);
  assert.equal(d.pens.length, 1);
  assert.deepEqual(d.strokes[0].points, [[0, 0], [4, 4]]);
  const L = layout(d);
  for (const v of Object.values(L)) assert.ok(Number.isFinite(v));
});
