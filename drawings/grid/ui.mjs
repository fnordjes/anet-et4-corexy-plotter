// Grid Editor UI: SVG view of the sheet, click-to-draw strokes, random strokes, pens, undo, save/load, export.
import { newDrawing, normalize, layout, toMm, snap, strokePath, inGrid, newId } from './model.mjs';
import { randomStroke, DEFAULT_RANDOM } from './random.mjs';
import { exportFiles } from './export.mjs';

const $ = (id) => document.getElementById(id);
const svg = $('paper'), NS = 'http://www.w3.org/2000/svg';
const STORE = 'grid-editor-drawing';

let drawing = load() || newDrawing();
let activePen = drawing.pens[0].id, selected = null, current = null, hover = null;
const undoStack = [], redoStack = [];

function load() { try { const s = localStorage.getItem(STORE); return s ? normalize(JSON.parse(s)) : null; } catch { return null; } }
function persist() { try { localStorage.setItem(STORE, JSON.stringify(drawing)); } catch { /* storage full or off */ } }

// Every change goes through here: snapshot for undo, then apply.
function change(fn) {
  const before = JSON.stringify(drawing); fn();
  if (JSON.stringify(drawing) !== before) {      // no undo step for a change that changed nothing
    undoStack.push(before); if (undoStack.length > 200) undoStack.shift();
    redoStack.length = 0;
  }
  persist(); syncControls(); render();
}
function undo() { if (!undoStack.length) return; redoStack.push(JSON.stringify(drawing)); drawing = normalize(JSON.parse(undoStack.pop())); after(); }
function redo() { if (!redoStack.length) return; undoStack.push(JSON.stringify(drawing)); drawing = normalize(JSON.parse(redoStack.pop())); after(); }
function after() { if (!drawing.strokes.some((s) => s.id === selected)) selected = null; current = null; persist(); syncControls(); render(); }

const penOf = (id) => drawing.pens.find((p) => p.id === id) || drawing.pens[0];
const el = (tag, attrs) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
const pts = (L, path) => path.map((p) => toMm(L, p).map((v) => v.toFixed(2)).join(',')).join(' ');

function render() {
  const L = layout(drawing);
  svg.setAttribute('viewBox', `-6 -6 ${L.w + 12} ${L.h + 12}`);
  svg.replaceChildren();
  svg.append(el('rect', { class: 'sheet', x: 0, y: 0, width: L.w, height: L.h }));
  const grid = el('g', {});
  const [gx0, gy0] = toMm(L, [0, 0]), [gx1, gy1] = toMm(L, [L.I, L.J]);
  for (let i = 0; i <= L.I; i++) { const x = toMm(L, [i, 0])[0]; grid.append(el('line', { class: i % L.n ? 'fine' : 'tileline', x1: x, y1: gy0, x2: x, y2: gy1 })); }
  for (let j = 0; j <= L.J; j++) { const y = toMm(L, [0, j])[1]; grid.append(el('line', { class: j % L.n ? 'fine' : 'tileline', x1: gx0, y1: y, x2: gx1, y2: y })); }
  // tile lines on top of the fine ones
  [...grid.querySelectorAll('.tileline')].forEach((n) => grid.append(n));
  svg.append(grid);
  const sel = drawing.strokes.find((s) => s.id === selected);
  if (sel) svg.append(el('polyline', { class: 'sel', points: pts(L, strokePath(sel)) }));
  for (const s of drawing.strokes) svg.append(el('polyline', { class: 'stroke', stroke: penOf(s.pen).colour, points: pts(L, strokePath(s)) }));
  if (current) {
    const colour = penOf(activePen).colour;
    svg.append(el('polyline', { class: 'stroke', stroke: colour, points: pts(L, strokePath({ points: current })) }));
    if (hover) svg.append(el('polyline', { class: 'rubber', stroke: colour, points: pts(L, strokePath({ points: [current.at(-1), hover] })) }));
  }
  if (hover) { const [x, y] = toMm(L, hover); svg.append(el('circle', { class: 'cursor', cx: x, cy: y, r: Math.min(1.2, L.f / 2.5) })); }
  status(L);
}

function status(L) {
  const outside = drawing.strokes.filter((s) => strokePath(s).some((p) => !inGrid(L, p))).length;
  $('status').innerHTML = `${drawing.strokes.length} strokes · ${L.cols} × ${L.rows} tiles · fine spacing ${L.f.toFixed(2)} mm` +
    (L.tile < drawing.grid.tile ? `\n<span class="warn">tile shrunk to ${L.tile.toFixed(1)} mm to fit inside the margin</span>` : '') +
    (current ? `\ndrawing: ${current.length} point${current.length > 1 ? 's' : ''}` : '') +
    (outside ? `\n<span class="warn">${outside} stroke${outside > 1 ? 's' : ''} outside the grid: clipped on export</span>` : '');
}

function syncControls() {
  $('size').value = drawing.sheet.size; $('orient').value = drawing.sheet.orient; $('margin').value = drawing.sheet.margin;
  $('tile').value = drawing.grid.tile; $('n').value = drawing.grid.n;
  if (!drawing.pens.some((p) => p.id === activePen)) activePen = drawing.pens[0].id;
  const box = $('pens'); box.replaceChildren();
  for (const p of drawing.pens) {
    const b = document.createElement('button');
    b.innerHTML = `<span class="swatch" style="background:${p.colour}"></span>${p.name}`;
    if (p.id === activePen) b.classList.add('active');
    b.onclick = () => {
      activePen = p.id;
      const s = drawing.strokes.find((x) => x.id === selected);
      if (s && s.pen !== p.id) change(() => { s.pen = p.id; }); else { syncControls(); render(); }
    };
    box.append(b);
  }
}

// ---- pointer

function lattice(ev) {
  const pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY;
  const m = svg.getScreenCTM(); if (!m) return null;
  const { x, y } = pt.matrixTransform(m.inverse());
  return { mm: [x, y], ij: snap(layout(drawing), [x, y]) };
}

function segDist(p, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy;
  const t = l2 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)) : 0;
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
}

function hit(mm) {
  const L = layout(drawing); let best = null, bd = 1.5;
  for (let k = drawing.strokes.length - 1; k >= 0; k--) {
    const path = strokePath(drawing.strokes[k]).map((p) => toMm(L, p));
    for (let q = 0; q < path.length; q++) {
      const d = path.length === 1 ? Math.hypot(mm[0] - path[0][0], mm[1] - path[0][1]) : q ? segDist(mm, path[q - 1], path[q]) : Infinity;
      if (d < bd) { bd = d; best = drawing.strokes[k].id; }
    }
  }
  return best;
}

svg.addEventListener('mousemove', (ev) => { const h = lattice(ev); hover = h && h.ij; render(); });
svg.addEventListener('mouseleave', () => { hover = null; render(); });
svg.addEventListener('click', (ev) => {
  const h = lattice(ev); if (!h) return;
  if (current) {
    const last = current.at(-1);
    if (last[0] !== h.ij[0] || last[1] !== h.ij[1]) current.push(h.ij);
  } else {
    const id = ev.shiftKey ? null : hit(h.mm);
    if (id) selected = id; else { selected = null; current = [h.ij]; }
  }
  render();
});
svg.addEventListener('dblclick', (ev) => { ev.preventDefault(); finish(); });

function finish() {
  if (!current) return;
  const points = current; current = null;
  if (points.length < 2) { render(); return; }
  const s = { id: newId(), pen: activePen, kind: 'manual', points };
  change(() => { drawing.strokes.push(s); selected = s.id; });
}

document.addEventListener('keydown', (ev) => {
  if (ev.target.matches('input, select')) return;
  if (ev.key === 'Enter') { finish(); ev.preventDefault(); }
  else if (ev.key === 'Escape') { current = null; selected = null; render(); }
  else if (ev.key === 'Backspace') {
    if (current) { current.pop(); if (!current.length) current = null; render(); ev.preventDefault(); }
  } else if (ev.key === 'Delete') {
    if (selected) change(() => { drawing.strokes = drawing.strokes.filter((s) => s.id !== selected); selected = null; });
  } else if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'z') { ev.shiftKey ? redo() : undo(); ev.preventDefault(); }
  else if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'y') { redo(); ev.preventDefault(); }
});

// ---- random strokes

function randomParams() {
  const steps = [1, 2, 3].filter((k) => $(`r-s${k}`).checked);
  const dirs = ['h', 'v', 'd'].filter((k) => $(`r-${k}`).checked);
  const fmin = Math.min(1, Math.max(0, Number($('r-fmin').value) || 0)), fmax = Math.min(1, Math.max(fmin, Number($('r-fmax').value) || 0));
  return { ...DEFAULT_RANDOM, tiles: Math.max(1, Number($('r-tiles').value) | 0), fillMin: fmin, fillMax: fmax,
    steps: steps.length ? steps : [1], dirs: dirs.length ? dirs : ['h'], seed: Number($('r-seed').value) | 0 };
}

$('add-random').onclick = () => {
  const params = randomParams();
  const s = { id: newId(), pen: activePen, kind: 'random', params, points: randomStroke(layout(drawing), params) };
  change(() => { drawing.strokes.push(s); selected = s.id; });
  $('r-seed').value = params.seed + 1;
};

$('reroll').onclick = () => {
  const s = drawing.strokes.find((x) => x.id === selected);
  if (!s || s.kind !== 'random') return;
  change(() => {
    s.params = { ...(s.params || randomParams()), seed: Math.floor(Math.random() * 1e6) };
    s.points = randomStroke(layout(drawing), s.params);
  });
};

// ---- sheet and grid

const num = (id, lo, hi, fallback) => { const v = Number($(id).value); return Number.isFinite(v) ? Math.min(hi, Math.max(lo, v)) : fallback; };
for (const id of ['size', 'orient', 'margin', 'tile', 'n']) $(id).addEventListener('change', () => change(() => {
  drawing.sheet = { size: $('size').value, orient: $('orient').value, margin: num('margin', 0, 80, 15) };
  drawing.grid = { tile: num('tile', 2, 300, 20), n: Math.round(num('n', 1, 40, 6)) };
}));

// ---- files

function download(filename, text, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type })); a.download = filename;
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const name = () => $('name').value.trim() || 'grid';

$('save').onclick = () => download(`${name()}.json`, JSON.stringify(drawing, null, 1), 'application/json');
$('load').onclick = () => $('file').click();
$('file').onchange = async () => {
  const f = $('file').files[0]; if (!f) return;
  try {
    const obj = JSON.parse(await f.text());
    change(() => { drawing = normalize(obj); selected = null; current = null; });
    $('name').value = f.name.replace(/\.json$/i, '');
  } catch (e) { $('status').textContent = `Could not read ${f.name}: ${e.message}`; }
  $('file').value = '';
};
$('export').onclick = async () => {
  const { files, clipped } = exportFiles(drawing, name());
  for (const f of files) { download(f.filename, f.text, 'image/svg+xml'); await new Promise((r) => setTimeout(r, 250)); }
  render();
  $('status').innerHTML += `\nexported ${files.length} files` + (clipped ? `, <span class="warn">${clipped} stroke(s) clipped</span>` : '');
};
$('undo').onclick = undo; $('redo').onclick = redo;
$('clear').onclick = () => change(() => { const d = newDrawing(); drawing.strokes = d.strokes; selected = null; current = null; });

syncControls(); render();
