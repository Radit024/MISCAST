"""
Procedural Stylized 3D Enemy Builder: Enemy_Rootcrawler (MISCAST Biome 1 - Swarm)
Design spec (docs/features/enemies/design.md):
  - Anjing akar bertopeng porselen retak (twisted withered-root hound with cracked porcelain mask)
  - Low, fast quadrupedal silhouette (~0.74m tall, ~1.20m long), facing -Y, grounded at Z=0.0
  - Chiaroscuro 70/25/5 palette: deep charcoal bark & dark moss body, pale cracked porcelain mask focal point
  - Full quadrupedal Armature + 5 NLA clips: Idle, Run, Telegraph, Attack, Death
"""

import math
import os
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


def make_mat(name, hex_rgb, roughness=0.86, metallic=0.0, emission_strength=0.0):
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


def add_lofted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=0, seg=12):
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


def add_tapered_spike(bm, base, tip, r_base, mat_index=0, seg=6):
    axis = tip - base
    if axis.length < 1e-5:
        return
    rot = axis.normalized().to_track_quat("Z", "Y").to_euler()
    rmat = rot.to_matrix()
    ring0 = []
    ring1 = []
    mid = base.lerp(tip, 0.55)
    for i in range(seg):
        ang = (2.0 * math.pi * i) / seg
        v0 = Vector((math.cos(ang) * r_base, math.sin(ang) * r_base * 0.78, 0.0))
        v1 = Vector((math.cos(ang) * r_base * 0.42, math.sin(ang) * r_base * 0.34, 0.0))
        ring0.append(bm.verts.new(base + (rmat @ v0)))
        ring1.append(bm.verts.new(mid + (rmat @ v1)))
    vt = bm.verts.new(tip)
    for i in range(seg):
        ni = (i + 1) % seg
        f1 = bm.faces.new((ring0[i], ring0[ni], ring1[ni], ring1[i]))
        f1.material_index = mat_index
        f2 = bm.faces.new((ring1[i], ring1[ni], vt))
        f2.material_index = mat_index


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


def build_rootcrawler_mesh(mats, collection):
    # Material indices:
    # 0: dark_bark, 1: mid_bark, 2: dark_moss, 3: porcelain, 4: ink_crack, 5: eye_amber, 6: claws
    bm = bmesh.new()

    # 1. Twisted gnarled torso (pelvis at +Y=0.34 -> hunched chest at -Y=0.28)
    torso_rot = Euler((math.radians(90), 0, 0), "XYZ")
    torso_rings = [
        (Vector((0.0, 0.40, 0.31)), 0.095, 0.088, torso_rot),
        (Vector((0.0, 0.28, 0.36)), 0.138, 0.125, torso_rot),
        (Vector((0.0, 0.10, 0.37)), 0.116, 0.108, torso_rot),
        (Vector((0.0, -0.06, 0.40)), 0.135, 0.126, torso_rot),
        (Vector((0.0, -0.22, 0.44)), 0.188, 0.172, torso_rot),
        (Vector((0.0, -0.34, 0.45)), 0.165, 0.155, torso_rot),
        (Vector((0.0, -0.43, 0.43)), 0.112, 0.105, torso_rot),
    ]
    add_lofted_tube(bm, torso_rings, cap_start=True, cap_end=True, mat_index=0, seg=14)

    # Intertwined braided vine/root ribs hugging torso flanks (moss + mid bark)
    for side in (-1.0, 1.0):
        rib_rings = [
            (Vector((side * 0.08, 0.28, 0.42)), 0.036, 0.030, torso_rot),
            (Vector((side * 0.13, 0.08, 0.44)), 0.044, 0.034, torso_rot),
            (Vector((side * 0.17, -0.14, 0.50)), 0.056, 0.044, torso_rot),
            (Vector((side * 0.14, -0.33, 0.52)), 0.050, 0.040, torso_rot),
        ]
        add_lofted_tube(bm, rib_rings, cap_start=True, cap_end=True, mat_index=2, seg=10)

        # Twisted shoulder root ridge
        sh_rings = [
            (Vector((side * 0.15, -0.18, 0.54)), 0.058, 0.042, Euler((math.radians(70), 0, side * 0.35), "XYZ")),
            (Vector((side * 0.21, -0.24, 0.46)), 0.064, 0.048, Euler((math.radians(40), 0, side * 0.3), "XYZ")),
            (Vector((side * 0.19, -0.26, 0.34)), 0.050, 0.042, Euler((0, 0, 0), "XYZ")),
        ]
        add_lofted_tube(bm, sh_rings, cap_start=True, cap_end=True, mat_index=1, seg=10)

    # 2. Dorsal thorn/root crest along spine for fierce isometric silhouette
    spine_spikes = [
        (Vector((0.0, -0.26, 0.56)), Vector((0.0, -0.14, 0.74)), 0.046, 1),
        (Vector((-0.07, -0.20, 0.55)), Vector((-0.14, -0.09, 0.69)), 0.034, 2),
        (Vector((0.07, -0.20, 0.55)), Vector((0.14, -0.09, 0.69)), 0.034, 2),
        (Vector((0.0, -0.08, 0.51)), Vector((0.0, 0.06, 0.66)), 0.038, 0),
        (Vector((0.0, 0.10, 0.46)), Vector((0.0, 0.22, 0.58)), 0.032, 1),
        (Vector((0.0, 0.26, 0.44)), Vector((0.0, 0.38, 0.53)), 0.028, 2),
    ]
    for base, tip, r, mi in spine_spikes:
        add_tapered_spike(bm, base, tip, r, mat_index=mi, seg=6)

    # 3. Whip-like root tail curving up behind pelvis (+Y)
    tail_rings = [
        (Vector((0.0, 0.38, 0.34)), 0.056, 0.050, Euler((math.radians(78), 0, 0), "XYZ")),
        (Vector((0.0, 0.52, 0.38)), 0.042, 0.038, Euler((math.radians(65), 0, 0), "XYZ")),
        (Vector((0.0, 0.66, 0.47)), 0.030, 0.028, Euler((math.radians(48), 0, 0), "XYZ")),
        (Vector((0.0, 0.76, 0.59)), 0.018, 0.016, Euler((math.radians(35), 0, 0), "XYZ")),
        (Vector((0.0, 0.80, 0.68)), 0.008, 0.008, Euler((math.radians(25), 0, 0), "XYZ")),
    ]
    add_lofted_tube(bm, tail_rings, cap_start=True, cap_end=True, mat_index=1, seg=8)
    add_tapered_spike(bm, Vector((0.0, 0.60, 0.43)), Vector((0.0, 0.74, 0.48)), 0.022, mat_index=2, seg=5)

    # 4. Four athletic hound root-legs grounded at Z=0.0
    def add_leg(hip_pos, knee_pos, ankle_pos, paw_pos, is_front):
        r_top = 0.064 if is_front else 0.072
        r_mid = 0.044 if is_front else 0.046
        r_low = 0.034
        rings = [
            (hip_pos, r_top, r_top * 0.92, None),
            (hip_pos.lerp(knee_pos, 0.5), r_top * 0.80, r_top * 0.78, None),
            (knee_pos, r_mid, r_mid * 0.95, None),
            (ankle_pos, r_low, r_low * 0.95, None),
            (Vector((paw_pos.x, paw_pos.y, 0.048)), 0.044, 0.052, None),
            (Vector((paw_pos.x, paw_pos.y - 0.015, 0.000)), 0.048, 0.062, None),
        ]
        add_lofted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=0, seg=10)
        # 3 forward root claws touching Z=0.0
        for c_off in (-0.028, 0.0, 0.028):
            c_base = Vector((paw_pos.x + c_off, paw_pos.y - 0.045, 0.028))
            c_tip = Vector((paw_pos.x + c_off * 1.15, paw_pos.y - 0.112, 0.003))
            add_tapered_spike(bm, c_base, c_tip, 0.014, mat_index=6, seg=5)

    for side in (-1.0, 1.0):
        # Front legs (wide prowling stance)
        add_leg(
            Vector((side * 0.175, -0.26, 0.40)),
            Vector((side * 0.205, -0.22, 0.22)),
            Vector((side * 0.195, -0.28, 0.11)),
            Vector((side * 0.195, -0.31, 0.0)),
            is_front=True,
        )
        # Back legs (powerful coiled haunches)
        add_leg(
            Vector((side * 0.155, 0.28, 0.35)),
            Vector((side * 0.185, 0.21, 0.22)),
            Vector((side * 0.175, 0.34, 0.11)),
            Vector((side * 0.175, 0.30, 0.0)),
            is_front=False,
        )

    # 5. Dark wood skull/neck base behind the porcelain mask
    neck_rings = [
        (Vector((0.0, -0.36, 0.45)), 0.115, 0.105, Euler((math.radians(82), 0, 0), "XYZ")),
        (Vector((0.0, -0.47, 0.47)), 0.105, 0.098, Euler((math.radians(86), 0, 0), "XYZ")),
        (Vector((0.0, -0.56, 0.47)), 0.092, 0.088, Euler((math.radians(90), 0, 0), "XYZ")),
    ]
    add_lofted_tube(bm, neck_rings, cap_start=True, cap_end=True, mat_index=0, seg=12)

    # Lower wooden fang jaw
    jaw_rings = [
        (Vector((0.0, -0.48, 0.39)), 0.072, 0.036, Euler((math.radians(92), 0, 0), "XYZ")),
        (Vector((0.0, -0.60, 0.37)), 0.048, 0.026, Euler((math.radians(92), 0, 0), "XYZ")),
        (Vector((0.0, -0.67, 0.37)), 0.022, 0.014, Euler((math.radians(92), 0, 0), "XYZ")),
    ]
    add_lofted_tube(bm, jaw_rings, cap_start=True, cap_end=True, mat_index=1, seg=8)

    # Create smooth subdivided body mesh first
    body_mesh = bpy.data.meshes.new("Rootcrawler_BodyTmp")
    bm.normal_update()
    bm.to_mesh(body_mesh)
    bm.free()
    for poly in body_mesh.polygons:
        poly.use_smooth = True

    body_obj = bpy.data.objects.new("Enemy_Rootcrawler", body_mesh)
    collection.objects.link(body_obj)
    for key in ("dark_bark", "mid_bark", "dark_moss", "porcelain", "ink_crack", "eye_amber", "claws"):
        body_obj.data.materials.append(mats[key])

    sub = body_obj.modifiers.new(name="Subsurf", type="SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    bpy.context.view_layer.objects.active = body_obj
    bpy.ops.object.modifier_apply(modifier="Subsurf")

    # 6. Crisp hard-surface CRACKED PORCELAIN MASK merged after Subsurf so facets & ink cracks stay razor sharp!
    bm_m = bmesh.new()
    # Sculpted curved kitsune-hound porcelain faceplate facing -Y
    mask_rings = [
        (Vector((0.0, -0.51, 0.49)), 0.135, 0.132, Euler((math.radians(78), 0, 0), "XYZ")),
        (Vector((0.0, -0.58, 0.48)), 0.128, 0.124, Euler((math.radians(82), 0, 0), "XYZ")),
        (Vector((0.0, -0.65, 0.46)), 0.088, 0.084, Euler((math.radians(88), 0, 0), "XYZ")),
        (Vector((0.0, -0.71, 0.44)), 0.044, 0.042, Euler((math.radians(90), 0, 0), "XYZ")),
    ]
    add_lofted_tube(bm_m, mask_rings, cap_start=True, cap_end=True, mat_index=3, seg=10)

    # Tall pointed porcelain ear-fins sweeping back for unmistakable silhouette!
    for side in (-1.0, 1.0):
        add_tapered_spike(
            bm_m,
            Vector((side * 0.088, -0.52, 0.56)),
            Vector((side * 0.155, -0.40, 0.75)),
            0.044,
            mat_index=3,
            seg=5,
        )
        # Dark eye hollow + glowing amber slit on mask
        add_box(
            bm_m,
            Vector((side * 0.056, -0.648, 0.502)),
            (0.042, 0.022, 0.026),
            Euler((0.0, side * math.radians(-18), side * math.radians(22)), "XYZ"),
            mat_index=4,
        )
        add_box(
            bm_m,
            Vector((side * 0.056, -0.657, 0.502)),
            (0.028, 0.012, 0.012),
            Euler((0.0, side * math.radians(-18), side * math.radians(22)), "XYZ"),
            mat_index=5,
        )
        # Upper porcelain fang tips
        add_tapered_spike(
            bm_m,
            Vector((side * 0.036, -0.65, 0.42)),
            Vector((side * 0.038, -0.67, 0.36)),
            0.012,
            mat_index=6,
            seg=4,
        )

    # Dramatic ink cracks across porcelain forehead & cheek (visible even at isometric distance)
    crack_segs = [
        (Vector((0.018, -0.605, 0.565)), (0.012, 0.018, 0.075), Euler((0.2, 0.32, 0.0), "XYZ")),
        (Vector((-0.010, -0.630, 0.525)), (0.010, 0.016, 0.060), Euler((0.15, -0.45, 0.0), "XYZ")),
        (Vector((-0.058, -0.620, 0.455)), (0.010, 0.016, 0.065), Euler((0.0, 0.58, 0.25), "XYZ")),
    ]
    for cpos, csz, crot in crack_segs:
        add_box(bm_m, cpos, csz, crot, mat_index=4)

    bm_m.normal_update()
    bm_merged = bmesh.new()
    bm_merged.from_mesh(body_obj.data)
    bm_mask_tmp = bpy.data.meshes.new("Rootcrawler_MaskTmp")
    bm_m.to_mesh(bm_mask_tmp)
    bm_m.free()
    bm_merged.from_mesh(bm_mask_tmp)
    bpy.data.meshes.remove(bm_mask_tmp)
    bm_merged.normal_update()
    bm_merged.to_mesh(body_obj.data)
    bm_merged.free()

    return body_obj


def build_armature_and_skin(mesh_obj, collection):
    arm_data = bpy.data.armatures.new("RootcrawlerRig_Data")
    arm_obj = bpy.data.objects.new("Enemy_Rootcrawler_Rig", arm_data)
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

    add_bone("Root", (0, 0, 0), (0, 0, 0.16))
    add_bone("Pelvis", (0, 0.28, 0.36), (0, 0.06, 0.38), "Root")
    add_bone("Spine", (0, 0.06, 0.38), (0, -0.22, 0.44), "Pelvis", True)
    add_bone("Chest", (0, -0.22, 0.44), (0, -0.40, 0.46), "Spine", True)
    add_bone("Head", (0, -0.40, 0.46), (0, -0.70, 0.47), "Chest", True)

    add_bone("Tail1", (0, 0.36, 0.35), (0, 0.58, 0.43), "Pelvis")
    add_bone("Tail2", (0, 0.58, 0.43), (0, 0.78, 0.64), "Tail1", True)

    for tag, s in (("L", 1.0), ("R", -1.0)):
        add_bone(f"LegF_Upper.{tag}", (s * 0.175, -0.26, 0.40), (s * 0.205, -0.22, 0.21), "Chest")
        add_bone(f"LegF_Lower.{tag}", (s * 0.205, -0.22, 0.21), (s * 0.195, -0.31, 0.01), f"LegF_Upper.{tag}", True)
        add_bone(f"LegB_Upper.{tag}", (s * 0.155, 0.28, 0.35), (s * 0.185, 0.22, 0.20), "Pelvis")
        add_bone(f"LegB_Lower.{tag}", (s * 0.185, 0.22, 0.20), (s * 0.175, 0.30, 0.01), f"LegB_Upper.{tag}", True)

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
        # Keep porcelain mask rigidly attached to Head so it never warps
        if co.y <= -0.45 and co.z >= 0.30:
            vgroups["Head"].add([v.index], 1.0, "REPLACE")
            continue
        weights = []
        for bn in deform_bones:
            if bn == "Head":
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


def set_pose_rot(arm_obj, bname, deg_xyz):
    pb = arm_obj.pose.bones[bname]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler([math.radians(d) for d in deg_xyz], "XYZ")


def set_pose_loc(arm_obj, bname, loc_xyz):
    arm_obj.pose.bones[bname].location = Vector(loc_xyz)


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
        for f, bob, head_p, tail_y in ((1, 0.0, 0.0, -8), (16, -0.022, 6.0, 10), (31, 0.0, 0.0, -8)):
            reset_pose(arm_obj)
            set_pose_loc(arm_obj, "Pelvis", (0, 0, bob))
            set_pose_rot(arm_obj, "Chest", (bob * 120, 0, 0))
            set_pose_rot(arm_obj, "Head", (head_p, 0, 4 if f == 16 else -4))
            set_pose_rot(arm_obj, "Tail1", (6, 0, tail_y))
            set_pose_rot(arm_obj, "Tail2", (8, 0, tail_y * 1.3))
            key_all(arm_obj, f)

    def anim_run():
        # Fast bounding hound gallop (16 frames loop at 30 fps)
        frames = [
            (1,  0.03, -14,  38, -28, -32,  26),
            (5, -0.04,  10, -24,  28,  34, -22),
            (9,  0.04,  16, -34,  18,  26, -30),
            (13,-0.03, -10,  28, -18, -26,  20),
            (17, 0.03, -14,  38, -28, -32,  26),
        ]
        for f, bob, spine_x, lf, rf, lb, rb in frames:
            reset_pose(arm_obj)
            set_pose_loc(arm_obj, "Pelvis", (0, 0, bob))
            set_pose_rot(arm_obj, "Spine", (spine_x, 0, 0))
            set_pose_rot(arm_obj, "Head", (-spine_x * 0.7, 0, 0))
            set_pose_rot(arm_obj, "LegF_Upper.L", (lf, 0, 0))
            set_pose_rot(arm_obj, "LegF_Upper.R", (rf, 0, 0))
            set_pose_rot(arm_obj, "LegB_Upper.L", (lb, 0, 0))
            set_pose_rot(arm_obj, "LegB_Upper.R", (rb, 0, 0))
            set_pose_rot(arm_obj, "Tail1", (-spine_x * 0.8, 0, 0))
            key_all(arm_obj, f)

    def anim_telegraph():
        # Coiled low ambush crouch (0.45s = ~14 frames)
        reset_pose(arm_obj)
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose_loc(arm_obj, "Pelvis", (0, 0.09, -0.10))
        set_pose_rot(arm_obj, "Spine", (-18, 0, 0))
        set_pose_rot(arm_obj, "Chest", (-12, 0, 0))
        set_pose_rot(arm_obj, "Head", (24, 0, 0))
        set_pose_rot(arm_obj, "LegF_Upper.L", (-32, 0, 12))
        set_pose_rot(arm_obj, "LegF_Upper.R", (-32, 0, -12))
        set_pose_rot(arm_obj, "LegB_Upper.L", (44, 0, 0))
        set_pose_rot(arm_obj, "LegB_Upper.R", (44, 0, 0))
        set_pose_rot(arm_obj, "Tail1", (32, 0, 0))
        key_all(arm_obj, 8)
        key_all(arm_obj, 14)

    def anim_attack():
        # Explosive forward pounce lunge (15 frames)
        reset_pose(arm_obj)
        set_pose_loc(arm_obj, "Pelvis", (0, 0.08, -0.09))
        set_pose_rot(arm_obj, "Spine", (-16, 0, 0))
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose_loc(arm_obj, "Pelvis", (0, -0.22, 0.14))
        set_pose_rot(arm_obj, "Spine", (22, 0, 0))
        set_pose_rot(arm_obj, "Head", (-12, 0, 0))
        set_pose_rot(arm_obj, "LegF_Upper.L", (54, 0, 0))
        set_pose_rot(arm_obj, "LegF_Upper.R", (54, 0, 0))
        set_pose_rot(arm_obj, "LegB_Upper.L", (-48, 0, 0))
        set_pose_rot(arm_obj, "LegB_Upper.R", (-48, 0, 0))
        set_pose_rot(arm_obj, "Tail1", (-22, 0, 0))
        key_all(arm_obj, 6)

        reset_pose(arm_obj)
        key_all(arm_obj, 15)

    def anim_death():
        reset_pose(arm_obj)
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose_loc(arm_obj, "Pelvis", (0, 0.04, -0.24))
        set_pose_rot(arm_obj, "Pelvis", (10, 78, 12))
        set_pose_rot(arm_obj, "Spine", (18, 0, -12))
        set_pose_rot(arm_obj, "Head", (-22, 16, 0))
        set_pose_rot(arm_obj, "LegF_Upper.L", (36, 0, 22))
        set_pose_rot(arm_obj, "LegF_Upper.R", (-24, 0, -18))
        set_pose_rot(arm_obj, "LegB_Upper.L", (28, 0, 15))
        set_pose_rot(arm_obj, "LegB_Upper.R", (-30, 0, -15))
        key_all(arm_obj, 14)

    create_clip("Rootcrawler_Idle", anim_idle)
    create_clip("Rootcrawler_Run", anim_run)
    create_clip("Rootcrawler_Telegraph", anim_telegraph)
    create_clip("Rootcrawler_Attack", anim_attack)
    create_clip("Rootcrawler_Death", anim_death)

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

    col = bpy.data.collections.new("MISCAST_Enemy_Rootcrawler")
    scene.collection.children.link(col)

    mats = {
        "dark_bark": make_mat("Mat_Rootcrawler_DarkBark", "#211C17", roughness=0.92),
        "mid_bark": make_mat("Mat_Rootcrawler_MidBark", "#433629", roughness=0.88),
        "dark_moss": make_mat("Mat_Rootcrawler_Moss", "#2E472A", roughness=0.88),
        "porcelain": make_mat("Mat_Rootcrawler_PorcelainMask", "#E4DFD2", roughness=0.42),
        "ink_crack": make_mat("Mat_Rootcrawler_InkCrack", "#14161B", roughness=0.86),
        "eye_amber": make_mat("Mat_Rootcrawler_EyeGlow", "#F2A93B", roughness=0.25, emission_strength=2.2),
        "claws": make_mat("Mat_Rootcrawler_Claws", "#BDB5A2", roughness=0.58),
    }

    mesh_obj = build_rootcrawler_mesh(mats, col)
    arm_obj = build_armature_and_skin(mesh_obj, col)
    build_animations(arm_obj)
    print("BUILD_ROOTCRAWLER_OK")


if __name__ == "__main__":
    main()
