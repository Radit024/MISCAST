"""Enemy_BlightedSentinel, Biome 1 bruiser: wide statue, shield to the front, column-drum maul."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sentinel_body import *  # noqa: E402,F403


def main():
    m = Model("Enemy_BlightedSentinel", 1.2)
    common_materials(m, "BlightedSentinel", "#B9B7A8", "#B9F03C")
    m.material("wood", "Mat_BlightedSentinel_Haft", "#4A3829")
    m.rig(bones(True, True))
    add_body(m)
    add_head(m)

    # Tower shield: a fallen elven door slab, leaf-pointed at the foot.
    sh = blade([(0.46, -0.440, 1.470), (0.46, -0.470, 1.330), (0.46, -0.480, 0.95), (0.46, -0.460, 0.55), (0.46, -0.425, 0.24)], [0.200, 0.300, 0.325, 0.255, 0.012], normal=(0, -1, 0), thick=0.075, cup=-0.26, cross=12, sub=5)
    chipped = box((0.80, -0.40, 1.33), (0.20, 0.5, 0.22), (0, 38, 0)) + box((0.175, -0.40, 0.70), (0.10, 0.5, 0.13), (0, -30, 0))
    sh = fuse(sh, 0.0145, 1, 3400, carve=chipped)
    m.add(sh, "marble", "Shield")
    s = Surface(sh)
    rim = [(0.46 + x, -3, z) for x, z in ((0, 1.440), (0.165, 1.410), (0.245, 1.270), (0.270, 0.950), (0.205, 0.560), (0.0, 0.300), (-0.205, 0.560), (-0.270, 0.950), (-0.245, 1.270), (-0.165, 1.410), (0, 1.440))]
    m.add(s.line(rim, 0.015, lift=0.002, sub=4, seg=6), "gold", "Shield", ao=0)
    m.add(s.line([(0.46, -3, 1.28), (0.46, -3, 0.95), (0.46, -3, 0.46)], [0.008, 0.021, 0.004], lift=0.002, sub=6), "gold", "Shield", ao=0)
    for sx in (1, -1):
        for k in range(4):
            z = 0.66 + k * 0.145
            w = 0.155 + 0.02 * math.sin(k * 1.2)
            m.add(s.line([(0.46, -3, z), (0.46 + sx * w * 0.6, -3, z + 0.075), (0.46 + sx * w, -3, z + 0.165)], [0.012, 0.012, 0.002], lift=0.002), "gold", "Shield", ao=0)
    for i, (x, z, h, l) in enumerate(((0.62, 1.32, 190, 0.42), (0.27, 0.80, 60, 0.30), (0.56, 0.62, 10, 0.24))):
        m.add(crack_web(s, (x, -3, z), h, l, seed=40 + i, width=0.008), "ink", "Shield", ao=0)
    creeper = [(0.30, -3, 0.50), (0.26, -3, 0.72), (0.36, -3, 0.90), (0.30, -3, 1.08), (0.42, -3, 1.22), (0.36, -3, 1.36)]
    m.add(s.line(creeper, [0.020, 0.019, 0.016, 0.014, 0.011, 0.004], lift=0.006, sub=5, seg=6, flat=0.9), "vine", "Shield")
    for k, (x, _y, z) in enumerate(creeper[1:]):
        p, n = s.hit((x, -3, z), (0, 1, 0))
        a = 1 if k % 2 else -1
        m.add(blade([tuple(p + n * 0.016), tuple(p + n * 0.045 + V((a * 0.050, 0, 0.030))), tuple(p + n * 0.030 + V((a * 0.105, 0, 0.020)))], [0.010, 0.030, 0.002], normal=tuple(n), thick=0.008, cup=0.3, sub=3), "leaf", "Shield")
    m.add(tube([(0.52, -0.24, 0.90), (0.50, -0.38, 0.96), (0.48, -0.43, 0.99)], [0.034, 0.030, 0.040], seg=8), "vine", "Shield")

    # Maul: a fluted column drum on a bark haft.
    m.add(tube([(-0.52, 0.16, 0.88), (-0.52, -0.25, 0.882), (-0.515, -0.60, 0.875), (-0.52, -1.02, 0.88)], [0.026, 0.028, 0.030, 0.034], seg=8), "wood", "Weapon")
    drum = Geo()
    for k in range(12):
        a = k * math.pi / 6
        drum = drum + tube([(math.cos(a) * 0.108, math.sin(a) * 0.108, z) for z in (-0.17, 0.17)], 0.036, seg=8, sub=1)
    drum = drum + tube([(0, 0, -0.18), (0, 0, 0.18)], 0.112, seg=16, sub=1) + lathe([(0.150, -0.215), (0.168, -0.195), (0.150, -0.160)]) + lathe([(0.150, 0.160), (0.168, 0.195), (0.150, 0.215)])
    drum = fuse(drum, 0.0125, 1, 2300, carve=box((0.15, 0.08, 0.22), (0.16, 0.20, 0.12), (20, 30, 10)))
    drum = drum.moved((-0.52, -0.86, 0.88))
    m.add(drum, "marble", "Weapon")
    m.add(crack_web(Surface(drum), (-0.50, -3, 1.00), 175, 0.26, seed=52), "ink", "Weapon", ao=0)
    for z, ph in ((0.80, 0), (0.95, 1.5)):
        loop = [(-0.52 + 0.152 * math.cos(a), -0.86 + 0.152 * math.sin(a), z + 0.030 * math.sin(a + ph)) for a in [k * math.pi / 5 for k in range(10)]]
        m.add(tube(loop, 0.016, seg=6, sub=2, closed=True), "vine", "Weapon")
    m.build()

    stance = pose(Hips=dict(l=(0, 0, -0.035), r=(3, 0, -9)), Chest=(9, 0, -5), Head=(-9, 0, 12), Jaw=(6, 0, 0),
                  UpperArm_L=(-12, 6, 16), LowerArm_L=(-10, 0, 10), UpperArm_R=(18, 12, 0), LowerArm_R=(-28, 0, 0), Weapon=(48, 0, 12),
                  UpperLeg_L=(-15, -6, 0), LowerLeg_L=(20, 0, 0), UpperLeg_R=(7, 7, 0), LowerLeg_R=(13, 0, 0), Foot_L=(-7, 0, 0), Foot_R=(-22, 0, 0))
    breathe = dict(stance, Chest=(12, 0, -5), Jaw=(17, 0, 0), Head=(-12, 0, 12))
    m.clip("BlightedSentinel_Idle", {1: stance, 21: breathe, 41: stance})
    m.clip("BlightedSentinel_Walk", {1 + 4 * i: step(i * math.pi / 4, stance) for i in range(9)})
    raised = pose(Hips=dict(l=(0, 0.08, -0.04), r=(-7, 0, -20)), Chest=(-20, 0, -22), Head=(2, 0, 34), Jaw=(40, 0, 0),
                  UpperArm_L=(-26, 4, 24), LowerArm_L=(-14, 0, 10), UpperArm_R=(-148, 20, 0), LowerArm_R=(-30, 0, 0), Weapon=(-34, 0, 0),
                  UpperLeg_L=(-28, 0, 0), LowerLeg_L=(26, 0, 0), UpperLeg_R=(16, 6, 0), LowerLeg_R=(18, 0, 0), Foot_R=(-24, 0, 0))
    hold = dict(raised, Chest=(-24, 0, -24), Jaw=(48, 0, 0))
    down = pose(Hips=dict(l=(0, -0.16, -0.17), r=(16, 0, 14)), Chest=(34, 0, 12), Head=(-36, 0, -16), Jaw=(24, 0, 0),
                UpperArm_L=(24, -20, 0), LowerArm_L=(-10, 0, 0), UpperArm_R=(-74, -8, 8), LowerArm_R=(-4, 0, 0), Weapon=(48, 0, 6),
                UpperLeg_L=(-66, -4, 0), LowerLeg_L=(62, 0, 0), Foot_L=(-12, 0, 0), UpperLeg_R=(26, 6, 0), LowerLeg_R=(20, 0, 0), Foot_R=(-30, 0, 0))
    m.clip("BlightedSentinel_Telegraph", {1: stance, 14: raised, 26: hold})
    m.clip("BlightedSentinel_Slam", {1: hold, 5: down, 14: down, 26: stance})
    m.clip("BlightedSentinel_Stagger", {1: stance, 5: pose(Hips=dict(l=(0, 0.12, -0.05), r=(-13, 0, 10)), Chest=(-22, 0, 16), Head=(-18, 0, -14), Jaw=(36, 0, 0), UpperArm_L=(10, -36, 0), UpperArm_R=(10, 34, 0), Weapon=(66, 0, 0), UpperLeg_L=(-20, 0, 0), LowerLeg_L=(26, 0, 0), UpperLeg_R=(20, 0, 0), LowerLeg_R=(8, 0, 0)), 16: stance})
    kneel = pose(Hips=dict(l=(0, 0.02, -0.43), r=(8, 0, 0)), Chest=(30, 0, 0), Head=(30, 0, 0), UpperArm_L=(-14, -16, 0), UpperArm_R=(4, 16, 0), Weapon=(20, 0, 30),
                 UpperLeg_L=(-52, -8, 0), LowerLeg_L=(116, 0, 0), UpperLeg_R=(-46, 8, 0), LowerLeg_R=(112, 0, 0), Foot_L=(20, 0, 0), Foot_R=(20, 0, 0))
    prone = pose(Hips=dict(l=(0, -0.30, -0.70), r=(80, 0, 8)), Chest=(6, 0, 6), Head=(-16, 0, 40), Jaw=(30, 0, 0), UpperArm_L=(-80, -40, 0), UpperArm_R=(-100, 40, 0), Weapon=(-60, 0, 0), LowerArm_L=(-6, 0, 0),
                 UpperLeg_L=(4, -8, 0), UpperLeg_R=(-4, 8, 0), LowerLeg_L=(8, 0, 0), LowerLeg_R=(14, 0, 0), Foot_L=(50, 0, 0), Foot_R=(50, 0, 0))
    m.clip("BlightedSentinel_Death", {1: stance, 9: kneel, 14: kneel, 22: prone, 26: prone})
    m.finish(stage=2.85, poses=[("BlightedSentinel_Idle", 1), ("BlightedSentinel_Idle", 1, -45, 38), ("BlightedSentinel_Telegraph", 26), ("BlightedSentinel_Slam", 6)])


main()
