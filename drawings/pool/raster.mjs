// CPU depth + ID buffer with an occluding-boundary distance transform (for the gap rule).
// Pixel (i, j) covers [i, i+1) x [j, j+1); a triangle covers a pixel when it contains the pixel centre.
// Depth is view depth (smaller is nearer), interpolated perspective-correctly (1/z is linear on screen).
// Ids: water = 0, objects 1…n, empty pixels -1.

export class DepthIdBuffer {
  constructor(w, h) {
    this.w = w | 0;
    this.h = h | 0;
    this.depth = new Float32Array(this.w * this.h).fill(Infinity);
    this.id = new Int32Array(this.w * this.h).fill(-1);
    this.nearAll = null; // nearest boundary pixel of any object (used for water lines)
    this.nearObj = null; // nearest boundary pixel of an object in front of another object (used for object lines)
  }

  drawTriangle(ax, ay, az, bx, by, bz, cx, cy, cz, id) {
    let area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
    if (!(Math.abs(area) > 1e-12)) return;
    if (area < 0) { // make it counter-clockwise in pixel coordinates
      let t = bx; bx = cx; cx = t; t = by; by = cy; cy = t; t = bz; bz = cz; cz = t;
      area = -area;
    }
    const { w, h, depth, id: ids } = this;
    const i0 = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - 0.5));
    const i1 = Math.min(w - 1, Math.floor(Math.max(ax, bx, cx) - 0.5));
    const j0 = Math.max(0, Math.ceil(Math.min(ay, by, cy) - 0.5));
    const j1 = Math.min(h - 1, Math.floor(Math.max(ay, by, cy) - 0.5));
    if (i0 > i1 || j0 > j1) return;
    const ia = 1 / az / area, ib = 1 / bz / area, ic = 1 / cz / area;
    // edge functions at the first pixel centre and their steps
    const px = i0 + 0.5, py = j0 + 0.5;
    const eaX = -(cy - by), eaY = cx - bx; // opposite a: edge b->c
    const ebX = -(ay - cy), ebY = ax - cx; // opposite b: edge c->a
    const ecX = -(by - ay), ecY = bx - ax; // opposite c: edge a->b
    let ra = (cx - bx) * (py - by) - (cy - by) * (px - bx);
    let rb = (ax - cx) * (py - cy) - (ay - cy) * (px - cx);
    let rc = (bx - ax) * (py - ay) - (by - ay) * (px - ax);
    for (let j = j0; j <= j1; j++) {
      let ea = ra, eb = rb, ec = rc;
      let k = j * w + i0;
      for (let i = i0; i <= i1; i++, k++) {
        if (ea >= 0 && eb >= 0 && ec >= 0) {
          const z = 1 / (ea * ia + eb * ib + ec * ic);
          if (z < depth[k]) { depth[k] = z; ids[k] = id; }
        }
        ea += eaX; eb += ebX; ec += ecX;
      }
      ra += eaY; rb += ebY; rc += ecY;
    }
  }

  // Occluding-boundary pixels: an object pixel with a 4-neighbour of a different id that lies deeper.
  // Two exact Euclidean distance transforms with nearest-feature labels: over all such pixels, and over those
  // whose deeper neighbour is another object (so an object's own silhouette over water never shields its lines
  // from the gap of an object in front of it).
  finish() {
    const { w, h, depth, id } = this;
    const all = new Uint8Array(w * h), obj = new Uint8Array(w * h);
    for (let j = 0; j < h; j++) {
      for (let i = 0; i < w; i++) {
        const k = j * w + i, me = id[k];
        if (me <= 0) continue;
        const d = depth[k];
        const check = (q) => {
          if (id[q] !== me && depth[q] > d) { all[k] = 1; if (id[q] > 0) obj[k] = 1; }
        };
        if (i > 0) check(k - 1);
        if (i < w - 1) check(k + 1);
        if (j > 0) check(k - w);
        if (j < h - 1) check(k + w);
      }
    }
    this.nearAll = edtLabels(all, w, h);
    this.nearObj = edtLabels(obj, w, h);
  }

  // Own id at the pixel or one of its 8 neighbours, with the sample in front of that pixel's depth or at most
  // `tol` behind it.
  visible(x, y, z, id, tol) {
    const pi = Math.floor(x), pj = Math.floor(y), { w, h } = this;
    if (pi < 0 || pj < 0 || pi >= w || pj >= h) return false;
    for (let j = Math.max(0, pj - 1); j <= Math.min(h - 1, pj + 1); j++) {
      for (let i = Math.max(0, pi - 1); i <= Math.min(w - 1, pi + 1); i++) {
        const k = j * w + i;
        if (this.id[k] === id && z <= this.depth[k] + tol) return true;
      }
    }
    return false;
  }

  // True when the nearest occluding-boundary pixel is within gapPx and belongs to another object (not water).
  gapHidden(x, y, id, gapPx) {
    const near = id === 0 ? this.nearAll : this.nearObj;
    if (!near) throw new Error('DepthIdBuffer: call finish() first');
    const { w, h } = this;
    const pi = Math.min(w - 1, Math.max(0, Math.floor(x))), pj = Math.min(h - 1, Math.max(0, Math.floor(y)));
    const f = near[pj * w + pi];
    if (f < 0) return false;
    const fi = f % w, fj = (f - fi) / w;
    const owner = this.id[f];
    return owner !== id && owner !== 0 && (fi - pi) ** 2 + (fj - pj) ** 2 <= gapPx * gapPx;
  }
}

// Felzenszwalb–Huttenlocher squared EDT of a binary feature mask, returning for every pixel the index of its
// nearest feature pixel (-1 when there is none).
function edtLabels(mask, w, h) {
  const g = new Float64Array(w * h), row = new Int32Array(w * h);
  // pass 1: per column, the nearest feature row (two sweeps)
  for (let i = 0; i < w; i++) {
    let last = -1;
    for (let j = 0; j < h; j++) {
      const k = j * w + i;
      if (mask[k]) last = j;
      row[k] = last;
    }
    last = -1;
    for (let j = h - 1; j >= 0; j--) {
      const k = j * w + i;
      if (mask[k]) last = j;
      if (last >= 0 && (row[k] < 0 || last - j < j - row[k])) row[k] = last;
      g[k] = row[k] < 0 ? Infinity : (row[k] - j) ** 2;
    }
  }
  // pass 2: per row, lower envelope of parabolas (x - q)^2 + g(q)
  const out = new Int32Array(w * h).fill(-1);
  const v = new Int32Array(w), z = new Float64Array(w + 1);
  for (let j = 0; j < h; j++) {
    const base = j * w;
    let n = -1;
    for (let q = 0; q < w; q++) {
      const fq = g[base + q];
      if (fq === Infinity) continue;
      let s = 0;
      while (n >= 0) {
        const p = v[n];
        s = (fq + q * q - (g[base + p] + p * p)) / (2 * (q - p));
        if (s <= z[n]) n--;
        else break;
      }
      n++;
      v[n] = q;
      z[n] = n === 0 ? -Infinity : s;
      z[n + 1] = Infinity;
    }
    if (n < 0) continue;
    let m = 0;
    for (let q = 0; q < w; q++) {
      while (z[m + 1] < q) m++;
      const p = v[m];
      out[base + q] = row[base + p] * w + p;
    }
  }
  return out;
}
