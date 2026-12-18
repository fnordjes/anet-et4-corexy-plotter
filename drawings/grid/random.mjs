// A random stroke: one continuous lattice path that walks from tile to tile and zig-zags inside each tile,
// filling part of it, with its own fill, line step and direction per tile. Plain ES module (Node and browser).
import { pathBetween } from './model.mjs';

export const DEFAULT_RANDOM = { tiles: 8, fillMin: 0.3, fillMax: 1.0, steps: [1, 2], dirs: ['h', 'v', 'd'], seed: 1 };

// mulberry32
export function rng(seed) {
  let a = (Number(seed) | 0) >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const pick = (r, arr) => arr[Math.floor(r() * arr.length)];

function tileWalk(L, r, count) {
  let t = [Math.floor(r() * L.cols), Math.floor(r() * L.rows)];
  const walk = [t], seen = new Set([`${t}`]);
  while (walk.length < count) {
    const nb = [];
    for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) {
      const u = [t[0] + di, t[1] + dj];
      if ((di || dj) && u[0] >= 0 && u[1] >= 0 && u[0] < L.cols && u[1] < L.rows) nb.push(u);
    }
    if (!nb.length) break;
    const fresh = nb.filter((u) => !seen.has(`${u}`));
    t = pick(r, fresh.length ? fresh : nb); walk.push(t); seen.add(`${t}`);
  }
  return walk;
}

// Hatch lines of one tile as [start, end] lattice pairs, ordered by their offset.
function tileLines(L, [ti, tj], dir, step) {
  const n = L.n, a = ti * n, b = tj * n, out = [];
  if (dir === 'h') for (let k = 1; k < n; k += step) out.push([[a, b + k], [a + n, b + k]]);
  else if (dir === 'v') for (let k = 1; k < n; k += step) out.push([[a + k, b], [a + k, b + n]]);
  else if (dir === '\\') for (let c = a - b - n + 1; c < a - b + n; c += step) {      // i - j = c
    const i0 = Math.max(a, b + c), i1 = Math.min(a + n, b + n + c);
    if (i1 > i0) out.push([[i0, i0 - c], [i1, i1 - c]]);
  } else for (let c = a + b + 1; c < a + b + 2 * n; c += step) {                    // '/': i + j = c
    const i0 = Math.max(a, c - b - n), i1 = Math.min(a + n, c - b);
    if (i1 > i0) out.push([[i0, c - i0], [i1, c - i1]]);
  }
  if (!out.length) out.push([[a, b], [a + n, b + n]]);   // n = 1: a single diagonal
  return out;
}

const d2 = (p, q) => (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2;
const mid = ([p, q]) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];

// The lattice point where the stroke leaves tile t for tile u: the shared corner, or the point on the shared
// edge nearest to `from`.
function exitPoint(L, t, u, from) {
  const n = L.n, a = t[0] * n, b = t[1] * n, di = u[0] - t[0], dj = u[1] - t[1];
  const cl = (v, lo) => Math.min(lo + n, Math.max(lo, v));
  const i = di > 0 ? a + n : di < 0 ? a : cl(from[0], a);
  const j = dj > 0 ? b + n : dj < 0 ? b : cl(from[1], b);
  return [i, j];
}

export function randomStroke(L, params) {
  const p = { ...DEFAULT_RANDOM, ...params };
  // saved params may come from a hand-edited file: keep only values that make sense
  const steps = (Array.isArray(p.steps) ? p.steps : []).map(Number).filter((k) => [1, 2, 3].includes(k));
  const dirs = (Array.isArray(p.dirs) ? p.dirs : []).filter((k) => ['h', 'v', 'd'].includes(k));
  if (!steps.length) steps.push(1);
  if (!dirs.length) dirs.push('h');
  const f = (v, dflt) => (Number.isFinite(Number(v)) ? Math.min(1, Math.max(0, Number(v))) : dflt);
  p.fillMin = f(p.fillMin, DEFAULT_RANDOM.fillMin); p.fillMax = Math.max(p.fillMin, f(p.fillMax, DEFAULT_RANDOM.fillMax));
  p.tiles = Math.min(1000, Number.isFinite(Number(p.tiles)) ? Number(p.tiles) : DEFAULT_RANDOM.tiles);
  const r = rng(p.seed);
  const walk = tileWalk(L, r, Math.max(1, p.tiles | 0));
  const out = [];
  const go = (q) => { if (!out.length) out.push(q); else out.push(...pathBetween(out.at(-1), q).slice(1)); };
  walk.forEach((t, k) => {
    let dir = pick(r, dirs); if (dir === 'd') dir = r() < 0.5 ? '/' : '\\';
    const step = pick(r, steps), fill = p.fillMin + r() * Math.max(0, p.fillMax - p.fillMin);
    let lines = tileLines(L, t, dir, step);
    const entry = out.length ? out.at(-1) : null;
    if (entry && d2(mid(lines.at(-1)), entry) < d2(mid(lines[0]), entry)) lines.reverse();   // start at the entry side
    lines = lines.slice(0, Math.max(1, Math.ceil(fill * lines.length)));
    for (const [s, e] of lines) {
      const cur = out.length ? out.at(-1) : s;
      const [from, to] = d2(cur, s) <= d2(cur, e) ? [s, e] : [e, s];
      go(from); go(to);
    }
    if (k + 1 < walk.length) go(exitPoint(L, t, walk[k + 1], out.at(-1)));
  });
  return out.filter((q, k) => !k || q[0] !== out[k - 1][0] || q[1] !== out[k - 1][1]);
}
