// Run the model-building part of house-3d.html without a browser and export triangles + edges.
// Usage: node export.mjs house-3d.html out.json
import fs from 'fs';
import * as THREE from '../node_modules/three/build/three.module.js';
const html = fs.readFileSync(process.argv[2], 'utf8').replace(/\r\n/g, '\n');
const cut = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); if (i < 0 || j < 0) throw Error('marker not found: ' + a); return html.slice(i, j); };
const src = 'const boardTex=null,tileTex=null,pvTex=null; const scene={add(){}};\n'
  + cut('const P = {', '/* ---------- renderer') + cut('const D = THREE.DoubleSide', 'function label(').replace('wallY(0.03,0.33, extG', 'wallY(0.03,0.33, gable(-0.03,7.87,-0.3,3.36,8.60)').replace('[7.34,5.85]]', '[7.34,5.72]]')   // dormer cheek poked through its roof
  // close the open doorways, so the drawing doesn't show loose bits of the interior
  + ';box(5.10,6.60,7.78,7.80,0.10,2.20,M.glass);box(8.95,9.95,7.78,7.80,0.10,2.20,M.glass);box(6.05,7.02,.04,.06,.10,2.20,M.glass);\nreturn {G,M};';
const { G, M } = new Function('THREE', src)(THREE);
const name = new Map(Object.entries(M).map(([k, v]) => [v, k])), out = { meshes: [], spheres: [] };
for (const [g, grp] of Object.entries(G)) grp.children.forEach(m => {
  if (!m.isMesh || m.geometry.type === 'PlaneGeometry') return;
  if (g === 'ceil') return;
  if (g === 'site' && name.get(m.material) !== 'deck') return;   // the house only, with its terrace
  m.updateMatrixWorld(true); const mat = name.get(m.material);
  const pos = geo => { const p = geo.attributes.position, a = [], v = new THREE.Vector3(); for (let i = 0; i < p.count; i++) a.push(...v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld).toArray().map(x => +x.toFixed(5))); return a; };
  if (m.geometry.type === 'SphereGeometry') { out.spheres.push({ c: m.position.toArray(), r: m.geometry.parameters.radius }); m.geometry = new THREE.SphereGeometry(m.geometry.parameters.radius, 48, 32); }
  const round = m.geometry.type === 'SphereGeometry';
  out.meshes.push({ group: g, mat, tri: pos(m.geometry.index ? m.geometry.toNonIndexed() : m.geometry), edge: round ? [] : pos(new THREE.EdgesGeometry(m.geometry, 12)) });
});
fs.writeFileSync(process.argv[3], JSON.stringify(out));
console.log('meshes', out.meshes.length, 'triangles', out.meshes.reduce((s, m) => s + m.tri.length / 9, 0), 'trees', out.spheres.length);
