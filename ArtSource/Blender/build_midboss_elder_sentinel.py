"""
Procedural Stylized 3D Mid-Boss Builder: MidBoss_ElderSentinel (MISCAST Biome 1 - Room 5)
Design spec (docs/features/enemies/design.md & M2AssetAndSceneBuilder.cs):
  - Penjaga Akar Kuno: towering elite ancient root-and-marble sentinel (~2.58m tall)
  - Sweeping stag-like golden-veined root antlers, broad weathered stone armor split by glowing amber-gold heart core
  - Wields a massive two-handed ancient Root-Halberd (distinct from regular Sentinel's shield+mace!)
  - Grounded at Z=0.0, facing -Y, Chiaroscuro 70/25/5 palette
  - Full Armature + 6 NLA clips: Idle, Walk, TelegraphSlam, Slam, RootWave, Death
"""

import math
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


def srgb_hex_to_linear(hex_rgb, alpha=1.0):
    clean = hex_rgb.strip().lstrip("#")
    r = int(clean[0:2], 16) / 255.0
    g = int(clean[2:4], 16) / 255.0
    b = int(clean[4:6], 16) / 255.0

    def ch(x):
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return (ch(r), ch(g), ch(b), alpha)


def make_mat(name, hex_rgb, roughness=0.84, metallic=0.0, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    lin = srgb_hex_to_linear(hex_rgb, 1.0)
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = lin
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if emission_strength > 0.0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = lin
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.diffuse_color = lin
    return mat


def add_lofted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=0, seg=14):
    ring_verts = []
    for item in rings:
        center, rx, ry = item[0], item[1], item[2]
        rot = item[3] if len(item) > 3 and item[3] is not None else Euler((0, 0, 0), "XYZ")
        rmat = rot.to_matrix()
        verts = []
        for i in range(seg):
            ang = (2.0 * math.pi * i) / seg
            local = Vector((math.cos(ang) * rx, math.sin(ang) * ry, 0.0))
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


def add_branch(bm, pts_r, mat_index=0, seg=8):
    rings = []
    for i, (pt, rad) in enumerate(pts_r):
        direction = (pts_r[i + 1][0] - pt).normalized() if i < len(pts_r) - 1 else (pt - pts_r[i - 1][0]).normalized()
        rot = direction.to_track_quat("Z", "Y").to_euler()
        rings.append((pt, rad, rad * 0.85, rot))
    add_lofted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=mat_index, seg=seg)


def add_uv_orb(bm, center, rx, ry, rz, rot_euler=None, mat_index=0, u_seg=12, v_seg=8):
    res = bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=1.0)
    verts = res["verts"]
    rmat = rot_euler.to_matrix().to_4x4() if rot_euler else Matrix.Identity(4)
    mat = Matrix.Translation(center) @ rmat @ Matrix.Diagonal((rx, ry, rz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_index


def add_spike(bm, base, tip, r_base, mat_index=0, seg=6):
    axis = tip - base
    if axis.length < 1e-5:
        return
    rot = axis.normalized().to_track_quat("Z", "Y").to_euler()
    rmat = rot.to_matrix()
    mid = base.lerp(tip, 0.52)
    r0 = [bm.verts.new(base + (rmat @ Vector((math.cos(2 * math.pi * i / seg) * r_base, math.sin(2 * math.pi * i / seg) * r_base * 0.85, 0.0)))) for i in range(seg)]
    r1 = [bm.verts.new(mid + (rmat @ Vector((math.cos(2 * math.pi * i / seg) * r_base * 0.45, math.sin(2 * math.pi * i / seg) * r_base * 0.38, 0.0)))) for i in range(seg)]
    vt = bm.verts.new(tip)
    for i in range(seg):
        ni = (i + 1) % seg
        f1 = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
        f1.material_index = mat_index
        f2 = bm.faces.new((r1[i], r1[ni], vt))
        f2.material_index = mat_index


def build_elder_sentinel_mesh(mats, collection):
    # 0=ancient_bark, 1=weathered_marble, 2=dark_moss, 3=gold_bronze, 4=amber_core, 5=obsidian_blade
    bm = bmesh.new()

    # 1. Towering Stone-and-Root Pillar Legs grounded cleanly at Z=0.0 (Z: 0.00 .. 1.08)
    for side in (-1.0, 1.0):
        sx = side * 0.27
        foot_rings = [
            (Vector((sx, -0.08, 0.00)), 0.155, 0.215, None),
            (Vector((sx, -0.06, 0.12)), 0.145, 0.190, None),
            (Vector((sx, -0.01, 0.22)), 0.138, 0.145, None),
        ]
        add_lofted_tube(bm, foot_rings, mat_index=0, seg=10)
        # Forward root toe-spurs
        for t_off in (-0.07, 0.07):
            add_spike(bm, Vector((sx + t_off, -0.18, 0.06)), Vector((sx + t_off * 1.25, -0.32, 0.004)), 0.036, mat_index=0, seg=5)

        leg_rings = [
            (Vector((sx, 0.00, 0.20)), 0.145, 0.155, None),
            (Vector((sx, -0.02, 0.56)), 0.175, 0.185, None),
            (Vector((sx, 0.00, 0.88)), 0.185, 0.175, None),
            (Vector((sx * 0.88, 0.02, 1.12)), 0.195, 0.185, None),
        ]
        add_lofted_tube(bm, leg_rings, mat_index=1, seg=12)
        add_uv_orb(bm, Vector((sx, -0.175, 0.59)), 0.12, 0.085, 0.145, mat_index=3, u_seg=10, v_seg=6)

    # 2. Pelvis + Ancient Tasset Drape & Golden Seal Belt
    add_lofted_tube(
        bm,
        [
            (Vector((0.0, 0.02, 1.00)), 0.43, 0.29, None),
            (Vector((0.0, 0.02, 1.22)), 0.39, 0.27, None),
        ],
        mat_index=0,
        seg=14,
    )
    add_lofted_tube(
        bm,
        [
            (Vector((0.0, 0.02, 1.14)), 0.425, 0.30, None),
            (Vector((0.0, 0.02, 1.23)), 0.430, 0.305, None),
        ],
        mat_index=3,
        seg=14,
    )
    # Front split moss-and-marble kilt
    for side in (-1.0, 1.0):
        add_lofted_tube(
            bm,
            [
                (Vector((side * 0.14, -0.26, 0.66)), 0.075, 0.028, None),
                (Vector((side * 0.15, -0.28, 0.90)), 0.125, 0.042, None),
                (Vector((side * 0.14, -0.26, 1.14)), 0.135, 0.048, None),
            ],
            mat_index=2,
            seg=8,
        )

    # 3. Massive Broad Chest Split by Glowing Amber-Gold Ancient Heart Core (Z: 1.20 .. 2.02)
    add_lofted_tube(
        bm,
        [
            (Vector((0.0, 0.03, 1.20)), 0.38, 0.28, None),
            (Vector((0.0, 0.02, 1.50)), 0.52, 0.35, None),
            (Vector((0.0, 0.00, 1.82)), 0.62, 0.38, None),
            (Vector((0.0, 0.02, 2.02)), 0.44, 0.29, None),
        ],
        mat_index=1,
        seg=14,
    )
    # Recessed hollow dark cavity + glowing amber-gold heart core on chest center!
    add_uv_orb(bm, Vector((0.0, -0.28, 1.62)), 0.19, 0.11, 0.22, mat_index=0, u_seg=12, v_seg=8)
    add_uv_orb(bm, Vector((0.0, -0.33, 1.62)), 0.135, 0.115, 0.165, mat_index=4, u_seg=14, v_seg=10)

    # Braided ancient root ribs crisscrossing chest around glowing heart
    for side in (-1.0, 1.0):
        add_branch(
            bm,
            [
                (Vector((side * 0.46, -0.14, 1.88)), 0.062),
                (Vector((side * 0.22, -0.34, 1.72)), 0.056),
                (Vector((side * 0.18, -0.33, 1.48)), 0.052),
                (Vector((side * 0.36, -0.20, 1.24)), 0.044),
            ],
            mat_index=0,
            seg=8,
        )
        # Massive layered bronze-rimmed ancient stone pauldrons with moss ridges
        p_rot = Euler((0.0, side * math.radians(24), 0.0), "XYZ")
        add_uv_orb(bm, Vector((side * 0.64, 0.00, 1.88)), 0.29, 0.30, 0.19, p_rot, mat_index=1, u_seg=12, v_seg=8)
        add_uv_orb(bm, Vector((side * 0.68, 0.00, 1.97)), 0.23, 0.24, 0.08, p_rot, mat_index=2, u_seg=10, v_seg=6)
        add_uv_orb(bm, Vector((side * 0.74, -0.08, 1.78)), 0.18, 0.22, 0.07, p_rot, mat_index=3, u_seg=10, v_seg=6)
        # Shoulder root-horn crest
        add_spike(bm, Vector((side * 0.62, 0.06, 1.98)), Vector((side * 0.88, 0.16, 2.34)), 0.064, mat_index=0, seg=6)

    # 4. ELDER GUARDIAN HELM + MAJESTIC GOLDEN-VEINED STAG ANTLERS (Z: 2.00 .. 2.68)
    add_lofted_tube(
        bm,
        [
            (Vector((0.0, 0.02, 1.98)), 0.22, 0.20, None),
            (Vector((0.0, -0.02, 2.22)), 0.21, 0.22, None),
            (Vector((0.0, 0.00, 2.38)), 0.14, 0.15, None),
        ],
        mat_index=1,
        seg=12,
    )
    # Dark carved faceplate with glowing golden visor eyes
    add_uv_orb(bm, Vector((0.0, -0.18, 2.20)), 0.14, 0.09, 0.16, mat_index=0, u_seg=10, v_seg=8)
    for side in (-1.0, 1.0):
        add_uv_orb(bm, Vector((side * 0.065, -0.255, 2.22)), 0.036, 0.020, 0.018, mat_index=4, u_seg=8, v_seg=6)
        # Majestic branching ancient stag root antlers (sweeping wide & tall to 2.68m!)
        main_antler = [
            (Vector((side * 0.13, -0.02, 2.30)), 0.052),
            (Vector((side * 0.34, 0.04, 2.48)), 0.038),
            (Vector((side * 0.52, 0.10, 2.66)), 0.020),
            (Vector((side * 0.60, 0.12, 2.74)), 0.009),
        ]
        add_branch(bm, main_antler, mat_index=0, seg=7)
        # Inner golden-tipped antler tines
        add_spike(bm, Vector((side * 0.28, 0.02, 2.44)), Vector((side * 0.22, -0.08, 2.68)), 0.026, mat_index=3, seg=5)
        add_spike(bm, Vector((side * 0.44, 0.08, 2.58)), Vector((side * 0.48, -0.06, 2.78)), 0.022, mat_index=3, seg=5)

    # 5. Powerful Stone-and-Root Arms
    for side in (-1.0, 1.0):
        sx = side * 0.64
        add_lofted_tube(
            bm,
            [
                (Vector((sx, 0.00, 1.78)), 0.145, 0.145, None),
                (Vector((sx + side * 0.06, -0.08, 1.44)), 0.132, 0.132, None),
                (Vector((sx - side * 0.02, -0.28, 1.18)), 0.142, 0.142, None),
            ],
            mat_index=0,
            seg=12,
        )
        # Golden bracer cuffs
        add_lofted_tube(
            bm,
            [
                (Vector((sx + side * 0.02, -0.18, 1.30)), 0.148, 0.148, None),
                (Vector((sx - side * 0.01, -0.27, 1.18)), 0.155, 0.155, None),
            ],
            mat_index=3,
            seg=10,
        )

    # 6. MASSIVE ANCIENT ROOT-HALBERD held in Right Hand (-X)
    shaft_pts = [
        (Vector((-0.62, 0.42, 1.24)), 0.044),
        (Vector((-0.62, -0.28, 1.18)), 0.050),
        (Vector((-0.62, -1.10, 1.10)), 0.056),
        (Vector((-0.62, -1.68, 1.05)), 0.048),
    ]
    add_branch(bm, shaft_pts, mat_index=0, seg=9)
    # Golden collar + wicked curved obsidian-stone crescent axe blade + spear tip
    add_uv_orb(bm, Vector((-0.62, -1.32, 1.08)), 0.095, 0.095, 0.095, mat_index=3, u_seg=10, v_seg=8)
    add_spike(bm, Vector((-0.62, -1.62, 1.05)), Vector((-0.62, -2.06, 1.02)), 0.068, mat_index=5, seg=6)
    # Crescent halberd axe head pointing downward (-Z) and forward (-Y)
    blade_rings = [
        (Vector((-0.62, -1.18, 1.04)), 0.028, 0.08, Euler((math.radians(90), 0, 0), "XYZ")),
        (Vector((-0.62, -1.38, 0.86)), 0.022, 0.24, Euler((math.radians(90), 0, 0), "XYZ")),
        (Vector((-0.62, -1.56, 0.72)), 0.014, 0.22, Euler((math.radians(90), 0, 0), "XYZ")),
        (Vector((-0.62, -1.66, 0.62)), 0.006, 0.07, Euler((math.radians(90), 0, 0), "XYZ")),
    ]
    add_lofted_tube(bm, blade_rings, mat_index=5, seg=8)
    # Glowing amber rune inlaid along blade spine
    add_uv_orb(bm, Vector((-0.62, -1.38, 0.92)), 0.036, 0.14, 0.045, mat_index=4, u_seg=8, v_seg=6)

    mesh = bpy.data.meshes.new("ElderSentinel_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new("MidBoss_ElderSentinel", mesh)
    collection.objects.link(obj)
    for k in ("ancient_bark", "weathered_marble", "dark_moss", "gold_bronze", "amber_core", "obsidian_blade"):
        obj.data.materials.append(mats[k])
    return obj


def build_armature_and_skin(mesh_obj, collection):
    arm_data = bpy.data.armatures.new("ElderSentinelRig_Data")
    arm_obj = bpy.data.objects.new("MidBoss_ElderSentinel_Rig", arm_data)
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

    add_bone("Root", (0, 0, 0), (0, 0, 0.26))
    add_bone("Hips", (0, 0.02, 1.08), (0, 0.02, 1.28), "Root")
    add_bone("Chest", (0, 0.02, 1.28), (0, 0.00, 1.98), "Hips", True)
    add_bone("Head", (0, 0.00, 1.98), (0, 0.00, 2.52), "Chest", True)

    add_bone("UpperArm.L", (0.62, 0.00, 1.78), (0.68, -0.08, 1.44), "Chest")
    add_bone("ForeArm.L", (0.68, -0.08, 1.44), (0.62, -0.28, 1.18), "UpperArm.L", True)

    add_bone("UpperArm.R", (-0.62, 0.00, 1.78), (-0.68, -0.08, 1.44), "Chest")
    add_bone("HalberdArm.R", (-0.68, -0.08, 1.44), (-0.62, -1.45, 1.06), "UpperArm.R", True)

    for tag, s in (("L", 1.0), ("R", -1.0)):
        add_bone(f"UpperLeg.{tag}", (s * 0.27, 0.00, 1.08), (s * 0.27, -0.02, 0.56), "Hips")
        add_bone(f"LowerLeg.{tag}", (s * 0.27, -0.02, 0.56), (s * 0.27, -0.02, 0.02), f"UpperLeg.{tag}", True)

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
        # Lock Halberd strictly to HalberdArm.R, Head+Antlers to Head, Pauldrons to Chest
        if co.x <= -0.42 and (co.y <= -0.34 or (co.y >= 0.16 and 0.98 <= co.z <= 1.38)):
            vgroups["HalberdArm.R"].add([v.index], 1.0, "REPLACE")
            continue
        if co.z >= 2.02 and abs(co.x) <= 0.68:
            vgroups["Head"].add([v.index], 1.0, "REPLACE")
            continue
        if co.z >= 1.72 and abs(co.x) >= 0.42 and co.y >= -0.30:
            vgroups["Chest"].add([v.index], 1.0, "REPLACE")
            continue

        weights = []
        for bn in deform_bones:
            if bn in ("HalberdArm.R", "Head"):
                continue
            b = bones[bn]
            d = seg_dist(co, b.head_local, b.tail_local)
            w = 1.0 / ((d + 0.06) ** 3.2)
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
        for f, bob, ch_x in ((1, 0.0, 0.0), (23, -0.03, 4.0), (45, 0.0, 0.0)):
            reset_pose(arm_obj)
            set_pose(arm_obj, "Hips", loc=(0, 0, bob))
            set_pose(arm_obj, "Chest", rot_deg=(ch_x, 0, -6))
            set_pose(arm_obj, "Head", rot_deg=(-ch_x * 0.6, 0, 6))
            set_pose(arm_obj, "UpperArm.R", rot_deg=(-8, 0, 8))
            set_pose(arm_obj, "UpperArm.L", rot_deg=(10, 0, -10))
            key_all(arm_obj, f)

    def anim_walk():
        for f, ll, lr, bob, yaw in ((1, 18, -16, 0.03, -6), (9, 0, 0, -0.03, 0), (17, -16, 18, 0.03, 6), (25, 0, 0, -0.03, 0), (33, 18, -16, 0.03, -6)):
            reset_pose(arm_obj)
            set_pose(arm_obj, "Hips", loc=(0, 0, bob))
            set_pose(arm_obj, "Chest", rot_deg=(7, 0, yaw))
            set_pose(arm_obj, "UpperLeg.L", rot_deg=(ll, 0, 0))
            set_pose(arm_obj, "UpperLeg.R", rot_deg=(lr, 0, 0))
            set_pose(arm_obj, "UpperArm.L", rot_deg=(-ll * 0.6, 0, -10))
            set_pose(arm_obj, "UpperArm.R", rot_deg=(ll * 0.4 - 6, 0, 8))
            key_all(arm_obj, f)

    def anim_telegraph_slam():
        reset_pose(arm_obj)
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "Hips", loc=(0, 0.08, -0.08))
        set_pose(arm_obj, "Chest", rot_deg=(-18, 0, 30))
        set_pose(arm_obj, "Head", rot_deg=(-16, 0, -20))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(-112, -22, 18))
        set_pose(arm_obj, "HalberdArm.R", rot_deg=(-18, 0, 0))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(-36, 16, -24))
        key_all(arm_obj, 14)
        key_all(arm_obj, 23)

    def anim_slam():
        reset_pose(arm_obj)
        set_pose(arm_obj, "Chest", rot_deg=(-18, 0, 30))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(-112, -22, 18))
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "Hips", loc=(0, -0.18, -0.18))
        set_pose(arm_obj, "Chest", rot_deg=(36, 0, -32))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(62, 14, -22))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(28, 0, -32))
        key_all(arm_obj, 7)
        key_all(arm_obj, 13)

        reset_pose(arm_obj)
        key_all(arm_obj, 22)

    def anim_root_wave():
        # Stomps left fist / channels shockwave forward through the ground
        reset_pose(arm_obj)
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "Hips", loc=(0, 0.04, 0.06))
        set_pose(arm_obj, "Chest", rot_deg=(-20, 0, -14))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(-75, 22, -18))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(-35, -15, 16))
        key_all(arm_obj, 10)

        reset_pose(arm_obj)
        set_pose(arm_obj, "Hips", loc=(0, -0.10, -0.22))
        set_pose(arm_obj, "Chest", rot_deg=(32, 0, 12))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(68, -10, 12))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(32, 0, 22))
        key_all(arm_obj, 16)

        reset_pose(arm_obj)
        key_all(arm_obj, 26)

    def anim_death():
        reset_pose(arm_obj)
        key_all(arm_obj, 1)
        reset_pose(arm_obj)
        set_pose(arm_obj, "Hips", rot_deg=(82, 0, 14), loc=(0, -0.32, -0.78))
        set_pose(arm_obj, "Chest", rot_deg=(16, 0, -12))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(42, 0, -38))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(38, 0, 42))
        key_all(arm_obj, 20)

    create_clip("ElderSentinel_Idle", anim_idle)
    create_clip("ElderSentinel_Walk", anim_walk)
    create_clip("ElderSentinel_TelegraphSlam", anim_telegraph_slam)
    create_clip("ElderSentinel_Slam", anim_slam)
    create_clip("ElderSentinel_RootWave", anim_root_wave)
    create_clip("ElderSentinel_Death", anim_death)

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

    col = bpy.data.collections.new("MISCAST_MidBoss_ElderSentinel")
    scene.collection.children.link(col)

    mats = {
        "ancient_bark": make_mat("Mat_Elder_Bark", "#28211A", roughness=0.90),
        "weathered_marble": make_mat("Mat_Elder_Marble", "#7E8578", roughness=0.76),
        "dark_moss": make_mat("Mat_Elder_DarkMoss", "#263F24", roughness=0.88),
        "gold_bronze": make_mat("Mat_Elder_GoldBronze", "#C7993A", roughness=0.38, metallic=0.68),
        "amber_core": make_mat("Mat_Elder_AmberCore", "#F0B83C", roughness=0.22, emission_strength=3.0),
        "obsidian_blade": make_mat("Mat_Elder_ObsidianBlade", "#1B1E26", roughness=0.32, metallic=0.45),
    }

    mesh_obj = build_elder_sentinel_mesh(mats, col)
    arm_obj = build_armature_and_skin(mesh_obj, col)
    build_animations(arm_obj)
    print("BUILD_ELDER_SENTINEL_OK")


if __name__ == "__main__":
    main()
