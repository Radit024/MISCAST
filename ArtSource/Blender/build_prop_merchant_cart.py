"""
Prop_MerchantCart: the room 9 travelling shop (merchant/design.md).

The cart, a display table and three goods are separate objects, each pivoting at its base:
Kopi Hangat (Prop_WarmCoffee), Gulungan Kontrak Roh (Prop_SpiritScroll), Batu Asah (Prop_FlashWhetstone).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from miscast_model_kit import *  # noqa: E402,F403


def ring(c, r, tube_r, axis="X", seg=8, n=16):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        u, w = math.cos(a) * r, math.sin(a) * r
        pts.append({"X": (c[0], c[1] + u, c[2] + w), "Z": (c[0] + u, c[1] + w, c[2]), "Y": (c[0] + u, c[1], c[2] + w)}[axis])
    up = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[axis]
    return tube(pts, tube_r, seg=seg, sub=1, closed=True, up=up)


def main():
    m = Model("Prop_MerchantCart", 1.4)
    TOP = 0.98
    m.layout = {"Prop_MerchantCart": (0, 0, 0), "Prop_WarmCoffee": (-0.52, -0.30, TOP), "Prop_SpiritScroll": (0.0, -0.32, TOP), "Prop_FlashWhetstone": (0.52, -0.30, TOP), "Prop_ShopTable": (2.35, -0.30, 0)}
    M = m.material
    M("wood", "Mat_Cart_Timber", "#6A4A30")
    M("dark", "Mat_Cart_DarkTimber", "#3C2A1E")
    M("maroon", "Mat_Cart_AwningMaroon", "#742A2E")
    M("cream", "Mat_Cart_AwningNavy", "#27374F")
    M("brass", "Mat_Cart_Brass", "#B98A3A", metallic=0.5, rough=0.4)
    M("iron", "Mat_Cart_Iron", "#3A3D42", metallic=0.4)
    M("cloth", "Mat_Cart_SackCloth", "#8F7B58")
    M("lamp", "Mat_Cart_LanternGlow", "#FFC45A", glow=4)
    M("mug", "Mat_Item_Ceramic", "#C9BFA8", rough=0.4)
    M("coffee", "Mat_Item_Coffee", "#3A2015")
    M("steam", "Mat_Item_Steam", "#D8D4CC", glow=0.6)
    M("paper", "Mat_Item_Parchment", "#D0BC8E")
    M("seal", "Mat_Item_CrimsonSeal", "#96272C")
    M("rope", "Mat_Item_ShimenawaRope", "#B59A62")
    M("stone", "Mat_Item_Whetstone", "#5C6E7A")
    M("spark", "Mat_Item_FlashSpark", "#6FEBFF", glow=5)
    M("leather", "Mat_Item_Leather", "#5A3B27")
    rnd = random.Random(3)
    C = dict(obj="Prop_MerchantCart")

    # Counter box with plank faces.
    for i in range(6):
        x = -0.80 + i * 0.32
        m.add(box((x, -0.40, 0.68), (0.305, 0.045, 0.46 + rnd.uniform(-0.012, 0.012)), (0, rnd.uniform(-0.6, 0.6), 0), 0.010), "wood", tint=lambda c, n, v=rnd.uniform(0.75, 1): (v, v, v), **C)
        m.add(box((x, 0.40, 0.68), (0.305, 0.045, 0.46), bevel=0.010), "wood", tint=lambda c, n, v=rnd.uniform(0.7, 0.95): (v, v, v), **C)
    for s in (1, -1):
        for k in range(2):
            m.add(box((s * 0.945, -0.2 + k * 0.4, 0.68), (0.045, 0.385, 0.46), bevel=0.010), "wood", tint=lambda c, n: (0.85, 0.85, 0.85), **C)
        for y in (-0.42, 0.42):
            m.add(box((s * 0.955, y, 1.14), (0.070, 0.070, 1.44), bevel=0.012), "dark", **C)
            m.add(box((s * 0.965, y, 0.55), (0.080, 0.080, 0.045), bevel=0.008), "brass", **C)
    for i in range(4):
        m.add(box((0, -0.375 + i * 0.25, TOP - 0.03), (2.06, 0.242, 0.060), (0, 0, rnd.uniform(-0.3, 0.3)), 0.012), "wood", tint=lambda c, n, v=rnd.uniform(0.82, 1): (v, v, v), **C)
    for z in (0.49, 0.88):
        m.add(box((0, -0.428, z), (1.90, 0.026, 0.050), bevel=0.007), "dark", **C)
    m.add(tube([(0.085 * math.cos(a), -0.440, 0.69 + 0.085 * math.sin(a)) for a in [k * math.pi / 7 for k in range(14)]], 0.013, seg=7, sub=2, closed=True), "brass", ao=0.2, **C)
    m.add(ball((0, -0.436, 0.69), (0.042, 0.016, 0.042), seg=12, rings=6), "brass", ao=0.2, **C)

    # Wheels, axle and pull shafts.
    m.add(tube([(-1.13, 0.06, 0.40), (1.13, 0.06, 0.40)], 0.038, seg=10, sub=1), "dark", **C)
    for s in (1, -1):
        c = (s * 1.075, 0.06, 0.40)
        m.add(ring(c, 0.335, (0.036, 0.044), n=24), "dark", **C)
        m.add(ring(c, 0.378, (0.040, 0.014), n=24), "iron", **C)
        for k in range(8):
            a = k * math.pi / 4 + 0.2
            m.add(tube([(c[0], c[1] + math.cos(a) * 0.05, c[2] + math.sin(a) * 0.05), (c[0], c[1] + math.cos(a) * 0.33, c[2] + math.sin(a) * 0.33)], [0.024, 0.017], seg=7, sub=1), "wood", **C)
        m.add(tube([(c[0] - 0.055, c[1], c[2]), (c[0] + 0.055, c[1], c[2])], [0.075, 0.062], seg=14, sub=1), "wood", **C)
        m.add(ball((c[0] + s * 0.060, c[1], c[2]), (0.030, 0.038, 0.038), seg=10, rings=6), "brass", **C)
        m.add(tube([(s * 0.62, 0.40, 0.52), (s * 0.60, 0.80, 0.50), (s * 0.50, 1.20, 0.34)], [0.034, 0.030, 0.026], seg=8), "dark", **C)
        m.add(box((s * 0.80, -0.36, 0.23), (0.075, 0.075, 0.46), bevel=0.012), "dark", **C)
    m.add(tube([(-0.54, 1.18, 0.35), (0.54, 1.18, 0.35)], 0.022, seg=8, sub=1), "dark", **C)

    # Striped awning with a scalloped valance, sagging a little.
    n = 9
    for i in range(n):
        x = -1.12 + (i + 0.5) * 2.24 / n
        sag = 0.045 * math.cos((x / 1.12) * math.pi / 2)
        col = "maroon" if i % 2 == 0 else "cream"
        w = 1.12 / n + 0.002
        m.add(blade([(x, 0.60, 1.83 - sag * 0.4), (x, 0.24, 2.03 - sag * 0.4), (x, -0.06, 2.10 - sag * 0.3), (x, -0.42, 1.93 - sag), (x, -0.76, 1.735 - sag)], [w] * 5, normal=(0, 0, 1), thick=0.024, cross=4, sub=4), col, **C)
        m.add(blade([(x, -0.765, 1.750 - sag), (x, -0.785, 1.655 - sag), (x, -0.780, 1.565 - sag)], [w, w * 0.98, w * 0.22], normal=(0, -1, 0), thick=0.020, cross=6, sub=4), col, tint=lambda c, nn: (0.8, 0.8, 0.8), **C)
    for y, z in ((0.42, 1.875), (-0.42, 1.832)):
        m.add(tube([(-1.08, y, z), (1.08, y, z)], 0.026, seg=8, sub=1), "dark", **C)
    for s in (1, -1):
        m.add(tube([(s * 0.955, -0.42, 1.52), (s * 0.955, -0.60, 1.62), (s * 0.955, -0.73, 1.72)], 0.020, seg=7), "dark", **C)
        x, y = s * 0.80, -0.62                          # hanging lanterns
        m.add(tube([(x, y, 1.74), (x, y, 1.52)], 0.006, seg=6, sub=1), "brass", **C)
        m.add(ring((x, y, 1.505), 0.024, 0.005, "Y", 6, 12), "brass", **C)
        m.add(lathe([(0.018, 1.480), (0.066, 1.440), (0.070, 1.425), (0.050, 1.420)], (x, y, 0), 8), "brass", flat=True, **C)
        m.add(lathe([(0.046, 1.420), (0.052, 1.370), (0.046, 1.310)], (x, y, 0), 10), "lamp", ao=0, **C)
        m.add(lathe([(0.052, 1.312), (0.066, 1.300), (0.056, 1.275), (0.020, 1.262)], (x, y, 0), 8), "brass", flat=True, **C)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            m.add(tube([(x + 0.058 * math.cos(a), y + 0.058 * math.sin(a), 1.425), (x + 0.058 * math.cos(a), y + 0.058 * math.sin(a), 1.305)], 0.0055, seg=5, sub=1), "brass", **C)

    # Back shelf stock: polaroids on a string, crates, sack and bottles.
    m.add(box((0, 0.36, 1.36), (1.86, 0.20, 0.032), bevel=0.007), "dark", **C)
    for x, h, r, k in ((-0.75, 0.17, 0.045, "seal"), (-0.62, 0.13, 0.050, "stone"), (-0.50, 0.19, 0.036, "brass"), (0.60, 0.15, 0.048, "maroon"), (0.74, 0.19, 0.040, "stone")):
        m.add(lathe([(r * 0.9, 0), (r, 0.01), (r, h * 0.60), (r * 0.35, h * 0.78), (r * 0.35, h), (r * 0.45, h + 0.012)], (x, 0.36, 1.376), 12), k, **C)
    m.add(box((0.05, 0.36, 1.47), (0.34, 0.17, 0.19), (0, 0, 5), 0.012), "wood", **C)
    m.add(tube([(-0.92, 0.33, 1.78), (-0.45, 0.33, 1.68), (0, 0.33, 1.655), (0.45, 0.33, 1.68), (0.92, 0.33, 1.78)], 0.005, seg=5), "rope", **C)
    for i in range(6):
        x = -0.65 + i * 0.26
        z = 1.655 + 0.125 * (x / 0.92) ** 2
        a = rnd.uniform(-7, 7)
        m.add(box((x, 0.325, z - 0.075), (0.105, 0.008, 0.125), (0, a, 0), 0.002), "paper", ao=0.1, **C)
        m.add(box((x, 0.319, z - 0.066), (0.082, 0.006, 0.080), (0, a, 0)), ("cream", "maroon", "stone")[i % 3], ao=0, **C)
    m.add(fuse(ball((1.30, -0.36, 0.17), (0.19, 0.18, 0.18)) + tube([(1.30, -0.36, 0.28), (1.31, -0.35, 0.40), (1.33, -0.34, 0.47)], [0.11, 0.050, 0.085]) + box((1.30, -0.36, 0.05), (0.30, 0.28, 0.10), bevel=0.04), 0.017, 3, 900), "cloth", **C)
    m.add(ring((1.31, -0.35, 0.395), 0.058, 0.013, "Z", 7, 12), "rope", **C)
    m.add(box((-1.36, -0.30, 0.17), (0.38, 0.36, 0.34), (0, 0, 14), 0.014), "wood", **C)
    for z in (0.045, 0.295):
        m.add(box((-1.36, -0.30, z), (0.40, 0.38, 0.045), (0, 0, 14), 0.008), "dark", **C)

    # Display table: plank top on four legs with pennants on the front and the left side.
    T = dict(obj="Prop_ShopTable")
    for i in range(4):
        m.add(box((-0.3675 + i * 0.245, 0, 0.605), (0.238, 0.98, 0.055), (0, 0, rnd.uniform(-0.4, 0.4)), 0.012), "wood", tint=lambda c, n, v=rnd.uniform(0.82, 1): (v, v, v), **T)
    for x in (-0.40, 0.40):
        m.add(box((x, 0, 0.525), (0.045, 0.78, 0.10), bevel=0.008), "dark", **T)
        m.add(box((0, x, 0.525), (0.78, 0.045, 0.10), bevel=0.008), "dark", **T)
        for y in (-0.40, 0.40):
            m.add(box((x, y, 0.29), (0.085, 0.085, 0.58), bevel=0.012), "dark", **T)
            m.add(box((x, y, 0.10), (0.098, 0.098, 0.045), bevel=0.008), "brass", **T)
    m.add(box((0, 0, 0.17), (0.74, 0.74, 0.035), bevel=0.008), "wood", tint=lambda c, n: (0.7, 0.7, 0.7), **T)
    m.add(box((0, 0, 0.638), (0.70, 0.70, 0.014), bevel=0.004), "maroon", **T)
    for i in range(4):                                  # pennants in the awning colours
        u, col = -0.369 + i * 0.246, "maroon" if i % 2 == 0 else "cream"
        flag = [(-0.121, 0.115), (0.121, 0.115), (0.121, -0.05), (0, -0.135), (-0.121, -0.05)]
        m.add(slab(flag, 0.016, axis="Y", center=(u, -0.503, 0.515), bevel=0.003), col, **T)
        m.add(slab(flag, 0.016, axis="Y", bevel=0.003).moved((-0.503, u, 0.515), (0, 0, 90)), col, **T)
        for c in ((u, -0.512, 0.385), (-0.512, u, 0.385)):
            m.add(ball(c, 0.020, seg=10, rings=6), "brass", ao=0.2, **T)

    # ---------------------------------------------------------------- goods
    K = dict(obj="Prop_WarmCoffee")
    m.add(lathe([(0.062, 0.0), (0.075, 0.006), (0.108, 0.020), (0.112, 0.026), (0.060, 0.022)], seg=24), "mug", ao=0.4, **K)
    cup = fuse(lathe([(0.050, 0.020), (0.064, 0.034), (0.072, 0.075), (0.072, 0.148), (0.068, 0.156)], seg=28), 0.0045, 1, 1500, carve=tube([(0, 0, 0.050), (0, 0, 0.20)], 0.060, seg=24, sub=1, round_caps=False))
    m.add(cup, "mug", ao=0.5, **K)
    m.add(tube([(0.066, 0, 0.128), (0.105, 0, 0.130), (0.120, 0, 0.092), (0.100, 0, 0.056), (0.066, 0, 0.056)], (0.010, 0.013), seg=8), "mug", ao=0.4, **K)
    m.add(lathe([(0.0615, 0.118), (0.0615, 0.128)], seg=24), "coffee", ao=0, **K)
    m.add(ring((0, 0, 0.096), 0.0725, (0.0025, 0.009), "Z", 6, 24), "seal", ao=0, **K)
    for x, h, ph in ((-0.022, 0.17, 0), (0.016, 0.22, 1.4)):
        m.add(tube([(x + 0.018 * math.sin(ph + k * 1.35), 0.008 * k, 0.145 + h * k / 5) for k in range(6)], [0.004, 0.0085, 0.010, 0.0085, 0.006, 0.0008], seg=6), "steam", ao=0, **K)

    R = dict(obj="Prop_SpiritScroll")
    m.add(tube([(-0.135, 0, 0.050), (0.135, 0, 0.050)], 0.043, seg=20, sub=1, round_caps=False), "paper", ao=0.4, **R)
    m.add(blade([(0, -0.030, 0.012), (0, -0.090, 0.008), (0, -0.150, 0.010), (0, -0.172, 0.030)], [0.130] * 4, normal=(0, 0, 1), thick=0.008, cross=4), "paper", ao=0.3, **R)
    m.add(tube([(-0.150, 0, 0.050), (0.150, 0, 0.050)], 0.046, seg=20, sub=1, round_caps=False).moved(scale=(0.30, 1.06, 1.0)), "seal", ao=0.2, **R)
    for s in (1, -1):
        m.add(tube([(s * 0.130, 0, 0.050), (s * 0.182, 0, 0.050)], [0.017, 0.016], seg=10, sub=1), "seal", ao=0.3, **R)
        m.add(ball((s * 0.192, 0, 0.050), 0.024, seg=12, rings=8), "brass", ao=0.2, **R)
        m.add(ring((s * 0.072, 0, 0.050), 0.049, 0.0075, "X", 6, 18), "rope", ao=0.3, **R)
    m.add(ball((0, -0.034, 0.088), (0.022, 0.020, 0.013), (38, 0, 0), 12, 6), "brass", ao=0, **R)
    for x in (-0.026, 0.026):                           # shimenawa tails
        m.add(tube([(x * 0.4, -0.046, 0.078), (x, -0.062, 0.045), (x * 1.5, -0.078, 0.014)], [0.007, 0.007, 0.009], seg=6), "rope", ao=0.2, **R)
    for i in range(3):                                  # contract glyph strokes
        m.add(tube([(-0.055 + i * 0.05, -0.098, 0.0135), (-0.035 + i * 0.05, -0.136, 0.0135)], [0.006, 0.0012], seg=5, sub=1), "coffee", ao=0, **R)

    W = dict(obj="Prop_FlashWhetstone")
    m.add(slab([(-0.150, -0.085), (0.140, -0.100), (0.165, 0.070), (-0.010, 0.105), (-0.160, 0.080)], 0.012, axis="Z", center=(0, 0, 0.007), bevel=0.004), "leather", ao=0.3, **W)
    st = Geo([V(p) for p in ((-0.115, -0.045, 0.012), (0.115, -0.050, 0.012), (0.120, 0.045, 0.012), (-0.110, 0.050, 0.012), (-0.095, -0.032, 0.072), (0.080, -0.036, 0.088), (0.095, 0.030, 0.078), (-0.088, 0.036, 0.066))],
             [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    st = fuse(st, 0.006, 1, 420, carve=box((0.115, -0.050, 0.088), (0.06, 0.05, 0.05), (20, 30, 30)))
    m.add(st, "stone", ao=0.4, flat=True, **W)
    sf = Surface(st)
    bolt = [(-0.080, 0.012), (-0.030, -0.012), (-0.022, 0.014), (0.030, -0.014), (0.036, 0.010), (0.078, -0.010)]
    m.add(sf.line([(x, y, 2) for x, y in bolt], [0.002, 0.0065, 0.006, 0.0065, 0.005, 0.001], (0, 0, -1), lift=0.0015, sub=1, seg=5), "spark", ao=0, **W)
    for x, z in ((-0.055, 0.045), (0.045, 0.050)):
        m.add(sf.line([(x - 0.020, -2, z + 0.014), (x, -2, z - 0.006), (x + 0.006, -2, z + 0.008), (x + 0.028, -2, z - 0.014)], [0.001, 0.0045, 0.0045, 0.001], lift=0.001, sub=1, seg=5), "spark", ao=0, **W)
    for x, y, z, a in ((-0.115, 0.0, 0.095, -30), (0.112, 0.012, 0.118, 25), (0.02, 0.0, 0.125, 5)):
        d = rot_deg(0, a, 0) @ V((0, 0, 1))
        c = V((x, y, z))
        m.add(tube([tuple(c - d * 0.020), tuple(c), tuple(c + d * 0.030)], [0.0008, 0.0075, 0.0008], seg=4, sub=1), "spark", ao=0, flat=True, **W)
    m.build()
    names = [o.name for o in m.objects]
    m.finish(stage=3.2, zoom=1.06, wide=True, extra=[(n, [n]) for n in names])


main()
