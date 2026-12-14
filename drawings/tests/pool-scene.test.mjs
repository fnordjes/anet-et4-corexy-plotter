import test from 'node:test';
import assert from 'node:assert/strict';
import { DEFAULT_SCENE, mergeScene, sanitizeScene, LIMITS, sheetSize, penOf } from '../pool/scene.mjs';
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

test('mergeScene takes anything', () => {
  for (const v of [null, undefined, 3, 'x', [1, 2]]) assert.deepEqual(mergeScene(v), mergeScene({}));
});

test('sanitizeScene clamps to the input limits', () => {
  const raw = mergeScene({
    water: { rippleStep: 0, ringStep: -1, waves: 2.6, seed: 'x', amp: 99 },
    hatch: { spacing: 0, gap: NaN, minStroke: 50 },
    camera: { fov: 500, position: [0, 'a', 3] },
    sheet: { size: 'B5', orientation: 'sideways', margin: -3 },
    pens: [{ id: 'p1', name: 'a/b', color: 'red' }, { id: 'p2', name: '../..', color: '#00ff00' }],
    objects: [
      { id: 'g', type: 'glyph', char: 'A', size: 0, puff: { height: 0, radius: 99 }, x: 1, z: 'z', pen: 'nope' },
      { id: 's', type: 'shape', kind: 'box', size: [0, 300, 2], puff: 7, tilt: [90, -90], turn: 999, angle: -999, pen: 'p2' },
      { id: 'r', type: 'shape', kind: 'ring', size: [4, 9, 6] },
      { type: 'shape', kind: 'teapot', size: [1, 1, 1] },
      null,
    ],
  });
  const s = sanitizeScene(raw);
  assert.equal(raw.water.rippleStep, 0, 'the input is not changed');
  assert.equal(s.water.rippleStep, LIMITS['water.rippleStep'][0]);
  assert.equal(s.water.rippleStep, 0.2);
  assert.equal(s.water.ringStep, 0.2);
  assert.equal(s.water.waves, 3);
  assert.equal(s.water.seed, DEFAULT_SCENE.water.seed);
  assert.equal(s.water.amp, 2);
  assert.equal(s.hatch.spacing, 0.3);
  assert.equal(s.hatch.gap, DEFAULT_SCENE.hatch.gap);
  assert.equal(s.hatch.minStroke, 10);
  assert.equal(s.camera.fov, 80);
  assert.deepEqual(s.camera.position, [0, DEFAULT_SCENE.camera.position[1], 3]);
  assert.deepEqual([s.sheet.size, s.sheet.orientation, s.sheet.margin], ['A4', 'portrait', 0]);
  assert.deepEqual(s.pens.map((p) => [p.name, p.color]), [['ab', '#222222'], ['pen2', '#00ff00']]);
  assert.equal(s.objects.length, 3);
  const [g, b, r] = s.objects;
  assert.equal(g.size, 0.2);
  assert.deepEqual(g.puff, { height: 0.05, radius: 50 });
  assert.equal(g.z, 0);
  assert.equal(g.pen, 'p1');
  assert.deepEqual(b.size, [0.2, 200, 2]);
  assert.equal(b.puff, 1);
  assert.deepEqual(b.tilt, [45, -45]);
  assert.equal(b.turn, 360);
  assert.equal(b.angle, -180);
  assert.equal(b.pen, 'p2');
  assert.equal(r.size[1], 3.6, 'ring tube kept below the smaller of x and z');
  assert.deepEqual(sanitizeScene(s), s, 'idempotent');
  assert.deepEqual(sanitizeScene(mergeScene({})), mergeScene({}), 'the defaults are within the limits');
});
