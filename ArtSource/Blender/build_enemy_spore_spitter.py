"""
Enemy_SporeSpitter, Biome 1 zoner: a dryad that is a hollow, standing trunk.

enemies/design.md: slender, with a light core in the body that flares before a shot. The core sits
in a real cavity and has its own bone, so Telegraph can swell it.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from miscast_model_kit import *  # noqa: E402,F403


def main():
    m = Model("Enemy_SporeSpitter")
    M = m.material
    M("bark", "Mat_SporeSpitter_DarkBark", "#40342A")
    M("pale", "Mat_SporeSpitter_PaleWood", "#8A7558")
    M("hollow", "Mat_SporeSpitter_Hollow", "#1B1613")
    M("moss", "Mat_SporeSpitter_Moss", "#4F5E35")
    M("cap", "Mat_SporeSpitter_Fungus", "#8C4A3C")
    M("glow", "Mat_SporeSpitter_SporeCore", "#C4F03A", glow=5)
    M("dim", "Mat_SporeSpitter_SporeDim", "#7E9A34", glow=1)

    b = {
        "Root": ((0, 0, 0), (0, 0, 0.2), None),
        "Hips": ((0, 0, 0.42), (0, 0, 0.68), "Root"),
        "Chest": ((0, 0, 0.68), (0, 0.01, 1.08), "Hips"),
        "Core": ((0, -0.02, 0.92), (0, -0.12, 0.92), "Chest"),
        "Head": ((0, 0.01, 1.08), (0, -0.01, 1.42), "Chest"),
        "Skirt": ((0, 0, 0.42), (0, 0, 0.10), "Root"),
    }
    for t, s in (("L", 1), ("R", -1)):
        b[f"UpperArm.{t}"] = ((s * 0.13, 0.01, 1.06), (s * 0.34, 0.03, 0.92), "Chest")
        b[f"LowerArm.{t}"] = ((s * 0.34, 0.03, 0.92), (s * 0.44, -0.10, 0.64), f"UpperArm.{t}")
        b[f"Hand.{t}"] = ((s * 0.44, -0.10, 0.64), (s * 0.47, -0.17, 0.42), f"LowerArm.{t}")
    m.rig(b)
    trunkb = ["Hips", "Chest", "Head", "Skirt"]

    trunk = tube([(0, 0.0, 0.004), (0, 0.0, 0.24), (0.012, 0.0, 0.46), (0, 0.0, 0.66), (0, -0.005, 0.86), (0, 0.0, 1.02), (0, 0.012, 1.13), (0, 0.0, 1.27), (0, 0.004, 1.40)],
                 [(0.175, 0.165), (0.120, 0.112), (0.088, 0.082), (0.092, 0.082), (0.158, 0.128), (0.150, 0.112), (0.066, 0.064), (0.098, 0.102), (0.108, 0.108)], seg=18, round_caps=False)
    ridges = Geo()
    for i in range(11):
        a = i * 2 * math.pi / 11 + 0.3
        pts = []
        for k in range(9):
            z = 0.05 + k * 0.125
            r = (0.180, 0.135, 0.098, 0.086, 0.094, 0.132, 0.160, 0.146, 0.080)[k]
            t = a + z * 1.5
            pts.append((math.sin(t) * r, -math.cos(t) * r * 0.86, z))
        ridges = ridges + tube(pts, [0.020, 0.024, 0.020, 0.018, 0.018, 0.021, 0.021, 0.018, 0.012], seg=7, sub=3)
    shoulder = ball((0.125, 0.01, 1.055), (0.062, 0.056, 0.055)).both()
    cav = V((0, -0.13, 0.905))
    cavity = ball(cav, (0.074, 0.120, 0.118)) + ball((0.006, -0.12, 1.00), (0.034, 0.10, 0.06)) + ball((-0.004, -0.12, 0.79), (0.026, 0.09, 0.055))
    top = tube([(0, 0.0, 1.31), (0, 0.0, 1.55)], [0.070, 0.086], seg=12, sub=1)
    face = join([ball((0, -0.062, 1.235), (0.066, 0.052, 0.084)), tube([(0, -0.100, 1.268), (0, -0.124, 1.225), (0, -0.108, 1.212)], [0.010, 0.014, 0.010], seg=7),
                 tube([(0.012, -0.108, 1.282), (0.045, -0.104, 1.300), (0.080, -0.070, 1.290)], [0.010, 0.014, 0.008], seg=7).both()])
    body = fuse(trunk + ridges + shoulder + face, 0.011, 2, 5200, carve=cavity + top)
    m.add(body, lambda c, n: "hollow" if ((c - cav).length < 0.135 and n.y > -0.25 and c.y > -0.125 and abs(c.x) < 0.075) or (c.z > 1.33 and (c.x * n.x + c.y * n.y) < -0.02) else "bark", trunkb)

    # Pale splintered lip around the wound; reads as a rib cage from the game camera.
    s = Surface(body)
    for i in range(9):
        side = 1 if i % 2 else -1
        z = 0.80 + i * 0.026
        w = 0.080 * math.sin(math.pi * (i + 1.4) / 10.5)
        a, _ = s.nearest((side * (w + 0.020), -0.13, z))
        m.add(tube([tuple(a + V((side * 0.012, 0.012, 0.0))), tuple(a + V((side * -0.006, -0.018, 0.004))), (side * w * 0.42, -0.140, z + 0.012)], [0.012, 0.010, 0.002], seg=6, sub=3), "pale", "Chest", ao=0.5)

    m.add(ball((0, -0.055, 0.905), (0.056, 0.050, 0.074), seg=14, rings=9), "glow", "Core", ao=0)
    for x, y, z, r in ((0.032, -0.085, 0.968, 0.016), (-0.036, -0.082, 0.852, 0.018), (0.034, -0.088, 0.840, 0.012), (-0.026, -0.080, 0.980, 0.011)):
        m.add(ball((x, y, z), r, seg=8, rings=6), "glow", "Core", ao=0)

    # Splintered crown: the trunk is snapped open and spores drift from the bowl.
    rnd = random.Random(5)
    for i in range(12):
        a = i * math.pi / 6
        x, y = math.sin(a), -math.cos(a)
        h = (0.10 + 0.13 * rnd.random()) * (1.35 if y > 0 else 0.75)
        m.add(tube([(x * 0.090, y * 0.090, 1.34), (x * 0.106, y * 0.106, 1.40 + h * 0.4), (x * 0.122, y * 0.122, 1.40 + h)], [(0.032, 0.017), (0.024, 0.012), (0.002, 0.002)], seg=6, sub=2, up=(x, y, 0)),
              "bark" if i % 3 else "pale", "Head")
    m.add(ball((0, 0, 1.355), (0.066, 0.066, 0.030), seg=12, rings=6), "dim", "Head", ao=0.2)
    for x, y, z, r in ((0.02, 0.01, 1.395, 0.026), (-0.030, -0.012, 1.390, 0.020), (0.006, 0.036, 1.41, 0.017)):
        m.add(ball((x, y, z), r, seg=8, rings=6), "glow", "Head", ao=0)

    # Sad carved face: hollow sockets with ember pupils, mouth stretched into the spitting hole.
    for sx in (1, -1):
        p, n = s.hit((sx * 0.032, -2, 1.262), (0, 1, 0))
        m.add(ball(p + n * -0.002, (0.021, 0.010, 0.014), (0, sx * 20, sx * 14), 10, 6), "hollow", "Head", ao=0)
        m.add(ball(p + n * 0.006, (0.0095, 0.006, 0.0065), seg=8, rings=5), "glow", "Head", ao=0)
        m.add(s.line([(sx * 0.034, -2, 1.248), (sx * 0.038, -2, 1.215), (sx * 0.030, -2, 1.180)], [0.005, 0.004, 0.001], lift=0.001), "dim", "Head", ao=0)
    p, n = s.hit((0, -2, 1.178), (0, 1, 0))
    m.add(ball(p + n * -0.002, (0.017, 0.010, 0.025), seg=10, rings=6), "hollow", "Head", ao=0)

    # Arms: long bent boughs with twig fingers.
    arm = tube([(0.115, 0.010, 1.070), (0.225, 0.020, 1.020), (0.340, 0.035, 0.915), (0.395, -0.035, 0.780), (0.440, -0.100, 0.640)], [0.044, 0.034, 0.036, 0.026, 0.026], seg=10)
    stub = tube([(0.335, 0.035, 0.915), (0.395, 0.080, 0.965), (0.420, 0.110, 1.045)], [0.024, 0.015, 0.003], seg=7)
    cord = tube([(0.120, -0.030, 1.090), (0.225, -0.012, 1.035), (0.320, 0.062, 0.945), (0.385, -0.005, 0.820), (0.418, -0.092, 0.690)], [0.014, 0.013, 0.012, 0.011, 0.006], seg=6)
    m.mirror_add(fuse(arm + stub + cord, 0.010, 2, 900), "bark", ["UpperArm.L", "LowerArm.L", "Hand.L"])
    for i, (dx, dy, l) in enumerate(((-0.035, -0.02, 0.21), (0.0, -0.055, 0.25), (0.035, -0.04, 0.23), (0.05, 0.02, 0.17))):
        m.mirror_add(tube([(0.440, -0.100, 0.655), (0.440 + dx, -0.108 + dy, 0.655 - l * 0.45), (0.440 + dx * 1.5, -0.120 + dy * 2.0, 0.655 - l)], [0.014, 0.012, 0.002], seg=6, sub=3), "bark" if i % 2 else "pale", "Hand.L")

    # Splayed roots keep the base wide and planted while the waist stays thin.
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        x, y = math.sin(a), -math.cos(a)
        l = 0.30 + 0.07 * (i % 3)
        bend = 0.10 * (1 if i % 2 else -1)
        m.add(tube([(x * 0.09, y * 0.09, 0.26), (x * 0.16, y * 0.16, 0.11), (x * l * 0.8 - y * bend * 0.5, y * l * 0.8 + x * bend * 0.5, 0.040), (x * l - y * bend, y * l + x * bend, 0.010)],
                   [0.046, 0.044, 0.026, 0.004], seg=7, sub=4), "bark", "Skirt")
    # Bark petals: a tattered skirt so the figure still reads as a dryad.
    for i in range(9):
        a = i * 2 * math.pi / 9
        x, y = math.sin(a), -math.cos(a)
        m.add(blade([(x * 0.082, y * 0.076, 0.60), (x * 0.150, y * 0.140, 0.45), (x * (0.185 + 0.02 * (i % 2)), y * 0.180, 0.26 - 0.05 * (i % 3))], [0.030, 0.052, 0.003], normal=(x, y, 0.3), thick=0.012, cup=-0.35), "moss" if i % 3 == 0 else "bark",
              ["Hips", "Skirt"], tint=lambda c, n: (0.86, 0.86, 0.86))

    for x, y, z, r, rz in ((0.125, -0.055, 0.60, 0.055, 60), (-0.115, -0.060, 0.505, 0.046, -60), (0.155, 0.05, 0.985, 0.048, 100), (-0.165, -0.02, 0.945, 0.054, -80), (-0.02, 0.115, 0.72, 0.050, 180)):
        c, n = s.nearest((x, y, z))
        c = c + n * r * 0.35
        m.add(lathe([(r * 0.30, -0.012), (r * 0.98, -0.006), (r, 0.004), (r * 0.72, 0.020), (r * 0.25, 0.029)], tuple(c), 10), "cap", ["Hips", "Chest"], ao=0.5)
    for x, y, z, r in ((0.10, 0.02, 1.105, 0.046), (-0.12, 0.03, 1.100, 0.050), (0.0, 0.085, 1.20, 0.050)):
        m.add(ball((x, y, z), (r * 1.3, r * 1.1, r * 0.55), seg=9, rings=6), "moss", ["Chest", "Head"], flat=True)
    m.build()

    # ------------------------------------------------------------ clips
    def pose(**k):
        return {a.replace("_", "."): v for a, v in k.items()}

    def sway(q, k=1.0):
        s_, c_ = math.sin(q) * k, math.cos(q) * k
        return pose(Hips=(0, 3 * s_, 0), Chest=(2 + 2 * c_, 3 * s_, 5 * s_), Head=(4 - 2 * c_, -5 * s_, -6 * s_), Core=dict(s=1 + 0.06 * c_),
                    UpperArm_L=(4 * c_, -5 + 4 * s_, 0), UpperArm_R=(-4 * c_, 5 + 4 * s_, 0), LowerArm_L=(-8 + 5 * s_, 0, 0), LowerArm_R=(-8 - 5 * s_, 0, 0))
    m.clip("SporeSpitter_Idle", {1 + 8 * i: sway(i * math.pi / 2) for i in range(5)})

    def glide(q):
        d = sway(q, 1.8)
        s_ = math.sin(q)
        d["Hips"] = dict(r=(9, 6 * s_, 9 * s_), l=(0, 0, 0.018 * math.cos(2 * q)))
        d["Skirt"] = (-5 + 5 * math.cos(2 * q), 0, -13 * s_)
        return d
    m.clip("SporeSpitter_Move", {1 + 5 * i: glide(i * math.pi / 2) for i in range(5)})
    charge = pose(Hips=(-7, 0, 0), Chest=(-19, 0, 0), Head=(-13, 0, 0), Core=dict(s=1.40, l=(0, -0.035, 0)),
                  UpperArm_L=(-14, -52, 0), UpperArm_R=(-14, 52, 0), LowerArm_L=(-28, -52, 0), LowerArm_R=(-28, 52, 0), Hand_L=(0, -26, 0), Hand_R=(0, 26, 0))
    charge2 = dict(charge, Core=dict(s=1.52, l=(0, -0.040, 0)))
    spit = pose(Hips=(9, 0, 0), Chest=(27, 0, 0), Head=(7, 0, 0), Core=dict(s=0.6), UpperArm_L=(48, -20, 0), UpperArm_R=(48, 20, 0), LowerArm_L=(12, 0, 0), LowerArm_R=(12, 0, 0))
    m.clip("SporeSpitter_Telegraph", {1: sway(0), 10: charge, 14: charge2, 18: charge})
    m.clip("SporeSpitter_Shoot", {1: charge2, 4: spit, 8: spit, 16: sway(0)})
    dead = pose(Hips=(56, 14, 0), Chest=(42, 10, 0), Head=(32, 0, 18), Core=dict(s=0.12), UpperArm_L=(-30, 12, 0), UpperArm_R=(-46, -10, 0), LowerArm_L=(-22, 0, 0), LowerArm_R=(-12, 0, 0))
    m.clip("SporeSpitter_Death", {1: sway(0), 5: pose(Chest=(-22, 0, 14), Head=(-26, 0, 0), Core=dict(s=1.3), UpperArm_L=(0, -40, 0), UpperArm_R=(0, 40, 0)), 14: dead, 18: dead})

    m.finish(stage=2.25, poses=[("SporeSpitter_Idle", 9, -45, 38), ("SporeSpitter_Telegraph", 14), ("SporeSpitter_Shoot", 5, -70, 12), ("SporeSpitter_Death", 18)])


main()
