"""
Boss_Titania, the withered Arch-Dryad (Biome 1, room 10).

enemies/design.md: 1.8 to 2.5 times the hero's height, two phases. Here about 3.3 m with the crown.
Regal and tragic: wilted petal gown, tattered moth wings, antler crown, thorn scythe. The blossom
heart on her chest is the light that announces every attack (bone "Core").
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from miscast_model_kit import *  # noqa: E402,F403


def wing_outline(points, tatter, seed):
    """Smooth closed outline with ragged notches along the trailing edge."""
    rnd = random.Random(seed)
    pts = spline([(*p, 0) for p in points], 6)
    out = []
    for i, p in enumerate(pts):
        u = i / len(pts)
        k = 1.0
        if tatter[0] < u < tatter[1] and i % 3 == 1:
            k = rnd.uniform(0.74, 0.92)
        out.append((points[0][0] + (p[0] - points[0][0]) * k, points[0][1] + (p[1] - points[0][1]) * k))
    return out[1:-1]


def main():
    m = Model("Boss_Titania", 1.7)
    M = m.material
    M("skin", "Mat_Titania_AshBark", "#8F8B78")
    M("bark", "Mat_Titania_DarkBark", "#33291F")
    M("petal", "Mat_Titania_WiltedMaroon", "#6E2A33")
    M("sage", "Mat_Titania_WitheredSage", "#5B6240")
    M("pale", "Mat_Titania_FadedPetal", "#A5927A")
    M("mask", "Mat_Titania_Porcelain", "#DDD5C4", rough=0.35)
    M("hair", "Mat_Titania_WillowHair", "#3F4A36")
    M("wing", "Mat_Titania_MothWing", "#7C6248")
    M("wingd", "Mat_Titania_MothWingDark", "#2A2023")
    M("gold", "Mat_Titania_PaleGold", "#B08A3E", metallic=0.5, rough=0.4)
    M("ink", "Mat_Titania_InkLine", "#14151A")
    M("glow", "Mat_Titania_BlightHeart", "#7CF2A6", glow=5)

    b = {
        "Root": ((0, 0, 0), (0, 0, 0.4), None),
        "Hips": ((0, 0.02, 1.48), (0, 0.01, 1.78), "Root"),
        "Chest": ((0, 0.01, 1.78), (0, 0.0, 2.26), "Hips"),
        "Core": ((0, -0.17, 2.08), (0, -0.32, 2.08), "Chest"),
        "Neck": ((0, 0.0, 2.26), (0, -0.02, 2.44), "Chest"),
        "Head": ((0, -0.02, 2.44), (0, -0.02, 2.86), "Neck"),
        "SkirtF": ((0, -0.18, 1.40), (0, -0.52, 0.30), "Hips"),
        "SkirtB": ((0, 0.20, 1.40), (0, 0.66, 0.30), "Hips"),
    }
    for t, s in (("L", 1), ("R", -1)):
        b[f"UpperArm.{t}"] = ((s * 0.255, 0.0, 2.24), (s * 0.50, 0.03, 1.94), "Chest")
        b[f"LowerArm.{t}"] = ((s * 0.50, 0.03, 1.94), (s * 0.66, -0.16, 1.66), f"UpperArm.{t}")
        b[f"Hand.{t}"] = ((s * 0.66, -0.16, 1.66), (s * 0.70, -0.23, 1.50), f"LowerArm.{t}")
        b[f"WingUp.{t}"] = ((s * 0.09, 0.14, 2.18), (s * 0.80, 0.36, 2.70), "Chest")
        b[f"WingLow.{t}"] = ((s * 0.08, 0.14, 2.02), (s * 0.62, 0.34, 1.55), "Chest")
        b[f"Skirt.{t}"] = ((s * 0.20, 0.02, 1.40), (s * 0.62, 0.06, 0.30), "Hips")
    b["Scythe"] = ((-0.70, -0.24, 1.56), (-0.70, -0.90, 1.56), "Hand.R")
    m.rig(b)
    SK = ["Hips", "SkirtF", "SkirtB", "Skirt.L", "Skirt.R"]

    # Torso, arms and neck: one smooth ashen body.
    body = tube([(0, 0.02, 1.42), (0, 0.015, 1.60), (0, 0.005, 1.78), (0, -0.01, 1.98), (0, -0.015, 2.12), (0, 0.005, 2.25), (0, 0.0, 2.36), (0, -0.015, 2.50)],
                [(0.200, 0.160), (0.165, 0.128), (0.118, 0.098), (0.165, 0.125), (0.190, 0.132), (0.150, 0.088), (0.064, 0.062), (0.056, 0.058)], seg=18)
    arm = tube([(0.12, 0.0, 2.235), (0.245, 0.0, 2.235), (0.375, 0.015, 2.09), (0.50, 0.03, 1.94), (0.585, -0.07, 1.80), (0.66, -0.16, 1.66)], [0.062, 0.076, 0.056, 0.046, 0.044, 0.030])
    collar = tube([(0.03, -0.085, 2.285), (0.13, -0.075, 2.300), (0.24, -0.005, 2.285)], [0.012, 0.016, 0.010], seg=7)
    bust = ball((0.078, -0.080, 2.085), (0.086, 0.076, 0.078))
    sk = fuse(body + (arm + collar + bust).both(), 0.0125, 3, 4200)
    m.add(sk, "skin", ["Hips", "Chest", "Neck", "Head", "UpperArm.L", "LowerArm.L", "UpperArm.R", "LowerArm.R"])
    sf = Surface(sk)

    # Hands: long twig fingers; the right one closes on the scythe.
    for s, grip in ((1, False), (-1, True)):
        w = V((s * 0.66, -0.16, 1.66))
        hd = V((s * 0.18, -0.32, -0.93)).normalized()
        g = tube([tuple(w - hd * 0.03), tuple(w + hd * 0.05), tuple(w + hd * 0.11)], [(0.028, 0.026), (0.022, 0.038), (0.018, 0.040)], up=(1, 0, 0), seg=10)
        for i in range(4):
            y = -0.045 + i * 0.030
            if grip:
                c = V((-0.70, -0.24, 1.56))
                p = [tuple(c + V((-0.034, y, 0.020))), tuple(c + V((-0.034, y, -0.026))), tuple(c + V((0.012, y, -0.040))), tuple(c + V((0.036, y, -0.004)))]
                g = g + tube(p, [0.015, 0.014, 0.012, 0.006], seg=7, sub=3)
            else:
                a = w + hd * 0.10 + V((0.008, y, 0))
                p = [tuple(a), tuple(a + V((0.045, y * 0.9 - 0.02, -0.085))), tuple(a + V((0.020, y * 1.8 - 0.05, -0.20)))]
                g = g + tube(p, [0.014, 0.012, 0.0015], seg=7, sub=3)
        t = w + hd * 0.04
        g = g + tube([tuple(t), tuple(t + V((-s * 0.045, -0.05, -0.04))), tuple(t + V((-s * 0.050, -0.075, -0.11)))], [0.016, 0.013, 0.002], seg=7)
        m.add(g, "skin", f"Hand.{'L' if s > 0 else 'R'}")
        # Bark gauntlets climbing the forearm.
        for k in range(5):
            u = 0.10 + k * 0.17
            q = V((s * 0.50, 0.03, 1.94)).lerp(V((s * 0.66, -0.16, 1.66)), u)
            d = rot_deg(0, 0, k * 75) @ V((1, 0, 0))
            m.add(blade([tuple(q + d * 0.044), tuple(q + d * 0.066 + V((0, 0.012, 0.055))), tuple(q + d * 0.092 + V((0, 0.03, 0.140)))], [0.034, 0.030, 0.002], normal=tuple(d), thick=0.012, cup=-0.5, sub=3), "bark", f"LowerArm.{'L' if s > 0 else 'R'}")

    # Corset: overlapping bark leaves and gold filigree.
    for row, (z, rx, ry, n, l) in enumerate(((2.175, 0.206, 0.182, 12, 0.27), (1.965, 0.176, 0.150, 11, 0.21), (1.83, 0.136, 0.116, 10, 0.20), (1.68, 0.150, 0.122, 11, 0.22))):
        for i in range(n):
            a = (i + 0.5 * (row % 2)) * 2 * math.pi / n
            x, y = math.sin(a), -math.cos(a)
            flare = 1.28 if row == 3 else 1.0
            m.add(blade([(x * rx * 0.96, y * ry * 0.96, z), (x * rx * 0.99, y * ry * 0.99, z - l * 0.55), (x * rx * flare * 0.93, y * ry * flare * 0.93, z - l)], [0.046, 0.054, 0.003], normal=(x, y, 0), thick=0.014, cup=-0.35, sub=3), "bark" if (i + row) % 3 else "petal", ["Hips", "Chest"])
    m.add(tube([(0.150 * math.sin(a), 0.012 - 0.128 * math.cos(a), 1.545 - 0.05 * math.cos(a)) for a in [k * math.pi / 7 for k in range(14)]], (0.020, 0.012), seg=7, sub=2, closed=True, up=(0, 0, 1)), "gold", "Hips")
    m.add(tube([(0.103 * math.sin(a), -0.004 - 0.099 * math.cos(a), 2.325 - 0.022 * math.cos(a)) for a in [k * math.pi / 6 for k in range(12)]], (0.011, 0.018), seg=7, sub=2, closed=True), "gold", "Chest")

    # Blossom heart.
    hc = V((0, -0.165, 2.085))
    m.add(ball(hc + V((0, -0.012, 0)), (0.050, 0.044, 0.056), seg=14, rings=9), "glow", "Core", ao=0)
    for ring, (n, l, lift, mat) in enumerate(((7, 0.150, 0.02, "petal"), (6, 0.105, 0.06, "pale"))):
        for i in range(n):
            a = i * 2 * math.pi / n + ring * 0.4
            d = V((math.sin(a), 0, math.cos(a)))
            m.add(blade([tuple(hc + d * 0.030), tuple(hc + d * l * 0.62 + V((0, -lift, 0))), tuple(hc + d * l + V((0, -lift * 0.7 + 0.035, 0)))], [0.018, 0.036, 0.003], normal=tuple(V((0, -1, 0)) + d * 0.3), thick=0.009, cup=0.35, sub=3), mat, "Chest", ao=0.6)

    # Gown: dark bell under three tiers of wilted, curling petals.
    bell = lathe([(0.17, 1.50), (0.24, 1.36), (0.33, 1.05), (0.44, 0.66), (0.56, 0.28), (0.62, 0.05), (0.52, 0.02)], (0, 0.03, 0), 28, (1.0, 0.92))
    m.add(fuse(bell, 0.03, 1, 1500), "bark", SK)
    rnd = random.Random(12)
    for tier, (z0, r0, l, spread, n, w, mats) in enumerate((
        (0.80, 0.42, 0.90, 0.46, 15, 0.145, ("bark", "petal", "bark")),
        (1.17, 0.31, 0.88, 0.40, 13, 0.140, ("petal", "petal", "sage")),
        (1.52, 0.185, 0.80, 0.36, 11, 0.118, ("sage", "petal", "pale")),
    )):
        for i in range(n):
            a = (i + 0.5 * tier) * 2 * math.pi / n + rnd.uniform(-0.05, 0.05)
            x, y = math.sin(a), -math.cos(a) * 0.93
            ll = l * rnd.uniform(0.80, 1.02)
            back = 1 + 0.20 * max(0, y)
            r1, r2 = r0 + spread * 0.42 * back, r0 + spread * 0.80 * back
            zt = max(0.035, z0 - ll)
            pts = [(x * r0, 0.03 + y * r0, z0), (x * r1, 0.03 + y * r1, z0 - ll * 0.42), (x * r2, 0.03 + y * r2, z0 - (z0 - zt) * 0.84), (x * (r2 + 0.10), 0.03 + y * (r2 + 0.10), zt + 0.02 + 0.06 * rnd.random())]
            m.add(blade(pts, [w * 0.55, w, w * 0.78, 0.004], normal=(x, y, 0.35), thick=0.014, cup=-0.28, wave=0.9, sub=4), mats[i % 3], SK,
                  tint=lambda c, nn, zz=z0: ((0.62 + 0.38 * min(1, max(0, (c.z - zz + 0.75) / 0.5))),) * 3)
    for i in range(10):                                  # roots dragging under the hem
        a = i * math.pi / 5 + 0.2
        x, y = math.sin(a), -math.cos(a)
        r = 0.86 + 0.12 * (i % 3) + (0.16 if y > 0.3 else 0)
        m.add(tube([(x * 0.50, y * 0.46, 0.17), (x * 0.68, y * 0.64, 0.045), (x * r - y * 0.10, y * r + x * 0.10, 0.030), (x * (r + 0.12) - y * 0.24, y * (r + 0.12) + x * 0.24, 0.010)], [0.040, 0.034, 0.020, 0.003], seg=7), "bark", SK)

    # Head reuses the shared face sculpt, enlarged and worn as porcelain.
    col = Collector()
    add_face(col, "mask", "ink", "ink", 0.86)
    k, piv, to = 1.42, V((0, 0.0, 1.50)), V((0, -0.022, 2.455))
    items = []
    for i, it in enumerate(col.items):
        if it[1] == "mask" or i >= len(col.items) - 1:
            items.append(it)
    head0 = col.items[0][0]
    s0 = Surface(head0)
    for sx in (1, -1):                                   # lowered lids, light leaking like tears
        eye = [(sx * 0.018, -1, 1.601), (sx * 0.040, -1, 1.594), (sx * 0.068, -1, 1.608)]
        items.append((s0.line(eye, [0.003, 0.0085, 0.0025], lift=0.0015, seg=7, flat=0.5), "ink", None, dict(ao=0)))
        items.append((s0.line(eye, [0.001, 0.0042, 0.001], lift=0.0045, seg=6, flat=0.6), "glow", None, dict(ao=0)))
        items.append((s0.line([(sx * 0.044, -1, 1.590), (sx * 0.047, -1, 1.565), (sx * 0.043, -1, 1.535)], [0.0032, 0.0022, 0.0004], lift=0.001), "glow", None, dict(ao=0)))
        items.append((s0.line([(sx * 0.014, -1, 1.634), (sx * 0.040, -1, 1.648), (sx * 0.078, -1, 1.634)], [0.002, 0.0042, 0.001], lift=0.001), "ink", None, dict(ao=0)))
    items.append((crack_web(s0, (-0.035, -1, 1.70), 175, 0.13, seed=71, width=0.0035), "ink", None, dict(ao=0)))
    col.items = items
    col.emit(m, "Head", k, piv, to)
    hc2 = to + (V((0, 0.014, 1.652)) - piv) * k          # skull centre

    # Willow hair, parted at the brow and falling past the waist.
    for i in range(30):
        u = i / 29
        a = math.radians(58 + u * 244)
        x, y = math.sin(a), -math.cos(a)
        ln = 0.95 + 0.45 * math.sin(math.pi * u) + rnd.uniform(-0.12, 0.12)
        side = 1.25 if y < 0.2 else 1.0
        pts = [tuple(hc2 + V((x * 0.03, -0.04 + y * 0.03, 0.188))), tuple(hc2 + V((x * 0.150, y * 0.170, 0.085))), tuple(hc2 + V((x * 0.185, y * 0.205 + 0.01, -0.13))),
               tuple(hc2 + V((x * 0.20 * side, 0.05 + y * 0.23, -0.13 - ln * 0.45))), tuple(hc2 + V((x * 0.25 * side, 0.09 + y * 0.27, -0.13 - ln)))]
        m.add(tube(pts, [(0.030, 0.014), (0.036, 0.018), (0.034, 0.017), (0.024, 0.012), (0.002, 0.002)], seg=6, sub=4, up=(x, y, 0)), "hair", ["Head", "Neck", "Chest"], tint=lambda c, nn, v=rnd.uniform(0.65, 1): (v, v, v))

    # Antler crown with a gold circlet, dead leaves and three lit buds.
    m.add(tube([tuple(hc2 + V((0.158 * math.sin(a), -0.178 * math.cos(a), 0.088 - 0.012 * math.cos(a)))) for a in [k_ * math.pi / 8 for k_ in range(16)]], (0.012, 0.022), seg=7, sub=2, closed=True), "gold", "Head")
    m.add(ball(hc2 + V((0, -0.188, 0.082)), (0.017, 0.013, 0.026), seg=10, rings=7), "glow", "Head", ao=0)
    for sx in (1, -1):
        def P(x, y, z):
            return tuple(hc2 + V((sx * x, y, z)))
        ant = tube([P(0.085, -0.09, 0.115), P(0.150, -0.06, 0.255), P(0.285, -0.02, 0.365), P(0.330, -0.04, 0.520), P(0.265, -0.09, 0.690)], [0.030, 0.026, 0.021, 0.015, 0.002], seg=8)
        for q in ((P(0.135, -0.065, 0.235), P(0.090, -0.12, 0.370), P(0.105, -0.17, 0.480)), (P(0.250, -0.025, 0.345), P(0.385, 0.02, 0.400), P(0.480, 0.0, 0.500)), (P(0.325, -0.035, 0.490), P(0.420, -0.03, 0.600), P(0.430, -0.07, 0.700)), (P(0.200, -0.035, 0.305), P(0.215, 0.06, 0.420), P(0.180, 0.11, 0.530))):
            ant = ant + tube(q, [0.019, 0.013, 0.002], seg=7)
        m.add(fuse(ant, 0.0085, 1, 1300), "bark", "Head")
        for q, l in ((P(0.300, -0.03, 0.40), 0.15), (P(0.385, 0.02, 0.40), 0.17), (P(0.160, -0.06, 0.27), 0.12), (P(0.415, -0.03, 0.59), 0.14)):
            q = V(q)
            m.add(blade([tuple(q), tuple(q + V((sx * 0.022, -0.02, -l * 0.5))), tuple(q + V((sx * 0.006, 0.0, -l)))], [0.008, 0.028, 0.002], thick=0.007, cup=0.4, sub=3), "petal", "Head")
        for q in (P(0.268, -0.09, 0.685), P(0.480, 0.0, 0.500)):
            m.add(ball(q, 0.018, seg=8, rings=6), "glow", "Head", ao=0)

    # Shoulder mantle of dead petals.
    for sx in (1, -1):
        for i in range(6):
            a = math.radians(-60 + i * 48)
            c = V((sx * 0.215, 0.0, 2.300))
            d = V((sx * (0.55 + 0.45 * math.cos(a)), math.sin(a), 0)).normalized()
            m.add(blade([tuple(c + d * 0.01), tuple(c + d * 0.12 + V((0, 0, -0.015))), tuple(c + d * 0.24 + V((0, 0, -0.13 - 0.03 * (i % 2))))], [0.030, 0.062, 0.003], normal=tuple(V((0, 0, 1)) + d * 0.5), thick=0.012, cup=-0.35), "petal" if i % 2 else "bark", ["Chest", f"UpperArm.{'L' if sx > 0 else 'R'}"])

    # Moth wings: tattered sails with dark borders, eye spots and ink veins.
    up_pts = [(0.03, 0.00), (0.16, 0.24), (0.52, 0.62), (0.98, 0.80), (1.22, 0.70), (1.16, 0.42), (0.98, 0.16), (0.70, -0.06), (0.34, -0.14), (0.03, 0.00)]
    lo_pts = [(0.03, 0.00), (0.30, 0.05), (0.62, -0.06), (0.80, -0.34), (0.74, -0.66), (0.60, -0.98), (0.48, -0.70), (0.30, -0.52), (0.12, -0.26), (0.03, 0.00)]
    for nm, pts, tat, root, tilt, spot, veins, seed in (
        ("WingUp.L", up_pts, (0.45, 0.93), V((0.07, 0.15, 2.17)), (-8, 0, 20), (0.80, 0.42, 0.125), ((1.13, 0.68), (1.06, 0.38), (0.86, 0.10), (0.55, -0.06), (0.60, 0.60)), 3),
        ("WingLow.L", lo_pts, (0.30, 0.92), V((0.06, 0.16, 2.02)), (6, 0, 26), (0.56, -0.36, 0.095), ((0.72, -0.30), (0.66, -0.62), (0.57, -0.88), (0.30, -0.46)), 5),
    ):
        ol = wing_outline(pts, tat, seed)
        put = (lambda g: g.moved(root, tilt))
        base = fan(ol, (0.03, 0.0), 6, 0.022, 0.07)
        edge_r = [math.hypot(x, z) for x, z in ol]
        def mat(c, n, root=root, tilt=tilt, ol=ol, er=edge_r):
            q = rot_deg(*tilt).inverted() @ (V((abs(c.x), c.y, c.z)) - root)
            a = math.atan2(q.z, q.x)
            j = min(range(len(ol)), key=lambda i: abs(math.atan2(ol[i][1], ol[i][0]) - a))
            return "wingd" if math.hypot(q.x, q.z) > er[j] * 0.80 else "wing"
        m.mirror_add(put(base), mat, nm, ao=0.35)
        wsf = Surface(base)
        for d_ in ((0, 1, 0), (0, -1, 0)):
            y0 = -3 if d_[1] > 0 else 3
            for vx, vz in veins:
                m.mirror_add(put(wsf.line([(0.05, y0, 0.0), (vx * 0.5, y0, vz * 0.5 + 0.03), (vx * 0.93, y0, vz * 0.93)], [0.013, 0.008, 0.002], d_, lift=0.001, sub=6)), "wingd", nm, ao=0)
            for r_, mt, ry in ((1.0, "wingd", 0.030), (0.72, "pale", 0.037), (0.42, "ink", 0.043), (0.20, "glow", 0.049)):
                h = wsf.hit((spot[0], y0, spot[1]), d_)
                if h:
                    m.mirror_add(put(ball(h[0], (spot[2] * r_, ry, spot[2] * r_ * 0.86), seg=16, rings=6)), mt, nm, ao=0)

    # Thorn scythe.
    shaft = [(-0.70, 0.95, 1.50), (-0.72, 0.45, 1.58), (-0.70, -0.24, 1.56), (-0.67, -0.80, 1.60), (-0.70, -1.32, 1.55)]
    m.add(tube(shaft, [0.014, 0.024, 0.023, 0.026, 0.034], seg=8, sub=6), "bark", "Scythe")
    path = [(-0.70, -1.30, 1.585), (-0.70, -1.34, 1.36), (-0.70, -1.20, 1.10), (-0.70, -0.92, 0.88), (-0.70, -0.56, 0.78)]
    m.add(blade(path, [0.060, 0.098, 0.092, 0.062, 0.002], normal=(1, 0, 0), thick=0.030, cross=4, sub=6), "pale", "Scythe", flat=True, ao=0.4)
    m.add(tube([(p[0], p[1] - 0.01, p[2]) for p in path[:4]], [0.030, 0.026, 0.020, 0.006], seg=7, sub=5), "bark", "Scythe")
    for i, u in enumerate((0.12, 0.24, 0.36, 0.60, 0.74, 0.86)):
        q = V(spline(shaft, 10)[int(u * 40)])
        z = 1 if i % 2 else -1
        m.add(tube([tuple(q), tuple(q + V((0, -0.03, 0.05 * z))), tuple(q + V((0, -0.075, 0.095 * z)))], [0.018, 0.012, 0.001], seg=6, sub=3), "bark", "Scythe")
    m.add(tube([(-0.70, -1.34, 1.57), (-0.70, -1.47, 1.64), (-0.70, -1.52, 1.78)], [0.030, 0.020, 0.002], seg=7), "bark", "Scythe")
    m.add(ball((-0.70, -1.30, 1.56), (0.034, 0.030, 0.034), seg=10, rings=7), "glow", "Scythe", ao=0)
    m.build()

    # ------------------------------------------------------------ clips
    def pose(**k_):
        return {a.replace("_", "."): v for a, v in k_.items()}
    rest = pose(Chest=(-3, 0, 0), Head=(7, 0, 0), UpperArm_L=(-14, -4, 0), LowerArm_L=(-24, 0, 0), UpperArm_R=(-4, 4, 0), LowerArm_R=(-18, 0, 0), Scythe=(-58, -14, 0))

    def hover(q, lean=0.0, amp=1.0):
        s, c = math.sin(q), math.cos(q)
        f = 9 * amp * math.sin(2 * q)
        d = dict(rest)
        d["Hips"] = dict(l=(0, 0, 0.035 * amp * c), r=(lean, 0, 0))
        d["Chest"] = (-3 + 2 * c, 0, 2 * s)
        d["Head"] = (7 - lean * 0.8 - 2 * c, 3 * s, 0)
        d["WingUp.L"], d["WingUp.R"] = (0, -f, f * 1.4), (0, f, -f * 1.4)
        d["WingLow.L"], d["WingLow.R"] = (0, f * 0.6, f), (0, -f * 0.6, -f)
        d["SkirtF"], d["SkirtB"] = (2 * s + lean * 1.1, 0, 0), (2 * c + lean * 1.4, 0, 0)
        d["Skirt.L"], d["Skirt.R"] = (lean * 1.2, -2 * s, 0), (lean * 1.2, 2 * c, 0)
        d["UpperArm.L"] = (-14 + 3 * s, -4 - 3 * c, 0)
        return d
    m.clip("Titania_Idle", {1 + 6 * i: hover(i * math.pi / 4) for i in range(9)})
    m.clip("Titania_FloatMove", {1 + 4 * i: hover(i * math.pi / 4, 13, 1.5) for i in range(9)})
    spread = {"WingUp.L": (0, -16, -10), "WingUp.R": (0, 16, 10), "WingLow.L": (0, 10, -8), "WingLow.R": (0, -10, 8)}
    wind = dict(pose(Hips=dict(l=(0, 0.06, 0.04), r=(-4, 0, -24)), Chest=(-10, 0, -34), Head=(2, 0, 50), Core=dict(s=1.45), UpperArm_R=(-62, 46, -40), LowerArm_R=(-28, 0, -20), Scythe=(-14, 0, -42),
                     UpperArm_L=(-66, 6, -10), LowerArm_L=(-30, 0, 0)), **spread)
    sweep = dict(pose(Hips=dict(l=(0, -0.14, -0.03), r=(12, 0, 26)), Chest=(16, 0, 40), Head=(-16, 0, -52), Core=dict(s=0.9), UpperArm_R=(-66, 0, 44), LowerArm_R=(-10, 0, 12), Scythe=(72, 0, 36),
                      UpperArm_L=(24, -44, 0), LowerArm_L=(-14, 0, 0), SkirtB=(14, 0, 0), Skirt_L=(6, -6, 0), Skirt_R=(10, 6, 0)),
                 **{"WingUp.L": (0, 12, 26), "WingUp.R": (0, -12, -26), "WingLow.L": (0, 0, 20), "WingLow.R": (0, 0, -20)})
    m.clip("Titania_Telegraph", {1: rest, 14: wind, 26: dict(wind, Core=dict(s=1.65), Chest=(-12, 0, -38))})
    m.clip("Titania_VineSweep", {1: wind, 6: sweep, 14: dict(sweep, Chest=(18, 0, 48)), 28: rest})
    gather = dict(pose(Hips=dict(l=(0, 0.02, 0.10)), Chest=(-12, 0, 0), Head=(-4, 0, 0), Core=dict(s=1.7), UpperArm_L=(-74, 22, 0), LowerArm_L=(-52, 0, -26), UpperArm_R=(-20, 40, 0), LowerArm_R=(-30, 0, 0), Scythe=(-50, -30, 0)),
                  **{"WingUp.L": (0, 14, 30), "WingUp.R": (0, -14, -30), "WingLow.L": (0, 0, 26), "WingLow.R": (0, 0, -26)})
    burst = dict(pose(Hips=dict(l=(0, -0.04, 0.16), r=(6, 0, 0)), Chest=(10, 0, 0), Head=(-14, 0, 0), Core=dict(s=0.85), UpperArm_L=(-60, -62, 0), LowerArm_L=(-6, 0, 0), UpperArm_R=(-40, 62, 0), LowerArm_R=(-6, 0, 0), Scythe=(-44, -30, 0)), **spread)
    m.clip("Titania_SporeBarrage", {1: rest, 12: gather, 16: burst, 22: gather, 26: burst, 32: gather, 36: burst, 48: rest})
    curl = dict(pose(Hips=dict(l=(0, 0.02, -0.12), r=(16, 0, 0)), Chest=(34, 0, 0), Head=(26, 0, 0), Core=dict(s=0.5), UpperArm_L=(-60, 26, 0), LowerArm_L=(-80, 0, 0), UpperArm_R=(-40, -4, 0), LowerArm_R=(-50, 0, 0), Scythe=(-20, 0, 0)),
                **{"WingUp.L": (0, 30, 46), "WingUp.R": (0, -30, -46), "WingLow.L": (0, 0, 40), "WingLow.R": (0, 0, -40)})
    roar = dict(pose(Hips=dict(l=(0, 0.0, 0.24), r=(-8, 0, 0)), Chest=(-28, 0, 0), Head=(-22, 0, 0), Core=dict(s=2.0), UpperArm_L=(-30, -84, 0), LowerArm_L=(-20, -20, 0), UpperArm_R=(-30, 84, 0), LowerArm_R=(-20, 20, 0), Scythe=(-50, -20, 0),
                     SkirtF=(-10, 0, 0), SkirtB=(10, 0, 0), Skirt_L=(0, -10, 0), Skirt_R=(0, 10, 0)),
                **{"WingUp.L": (0, -30, -18), "WingUp.R": (0, 30, 18), "WingLow.L": (0, 6, -14), "WingLow.R": (0, -6, 14)})
    m.clip("Titania_Phase2Roar", {1: rest, 14: curl, 20: curl, 26: roar, 46: dict(roar, Chest=(-31, 0, 0), Core=dict(s=2.2)), 60: rest})
    fall = dict(pose(Hips=dict(l=(0, 0.05, -0.62), r=(14, 0, 0)), Chest=(46, 0, 8), Neck=(16, 0, 0), Head=(26, 0, 10), Core=dict(s=0.15), UpperArm_L=(-40, 6, 0), LowerArm_L=(-16, 0, 0), UpperArm_R=(-50, 10, 0), LowerArm_R=(-10, 0, 0), Scythe=(34, 0, 20),
                     SkirtF=(-34, 0, 0), SkirtB=(34, 0, 0), Skirt_L=(0, -36, 0), Skirt_R=(0, 36, 0)),
                **{"WingUp.L": (20, 46, 20), "WingUp.R": (20, -46, -20), "WingLow.L": (0, 30, 20), "WingLow.R": (0, -30, -20)})
    m.clip("Titania_Death", {1: rest, 10: dict(roar, Core=dict(s=1.2), Chest=(-20, 0, 12)), 30: fall, 48: fall})

    m.finish(stage=4.2, zoom=1.06, poses=[("Titania_Idle", 1), ("Titania_Idle", 1, -45, 38), ("Titania_Telegraph", 26), ("Titania_VineSweep", 7), ("Titania_SporeBarrage", 12), ("Titania_SporeBarrage", 16), ("Titania_Phase2Roar", 40), ("Titania_Death", 44)])


main()
