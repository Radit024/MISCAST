"""
Shared marble-statue body for Enemy_BlightedSentinel and its elite variant MidBoss_ElderSentinel.

enemies/design.md: a marble elf statue whose lower face has become a carnivorous plant. The broken
marble plates float on a body of dark vines; the flytrap jaw is the focal point.
"""

from miscast_model_kit import *  # noqa: F403

TORSO = ["Hips", "Chest"]


def bones(weapon, shield):
    b = {
        "Root": ((0, 0, 0), (0, 0, 0.25), None),
        "Hips": ((0, 0.02, 0.92), (0, 0.02, 1.18), "Root"),
        "Chest": ((0, 0.02, 1.18), (0, -0.03, 1.62), "Hips"),
        "Head": ((0, -0.05, 1.62), (0, -0.20, 1.92), "Chest"),
        "Jaw": ((0, -0.12, 1.70), (0, -0.46, 1.64), "Head"),
    }
    for t, s in (("L", 1), ("R", -1)):
        b[f"UpperArm.{t}"] = ((s * 0.36, 0.01, 1.54), (s * 0.52, 0.03, 1.21), "Chest")
        b[f"LowerArm.{t}"] = ((s * 0.52, 0.03, 1.21), (s * 0.52, -0.20, 0.96), f"UpperArm.{t}")
        b[f"Hand.{t}"] = ((s * 0.52, -0.20, 0.96), (s * 0.52, -0.28, 0.87), f"LowerArm.{t}")
        b[f"UpperLeg.{t}"] = ((s * 0.16, 0.01, 0.92), (s * 0.21, -0.03, 0.51), "Hips")
        b[f"LowerLeg.{t}"] = ((s * 0.21, -0.03, 0.51), (s * 0.23, 0.04, 0.11), f"UpperLeg.{t}")
        b[f"Foot.{t}"] = ((s * 0.23, 0.04, 0.11), (s * 0.25, -0.18, 0.03), f"LowerLeg.{t}")
    b["Weapon"] = ((-0.52, -0.27, 0.88), (-0.52, -0.95, 0.88), "Hand.R")
    if shield:
        b["Shield"] = ((0.52, -0.20, 0.96), (0.50, -0.42, 0.96), "LowerArm.L")
    return b


def add_body(m, left_plates=True):
    # Vines carry the pose; they show at every joint.
    v = tube([(0, 0.03, 0.88), (0, 0.03, 1.15), (0, 0.02, 1.40), (0, -0.02, 1.60), (0, -0.10, 1.74)],
             [(0.17, 0.13), (0.13, 0.11), (0.22, 0.15), (0.12, 0.11), (0.095, 0.095)], seg=14)
    limb = tube([(0.24, 0.01, 1.55), (0.38, 0.01, 1.52), (0.46, 0.03, 1.36), (0.52, 0.03, 1.21), (0.525, -0.09, 1.08), (0.52, -0.20, 0.96)], [0.085, 0.088, 0.076, 0.068, 0.062, 0.048])
    leg = tube([(0.12, 0.01, 0.94), (0.18, -0.01, 0.74), (0.21, -0.03, 0.51), (0.225, 0.03, 0.30), (0.23, 0.04, 0.10)], [0.110, 0.092, 0.072, 0.066, 0.056])
    m.add(fuse(v + (limb + leg).both(), 0.018, 3, 2600), "vine",
          TORSO + ["Head"] + [f"{n}.{t}" for t in "LR" for n in ("UpperArm", "LowerArm", "UpperLeg", "LowerLeg")])
    rnd = random.Random(2)
    for i in range(7):                                  # loose tendrils over the waist
        a = i * 0.9 + 0.4
        pts = [(math.sin(a + k * 0.55) * (0.155 + 0.012 * (k % 2)), 0.03 - math.cos(a + k * 0.55) * 0.135, 0.93 + k * 0.066) for k in range(6)]
        m.add(tube(pts, [0.020, 0.018, 0.020, 0.017, 0.018, 0.008], seg=6, sub=2), "vine" if i % 2 else "leaf", TORSO)

    # Cuirass: carved elf plate, broken open over the ribs.
    chest = join([
        ball((0, -0.005, 1.44), (0.330, 0.215, 0.215)),
        ball((0.125, -0.120, 1.455), (0.150, 0.105, 0.115), (0, 0, 14)).both(),
        ball((0, 0.10, 1.47), (0.26, 0.14, 0.18)),
        tube([(0, -0.215, 1.33), (0, -0.236, 1.45), (0, -0.190, 1.60)], [0.020, 0.030, 0.018], seg=8),
        tube([(0.20 * math.sin(a), -0.02 - 0.17 * math.cos(a), 1.615 + 0.02 * math.cos(2 * a)) for a in [k * math.pi / 5 for k in range(10)]], 0.036, seg=8, closed=True, sub=2),
    ])
    broken = box((0.235, -0.17, 1.300), (0.22, 0.30, 0.17), (12, 28, 20)) + tube([(0, 0, 1.55), (0, -0.02, 1.80)], 0.125, sub=1) + ball((0, 0.02, 1.20), (0.21, 0.15, 0.10))
    cu = fuse(chest, 0.0145, 2, 3400, carve=broken)
    m.add(cu, "marble", "Chest")
    sf = Surface(cu)
    for i, (x, z, h, l) in enumerate(((0.16, 1.40, -20, 0.26), (-0.22, 1.56, 165, 0.30), (-0.06, 1.34, 40, 0.22))):
        m.add(crack_web(sf, (x, -3, z), h, l, seed=i + 3), "ink", "Chest", ao=0)
    for i, (x, z, h, l) in enumerate(((0.10, 1.60, 200, 0.34), (-0.18, 1.42, 30, 0.24))):
        m.add(crack_web(sf, (x, 3, z), h, l, seed=i + 13, direction=(0, -1, 0)), "ink", "Chest", ao=0)
    # Leaf-vein relief: elven craft in tarnished gold.
    for sx in (1, -1):
        for k in range(3):
            z = 1.375 + k * 0.066
            m.add(sf.line([(sx * 0.018, -3, z), (sx * 0.085, -3, z + 0.045), (sx * (0.165 - 0.018 * k), -3, z + 0.062)], [0.009, 0.007, 0.002], lift=0.001), "gold", "Chest", ao=0)

    belly = fuse(ball((0, -0.045, 1.10), (0.135, 0.095, 0.085)) + ball((0, -0.080, 1.02), (0.090, 0.070, 0.070)), 0.013, 2, 500)
    m.add(belly, "marble", "Hips")
    m.add(tube([(0.205 * math.sin(a), 0.02 - 0.165 * math.cos(a), 0.945 + 0.015 * math.cos(a)) for a in [k * math.pi / 6 for k in range(12)]], (0.040, 0.026), seg=8, sub=2, closed=True, up=(0, 0, 1)), "gold", "Hips")
    for i in range(7):                                  # hanging marble tassets
        a = math.radians(-78 + i * 26 if i < 7 else 0)
        x, y = math.sin(a), -math.cos(a)
        l = 0.27 - 0.03 * (i % 2) - (0.07 if i == 4 else 0)
        m.add(blade([(x * 0.205, 0.02 + y * 0.165, 0.935), (x * 0.262, 0.02 + y * 0.215, 0.935 - l * 0.6), (x * 0.285, 0.02 + y * 0.235, 0.935 - l)], [0.050, 0.062, 0.020], normal=(x, y, 0.25), thick=0.034, cup=-0.22, sub=3), "marble", "Hips")
    for i in range(5):                                  # torn maroon cloth behind
        a = math.radians(112 + i * 34)
        x, y = math.sin(a), -math.cos(a)
        m.add(blade([(x * 0.19, 0.02 + y * 0.155, 0.93), (x * 0.255, 0.04 + y * 0.225, 0.68), (x * 0.30, 0.06 + y * 0.27, 0.36 - 0.06 * (i % 2))], [0.068, 0.092, 0.030], normal=(x, y, 0.2), thick=0.012, cup=-0.2, wave=1.0), "cloth", ["Hips", "UpperLeg.L", "UpperLeg.R"])

    # Pauldrons and limb plates.
    pad = join([ball((0.400, 0.005, 1.600), (0.178, 0.178, 0.135), (0, 24, 0)), tube([(0.325, -0.165, 1.545), (0.475, -0.135, 1.500), (0.560, 0.005, 1.480), (0.475, 0.145, 1.500), (0.325, 0.170, 1.545)], 0.026, seg=8)])
    pad = fuse(pad, 0.014, 2, 1300, carve=ball((0.36, 0.01, 1.47), (0.17, 0.145, 0.115)))
    m.mirror_add(pad, "marble", "UpperArm.L")
    sp = Surface(pad)
    m.mirror_add(sp.line([(0.33, -0.16, 3), (0.42, -0.02, 3), (0.40, 0.15, 3)], [0.008, 0.011, 0.004], (0, 0, -1), lift=0.001), "gold", "UpperArm.L", ao=0)
    m.mirror_add(crack_web(sp, (0.46, -3, 1.64), 190, 0.17, seed=8), "ink", "UpperArm.L", ao=0)
    m.add(crack_web(Surface(pad.mirrored()), (-0.36, -3, 1.68), 160, 0.20, seed=21), "ink", "UpperArm.R", ao=0)
    vam = fuse(tube([(0.525, 0.045, 1.225), (0.53, -0.05, 1.115), (0.522, -0.165, 0.995)], [(0.105, 0.098), (0.094, 0.088), (0.070, 0.068)], round_caps=False)
               + ball((0.53, 0.07, 1.235), (0.080, 0.070, 0.085)), 0.013, 2, 800)
    greave = join([tube([(0.215, -0.030, 0.475), (0.226, 0.010, 0.32), (0.231, 0.036, 0.15)], [(0.098, 0.098), (0.102, 0.108), (0.076, 0.082)], round_caps=False),
                   ball((0.212, -0.075, 0.530), (0.076, 0.056, 0.086)), tube([(0.215, -0.125, 0.50), (0.228, -0.100, 0.32), (0.232, -0.040, 0.15)], [0.014, 0.018, 0.012], seg=7)])
    foot = join([tube([(0.232, 0.095, 0.070), (0.238, -0.02, 0.085), (0.250, -0.15, 0.058), (0.256, -0.225, 0.046)], [(0.076, 0.062), (0.084, 0.078), (0.088, 0.056), (0.058, 0.040)], up=(0, 0, 1)),
                 box((0.243, -0.055, 0.020), (0.168, 0.33, 0.040), bevel=0.012)])
    thigh = fuse(ball((0.190, -0.045, 0.740), (0.106, 0.098, 0.140), (6, 8, 0)), 0.014, 2, 420)
    m.mirror_add(vam, "marble", "LowerArm.L")
    m.mirror_add(fuse(greave, 0.013, 2, 1000), "marble", "LowerLeg.L")
    m.mirror_add(fuse(foot, 0.012, 2, 650), "marble", "Foot.L")
    m.mirror_add(thigh, "marble", "UpperLeg.L")
    m.add(crack_web(Surface(thigh), (0.17, -3, 0.84), 170, 0.20, seed=5), "ink", "UpperLeg.L", ao=0)
    m.add(crack_web(Surface(fuse(greave, 0.013, 2, 1000).mirrored()), (-0.20, -3, 0.45), 185, 0.26, seed=9), "ink", "LowerLeg.R", ao=0)
    # Gauntlet fists closed around a front-to-back axis.
    fist = join([ball((0.52, -0.225, 0.925), (0.062, 0.078, 0.070))] + [tube([(0.478 + 0.0, y, 0.935), (0.462, y, 0.885), (0.495, y, 0.845), (0.540, y, 0.858)], 0.021, seg=8, sub=2) for y in (-0.170, -0.212, -0.254, -0.296)]
                + [tube([(0.565, -0.185, 0.930), (0.578, -0.235, 0.885), (0.545, -0.265, 0.850)], 0.022, seg=8, sub=2)])
    m.mirror_add(fuse(fist, 0.010, 2, 900), "marble", "Hand.L")
    for x, y, z, r, w in ((0.40, 0.04, 1.735, 0.085, "UpperArm.L"), (-0.44, -0.03, 1.720, 0.075, "UpperArm.R"), (0.12, 0.17, 1.62, 0.085, "Chest"), (-0.20, 0.17, 1.52, 0.075, "Chest"), (-0.21, -0.12, 0.585, 0.050, "LowerLeg.R")):
        m.add(ball((x, y, z), (r * 1.25, r, r * 0.42), (0, x * 40, 0), 10, 6), "moss", w, flat=True)


def add_head(m, gape=1.0, crest=True):
    """Serene marble face above; hinged flytrap lobe below. gape widens the trap."""
    c = V((0, -0.185, 1.835))
    face = join([
        ball(c + V((0, 0.020, 0.030)), (0.120, 0.138, 0.128)),
        ball(c + V((0, -0.055, -0.030)), (0.092, 0.080, 0.075)),
        tube([tuple(c + V(p)) for p in ((0, -0.118, 0.050), (0, -0.150, 0.010), (0, -0.168, -0.028), (0, -0.135, -0.040))], [0.011, 0.014, 0.018, 0.012], seg=8),
        tube([tuple(c + V(p)) for p in ((0.014, -0.125, 0.046), (0.055, -0.118, 0.062), (0.100, -0.070, 0.050))], [0.013, 0.016, 0.010], seg=8).both(),
        ball(c + V((0.058, -0.078, -0.018)), (0.040, 0.036, 0.030)).both(),
    ])
    snapped = box(c + V((0, -0.06, -0.150)), (0.40, 0.42, 0.14), (-9, 6, 0))
    fc = fuse(face, 0.0095, 2, 2200, carve=snapped)
    m.add(fc, "marble", "Head")
    s = Surface(fc)
    for sx in (1, -1):
        eye = [tuple(c + V((sx * a, -3, z))) for a, z in ((0.020, 0.014), (0.046, 0.021), (0.074, 0.018))]
        m.add(s.line(eye, [0.004, 0.012, 0.003], lift=0.001, seg=7, flat=0.5), "ink", "Head", ao=0)
        m.add(s.line(eye, [0.001, 0.0058, 0.001], lift=0.004, seg=6, flat=0.6), "glow", "Head", ao=0)
        m.add(blade([tuple(c + V(p)) for p in ((sx * 0.105, 0.010, 0.010), (sx * 0.205, 0.070, 0.050), (sx * 0.330, 0.165, 0.115))], [0.032, 0.036, 0.002], normal=(sx * 0.35, -1, 0.1), thick=0.030, cup=0.45), "marble", "Head")
    m.add(crack_web(s, tuple(c + V((-0.050, -3, 0.130))), 170, 0.20, seed=31, width=0.0065), "ink", "Head", ao=0)
    m.add(crack_web(s, tuple(c + V((0.085, -3, 0.075))), 215, 0.12, seed=33, width=0.005), "ink", "Head", ao=0)
    # Carved hair sweeps back into a helm ridge.
    for i in range(7):
        a = math.radians(-66 + i * 22)
        x = math.sin(a)
        m.add(tube([tuple(c + V((x * 0.075, -0.085 + 0.05 * abs(x), 0.120 - 0.030 * abs(x)))), tuple(c + V((x * 0.112, 0.030, 0.158 - 0.045 * abs(x)))), tuple(c + V((x * 0.120, 0.150, 0.095 - 0.05 * abs(x)))), tuple(c + V((x * 0.090, 0.215, -0.020)))],
                   [0.016, 0.028, 0.026, 0.006], seg=7), "marble", "Head")
    if crest:
        m.add(blade([tuple(c + V(p)) for p in ((0, -0.125, 0.105), (0, -0.070, 0.215), (0, 0.075, 0.270), (0, 0.230, 0.215))], [0.020, 0.036, 0.042, 0.004], normal=(1, 0, 0), thick=0.026), "gold", "Head")

    # Flytrap lobes: green rind, raw throat, interlocking spines.
    g = gape
    lo = V((0, -0.300, 1.700))
    rl = V((0.165, 0.205, 0.135)) * g
    bowl = fuse(ball(lo, rl, (10, 0, 0)), 0.011, 1, 1900, carve=ball(lo + V((0, -0.012, 0.030)), rl * 0.86, (10, 0, 0)) + box(lo + V((0, 0, 0.20 * g)), (0.6, 0.7, 0.34 * g), (10, 0, 0)))
    def inner(p, q, ctr=lo, r=rl):
        d = p - ctr
        return "throat" if d.dot(q) < 0.0 else "leaf"
    m.add(bowl, inner, "Jaw")
    hi = V((0, -0.225, 1.742))
    ru = V((0.132, 0.165, 0.062)) * g
    lid = fuse(ball(hi, ru, (12, 0, 0)), 0.011, 1, 1300, carve=ball(hi + V((0, -0.01, -0.028)), ru * 0.86, (12, 0, 0)) + box(hi + V((0, 0, -0.165 * g)), (0.6, 0.7, 0.29 * g), (12, 0, 0)))
    m.add(lid, lambda p, q: inner(p, q, hi, ru), "Head")
    for k in range(13):
        a = math.radians(-112 + k * 224 / 12)
        d = V((math.sin(a), -math.cos(a), 0))
        big = 1.25 if k in (4, 8) else 1.0
        e = lo + V((d.x * rl.x * 0.965, d.y * rl.y * 0.965, 0.026 * g + d.y * -0.035))
        m.add(tube([tuple(e), tuple(e + d * 0.028 + V((0, 0, 0.032 * big))), tuple(e + d * 0.010 + V((0, 0, 0.072 * big)))], [0.0125, 0.0095, 0.0008], seg=6, sub=3), "fang", "Jaw", ao=0.3)
        if k % 2:
            e = hi + V((d.x * ru.x * 0.95, d.y * ru.y * 0.95, -0.014 * g + d.y * -0.034))
            m.add(tube([tuple(e), tuple(e + d * 0.022 + V((0, 0, -0.032))), tuple(e + d * 0.006 + V((0, 0, -0.074)))], [0.011, 0.0085, 0.0008], seg=6, sub=3), "fang", "Head", ao=0.3)
    m.add(ball(lo + V((0, 0.045, 0.025)), (0.060 * g, 0.070 * g, 0.040 * g), seg=12, rings=8), "glow", "Jaw", ao=0)
    m.add(tube([(0, -0.215, 1.690), (0, -0.340, 1.705), (0.02, -0.450, 1.735), (0.045, -0.530, 1.700)], [(0.040, 0.012), (0.036, 0.011), (0.026, 0.009), (0.004, 0.003)], seg=8, up=(0, 0, 1)), "throat", "Jaw", ao=0.3)
    for sx in (1, -1):
        for a, l in ((0.10, 0.20), (0.17, 0.26)):
            m.add(blade([(sx * a, -0.09, 1.705), (sx * (a + 0.10), -0.10, 1.690 + l * 0.35), (sx * (a + 0.17), -0.03, 1.660 + l * 0.10)], [0.022, 0.044, 0.002], normal=(0, -0.4, 1), thick=0.010, cup=0.3), "leaf", "Head")


def common_materials(m, tag, marble, glow, gold="#8C6B32"):
    M = m.material
    M("marble", f"Mat_{tag}_Marble", marble, rough=0.45)
    M("vine", f"Mat_{tag}_DarkVine", "#26352A")
    M("leaf", f"Mat_{tag}_FlytrapGreen", "#4B6A34")
    M("throat", f"Mat_{tag}_FlytrapThroat", "#8E2A33")
    M("fang", f"Mat_{tag}_Fang", "#E3D6B4")
    M("gold", f"Mat_{tag}_TarnishedGold", gold, metallic=0.5, rough=0.4)
    M("ink", f"Mat_{tag}_InkCrack", "#15161B")
    M("moss", f"Mat_{tag}_Moss", "#4C5B34")
    M("cloth", f"Mat_{tag}_MaroonCloth", "#5A2228")
    M("glow", f"Mat_{tag}_Core", glow, glow=5)


def pose(**k):
    return {a.replace("_", "."): v for a, v in k.items()}


def step(q, base, stride=26, arms=8):
    """One phase of a heavy walk layered over a stance."""
    s, c = math.sin(q), math.cos(q)
    d = dict(base)
    def leg(x, y):
        return (-stride * x - 4, 0, 0), (8 + 34 * max(0, y), 0, 0), (stride * 0.4 * x - 4, 0, 0)
    d["UpperLeg.L"], d["LowerLeg.L"], d["Foot.L"] = leg(s, c)
    d["UpperLeg.R"], d["LowerLeg.R"], d["Foot.R"] = leg(-s, -c)
    d["Hips"] = dict(l=(0.030 * -c, 0, -0.045 + 0.032 * abs(c)), r=(3, 4 * c, 7 * s))
    ch = base.get("Chest", (0, 0, 0))
    d["Chest"] = (ch[0] + 3 * abs(s), ch[1] - 5 * c, ch[2] - 11 * s)
    for t, k in (("UpperArm.L", 1), ("UpperArm.R", -1)):
        u = base.get(t, (0, 0, 0))
        d[t] = (u[0] + k * arms * s, u[1], u[2])
    return d
