import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import opentype from 'opentype.js';
import { DepthIdBuffer } from '../pool/raster.mjs';
import { makeProjector, renderScene, buildFrame, sampleVisible, waterline } from '../pool/render.mjs';
import { mergeScene, defaultDraft } from '../pool/scene.mjs';
import { makeWater } from '../pool/water.mjs';
import { darkness, rankOf, THRESHOLD } from '../pool/density.mjs';

const buf = fs.readFileSync('C:/Windows/Fonts/ariblk.ttf');
const font = opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));

const FLAT = { amp: 0, ripples: false };
const shape = (o) => ({ id: 's', type: 'shape', kind: 'sphere', size: [4, 4, 4], puffed: true, puff: 0.35,
  x: 0, z: 0, turn: 0, tilt: [0, 0], draft: 1.2, hatch: 'outline', angle: 45, outline: true, pen: 'p1', ...o });
const glyph = (o) => ({ id: 'g', type: 'glyph', char: 'O', size: 10, x: 0, z: 0, turn: 0, tilt: [0, 0], draft: 0.4,
  puff: { height: 1.6, radius: 1.2 }, hatch: 'outline', angle: 45, outline: true, pen: 'p1', ...o });
const TWO_PENS = [{ id: 'p1', name: 'black', color: '#222222' }, { id: 'p2', name: 'red', color: '#cc2222' }];

const pointsOf = (pl) => { const out = []; for (let i = 0; i < pl.length; i += 2) out.push([pl[i], pl[i + 1]]); return out; };
const strokeLength = (pl) => { let L = 0; for (let i = 2; i < pl.length; i += 2) L += Math.hypot(pl[i] - pl[i - 2], pl[i + 1] - pl[i - 1]); return L; };
const timed = (label, f) => { const t0 = performance.now(); const r = f(); console.log(`${label}: ${(performance.now() - t0).toFixed(0)} ms`); return r; };

// Longest stretch (mm) along any stroke that stays within `dist` of one other stroke -> { len, at, a, b }.
// Strokes that run beside each other on paper merge into one thick line.
function crowding(strokes, dist) {
  const CELL = 1, grid = new Map(), segs = [];
  const key = (i, j) => i * 100000 + j;
  strokes.forEach((pl, si) => {
    for (let i = 2; i < pl.length; i += 2) {
      const sg = [pl[i - 2], pl[i - 1], pl[i], pl[i + 1], si];
      const n = segs.push(sg) - 1;
      const i0 = Math.floor((Math.min(sg[0], sg[2]) - dist) / CELL), i1 = Math.floor((Math.max(sg[0], sg[2]) + dist) / CELL);
      const j0 = Math.floor((Math.min(sg[1], sg[3]) - dist) / CELL), j1 = Math.floor((Math.max(sg[1], sg[3]) + dist) / CELL);
      for (let a = i0; a <= i1; a++) for (let b = j0; b <= j1; b++) {
        const k = key(a, b);
        if (!grid.has(k)) grid.set(k, []);
        grid.get(k).push(n);
      }
    }
  });
  const segDist = (x, y, [ax, ay, bx, by]) => {
    const ex = bx - ax, ey = by - ay, ll = ex * ex + ey * ey;
    const t = ll > 0 ? Math.max(0, Math.min(1, ((x - ax) * ex + (y - ay) * ey) / ll)) : 0;
    return Math.hypot(x - ax - t * ex, y - ay - t * ey);
  };
  let worst = { len: 0 };
  strokes.forEach((pl, si) => {
    const run = new Map(); // other stroke -> current run length
    let px = pl[0], py = pl[1];
    for (let i = 2; i < pl.length; i += 2) {
      const n = Math.max(1, Math.ceil(Math.hypot(pl[i] - px, pl[i + 1] - py) / 0.1));
      for (let m = 1; m <= n; m++) {
        const x = px + ((pl[i] - px) * m) / n, y = py + ((pl[i + 1] - py) * m) / n;
        const step = Math.hypot(pl[i] - px, pl[i + 1] - py) / n;
        const near = new Set();
        for (const sn of grid.get(key(Math.floor(x / CELL), Math.floor(y / CELL))) || []) {
          const sg = segs[sn];
          if (sg[4] !== si && segDist(x, y, sg) < dist) near.add(sg[4]);
        }
        for (const o of [...run.keys()]) if (!near.has(o)) run.delete(o);
        for (const o of near) {
          const len = (run.get(o) || 0) + step;
          run.set(o, len);
          if (len > worst.len) worst = { len, at: [x.toFixed(1), y.toFixed(1)], a: si, b: o };
        }
      }
      px = pl[i]; py = pl[i + 1];
    }
  });
  return worst;
}

// ---- buffer ----------------------------------------------------------------------------------------

function square(b, x0, y0, x1, y1, z, id) {
  b.drawTriangle(x0, y0, z, x1, y0, z, x1, y1, z, id);
  b.drawTriangle(x0, y0, z, x1, y1, z, x0, y1, z, id);
}

test('buffer gap', () => {
  const b = new DepthIdBuffer(200, 200);
  square(b, 0, 0, 200, 200, 20, 0); // water behind everything
  square(b, 20, 20, 180, 180, 10, 2); // farther object
  square(b, 20, 20, 100, 180, 5, 1); // nearer object covers the left half
  square(b, 140, 30, 175, 60, 3, 0); // a wave crest in front of id 2
  b.finish();

  // visibility
  assert.ok(b.visible(50.5, 100.5, 5, 1, 0.1));
  assert.ok(!b.visible(50.5, 100.5, 10, 2, 0.1), 'id 2 hidden behind id 1');
  assert.ok(b.visible(150.5, 100.5, 10, 2, 0.1));
  assert.ok(b.visible(150.5, 100.5, 9, 2, 0.1), 'in front of its own surface counts as visible');
  assert.ok(!b.visible(150.5, 100.5, 12, 2, 0.1), 'behind its own surface beyond tol');
  assert.ok(b.visible(99.5, 100.5, 10, 2, 0.1), 'neighbour pixel of own id');

  // id 2 near id 1's edge (x = 100)
  assert.ok(b.gapHidden(110.5, 100.5, 2, 18), '10 px from the nearer edge is hidden');
  assert.ok(!b.gapHidden(125.5, 100.5, 2, 18), '25 px is not');
  assert.ok(b.gapHidden(110.5, 178.5, 2, 18), 'also next to its own silhouette over water');
  for (const x of [99.5, 95.5, 85.5]) assert.ok(!b.gapHidden(x, 100.5, 1, 18), `own points at ${x}`);
  // the water square in front of id 2 never hides id 2 by gap
  assert.ok(!b.gapHidden(135.5, 45.5, 2, 18));
  assert.ok(!b.gapHidden(150.5, 65.5, 2, 18));
  // water lines keep the gap to every object
  assert.ok(b.gapHidden(10.5, 100.5, 0, 18), 'water next to id 1');
  assert.ok(b.gapHidden(190.5, 100.5, 0, 18), 'water next to id 2');
  assert.ok(!b.gapHidden(10.5, 100.5, 1, 18));
});

test('buffer depth is perspective-correct', () => {
  const b = new DepthIdBuffer(100, 100);
  // a quad whose left edge is at depth 1 and right edge at depth 3: at screen-x midway 1/z interpolates
  b.drawTriangle(0, 0, 1, 100, 0, 3, 100, 100, 3, 1);
  b.drawTriangle(0, 0, 1, 100, 100, 3, 0, 100, 1, 1);
  b.finish();
  assert.ok(b.visible(50, 50, 1.5, 1, 0.02));
  assert.ok(!b.visible(50, 50, 2.0, 1, 0.02));
});

// ---- projector ---------------------------------------------------------------------------------------

test('projector maps the target to the sheet centre and drops points behind the camera', () => {
  const scene = mergeScene({});
  const p = makeProjector(scene);
  const [sx, sy, d] = p.project([0, 0, 0]);
  assert.ok(Math.abs(sx - 105) < 1e-6 && Math.abs(sy - 148.5) < 1e-6);
  assert.ok(Math.abs(d - Math.hypot(28, 55)) < 1e-6);
  assert.equal(p.project([0, 28, 60]), null);
  assert.equal(p.pxPerMm, 10);
  const up = p.project([0, 1, 0]);
  assert.ok(up[1] < sy, 'y up in the world is up on the sheet');
});

// ---- renderer --------------------------------------------------------------------------------------

test('single sphere', () => {
  const scene = mergeScene({ water: FLAT, objects: [shape()] });
  const r = timed('single sphere', () => renderScene(scene, { font }));
  assert.deepEqual(r.sheet, { w: 210, h: 297 });
  const lines = r.pens.p1;
  assert.ok(lines.length > 10, `${lines.length} polylines`);
  for (const pl of lines) {
    assert.ok(pl instanceof Float64Array);
    for (const [x, y] of pointsOf(pl)) assert.ok(x >= 15 && x <= 195 && y >= 15 && y <= 282, `${x},${y}`);
    assert.ok(strokeLength(pl) >= 1 - 1e-9);
  }
});

test('hatch follows the light: no lines in the highlight, dense ones in shadow', () => {
  // hatch only (no outline stroke): every drawn point is a surviving hatch sample of the sphere
  const scene = mergeScene({ water: FLAT, objects: [shape({ outline: false, hatch: 'outline' })] });
  const frame = buildFrame(scene, { font });
  const item = frame.items[0], cam = scene.camera.position;
  const r = renderScene(scene, { font });
  // visible surface samples of the finest family by darkness band -> how many are drawn
  const drawn = new Set();
  for (const pl of r.pens.p1) for (const [x, y] of pointsOf(pl)) drawn.add(`${Math.round(x * 2)},${Math.round(y * 2)}`);
  const near = ([x, y]) => {
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) if (drawn.has(`${Math.round(x * 2) + a},${Math.round(y * 2) + b}`)) return true;
    return false;
  };
  const bands = { highlight: [0, 0], lit: [0, 0], shadow: [0, 0] };
  for (const line of item.body.families.outline) {
    for (let i = 0; i < line.pts.length; i += 3) {
      const p = item.toWorld([line.pts[i], line.pts[i + 1], line.pts[i + 2]]);
      const n = item.normalToWorld([line.nrm[i], line.nrm[i + 1], line.nrm[i + 2]]);
      const v = cam.map((c, j) => c - p[j]), vl = Math.hypot(...v);
      if ((n[0] * v[0] + n[1] * v[1] + n[2] * v[2]) / vl < 0.3 || !sampleVisible(frame, item, p)) continue;
      const d = darkness(n, frame.L);
      const band = d === 0 ? 'highlight' : d < THRESHOLD[1] ? 'lit' : d >= THRESHOLD[0] ? 'shadow' : null;
      if (!band || (band === 'lit' && rankOf(line.k) !== 2)) continue;
      bands[band][0]++;
      if (near(frame.proj.project(p))) bands[band][1]++;
    }
  }
  const frac = (b) => bands[b][1] / bands[b][0];
  assert.ok(bands.highlight[0] > 20 && bands.lit[0] > 20 && bands.shadow[0] > 20, JSON.stringify(bands));
  assert.ok(frac('highlight') < 0.2, `highlight ${JSON.stringify(bands.highlight)}`);
  assert.ok(frac('lit') > 0.6, `lit, every 4th line ${JSON.stringify(bands.lit)}`);
  assert.ok(frac('shadow') > 0.6, `shadow ${JSON.stringify(bands.shadow)}`);
});

test('a letter under the default light is hatched, not only outlined', () => {
  const scene = mergeScene({ water: FLAT, objects: [glyph({ char: 'O', size: 6.5, puff: { height: 1.1, radius: 0.8 }, outline: false })] });
  const r = renderScene(scene, { font });
  const total = r.pens.p1.reduce((a, pl) => a + strokeLength(pl), 0);
  assert.ok(r.pens.p1.length >= 10 && total > 100, `${r.pens.p1.length} hatch strokes, ${total.toFixed(0)} mm`);
});

// convex hull (monotone chain) and distance from a point to it (negative inside)
function hull(pts) {
  const p = [...pts].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], hi = [];
  for (const q of p) { while (lo.length >= 2 && cross(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
  for (const q of p.reverse()) { while (hi.length >= 2 && cross(hi[hi.length - 2], hi[hi.length - 1], q) <= 0) hi.pop(); hi.push(q); }
  return [...lo.slice(0, -1), ...hi.slice(0, -1)];
}
function hullDistance(h, [x, y]) {
  let inside = true, best = Infinity;
  for (let i = 0; i < h.length; i++) {
    const a = h[i], b = h[(i + 1) % h.length];
    const ex = b[0] - a[0], ey = b[1] - a[1];
    if (ex * (y - a[1]) - ey * (x - a[0]) < 0) inside = false;
    const t = Math.max(0, Math.min(1, ((x - a[0]) * ex + (y - a[1]) * ey) / (ex * ex + ey * ey)));
    best = Math.min(best, Math.hypot(x - a[0] - t * ex, y - a[1] - t * ey));
  }
  return inside ? -best : best;
}

// box A in front (nearer the camera), box B behind and to the right (not touching: where B pokes through A
// the nearest-boundary label of the gap rule is B's own edge, a known limitation); both above the water
const boxes = (penB) => mergeScene({
  water: FLAT, pens: TWO_PENS,
  objects: [
    shape({ id: 'a', kind: 'box', puffed: false, x: 0, z: 2, draft: -0.5, hatch: 'surface', pen: 'p1' }),
    shape({ id: 'b', kind: 'box', puffed: false, x: 2, z: -2.5, draft: -0.5, hatch: 'surface', pen: penB }),
  ],
});
function hullOfA(scene) {
  const frame = buildFrame(scene, { font });
  const P = frame.items[0].world.positions, pts = [];
  for (let i = 0; i < P.length; i += 3) pts.push(frame.proj.project([P[i], P[i + 1], P[i + 2]]));
  return hull(pts.map(([x, y]) => [x, y]));
}

test('hatch lines do not converge into solid fill (apex, pole, ring hole, beside silhouettes)', () => {
  const light = { azimuth: 135, elevation: 45 };
  const cases = [
    shape({ kind: 'cone', puffed: false, hatch: 'surface' }),
    shape({ kind: 'cone', puffed: false, hatch: 'outline' }),
    shape({ kind: 'sphere', puffed: false, hatch: 'surface' }),
    shape({ kind: 'sphere', puffed: false, hatch: 'outline' }),
    shape({ kind: 'ring', size: [6.5, 2, 6.5], puffed: true, hatch: 'surface', draft: 0.7, turn: 20 }),
    shape({ kind: 'ring', size: [6.5, 2, 6.5], puffed: true, hatch: 'outline', draft: 0.7, turn: 20 }),
  ];
  for (const o of cases) {
    const r = renderScene(mergeScene({ water: FLAT, light, objects: [o] }), { font });
    assert.ok(r.pens.p1.length > 10, `${o.kind} ${o.hatch}: ${r.pens.p1.length} strokes`);
    const w = crowding(r.pens.p1, 0.4);
    assert.ok(w.len <= 1, `${o.kind} ${o.hatch}: strokes ${w.a} and ${w.b} run within 0.4 mm for ${w.len.toFixed(2)} mm at ${w.at}`);
  }
});

test('ripple sections neither pile up into bands nor break into dashes', () => {
  const waters = [
    { camera: { position: [0, 34, 66], target: [0, 0, 0] }, water: { seed: 3, waves: 3, amp: 0.4, length: 14, dir: 20 } },
    { water: {} }, // the defaults
    { camera: { position: [0, 8, 60], target: [0, 2, 0] }, water: { seed: 5, waves: 4, amp: 0.6, length: 10, dir: 70 } },
  ];
  for (const w of waters) {
    const r = timed('ripples', () => renderScene(mergeScene(w), { font }));
    const lines = r.pens.p1, label = JSON.stringify(w.water);
    assert.ok(lines.length > 30, `${label}: ${lines.length} strokes`);
    const c = crowding(lines, 0.3);
    assert.ok(c.len <= 2, `${label}: strokes ${c.a} and ${c.b} within 0.3 mm for ${c.len.toFixed(2)} mm at ${c.at}`);
    // no dashes: nearly all ink is in strokes longer than 5 mm
    const total = lines.reduce((a, pl) => a + strokeLength(pl), 0);
    const short = lines.filter((pl) => strokeLength(pl) < 5).reduce((a, pl) => a + strokeLength(pl), 0);
    assert.ok(short / total < 0.03, `${label}: ${(100 * short / total).toFixed(1)}% of the ripple ink in dashes`);
  }
});

test('overlap', () => {
  const scene = boxes('p2');
  const r = renderScene(scene, { font });
  const h = hullOfA(scene);
  assert.ok(r.pens.p1.length > 0 && r.pens.p2.length > 0);
  let near = 0;
  for (const pl of r.pens.p2) {
    for (const p of pointsOf(pl)) {
      const d = hullDistance(h, p);
      assert.ok(d >= 1.7, `B point ${p} at ${d.toFixed(2)} mm from A`);
      if (d < 3) near++;
    }
  }
  assert.ok(near > 0, 'B has lines right up to the gap');
});

test('same pen still gets the gap', () => {
  const scene = boxes('p1');
  const r = renderScene(scene, { font });
  const h = hullOfA(scene);
  let near = 0;
  for (const pl of r.pens.p1) {
    for (const p of pointsOf(pl)) {
      const d = hullDistance(h, p);
      // A's own lines lie on or inside its hull; B's stop short of it
      assert.ok(d <= 0.3 || d >= 1.7, `point ${p} at ${d.toFixed(2)} mm from A`);
      if (d >= 1.7 && d < 3) near++;
    }
  }
  assert.ok(near > 0);
});

test('submerged', () => {
  const under = renderScene(mergeScene({ water: FLAT, objects: [shape({ draft: 12 })] }), { font });
  assert.equal(under.pens.p1.length, 0);

  const scene = mergeScene({ water: FLAT, objects: [shape({ draft: -8 })] });
  const r = renderScene(scene, { font });
  assert.ok(r.pens.p1.length > 0);
  const frame = buildFrame(scene, { font });
  const w = makeWater(scene.water);
  assert.equal(waterline(frame.items[0].world.positions, frame.items[0].body.indices, w).length, 0);

  // and floating normally the waterline exists and lies on the water
  const f2 = buildFrame(mergeScene({ water: { amp: 0.5, ripples: false }, objects: [shape()] }), { font });
  const w2 = makeWater(f2.scene.water);
  const wl = waterline(f2.items[0].world.positions, f2.items[0].body.indices, w2);
  assert.ok(wl.length > 0);
  for (const line of wl) for (let i = 0; i < line.length; i += 3) {
    assert.ok(Math.abs(line[i + 1] - w2.height(line[i], line[i + 2])) < 0.05);
  }
});

test('a new letter and a new shape on the default water both sit in it (waterline)', () => {
  const scene = mergeScene({
    objects: [
      { id: 'g', type: 'glyph', char: 'P', size: 6.5, x: -4, z: 0, turn: 0, tilt: [0, 0], puff: { height: 1.1, radius: 0.8 },
        hatch: 'outline', angle: 45, outline: true, pen: 'p1' },
      { id: 's', type: 'shape', kind: 'box', size: [4, 4, 4], puffed: true, puff: 0.35, x: 5, z: 0, turn: 0, tilt: [0, 0],
        hatch: 'surface', angle: 45, outline: true, pen: 'p1' },
    ].map((o) => ({ ...o, draft: defaultDraft(o) })),
  });
  assert.ok(scene.objects[0].draft > 0 && scene.objects[1].draft > 0);
  // a range of positions on the default (wavy) water
  for (const dx of [0, 3.7, 9.1, 15.3]) {
    const s = { ...scene, objects: scene.objects.map((o) => ({ ...o, x: o.x + dx, z: o.z - dx / 2 })) };
    const frame = buildFrame(s, { font });
    assert.equal(frame.items.length, 2);
    for (const it of frame.items) {
      const wl = waterline(it.world.positions, it.body.indices, frame.water);
      const n = wl.reduce((a, l) => a + l.length / 3, 0);
      assert.ok(n > 20, `${it.obj.id} at +${dx}: ${n} waterline points`);
    }
  }
});

test('horizon in frame', () => {
  const scene = mergeScene({
    camera: { fov: 35, position: [0, 3, 40], target: [0, 2, 0] },
    water: { ripples: true, pen: 'p1' }, pens: TWO_PENS,
    objects: [shape({ pen: 'p2' })],
  });
  const r = timed('horizon', () => renderScene(scene, { font }));
  const proj = makeProjector(scene);
  const yh = proj.project([0, 3, 40 - 1e7])[1];
  assert.ok(yh > 15 && yh < 282, 'horizon is on the sheet');
  assert.ok(r.pens.p1.length > 10);
  for (const pl of r.pens.p1) {
    const pts = pointsOf(pl);
    for (const [x, y] of pts) assert.ok(x >= 15 && x <= 195 && y >= 15 && y <= 282);
    for (let i = 1; i < pts.length; i++) {
      const [a, b] = [pts[i - 1], pts[i]];
      if ((a[1] - yh) * (b[1] - yh) < 0) assert.ok(Math.hypot(b[0] - a[0], b[1] - a[1]) <= 5, 'wraps around the horizon');
    }
  }
});

test('letters', () => {
  const scene = mergeScene({
    water: { ripples: false }, pens: TWO_PENS,
    objects: [glyph({ id: 'h', char: 'H', x: -4.5, pen: 'p1' }), glyph({ id: 'i', char: 'I', x: 3, pen: 'p2' })],
  });
  const cache = new Map();
  const a = timed('letters', () => renderScene(scene, { font, glyphCache: cache }));
  assert.ok(a.pens.p1.length > 5 && a.pens.p2.length > 5);
  const b = renderScene(scene, { font });
  const plain = (r) => JSON.stringify(Object.entries(r.pens).map(([k, v]) => [k, v.map((pl) => [...pl])]));
  assert.equal(plain(a), plain(b));
});

test('rim of an inflated letter stays visible (lifted hatch samples)', () => {
  // far camera -> coarse step -> coarse mesh at the rim, where hatch samples sit well above the mesh
  const scene = mergeScene({
    camera: { position: [0, 330, 50], target: [0, 0, 0] }, water: FLAT,
    objects: [glyph({ char: 'O', size: 40 })],
  });
  const frame = buildFrame(scene, { font });
  const item = frame.items[0];
  assert.ok(item.step >= 0.4, `coarse step ${item.step}`);
  const cam = scene.camera.position;
  let rim = 0, ok = 0;
  for (const line of item.body.families.outline) {
    for (let i = 0; i < line.pts.length; i += 3) {
      const local = [line.pts[i], line.pts[i + 1], line.pts[i + 2]];
      if (local[1] > 0.85 * 1.6) continue; // near the rim only
      const p = item.toWorld(local), n = item.normalToWorld([line.nrm[i], line.nrm[i + 1], line.nrm[i + 2]]);
      const v = [cam[0] - p[0], cam[1] - p[1], cam[2] - p[2]], l = Math.hypot(...v);
      if ((n[0] * v[0] + n[1] * v[1] + n[2] * v[2]) / l < 0.2) continue; // facing the camera
      rim++;
      if (sampleVisible(frame, item, p)) ok++;
    }
  }
  assert.ok(rim > 100, `${rim} rim samples`);
  assert.ok(ok / rim > 0.9, `${ok}/${rim} visible`);
});

test('big objects close to the camera keep the finest hatch spacing on paper', () => {
  for (const size of [20, 30]) {
    const scene = mergeScene({ water: FLAT, objects: [shape({ puffed: false, size: [size, size, size], draft: size / 2 })] });
    const frame = buildFrame(scene, { font });
    const item = frame.items[0];
    const depth = frame.proj.project([0, 0, 0])[2];
    const mm = item.step * frame.proj.mmPerWorld(depth);
    assert.ok(mm <= scene.hatch.spacing + 1e-9, `size ${size}: ${mm.toFixed(3)} mm`);
    assert.ok(mm > scene.hatch.spacing * 0.95, `size ${size}: only rounded down a little (${mm.toFixed(3)})`);
  }
});

test('empty families, flat shapes and degenerate objects do not break the renderer', () => {
  const scene = mergeScene({
    water: { ripples: true, rings: 2 },
    objects: [
      shape({ id: 'thin', kind: 'cylinder', size: [8, 0.05, 8], draft: 0.02 }), // ~130k triangles
      shape({ id: 'flat', kind: 'box', puffed: false, size: [6, 0.05, 6], x: -8 }),
      shape({ id: 'behind', x: 0, z: 80 }), // behind the camera
      glyph({ id: 'space', char: ' ' }),
      glyph({ id: 'tiny', char: 'i', size: 0.01, x: 6 }),
    ],
  });
  const r = timed('degenerate', () => renderScene(scene, { font }));
  assert.ok(r.pens.p1.length > 0);
  // no font -> glyph objects are skipped
  assert.doesNotThrow(() => renderScene(mergeScene({ objects: [glyph()] }), {}));
});
