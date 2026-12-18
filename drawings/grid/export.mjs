// Export: per pen, all strokes -> unit lattice edges (clipped to the grid, duplicates dropped) -> as few polylines
// as possible -> SVG in mm, in the format of the other drawings. Plain ES module (Node and browser).
import { layout, strokePath, toMm, inGrid } from './model.mjs';

export const safeName = (s) => String(s).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');

const key = (p) => `${p[0]},${p[1]}`;
const parse = (k) => k.split(',').map(Number);

export function penPolylines(drawing, penId, L = layout(drawing)) {
  const edges = new Set(); let clipped = 0;
  for (const s of drawing.strokes) {
    if (s.pen !== penId) continue;
    const path = strokePath(s); let lost = false;
    for (let k = 1; k < path.length; k++) {
      const a = path[k - 1], b = path[k];
      if (!inGrid(L, a) || !inGrid(L, b)) { lost = true; continue; }
      const [ka, kb] = [key(a), key(b)];
      edges.add(ka < kb ? `${ka}|${kb}` : `${kb}|${ka}`);
    }
    if (lost) clipped++;
  }
  // adjacency: point -> set of neighbouring points over unused edges
  const adj = new Map();
  const link = (p, q) => { if (!adj.has(p)) adj.set(p, new Set()); adj.get(p).add(q); };
  for (const e of edges) { const [p, q] = e.split('|'); link(p, q); link(q, p); }
  const use = (p, q) => { adj.get(p).delete(q); adj.get(q).delete(p); };
  const lines = [];
  const walk = (start) => {
    const line = [start]; let cur = start, dir = null;
    while (adj.get(cur).size) {
      const c = parse(cur); let next = null;
      for (const q of adj.get(cur)) {          // keep going straight when possible
        const d = parse(q).map((v, k) => v - c[k]);
        if (dir && d[0] === dir[0] && d[1] === dir[1]) { next = q; break; }
        if (!next) next = q;
      }
      dir = parse(next).map((v, k) => v - c[k]);
      use(cur, next); line.push(next); cur = next;
    }
    lines.push(line.map(parse));
  };
  const odd = () => [...adj.keys()].find((p) => adj.get(p).size % 2 === 1);
  const any = () => [...adj.keys()].find((p) => adj.get(p).size > 0);
  for (let p = odd() ?? any(); p !== undefined; p = odd() ?? any()) walk(p);
  return { lines, clipped };
}

const num = (v) => v.toFixed(2);
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const header = (L) => `<svg xmlns="http://www.w3.org/2000/svg" width="${L.w}mm" height="${L.h}mm" viewBox="0 0 ${L.w} ${L.h}">`;
const group = (L, lines, colour) =>
  `<g fill="none" stroke="${colour}" stroke-width="0.5" stroke-linecap="round">` +
  lines.map((l) => `<polyline points="${l.map((p) => toMm(L, p).map(num).join(',')).join(' ')}"/>`).join('') + '</g>';

export function exportFiles(drawing, name) {
  const L = layout(drawing), base = safeName(name) || 'drawing', files = [], groups = [];
  let clipped = 0;
  drawing.pens.forEach((pen, k) => {
    const r = penPolylines(drawing, pen.id, L); clipped += r.clipped;
    groups.push(group(L, r.lines, pen.colour));
    if (r.lines.length) files.push({ filename: `${base}-${k + 1}-${safeName(pen.name) || `pen${k + 1}`}.svg`, text: `${header(L)}${group(L, r.lines, pen.colour)}</svg>\n` });
  });
  files.push({ filename: `${base}-preview.svg`, text: `${header(L)}<metadata>${esc(JSON.stringify(drawing))}</metadata>${groups.join('')}</svg>\n` });
  return { files, clipped };
}
