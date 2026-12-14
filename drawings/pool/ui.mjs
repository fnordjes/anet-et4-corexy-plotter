// The Pool Editor page: panel bindings, shaded placing view (three.js), line preview, save/load and export.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import opentype from 'opentype.js';
import { DEFAULT_SCENE as DEFAULTS, mergeScene, sheetSize, penOf } from './scene.mjs';
import { textGlyphs } from './glyphs.mjs';
import { inflateGlyph } from './inflate.mjs';
import { makeShape, KINDS } from './shapes.mjs';
import { poseObject } from './float.mjs';
import { makeWater } from './water.mjs';
import { lightVector } from './density.mjs';
import { renderScene } from './render.mjs';
import { exportFiles } from './svg.mjs';

const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
const DEG = Math.PI / 180;
const r3 = (x) => Math.round(x * 1000) / 1000;
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
// pen and scene names end up in file names
const safeName = (s) => String(s).replace(/[^A-Za-z0-9_-]/g, '');
const STORE = 'pool-editor-v1';
const RENDER_DELAY = 400; // ms after the last edit before the line preview is recomputed
const MIN_SIZE = 0.2;

// ---- state -----------------------------------------------------------------------------------------

let S = mergeScene();
let name = 'pool-scene';
try {
  const saved = JSON.parse(localStorage.getItem(STORE) || 'null');
  if (saved && saved.scene) { S = mergeScene(saved.scene); name = safeName(saved.name || '') || name; }
} catch { /* a broken autosave just starts a new scene */ }
let font = null, fontFile = '';
let selId = null;
let mode = 'shaded';
const glyphCache = new Map(); // glyph bodies of the line renderer, by key (see render.mjs)

const objById = (id) => S.objects.find((o) => o.id === id) || null;
const selObj = () => objById(selId);
// the loaded font, if it is the one the scene asks for (a loaded scene may name a font that is not cached)
const activeFont = () => (font && fontFile === S.font.name ? font : null);
const getPath = (root, path) => path.split('.').reduce((o, k) => o[k], root);
const setPath = (root, path, v) => { const ks = path.split('.'), last = ks.pop(); ks.reduce((o, k) => o[k], root)[last] = v; };
const status = (msg) => { $('#status').textContent = msg; };

function newId(prefix) {
  const used = new Set(S.objects.map((o) => o.id).concat(S.pens.map((p) => p.id)));
  let n = 1;
  while (used.has(prefix + n)) n++;
  return prefix + n;
}

// every edit ends here: autosave, and keep the line preview current
function changed() {
  try { localStorage.setItem(STORE, JSON.stringify({ name, scene: S })); } catch { /* storage full or off */ }
  if (mode === 'lines') scheduleRender();
}

// ---- fonts: bytes kept in IndexedDB under the file name --------------------------------------------

function fontDB() {
  return new Promise((res, rej) => {
    const q = indexedDB.open('pool-editor', 1);
    q.onupgradeneeded = () => q.result.createObjectStore('fonts');
    q.onsuccess = () => res(q.result);
    q.onerror = () => rej(q.error);
  });
}
async function fontPut(key, bytes) {
  const db = await fontDB();
  await new Promise((res, rej) => {
    const tx = db.transaction('fonts', 'readwrite');
    tx.objectStore('fonts').put(bytes, key);
    tx.oncomplete = res; tx.onerror = () => rej(tx.error);
  });
}
async function fontGet(key) {
  const db = await fontDB();
  return new Promise((res, rej) => {
    const q = db.transaction('fonts').objectStore('fonts').get(key);
    q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error);
  });
}

function useFont(bytes, file) {
  font = opentype.parse(bytes);
  fontFile = file;
  S.font.name = file;
  glyphCache.clear();
  updateFontHint();
  syncObjects();
}

function updateFontHint() {
  const h = $('#fontHint');
  const want = S.font.name;
  if (activeFont()) {
    const full = (font.names.fullName && (font.names.fullName.en || Object.values(font.names.fullName)[0])) || '';
    h.textContent = `${full ? full + ' · ' : ''}${fontFile}`;
    h.classList.remove('warn');
  } else {
    h.textContent = want ? `choose ${want}` : 'Choose a .ttf or .otf file, e.g. from C:/Windows/Fonts.';
    h.classList.toggle('warn', !!want);
  }
}

async function ensureFont() {
  if (!S.font.name && font) S.font.name = fontFile; // a scene without a font name takes the loaded one
  const want = S.font.name;
  if (want && want !== fontFile) {
    try {
      const bytes = await fontGet(want);
      if (bytes) useFont(bytes, want);
    } catch (e) { console.warn('font cache:', e); }
  }
  updateFontHint();
  syncObjects();
  renderProps();
}

$('#fontFile').addEventListener('change', async (e) => {
  const f = e.target.files[0];
  e.target.value = '';
  if (!f) return;
  const bytes = await f.arrayBuffer();
  try { useFont(bytes, f.name); } catch (err) { status(`Could not read ${f.name}: ${err.message}`); return; }
  try { await fontPut(f.name, bytes); } catch (err) { console.warn('font cache:', err); }
  changed();
});

// ---- three.js: the shaded placing view --------------------------------------------------------------

const view = $('#view');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
view.prepend(renderer.domElement);
const SKY = 0xdfe6ea;
const scene3 = new THREE.Scene();
scene3.background = new THREE.Color(SKY);
scene3.fog = new THREE.Fog(SKY, 100, 300);
const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 5000);
const orbit = new OrbitControls(camera, renderer.domElement);
orbit.maxPolarAngle = Math.PI / 2 - 0.02; // stay above the water
const sun = new THREE.DirectionalLight(0xffffff, 2.2);
scene3.add(sun, new THREE.HemisphereLight(0xffffff, 0x50606c, 1.1));
const objGroup = new THREE.Group();
scene3.add(objGroup);
const waterMat = new THREE.MeshLambertMaterial({ color: 0x8fb3c9 });
let waterMesh = null, waterCentre = [0, 0], waterSize = 0;

function updateLight() {
  sun.position.fromArray(lightVector(S.light.azimuth, S.light.elevation)).multiplyScalar(100);
}

function buildWater() {
  if (waterMesh) { scene3.remove(waterMesh); waterMesh.geometry.dispose(); }
  const w = makeWater(S.water);
  const dist = new THREE.Vector3().fromArray(S.camera.position).distanceTo(new THREE.Vector3().fromArray(S.camera.target));
  waterSize = Math.max(160, 12 * S.water.length, 4 * dist);
  const N = 320;
  waterCentre = [Math.round(S.camera.target[0]), Math.round(S.camera.target[2])];
  const g = new THREE.PlaneGeometry(waterSize, waterSize, N, N);
  g.rotateX(-Math.PI / 2);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i) + waterCentre[0], z = p.getZ(i) + waterCentre[1];
    p.setXYZ(i, x, w.height(x, z), z);
  }
  g.computeVertexNormals();
  waterMesh = new THREE.Mesh(g, waterMat);
  scene3.add(waterMesh);
  scene3.fog.far = waterSize / 2;
  scene3.fog.near = waterSize / 6;
}

// Bodies for the view: the same generators as the renderer, at a coarse fixed step (only the mesh is used).
const geoCache = new Map();
function bodyKey(o) {
  return o.type === 'glyph'
    ? ['g', fontFile, o.char, o.size, o.puff.height, o.puff.radius].join('|')
    : ['s', o.kind, o.size.join(','), o.puffed, o.puff].join('|');
}
function viewBody(o) {
  const key = bodyKey(o);
  if (geoCache.has(key)) return geoCache.get(key);
  let body = null;
  if (o.type === 'glyph') {
    if (!activeFont()) return null; // not cached: the glyph appears once its font is chosen
    const g = textGlyphs(font, o.char, o.size)[0];
    const step = o.size / 20;
    if (g) body = inflateGlyph(g.polygons, { height: o.puff.height, radius: o.puff.radius, step, sample: step });
  } else {
    const step = Math.max(...o.size) / 24;
    body = makeShape(o.kind, { size: o.size, puffed: o.puffed, puff: o.puff, step, sample: step });
  }
  let entry = null;
  if (body && body.indices.length) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(body.positions, 3));
    geo.setIndex(new THREE.BufferAttribute(body.indices, 1));
    geo.computeVertexNormals();
    entry = { bbox: body.bbox, geo };
  }
  if (geoCache.size > 300) { for (const e of geoCache.values()) if (e) e.geo.dispose(); geoCache.clear(); }
  geoCache.set(key, entry);
  return entry;
}

const mats = new Map();
function matFor(o) {
  const color = penOf(S, o.pen).color, sel = o.id === selId, key = `${color}|${sel}`;
  if (!mats.has(key)) {
    const c = new THREE.Color(color).lerp(new THREE.Color(0xffffff), 0.45);
    mats.set(key, new THREE.MeshLambertMaterial({ color: c, emissive: sel ? 0x2448c7 : 0x000000, emissiveIntensity: sel ? 0.45 : 0 }));
  }
  return mats.get(key);
}

const meshById = new Map();
function poseMesh(m, o, water) {
  m.matrix.copy(poseObject(o, m.userData.bbox, water, S.water.follow));
  m.matrixWorldNeedsUpdate = true;
}
function syncObjects() {
  objGroup.clear();
  meshById.clear();
  const water = makeWater(S.water);
  for (const o of S.objects) {
    const e = viewBody(o);
    if (!e) continue;
    const m = new THREE.Mesh(e.geo, matFor(o));
    m.matrixAutoUpdate = false;
    m.userData = { id: o.id, bbox: e.bbox };
    poseMesh(m, o, water);
    objGroup.add(m);
    meshById.set(o.id, m);
  }
}

// The view camera shows the sheet's vertical extent inside the frame: same position and target as the
// scene camera, a wider fov so that the frame (fitted into the view) matches the scene camera's picture.
function frameRect() {
  const w = view.clientWidth, h = view.clientHeight, sh = sheetSize(S.sheet), pad = 28;
  const k = Math.max(0.01, Math.min((w - 2 * pad) / sh.w, (h - 2 * pad) / sh.h));
  return { x: (w - sh.w * k) / 2, y: (h - sh.h * k) / 2, w: sh.w * k, h: sh.h * k, k, w0: w, h0: h };
}
function layoutView() {
  const f = frameRect();
  if (!f.w0 || !f.h0) return;
  renderer.setSize(f.w0, f.h0);
  camera.aspect = f.w0 / f.h0;
  camera.fov = (2 * Math.atan(Math.tan((S.camera.fov * DEG) / 2) * (f.h0 / f.h))) / DEG;
  camera.updateProjectionMatrix();
  const m = S.sheet.margin * f.k;
  $('#frame').innerHTML =
    `<path fill="rgba(30,34,40,.28)" fill-rule="evenodd" d="M0 0H${f.w0}V${f.h0}H0Z M${f.x} ${f.y}h${f.w}v${f.h}h${-f.w}Z"/>` +
    `<rect x="${f.x}" y="${f.y}" width="${f.w}" height="${f.h}" fill="none" stroke="#fff" stroke-width="1"/>` +
    `<rect x="${f.x + m}" y="${f.y + m}" width="${Math.max(0, f.w - 2 * m)}" height="${Math.max(0, f.h - 2 * m)}" fill="none" stroke="#2448c7" stroke-width="1" stroke-dasharray="5 4"/>`;
  Object.assign($('#paper').style, { left: `${f.x}px`, top: `${f.y}px`, width: `${f.w}px`, height: `${f.h}px` });
}
new ResizeObserver(layoutView).observe(view);

function applyCamera() {
  camera.position.fromArray(S.camera.position);
  orbit.target.fromArray(S.camera.target);
  layoutView();
  orbit.update();
  $('#fov').value = S.camera.fov;
  $('#fovOut').textContent = `${Math.round(S.camera.fov)}°`;
}
orbit.addEventListener('change', () => {
  S.camera.position = camera.position.toArray().map(r3);
  S.camera.target = orbit.target.toArray().map(r3);
});
orbit.addEventListener('end', () => {
  const t = S.camera.target;
  if (Math.hypot(t[0] - waterCentre[0], t[2] - waterCentre[1]) > waterSize / 8) buildWater();
  changed();
});
$('#fov').addEventListener('input', (e) => {
  const nf = +e.target.value, of = S.camera.fov;
  const t = new THREE.Vector3().fromArray(S.camera.target);
  const dir = new THREE.Vector3().fromArray(S.camera.position).sub(t);
  dir.multiplyScalar(Math.tan((of * DEG) / 2) / Math.tan((nf * DEG) / 2));
  S.camera.fov = nf;
  S.camera.position = t.add(dir).toArray().map(r3);
  applyCamera();
  changed();
});

// ---- picking and dragging on the water ---------------------------------------------------------------

const ray = new THREE.Raycaster();
const WATER_PLANE = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
function setRay(e) {
  const r = renderer.domElement.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
}
const groundPoint = (e) => { setRay(e); return ray.ray.intersectPlane(WATER_PLANE, new THREE.Vector3()); };
function pick(e) {
  setRay(e);
  const hit = ray.intersectObjects(objGroup.children, false)[0];
  return hit ? hit.object.userData.id : null;
}

let drag = null, down = null;
// capture phase: decides before OrbitControls whether this press orbits or drags an object
view.addEventListener('pointerdown', (e) => {
  if (mode !== 'shaded' || e.button !== 0 || e.target !== renderer.domElement) return;
  down = [e.clientX, e.clientY];
  const id = pick(e), p = id && groundPoint(e);
  if (!id || !p) return;
  select(id);
  const o = selObj();
  orbit.enabled = false;
  drag = { o, turn: e.shiftKey, p0: p, x0: o.x, z0: o.z, turn0: o.turn || 0, a0: Math.atan2(p.z - o.z, p.x - o.x) };
  renderer.domElement.setPointerCapture(e.pointerId);
}, { capture: true });
renderer.domElement.addEventListener('pointermove', (e) => {
  if (!drag) return;
  const p = groundPoint(e);
  if (!p) return;
  const o = drag.o;
  if (drag.turn) {
    // turn rotates about +y, which moves a point at angle a = atan2(z, x) to a - turn
    const a = Math.atan2(p.z - o.z, p.x - o.x);
    o.turn = Math.round((drag.turn0 + (drag.a0 - a) / DEG) % 360);
  } else {
    o.x = r3(drag.x0 + p.x - drag.p0.x);
    o.z = r3(drag.z0 + p.z - drag.p0.z);
  }
  const m = meshById.get(o.id);
  if (m) poseMesh(m, o, makeWater(S.water));
  updatePropFields();
});
function endPointer(e) {
  if (drag) {
    drag = null;
    orbit.enabled = true;
    changed();
  } else if (down && e.type === 'pointerup' && Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 4 && !pick(e)) {
    select(null);
  }
  down = null;
}
renderer.domElement.addEventListener('pointerup', endPointer);
renderer.domElement.addEventListener('pointercancel', endPointer);

renderer.setAnimationLoop(() => { if (mode === 'shaded') renderer.render(scene3, camera); });

// ---- objects: add, list, select, delete, properties ---------------------------------------------------

function addLetters() {
  const text = $('#text').value;
  if (!text.trim()) return;
  if (!activeFont()) { status(S.font.name ? `choose ${S.font.name} first` : 'Choose a font first.'); return; }
  const size = 6.5, gs = textGlyphs(font, text, size);
  if (!gs.length) return;
  const xs = gs.map((g) => g.origin[0]), ys = gs.map((g) => g.origin[1]);
  const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2;
  const [tx, , tz] = S.camera.target, pen = S.pens[0].id;
  let last = null;
  for (const g of gs) {
    // glyph plane (gx, gy) lies as world (x, -z): the row reads left to right from the default camera
    last = {
      id: newId('g'), type: 'glyph', char: g.char, size,
      x: r3(tx + g.origin[0] - cx), z: r3(tz - (g.origin[1] - cy)), turn: 0, tilt: [0, 0], float: 0.8,
      puff: { height: 1.1, radius: 0.8 }, hatch: 'outline', angle: 45, outline: true, pen,
    };
    S.objects.push(last);
  }
  syncObjects();
  select(last.id);
  changed();
}
$('#addText').onclick = addLetters;
$('#text').addEventListener('keydown', (e) => { if (e.key === 'Enter') addLetters(); });

function addShape(kind) {
  const size = kind === 'ring' ? [6.5, 2, 6.5] : [4, 4, 4];
  const [tx, , tz] = S.camera.target;
  const o = {
    id: newId(kind), type: 'shape', kind, size, puffed: true, puff: 0.35,
    x: r3(tx), z: r3(tz), turn: 0, tilt: [0, 0], float: r3(0.4 * size[1]),
    hatch: 'surface', angle: 45, outline: true, pen: S.pens[0].id,
  };
  S.objects.push(o);
  syncObjects();
  select(o.id);
  changed();
}
$('#shapes').innerHTML = KINDS.map((k) => `<button data-kind="${k}">${k[0].toUpperCase() + k.slice(1)}</button>`).join('');
$('#shapes').addEventListener('click', (e) => { const b = e.target.closest('[data-kind]'); if (b) addShape(b.dataset.kind); });

const label = (o) => (o.type === 'glyph' ? `Letter “${o.char}”` : `${o.kind[0].toUpperCase() + o.kind.slice(1)}${o.puffed ? ', puffed' : ''}`);
function renderList() {
  $('#objList').innerHTML = S.objects.map((o) =>
    `<li data-id="${esc(o.id)}" class="${o.id === selId ? 'on' : ''}"><span class="dot" style="background:${esc(penOf(S, o.pen).color)}"></span>` +
    `<span class="lbl">${esc(label(o))}</span><button class="x" data-del title="Delete" aria-label="Delete ${esc(label(o))}">×</button></li>`).join('');
}
$('#objList').addEventListener('click', (e) => {
  const li = e.target.closest('li');
  if (!li) return;
  if (e.target.closest('[data-del]')) deleteObj(li.dataset.id); else select(li.dataset.id);
});

function select(id) {
  selId = id && objById(id) ? id : null;
  for (const o of S.objects) { const m = meshById.get(o.id); if (m) m.material = matFor(o); }
  renderList();
  renderProps();
}
function deleteObj(id) {
  S.objects = S.objects.filter((o) => o.id !== id);
  if (selId === id) selId = null;
  syncObjects();
  select(selId);
  changed();
}
addEventListener('keydown', (e) => {
  if (e.target.closest('input,textarea,select')) return;
  if ((e.key === 'Delete' || e.key === 'Backspace') && selId) { e.preventDefault(); deleteObj(selId); }
  else if (e.key === 'Escape') select(null);
});

const penOptions = () => S.pens.map((p) => `<option value="${esc(p.id)}">${esc(p.name)}</option>`).join('');
const numIn = (p, a = {}) => `<input type="number" data-op="${p}" step="${a.step ?? 0.1}"${a.min !== undefined ? ` min="${a.min}"` : ''}${a.max !== undefined ? ` max="${a.max}"` : ''}${a.int ? ' data-int' : ''}>`;
const row = (lbl, html) => `<div class="row two"><label>${lbl}</label>${html}</div>`;
function renderProps() {
  const o = selObj(), el = $('#props');
  if (!o) { el.innerHTML = '<p class="hint">Select an object in the list or in the view.</p>'; return; }
  let h = row('Pen', `<select data-op="pen">${penOptions()}</select>`);
  if (o.type === 'glyph') {
    h += row('Size', numIn('size', { min: MIN_SIZE, max: 200 }));
    h += row('Puff h / r', `<div class="duo">${numIn('puff.height', { min: 0.05, max: 50, step: 0.05 })}${numIn('puff.radius', { min: 0.05, max: 50, step: 0.05 })}</div>`);
  } else {
    h += row('Size x y z', `<div class="trio">${[0, 1, 2].map((i) => numIn(`size.${i}`, { min: MIN_SIZE, max: 200 })).join('')}</div>`);
    h += row('Form', `<div class="seg" data-oseg="puffed"><button data-v="true">Puffed</button><button data-v="false">Plain</button></div>`);
    h += `<div class="row${o.puffed ? '' : ' off'}"><label>Puff</label><input type="range" data-op="puff" min="0" max="1" step="0.05"><output></output></div>`;
  }
  h += row('Hatch', `<div class="seg" data-oseg="hatch"><button data-v="outline">Outline</button><button data-v="surface">Surface</button></div>`);
  h += row('Hatch angle °', numIn('angle', { step: 5, min: -180, max: 180 }));
  h += `<label class="chk"><input type="checkbox" data-op="outline"> Outline stroke</label>`;
  h += row('Position x z', `<div class="duo">${numIn('x')}${numIn('z')}</div>`);
  h += row('Float', numIn('float', { min: -50, max: 50 }));
  h += row('Turn °', numIn('turn', { step: 5, min: -360, max: 360 }));
  h += row('Tilt x z °', `<div class="duo">${numIn('tilt.0', { step: 1, min: -45, max: 45 })}${numIn('tilt.1', { step: 1, min: -45, max: 45 })}</div>`);
  if (o.type === 'shape' && o.kind === 'ring') h += '<p class="hint">Ring: y is the tube thickness, kept below the smaller of x and z.</p>';
  if (o.type === 'glyph' && !activeFont()) h += '<p class="hint warn">Choose the font to see this letter.</p>';
  el.innerHTML = h;
  updatePropFields();
}
// skipFocused: leave the field being typed in alone (while dragging); after a change every field shows the
// stored value, clamped or restored
function updatePropFields(skipFocused = true) {
  const o = selObj();
  if (!o) return;
  for (const el of $$('#props [data-op]')) {
    if (skipFocused && el === document.activeElement) continue;
    const v = getPath(o, el.dataset.op);
    if (el.type === 'checkbox') el.checked = !!v; else el.value = v;
    const out = el.parentElement.querySelector('output');
    if (out) out.textContent = (+v).toFixed(2);
  }
  for (const g of $$('#props [data-oseg]')) {
    const v = String(o[g.dataset.oseg]);
    g.querySelectorAll('button').forEach((b) => b.classList.toggle('on', b.dataset.v === v));
  }
}

// a number input's value, clamped to its min/max (and rounded for data-int); null when not a number
function numberOf(el) {
  let v = +el.value;
  if (el.value === '' || !Number.isFinite(v)) return null;
  if (el.min !== '') v = Math.max(+el.min, v);
  if (el.max !== '') v = Math.min(+el.max, v);
  if ('int' in el.dataset) v = Math.round(v);
  return v;
}

function editObj(path, v) {
  const o = selObj();
  if (!o) return;
  setPath(o, path, v);
  if (o.type === 'shape' && o.kind === 'ring') {
    const lim = r3(0.9 * Math.min(o.size[0], o.size[2])); // thicker rings are degenerate
    if (o.size[1] > lim) o.size[1] = lim;
  }
  syncObjects();
  if (path === 'pen' || path === 'puffed') renderList();
  if (path === 'puffed') renderProps(); else updatePropFields(false);
  changed();
}
$('#props').addEventListener('change', (e) => {
  const el = e.target.closest('[data-op]');
  if (!el || el.type === 'range') return;
  const v = el.type === 'checkbox' ? el.checked : el.tagName === 'SELECT' ? el.value : numberOf(el);
  if (v === null) { updatePropFields(false); return; }
  editObj(el.dataset.op, v);
});
$('#props').addEventListener('input', (e) => {
  const el = e.target.closest('[data-op]');
  if (el && el.type === 'range') editObj(el.dataset.op, +el.value);
});
$('#props').addEventListener('click', (e) => {
  const b = e.target.closest('[data-oseg] button');
  if (!b) return;
  const key = b.closest('[data-oseg]').dataset.oseg;
  editObj(key, key === 'puffed' ? b.dataset.v === 'true' : b.dataset.v);
});

// ---- scene settings: water, light, sheet, hatch --------------------------------------------------------

const fmtOut = (p, v) => (p.startsWith('light.') || p === 'water.dir' ? `${v}°` : Number.isInteger(+v) ? `${v}` : (+v).toFixed(2));
function syncUI() {
  $('#name').value = name;
  $$('.penSel').forEach((s) => { s.innerHTML = penOptions(); });
  for (const el of $$('[data-bind]')) {
    const v = getPath(S, el.dataset.bind);
    if (el.type === 'checkbox') el.checked = !!v; else el.value = v;
    const out = el.parentElement.querySelector('output');
    if (out) out.textContent = fmtOut(el.dataset.bind, v);
  }
  for (const g of $$('[data-seg]')) {
    const v = getPath(S, g.dataset.seg);
    g.querySelectorAll('button').forEach((b) => b.classList.toggle('on', b.dataset.v === v));
  }
}
function sceneChanged(path) {
  if (path.startsWith('water.')) { buildWater(); syncObjects(); }
  if (path === 'water.pen') renderList();
  if (path.startsWith('light.')) updateLight();
  if (path.startsWith('sheet.')) layoutView();
  changed();
}
for (const el of $$('[data-bind]')) {
  el.addEventListener(el.type === 'range' ? 'input' : 'change', () => {
    const p = el.dataset.bind;
    let v;
    if (el.type === 'checkbox') v = el.checked;
    else if (el.tagName === 'SELECT') v = el.value;
    else {
      v = numberOf(el);
      if (v === null) { el.value = getPath(S, p); return; }
      el.value = v;
    }
    setPath(S, p, v);
    const out = el.parentElement.querySelector('output');
    if (out) out.textContent = fmtOut(p, v);
    sceneChanged(p);
  });
}
for (const g of $$('[data-seg]')) {
  g.addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    setPath(S, g.dataset.seg, b.dataset.v);
    syncUI();
    sceneChanged(g.dataset.seg);
  });
}

// ---- pens ------------------------------------------------------------------------------------------------

const PEN_COLOURS = ['#1f4fa0', '#f47a20', '#2a8a4a', '#c0392b', '#7b3fa0', '#222222'];
function renderPens() {
  $('#pens').innerHTML = S.pens.map((p, i) =>
    `<div class="pen" data-pen="${esc(p.id)}"><input type="color" value="${esc(p.color)}" aria-label="Colour of pen ${i + 1}">` +
    `<input type="text" value="${esc(p.name)}" spellcheck="false" aria-label="Name of pen ${i + 1}"><span>${i + 1}</span></div>`).join('');
}
function pensChanged() {
  const keep = selId;
  syncUI();
  syncObjects();
  select(keep);
  changed();
}
$('#pens').addEventListener('input', (e) => {
  const pen = S.pens.find((p) => p.id === e.target.closest('[data-pen]').dataset.pen);
  if (e.target.type === 'color') { pen.color = e.target.value; pensChanged(); }
  else if (e.target.type === 'text') {
    const v = safeName(e.target.value);
    if (v !== e.target.value) e.target.value = v;
  }
});
$('#pens').addEventListener('change', (e) => {
  if (e.target.type !== 'text') return;
  const pen = S.pens.find((p) => p.id === e.target.closest('[data-pen]').dataset.pen);
  const v = safeName(e.target.value);
  if (!v) { e.target.value = pen.name; return; }
  pen.name = v;
  pensChanged();
});
$('#addPen').onclick = () => {
  const id = newId('p'), n = S.pens.length;
  S.pens.push({ id, name: `pen${n + 1}`, color: PEN_COLOURS[n % PEN_COLOURS.length] });
  renderPens();
  pensChanged();
};

// ---- line preview: renderScene on the main thread, debounced, one render at a time -------------------------

let timer = 0, busy = null, queued = false, last = null; // last: { key, scene, result, ms }
const note = (t) => { $('#note').textContent = t; };
const nextPaint = () => new Promise((r) => requestAnimationFrame(() => setTimeout(r, 0)));
// the scene exactly as it is saved and as the CLI reads it back
function snapshot() {
  const text = JSON.stringify(S);
  return { key: `${fontFile}|${text}`, scene: mergeScene(JSON.parse(text)) };
}
function scheduleRender(ms = RENDER_DELAY) { clearTimeout(timer); timer = setTimeout(kick, ms); }
function kick() {
  if (busy) { queued = true; return; }
  busy = doRender().finally(() => {
    busy = null;
    if (queued) { queued = false; kick(); }
  });
}
async function doRender() {
  if (last && last.key === snapshot().key) { showLines(); return; }
  note('rendering…');
  await nextPaint();
  const { key, scene } = snapshot();
  try {
    if (glyphCache.size > 64) glyphCache.clear();
    const t0 = performance.now();
    const result = renderScene(scene, { font: activeFont(), glyphCache });
    last = { key, scene, result, ms: performance.now() - t0 };
    showLines();
  } catch (e) {
    console.error(e);
    note(`render failed: ${e.message}`);
  }
}
function showLines() {
  if (!last) return;
  const n = Object.values(last.result.pens).reduce((s, l) => s + l.length, 0);
  if (mode === 'lines') {
    const files = exportFiles(last.result, last.scene, name);
    $('#paper').innerHTML = files[files.length - 1].text; // the preview file, every pen in its colour
    note(`${n} strokes · ${Math.round(last.ms)} ms`);
  }
}
// waits for pending edits and any running render; -> a result for the current scene
async function currentResult() {
  clearTimeout(timer);
  while (busy) await busy;
  if (!last || last.key !== snapshot().key) kick();
  while (busy) await busy;
  if (!last || last.key !== snapshot().key) throw new Error('the render failed');
  return last;
}

function setMode(m) {
  mode = m;
  $$('#modeSeg button').forEach((b) => b.classList.toggle('on', b.dataset.v === m));
  const lines = m === 'lines';
  $('#lines').style.display = lines ? 'block' : 'none';
  $('#frame').style.display = renderer.domElement.style.display = lines ? 'none' : '';
  $('#viewHint').style.visibility = lines ? 'hidden' : '';
  if (lines) { layoutView(); scheduleRender(0); } else note('');
}
$('#modeSeg').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) setMode(b.dataset.v); });

// ---- save, load, export --------------------------------------------------------------------------------------

function download(filename, text, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type }));
  a.download = filename;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}
$('#name').addEventListener('change', (e) => {
  name = safeName(e.target.value) || 'pool-scene';
  e.target.value = name;
  changed();
});
$('#save').onclick = () => {
  download(`${name}.json`, `${JSON.stringify(S, null, 1)}\n`, 'application/json');
  status(`Saved ${name}.json`);
};
$('#loadFile').addEventListener('change', async (e) => {
  const f = e.target.files[0];
  e.target.value = '';
  if (!f) return;
  let data;
  try { data = JSON.parse(await f.text()); } catch (err) { status(`Could not read ${f.name}: ${err.message}`); return; }
  S = mergeScene(data);
  name = safeName(f.name.replace(/\.json$/i, '')) || 'pool-scene';
  selId = null;
  loadAll();
  await ensureFont();
  status(`Loaded ${f.name}`);
  changed();
});
$('#export').onclick = async () => {
  if (!activeFont() && S.objects.some((o) => o.type === 'glyph')) {
    status(`choose ${S.font.name || 'a font'} first: the letters need it`);
    return;
  }
  status('Rendering…');
  let r;
  try { r = await currentResult(); } catch (err) { status(`Export failed: ${err.message}`); return; }
  const files = exportFiles(r.result, r.scene, name);
  for (const f of files) {
    download(f.filename, f.text, 'image/svg+xml');
    await new Promise((res) => setTimeout(res, 150));
  }
  status(`Exported ${files.map((f) => f.filename).join(', ')}`);
  if (mode !== 'lines') note('');
};

// ---- start -------------------------------------------------------------------------------------------------

// Loaded and autosaved scenes get the same limits as the inputs (a zero step would hang the render).
const OBJ_DEFAULTS = { x: 0, z: 0, turn: 0, float: 0.8, angle: 45 };
const finite = (v, d) => (typeof v === 'number' && Number.isFinite(v) ? v : d);
const clamp = (v, lo, hi, d) => Math.min(hi, Math.max(lo, finite(v, d)));
function sanitizeScene() {
  for (const el of $$('[data-bind]')) {
    if (el.type !== 'number' && el.type !== 'range') continue;
    const p = el.dataset.bind, d = getPath(DEFAULTS, p);
    let v = clamp(getPath(S, p), el.min === '' ? -Infinity : +el.min, el.max === '' ? Infinity : +el.max, d);
    if ('int' in el.dataset) v = Math.round(v);
    setPath(S, p, v);
  }
  S.water.ripples = !!S.water.ripples;
  if (!['A4', 'A3'].includes(S.sheet.size)) S.sheet.size = 'A4';
  if (S.sheet.orientation !== 'landscape') S.sheet.orientation = 'portrait';
  S.hatch.minStroke = clamp(S.hatch.minStroke, 0, 10, DEFAULTS.hatch.minStroke);
  S.camera.fov = clamp(S.camera.fov, +$('#fov').min, +$('#fov').max, DEFAULTS.camera.fov);
  for (const k of ['position', 'target']) {
    const v = S.camera[k];
    S.camera[k] = [0, 1, 2].map((i) => finite(Array.isArray(v) ? v[i] : NaN, DEFAULTS.camera[k][i]));
  }
  if (!Array.isArray(S.pens) || !S.pens.length) S.pens = JSON.parse(JSON.stringify(DEFAULTS.pens));
  S.pens.forEach((pen, i) => {
    pen.id = String(pen.id || `p${i + 1}`);
    pen.name = safeName(pen.name || '') || `pen${i + 1}`;
    if (!/^#[0-9a-f]{6}$/i.test(pen.color)) pen.color = '#222222';
  });
  if (!Array.isArray(S.objects)) S.objects = [];
  S.objects = S.objects.filter((o) => o && (o.type === 'glyph' ? typeof o.char === 'string' : o.type === 'shape' && KINDS.includes(o.kind)));
  S.objects.forEach((o, i) => {
    o.id = String(o.id || `o${i + 1}`);
    for (const [k, d] of Object.entries(OBJ_DEFAULTS)) o[k] = finite(o[k], d);
    o.tilt = [0, 1].map((i) => clamp(Array.isArray(o.tilt) ? o.tilt[i] : 0, -45, 45, 0));
    if (o.hatch !== 'surface') o.hatch = 'outline';
    o.outline = o.outline !== false;
    if (!S.pens.some((p) => p.id === o.pen)) o.pen = S.pens[0].id;
    if (o.type === 'glyph') {
      o.size = clamp(o.size, MIN_SIZE, 200, 6.5);
      const pf = o.puff && typeof o.puff === 'object' ? o.puff : {};
      o.puff = { height: clamp(pf.height, 0.05, 50, 1.1), radius: clamp(pf.radius, 0.05, 50, 0.8) };
    } else {
      o.size = [0, 1, 2].map((i) => clamp(Array.isArray(o.size) ? o.size[i] : NaN, MIN_SIZE, 200, 4));
      if (o.kind === 'ring') o.size[1] = Math.min(o.size[1], r3(0.9 * Math.min(o.size[0], o.size[2])));
      o.puffed = !!o.puffed;
      o.puff = clamp(o.puff, 0, 1, 0.35);
    }
  });
}

function loadAll() {
  sanitizeScene();
  syncUI();
  renderPens();
  applyCamera();
  buildWater();
  updateLight();
  syncObjects();
  select(selId);
}
loadAll();
setMode('shaded');
ensureFont();
