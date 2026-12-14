// Node command line: node pool/cli.mjs <scene.json> <font.ttf> [outdir]
import fs from 'node:fs';
import path from 'node:path';
import opentype from 'opentype.js';
import { mergeScene, sanitizeScene } from './scene.mjs';
import { renderScene } from './render.mjs';
import { exportFiles } from './svg.mjs';

const [, , scenePath, fontPath, outArg] = process.argv;
if (!scenePath || !fontPath) {
  console.error('usage: node pool/cli.mjs <scene.json> <font.ttf> [outdir]');
  process.exit(2);
}
const name = path.basename(scenePath, path.extname(scenePath));
const outDir = outArg || path.join(path.dirname(scenePath), name);
// the same limits as the editor applies to loaded scenes
const scene = sanitizeScene(mergeScene(JSON.parse(fs.readFileSync(scenePath, 'utf8'))));
const buf = fs.readFileSync(fontPath);
const font = opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));

const t0 = performance.now();
const result = renderScene(scene, { font });
const ms = performance.now() - t0;
fs.mkdirSync(outDir, { recursive: true });
for (const f of exportFiles(result, scene, name)) {
  fs.writeFileSync(path.join(outDir, f.filename), f.text);
  console.log(`${f.filename}  ${(f.text.match(/<polyline /g) || []).length} strokes`);
}
console.log(`rendered in ${ms.toFixed(0)} ms`);
