import { test } from 'node:test';
import assert from 'node:assert/strict';
import { newDrawing, layout, inGrid } from '../model.mjs';
import { randomStroke, DEFAULT_RANDOM } from '../random.mjs';

const L = layout(newDrawing());
const moves = (p) => p.slice(1).map((q, k) => [q[0] - p[k][0], q[1] - p[k][1]]);

test('same seed gives the same stroke, another seed another one', () => {
  const a = randomStroke(L, { ...DEFAULT_RANDOM, seed: 1 });
  assert.deepEqual(randomStroke(L, { ...DEFAULT_RANDOM, seed: 1 }), a);
  assert.notDeepEqual(randomStroke(L, { ...DEFAULT_RANDOM, seed: 2 }), a);
});

test('stays on the lattice inside the grid, one move per step', () => {
  for (let seed = 1; seed <= 20; seed++) {
    const p = randomStroke(L, { ...DEFAULT_RANDOM, seed });
    assert.ok(p.length > 1);
    for (const q of p) assert.ok(inGrid(L, q), `seed ${seed}: ${q}`);
    for (const [di, dj] of moves(p)) assert.equal(Math.max(Math.abs(di), Math.abs(dj)), 1);
  }
});

test('visits the tiles it is asked to', () => {
  const p = randomStroke(L, { ...DEFAULT_RANDOM, tiles: 8, seed: 3 });
  const tiles = new Set(p.filter(([i, j]) => i % L.n && j % L.n).map(([i, j]) => `${Math.floor(i / L.n)},${Math.floor(j / L.n)}`));
  assert.ok(tiles.size >= 6, `${tiles.size} tiles`);
});

test('a 1 x 1 grid with many tiles asked terminates', () => {
  const d = newDrawing(); d.grid.tile = 500;
  const L1 = layout(d);
  const p = randomStroke(L1, { ...DEFAULT_RANDOM, tiles: 20, seed: 5 });
  assert.ok(p.length > 1);
  for (const q of p) assert.ok(inGrid(L1, q));
});

test('horizontal only: most moves are horizontal', () => {
  const m = moves(randomStroke(L, { ...DEFAULT_RANDOM, dirs: ['h'], seed: 4 }));
  const h = m.filter(([, dj]) => dj === 0).length;
  assert.ok(h / m.length >= 0.7, `${h}/${m.length}`);
});

test('broken saved params do not hang or throw', () => {
  for (const bad of [{ steps: [0] }, { steps: null }, { dirs: ['x'] }, { tiles: 'many' }, { fillMin: 2, fillMax: -1 }]) {
    const p = randomStroke(L, { ...DEFAULT_RANDOM, ...bad, seed: 7 });
    assert.ok(p.length > 1, JSON.stringify(bad));
    for (const q of p) assert.ok(inGrid(L, q));
  }
});
