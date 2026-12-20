// "Dissolve": a Grid Editor drawing made by script. Every tile is hatched inside (its border row stays empty, so the
// tiles read as separate squares) and the hatching thins out from one corner to the other: full tiles, then tiles
// hatched only part of the way, then none. Where the hatching dissolves, the coarse grid appears instead, in a second
// pen: two or three sides of the tile's square, so the frames stay open. Writes <name>.json (opens in the editor) and
// the export files into <name>/.
//
// Usage: node dissolve.mjs [name=dissolve] [seed=1] [from=corner] [hatch=blue] [frame=orange]
//   from: corner (dense top left, dissolving to the bottom right) or centre (dense middle, dissolving to the edges)
import { writeFileSync, mkdirSync } from 'node:fs';
import { newDrawing, layout } from './model.mjs';
import { rng } from './random.mjs';
import { exportFiles } from './export.mjs';

const [name = 'dissolve', seedArg = '1', from = 'corner', HATCH = 'blue', FRAME = 'orange'] = process.argv.slice(2);
if (!['corner', 'centre'].includes(from)) throw new Error(`from must be corner or centre, not ${from}`);
const r = rng(Number(seedArg));
const d = newDrawing(); d.grid.n = 12;                               // 1.67 mm fine spacing: dense hatching
const L = layout(d), n = L.n;
for (const p of [HATCH, FRAME]) if (!d.pens.some((q) => q.id === p)) throw new Error(`no pen ${p}: ${d.pens.map((q) => q.id).join(', ')}`);
const clamp = (x) => Math.max(0, Math.min(1, x));

// Hatch lines inside a tile, local coordinates 1..n-1, each line as [start, end]; serpentine order.
function hatchLines(dir) {
  const lo = 1, hi = n - 1, lines = [];
  if (dir === 'd' || dir === 'a') {                       // 45°: i - j = c (d) or i + j = c (a, the other diagonal)
    for (let c = lo - hi; c <= hi - lo; c++) {
      const i0 = Math.max(lo, lo + c), i1 = Math.min(hi, hi + c);
      lines.push(dir === 'd' ? [[i0, i0 - c], [i1, i1 - c]] : [[i0, hi + lo - (i0 - c)], [i1, hi + lo - (i1 - c)]]);
    }
  } else {
    for (let k = lo; k <= hi; k++) lines.push(dir === 'h' ? [[lo, k], [hi, k]] : [[k, lo], [k, hi]]);
  }
  return lines.map((l, k) => (k % 2 ? [l[1], l[0]] : l));
}

let hatched = 0, framed = 0;
for (let tj = 0; tj < L.rows; tj++) for (let ti = 0; ti < L.cols; ti++) {
  const u = ti / (L.cols - 1), v = tj / (L.rows - 1);
  const t = from === 'corner' ? (u + v) / 2                         // 0 top left .. 1 bottom right
    : Math.hypot(u - 0.5, v - 0.5) / Math.SQRT1_2;                   // 0 centre .. 1 corners
  const fill = clamp(1.45 - 1.75 * t + (r() - 0.5) * 0.55);
  const a = ti * n, b = tj * n;

  const dirs = ['h', 'v', 'h', 'v', 'd', 'a'], dir = dirs[Math.floor(r() * dirs.length)];
  let lines = hatchLines(dir);
  if (r() < 0.5) lines = lines.reverse().map((l) => [l[1], l[0]]);  // start from either side
  const keep = Math.round(fill * lines.length);
  if (keep >= 3) {
    const points = lines.slice(0, keep).flat().map(([i, j]) => [a + i, b + j]);
    d.strokes.push({ id: `h${hatched++}`, pen: HATCH, kind: 'manual', points });
  }

  // The coarse grid shows where the hatching thins out: two or three sides of the square, never all four.
  if (fill < 0.75 && r() < 0.1 + 0.45 * (1 - fill)) {
    const corners = [[a, b], [a + n, b], [a + n, b + n], [a, b + n]];
    const start = Math.floor(r() * 4), sides = r() < 0.7 ? 2 : 3;
    const points = [...Array(sides + 1).keys()].map((k) => corners[(start + k) % 4]);
    d.strokes.push({ id: `f${framed++}`, pen: FRAME, kind: 'manual', points });
  }
}

writeFileSync(`${name}.json`, JSON.stringify(d));
mkdirSync(name, { recursive: true });
const { files, clipped } = exportFiles(d, name);
for (const f of files) writeFileSync(`${name}/${f.filename}`, f.text);
console.log(`${hatched} hatched tiles, ${framed} frames, clipped ${clipped}:`, files.map((f) => f.filename).join(' '));
