"""
Procedural Stylized 3D Biome 1 Boss Builder: Boss_Titania (MISCAST Biome 1 - Room 10)
Design spec (docs/features/enemies/design.md & M2AssetAndSceneBuilder.cs):
  - Titania, Arch-Dryad yang Layu (~3.10m tall, ~1.8x Hero height!)
  - Regal tragic withered fairy-queen silhouette: layered jagged wilted-petal gown sweeping down to Z=0.0,
    slender dark-bark corset torso with glowing emerald spirit-core heart, pale porcelain dryad mask-face,
    towering symmetrical horned branch-and-withered-petal crown, sweeping ethereal vine-whip sleeves/arms!
  - Chiaroscuro 70/25/5 palette: deep obsidian-bark & dark pine shadow gown, dusty faded-sage & muted maroon inner petals,
    radiant emerald-blight spirit heart (#56F298) + pale gold filigree crown accents
  - Full Armature + 7 NLA clips: Idle, FloatMove, Telegraph, VineSweep, SporeBarrage, Phase2Roar, Death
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


def add_lofted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=0, seg=16):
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
        rings.append((pt, rad, rad * 0.80, rot))
    add_lofted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=mat_index, seg=seg)


def add_petal_fin(bm, base, mid, tip, width, mat_index=2):
    """Sculpted curved withered flower petal / cloak fin."""
    axis = (tip - base).normalized()
    side = axis.cross(Vector((0, 0, 1)))
    if side.length < 1e-4:
        side = Vector((1, 0, 0))
    side.normalize()
    normal = side.cross(axis).normalized()

    p0 = bm.verts.new(base - side * (width * 0.35))
    p1 = bm.verts.new(base + side * (width * 0.35))
    m0 = bm.verts.new(mid - side * (width * 0.55) + normal * 0.03)
    m1 = bm.verts.new(mid + normal * 0.06)
    m2 = bm.verts.new(mid + side * (width * 0.55) + normal * 0.03)
    t0 = bm.verts.new(tip)

    for tri in ((p0, p1, m1), (p0, m1, m0), (p1, m2, m1), (m0, m1, t0), (m1, m2, t0)):
        f = bm.faces.new(tri)
        f.material_index = mat_index


def add_uv_orb(bm, center, rx, ry, rz, rot_euler=None, mat_index=0, u_seg=12, v_seg=8):
    res = bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=1.0)
    verts = res["verts"]
    rmat = rot_euler.to_matrix().to_4x4() if rot_euler else Matrix.Identity(4)
    mat = Matrix.Translation(center) @ rmat @ Matrix.Diagonal((rx, ry, rz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_index


def build_titania_mesh(mats, collection):
    # 0=dark_bark, 1=withered_sage, 2=wilted_maroon, 3=porcelain_skin, 4=emerald_core, 5=gold_filigree
    bm = bmesh.new()

    # 1. Sweeping Layered Withered-Petal Gown (Z: 0.00 .. 1.48) - iconic floating fairy queen silhouette!
    gown_rings = [
        (Vector((0.0, 0.06, 0.00)), 0.72, 0.68, None),
        (Vector((0.0, 0.04, 0.24)), 0.64, 0.60, None),
        (Vector((0.0, 0.02, 0.56)), 0.50, 0.46, None),
        (Vector((0.0, 0.01, 0.92)), 0.36, 0.32, None),
        (Vector((0.0, 0.00, 1.24)), 0.25, 0.22, None),
        (Vector((0.0, 0.00, 1.46)), 0.19, 0.17, None),
    ]
    add_lofted_tube(bm, gown_rings, cap_start=True, cap_end=True, mat_index=0, seg=18)

    # 8 Overlapping Sculpted Withered Rose-Petal Skirt Layers radiating around gown
    for i in range(8):
        ang = math.radians(i * 45.0 + 22.5)
        dx, dy = math.sin(ang), math.cos(ang)
        mat_i = 1 if i % 2 == 0 else 2
        base = Vector((dx * 0.22, dy * 0.22, 1.38))
        mid = Vector((dx * 0.56, dy * 0.56, 0.72))
        tip = Vector((dx * 0.84, dy * 0.84 + 0.05, 0.08))
        add_petal_fin(bm, base, mid, tip, width=0.46, mat_index=mat_i)

    # Trailing root-tendril hem tendrils touching Z=0.0
    for deg in (-120, -60, 0, 60, 120, 180):
        rad = math.radians(deg)
        dx, dy = math.sin(rad), math.cos(rad)
        add_branch(
            bm,
            [
                (Vector((dx * 0.24, dy * 0.24, 1.26)), 0.045),
                (Vector((dx * 0.52, dy * 0.52, 0.58)), 0.036),
                (Vector((dx * 0.78, dy * 0.78, 0.015)), 0.018),
            ],
            mat_index=0,
            seg=6,
        )

    # 2. Slender Regal Bark-Corset Torso & High Flared Collar (Z: 1.44 .. 2.24)
    torso_rings = [
        (Vector((0.0, 0.00, 1.44)), 0.19, 0.16, None),
        (Vector((0.0, -0.01, 1.66)), 0.24, 0.19, None),
        (Vector((0.0, -0.01, 1.92)), 0.30, 0.22, None),
        (Vector((0.0, 0.00, 2.12)), 0.23, 0.18, None),
        (Vector((0.0, 0.00, 2.24)), 0.11, 0.11, None),
    ]
    add_lofted_tube(bm, torso_rings, mat_index=0, seg=14)

    # Radiant Emerald Spirit Heart nested inside carved bark ribcage (swells in Phase 2!)
    add_uv_orb(bm, Vector((0.0, -0.17, 1.82)), 0.135, 0.11, 0.175, mat_index=4, u_seg=14, v_seg=10)
    # Golden filigree waist & collar bands
    add_lofted_tube(
        bm,
        [
            (Vector((0.0, 0.00, 1.42)), 0.21, 0.18, None),
            (Vector((0.0, 0.00, 1.50)), 0.22, 0.185, None),
        ],
        mat_index=5,
        seg=14,
    )
    # Dramatic high gothic dryad petal collar behind shoulders
    for side in (-1.0, 1.0):
        add_petal_fin(
            bm,
            Vector((side * 0.16, 0.10, 2.04)),
            Vector((side * 0.42, 0.26, 2.38)),
            Vector((side * 0.56, 0.36, 2.66)),
            width=0.34,
            mat_index=2,
        )
        add_petal_fin(
            bm,
            Vector((side * 0.28, 0.06, 2.02)),
            Vector((side * 0.62, 0.16, 2.18)),
            Vector((side * 0.88, 0.22, 2.24)),
            width=0.28,
            mat_index=1,
        )

    # 3. Pale Porcelain Dryad Mask-Head + Towering Antler-Branch Crown (Z: 2.22 .. 3.12)
    head_rings = [
        (Vector((0.0, -0.01, 2.24)), 0.11, 0.11, None),
        (Vector((0.0, -0.03, 2.36)), 0.155, 0.165, None),
        (Vector((0.0, -0.02, 2.50)), 0.160, 0.170, None),
        (Vector((0.0, 0.00, 2.62)), 0.105, 0.115, None),
    ]
    add_lofted_tube(bm, head_rings, mat_index=3, seg=14)
    # Glowing emerald dryad eyes + golden circlet
    for side in (-1.0, 1.0):
        add_uv_orb(bm, Vector((side * 0.058, -0.172, 2.45)), 0.026, 0.016, 0.014, mat_index=4, u_seg=8, v_seg=6)
    add_lofted_tube(
        bm,
        [
            (Vector((0.0, -0.02, 2.52)), 0.172, 0.180, None),
            (Vector((0.0, -0.02, 2.57)), 0.176, 0.182, None),
        ],
        mat_index=5,
        seg=14,
    )

    # Symmetrical towering Arch-Dryad Crown Branches + Glowing Floating Emerald Halo Orbs (up to Z=3.12m!)
    for side in (-1.0, 1.0):
        crown_main = [
            (Vector((side * 0.11, 0.00, 2.56)), 0.042),
            (Vector((side * 0.28, 0.06, 2.78)), 0.032),
            (Vector((side * 0.44, 0.10, 3.00)), 0.018),
            (Vector((side * 0.36, 0.08, 3.12)), 0.008),
        ]
        add_branch(bm, crown_main, mat_index=0, seg=7)
        crown_sub = [
            (Vector((side * 0.24, 0.04, 2.72)), 0.024),
            (Vector((side * 0.50, 0.00, 2.86)), 0.014),
            (Vector((side * 0.62, -0.04, 2.94)), 0.006),
        ]
        add_branch(bm, crown_sub, mat_index=5, seg=6)
        add_uv_orb(bm, Vector((side * 0.36, 0.05, 2.98)), 0.045, 0.045, 0.045, mat_index=4, u_seg=10, v_seg=8)
    # Central crown jewel orb
    add_uv_orb(bm, Vector((0.0, -0.04, 2.88)), 0.058, 0.058, 0.072, mat_index=4, u_seg=10, v_seg=8)

    # 4. Graceful Long Dryad Arms + Flowing Whip-Vine Sleeves (for sweeping VineSweep & SporeBarrage!)
    for side in (-1.0, 1.0):
        arm_pts = [
            (Vector((side * 0.28, 0.00, 2.02)), 0.074),
            (Vector((side * 0.56, -0.04, 1.84)), 0.058),
            (Vector((side * 0.84, -0.18, 1.62)), 0.044),
            (Vector((side * 1.08, -0.32, 1.44)), 0.028),
        ]
        add_branch(bm, arm_pts, mat_index=0, seg=8)
        # Hanging wilted sleeve drapes
        add_petal_fin(
            bm,
            Vector((side * 0.52, -0.04, 1.84)),
            Vector((side * 0.76, -0.14, 1.38)),
            Vector((side * 0.94, -0.22, 0.94)),
            width=0.30,
            mat_index=1,
        )
        # Glowing emerald energy focus at fingertips
        add_uv_orb(bm, Vector((side * 1.10, -0.34, 1.42)), 0.064, 0.064, 0.064, mat_index=4, u_seg=10, v_seg=8)

    mesh = bpy.data.meshes.new("Titania_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new("Boss_Titania", mesh)
    collection.objects.link(obj)
    for k in ("dark_bark", "withered_sage", "wilted_maroon", "porcelain_skin", "emerald_core", "gold_filigree"):
        obj.data.materials.append(mats[k])
    return obj


def build_armature_and_skin(mesh_obj, collection):
    arm_data = bpy.data.armatures.new("TitaniaRig_Data")
    arm_obj = bpy.data.objects.new("Boss_Titania_Rig", arm_data)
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

    add_bone("Root", (0, 0, 0), (0, 0, 0.30))
    add_bone("GownBase", (0, 0.02, 0.30), (0, 0.01, 1.42), "Root")
    add_bone("Torso", (0, 0.01, 1.42), (0, 0.00, 2.20), "GownBase", True)
    add_bone("SpiritHeart", (0, -0.17, 1.82), (0, -0.32, 1.82), "Torso")
    add_bone("HeadCrown", (0, 0.00, 2.20), (0, 0.00, 3.04), "Torso", True)

    for tag, s in (("L", 1.0), ("R", -1.0)):
        add_bone(f"UpperArm.{tag}", (s * 0.28, 0.00, 2.02), (s * 0.64, -0.08, 1.78), "Torso")
        add_bone(f"VineArm.{tag}", (s * 0.64, -0.08, 1.78), (s * 1.10, -0.34, 1.42), f"UpperArm.{tag}", True)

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
    heart_pos = Vector((0.0, -0.17, 1.82))
    for v in mesh_obj.data.vertices:
        co = v.co
        if (co - heart_pos).length <= 0.18 and co.y < -0.06:
            vgroups["SpiritHeart"].add([v.index], 1.0, "REPLACE")
            continue
        if co.z >= 2.26 and abs(co.x) <= 0.68:
            vgroups["HeadCrown"].add([v.index], 1.0, "REPLACE")
            continue
        weights = []
        for bn in deform_bones:
            if bn in ("SpiritHeart", "HeadCrown"):
                continue
            b = bones[bn]
            d = seg_dist(co, b.head_local, b.tail_local)
            w = 1.0 / ((d + 0.07) ** 3.2)
            weights.append((w, bn))
        weights.sort(reverse=True)
        top = weights[:2]
        tot = sum(w for w, _ in top)
        for w, bn in top:
            vgroups[bn].add([v.index], w / tot, "REPLACE")

    return arm_obj


def set_pose(arm_obj, bname, rot_deg=(0, 0, 0), loc=(0, 0, 0), scale=(1, 1, 1)):
    pb = arm_obj.pose.bones[bname]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler([math.radians(d) for d in rot_deg], "XYZ")
    pb.location = Vector(loc)
    pb.scale = Vector(scale)


def reset_pose(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.location = Vector((0, 0, 0))
        pb.rotation_euler = Euler((0, 0, 0), "XYZ")
        pb.scale = Vector((1, 1, 1))


def key_all(arm_obj, frame):
    for pb in arm_obj.pose.bones:
        pb.keyframe_insert(data_path="location", frame=frame)
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)
        pb.keyframe_insert(data_path="scale", frame=frame)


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
        for f, hover, sway, pulse in ((1, 0.0, -3, 0.96), (25, 0.08, 3, 1.12), (49, 0.0, -3, 0.96)):
            reset_pose(arm_obj)
            set_pose(arm_obj, "GownBase", loc=(0, 0, hover))
            set_pose(arm_obj, "Torso", rot_deg=(2, sway, 0))
            set_pose(arm_obj, "SpiritHeart", scale=(pulse, pulse, pulse))
            set_pose(arm_obj, "UpperArm.L", rot_deg=(0, 0, sway * 2))
            set_pose(arm_obj, "UpperArm.R", rot_deg=(0, 0, -sway * 2))
            key_all(arm_obj, f)

    def anim_float_move():
        for f, hover, tilt in ((1, 0.04, 10), (16, 0.14, 16), (31, 0.04, 10)):
            reset_pose(arm_obj)
            set_pose(arm_obj, "GownBase", rot_deg=(tilt, 0, 0), loc=(0, 0, hover))
            set_pose(arm_obj, "HeadCrown", rot_deg=(-tilt * 0.7, 0, 0))
            set_pose(arm_obj, "UpperArm.L", rot_deg=(-18, 0, -16))
            set_pose(arm_obj, "UpperArm.R", rot_deg=(-18, 0, 16))
            key_all(arm_obj, f)

    def anim_telegraph():
        # Rises dramatically, arms spread wide, SpiritHeart glows & expands!
        reset_pose(arm_obj)
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "GownBase", loc=(0, 0.06, 0.18))
        set_pose(arm_obj, "Torso", rot_deg=(-16, 0, 0))
        set_pose(arm_obj, "SpiritHeart", scale=(1.55, 1.55, 1.55))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(-45, 0, -38))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(-45, 0, 38))
        key_all(arm_obj, 12)
        key_all(arm_obj, 22)

    def anim_vine_sweep():
        reset_pose(arm_obj)
        set_pose(arm_obj, "Torso", rot_deg=(-10, 0, 42))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(-35, 0, 45))
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "Torso", rot_deg=(18, 0, -48))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(36, 0, -52))
        set_pose(arm_obj, "VineArm.R", rot_deg=(24, 0, -35))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(-22, 0, -35))
        key_all(arm_obj, 9)

        reset_pose(arm_obj)
        key_all(arm_obj, 22)

    def anim_spore_barrage():
        reset_pose(arm_obj)
        set_pose(arm_obj, "Torso", rot_deg=(-14, 0, 0))
        set_pose(arm_obj, "SpiritHeart", scale=(1.45, 1.45, 1.45))
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "Torso", rot_deg=(22, 0, 0))
        set_pose(arm_obj, "SpiritHeart", scale=(0.82, 0.82, 0.82))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(48, 0, 26))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(48, 0, -26))
        key_all(arm_obj, 8)

        reset_pose(arm_obj)
        key_all(arm_obj, 20)

    def anim_phase2_roar():
        # Dramatic 50% HP Phase 2 transformation shriek!
        reset_pose(arm_obj)
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "GownBase", loc=(0, 0, 0.28))
        set_pose(arm_obj, "Torso", rot_deg=(-26, 0, 0))
        set_pose(arm_obj, "HeadCrown", rot_deg=(-24, 0, 0))
        set_pose(arm_obj, "SpiritHeart", scale=(1.85, 1.85, 1.85))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(-68, 0, -42))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(-68, 0, 42))
        key_all(arm_obj, 14)
        key_all(arm_obj, 26)

        reset_pose(arm_obj)
        key_all(arm_obj, 36)

    def anim_death():
        reset_pose(arm_obj)
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "GownBase", rot_deg=(42, 0, 12), loc=(0, -0.18, -0.45))
        set_pose(arm_obj, "Torso", rot_deg=(48, 0, -10))
        set_pose(arm_obj, "SpiritHeart", scale=(0.20, 0.20, 0.20))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(60, 0, -35))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(60, 0, 35))
        key_all(arm_obj, 24)

    create_clip("Titania_Idle", anim_idle)
    create_clip("Titania_FloatMove", anim_float_move)
    create_clip("Titania_Telegraph", anim_telegraph)
    create_clip("Titania_VineSweep", anim_vine_sweep)
    create_clip("Titania_SporeBarrage", anim_spore_barrage)
    create_clip("Titania_Phase2Roar", anim_phase2_roar)
    create_clip("Titania_Death", anim_death)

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

    col = bpy.data.collections.new("MISCAST_Boss_Titania")
    scene.collection.children.link(col)

    mats = {
        "dark_bark": make_mat("Mat_Titania_DarkBark", "#1C211D", roughness=0.88),
        "withered_sage": make_mat("Mat_Titania_WitheredSage", "#3D5842", roughness=0.82),
        "wilted_maroon": make_mat("Mat_Titania_WiltedMaroon", "#61242B", roughness=0.84),
        "porcelain_skin": make_mat("Mat_Titania_PorcelainMask", "#DEDAD0", roughness=0.52),
        "emerald_core": make_mat("Mat_Titania_EmeraldHeart", "#56F298", roughness=0.20, emission_strength=3.4),
        "gold_filigree": make_mat("Mat_Titania_GoldFiligree", "#D4A843", roughness=0.36, metallic=0.70),
    }

    mesh_obj = build_titania_mesh(mats, col)
    arm_obj = build_armature_and_skin(mesh_obj, col)
    build_animations(arm_obj)
    print("BUILD_BOSS_TITANIA_OK")


if __name__ == "__main__":
    main()
