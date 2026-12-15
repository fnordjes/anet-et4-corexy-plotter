import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { makeWater } from '../pool/water.mjs';
import { poseObject } from '../pool/float.mjs';
import { lightVector, darkness, rankOf, THRESHOLD } from '../pool/density.mjs';

const near = (a, b, e = 1e-3) => assert.ok(Math.abs(a - b) < e, `${a} vs ${b}`);
const BB = { min: [-1, 0, -1], max: [1, 1, 1] };

test('flat water', () => {
  const water = { seed: 1, waves: 3, amp: 0, length: 16, dir: 0 };
  // draft: how deep the lowest point (bbox.min y) sits below the water; negative lifts it out
  const m = poseObject({ x: 3, z: -2, turn: 90, tilt: [0, 0], draft: -1 }, BB, makeWater(water), 1);
  const o = new THREE.Vector3(0, 0, 0).applyMatrix4(m);
  const p = new THREE.Vector3(1, 0, 0).applyMatrix4(m);
  [o.x, o.y, o.z].forEach((v, i) => near(v, [3, 1, -2][i]));
  [p.x, p.y, p.z].forEach((v, i) => near(v, [3, 1, -3][i]));
  const BOX = { min: [-2, -2, -2], max: [2, 2, 2] };
  const m2 = poseObject({ x: 0, z: 0, turn: 0, tilt: [0, 0], draft: 1.5 }, BOX, makeWater(water), 1);
  near(new THREE.Vector3(0, -2, 0).applyMatrix4(m2).y, -1.5);
  near(new THREE.Vector3(0, 0, 0).applyMatrix4(m2).y, 0.5);
  // the old field is ignored
  const m3 = poseObject({ x: 0, z: 0, turn: 0, tilt: [0, 0], float: 9 }, BOX, makeWater(water), 1);
  near(new THREE.Vector3(0, -2, 0).applyMatrix4(m3).y, 0);
});

test('follows the slope', () => {
  const water = { seed: 3, waves: 1, amp: 1, length: 8, dir: 20 };
  const w = makeWater(water);
  const obj = { x: 1, z: 2, turn: 0, tilt: [0, 0], draft: 0 };
  const up = (f) => new THREE.Vector3(0, 1, 0).transformDirection(poseObject(obj, BB, w, f));
  const u0 = up(0);
  [u0.x, u0.y, u0.z].forEach((v, i) => near(v, [0, 1, 0][i]));
  // footprint is 2x2 here; compute the averaged normal the same way
  const avg = new THREE.Vector3();
  for (const cx of [-1, 0, 1]) for (const cz of [-1, 0, 1]) avg.add(new THREE.Vector3(...w.normal(1 + cx, 2 + cz)));
  avg.normalize();
  assert.ok(avg.y < 0.999, 'test water must slope');
  const u1 = up(1);
  [u1.x, u1.y, u1.z].forEach((v, i) => near(v, avg.toArray()[i]));
});

test('density', () => {
  const L = lightVector(30, 40);
  near(Math.hypot(...L), 1);
  near(darkness(L, L), 0);
  near(darkness(L.map(v => -v), L), 1);
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6, 7].map(rankOf), [2, 0, 1, 0, 2, 0, 1, 0]);
  const surv = d => [0, 1, 2, 3, 4, 5, 6, 7].filter(k => d >= THRESHOLD[rankOf(k)]);
  assert.deepEqual(surv(0.7), [0, 1, 2, 3, 4, 5, 6, 7]);
  assert.deepEqual(surv(0.5), [0, 2, 4, 6]);
  assert.deepEqual(surv(0.25), [0, 4]);
  assert.deepEqual(surv(0.1), [0, 4]);
  assert.deepEqual(surv(0.01), []);
});

test('hatch survival by light: lit tops get the widest spacing, only the highlight none', () => {
  const L = lightVector(135, 45);
  // a unit normal at angle t from the light direction (rotated in the plane of L and y)
  const perp = [-L[0] * L[1], 1 - L[1] * L[1], -L[2] * L[1]], pl = Math.hypot(...perp);
  const normalAt = (dot) => { const s = Math.sqrt(1 - dot * dot); return L.map((v, i) => dot * v + s * perp[i] / pl); };
  const kept = (dot) => [0, 1, 2, 3].filter((k) => darkness(normalAt(dot), L) >= THRESHOLD[rankOf(k)]).length;
  assert.equal(kept(0.95), 0, 'highlight');
  assert.equal(kept(0.75), 1, 'lit: every 4th line (4 x spacing)');
  assert.equal(kept(0.45), 2, 'half light: every 2nd line');
  assert.equal(kept(0.2), 4, 'shadow: all lines');
  assert.equal(kept(-0.5), 4);
  // the up-facing top of a letter under the default light is lit, not in the highlight
  const top = darkness([0, 1, 0], L);
  assert.ok(top >= THRESHOLD[2] && top < THRESHOLD[1], `top darkness ${top}`);
});
