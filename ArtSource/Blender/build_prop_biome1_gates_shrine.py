"""
Procedural Stylized 3D Landmark & Obstacle Kit: Prop_Biome1_GatesAndShrine (MISCAST Biome 1)
Contains 4 clean, grounded (Z=0.0) modular prop objects for Withered Fairy Forest arenas:
  1. Prop_ForestGate      (Arched mossy elven stone doorway entwined with withered roots + cyan reward rune keystone)
  2. Prop_SpiritShrine    (Japanese-inspired stone spirit altar wrapped in shimenawa rope + white shide paper talismans + glowing seal)
  3. Prop_ArenaPillar_A   (Cracked tall elven marble ruin pillar wrapped in dark roots for combat cover)
  4. Prop_ArenaPillar_B   (Gnarled ancient withered root-stump obstacle with glowing moss)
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


def add_branch(bm, pts_r, mat_index=0, seg=7):
    rings = []
    for i, (pt, rad) in enumerate(pts_r):
        direction = (pts_r[i + 1][0] - pt).normalized() if i < len(pts_r) - 1 else (pt - pts_r[i - 1][0]).normalized()
        rot = direction.to_track_quat("Z", "Y").to_euler()
        rings.append((pt, rad, rad * 0.85, rot))
    add_lofted_tube(bm, rings, cap_start=True, cap_end=True, mat_index=mat_index, seg=seg)


def add_box(bm, center, size, rot_euler=None, mat_index=0):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    smat = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    rmat = rot_euler.to_matrix().to_4x4() if rot_euler else Matrix.Identity(4)
    tmat = Matrix.Translation(center)
    bmesh.ops.transform(bm, matrix=tmat @ rmat @ smat, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_index


def finalize_mesh(name, bm, mat_list, collection, smooth=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    for m in mat_list:
        obj.data.materials.append(m)
    return obj


def build_forest_gate(mats, collection):
    # 0=dark_stone, 1=elven_marble, 2=withered_bark, 3=forest_moss, 4=rune_cyan, 5=gold_trim
    bm = bmesh.new()

    # Stepped stone threshold base at Z=0.0
    add_box(bm, Vector((0, 0, 0.08)), (2.75, 0.96, 0.16), mat_index=0)

    # Left & right carved elven gate jamb columns (Z: 0.16 .. 2.30)
    for side in (-1.0, 1.0):
        px = side * 1.05
        add_box(bm, Vector((px, 0, 0.28)), (0.58, 0.72, 0.24), mat_index=0)
        add_lofted_tube(
            bm,
            [
                (Vector((px, 0, 0.40)), 0.25, 0.28, None),
                (Vector((px, 0, 1.35)), 0.23, 0.26, None),
                (Vector((px, 0, 2.24)), 0.27, 0.30, None),
            ],
            mat_index=1,
            seg=8,
        )
        # Climbing withered roots gripping columns
        add_branch(
            bm,
            [
                (Vector((px + side * 0.24, -0.22, 0.08)), 0.09),
                (Vector((px + side * 0.26, -0.02, 1.05)), 0.075),
                (Vector((px + side * 0.10, -0.24, 2.15)), 0.065),
                (Vector((side * 0.45, -0.18, 2.82)), 0.050),
            ],
            mat_index=2,
            seg=7,
        )

    # Pointed Gothic Elven Arch spanning columns (Z: 2.20 .. 3.12)
    arch_pts = []
    for i in range(11):
        t = i / 10.0
        ang = math.pi * (1.0 - t)
        ax = math.cos(ang) * 1.05
        az = 2.20 + math.sin(ang) * 0.88 + (1.0 - abs(t - 0.5) * 2.0) * 0.18
        arch_pts.append((Vector((ax, 0.0, az)), 0.24))
    add_branch(bm, arch_pts, mat_index=1, seg=8)

    # Moss cap & Glowing Cyan Keystone Rune at arch apex (reward indicator mount!)
    add_box(bm, Vector((0, 0, 3.16)), (0.48, 0.52, 0.42), Euler((0, math.radians(45), 0), "XYZ"), mat_index=0)
    add_box(bm, Vector((0, -0.25, 3.16)), (0.24, 0.08, 0.24), Euler((0, math.radians(45), 0), "XYZ"), mat_index=4)
    # Recessed dark abyss portal void inside doorway
    add_box(bm, Vector((0, 0.04, 1.25)), (1.58, 0.10, 2.18), mat_index=0)
    add_box(bm, Vector((0, -0.02, 1.25)), (1.36, 0.04, 1.98), mat_index=4)

    obj = finalize_mesh(
        "Prop_ForestGate",
        bm,
        [mats["dark_stone"], mats["elven_marble"], mats["withered_bark"], mats["forest_moss"], mats["rune_cyan"], mats["gold_trim"]],
        collection,
        smooth=False,
    )
    obj.location = Vector((-3.2, 0.0, 0.0))
    return obj


def build_spirit_shrine(mats, collection):
    # Japanese Spirit Contract Altar wrapped in Shimenawa rope & white Shide talismans!
    # 0=dark_stone, 1=elven_marble, 2=shimenawa_rope, 3=shide_paper, 4=amber_glow, 5=maroon_cord
    bm = bmesh.new()

    # Tiered octagonal shrine pedestal grounded at Z=0.0
    add_lofted_tube(
        bm,
        [
            (Vector((0, 0, 0.00)), 0.72, 0.72, None),
            (Vector((0, 0, 0.16)), 0.68, 0.68, None),
            (Vector((0, 0, 0.18)), 0.52, 0.52, None),
            (Vector((0, 0, 0.34)), 0.48, 0.48, None),
        ],
        mat_index=0,
        seg=8,
    )
    # Central carved sacred stele (Z: 0.34 .. 1.92)
    add_lofted_tube(
        bm,
        [
            (Vector((0, 0, 0.34)), 0.32, 0.22, None),
            (Vector((0, 0, 1.38)), 0.30, 0.20, None),
            (Vector((0, 0, 1.88)), 0.24, 0.16, None),
        ],
        mat_index=1,
        seg=8,
    )
    # Curved miniature torii-style stone roof cap
    add_box(bm, Vector((0, 0, 1.96)), (1.16, 0.46, 0.12), mat_index=0)
    add_box(bm, Vector((-0.56, 0, 2.02)), (0.24, 0.46, 0.12), Euler((0, math.radians(-18), 0), "XYZ"), mat_index=0)
    add_box(bm, Vector((0.56, 0, 2.02)), (0.24, 0.46, 0.12), Euler((0, math.radians(18), 0), "XYZ"), mat_index=0)

    # Thick braided Shimenawa sacred rope wrapping front of stele!
    rope_pts = []
    for i in range(9):
        u = (i / 8.0) * 2.0 - 1.0
        rx = u * 0.44
        ry = -0.24 - (1.0 - u * u) * 0.08
        rz = 1.48 - (1.0 - u * u) * 0.12
        rad = 0.055 * (1.0 - 0.35 * abs(u))
        rope_pts.append((Vector((rx, ry, rz)), rad))
    add_branch(bm, rope_pts, mat_index=2, seg=8)

    # 3 Zig-zag white Shide paper talismans hanging from Shimenawa
    for sx in (-0.24, 0.0, 0.24):
        add_box(bm, Vector((sx, -0.32, 1.24)), (0.07, 0.015, 0.14), Euler((0, math.radians(12), 0), "XYZ"), mat_index=3)
        add_box(bm, Vector((sx + 0.02, -0.325, 1.12)), (0.07, 0.015, 0.14), Euler((0, math.radians(-14), 0), "XYZ"), mat_index=3)

    # Maroon ritual ribbon + glowing Spirit Contract orb nested in center recess
    add_box(bm, Vector((0, -0.20, 0.90)), (0.26, 0.08, 0.30), mat_index=5)
    add_box(bm, Vector((0, -0.24, 0.90)), (0.16, 0.08, 0.20), Euler((0, math.radians(45), 0), "XYZ"), mat_index=4)

    obj = finalize_mesh(
        "Prop_SpiritShrine",
        bm,
        [mats["dark_stone"], mats["elven_marble"], mats["shimenawa_rope"], mats["shide_paper"], mats["amber_glow"], mats["maroon_cord"]],
        collection,
        smooth=False,
    )
    obj.location = Vector((0.0, 0.0, 0.0))
    return obj


def build_arena_pillars(mats, collection):
    # Pillar A: Cracked elven marble ruin column wrapped in roots
    bm_a = bmesh.new()
    add_box(bm_a, Vector((0, 0, 0.14)), (0.92, 0.92, 0.28), mat_index=0)
    add_lofted_tube(
        bm_a,
        [
            (Vector((0, 0, 0.28)), 0.34, 0.34, None),
            (Vector((0, 0, 1.25)), 0.31, 0.31, None),
            (Vector((0.04, 0, 2.05)), 0.29, 0.29, Euler((0.12, 0.22, 0), "XYZ")),
        ],
        mat_index=1,
        seg=10,
    )
    add_branch(
        bm_a,
        [
            (Vector((-0.36, -0.20, 0.05)), 0.09),
            (Vector((-0.18, -0.34, 0.78)), 0.075),
            (Vector((0.22, -0.28, 1.48)), 0.06),
            (Vector((0.30, 0.10, 2.00)), 0.04),
        ],
        mat_index=2,
        seg=7,
    )
    pillar_a = finalize_mesh(
        "Prop_ArenaPillar_A",
        bm_a,
        [mats["dark_stone"], mats["elven_marble"], mats["withered_bark"]],
        collection,
        smooth=False,
    )
    pillar_a.location = Vector((2.6, 0.0, 0.0))

    # Pillar B: Gnarled withered root-stump obstacle with moss crown
    bm_b = bmesh.new()
    add_lofted_tube(
        bm_b,
        [
            (Vector((0, 0, 0.00)), 0.56, 0.52, None),
            (Vector((0.02, -0.02, 0.45)), 0.40, 0.38, None),
            (Vector((-0.02, 0.02, 0.96)), 0.34, 0.32, None),
            (Vector((0.0, 0.0, 1.24)), 0.28, 0.26, Euler((0.20, -0.15, 0), "XYZ")),
        ],
        mat_index=0,
        seg=10,
    )
    for deg in (25, 145, 255):
        rad = math.radians(deg)
        dx, dy = math.sin(rad), math.cos(rad)
        add_branch(
            bm_b,
            [
                (Vector((dx * 0.28, dy * 0.28, 0.48)), 0.11),
                (Vector((dx * 0.55, dy * 0.55, 0.22)), 0.08),
                (Vector((dx * 0.78, dy * 0.78, 0.02)), 0.04),
            ],
            mat_index=0,
            seg=7,
        )
    add_lofted_tube(
        bm_b,
        [
            (Vector((0.0, -0.04, 1.12)), 0.32, 0.28, None),
            (Vector((0.0, -0.04, 1.28)), 0.24, 0.22, None),
        ],
        mat_index=1,
        seg=10,
    )
    pillar_b = finalize_mesh("Prop_ArenaPillar_B", bm_b, [mats["withered_bark"], mats["forest_moss"]], collection, smooth=True)
    pillar_b.location = Vector((4.6, 0.0, 0.0))
    return pillar_a, pillar_b


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    col = bpy.data.collections.new("MISCAST_Prop_Biome1_Kit")
    scene.collection.children.link(col)

    mats = {
        "dark_stone": make_mat("Mat_Kit_DarkStone", "#323734", roughness=0.88),
        "elven_marble": make_mat("Mat_Kit_ElvenMarble", "#8A9086", roughness=0.76),
        "withered_bark": make_mat("Mat_Kit_WitheredBark", "#2B221A", roughness=0.92),
        "forest_moss": make_mat("Mat_Kit_ForestMoss", "#2E4A29", roughness=0.88),
        "rune_cyan": make_mat("Mat_Kit_RuneCyan", "#5CE8F2", roughness=0.22, emission_strength=3.0),
        "gold_trim": make_mat("Mat_Kit_GoldTrim", "#C7993A", roughness=0.38, metallic=0.68),
        "shimenawa_rope": make_mat("Mat_Kit_ShimenawaRope", "#B59C68", roughness=0.86),
        "shide_paper": make_mat("Mat_Kit_ShidePaper", "#EAE5D8", roughness=0.68),
        "amber_glow": make_mat("Mat_Kit_SpiritAmber", "#F5B841", roughness=0.22, emission_strength=3.2),
        "maroon_cord": make_mat("Mat_Kit_MaroonCord", "#7E262B", roughness=0.82),
    }

    build_forest_gate(mats, col)
    build_spirit_shrine(mats, col)
    build_arena_pillars(mats, col)
    print("BUILD_BIOME1_PROPS_OK")


if __name__ == "__main__":
    main()
