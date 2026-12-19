// A Grid Editor drawing made by script: one long, low-frequency zigzag in one pen crosses the sheet; the rest is
// filled with short, high-frequency zigzags in another pen, tile by tile (direction and amplitude per tile), leaving
// a free lane around the long line. Writes <name>.json (opens in the editor) and the export files into <name>/.
//
// Usage: node zigzag-fill.mjs [name=zigzag] [seed=1] [lane=1]
//   lane: fill points within this many lattice steps (Chebyshev) of the long line are left out
import { writeFileSync, mkdirSync } from 'node:fs';
import { newDrawing, layout, strokePath } from './model.mjs';
import { rng } from './random.mjs';
import { exportFiles } from './export.mjs';

const [name = 'zigzag', seedArg = '1', laneArg = '1'] = process.argv.slice(2);
const r = rng(Number(seedArg)), lane = Number(laneArg);
const d = newDrawing(), L = layout(d), n = L.n;
const BIG = 'orange', FILL = 'teal';

// The long line: wide legs (diagonal, then straight) from side to side, down the sheet.
const big = { id: 'big', pen: BIG, kind: 'manual', points: [[6, 3], [48, 27], [6, 51], [48, 75]] };
const bigPath = strokePath(big);
const near = new Set();
for (const [i, j] of bigPath) for (let a = -lane; a <= lane; a++) for (let b = -lane; b <= lane; b++) near.add(`${i + a},${j + b}`);
const free = ([i, j]) => !near.has(`${i},${j}`);

// One tile: zigzag rows (triangle wave of amplitude amp, rows amp+1 apart), joined end to end like a serpentine.
function tileZigzag(ti, tj, dir, amp) {
  const a = ti * n, b = tj * n, out = [];
  const tri = (t) => amp - Math.abs((t % (2 * amp)) - amp);          // 0..amp..0, period 2·amp
  for (let row = 0, k = 0; row + amp <= n; row += amp + 1, k++) {
    const ts = [...Array(n + 1).keys()]; if (k % 2) ts.reverse();      // serpentine
    for (const t of ts) out.push(dir === 'h' ? [a + t, b + row + tri(t)] : [a + row + tri(t), b + t]);
  }
  return out;
}

// Split a lattice path wherever it enters the lane; keep pieces of at least MIN_EDGES lattice steps (shorter
// stubs next to the lane read as noise).
const MIN_EDGES = 3;
function outsideLane(path) {
  const pieces = []; let cur = [];
  for (let k = 0; k < path.length; k++) {
    const p = path[k];
    if (free(p)) {
      if (cur.length && Math.max(Math.abs(p[0] - cur.at(-1)[0]), Math.abs(p[1] - cur.at(-1)[1])) > 1) {   // tile-row jump
        cur.push(...strokePath({ points: [cur.at(-1), p] }).slice(1, -1));
      }
      cur.push(p);
    } else { if (cur.length > MIN_EDGES) pieces.push(cur); cur = []; }
  }
  if (cur.length > MIN_EDGES) pieces.push(cur);
  return pieces;
}

let id = 0;
d.strokes.push(big);
for (let tj = 0; tj < L.rows; tj++) for (let ti = 0; ti < L.cols; ti++) {
  const dir = r() < 0.5 ? 'h' : 'v', amp = r() < 0.7 ? 1 : 2;
  for (const piece of outsideLane(tileZigzag(ti, tj, dir, amp)))
    d.strokes.push({ id: `f${id++}`, pen: FILL, kind: 'manual', points: piece });
}

writeFileSync(`${name}.json`, JSON.stringify(d));
mkdirSync(name, { recursive: true });
const { files, clipped } = exportFiles(d, name);
for (const f of files) writeFileSync(`${name}/${f.filename}`, f.text);
console.log(`${d.strokes.length} strokes (${id} fill pieces), clipped ${clipped}:`, files.map((f) => f.filename).join(' '));
