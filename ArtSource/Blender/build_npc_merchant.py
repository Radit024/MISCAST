"""
Procedural Stylized 3D NPC Builder: NPC_Merchant (MISCAST - Sahabat Pemegang Kamera)
Design spec (docs/GDD.md, docs/features/merchant/design.md):
  - Sahabat pengambil selfie di kafe -> kelas Pedagang (Item Box) di Ruangan 9 & Kemah Dasar Abyss
  - Stylized anime proportions (~1.72m tall, matching Hero_Miscast.blend scale!)
  - Layered dark-olive / warm ochre traveler jacket over charcoal tee, slim dark trousers, laced boots,
    oversized mystical wooden-and-brass Item Box backpack strapped on back, retro camera hanging on chest strap!
  - Grounded at Z=0.0, facing -Y, Chiaroscuro 70/25/5 palette
  - Full Armature + 3 NLA clips: Merchant_Idle, Merchant_WaveTalk, Merchant_SnapPhoto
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


def add_box(bm, center, size, rot_euler=None, mat_index=0):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    smat = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    rmat = rot_euler.to_matrix().to_4x4() if rot_euler else Matrix.Identity(4)
    tmat = Matrix.Translation(center)
    bmesh.ops.transform(bm, matrix=tmat @ rmat @ smat, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_index
    return verts


def add_uv_orb(bm, center, rx, ry, rz, rot_euler=None, mat_index=0, u_seg=12, v_seg=8):
    res = bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=1.0)
    verts = res["verts"]
    rmat = rot_euler.to_matrix().to_4x4() if rot_euler else Matrix.Identity(4)
    mat = Matrix.Translation(center) @ rmat @ Matrix.Diagonal((rx, ry, rz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_index


def build_merchant_mesh(mats, collection):
    # Materials:
    # 0=jacket_ochre, 1=inner_charcoal, 2=pants_slate, 3=boots_leather, 4=skin, 5=hair_dark,
    # 6=brass_gold, 7=camera_body, 8=camera_lens, 9=pack_wood
    bm = bmesh.new()

    # 1. Boots (Z: 0.00 .. 0.19) & Tapered Trousers (Z: 0.18 .. 0.89)
    for side in (-1.0, 1.0):
        sx = side * 0.102
        add_lofted_tube(
            bm,
            [
                (Vector((sx, -0.042, 0.000)), 0.058, 0.120, None),
                (Vector((sx, -0.040, 0.036)), 0.056, 0.114, None),
                (Vector((sx, -0.010, 0.105)), 0.050, 0.068, None),
                (Vector((sx, 0.004, 0.185)), 0.052, 0.056, None),
            ],
            mat_index=3,
            seg=12,
        )
        add_lofted_tube(
            bm,
            [
                (Vector((sx, 0.004, 0.175)), 0.056, 0.060, None),
                (Vector((sx, 0.006, 0.420)), 0.066, 0.070, None),
                (Vector((sx * 0.96, -0.004, 0.680)), 0.080, 0.086, None),
                (Vector((sx * 0.84, 0.004, 0.870)), 0.092, 0.098, None),
            ],
            mat_index=2,
            seg=12,
        )

    add_lofted_tube(
        bm,
        [
            (Vector((0.0, 0.004, 0.780)), 0.160, 0.104, None),
            (Vector((0.0, 0.004, 0.880)), 0.162, 0.108, None),
        ],
        mat_index=2,
        seg=14,
    )

    # 2. Inner Charcoal Shirt + Layered Warm-Ochre Merchant Traveler Jacket (Z: 0.82 .. 1.40)
    add_lofted_tube(
        bm,
        [
            (Vector((0.0, 0.002, 0.84)), 0.155, 0.102, None),
            (Vector((0.0, -0.004, 1.12)), 0.168, 0.112, None),
            (Vector((0.0, -0.002, 1.38)), 0.172, 0.106, None),
        ],
        mat_index=1,
        seg=14,
    )
    # Open draped merchant jacket shell (wider over hips & shoulders, cozy scarf collar!)
    add_lofted_tube(
        bm,
        [
            (Vector((0.0, 0.015, 0.78)), 0.186, 0.120, None),
            (Vector((0.0, 0.012, 1.04)), 0.182, 0.122, None),
            (Vector((0.0, 0.006, 1.32)), 0.205, 0.126, None),
            (Vector((0.0, 0.008, 1.42)), 0.165, 0.118, None),
        ],
        mat_index=0,
        seg=14,
    )
    # Merchant scarf collar
    add_lofted_tube(
        bm,
        [
            (Vector((0.0, -0.004, 1.36)), 0.118, 0.115, None),
            (Vector((0.0, -0.008, 1.44)), 0.105, 0.108, None),
        ],
        mat_index=1,
        seg=12,
    )

    # 3. Arms with Rolled Sleeves & Seamless Hands (Z: 0.82 .. 1.34)
    for side in (-1.0, 1.0):
        rot_arm = Euler((0, side * math.radians(-24), 0), "XYZ")
        add_lofted_tube(
            bm,
            [
                (Vector((side * 0.175, 0.00, 1.33)), 0.072, 0.070, rot_arm),
                (Vector((side * 0.285, 0.01, 1.12)), 0.058, 0.058, rot_arm),
                (Vector((side * 0.365, -0.045, 0.90)), 0.050, 0.050, Euler((math.radians(16), side * math.radians(-18), 0), "XYZ")),
                (Vector((side * 0.378, -0.058, 0.87)), 0.044, 0.044, Euler((math.radians(16), side * math.radians(-18), 0), "XYZ")),
            ],
            mat_index=0,
            seg=12,
        )
        # Hand overlapping cuff seamlessly so Subsurf leaves zero wrist gap
        add_uv_orb(bm, Vector((side * 0.382, -0.062, 0.855)), 0.038, 0.044, 0.056, mat_index=4, u_seg=10, v_seg=8)

    # 4. Neck, Stylized Anime Head & Layered Swept Hair + Brass Goggle-Cap (Z: 1.40 .. 1.76)
    add_lofted_tube(
        bm,
        [
            (Vector((0.0, 0.00, 1.39)), 0.052, 0.052, None),
            (Vector((0.0, -0.005, 1.49)), 0.048, 0.050, None),
        ],
        mat_index=4,
        seg=10,
    )
    add_uv_orb(bm, Vector((0.0, -0.012, 1.60)), 0.112, 0.122, 0.132, mat_index=4, u_seg=14, v_seg=10)
    # Layered hair dome & tousled side locks
    add_uv_orb(bm, Vector((0.0, 0.015, 1.64)), 0.128, 0.136, 0.122, mat_index=5, u_seg=14, v_seg=10)
    for ang_deg in (-65, -32, 0, 32, 65):
        rad = math.radians(ang_deg)
        bx = math.sin(rad) * 0.095
        by = -0.01 - math.cos(rad) * 0.105
        add_uv_orb(
            bm,
            Vector((bx, by, 1.65)),
            0.036,
            0.026,
            0.065,
            Euler((math.radians(18), 0, -rad), "XYZ"),
            mat_index=5,
            u_seg=8,
            v_seg=6,
        )

    # Smooth organic body mesh first
    body_mesh = bpy.data.meshes.new("Merchant_BodyTmp")
    bm.normal_update()
    bm.to_mesh(body_mesh)
    bm.free()
    for poly in body_mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new("NPC_Merchant", body_mesh)
    collection.objects.link(obj)
    for k in ("jacket_ochre", "inner_charcoal", "pants_slate", "boots_leather", "skin", "hair_dark", "brass_gold", "camera_body", "camera_lens", "pack_wood"):
        obj.data.materials.append(mats[k])

    sub = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Subsurf")

    # 5. CRISP HARD-SURFACE SIGNATURE GEAR merged after Subsurf:
    #    - Mystical wooden & brass "Item Box" backpack on back (+Y)
    #    - Retro Artifact Camera hanging on chest (-Y) with glowing cyan flash lens!
    bm_h = bmesh.new()

    # Mystical Item Box backpack (+Y = 0.21, Z = 1.15)
    add_box(bm_h, Vector((0.0, 0.22, 1.15)), (0.34, 0.22, 0.44), Euler((math.radians(-6), 0, 0), "XYZ"), mat_index=9)
    # Brass corner trim & top latch lid on Item Box
    add_box(bm_h, Vector((0.0, 0.23, 1.37)), (0.36, 0.24, 0.055), Euler((math.radians(-6), 0, 0), "XYZ"), mat_index=6)
    add_box(bm_h, Vector((0.0, 0.21, 0.94)), (0.36, 0.24, 0.045), Euler((math.radians(-6), 0, 0), "XYZ"), mat_index=6)
    add_box(bm_h, Vector((0.0, 0.34, 1.24)), (0.10, 0.03, 0.10), Euler((math.radians(-6), 0, 0), "XYZ"), mat_index=6)
    # Rolled scroll sticking out of backpack top
    add_lofted_tube(
        bm_h,
        [
            (Vector((-0.10, 0.22, 1.36)), 0.034, 0.034, Euler((0.1, -0.35, 0), "XYZ")),
            (Vector((-0.18, 0.24, 1.56)), 0.034, 0.034, Euler((0.1, -0.35, 0), "XYZ")),
        ],
        mat_index=6,
        seg=10,
    )

    # Retro Artifact Camera hanging at chest (-Y = -0.155, Z = 1.16)
    cam_c = Vector((0.0, -0.155, 1.16))
    add_box(bm_h, cam_c, (0.145, 0.070, 0.092), mat_index=7)
    add_box(bm_h, cam_c + Vector((0.0, 0.0, 0.052)), (0.068, 0.058, 0.026), mat_index=6)  # brass viewfinder prism
    add_box(bm_h, cam_c + Vector((-0.045, -0.032, 0.032)), (0.032, 0.016, 0.020), mat_index=8)  # glowing flash lamp
    # Camera lens barrel + glowing cyan glass lens
    add_lofted_tube(
        bm_h,
        [
            (cam_c + Vector((0.0, -0.035, -0.005)), 0.036, 0.036, Euler((math.radians(90), 0, 0), "XYZ")),
            (cam_c + Vector((0.0, -0.082, -0.005)), 0.034, 0.034, Euler((math.radians(90), 0, 0), "XYZ")),
        ],
        mat_index=7,
        seg=12,
    )
    add_lofted_tube(
        bm_h,
        [
            (cam_c + Vector((0.0, -0.078, -0.005)), 0.026, 0.026, Euler((math.radians(90), 0, 0), "XYZ")),
            (cam_c + Vector((0.0, -0.088, -0.005)), 0.024, 0.024, Euler((math.radians(90), 0, 0), "XYZ")),
        ],
        mat_index=8,
        seg=12,
    )
    # Crisp eyes
    for side in (-1.0, 1.0):
        add_box(bm_h, Vector((side * 0.042, -0.128, 1.60)), (0.024, 0.012, 0.026), mat_index=5)

    bm_h.normal_update()
    bm_merged = bmesh.new()
    bm_merged.from_mesh(obj.data)
    tmp_m = bpy.data.meshes.new("Merchant_GearTmp")
    bm_h.to_mesh(tmp_m)
    bm_h.free()
    bm_merged.from_mesh(tmp_m)
    bpy.data.meshes.remove(tmp_m)
    bm_merged.normal_update()
    bm_merged.to_mesh(obj.data)
    bm_merged.free()
    return obj


def build_armature_and_skin(mesh_obj, collection):
    arm_data = bpy.data.armatures.new("MerchantRig_Data")
    arm_obj = bpy.data.objects.new("NPC_Merchant_Rig", arm_data)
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

    add_bone("Root", (0, 0, 0), (0, 0, 0.20))
    add_bone("Hips", (0, 0.004, 0.85), (0, 0.002, 0.98), "Root")
    add_bone("Spine", (0, 0.002, 0.98), (0, -0.004, 1.18), "Hips", True)
    add_bone("Chest", (0, -0.004, 1.18), (0, 0.0, 1.40), "Spine", True)
    add_bone("Head", (0, 0.0, 1.40), (0, 0.0, 1.74), "Chest", True)
    add_bone("Camera", (0, -0.155, 1.16), (0, -0.25, 1.16), "Chest")

    for tag, s in (("L", 1.0), ("R", -1.0)):
        add_bone(f"UpperArm.{tag}", (s * 0.19, 0.0, 1.32), (s * 0.29, 0.01, 1.12), "Chest")
        add_bone(f"LowerArm.{tag}", (s * 0.29, 0.01, 1.12), (s * 0.38, -0.06, 0.86), f"UpperArm.{tag}", True)
        add_bone(f"UpperLeg.{tag}", (s * 0.102, 0.004, 0.85), (s * 0.102, 0.004, 0.48), "Hips")
        add_bone(f"LowerLeg.{tag}", (s * 0.102, 0.004, 0.48), (s * 0.102, 0.004, 0.02), f"UpperLeg.{tag}", True)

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
        if co.y <= -0.115 and abs(co.x) <= 0.10 and 1.06 <= co.z <= 1.25:
            vgroups["Camera"].add([v.index], 1.0, "REPLACE")
            continue
        if co.y >= 0.11 and 0.90 <= co.z <= 1.60 and abs(co.x) <= 0.24:
            vgroups["Chest"].add([v.index], 1.0, "REPLACE")
            continue
        if co.z >= 1.48 and abs(co.x) <= 0.16 and co.y <= 0.16:
            vgroups["Head"].add([v.index], 1.0, "REPLACE")
            continue
        weights = []
        for bn in deform_bones:
            if bn in ("Camera", "Head"):
                continue
            b = bones[bn]
            d = seg_dist(co, b.head_local, b.tail_local)
            w = 1.0 / ((d + 0.04) ** 3.2)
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
        for f, bob, sway in ((1, 0.0, -3), (21, -0.015, 3), (41, 0.0, -3)):
            reset_pose(arm_obj)
            set_pose(arm_obj, "Hips", loc=(0, 0, bob))
            set_pose(arm_obj, "Chest", rot_deg=(2, 0, sway))
            set_pose(arm_obj, "Head", rot_deg=(-2, 0, -sway))
            set_pose(arm_obj, "UpperArm.R", rot_deg=(8, -10, 0))
            set_pose(arm_obj, "LowerArm.R", rot_deg=(28, 0, 0))
            set_pose(arm_obj, "UpperArm.L", rot_deg=(6, 10, 0))
            set_pose(arm_obj, "LowerArm.L", rot_deg=(22, 0, 0))
            key_all(arm_obj, f)

    def anim_wave_talk():
        for f, wave in ((1, -18), (9, 14), (17, -18), (25, 14), (33, -18)):
            reset_pose(arm_obj)
            set_pose(arm_obj, "Chest", rot_deg=(4, 0, -8))
            set_pose(arm_obj, "Head", rot_deg=(-4, 0, 10))
            set_pose(arm_obj, "UpperArm.R", rot_deg=(-72, -32, 0))
            set_pose(arm_obj, "LowerArm.R", rot_deg=(42, 0, wave))
            key_all(arm_obj, f)

    def anim_snap_photo():
        # Raises retro artifact camera to face with both arms reaching forward to hold it!
        reset_pose(arm_obj)
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "Chest", rot_deg=(6, 0, 0))
        set_pose(arm_obj, "Head", rot_deg=(8, 0, 0))
        set_pose(arm_obj, "Camera", loc=(0, -0.08, 0.36))
        set_pose(arm_obj, "UpperArm.L", rot_deg=(58, 18, -22))
        set_pose(arm_obj, "LowerArm.L", rot_deg=(54, 0, -28))
        set_pose(arm_obj, "UpperArm.R", rot_deg=(58, -18, 22))
        set_pose(arm_obj, "LowerArm.R", rot_deg=(54, 0, 28))
        key_all(arm_obj, 10)
        key_all(arm_obj, 18)

        reset_pose(arm_obj)
        key_all(arm_obj, 28)

    create_clip("Merchant_Idle", anim_idle)
    create_clip("Merchant_WaveTalk", anim_wave_talk)
    create_clip("Merchant_SnapPhoto", anim_snap_photo)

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

    col = bpy.data.collections.new("MISCAST_NPC_Merchant")
    scene.collection.children.link(col)

    mats = {
        "jacket_ochre": make_mat("Mat_Merchant_JacketOchre", "#8A5E30", roughness=0.84),
        "inner_charcoal": make_mat("Mat_Merchant_InnerCharcoal", "#1D2028", roughness=0.88),
        "pants_slate": make_mat("Mat_Merchant_PantsSlate", "#293240", roughness=0.88),
        "boots_leather": make_mat("Mat_Merchant_Boots", "#382920", roughness=0.76),
        "skin": make_mat("Mat_Merchant_Skin", "#CE9B7A", roughness=0.78),
        "hair_dark": make_mat("Mat_Merchant_Hair", "#181A20", roughness=0.82),
        "brass_gold": make_mat("Mat_Merchant_BrassGold", "#C99A3B", roughness=0.38, metallic=0.68),
        "camera_body": make_mat("Mat_Merchant_CameraBody", "#1C2026", roughness=0.42, metallic=0.32),
        "camera_lens": make_mat("Mat_Merchant_CameraFlash", "#66E3F0", roughness=0.18, emission_strength=2.6),
        "pack_wood": make_mat("Mat_Merchant_ItemBoxWood", "#4E3424", roughness=0.82),
    }

    mesh_obj = build_merchant_mesh(mats, col)
    arm_obj = build_armature_and_skin(mesh_obj, col)
    build_animations(arm_obj)
    print("BUILD_NPC_MERCHANT_OK")


if __name__ == "__main__":
    main()
