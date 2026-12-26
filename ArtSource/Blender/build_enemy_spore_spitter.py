"""
Procedural Stylized 3D Enemy Builder: Enemy_SporeSpitter (MISCAST Biome 1 - Zoner)
Design spec (docs/features/enemies/design.md):
  - Batang kayu berongga penyembur spora (hollow dryad-trunk with glowing toxic spore core)
  - Slender, tall organic silhouette (~1.55m tall), grounded on splayed roots at Z=0.0, facing -Y
  - Chiaroscuro 70/25/5 palette: deep charred-umber bark, withered olive moss, bright toxic spore core (#B2F238)
  - Armature + 5 NLA clips: Idle, Move, Telegraph (core swells brightly!), Shoot, Death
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


def add_tapered_branch(bm, pts_r, mat_index=0, seg=8):
    rings = []
    for i, (pt, rad) in enumerate(pts_r):
        if i < len(pts_r) - 1:
            direction = (pts_r[i + 1][0] - pt).normalized()
        else:
            direction = (pt - pts_r[i - 1][0]).normalized()
        rot = direction.to_track_quat("Z", "Y").to_euler()
        rings.append((pt, rad, rad * 0.85, rot))
    add_lofted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=mat_index, seg=seg)


def add_uv_orb(bm, center, rx, ry, rz, mat_index=0, u_seg=12, v_seg=8):
    res = bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=1.0)
    verts = res["verts"]
    mat = Matrix.Translation(center) @ Matrix.Diagonal((rx, ry, rz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_index


def build_spore_spitter_mesh(mats, collection):
    # Materials: 0=dark_wood, 1=hollow_inner, 2=withered_moss, 3=spore_core, 4=spore_pod, 5=pale_fungus
    bm = bmesh.new()

    # 1. Twisted slender lower trunk (Z: 0.10 .. 0.72)
    lower_rings = [
        (Vector((0.0, 0.02, 0.10)), 0.165, 0.155, None),
        (Vector((0.0, 0.01, 0.28)), 0.125, 0.120, None),
        (Vector((0.0, 0.03, 0.48)), 0.108, 0.105, None),
        (Vector((0.0, 0.04, 0.68)), 0.132, 0.122, None),
    ]
    add_lofted_tube(bm, lower_rings, cap_start=True, cap_end=True, mat_index=0, seg=14)

    # 2. Four splayed crawling tripod/quad root-feet firmly grounded at Z=0.0
    foot_angles = (-145.0, -35.0, 40.0, 140.0)
    for deg in foot_angles:
        rad = math.radians(deg)
        dx, dy = math.sin(rad), math.cos(rad)
        pts = [
            (Vector((dx * 0.10, dy * 0.10, 0.22)), 0.068),
            (Vector((dx * 0.22, dy * 0.22, 0.12)), 0.052),
            (Vector((dx * 0.34, dy * 0.34, 0.036)), 0.036),
            (Vector((dx * 0.42, dy * 0.42, 0.008)), 0.014),
        ]
        add_tapered_branch(bm, pts, mat_index=0, seg=8)

    # 3. Hollow rib-cage split trunk framing the glowing spore cavity (Z: 0.65 .. 1.24)
    # Back curved wood shell (+Y side)
    back_shell = [
        (Vector((0.0, 0.10, 0.64)), 0.15, 0.085, None),
        (Vector((0.0, 0.16, 0.86)), 0.19, 0.095, None),
        (Vector((0.0, 0.14, 1.08)), 0.18, 0.090, None),
        (Vector((0.0, 0.05, 1.25)), 0.14, 0.110, None),
    ]
    add_lofted_tube(bm, back_shell, cap_start=True, cap_end=True, mat_index=0, seg=12)

    # Left & Right curved wooden rib pillars opening toward -Y (so glowing core shines directly forward!)
    for side in (-1.0, 1.0):
        rib_pts = [
            (Vector((side * 0.11, 0.01, 0.64)), 0.056),
            (Vector((side * 0.21, -0.05, 0.84)), 0.052),
            (Vector((side * 0.20, -0.08, 1.04)), 0.048),
            (Vector((side * 0.11, -0.02, 1.24)), 0.050),
        ]
        add_tapered_branch(bm, rib_pts, mat_index=0, seg=8)

        # Secondary outer moss vine wrap
        vine_pts = [
            (Vector((side * 0.14, 0.08, 0.50)), 0.032),
            (Vector((side * 0.23, 0.02, 0.78)), 0.036),
            (Vector((side * 0.22, -0.04, 1.08)), 0.030),
        ]
        add_tapered_branch(bm, vine_pts, mat_index=2, seg=6)

        # Long gaunt weeping-dryad arm branches flaring outward
        arm_pts = [
            (Vector((side * 0.16, 0.02, 1.18)), 0.046),
            (Vector((side * 0.34, -0.06, 1.14)), 0.034),
            (Vector((side * 0.44, -0.18, 0.96)), 0.022),
            (Vector((side * 0.48, -0.24, 0.82)), 0.010),
        ]
        add_tapered_branch(bm, arm_pts, mat_index=0, seg=7)

        # Secondary twig fork on forearm
        twig_pts = [
            (Vector((side * 0.36, -0.08, 1.11)), 0.020),
            (Vector((side * 0.48, -0.02, 1.24)), 0.012),
            (Vector((side * 0.54, 0.02, 1.32)), 0.006),
        ]
        add_tapered_branch(bm, twig_pts, mat_index=2, seg=5)

    # 4. Hooded dryad cowl/head crown + hollow-bark funnel beak (Z: 1.22 .. 1.58)
    head_rings = [
        (Vector((0.0, 0.02, 1.22)), 0.145, 0.135, None),
        (Vector((0.0, -0.03, 1.34)), 0.155, 0.148, Euler((math.radians(12), 0, 0), "XYZ")),
        (Vector((0.0, -0.08, 1.44)), 0.125, 0.122, Euler((math.radians(22), 0, 0), "XYZ")),
        (Vector((0.0, -0.04, 1.54)), 0.065, 0.072, Euler((math.radians(10), 0, 0), "XYZ")),
    ]
    add_lofted_tube(bm, head_rings, cap_start=True, cap_end=True, mat_index=0, seg=12)

    # Antler-like dryad twig crown for recognizable silhouette from isometric angle
    for side in (-1.0, 1.0):
        horn_pts = [
            (Vector((side * 0.08, 0.00, 1.42)), 0.030),
            (Vector((side * 0.19, 0.05, 1.56)), 0.020),
            (Vector((side * 0.26, 0.08, 1.68)), 0.009),
        ]
        add_tapered_branch(bm, horn_pts, mat_index=0, seg=6)
        # Pale fungus shelf ears
        add_uv_orb(bm, Vector((side * 0.15, -0.02, 1.33)), 0.078, 0.055, 0.018, mat_index=5, u_seg=10, v_seg=6)

    # Dark hollow inner throat recess behind glowing core
    add_uv_orb(bm, Vector((0.0, 0.04, 0.94)), 0.125, 0.105, 0.21, mat_index=1, u_seg=10, v_seg=8)

    # 5. GLOWING BLIGHT-SPORE CORE (bright focal beacon inside hollow chest cavity!)
    add_uv_orb(bm, Vector((0.0, -0.05, 0.94)), 0.118, 0.122, 0.142, mat_index=3, u_seg=14, v_seg=10)
    # Cluster of smaller glowing spore pustules around rim & crown
    pustules = [
        (Vector((-0.09, -0.10, 1.06)), 0.038, 4),
        (Vector((0.08, -0.11, 0.82)), 0.034, 4),
        (Vector((0.00, -0.15, 1.35)), 0.032, 3),  # glowing cyclops-spore eye under cowl
        (Vector((-0.14, -0.08, 0.88)), 0.026, 4),
        (Vector((0.14, -0.06, 1.02)), 0.028, 4),
    ]
    for ppos, prad, mi in pustules:
        add_uv_orb(bm, ppos, prad, prad, prad, mat_index=mi, u_seg=10, v_seg=8)

    mesh = bpy.data.meshes.new("SporeSpitter_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new("Enemy_SporeSpitter", mesh)
    collection.objects.link(obj)
    for k in ("dark_wood", "hollow_inner", "withered_moss", "spore_core", "spore_pod", "pale_fungus"):
        obj.data.materials.append(mats[k])

    sub = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Subsurf")
    return obj


def build_armature_and_skin(mesh_obj, collection):
    arm_data = bpy.data.armatures.new("SporeSpitterRig_Data")
    arm_obj = bpy.data.objects.new("Enemy_SporeSpitter_Rig", arm_data)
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
    add_bone("TrunkBase", (0, 0.01, 0.16), (0, 0.02, 0.62), "Root")
    add_bone("TrunkUpper", (0, 0.02, 0.62), (0, 0.02, 1.22), "TrunkBase", True)
    add_bone("CrownHead", (0, 0.02, 1.22), (0, -0.04, 1.62), "TrunkUpper", True)
    add_bone("SporeCore", (0, -0.05, 0.94), (0, -0.18, 0.94), "TrunkUpper")
    add_bone("Branch.L", (0.16, 0.02, 1.18), (0.46, -0.22, 0.86), "TrunkUpper")
    add_bone("Branch.R", (-0.16, 0.02, 1.18), (-0.46, -0.22, 0.86), "TrunkUpper")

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
    spore_center = Vector((0.0, -0.05, 0.94))
    for v in mesh_obj.data.vertices:
        co = v.co
        # Bind central spore orb directly to SporeCore bone so Telegraph can pulse its scale!
        if (co - spore_center).length <= 0.145 and co.y < 0.04:
            vgroups["SporeCore"].add([v.index], 1.0, "REPLACE")
            continue
        weights = []
        for bn in deform_bones:
            if bn == "SporeCore":
                continue
            b = bones[bn]
            d = seg_dist(co, b.head_local, b.tail_local)
            w = 1.0 / ((d + 0.045) ** 3.2)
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
        for f, sway, pulse in ((1, -4, 0.96), (19, 4, 1.08), (37, -4, 0.96)):
            reset_pose(arm_obj)
            set_pose(arm_obj, "TrunkUpper", rot_deg=(2, sway, 0))
            set_pose(arm_obj, "CrownHead", rot_deg=(-4, -sway * 0.6, 0))
            set_pose(arm_obj, "SporeCore", scale=(pulse, pulse, pulse))
            set_pose(arm_obj, "Branch.L", rot_deg=(0, 0, sway * 1.4))
            set_pose(arm_obj, "Branch.R", rot_deg=(0, 0, -sway * 1.4))
            key_all(arm_obj, f)

    def anim_move():
        # Creeping root-shuffle stride (24 frames loop)
        for f, tilt, bob, yaw in ((1, -8, 0.02, -7), (7, 0, -0.02, 0), (13, 8, 0.02, 7), (19, 0, -0.02, 0), (25, -8, 0.02, -7)):
            reset_pose(arm_obj)
            set_pose(arm_obj, "TrunkBase", rot_deg=(6, tilt, yaw), loc=(0, 0, bob))
            set_pose(arm_obj, "TrunkUpper", rot_deg=(8, -tilt * 0.5, 0))
            set_pose(arm_obj, "Branch.L", rot_deg=(12, 0, yaw * 1.6))
            set_pose(arm_obj, "Branch.R", rot_deg=(12, 0, -yaw * 1.6))
            key_all(arm_obj, f)

    def anim_telegraph():
        # 0.60s telegraph (18 frames): arches back, branches flare wide, SporeCore swells to 1.48x!
        reset_pose(arm_obj)
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "TrunkBase", rot_deg=(-14, 0, 0), loc=(0, 0.05, -0.04))
        set_pose(arm_obj, "TrunkUpper", rot_deg=(-20, 0, 0))
        set_pose(arm_obj, "CrownHead", rot_deg=(-14, 0, 0))
        set_pose(arm_obj, "SporeCore", scale=(1.48, 1.48, 1.48))
        set_pose(arm_obj, "Branch.L", rot_deg=(-26, 0, -34))
        set_pose(arm_obj, "Branch.R", rot_deg=(-26, 0, 34))
        key_all(arm_obj, 10)
        key_all(arm_obj, 18)

    def anim_shoot():
        # Snaps forward ejecting spore orb (16 frames)
        reset_pose(arm_obj)
        set_pose(arm_obj, "TrunkUpper", rot_deg=(-18, 0, 0))
        set_pose(arm_obj, "SporeCore", scale=(1.45, 1.45, 1.45))
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "TrunkBase", rot_deg=(18, 0, 0), loc=(0, -0.08, 0.02))
        set_pose(arm_obj, "TrunkUpper", rot_deg=(28, 0, 0))
        set_pose(arm_obj, "CrownHead", rot_deg=(12, 0, 0))
        set_pose(arm_obj, "SporeCore", scale=(0.68, 0.68, 0.68))
        set_pose(arm_obj, "Branch.L", rot_deg=(30, 0, 22))
        set_pose(arm_obj, "Branch.R", rot_deg=(30, 0, -22))
        key_all(arm_obj, 6)

        reset_pose(arm_obj)
        key_all(arm_obj, 16)

    def anim_death():
        reset_pose(arm_obj)
        key_all(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose(arm_obj, "TrunkBase", rot_deg=(62, 18, 0), loc=(0, -0.10, -0.12))
        set_pose(arm_obj, "TrunkUpper", rot_deg=(32, 10, 0))
        set_pose(arm_obj, "SporeCore", scale=(0.25, 0.25, 0.25))
        set_pose(arm_obj, "Branch.L", rot_deg=(40, 0, -35))
        set_pose(arm_obj, "Branch.R", rot_deg=(40, 0, 35))
        key_all(arm_obj, 16)

    create_clip("SporeSpitter_Idle", anim_idle)
    create_clip("SporeSpitter_Move", anim_move)
    create_clip("SporeSpitter_Telegraph", anim_telegraph)
    create_clip("SporeSpitter_Shoot", anim_shoot)
    create_clip("SporeSpitter_Death", anim_death)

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

    col = bpy.data.collections.new("MISCAST_Enemy_SporeSpitter")
    scene.collection.children.link(col)

    mats = {
        "dark_wood": make_mat("Mat_SporeSpitter_Bark", "#2B251C", roughness=0.92),
        "hollow_inner": make_mat("Mat_SporeSpitter_InnerHollow", "#121514", roughness=0.95),
        "withered_moss": make_mat("Mat_SporeSpitter_Moss", "#3E522B", roughness=0.88),
        "spore_core": make_mat("Mat_SporeSpitter_CoreGlow", "#B2F238", roughness=0.22, emission_strength=3.2),
        "spore_pod": make_mat("Mat_SporeSpitter_SporePod", "#82C42E", roughness=0.35, emission_strength=1.4),
        "pale_fungus": make_mat("Mat_SporeSpitter_Fungus", "#C8BE9C", roughness=0.72),
    }

    mesh_obj = build_spore_spitter_mesh(mats, col)
    arm_obj = build_armature_and_skin(mesh_obj, col)
    build_animations(arm_obj)
    print("BUILD_SPORE_SPITTER_OK")


if __name__ == "__main__":
    main()
