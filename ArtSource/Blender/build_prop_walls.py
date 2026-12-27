"""
Prop_WallsAndBriar: ruined arena walls and the briar hedge. Each object pivots at its base.

  Prop_Wall_{Tall|Low}_{X|Z}_{A|B|C}   1.5 m of wall running along X or Y (Unity Z); the ends are flush so pieces join
  Prop_WallPost_{Tall|Low}             corner post
  Prop_BriarHedge                      2.2 x 0.9 m tangle of thorns, 1.8 m tall
Light is painted for a fixed direction, so both runs are separate objects instead of one turned model.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from miscast_model_kit import *  # noqa: E402,F403

LENGTH, DEPTH = 1.5, 0.52


def wall(m, name, tall, turned, variant):
    rnd = random.Random(variant * 7 + (40 if tall else 0))
    O = dict(obj=name)

    def put(g, mat, **k):
        m.add(g.moved((0, 0, 0), (0, 0, 90)) if turned else g, mat, **k, **O)

    half = LENGTH / 2
    put(box((0, 0, 0.09), (LENGTH, DEPTH + 0.10, 0.18), bevel=0.018), "stone")
    z = 0.18
    courses = 3 if tall else 1
    for c in range(courses):
        h = 0.40 if tall else 0.34
        cuts = [-half] + sorted(rnd.uniform(-half + 0.35 + k * 0.5, -half + 0.60 + k * 0.5) for k in range(2)) + [half]
        for a, b in zip(cuts, cuts[1:]):
            drop = 0.0
            if variant == 1 and c == courses - 1 and a > -half and b < half:
                drop = h * 0.55                          # a block broken off in the middle
            v = rnd.uniform(0.84, 1.0)
            put(box(((a + b) / 2, rnd.uniform(-0.012, 0.012), z + (h - drop) / 2), (b - a - 0.010, DEPTH - 0.02 * c, h - drop - 0.010), bevel=0.022),
                "marble", tint=lambda p, n, v=v: (v, v, v))
        z += h
    if variant != 1:
        put(box((0, 0, z + 0.05), (LENGTH, DEPTH + 0.06, 0.10), bevel=0.018), "stone")
        z += 0.10
    else:
        for x, s in ((-0.55, 0.32), (0.56, 0.30)):
            put(box((x, 0, z + 0.05), (s, DEPTH + 0.06, 0.10), bevel=0.018), "stone")
        put(box((0.12, -0.42, 0.07), (0.24, 0.18, 0.15), (8, 12, 30), 0.02), "marble")
    for sx, sy, sz, r in ((-0.42, -0.24, 0.18, 0.13), (0.30, 0.02, z, 0.17), (0.55, -0.25, 0.18, 0.10))[: 2 + variant % 2]:
        put(ball((sx, sy, sz), (r * 1.4, r * 0.9, r * 0.40), seg=11, rings=6), "moss", flat=True)
    if variant == 2:                                     # a root climbs over, on both faces
        for s in (1, -1):
            pts = [(-0.55 * s, s * 0.44, 0.03), (-0.34 * s, s * 0.33, z * 0.35), (0.02 * s, s * 0.31, z * 0.66), (0.20 * s, s * 0.26, z + 0.02), (0.26 * s, 0, z + 0.06)]
            put(tube(pts, [0.075, 0.062, 0.052, 0.045, 0.040], seg=9, sub=5), "bark")
            put(tube([pts[2], (0.30 * s, s * 0.32, z * 0.52), (0.52 * s, s * 0.31, z * 0.62)], [0.036, 0.024, 0.002], seg=7, sub=4), "bark")


def post(m, name, tall):
    O = dict(obj=name)
    h = 1.55 if tall else 0.62
    m.add(box((0, 0, 0.11), (0.84, 0.84, 0.22), bevel=0.03), "stone", **O)
    n = 3 if tall else 1
    for k in range(n):
        m.add(box((0, 0, 0.22 + (k + 0.5) * h / n), (0.66, 0.66, h / n - 0.012), (0, 0, (-1) ** k * 1.5), 0.028), "marble", **O)
    m.add(box((0, 0, 0.22 + h + 0.06), (0.80, 0.80, 0.12), bevel=0.028), "stone", **O)
    if tall:
        m.add(lathe([(0.20, 0), (0.26, 0.10), (0.20, 0.26), (0.05, 0.40), (0.01, 0.50)], (0, 0, 0.34 + h), 8), "marble", flat=True, **O)
    m.add(ball((-0.20, -0.18, 0.35 + h), (0.20, 0.18, 0.06), seg=11, rings=6), "moss", flat=True, **O)


def briar(m):
    """Few, large shapes: at game size the hedge is only about 100 px wide."""
    B = dict(obj="Prop_BriarHedge")
    rnd = random.Random(21)
    for i in range(7):                                   # one solid leafy bank, dark at the foot
        x = -0.84 + 0.28 * i
        top = 1.02 + 0.20 * math.sin(i * 2.1)
        m.add(ball((x, 0, 0.34), (0.27, 0.40, 0.36), seg=14, rings=9), "shade", flat=True, **B)
        m.add(ball((x, 0.02, top - 0.28), (0.29, 0.35, 0.36), seg=14, rings=9), "hedge", flat=True, **B)
    for i in range(60):                                  # leaves break up the outline
        a = rnd.uniform(0.1, math.pi - 0.3)
        out = V((0, -math.sin(a), math.cos(a)))
        p = V((rnd.uniform(-1.0, 1.0), 0, 0.74)) + V((0, out.y * 0.38, out.z * 0.40))
        d = (out + V((rnd.uniform(-0.8, 0.8), 0, 0.35))).normalized()
        m.add(blade([tuple(p), tuple(p + d * 0.12), tuple(p + d * 0.25)], [0.02, 0.080, 0.003], thick=0.014, cup=0.2, sub=3), "leaf", **B)
    # Canes creep over the bank in S curves: (x, height) along the front, then over the top
    for path, side, mat in ((((-1.04, 0.04), (-0.78, 0.62), (-0.34, 0.92), (0.10, 0.62), (0.52, 0.36), (0.98, 0.56)), -1, "bark"),
                            (((1.02, 0.04), (0.80, 0.80), (0.42, 1.24), (-0.06, 1.18), (-0.44, 1.36), (-0.70, 1.58)), -1, "bark"),
                            (((-0.62, 0.04), (-0.48, 0.34), (-0.12, 0.30), (0.26, 0.98), (0.62, 1.30), (0.96, 1.56)), -1, "vine"),
                            (((-1.00, 0.04), (-0.86, 0.90), (-0.40, 1.34), (0.10, 1.42), (0.44, 1.60), (0.56, 1.74)), 1, "bark")):
        pts = [(x, side * (0.45 if z < 0.75 else max(0.02, 0.45 - (z - 0.75) * 0.75)), z) for x, z in path]
        m.add(tube(pts, [0.085, 0.080, 0.070, 0.060, 0.042, 0.004], seg=9, sub=6), mat, **B)
        dense = spline(pts, 4)
        for k in range(2, len(dense) - 1, 2):
            p = V(dense[k])
            d = V((0.45 * (-1) ** (k // 2), 0.7 * side, 0.7)).normalized()
            m.add(tube([tuple(p), tuple(p + d * 0.12), tuple(p + d * 0.25)], [0.044, 0.025, 0.001], seg=7, sub=2), "thorn", **B)
    for x, z, r in ((-0.62, 1.02, 0.21), (0.06, 0.90, 0.24), (0.72, 0.84, 0.20)):
        c = V((x, -0.47, z))
        for k in range(5):
            a = math.tau * k / 5
            d = V((math.sin(a), 0, math.cos(a)))
            m.add(blade([tuple(c), tuple(c + d * r * 0.55 + V((0, -0.05, 0))), tuple(c + d * r)], [0.03, r * 0.42, 0.01], thick=0.014, cup=0.3, sub=3), "petal", **B)
        m.add(ball((x, -0.53, z), 0.055, seg=10, rings=7), "seed", **B)


def main():
    m = Model("Prop_WallsAndBriar", 1.4)
    names = [f"Prop_Wall_{h}_{r}_{v}" for h in ("Tall", "Low") for r in "XZ" for v in "ABC"] + ["Prop_WallPost_Tall", "Prop_WallPost_Low", "Prop_BriarHedge"]
    m.layout = {n: ((i % 6) * 2.2, (i // 6) * 3.0, 0) for i, n in enumerate(names)}
    M = m.material
    M("marble", "Mat_Biome1_AgedMarble", "#8F8F80", rough=0.5)
    M("stone", "Mat_Biome1_DarkStone", "#55564F")
    M("bark", "Mat_Biome1_Bark", "#4A3E31")
    M("dark", "Mat_Biome1_DeepBark", "#33291F")
    M("moss", "Mat_Biome1_Moss", "#4C5B34")
    M("ink", "Mat_Biome1_InkCrack", "#15161B")
    M("shade", "Mat_Biome1_MossDeep", "#2E3A24")
    M("hedge", "Mat_Biome1_MossHedge", "#5E7A3A")
    M("vine", "Mat_Biome1_VineBark", "#4F5A34")
    M("thorn", "Mat_Boss_Thorn", "#A08468")
    M("leaf", "Mat_Biome1_FlytrapGreen", "#86A64C")
    M("petal", "Mat_Biome1_WiltedMaroon", "#C23A50")
    M("seed", "Mat_Biome1_SeedBrass", "#D0A040")
    for n in names[:12]:
        _, _, h, r, v = n.split("_")
        wall(m, n, h == "Tall", r == "Z", "ABC".index(v))
    post(m, "Prop_WallPost_Tall", True)
    post(m, "Prop_WallPost_Low", False)
    briar(m)
    m.build()
    m.finish(stage=6.0, zoom=1.05, wide=True, extra=[(n, [n]) for n in ("Prop_Wall_Tall_X_C", "Prop_Wall_Low_X_B", "Prop_WallPost_Tall", "Prop_BriarHedge")])


main()
