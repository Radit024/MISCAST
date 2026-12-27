"""
Enemy_Rootcrawler, Biome 1 swarm: a hound of twisted roots behind a cracked porcelain mask.

enemies/design.md: small, fast silhouette. The pale mask is the focal point; the bared eye in the
broken corner is the glow that announces the bite.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from miscast_model_kit import *  # noqa: E402,F403


def main():
    m = Model("Enemy_Rootcrawler", 0.8)
    M = m.material
    M("bark", "Mat_Rootcrawler_DarkBark", "#3A2E26")
    M("mid", "Mat_Rootcrawler_MidBark", "#5C4837")
    M("mask", "Mat_Rootcrawler_PorcelainMask", "#D9D0BE", rough=0.35)
    M("ink", "Mat_Rootcrawler_InkCrack", "#14151A")
    M("moss", "Mat_Rootcrawler_Moss", "#4C5B34")
    M("claw", "Mat_Rootcrawler_Claws", "#A8987C")
    M("glow", "Mat_Rootcrawler_EyeGlow", "#B9F03C", glow=4)

    b = {
        "Root": ((0, 0, 0), (0, 0, 0.15), None),
        "Hips": ((0, 0.30, 0.50), (0, 0.08, 0.52), "Root"),
        "Chest": ((0, 0.08, 0.52), (0, -0.22, 0.54), "Hips"),
        "Neck": ((0, -0.22, 0.56), (0, -0.40, 0.68), "Chest"),
        "Head": ((0, -0.40, 0.68), (0, -0.74, 0.60), "Neck"),
        "Jaw": ((0, -0.44, 0.60), (0, -0.68, 0.51), "Head"),
        "Tail1": ((0, 0.33, 0.52), (0, 0.56, 0.62), "Hips"),
        "Tail2": ((0, 0.56, 0.62), (0, 0.80, 0.86), "Tail1"),
    }
    for t, s in (("L", 1), ("R", -1)):
        b[f"FrontUp.{t}"] = ((s * 0.12, -0.17, 0.50), (s * 0.17, -0.10, 0.27), "Chest")
        b[f"FrontLow.{t}"] = ((s * 0.17, -0.10, 0.27), (s * 0.18, -0.20, 0.03), f"FrontUp.{t}")
        b[f"HindUp.{t}"] = ((s * 0.10, 0.28, 0.48), (s * 0.16, 0.20, 0.27), "Hips")
        b[f"HindLow.{t}"] = ((s * 0.16, 0.20, 0.27), (s * 0.165, 0.32, 0.03), f"HindUp.{t}")
    m.rig(b)

    spine = ["Hips", "Chest", "Neck"]
    core_ = tube([(0, 0.35, 0.50), (0, 0.18, 0.49), (0, -0.02, 0.50), (0, -0.20, 0.51), (0, -0.33, 0.61), (0, -0.43, 0.68)],
                 [(0.075, 0.080), (0.078, 0.082), (0.112, 0.130), (0.132, 0.152), (0.090, 0.100), (0.070, 0.074)], up=(0, 0, 1))
    m.add(fuse(core_ + ball((0.10, -0.17, 0.51), (0.07, 0.10, 0.12)).both() + ball((0.08, 0.27, 0.49), (0.07, 0.10, 0.10)).both(), 0.014, 3, 1300), "bark", spine)

    # Root cords winding around the ribcage: the hollow gaps read as ribs in ink.
    for i in range(7):
        ph = i * 2 * math.pi / 7
        pts, rr = [], []
        for k in range(9):
            u = k / 8
            y = 0.36 - 0.78 * u
            swell = 0.085 + 0.065 * math.sin(math.pi * min(1, max(0, (u - 0.12) / 0.78)))
            a = ph + u * 3.3
            zc = 0.50 + (0.18 * max(0, (u - 0.72) / 0.28) ** 1.2)
            pts.append((math.cos(a) * swell, y, zc + math.sin(a) * swell * 1.12))
            rr.append(0.012 + 0.016 * math.sin(math.pi * u) + 0.003 * (i % 3))
        m.add(tube(pts, rr, seg=6, sub=2), "mid" if i % 2 else "bark", spine)

    for fr in (True, False):
        up, lo = ("FrontUp.L", "FrontLow.L") if fr else ("HindUp.L", "HindLow.L")
        if fr:
            path = [(0.10, -0.17, 0.55), (0.150, -0.150, 0.41), (0.172, -0.095, 0.27), (0.178, -0.150, 0.13), (0.180, -0.200, 0.045)]
            r = [0.062, 0.056, 0.034, 0.028, 0.036]
        else:
            path = [(0.08, 0.28, 0.53), (0.150, 0.235, 0.40), (0.160, 0.195, 0.28), (0.163, 0.325, 0.16), (0.165, 0.300, 0.045)]
            r = [0.070, 0.066, 0.038, 0.026, 0.034]
        toes = Geo()
        fx, fy = path[-1][0], path[-1][1]
        for a in (-38, 0, 36):
            d = rot_deg(0, 0, a) @ V((0, -1, 0))
            e = V((fx, fy, 0.038)) + d * 0.060
            toes = toes + tube([(fx, fy, 0.045), tuple(e), tuple(e + d * 0.030 + V((0, 0, -0.018)))], [0.022, 0.020, 0.014], seg=7, sub=2)
            m.mirror_add(tube([tuple(e + d * 0.018), tuple(e + d * 0.055 + V((0, 0, -0.012))), tuple(e + d * 0.085 + V((0, 0, -0.032)))],
                              [0.013, 0.010, 0.002], seg=6, sub=2), "claw", lo)
        m.mirror_add(fuse(tube(path, r, seg=10) + toes, 0.011, 2, 620), "bark", [up, lo])
        wrap = []
        for k in range(8):
            u = k / 7
            q = spline(path, 7)[int(u * 24)]
            a = u * 9 + (0 if fr else 1.6)
            w = r[min(3, int(u * 4))] + 0.004
            wrap.append((q[0] + math.cos(a) * w, q[1] + math.sin(a) * w, q[2]))
        m.mirror_add(tube(wrap, [0.010, 0.014, 0.014, 0.012, 0.011, 0.010, 0.009, 0.005], seg=6, sub=2), "mid", [up, lo])

    for i, (dx, dz, l) in enumerate(((0, 0, 1.0), (0.05, 0.02, 0.8), (-0.05, -0.02, 0.72))):
        m.add(tube([(dx * .4, 0.32, 0.52), (dx, 0.32 + 0.20 * l, 0.58 + dz), (dx * 1.6, 0.32 + 0.38 * l, 0.72 + dz), (dx * 0.6, 0.32 + 0.54 * l, 0.93 * (0.75 + .25 * l))],
                   [0.036, 0.026, 0.017, 0.003], seg=7), "bark" if i else "mid", ["Tail1", "Tail2"])

    # Hackles: broken root spikes leaning back along the spine.
    for i, (y, z, h) in enumerate(((-0.28, 0.72, 0.17), (-0.17, 0.685, 0.21), (-0.05, 0.655, 0.18), (0.08, 0.61, 0.13), (0.20, 0.585, 0.09))):
        for s in ((-1, 1) if i % 2 else (0.25,)):
            m.add(tube([(s * 0.035, y, z - 0.05), (s * 0.055, y + 0.05, z + h * 0.45), (s * 0.065, y + 0.14, z + h)], [0.026, 0.016, 0.002], seg=6, sub=3), "mid" if i % 2 else "bark", spine)
    for x, y, z, r in ((0.05, -0.12, 0.665, 0.055), (-0.06, 0.02, 0.625, 0.050), (0.03, 0.17, 0.580, 0.045)):
        m.add(ball((x, y, z), (r * 1.25, r * 1.5, r * 0.5), (0, x * 300, 0), 9, 6), "moss", spine, flat=True)

    # Head: dark root muzzle with a hinged jaw, porcelain shell worn over it.
    skull = join([ball((0, -0.47, 0.675), (0.082, 0.105, 0.085)), tube([(0, -0.46, 0.655), (0, -0.60, 0.625), (0, -0.70, 0.600)], [0.070, 0.050, 0.036])])
    m.add(fuse(skull, 0.011, 2, 500), "bark", "Head")
    m.add(fuse(tube([(0, -0.44, 0.600), (0, -0.56, 0.553), (0, -0.675, 0.545)], [(0.056, 0.030), (0.042, 0.022), (0.026, 0.016)], up=(0, 0, 1)), 0.009, 2, 350), "bark", "Jaw")
    for s in (1, -1):
        for k in range(4):
            y = -0.545 - k * 0.040
            x = s * (0.041 - k * 0.006)
            m.add(tube([(x, y, 0.565), (x * 1.08, y - 0.006, 0.590), (x, y - 0.010, 0.617)], [0.008, 0.006, 0.001], seg=5, sub=2), "claw", "Jaw", ao=0.4)

    shell = join([
        ball((0, -0.500, 0.700), (0.108, 0.082, 0.098), (24, 0, 0)),
        tube([(0, -0.52, 0.690), (0, -0.64, 0.650), (0, -0.745, 0.615)], [(0.078, 0.062), (0.056, 0.045), (0.034, 0.030)], up=(0, 0, 1)),
        ball((0.062, -0.530, 0.660), (0.050, 0.062, 0.048)).both(),
        tube([(0, -0.475, 0.790), (0, -0.580, 0.735), (0, -0.700, 0.660)], [0.014, 0.018, 0.012], seg=8),
    ])
    hollow = ball((0, -0.445, 0.655), (0.100, 0.085, 0.100)) + tube([(0, -0.40, 0.605), (0, -0.60, 0.590), (0, -0.76, 0.560)], [(0.085, 0.050), (0.056, 0.036), (0.036, 0.030)], up=(0, 0, 1))
    chip = box((0.102, -0.545, 0.765), (0.095, 0.17, 0.095), (18, 34, 22))
    mask = fuse(shell, 0.0085, 2, 2600, carve=hollow + chip)
    m.add(mask, "mask", "Head", ao=0.7)
    sf = Surface(mask)
    m.mirror_add(blade([(0.060, -0.455, 0.765), (0.098, -0.425, 0.860), (0.112, -0.380, 0.965)], [0.032, 0.034, 0.002], normal=(-0.25, -1, 0.2), thick=0.016, cup=0.55), "mask", "Head", ao=0.5)
    m.mirror_add(blade([(0.066, -0.463, 0.785), (0.097, -0.437, 0.855), (0.107, -0.398, 0.920)], [0.015, 0.018, 0.002], normal=(-0.25, -1, 0.2), thick=0.012, cup=0.3), "ink", "Head", ao=0)
    for s in (1, -1):
        eye = [(s * 0.020, -3, 0.698), (s * 0.044, -3, 0.722), (s * 0.074, -3, 0.735)]
        m.add(sf.line(eye, [0.006, 0.015, 0.004], lift=0.001, seg=7, flat=0.45), "ink", "Head", ao=0)
        m.add(sf.line([(p[0], p[1], p[2] + 0.001) for p in eye], [0.002, 0.0075, 0.001], lift=0.0055, seg=6, flat=0.6), "glow", "Head", ao=0)
    m.add(ball((0.062, -0.520, 0.742), (0.024, 0.020, 0.024), seg=10, rings=7), "glow", "Head", ao=0)
    m.add(ball((0, -0.772, 0.624), (0.019, 0.014, 0.014), seg=9, rings=6), "ink", "Head", ao=0)
    for pts, r in (
        ([(0.040, -3, 0.735), (0.022, -3, 0.752), (0.028, -3, 0.775), (0.004, -3, 0.792)], [0.0045, 0.003, 0.003, 0.001]),
        ([(0.022, -3, 0.752), (-0.004, -3, 0.745), (-0.014, -3, 0.722), (-0.030, -3, 0.716)], [0.003, 0.0026, 0.002, 0.0008]),
        ([(-0.074, -3, 0.700), (-0.056, -3, 0.682), (-0.062, -3, 0.660), (-0.040, -3, 0.640)], [0.0035, 0.003, 0.0022, 0.0008]),
        ([(-0.045, -3, 0.778), (-0.040, -3, 0.758), (-0.052, -3, 0.745)], [0.0032, 0.0024, 0.0008]),
        ([(0.050, -3, 0.690), (0.038, -3, 0.668), (0.046, -3, 0.650)], [0.003, 0.0022, 0.0008]),
    ):
        m.add(sf.line(pts, r, lift=0.0005), "ink", "Head", ao=0)
    m.build()

    # ------------------------------------------------------------ clips
    def pose(**k):
        return {a.replace("_", "."): v for a, v in k.items()}
    st = pose(Head=(4, 0, 0), Tail1=(8, 0, 0))
    m.clip("Rootcrawler_Idle", {1: st, 9: pose(Chest=(2, 0, 3), Head=(8, 6, 12), Tail1=(4, 0, 14), Tail2=(0, 0, 16), Jaw=(6, 0, 0)),
                                16: pose(Hips=dict(l=(0, 0, -0.014)), Head=(10, 0, 0), Tail1=(8, 0, 0)),
                                24: pose(Chest=(2, 0, -3), Head=(8, -6, -12), Tail1=(4, 0, -14), Tail2=(0, 0, -16)), 31: st})

    def gallop(q):
        s, c = math.sin(q), math.cos(q)
        s2, c2 = math.sin(q + 0.6), math.cos(q + 0.6)
        return pose(Hips=dict(l=(0, 0, 0.035 * c), r=(11 * s, 0, 0)), Chest=(-17 * s, 0, 0), Neck=(8 * s, 0, 0), Head=(6 - 5 * s, 0, 0),
                    FrontUp_L=(-46 * s, 0, 0), FrontLow_L=(28 * max(0, c), 0, 0), FrontUp_R=(-46 * s2, 0, 0), FrontLow_R=(28 * max(0, c2), 0, 0),
                    HindUp_L=(44 * s, 0, 0), HindLow_L=(-24 * max(0, -c), 0, 0), HindUp_R=(44 * s2, 0, 0), HindLow_R=(-24 * max(0, -c2), 0, 0),
                    Tail1=(-14 * s, 0, 0), Tail2=(-14 * s2, 0, 0), Jaw=(9, 0, 0))
    m.clip("Rootcrawler_Run", {1 + 2 * i: gallop(i * math.pi / 4) for i in range(9)})

    coil = pose(Hips=dict(l=(0, 0.10, -0.06), r=(-9, 0, 0)), Chest=(17, 0, 0), Neck=(-14, 0, 0), Head=(-10, 0, 0), Jaw=(34, 0, 0),
                FrontUp_L=(-34, 0, 0), FrontLow_L=(16, 0, 0), FrontUp_R=(-34, 0, 0), FrontLow_R=(16, 0, 0),
                HindUp_L=(-22, 0, 0), HindLow_L=(26, 0, 0), HindUp_R=(-22, 0, 0), HindLow_R=(26, 0, 0), Tail1=(-34, 0, 0), Tail2=(-26, 0, 0))
    lunge = pose(Hips=dict(l=(0, -0.26, 0.10), r=(-15, 0, 0)), Chest=(-6, 0, 0), Neck=(16, 0, 0), Head=(2, 0, 0), Jaw=(44, 0, 0),
                 FrontUp_L=(-62, 0, 0), FrontLow_L=(-10, 0, 0), FrontUp_R=(-54, 0, 0), FrontLow_R=(-10, 0, 0),
                 HindUp_L=(52, 0, 0), HindLow_L=(16, 0, 0), HindUp_R=(46, 0, 0), HindLow_R=(16, 0, 0), Tail1=(24, 0, 0), Tail2=(10, 0, 0))
    bite = dict(lunge, Jaw=(-4, 0, 0), Neck=(26, 0, 0), Hips=dict(l=(0, -0.30, 0.01), r=(5, 0, 0)))
    m.clip("Rootcrawler_Telegraph", {1: st, 8: coil, 14: coil})
    m.clip("Rootcrawler_Attack", {1: coil, 4: lunge, 7: bite, 15: st})
    fall = pose(Hips=dict(l=(0, 0.02, -0.33), r=(0, 82, 0)), Neck=(18, 0, 0), Head=(14, 14, 0), Jaw=(26, 0, 0), Tail1=(26, 0, 0), Tail2=(16, 0, 0),
                FrontUp_L=(-34, 0, 0), FrontUp_R=(-14, 0, 0), HindUp_L=(26, 0, 0), HindUp_R=(8, 0, 0), FrontLow_L=(44, 0, 0), HindLow_L=(-34, 0, 0))
    m.clip("Rootcrawler_Death", {1: st, 5: pose(Hips=dict(l=(0, 0.06, 0.05), r=(-12, 22, 0)), Head=(-24, 0, 14), Jaw=(36, 0, 0)), 11: fall, 14: fall})

    m.finish(stage=1.85, poses=[("Rootcrawler_Run", 3, -90, 8), ("Rootcrawler_Run", 7, -90, 8), ("Rootcrawler_Telegraph", 14), ("Rootcrawler_Attack", 4)])


main()
