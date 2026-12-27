"""
MidBoss_ElderSentinel, "Penjaga Akar Kuno": elite variant of the Blighted Sentinel (room 5).

Same statue, further gone: 1.27x size, root antlers, a mantle of roots, a wider trap lit amber,
one arm overgrown into a root club and a root halberd in the other hand.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sentinel_body import *  # noqa: E402,F403


def main():
    m = Model("MidBoss_ElderSentinel", 1.5)
    m.grow = 1.27
    common_materials(m, "ElderSentinel", "#9C9A86", "#FFB238", gold="#A37A34")
    m.material("bark", "Mat_ElderSentinel_AncientRoot", "#4B392B")
    m.material("pale", "Mat_ElderSentinel_PaleRoot", "#7E684C")
    m.rig(bones(True, False))
    add_body(m)
    add_head(m, gape=1.16, crest=False)

    # Root antlers: the silhouette that separates the mid-boss from its lesser kin.
    for sx in (1, -1):
        beam = [(sx * 0.070, -0.135, 1.950), (sx * 0.185, -0.075, 2.060), (sx * 0.330, -0.055, 2.130), (sx * 0.430, -0.090, 2.270), (sx * 0.420, -0.150, 2.420)]
        ant = tube(beam, [0.044, 0.038, 0.032, 0.022, 0.004], seg=8)
        for p, q, r in (((sx * 0.170, -0.085, 2.050), (sx * 0.165, -0.160, 2.170), (sx * 0.200, -0.215, 2.260)), ((sx * 0.300, -0.060, 2.120), (sx * 0.275, -0.050, 2.260), (sx * 0.300, -0.090, 2.375)),
                        ((sx * 0.370, -0.065, 2.170), (sx * 0.500, -0.030, 2.215), (sx * 0.590, -0.060, 2.310)), ((sx * 0.230, -0.065, 2.085), (sx * 0.300, 0.040, 2.150), (sx * 0.330, 0.100, 2.260))):
            ant = ant + tube([p, q, r], [0.028, 0.019, 0.003], seg=7)
        m.add(fuse(ant, 0.0105, 1, 1300), "bark", "Head")
        for x, y, z in ((0.430, -0.105, 2.275), (0.270, -0.050, 2.270), (0.510, -0.030, 2.230)):
            m.add(ball((sx * x, y, z), 0.019, seg=8, rings=6), "glow", "Head", ao=0)
        for k, (x, y, z) in enumerate(((0.385, -0.070, 2.190), (0.215, -0.066, 2.085), (0.470, -0.036, 2.205))):
            m.add(blade([(sx * x, y, z), (sx * (x + 0.02), y - 0.02, z - 0.10), (sx * (x + 0.01), y - 0.01, z - 0.20 - 0.03 * k)], [0.008, 0.026, 0.002], thick=0.007, cup=0.3, sub=3), "moss", "Head")

    # Mantle: roots burst from the back and grip the pauldrons.
    for i in range(9):
        a = -1 + i / 4
        x0 = a * 0.17
        h = 0.36 - 0.15 * abs(a)
        m.add(tube([(x0, 0.14, 1.36), (x0 * 1.5, 0.25, 1.62), (x0 * 2.1, 0.27, 1.76 + h * 0.4), (x0 * 2.6, 0.20, 1.76 + h)], [0.052, 0.050, 0.031, 0.004], seg=7), "bark" if i % 2 else "pale", "Chest")
    for sx in (1, -1):
        for k in range(3):
            m.add(tube([(sx * 0.10, 0.21, 1.58 - k * 0.06), (sx * 0.32, 0.19, 1.735 - k * 0.09), (sx * 0.52, 0.05, 1.70 - k * 0.07), (sx * 0.545, -0.12, 1.57 - k * 0.05)], [0.036, 0.031, 0.026, 0.006], seg=7), "bark", ["Chest", "UpperArm.L" if sx > 0 else "UpperArm.R"])
    hang = ["Chest", "Hips"]
    for i in range(7):
        a = math.radians(125 + i * 18.3)
        x, y = math.sin(a), -math.cos(a)
        m.add(tube([(x * 0.22, y * 0.17, 1.50), (x * 0.32, y * 0.28, 1.16), (x * 0.30, y * 0.31, 0.82), (x * 0.36, y * 0.36, 0.42 + 0.10 * (i % 3))], [0.030, 0.027, 0.020, 0.003], seg=6), "pale" if i % 3 == 0 else "bark", hang)

    # Amber heart burning through the broken cuirass.
    m.add(ball((0.215, -0.155, 1.305), (0.072, 0.066, 0.076), seg=12, rings=8), "glow", "Chest", ao=0)
    for a in (-50, -10, 30, 75):
        d = rot_deg(0, a, 0) @ V((0, 0, 1))
        c = V((0.215, -0.200, 1.305))
        m.add(tube([tuple(c + d * 0.098), tuple(c + d * 0.060 + V((0, -0.026, 0))), tuple(c + d * 0.012 + V((0, -0.036, 0)))], [0.018, 0.013, 0.003], seg=6), "bark", "Chest")

    # Left arm: a root club that swallows the gauntlet and trails to the knee.
    club = tube([(0.525, 0.02, 1.22), (0.545, -0.10, 1.06), (0.560, -0.22, 0.90), (0.575, -0.30, 0.72)], [0.100, 0.125, 0.165, 0.130], seg=14)
    for i in range(6):
        ph = i * math.pi / 3
        club = club + tube([(0.53 + math.cos(ph + k * 0.7) * (0.095 + 0.022 * k), 0.0 - k * 0.075 + math.sin(ph + k * 0.7) * (0.085 + 0.02 * k), 1.20 - k * 0.105) for k in range(5)], [0.030, 0.034, 0.038, 0.036, 0.020], seg=7, sub=3)
    m.add(fuse(club, 0.0145, 1, 3000), "bark", "LowerArm.L")
    for i in range(5):
        a = math.radians(-70 + i * 58)
        d = V((math.sin(a), -math.cos(a) * 0.8, 0))
        e = V((0.575, -0.31, 0.70))
        m.add(tube([tuple(e + d * 0.075), tuple(e + d * 0.150 + V((0, 0, -0.10))), tuple(e + d * 0.080 + V((0, -0.02, -0.255)))], [0.046, 0.034, 0.004], seg=7), "pale" if i % 2 else "bark", "Hand.L")

    # Root halberd: grown, not forged; an old marble blade held in the fork.
    m.add(tube([(-0.52, 0.62, 0.86), (-0.51, 0.20, 0.89), (-0.53, -0.25, 0.88), (-0.51, -0.80, 0.895), (-0.52, -1.24, 0.88)], [0.018, 0.032, 0.029, 0.034, 0.040], seg=8, sub=5), "bark", "Weapon")
    edge = slab([(-0.05, 0.075), (0.10, 0.10), (0.30, 0.235), (0.335, 0.33), (0.115, 0.375), (-0.13, 0.36), (-0.30, 0.255), (-0.20, 0.205), (-0.16, 0.085)], 0.052, bevel=0.018)
    edge = Geo([V((-0.52 + c.y, -1.04 - c.x, 0.88 - c.z)) for c in edge.v], edge.f)
    m.add(edge, "marble", "Weapon", flat=True)
    m.add(crack_web(Surface(edge), (-3, -1.02, 0.55), 20, 0.24, seed=61, direction=(1, 0, 0), axes=(1, 2)), "ink", "Weapon", ao=0)
    m.add(tube([(-0.52, -1.10, 0.90), (-0.52, -1.16, 1.02), (-0.52, -1.10, 1.17)], [0.040, 0.030, 0.003], seg=7), "pale", "Weapon")
    m.add(tube([(-0.52, -1.18, 0.88), (-0.52, -1.38, 0.88), (-0.52, -1.60, 0.90)], [0.038, 0.026, 0.002], seg=7), "pale", "Weapon")
    for y0, ph in ((-0.90, 0), (-1.00, 1), (-1.10, 2.2)):
        loop = [(-0.52 + 0.052 * math.cos(a), y0 + 0.030 * math.sin(a + ph), 0.86 + 0.085 * math.sin(a)) for a in [k * math.pi / 4 for k in range(8)]]
        m.add(tube(loop, 0.017, seg=6, sub=2, closed=True, up=(0, 1, 0)), "bark", "Weapon")
    m.build()

    stance = pose(Hips=dict(l=(0, 0, -0.06), r=(5, 0, -8)), Chest=(15, 0, -4), Head=(-17, 0, 10), Jaw=(8, 0, 0),
                  UpperArm_L=(-6, -14, 0), LowerArm_L=(2, 0, 0), UpperArm_R=(-8, 14, 0), LowerArm_R=(-22, 0, 0), Weapon=(-62, -17, 0),
                  UpperLeg_L=(-20, -8, 0), LowerLeg_L=(28, 0, 0), Foot_L=(-10, 0, 0), UpperLeg_R=(8, 9, 0), LowerLeg_R=(16, 0, 0), Foot_R=(-26, 0, 0))
    m.clip("ElderSentinel_Idle", {1: stance, 25: dict(stance, Chest=(19, 0, -4), Head=(-21, 0, 10), Jaw=(22, 0, 0), UpperArm_L=(-9, -18, 0)), 49: stance})
    m.clip("ElderSentinel_Walk", {1 + 5 * i: step(i * math.pi / 4, stance, stride=24, arms=10) for i in range(9)})
    up = pose(Hips=dict(l=(0, 0.10, -0.05), r=(-9, 0, 14)), Chest=(-22, 0, 18), Head=(0, 0, -24), Jaw=(46, 0, 0),
              UpperArm_L=(-158, -14, 0), LowerArm_L=(-22, 0, 0), UpperArm_R=(26, 28, 0), LowerArm_R=(-24, 0, 0), Weapon=(-30, 0, 0),
              UpperLeg_L=(18, -6, 0), LowerLeg_L=(16, 0, 0), Foot_L=(-24, 0, 0), UpperLeg_R=(-30, 6, 0), LowerLeg_R=(30, 0, 0))
    hold = dict(up, Chest=(-27, 0, 20), Jaw=(54, 0, 0))
    slam = pose(Hips=dict(l=(0, -0.18, -0.22), r=(20, 0, -14)), Chest=(42, 0, -14), Head=(-46, 0, 20), Jaw=(30, 0, 0),
                UpperArm_L=(-66, 6, 0), LowerArm_L=(12, 0, 0), UpperArm_R=(40, 30, 0), LowerArm_R=(-20, 0, 0), Weapon=(-20, 0, 0),
                UpperLeg_R=(-72, 6, 0), LowerLeg_R=(70, 0, 0), Foot_R=(-14, 0, 0), UpperLeg_L=(28, -6, 0), LowerLeg_L=(22, 0, 0), Foot_L=(-32, 0, 0))
    m.clip("ElderSentinel_TelegraphSlam", {1: stance, 15: up, 28: hold})
    m.clip("ElderSentinel_Slam", {1: hold, 5: slam, 16: slam, 30: stance})
    plant = pose(Hips=dict(l=(0, 0.02, -0.02), r=(-4, 0, 0)), Chest=(-13, 0, 0), Head=(-6, 0, 0), Jaw=(50, 0, 0), UpperArm_L=(-22, -58, 0), UpperArm_R=(-100, 34, 0), LowerArm_R=(-26, 0, 0), Weapon=(20, -24, 0),
                 UpperLeg_L=(-14, -8, 0), LowerLeg_L=(18, 0, 0), UpperLeg_R=(6, 9, 0), LowerLeg_R=(12, 0, 0))
    strike = pose(Hips=dict(l=(0, -0.05, -0.20), r=(8, 0, 0)), Chest=(24, 0, 0), Head=(-28, 0, 0), Jaw=(36, 0, 0), UpperArm_L=(-40, -30, 0), UpperArm_R=(-62, 6, 0), LowerArm_R=(-6, 0, 0), Weapon=(92, 0, 0),
                  UpperLeg_L=(-52, -10, 0), LowerLeg_L=(60, 0, 0), UpperLeg_R=(-22, 12, 0), LowerLeg_R=(52, 0, 0), Foot_R=(-30, 0, 0))
    m.clip("ElderSentinel_RootWave", {1: stance, 13: plant, 20: plant, 24: strike, 36: strike, 48: stance})
    kneel = pose(Hips=dict(l=(0, 0.02, -0.43), r=(8, 0, 0)), Chest=(26, 0, 0), Head=(16, 0, 0), UpperArm_L=(-20, -10, 0), UpperArm_R=(-10, 14, 0), Weapon=(6, 0, 20),
                 UpperLeg_L=(-52, -8, 0), LowerLeg_L=(116, 0, 0), UpperLeg_R=(-46, 8, 0), LowerLeg_R=(112, 0, 0), Foot_L=(20, 0, 0), Foot_R=(20, 0, 0))
    m.clip("ElderSentinel_Death", {1: stance, 12: kneel, 20: dict(kneel, Chest=(26, 0, 0), Head=(-20, 0, 0), Jaw=(50, 0, 0)), 34: dict(kneel, Chest=(40, 0, 0), Head=(12, 0, 0), Hips=dict(l=(0, -0.02, -0.46), r=(14, 0, 0))), 40: dict(kneel, Chest=(40, 0, 0), Head=(12, 0, 0), Hips=dict(l=(0, -0.02, -0.46), r=(14, 0, 0)))})
    m.finish(stage=3.6, poses=[("ElderSentinel_Idle", 1), ("ElderSentinel_Idle", 1, -45, 38), ("ElderSentinel_TelegraphSlam", 28), ("ElderSentinel_Slam", 6), ("ElderSentinel_RootWave", 18), ("ElderSentinel_RootWave", 26), ("ElderSentinel_Walk", 11, -70, 12), ("ElderSentinel_Death", 38)])


main()
