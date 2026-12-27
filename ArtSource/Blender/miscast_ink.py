"""
Hades-inspired pen-and-ink look: run any build_*.py with `-- --hades`. Rules are in docs/ART_STYLE.md.

Nothing is lit in real time. Light, occlusion and flat planes are measured once in the rest pose and
stored on the mesh, then a material cuts them into four hard tones: black, shadow, base, highlight.
  Lit   light on the simplified planes      Occ   occlusion
  Rest / Flow   texture coordinates, see miscast_hd.py
"""

import math
import os

import bpy
import numpy as np
from mathutils import Vector as V, noise

import miscast_blender_core as core
import miscast_hd as hd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Hades")
LIGHT = V((-0.46, -0.42, 0.78)).normalized()       # painted light: above, front, character's right
BLACK = (0.0045, 0.0042, 0.0075)
RIM = {"Hero_Miscast": "#FFC58A", "NPC_Merchant": "#9FE6EA", "Boss_Titania": "#8CF5C0", "Enemy_BlightedSentinel": "#C9F27A",
       "MidBoss_ElderSentinel": "#FFB45E", "Enemy_Rootcrawler": "#C9F27A", "Enemy_SporeSpitter": "#C9F27A"}


def planes(co, nrm, size, seed=1):
    """Cluster a surface into flat facets. Returns (facet normal, facet-flattened position) per vertex."""
    n = len(co)
    k = int(np.clip(np.ptp(co, axis=0).prod() ** (1 / 3) / size, 1, 14) ** 2 * 1.6 + 6)
    feat = np.concatenate([nrm, co / (size * 1.9)], axis=1).astype(np.float32)
    rng = np.random.default_rng(seed)
    c = feat[rng.choice(n, min(k, n), replace=False)]
    for _ in range(14):
        d = (feat ** 2).sum(1)[:, None] - 2 * feat @ c.T + (c ** 2).sum(1)[None]
        lab = d.argmin(1)
        cnt = np.bincount(lab, minlength=len(c)).astype(np.float32)
        new = np.stack([np.bincount(lab, weights=feat[:, j], minlength=len(c)) for j in range(6)], 1) / np.maximum(cnt, 1)[:, None]
        c = np.where(cnt[:, None] > 0, new, c).astype(np.float32)
    d = (feat ** 2).sum(1)[:, None] - 2 * feat @ c.T + (c ** 2).sum(1)[None]
    w = np.exp(-(d - d.min(1, keepdims=True)) / 0.035)
    w /= w.sum(1, keepdims=True)
    pn = c[:, :3] / np.maximum(np.linalg.norm(c[:, :3], axis=1, keepdims=True), 1e-6)
    pc = c[:, 3:] * size * 1.9
    off = ((pc[None] - co[:, None]) * pn[None]).sum(2) if n * len(c) < 6e6 else np.stack([((p - co) * q).sum(1) for p, q in zip(pc, pn)], 1)
    fn = w @ pn
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-6)
    move = ((w * off)[:, :, None] * pn[None]).sum(1) if n * len(c) < 3e6 else np.stack([(w * off * pn[None, :, a]).sum(1) for a in range(3)], 1)
    lim = size * 0.10
    ln = np.linalg.norm(move, axis=1, keepdims=True)
    return fn, co + move * np.minimum(1, lim / np.maximum(ln, 1e-9)) * 0.75


def shade_tone(c, k, sat=1.0, mul=(1, 1, 1)):
    return tuple(max(0.0, min(1.0, a * b)) for a, b in zip(hd.tone(c, k, sat), mul))


def material(name, color, glow=0.0, metallic=0.0, rough=0.85, scale=1.0, rim="#D8E6F0"):
    m = bpy.data.materials.new(name)
    fam = hd.family(name)
    m["family"] = fam
    lin = core.srgb_hex_to_linear(color)
    m.diffuse_color = lin
    m.use_backface_culling = True
    C = tuple(lin[:3])
    nt = m.node_tree
    nt.nodes.clear()
    t = hd.T(nt)
    out = t.new("ShaderNodeOutputMaterial")
    em = t.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0])
    k = 1.0 / scale
    F = t.attr("Flow").outputs["Vector"]
    R = t.attr("Rest").outputs["Vector"]
    facing = t.new("ShaderNodeLayerWeight").outputs["Facing"]

    def cutv(x, at, soft=0.010):
        return t.fit(x, t.sub(at, soft) if isinstance(at, bpy.types.NodeSocket) else at - soft, t.add(at, soft) if isinstance(at, bpy.types.NodeSocket) else at + soft)

    if fam == "glow":                                   # white-hot centre, saturated edge
        hot = shade_tone(C, 1.0, 0.45, (1.3, 1.3, 1.3))
        col = t.mix(cutv(facing, 0.34), tuple(min(1, x * 0.4 + 0.62) for x in hot), shade_tone(C, 1.15, 1.25))
        col = t.mix(cutv(facing, 0.68), col, shade_tone(C, 0.55, 1.35))
        nt.links.new(col, em.inputs[0])
        em.inputs[1].default_value = 1.0
        return m

    lit, occ = t.attr("Lit").outputs["Fac"], t.attr("Occ").outputs["Fac"]
    tint = t.attr("Paint").outputs["Color"]
    # Brush feathering: strokes run along the form and break the edge between tones.
    streak = t.sub(t.noise(F, (62 * k, 62 * k, 8 * k), 2, 0.5), 0.5)
    wob = t.sub(t.noise(R, 11 * k, 2, 0.5), 0.5)
    v = t.add(t.sub(lit, t.mul(occ, 0.75)), t.add(t.mul(streak, 0.55), t.mul(wob, 0.34)))

    dark = 0.42
    hi_k, hi_at, sh_at, bl_at = 1.65, 0.86, 0.42, 0.06
    if fam in ("steel", "gold"):
        hi_k, hi_at, sh_at, bl_at, dark = 2.6, 0.66, 0.34, 0.02, 0.30
    elif fam in ("skin", "porcelain", "marble", "ceramic", "ashskin", "paper", "eye"):
        hi_k, hi_at, dark = 1.35, 0.74, 0.40
        bl_at = -0.16 if fam == "porcelain" else -0.02
    elif fam in ("hair", "bark", "rubber", "leather"):
        hi_k, hi_at, sh_at, bl_at = 2.3, 0.78, 0.34, 0.0
    elif fam in ("wood", "canvas"):
        bl_at = -0.08
    base = shade_tone(C, 1.08, 1.02)
    shadow = shade_tone(C, dark, 0.98, (0.86, 0.80, 1.20))
    high = shade_tone(C, hi_k, 1.02, (1.08, 1.02, 0.90))
    if fam == "hair":
        high = tuple(min(1, x + a) for x, a in zip(high, (0.022, 0.030, 0.060)))

    ink, spark = 0.0, 0.0                                # extra black and highlight strokes per material
    if fam in ("knit", "canvas", "denim", "petal"):
        # Long tapered pen strokes that follow the form, only where the cloth turns away from the light.
        x, y, z = t.xyz(F)
        s = (40, 4.0) if fam == "petal" else (30, 5.5)
        comb = t.new("ShaderNodeCombineXYZ")
        for i, c in enumerate((t.add(x, t.mul(z, 0.0 if fam == "petal" else 0.30)), y, z)):
            nt.links.new(c, comb.inputs[i])
        sheared = comb.outputs[0]
        ink = t.mul(cutv(t.noise(sheared, (s[0] * k, s[0] * k, s[1] * k), 1, 0.4), 0.675), t.sub(1.0, cutv(v, 0.62)))
    elif fam in ("bark", "wood", "lacquer"):
        s = (30, 30, 4.2) if fam == "bark" else (30, 30, 2.0)
        ink = cutv(t.vein(F, tuple(x * k for x in s), 0.075 if fam == "bark" else 0.040, 2, 0.6), 0.5)
        spark = t.mul(cutv(t.noise(F, (70 * k, 70 * k, 5 * k), 1), 0.64), cutv(v, 0.42))
    elif fam in ("marble", "stone", "roof", "porcelain", "ashskin"):
        s = {"porcelain": 11, "ashskin": 11}.get(fam, 5.0)
        ink = t.mul(cutv(t.vein(R, s * k, 0.012, 1, 0.25), 0.5), cutv(t.noise(R, 5.2 * k, 1), 0.56))   # a few clean cracks
        spark = t.mul(cutv(t.noise(R, 26 * k, 2), 0.70), cutv(v, 0.5))
    elif fam == "hair":
        spark = t.mul(cutv(t.noise(F, (120 * k, 120 * k, 6 * k), 1), 0.60), cutv(v, 0.62))
    elif fam in ("steel", "gold"):
        spark = t.mul(cutv(t.noise(F, (30 * k, 30 * k, 4 * k), 1), 0.66), cutv(v, 0.44))
    elif fam == "leather":
        ink = t.mul(cutv(t.vein(F, (22 * k, 22 * k, 30 * k), 0.022, 1, 0.8), 0.5), cutv(t.noise(R, 9 * k, 1), 0.54))
    elif fam == "wing":
        ink = cutv(t.vein(F, (44 * k, 44 * k, 2.2 * k), 0.036, 1, 0.2), 0.5)
    elif fam in ("leaf", "fungus"):
        ink = cutv(t.vein(F, (32 * k, 32 * k, 5 * k), 0.034, 1, 0.4), 0.5)
        if fam == "fungus":
            spark, ink = cutv(t.fit(t.voro(R, 34 * k), 0.36, 0.30), 0.5), 0.0
    elif fam == "moss":
        ink = cutv(t.noise(R, 85 * k, 1), 0.62)
        spark = cutv(t.noise(R, 70 * k, 1), 0.66)
    elif fam == "rope":
        ang = t.mul(t.m("ARCTAN2", t.xyz(F)[1], t.xyz(F)[0]), 1 / (2 * math.pi))
        ink = cutv(t.abs(t.m("SINE", t.mul(t.add(t.mul(ang, 2), t.mul(t.xyz(F)[2], 24 * k)), math.pi))), 0.26)
        ink = t.sub(1.0, ink)

    if fam == "ink":
        col = t.mix(cutv(v, 0.80), BLACK, (0.035, 0.037, 0.055))
    elif fam in ("eye", "lens"):
        col = t.mix(cutv(v, 0.05), shadow, tuple(min(1, x * 1.05) for x in C))
    else:
        col = t.mix(cutv(v, sh_at), shadow, base)
        col = t.mix(cutv(v, hi_at), col, high)
        if not isinstance(spark, float):
            col = t.mix(spark, col, high)
        col = t.mix(1.0, col, tint, "MULTIPLY")
        if not isinstance(ink, float):
            col = t.mix(ink, col, BLACK)
        col = t.mix(cutv(v, bl_at), BLACK, col)
        # One hard light line on the right edge of the silhouette, also across black areas.
        nv = t.new("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="CAMERA")
        nt.links.new(t.new("ShaderNodeNewGeometry").outputs["Normal"], nv.inputs[0])
        x, y, _z = t.xyz(nv.outputs[0])
        side = cutv(t.add(t.mul(x, 0.90), t.mul(y, 0.42)), 0.62, 0.02)
        edge = t.mul(t.mul(cutv(facing, 0.66, 0.02), side), cutv(t.noise(R, 7 * k, 1), 0.40, 0.03))
        rc = core.srgb_hex_to_linear(rim)[:3]
        col = t.mix(edge, col, tuple(0.35 * a + 0.65 * r for a, r in zip(high, rc)))
    nt.links.new(col, em.inputs[0])
    return m


def ink_hull(ob, scale):
    """Uneven black contour that stays in the .blend, heavier underneath."""
    me = ob.data
    slot = len(me.materials)
    ink = bpy.data.materials.get("Mat_InkContour")
    if ink is None:
        ink = bpy.data.materials.new("Mat_InkContour")
        ink.use_backface_culling = True
        ink.diffuse_color = (*BLACK, 1)
        nt = ink.node_tree
        nt.nodes.clear()
        e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        e.inputs[0].default_value = (*BLACK, 1)
        nt.links.new(e.outputs[0], o.inputs[0])
    me.materials.append(ink)
    vg = ob.vertex_groups.new(name="InkWidth")
    line = me.attributes.get("Line")                     # anime models carry an even, per-part width
    bins = {}
    for v in me.vertices:
        if line:
            bins.setdefault(round(0.62 * line.data[v.index].value, 2), []).append(v.index)
            continue
        w = 0.62 + 0.55 * noise.noise(v.co * 6 / scale) - 0.26 * v.normal.z
        bins.setdefault(round(max(0.22, min(1.0, w)), 1), []).append(v.index)
    for w, idx in bins.items():
        vg.add(idx, w, "REPLACE")
    s = ob.modifiers.new("InkContour", "SOLIDIFY")
    s.thickness = 0.0105 * scale
    s.offset, s.use_flip_normals, s.use_rim, s.material_offset = 1.0, True, False, slot
    s.vertex_group = "InkWidth"


STRIKE = {"Hero_Slash": (1,), "Titania_VineSweep": (0,), "Titania_SporeBarrage": (1, 3, 5), "Titania_Phase2Roar": (2,), "BlightedSentinel_Slam": (0,),
          "ElderSentinel_Slam": (0,), "ElderSentinel_RootWave": (2,), "Rootcrawler_Attack": (0,), "SporeSpitter_Shoot": (0,)}   # which key-to-key move lands the hit


def timing(act, name):
    """Pose-to-pose timing: fast into the wind-up, hang, snap to the hit, overshoot, settle."""
    hits = STRIKE.get(name, ())
    for la in act.layers:
        for st in la.strips:
            for bag in st.channelbags:
                for fc in bag.fcurves:
                    for i, kp in enumerate(fc.keyframe_points):
                        if "Smear" in fc.data_path:
                            kp.interpolation = "CONSTANT"
                        elif i in hits:
                            kp.interpolation, kp.easing = "EXPO", "EASE_IN"
                        elif i - 1 in hits and "scale" not in fc.data_path:
                            kp.interpolation, kp.easing = "BACK", "EASE_OUT"
                        elif (hits and i < hits[0]) or "Telegraph" in name:
                            kp.interpolation, kp.easing = "CUBIC", "EASE_OUT"
                        elif "Death" in name:
                            kp.interpolation, kp.easing = "QUAD", "EASE_IN"


def finish(model, poses, hide, wide):
    model._place(True)
    os.makedirs(OUT, exist_ok=True)
    sc = bpy.context.scene
    for o in model.objects:
        if o.type == "MESH":
            ink_hull(o, model.scale)
        if o.name in hide:
            o.location = (0.9, 0, 0.23)
            o.hide_render = True
    meshes = [o for o in model.objects if o.type == "MESH" and o.name not in hide]
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 24
    sc.view_settings.view_transform = "Standard"
    sc.render.film_transparent = True
    w = bpy.data.worlds.new("Dungeon")
    sc.world = w
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.010, 0.012, 0.020, 1)
    cam = bpy.data.objects.new("Studio_Camera", bpy.data.cameras.new("Studio_Camera"))
    cam.data.lens = 85
    sc.collection.objects.link(cam)
    sc.camera = cam
    big = (1280, 900) if wide else (1000, 1280)
    if model.arm:
        c0, f0 = poses[0][:2]
        height = max(v.z for v in (V(b) for o in meshes for b in o.bound_box))
        shots = [dict(clip=c0, frame=f0, yaw=-30, pitch=12), dict(clip=c0, frame=f0, yaw=-45, pitch=38),
                 dict(clip=c0, frame=f0, yaw=-26, pitch=4, focus=("Head", height * 0.24))]
        for p in poses[1:]:
            if p[0] != c0 and len(shots) < 5 and p[0] not in [s["clip"] for s in shots]:
                p = (p + (-45, 30))[:4] if len(p) == 2 else p
                shots.append(dict(clip=p[0], frame=p[1], yaw=p[2], pitch=p[3]))
        model.arm.animation_data.action = bpy.data.actions[c0]
        sc.frame_set(f0)
    else:
        shots = [dict(yaw=-28, pitch=18)] + [dict(yaw=-32, pitch=20, only=[o.name]) for o in sorted(meshes, key=lambda o: -max(o.dimensions))[-4:]]
    hd._aim(cam, hd._bounds(meshes)[2], shots[0]["yaw"], shots[0]["pitch"], big[0] / big[1])
    sc.render.resolution_x, sc.render.resolution_y = big
    for scr in bpy.data.screens:
        for a in scr.areas:
            if a.type == "VIEW_3D":
                a.spaces.active.shading.type = "MATERIAL"
                a.spaces.active.region_3d.view_perspective = "CAMERA"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, model.name + ".blend"), compress=True)

    class Rig:                                           # the shared renderer turns a light rig; there is none here
        rotation_euler = None
    hd.render(model, cam, Rig, shots, os.path.join(OUT, model.name + ".png"), big, hide, backdrop=backdrop)
    print("[kit] DONE HADES", model.name)


def backdrop(a):
    """Put a transparent tile on a dark painted ground with one pool of light."""
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = x / w * 2 - 1, y / h * 2 - 1
    glow = np.clip(1 - np.sqrt((x / 1.15) ** 2 + ((y + 0.05) / 1.25) ** 2), 0, 1)
    pool = np.clip(1 - np.sqrt((x / 0.85) ** 2 + ((y + 0.86) / 0.24) ** 2), 0, 1)
    glow, pool = glow ** 1.5, np.clip(pool * 6, 0, 1) * 0.55
    bg = np.array((0.050, 0.050, 0.075)) + glow[..., None] * np.array((0.085, 0.135, 0.150)) + pool[..., None] * np.array((0.10, 0.13, 0.12))
    al = a[..., 3:4]
    out = np.ones_like(a)
    out[..., :3] = a[..., :3] * al + bg * (1 - al)
    return out
