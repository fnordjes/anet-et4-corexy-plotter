// Hatch density by light: darker surface samples keep more hatch lines.

const RAD = Math.PI / 180;

// Unit vector towards the light; azimuth from +x towards +z, elevation above the xz plane.
export function lightVector(azimuth, elevation) {
  const a = azimuth * RAD, e = elevation * RAD;
  return [Math.cos(e) * Math.cos(a), Math.sin(e), Math.cos(e) * Math.sin(a)];
}

// 0 where the surface faces the highlight (dot >= 0.8), 1 facing directly away.
export function darkness(n, L) {
  const d = n[0] * L[0] + n[1] * L[1] + n[2] * L[2];
  return Math.min(1, Math.max(0, (0.8 - d) / 1.6));
}

export function rankOf(k) {
  return k % 4 === 0 ? 2 : k % 2 === 0 ? 1 : 0;
}

// A sample of line k survives where darkness >= THRESHOLD[rankOf(k)].
export const THRESHOLD = [0.7, 0.45, 0.2];
