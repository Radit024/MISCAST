"""
Paint the tileable arena floor for Unity: inked ashlar slabs with cracks, light grey so each room can tint it.
    blender --background --factory-startup --python paint_floor.py
One tile covers 7 m and wraps on both axes.
"""
import os

import bpy
import numpy as np

SIZE, SS = 1024, 2                                       # painted at twice the size, then reduced
N = SIZE * SS
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../Assets/_Game/Art/Textures/Floor_ElvenSlabs.png"))
rng = np.random.default_rng(17)


def noise(cells, octaves=3):
    """Periodic value noise in 0..1."""
    total, amp, out = 0.0, 1.0, np.zeros((N, N), np.float32)
    for _ in range(octaves):
        cy, cx = cells
        g = rng.random((cy, cx), dtype=np.float32)
        y, x = np.arange(N) * cy / N, np.arange(N) * cx / N
        iy, ix = y.astype(int), x.astype(int)
        fy, fx = (y - iy)[:, None], (x - ix)[None, :]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a = g[iy % cy][:, ix % cx] * (1 - fx) + g[iy % cy][:, (ix + 1) % cx] * fx
        b = g[(iy + 1) % cy][:, ix % cx] * (1 - fx) + g[(iy + 1) % cy][:, (ix + 1) % cx] * fx
        out += amp * (a * (1 - fy) + b * fy)
        total += amp
        amp *= 0.5
        cells = (cy * 2, cx * 2)
    return out / total


yy, xx = np.meshgrid(np.arange(N, dtype=np.float32) / N, np.arange(N, dtype=np.float32) / N, indexing="ij")
wx, wy = xx + (noise((9, 9)) - 0.5) * 0.012, yy + (noise((9, 9)) - 0.5) * 0.012

joint = np.full((N, N), 1.0, np.float32)                 # distance to the nearest joint
tone = np.zeros((N, N), np.float32)
rows = np.array([0, 0.16, 0.35, 0.50, 0.68, 0.83, 1.0])
wyw = wy % 1.0
for r in range(len(rows) - 1):
    inside = (wyw >= rows[r]) & (wyw < rows[r + 1])
    count = int(rng.integers(4, 6))
    w = rng.uniform(0.75, 1.3, count)
    edges = np.concatenate([[0], np.cumsum(w / w.sum())]) + rng.random()
    u = (wx - edges[0]) % 1.0
    for c in range(count):
        a, b = edges[c] - edges[0], edges[c + 1] - edges[0]
        cell = inside & (u >= a) & (u < b)
        d = np.minimum(np.minimum(u - a, b - u), np.minimum(wyw - rows[r], rows[r + 1] - wyw))
        joint = np.where(cell, d, joint)
        tone = np.where(cell, rng.uniform(-0.055, 0.055), tone)

broad, streak, grain = noise((4, 4)), noise((60, 7), 2), noise((90, 90), 2)
v = 0.80 + tone
v = np.where(streak + broad * 0.35 > 0.80, v - 0.10, v)
v = np.where(streak + broad * 0.30 < 0.44, v + 0.07, v)
v = np.where(grain > 0.74, v - 0.09, v)
v = np.where((joint < 0.0085) & (streak > 0.36), v + 0.10, v)       # worn, lighter edges
crack = np.abs(noise((6, 6), 4) - 0.5)
v = np.where((crack < 0.0042) & (noise((5, 5), 1) > 0.60), 0.34, v)
width = 0.0030 + 0.0028 * noise((22, 22), 2)
v = np.where(joint < width, 0.26, v)
rgb = np.stack([v, v, v * 0.985], -1)
moss = (noise((8, 8), 3) - joint * 5.0) > 0.60                      # grows out of the joints
leaf = noise((130, 130), 1)
rgb[moss] = np.array([0.50, 0.60, 0.40]) * np.where(leaf[moss] > 0.62, 0.72, 1.0)[:, None]
small = np.clip(rgb, 0, 1).reshape(SIZE, SS, SIZE, SS, 3).mean(axis=(1, 3))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
img = bpy.data.images.new("Floor", SIZE, SIZE, alpha=False)
img.pixels.foreach_set(np.dstack([small, np.ones((SIZE, SIZE))]).astype(np.float32).ravel())
img.filepath_raw, img.file_format = OUT, "PNG"
img.save()
print("[kit] FLOOR mean", round(float(small.mean()), 3))
