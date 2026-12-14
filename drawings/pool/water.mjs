// Seeded sine-wave height field for the water surface (XZ plane, Y up).

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function makeWater(water) {
  const rnd = mulberry32((water.seed | 0) || 1);
  const dir0 = (water.dir || 0) * Math.PI / 180;
  const spread = Math.PI / 6; // +-30 degrees
  const comps = [];
  for (let i = 0; i < water.waves; i++) {
    const th = dir0 + (rnd() * 2 - 1) * spread;
    const lambda = water.length * (0.6 + 0.8 * rnd());
    const a = water.amp * (0.5 + 0.5 * rnd());
    const phi = rnd() * 2 * Math.PI;
    const k = 2 * Math.PI / lambda;
    comps.push({ a, k, c: Math.cos(th), s: Math.sin(th), phi });
  }
  return {
    height(x, z) {
      let h = 0;
      for (const w of comps) h += w.a * Math.sin(w.k * (x * w.c + z * w.s) + w.phi);
      return h;
    },
    normal(x, z) {
      let gx = 0, gz = 0;
      for (const w of comps) {
        const d = w.a * w.k * Math.cos(w.k * (x * w.c + z * w.s) + w.phi);
        gx += d * w.c; gz += d * w.s;
      }
      const l = Math.hypot(gx, 1, gz);
      return [0 - gx / l, 1 / l, 0 - gz / l]; // 0 - x avoids -0 when flat
    },
  };
}
