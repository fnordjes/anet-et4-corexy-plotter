import test from 'node:test';
import assert from 'node:assert/strict';
import { DEFAULT_SCENE, mergeScene, sheetSize, penOf } from '../pool/scene.mjs';
import { makeWater } from '../pool/water.mjs';

test('mergeScene keeps defaults', () => {
  assert.equal(mergeScene({}).hatch.gap, 1.8);
  const m = mergeScene({ water: { amp: 2 } });
  assert.equal(m.water.seed, 1);
  assert.equal(m.water.amp, 2);
  assert.equal(mergeScene({ objects: [{ id: 'a' }] }).objects.length, 1);
  m.pens.push({ id: 'x' });
  m.hatch.gap = 99;
  assert.equal(DEFAULT_SCENE.pens.length, 1);
  assert.equal(DEFAULT_SCENE.hatch.gap, 1.8);
  assert.equal(DEFAULT_SCENE.water.amp, 0.5);
  assert.equal(DEFAULT_SCENE.objects.length, 0);
});

test('mergeScene replaces pens', () => {
  const m = mergeScene({ pens: [{ id: 'a', name: 'a', color: '#fff' }, { id: 'b', name: 'b', color: '#000' }] });
  assert.equal(m.pens.length, 2);
  assert.equal(penOf(m, 'b').color, '#000');
  assert.equal(penOf(m, 'zzz').id, 'a');
});

test('sheetSize', () => {
  assert.deepEqual(sheetSize({ size: 'A4', orientation: 'portrait' }), { w: 210, h: 297 });
  assert.deepEqual(sheetSize({ size: 'A3', orientation: 'landscape' }), { w: 420, h: 297 });
});

test('water is deterministic and bounded', () => {
  const base = DEFAULT_SCENE.water;
  const a = makeWater(base), b = makeWater({ ...base });
  assert.equal(a.height(3.1, -7.2), b.height(3.1, -7.2));
  assert.notEqual(makeWater({ ...base, seed: 2 }).height(3.1, -7.2), a.height(3.1, -7.2));
  for (let i = 0; i < 50; i++) for (let j = 0; j < 50; j++) {
    assert.ok(Math.abs(a.height(i - 25, j - 25)) <= base.waves * base.amp + 1e-9);
  }
});

test('water normal matches the slope', () => {
  const w = makeWater({ ...DEFAULT_SCENE.water, seed: 7 });
  const e = 1e-4;
  for (let i = 0; i < 20; i++) {
    const x = Math.sin(i * 12.9) * 20, z = Math.cos(i * 7.7) * 20;
    const dx = (w.height(x + e, z) - w.height(x - e, z)) / (2 * e);
    const dz = (w.height(x, z + e) - w.height(x, z - e)) / (2 * e);
    const l = Math.hypot(dx, 1, dz);
    const n = w.normal(x, z);
    const want = [-dx / l, 1 / l, -dz / l];
    for (let k = 0; k < 3; k++) assert.ok(Math.abs(n[k] - want[k]) < 1e-3);
    assert.ok(n[1] > 0);
  }
  assert.deepEqual(makeWater({ ...DEFAULT_SCENE.water, amp: 0 }).normal(1, 2), [0, 1, 0]);
});
