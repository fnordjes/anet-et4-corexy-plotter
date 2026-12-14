// Scene schema, defaults and small lookups. Plain ES module: runs in Node and the browser.

export const DEFAULT_SCENE = {
  version: 1,
  sheet: { size: 'A4', orientation: 'portrait', margin: 15 },
  camera: { fov: 35, position: [0, 28, 55], target: [0, 0, 0] },
  light: { azimuth: 135, elevation: 45 },
  hatch: { spacing: 0.6, gap: 1.8, minStroke: 1 },
  water: { seed: 1, waves: 3, amp: 0.5, length: 16, dir: 0, follow: 1,
           ripples: true, rippleStep: 1.5, rings: 0, ringStep: 1.2, pen: 'p1' },
  font: { name: '' },
  pens: [{ id: 'p1', name: 'black', color: '#222222' }],
  objects: [],
};

const REPLACED = new Set(['objects', 'pens']);
const clone = v => JSON.parse(JSON.stringify(v));
const isPlain = v => v !== null && typeof v === 'object' && !Array.isArray(v);

function merge(base, over) {
  const out = clone(base);
  for (const k of Object.keys(over || {})) {
    if (isPlain(out[k]) && isPlain(over[k])) out[k] = merge(out[k], over[k]);
    else out[k] = clone(over[k]);
  }
  return out;
}

// Deep merge onto a clone of the defaults; `objects` and `pens` are replaced, not merged.
export function mergeScene(partial = {}) {
  const rest = {};
  for (const k of Object.keys(partial)) if (!REPLACED.has(k)) rest[k] = partial[k];
  const out = merge(DEFAULT_SCENE, rest);
  for (const k of REPLACED) if (partial[k] !== undefined) out[k] = clone(partial[k]);
  return out;
}

const SHEETS = { A4: [210, 297], A3: [297, 420] };

export function sheetSize(sheet) {
  const [a, b] = SHEETS[sheet.size] || SHEETS.A4;
  return sheet.orientation === 'landscape' ? { w: b, h: a } : { w: a, h: b };
}

export function penOf(scene, penId) {
  return scene.pens.find(p => p.id === penId) || scene.pens[0];
}
