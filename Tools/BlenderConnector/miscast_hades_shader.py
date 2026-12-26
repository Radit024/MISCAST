"""
MISCAST Hades-Grade Sumi-Ink Cel, AO Ink-Cavity & Procedural Gouache Shader Library (Blender 5.2 EEVEE)

Produces crisp, hand-painted graphic-novel shading inspired by Supergiant's Hades & D-009 Sumi-Ink Chiaroscuro:
  - Multi-band cel shading via Diffuse BSDF -> ShaderToRGB -> sharp ColorRamp
  - Deep violet/navy cool shadows + grounded midtones + crisp rim-light edge accents
  - Ambient Occlusion cavity inking (automatically paints rich sumi-ink black into armor seams, cracks & teeth)
  - Procedural stretched gouache/watercolor brush texture modulating midtones
  - Dual-layer glowing emissive cores for unmistakable enemy telegraphs
"""

from __future__ import annotations

import bpy
from mathutils import Vector


def srgb_hex_to_linear(hex_rgb: str, alpha: float = 1.0):
    clean = hex_rgb.strip().lstrip("#")
    r = int(clean[0:2], 16) / 255.0
    g = int(clean[2:4], 16) / 255.0
    b = int(clean[4:6], 16) / 255.0

    def ch(x: float) -> float:
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return (ch(r), ch(g), ch(b), alpha)


def _scale_lin(col, mul, tint=(1.0, 1.0, 1.0)):
    return (
        max(0.0, min(1.0, col[0] * mul * tint[0])),
        max(0.0, min(1.0, col[1] * mul * tint[1])),
        max(0.0, min(1.0, col[2] * mul * tint[2])),
        1.0,
    )


def make_hades_cel_material(
    name: str,
    base_hex: str,
    shadow_hex: str | None = None,
    highlight_hex: str | None = None,
    rim_hex: str = "#6CE4F0",
    rim_strength: float = 0.28,
    ao_ink_strength: float = 0.78,
    ao_distance: float = 0.36,
    brush_scale: float = 14.0,
    brush_strength: float = 0.16,
    metallic_look: bool = False,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()

    base_lin = srgb_hex_to_linear(base_hex)
    # Cool deep sumi-violet shadow tint (Hades signature: never flat grey shadows!)
    shadow_lin = (
        srgb_hex_to_linear(shadow_hex)
        if shadow_hex
        else _scale_lin(base_lin, 0.24, tint=(0.76, 0.78, 1.25))
    )
    deep_ink_lin = srgb_hex_to_linear("#0B0C13")
    hi_lin = (
        srgb_hex_to_linear(highlight_hex)
        if highlight_hex
        else _scale_lin(base_lin, 1.38 if not metallic_look else 1.75, tint=(1.06, 1.02, 0.94))
    )
    rim_lin = srgb_hex_to_linear(rim_hex)

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)

    # 1. Light capture via Diffuse BSDF -> Shader to RGB
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.location = (-800, 260)
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.25 if metallic_look else 0.75

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    s2rgb.location = (-580, 260)
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
    rgb2bw.location = (-380, 260)
    nt.links.new(s2rgb.outputs["Color"], rgb2bw.inputs["Color"])

    # 2. Procedural Hand-Painted Gouache Brushstroke Modulation
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1000, -140)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-800, -140)
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 2.8)  # Vertical brushstroke stretch
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-580, -140)
    noise.inputs["Scale"].default_value = brush_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.72
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    # Perturb light luminance slightly with brushstroke noise for painterly cel-edge break-up!
    brush_math = nt.nodes.new("ShaderNodeMath")
    brush_math.operation = "SUBTRACT"
    brush_math.location = (-360, -80)
    brush_math.inputs[1].default_value = 0.5
    nt.links.new(noise.outputs["Fac"], brush_math.inputs[0])

    brush_mul = nt.nodes.new("ShaderNodeMath")
    brush_mul.operation = "MULTIPLY"
    brush_mul.location = (-180, -80)
    brush_mul.inputs[1].default_value = brush_strength
    nt.links.new(brush_math.outputs["Value"], brush_mul.inputs[0])

    lum_add = nt.nodes.new("ShaderNodeMath")
    lum_add.operation = "ADD"
    lum_add.use_clamp = True
    lum_add.location = (-140, 220)
    nt.links.new(rgb2bw.outputs["Val"], lum_add.inputs[0])
    nt.links.new(brush_mul.outputs["Value"], lum_add.inputs[1])

    # 3. Crisp 4-Band Hades Cel ColorRamp (Deep Ink -> Cool Shadow -> Base Gouache -> Crisp Highlight)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (60, 240)
    ramp.color_ramp.interpolation = "LINEAR"
    elems = ramp.color_ramp.elements
    elems[0].position = 0.08
    elems[0].color = deep_ink_lin
    elems[1].position = 0.14
    elems[1].color = shadow_lin
    e2 = elems.new(0.36)
    e2.color = shadow_lin
    e3 = elems.new(0.41)
    e3.color = base_lin
    e4 = elems.new(0.76 if not metallic_look else 0.64)
    e4.color = base_lin
    e5 = elems.new(0.81 if not metallic_look else 0.70)
    e5.color = hi_lin
    nt.links.new(lum_add.outputs["Value"], ramp.inputs["Fac"])

    # 4. Ambient Occlusion Cavity Inking (paints bold comic ink into joints, cracks, teeth & armor plates!)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-200, -340)
    ao.samples = 16
    ao.only_local = True
    ao.inputs["Distance"].default_value = ao_distance

    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.location = (60, -340)
    ao_ramp.color_ramp.elements[0].position = 0.28
    ao_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.68
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    # Invert AO mask -> mix deep sumi ink into crevices
    ao_inv = nt.nodes.new("ShaderNodeMath")
    ao_inv.operation = "SUBTRACT"
    ao_inv.location = (320, -320)
    ao_inv.inputs[0].default_value = 1.0
    nt.links.new(ao_ramp.outputs["Color"], ao_inv.inputs[1])

    ao_str = nt.nodes.new("ShaderNodeMath")
    ao_str.operation = "MULTIPLY"
    ao_str.location = (470, -320)
    ao_str.inputs[1].default_value = ao_ink_strength
    nt.links.new(ao_inv.outputs["Value"], ao_str.inputs[0])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.location = (460, 180)
    mix_ao.inputs["B"].default_value = deep_ink_lin
    nt.links.new(ao_str.outputs["Value"], mix_ao.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])

    # 5. Crisp Fresnel Rim Highlight (separates silhouette from dark dungeon floor)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (60, -60)
    lw.inputs["Blend"].default_value = 0.32

    rim_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rim_ramp.location = (260, -60)
    rim_ramp.color_ramp.elements[0].position = 0.62
    rim_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rim_ramp.color_ramp.elements[1].position = 0.72
    rim_ramp.color_ramp.elements[1].color = (rim_strength, rim_strength, rim_strength, 1.0)
    nt.links.new(lw.outputs["Facing"], rim_ramp.inputs["Fac"])

    mix_rim = nt.nodes.new("ShaderNodeMix")
    mix_rim.data_type = "RGBA"
    mix_rim.blend_type = "ADD"
    mix_rim.location = (680, 120)
    mix_rim.inputs["B"].default_value = rim_lin
    nt.links.new(rim_ramp.outputs["Color"], mix_rim.inputs["Factor"])
    nt.links.new(mix_ao.outputs["Result"], mix_rim.inputs["A"])

    # Output via Emission shader so cel colors are 100% crisp without washed-out tone-mapping mud!
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.location = (760, -40)
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(mix_rim.outputs["Result"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    mat.diffuse_color = base_lin
    return mat


def make_hades_glow_material(
    name: str,
    outer_hex: str,
    inner_hex: str = "#EEFFCC",
    strength: float = 3.2,
) -> bpy.types.Material:
    """Two-tone Hades energy core: scorching bright center fading to vibrant saturated rim."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-200, 80)
    lw.inputs["Blend"].default_value = 0.45

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (40, 80)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = srgb_hex_to_linear(inner_hex)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = srgb_hex_to_linear(outer_hex)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.location = (300, 80)
    emit.inputs["Strength"].default_value = strength
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    mat.diffuse_color = srgb_hex_to_linear(outer_hex)
    return mat


def make_ink_outline_material(name: str = "Mat_Sumi_InkOutline", hex_rgb: str = "#08090F") -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    mat.use_backface_culling = True

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = srgb_hex_to_linear(hex_rgb)
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    mat.diffuse_color = srgb_hex_to_linear(hex_rgb)
    return mat


def add_inverted_hull_outline(obj: bpy.types.Object, thickness: float = 0.016) -> None:
    """Adds crisp comic outer silhouette ink shell via backface-culled Solidify (matches SumiInkCelOutline.shader)."""
    outline_mat = make_ink_outline_material()
    if outline_mat.name not in [s.material.name for s in obj.material_slots if s.material]:
        obj.data.materials.append(outline_mat)
    mat_idx = [s.material.name for s in obj.material_slots].index(outline_mat.name)

    mod = obj.modifiers.get("SumiOutline") or obj.modifiers.new(name="SumiOutline", type="SOLIDIFY")
    mod.thickness = -abs(thickness)
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.material_offset = mat_idx
    mod.use_rim = False


def configure_hades_render_stage() -> None:
    """Sets up EEVEE with Standard AgX-free punchy comic color management + crisp tapered Freestyle ink."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium High Contrast"

    scene.render.use_freestyle = True
    vl = bpy.context.view_layer
    vl.use_freestyle = True
    ls = (
        vl.freestyle_settings.linesets[0]
        if vl.freestyle_settings.linesets
        else vl.freestyle_settings.linesets.new("HadesInk")
    )
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_material_boundary = True
    vl.freestyle_settings.crease_angle = 1.15  # ~66 deg catches crisp armor & crack edges!
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("HadesInkStyle")
    ls.linestyle.color = (0.02, 0.025, 0.04)
    ls.linestyle.thickness = 2.4
    ls.linestyle.caps = "ROUND"
