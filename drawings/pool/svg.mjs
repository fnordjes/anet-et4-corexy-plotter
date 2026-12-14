// Polylines -> SVG text, in the format of the other drawings. Plain ES module: runs in Node and the browser.
import { safeName } from './scene.mjs';

const num = (v) => v.toFixed(2);
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const header = (sheet) => `<svg xmlns="http://www.w3.org/2000/svg" width="${sheet.w}mm" height="${sheet.h}mm" viewBox="0 0 ${sheet.w} ${sheet.h}">`;

function group(polylines, color) {
  const lines = polylines.map((pl) => {
    const pts = [];
    for (let i = 0; i < pl.length; i += 2) pts.push(`${num(pl[i])},${num(pl[i + 1])}`);
    return `<polyline points="${pts.join(' ')}"/>`;
  });
  return `<g fill="none" stroke="${color}" stroke-width="0.5" stroke-linecap="round">${lines.join('')}</g>`;
}

export function penSVG(polylines, pen, sheet) {
  return `${header(sheet)}${group(polylines, pen.color)}</svg>\n`;
}

// One file per pen that has lines, plus a preview with every pen and the scene JSON in <metadata>.
export function exportFiles(result, scene, name) {
  const files = [];
  scene.pens.forEach((pen, i) => {
    const lines = result.pens[pen.id] || [];
    if (lines.length) files.push({ filename: `${safeName(name)}-${i + 1}-${safeName(pen.name) || `pen${i + 1}`}.svg`, text: penSVG(lines, pen, result.sheet) });
  });
  const groups = scene.pens.map((pen) => group(result.pens[pen.id] || [], pen.color)).join('');
  const meta = `<metadata>${esc(JSON.stringify(scene))}</metadata>`;
  files.push({ filename: `${safeName(name)}-preview.svg`, text: `${header(result.sheet)}${meta}${groups}</svg>\n` });
  return files;
}
