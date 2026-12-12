"""A minimal TrueType reader: glyph outlines (quadratic contours flattened to polylines) and advance widths,
enough to lay out a word as polygons. No hinting, no kerning, no CFF (OpenType) fonts.

    f = Font('C:/Windows/Fonts/ariblk.ttf'); contours, advance = f.glyph('h')   # font units, y up
"""
import struct


class Font:
    def __init__(self, path):
        b = self.b = open(path, 'rb').read()
        n = struct.unpack_from('>H', b, 4)[0]
        self.t = {b[12 + 16 * i:16 + 16 * i].decode('latin-1'): struct.unpack_from('>II', b, 20 + 16 * i) for i in range(n)}
        head = self.t['head'][0]; self.em, = struct.unpack_from('>H', b, head + 18); self.long_loca = struct.unpack_from('>h', b, head + 50)[0]
        self.n_glyphs, = struct.unpack_from('>H', b, self.t['maxp'][0] + 4)
        self.n_hm, = struct.unpack_from('>H', b, self.t['hhea'][0] + 34)
        self.cmap = self._cmap()

    def _cmap(self):
        b, c = self.b, self.t['cmap'][0]; m = {}
        for i in range(struct.unpack_from('>H', b, c + 2)[0]):
            pid, eid, off = struct.unpack_from('>HHI', b, c + 4 + 8 * i)
            s = c + off
            if (pid, eid) != (3, 1) or struct.unpack_from('>H', b, s)[0] != 4: continue
            seg = struct.unpack_from('>H', b, s + 6)[0] // 2
            ends = struct.unpack_from(f'>{seg}H', b, s + 14); starts = struct.unpack_from(f'>{seg}H', b, s + 16 + 2 * seg)
            deltas = struct.unpack_from(f'>{seg}h', b, s + 16 + 4 * seg); ro_at = s + 16 + 6 * seg
            ros = struct.unpack_from(f'>{seg}H', b, ro_at)
            for k in range(seg):
                for ch in range(starts[k], ends[k] + 1):
                    if ch == 0xFFFF: continue
                    if ros[k] == 0: g = (ch + deltas[k]) & 0xFFFF
                    else:
                        g = struct.unpack_from('>H', b, ro_at + 2 * k + ros[k] + 2 * (ch - starts[k]))[0]
                        g = (g + deltas[k]) & 0xFFFF if g else 0
                    m[ch] = g
        return m

    def advance(self, g):
        return struct.unpack_from('>H', self.b, self.t['hmtx'][0] + 4 * min(g, self.n_hm - 1))[0]

    def _loc(self, g):
        loca = self.t['loca'][0]
        if self.long_loca: return struct.unpack_from('>II', self.b, loca + 4 * g)
        a, c = struct.unpack_from('>HH', self.b, loca + 2 * g); return 2 * a, 2 * c

    def _points(self, g):
        """Contours as lists of (x, y, on_curve)."""
        b = self.b; a, e = self._loc(g)
        if a == e: return []
        p = self.t['glyf'][0] + a; nc, = struct.unpack_from('>h', b, p); p += 10
        if nc < 0:                                     # composite: offsets only (no scaling)
            out = []
            while True:
                flags, sub = struct.unpack_from('>HH', b, p); p += 4
                if flags & 1: dx, dy = struct.unpack_from('>hh', b, p); p += 4
                else: dx, dy = struct.unpack_from('>bb', b, p); p += 2
                if flags & 8: p += 2
                elif flags & 0x40: p += 4
                elif flags & 0x80: p += 8
                out += [[(x + dx, y + dy, on) for x, y, on in c] for c in self._points(sub)]
                if not flags & 0x20: return out
        ends = struct.unpack_from(f'>{nc}H', b, p); p += 2 * nc
        n = ends[-1] + 1; p += 2 + struct.unpack_from('>H', b, p)[0]
        fl = []
        while len(fl) < n:
            f = b[p]; p += 1; fl.append(f)
            if f & 8: fl += [f] * b[p]; p += 1
        def coords(short, same):
            nonlocal p; v = 0; out = []
            for f in fl:
                if f & short: d = b[p]; p += 1; v += d if f & same else -d
                elif not f & same: v += struct.unpack_from('>h', b, p)[0]; p += 2
                out.append(v)
            return out
        xs = coords(2, 16); ys = coords(4, 32)
        pts = [(x, y, f & 1) for x, y, f in zip(xs, ys, fl)]
        return [pts[s:e + 1] for s, e in zip((0,) + tuple(x + 1 for x in ends[:-1]), ends)]

    def glyph(self, ch, steps=8):
        """(contours as closed polylines in font units, advance width)."""
        g = self.cmap.get(ord(ch), 0); out = []
        for c in self._points(g):
            if not c: continue
            k = next((i for i, q in enumerate(c) if q[2]), None)
            if k is None: c = [((c[0][0] + c[1][0]) / 2, (c[0][1] + c[1][1]) / 2, 1)] + c; k = 0
            c = c[k:] + c[:k]; seq = []
            for i, q in enumerate(c):                       # insert the implied on-curve points
                r = c[(i + 1) % len(c)]; seq.append(q)
                if not q[2] and not r[2]: seq.append(((q[0] + r[0]) / 2, (q[1] + r[1]) / 2, 1))
            seq.append(seq[0]); poly = [seq[0][:2]]; i = 1
            while i < len(seq):
                if seq[i][2]: poly.append(seq[i][:2]); i += 1
                else:
                    p0, p1, p2 = poly[-1], seq[i][:2], seq[i + 1][:2]
                    poly += [((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0],
                              (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]) for t in (j / steps for j in range(1, steps + 1))]
                    i += 2
            out.append(poly)
        return out, self.advance(g)
