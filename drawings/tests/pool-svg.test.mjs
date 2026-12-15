import test from 'node:test';
import assert from 'node:assert/strict';
import { penSVG, exportFiles } from '../pool/svg.mjs';
import fs from 'node:fs';
import opentype from 'opentype.js';
import { mergeScene, sanitizeScene } from '../pool/scene.mjs';
import { renderScene } from '../pool/render.mjs';

const pl = (...v) => Float64Array.from(v);

test('pen svg format', () => {
  const svg = penSVG([pl(1, 2, 3.456, 4.5), pl(10, 10, 20, 20, 30, 10)], { id: 'p1', name: 'black', color: '#222222' }, { w: 210, h: 297 });
  assert.ok(svg.startsWith('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'));
  assert.equal(svg.match(/<g /g).length, 1);
  assert.ok(svg.includes('<g fill="none" stroke="#222222" stroke-width="0.5" stroke-linecap="round">'));
  assert.ok(svg.includes('<polyline points="1.00,2.00 3.46,4.50"/>'));
  assert.ok(svg.includes('<polyline points="10.00,10.00 20.00,20.00 30.00,10.00"/>'));
  assert.ok(svg.trimEnd().endsWith('</svg>'));
});

test('files per pen', () => {
  const scene = mergeScene({ pens: [{ id: 'p1', name: 'black', color: '#222222' }, { id: 'p2', name: 'red', color: '#cc2222' }] });
  const result = { sheet: { w: 210, h: 297 }, pens: { p1: [], p2: [pl(1, 1, 5, 5)] } };
  const files = exportFiles(result, scene, 'x');
  assert.deepEqual(files.map((f) => f.filename), ['x-2-red.svg', 'x-preview.svg']);
  const odd = mergeScene({ pens: [{ id: 'p1', name: '../a/b', color: '#222222' }] });
  const r2 = { sheet: { w: 210, h: 297 }, pens: { p1: [pl(1, 1, 5, 5)] } };
  assert.deepEqual(exportFiles(r2, odd, 'x/y').map((f) => f.filename), ['xy-1-ab.svg', 'xy-preview.svg']);
});

test('preview round-trips the scene', () => {
  const scene = mergeScene({ font: { name: 'A & B <x>' }, pens: [{ id: 'p1', name: 'a', color: '#111111' }, { id: 'p2', name: 'b', color: '#cc2222' }] });
  const result = { sheet: { w: 210, h: 297 }, pens: { p1: [pl(1, 1, 5, 5)], p2: [pl(2, 2, 6, 6)] } };
  const preview = exportFiles(result, scene, 'x').find((f) => f.filename === 'x-preview.svg').text;
  assert.equal(preview.match(/<g /g).length, 2);
  const m = preview.match(/<metadata>([\s\S]*?)<\/metadata>/);
  const json = m[1].replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
  assert.deepEqual(JSON.parse(json), scene);
});

test('the example scene renders end to end, as the committed files', () => {
  const buf = fs.readFileSync('C:/Windows/Fonts/ariblk.ttf');
  const font = opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
  const scene = sanitizeScene(mergeScene(JSON.parse(fs.readFileSync('pool/example-scene.json', 'utf8'))));
  const files = exportFiles(renderScene(scene, { font }), scene, 'example-scene');
  assert.deepEqual(files.map((f) => f.filename),
    ['example-scene-1-blue.svg', 'example-scene-2-orange.svg', 'example-scene-preview.svg']);
  for (const f of files.slice(0, -1)) assert.ok((f.text.match(/<polyline /g) || []).length > 50, f.filename);
  for (const f of files) {
    // (a checkout may turn the final newline into CRLF)
    const committed = fs.readFileSync(`pool/example-scene/${f.filename}`, 'utf8').replace(/\r\n/g, '\n');
    assert.equal(f.text, committed, `${f.filename} is up to date`);
  }
});
