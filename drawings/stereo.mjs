// "Stereo Swarm": tumbling cubes deep along the view axis, rendered for the left eye (cyan) and right eye (red).
// The eye distance is chosen so the largest offset between the eyes is 7 mm on paper.
// Usage: node stereo.mjs <seed> build/stereo.json   (also writes stereo/stereo-scene.json)
import * as THREE from 'three'; import fs from 'fs'; import { createRequire } from 'module';
import * as K from './shapes-core.mjs';
const CLIP = createRequire(import.meta.url)('clipper-lib');
const seed = +(process.argv[2] || 1), out = process.argv[3] || 'build/stereo.json';
const WMM = 180, HMM = 250, CX = 105, CY = 148.5, MAXP = 7, PX = 10;   // picture mm, centre on A4, offset mm, px per mm

const S = K.mergeScene({
  gen: { seed, count: 40, sizeMin: 0.6, sizeMax: 1.8, spread: [3.5, 6, 9], tilt: 1, spin: 1, types: ['cube'] },
  ground: { shadow: false }, camera: { fov: 30, position: [0, 0, 30], target: [0, 0, 0] },
  output: { width: WMM * PX, height: HMM * PX }, stereo: { on: true, eye: 0.5, focus: 0 }
});
S.shapes = K.randomShapes(S.gen);
Object.assign(S.camera, K.fitCamera(THREE, S, 1.15));
const p = K.stereoParallax(THREE, S), worst = Math.max(-p.min, p.max) * WMM;      // parallax is linear in the eye distance
S.stereo.eye = +(S.stereo.eye * MAXP / worst).toFixed(4);
const q = K.stereoParallax(THREE, S);
fs.mkdirSync('stereo', { recursive: true }); fs.writeFileSync('stereo/stereo-scene.json', JSON.stringify(S, null, 1));

const st = K.buildStereo(THREE, S, { clipper: CLIP, metadata: false });
const lines = svg => {
  const d = /fill="none" stroke="#[0-9a-f]+"[^>]*d="([^"]*)"/.exec(svg)[1];
  return d.split('M').filter(Boolean).map(s => s.split('L').map(pt => { const [x, y] = pt.trim().split(/\s+/).map(Number);
    return [+(CX - WMM / 2 + x / PX).toFixed(3), +(CY - HMM / 2 + y / PX).toFixed(3)]; }));
};
fs.writeFileSync(out, JSON.stringify({ cyan: lines(st.left), red: lines(st.right) }));
console.log(`seed ${seed}: eye ${S.stereo.eye}, parallax ${(q.min * WMM).toFixed(1)} .. ${(q.max * WMM).toFixed(1)} mm`);
