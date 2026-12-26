"""
Procedural Stylized 3D Prop Set Builder: Prop_MerchantCart (MISCAST - Room 9 Traveling Shop)
Design spec (docs/features/merchant/design.md):
  - Timber merchant stall/cart with maroon & navy striped fabric awning, brass lantern, spoked wooden wheels
  - Plus 3 distinct, clearly readable shop items displayed on the counter (separate named objects for per-slot pickup!):
      1. Prop_WarmCoffee       (steaming camp ceramic coffee mug + saucer)
      2. Prop_SpiritScroll     (rolled crimson-and-gold Spirit Contract scroll with shimenawa cord)
      3. Prop_FlashWhetstone   (faceted cyan-glowing lightning sharpening stone on leather wrap)
  - Grounded cleanly at Z=0.0, facing -Y, Chiaroscuro 70/25/5 palette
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


def add_box(bm, center, size, rot_euler=None, mat_index=0):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    smat = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    rmat = rot_euler.to_matrix().to_4x4() if rot_euler else Matrix.Identity(4)
    tmat = Matrix.Translation(center)
    bmesh.ops.transform(bm, matrix=tmat @ rmat @ smat, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat_index


def add_cylinder(bm, center, radius, depth, rot_euler=None, mat_index=0, seg=14):
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=radius, radius2=radius, depth=depth)
    verts = res["verts"]
    rmat = rot_euler.to_matrix().to_4x4() if rot_euler else Matrix.Identity(4)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ rmat, verts=verts)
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


def build_cart(mats, collection):
    # 0=dark_wood, 1=warm_wood, 2=maroon_cloth, 3=navy_cloth, 4=brass_gold, 5=lantern_glow, 6=iron
    bm = bmesh.new()

    # Main timber counter chest (Z: 0.34 .. 0.94)
    add_box(bm, Vector((0.0, 0.0, 0.62)), (1.96, 0.88, 0.56), mat_index=0)
    # Beveled warm-wood tabletop counter overhang (Z: 0.90 .. 0.98)
    add_box(bm, Vector((0.0, -0.02, 0.94)), (2.14, 1.02, 0.08), mat_index=1)
    # Front timber framing & brass corner bands
    for sx in (-0.94, 0.0, 0.94):
        add_box(bm, Vector((sx, -0.45, 0.62)), (0.09, 0.05, 0.58), mat_index=1)
    add_box(bm, Vector((0.0, -0.455, 0.36)), (1.98, 0.05, 0.08), mat_index=6)

    # Support legs grounded cleanly at Z=0.0 + two spoked cart wheels on sides
    for sx in (-0.86, 0.86):
        add_box(bm, Vector((sx, 0.32, 0.18)), (0.10, 0.10, 0.36), mat_index=0)
        add_box(bm, Vector((sx, -0.32, 0.18)), (0.10, 0.10, 0.36), mat_index=0)
    # Two spoked iron-rimmed wheels touching Z=0.0 (radius 0.36 -> center Z=0.36)
    for side in (-1.0, 1.0):
        wx = side * 1.04
        wrot = Euler((0, math.radians(90), 0), "XYZ")
        add_cylinder(bm, Vector((wx, 0.0, 0.36)), 0.36, 0.08, wrot, mat_index=6, seg=18)
        add_cylinder(bm, Vector((wx, 0.0, 0.36)), 0.30, 0.09, wrot, mat_index=1, seg=18)
        add_cylinder(bm, Vector((wx, 0.0, 0.36)), 0.10, 0.12, wrot, mat_index=4, seg=12)

    # Four canopy support posts (Z: 0.94 .. 2.28)
    for sx in (-0.96, 0.96):
        add_box(bm, Vector((sx, -0.40, 1.56)), (0.08, 0.08, 1.24), mat_index=0)
        add_box(bm, Vector((sx, 0.40, 1.66)), (0.08, 0.08, 1.44), mat_index=0)
    # Crossbeam & side rafters
    add_box(bm, Vector((0.0, -0.40, 2.16)), (2.06, 0.08, 0.08), mat_index=1)
    add_box(bm, Vector((0.0, 0.40, 2.36)), (2.06, 0.08, 0.08), mat_index=1)

    # Sloped Striped Maroon & Navy Awning Canopy (7 alternating cloth slats + hanging scalloped valance)
    roof_rot = Euler((math.radians(-13), 0, 0), "XYZ")
    for i in range(7):
        rx = -0.96 + i * 0.32
        mi = 2 if i % 2 == 0 else 3
        add_box(bm, Vector((rx, 0.0, 2.28)), (0.315, 1.24, 0.06), roof_rot, mat_index=mi)
        # Front hanging valance flap
        add_box(bm, Vector((rx, -0.60, 2.04)), (0.30, 0.04, 0.22), mat_index=mi)

    # Hanging Brass Soul-Lantern at Front-Right Post (-X) casting warm focal beacon!
    add_box(bm, Vector((-1.10, -0.42, 2.08)), (0.28, 0.05, 0.05), mat_index=6)
    add_cylinder(bm, Vector((-1.22, -0.42, 1.88)), 0.095, 0.20, mat_index=5, seg=10)
    add_cylinder(bm, Vector((-1.22, -0.42, 1.99)), 0.125, 0.05, mat_index=4, seg=10)
    add_cylinder(bm, Vector((-1.22, -0.42, 1.77)), 0.115, 0.04, mat_index=4, seg=10)

    # Wooden crate prop tucked beside cart at Z=0.0
    add_box(bm, Vector((1.38, 0.12, 0.24)), (0.46, 0.46, 0.48), Euler((0, 0, math.radians(14)), "XYZ"), mat_index=1)

    mat_list = [mats["dark_wood"], mats["warm_wood"], mats["maroon_cloth"], mats["navy_cloth"], mats["brass_gold"], mats["lantern_glow"], mats["iron"]]
    return finalize_mesh("Prop_MerchantCart", bm, mat_list, collection, smooth=False)


def build_shop_items(mats, collection):
    # 1. Prop_WarmCoffee (counter left: X=-0.58, Z=0.98)
    bm_c = bmesh.new()
    add_cylinder(bm_c, Vector((0, 0, 0.015)), 0.12, 0.03, mat_index=0, seg=14)
    add_cylinder(bm_c, Vector((0, 0, 0.10)), 0.085, 0.16, mat_index=0, seg=14)
    add_cylinder(bm_c, Vector((0, 0, 0.165)), 0.072, 0.035, mat_index=1, seg=14)  # rich coffee top
    add_box(bm_c, Vector((0.10, 0, 0.10)), (0.06, 0.03, 0.10), mat_index=0)  # handle
    coffee = finalize_mesh("Prop_WarmCoffee", bm_c, [mats["ceramic"], mats["coffee_glow"]], collection, smooth=True)
    coffee.location = Vector((-0.58, -0.10, 0.98))

    # 2. Prop_SpiritScroll (counter center: X=0.0, Z=0.98)
    bm_s = bmesh.new()
    srot = Euler((0, math.radians(90), math.radians(-12)), "XYZ")
    add_cylinder(bm_s, Vector((0, 0, 0.065)), 0.062, 0.36, srot, mat_index=0, seg=14)
    add_cylinder(bm_s, Vector((0, 0, 0.065)), 0.068, 0.08, srot, mat_index=1, seg=14)  # maroon seal band
    add_cylinder(bm_s, Vector((0, 0, 0.065)), 0.024, 0.44, srot, mat_index=2, seg=10)  # brass roller ends
    scroll = finalize_mesh("Prop_SpiritScroll", bm_s, [mats["parchment"], mats["maroon_cloth"], mats["brass_gold"]], collection, smooth=True)
    scroll.location = Vector((0.0, -0.10, 0.98))

    # 3. Prop_FlashWhetstone (counter right: X=0.58, Z=0.98)
    bm_w = bmesh.new()
    add_box(bm_w, Vector((0, 0, 0.055)), (0.28, 0.14, 0.09), Euler((0, 0, math.radians(16)), "XYZ"), mat_index=0)
    add_box(bm_w, Vector((0, 0, 0.095)), (0.20, 0.05, 0.04), Euler((0, 0, math.radians(16)), "XYZ"), mat_index=1)  # glowing cyan rune vein
    whet = finalize_mesh("Prop_FlashWhetstone", bm_w, [mats["iron"], mats["whetstone_glow"]], collection, smooth=False)
    whet.location = Vector((0.58, -0.10, 0.98))

    return coffee, scroll, whet


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    col = bpy.data.collections.new("MISCAST_Prop_MerchantCart")
    scene.collection.children.link(col)

    mats = {
        "dark_wood": make_mat("Mat_Cart_DarkWood", "#2B2019", roughness=0.88),
        "warm_wood": make_mat("Mat_Cart_WarmWood", "#573E2B", roughness=0.82),
        "maroon_cloth": make_mat("Mat_Cart_MaroonCloth", "#7E262B", roughness=0.86),
        "navy_cloth": make_mat("Mat_Cart_NavyCloth", "#22324D", roughness=0.86),
        "brass_gold": make_mat("Mat_Cart_BrassGold", "#C99A3B", roughness=0.38, metallic=0.68),
        "lantern_glow": make_mat("Mat_Cart_LanternGlow", "#FFBD59", roughness=0.22, emission_strength=3.2),
        "iron": make_mat("Mat_Cart_Iron", "#2B2F36", roughness=0.48, metallic=0.55),
        "ceramic": make_mat("Mat_Item_CoffeeCeramic", "#DDD6C7", roughness=0.45),
        "coffee_glow": make_mat("Mat_Item_CoffeeWarm", "#5C351E", roughness=0.32),
        "parchment": make_mat("Mat_Item_ScrollParchment", "#E4D7BA", roughness=0.74),
        "whetstone_glow": make_mat("Mat_Item_WhetstoneCyan", "#5CE8F2", roughness=0.22, emission_strength=2.8),
    }

    build_cart(mats, col)
    build_shop_items(mats, col)
    print("BUILD_PROP_MERCHANT_CART_OK")


if __name__ == "__main__":
    main()
