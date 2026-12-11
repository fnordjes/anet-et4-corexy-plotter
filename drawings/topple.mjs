// "Topple": a series of three. A tower of wooden blocks (three per layer, layers crossed), seen from low and close:
//   standing - the complete tower
//   played   - blocks pulled out of the middle and stacked on top, as in the game
//   falling  - the played tower in the moment it collapses: the whole upper tower tilts as one body around a single
//              pivot (the inner edge of the last block left in the weak layer) and comes apart towards the top
// Writes three scenes for stack.mjs (cube-scene-editor format). Usage: node topple.mjs seed out-dir
import * as THREE from 'three'; import fs from 'fs';
import * as K from './core.mjs';
const V = THREE.Vector3, Q = THREE.Quaternion, seed = +(process.argv[2] || 1), dir = process.argv[3] || '.';
const rnd = K.mulberry32(seed), r = a => (rnd() * 2 - 1) * a;
const LEN = 3, WID = .97, H = .6, LAYERS = 18, BREAK = 6;           // BREAK: the weak layer (runs along x)

const block = (i, j) => { const alongX = i % 2 === 0;
  return { i, j, p: alongX ? new V(0, i * H + H / 2, j) : new V(j, i * H + H / 2, 0), q: new Q(), s: alongX ? [LEN, H, WID] : [WID, H, LEN] } };
const tower = skip => { const b = [];
  for (let i = 0; i < LAYERS; i++) for (const j of [-1, 0, 1]) if (!skip.has(i + ',' + j)) b.push(block(i, j)); return b };

// played: 11 blocks pulled out (the weak layer keeps only its +z block) and stacked on top as new layers
const pulled = ['1,0', '3,1', '4,0', `${BREAK},-1`, `${BREAK},0`, '9,-1', '10,0', '11,1', '12,0', '13,-1', '15,0'];
const played = () => { const b = tower(new Set(pulled));
  for (let k = 0; k < pulled.length; k++) b.push(block(LAYERS + Math.floor(k / 3), [-1, 0, 1][k % 3])); return b };

// falling: everything above the weak layer turns about one axis through the pivot, then the top comes apart
const falling = () => { const b = played(), top = LAYERS + Math.ceil(pulled.length / 3) - 1;
  const pivot = new V(0, (BREAK + 1) * H, 1 - WID / 2), tilt = new Q().setFromAxisAngle(new V(1, 0, 0), -.29);
  for (const x of b) if (x.i > BREAK) {
    x.p.sub(pivot).applyQuaternion(tilt).add(pivot); x.q.premultiply(tilt);
    const t = Math.max(0, x.i - (top - 5)) / 5;                       // 0 below the top five layers, 1 at the very top
    if (t > 0) {
      x.p.add(new V(r(.5) * t, -.3 * t * t + r(.2) * t, -1.3 * t * t + r(.4) * t));   // thrown out the way it falls
      x.q.premultiply(new Q().setFromEuler(new THREE.Euler(-.7 * t * t + r(.4) * t, r(.7) * t, r(.5) * t)));
    }
  }
  return b };

const base = JSON.parse(JSON.stringify(K.DEFAULT_SCENE));
base.style = { ...base.style, cube: '#f4ecd8', shadow: '#111111', background: '#f4ecd8' };
base.light = { azimuth: 200, elevation: 35 }; base.output = { width: 1800, height: 2670 };
base.camera = { fov: 70, position: [5.5, .6, 4], target: [0, 6, -.5] };   // low and close, looking up
for (const [name, b] of [['standing', tower(new Set())], ['played', played()], ['falling', falling()]]) {
  const S = JSON.parse(JSON.stringify(base));
  S.cubes = b.map(x => { const e = new THREE.Euler().setFromQuaternion(x.q); return { p: x.p.toArray(), r: [e.x, e.y, e.z], s: x.s } });
  Object.assign(S.gen, { seed, count: S.cubes.length });
  fs.writeFileSync(`${dir}/${name}-scene.json`, JSON.stringify(S, null, 1));
  console.log(name, S.cubes.length, 'blocks');
}
