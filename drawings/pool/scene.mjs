// Scene schema, defaults, limits and small lookups. Plain ES module: runs in Node and the browser.
import { KINDS } from './shapes.mjs';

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

// Deep merge onto a clone of the defaults; `objects` and `pens` are replaced, not merged. Anything but a plain
// object counts as {}.
export function mergeScene(partial = {}) {
  if (!isPlain(partial)) partial = {};
  const rest = {};
  for (const k of Object.keys(partial)) if (!REPLACED.has(k)) rest[k] = partial[k];
  const out = merge(DEFAULT_SCENE, rest);
  for (const k of REPLACED) if (partial[k] !== undefined) out[k] = clone(partial[k]);
  return out;
}

// ---- limits: the same ranges as the editor's inputs ---------------------------------------------------------
// [min, max, integer?]. A zero step or spacing would hang the renderer, so loaded scenes are clamped too.

export const LIMITS = {
  'sheet.margin': [0, 60],
  'camera.fov': [10, 80],
  'light.azimuth': [0, 360], 'light.elevation': [5, 89],
  'hatch.spacing': [0.3, 5], 'hatch.gap': [0, 10], 'hatch.minStroke': [0, 10],
  'water.seed': [1, Infinity, true], 'water.waves': [0, 8, true], 'water.amp': [0, 2], 'water.length': [2, 60],
  'water.dir': [0, 360], 'water.follow': [0, 1],
  'water.rippleStep': [0.2, 20], 'water.rings': [0, 20, true], 'water.ringStep': [0.2, 20],
};
export const OBJECT_LIMITS = {
  size: [0.2, 200], puffHeight: [0.05, 50], puffRadius: [0.05, 50], shapePuff: [0, 1],
  angle: [-180, 180], turn: [-360, 360], tilt: [-45, 45], draft: [-50, 50],
};
const OBJECT_DEFAULTS = { x: 0, z: 0, turn: 0, angle: 45 };

// Draft of a new object: a letter sinks 0.4 of its underside depth (0.6 of the puff height), a shape 0.35 of
// its height.
export function defaultDraft(o) {
  const d = o.type === 'glyph' ? 0.4 * 0.6 * ((o.puff && o.puff.height) || 0) : 0.35 * ((Array.isArray(o.size) && o.size[1]) || 0);
  return r3(d);
}

const finite = (v, d) => (typeof v === 'number' && Number.isFinite(v) ? v : d);
const clampTo = (v, [lo, hi, int], d) => {
  const c = Math.min(hi, Math.max(lo, finite(v, d)));
  return int ? Math.round(c) : c;
};
const getPath = (root, path) => path.split('.').reduce((o, k) => (o == null ? undefined : o[k]), root);
const setPath = (root, path, v) => { const ks = path.split('.'), last = ks.pop(); ks.reduce((o, k) => o[k], root)[last] = v; };
const r3 = (x) => Math.round(x * 1000) / 1000;
// pen and scene names end up in file names
export const safeName = (s) => String(s).replace(/[^A-Za-z0-9_-]/g, '');
// rings thicker than this are degenerate
export const ringTubeLimit = (size) => r3(0.9 * Math.min(size[0], size[2]));

// A merged scene -> a copy with every value inside the editor's limits (unknown objects dropped, pens named
// for file names, objects on existing pens). Idempotent.
export function sanitizeScene(scene) {
  const S = merge(DEFAULT_SCENE, isPlain(scene) ? scene : {});
  for (const [p, lim] of Object.entries(LIMITS)) setPath(S, p, clampTo(getPath(S, p), lim, getPath(DEFAULT_SCENE, p)));
  S.water.ripples = !!S.water.ripples;
  if (!['A4', 'A3'].includes(S.sheet.size)) S.sheet.size = 'A4';
  if (S.sheet.orientation !== 'landscape') S.sheet.orientation = 'portrait';
  for (const k of ['position', 'target']) {
    const v = S.camera[k];
    S.camera[k] = [0, 1, 2].map((i) => finite(Array.isArray(v) ? v[i] : NaN, DEFAULT_SCENE.camera[k][i]));
  }
  if (!isPlain(S.font) || typeof S.font.name !== 'string') S.font = { name: '' };
  if (!Array.isArray(S.pens) || !S.pens.some(isPlain)) S.pens = clone(DEFAULT_SCENE.pens);
  S.pens = S.pens.filter(isPlain).map((pen, i) => ({
    ...pen,
    id: String(pen.id || `p${i + 1}`),
    name: safeName(pen.name || '') || `pen${i + 1}`,
    color: /^#[0-9a-f]{6}$/i.test(pen.color) ? pen.color : '#222222',
  }));
  const hasPen = (id) => S.pens.some((p) => p.id === id);
  if (!hasPen(S.water.pen)) S.water.pen = S.pens[0].id;
  const L = OBJECT_LIMITS;
  S.objects = (Array.isArray(S.objects) ? S.objects : [])
    .filter((o) => isPlain(o) && (o.type === 'glyph' ? typeof o.char === 'string' : o.type === 'shape' && KINDS.includes(o.kind)))
    .map((o, i) => {
      o = { ...o, id: String(o.id || `o${i + 1}`) };
      for (const [k, d] of Object.entries(OBJECT_DEFAULTS)) o[k] = L[k] ? clampTo(o[k], L[k], d) : finite(o[k], d);
      o.tilt = [0, 1].map((j) => clampTo(Array.isArray(o.tilt) ? o.tilt[j] : 0, L.tilt, 0));
      if (o.hatch !== 'surface') o.hatch = 'outline';
      o.outline = o.outline !== false;
      if (!hasPen(o.pen)) o.pen = S.pens[0].id;
      if (o.type === 'glyph') {
        o.size = clampTo(o.size, L.size, 6.5);
        const pf = isPlain(o.puff) ? o.puff : {};
        o.puff = { height: clampTo(pf.height, L.puffHeight, 1.1), radius: clampTo(pf.radius, L.puffRadius, 0.8) };
      } else {
        o.size = [0, 1, 2].map((j) => clampTo(Array.isArray(o.size) ? o.size[j] : NaN, L.size, 4));
        if (o.kind === 'ring') o.size[1] = Math.min(o.size[1], ringTubeLimit(o.size));
        o.puffed = !!o.puffed;
        o.puff = clampTo(o.puff, L.shapePuff, 0.35);
      }
      o.draft = clampTo(o.draft, L.draft, defaultDraft(o)); // scenes from before `draft` get the default
      delete o.float;
      return o;
    });
  return S;
}

const SHEETS = { A4: [210, 297], A3: [297, 420] };

export function sheetSize(sheet) {
  const [a, b] = SHEETS[sheet.size] || SHEETS.A4;
  return sheet.orientation === 'landscape' ? { w: b, h: a } : { w: a, h: b };
}

export function penOf(scene, penId) {
  return scene.pens.find(p => p.id === penId) || scene.pens[0];
}
