"""The Omniscope scene as an equirectangular panorama for the pinhole simulator (white, box edges black), to check
the plate's developed film against the simulator's flat view (omniscope-120 preset, upright flat view).

The scene is turned about the vertical so that its film cut falls where the preset's film starts: the preset's
cylinder (thetaStart -155.25, thetaLength 310.49, pitch 90) starts at world azimuth 90 - 155.24 = -65.24 deg in
our frame and runs counter-clockwise, like ours.
Simulator mapping (main.js, dirToEquirectUV): three.js direction d = (x, z, -y) for our (x, y, z);
u = -atan2(d.x, d.z) / 2pi (wrapped), v = 0.5 + asin(d.y) / pi, image row 0 at v = 1 (texture flipY).

Usage: python omniscope/equirect.py omniscope/scene.json out.png
"""
import json, math, struct, sys, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from omniscope_geom import Box, edges, visible

SIM_CUT = -65.24
W, H = 4096, 2048


def turned(scene):
    a = math.radians(SIM_CUT - scene['camera']['cut']); c, s = math.cos(a), math.sin(a)
    out = []
    for b in scene['boxes']:
        b = dict(b); b['cx'], b['cy'] = c * b['cx'] - s * b['cy'], s * b['cx'] + c * b['cy']; b['turn'] += math.degrees(a)
        out.append(Box(**b))
    return out


def pixel(P):
    x, y, z = P; n = math.sqrt(x * x + y * y + z * z)
    u = (-math.atan2(x, -y) / (2 * math.pi)) % 1.0; v = 0.5 + math.asin(z / n) / math.pi
    return u * W, (1 - v) * H


def png(path, img):
    raw = b''.join(b'\x00' + img[r].tobytes() for r in range(img.shape[0]))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    Path(path).write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', img.shape[1], img.shape[0], 8, 0, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


if __name__ == '__main__':
    scene = json.load(open(sys.argv[1])); boxes = turned(scene)
    img = np.full((H, W), 255, np.uint8)
    for b in boxes:
        for P, Q in edges(b):
            n = int(math.dist(P, Q) / 0.02) + 1
            for i in range(n + 1):
                X = tuple(P[j] + (Q[j] - P[j]) * i / n for j in range(3))
                if not visible(X, boxes): continue
                c, r = pixel(X); c, r = int(c), int(r)
                img[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2] = 0
                if c < 2: img[max(r - 1, 0):r + 2, W - 2:] = 0                     # wrap at the seam
    png(sys.argv[2], img); print('wrote', sys.argv[2])
