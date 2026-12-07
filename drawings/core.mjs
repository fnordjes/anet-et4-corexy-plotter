// Scene engine taken from https://github.com/fnordjes/cube-scene-editor (index.html)
const DEFAULT_SCENE = {
  version: 1,
  gen: { seed: 7, count: 14, spread: [3.2, 1.4, 3.2], sizeMin: 0.9, sizeMax: 2.0, tilt: 0.5, spin: 1, stretch: 0 },
  style: { cube: '#f4efe6', shadow: '#1f2a44', background: '#d8cfbf', transparentBackground: false, seam: 1, cubes: 'fill', shadows: 'fill', lineWidth: 2, hidden: 'off' },
  light: { azimuth: 120, elevation: 52 },
  ground: { shadow: true, offset: 0 },
  camera: { fov: 38, position: [10.5, 8, 13], target: [0, 0, 0] },
  output: { width: 1200, height: 900 },
  cubes: []
};

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const r4 = x => Math.round(x * 1e4) / 1e4;

function randomCubes(gen) {
  const rnd = mulberry32((gen.seed | 0) || 1);
  const cubes = [];
  for (let i = 0; i < gen.count; i++) {
    const s = gen.sizeMin + (gen.sizeMax - gen.sizeMin) * rnd();
    const st = gen.stretch || 0;
    const sc = [rnd(), rnd(), rnd()].map(k => Math.max(0.02, s * (1 + st * (k * 2 - 1) * 0.75)));
    const p = [0, 1, 2].map(a => (rnd() * 2 - 1) * gen.spread[a]);
    const t = [rnd(), rnd(), rnd()];
    const r = [(t[0] * 2 - 1) * Math.PI * gen.tilt, (t[1] * 2 - 1) * Math.PI * gen.spin, (t[2] * 2 - 1) * Math.PI * gen.tilt];
    cubes.push({ p: p.map(r4), r: r.map(r4), s: sc.map(r4) });
  }
  return cubes;
}

// ---------- 2D helpers
function area(P) { let a = 0; for (let i = 0, n = P.length; i < n; i++) { const p = P[i], q = P[(i + 1) % n]; a += p[0] * q[1] - q[0] * p[1]; } return a / 2; }
function hull(pts) {
  const P = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (P.length < 3) return P;
  const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], up = [];
  for (const p of P) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 1e-12) lo.pop(); lo.push(p); }
  for (let i = P.length - 1; i >= 0; i--) { const p = P[i]; while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 1e-12) up.pop(); up.push(p); }
  lo.pop(); up.pop(); return lo.concat(up);
}
// Sutherland–Hodgman: clip `subject` by convex polygon `clip` (any winding)
function clipConvex(subject, clip) {
  const sg = area(clip) >= 0 ? 1 : -1;
  let out = subject;
  for (let i = 0; i < clip.length && out.length; i++) {
    const a = clip[i], b = clip[(i + 1) % clip.length], inp = out; out = [];
    const side = p => sg * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]));
    for (let j = 0; j < inp.length; j++) {
      const P = inp[j], Q = inp[(j + 1) % inp.length], sp = side(P), sq = side(Q);
      if (sp >= 0) out.push(P);
      if ((sp >= 0) !== (sq >= 0)) { const t = sp / (sp - sq); out.push([P[0] + (Q[0] - P[0]) * t, P[1] + (Q[1] - P[1]) * t]); }
    }
  }
  return out;
}

// mean width of a polygon ~ 2*area/perimeter; used to drop sub-pixel slivers
function thickness(P) { let per = 0; for (let i = 0; i < P.length; i++) { const p = P[i], q = P[(i + 1) % P.length]; per += Math.hypot(q[0] - p[0], q[1] - p[1]); } return per ? 2 * Math.abs(area(P)) / per : 0; }

// ---------- BSP
const EPS = 1e-6;
function splitPoly(poly, n, w, co, F, B) {
  let type = 0; const types = [];
  for (const v of poly.verts) { const t = n.dot(v) - w; const ty = t < -EPS ? 2 : t > EPS ? 1 : 0; type |= ty; types.push(ty); }
  if (type === 0) co.push(poly);
  else if (type === 1) F.push(poly);
  else if (type === 2) B.push(poly);
  else {
    const f = [], b = [], V = poly.verts, len = V.length;
    for (let i = 0; i < len; i++) {
      const j = (i + 1) % len, ti = types[i], tj = types[j], vi = V[i], vj = V[j];
      if (ti !== 2) f.push(vi);
      if (ti !== 1) b.push(vi);
      if ((ti | tj) === 3) {
        const t = (w - n.dot(vi)) / n.dot(vj.clone().sub(vi));
        const x = vi.clone().lerp(vj, t); f.push(x); b.push(x);
      }
    }
    if (f.length >= 3) F.push({ verts: f, face: poly.face });
    if (b.length >= 3) B.push({ verts: b, face: poly.face });
  }
}
function buildBSP(polys) {
  if (!polys.length) return null;
  // pick the splitter (among a few candidates) that cuts the fewest polygons
  let best = polys[0].face, bestCuts = Infinity;
  const step = Math.max(1, Math.floor(polys.length / 12));
  for (let k = 0; k < polys.length && bestCuts > 0; k += step) {
    const cf = polys[k].face; let cuts = 0;
    for (const p of polys) { let t = 0; for (const v of p.verts) { const d = cf.n.dot(v) - cf.w; t |= d < -EPS ? 2 : d > EPS ? 1 : 0; } if (t === 3) cuts++; }
    if (cuts < bestCuts) { bestCuts = cuts; best = cf; }
  }
  const { n, w } = best;
  const node = { n, w, polys: [], front: null, back: null }, F = [], B = [];
  for (const p of polys) splitPoly(p, n, w, node.polys, F, B);
  node.front = buildBSP(F); node.back = buildBSP(B);
  return node;
}
function backToFront(node, eye, out) {
  if (!node) return;
  if (node.n.dot(eye) - node.w >= 0) { backToFront(node.back, eye, out); out.push(...node.polys); backToFront(node.front, eye, out); }
  else { backToFront(node.front, eye, out); out.push(...node.polys); backToFront(node.back, eye, out); }
}

// part of convex solid on the positive side of plane n·x = w (its vertices)
function clipSolid(so, n, w) {
  const d = so.verts.map(v => n.dot(v) - w), pts = [];
  so.verts.forEach((v, i) => { if (d[i] > 1e-9) pts.push(v); });
  for (const [i, j] of CUBE_EDGES) if ((d[i] > 1e-9) !== (d[j] > 1e-9)) pts.push(so.verts[i].clone().lerp(so.verts[j], d[i] / (d[i] - d[j])));
  return pts;
}
const CUBE_EDGES = [];
for (let i = 0; i < 8; i++) for (const b of [1, 2, 4]) if (!(i & b)) CUBE_EDGES.push([i, i | b]);

function lightVector(THREE, light) {
  const az = light.azimuth * Math.PI / 180, el = light.elevation * Math.PI / 180;
  return new THREE.Vector3(Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az)).normalize();
}

function cubeSolids(THREE, cubes) {
  const V = THREE.Vector3;
  return cubes.map(c => {
    const m = new THREE.Matrix4().compose(new V().fromArray(c.p),
      new THREE.Quaternion().setFromEuler(new THREE.Euler(c.r[0], c.r[1], c.r[2])), new V().fromArray(c.s));
    const verts = [];
    for (let i = 0; i < 8; i++) verts.push(new V(i & 1 ? 0.5 : -0.5, i & 2 ? 0.5 : -0.5, i & 4 ? 0.5 : -0.5).applyMatrix4(m));
    return { verts, center: new V().setFromMatrixPosition(m) };
  });
}

function groundLevel(THREE, scene, solids) {
  solids = solids || cubeSolids(THREE, scene.cubes);
  let lo = Infinity;
  for (const s of solids) for (const v of s.verts) lo = Math.min(lo, v.y);
  return (isFinite(lo) ? lo : 0) - Math.max(0, scene.ground.offset || 0);
}

function buildSVG(THREE, scene, opts = {}) {
  const t0 = (typeof performance !== 'undefined' ? performance : Date).now();
  const V = THREE.Vector3;
  const W = Math.max(16, scene.output.width | 0), H = Math.max(16, scene.output.height | 0);
  const col = (c, d) => /^#[0-9a-f]{3,8}$/i.test(c || '') ? c : d;
  const st = { cube: col(scene.style.cube, '#ffffff'), shadow: col(scene.style.shadow, '#000000'), background: col(scene.style.background, '#ffffff'), transparentBackground: !!scene.style.transparentBackground, seam: scene.style.seam };
  const mode = {
    cubes: scene.style.cubes === 'wire' ? 'wire' : 'fill',
    shadows: ['fill', 'outline', 'off'].includes(scene.style.shadows) ? scene.style.shadows : 'fill',
    hidden: scene.style.hidden === 'dashed' ? 'dashed' : 'off'
  };
  const cam = new THREE.PerspectiveCamera(scene.camera.fov, W / H, 0.05, 1e5);
  cam.position.fromArray(scene.camera.position);
  cam.lookAt(new V().fromArray(scene.camera.target));
  cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  const eye = cam.position.clone(), camDir = cam.getWorldDirection(new V());
  const toL = lightVector(THREE, scene.light), L = toL.clone().negate();
  const tmp = new V();
  const proj = p => { tmp.copy(p).project(cam); return [(tmp.x + 1) * 0.5 * W, (1 - tmp.y) * 0.5 * H]; };
  const basis = n => { const a = Math.abs(n.x) < 0.9 ? new V(1, 0, 0) : new V(0, 1, 0); const u = new V().crossVectors(n, a).normalize(); return { u, v: new V().crossVectors(n, u) }; };

  const solids = cubeSolids(THREE, scene.cubes);

  // visible faces
  const faces = [];
  solids.forEach((so, ci) => {
    for (let a = 0; a < 3; a++) for (let side = 0; side < 2; side++) {
      const b = (a + 1) % 3, c = (a + 2) % 3, base = side << a;
      let vs = [base, base | (1 << b), base | (1 << b) | (1 << c), base | (1 << c)].map(i => so.verts[i].clone());
      const n = new V().subVectors(vs[1], vs[0]).cross(new V().subVectors(vs[2], vs[0])).normalize();
      const fc = vs.reduce((s, v) => s.add(v), new V()).multiplyScalar(0.25);
      if (n.dot(fc.sub(so.center)) < 0) { vs.reverse(); n.negate(); }
      const w = n.dot(vs[0]);
      if (n.dot(eye) - w <= 1e-7) continue;
      faces.push({ cube: ci, verts: vs, n, w, lit: n.dot(toL) > 1e-6, shadows: [] });
    }
  });

  // cast shadows on lit faces (screen-space convex polygons)
  for (const f of faces) {
    if (!f.lit) continue;
    const { u, v } = basis(f.n), nL = f.n.dot(L);
    const faceUV = f.verts.map(p => [p.dot(u), p.dot(v)]);
    solids.forEach((so, k) => {
      if (k === f.cube) return;
      const pts = clipSolid(so, f.n, f.w);
      if (!pts.length) return;
      const uv = pts.map(p => { const q = p.clone().addScaledVector(L, -(f.n.dot(p) - f.w) / nL); return [q.dot(u), q.dot(v)]; });
      let h = hull(uv); if (h.length < 3) return;
      h = clipConvex(h, faceUV); if (h.length < 3 || Math.abs(area(h)) < 1e-9) return;
      f.shadows.push(h.map(([a, b]) => proj(u.clone().multiplyScalar(a).addScaledVector(v, b).addScaledVector(f.n, f.w))));
    });
  }

  // ---- edges for wireframe: the 4 cube edges of each visible face plus the
  // lines where faces of different cubes cut through each other
  const wire = mode.cubes === 'wire';
  if (wire) {
    for (const f of faces) {
      f.edges = f.verts.map((p, i) => [p, f.verts[(i + 1) % 4]]);
      f.c = f.verts.reduce((s, v) => s.add(v), new V()).multiplyScalar(0.25);
      f.rad = Math.max(...f.verts.map(v => v.distanceTo(f.c)));
    }
    for (let i = 0; i < faces.length; i++) for (let j = i + 1; j < faces.length; j++) {
      const A = faces[i], B = faces[j];
      if (A.cube === B.cube || A.c.distanceTo(B.c) > A.rad + B.rad) continue;
      const seg = faceCut(A, B) ; if (seg) { A.edges.push(seg); B.edges.push(seg); }
    }
  }
  function faceCut(A, B) {
    // segment where polygon A crosses B's plane, clipped to polygon B
    const d = A.verts.map(v => B.n.dot(v) - B.w), pts = [];
    for (let i = 0; i < 4; i++) {
      const j = (i + 1) % 4;
      if (Math.abs(d[i]) < 1e-9) pts.push(A.verts[i]);
      else if ((d[i] > 1e-9 && d[j] < -1e-9) || (d[i] < -1e-9 && d[j] > 1e-9)) pts.push(A.verts[i].clone().lerp(A.verts[j], d[i] / (d[i] - d[j])));
    }
    if (pts.length < 2) return null;
    let a = pts[0], b = pts[1];
    for (const p of pts) if (p.distanceTo(a) > b.distanceTo(a)) b = p;
    let t0 = 0, t1 = 1; const dir = b.clone().sub(a);
    for (let i = 0; i < 4; i++) {
      const q = B.verts[i], r = B.verts[(i + 1) % 4];
      const m = new V().crossVectors(B.n, r.clone().sub(q));
      if (m.dot(B.c.clone().sub(q)) < 0) m.negate();
      const s0 = m.dot(a.clone().sub(q)), sd = m.dot(dir);
      if (Math.abs(sd) < 1e-12) { if (s0 < 0) return null; continue; }
      const t = -s0 / sd;
      if (sd > 0) t0 = Math.max(t0, t); else t1 = Math.min(t1, t);
      if (t0 >= t1) return null;
    }
    if ((t1 - t0) * dir.length() < 1e-6) return null;
    return [a.clone().addScaledVector(dir, t0), a.clone().addScaledVector(dir, t1)];
  }

  // output assembly: consecutive same-kind polygons merge into one path ('c' lit cube, 's' shadow)
  const items = [];
  const add = (key, P, ns = false) => {
    if (!P || P.length < 3) return;
    const a = area(P); if (Math.abs(a) < 0.01) return;
    if (a < 0) P = P.slice().reverse();
    const last = items[items.length - 1];
    if (last && last.key === key && last.ns === ns) last.polys.push(P); else items.push({ key, ns, polys: [P] });
  };

  // ground shadows
  const g = groundLevel(THREE, scene, solids);
  if (scene.ground.shadow && L.y < -1e-3 && eye.y > g + 1e-6) {
    const up = new V(0, 1, 0), nearW = camDir.dot(eye) + 0.1;
    for (const so of solids) {
      const pts = clipSolid(so, up, g); if (!pts.length) continue;
      const h = hull(pts.map(p => { const q = p.clone().addScaledVector(L, -(p.y - g) / L.y); return [q.x, q.z]; }));
      if (h.length < 3) continue;
      // clip against camera near plane in 3D
      const P3 = h.map(([x, z]) => new V(x, g, z)), out = [];
      for (let i = 0; i < P3.length; i++) {
        const A = P3[i], B = P3[(i + 1) % P3.length], da = camDir.dot(A) - nearW, db = camDir.dot(B) - nearW;
        if (da >= 0) out.push(A);
        if ((da >= 0) !== (db >= 0)) out.push(A.clone().lerp(B, da / (da - db)));
      }
      if (out.length >= 3) add('s', out.map(proj));
    }
  }

  const order = [];
  backToFront(buildBSP(faces.map(f => ({ verts: f.verts, face: f }))), eye, order);
  for (const frag of order) {
    const sp = frag.verts.map(p => proj(p));
    frag.sp = sp;
    const f = frag.face;
    add(f.lit ? 'c' : 's', sp);
    if (f.lit) for (const s of f.shadows) { const c = clipConvex(s, sp); if (c.length >= 3 && thickness(c) > 0.6) add('s', c, true); }
  }

  const fm = x => { const r = Math.round(x * 100) / 100; return Object.is(r, -0) ? '0' : String(r); };
  const seam = +st.seam || 0, lw = Math.max(0.1, +scene.style.lineWidth || 2);
  const colOf = k => k === 'c' ? st.cube : st.shadow;
  let svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">`;
  if (opts.metadata !== false) svg += `<metadata id="cube-scene"><![CDATA[${JSON.stringify(scene)}]]></metadata>`;
  if (!st.transparentBackground) svg += `<rect width="${W}" height="${H}" fill="${st.background}"/>`;
  let merged = false;
  const pc = opts.clipper;
  const plainFill = mode.cubes === 'fill' && mode.shadows === 'fill';
  if (pc && (opts.merge !== false || !plainFill)) {
    // Flatten painter's list into two non-overlapping regions (+ hidden-line edges)
    try {
      const C = pc, S = 100; // clipper works on integers: 1/100 px precision
      const toPath = P => P.map(([x, y]) => ({ X: Math.round(x * S), Y: Math.round(y * S) }));
      const op = (type, subj, clip) => {
        const c = new C.Clipper();
        if (subj.length) c.AddPaths(subj, C.PolyType.ptSubject, true);
        c.AddPaths(clip, C.PolyType.ptClip, true);
        const out = new C.Paths();
        c.Execute(type, out, C.PolyFillType.pftNonZero, C.PolyFillType.pftNonZero);
        return out;
      };
      const reg = { c: [], s: [] };
      for (const it of items) {
        const addP = it.polys.map(toPath);
        const other = it.key === 'c' ? 's' : 'c';
        reg[it.key] = op(C.ClipType.ctUnion, reg[it.key], addP);
        if (reg[other].length) reg[other] = op(C.ClipType.ctDifference, reg[other], addP);
      }
      const clean = ps => C.Clipper.CleanPolygons(ps, 1.5).filter(p => p.length >= 3);
      const pathOf = ps => clean(ps).map(r => 'M' + r.map(p => fm(p.X / S) + ' ' + fm(p.Y / S)).join('L') + 'Z').join('');
      const ds = pathOf(reg.s), dc = pathOf(reg.c);

      // visible edges: painter's order over fragments; each fragment first hides
      // the lines behind it (shrunk a hair so shared edges survive), then adds
      // its own face's edges that fall on it
      let lines = [];
      if (wire) {
        const offset = (path, delta) => { const co = new C.ClipperOffset(2, 25); co.AddPath(path, C.JoinType.jtMiter, C.EndType.etClosedPolygon); const o = new C.Paths(); co.Execute(o, delta); return o; };
        const openOp = (type, open, closed) => {
          if (!open.length) return [];
          if (!closed.length) return type === C.ClipType.ctDifference ? open : [];
          const c = new C.Clipper(); c.AddPaths(open, C.PolyType.ptSubject, false); c.AddPaths(closed, C.PolyType.ptClip, true);
          const tree = new C.PolyTree(); c.Execute(type, tree, C.PolyFillType.pftNonZero, C.PolyFillType.pftNonZero);
          return C.Clipper.OpenPathsFromPolyTree(tree);
        };
        for (const f of faces) f.edges2D = f.edges.map(([p, q]) => toPath([proj(p), proj(q)]));
        const bb = P => { let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; for (const p of P) { if (p.X < x0) x0 = p.X; if (p.X > x1) x1 = p.X; if (p.Y < y0) y0 = p.Y; if (p.Y > y1) y1 = p.Y; } return [x0, y0, x1, y1]; };
        const hit = (a, b) => a[0] <= b[2] && b[0] <= a[2] && a[1] <= b[3] && b[1] <= a[3];
        let lb = []; // bounding boxes parallel to lines
        for (const frag of order) {
          let fp = toPath(frag.sp);
          if (Math.abs(C.Clipper.Area(fp)) < S * S * 0.01) continue;
          if (!C.Clipper.Orientation(fp)) fp.reverse();
          const fb = bb(fp), keep = [], keepB = [], test = [];
          lines.forEach((l, k) => { if (hit(lb[k], fb)) test.push(l); else { keep.push(l); keepB.push(lb[k]); } });
          const cut = openOp(C.ClipType.ctDifference, test, offset(fp, -0.4 * S));
          const fresh = openOp(C.ClipType.ctIntersection, frag.face.edges2D.filter(e => hit(bb(e), fb)), offset(fp, 0.6 * S));
          lines = keep.concat(cut, fresh); lb = keepB.concat(cut.map(bb), fresh.map(bb));
        }
        const len = l => { let t = 0; for (let i = 1; i < l.length; i++) t += Math.hypot(l[i].X - l[i - 1].X, l[i].Y - l[i - 1].Y); return t; };
        lines = lines.filter(l => l.length >= 2 && len(l) > Math.max(1.5, lw) * S);
      }

      if (mode.shadows === 'fill') svg += `<path fill="${st.shadow}"${seam > 0 ? ` stroke="${st.shadow}" stroke-width="${seam}" stroke-linejoin="round"` : ''} d="${ds}"/>`;
      if (mode.cubes === 'fill') svg += `<path fill="${st.cube}" d="${dc}"/>`;
      if (mode.shadows === 'outline') svg += `<path fill="none" stroke="${st.shadow}" stroke-width="${lw}" stroke-linejoin="round" d="${ds}"/>`;
      if (wire && mode.hidden === 'dashed') {
        let dh = '';
        for (const so of solids) {
          const P = so.verts.map(v => { tmp.copy(v).project(cam); return tmp.z < 1 && tmp.z > -1 ? proj(v) : null; });
          if (P.some(p => !p)) continue;
          for (const [i, j] of CUBE_EDGES) dh += `M${fm(P[i][0])} ${fm(P[i][1])}L${fm(P[j][0])} ${fm(P[j][1])}`;
        }
        svg += `<path fill="none" stroke="${st.cube}" stroke-width="${fm(lw * 0.6)}" stroke-dasharray="${fm(lw * 2.5)} ${fm(lw * 2)}" stroke-linecap="round" opacity="0.75" d="${dh}"/>`;
      }
      if (wire) {
        const dl = lines.map(l => 'M' + l.map(p => fm(p.X / S) + ' ' + fm(p.Y / S)).join('L')).join('');
        svg += `<path fill="none" stroke="${st.cube}" stroke-width="${lw}" stroke-linecap="round" stroke-linejoin="round" d="${dl}"/>`;
      }
      merged = true;
    } catch (e) { merged = false; if (opts.debug) throw e; }
  }
  if (!merged) {
    svg += `<g stroke-linejoin="round"${seam > 0 ? ` stroke-width="${seam}"` : ''}>`;
    for (const it of items) {
      if (it.key === 's' && mode.shadows === 'off') continue;
      const c = colOf(it.key);
      const d = it.polys.map(P => 'M' + P.map(q => fm(q[0]) + ' ' + fm(q[1])).join('L') + 'Z').join('');
      svg += `<path fill="${c}"${seam > 0 ? (it.ns ? ' stroke="none"' : ` stroke="${c}"`) : ''} d="${d}"/>`;
    }
    svg += '</g>';
  }
  svg += '</svg>';
  const t1 = (typeof performance !== 'undefined' ? performance : Date).now();
  return { svg, stats: { fragments: order.length, merged, ms: t1 - t0 } };
}

// move the camera along its current direction so all cubes (and optionally
// their ground shadows) fill the frame; returns new position array
function fitCamera(THREE, scene, margin = 1.12) {
  const V = THREE.Vector3, solids = cubeSolids(THREE, scene.cubes);
  if (!solids.length) return scene.camera.position;
  const pts = []; solids.forEach(s => pts.push(...s.verts));
  const L = lightVector(THREE, scene.light).negate();
  if (scene.ground.shadow && L.y < -0.05) {
    const g = groundLevel(THREE, scene, solids), extra = [];
    for (const p of pts) extra.push(p.clone().addScaledVector(L, -(p.y - g) / L.y));
    pts.push(...extra);
  }
  const box = new THREE.Box3().setFromPoints(pts), c = box.getCenter(new V());
  const target = new V().fromArray(scene.camera.target);
  const dir = new V().fromArray(scene.camera.position).sub(target).normalize();
  const aspect = scene.output.width / scene.output.height;
  const cam = new THREE.PerspectiveCamera(scene.camera.fov, aspect, 0.05, 1e5);
  // binary search the distance at which every vertex projects inside the frame
  const fits = d => { cam.position.copy(c).addScaledVector(dir, d); cam.lookAt(c); cam.updateMatrixWorld(true);
    for (const p of pts) { const q = p.clone().project(cam); if (q.z > 1 || Math.abs(q.x) * margin > 1 || Math.abs(q.y) * margin > 1) return false; } return true; };
  let lo = 0.1, hi = 1; while (!fits(hi) && hi < 1e4) hi *= 2;
  for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (fits(m)) hi = m; else lo = m; }
  const pos = c.clone().addScaledVector(dir, hi);
  return { position: pos.toArray().map(r4), target: c.toArray().map(r4) };
}

function sceneFromSVG(text) {
  const m = /<metadata id="cube-scene"><!\[CDATA\[([\s\S]*?)\]\]><\/metadata>/.exec(text);
  return m ? JSON.parse(m[1]) : null;
}

export {DEFAULT_SCENE, mulberry32, randomCubes, cubeSolids, clipSolid, hull, clipConvex, buildBSP, backToFront, lightVector, groundLevel, fitCamera, area, thickness};
