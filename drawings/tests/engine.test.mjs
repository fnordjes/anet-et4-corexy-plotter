// The shape engine (shapes-core.mjs, copied from the editor) renders known scenes exactly as before.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'fs';
import { scenes, render, noMeta } from './helpers.mjs';
const here = p => new URL(p, import.meta.url);

for (const [name, sc] of Object.entries(scenes())) {
  test(`mono output unchanged: ${name}`, () => {
    const f = here(`golden/mono-${name}.svg`), svg = render(sc);
    if (!fs.existsSync(f)) { fs.mkdirSync(here('golden/'), { recursive: true }); fs.writeFileSync(f, svg); console.log('wrote golden', name); }
    assert.equal(noMeta(svg), noMeta(fs.readFileSync(f, 'utf8')));   // the embedded scene may gain new fields
  });
}
