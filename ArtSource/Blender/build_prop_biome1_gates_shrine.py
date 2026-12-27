"""
Prop_Biome1_GatesAndShrine: arena kit for the Withered Fairy Forest. Each object pivots at its base.

  Prop_ForestGate      elven stone arch choked by roots; the keystone shows the reward (front -Y)
  Prop_ForestVeil      green light that fills the gate when it leads somewhere
  Prop_Veil_*          the same light in the colour of a room reward, with its sign
  Prop_SpiritShrine    Japanese spirit altar for the contracts, bound with shimenawa and shide
  Prop_ArenaPillar_A   broken marble column, 1.2 m wide and 2.2 m tall like the arena collider
  Prop_ArenaPillar_B   gnarled root stump with the same footprint
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from miscast_model_kit import *  # noqa: E402,F403


def shide(p, s=1.0, normal=(0, -1, 0)):
    """Folded paper streamer: a zigzag of small plates."""
    g = Geo()
    n = V(normal).normalized()
    side = V((0, 0, 1)).cross(n)
    for i in range(4):
        c = V(p) + side * (0.026 * s * (1 if i % 2 else -1)) + V((0, 0, -0.050 * s * (i + 0.5)))
        a = math.degrees(math.atan2(n.x, -n.y))
        g = g + box(c + n * 0.004 * i, (0.058 * s, 0.008, 0.066 * s), (0, 12 * (1 if i % 2 else -1), a))
    return g


def rope(points, r, turns=1.0, closed=False):
    """Twisted straw rope made of two strands."""
    dense = [V(p) for p in (spline(points + points[:1], 8)[:-1] if closed else spline(points, 8))]
    out = Geo()
    n = len(dense)
    for ph in (0, math.pi):
        pts = []
        for i, p in enumerate(dense):
            t = (dense[(i + 1) % n] - dense[i - 1]) if (closed or 0 < i < n - 1) else (dense[min(i + 1, n - 1)] - dense[max(i - 1, 0)])
            t.normalize()
            u = t.cross(V((0, 0, 1)))
            u = u.normalized() if u.length > 1e-3 else V((1, 0, 0))
            w = u.cross(t)
            a = ph + 2 * math.pi * turns * i / (n if closed else n - 1)
            pts.append(tuple(p + (u * math.cos(a) + w * math.sin(a)) * r * 0.5))
        out = out + tube(pts, r * 0.62, seg=7, sub=1, closed=closed)
    return out


def emblem(kind):
    """Reward sign on a gate's veil, about 1 m tall, as (geometry, material) pairs in the plane facing -Y."""
    y = 0.055
    line = lambda pts, w: tube([(x, y, z) for x, z in pts], w, seg=7, sub=3)
    plate = lambda pts, d=0.05: slab(pts, d, center=(0, y, 0))
    if kind == "Karasu":                                 # crow feather
        vane = [(-0.20, 1.02), (-0.36, 1.22), (-0.20, 1.26), (-0.32, 1.46), (-0.12, 1.50), (-0.18, 1.74), (0.06, 1.86), (0.36, 2.02),
                (0.36, 1.66), (0.22, 1.60), (0.30, 1.40), (0.12, 1.34), (0.16, 1.16), (-0.04, 1.08)]
        quill = tube([(-0.34, 0.015, 0.76), (-0.16, 0.015, 1.10), (0.06, 0.015, 1.50), (0.28, 0.015, 1.88)], [0.030, 0.030, 0.022, 0.003], seg=7, sub=3)
        return [(plate(vane), "sign"), (quill, "white")]
    if kind == "Raiju":                                  # lightning bolt
        return [(plate([(0.10, 2.02), (-0.34, 1.36), (-0.05, 1.36), (-0.20, 0.82), (0.34, 1.54), (0.05, 1.54), (0.30, 2.02)]), "sign")]
    if kind == "Komainu":                                # shield with a guardian's eye
        return [(line([(0, 0.84), (-0.30, 1.10), (-0.38, 1.50), (-0.36, 1.86), (0, 1.98), (0.36, 1.86), (0.38, 1.50), (0.30, 1.10), (0, 0.84)], 0.045), "sign"),
                (plate([(0, 1.14), (-0.17, 1.46), (0, 1.76), (0.17, 1.46)]), "sign")]
    if kind == "Heal":                                   # water drop
        pts = [(0, 2.02)] + [(math.cos(a) * 0.31, 1.24 + math.sin(a) * 0.31) for a in [math.radians(150 + k * 24) for k in range(11)]]
        return [(plate(pts), "sign"), (tube([(-0.17, 0.015, 1.22), (-0.12, 0.015, 1.10), (0.0, 0.015, 1.04)], [0.004, 0.034, 0.004], seg=7), "white")]
    if kind == "Coins":                                  # coin with a square hole
        ring_ = [(math.cos(a) * 0.40, 1.42 + math.sin(a) * 0.46) for a in [k * math.pi / 8 for k in range(17)]]
        hole = [(-0.13, 1.28), (0.13, 1.28), (0.13, 1.56), (-0.13, 1.56), (-0.13, 1.28)]
        g = line(ring_, 0.060)
        for a, b in zip(hole, hole[1:]):
            g = g + line([a, b], 0.038)
        return [(g, "sign")]
    g = Geo()                                            # merchant: a camera
    body = [(-0.42, 1.14), (0.42, 1.14), (0.42, 1.66), (0.18, 1.66), (0.12, 1.80), (-0.14, 1.80), (-0.20, 1.66), (-0.42, 1.66), (-0.42, 1.14)]
    for a, b in zip(body, body[1:]):
        g = g + line([a, b], 0.040)
    return [(g, "sign"), (line([(math.cos(a) * 0.17, 1.40 + math.sin(a) * 0.17) for a in [k * math.pi / 6 for k in range(13)]], 0.036), "white")]


REWARDS = {"Karasu": ("#0C3F38", "#3CE0A0"), "Raiju": ("#40340A", "#FFD84A"), "Komainu": ("#46291A", "#FFB07A"),
           "Heal": ("#0E3A20", "#62F06A"), "Coins": ("#45280A", "#FFA62E"), "Merchant": ("#43152A", "#FF7A9C")}


def main():
    m = Model("Prop_Biome1_GatesAndShrine", 1.6)
    m.layout = {"Prop_ForestGate": (-2.1, 0, 0), "Prop_SpiritShrine": (0.35, 0, 0), "Prop_ArenaPillar_A": (2.0, 0, 0), "Prop_ArenaPillar_B": (3.6, 0, 0), "Prop_ForestVeil": (-2.1, 0, 0), **{f"Prop_Veil_{k}": (-2.1 + i * 2.4, 4, 0) for i, k in enumerate(REWARDS)}}
    M = m.material
    M("marble", "Mat_Biome1_AgedMarble", "#A9A896", rough=0.5)
    M("stone", "Mat_Biome1_DarkStone", "#55564F")
    M("bark", "Mat_Biome1_Bark", "#4A3E31")
    M("dark", "Mat_Biome1_DeepBark", "#2D251E")
    M("moss", "Mat_Biome1_Moss", "#4C5B34")
    M("ink", "Mat_Biome1_InkCrack", "#15161B")
    M("rope", "Mat_Biome1_ShimenawaRope", "#B59A62")
    M("paper", "Mat_Biome1_ShidePaper", "#E6E0D0")
    M("wood", "Mat_Biome1_ShrineWood", "#6B2C2C")
    M("roof", "Mat_Biome1_ShrineRoof", "#2B3440")
    M("rune", "Mat_Biome1_CyanRune", "#54E6D4", glow=4)
    M("fung", "Mat_Biome1_SporeAccent", "#9CE03E", glow=2)
    rnd = random.Random(9)

    # ---------------------------------------------------------------- gate
    G = dict(obj="Prop_ForestGate")
    for s in (1, -1):
        m.add(box((s * 1.12, 0, 0.11), (0.70, 0.74, 0.22), bevel=0.035), "stone", **G)
        m.add(box((s * 1.12, 0, 0.29), (0.58, 0.62, 0.15), bevel=0.03), "marble", **G)
        z = 0.365
        for k, h in enumerate((0.44, 0.40, 0.46, 0.38)):
            m.add(box((s * (1.12 + rnd.uniform(-0.012, 0.012)), rnd.uniform(-0.012, 0.012), z + h / 2), (0.44 - 0.012 * k, 0.48 - 0.012 * k, h - 0.012), (0, 0, rnd.uniform(-2.5, 2.5)), 0.024), "marble", **G)
            z += h
        m.add(box((s * 1.10, 0, z + 0.06), (0.60, 0.62, 0.13), bevel=0.03), "marble", **G)
        ztop = z + 0.12
    for i in range(9):                                   # voussoirs
        if i == 4:
            continue
        a = math.radians(-80 + i * 20)
        c = V((math.sin(a) * 1.10, 0, ztop + 0.02 + math.cos(a) * 0.80))
        m.add(box(c, (0.40, 0.46, 0.345), (0, math.degrees(math.atan2(math.sin(a) * 0.80, math.cos(a) * 1.10)), rnd.uniform(-2, 2)), 0.026), "marble", **G)
    key = V((0, -0.02, ztop + 0.86))
    m.add(slab([(-0.15, -0.24), (0.15, -0.24), (0.25, 0.22), (0.0, 0.40), (-0.25, 0.22)], 0.60, center=key, bevel=0.03), "stone", **G)
    ky = key.y - 0.31
    m.add(tube([(0.115 * math.cos(a), ky, key.z + 0.04 + 0.115 * math.sin(a)) for a in [k * math.pi / 6 for k in range(12)]], 0.013, seg=7, sub=2, closed=True), "rune", ao=0, **G)
    m.add(blade([(0, ky, key.z - 0.045), (0, ky - 0.006, key.z + 0.035), (0, ky, key.z + 0.125)], [0.004, 0.042, 0.002], thick=0.018, sub=4), "rune", ao=0, **G)
    for s in (1, -1):
        m.add(slab([(0, 0), (0.17, 0.10), (0.34, 0.44), (0.20, 0.30), (0.02, 0.16)] if s > 0 else [(0, 0), (-0.02, 0.16), (-0.20, 0.30), (-0.34, 0.44), (-0.17, 0.10)], 0.16, center=(s * 0.74, 0, ztop + 0.78), bevel=0.02), "marble", **G)
        for k in range(3):                               # runes down the posts
            m.add(blade([(s * 1.12, -0.250, 0.68 + k * 0.40), (s * 1.12 + 0.03, -0.258, 0.75 + k * 0.40), (s * 1.12, -0.250, 0.84 + k * 0.40)], [0.003, 0.024, 0.002], thick=0.02, sub=3), "rune", ao=0, **G)
    # Withered roots climb both posts and cross the arch.
    for s, ph, top_ in ((1, 0.2, 1.0), (-1, 2.2, 0.72), (1, 3.4, 0.62), (-1, 5.0, 1.0)):
        pts = [(s * 1.12 + math.sin(ph) * 0.62, -math.cos(ph) * 0.60, 0.03)]
        for k in range(8):
            a = ph + k * 0.72
            pts.append((s * 1.12 + math.sin(a) * 0.315, -math.cos(a) * 0.335, 0.22 + k * 0.27 * top_))
        if top_ == 1.0:
            for a in (62, 36, 10):
                q = math.radians(a)
                pts.append((s * math.sin(q) * 1.10, -0.27 if s > 0 else 0.27, ztop + 0.22 + math.cos(q) * 0.80))
        n = len(pts)
        m.add(tube(pts, [0.085 * (1 - 0.82 * i / (n - 1)) for i in range(n)], seg=9, sub=5), "bark" if s > 0 else "dark", **G)
    for i in range(9):                                   # hanging strands
        x = -0.72 + i * 0.18
        z0 = ztop + 0.02 + math.sqrt(max(0, 1 - (x / 1.1) ** 2)) * 0.80 - 0.16
        l = 0.22 + 0.30 * abs(math.sin(i * 2.3))
        m.add(tube([(x, -0.10, z0), (x + 0.02, -0.13, z0 - l * 0.5), (x - 0.01, -0.12, z0 - l)], [0.015, 0.012, 0.002], seg=6, sub=3), "dark" if i % 2 else "moss", **G)
    for x, y, z, r in ((1.12, 0, ztop + 0.02, 0.27), (-1.06, 0.05, ztop + 0.02, 0.24), (0.52, 0, ztop + 0.93, 0.20), (-1.32, -0.20, 0.22, 0.17), (1.36, -0.16, 0.22, 0.19)):
        m.add(ball((x, y, z), (r * 1.2, r * 1.15, r * 0.34), (0, x * 12, 0), 12, 6), "moss", flat=True, **G)
    # Two short approach steps between the posts.
    m.add(box((0, -0.10, 0.035), (1.56, 0.86, 0.07), bevel=0.02), "stone", **G)
    m.add(box((0, 0.02, 0.095), (1.46, 0.56, 0.06), bevel=0.018), "marble", **G)

    # -------------------------------------------------------------- shrine
    S = dict(obj="Prop_SpiritShrine")
    m.add(box((0, 0, 0.08), (1.10, 0.96, 0.16), bevel=0.03), "stone", **S)
    m.add(box((0, 0, 0.235), (0.86, 0.74, 0.16), (0, 0, 1.5), 0.028), "stone", **S)
    m.add(lathe([(0.27, 0.31), (0.235, 0.36), (0.215, 0.56), (0.26, 0.68), (0.36, 0.72), (0.36, 0.78), (0.33, 0.80)], (0, 0, 0), 8), "marble", flat=True, **S)
    for s in (1, -1):
        for y in (-0.17, 0.17):
            m.add(box((s * 0.205, y, 0.975), (0.055, 0.055, 0.36), bevel=0.008), "wood", **S)
    m.add(box((0, 0.17, 0.965), (0.40, 0.030, 0.32), bevel=0.006), "wood", tint=lambda c, n: (0.7, 0.7, 0.7), **S)
    m.add(box((0, 0, 0.815), (0.52, 0.46, 0.040), bevel=0.008), "wood", **S)
    m.add(box((0, 0, 1.165), (0.52, 0.44, 0.045), bevel=0.008), "wood", **S)
    for s in (1, -1):                                    # upswept gable roof
        m.add(blade([(0, 0, 1.415), (s * 0.20, 0, 1.290), (s * 0.40, 0, 1.225), (s * 0.55, 0, 1.262)], [0.36, 0.37, 0.39, 0.41], normal=(s * 0.4, 0, 1), thick=0.075, cup=0.05, sub=4), "roof", **S)
        m.add(tube([(0, s * 0.33, 1.42), (s * 0.02, s * 0.36, 1.52), (0, s * 0.42, 1.60)], [0.024, 0.018, 0.004], seg=7), "roof", **S)
    m.add(tube([(0, -0.40, 1.430), (0, 0, 1.418), (0, 0.40, 1.430)], 0.034, seg=9), "roof", **S)
    m.add(ball((0, 0.0, 0.955), (0.090, 0.090, 0.100), seg=14, rings=9), "rune", ao=0, **S)
    for a in range(3):                                   # three magatama-like flames
        q = math.radians(a * 120)
        o = V((math.sin(q) * 0.115, -math.cos(q) * 0.115, 0.90))
        m.add(tube([tuple(o), tuple(o + V((math.cos(q) * 0.03, math.sin(q) * 0.03, 0.07))), tuple(o + V((0, 0, 0.15)))], [0.018, 0.013, 0.001], seg=7), "rune", ao=0, **S)
    m.add(rope([(-0.33, -0.245, 1.135), (-0.17, -0.285, 1.065), (0, -0.295, 1.045), (0.17, -0.285, 1.065), (0.33, -0.245, 1.135)], 0.040, 6), "rope", ao=0.6, **S)
    for x, z in ((-0.19, 1.045), (0.0, 1.015), (0.19, 1.045)):
        m.add(shide((x, -0.318, z), 0.92), "paper", ao=0.2, **S)
    m.add(rope([(0.262 * math.sin(a), -0.262 * math.cos(a), 0.50) for a in [k * math.pi / 4 for k in range(8)]], 0.036, 10, closed=True), "rope", ao=0.6, **S)
    for a in (-42, 0, 42, 180):
        q = math.radians(a)
        d = V((math.sin(q), -math.cos(q), 0))
        m.add(shide(d * 0.302 + V((0, 0, 0.485)), 0.72, d), "paper", ao=0.2, **S)
    for s in (1, -1):                                    # stone lanterns
        m.add(lathe([(0.075, 0.16), (0.045, 0.20), (0.040, 0.42), (0.080, 0.46), (0.080, 0.49)], (s * 0.45, -0.36, 0), 8), "stone", flat=True, **S)
        m.add(box((s * 0.45, -0.36, 0.555), (0.080, 0.080, 0.12)), "rune", ao=0, **S)
        for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            m.add(box((s * 0.45 + x * 0.045, -0.36 + y * 0.045, 0.555), (0.020, 0.020, 0.13)), "stone", **S)
        m.add(lathe([(0.115, 0.615), (0.120, 0.635), (0.055, 0.690), (0.022, 0.715), (0.006, 0.755)], (s * 0.45, -0.36, 0), 8), "stone", flat=True, **S)
    for i in range(5):
        a = 0.5 + i * 1.3
        x, y = math.sin(a), -math.cos(a) + 0.15
        m.add(tube([(x * 0.72, y * 0.62, 0.02), (x * 0.56, y * 0.50, 0.14), (x * 0.45, y * 0.41, 0.30), (x * 0.30, y * 0.30, 0.44)], [0.050, 0.042, 0.030, 0.004], seg=7), "bark", **S)
    for x, y, z, r in ((0.32, 0.26, 0.32, 0.13), (-0.42, 0.30, 0.165, 0.14), (-0.30, 0.10, 1.31, 0.12)):
        m.add(ball((x, y, z), (r * 1.3, r * 1.2, r * 0.36), (0, -28 if z > 1 else 0, 0), 11, 6), "moss", flat=True, **S)

    # ------------------------------------------------------------ pillar A
    A = dict(obj="Prop_ArenaPillar_A")
    m.add(box((0, 0, 0.10), (1.18, 1.18, 0.20), bevel=0.035), "stone", **A)
    m.add(lathe([(0.54, 0.20), (0.57, 0.25), (0.54, 0.31), (0.47, 0.34), (0.46, 0.38)], seg=28), "marble", **A)
    def drum(z0, z1, r, carve=None, tris=2600):
        g = tube([(0, 0, z0), (0, 0, z1)], r * 0.90, seg=24, sub=1, round_caps=False)
        for k in range(16):
            a = k * math.pi / 8
            g = g + tube([(math.cos(a) * r * 0.90, math.sin(a) * r * 0.90, z0), (math.cos(a) * r * 0.885, math.sin(a) * r * 0.885, z1)], r * 0.155, seg=8, sub=1, round_caps=False)
        return fuse(g, 0.022, 1, tris, carve=carve)
    d1 = drum(0.37, 1.13, 0.45, box((0.42, -0.30, 1.10), (0.34, 0.34, 0.26), (25, 30, 10)))
    d2 = drum(1.15, 2.16, 0.435, box((0.25, 0.10, 2.22), (1.3, 1.5, 0.52), (6, 27, 0)) + box((-0.40, -0.34, 1.60), (0.24, 0.26, 0.30), (10, 20, 40))).moved((0.018, 0.012, 0), (0, 0, 7))
    for d in (d1, d2):
        m.add(d, "marble", **A)
        s = Surface(d)
        zz = 0.95 if d is d1 else 1.80
        for i, (x, dr) in enumerate(((-0.15, (0, 1, 0)), (0.12, (0, -1, 0)))):
            m.add(crack_web(s, (x, -3 * dr[1], zz), 178, 0.46, seed=80 + i + int(zz * 10), direction=dr, width=0.013), "ink", ao=0, **A)
    for ph, h, r in ((0.4, 1.95, 0.075), (2.6, 1.35, 0.062), (4.4, 1.62, 0.066)):
        pts = [(math.sin(ph - 0.5) * 0.60, -math.cos(ph - 0.5) * 0.58, 0.03)] + [(math.sin(ph + k * 0.50) * 0.475, -math.cos(ph + k * 0.50) * 0.475, 0.22 + (h - 0.22) * k / 7) for k in range(8)]
        m.add(tube(pts, [r * (1 - 0.86 * i / 8) for i in range(9)], seg=8, sub=5), "bark" if ph != 2.6 else "dark", **A)
        for k in (3, 5):
            p = V(pts[k + 1])
            d = V((p.x, p.y, 0)).normalized()
            m.add(blade([tuple(p), tuple(p + d * 0.08 + V((0, 0, 0.05))), tuple(p + d * 0.15 + V((0, 0, -0.02)))], [0.012, 0.050, 0.002], normal=(0, 0, 1), thick=0.012, cup=-0.3, sub=3), "moss", **A)
    for x, y, z, r in ((-0.20, 0.05, 2.06, 0.17), (0.42, 0.36, 0.21, 0.19), (-0.44, -0.40, 0.21, 0.16)):
        m.add(ball((x, y, z), (r * 1.25, r * 1.15, r * 0.36), (0, 14 if z > 1 else 0, 0), 11, 6), "moss", flat=True, **A)
    for x, y, r in ((0.50, -0.46, 0.085), (0.38, -0.54, 0.055)):
        m.add(box((x, y, 0.20 + r * 0.6), (r * 1.7, r * 1.4, r * 1.3), (20, 34, 50 * r * 10), 0.012), "marble", **A)

    # ------------------------------------------------------------ pillar B
    B = dict(obj="Prop_ArenaPillar_B")
    core_ = tube([(0, 0, 0.02), (0.03, 0, 0.50), (-0.02, 0.02, 1.10), (0.02, 0, 1.62)], [(0.50, 0.50), (0.41, 0.40), (0.37, 0.38), (0.36, 0.35)], seg=20, round_caps=False)
    for i in range(10):
        a = i * math.pi / 5
        core_ = core_ + tube([(math.sin(a + k * 0.24) * (0.56, 0.43, 0.38, 0.35, 0.34)[k], -math.cos(a + k * 0.24) * (0.56, 0.43, 0.38, 0.35, 0.34)[k], (0.02, 0.32, 0.80, 1.28, 1.66 + 0.10 * (i % 3))[k]) for k in range(5)], [0.115, 0.095, 0.085, 0.080, 0.050], seg=9, sub=4)
    hole = ball((0.04, -0.42, 0.98), (0.135, 0.26, 0.20)) + tube([(0, 0, 1.36), (0, 0, 2.0)], [0.19, 0.25], seg=14, sub=1)
    st = fuse(core_, 0.021, 2, 5200, carve=hole)
    m.add(st, lambda c, n: "dark" if (c - V((0.04, -0.36, 0.98))).length < 0.24 and c.y > -0.40 and n.y > -0.3 or (c.z > 1.38 and c.xy.length < 0.27 and n.xy.dot(c.xy) <= 0) else "bark", **B)
    for i in range(9):
        a = i * 2 * math.pi / 9
        h = 0.20 + 0.32 * abs(math.sin(i * 1.9))
        x, y = math.sin(a), -math.cos(a)
        m.add(tube([(x * 0.31, y * 0.31, 1.52), (x * 0.335, y * 0.335, 1.70 + h * 0.3), (x * 0.36, y * 0.36, 1.70 + h)], [(0.090, 0.042), (0.062, 0.030), (0.003, 0.003)], seg=7, up=(x, y, 0)), "bark", **B)
    for i in range(7):
        a = i * 2 * math.pi / 7 + 0.3
        x, y = math.sin(a), -math.cos(a)
        m.add(tube([(x * 0.38, y * 0.38, 0.34), (x * 0.52, y * 0.52, 0.13), (x * 0.60 - y * 0.10, y * 0.60 + x * 0.10, 0.045), (x * 0.62 - y * 0.24, y * 0.62 + x * 0.24, 0.012)], [0.085, 0.078, 0.046, 0.006], seg=8), "bark", **B)
    m.add(ball((0.04, -0.30, 0.95), (0.075, 0.060, 0.105), seg=12, rings=8), "fung", ao=0, **B)
    s = Surface(st)
    for a, z, r in ((-60, 0.70, 0.12), (-48, 0.88, 0.09), (65, 1.18, 0.13), (52, 1.36, 0.09), (150, 0.95, 0.13), (200, 1.25, 0.11)):
        q = math.radians(a)
        p, n = s.nearest((math.sin(q) * 0.5, -math.cos(q) * 0.5, z))
        m.add(lathe([(r * 0.35, -0.020), (r, -0.008), (r * 1.02, 0.008), (r * 0.70, 0.040), (r * 0.2, 0.054)], tuple(p + n * r * 0.30), 12), "moss" if r > 0.1 else "fung", ao=0.4, **B)
    # -------------------------------------------------------------- veil
    M("veil", "Mat_Biome1_VeilGlow", "#0E4A3C")
    M("swirl", "Mat_Biome1_SwirlGlow", "#4CF0B0", glow=4)
    E = dict(obj="Prop_ForestVeil")
    arch = [(-0.92, 0.12), (0.92, 0.12), (0.92, ztop)] + [(math.cos(a) * 0.92, ztop + math.sin(a) * 0.70) for a in [k * math.pi / 10 for k in range(1, 10)]] + [(-0.92, ztop)]
    m.add(slab(arch, 0.03, center=(0, 0.10, 0)), "veil", ao=0, flat=True, **E)
    for arm in range(3):
        pts = []
        for k in range(13):
            a = arm * 2 * math.pi / 3 - k * 0.42
            r = 0.08 + k * 0.060
            pts.append((math.cos(a) * r, 0.065, 1.42 + math.sin(a) * r * 1.35))
        m.add(tube(pts, [0.012 + 0.028 * math.sin(math.pi * i / 12) for i in range(13)], seg=6, sub=3), "swirl", ao=0, **E)
    M("white", "Mat_Biome1_SignWhiteGlow", "#FFF2DC", glow=4)
    for kind, (dim, bright) in REWARDS.items():
        M("dim" + kind, f"Mat_Reward_{kind}VeilGlow", dim)
        M("sign" + kind, f"Mat_Reward_{kind}SignGlow", bright, glow=4)
        O = dict(obj=f"Prop_Veil_{kind}")
        m.add(slab(arch, 0.03, center=(0, 0.10, 0)), "dim" + kind, ao=0, flat=True, **O)
        for g, mat in emblem(kind):
            m.add(g, "sign" + kind if mat == "sign" else mat, ao=0, flat=True, **O)
    m.build()

    names = [o.name for o in m.objects]
    m.finish(stage=5.0, zoom=1.05, wide=True, extra=[(n, [n]) for n in names])


main()
