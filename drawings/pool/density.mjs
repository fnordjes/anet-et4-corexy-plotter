// Hatch density by light: darker surface samples keep more hatch lines.

const RAD = Math.PI / 180;

// Unit vector towards the light; azimuth from +x towards +z, elevation above the xz plane.
export function lightVector(azimuth, elevation) {
  const a = azimuth * RAD, e = elevation * RAD;
  return [Math.cos(e) * Math.cos(a), Math.sin(e), Math.cos(e) * Math.sin(a)];
}

// 0 in the highlight (n·L >= 0.88), 1 where the surface turns away from the light (n·L <= 0).
export function darkness(n, L) {
  const d = n[0] * L[0] + n[1] * L[1] + n[2] * L[2];
  return Math.min(1, Math.max(0, (0.88 - d) / 0.88));
}

export function rankOf(k) {
  return k % 4 === 0 ? 2 : k % 2 === 0 ? 1 : 0;
}

// A sample of line k survives where darkness >= THRESHOLD[rankOf(k)]: every 4th line (4 x spacing, 2.4 mm by
// default) on lit parts, every 2nd in half light (n·L below ~0.62), all in shadow (n·L below ~0.35).
export const THRESHOLD = [0.6, 0.3, 0.05];
