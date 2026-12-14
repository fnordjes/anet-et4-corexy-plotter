// Font + text -> per-glyph polygons with holes. Takes an opentype.js Font; imports nothing.

const signedArea = (r) => {
  let a = 0;
  for (let i = 0; i < r.length; i++) {
    const p = r[i], q = r[(i + 1) % r.length];
    a += p[0] * q[1] - q[0] * p[1];
  }
  return a / 2;
};

function inRing(pt, ring) {
  const [x, y] = pt;
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

// Nesting, not winding: depth = number of other rings containing the first point.
export function ringsToPolygons(rings) {
  const rs = rings.filter((r) => r.length >= 3 && Math.abs(signedArea(r)) > 0);
  const areas = rs.map((r) => Math.abs(signedArea(r)));
  const containers = rs.map((r, i) => {
    const c = [];
    for (let j = 0; j < rs.length; j++) if (j !== i && inRing(r[0], rs[j])) c.push(j);
    return c;
  });
  const orient = (r, ccw) => ((signedArea(r) > 0) === ccw ? r.slice() : r.slice().reverse());
  const polys = new Map();
  rs.forEach((r, i) => {
    if (containers[i].length % 2 === 0) polys.set(i, { outer: orient(r, true), holes: [] });
  });
  rs.forEach((r, i) => {
    if (containers[i].length % 2 === 0) return;
    let best = -1;
    for (const j of containers[i]) {
      if (containers[j].length % 2 === 0 && (best < 0 || areas[j] < areas[best])) best = j;
    }
    if (best >= 0) polys.get(best).holes.push(orient(r, false));
  });
  return [...polys.values()];
}

function flatten(commands, tol) {
  const rings = [];
  let cur = null, x0 = 0, y0 = 0;
  const close = () => { if (cur) rings.push(cur); cur = null; };
  const dist = (p, a, b) => {
    const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy);
    if (l === 0) return Math.hypot(p[0] - a[0], p[1] - a[1]);
    return Math.abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / l;
  };
  const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  const bez = (pts, depth) => {
    const [a, ...cs] = pts, b = pts[pts.length - 1];
    if (depth > 16 || cs.slice(0, -1).every((c) => dist(c, a, b) <= tol)) { cur.push(b); return; }
    // de Casteljau split at t = 0.5
    const lv = [pts];
    while (lv[lv.length - 1].length > 1) {
      const p = lv[lv.length - 1];
      lv.push(p.slice(1).map((q, i) => mid(p[i], q)));
    }
    bez(lv.map((l) => l[0]), depth + 1);
    bez(lv.map((l) => l[l.length - 1]).reverse(), depth + 1);
  };
  for (const c of commands) {
    if (c.type === 'M') { close(); cur = [[c.x, c.y]]; x0 = c.x; y0 = c.y; }
    else if (!cur) continue;
    else if (c.type === 'L') { cur.push([c.x, c.y]); x0 = c.x; y0 = c.y; }
    else if (c.type === 'Q') { bez([[x0, y0], [c.x1, c.y1], [c.x, c.y]], 0); x0 = c.x; y0 = c.y; }
    else if (c.type === 'C') { bez([[x0, y0], [c.x1, c.y1], [c.x2, c.y2], [c.x, c.y]], 0); x0 = c.x; y0 = c.y; }
    else if (c.type === 'Z') { close(); }
  }
  close();
  // flip y to up, drop a repeated closing point
  return rings.map((r) => {
    const o = r.map(([x, y]) => [x, -y]);
    const f = o[0], l = o[o.length - 1];
    if (o.length > 1 && f[0] === l[0] && f[1] === l[1]) o.pop();
    return o;
  });
}

export function textGlyphs(font, text, size, tol = size / 400) {
  const glyphs = font.stringToGlyphs(text);
  const scale = size / font.unitsPerEm;
  const out = [];
  let pen = 0;
  const chars = [...text];
  glyphs.forEach((g, i) => {
    const rings = g.index === 0 ? [] : flatten(g.getPath(0, 0, size).commands, tol);
    const polys = ringsToPolygons(rings);
    if (polys.length) {
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const p of polys) for (const [x, y] of p.outer) {
        if (x < x0) x0 = x; if (x > x1) x1 = x;
        if (y < y0) y0 = y; if (y > y1) y1 = y;
      }
      const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
      const sh = (r) => r.map(([x, y]) => [x - cx, y - cy]);
      out.push({
        char: chars[i] ?? '',
        origin: [pen + cx, cy],
        polygons: polys.map((p) => ({ outer: sh(p.outer), holes: p.holes.map(sh) })),
      });
    }
    pen += (g.advanceWidth || 0) * scale;
    if (i + 1 < glyphs.length) pen += font.getKerningValue(g, glyphs[i + 1]) * scale;
  });
  return out;
}
