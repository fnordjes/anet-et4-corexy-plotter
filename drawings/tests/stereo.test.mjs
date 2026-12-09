// Stereo cameras: parallel axes, shifted frustum, zero parallax at the focus depth, no vertical parallax.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'fs';
import { createRequire } from 'module';
import * as THREE from 'three';
import * as K from '../shapes-core.mjs';
import { scenes, render, noMeta } from './helpers.mjs';
const CLIP = createRequire(import.meta.url)('clipper-lib');
const V = THREE.Vector3;
const stereo = (sc, st) => ({ ...K.clone(sc), stereo: { on: true, eye: 0.5, focus: 0, ...st } });
const camDist = sc => new V().fromArray(sc.camera.position).distanceTo(new V().fromArray(sc.camera.target));
const ndc = (cam, p) => p.clone().project(cam);
const onAxis = (sc, d) => { const p = new V().fromArray(sc.camera.position), t = new V().fromArray(sc.camera.target);
  return p.clone().addScaledVector(t.sub(p).normalize(), d); };

test('mono unchanged with stereo switched on but no eye given', () => {
  for (const [name, sc] of Object.entries(scenes()))
    assert.equal(noMeta(render(stereo(sc))), noMeta(fs.readFileSync(new URL(`golden/mono-${name}.svg`, import.meta.url), 'utf8')), name);
});

test('eye 0 is the mono camera', () => {
  const sc = stereo(scenes().default), c = K.stereoCamera(THREE, sc, 0), p = onAxis(sc, 3).add(new V(1, 2, 0));
  const m = new THREE.PerspectiveCamera(sc.camera.fov, sc.output.width / sc.output.height, 0.05, 1e5);
  m.position.fromArray(sc.camera.position); m.lookAt(new V().fromArray(sc.camera.target)); m.updateMatrixWorld(true); m.updateProjectionMatrix();
  assert.deepEqual(ndc(c, p).toArray(), ndc(m, p).toArray());
});

test('zero parallax at focus, no vertical parallax anywhere', () => {
  const sc = stereo(scenes().default, { focus: 0 }), L = K.stereoCamera(THREE, sc, -1), R = K.stereoCamera(THREE, sc, 1);
  const f = ndc(L, onAxis(sc, camDist(sc))).x - ndc(R, onAxis(sc, camDist(sc))).x;
  assert.ok(Math.abs(f) < 2e-6, `parallax at focus ${f}`);
  for (const p of [new V(1, 2, 3), new V(-3, 0.5, -2), new V(2, -1, 4)]) assert.ok(Math.abs(ndc(L, p).y - ndc(R, p).y) < 1e-9);
});

test('explicit focus moves the zero-parallax plane', () => {
  const sc = stereo(scenes().default, { focus: 7 }), L = K.stereoCamera(THREE, sc, -1), R = K.stereoCamera(THREE, sc, 1);
  assert.ok(Math.abs(ndc(L, onAxis(sc, 7)).x - ndc(R, onAxis(sc, 7)).x) < 2e-6);
});

test('near is crossed, far is uncrossed', () => {
  const sc = stereo(scenes().default), L = K.stereoCamera(THREE, sc, -1), R = K.stereoCamera(THREE, sc, 1), d = camDist(sc);
  assert.ok(ndc(R, onAxis(sc, d * 0.6)).x - ndc(L, onAxis(sc, d * 0.6)).x < 0);
  assert.ok(ndc(R, onAxis(sc, d * 1.6)).x - ndc(L, onAxis(sc, d * 1.6)).x > 0);
});

test('parallax grows with eye distance', () => {
  const a = K.stereoParallax(THREE, stereo(scenes().default, { eye: 0.3 })), b = K.stereoParallax(THREE, stereo(scenes().default, { eye: 0.6 }));
  assert.ok(a.min < 0 && a.max > 0, JSON.stringify(a));
  assert.ok(Math.abs(b.max / a.max - 2) < 0.02 && Math.abs(b.min / a.min - 2) < 0.02, JSON.stringify([a, b]));
});

const opts = { clipper: CLIP, metadata: true };
test('focus beyond the scene: everything in front, no NaN', () => {
  const sc = stereo(scenes().default, { focus: camDist(scenes().default) * 10 }), p = K.stereoParallax(THREE, sc);
  assert.ok(p.min < p.max && p.max < 0, JSON.stringify(p));
  const s = K.buildStereo(THREE, sc, opts);
  for (const k of ['left', 'right', 'preview']) assert.ok(!/NaN|Infinity/.test(s[k]), k);
});

test('old cube scene renders in stereo', () => {
  const s = K.buildStereo(THREE, stereo(scenes().breakout), opts);
  assert.notEqual(s.left, s.right);
  assert.match(s.left, /stroke="#00a0d0"[^>]*d="M/); assert.match(s.right, /stroke="#e0202a"[^>]*d="M/);
  assert.equal(/viewBox="[^"]*"/.exec(s.left)[0], /viewBox="[^"]*"/.exec(s.right)[0]);
  assert.match(s.preview, /mix-blend-mode:\s*multiply/);
  assert.ok(!/<rect[^>]*fill="#d8cfbf"/.test(s.left), 'no background in the eye files');
});

test('eye inside a shape: still renders', () => {
  const sc = stereo(scenes().default, { eye: 2 }), L = K.stereoCamera(THREE, sc, -1);
  sc.shapes.push({ t: 'cube', p: L.position.toArray(), r: [0, 0, 0], s: [1, 1, 1] });
  assert.doesNotThrow(() => K.buildStereo(THREE, sc, opts));
});

test('metadata round trip keeps the stereo block', () => {
  const sc = stereo(scenes().default, { eye: 0.42, focus: 9 }), s = K.buildStereo(THREE, sc, opts);
  assert.deepEqual(K.sceneFromSVG(s.left).stereo, sc.stereo); assert.deepEqual(K.sceneFromSVG(s.right).stereo, sc.stereo);
});

test('mergeScene fills a default stereo block', () => {
  assert.deepEqual(K.mergeScene({}).stereo, { on: false, eye: 0.5, focus: 0 });
  assert.deepEqual(K.mergeScene({ stereo: { on: true } }).stereo, { on: true, eye: 0.5, focus: 0 });
});

test('slider ranges scale with the camera distance', () => {
  const sc = stereo(scenes().default), d = camDist(sc), r = K.stereoRanges(THREE, sc);
  assert.ok(Math.abs(r.eye - 0.15 * d) < 0.01 * d && Math.abs(r.focus - 3 * d) < 1, JSON.stringify(r));
  const far = { ...sc, camera: { ...sc.camera, position: sc.camera.position.map(x => x * 10) } };
  assert.ok(K.stereoRanges(THREE, far).eye > 9 * r.eye);
});

test('slider ranges never cut off the current values', () => {
  const sc = stereo(scenes().default, { eye: 50, focus: 900 }), r = K.stereoRanges(THREE, sc);
  assert.ok(r.eye >= 50 && r.focus >= 900, JSON.stringify(r));
});
