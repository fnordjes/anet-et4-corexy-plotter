// "Stack": a stack of slabs of mixed sizes in low light, for one black felt tip on light paper. Writes the geometry for
// hatch_stack.py: visible face fragments with their brightness, the cast shadows on faces and on the floor,
// and the floor itself (a square in perspective).
// Usage: node stack.mjs seed out.json [scene.json]   (with a scene, e.g. one edited in the cube-scene editor,
// the seed is ignored and the scene is drawn as it is)
import * as THREE from 'three'; import fs from 'fs';
import * as K from './core.mjs';
const V = THREE.Vector3, seed = +(process.argv[2] || 3), out = process.argv[3] || 'geo.json';
let S;
if (process.argv[4]) S = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));     // an edited scene: used as it is
else {
  const rnd = K.mulberry32(seed); S = JSON.parse(JSON.stringify(K.DEFAULT_SCENE));
  // slabs of mixed sizes, in no size order: a wider slab over a narrower one overhangs and shades it
  const slabs = [[3.0, .7, 2.4], [2.1, .9, 2.0], [3.6, .55, 2.7], [2.5, .75, 1.9], [3.1, .6, 2.3], [2.3, .85, 2.4]];
  let top = 0;
  for (const [w, h, d] of slabs) {
    const p = [(rnd() * 2 - 1) * .35, top + h / 2, (rnd() * 2 - 1) * .35];
    S.cubes.push({ p, r: [0, (rnd() * 2 - 1) * .28, 0], s: [w, h, d] }); top += h;
  }
  Object.assign(S.gen, { seed, count: S.cubes.length });
  S.style = { ...S.style, cube: '#f4ecd8', shadow: '#111111', background: '#f4ecd8' };
  S.light = { azimuth: 250, elevation: 40 }; S.output = { width: 1800, height: 2670 };
  S.camera = { fov: 26, position: [9, 5.5, 12], target: [0, 2, 0] };
  Object.assign(S.camera, K.fitCamera(THREE, S, 1.12));
  fs.writeFileSync(out.replace('.json', '-scene.json'), JSON.stringify(S, null, 1));
}
const W = S.output.width, H = S.output.height, cam = new THREE.PerspectiveCamera(S.camera.fov, W / H, .05, 1e5);
cam.position.fromArray(S.camera.position); cam.lookAt(new V().fromArray(S.camera.target)); cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
const P = p => { const t = p.clone().project(cam); return [(t.x + 1) * W / 20, (1 - t.y) * H / 20] }; // mm
const eye = cam.position.clone(), toL = K.lightVector(THREE, S.light), L = toL.clone().negate(), sol = K.cubeSolids(THREE, S.cubes);
const basis = n => { const a = Math.abs(n.x) < .9 ? new V(1, 0, 0) : new V(0, 1, 0); const u = new V().crossVectors(n, a).normalize(); return { u, v: new V().crossVectors(n, u) } };
const faces = [];
sol.forEach((so, ci) => { for (let a = 0; a < 3; a++) for (let sd = 0; sd < 2; sd++) { const b = (a + 1) % 3, c = (a + 2) % 3, base = sd << a;
  let vs = [base, base | 1 << b, base | 1 << b | 1 << c, base | 1 << c].map(i => so.verts[i].clone());
  const n = new V().subVectors(vs[1], vs[0]).cross(new V().subVectors(vs[2], vs[0])).normalize();
  const fc = vs.reduce((s, v) => s.add(v), new V()).multiplyScalar(.25);
  if (n.dot(fc.sub(so.center)) < 0) { vs.reverse(); n.negate() }
  const w = n.dot(vs[0]); if (n.dot(eye) - w <= 1e-7) continue;
  faces.push({ id: faces.length, cube: ci, axis: a, verts: vs, n, w, lum: n.dot(toL), shadows: [] }); } });
for (const f of faces) { if (f.lum <= 1e-6) continue; const { u, v } = basis(f.n), nL = f.n.dot(L), fuv = f.verts.map(p => [p.dot(u), p.dot(v)]);
  sol.forEach((so, k) => { if (k === f.cube) return; const pts = K.clipSolid(so, f.n, f.w + 2e-3); if (!pts.length) return;
    let h = K.hull(pts.map(p => { const q = p.clone().addScaledVector(L, -(f.n.dot(p) - f.w) / nL); return [q.dot(u), q.dot(v)] })); if (h.length < 3) return;
    h = K.clipConvex(h, fuv); if (h.length < 3 || Math.abs(K.area(h)) < 1e-4) return;
    f.shadows.push(h.map(([a, b]) => P(u.clone().multiplyScalar(a).addScaledVector(v, b).addScaledVector(f.n, f.w)))) }) }
const g = 0, ground = [];
const fwd = new V(); cam.getWorldDirection(fwd);                 // a wide lens puts the camera close: cut the shadows
const ahead = ([x, z]) => fwd.x * (x - eye.x) + fwd.y * (g - eye.y) + fwd.z * (z - eye.z) - .3;   // off before they reach it
const front = h => { const o = []; h.forEach((a, i) => { const b = h[(i + 1) % h.length], da = ahead(a), db = ahead(b);
  if (da >= 0) o.push(a); if (da * db < 0) { const t = da / (da - db); o.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]) } }); return o };
for (const so of sol) { const pts = K.clipSolid(so, new V(0, 1, 0), g); const h = front(K.hull(pts.map(p => { const q = p.clone().addScaledVector(L, -(p.y - g) / L.y); return [q.x, q.z] }))); if (h.length > 2) ground.push(h.map(([x, z]) => P(new V(x, g, z)))) }
const F = 12, floorV = [[-F, -F], [F, -F], [F, F], [-F, F]].map(([x, z]) => new V(x, g, z));
const ord = []; K.backToFront(K.buildBSP(faces.map(f => ({ verts: f.verts, face: f }))), eye, ord);
const gc = sol.reduce((a, so) => a.add(so.center), new V()).multiplyScalar(1 / sol.length); gc.y = g;
gc.addScaledVector(new V(L.x, 0, L.z).normalize(), 1.5);           // a point in the shadow: the floor's directions there
const axes = [new V(1, 0, 0), new V(0, 0, 1)].map(a => { const p = P(gc), q = P(gc.clone().addScaledVector(a, .3)); return Math.atan2(q[1] - p[1], q[0] - p[0]) });
fs.writeFileSync(out, JSON.stringify({ ground, axes, floor: { q: floorV.map(P), v: floorV.map(v => v.toArray()) },
  faces: faces.map(f => ({ lum: f.lum, ny: f.n.y, q: f.verts.map(P), v: f.verts.map(v => v.toArray()), shadows: f.shadows })),
  order: ord.map(o => ({ f: o.face.id, p: o.verts.map(P) })) }));
console.log('seed', seed, 'cubes', S.cubes.length, 'faces', faces.length, 'frags', ord.length, 'lums', faces.map(f => f.lum.toFixed(2)).join(' '));
