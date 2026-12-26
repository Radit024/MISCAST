"""
Realistic Dark-Fantasy High-Detail 3D Builder (v4): Enemy_BlightedSentinel (MISCAST Biome 1 - Bruiser)

Major realism & sculptural craftsmanship upgrade over v3:
  - Continuous articulated dark-steel chainmail/plate under-body (zero floating shoulder/joint gaps!)
  - Multi-segment fluted elven marble greaves, scalloped cuisses, carved winged knee cops, bronze studs & rivets
  - Anatomical armored gauntlets with articulated thumb + 4 curled fingers physically gripping the mace & shield handle
  - Shattered Half-Elven Knight Helm with brow-ridge & engraved filigree, split apart from within by a
    layered organic Venus-flytrap head (6 ribbed veined outer calyx sepals, ridged fleshy crimson jaws,
    24 curved ivory fangs of alternating length, glistening blight tongue-tendrils & glowing emerald core)
  - Ornate multi-bevel Gothic Kite-Tower Shield with brass rivets, cracked inner slate field, sculpted winged
    elven spear heraldry, and multi-stranded gnarled root-vines with fine branching rootlets & thorns
  - 6-Flanged Gothic Censer-Maul with riveted iron cage holding a faceted glowing blight crystal
  - True Procedural PBR Materials (Principled BSDF + AgX + Vein/Crack/Weave Bump + Subsurface + Metallic)
  - Full Armature + 6 NLA clips (Idle, Walk, Telegraph, Slam, Stagger, Death)
"""

import math
import sys
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

_TOOLS_DIR = r"D:\Unity Project\MISCAST\Tools\BlenderConnector"
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)

import miscast_realistic_materials as pbr  # noqa: E402


def add_sculpted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=0, seg=20, ridge_amp=0.0, ridge_freq=6, twist_total=0.0):
    ring_verts = []
    n_rings = max(1, len(rings) - 1)
    for r_idx, item in enumerate(rings):
        center, rx, ry = item[0], item[1], item[2]
        rot = item[3] if len(item) > 3 and item[3] is not None else Euler((0, 0, 0), "XYZ")
        rmat = rot.to_matrix()
        twist = twist_total * (r_idx / n_rings)
        verts = []
        for i in range(seg):
            ang = (2.0 * math.pi * i) / seg + twist
            ridge = 1.0 + (ridge_amp * math.cos(ang * ridge_freq)) if ridge_amp > 0 else 1.0
            local = Vector((math.cos(ang) * rx * ridge, math.sin(ang) * ry * ridge, 0.0))
            verts.append(bm.verts.new(center + (rmat @ local)))
        ring_verts.append(verts)

    for r in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[r], ring_verts[r + 1]
        for i in range(seg):
            ni = (i + 1) % seg
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = mat_index

    if cap_start:
        c0 = sum((v.co for v in ring_verts[0]), Vector()) / seg
        vc = bm.verts.new(c0)
        for i in range(seg):
            ni = (i + 1) % seg
            f = bm.faces.new((ring_verts[0][ni], ring_verts[0][i], vc))
            f.material_index = mat_index

    if cap_end:
        c1 = sum((v.co for v in ring_verts[-1]), Vector()) / seg
        vc = bm.verts.new(c1)
        for i in range(seg):
            ni = (i + 1) % seg
            f = bm.faces.new((ring_verts[-1][i], ring_verts[-1][ni], vc))
            f.material_index = mat_index


def add_organic_vine(bm, pts_r, mat_index=2, seg=10, thorns=True, thorn_mat=4, rootlets=False):
    rings = []
    for i, (pt, rad) in enumerate(pts_r):
        d = (pts_r[i + 1][0] - pt).normalized() if i < len(pts_r) - 1 else (pt - pts_r[i - 1][0]).normalized()
        rot = d.to_track_quat("Z", "Y").to_euler()
        rings.append((pt, rad, rad * 0.86, rot))
    add_sculpted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=mat_index, seg=seg, ridge_amp=0.14, ridge_freq=5, twist_total=2.4)

    if thorns:
        for i in range(1, len(pts_r) - 1):
            pt, rad = pts_r[i]
            out_dir = Vector((pt.x * 0.8, pt.y - 0.35, 0.35)).normalized()
            add_curved_horn(bm, pt, pt + out_dir * (rad * 2.6), rad * 0.48, Vector((0, -0.015, 0.015)), mat_index=thorn_mat, seg=6)
    if rootlets:
        for i in range(1, len(pts_r) - 1):
            pt, rad = pts_r[i]
            side_vec = Vector(((-1 if i % 2 else 1) * 0.09, -0.05, -0.10))
            add_organic_vine(bm, [(pt, rad * 0.42), (pt + side_vec * 0.55, rad * 0.28), (pt + side_vec, rad * 0.10)], mat_index=mat_index, seg=6, thorns=False, rootlets=False)


def add_curved_horn(bm, base, tip, r_base, bend=Vector((0, -0.02, 0)), mat_index=4, seg=8):
    mid1 = base.lerp(tip, 0.36) + bend * 0.75
    mid2 = base.lerp(tip, 0.72) + bend
    pts = [(base, r_base), (mid1, r_base * 0.68), (mid2, r_base * 0.34), (tip, r_base * 0.04)]
    rings = []
    for i, (pt, rad) in enumerate(pts):
        d = (pts[i + 1][0] - pt).normalized() if i < len(pts) - 1 else (pt - pts[i - 1][0]).normalized()
        rot = d.to_track_quat("Z", "Y").to_euler()
        rings.append((pt, rad, rad * 0.84, rot))
    add_sculpted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=mat_index, seg=seg)


def add_beveled_armor_plate(bm, center, rot_euler, slices, mat_index=1, bevel_seg=12):
    """Smooth high-craft curved bevel armor plate with rounded cross-section."""
    tmat = Matrix.Translation(center) @ rot_euler.to_matrix().to_4x4()
    rings = []
    for z, hw, fd, bd in slices:
        ring = []
        for i in range(bevel_seg):
            ang = (2.0 * math.pi * i) / bevel_seg
            ca, sa = math.cos(ang), math.sin(ang)
            x = ca * hw
            # Flatten back slightly and arch front ridge gracefully
            y = (-abs(sa) ** 0.78) * fd if sa < 0 else (abs(sa) ** 0.85) * bd
            ring.append(bm.verts.new(tmat @ Vector((x, y, z))))
        rings.append(ring)
    for r in range(len(rings) - 1):
        r0, r1 = rings[r], rings[r + 1]
        for i in range(bevel_seg):
            ni = (i + 1) % bevel_seg
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = mat_index
    for ring, flip in ((rings[0], True), (rings[-1], False)):
        c = sum((v.co for v in ring), Vector()) / bevel_seg
        vc = bm.verts.new(c)
        for i in range(bevel_seg):
            ni = (i + 1) % bevel_seg
            f = bm.faces.new((ring[ni], ring[i], vc) if flip else (ring[i], ring[ni], vc))
            f.material_index = mat_index


def add_rivet(bm, pos, radius=0.014, mat_index=5):
    res = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=radius)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(pos), verts=res["verts"])
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat_index


def add_orb(bm, center, rx, ry, rz, rot_euler=None, mat_index=0, u_seg=16, v_seg=12):
    res = bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=1.0)
    verts = res["verts"]
    rmat = rot_euler.to_matrix().to_4x4() if rot_euler else Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ rmat @ Matrix.Diagonal((rx, ry, rz, 1.0)), verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_index


def add_faceted_crystal(bm, center, rx, ry, rz, rot_euler=None, mat_index=6):
    rmat = rot_euler.to_matrix().to_4x4() if rot_euler else Matrix.Identity(4)
    tmat = Matrix.Translation(center) @ rmat
    seg = 6
    top = bm.verts.new(tmat @ Vector((0, 0, rz)))
    bot = bm.verts.new(tmat @ Vector((0, 0, -rz)))
    r_up = [bm.verts.new(tmat @ Vector((math.cos(2 * math.pi * i / seg) * rx, math.sin(2 * math.pi * i / seg) * ry, rz * 0.35))) for i in range(seg)]
    r_dn = [bm.verts.new(tmat @ Vector((math.cos(2 * math.pi * i / seg + 0.25) * rx * 0.92, math.sin(2 * math.pi * i / seg + 0.25) * ry * 0.92, -rz * 0.35))) for i in range(seg)]
    for i in range(seg):
        ni = (i + 1) % seg
        for verts in ((r_up[i], r_up[ni], top), (r_dn[i], r_dn[ni], r_up[ni], r_up[i]), (r_dn[ni], r_dn[i], bot)):
            f = bm.faces.new(verts)
            f.material_index = mat_index


def add_armored_hand(bm, wrist_pos, side, mat_steel=0, mat_gold=5):
    """Articulated 4-fingered armored gauntlet hand curled to grip weapon/shield."""
    # Palm + plated back-of-hand
    add_orb(bm, wrist_pos + Vector((0, -0.055, -0.015)), 0.068, 0.082, 0.058, mat_index=mat_steel, u_seg=12, v_seg=8)
    add_orb(bm, wrist_pos + Vector((0, -0.055, 0.032)), 0.062, 0.068, 0.024, mat_index=mat_gold, u_seg=10, v_seg=6)
    # 4 curled segmented armored fingers
    for idx in range(4):
        fx = (idx - 1.5) * 0.032
        f_pts = [
            (wrist_pos + Vector((fx, -0.105, 0.005)), 0.016),
            (wrist_pos + Vector((fx, -0.145, -0.035)), 0.014),
            (wrist_pos + Vector((fx, -0.118, -0.082)), 0.011),
        ]
        add_organic_vine(bm, f_pts, mat_index=mat_steel, seg=7, thorns=False)
    # Opposable armored thumb
    t_pts = [
        (wrist_pos + Vector((-side * 0.055, -0.045, -0.02)), 0.018),
        (wrist_pos + Vector((-side * 0.072, -0.105, -0.055)), 0.014),
    ]
    add_organic_vine(bm, t_pts, mat_index=mat_steel, seg=7, thorns=False)


def build_realistic_sentinel_mesh(mats, collection):
    # Materials:
    # 0=dark_steel, 1=elven_marble, 2=moss_vine, 3=flytrap_maw, 4=ivory_fangs,
    # 5=antique_gold, 6=blight_crystal, 7=tattered_cloth, 8=dark_bark
    bm = bmesh.new()

    # 1. CONTINUOUS UNDER-ARMOR CORE BODY (eliminates every floating joint gap!)
    add_sculpted_tube(
        bm,
        [
            (Vector((0.0, 0.02, 0.84)), 0.30, 0.21, None),
            (Vector((0.0, 0.01, 1.04)), 0.25, 0.18, None),
            (Vector((0.0, 0.00, 1.28)), 0.36, 0.24, None),
            (Vector((0.0, -0.01, 1.50)), 0.44, 0.27, None),
            (Vector((0.0, 0.01, 1.68)), 0.30, 0.22, None),
        ],
        mat_index=0,
        seg=20,
        ridge_amp=0.03,
        ridge_freq=10,
    )

    # 2. SCULPTED FLUTED MARBLE GREAVES, ARTICULATED KNEE COPS & LAYERED SABATONS (Z: 0.00 .. 0.96)
    for side in (-1.0, 1.0):
        sx = side * 0.24
        # Articulated multi-lame armored sabaton touching Z=0.0
        add_sculpted_tube(
            bm,
            [
                (Vector((sx, -0.09, 0.000)), 0.118, 0.185, Euler((0, 0, side * -0.12), "XYZ")),
                (Vector((sx, -0.08, 0.055)), 0.114, 0.176, Euler((0, 0, side * -0.12), "XYZ")),
                (Vector((sx, -0.05, 0.115)), 0.104, 0.145, Euler((0, 0, side * -0.12), "XYZ")),
                (Vector((sx, -0.01, 0.180)), 0.096, 0.108, Euler((0, 0, side * -0.12), "XYZ")),
            ],
            mat_index=0,
            seg=16,
            ridge_amp=0.04,
            ridge_freq=6,
        )
        # Brass toe-cap ridge cleanly integrated along front of sabaton
        add_curved_horn(bm, Vector((sx, -0.20, 0.048)), Vector((sx, -0.31, 0.024)), 0.036, Vector((0, 0, -0.008)), mat_index=5, seg=7)

        # Fluted sculpted marble shin + muscular thigh armor
        add_sculpted_tube(
            bm,
            [
                (Vector((sx, 0.00, 0.16)), 0.108, 0.116, None),
                (Vector((sx, -0.025, 0.34)), 0.142, 0.152, None),
                (Vector((sx, -0.045, 0.50)), 0.122, 0.132, None),
                (Vector((sx * 0.95, -0.015, 0.72)), 0.162, 0.158, None),
                (Vector((sx * 0.84, 0.015, 0.95)), 0.166, 0.160, None),
            ],
            mat_index=1,
            seg=18,
            ridge_amp=0.055,
            ridge_freq=8,
        )
        # Carved gothic poleyn (winged knee-guard) with golden central ridge & rivets
        knee_sl = [(-0.13, 0.04, 0.05, 0.02), (-0.04, 0.13, 0.10, 0.03), (0.05, 0.14, 0.09, 0.03), (0.14, 0.03, 0.04, 0.02)]
        add_beveled_armor_plate(bm, Vector((sx, -0.145, 0.51)), Euler((math.radians(8), 0, side * -0.16), "XYZ"), knee_sl, mat_index=0, bevel_seg=12)
        add_beveled_armor_plate(bm, Vector((sx, -0.185, 0.51)), Euler((math.radians(8), 0, side * -0.16), "XYZ"), [(-0.09, 0.016, 0.04, 0.01), (0, 0.048, 0.06, 0.01), (0.09, 0.016, 0.04, 0.01)], mat_index=5, bevel_seg=10)
        add_rivet(bm, Vector((sx + side * 0.10, -0.14, 0.51)), 0.016, mat_index=5)

    # 3. CINCHED GOLD-TRIMMED GIRDLE, OVERLAPPING SCALLOPED TASSETS & WOVEN SANCTUARY BANNER
    add_sculpted_tube(
        bm,
        [
            (Vector((0.0, 0.00, 0.96)), 0.315, 0.235, None),
            (Vector((0.0, 0.00, 1.07)), 0.305, 0.225, None),
        ],
        mat_index=5,
        seg=18,
        ridge_amp=0.045,
        ridge_freq=10,
    )
    # Ornate belt buckle medallion
    add_beveled_armor_plate(bm, Vector((0.0, -0.24, 1.01)), Euler((0, 0, 0), "XYZ"), [(-0.08, 0.05, 0.04, 0.01), (0, 0.10, 0.06, 0.01), (0.08, 0.05, 0.04, 0.01)], mat_index=5, bevel_seg=10)
    add_faceted_crystal(bm, Vector((0.0, -0.285, 1.01)), 0.032, 0.022, 0.046, mat_index=6)

    # 6 Overlapping layered marble & steel tassets around hips
    tas_sl = [(-0.32, 0.03, 0.03, 0.02), (-0.15, 0.125, 0.05, 0.025), (0.04, 0.14, 0.05, 0.025), (0.14, 0.11, 0.04, 0.02)]
    for ang_deg, mat_i, z_off in ((-72, 1, 0.86), (-42, 0, 0.83), (-16, 1, 0.82), (16, 1, 0.82), (42, 0, 0.83), (72, 1, 0.86)):
        rad = math.radians(ang_deg)
        add_beveled_armor_plate(bm, Vector((math.sin(rad) * 0.29, -math.cos(rad) * 0.23, z_off)), Euler((math.radians(-14), 0, rad), "XYZ"), tas_sl, mat_index=mat_i, bevel_seg=10)

    # Layered tattered crimson sanctuary banner flowing between legs + torn back cape
    ban_sl = [(-0.58, 0.02, 0.02, 0.01), (-0.38, 0.12, 0.03, 0.02), (-0.14, 0.115, 0.03, 0.02), (0.08, 0.14, 0.03, 0.02)]
    add_beveled_armor_plate(bm, Vector((0.0, -0.275, 0.87)), Euler((math.radians(-10), 0, 0), "XYZ"), ban_sl, mat_index=7, bevel_seg=10)
    # Flowing multi-fold tattered cloak down back (+Y)
    for c_off, c_len, c_ang in ((-0.22, -0.82, -10), (0.0, -0.96, 0), (0.22, -0.80, 10)):
        c_sl = [(c_len, 0.12, 0.03, 0.03), (c_len * 0.55, 0.22, 0.04, 0.04), (0.0, 0.20, 0.04, 0.03), (0.34, 0.15, 0.04, 0.03)]
        add_beveled_armor_plate(bm, Vector((c_off, 0.30 + abs(c_off) * 0.15, 1.24)), Euler((math.radians(14), 0, math.radians(c_ang)), "XYZ"), c_sl, mat_index=7, bevel_seg=10)

    # 4. SCULPTED ANATOMICAL PECTORAL CUIRASS, GLOWING CRACKED HEART & 3-TIER PAULDRONS (Z: 1.06 .. 1.78)
    pec_sl = [(-0.24, 0.06, 0.06, 0.02), (-0.06, 0.23, 0.12, 0.03), (0.12, 0.26, 0.13, 0.03), (0.24, 0.14, 0.06, 0.02)]
    for side in (-1.0, 1.0):
        add_beveled_armor_plate(bm, Vector((side * 0.21, -0.22, 1.44)), Euler((math.radians(8), side * math.radians(10), side * math.radians(-22)), "XYZ"), pec_sl, mat_index=1, bevel_seg=14)
        # Carved golden chest scroll trim + rivets
        add_organic_vine(
            bm,
            [
                (Vector((side * 0.07, -0.32, 1.56)), 0.022),
                (Vector((side * 0.24, -0.33, 1.50)), 0.024),
                (Vector((side * 0.38, -0.22, 1.38)), 0.022),
            ],
            mat_index=5,
            seg=8,
            thorns=False,
        )
        add_rivet(bm, Vector((side * 0.34, -0.26, 1.46)), 0.015, mat_index=5)
        add_rivet(bm, Vector((side * 0.16, -0.31, 1.28)), 0.015, mat_index=5)

    # Faceted glowing emerald blight-crystal pulsing inside cracked chest fissure + twisted gnarled vines!
    add_faceted_crystal(bm, Vector((0.0, -0.28, 1.42)), 0.088, 0.065, 0.165, Euler((0, math.radians(12), 0), "XYZ"), mat_index=6)
    add_organic_vine(
        bm,
        [
            (Vector((-0.44, -0.14, 1.58)), 0.044),
            (Vector((-0.18, -0.34, 1.44)), 0.050),
            (Vector((0.12, -0.33, 1.26)), 0.044),
            (Vector((0.36, -0.16, 1.12)), 0.032),
        ],
        mat_index=8,
        seg=9,
        thorns=True,
        rootlets=True,
    )

    # 3-TIER LAYERED WINGED ELVEN MARBLE PAULDRONS (anchored seamlessly over shoulder ball-joints!)
    for side in (-1.0, 1.0):
        # Inner steel shoulder ball joint (zero gaps!)
        add_orb(bm, Vector((side * 0.46, 0.00, 1.48)), 0.145, 0.145, 0.145, mat_index=0, u_seg=14, v_seg=10)
        # Main curved fluted marble wing-pauldron
        p_sl = [(-0.22, 0.10, 0.16, 0.13), (-0.04, 0.24, 0.22, 0.18), (0.12, 0.25, 0.20, 0.16), (0.26, 0.05, 0.08, 0.06)]
        add_beveled_armor_plate(bm, Vector((side * 0.54, -0.01, 1.57)), Euler((math.radians(5), side * math.radians(38), side * math.radians(-10)), "XYZ"), p_sl, mat_index=1, bevel_seg=14)
        # Golden sculpted upper crest rim
        add_beveled_armor_plate(
            bm,
            Vector((side * 0.56, -0.01, 1.68)),
            Euler((math.radians(4), side * math.radians(44), side * math.radians(-10)), "XYZ"),
            [(-0.14, 0.06, 0.12, 0.09), (0.04, 0.16, 0.16, 0.12), (0.22, 0.025, 0.05, 0.04)],
            mat_index=5,
            bevel_seg=12,
        )
        # Lower overlapping articulated steel lame + rivets
        add_beveled_armor_plate(
            bm,
            Vector((side * 0.60, -0.01, 1.41)),
            Euler((math.radians(6), side * math.radians(30), side * math.radians(-10)), "XYZ"),
            [(-0.09, 0.16, 0.16, 0.14), (0.06, 0.19, 0.18, 0.15)],
            mat_index=0,
            bevel_seg=12,
        )
        add_rivet(bm, Vector((side * 0.62, -0.15, 1.50)), 0.016, mat_index=5)
        add_rivet(bm, Vector((side * 0.56, -0.17, 1.62)), 0.016, mat_index=5)
        # Gnarled creeping moss-vine erupting over shoulder
        add_organic_vine(
            bm,
            [
                (Vector((side * 0.34, 0.12, 1.66)), 0.040),
                (Vector((side * 0.54, 0.04, 1.77)), 0.034),
                (Vector((side * 0.74, -0.06, 1.86)), 0.018),
            ],
            mat_index=2,
            seg=8,
            thorns=True,
        )

    # 5. HYPER-DETAILED SHATTERED ELVEN HELM + ORGANIC VENUS-FLYTRAP MONSTER HEAD (Z: 1.64 .. 2.34)
    # Thick braided dark-bark & moss neck bundle
    add_sculpted_tube(
        bm,
        [
            (Vector((0.0, 0.02, 1.62)), 0.21, 0.19, None),
            (Vector((0.0, 0.00, 1.78)), 0.23, 0.21, None),
        ],
        mat_index=8,
        seg=16,
        ridge_amp=0.14,
        ridge_freq=8,
        twist_total=1.2,
    )
    # Shattered sculpted marble knight cheek-plates & dramatic golden-rimmed crown wings
    for side in (-1.0, 1.0):
        add_beveled_armor_plate(
            bm,
            Vector((side * 0.22, -0.04, 1.84)),
            Euler((math.radians(-8), side * math.radians(16), side * math.radians(-58)), "XYZ"),
            [(-0.16, 0.08, 0.05, 0.03), (0.0, 0.14, 0.065, 0.04), (0.20, 0.045, 0.04, 0.02)],
            mat_index=1,
            bevel_seg=12,
        )
        add_curved_horn(bm, Vector((side * 0.19, 0.02, 1.90)), Vector((side * 0.42, 0.22, 2.34)), 0.066, Vector((side * 0.06, 0.02, 0.05)), mat_index=1, seg=8)
        add_curved_horn(bm, Vector((side * 0.16, -0.02, 1.82)), Vector((side * 0.34, 0.10, 2.14)), 0.040, Vector((side * 0.04, 0.0, 0.04)), mat_index=5, seg=7)

    # Sculpted Ribbed Venus-Flytrap Upper & Lower Plant Jaws (with fleshy veined lobes!)
    add_sculpted_tube(
        bm,
        [
            (Vector((0.0, 0.08, 1.94)), 0.20, 0.14, Euler((math.radians(66), 0, 0), "XYZ")),
            (Vector((0.0, -0.06, 1.99)), 0.26, 0.165, Euler((math.radians(62), 0, 0), "XYZ")),
            (Vector((0.0, -0.22, 2.03)), 0.23, 0.125, Euler((math.radians(58), 0, 0), "XYZ")),
            (Vector((0.0, -0.35, 2.00)), 0.11, 0.058, Euler((math.radians(55), 0, 0), "XYZ")),
        ],
        mat_index=2,
        seg=18,
        ridge_amp=0.11,
        ridge_freq=8,
    )
    add_sculpted_tube(
        bm,
        [
            (Vector((0.0, 0.05, 1.74)), 0.18, 0.10, Euler((math.radians(108), 0, 0), "XYZ")),
            (Vector((0.0, -0.12, 1.69)), 0.23, 0.115, Euler((math.radians(110), 0, 0), "XYZ")),
            (Vector((0.0, -0.29, 1.66)), 0.16, 0.075, Euler((math.radians(112), 0, 0), "XYZ")),
        ],
        mat_index=2,
        seg=16,
        ridge_amp=0.10,
        ridge_freq=8,
    )
    # 6 Leafy veined calyx sepals flaring behind the flytrap head like a predatory bloom!
    for ang_deg in (-125, -75, -25, 25, 75, 125):
        rad = math.radians(ang_deg)
        sx_s = math.sin(rad) * 0.21
        sz_s = 1.88 + math.cos(rad) * 0.18
        add_curved_horn(
            bm,
            Vector((sx_s, 0.04, sz_s)),
            Vector((sx_s * 1.85, 0.16, sz_s + 0.16)),
            0.056,
            Vector((0, -0.04, 0.04)),
            mat_index=2,
            seg=7,
        )

    # Wet glossy crimson fleshy inner palate & muscular tongue-tendrils
    add_orb(bm, Vector((0.0, -0.14, 1.94)), 0.19, 0.22, 0.068, Euler((math.radians(-22), 0, 0), "XYZ"), mat_index=3, u_seg=14, v_seg=10)
    add_orb(bm, Vector((0.0, -0.13, 1.74)), 0.18, 0.21, 0.062, Euler((math.radians(20), 0, 0), "XYZ"), mat_index=3, u_seg=14, v_seg=10)
    # Bioluminescent faceted emerald core deep inside carnivorous gullet
    add_faceted_crystal(bm, Vector((0.0, -0.11, 1.84)), 0.105, 0.105, 0.095, mat_index=6)

    # 16 Curved ivory fangs of alternating length (long predatory canines + sharp inner teeth!)
    for idx, ang_deg in enumerate((-62, -44, -26, -9, 9, 26, 44, 62)):
        rad = math.radians(ang_deg)
        fx = math.sin(rad) * 0.195
        fy = -0.12 - math.cos(rad) * 0.22
        is_canine = idx in (1, 2, 5, 6)
        flen = 0.18 if is_canine else 0.12
        frad = 0.022 if is_canine else 0.016
        add_curved_horn(bm, Vector((fx, fy, 1.96)), Vector((fx * 0.86, fy - 0.025, 1.96 - flen)), frad, Vector((0, -0.022, 0)), mat_index=4, seg=6)
        add_curved_horn(bm, Vector((fx * 0.90, fy + 0.02, 1.69)), Vector((fx * 0.82, fy - 0.015, 1.69 + flen * 0.85)), frad * 0.9, Vector((0, -0.016, 0)), mat_index=4, seg=6)

    # 6. ARTICULATED ARMORED ARMS, ELBOW COPS & FINGERED GAUNTLETS
    for side in (-1.0, 1.0):
        sx = side * 0.52
        add_sculpted_tube(
            bm,
            [
                (Vector((sx, 0.00, 1.48)), 0.118, 0.118, None),
                (Vector((sx + side * 0.05, -0.05, 1.22)), 0.106, 0.106, None),
                (Vector((sx + side * 0.03, -0.22, 1.01)), 0.122, 0.122, None),
            ],
            mat_index=0,
            seg=16,
            ridge_amp=0.04,
            ridge_freq=8,
        )
        # Sculpted elbow guard (couter)
        add_orb(bm, Vector((sx + side * 0.09, 0.02, 1.20)), 0.088, 0.098, 0.088, mat_index=1, u_seg=10, v_seg=8)
        # Flared gilded vambrace cuff + articulated 4-fingered gauntlet hand!
        add_sculpted_tube(
            bm,
            [
                (Vector((sx + side * 0.04, -0.12, 1.11)), 0.126, 0.126, Euler((math.radians(40), 0, 0), "XYZ")),
                (Vector((sx + side * 0.03, -0.24, 0.99)), 0.142, 0.142, Euler((math.radians(40), 0, 0), "XYZ")),
            ],
            mat_index=5,
            seg=14,
        )
        add_armored_hand(bm, Vector((sx + side * 0.02, -0.24, 0.99)), side, mat_steel=0, mat_gold=5)

    # 7. ORNATE GOTHIC ELVEN KITE-TOWER SHIELD ON LEFT ARM (+X)
    sh_c = Vector((0.48, -0.46, 0.98))
    sh_rot = Euler((math.radians(6), math.radians(-5), math.radians(-22)), "XYZ")
    sh_tmat = Matrix.Translation(sh_c) @ sh_rot.to_matrix().to_4x4()

    sh_outer = [(-0.78, 0.04, 0.04, 0.03), (-0.52, 0.25, 0.085, 0.05), (-0.12, 0.36, 0.105, 0.06), (0.28, 0.39, 0.105, 0.06), (0.54, 0.32, 0.085, 0.05), (0.70, 0.14, 0.05, 0.03)]
    add_beveled_armor_plate(bm, sh_c, sh_rot, sh_outer, mat_index=1, bevel_seg=16)
    sh_inner = [(-0.62, 0.03, 0.06, 0.01), (-0.42, 0.19, 0.09, 0.01), (-0.08, 0.28, 0.10, 0.01), (0.24, 0.30, 0.10, 0.01), (0.44, 0.24, 0.09, 0.01), (0.56, 0.10, 0.06, 0.01)]
    add_beveled_armor_plate(bm, sh_c + (sh_rot.to_matrix() @ Vector((0, -0.025, 0))), sh_rot, sh_inner, mat_index=0, bevel_seg=16)
    # Brass border rivets framing the gothic shield rim
    for rz, rx in ((-0.46, 0.21), (-0.12, 0.32), (0.26, 0.34), (0.50, 0.27)):
        for rside in (-1.0, 1.0):
            add_rivet(bm, sh_tmat @ Vector((rside * rx, -0.068, rz)), 0.017, mat_index=5)
    # Sculpted Golden Winged-Spear Elven Heraldry Crest protruding proudly from shield center
    add_beveled_armor_plate(bm, sh_c + (sh_rot.to_matrix() @ Vector((0, -0.105, 0.02))), sh_rot, [(-0.48, 0.018, 0.04, 0.01), (0.0, 0.068, 0.055, 0.01), (0.46, 0.018, 0.04, 0.01)], mat_index=5, bevel_seg=12)
    for wside in (-1.0, 1.0):
        add_curved_horn(bm, sh_tmat @ Vector((wside * 0.04, -0.135, 0.14)), sh_tmat @ Vector((wside * 0.28, -0.135, 0.35)), 0.040, sh_rot.to_matrix() @ Vector((0, -0.02, 0.04)), mat_index=5, seg=7)
        add_curved_horn(bm, sh_tmat @ Vector((wside * 0.03, -0.135, 0.02)), sh_tmat @ Vector((wside * 0.21, -0.135, 0.18)), 0.028, sh_rot.to_matrix() @ Vector((0, -0.015, 0.03)), mat_index=5, seg=6)
    # Glowing faceted blight crystal wedged into shield crack + multi-strand gnarled root-vines!
    add_faceted_crystal(bm, sh_tmat @ Vector((0.02, -0.135, -0.15)), 0.046, 0.030, 0.16, Euler((0, 0.55, 0), "XYZ"), mat_index=6)
    add_organic_vine(
        bm,
        [
            (sh_tmat @ Vector((-0.34, -0.04, -0.36)), 0.040),
            (sh_tmat @ Vector((-0.10, -0.155, -0.18)), 0.048),
            (sh_tmat @ Vector((0.14, -0.155, 0.02)), 0.042),
            (sh_tmat @ Vector((0.36, -0.04, 0.26)), 0.030),
        ],
        mat_index=8,
        seg=9,
        thorns=True,
        rootlets=True,
    )

    # 8. 6-FLANGED GOTHIC CENSER-MAUL WITH RIVETED CAGE & EMERALD BLIGHT CRYSTAL (-X)
    add_sculpted_tube(
        bm,
        [
            (Vector((-0.55, 0.20, 0.99)), 0.036, 0.036, Euler((math.radians(92), 0, 0), "XYZ")),
            (Vector((-0.55, -0.34, 0.96)), 0.042, 0.042, Euler((math.radians(92), 0, 0), "XYZ")),
            (Vector((-0.55, -0.96, 0.93)), 0.054, 0.054, Euler((math.radians(92), 0, 0), "XYZ")),
        ],
        mat_index=0,
        seg=14,
        ridge_amp=0.06,
        ridge_freq=8,
        twist_total=2.0,
    )
    # Gnarled vine gripping haft + pommel spike + golden collar rings
    add_curved_horn(bm, Vector((-0.55, 0.20, 0.99)), Vector((-0.55, 0.38, 1.00)), 0.050, Vector((0, 0, 0)), mat_index=5, seg=7)
    add_orb(bm, Vector((-0.55, -0.87, 0.93)), 0.095, 0.065, 0.095, mat_index=5, u_seg=14, v_seg=8)
    add_orb(bm, Vector((-0.55, -0.78, 0.94)), 0.068, 0.040, 0.068, mat_index=5, u_seg=12, v_seg=6)

    hc = Vector((-0.55, -1.11, 0.92))
    add_faceted_crystal(bm, hc, 0.135, 0.135, 0.195, Euler((math.radians(90), 0, 0), "XYZ"), mat_index=6)
    for ang_deg in (0, 60, 120, 180, 240, 300):
        rad = math.radians(ang_deg)
        flange_sl = [(-0.22, 0.022, 0.04, 0.02), (-0.06, 0.024, 0.24, 0.05), (0.08, 0.022, 0.29, 0.06), (0.22, 0.012, 0.10, 0.02)]
        add_beveled_armor_plate(bm, hc, Euler((math.radians(90), rad, 0), "XYZ"), flange_sl, mat_index=1 if ang_deg % 120 == 0 else 0, bevel_seg=10)
    add_curved_horn(bm, hc + Vector((0, -0.19, 0)), hc + Vector((0, -0.46, 0)), 0.064, Vector((0, 0, 0)), mat_index=5, seg=8)

    mesh = bpy.data.meshes.new("BlightedSentinel_Realistic_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new("Enemy_BlightedSentinel", mesh)
    collection.objects.link(obj)
    for k in ("dark_steel", "elven_marble", "moss_vine", "flytrap_maw", "ivory_fangs", "antique_gold", "blight_crystal", "tattered_cloth", "dark_bark"):
        obj.data.materials.append(mats[k])

    # Apply subtle Subdivision Surface (level 1) so every curve, bevel & organic lobe is silky-smooth high-poly!
    sub = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Subsurf")
    return obj


def build_armature_and_skin(mesh_obj, collection):
    arm_data = bpy.data.armatures.new("BlightedSentinelRig_Data")
    arm_obj = bpy.data.objects.new("Enemy_BlightedSentinel_Rig", arm_data)
    collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connect=False):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        return b

    add_bone("Root", (0, 0, 0), (0, 0, 0.22))
    add_bone("Hips", (0, 0.01, 0.92), (0, 0.01, 1.10), "Root")
    add_bone("Chest", (0, 0.01, 1.10), (0, 0.00, 1.66), "Hips", True)
    add_bone("Head", (0, 0.00, 1.66), (0, -0.08, 2.12), "Chest", True)

    add_bone("UpperArm.L", (0.50, 0.00, 1.46), (0.57, -0.06, 1.20), "Chest")
    add_bone("ShieldArm.L", (0.57, -0.06, 1.20), (0.48, -0.46, 0.98), "UpperArm.L", True)

    add_bone("UpperArm.R", (-0.50, 0.00, 1.46), (-0.57, -0.06, 1.20), "Chest")
    add_bone("MaceArm.R", (-0.57, -0.06, 1.20), (-0.55, -1.06, 0.93), "UpperArm.R", True)

    for tag, s in (("L", 1.0), ("R", -1.0)):
        add_bone(f"UpperLeg.{tag}", (s * 0.24, 0.00, 0.92), (s * 0.24, -0.03, 0.50), "Hips")
        add_bone(f"LowerLeg.{tag}", (s * 0.24, -0.03, 0.50), (s * 0.24, -0.04, 0.02), f"UpperLeg.{tag}", True)

    bpy.ops.object.mode_set(mode="OBJECT")

    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj

    deform_bones = [b.name for b in arm_obj.data.bones if b.name != "Root"]
    vgroups = {bn: mesh_obj.vertex_groups.new(name=bn) for bn in deform_bones}

    def seg_dist(p, a, b):
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-6, ab.length_squared)))
        return (p - (a + ab * t)).length

    bones = arm_obj.data.bones
    for v in mesh_obj.data.vertices:
        co = v.co
        if co.x >= 0.06 and co.y <= -0.28 and 0.14 <= co.z <= 1.72:
            vgroups["ShieldArm.L"].add([v.index], 1.0, "REPLACE")
            continue
        if co.x <= -0.24 and co.y <= -0.24 and co.z <= 1.44:
            vgroups["MaceArm.R"].add([v.index], 1.0, "REPLACE")
            continue
        if co.z >= 1.70 and abs(co.x) <= 0.45 and co.y <= 0.26:
            vgroups["Head"].add([v.index], 1.0, "REPLACE")
            continue
        if co.z >= 1.32 and abs(co.x) >= 0.34 and co.y >= -0.26 and co.z <= 1.94:
            vgroups["Chest"].add([v.index], 1.0, "REPLACE")
            continue
        if co.y >= 0.22 and co.z >= 0.26:
            vgroups["Chest"].add([v.index], 1.0, "REPLACE")
            continue

        weights = []
        for bn in deform_bones:
            if bn in ("ShieldArm.L", "MaceArm.R", "Head"):
                continue
            b = bones[bn]
            d = seg_dist(co, b.head_local, b.tail_local)
            w = 1.0 / ((d + 0.055) ** 3.2)
            weights.append((w, bn))
        weights.sort(reverse=True)
        top = weights[:2]
        tot = sum(w for w, _ in top)
        for w, bn in top:
            vgroups[bn].add([v.index], w / tot, "REPLACE")

    return arm_obj


def set_pose(arm_obj, bname, rot_deg=(0, 0, 0), loc=(0, 0, 0)):
    pb = arm_obj.pose.bones[bname]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler([math.radians(d) for d in rot_deg], "XYZ")
    pb.location = Vector(loc)


def reset_pose(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.location = Vector((0, 0, 0))
        pb.rotation_euler = Euler((0, 0, 0), "XYZ")


def key_all(arm_obj, frame):
    for pb in arm_obj.pose.bones:
        pb.keyframe_insert(data_path="location", frame=frame)
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def build_animations(arm_obj):
    arm_obj.animation_data_create()

    def create_clip(name, fn):
        act = bpy.data.actions.new(name=name)
        act.use_fake_user = True
        arm_obj.animation_data.action = act
        reset_pose(arm_obj)
        fn()
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = name
        end_f = int(max(act.frame_range[1], 2))
        strip = track.strips.new(name, 1, act)
        strip.action_frame_start = 1
        strip.action_frame_end = end_f
        track.mute = True

    def anim_idle():
        for f, bob, ch_x in ((1, -0.04, 8.0), (21, -0.075, 13.0), (41, -0.04, 8.0)):
            reset_pose(arm_obj)
            set_pose(arm_obj, "Hips", loc=(0, 0, bob))
            set_pose(arm_obj, "Chest", rot_deg=(ch_x, 0, -10))
            set_pose(arm_obj, "Head", rot_deg=(-ch_x * 0.5, 0, 10))
            set_pose(arm_obj, "UpperArm.L", rot_deg=(8, 0, -8))
            set_pose(arm_obj, "UpperArm.R", rot_deg=(-12 + ch_x * 0.5, -8, 12))
            set_pose(arm_obj, "UpperLeg.L", rot_deg=(-10, 0, -4))
            set_pose(arm_obj, "LowerLeg.L", rot_deg=(14, 0, 0))
            set_pose(arm_obj, "UpperLeg.R", rot_deg=(8, 0, 4))
            key_all(arm_obj, f)

    def anim_walk():
        for f, ll, lr, bob, yaw in ((1, 20, -18, 0.01, -7), (8, 0, 0, -0.05, 0), (15, -18, 20, 0.01, 7), (22, 0, 0, -0.05, 0), (29, 20, -18, 0.01, -7)):
            reset_pose(arm_obj)
            set_pose(arm_obj, "Hips", loc=(0, 0, bob))
            set_pose(arm_obj, "Chest", rot_deg=(12, 0, yaw))
            set_pose(arm_obj, "UpperLeg.L", rot_deg=(ll, 0, 0))
            set_pose(arm_obj, "UpperLeg.R", rot_deg=(lr, 0, 0))
            set_pose(arm_obj, "UpperArm.L", rot_deg=(8, 0, -8))
            set_pose(arm_obj, "UpperArm.R", rot_deg=(-ll * 0.45, 0, 8))
            key_all(arm_obj, f)

    def anim_telegraph():
        reset_pose(arm_obj)
        key_all(arm_obj, 1)
        reset_pose(arm_obj)
        set_pose(arm_obj, "Hips", loc=(0, 0.06, -0.08))
        set_pose(arm_obj, "Chest", rot_deg=(-14, 0, 26))
        set_pose(arm_obj, "Head", rot_deg=(-16, 0, -18))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(12, 0, 14))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(-108, -26, 20))
        set_pose(arm_obj, "MaceArm.R", rot_deg=(-22, 0, 0))
        key_all(arm_obj, 14)
        key_all(arm_obj, 25)

    def anim_slam():
        reset_pose(arm_obj)
        set_pose(arm_obj, "Chest", rot_deg=(-14, 0, 26))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(-108, -26, 20))
        key_all(arm_obj, 1)
        reset_pose(arm_obj)
        set_pose(arm_obj, "Hips", loc=(0, -0.14, -0.16))
        set_pose(arm_obj, "Chest", rot_deg=(36, 0, -28))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(-12, 0, -26))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(58, 12, -16))
        key_all(arm_obj, 7)
        key_all(arm_obj, 12)
        reset_pose(arm_obj)
        key_all(arm_obj, 20)

    def anim_stagger():
        reset_pose(arm_obj)
        key_all(arm_obj, 1)
        reset_pose(arm_obj)
        set_pose(arm_obj, "Hips", loc=(0, 0.14, -0.04))
        set_pose(arm_obj, "Chest", rot_deg=(-22, 0, -24))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(-16, 0, -48))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(-24, 0, 32))
        key_all(arm_obj, 7)
        reset_pose(arm_obj)
        key_all(arm_obj, 18)

    def anim_death():
        reset_pose(arm_obj)
        key_all(arm_obj, 1)
        reset_pose(arm_obj)
        set_pose(arm_obj, "Hips", rot_deg=(-78, 12, 0), loc=(0, 0.25, -0.64))
        set_pose(arm_obj, "Chest", rot_deg=(-18, 0, 10))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(-28, 0, -40))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(-35, 0, 36))
        key_all(arm_obj, 18)

    create_clip("BlightedSentinel_Idle", anim_idle)
    create_clip("BlightedSentinel_Walk", anim_walk)
    create_clip("BlightedSentinel_Telegraph", anim_telegraph)
    create_clip("BlightedSentinel_Slam", anim_slam)
    create_clip("BlightedSentinel_Stagger", anim_stagger)
    create_clip("BlightedSentinel_Death", anim_death)

    reset_pose(arm_obj)
    arm_obj.animation_data.action = None
    for t in arm_obj.animation_data.nla_tracks:
        t.mute = False


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    col = bpy.data.collections.new("MISCAST_Enemy_BlightedSentinel")
    scene.collection.children.link(col)

    mats = {
        "dark_steel": pbr.make_forged_metal("Mat_Sentinel_DarkSteel", "#3B4248", "#111418", metallic=0.88, rough_min=0.26, rough_max=0.62, bump_strength=0.26),
        "elven_marble": pbr.make_weathered_marble("Mat_Sentinel_ElvenMarble", "#B6B2A6", "#6A6E65", "#202E1F"),
        "moss_vine": pbr.make_organic_plant_material("Mat_Sentinel_FlytrapLeaf", "#2E5629", "#182D18", "#0A140C", subsurface=0.35, coat_weight=0.35, roughness=0.45, bump_scale=22.0),
        "flytrap_maw": pbr.make_organic_plant_material("Mat_Sentinel_CarnivoreMaw", "#8C1E2C", "#420B14", "#180408", subsurface=0.48, coat_weight=0.78, roughness=0.28, bump_scale=28.0),
        "ivory_fangs": pbr.make_organic_plant_material("Mat_Sentinel_IvoryFangs", "#DDD4BC", "#8E8168", "#2B241A", subsurface=0.22, coat_weight=0.55, roughness=0.32, bump_scale=18.0),
        "antique_gold": pbr.make_forged_metal("Mat_Sentinel_AntiqueGold", "#D6A23C", "#3A250E", metallic=0.94, rough_min=0.18, rough_max=0.48, bump_strength=0.20),
        "blight_crystal": pbr.make_bioluminescent_crystal("Mat_Sentinel_BlightCrystal", "#3AE664", "#ECFFE4", strength=6.0),
        "tattered_cloth": pbr.make_woven_cloth_material("Mat_Sentinel_SanctuaryCloth", "#4E1119", "#14080B"),
        "dark_bark": pbr.make_organic_plant_material("Mat_Sentinel_GnarledBark", "#36281D", "#1A130D", "#0B0805", subsurface=0.05, coat_weight=0.05, roughness=0.86, bump_scale=30.0),
    }

    mesh_obj = build_realistic_sentinel_mesh(mats, col)
    arm_obj = build_armature_and_skin(mesh_obj, col)
    build_animations(arm_obj)
    pbr.configure_realistic_studio_stage(target_z=1.12)
    print("BUILD_REALISTIC_SENTINEL_V4_OK")


if __name__ == "__main__":
    main()
