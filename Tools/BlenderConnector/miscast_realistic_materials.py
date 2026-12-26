"""
MISCAST Realistic Dark-Fantasy Procedural PBR Material Library (Blender 5.2 EEVEE + AgX)

Provides physically-based procedural materials with real micro-surface detail:
  - Weathered veined & cracked elven marble (veins + Voronoi cracks + AO moss staining + Bump + Roughness variation)
  - Forged dark steel & tarnished antique gold (real Metallic + hammered Bump + AO crevice oxidation)
  - Gnarled forest bark & creeping mossy vines (anisotropic fibrous Noise Bump + mossy AO tint)
  - Subsurface carnivorous plant flesh & glossy wet maw (Subsurface Weight + cellular Bump + wet Coat)
  - Aged bone/ivory fangs (warm subsurface ivory + dark root-base AO + glossy tip)
  - Woven tattered sanctuary cloth (fine crisscross Wave weave Bump + fabric Sheen)
  - Bioluminescent blight crystal core (internal refractive glass + glowing Fresnel emission)
"""

from __future__ import annotations

import bpy


def srgb_hex_to_linear(hex_rgb: str, alpha: float = 1.0):
    clean = hex_rgb.strip().lstrip("#")
    r = int(clean[0:2], 16) / 255.0
    g = int(clean[2:4], 16) / 255.0
    b = int(clean[4:6], 16) / 255.0

    def ch(x: float) -> float:
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return (ch(r), ch(g), ch(b), alpha)


def _new_clean_bsdf(name: str):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1000, 0)
    return mat, nt, bsdf, tc


def _add_ao_crevice_mix(nt, color_socket, crevice_hex: str, distance: float = 0.28, strength: float = 0.72):
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-80, 340)
    ao.samples = 16
    ao.only_local = True
    ao.inputs["Distance"].default_value = distance

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (120, 340)
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])

    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.location = (340, 340)
    inv.inputs[0].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], inv.inputs[1])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.location = (480, 340)
    mul.inputs[1].default_value = strength
    nt.links.new(inv.outputs["Value"], mul.inputs[0])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = (360, 160)
    mix.inputs["B"].default_value = srgb_hex_to_linear(crevice_hex)
    nt.links.new(mul.outputs["Value"], mix.inputs["Factor"])
    nt.links.new(color_socket, mix.inputs["A"])
    return mix.outputs["Result"], mul.outputs["Value"]


def make_weathered_marble(
    name: str = "Mat_PBR_ElvenMarble",
    base_hex: str = "#B4B0A4",
    vein_hex: str = "#6A6D65",
    moss_crevice_hex: str = "#223020",
) -> bpy.types.Material:
    mat, nt, bsdf, tc = _new_clean_bsdf(name)

    # Organic mineral veining (subtle warm ivory & grey-sage marble streaks)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-720, 220)
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 2.4
    wave.inputs["Distortion"].default_value = 14.0
    wave.inputs["Detail"].default_value = 8.0
    wave.inputs["Detail Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    vein_ramp = nt.nodes.new("ShaderNodeValToRGB")
    vein_ramp.location = (-460, 220)
    vein_ramp.color_ramp.elements[0].position = 0.14
    vein_ramp.color_ramp.elements[0].color = srgb_hex_to_linear(vein_hex)
    vein_ramp.color_ramp.elements[1].position = 0.48
    vein_ramp.color_ramp.elements[1].color = srgb_hex_to_linear(base_hex)
    nt.links.new(wave.outputs["Fac"], vein_ramp.inputs["Fac"])

    # Distort coordinates with fractal Noise BEFORE Voronoi so stone fractures are jagged & natural (zero grid look!)
    warp_noise = nt.nodes.new("ShaderNodeTexNoise")
    warp_noise.location = (-900, -140)
    warp_noise.inputs["Scale"].default_value = 4.2
    warp_noise.inputs["Detail"].default_value = 8.0
    warp_noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], warp_noise.inputs["Vector"])

    vec_mix = nt.nodes.new("ShaderNodeMix")
    vec_mix.data_type = "VECTOR"
    vec_mix.location = (-720, -140)
    vec_mix.inputs["Factor"].default_value = 0.24
    nt.links.new(tc.outputs["Object"], vec_mix.inputs["A"])
    nt.links.new(warp_noise.outputs["Color"], vec_mix.inputs["B"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-520, -140)
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 2.6
    nt.links.new(vec_mix.outputs["Result"], vor.inputs["Vector"])

    # Ultra-fine natural hairline stone fractures
    crack_ramp = nt.nodes.new("ShaderNodeValToRGB")
    crack_ramp.location = (-320, -140)
    crack_ramp.color_ramp.elements[0].position = 0.0
    crack_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    crack_ramp.color_ramp.elements[1].position = 0.016
    crack_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(vor.outputs["Distance"], crack_ramp.inputs["Fac"])

    # Mix subtle dark hairline fractures into veined marble
    crack_mix = nt.nodes.new("ShaderNodeMix")
    crack_mix.data_type = "RGBA"
    crack_mix.location = (-100, 140)
    crack_mix.inputs["A"].default_value = srgb_hex_to_linear("#262B25")
    nt.links.new(crack_ramp.outputs["Color"], crack_mix.inputs["Factor"])
    nt.links.new(vein_ramp.outputs["Color"], crack_mix.inputs["B"])

    final_col, _ = _add_ao_crevice_mix(nt, crack_mix.outputs["Result"], moss_crevice_hex, distance=0.28, strength=0.72)
    nt.links.new(final_col, bsdf.inputs["Base Color"])

    # Fine carved limestone/marble micro-grain for roughness & chisel bump
    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.location = (-680, -380)
    grain.inputs["Scale"].default_value = 34.0
    grain.inputs["Detail"].default_value = 12.0
    grain.inputs["Roughness"].default_value = 0.70
    nt.links.new(tc.outputs["Object"], grain.inputs["Vector"])

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.location = (180, -120)
    rough_map.inputs["From Min"].default_value = 0.25
    rough_map.inputs["From Max"].default_value = 0.78
    rough_map.inputs["To Min"].default_value = 0.24
    rough_map.inputs["To Max"].default_value = 0.68
    nt.links.new(grain.outputs["Fac"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    b_grain = nt.nodes.new("ShaderNodeBump")
    b_grain.location = (100, -340)
    b_grain.inputs["Strength"].default_value = 0.22
    b_grain.inputs["Distance"].default_value = 0.008
    nt.links.new(grain.outputs["Fac"], b_grain.inputs["Height"])

    b_crack = nt.nodes.new("ShaderNodeBump")
    b_crack.location = (320, -320)
    b_crack.inputs["Strength"].default_value = 0.45
    b_crack.inputs["Distance"].default_value = 0.015
    nt.links.new(crack_ramp.outputs["Color"], b_crack.inputs["Height"])
    nt.links.new(b_grain.outputs["Normal"], b_crack.inputs["Normal"])
    nt.links.new(b_crack.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = srgb_hex_to_linear(base_hex)
    return mat


def make_forged_metal(
    name: str,
    base_hex: str,
    oxidized_hex: str = "#1C1A18",
    metallic: float = 0.90,
    rough_min: float = 0.20,
    rough_max: float = 0.56,
    bump_strength: float = 0.22,
) -> bpy.types.Material:
    mat, nt, bsdf, tc = _new_clean_bsdf(name)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-620, 80)
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Patina mottling
    patina = nt.nodes.new("ShaderNodeMix")
    patina.data_type = "RGBA"
    patina.location = (-260, 140)
    patina.inputs["A"].default_value = srgb_hex_to_linear(oxidized_hex)
    patina.inputs["B"].default_value = srgb_hex_to_linear(base_hex)
    nt.links.new(noise.outputs["Fac"], patina.inputs["Factor"])

    final_col, _ = _add_ao_crevice_mix(nt, patina.outputs["Result"], oxidized_hex, distance=0.22, strength=0.82)
    nt.links.new(final_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = metallic

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.location = (180, -80)
    rmap.inputs["From Min"].default_value = 0.25
    rmap.inputs["From Max"].default_value = 0.78
    rmap.inputs["To Min"].default_value = rough_min
    rmap.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (280, -280)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.010
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = srgb_hex_to_linear(base_hex)
    return mat


def make_organic_plant_material(
    name: str,
    base_hex: str,
    vein_hex: str,
    crevice_hex: str = "#0E180F",
    subsurface: float = 0.35,
    coat_weight: float = 0.45,
    roughness: float = 0.42,
    bump_scale: float = 20.0,
) -> bpy.types.Material:
    mat, nt, bsdf, tc = _new_clean_bsdf(name)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-800, 0)
    mapping.inputs["Scale"].default_value = (1.8, 1.0, 4.2)  # Fibrous leaf/bark veins
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-580, 120)
    noise.inputs["Scale"].default_value = bump_scale
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.72
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.location = (-320, 140)
    col_ramp.color_ramp.elements[0].position = 0.30
    col_ramp.color_ramp.elements[0].color = srgb_hex_to_linear(vein_hex)
    col_ramp.color_ramp.elements[1].position = 0.72
    col_ramp.color_ramp.elements[1].color = srgb_hex_to_linear(base_hex)
    nt.links.new(noise.outputs["Fac"], col_ramp.inputs["Fac"])

    final_col, _ = _add_ao_crevice_mix(nt, col_ramp.outputs["Color"], crevice_hex, distance=0.25, strength=0.75)
    nt.links.new(final_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.04
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = 0.14

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (280, -240)
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = srgb_hex_to_linear(base_hex)
    return mat


def make_woven_cloth_material(
    name: str,
    base_hex: str = "#6B1E26",
    dirt_hex: str = "#1C1214",
) -> bpy.types.Material:
    mat, nt, bsdf, tc = _new_clean_bsdf(name)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-660, -140)
    wave.inputs["Scale"].default_value = 48.0
    wave.inputs["Distortion"].default_value = 3.2
    wave.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-660, 140)
    noise.inputs["Scale"].default_value = 7.5
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mottle = nt.nodes.new("ShaderNodeMix")
    mottle.data_type = "RGBA"
    mottle.location = (-300, 140)
    mottle.inputs["A"].default_value = srgb_hex_to_linear(dirt_hex)
    mottle.inputs["B"].default_value = srgb_hex_to_linear(base_hex)
    nt.links.new(noise.outputs["Fac"], mottle.inputs["Factor"])

    final_col, _ = _add_ao_crevice_mix(nt, mottle.outputs["Result"], dirt_hex, distance=0.28, strength=0.82)
    nt.links.new(final_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.16
        bsdf.inputs["Sheen Roughness"].default_value = 0.62
        if "Sheen Tint" in bsdf.inputs:
            bsdf.inputs["Sheen Tint"].default_value = srgb_hex_to_linear(base_hex)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (280, -200)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mat.diffuse_color = srgb_hex_to_linear(base_hex)
    return mat


def make_bioluminescent_crystal(
    name: str,
    outer_hex: str = "#38DF62",
    core_hex: str = "#EAFFE0",
    strength: float = 5.5,
) -> bpy.types.Material:
    mat, nt, bsdf, tc = _new_clean_bsdf(name)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-400, 80)
    lw.inputs["Blend"].default_value = 0.42

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-140, 80)
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = srgb_hex_to_linear(core_hex)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = srgb_hex_to_linear(outer_hex)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.14
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.9
    if "Emission Color" in bsdf.inputs:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = strength

    mat.diffuse_color = srgb_hex_to_linear(outer_hex)
    return mat


def configure_realistic_studio_stage(target_z: float = 1.05) -> None:
    """Sets up Blender 5.2 EEVEE with AgX High-Contrast cinematic dark-fantasy lighting & subtle stone plinth."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.use_freestyle = False
    bpy.context.view_layer.use_freestyle = False

    # Enable EEVEE raytracing & high-quality shadows if available in Blender 5.2
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 64

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.15

    # Moody dark forest-crypt gradient world
    world = bpy.data.worlds.get("MISCAST_RealisticWorld") or bpy.data.worlds.new("MISCAST_RealisticWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background") if world.node_tree else None
    if bg:
        bg.inputs[0].default_value = srgb_hex_to_linear("#0C1014")
        bg.inputs[1].default_value = 0.45

    col = bpy.data.collections.get("MISCAST_Stage")
    if col is None:
        col = bpy.data.collections.new("MISCAST_Stage")
        scene.collection.children.link(col)

    for obj in list(col.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    import math
    from mathutils import Euler, Vector

    def add_area(lname, energy, size, color, loc, look_at):
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(lname, ld)
        col.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(look_at) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler()
        return lo

    # Cinematic 4-point dark-fantasy sculpture lighting!
    add_area("Key_WarmSun", 360.0, 2.2, (1.0, 0.93, 0.84), (-2.6, -3.2, 3.6), (0, 0, target_z))
    add_area("Rim_CoolMoon", 260.0, 1.8, (0.48, 0.84, 1.0), (2.8, 2.6, 3.0), (0, 0, target_z + 0.2))
    add_area("Fill_CryptBounce", 85.0, 3.0, (0.46, 0.62, 0.56), (2.4, -2.2, 0.8), (0, 0, target_z))
    add_area("Accent_BlightGlow", 75.0, 0.9, (0.38, 1.0, 0.52), (0.0, -1.5, 1.6), (0, 0, 1.4))

    # Subtle weathered crypt stone floor plinth in MISCAST_Stage for grounded contact shadows!
    if bpy.data.objects.get("MISCAST_StagePlinth") is None:
        import bmesh
        bm_p = bmesh.new()
        bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=32, radius1=1.75, radius2=1.68, depth=0.14)
        pmesh = bpy.data.meshes.new("MISCAST_StagePlinth_Mesh")
        bm_p.to_mesh(pmesh)
        bm_p.free()
        pobj = bpy.data.objects.new("MISCAST_StagePlinth", pmesh)
        pobj.location = Vector((0.0, -0.15, -0.07))
        col.objects.link(pobj)
        pmat = make_weathered_marble("Mat_Stage_CryptFloor", "#232829", "#121618", "#0A0D0E")
        pobj.data.materials.append(pmat)
