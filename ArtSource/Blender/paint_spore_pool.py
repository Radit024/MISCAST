"""
Paint the bubbling spore pool for Unity: a looping strip of top-down frames.
    blender --background --factory-startup --python paint_spore_pool.py
The rim follows the damage radius, which is 1/MARGIN of the half cell (see SporeHazardZone.SheetMargin).
"""
import math
import os

import bpy
import numpy as np

CELL, SS, FRAMES, MARGIN = 448, 3, 8, 1.12
N = CELL * SS
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../Assets/_Game/Art/Textures/Hazard_SporePool.png"))
rng = np.random.default_rng(5)
INK, DEEP, DARK, BODY, RIM, SHINE = [np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
                                     for h in ("15161B", "2F5426", "4A7A2A", "6FA531", "B4DE48", "F0FBC4")]
GRID = rng.random((3, 64, 64), dtype=np.float32)


def noise(x, y, scale, layer):
    x, y = x * scale + 20, y * scale + 20
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    g = GRID[layer]
    a = g[iy % 64, ix % 64] * (1 - fx) + g[iy % 64, (ix + 1) % 64] * fx
    b = g[(iy + 1) % 64, ix % 64] * (1 - fx) + g[(iy + 1) % 64, (ix + 1) % 64] * fx
    return a * (1 - fy) + b * fy


axis = ((np.arange(N, dtype=np.float32) + 0.5) / N * 2 - 1) * MARGIN
x, y = np.meshgrid(axis, axis)
r, th = np.hypot(x, y), np.arctan2(y, x)
edge = 1.0 + 0.022 * np.sin(3 * th + 0.6) + 0.016 * np.sin(5 * th + 2.1) + 0.010 * np.sin(9 * th)
depth = edge - r                                         # distance inwards from the rim

# x, y, largest radius, moment in the loop when it swells
bubbles = [(-0.42, 0.38, 0.13, 0.0), (0.36, 0.52, 0.09, 0.4), (0.08, -0.06, 0.16, 0.6), (-0.56, -0.30, 0.10, 0.25), (0.58, -0.22, 0.12, 0.85),
           (0.02, -0.62, 0.09, 0.1), (-0.14, 0.72, 0.07, 0.7), (0.70, 0.18, 0.06, 0.55), (-0.76, 0.08, 0.06, 0.9), (0.30, 0.16, 0.06, 0.3)]
strip = np.zeros((CELL, CELL * FRAMES, 4), np.float32)
for f in range(FRAMES):
    t = f / FRAMES
    ox, oy = 0.10 * math.cos(math.tau * t), 0.10 * math.sin(math.tau * t)
    twist = 1.5 * (1 - np.clip(r, 0, 1))                 # flat shapes curl towards the middle
    sx, sy = x * np.cos(twist) - y * np.sin(twist), x * np.sin(twist) + y * np.cos(twist)
    n = 0.65 * noise(sx + ox, sy + oy, 3.2, 0) + 0.35 * noise(sx - oy, sy + ox, 7.5, 1)
    rgb = np.empty((N, N, 3), np.float32)
    rgb[:] = BODY
    rgb[n + 0.30 * depth > 0.66] = DARK
    rgb[n + 0.30 * depth > 0.80] = DEEP
    rgb[(np.abs(n - 0.40) < 0.016) & (depth > 0.16)] = RIM
    wobble = 0.075 + 0.05 * noise(x + ox, y + oy, 5.0, 2)
    rgb[depth < wobble] = RIM
    rgb[(depth > wobble) & (depth < wobble + 0.014)] = DARK
    for bx, by, size, phase in bubbles:
        age = (t + phase) % 1.0
        d = np.hypot(x - bx, y - by)
        if age < 0.75:
            s = size * (0.35 + 0.65 * age / 0.75)
            rgb[d < s] = INK
            rgb[d < s - 0.018] = RIM
            rgb[np.hypot(x - bx - s * 0.18, y - by + s * 0.18) < s * 0.62] = BODY
            rgb[np.hypot(x - bx + s * 0.36, y - by - s * 0.36) < s * 0.20] = SHINE
        else:                                            # burst: a ring that opens and thins out
            k = (age - 0.75) / 0.25
            rgb[np.abs(d - size * (1.05 + 0.45 * k)) < 0.022 * (1 - k) + 0.006] = SHINE
    line = 0.020 + 0.012 * np.sin(4 * th + 1.0)
    rgb[depth < line] = INK
    a = (depth > -0.004).astype(np.float32)
    small = lambda v: v.reshape(CELL, SS, CELL, SS, -1).mean(axis=(1, 3))
    alpha = small(a)
    strip[:, f * CELL:(f + 1) * CELL, :3] = np.where(alpha > 0, small(rgb * a[..., None]) / np.maximum(alpha, 1e-4), INK)
    strip[:, f * CELL:(f + 1) * CELL, 3:] = alpha
os.makedirs(os.path.dirname(OUT), exist_ok=True)
img = bpy.data.images.new("Pool", CELL * FRAMES, CELL, alpha=True)
img.pixels.foreach_set(strip.ravel())
img.filepath_raw, img.file_format = OUT, "PNG"
img.save()
print("[kit] POOL", FRAMES, "frames")
