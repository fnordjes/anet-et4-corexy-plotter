// Helpers for the Body type (see context.md): bounding box, line sampling, mesh checks.

export function bboxOf(positions) {
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < positions.length; i += 3) {
    for (let a = 0; a < 3; a++) {
      const v = positions[i + a];
      if (v < min[a]) min[a] = v;
      if (v > max[a]) max[a] = v;
    }
  }
  return { min, max };
}

// pts: polyline [[x,y,z],…]. Splits every segment linearly so consecutive samples are at most `sample`
// apart; nrmFn([x,y,z], segmentIndex) -> unit normal [nx,ny,nz]. Returns a Line { k, pts, nrm }.
export function resample(pts, nrmFn, sample, k = 0) {
  const out = [], nrm = [];
  const push = (p, seg) => { out.push(p[0], p[1], p[2]); nrm.push(...nrmFn(p, seg)); };
  for (let i = 0; i + 1 < pts.length; i++) {
    const a = pts[i], b = pts[i + 1];
    const len = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    // a little margin so Float32 rounding never pushes a gap over `sample`
    const n = Math.max(1, Math.ceil((len / sample) * (1 + 1e-4)));
    for (let j = 0; j < n; j++) {
      const t = j / n;
      push([a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])], i);
    }
  }
  if (pts.length) push(pts[pts.length - 1], Math.max(0, pts.length - 2));
  return { k, pts: new Float32Array(out), nrm: new Float32Array(nrm) };
}

// Signed volume (divergence theorem); > 0 when the triangles are CCW seen from outside.
export function meshVolume(positions, indices) {
  let v = 0;
  for (let t = 0; t < indices.length; t += 3) {
    const a = 3 * indices[t], b = 3 * indices[t + 1], c = 3 * indices[t + 2];
    const [ax, ay, az] = [positions[a], positions[a + 1], positions[a + 2]];
    const [bx, by, bz] = [positions[b], positions[b + 1], positions[b + 2]];
    const [cx, cy, cz] = [positions[c], positions[c + 1], positions[c + 2]];
    v += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx);
  }
  return v / 6;
}

// Every undirected edge is used by exactly two triangles.
export function isClosed(indices) {
  const count = new Map();
  for (let t = 0; t < indices.length; t += 3) {
    for (let i = 0; i < 3; i++) {
      const a = indices[t + i], b = indices[t + ((i + 1) % 3)];
      const key = a < b ? `${a},${b}` : `${b},${a}`;
      count.set(key, (count.get(key) || 0) + 1);
    }
  }
  if (count.size === 0) return false;
  for (const n of count.values()) if (n !== 2) return false;
  return true;
}
