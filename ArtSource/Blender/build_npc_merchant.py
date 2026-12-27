"""
NPC_Merchant: the friend who took the cafe selfie, now the travelling Merchant.

GDD and merchant/design.md: holds the camera artefact, carries the Item Box, runs the room 9 shop.
Modern clothes under Aldris travel gear. The camera hangs in the right hand and has its own bone.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from miscast_model_kit import *  # noqa: E402,F403
import miscast_anime as anime  # noqa: E402


ARM = anime.Limb([(0.095, 0.006, 1.398), (0.158, 0.004, 1.372), (0.215, 0.005, 1.327), (0.285, 0.008, 1.268), (0.352, 0.012, 1.188), (0.412, 0.002, 1.112), (0.474, -0.010, 1.034)],
                 [(0.044, 0.052), (0.054, 0.059), (0.055, 0.060), (0.052, 0.056), (0.050, 0.054), (0.052, 0.055), (0.052, 0.054)]) if HADES else None


def anime_jacket():
    """Straight field jacket over a slim build, with drape folds from the armpits, elbows and waist."""
    torso = tube([(0, 0.010, 0.86), (0, 0.010, 0.97), (0, 0.006, 1.12), (0, 0.000, 1.26), (0, 0.004, 1.37), (0, 0.010, 1.425), (0, 0.012, 1.455)],
                 [(0.206, 0.158), (0.188, 0.140), (0.163, 0.117), (0.170, 0.114), (0.150, 0.095), (0.108, 0.080), (0.068, 0.068)], seg=24, round_caps=False)
    r = ARM.ring
    f = [(r(0.52, -130, 40, 0.03), 0.012, 0.0065), (r(0.57, 60, -110, 0.03), 0.012, 0.0070), (r(0.63, -120, 50, -0.02), 0.011, 0.0055), (r(0.48, 60, -60, 0.05), 0.013, 0.0045),
         (r(0.76, -120, 70, 0.03), 0.011, 0.0060), (r(0.82, 100, -80, 0.03), 0.010, 0.0060), (r(0.76, 90, 230, 0.03), 0.011, 0.0055), (r(0.33, 150, 40, 0.06), 0.015, 0.0045),
         ([(0.196, -0.045, 1.315), (0.155, -0.090, 1.290), (0.110, -0.115, 1.280)], 0.013, 0.0060), ([(0.186, -0.055, 1.265), (0.150, -0.090, 1.225), (0.115, -0.110, 1.195)], 0.013, 0.0055),
         ([(0.190, 0.060, 1.310), (0.140, 0.095, 1.270), (0.080, 0.110, 1.255)], 0.014, 0.0060),
         ([(0.172, 0.000, 1.120), (0.140, -0.080, 1.095), (0.085, -0.110, 1.100)], 0.012, 0.0060), ([(0.170, -0.020, 1.080), (0.130, -0.095, 1.055), (0.075, -0.120, 1.050)], 0.012, 0.0050),
         ([(0.170, 0.050, 1.110), (0.110, 0.110, 1.090), (0.040, 0.120, 1.095)], 0.013, 0.0060), ([(0.195, 0.020, 0.900), (0.190, 0.040, 0.960), (0.175, 0.040, 1.040)], 0.015, 0.0050)]
    return anime.fold(fuse(torso + ARM.geo.both(), 0.0088, 4, 16000), f)


def scarf_folds(loop, r):
    """Soft pleats running along a scarf loop."""
    out = []
    for start, dz in ((1, 0.010), (3, -0.012), (5, -0.008), (9, 0.012)):
        pts = [V(loop[(start + i) % len(loop)]) for i in range(5)]
        out.append(([tuple(p + V((p.x, p.y, 0)).normalized() * r + V((0, 0, dz))) for p in pts], 0.010, 0.0050))
    return out


def main():
    m = Model("NPC_Merchant", anime=True)
    M = m.material
    M("jacket", "Mat_Merchant_OliveJacket", "#6B7048" if HADES else "#4A4B33")
    M("shirt", "Mat_Merchant_CreamShirt", "#E2D6BC" if HADES else "#B9AB8E")
    M("scarf", "Mat_Merchant_OchreScarf", "#D2943A" if HADES else "#A8742C")
    M("skin", "Mat_Merchant_Skin", "#EDBD98" if HADES else "#C48F6C")
    M("hair", "Mat_Merchant_ChestnutHair", "#7A4A30" if HADES else "#3E2820")
    M("sclera", "Mat_Merchant_EyeSclera", "#E4E8EC")
    M("ink", "Mat_Merchant_InkLine", "#17171B")
    M("trousers", "Mat_Merchant_Trousers", "#4A4E5E" if HADES else "#2C2D33")
    M("leather", "Mat_Merchant_Leather", "#7E5233" if HADES else "#5A3B27")
    M("sole", "Mat_Merchant_BootSole", "#1D1916")
    M("wood", "Mat_Merchant_ItemBoxWood", "#85603F" if HADES else "#6A4A30")
    M("brass", "Mat_Merchant_Brass", "#B98A3A", metallic=0.5, rough=0.4)
    M("camera", "Mat_Merchant_CameraBody", "#1E2127")
    M("silver", "Mat_Merchant_CameraSilver", "#AEB4B8", metallic=0.5, rough=0.35)
    M("glow", "Mat_Merchant_ArtifactGlow", "#59E3EE", glow=4)
    M("navy", "Mat_Merchant_NavyBedroll", "#34507C" if HADES else "#26364F")
    if HADES:
        M("iris", "Mat_Merchant_IrisTeal", "#25706A")
        M("irisglow", "Mat_Merchant_IrisTealLight", "#5CC4AC")
        M("mouth", "Mat_Merchant_MouthLine", "#8A4238")
        M("eyeshade", "Mat_Merchant_EyeShade", "#A9B0C8")
        M("jacketline", "Mat_Merchant_JacketInk", "#2C301F")
        M("trouserline", "Mat_Merchant_TrouserInk", "#24262F")
        M("bootline", "Mat_Merchant_BootInk", "#38210F")
    b = humanoid_bones()
    b["Camera.R"] = b.pop("Sword.R")
    b["Pack"] = ((0, 0.14, 1.02), (0, 0.18, 1.44), "Chest")
    m.heroic = True
    m.rig(b)

    torso = tube([(0, 0.010, 0.86), (0, 0.010, 0.97), (0, 0.004, 1.12), (0, -0.002, 1.27), (0, 0.004, 1.38), (0, 0.012, 1.455)],
                 [(0.206, 0.156), (0.186, 0.138), (0.166, 0.120), (0.184, 0.128), (0.164, 0.108), (0.080, 0.078)], seg=20, round_caps=False)
    arm = tube([(0.115, 0.006, 1.418), (0.186, 0.004, 1.392), (0.272, 0.008, 1.290), (0.350, 0.012, 1.192), (0.424, 0.0, 1.096), (0.474, -0.010, 1.034)],
               [(0.058, 0.066), (0.072, 0.076), (0.066, 0.070), (0.062, 0.066), (0.064, 0.067), (0.056, 0.058)])
    folds = join([tube([(0.315, -0.050, 1.225), (0.372, -0.054, 1.190), (0.402, -0.010, 1.172)], [0.004, 0.013, 0.004], seg=6),
                  tube([(0.325, -0.038, 1.165), (0.385, -0.058, 1.150), (0.425, -0.012, 1.130)], [0.004, 0.012, 0.004], seg=6)])
    jk = anime_jacket() if HADES else fuse(torso + (arm + folds).both(), 0.0105, 4, 5600)
    edge_x = (lambda z: 0.030 + 0.085 * max(0, (z - 1.12) / 0.33))
    pt, nr = V((0.030, 0, 1.12)), V((0.33, 0, -0.085)).normalized()
    front = (lambda c: c.y < -0.03 and abs(c.x) < 0.16)
    for s in (1, -1):
        jk = cut(jk, (s * pt.x, 0, pt.z), (s * nr.x, 0, nr.z), lambda c, s=s: front(c) and c.z > 1.09 and c.x * s > 0)
        jk = cut(jk, (s * 0.030, 0, 1), (1, 0, 0), lambda c, s=s: front(c) and c.z < 1.15 and c.x * s > 0)
    m.add(jk, lambda c, n: "shirt" if front(c) and abs(c.x) < edge_x(c.z) else "jacket",
          ["Hips", "Spine", "Chest", "UpperArm.L", "LowerArm.L", "UpperArm.R", "LowerArm.R"])
    sf = Surface(jk)
    if HADES:
        for s in (1, -1):
            sleeve = ["Chest", f"UpperArm.{'L' if s > 0 else 'R'}", f"LowerArm.{'L' if s > 0 else 'R'}"]
            for t, a0, a1 in ((0.555, 40, -90), (0.80, 80, -60)):
                anime.ink(m, sf, "jacketline", sleeve, [(s * x, y, z) for x, y, z in ARM.ring(t, a0, a1, 0.03)], 0.0020)
            for y in (-0.2, 0.2):                        # shoulder seam
                anime.ink(m, sf, "jacketline", sleeve, [tuple(sf.hit((s * x, y, z), (0, -y, 0))[0]) for x, z in ((0.146, 1.415), (0.150, 1.385), (0.152, 1.350), (0.150, 1.320))], 0.0017)
    for s in (1, -1):
        m.add(sf.line([(s * 0.034, -2, 0.875), (s * 0.034, -2, 1.12), (s * 0.075, -2, 1.27), (s * 0.108, -2, 1.40)], [0.010, 0.011, 0.019, 0.022], lift=0.002, sub=5, seg=6), "jacket", ["Hips", "Spine", "Chest"], tint=lambda c, n: (0.72, 0.72, 0.72))
        p, n = sf.hit((s * 0.108, -2, 0.985), (0, 1, 0))
        m.add(box(p + n * 0.006, (0.088, 0.026, 0.090), (0, 0, s * 34), 0.009), "jacket", ["Hips", "Spine"])
        m.add(box(p + n * 0.014 + V((0, 0, 0.034)), (0.094, 0.026, 0.034), (0, 0, s * 34), 0.008), "jacket", ["Hips", "Spine"], tint=lambda c, n: (0.78, 0.78, 0.78))
        m.add(sf.line([(s * 0.128, -2, 1.42), (s * 0.128, -2, 1.28), (s * 0.150, -2, 1.12)], [0.015, 0.015, 0.012], lift=0.006, sub=5, seg=6, flat=0.9), "leather", "Chest")
    m.mirror_add(tube([(0.448, -0.006, 1.070), (0.486, -0.014, 1.020)], [(0.064, 0.067), (0.060, 0.063)], seg=16, sub=2, round_caps=False), "jacket", "LowerArm.L", tint=lambda c, n: (0.70, 0.70, 0.70))
    m.mirror_add(tube([(0.470, -0.011, 1.040), (0.500, -0.017, 1.000)], [(0.043, 0.045), (0.034, 0.037)], seg=14, sub=2), "shirt", "LowerArm.L")
    if HADES:
        m.add(anime.hand(relaxed=True), "skin", "Hand.L")
        m.add(anime.hand(relaxed=False).mirrored(), "skin", "Hand.R")
    else:
        m.mirror_add(fist_left(0.96), "skin", "Hand.L")
    if HADES:
        anime.trousers(m, "trousers", "trouserline")
        anime.boots(m, "leather", "sole", "brass", "bootline")
        anime.face(m, brow=-0.3, smile=1.0, sharp=0.0)
        anime.hair(m, seed=23, part=-1, fluff=0.3, length=0.85)
    else:
        add_legs(m, "trousers")
        add_boots(m, "leather", "sole", "brass")
        add_face(m, "skin", "ink", "sclera", 0.94, stern=0.0)
        add_hair(m, "hair", seed=23, sweep=-0.5, length=0.9, spike=1.9, fringe=38)

    # Scarf: two loose loops and a tail blown to the side.
    for k, (z, r, w) in enumerate(((1.452, 0.098, 0.034), (1.418, 0.116, 0.036))):
        loop = [(r * math.sin(a), 0.004 - (r * 0.96) * math.cos(a), z - 0.024 * math.cos(a) + 0.010 * math.sin(2 * a + k)) for a in [i * math.pi / 6 for i in range(12)]]
        wrap = tube(loop, (0.026, w), seg=9, sub=2, closed=True)
        if HADES:
            wrap = anime.fold(fuse(wrap, 0.0075, 2, 5000), scarf_folds(loop, 0.024), both=False)
        m.add(wrap, "scarf", ["Chest", "Neck"])
    m.add(blade([(0.060, -0.125, 1.420), (0.090, -0.165, 1.330), (0.098, -0.160, 1.200), (0.120, -0.165, 1.085)], [0.028, 0.044, 0.050, 0.046], normal=(0, -1, 0), thick=0.018, cup=-0.2, wave=1.0), "scarf", "Chest")

    # Item Box: a brass-bound chest pack with a lit seal, bedroll above and trinkets on the sides.
    m.add(box((0, 0.265, 1.205), (0.340, 0.200, 0.400), bevel=0.018), "wood", "Pack")
    m.add(tube([(-0.166, 0.265, 1.400), (0.166, 0.265, 1.400)], [(0.100, 0.062), (0.100, 0.062)], seg=18, sub=2), "wood", "Pack", tint=lambda c, n: (0.85, 0.82, 0.8))
    for z in (1.045, 1.375):
        m.add(box((0, 0.265, z), (0.352, 0.212, 0.026), bevel=0.006), "brass", "Pack")
    for x in (-0.158, 0.158):
        for y in (0.176, 0.354):
            m.add(box((x, y, 1.205), (0.032, 0.032, 0.404), bevel=0.007), "brass", "Pack")
    m.add(tube([(0.052 * math.cos(a), 0.368, 1.215 + 0.052 * math.sin(a)) for a in [i * math.pi / 5 for i in range(10)]], 0.0085, seg=7, sub=2, closed=True), "brass", "Pack", ao=0.2)
    m.add(ball((0, 0.366, 1.215), (0.036, 0.010, 0.036), seg=12, rings=6), "glow", "Pack", ao=0)
    for a in range(4):
        d = rot_deg(0, 45 + a * 90, 0) @ V((0, 0, 1))
        m.add(tube([tuple(V((0, 0.367, 1.215)) + d * 0.060), tuple(V((0, 0.367, 1.215)) + d * 0.098)], [0.005, 0.0012], seg=6, sub=1), "glow", "Pack", ao=0)
    m.add(tube([(-0.235, 0.255, 1.530), (0.235, 0.255, 1.530)], 0.066, seg=16, sub=2), "navy", "Pack")
    for x in (-0.13, 0.13):
        m.add(tube([(x, 0.255 + 0.071 * math.cos(a), 1.530 + 0.071 * math.sin(a)) for a in [i * math.pi / 5 for i in range(10)]], (0.013, 0.006), seg=6, sub=2, closed=True, up=(1, 0, 0)), "leather", "Pack")
    scroll = tube([(-0.205, 0.285, 1.10), (-0.205, 0.285, 1.345)], 0.030, seg=12, sub=2)
    m.add(scroll, "shirt", "Pack")
    m.add(tube([(-0.205, 0.285, 1.205), (-0.205, 0.285, 1.235)], 0.034, seg=12, sub=1), "scarf", "Pack")
    m.add(tube([(0.200, 0.250, 1.33), (0.225, 0.250, 1.30), (0.225, 0.250, 1.245)], 0.005, seg=6), "brass", "Pack")
    m.add(lathe([(0.018, 0.0), (0.040, 0.012), (0.036, 0.075), (0.016, 0.092)], (0.225, 0.250, 1.145), 12), "brass", "Pack")
    m.add(ball((0.225, 0.250, 1.186), (0.0405, 0.0405, 0.024), seg=12, rings=6), "glow", "Pack", ao=0)

    # Camera artefact: lens faces the holder when the arm is raised for a selfie.
    c = V(GRIP_R) + V((0, -0.012, -0.012))
    m.add(box(c + V((0, -0.030, 0)), (0.070, 0.170, 0.098), bevel=0.012), "camera", "Camera.R", ao=0.3)
    m.add(box(c + V((0, -0.030, 0.053)), (0.066, 0.166, 0.026), bevel=0.008), "silver", "Camera.R", ao=0.2)
    m.add(box(c + V((0, -0.040, 0.076)), (0.050, 0.056, 0.030), bevel=0.008), "silver", "Camera.R", ao=0.2)
    lens = tube([(0, 0, 0), (0.052, 0, 0)], [0.041, 0.038], seg=18, sub=1, round_caps=False)
    m.add(lens.moved(c + V((0.030, -0.046, -0.004))), "silver", "Camera.R", ao=0.2)
    m.add(tube([(0.045, 0, 0), (0.058, 0, 0)], [0.031, 0.031], seg=16, sub=1, round_caps=False).moved(c + V((0.030, -0.046, -0.004))), "ink", "Camera.R", ao=0)
    m.add(ball(c + V((0.088, -0.046, -0.004)), (0.007, 0.021, 0.021), seg=12, rings=6), "glow", "Camera.R", ao=0)
    m.add(tube([tuple(c + V((0, 0.052, 0.030))), tuple(c + V((0.02, 0.085, -0.080))), tuple(c + V((0.01, 0.020, -0.170))), tuple(c + V((0, -0.070, -0.120))), tuple(c + V((0, -0.115, 0.010)))], (0.006, 0.010), seg=6), "leather", "Camera.R")
    m.build()

    def pose(**k):
        return {a.replace("_", "."): v for a, v in k.items()}
    st = pose(Hips=dict(l=(0.012, 0, -0.012), r=(0, 0, 6)), Spine=(3, 0, 0), Chest=(3, 0, -4), Head=(-2, 5, -4),
              UpperArm_L=(6, 23, 0), LowerArm_L=(-34, 0, -28), UpperArm_R=(-14, -20, 0), LowerArm_R=(-74, 0, 20), Camera_R=(30, 0, 0),
              UpperLeg_L=(-6, -3, 0), LowerLeg_L=(10, 0, 0), UpperLeg_R=(4, 5, 0), LowerLeg_R=(4, 0, 0), Foot_R=(-8, 0, 0), Foot_L=(-4, 0, 0))
    m.clip("Merchant_Idle", {1: st, 24: dict(st, Chest=(6, 0, -4), Head=(-5, 5, -2), UpperArm_L=(4, 19, 0)), 48: st})
    w1 = dict(st, **pose(UpperArm_L=(-26, -82, 0), LowerArm_L=(-10, -58, 0), Hand_L=(0, -10, 0), Head=(-4, -6, 6), Chest=(1, -3, 4)))
    w2 = dict(w1, **pose(LowerArm_L=(-10, -96, 0), Hand_L=(0, -26, 0)))
    m.clip("Merchant_WaveTalk", {1: st, 9: w1, 15: w2, 21: w1, 27: w2, 33: w1, 45: st})
    snap = dict(st, **pose(Hips=dict(l=(0.02, 0, -0.03), r=(0, 0, -14)), Chest=(-5, 6, -10), Head=(-10, 12, -4), UpperArm_R=(-84, 18, -18), LowerArm_R=(-22, 0, 8), Hand_R=(0, 0, -20), Camera_R=(96, 0, -52),
                           UpperArm_L=(-32, -44, 0), LowerArm_L=(-52, -72, 0)))
    m.clip("Merchant_SnapPhoto", {1: st, 12: snap, 24: snap, 27: dict(snap, Head=(-13, 14, -4)), 34: snap, 46: st})
    m.finish(stage=2.35, poses=[("Merchant_Idle", 1), ("Merchant_Idle", 1, -45, 38), ("Merchant_WaveTalk", 15), ("Merchant_SnapPhoto", 20)])


main()
