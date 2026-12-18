// The drawing model: sheet, two-level grid, pens, strokes on the fine lattice. Plain ES module (Node and browser).

export const SHEETS = { A4: [210, 297], A3: [297, 420] };

export const DEFAULT_PENS = [
  { id: 'teal', name: 'teal', colour: '#1aa3a3' },
  { id: 'red', name: 'red', colour: '#d8322a' },
  { id: 'orange', name: 'orange', colour: '#f47a20' },
  { id: 'blue', name: 'blue', colour: '#1f4fa8' },
  { id: 'green', name: 'green', colour: '#8ccf5a' },
  { id: 'black', name: 'black', colour: '#111111' },
];

let counter = 0;
export const newId = () => `s${Date.now().toString(36)}${(counter++).toString(36)}`;

export function newDrawing() {
  return {
    sheet: { size: 'A4', orient: 'portrait', margin: 15 },
    grid: { tile: 20, n: 6 },
    pens: DEFAULT_PENS.map((p) => ({ ...p })),
    strokes: [],
  };
}

// Fill whatever a loaded file lacks with defaults; keep what it has.
export function normalize(obj) {
  const d = newDrawing(), o = obj && typeof obj === 'object' ? obj : {};
  const sheet = { ...d.sheet, ...(o.sheet || {}) };
  if (!SHEETS[sheet.size]) sheet.size = 'A4';
  if (sheet.orient !== 'landscape') sheet.orient = 'portrait';
  const grid = { ...d.grid, ...(o.grid || {}) };
  grid.tile = Number(grid.tile) > 0 ? Number(grid.tile) : 20;
  grid.n = Math.max(1, Math.round(Number(grid.n) || 6));
  const pens = Array.isArray(o.pens) && o.pens.length ? o.pens.map((p, k) => ({ id: p.id || `pen${k + 1}`, name: p.name || `pen${k + 1}`, colour: p.colour || p.color || '#111111' })) : d.pens;
  const strokes = (Array.isArray(o.strokes) ? o.strokes : [])
    .filter((s) => s && Array.isArray(s.points))
    .map((s) => ({
      id: s.id || newId(),
      pen: pens.some((p) => p.id === s.pen) ? s.pen : pens[0].id,
      kind: s.kind === 'random' ? 'random' : 'manual',
      points: s.points.map(([i, j]) => [Math.round(i), Math.round(j)]),
      ...(s.params ? { params: s.params } : {}),
    }));
  return { sheet, grid, pens, strokes };
}

export function layout(drawing) {
  let [w, h] = SHEETS[drawing.sheet.size] || SHEETS.A4;
  if (drawing.sheet.orient === 'landscape') [w, h] = [h, w];
  const m = Math.max(0, Number(drawing.sheet.margin) || 0), tile = drawing.grid.tile, n = drawing.grid.n;
  const cols = Math.max(1, Math.floor((w - 2 * m) / tile)), rows = Math.max(1, Math.floor((h - 2 * m) / tile));
  return { w, h, cols, rows, n, tile, f: tile / n, x0: (w - cols * tile) / 2, y0: (h - rows * tile) / 2, I: cols * n, J: rows * n };
}

export const toMm = (L, [i, j]) => [L.x0 + i * L.f, L.y0 + j * L.f];

export function snap(L, [x, y]) {
  const c = (v, hi) => Math.min(hi, Math.max(0, v));
  return [c(Math.round((x - L.x0) / L.f), L.I), c(Math.round((y - L.y0) / L.f), L.J)];
}

export const inGrid = (L, [i, j]) => i >= 0 && j >= 0 && i <= L.I && j <= L.J;

// Every lattice point from a to b: diagonal steps while both coordinates differ, then straight steps.
export function pathBetween(a, b) {
  const out = [[a[0], a[1]]]; let [i, j] = a;
  while (i !== b[0] || j !== b[1]) {
    i += Math.sign(b[0] - i); j += Math.sign(b[1] - j);
    out.push([i, j]);
  }
  return out;
}

export function strokePath(stroke) {
  const pts = stroke.points; if (!pts.length) return [];
  const out = [[pts[0][0], pts[0][1]]];
  for (let k = 1; k < pts.length; k++) out.push(...pathBetween(out.at(-1), pts[k]).slice(1));
  return out;
}
