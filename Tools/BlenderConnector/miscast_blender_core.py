"""
MISCAST Blender 5.2 Core Pipeline & Command Engine.

Shared deterministic bpy module used by:
  1. Live Desktop Bridge (executed safely on Blender's main thread via bpy.app.timers)
  2. Headless Background Daemon (blender.exe --background persistent control server)
  3. One-shot CLI Batch Exporter / Validator (invoked from Unity Editor or shell)
"""

from __future__ import annotations

import contextlib
import datetime
import io
import json
import math
import os
import re
import traceback
from typing import Any, Dict, List, Optional, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


DEFAULT_PROJECT_ROOT = os.environ.get("MISCAST_PROJECT_ROOT", r"D:\Unity Project\MISCAST")

SUMI_PALETTE_SPECS: Dict[str, Tuple[str, float, float]] = {
    "Mat_Sumi_InkDark": ("#16181E", 0.85, 0.00),
    "Mat_Sumi_Maroon": ("#7E262B", 0.88, 0.00),
    "Mat_Sumi_Navy": ("#22324D", 0.86, 0.00),
    "Mat_Sumi_Skin": ("#CA9675", 0.78, 0.00),
    "Mat_Sumi_Leather": ("#3C2D24", 0.76, 0.00),
    "Mat_Sumi_Jeans": ("#283342", 0.88, 0.00),
    "Mat_Sumi_Steel": ("#C6D0DA", 0.34, 0.56),
    "Mat_Sumi_GoldAccent": ("#D6A13A", 0.38, 0.65),
    "Mat_Biome1_Moss": ("#3D5738", 0.88, 0.00),
    "Mat_Biome1_Bark": ("#4A3E31", 0.90, 0.00),
    "Mat_Biome1_SporeAccent": ("#9CE03E", 0.45, 0.00),
}

DIRECTION_YAW_DEG: Dict[str, float] = {
    "S": 0.0,
    "SW": 45.0,
    "W": 90.0,
    "NW": 135.0,
    "N": 180.0,
    "NE": 225.0,
    "E": 270.0,
    "SE": 315.0,
}


def get_project_paths(project_root: Optional[str] = None) -> Dict[str, str]:
    root = os.path.abspath(project_root or DEFAULT_PROJECT_ROOT)
    art_blend = os.path.join(root, "ArtSource", "Blender")
    previews = os.path.join(art_blend, "_Previews")
    models = os.path.join(root, "Assets", "_Game", "Art", "Models")
    baked = os.path.join(root, "Assets", "_Game", "Art", "BakedSprites")
    return {
        "projectRoot": root,
        "artSourceBlender": art_blend,
        "previewsDir": previews,
        "unityModelsDir": models,
        "unityBakedSpritesDir": baked,
    }


def srgb_hex_to_linear(hex_rgb: str, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    clean = hex_rgb.strip().lstrip("#")
    if len(clean) != 6:
        raise ValueError(f"Expected 6-digit hex color, got '{hex_rgb}'")
    r = int(clean[0:2], 16) / 255.0
    g = int(clean[2:4], 16) / 255.0
    b = int(clean[4:6], 16) / 255.0

    def to_lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (to_lin(r), to_lin(g), to_lin(b), alpha)


def get_or_create_material(
    name: str,
    hex_rgb: str,
    roughness: float = 0.85,
    metallic: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    lin = srgb_hex_to_linear(hex_rgb, 1.0)
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = lin
        bsdf.inputs["Roughness"].default_value = float(roughness)
        bsdf.inputs["Metallic"].default_value = float(metallic)
    mat.diffuse_color = lin
    return mat


def compute_world_bounds(objects: List[bpy.types.Object]) -> Optional[Dict[str, Any]]:
    mesh_objs = [o for o in objects if o.type == "MESH" and o.data is not None]
    if not mesh_objs:
        return None

    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    found = False

    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in mesh_objs:
        eval_obj = obj.evaluated_get(depsgraph)
        for corner in eval_obj.bound_box:
            wc = eval_obj.matrix_world @ Vector(corner)
            min_v.x = min(min_v.x, wc.x)
            min_v.y = min(min_v.y, wc.y)
            min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x)
            max_v.y = max(max_v.y, wc.y)
            max_v.z = max(max_v.z, wc.z)
            found = True

    if not found:
        return None

    size = max_v - min_v
    center = (min_v + max_v) * 0.5
    return {
        "min": [round(min_v.x, 4), round(min_v.y, 4), round(min_v.z, 4)],
        "max": [round(max_v.x, 4), round(max_v.y, 4), round(max_v.z, 4)],
        "size": [round(size.x, 4), round(size.y, 4), round(size.z, 4)],
        "center": [round(center.x, 4), round(center.y, 4), round(center.z, 4)],
    }


def _mesh_triangle_count(mesh: bpy.types.Mesh) -> int:
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def _collect_object_clips(obj: bpy.types.Object) -> List[Dict[str, Any]]:
    clips: List[Dict[str, Any]] = []
    anim = obj.animation_data
    if anim is None:
        return clips
    for track in anim.nla_tracks:
        for strip in track.strips:
            if strip.action is not None:
                clips.append(
                    {
                        "track": track.name,
                        "action": strip.action.name,
                        "frameStart": int(strip.action_frame_start),
                        "frameEnd": int(strip.action_frame_end),
                        "muted": bool(track.mute),
                    }
                )
    if anim.action is not None and not any(c["action"] == anim.action.name for c in clips):
        fr = anim.action.frame_range
        clips.append(
            {
                "track": "(active_action)",
                "action": anim.action.name,
                "frameStart": int(fr[0]),
                "frameEnd": int(fr[1]),
                "muted": False,
            }
        )
    return clips


def cmd_ping(_params: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "ok": True,
        "blenderVersion": bpy.app.version_string,
        "background": bool(bpy.app.background),
        "blendFilepath": bpy.data.filepath or "(unsaved)",
        "isDirty": bool(bpy.data.is_dirty),
    }


def cmd_list_project_assets(params: Dict[str, Any]) -> Dict[str, Any]:
    paths = get_project_paths(params.get("project_root"))
    blend_files: List[Dict[str, Any]] = []
    builder_scripts: List[Dict[str, Any]] = []
    exported_models: List[Dict[str, Any]] = []

    art_dir = paths["artSourceBlender"]
    if os.path.isdir(art_dir):
        for entry in sorted(os.listdir(art_dir)):
            full = os.path.join(art_dir, entry)
            if not os.path.isfile(full):
                continue
            stat = os.stat(full)
            info = {
                "name": entry,
                "path": full,
                "sizeBytes": stat.st_size,
                "modifiedUtc": datetime.datetime.fromtimestamp(
                    stat.st_mtime, tz=datetime.timezone.utc
                ).isoformat(),
            }
            if entry.lower().endswith(".blend"):
                blend_files.append(info)
            elif entry.lower().endswith(".py"):
                builder_scripts.append(info)

    models_dir = paths["unityModelsDir"]
    if os.path.isdir(models_dir):
        for entry in sorted(os.listdir(models_dir)):
            if not entry.lower().endswith((".fbx", ".glb", ".gltf")):
                continue
            full = os.path.join(models_dir, entry)
            if not os.path.isfile(full):
                continue
            stat = os.stat(full)
            stem = os.path.splitext(entry)[0]
            sync_path = os.path.join(models_dir, f"{stem}.sync.json")
            manifest = None
            if os.path.isfile(sync_path):
                try:
                    with open(sync_path, "r", encoding="utf-8") as fh:
                        manifest = json.load(fh)
                except Exception:
                    manifest = None
            exported_models.append(
                {
                    "name": entry,
                    "path": full,
                    "sizeBytes": stat.st_size,
                    "modifiedUtc": datetime.datetime.fromtimestamp(
                        stat.st_mtime, tz=datetime.timezone.utc
                    ).isoformat(),
                    "syncManifest": manifest,
                }
            )

    return {
        "paths": paths,
        "blendFiles": blend_files,
        "builderScripts": builder_scripts,
        "unityExportedModels": exported_models,
    }


def cmd_scene_info(_params: Dict[str, Any]) -> Dict[str, Any]:
    scene = bpy.context.scene
    objects_summary: List[Dict[str, Any]] = []
    total_verts = 0
    total_tris = 0

    for obj in scene.objects:
        entry: Dict[str, Any] = {
            "name": obj.name,
            "type": obj.type,
            "parent": obj.parent.name if obj.parent else None,
            "collections": [c.name for c in obj.users_collection],
            "location": [round(v, 4) for v in obj.location],
            "rotationDeg": [round(math.degrees(v), 2) for v in obj.rotation_euler],
            "scale": [round(v, 4) for v in obj.scale],
            "visibleRender": not obj.hide_render,
        }
        if obj.type == "MESH" and obj.data is not None:
            vc = len(obj.data.vertices)
            tc = _mesh_triangle_count(obj.data)
            total_verts += vc
            total_tris += tc
            entry["vertices"] = vc
            entry["polygons"] = len(obj.data.polygons)
            entry["triangles"] = tc
            entry["materials"] = [
                s.material.name if s.material else None for s in obj.material_slots
            ]
            entry["modifiers"] = [m.type for m in obj.modifiers]
        elif obj.type == "ARMATURE" and obj.data is not None:
            entry["bones"] = len(obj.data.bones)
            entry["clips"] = _collect_object_clips(obj)
        objects_summary.append(entry)

    return {
        "blenderVersion": bpy.app.version_string,
        "background": bool(bpy.app.background),
        "filepath": bpy.data.filepath or "(unsaved)",
        "isDirty": bool(bpy.data.is_dirty),
        "sceneName": scene.name,
        "fps": scene.render.fps,
        "renderEngine": scene.render.engine,
        "freestyleEnabled": bool(scene.render.use_freestyle),
        "unitSystem": scene.unit_settings.system,
        "unitScale": round(scene.unit_settings.scale_length, 4),
        "activeCamera": scene.camera.name if scene.camera else None,
        "collections": [c.name for c in bpy.data.collections],
        "materials": [m.name for m in bpy.data.materials],
        "actions": [
            {"name": a.name, "frameRange": [int(a.frame_range[0]), int(a.frame_range[1])]}
            for a in bpy.data.actions
        ],
        "totals": {
            "objectCount": len(scene.objects),
            "totalVertices": total_verts,
            "totalTriangles": total_tris,
        },
        "worldBounds": compute_world_bounds(list(scene.objects)),
        "objects": objects_summary,
    }


def cmd_query_object(params: Dict[str, Any]) -> Dict[str, Any]:
    name = params.get("name")
    if not name:
        raise ValueError("Parameter 'name' is required.")
    obj = bpy.data.objects.get(name)
    if obj is None:
        available = [o.name for o in bpy.data.objects]
        raise ValueError(f"Object '{name}' not found. Available objects: {available}")

    info: Dict[str, Any] = {
        "name": obj.name,
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "children": [c.name for c in obj.children],
        "collections": [c.name for c in obj.users_collection],
        "location": [round(v, 5) for v in obj.location],
        "rotationDeg": [round(math.degrees(v), 3) for v in obj.rotation_euler],
        "scale": [round(v, 5) for v in obj.scale],
        "modifiers": [{"name": m.name, "type": m.type} for m in obj.modifiers],
        "bounds": compute_world_bounds([obj] + [c for c in obj.children_recursive if c.type == "MESH"]),
    }

    if obj.type == "MESH" and obj.data is not None:
        mesh = obj.data
        ngons = sum(1 for p in mesh.polygons if len(p.vertices) > 4)
        info["mesh"] = {
            "name": mesh.name,
            "vertices": len(mesh.vertices),
            "edges": len(mesh.edges),
            "polygons": len(mesh.polygons),
            "triangles": _mesh_triangle_count(mesh),
            "ngons": ngons,
            "uvLayers": [uv.name for uv in mesh.uv_layers],
            "vertexGroups": [vg.name for vg in obj.vertex_groups],
            "materialSlots": [
                {
                    "index": idx,
                    "material": slot.material.name if slot.material else None,
                }
                for idx, slot in enumerate(obj.material_slots)
            ],
        }
    elif obj.type == "ARMATURE" and obj.data is not None:
        info["armature"] = {
            "bones": [
                {
                    "name": b.name,
                    "parent": b.parent.name if b.parent else None,
                    "head": [round(v, 4) for v in b.head_local],
                    "tail": [round(v, 4) for v in b.tail_local],
                }
                for b in obj.data.bones
            ],
            "clips": _collect_object_clips(obj),
        }

    return info


def _resolve_blend_path(raw_path: str, project_root: Optional[str] = None) -> str:
    paths = get_project_paths(project_root)
    if os.path.isabs(raw_path):
        target = raw_path
    else:
        cand_in_art = os.path.join(paths["artSourceBlender"], raw_path)
        cand_in_root = os.path.join(paths["projectRoot"], raw_path)
        target = cand_in_art if os.path.exists(cand_in_art) or not os.path.dirname(raw_path) else cand_in_root
    if not target.lower().endswith(".blend"):
        target += ".blend"
    return os.path.abspath(target)


def cmd_open_blend(params: Dict[str, Any]) -> Dict[str, Any]:
    raw_path = params.get("path")
    if not raw_path:
        raise ValueError("Parameter 'path' is required.")
    resolved = _resolve_blend_path(raw_path, params.get("project_root"))
    if not os.path.isfile(resolved):
        raise FileNotFoundError(f"Blend file not found: {resolved}")
    bpy.ops.wm.open_mainfile(filepath=resolved)
    return {
        "opened": resolved,
        "scene": cmd_scene_info({}),
    }


def cmd_save_blend(params: Dict[str, Any]) -> Dict[str, Any]:
    raw_path = params.get("path")
    if raw_path:
        resolved = _resolve_blend_path(raw_path, params.get("project_root"))
    elif bpy.data.filepath:
        resolved = bpy.data.filepath
    else:
        raise ValueError("Scene has not been saved yet; pass 'path' (e.g. 'Enemy_Rootcrawler.blend').")

    os.makedirs(os.path.dirname(resolved), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=resolved)
    return {
        "saved": resolved,
        "sizeBytes": os.path.getsize(resolved),
    }


def cmd_apply_sumi_palette(params: Dict[str, Any]) -> Dict[str, Any]:
    custom_materials = params.get("custom_materials") or []
    created: List[str] = []

    if params.get("include_defaults", True):
        for mat_name, (hex_col, rough, metal) in SUMI_PALETTE_SPECS.items():
            get_or_create_material(mat_name, hex_col, rough, metal)
            created.append(mat_name)

    for item in custom_materials:
        m_name = item["name"]
        m_hex = item["hex"]
        m_rough = float(item.get("roughness", 0.85))
        m_metal = float(item.get("metallic", 0.0))
        get_or_create_material(m_name, m_hex, m_rough, m_metal)
        created.append(m_name)

    assign_obj_name = params.get("assign_to_object")
    assign_mat_name = params.get("assign_material")
    if assign_obj_name and assign_mat_name:
        obj = bpy.data.objects.get(assign_obj_name)
        mat = bpy.data.materials.get(assign_mat_name)
        if obj is None:
            raise ValueError(f"Object '{assign_obj_name}' not found.")
        if mat is None:
            raise ValueError(f"Material '{assign_mat_name}' not found.")
        if obj.type != "MESH":
            raise ValueError(f"Object '{assign_obj_name}' is {obj.type}, expected MESH.")
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.data.materials[0] = mat

    return {
        "materialsReady": created,
        "totalMaterialsInFile": len(bpy.data.materials),
    }


def _ensure_stage_collection() -> bpy.types.Collection:
    col = bpy.data.collections.get("MISCAST_Stage")
    if col is None:
        col = bpy.data.collections.new("MISCAST_Stage")
        bpy.context.scene.collection.children.link(col)
    return col


def cmd_setup_isometric_stage(params: Dict[str, Any]) -> Dict[str, Any]:
    scene = bpy.context.scene
    pitch_deg = float(params.get("pitch_deg", 38.0))
    yaw_deg = float(params.get("yaw_deg", 45.0))
    ortho_scale = float(params.get("ortho_scale", 2.35))
    target_z = float(params.get("target_z", 0.92))
    ink_thickness = float(params.get("ink_thickness", 2.2))

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.fps = 30
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    scene.render.use_freestyle = True
    vl = bpy.context.view_layer
    vl.use_freestyle = True
    ls = (
        vl.freestyle_settings.linesets[0]
        if vl.freestyle_settings.linesets
        else vl.freestyle_settings.linesets.new("MISCAST_SumiInk")
    )
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.get("MISCAST_SumiInkStyle") or bpy.data.linestyles.new(
            "MISCAST_SumiInkStyle"
        )
    ls.linestyle.color = (0.04, 0.045, 0.055)
    ls.linestyle.thickness = ink_thickness

    world = bpy.data.worlds.get("MISCAST_StageWorld") or bpy.data.worlds.new("MISCAST_StageWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background") if world.node_tree else None
    if bg is not None:
        bg.inputs[0].default_value = srgb_hex_to_linear("#17191F", 1.0)
        bg.inputs[1].default_value = 1.0

    stage_col = _ensure_stage_collection()

    def upsert_light(name: str, ltype: str, energy: float, color: Tuple[float, float, float], loc: Tuple[float, float, float], rot_deg: Tuple[float, float, float]) -> None:
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != "LIGHT":
            ldata = bpy.data.lights.new(name, type=ltype)
            obj = bpy.data.objects.new(name, ldata)
            stage_col.objects.link(obj)
        obj.data.energy = energy
        obj.data.color = color
        obj.location = Vector(loc)
        obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")

    upsert_light("MISCAST_KeyLight", "SUN", 3.3, (1.0, 0.96, 0.90), (2.0, -3.0, 4.0), (48.0, 12.0, 28.0))
    upsert_light("MISCAST_CyanRim", "SUN", 1.7, (0.42, 0.86, 0.96), (-2.0, 3.0, 3.0), (55.0, 0.0, -145.0))
    upsert_light("MISCAST_FoxfireRim", "AREA", 55.0, (1.0, 0.58, 0.24), (-1.7, -1.8, 1.3), (75.0, 0.0, -35.0))

    cam_obj = bpy.data.objects.get("MISCAST_IsoCam")
    if cam_obj is None or cam_obj.type != "CAMERA":
        cam_data = bpy.data.cameras.new("MISCAST_IsoCam")
        cam_obj = bpy.data.objects.new("MISCAST_IsoCam", cam_data)
        stage_col.objects.link(cam_obj)

    cam_obj.data.type = "ORTHO"
    cam_obj.data.ortho_scale = ortho_scale

    dist = 4.2
    pitch_rad = math.radians(pitch_deg)
    yaw_rad = math.radians(yaw_deg)
    horiz = dist * math.cos(pitch_rad)
    # Yaw 0 deg = looking from South (0, -horiz) toward origin; clockwise in top view
    cam_loc = Vector(
        (
            -horiz * math.sin(yaw_rad),
            -horiz * math.cos(yaw_rad),
            target_z + dist * math.sin(pitch_rad),
        )
    )
    tgt = Vector((0.0, 0.0, target_z))
    cam_obj.location = cam_loc
    cam_obj.rotation_euler = (tgt - cam_loc).normalized().to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    return {
        "camera": cam_obj.name,
        "pitchDeg": pitch_deg,
        "yawDeg": yaw_deg,
        "orthoScale": ortho_scale,
        "freestyleThickness": ink_thickness,
        "stageCollection": stage_col.name,
    }


def _create_humanoid_rig_scaffold(asset_name: str, collection: bpy.types.Collection, height_scale: float = 1.0) -> bpy.types.Object:
    arm_data = bpy.data.armatures.new(f"{asset_name}_RigData")
    arm_obj = bpy.data.objects.new(asset_name, arm_data)
    collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    eb = arm_data.edit_bones
    s_h = height_scale

    def add_bone(bname: str, head: Tuple[float, float, float], tail: Tuple[float, float, float], parent: Optional[str] = None, connect: bool = False) -> None:
        b = eb.new(bname)
        b.head = Vector((head[0] * s_h, head[1] * s_h, head[2] * s_h))
        b.tail = Vector((tail[0] * s_h, tail[1] * s_h, tail[2] * s_h))
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect

    add_bone("Root", (0, 0, 0), (0, 0, 0.20))
    add_bone("Hips", (0, 0.004, 0.85), (0, 0.002, 0.98), "Root")
    add_bone("Spine", (0, 0.002, 0.98), (0, -0.004, 1.18), "Hips", True)
    add_bone("Chest", (0, -0.004, 1.18), (0, 0.0, 1.39), "Spine", True)
    add_bone("Neck", (0, 0.0, 1.39), (0, -0.006, 1.495), "Chest", True)
    add_bone("Head", (0, -0.006, 1.495), (0, 0.0, 1.75), "Neck", True)

    for tag, side in (("L", 1.0), ("R", -1.0)):
        add_bone(f"UpperArm.{tag}", (side * 0.185, 0.0, 1.325), (side * 0.298, 0.012, 1.110), "Chest")
        add_bone(f"LowerArm.{tag}", (side * 0.298, 0.012, 1.110), (side * 0.380, -0.040, 0.892), f"UpperArm.{tag}", True)
        add_bone(f"Hand.{tag}", (side * 0.380, -0.040, 1.892 - 1.0), (side * 0.408, -0.064, 0.815), f"LowerArm.{tag}", True)
        add_bone(f"UpperLeg.{tag}", (side * 0.102, 0.004, 0.840), (side * 0.102, -0.006, 0.510), "Hips")
        add_bone(f"LowerLeg.{tag}", (side * 0.102, -0.006, 0.510), (side * 0.102, 0.004, 0.155), f"UpperLeg.{tag}", True)
        add_bone(f"Foot.{tag}", (side * 0.102, 0.004, 0.155), (side * 0.102, -0.115, 0.025), f"LowerLeg.{tag}", True)

    add_bone("Weapon.R", (-0.394, -0.054, 0.852), (-0.285, -0.545, 0.695), "Hand.R")
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def cmd_new_miscast_scene(params: Dict[str, Any]) -> Dict[str, Any]:
    asset_name = str(params.get("asset_name", "New_MiscastAsset")).strip().replace(" ", "_")
    preset = str(params.get("preset", "character")).lower()
    include_rig = bool(params.get("include_rig", preset in ("character", "boss")))
    save_to_artsource = bool(params.get("save_blend", False))

    bpy.ops.wm.read_factory_settings(use_empty=True)

    col = bpy.data.collections.new(f"MISCAST_{asset_name}")
    bpy.context.scene.collection.children.link(col)

    cmd_apply_sumi_palette({"include_defaults": True})

    preset_scales = {
        "character": (2.35, 0.92, 1.0),
        "enemy_swarm": (1.85, 0.45, 0.65),
        "enemy_zoner": (2.25, 0.80, 0.90),
        "enemy_bruiser": (2.85, 1.05, 1.25),
        "boss": (3.60, 1.45, 1.55),
        "weapon": (1.55, 0.40, 1.0),
        "prop": (2.20, 0.65, 1.0),
    }
    ortho_scale, target_z, rig_scale = preset_scales.get(preset, (2.35, 0.90, 1.0))

    stage = cmd_setup_isometric_stage(
        {
            "pitch_deg": 38.0,
            "yaw_deg": 45.0,
            "ortho_scale": ortho_scale,
            "target_z": target_z,
        }
    )

    rig_name = None
    if include_rig:
        rig_obj = _create_humanoid_rig_scaffold(asset_name, col, height_scale=rig_scale)
        rig_name = rig_obj.name

    saved_path = None
    if save_to_artsource:
        save_res = cmd_save_blend({"path": f"{asset_name}.blend", "project_root": params.get("project_root")})
        saved_path = save_res["saved"]

    return {
        "assetName": asset_name,
        "preset": preset,
        "assetCollection": col.name,
        "rigCreated": rig_name,
        "stage": stage,
        "savedBlend": saved_path,
    }


def cmd_execute_python(params: Dict[str, Any]) -> Dict[str, Any]:
    code = params.get("code")
    script_path = params.get("script_path")
    if not code and not script_path:
        raise ValueError("Provide either 'code' (inline Python string) or 'script_path'.")

    if script_path:
        paths = get_project_paths(params.get("project_root"))
        resolved = (
            script_path
            if os.path.isabs(script_path)
            else os.path.join(paths["artSourceBlender"], script_path)
        )
        if not os.path.isfile(resolved):
            cand_root = os.path.join(paths["projectRoot"], script_path)
            if os.path.isfile(cand_root):
                resolved = cand_root
            else:
                raise FileNotFoundError(f"Script file not found: {resolved}")
        with open(resolved, "r", encoding="utf-8") as fh:
            code = fh.read()
    else:
        resolved = "<inline>"

    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    exec_globals: Dict[str, Any] = {
        "__name__": "__main__",
        "__file__": resolved,
        "bpy": bpy,
        "bmesh": bmesh,
        "Vector": Vector,
        "Euler": Euler,
        "Matrix": Matrix,
        "math": math,
        "result": None,
    }

    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        compiled = compile(code, resolved, "exec")
        exec(compiled, exec_globals)

    if not bpy.app.background:
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                area.tag_redraw()

    user_result = exec_globals.get("result")
    try:
        json.dumps(user_result)
    except TypeError:
        user_result = repr(user_result)

    return {
        "ok": True,
        "source": resolved,
        "stdout": stdout_buf.getvalue(),
        "stderr": stderr_buf.getvalue(),
        "result": user_result,
    }


def _resolve_target_objects(params: Dict[str, Any]) -> List[bpy.types.Object]:
    names = params.get("object_names")
    collection_name = params.get("collection")

    if names:
        objs = []
        for n in names:
            o = bpy.data.objects.get(n)
            if o is None:
                raise ValueError(f"Object '{n}' not found in scene.")
            objs.append(o)
        return objs

    if collection_name:
        col = bpy.data.collections.get(collection_name)
        if col is None:
            raise ValueError(f"Collection '{collection_name}' not found.")
        return [o for o in col.all_objects if o.type in ("MESH", "ARMATURE")]

    return [
        o
        for o in bpy.context.scene.objects
        if o.type in ("MESH", "ARMATURE")
        and not any(c.name == "MISCAST_Stage" for c in o.users_collection)
        and not o.hide_render
    ]


def cmd_validate_assets(params: Dict[str, Any]) -> Dict[str, Any]:
    asset_kind = str(params.get("asset_kind", "auto")).lower()
    auto_fix_safe = bool(params.get("auto_fix_safe", False))
    targets = _resolve_target_objects(params)

    errors: List[Dict[str, str]] = []
    warnings: List[Dict[str, str]] = []
    fixes_applied: List[str] = []

    if not targets:
        errors.append(
            {
                "object": "(scene)",
                "rule": "TargetSelection",
                "details": "No MESH or ARMATURE objects found to validate.",
                "suggestedFix": "Create or select at least one mesh/armature outside MISCAST_Stage.",
            }
        )
        return {"passed": False, "scannedCount": 0, "errors": errors, "warnings": warnings, "fixesApplied": fixes_applied}

    armatures = [o for o in targets if o.type == "ARMATURE"]
    meshes = [o for o in targets if o.type == "MESH"]

    if asset_kind == "auto":
        asset_kind = "character" if armatures else "prop"

    for obj in targets:
        if obj.name != obj.name.strip() or " " in obj.name:
            if auto_fix_safe:
                old = obj.name
                obj.name = re.sub(r"\s+", "_", obj.name.strip())
                fixes_applied.append(f"Renamed '{old}' -> '{obj.name}'")
            else:
                warnings.append(
                    {
                        "object": obj.name,
                        "rule": "Naming",
                        "details": "Object name contains spaces or leading/trailing whitespace.",
                        "suggestedFix": "Replace spaces with underscores for deterministic Unity prefab/FBX names.",
                    }
                )

        if re.search(r"\.[0-9]{3,}$", obj.name):
            warnings.append(
                {
                    "object": obj.name,
                    "rule": "NamingDuplicateSuffix",
                    "details": "Blender duplicate suffix (.001+) detected.",
                    "suggestedFix": "Give the object a deterministic production name.",
                }
            )

        if any(abs(s - 1.0) > 1e-3 for s in obj.scale):
            errors.append(
                {
                    "object": obj.name,
                    "rule": "TransformScale",
                    "details": f"Unapplied scale {[round(s, 4) for s in obj.scale]}.",
                    "suggestedFix": "Apply scale intentionally so Unity collider/bounds and Sprite Baker framing stay exact.",
                }
            )

        if obj.parent is None and any(abs(r) > 1e-3 for r in obj.rotation_euler):
            warnings.append(
                {
                    "object": obj.name,
                    "rule": "TransformRotation",
                    "details": f"Root object has non-zero rotation {[round(math.degrees(r), 2) for r in obj.rotation_euler]} deg.",
                    "suggestedFix": "Verify facing direction (-Y front in Blender) and apply rotation if unintentional.",
                }
            )

    for mobj in meshes:
        if not mobj.material_slots or any(s.material is None for s in mobj.material_slots):
            if auto_fix_safe:
                fallback = get_or_create_material("Mat_Sumi_InkDark", "#16181E", 0.85, 0.0)
                if not mobj.material_slots:
                    mobj.data.materials.append(fallback)
                else:
                    for idx, s in enumerate(mobj.material_slots):
                        if s.material is None:
                            mobj.data.materials[idx] = fallback
                fixes_applied.append(f"Assigned fallback Mat_Sumi_InkDark on '{mobj.name}'")
            else:
                errors.append(
                    {
                        "object": mobj.name,
                        "rule": "Materials",
                        "details": "Missing or empty material slot.",
                        "suggestedFix": "Assign Sumi-Ink materials to every material slot before FBX export.",
                    }
                )

        ngons = sum(1 for p in mobj.data.polygons if len(p.vertices) > 4)
        if ngons > 0:
            warnings.append(
                {
                    "object": mobj.name,
                    "rule": "TopologyNgons",
                    "details": f"Mesh contains {ngons} N-gon polygon(s) (>4 vertices).",
                    "suggestedFix": "Triangulate or quad-fill N-gons if deforming with an Armature.",
                }
            )

    bounds = compute_world_bounds(meshes)
    if bounds is not None and asset_kind in ("character", "enemy"):
        min_z = bounds["min"][2]
        if abs(min_z) > 0.06:
            warnings.append(
                {
                    "object": "(bounds)",
                    "rule": "FootGrounding",
                    "details": f"Lowest mesh point is Z={min_z}m (expected near Z=0.0m).",
                    "suggestedFix": "Place character/enemy soles on Z=0.0 so Unity 8-Dir Sprite Baker foot pivot (0.5, 0.08) aligns.",
                }
            )

    if asset_kind == "character" and armatures:
        arm = armatures[0]
        clips = _collect_object_clips(arm)
        clip_names_lower = [c["action"].lower() for c in clips]
        for expected in ("idle", "run"):
            if not any(expected in cn for cn in clip_names_lower):
                warnings.append(
                    {
                        "object": arm.name,
                        "rule": "AnimationClips",
                        "details": f"No NLA strip/action matching '{expected}' found on armature.",
                        "suggestedFix": "Push NLA strips for Idle/Run/Slash/Dash when building animated characters.",
                    }
                )

    return {
        "passed": len(errors) == 0,
        "assetKind": asset_kind,
        "scannedCount": len(targets),
        "worldBounds": bounds,
        "errors": errors,
        "warnings": warnings,
        "fixesApplied": fixes_applied,
    }


def cmd_render_preview(params: Dict[str, Any]) -> Dict[str, Any]:
    paths = get_project_paths(params.get("project_root"))
    out_dir = params.get("output_dir") or paths["previewsDir"]
    os.makedirs(out_dir, exist_ok=True)

    view_mode = str(params.get("view", "isometric_game")).lower()
    res_x = int(params.get("width", 640))
    res_y = int(params.get("height", 760))
    transparent = bool(params.get("transparent", False))
    frame = params.get("frame")
    action_name = params.get("action")
    prefix = str(params.get("filename_prefix", "preview")).strip()

    scene = bpy.context.scene
    if bpy.data.objects.get("MISCAST_IsoCam") is None:
        cmd_setup_isometric_stage({})

    meshes = [
        o
        for o in scene.objects
        if o.type == "MESH"
        and not o.hide_render
        and not any(c.name == "MISCAST_Stage" for c in o.users_collection)
    ]
    bounds = compute_world_bounds(meshes)
    if bounds:
        cx, cy, cz = bounds["center"]
        max_dim = max(bounds["size"][0], bounds["size"][1], bounds["size"][2], 0.4)
    else:
        cx, cy, cz = 0.0, 0.0, 0.9
        max_dim = 1.8

    target = Vector((cx, cy, cz))
    ortho_scale = float(params.get("ortho_scale", max_dim * 1.38))

    arm_obj = next((o for o in scene.objects if o.type == "ARMATURE"), None)
    saved_action = None
    saved_nla_mutes: List[Tuple[Any, bool]] = []
    saved_frame = scene.frame_current

    prev_engine = scene.render.engine
    prev_rx, prev_ry = scene.render.resolution_x, scene.render.resolution_y
    prev_trans = scene.render.film_transparent
    prev_cam = scene.camera
    prev_filepath = scene.render.filepath

    temp_cam_data = bpy.data.cameras.new("__MISCAST_PreviewCam")
    temp_cam_obj = bpy.data.objects.new("__MISCAST_PreviewCam", temp_cam_data)
    scene.collection.objects.link(temp_cam_obj)

    rendered_files: List[Dict[str, Any]] = []
    try:
        if arm_obj is not None and arm_obj.animation_data is not None and action_name:
            act = bpy.data.actions.get(action_name)
            if act is None:
                raise ValueError(f"Action '{action_name}' not found.")
            saved_action = arm_obj.animation_data.action
            for tr in arm_obj.animation_data.nla_tracks:
                saved_nla_mutes.append((tr, tr.mute))
                tr.mute = True
            arm_obj.animation_data.action = act

        if frame is not None:
            scene.frame_set(int(frame))

        scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_x = res_x
        scene.render.resolution_y = res_y
        scene.render.film_transparent = transparent
        scene.camera = temp_cam_obj

        dist = max(max_dim * 2.4, 2.5)
        pitch_rad = math.radians(float(params.get("pitch_deg", 38.0)))

        def iso_cam_vec(yaw_d: float) -> Vector:
            yr = math.radians(yaw_d)
            hz = dist * math.cos(pitch_rad)
            return target + Vector((-hz * math.sin(yr), -hz * math.cos(yr), dist * math.sin(pitch_rad)))

        if view_mode == "turnaround_4view":
            shots = [
                ("iso_SW", True, ortho_scale, iso_cam_vec(45.0)),
                ("front_34", False, 52.0, target + Vector((-dist * 0.42, -dist * 0.85, max_dim * 0.16))),
                ("side_W", True, ortho_scale, iso_cam_vec(90.0)),
                ("back_NE", False, 52.0, target + Vector((dist * 0.42, dist * 0.85, max_dim * 0.18))),
            ]
        elif view_mode == "eight_dir_iso":
            shots = [
                (f"dir_{dname}", True, ortho_scale, iso_cam_vec(yaw))
                for dname, yaw in DIRECTION_YAW_DEG.items()
            ]
        elif view_mode == "front_34":
            shots = [("front_34", False, 54.0, target + Vector((-dist * 0.42, -dist * 0.85, max_dim * 0.16)))]
        elif view_mode == "back_34":
            shots = [("back_34", False, 54.0, target + Vector((-dist * 0.42, dist * 0.85, max_dim * 0.18)))]
        elif view_mode == "side":
            shots = [("side", True, ortho_scale, target + Vector((-dist, 0.0, 0.0)))]
        else:
            yaw_custom = float(params.get("yaw_deg", 45.0))
            shots = [("iso_game", True, ortho_scale, iso_cam_vec(yaw_custom))]

        for suffix, is_ortho, lens_or_scale, loc in shots:
            temp_cam_data.type = "ORTHO" if is_ortho else "PERSP"
            if is_ortho:
                temp_cam_data.ortho_scale = lens_or_scale
            else:
                temp_cam_data.lens = lens_or_scale
            temp_cam_obj.location = loc
            temp_cam_obj.rotation_euler = (target - loc).normalized().to_track_quat("-Z", "Y").to_euler()

            out_file = os.path.abspath(os.path.join(out_dir, f"{prefix}_{suffix}.png"))
            scene.render.filepath = out_file
            bpy.ops.render.render(write_still=True)
            rendered_files.append(
                {
                    "view": suffix,
                    "path": out_file,
                    "width": res_x,
                    "height": res_y,
                    "transparent": transparent,
                }
            )
    finally:
        if arm_obj is not None and arm_obj.animation_data is not None and action_name:
            arm_obj.animation_data.action = saved_action
            for tr, was_muted in saved_nla_mutes:
                tr.mute = was_muted
        if frame is not None:
            scene.frame_set(saved_frame)
        scene.camera = prev_cam
        scene.render.engine = prev_engine
        scene.render.resolution_x = prev_rx
        scene.render.resolution_y = prev_ry
        scene.render.film_transparent = prev_trans
        scene.render.filepath = prev_filepath
        bpy.data.objects.remove(temp_cam_obj, do_unlink=True)
        bpy.data.cameras.remove(temp_cam_data, do_unlink=True)

    return {
        "rendered": rendered_files,
        "boundsFramed": bounds,
    }


def cmd_export_unity_fbx(params: Dict[str, Any]) -> Dict[str, Any]:
    paths = get_project_paths(params.get("project_root"))
    os.makedirs(paths["unityModelsDir"], exist_ok=True)

    targets = _resolve_target_objects(params)
    if not targets:
        raise ValueError("No exportable MESH or ARMATURE objects found.")

    validation = cmd_validate_assets(params)
    if not validation["passed"] and not bool(params.get("force_export", False)):
        return {
            "exported": False,
            "blockedByValidation": True,
            "validation": validation,
        }

    armatures = [o for o in targets if o.type == "ARMATURE"]
    meshes = [o for o in targets if o.type == "MESH"]

    raw_name = params.get("asset_name")
    if not raw_name:
        if armatures:
            raw_name = armatures[0].name
        elif bpy.data.filepath:
            raw_name = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
        else:
            raw_name = meshes[0].name
    clean_name = re.sub(r"\s+", "_", str(raw_name).strip())
    if clean_name.lower().endswith(".fbx"):
        clean_name = clean_name[:-4]

    out_dir = params.get("output_dir") or paths["unityModelsDir"]
    os.makedirs(out_dir, exist_ok=True)
    fbx_path = os.path.abspath(os.path.join(out_dir, f"{clean_name}.fbx"))

    prev_selected = list(bpy.context.selected_objects)
    prev_active = bpy.context.view_layer.objects.active
    prev_mode = prev_active.mode if prev_active is not None else "OBJECT"

    try:
        if prev_active is not None and prev_mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")

        bpy.ops.object.select_all(action="DESELECT")
        for o in targets:
            o.select_set(True)
        bpy.context.view_layer.objects.active = armatures[0] if armatures else targets[0]

        has_anim = bool(armatures) and bool(params.get("bake_animations", True))
        obj_types = {"ARMATURE", "MESH"} if armatures else {"MESH"}

        # Ensure NLA strips are unmuted during FBX animation bake
        muted_restore: List[Tuple[Any, bool]] = []
        saved_act = None
        if has_anim and armatures[0].animation_data is not None:
            ad = armatures[0].animation_data
            saved_act = ad.action
            if len(ad.nla_tracks) > 0:
                ad.action = None
                for tr in ad.nla_tracks:
                    muted_restore.append((tr, tr.mute))
                    tr.mute = False

        try:
            bpy.ops.export_scene.fbx(
                filepath=fbx_path,
                use_selection=True,
                object_types=obj_types,
                apply_scale_options="FBX_SCALE_UNITS",
                axis_forward="-Z",
                axis_up="Y",
                use_mesh_modifiers=True,
                mesh_smooth_type="FACE",
                colors_type="LINEAR",  # painted vertex colours are linear multipliers in the sumi shader
                add_leaf_bones=False,
                bake_anim=has_anim,
                bake_anim_use_all_bones=has_anim,
                bake_anim_use_nla_strips=has_anim,
                bake_anim_use_all_actions=False,
                bake_anim_force_startend_keying=has_anim,
                path_mode="AUTO",
            )
        finally:
            if has_anim and armatures[0].animation_data is not None:
                armatures[0].animation_data.action = saved_act
                for tr, orig_mute in muted_restore:
                    tr.mute = orig_mute
    finally:
        bpy.ops.object.select_all(action="DESELECT")
        for o in prev_selected:
            if o.name in bpy.data.objects:
                o.select_set(True)
        if prev_active is not None and prev_active.name in bpy.data.objects:
            bpy.context.view_layer.objects.active = prev_active
            if prev_mode != "OBJECT":
                try:
                    bpy.ops.object.mode_set(mode=prev_mode)
                except Exception:
                    pass

    all_mats = sorted(
        {
            s.material.name
            for m in meshes
            for s in m.material_slots
            if s.material is not None
        }
    )
    clips = _collect_object_clips(armatures[0]) if armatures else []
    total_tris = sum(_mesh_triangle_count(m.data) for m in meshes if m.data is not None)

    manifest = {
        "assetName": clean_name,
        "fbxPath": fbx_path,
        "unityAssetPath": f"Assets/_Game/Art/Models/{clean_name}.fbx",
        "sourceBlend": bpy.data.filepath or "(unsaved)",
        "blenderVersion": bpy.app.version_string,
        "exportedAtUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "hasArmature": bool(armatures),
        "clips": clips,
        "materials": all_mats,
        "triangleCount": total_tris,
        "worldBounds": validation["worldBounds"],
    }
    sync_path = os.path.join(out_dir, f"{clean_name}.sync.json")
    with open(sync_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    return {
        "exported": True,
        "fbxPath": fbx_path,
        "syncManifestPath": sync_path,
        "sizeBytes": os.path.getsize(fbx_path),
        "manifest": manifest,
        "validation": validation,
    }


COMMAND_DISPATCH = {
    "ping": cmd_ping,
    "list_project_assets": cmd_list_project_assets,
    "scene_info": cmd_scene_info,
    "query_object": cmd_query_object,
    "open_blend": cmd_open_blend,
    "save_blend": cmd_save_blend,
    "new_miscast_scene": cmd_new_miscast_scene,
    "execute_python": cmd_execute_python,
    "apply_sumi_palette": cmd_apply_sumi_palette,
    "setup_isometric_stage": cmd_setup_isometric_stage,
    "validate_assets": cmd_validate_assets,
    "render_preview": cmd_render_preview,
    "export_unity_fbx": cmd_export_unity_fbx,
}


def dispatch_command(method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    fn = COMMAND_DISPATCH.get(method)
    if fn is None:
        raise ValueError(
            f"Unknown Blender command '{method}'. Available: {sorted(COMMAND_DISPATCH.keys())}"
        )
    return fn(params or {})


def handle_rpc_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    req_id = payload.get("id")
    method = payload.get("method", "")
    params = payload.get("params") or {}
    try:
        res = dispatch_command(method, params)
        return {"id": req_id, "ok": True, "result": res}
    except Exception as exc:
        return {
            "id": req_id,
            "ok": False,
            "error": {
                "message": str(exc),
                "traceback": traceback.format_exc(),
            },
        }
