// The shape engine (shapes-core.mjs, copied from the editor) renders known scenes exactly as before.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'fs';
import { createRequire } from 'module';
import * as THREE from 'three';
import * as K from '../shapes-core.mjs';
const CLIP = createRequire(import.meta.url)('clipper-lib');
const here = p => new URL(p, import.meta.url);

export function scenes() {
  const def = K.mergeScene({}); def.shapes = K.randomShapes({ ...def.gen, seed: 7 });
  const breakout = K.mergeScene(JSON.parse(fs.readFileSync(here('../breakout/breakout-scene.json'), 'utf8')));
  const mixed = K.mergeScene({ gen: { seed: 3, count: 30, types: TYPES }, style: { cubes: 'wire' } });
  mixed.shapes = K.randomShapes(mixed.gen); Object.assign(mixed.camera, K.fitCamera(THREE, mixed, 1.2));
  return { default: def, breakout, mixed };
}
const TYPES = ['cube', 'tetra', 'octa', 'dodeca', 'icosa', 'sphere', 'prism3', 'prism6', 'cylinder', 'pyramid', 'cone', 'rock', 'crystal', 'slab'];
export const render = (sc, extra = {}) => K.buildSVG(THREE, sc, { clipper: CLIP, metadata: true, ...extra }).svg;

for (const [name, sc] of Object.entries(scenes())) {
  test(`mono output unchanged: ${name}`, () => {
    const f = here(`golden/mono-${name}.svg`), svg = render(sc);
    if (!fs.existsSync(f)) { fs.mkdirSync(here('golden/'), { recursive: true }); fs.writeFileSync(f, svg); console.log('wrote golden', name); }
    assert.equal(svg, fs.readFileSync(f, 'utf8'));
  });
}
