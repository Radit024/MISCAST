"""
Procedural Stylized 3D Character & Weapon Builder v2 for MISCAST (Blender 5.2 LTS)
Refined after visual QA pass 1:
  - Fixed perpendicular sleeve cross-sections (-26 deg tilt) for full athletic Raglan sleeves & cuffs
  - Extended Maroon sweater ribbed waistband overhang (Z=0.83) smoothly over Indigo jeans pelvis
  - Crisp non-subdivided rectangular glasses + anime eyes/brows + overlapping broad gouache hair wedges
  - Natural inward wrist cant on Knight Arming Sword grip
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

PROJECT_ROOT = r"d:\Unity Project\MISCAST"
BLEND_OUT = os.path.join(PROJECT_ROOT, "ArtSource", "Blender", "Hero_Miscast.blend")
MODELS_DIR = os.path.join(PROJECT_ROOT, "Assets", "_Game", "Art", "Models")
HERO_FBX_OUT = os.path.join(MODELS_DIR, "Hero_Miscast.fbx")
SWORD_FBX_OUT = os.path.join(MODELS_DIR, "Weapon_KnightSword.fbx")
PREVIEW_DIR = r"C:\Users\daffa\.gemini\antigravity\brain\240c0c91-3056-446a-ac30-7013515302bf\scratch"

os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)


def srgb_to_linear(c):
    def ch(x):
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (ch(c[0]), ch(c[1]), ch(c[2]), c[3] if len(c) > 3 else 1.0)


def make_mat(name, hex_rgb, roughness=0.86, metallic=0.0):
    r = int(hex_rgb[1:3], 16) / 255.0
    g = int(hex_rgb[3:5], 16) / 255.0
    b = int(hex_rgb[5:7], 16) / 255.0
    mat = bpy.data.materials.new(name=name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    lin = srgb_to_linear((r, g, b, 1.0))
    if bsdf:
        bsdf.inputs["Base Color"].default_value = lin
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    mat.diffuse_color = lin
    return mat


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0


def new_mesh_obj(name, bm, collection, smooth=True, subsurf=0):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)

    if subsurf > 0:
        mod = obj.modifiers.new(name="Subsurf", type='SUBSURF')
        mod.levels = subsurf
        mod.render_levels = subsurf
    return obj


def add_lofted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=0, seg=16):
    ring_verts = []
    for item in rings:
        center, rx, ry = item[0], item[1], item[2]
        rot = item[3] if len(item) > 3 and item[3] is not None else Euler((0, 0, 0), 'XYZ')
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


def build_knight_sword(mats, collection, name="Weapon_KnightSword"):
    bm = bmesh.new()
    pommel_rings = [
        (Vector((0, 0, -0.205)), 0.016, 0.012, None),
        (Vector((0, 0, -0.192)), 0.029, 0.019, None),
        (Vector((0, 0, -0.172)), 0.031, 0.020, None),
        (Vector((0, 0, -0.155)), 0.018, 0.013, None),
    ]
    add_lofted_tube(bm, pommel_rings, cap_start=True, cap_end=True, mat_index=0)

    grip_rings = []
    for i in range(12):
        t = i / 11.0
        z = -0.155 + t * 0.143
        ridge = 1.0 + (0.07 if i % 2 == 1 else -0.03)
        grip_rings.append((Vector((0, 0, z)), 0.0165 * ridge, 0.0125 * ridge, None))
    add_lofted_tube(bm, grip_rings, cap_start=False, cap_end=True, mat_index=1)

    guard_rings = []
    for i in range(9):
        u = (i / 8.0) * 2.0 - 1.0
        x = u * 0.130
        curve_z = 0.005 + (u * u) * 0.024
        tz = 0.016 * (1.0 - 0.35 * abs(u)) + (0.006 if abs(u) > 0.8 else 0.0)
        ty = 0.017 * (1.0 - 0.42 * abs(u))
        guard_rings.append((Vector((x, 0, curve_z)), ty, tz, Euler((0, math.radians(90), 0), 'XYZ')))
    add_lofted_tube(bm, guard_rings, cap_start=True, cap_end=True, mat_index=0)
    add_box(bm, Vector((0, 0, 0.008)), (0.046, 0.030, 0.036), mat_index=0)

    blade_profiles = [
        (0.018, 0.030, 0.0080),
        (0.200, 0.028, 0.0072),
        (0.450, 0.025, 0.0064),
        (0.680, 0.020, 0.0050),
        (0.810, 0.011, 0.0034),
        (0.890, 0.0014, 0.0010),
    ]
    b_rings = []
    for z, hw, ht in blade_profiles:
        pts = [
            Vector((hw, 0.0, z)),
            Vector((hw * 0.36, ht, z)),
            Vector((0.0, ht * 0.65, z)),
            Vector((-hw * 0.36, ht, z)),
            Vector((-hw, 0.0, z)),
            Vector((-hw * 0.36, -ht, z)),
            Vector((0.0, -ht * 0.65, z)),
            Vector((hw * 0.36, -ht, z)),
        ]
        b_rings.append([bm.verts.new(p) for p in pts])

    for r in range(len(b_rings) - 1):
        r0, r1 = b_rings[r], b_rings[r + 1]
        for i in range(8):
            ni = (i + 1) % 8
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = 0

    tip = bm.verts.new(Vector((0.0, 0.0, 0.915)))
    for i in range(8):
        ni = (i + 1) % 8
        f = bm.faces.new((b_rings[-1][i], b_rings[-1][ni], tip))
        f.material_index = 0

    obj = new_mesh_obj(name, bm, collection, smooth=False, subsurf=0)
    obj.data.materials.append(mats["steel"])
    obj.data.materials.append(mats["grip"])
    return obj


def build_hero_character(mats, collection):
    """
    Builds organic/cloth body + layered anime hair with Subsurf=1, PLUS crisp hard-surface details
    (rectangular glasses, eyes, brows, sleeve patch) merged after subdivision so frames stay sharp!
    """
    bm = bmesh.new()

    # 1. BOOTS (Z: 0.00 .. 0.18)
    for side in (-1.0, 1.0):
        sx = side * 0.102
        sole_rings = [
            (Vector((sx, -0.042, 0.000)), 0.058, 0.122, None),
            (Vector((sx, -0.042, 0.030)), 0.060, 0.124, None),
        ]
        add_lofted_tube(bm, sole_rings, cap_start=True, cap_end=True, mat_index=9)

        boot_rings = [
            (Vector((sx, -0.044, 0.028)), 0.056, 0.116, None),
            (Vector((sx, -0.038, 0.072)), 0.052, 0.106, None),
            (Vector((sx, -0.010, 0.110)), 0.049, 0.066, None),
            (Vector((sx, 0.004, 0.155)), 0.050, 0.056, None),
            (Vector((sx, 0.005, 0.184)), 0.053, 0.058, None),
        ]
        add_lofted_tube(bm, boot_rings, cap_start=False, cap_end=True, mat_index=8)

    # 2. TAPERED JEANS + SEAMLESS PELVIS (Z: 0.17 .. 0.92)
    for side in (-1.0, 1.0):
        sx = side * 0.102
        cuff_rings = [
            (Vector((sx, 0.004, 0.172)), 0.058, 0.062, None),
            (Vector((sx, 0.004, 0.194)), 0.060, 0.064, None),
            (Vector((sx, 0.004, 0.212)), 0.055, 0.059, None),
        ]
        add_lofted_tube(bm, cuff_rings, cap_start=True, cap_end=True, mat_index=7)

        leg_rings = [
            (Vector((sx, 0.004, 0.208)), 0.052, 0.056, None),
            (Vector((sx, 0.006, 0.360)), 0.064, 0.068, None),
            (Vector((sx, -0.006, 0.510)), 0.068, 0.072, None),
            (Vector((sx * 0.96, -0.002, 0.680)), 0.082, 0.088, None),
            (Vector((sx * 0.85, 0.004, 0.855)), 0.094, 0.102, None),
        ]
        add_lofted_tube(bm, leg_rings, cap_start=False, cap_end=True, mat_index=7)

    hips_rings = [
        (Vector((0.0, 0.004, 0.770)), 0.162, 0.106, None),
        (Vector((0.0, 0.004, 0.840)), 0.166, 0.110, None),
        (Vector((0.0, 0.002, 0.910)), 0.158, 0.104, None),
    ]
    add_lofted_tube(bm, hips_rings, cap_start=True, cap_end=True, mat_index=7)

    # 3. RAGLAN SWEATER TORSO (Overhangs jeans cleanly from Z=0.825 up to Z=1.405!)
    torso_rings = [
        (Vector((0.0, 0.002, 0.825)), 0.168, 0.112, None),   # bottom ribbed hem overhanging jeans!
        (Vector((0.0, 0.002, 0.875)), 0.174, 0.116, None),   # ribbed waistband fullness
        (Vector((0.0, 0.000, 0.905)), 0.166, 0.112, None),   # slight blouson gather above hem
        (Vector((0.0, -0.004, 1.060)), 0.176, 0.118, None),
        (Vector((0.0, -0.008, 1.225)), 0.194, 0.128, None),  # athletic chest
        (Vector((0.0, -0.004, 1.335)), 0.176, 0.114, None),
        (Vector((0.0, 0.000, 1.400)), 0.102, 0.084, None),
    ]
    add_lofted_tube(bm, torso_rings, cap_start=True, cap_end=True, mat_index=0)

    collar_rings = [
        (Vector((0.0, 0.000, 1.388)), 0.106, 0.088, None),
        (Vector((0.0, -0.002, 1.415)), 0.080, 0.072, None),
        (Vector((0.0, 0.000, 1.432)), 0.066, 0.064, None),
    ]
    add_lofted_tube(bm, collar_rings, cap_start=False, cap_end=True, mat_index=1)

    # 4. FULL ROUND NAVY RAGLAN SLEEVES & HANDS (Perpendicular cross-section!)
    # Arm axis goes ΔX = side * 0.20, ΔZ = -0.44 -> angle from -Z is ~24 deg -> ring normal tilt around Y is -side * 24 deg!
    for side in (-1.0, 1.0):
        raglan_rot = Euler((math.radians(0), math.radians(-side * 16), 0.0), 'XYZ')
        upper_rot = Euler((math.radians(4), math.radians(-side * 24), 0.0), 'XYZ')
        fore_rot = Euler((math.radians(-10), math.radians(-side * 22), 0.0), 'XYZ')

        sleeve_rings = [
            (Vector((side * 0.092, -0.002, 1.392)), 0.052, 0.082, raglan_rot),  # diagonal raglan seam up to collar!
            (Vector((side * 0.155, -0.002, 1.355)), 0.068, 0.092, raglan_rot),  # raglan shoulder cap
            (Vector((side * 0.205, 0.002, 1.310)), 0.066, 0.072, upper_rot),    # full round deltoid
            (Vector((side * 0.255, 0.008, 1.205)), 0.060, 0.064, upper_rot),    # full round bicep
            (Vector((side * 0.298, 0.012, 1.110)), 0.056, 0.058, upper_rot),    # elbow
            (Vector((side * 0.338, -0.008, 1.005)), 0.052, 0.054, fore_rot),    # forearm
            (Vector((side * 0.368, -0.030, 0.925)), 0.044, 0.046, fore_rot),    # cuff gather
            (Vector((side * 0.380, -0.040, 0.892)), 0.040, 0.042, fore_rot),    # ribbed navy wrist cuff
        ]
        add_lofted_tube(bm, sleeve_rings, cap_start=True, cap_end=True, mat_index=1)

        hand_rings = [
            (Vector((side * 0.382, -0.042, 0.890)), 0.034, 0.028, fore_rot),
            (Vector((side * 0.398, -0.054, 0.852)), 0.040, 0.032, fore_rot),
            (Vector((side * 0.406, -0.062, 0.818)), 0.034, 0.026, fore_rot),
        ]
        add_lofted_tube(bm, hand_rings, cap_start=True, cap_end=True, mat_index=2)
        add_box(
            bm,
            Vector((side * 0.376, -0.074, 0.856)),
            (0.024, 0.040, 0.024),
            Euler((math.radians(24), 0, math.radians(side * -18)), 'XYZ'),
            mat_index=2
        )

    # 5. NECK & ANIME HEAD
    neck_rings = [
        (Vector((0.0, 0.002, 1.408)), 0.055, 0.054, None),
        (Vector((0.0, -0.004, 1.460)), 0.049, 0.049, None),
        (Vector((0.0, -0.006, 1.500)), 0.052, 0.052, None),
    ]
    add_lofted_tube(bm, neck_rings, cap_start=False, cap_end=True, mat_index=2)

    head_rings = [
        (Vector((0.0, -0.032, 1.478)), 0.040, 0.046, None),
        (Vector((0.0, -0.020, 1.512)), 0.078, 0.088, None),
        (Vector((0.0, -0.010, 1.562)), 0.096, 0.106, None),
        (Vector((0.0, -0.004, 1.615)), 0.102, 0.112, None),
        (Vector((0.0, 0.004, 1.672)), 0.098, 0.108, None),
        (Vector((0.0, 0.008, 1.720)), 0.068, 0.076, None),
    ]
    add_lofted_tube(bm, head_rings, cap_start=True, cap_end=True, mat_index=2)

    for side in (-1.0, 1.0):
        add_box(
            bm,
            Vector((side * 0.102, 0.004, 1.582)),
            (0.022, 0.034, 0.050),
            Euler((0, 0, math.radians(side * -10)), 'XYZ'),
            mat_index=2
        )

    # 6. FULL VOLUMINOUS LAYERED ANIME HAIR (Broad overlapping gouache wedges, not thin wires!)
    hair_cap_rings = [
        (Vector((0.0, 0.026, 1.535)), 0.104, 0.106, None),
        (Vector((0.0, 0.010, 1.595)), 0.116, 0.122, None),
        (Vector((0.0, 0.002, 1.658)), 0.120, 0.126, None),
        (Vector((0.0, 0.002, 1.718)), 0.110, 0.118, None),
        (Vector((0.0, 0.006, 1.758)), 0.072, 0.080, None),
    ]
    add_lofted_tube(bm, hair_cap_rings, cap_start=False, cap_end=True, mat_index=3)

    def add_hair_wedge(start, mid, tip_pt, w_base=0.048, thick=0.026):
        dir1 = (mid - start).normalized()
        dir2 = (tip_pt - mid).normalized()
        r1 = dir1.to_track_quat('Z', 'Y').to_euler()
        r2 = dir2.to_track_quat('Z', 'Y').to_euler()
        locks = [
            (start, w_base, thick, r1),
            (start.lerp(mid, 0.55), w_base * 0.90, thick * 0.88, r1),
            (mid, w_base * 0.62, thick * 0.65, r2),
            (tip_pt, 0.006, 0.004, r2),
        ]
        add_lofted_tube(bm, locks, cap_start=True, cap_end=True, mat_index=3, seg=10)

    # Sweeping layered bangs framing forehead right above glasses (Z=1.615)
    bangs = [
        (Vector((-0.058, -0.075, 1.705)), Vector((-0.072, -0.120, 1.662)), Vector((-0.056, -0.126, 1.618)), 0.046),
        (Vector((-0.022, -0.082, 1.715)), Vector((-0.028, -0.128, 1.665)), Vector((-0.014, -0.130, 1.614)), 0.048),
        (Vector((0.015, -0.084, 1.716)), Vector((0.024, -0.128, 1.664)), Vector((0.032, -0.129, 1.612)), 0.050),
        (Vector((0.052, -0.076, 1.706)), Vector((0.068, -0.120, 1.660)), Vector((0.064, -0.124, 1.618)), 0.046),
        # Sidebangs framing temples beside glasses
        (Vector((0.085, -0.052, 1.685)), Vector((0.108, -0.085, 1.632)), Vector((0.102, -0.082, 1.568)), 0.042),
        (Vector((-0.085, -0.052, 1.685)), Vector((-0.108, -0.085, 1.632)), Vector((-0.102, -0.082, 1.568)), 0.042),
    ]
    for s, m, t, w in bangs:
        add_hair_wedge(s, m, t, w_base=w, thick=0.024)

    # Messy crown & back wedges matching miscast_key_art_hero_v2 silhouette
    crown_and_nape = [
        (Vector((0.00, -0.01, 1.735)), Vector((-0.022, -0.025, 1.772)), Vector((-0.048, -0.035, 1.792)), 0.054),
        (Vector((0.025, 0.015, 1.732)), Vector((0.062, 0.015, 1.768)), Vector((0.102, 0.028, 1.778)), 0.050),
        (Vector((-0.025, 0.018, 1.732)), Vector((-0.065, 0.018, 1.765)), Vector((-0.105, 0.032, 1.775)), 0.050),
        (Vector((0.00, 0.045, 1.725)), Vector((0.010, 0.088, 1.758)), Vector((0.018, 0.125, 1.762)), 0.054),
        (Vector((0.095, 0.005, 1.660)), Vector((0.132, 0.015, 1.632)), Vector((0.142, 0.035, 1.585)), 0.046),
        (Vector((-0.095, 0.005, 1.660)), Vector((-0.132, 0.015, 1.632)), Vector((-0.142, 0.035, 1.585)), 0.046),
        (Vector((-0.052, 0.088, 1.635)), Vector((-0.072, 0.128, 1.590)), Vector((-0.078, 0.138, 1.535)), 0.048),
        (Vector((0.000, 0.098, 1.638)), Vector((0.000, 0.136, 1.588)), Vector((0.004, 0.146, 1.522)), 0.052),
        (Vector((0.052, 0.088, 1.635)), Vector((0.072, 0.128, 1.590)), Vector((0.078, 0.138, 1.535)), 0.048),
        (Vector((-0.034, 0.084, 1.572)), Vector((-0.048, 0.112, 1.525)), Vector((-0.052, 0.116, 1.478)), 0.040),
        (Vector((0.034, 0.084, 1.572)), Vector((0.048, 0.112, 1.525)), Vector((0.052, 0.116, 1.478)), 0.040),
    ]
    for s, m, t, w in crown_and_nape:
        add_hair_wedge(s, m, t, w_base=w, thick=0.028)

    # Bake smooth Subsurf=1 onto organic body first, THEN append sharp hard-surface glasses/eyes/nose/patch!
    hero_obj = new_mesh_obj("Hero_Body", bm, collection, smooth=True, subsurf=1)
    bpy.context.view_layer.objects.active = hero_obj
    bpy.ops.object.modifier_apply(modifier="Subsurf")

    # Now append crisp un-shrunk rectangular glasses, nose bridge, anime eyes/brows, and torn sleeve patch!
    bm_sharp = bmesh.new()
    bm_sharp.from_mesh(hero_obj.data)

    # Crisp anime nose bridge
    add_box(bm_sharp, Vector((0.0, -0.112, 1.570)), (0.016, 0.026, 0.036), Euler((math.radians(-14), 0, 0), 'XYZ'), mat_index=2)

    # Crisp Anime Eyes + Determined Brows
    for side in (-1.0, 1.0):
        add_box(bm_sharp, Vector((side * 0.039, -0.106, 1.596)), (0.034, 0.010, 0.018),
                Euler((0, 0, math.radians(side * 5)), 'XYZ'), mat_index=6)
        add_box(bm_sharp, Vector((side * 0.037, -0.110, 1.596)), (0.018, 0.010, 0.017),
                Euler((0, 0, math.radians(side * 5)), 'XYZ'), mat_index=3)
        add_box(bm_sharp, Vector((side * 0.040, -0.112, 1.615)), (0.040, 0.010, 0.007),
                Euler((0, math.radians(side * -9), math.radians(side * 5)), 'XYZ'), mat_index=3)

    # Crisp Rectangular Dark-Rimmed Glasses (Signature look from photo & concept art!)
    fy = -0.125
    fz = 1.595
    for side in (-1.0, 1.0):
        cx = side * 0.042
        # Semi-glossy slate-cyan lens
        add_box(bm_sharp, Vector((cx, fy + 0.002, fz)), (0.046, 0.003, 0.028), mat_index=5)
        # Sharp rectangular rim bars
        add_box(bm_sharp, Vector((cx, fy, fz + 0.015)), (0.052, 0.007, 0.006), mat_index=4)
        add_box(bm_sharp, Vector((cx, fy, fz - 0.015)), (0.052, 0.006, 0.005), mat_index=4)
        add_box(bm_sharp, Vector((cx - side * 0.024, fy, fz)), (0.0055, 0.006, 0.032), mat_index=4)
        add_box(bm_sharp, Vector((cx + side * 0.024, fy, fz)), (0.0065, 0.007, 0.032), mat_index=4)
        # Temple arm back to ear
        add_box(
            bm_sharp,
            Vector((side * 0.084, -0.056, fz + 0.005)),
            (0.005, 0.136, 0.0055),
            Euler((0, 0, math.radians(side * -13)), 'XYZ'),
            mat_index=4
        )
    add_box(bm_sharp, Vector((0.0, fy - 0.001, fz + 0.005)), (0.022, 0.007, 0.0055), mat_index=4)

    # Subtle distressed maroon fabric tear flush on upper-right navy sleeve (-X side)
    add_box(
        bm_sharp,
        Vector((-0.242, -0.052, 1.235)),
        (0.028, 0.012, 0.032),
        Euler((math.radians(10), math.radians(24), math.radians(-12)), 'XYZ'),
        mat_index=0
    )

    bm_sharp.normal_update()
    bm_sharp.to_mesh(hero_obj.data)
    bm_sharp.free()

    ordered_mats = [
        mats["maroon"],
        mats["navy"],
        mats["skin"],
        mats["hair"],
        mats["glasses_frame"],
        mats["glasses_lens"],
        mats["sclera"],
        mats["jeans"],
        mats["boots"],
        mats["sole"],
    ]
    for m in ordered_mats:
        hero_obj.data.materials.append(m)

    return hero_obj


def build_armature_and_skin(hero_obj, sword_obj, collection):
    arm_data = bpy.data.armatures.new("HeroRig_Data")
    arm_obj = bpy.data.objects.new("Hero_Miscast", arm_data)
    collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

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
    add_bone("Chest", (0, -0.004, 1.18), (0, 0.0, 1.39), "Spine", True)
    add_bone("Neck", (0, 0.0, 1.39), (0, -0.006, 1.495), "Chest", True)
    add_bone("Head", (0, -0.006, 1.495), (0, 0.0, 1.75), "Neck", True)

    for tag, s in (("L", 1.0), ("R", -1.0)):
        add_bone(f"UpperArm.{tag}", (s * 0.185, 0.0, 1.325), (s * 0.298, 0.012, 1.110), "Chest")
        add_bone(f"LowerArm.{tag}", (s * 0.298, 0.012, 1.110), (s * 0.380, -0.040, 0.892), f"UpperArm.{tag}", True)
        add_bone(f"Hand.{tag}", (s * 0.380, -0.040, 0.892), (s * 0.408, -0.064, 0.815), f"LowerArm.{tag}", True)

        add_bone(f"UpperLeg.{tag}", (s * 0.102, 0.004, 0.840), (s * 0.102, -0.006, 0.510), "Hips")
        add_bone(f"LowerLeg.{tag}", (s * 0.102, -0.006, 0.510), (s * 0.102, 0.004, 0.155), f"UpperLeg.{tag}", True)
        add_bone(f"Foot.{tag}", (s * 0.102, 0.004, 0.155), (s * 0.102, -0.115, 0.025), f"LowerLeg.{tag}", True)

    # Natural inward-angled sword grip in right hand (-X), pointing forward-left (-Y, +X*0.18) like concept art!
    add_bone("Sword.R", (-0.394, -0.054, 0.852), (-0.285, -0.545, 0.695), "Hand.R")

    bpy.ops.object.mode_set(mode='OBJECT')

    hero_obj.parent = arm_obj
    arm_mod = hero_obj.modifiers.new(name="Armature", type='ARMATURE')
    arm_mod.object = arm_obj

    bone_names = [
        "Hips", "Spine", "Chest", "Neck", "Head",
        "UpperArm.L", "LowerArm.L", "Hand.L",
        "UpperArm.R", "LowerArm.R", "Hand.R",
        "UpperLeg.L", "LowerLeg.L", "Foot.L",
        "UpperLeg.R", "LowerLeg.R", "Foot.R",
    ]
    vgroups = {bn: hero_obj.vertex_groups.new(name=bn) for bn in bone_names}

    def seg_dist(p, a, b):
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-6, ab.length_squared)))
        return (p - (a + ab * t)).length

    bones = arm_obj.data.bones
    for v in hero_obj.data.vertices:
        co = v.co
        if co.z >= 1.480 and abs(co.x) < 0.175:
            vgroups["Head"].add([v.index], 1.0, 'REPLACE')
            continue
        if 1.405 <= co.z < 1.480 and abs(co.x) < 0.085:
            vgroups["Neck"].add([v.index], 0.75, 'REPLACE')
            vgroups["Head"].add([v.index], 0.25, 'REPLACE')
            continue

        weights = []
        for bn in bone_names:
            if bn == "Head":
                continue
            b = bones[bn]
            d = seg_dist(co, b.head_local, b.tail_local)
            w = 1.0 / ((d + 0.035) ** 3.2)
            weights.append((w, bn))
        weights.sort(reverse=True)
        top = weights[:2]
        tot = sum(w for w, _ in top)
        for w, bn in top:
            vgroups[bn].add([v.index], w / tot, 'REPLACE')

    sword_bone = arm_obj.data.bones["Sword.R"]
    sword_dir = (sword_bone.tail_local - sword_bone.head_local).normalized()
    sword_rot = sword_dir.to_track_quat('Z', 'Y').to_euler()

    sword_attached = sword_obj.copy()
    sword_attached.data = sword_obj.data.copy()
    sword_attached.name = "Hero_EquippedSword"
    collection.objects.link(sword_attached)

    mat_sword = Matrix.Translation(sword_bone.head_local) @ sword_rot.to_matrix().to_4x4()
    sword_attached.data.transform(mat_sword)
    sword_attached.data.update()
    sword_attached.parent = arm_obj
    s_mod = sword_attached.modifiers.new(name="Armature", type='ARMATURE')
    s_mod.object = arm_obj
    svg = sword_attached.vertex_groups.new(name="Sword.R")
    svg.add([v.index for v in sword_attached.data.vertices], 1.0, 'REPLACE')

    return arm_obj, sword_attached


def set_pose_rot(arm_obj, bone_name, deg_xyz):
    pb = arm_obj.pose.bones[bone_name]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = Euler([math.radians(d) for d in deg_xyz], 'XYZ')


def set_pose_loc(arm_obj, bone_name, loc_xyz):
    arm_obj.pose.bones[bone_name].location = Vector(loc_xyz)


def key_all_pose(arm_obj, frame):
    for pb in arm_obj.pose.bones:
        pb.keyframe_insert(data_path="location", frame=frame)
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def reset_pose(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.location = Vector((0, 0, 0))
        pb.rotation_euler = Euler((0, 0, 0), 'XYZ')


def build_animations(arm_obj):
    arm_obj.animation_data_create()

    def create_clip(clip_name, keyframes_fn):
        act = bpy.data.actions.new(name=clip_name)
        act.use_fake_user = True
        arm_obj.animation_data.action = act
        reset_pose(arm_obj)
        keyframes_fn()
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = clip_name
        end_f = int(max(act.frame_range[1], 2))
        strip = track.strips.new(clip_name, 1, act)
        strip.action_frame_start = 1
        strip.action_frame_end = end_f
        track.mute = True
        return act

    def anim_idle():
        for f, bob, breathe in ((1, 0.0, 0.0), (19, -0.018, 3.5), (36, 0.0, 0.0)):
            reset_pose(arm_obj)
            set_pose_loc(arm_obj, "Hips", (0, 0, bob))
            set_pose_rot(arm_obj, "Chest", (breathe, 0, -5))
            set_pose_rot(arm_obj, "Head", (-breathe * 0.6, 0, 5))
            set_pose_rot(arm_obj, "UpperArm.R", (-8, -6, -4))
            set_pose_rot(arm_obj, "LowerArm.R", (20 + breathe, 0, 0))
            set_pose_rot(arm_obj, "UpperArm.L", (6, 5, 4))
            set_pose_rot(arm_obj, "LowerArm.L", (16, 0, 0))
            set_pose_rot(arm_obj, "UpperLeg.L", (-5, 0, -2))
            set_pose_rot(arm_obj, "LowerLeg.L", (10, 0, 0))
            set_pose_rot(arm_obj, "UpperLeg.R", (4, 0, 2))
            set_pose_rot(arm_obj, "LowerLeg.R", (8, 0, 0))
            key_all_pose(arm_obj, f)

    def anim_run():
        poses = [
            (1,  28, -26, 36, 14, -22, 24,  0.015),
            (6,   0,   0, 18, 42,   0,  0, -0.025),
            (11, -26, 28, 14, 36,  24, -22, 0.015),
            (16,  0,   0, 42, 18,   0,  0, -0.025),
            (21, 28, -26, 36, 14, -22, 24,  0.015),
        ]
        for f, leg_l, leg_r, knee_l, knee_r, arm_l, arm_r, bob in poses:
            reset_pose(arm_obj)
            set_pose_loc(arm_obj, "Hips", (0, 0, bob))
            set_pose_rot(arm_obj, "Spine", (14, 0, 0))
            set_pose_rot(arm_obj, "Chest", (8, 0, arm_l * 0.25))
            set_pose_rot(arm_obj, "Head", (-16, 0, -arm_l * 0.2))
            set_pose_rot(arm_obj, "UpperLeg.L", (leg_l, 0, 0))
            set_pose_rot(arm_obj, "LowerLeg.L", (-knee_l, 0, 0))
            set_pose_rot(arm_obj, "UpperLeg.R", (leg_r, 0, 0))
            set_pose_rot(arm_obj, "LowerLeg.R", (-knee_r, 0, 0))
            set_pose_rot(arm_obj, "UpperArm.L", (arm_l, 0, 0))
            set_pose_rot(arm_obj, "LowerArm.L", (28, 0, 0))
            set_pose_rot(arm_obj, "UpperArm.R", (arm_r * 0.6 - 12, -10, 0))
            set_pose_rot(arm_obj, "LowerArm.R", (24, 0, 0))
            key_all_pose(arm_obj, f)

    def anim_slash():
        reset_pose(arm_obj)
        set_pose_rot(arm_obj, "Chest", (6, 0, 32))
        set_pose_rot(arm_obj, "UpperArm.R", (-42, -35, -28))
        set_pose_rot(arm_obj, "LowerArm.R", (38, 0, -20))
        key_all_pose(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose_loc(arm_obj, "Hips", (0, -0.06, -0.03))
        set_pose_rot(arm_obj, "Spine", (16, 0, -18))
        set_pose_rot(arm_obj, "Chest", (12, 0, -42))
        set_pose_rot(arm_obj, "Head", (-14, 0, 28))
        set_pose_rot(arm_obj, "UpperArm.R", (52, 24, 48))
        set_pose_rot(arm_obj, "LowerArm.R", (10, 0, 25))
        set_pose_rot(arm_obj, "Sword.R", (22, 0, 35))
        set_pose_rot(arm_obj, "UpperArm.L", (-24, 15, -20))
        key_all_pose(arm_obj, 8)

        reset_pose(arm_obj)
        key_all_pose(arm_obj, 18)

    def anim_dash():
        reset_pose(arm_obj)
        key_all_pose(arm_obj, 1)

        reset_pose(arm_obj)
        set_pose_loc(arm_obj, "Hips", (0, -0.08, -0.07))
        set_pose_rot(arm_obj, "Spine", (28, 0, 0))
        set_pose_rot(arm_obj, "Chest", (18, 0, -12))
        set_pose_rot(arm_obj, "Head", (-32, 0, 10))
        set_pose_rot(arm_obj, "UpperLeg.L", (42, 0, 0))
        set_pose_rot(arm_obj, "LowerLeg.L", (-52, 0, 0))
        set_pose_rot(arm_obj, "UpperLeg.R", (-38, 0, 0))
        set_pose_rot(arm_obj, "LowerLeg.R", (-18, 0, 0))
        set_pose_rot(arm_obj, "UpperArm.R", (-35, -18, 0))
        set_pose_rot(arm_obj, "UpperArm.L", (-32, 18, 0))
        key_all_pose(arm_obj, 5)

        reset_pose(arm_obj)
        key_all_pose(arm_obj, 12)

    create_clip("Hero_Idle", anim_idle)
    create_clip("Hero_Run", anim_run)
    create_clip("Hero_Slash", anim_slash)
    create_clip("Hero_Dash", anim_dash)

    reset_pose(arm_obj)
    arm_obj.animation_data.action = None
    for t in arm_obj.animation_data.nla_tracks:
        t.mute = False


def render_preview_sheet(arm_obj):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.film_transparent = False
    scene.render.resolution_x = 640
    scene.render.resolution_y = 760

    scene.render.use_freestyle = True
    vl = bpy.context.view_layer
    vl.use_freestyle = True
    ls = vl.freestyle_settings.linesets[0] if vl.freestyle_settings.linesets else vl.freestyle_settings.linesets.new("SumiInk")
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("SumiInkStyle")
    ls.linestyle.color = (0.04, 0.04, 0.05)
    ls.linestyle.thickness = 2.2

    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background") if world.node_tree else None
    if bg:
        bg.inputs[0].default_value = srgb_to_linear((0.09, 0.10, 0.12, 1.0))
        bg.inputs[1].default_value = 1.0

    def add_light(lname, ltype, energy, color, loc, rot_deg):
        ld = bpy.data.lights.new(lname, type=ltype)
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], 'XYZ')
        return lo

    lights = [
        add_light("KeyLight", 'SUN', 3.3, (1.0, 0.96, 0.90), (2, -3, 4), (48, 12, 28)),
        add_light("CyanRim", 'SUN', 1.7, (0.42, 0.86, 0.96), (-2, 3, 3), (55, 0, -145)),
        add_light("FoxfireRim", 'AREA', 55.0, (1.0, 0.58, 0.24), (-1.7, -1.8, 1.3), (75, 0, -35)),
    ]

    # Relaxed heroic combat-ready stance for the turnaround render!
    set_pose_rot(arm_obj, "Spine", (3, 0, -5))
    set_pose_rot(arm_obj, "Chest", (2, 0, -8))
    set_pose_rot(arm_obj, "Head", (-3, 0, 12))
    set_pose_rot(arm_obj, "UpperArm.R", (10, 14, -8))
    set_pose_rot(arm_obj, "LowerArm.R", (26, 0, 12))
    set_pose_rot(arm_obj, "UpperArm.L", (-6, -12, 5))
    set_pose_rot(arm_obj, "LowerArm.L", (22, 0, -8))
    set_pose_rot(arm_obj, "UpperLeg.L", (-6, 0, -3))
    set_pose_rot(arm_obj, "LowerLeg.L", (10, 0, 0))
    set_pose_rot(arm_obj, "UpperLeg.R", (6, 0, 3))
    set_pose_rot(arm_obj, "LowerLeg.R", (8, 0, 0))

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    views = [
        ("v1_front34.png", False, 54.0, Vector((-1.35, -2.45, 1.22)), Vector((0.0, 0.0, 0.96))),
        ("v2_back_raglan.png", False, 54.0, Vector((-1.45, 2.35, 1.24)), Vector((0.0, 0.0, 0.96))),
        ("v3_iso_game.png", True, 2.25, Vector((-2.3, -2.3, 2.95)), Vector((0.0, 0.0, 0.90))),
    ]

    for fname, is_ortho, val, loc, tgt in views:
        cam_data.type = 'ORTHO' if is_ortho else 'PERSP'
        if is_ortho:
            cam_data.ortho_scale = val
        else:
            cam_data.lens = val
        cam_obj.location = loc
        cam_obj.rotation_euler = (tgt - loc).normalized().to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(PREVIEW_DIR, fname)
        bpy.ops.render.render(write_still=True)

    reset_pose(arm_obj)
    for obj in lights + [cam_obj]:
        bpy.data.objects.remove(obj, do_unlink=True)


def validate_and_export(arm_obj, hero_obj, sword_attached, standalone_sword):
    for obj in (arm_obj, hero_obj, sword_attached, standalone_sword):
        assert all(abs(s - 1.0) < 1e-4 for s in obj.scale), f"{obj.name} unapplied scale"
        if obj.type == 'MESH':
            assert obj.material_slots and all(s.material is not None for s in obj.material_slots), f"{obj.name} missing mat"

    bpy.ops.object.select_all(action='DESELECT')
    standalone_sword.select_set(True)
    bpy.context.view_layer.objects.active = standalone_sword
    bpy.ops.export_scene.fbx(
        filepath=SWORD_FBX_OUT,
        use_selection=True,
        apply_scale_options='FBX_SCALE_UNITS',
        axis_forward='-Z',
        axis_up='Y',
        use_mesh_modifiers=True,
        mesh_smooth_type='FACE',
        bake_anim=False,
        path_mode='AUTO',
    )
    standalone_sword.select_set(False)
    standalone_sword.location = Vector((1.2, 0.0, 0.25))

    bpy.ops.object.select_all(action='DESELECT')
    for o in (arm_obj, hero_obj, sword_attached):
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.export_scene.fbx(
        filepath=HERO_FBX_OUT,
        use_selection=True,
        object_types={'ARMATURE', 'MESH'},
        apply_scale_options='FBX_SCALE_UNITS',
        axis_forward='-Z',
        axis_up='Y',
        use_mesh_modifiers=True,
        mesh_smooth_type='FACE',
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=True,
        bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,
        path_mode='AUTO',
    )

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("EXPORT_V2_OK")


def main():
    reset_scene()
    col = bpy.data.collections.new("MISCAST_Hero")
    bpy.context.scene.collection.children.link(col)

    mats = {
        "maroon": make_mat("Mat_Hero_MaroonTorso", "#7E262B", roughness=0.88),
        "navy": make_mat("Mat_Hero_NavySleeves", "#22324D", roughness=0.86),
        "skin": make_mat("Mat_Hero_Skin", "#CA9675", roughness=0.78),
        "hair": make_mat("Mat_Hero_DarkHair", "#181A20", roughness=0.82),
        "glasses_frame": make_mat("Mat_Hero_GlassesFrame", "#121418", roughness=0.42),
        "glasses_lens": make_mat("Mat_Hero_GlassesLens", "#8FB4CA", roughness=0.20, metallic=0.18),
        "sclera": make_mat("Mat_Hero_EyeSclera", "#E4E8EC", roughness=0.65),
        "jeans": make_mat("Mat_Hero_Jeans", "#283342", roughness=0.88),
        "boots": make_mat("Mat_Hero_Boots", "#3C2D24", roughness=0.74),
        "sole": make_mat("Mat_Hero_BootSole", "#1A1715", roughness=0.92),
        "steel": make_mat("Mat_Sword_Steel", "#C6D0DA", roughness=0.32, metallic=0.58),
        "grip": make_mat("Mat_Sword_Grip", "#2E241E", roughness=0.82),
    }

    standalone_sword = build_knight_sword(mats, col, name="Weapon_KnightSword")
    hero_obj = build_hero_character(mats, col)
    arm_obj, sword_attached = build_armature_and_skin(hero_obj, standalone_sword, col)
    build_animations(arm_obj)

    standalone_sword.hide_render = True
    render_preview_sheet(arm_obj)
    standalone_sword.hide_render = False

    validate_and_export(arm_obj, hero_obj, sword_attached, standalone_sword)


if __name__ == "__main__":
    main()
