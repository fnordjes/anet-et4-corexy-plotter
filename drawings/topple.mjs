// "Topple": a tower of wooden blocks (three per layer, layers crossed) in the moment it collapses. Writes a scene
// for stack.mjs (cube-scene-editor format, so it can be edited there).
// Usage: node topple.mjs seed scene.json
import * as THREE from 'three'; import fs from 'fs';
import * as K from './core.mjs';
const V = THREE.Vector3, Q = THREE.Quaternion, seed = +(process.argv[2] || 1), out = process.argv[3] || 'topple-scene.json';
const rnd = K.mulberry32(seed), r = a => (rnd() * 2 - 1) * a;
const S = JSON.parse(JSON.stringify(K.DEFAULT_SCENE));
const LEN = 3, WID = .97, H = .6, LAYERS = 16;

// the standing tower: layer i, slot j (-1, 0, 1); even layers run along x, odd along z
const missing = new Set(['2,0', '3,-1', '4,0', '5,1', '6,0', '9,0', '11,-1']);    // pulled out earlier in the game
const blocks = [];
for (let i = 0; i < LAYERS; i++) for (const j of [-1, 0, 1]) {
  if (missing.has(i + ',' + j)) continue;
  const alongX = i % 2 === 0, p = alongX ? new V(0, i * H + H / 2, j) : new V(j, i * H + H / 2, 0);
  blocks.push({ i, j, p, q: new Q(), s: alongX ? [LEN, H, WID] : [WID, H, LEN] });
}
// the block being pulled out of layer 7 (runs along z): half out, towards the viewer
const pulled = blocks.find(b => b.i === 7 && b.j === 1); pulled.p.z += 1.7;

// rigid tilts: everything above layer 7 pivots over the base's right top edge; the top layers tip further
const turn = (b, pivot, axis, ang) => { const q = new Q().setFromAxisAngle(axis, ang); b.p.sub(pivot).applyQuaternion(q).add(pivot); b.q.premultiply(q) };
const axis = new V(.25, 0, 1).normalize();                         // falls to the right, a little away
for (const b of blocks) if (b.i >= 8) turn(b, new V(1.5, 8 * H, 0), axis, -.2);
const top = blocks.filter(b => b.i >= 12), piv = top[0].p.clone();  // the upper part breaks off and tips more
for (const b of top) { turn(b, new V(piv.x + 1.2, 12 * H + .3, 0), axis, -.22); b.p.x += .35 }
// the topmost blocks come loose: each drifts out and turns, more the higher it was
for (const b of blocks) if (b.i >= 14) {
  const t = (b.i - 13) / 2;
  b.p.add(new V(.9 * t + r(.4), -.2 * t + r(.3), r(.6) * t));
  b.q.premultiply(new Q().setFromEuler(new THREE.Euler(r(.5) * t, r(.6) * t, -.35 * t + r(.3))));
}
// two blocks already fell: one tumbling low in the air, one lying on the floor
blocks.push({ p: new V(4.2, 2.6, .8), q: new Q().setFromEuler(new THREE.Euler(.5, .9, -1.1)), s: [LEN, H, WID] });
blocks.push({ p: new V(4.6, H / 2, -1.6), q: new Q().setFromEuler(new THREE.Euler(0, .45, 0)), s: [LEN, H, WID] });

S.cubes = blocks.map(b => { const e = new THREE.Euler().setFromQuaternion(b.q); return { p: b.p.toArray(), r: [e.x, e.y, e.z], s: b.s } });
Object.assign(S.gen, { seed, count: S.cubes.length });
S.style = { ...S.style, cube: '#f4ecd8', shadow: '#111111', background: '#f4ecd8' };
S.light = { azimuth: 250, elevation: 40 }; S.output = { width: 1800, height: 2670 };
S.camera = { fov: 40, position: [11, 5, 13], target: [1, 4.5, 0] };
Object.assign(S.camera, K.fitCamera(THREE, S, 1.12));
fs.writeFileSync(out, JSON.stringify(S, null, 1));
console.log('blocks', S.cubes.length);
