"""
Hero_Miscast + Weapon_KnightSword.

GDD: maroon torso and navy raglan sleeves (Kitsune fire / Koi water), glasses, jeans, and a plain
starting sword in a Western high-fantasy world. About 1.8 m tall.
Material and clip names are read by M2AssetAndSceneBuilder.cs; keep them.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from miscast_model_kit import *  # noqa: E402,F403
import miscast_anime as anime  # noqa: E402


def sword():
    """Point along +Z, guard at the origin."""
    steel, grip = Geo(), Geo()
    prof = [(0.0, 0.031, 0.0085), (0.10, 0.029, 0.0080), (0.42, 0.026, 0.0072), (0.66, 0.023, 0.0062), (0.77, 0.015, 0.0045), (0.835, 0.0008, 0.0008)]
    b = Geo()
    for z, w, t in prof:
        b.v += [V((w, 0, z)), V((w * 0.30, t, z)), V((0, t * 0.45, z)), V((-w * 0.30, t, z)),
                V((-w, 0, z)), V((-w * 0.30, -t, z)), V((0, -t * 0.45, z)), V((w * 0.30, -t, z))]
    for i in range(len(prof) - 1):
        b.f += [(i * 8 + k, i * 8 + (k + 1) % 8, (i + 1) * 8 + (k + 1) % 8, (i + 1) * 8 + k) for k in range(8)]
    b.f += [tuple(range(8)), tuple(range(len(b.v) - 8, len(b.v)))]
    guard = tube([(-0.115, 0, 0.040), (-0.085, 0, 0.012), (0, 0, 0.0), (0.085, 0, 0.012), (0.115, 0, 0.040)],
                 [(0.010, 0.010), (0.009, 0.010), (0.016, 0.017), (0.009, 0.010), (0.010, 0.010)], seg=10)
    steel = guard + ball((-0.118, 0, 0.046), 0.014, seg=10, rings=6).both() + lathe([(0.012, -0.172), (0.026, -0.180), (0.028, -0.196), (0.018, -0.210), (0.006, -0.216)], squash=(1, 0.75))
    turns = [(0.0165 + (0.0022 if i % 2 else 0), 0.0135 + (0.0022 if i % 2 else 0)) for i in range(14)]
    grip = tube([(0, 0, -0.172 + 0.166 * i / 13) for i in range(14)], turns, sub=1)
    return b, steel, grip


def raglan(sw):
    """Cut a clean colour edge along the raglan seam. Returns the mesh and its colour rule."""
    seam_p, seam_n = V((0.082, 0, 1.455)), V((0.245, 0, 0.088)).normalized()
    sw = cut(sw, seam_p, seam_n, lambda c: c.x > 0.02)
    sw = cut(sw, (-seam_p.x, 0, seam_p.z), (-seam_n.x, 0, seam_n.z), lambda c: c.x < -0.02)
    return sw, (lambda c, n: "navy" if (V((abs(c.x), 0, c.z)) - seam_p).dot(seam_n) > 0 else "maroon")


SLEEVED = ["Hips", "Spine", "Chest", "UpperArm.L", "LowerArm.L", "UpperArm.R", "LowerArm.R"]


def sweater(m, B):
    torso = tube([(0, 0.010, 0.955), (0, 0.010, 1.00), (0, 0.004, 1.12), (0, -0.004, 1.27), (0, 0.002, 1.38), (0, 0.010, 1.455)],
                 [(0.168, 0.118), (0.182, 0.130), (0.176, 0.124), (0.196, 0.132), (0.172, 0.108), (0.076, 0.074)], seg=20, round_caps=False)
    arm = tube([(0.115, 0.004, 1.418), (0.190, 0.004, 1.392), (0.272, 0.008, 1.290), (0.350, 0.012, 1.192), (0.424, 0.0, 1.096), (0.480, -0.012, 1.026)],
               slim([(0.058, 0.066), (0.072, 0.078), (0.065, 0.070), (0.060, 0.064), (0.060, 0.063), (0.050, 0.052)]))
    folds = Geo() if HD else join([                      # HD wrinkles come from the cloth itself
        tube([(0.315, -0.050, 1.225), (0.372, -0.052, 1.190), (0.402, -0.010, 1.172)], [0.004, 0.012, 0.004], seg=6),
        tube([(0.325, -0.038, 1.165), (0.385, -0.054, 1.150), (0.425, -0.012, 1.130)], [0.004, 0.011, 0.004], seg=6),
        tube([(0.150, -0.080, 1.255), (0.085, -0.128, 1.215), (0.015, -0.128, 1.205)], [0.004, 0.012, 0.003], seg=6),
        tube([(0.172, -0.050, 1.065), (0.110, -0.118, 1.035), (0.030, -0.128, 1.050)], [0.004, 0.013, 0.004], seg=6),
        tube([(0.165, 0.070, 1.255), (0.090, 0.122, 1.205), (0.020, 0.124, 1.225)], [0.004, 0.012, 0.004], seg=6),
    ])
    sw = fuse(torso + (arm + folds).both(), 0.0105, 4, 7000)
    sw, colour = raglan(sw)
    m.add(sw, colour, SLEEVED, **B)
    m.add(tube([(0, 0.010, 0.935), (0, 0.010, 0.985)], [(0.186, 0.134), (0.190, 0.138)], seg=26, sub=3, round_caps=False), "maroon", ["Hips", "Spine"],
          tint=lambda c, n: (0.72, 0.68, 0.70), **B)
    m.add(tube([(0.078 * math.sin(a), 0.010 - 0.076 * math.cos(a), 1.460 - 0.006 * math.cos(a)) for a in [k * math.pi / 6 for k in range(12)]],
               (0.014, 0.018), seg=8, sub=2, closed=True), "navy", ["Chest", "Neck"], **B)
    m.mirror_add(tube([(0.466, -0.010, 1.044), (0.500, -0.017, 1.002)], [(0.048, 0.050), (0.040, 0.043)], seg=16, sub=2), "navy", "LowerArm.L",
                 tint=lambda c, n: (0.74, 0.74, 0.78), **B)


def anime_sweater(m, B):
    """Loose knit over a slim build: it blouses over a ribbed hem and bunches at the elbows and cuffs."""
    torso = tube([(0, 0.010, 0.948), (0, 0.010, 0.972), (0, 0.009, 1.01), (0, 0.006, 1.12), (0, 0.000, 1.26), (0, 0.004, 1.37), (0, 0.010, 1.425), (0, 0.012, 1.455)],
                 [(0.160, 0.118), (0.174, 0.130), (0.177, 0.130), (0.160, 0.112), (0.166, 0.110), (0.148, 0.092), (0.108, 0.078), (0.060, 0.060)], seg=24, round_caps=False)
    arm = anime.Limb([(0.095, 0.006, 1.398), (0.158, 0.004, 1.372), (0.215, 0.005, 1.327), (0.285, 0.008, 1.268), (0.352, 0.012, 1.188), (0.412, 0.002, 1.112), (0.458, -0.008, 1.054), (0.486, -0.014, 1.019)],
                     [(0.044, 0.052), (0.053, 0.058), (0.052, 0.057), (0.048, 0.052), (0.045, 0.049), (0.047, 0.050), (0.046, 0.048), (0.033, 0.035)])
    g = fuse(torso + arm.geo.both(), 0.0086, 4, 16000)
    r = arm.ring
    f = [(r(0.52, -130, 40, 0.03), 0.011, 0.0060), (r(0.57, 60, -110, 0.03), 0.011, 0.0065), (r(0.63, -120, 50, -0.02), 0.010, 0.0050), (r(0.48, 60, -60, 0.05), 0.012, 0.0040),
         (r(0.80, -120, 70, 0.03), 0.010, 0.0055), (r(0.86, 100, -80, 0.03), 0.009, 0.0060), (r(0.79, 90, 230, 0.03), 0.010, 0.0050), (r(0.33, 150, 40, 0.06), 0.014, 0.0040),
         ([(0.196, -0.045, 1.315), (0.155, -0.090, 1.290), (0.100, -0.115, 1.285)], 0.013, 0.0060), ([(0.186, -0.055, 1.275), (0.150, -0.090, 1.240), (0.105, -0.110, 1.215)], 0.013, 0.0055),
         ([(0.190, 0.060, 1.310), (0.140, 0.095, 1.270), (0.080, 0.110, 1.255)], 0.014, 0.0055),
         ([(0.168, -0.030, 1.055), (0.135, -0.085, 1.030), (0.070, -0.115, 1.022)], 0.012, 0.0060), ([(0.172, 0.010, 1.095), (0.140, -0.070, 1.075), (0.095, -0.100, 1.080)], 0.012, 0.0045),
         ([(0.165, 0.050, 1.050), (0.110, 0.115, 1.025), (0.030, 0.130, 1.030)], 0.013, 0.0060), ([(0.020, -0.122, 1.000), (0.075, -0.118, 0.996), (0.120, -0.095, 1.004)], 0.010, 0.0050)]
    sw, colour = raglan(anime.fold(g, f))
    m.add(sw, colour, SLEEVED, ao=0.7, **B)
    sf = Surface(sw)
    for s in (1, -1):
        flip = (lambda pts: [(s * x, y, z) for x, y, z in pts])
        sleeve = ["Chest", f"UpperArm.{'L' if s > 0 else 'R'}", f"LowerArm.{'L' if s > 0 else 'R'}"]
        for y in (-0.2, 0.2):
            anime.ink(m, sf, "seam", SLEEVED, [tuple(sf.hit((s * x, y, z), (0, -y, 0))[0]) for x, z in ((0.088, 1.438), (0.103, 1.397), (0.119, 1.352), (0.133, 1.313))], 0.0017, **B)
        anime.ink(m, sf, "seam", sleeve, flip(r(0.555, 40, -90, 0.03)), 0.0020, **B)
        anime.ink(m, sf, "seam", sleeve, flip(r(0.845, 80, -60, 0.03)), 0.0020, **B)
        anime.ink(m, sf, "seam", ["Hips", "Spine", "Chest"], flip([(0.160, -0.045, 1.040), (0.130, -0.088, 1.020), (0.085, -0.110, 1.014)]), 0.0020, **B)
    m.add(anime.ribbed([(0, 0.010, 0.912), (0, 0.010, 0.922), (0, 0.010, 0.948), (0, 0.010, 0.966)], [(0.171, 0.129), (0.176, 0.133), (0.176, 0.133), (0.168, 0.126)], 34, 0.0018, sub=3, round_caps=False), "maroon", ["Hips", "Spine"],
          tint=lambda c, n: (0.74, 0.70, 0.72), ao=0.3, **B)
    m.add(tube([(0.063 * math.sin(a), 0.012 - 0.062 * math.cos(a), 1.458 - 0.008 * math.cos(a)) for a in [k * math.pi / 8 for k in range(16)]], (0.0085, 0.0150), seg=12, sub=3, closed=True, up=(0, 0, 1)),
          "navy", ["Chest", "Neck"], ao=0.3, **B)
    m.mirror_add(anime.ribbed([(0.474, -0.012, 1.034), (0.482, -0.013, 1.024), (0.501, -0.017, 1.000), (0.507, -0.018, 0.992)], [(0.034, 0.036), (0.036, 0.038), (0.031, 0.034), (0.027, 0.030)], 16, 0.0012, sub=3, round_caps=False), "navy", "LowerArm.L",
                 tint=lambda c, n: (0.76, 0.76, 0.80), ao=0.3, **B)


def main():
    m = Model("Hero_Miscast", anime=True)
    M = m.material
    M("maroon", "Mat_Hero_MaroonTorso", "#7C2831" if HADES else "#7E262B")
    M("navy", "Mat_Hero_NavySleeves", "#2E4672" if HADES else "#22324D")
    M("skin", "Mat_Hero_Skin", "#F0C3A2" if HADES else "#CA9675")
    M("hair", "Mat_Hero_DarkHair", "#262A3C" if HADES else "#181A20")
    M("frame", "Mat_Hero_GlassesFrame", "#121418")
    M("lens", "Mat_Hero_GlassesLens", "#8FB4CA", metallic=0.1, rough=0.3)
    M("sclera", "Mat_Hero_EyeSclera", "#E4E8EC")
    M("jeans", "Mat_Hero_Jeans", "#46597A" if HADES else "#283342")
    M("boots", "Mat_Hero_Boots", "#6B4A35" if HADES else "#3C2D24")
    M("sole", "Mat_Hero_BootSole", "#1A1715")
    M("steel", "Mat_Sword_Steel", "#C6D0DA", metallic=0.5, rough=0.35)
    M("grip", "Mat_Sword_Grip", "#2E241E")
    m.heroic = True
    b = humanoid_bones()
    if HADES:
        M("ink", "Mat_Hero_EyeInk", "#15131C")
        M("iris", "Mat_Hero_IrisAmber", "#8C4A22")
        M("irisglow", "Mat_Hero_IrisAmberLight", "#E39A45")
        M("mouth", "Mat_Hero_MouthLine", "#8A4238")
        M("eyeshade", "Mat_Hero_EyeShade", "#A9B0C8")
        M("seam", "Mat_Hero_SeamInk", "#1C1E33")
        M("denimline", "Mat_Hero_DenimInk", "#232D47")
        M("bootline", "Mat_Hero_BootInk", "#2C1B14")
        M("fire", "Mat_Hero_FoxfireGlow", "#FF7A22", glow=4)
        M("white", "Mat_Hero_SmearCoreGlow", "#FFE2B0", glow=4)
        b["Smear"] = ((0, 0, 1.12), (0, 0, 1.40), "Root")
    m.rig(b)
    B = dict(obj="Hero_Body")

    # Sweater: one skin, coloured along a clean diagonal raglan seam.
    if HADES:
        anime_sweater(m, B)
    else:
        sweater(m, B)
    if HADES:
        m.add(anime.hand(relaxed=True), "skin", "Hand.L", **B)
        m.add(anime.hand(relaxed=False).mirrored(), "skin", "Hand.R", **B)
    else:
        m.mirror_add(fist_left(), "skin", "Hand.L", **B)

    # Legs, boots, belt and scabbard.
    n0 = len(m.parts)
    if HADES:
        anime.trousers(m, "jeans", "denimline")
        anime.boots(m, "boots", "sole", "steel", "bootline")
        anime.glasses(m, anime.face(m, brow=0.55, sharp=0.6))
        anime.hair(m, seed=11, part=1)
    else:
        add_legs(m, "jeans")
        add_boots(m, "boots", "sole", "steel")
        add_face(m)
        add_hair(m, seed=11, sweep=0.55, spike=1.25, fringe=33)
    for p in m.parts[n0:]:
        p["obj"] = "Hero_Body"
    sash = [(0.182 * math.sin(a), 0.010 - 0.128 * math.cos(a), 0.892 + 0.025 * math.sin(a)) for a in [k * math.pi / 7 for k in range(14)]]
    m.add(tube(sash, (0.007, 0.019), seg=8, sub=2, closed=True, up=(0, 0, 1)), "boots", "Hips", **B)
    m.add(box((0.0, -0.124, 0.892), (0.046, 0.014, 0.042), bevel=0.005), "steel", "Hips", **B)
    m.add(box((-0.150, -0.066, 0.875), (0.070, 0.046, 0.080), (0, 0, -50), 0.014), "boots", "Hips", **B)
    m.add(tube([(0.205, -0.075, 0.965), (0.225, 0.16, 0.76), (0.245, 0.40, 0.55)], [(0.013, 0.033), (0.012, 0.030), (0.008, 0.018)], seg=10), "grip", "Hips", **B)
    m.add(tube([(0.203, -0.095, 0.982), (0.208, -0.050, 0.942)], [(0.016, 0.037), (0.016, 0.036)], seg=10, sub=2), "steel", "Hips", **B)
    m.add(tube([(0.244, 0.385, 0.563), (0.247, 0.425, 0.528)], [(0.011, 0.022), (0.006, 0.010)], seg=10, sub=2), "steel", "Hips", **B)

    # Rectangular glasses: thin rims, two glints instead of opaque lenses so the eyes stay readable.
    for s in () if HADES else (1, -1):
        cx, y, z = s * 0.044, -0.128, 1.602
        rim = [(cx + dx * 0.031, y + abs(cx + dx * 0.031) * 0.16, z + dz * 0.021) for dx, dz in ((-1, .55), (-.65, 1), (.65, 1), (1, .55), (1, -.5), (.6, -1), (-.6, -1), (-1, -.5))]
        m.add(tube(rim, 0.0031, seg=6, sub=2, closed=True), "frame", "Head", ao=0, **B)
        m.add(tube([(s * 0.075, y + 0.012, z + 0.010), (s * 0.104, -0.05, z + 0.010), (s * 0.110, 0.022, z + 0.004)], 0.003, seg=6), "frame", "Head", ao=0, **B)
        for dx, w in ((0.010, 0.0042), (0.019, 0.0018)):
            m.add(tube([(cx + dx - 0.009, y + 0.005, z - 0.013), (cx + dx + 0.004, y + 0.006, z + 0.014)], (w, 0.0008), seg=6, sub=1), "lens", "Head", ao=0, **B)
    if not HADES:
        m.add(tube([(-0.015, -0.126, 1.606), (0, -0.130, 1.610), (0.015, -0.126, 1.606)], 0.003, seg=6), "frame", "Head", ao=0, **B)

    # Sword, once in the hand and once as a separate pickup.
    to_hand = (lambda g: Geo([V((c.y, -(c.z + 0.085), c.x)) + V(GRIP_R) for c in g.v], g.f))
    for g, mat, flat in zip(sword(), ("steel", "steel", "grip"), (True, False, False)):
        m.add(to_hand(g), mat, "Sword.R", obj="Hero_EquippedSword", flat=flat, ao=0.3)
    if HADES:                                            # slash smear: a crescent larger than the sword
        for r0, r1, mat, dz in ((0.78, 1.34, "fire", 0.0), (0.98, 1.29, "white", 0.012)):
            m.add(crescent((0, -0.16, 1.20 + dz), r0, r1, -128, 62), mat, "Smear", obj="Hero_SlashSmear", ao=0)
    m.build()

    solo = Geo()
    me_parts = []
    for g, mat, flat in zip(sword(), ("steel", "steel", "grip"), (True, False, False)):
        me_parts.append(dict(g=g, mat=mat, w=None, obj="Weapon_KnightSword", tint=None, flat=flat, ao=0.0))
        solo = solo + g
    arm_obj, bones = m.arm, m.bones
    m.arm, m.bones = None, {}
    m._build_object("Weapon_KnightSword", me_parts, BVHTree.FromPolygons(solo.v, solo.f), 0.2, True)
    m.arm, m.bones = arm_obj, bones

    # ------------------------------------------------------------ clips
    guard = {
        "Hips": dict(l=(0, 0.0, -0.030), r=(2, 0, -14)), "Spine": (4, 0, 2), "Chest": (3, 0, 0), "Head": (-5, 0, 11),
        "UpperArm.R": (-6, -17, 0), "LowerArm.R": (-38, 0, 14), "Hand.R": (12, 0, 0), "Sword.R": (54, 0, -10),
        "UpperArm.L": (10, 19, 0), "LowerArm.L": (-32, 0, -10),
        "UpperLeg.L": (-17, -3, 0), "LowerLeg.L": (24, 0, 0), "Foot.L": (-9, 0, 0),
        "UpperLeg.R": (8, 5, 0), "LowerLeg.R": (15, 0, 0), "Foot.R": (-25, 0, 0),
    }

    def mix(base, **kw):
        d = dict(base)
        d.update({k.replace("_", "."): v for k, v in kw.items()})
        return d
    breath = mix(guard, Hips=dict(l=(0, 0, -0.040), r=(2, 0, -14)), Chest=(6, 0, 0), Head=(-7, 0, 11),
                 UpperArm_R=(-4, -14, 0), UpperArm_L=(12, 16, 0), LowerLeg_L=(27, 0, 0), UpperLeg_L=(-19, -3, 0), LowerLeg_R=(18, 0, 0), UpperLeg_R=(6, 5, 0))
    m.clip("Hero_Idle", {1: guard, 19: breath, 36: guard})

    def run(phase):
        s, c = math.sin(phase), math.cos(phase)
        def leg(q):
            swing = math.sin(q)
            lift = max(0.0, math.cos(q))
            return (-38 * swing - 8, 0, 0), (18 + 72 * lift, 0, 0), (-6 + 22 * max(0, -swing), 0, 0)
        ul, ll, fl = leg(phase)
        ur, lr, fr = leg(phase + math.pi)
        return {
            "Hips": dict(l=(0, 0, -0.045 + 0.035 * abs(c)), r=(10, 0, 9 * s)), "Spine": (9, 0, -6 * s), "Chest": (7, 0, -11 * s), "Head": (-19, 0, 8 * s),
            "UpperLeg.L": ul, "LowerLeg.L": ll, "Foot.L": fl, "UpperLeg.R": ur, "LowerLeg.R": lr, "Foot.R": fr,
            "UpperArm.L": (40 * s + 6, 22, 0), "LowerArm.L": (-68, 0, -12),
            "UpperArm.R": (-20 * s + 20, -14, 0), "LowerArm.R": (-34, 0, 10), "Sword.R": (88, 0, -14),
        }
    m.clip("Hero_Run", {1 + round(i * 2.5): run(i * math.pi / 4) for i in range(9)})

    wind = {
        "Hips": dict(l=(0, 0.05, -0.06), r=(0, 0, -26)), "Spine": (0, 0, -16), "Chest": (-4, 0, -24), "Head": (0, 0, 52),
        "UpperArm.R": (-58, 38, -34), "LowerArm.R": (-62, 0, -22), "Sword.R": (-46, 0, -34),
        "UpperArm.L": (-42, 10, 12), "LowerArm.L": (-40, 0, -20),
        "UpperLeg.L": (-26, 0, 0), "LowerLeg.L": (30, 0, 0), "UpperLeg.R": (20, 6, 0), "LowerLeg.R": (18, 0, 0),
    }
    hit = {
        "Hips": dict(l=(0, -0.10, -0.11), r=(6, 0, 22)), "Spine": (10, 0, 14), "Chest": (10, 0, 26), "Head": (-14, 0, -42),
        "UpperArm.R": (-78, -8, 22), "LowerArm.R": (-12, 0, 14), "Sword.R": (12, 0, 34),
        "UpperArm.L": (30, -14, 0), "LowerArm.L": (-34, 0, 0),
        "UpperLeg.L": (-48, 0, 0), "LowerLeg.L": (52, 0, 0), "Foot.L": (-8, 0, 0), "UpperLeg.R": (34, 4, 0), "LowerLeg.R": (16, 0, 0), "Foot.R": (-14, 0, 0),
    }
    follow = mix(hit, Chest=(12, 0, 40), Head=(-12, 0, -56), UpperArm_R=(-62, -30, 52), Sword_R=(24, 0, 66))
    if HADES:
        wind = mix(wind, Hips=dict(l=(0, 0.09, -0.10), r=(-4, 0, -40)), Chest=(-8, 0, -34), Head=(4, 0, 66), UpperArm_R=(-70, 46, -40), Sword_R=(-60, 0, -40),
                   UpperLeg_L=(-34, 0, 0), LowerLeg_L=(40, 0, 0))
        hit = mix(hit, Hips=dict(l=(0, -0.20, -0.17), r=(12, 0, 34)), Chest=(14, 0, 34), Head=(-18, 0, -58), UpperLeg_L=(-66, 0, 0), LowerLeg_L=(66, 0, 0), UpperLeg_R=(46, 4, 0), Sword_R=(84, 0, 10))
        follow = mix(hit, Chest=(16, 0, 54), Head=(-14, 0, -74), UpperArm_R=(-62, -30, 50), Sword_R=(84, 0, 50))
        arc = (lambda a, s: dict(l=(0, -0.12, -0.08), r=(0, 12, a), s=tuple(0.74 * x for x in s)))
        m.clip("Hero_Slash", {1: guard, 4: wind, 6: mix(hit, Smear=arc(-34, (1, 1, 1))), 7: mix(follow, Smear=arc(0, (1.05, 1.05, 1))), 8: mix(follow, Smear=arc(22, (1.08, 1.08, 0.6))),
                              9: follow, 12: follow, 18: guard})
    else:
        m.clip("Hero_Slash", {1: guard, 4: wind, 7: hit, 10: follow, 18: guard})

    dash = {
        "Hips": dict(l=(0, -0.06, -0.20), r=(34, 0, -10)), "Spine": (16, 0, 0), "Chest": (10, 0, 8), "Head": (-46, 0, 4),
        "UpperLeg.L": (-84, 0, 0), "LowerLeg.L": (78, 0, 0), "UpperLeg.R": (26, 0, 0), "LowerLeg.R": (26, 0, 0), "Foot.R": (30, 0, 0),
        "UpperArm.L": (52, -8, 0), "LowerArm.L": (-22, 0, 0), "UpperArm.R": (46, 6, 0), "LowerArm.R": (-14, 0, 0), "Sword.R": (100, 0, 0),
    }
    m.clip("Hero_Dash", {1: guard, 4: dash, 9: dash, 12: guard})

    m.finish(poses=[("Hero_Idle", 1), ("Hero_Idle", 1, -45, 38), ("Hero_Run", 3, -90, 8), ("Hero_Run", 11),
                    ("Hero_Slash", 7) if HADES else ("Hero_Slash", 4), ("Hero_Slash", 7), ("Hero_Slash", 10), ("Hero_Dash", 6, -75, 12)],
             extra=[("Weapon_KnightSword", ["Weapon_KnightSword"])], hide=("Weapon_KnightSword",))


main()
