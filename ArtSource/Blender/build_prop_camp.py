"""
Prop_CampAndBossGate: the friends' posts in the camp and the gate to Titania. Each object pivots at its base, front -Y.

  Prop_BossGate      thorned root arch with withered moth wings and a crimson veil
  Prop_CampForge     Pandai Besi: hearth, anvil, blades and a brown hoodie on a peg
  Prop_CampRune      Ahli Rune: cyan rune stone, floating shards and a lectern
  Prop_CampAltar     Necromancer: skull altar with violet candles and a grave slab
  Prop_CampKitchen   Koki Petualang: cauldron over a fire and the quest board
  Prop_CafeTable     the cafe table that came along, with the Soul Anchor and seven mugs
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from miscast_model_kit import *  # noqa: E402,F403


def ring(c, r, tube_r, axis="Z", n=16):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        u, w = math.cos(a) * r, math.sin(a) * r
        pts.append({"Y": (c[0] + u, c[1], c[2] + w), "Z": (c[0] + u, c[1] + w, c[2])}[axis])
    return tube(pts, tube_r, seg=8, sub=1, closed=True, up={"Y": (0, 1, 0), "Z": (0, 0, 1)}[axis])


def stroke(points, r):
    """Tapered line for runes and scribbles."""
    n = len(points)
    return tube(points, [r * (0.35 if i in (0, n - 1) else 1) for i in range(n)], seg=6, sub=1)


def flame(p, h, r, lean=0.0):
    x, y, z = p
    return tube([(x, y, z), (x + lean * 0.3, y, z + h * 0.3), (x + lean * 0.2, y, z + h * 0.65), (x + lean, y, z + h)], [r * 0.6, r, r * 0.55, 0.002], seg=8, sub=4)


def candle(m, p, h, o):
    m.add(tube([p, (p[0], p[1], p[2] + h)], 0.030, seg=10, sub=1), "wax", **o)
    m.add(flame((p[0], p[1], p[2] + h + 0.005), 0.11, 0.026, 0.01), "violet", ao=0, **o)


def boss_gate(m):
    G = dict(obj="Prop_BossGate")
    rnd = random.Random(4)
    m.add(box((0, 0.02, 0.05), (3.3, 1.10, 0.10), bevel=0.03), "stone", **G)
    m.add(box((0, 0.04, 0.14), (2.9, 0.80, 0.09), bevel=0.025), "marble", **G)
    # The veil fills the pointed opening.
    arch = [(-0.98, 0.18), (0.98, 0.18), (1.00, 1.55), (0.82, 2.20), (0.45, 2.72), (0, 3.02), (-0.45, 2.72), (-0.82, 2.20), (-1.00, 1.55)]
    m.add(slab(arch, 0.03, center=(0, 0.10, 0)), "veil", ao=0, flat=True, **G)
    for arm in range(3):
        pts = []
        for k in range(13):
            a = arm * 2 * math.pi / 3 + k * 0.42
            r = 0.08 + k * 0.066
            pts.append((math.cos(a) * r, 0.065, 1.50 + math.sin(a) * r * 1.35))
        m.add(tube(pts, [0.012 + 0.030 * math.sin(math.pi * i / 12) for i in range(13)], seg=6, sub=3), "crimson", ao=0, **G)
    m.add(ball((0, 0.06, 1.50), (0.12, 0.03, 0.16), seg=12, rings=8), "crimson", ao=0, **G)
    for s in (1, -1):
        for k, (h, w) in enumerate(((0.42, 0.62), (0.34, 0.54))):
            m.add(box((s * 1.28, 0.02, 0.38 + k * 0.38), (w, w, h - 0.02), (0, 0, rnd.uniform(-4, 4)), 0.03), "marble", **G)
        # Each post is a braid of trunks that meets the other side at the point of the arch.
        for j in range(4):
            ph = j * math.pi / 2 + 0.4
            pts = [(s * 1.30 + math.sin(ph) * 0.46, -math.cos(ph) * 0.44, 0.06)]
            for k, (x, z) in enumerate(((1.28, 0.55), (1.24, 1.10), (1.20, 1.65), (1.02, 2.25), (0.66, 2.82), (0.16, 3.20), (-0.16, 3.46))):
                a = ph + (k + 1) * 0.75
                q = 0.20 - 0.018 * k
                pts.append((s * (x + math.sin(a) * q), -math.cos(a) * q, z))
            m.add(tube(pts, [(0.150, 0.130, 0.125, 0.118, 0.105, 0.085, 0.060, 0.008)[i] for i in range(8)], seg=10, sub=5), "bark" if j % 2 else "dark", **G)
        for i, (x, z, a) in enumerate(((1.46, 0.85, 70), (1.50, 1.45, 60), (1.36, 2.05, 48), (1.10, 2.62, 35), (0.62, 3.12, 15), (0.98, 1.20, -65), (0.94, 1.90, -75))):
            d = V((s * math.sin(math.radians(a)), -0.35, math.cos(math.radians(a)))).normalized()
            p = V((s * x, -0.12, z))
            m.add(tube([tuple(p), tuple(p + d * 0.14), tuple(p + d * 0.30 + V((0, 0, 0.05)))], [0.052, 0.030, 0.001], seg=7), "thorn", **G)
        # Moth wings spread from the crown.
        for up, ln, w, mat in ((58, 1.25, 0.34, "wing"), (102, 0.95, 0.27, "wing2")):
            q = math.radians(up)
            d = V((s * math.sin(q), 0, math.cos(q)))
            b = V((s * 0.20, -0.20, 3.10))
            m.add(blade([tuple(b), tuple(b + d * ln * 0.35), tuple(b + d * ln * 0.75 + V((0, -0.05, 0.05))), tuple(b + d * ln)], [0.05, w * 0.75, w, w * 0.30], thick=0.035, cup=0.12, sub=5), mat, **G)
            c = b + d * ln * 0.66 + V((0, -0.065, 0.03))
            m.add(ball(c, (0.115, 0.022, 0.115), seg=14, rings=8), "ink", ao=0, **G)
            m.add(ball(c + V((0, -0.018, 0)), (0.060, 0.020, 0.060), seg=12, rings=8), "crimson", ao=0, **G)
        m.add(tube([(s * 0.12, -0.10, 3.36), (s * 0.34, -0.12, 3.62), (s * 0.40, -0.10, 3.88), (s * 0.28, -0.08, 4.08)], [0.060, 0.045, 0.028, 0.001], seg=8), "thorn", **G)
        m.add(tube([(s * 0.36, -0.12, 3.68), (s * 0.54, -0.14, 3.78), (s * 0.62, -0.12, 3.94)], [0.032, 0.022, 0.001], seg=7), "thorn", **G)
        for x, y, z, r in ((1.42, -0.30, 0.20, 0.20), (1.10, -0.22, 0.98, 0.12)):
            m.add(ball((s * x, y, z), (r * 1.25, r * 1.1, r * 0.4), seg=12, rings=6), "moss", flat=True, **G)
    # Wilted blossom on the keystone.
    for k in range(7):
        a = 2 * math.pi * k / 7
        d = V((math.sin(a), 0, math.cos(a)))
        c = V((0, -0.24, 3.26))
        m.add(blade([tuple(c), tuple(c + d * 0.13 + V((0, -0.07, 0))), tuple(c + d * 0.28 + V((0, -0.02, 0)))], [0.03, 0.095, 0.01], thick=0.018, cup=0.3, sub=4), "petal", **G)
    m.add(ball((0, -0.31, 3.26), 0.075, seg=12, rings=8), "crimson", ao=0, **G)


def forge(m):
    F = dict(obj="Prop_CampForge")
    m.add(box((-0.32, 0.28, 0.06), (1.16, 0.84, 0.12), bevel=0.02), "stone", **F)
    for x in (-0.76, 0.12):
        m.add(box((x, 0.26, 0.40), (0.22, 0.74, 0.60), bevel=0.02), "brick", **F)
    m.add(box((-0.32, 0.56, 0.40), (0.72, 0.16, 0.60), bevel=0.01), "ink", **F)
    m.add(box((-0.32, 0.26, 0.77), (1.18, 0.84, 0.16), bevel=0.02), "stone", **F)
    for k, (w, z, h) in enumerate(((0.92, 0.96, 0.22), (0.74, 1.17, 0.20), (0.56, 1.37, 0.20), (0.46, 1.62, 0.30), (0.46, 1.92, 0.30))):
        m.add(box((-0.32, 0.34, z), (w, w * 0.78, h - 0.012), (0, 0, (-1) ** k * 1.5), 0.02), "brick", **F)
    m.add(box((-0.32, 0.34, 2.11), (0.58, 0.48, 0.08), bevel=0.015), "stone", **F)
    m.add(ball((-0.32, 0.18, 0.15), (0.30, 0.26, 0.12), seg=14, rings=8), "ink", **F)
    for x, y, h, r, l in ((-0.42, 0.10, 0.34, 0.075, -0.04), (-0.30, 0.02, 0.44, 0.090, 0.03), (-0.18, 0.12, 0.30, 0.070, 0.05)):
        m.add(flame((x, y, 0.20), h, r, l), "ember", ao=0, **F)
    # Anvil on a stump
    m.add(lathe([(0.25, 0.0), (0.23, 0.10), (0.22, 0.42), (0.21, 0.44)], (0.62, -0.30, 0), 14), "wood", **F)
    m.add(ring((0.62, -0.30, 0.32), 0.228, 0.018), "iron", **F)
    m.add(box((0.62, -0.30, 0.48), (0.30, 0.22, 0.08), bevel=0.012), "steel", **F)
    m.add(box((0.62, -0.30, 0.56), (0.17, 0.13, 0.12), bevel=0.012), "steel", **F)
    m.add(box((0.62, -0.30, 0.675), (0.42, 0.20, 0.13), bevel=0.014), "steel", **F)
    m.add(tube([(0.43, -0.30, 0.685), (0.30, -0.30, 0.695), (0.18, -0.30, 0.715)], [0.085, 0.055, 0.006], seg=10), "steel", **F)
    m.add(tube([(0.60, -0.46, 0.765), (0.74, -0.18, 0.775)], 0.020, seg=8, sub=1), "wood", **F)
    m.add(box((0.60, -0.45, 0.785), (0.17, 0.09, 0.09), (0, 0, 27), 0.012), "iron", **F)
    m.add(blade([(0.70, -0.22, 0.752), (0.86, -0.36, 0.756), (0.98, -0.46, 0.756)], [0.030, 0.030, 0.004], normal=(0, 0, 1), thick=0.016), "ember", ao=0, **F)
    # Finished blades lean on the hearth
    for x, a, l in ((0.36, 8, 1.02), (0.50, 14, 0.92)):
        d = rot_deg(0, a, 0) @ V((0, 0.16, 1)).normalized()
        b = V((x, -0.02, 0.03))
        m.add(blade([tuple(b), tuple(b + d * 0.12), tuple(b + d * l * 0.74)], [0.004, 0.042, 0.046], thick=0.020), "steel", **F)
        g = b + d * l * 0.75
        m.add(tube([tuple(g - V((0.12, 0, 0))), tuple(g + V((0.12, 0, 0)))], 0.018, seg=8, sub=1), "brass", **F)
        m.add(tube([tuple(g), tuple(g + d * 0.20)], 0.020, seg=8, sub=1), "leather", **F)
        m.add(ball(g + d * 0.22, 0.032, seg=10, rings=7), "brass", **F)
    # The smith's brown hoodie on a peg at the chimney
    m.add(tube([(-0.62, 0.30, 1.52), (-0.80, 0.26, 1.55)], 0.018, seg=8, sub=1), "iron", **F)
    m.add(blade([(-0.76, 0.22, 1.54), (-0.78, 0.18, 1.36), (-0.78, 0.18, 1.12), (-0.77, 0.19, 0.90)], [0.06, 0.18, 0.17, 0.19], normal=(-0.5, -1, 0), thick=0.09, cup=0.25, wave=0.5), "hoodie", **F)
    m.add(ball((-0.77, 0.17, 1.46), (0.12, 0.09, 0.10), seg=12, rings=8), "hoodie", **F)
    # Quenching bucket
    m.add(lathe([(0.15, 0.0), (0.19, 0.32), (0.165, 0.32), (0.16, 0.26)], (-0.62, -0.42, 0), 14), "wood", **F)
    m.add(ring((-0.62, -0.42, 0.09), 0.168, 0.014), "iron", **F)
    m.add(ring((-0.62, -0.42, 0.25), 0.186, 0.014), "iron", **F)
    m.add(lathe([(0.155, 0.255), (0.155, 0.275), (0.02, 0.277)], (-0.62, -0.42, 0), 14), "water", ao=0, **F)


def rune(m):
    R = dict(obj="Prop_CampRune")
    m.add(lathe([(0.66, 0.0), (0.66, 0.10), (0.60, 0.13)], (0, 0.05, 0), 8), "stone", flat=True, **R)
    m.add(lathe([(0.50, 0.13), (0.50, 0.21), (0.45, 0.24)], (0, 0.10, 0), 8), "marble", flat=True, **R)
    m.add(slab([(-0.34, 0.22), (0.34, 0.22), (0.37, 1.10), (0.28, 1.72), (0.06, 1.98), (-0.20, 1.80), (-0.33, 1.25)], 0.26, center=(0, 0.22, 0), bevel=0.035), "stone", **R)
    y = 0.075
    for g in ([(0, 0.42), (0, 1.62)], [(-0.17, 1.44), (0, 1.62), (0.17, 1.44)], [(-0.20, 1.02), (0, 1.22), (0.20, 1.02), (0, 0.82), (-0.20, 1.02)], [(-0.16, 0.50), (0, 0.66), (0.16, 0.50)]):
        m.add(stroke([(x, y, z) for x, z in g], 0.024), "rune", ao=0, **R)
    for z in (0.52, 0.86, 1.20):                         # the side the camera sees from the left
        m.add(stroke([(-0.362, 0.14, z), (-0.366, 0.22, z + 0.14), (-0.362, 0.30, z)], 0.018), "rune", ao=0, **R)
    for x, yy, z, h, a in ((-0.62, 0.05, 1.28, 0.20, 12), (0.60, 0.02, 1.52, 0.24, -14), (0.52, -0.10, 0.92, 0.15, 20), (-0.50, 0.12, 1.86, 0.15, -8)):
        d = rot_deg(0, a, 0) @ V((0, 0, 1))
        c = V((x, yy, z))
        m.add(tube([tuple(c - d * h * 0.6), tuple(c), tuple(c + d * h * 0.8)], [0.002, h * 0.34, 0.002], seg=5, sub=1), "rune", ao=0, flat=True, **R)
    # Lectern with an open book, draped in the friend's grey
    m.add(box((-0.10, -0.42, 0.16), (0.36, 0.28, 0.06), bevel=0.012), "dark", **R)
    m.add(tube([(-0.10, -0.42, 0.18), (-0.10, -0.42, 0.72)], 0.050, seg=10, sub=1), "wood", **R)
    tilt = (24, 0, 0)
    m.add(box((-0.10, -0.42, 0.76), (0.60, 0.42, 0.04), tilt, 0.010), "wood", **R)
    m.add(blade([(-0.10, -0.60, 0.70), (-0.10, -0.66, 0.60), (-0.10, -0.64, 0.38)], [0.20, 0.20, 0.17], thick=0.02, wave=0.5), "grey", **R)
    for s in (1, -1):
        m.add(blade([(-0.10 + s * 0.01, -0.425, 0.795), (-0.10 + s * 0.12, -0.425, 0.835), (-0.10 + s * 0.25, -0.425, 0.805)], [0.16] * 3, normal=(0, -0.4, 1), thick=0.045), "paper", **R)
        for k in range(3):
            m.add(stroke([(-0.10 + s * 0.06, -0.52 + k * 0.075, 0.822 + k * 0.034), (-0.10 + s * 0.20, -0.52 + k * 0.075, 0.822 + k * 0.034)], 0.008), "ink", ao=0, **R)


def altar(m):
    A = dict(obj="Prop_CampAltar")
    m.add(box((0, 0.04, 0.06), (1.74, 0.98, 0.12), bevel=0.025), "stone", **A)
    m.add(box((0, -0.06, 0.38), (1.14, 0.46, 0.54), bevel=0.02), "grave", **A)
    m.add(box((0, -0.06, 0.70), (1.40, 0.62, 0.11), bevel=0.02), "stone", **A)
    m.add(blade([(0, -0.18, 0.765), (0, -0.365, 0.765), (0, -0.388, 0.66), (0, -0.385, 0.45), (0, -0.382, 0.26)], [0.30, 0.30, 0.30, 0.29, 0.03], normal=(0, -1, 0.4), thick=0.022), "shroud", **A)
    # Grave slab behind
    m.add(slab([(-0.40, 0.10), (0.40, 0.10), (0.40, 1.34), (0.26, 1.62), (0, 1.74), (-0.26, 1.62), (-0.40, 1.34)], 0.18, center=(0, 0.38, 0), bevel=0.03), "grave", **A)
    m.add(tube([(0.115 * math.cos(a) - 0.01, 0.275, 1.36 + 0.115 * math.sin(a)) for a in [math.radians(50 + k * 26) for k in range(11)]], [0.004 + 0.026 * math.sin(math.pi * k / 10) for k in range(11)], seg=7, sub=2), "violet", ao=0, **A)
    # Skull
    k = V((0, -0.10, 0.76))
    m.add(ball(k + V((0, 0.02, 0.19)), (0.150, 0.170, 0.150), seg=18, rings=12), "bone", **A)
    m.add(box(k + V((0, -0.09, 0.075)), (0.150, 0.110, 0.110), bevel=0.025), "bone", **A)
    for s in (1, -1):
        m.add(ball(k + V((s * 0.060, -0.128, 0.170)), (0.042, 0.035, 0.046), seg=12, rings=8), "ink", ao=0, **A)
        m.add(ball(k + V((s * 0.060, -0.158, 0.170)), 0.016, seg=8, rings=6), "violet", ao=0, **A)
    m.add(ball(k + V((0, -0.148, 0.110)), (0.016, 0.012, 0.024), seg=8, rings=6), "ink", ao=0, **A)
    for x in (-0.045, -0.015, 0.015, 0.045):
        m.add(box(k + V((x, -0.147, 0.045)), (0.006, 0.008, 0.050)), "ink", ao=0, **A)
    for x, y, h in ((-0.58, -0.20, 0.24), (-0.46, 0.02, 0.36), (0.56, -0.18, 0.32), (0.42, 0.06, 0.18)):
        candle(m, (x, y, 0.75), h, A)
    candle(m, (-0.72, -0.30, 0.12), 0.22, A)
    for s, ph in ((1, 0), (-1, 1.5)):                    # iron fence posts
        m.add(tube([(s * 0.72, 0.40, 0.10), (s * 0.72, 0.40, 1.16)], 0.026, seg=8, sub=1), "iron", **A)
        m.add(tube([(s * 0.72, 0.40, 1.14), (s * 0.72, 0.40, 1.22), (s * 0.72, 0.40, 1.38)], [0.030, 0.060, 0.002], seg=6, sub=1), "iron", **A)
        m.add(tube([(s * 0.72, 0.38, 1.02), (s * 0.58, 0.36, 0.88), (s * 0.42, 0.34, 0.98)], 0.018, seg=7), "iron", **A)
    for c, a in ((V((0.66, -0.38, 0.15)), 25), (V((0.62, -0.36, 0.19)), -40)):
        d = rot_deg(0, 0, a) @ V((0.17, 0, 0))
        m.add(tube([tuple(c - d), tuple(c + d)], 0.022, seg=8, sub=1), "bone", **A)
        for e in (1, -1):
            m.add(ball(c + d * e, 0.036, seg=8, rings=6), "bone", **A)


def kitchen(m):
    K = dict(obj="Prop_CampKitchen")
    # Quest board
    for s in (1, -1):
        m.add(box((s * 0.66, 0.52, 0.88), (0.10, 0.10, 1.76), (0, s * 1.5, 0), 0.012), "dark", **K)
    m.add(box((0, 0.52, 1.18), (1.26, 0.06, 0.82), bevel=0.012), "wood", **K)
    for s in (1, -1):
        m.add(blade([(s * 0.01, 0.50, 1.96), (s * 0.44, 0.50, 1.84), (s * 0.86, 0.50, 1.70)], [0.26, 0.26, 0.25], normal=(s * 0.3, 0, 1), thick=0.05), "blue", **K)
    for x, z, w, h, a, mat in ((-0.40, 1.34, 0.28, 0.36, 4, "paper"), (-0.06, 1.22, 0.30, 0.40, -5, "paper"), (0.36, 1.34, 0.32, 0.30, 3, "paper"), (0.34, 0.98, 0.26, 0.24, -7, "paper"), (-0.42, 0.93, 0.24, 0.22, -3, "paper")):
        m.add(box((x, 0.478, z), (w, 0.014, h), (0, a, 0)), mat, ao=0.3, flat=True, **K)
        for k in range(3):
            m.add(stroke([(x - w * 0.32, 0.466, z + h * 0.10 - k * 0.055), (x + w * 0.30, 0.466, z + h * 0.10 - k * 0.055)], 0.008), "ink", ao=0, **K)
        m.add(ball((x, 0.462, z + h * 0.38), 0.022, seg=8, rings=6), "seal", ao=0, **K)
    # Fire ring and logs
    c = V((0, -0.22, 0))
    for k in range(10):
        a = 2 * math.pi * k / 10
        m.add(ball(c + V((math.cos(a) * 0.42, math.sin(a) * 0.40, 0.06)), (0.115, 0.10, 0.085), (0, 0, k * 40), 10, 7), "stone", flat=True, **K)
    for k in range(4):
        a = math.pi * k / 4 + 0.3
        d = V((math.cos(a) * 0.30, math.sin(a) * 0.28, 0))
        m.add(tube([tuple(c + d + V((0, 0, 0.05))), tuple(c - d * 0.5 + V((0, 0, 0.17)))], 0.048, seg=9, sub=1), "wood", **K)
    for x, y, h, r, l in ((-0.17, -0.10, 0.36, 0.085, -0.05), (0.02, -0.17, 0.42, 0.095, 0.02), (0.18, -0.06, 0.34, 0.080, 0.06), (0.0, 0.10, 0.36, 0.09, 0.0)):
        m.add(flame(c + V((x, y, 0.08)), h, r, l), "ember", ao=0, **K)
    # Tripod and cauldron
    top = c + V((0, 0, 1.36))
    for a in (200, 330, 90):
        q = math.radians(a)
        m.add(tube([tuple(c + V((math.cos(q) * 0.58, math.sin(q) * 0.52, 0.0))), tuple(top + V((-math.cos(q) * 0.05, -math.sin(q) * 0.05, 0.08)))], 0.028, seg=8, sub=1), "dark", **K)
    m.add(tube([tuple(top), tuple(top - V((0, 0, 0.32)))], 0.012, seg=6, sub=1), "iron", **K)
    m.add(tube([tuple(c + V((-0.29, 0, 0.82))), tuple(c + V((-0.20, 0, 1.00))), tuple(c + V((0, 0, 1.06))), tuple(c + V((0.20, 0, 1.00))), tuple(c + V((0.29, 0, 0.82)))], 0.015, seg=7), "iron", **K)
    m.add(lathe([(0.10, 0.46), (0.25, 0.52), (0.32, 0.66), (0.28, 0.80), (0.33, 0.85), (0.29, 0.86), (0.25, 0.80)], tuple(c), 18), "iron", **K)
    m.add(lathe([(0.265, 0.79), (0.265, 0.815), (0.02, 0.82)], tuple(c), 18), "stew", ao=0, **K)
    for x, y in ((-0.10, -0.06), (0.09, 0.05), (0.05, -0.13)):
        m.add(ball(c + V((x, y, 0.825)), (0.045, 0.040, 0.025), seg=9, rings=6), "seal", ao=0, **K)
    m.add(tube([tuple(c + V((0.10, 0.02, 0.82))), tuple(c + V((0.26, 0.06, 1.14)))], 0.016, seg=7, sub=1), "wood", **K)
    for s, h in ((-0.06, 0.34), (0.08, 0.26)):
        p = c + V((s, 0.02, 0.88))
        m.add(tube([tuple(p), tuple(p + V((0.05, 0, h * 0.4))), tuple(p + V((-0.03, 0, h * 0.75))), tuple(p + V((0.03, 0, h)))], [0.012, 0.032, 0.024, 0.001], seg=7), "steam", ao=0, **K)
    # Vegetable crate
    m.add(box((-0.68, -0.10, 0.15), (0.40, 0.36, 0.28), (0, 0, 10), 0.012), "wood", **K)
    for x, y, r, mat in ((-0.76, -0.16, 0.085, "seal"), (-0.62, -0.14, 0.095, "moss"), (-0.70, -0.02, 0.09, "seal")):
        m.add(ball((x, y, 0.32), r, seg=12, rings=8), mat, **K)


def cafe(m):
    T = dict(obj="Prop_CafeTable")
    rnd = random.Random(12)
    top = 0.80
    for i in range(5):
        m.add(box((0, -0.48 + i * 0.24, top - 0.035), (2.30 + rnd.uniform(-0.03, 0.03), 0.232, 0.07), (0, 0, rnd.uniform(-0.4, 0.4)), 0.014), "wood", tint=lambda c, n, v=rnd.uniform(0.84, 1): (v, v, v), **T)
    for x in (-0.88, 0.88):
        for s in (1, -1):
            m.add(box((x, s * 0.24, 0.37), (0.10, 0.10, 0.86), (s * 28, 0, 0), 0.014), "dark", **T)
        m.add(box((x, 0, 0.70), (0.10, 1.04, 0.08), bevel=0.012), "dark", **T)
    m.add(box((0, 0, 0.38), (1.90, 0.08, 0.10), bevel=0.012), "dark", **T)
    for s in (1, -1):
        y = s * 0.95
        for k in (-0.105, 0.105):
            m.add(box((0, y + k, 0.42), (2.10, 0.195, 0.06), (0, 0, rnd.uniform(-0.5, 0.5)), 0.012), "wood", **T)
        for x in (-0.78, 0.78):
            m.add(box((x, y, 0.20), (0.09, 0.34, 0.40), bevel=0.012), "dark", **T)
    # Soul Anchor: a lantern on a spike driven through the table, chained to it
    m.add(lathe([(0.15, 0), (0.17, 0.03), (0.13, 0.06)], (0, 0, top), 12), "iron", flat=True, **T)
    m.add(tube([(0, 0, 0.10), (0, 0, 0.45), (0, 0, top)], [0.004, 0.035, 0.040], seg=8, sub=1), "iron", **T)
    m.add(lathe([(0.075, 0.07), (0.115, 0.15), (0.115, 0.29), (0.07, 0.36)], (0, 0, top), 12), "soul", ao=0, **T)
    for k in range(5):
        a = 2 * math.pi * k / 5
        x, y = math.cos(a), math.sin(a)
        m.add(tube([(x * 0.12, y * 0.12, top + 0.05), (x * 0.135, y * 0.135, top + 0.22), (x * 0.08, y * 0.08, top + 0.38)], 0.012, seg=6), "iron", **T)
    m.add(lathe([(0.14, 0.36), (0.12, 0.40), (0.04, 0.46), (0.015, 0.50)], (0, 0, top), 12), "iron", flat=True, **T)
    m.add(ring((0, 0, top + 0.55), 0.045, 0.011, "Y", 12), "brass", **T)
    for a in (35, 145, 215, 325):
        q = math.radians(a)
        for k in range(5):
            r = 0.20 + k * 0.075
            c = V((math.cos(q) * r, math.sin(q) * r * 0.9, top + 0.016))
            m.add(ring(c, 0.030, 0.009, "Z", 10), "iron", **T)
    # Seven mugs; the one of the friend left at the palace stands apart, turned over
    for i, (x, y, mat) in enumerate(((-0.95, -0.36, "seal"), (-0.48, -0.40, "hoodie"), (0.50, -0.42, "blue"), (0.92, -0.22, "grey"), (-0.80, 0.34, "bone"), (-0.26, 0.42, "brass"))):
        m.add(lathe([(0.058, 0), (0.068, 0.02), (0.068, 0.135), (0.058, 0.135), (0.055, 0.105)], (x, y, top), 14), mat, **T)
        m.add(lathe([(0.056, 0.100), (0.056, 0.112), (0.01, 0.113)], (x, y, top), 14), "coffee", ao=0, **T)
        a = math.radians(-150 + i * 65)
        d = V((math.cos(a), math.sin(a), 0))
        c = V((x, y, top + 0.070)) + d * 0.066
        m.add(tube([tuple(c + V((0, 0, 0.040))), tuple(c + d * 0.045 + V((0, 0, 0.025))), tuple(c + d * 0.045 - V((0, 0, 0.025))), tuple(c - V((0, 0, 0.040)))], 0.012, seg=7), mat, **T)
    m.add(lathe([(0.068, 0), (0.068, 0.115), (0.058, 0.135)], (0.94, 0.38, top), 14), "green", **T)
    for x, y in ((-0.48, -0.40), (0.50, -0.42)):
        m.add(tube([(x, y, top + 0.13), (x + 0.03, y, top + 0.20), (x - 0.02, y, top + 0.27), (x + 0.02, y, top + 0.35)], [0.006, 0.018, 0.014, 0.001], seg=7), "steam", ao=0, **T)
    # The last selfie, a plate of cake and a folded green jacket on the empty seat
    m.add(box((-0.22, -0.36, top + 0.008), (0.20, 0.24, 0.012), (0, 0, 14)), "bone", flat=True, **T)
    m.add(box((-0.225, -0.345, top + 0.016), (0.15, 0.145, 0.008), (0, 0, 14)), "blue", flat=True, **T)
    m.add(lathe([(0.10, 0), (0.15, 0.022), (0.14, 0.028), (0.02, 0.018)], (0.22, -0.34, top), 16), "bone", **T)
    m.add(box((0.22, -0.34, top + 0.065), (0.13, 0.085, 0.08), (0, 0, 25), 0.010), "stew", **T)
    m.add(ball((0.22, -0.34, top + 0.118), 0.026, seg=10, rings=7), "seal", **T)
    m.add(box((0.62, -0.95, 0.495), (0.40, 0.30, 0.09), (0, 0, 6), 0.035), "green", **T)
    m.add(box((0.60, -0.96, 0.555), (0.34, 0.24, 0.05), (0, 0, -3), 0.022), "green", **T)


def main():
    m = Model("Prop_CampAndBossGate", 1.6)
    m.layout = {"Prop_BossGate": (-3.6, 0, 0), "Prop_CampForge": (-0.6, 0, 0), "Prop_CampRune": (1.3, 0, 0), "Prop_CampAltar": (3.2, 0, 0), "Prop_CampKitchen": (5.4, 0, 0), "Prop_CafeTable": (8.0, 0, 0)}
    M = m.material
    M("marble", "Mat_Camp_AgedMarble", "#A9A896", rough=0.5)
    M("stone", "Mat_Camp_Stone", "#62635E")
    M("grave", "Mat_Camp_GraveSlab", "#4A4C58")
    M("brick", "Mat_Camp_Brick", "#7A4634")
    M("bark", "Mat_Boss_Bark", "#5A4636")
    M("dark", "Mat_Camp_DarkTimber", "#3C2A1E")
    M("wood", "Mat_Camp_Timber", "#6A4A30")
    M("thorn", "Mat_Boss_Thorn", "#8C6A56")
    M("moss", "Mat_Camp_Moss", "#4C5B34")
    M("ink", "Mat_Camp_Ink", "#15161B")
    M("veil", "Mat_Boss_VeilGlow", "#4A0E1C")
    M("wing", "Mat_Boss_MothWing", "#8E4A48")
    M("wing2", "Mat_Boss_MothWingLow", "#6B5A3C")
    M("petal", "Mat_Boss_WiltedMaroon", "#9A2F42")
    M("iron", "Mat_Camp_Iron", "#3A3D42", metallic=0.4)
    M("steel", "Mat_Camp_Steel", "#8A929C", metallic=0.6, rough=0.4)
    M("brass", "Mat_Camp_Brass", "#B98A3A", metallic=0.5, rough=0.4)
    M("leather", "Mat_Camp_Leather", "#5A3B27")
    M("hoodie", "Mat_Camp_HoodieCloth", "#7A5232")
    M("grey", "Mat_Camp_GreyCloth", "#7C7F86")
    M("blue", "Mat_Camp_BlueCloth", "#2F5078")
    M("shroud", "Mat_Camp_ShroudCloth", "#3A2A4C")
    M("bone", "Mat_Camp_Bone", "#CFC6AC")
    M("wax", "Mat_Camp_Wax", "#D8CFB8")
    M("paper", "Mat_Camp_Paper", "#DCCBA0")
    M("seal", "Mat_Camp_RedSeal", "#A8322E")
    M("water", "Mat_Camp_Water", "#3E6E86")
    M("stew", "Mat_Camp_Stew", "#C47A34")
    M("steam", "Mat_Camp_Steam", "#D8D4CC", glow=0.6)
    M("crimson", "Mat_Boss_CrimsonGlow", "#FF3B4E", glow=4)
    M("ember", "Mat_Camp_EmberGlow", "#FF8A2A", glow=4)
    M("violet", "Mat_Camp_VioletGlow", "#B06BFF", glow=4)
    M("rune", "Mat_Camp_CyanRune", "#54E6F4", glow=4)
    M("green", "Mat_Camp_GreenCloth", "#3F6B45")
    M("coffee", "Mat_Item_Coffee", "#3A2015")
    M("soul", "Mat_Camp_SoulGlow", "#FFB84A", glow=4)
    for build in (boss_gate, forge, rune, altar, kitchen, cafe):
        build(m)
    m.build()
    names = [o.name for o in m.objects]
    m.finish(stage=6.0, zoom=1.05, wide=True, extra=[(n, [n]) for n in names])


main()
