"""Shared tools for the anime characters: import the VRoid base, repaint its textures, toon shading, posing, renders."""
import json
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Anime")


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def srgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Paint:
    """A texture as a top-down array, addressed in a 1024-wide grid."""

    def __init__(self, img):
        w, h = img.size
        a = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(a)
        self.a = a.reshape(h, w, 4)[::-1].copy()
        self.k = w / 1024
        self.lum = self.a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)

    def box(self, x0, y0, x1, y1):
        k = self.k
        return slice(int(y0 * k), int(y1 * k)), slice(int(x0 * k), int(x1 * k))

    def close(self, x0, y0, x1, y1, r):
        """Remove dark lines thinner than 2r: brighten by a max filter, then shrink back."""
        s = self.box(x0, y0, x1, y1)
        p = self.lum[s]
        n = int(r * self.k)
        for f in (np.maximum, np.minimum):
            for axis in (0, 1):
                q = p.copy()
                for d in range(1, n + 1):
                    for sign in (1, -1):
                        m = np.roll(p, sign * d, axis)
                        q = f(q, m)
                p = q
        m = max(2, int(3 * self.k))
        self.lum[s][m:-m, m:-m] = p[m:-m, m:-m]

    def ramp(self, stops):
        """Map brightness to colours: stops = [(from, to, '#hex')], first entry is (None, None, darkest)."""
        out = np.broadcast_to(srgb(stops[0][2]), self.lum.shape + (3,)).copy()
        for a, b, c in stops[1:]:
            t = smooth(a, b, self.lum)[..., None]
            out = out * (1 - t) + srgb(c) * t
        self.a[..., :3] = out

    def image(self, name):
        h, w = self.a.shape[:2]
        img = bpy.data.images.new(name, w, h, alpha=True)
        img.pixels.foreach_set(self.a[::-1].ravel())
        img.update()
        img.pack()
        return img


class Nodes:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()

    def new(self, kind, *inputs, **props):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        for i, v in enumerate(inputs):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n

    def math(self, op, a, b=None, c=None):
        return self.new("Math", a, b, c, operation=op).outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        n = self.t.nodes.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", mode
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v if i == 0 or len(v) == 4 else (*v, 1)
        return n.outputs[2]

    def step(self, x, edge, soft):
        return self.new("MapRange", x, edge - soft, edge + soft, 0.0, 1.0, interpolation_type="SMOOTHSTEP").outputs[0]


def toon(name, color=None, image=None, shade=(0.62, 0.58, 0.74), edge=0.46, lit=False, alpha=False, extra=None, rim=0.0, gloss=0.0):
    """Two-tone material. `extra(nodes, colour, rest)` may recolour by the vertex position in the rest pose."""
    n = Nodes(name)
    rest = n.new("SeparateXYZ", n.new("Attribute", attribute_name="rest").outputs[1])
    a = None
    if image:
        tex = n.new("TexImage", image=image)
        col, a = tex.outputs[0], tex.outputs[1]
    else:
        col = n.new("RGB")
        col.outputs[0].default_value = (*lin(color), 1)
        col = col.outputs[0]
    k = None
    if extra:
        col, k = extra(n, col, rest)
    if not lit:
        diff = n.new("ShaderToRGB", n.new("BsdfDiffuse", (1, 1, 1, 1)).outputs[0]).outputs[0]
        s = n.step(diff, edge, 0.025)
        k = n.math("MINIMUM", s, k) if k is not None else s
    if k is not None:
        col = n.mix(k, n.mix(1.0, col, shade, "MULTIPLY"), col)
    if gloss:
        spec = n.new("ShaderToRGB", n.new("BsdfAnisotropic", (1, 1, 1, 1), 0.32).outputs[0]).outputs[0]
        col = n.mix(n.math("MULTIPLY", n.step(spec, 0.55, 0.05), gloss), col, (1, 1, 1), "SCREEN")
    if rim:
        f = n.new("LayerWeight", 0.35).outputs[1]
        up = n.new("SeparateXYZ", n.new("NewGeometry").outputs[1]).outputs[2]
        r = n.math("MULTIPLY", n.step(f, 0.62, 0.05), n.step(up, 0.15, 0.2))
        col = n.mix(n.math("MULTIPLY", r, rim), col, (0.75, 0.86, 1.0), "SCREEN")
    out = n.new("Emission", col).outputs[0]
    if alpha:
        out = n.new("MixShader", n.step(a, 0.5, 0.2), n.new("BsdfTransparent").outputs[0], out).outputs[0]
    n.new("OutputMaterial", out)
    return n.m


def outline_material(name, color):
    n = Nodes(name)
    n.new("OutputMaterial", n.new("Emission", (*lin(color), 1)).outputs[0])
    n.m.use_backface_culling = True
    return n.m


def tube(path, radii, up=(0, 0, 1), seg=16, closed=False, cap=True):
    """Loft an ellipse along a path; radii are (side, up) pairs."""
    path = [V(p) for p in path]
    n, vs, fs = len(path), [], []
    for i, p in enumerate(path):
        a = path[(i - 1) % n] if closed or i else p
        b = path[(i + 1) % n] if closed or i < n - 1 else p
        t = (b - a).normalized()
        side = t.cross(V(up)).normalized()
        u = side.cross(t)
        r = radii[i] if isinstance(radii, list) else radii
        r = r if isinstance(r, tuple) else (r, r)
        vs += [p + side * (math.cos(q) * r[0]) + u * (math.sin(q) * r[1]) for q in (2 * math.pi * k / seg for k in range(seg))]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        fs += [(i * seg + k, i * seg + (k + 1) % seg, j * seg + (k + 1) % seg, j * seg + k) for k in range(seg)]
    if cap and not closed:
        fs += [tuple(range(seg))[::-1], tuple((n - 1) * seg + k for k in range(seg))]
    return vs, fs


def box(center, size, bevel=0.2):
    """A block with cut corners, as a short loft along Y."""
    c, s = V(center), V(size) / 2
    b = min(s.x, s.z) * bevel
    ring = [(s.x - b, s.z), (s.x, s.z - b), (s.x, -s.z + b), (s.x - b, -s.z), (-s.x + b, -s.z), (-s.x, -s.z + b), (-s.x, s.z - b), (-s.x + b, s.z)]
    vs, fs = [], []
    for y, k in ((-s.y, 0.88), (-s.y + b, 1), (s.y - b, 1), (s.y, 0.88)):
        vs += [c + V((x * k, y, z * k)) for x, z in ring]
    for i in range(3):
        fs += [(i * 8 + k, i * 8 + (k + 1) % 8, i * 8 + 8 + (k + 1) % 8, i * 8 + 8 + k) for k in range(8)]
    return vs, fs + [tuple(range(8))[::-1], tuple(range(24, 32))]


def join(*parts):
    vs, fs = [], []
    for v, f in parts:
        fs += [tuple(i + len(vs) for i in q) for q in f]
        vs += v
    return vs, fs


def expressions(source):
    with open(source, "rb") as fh:
        head = fh.read(20)
        doc = json.loads(fh.read(int.from_bytes(head[12:16], "little")))
    return next(p["extras"]["targetNames"] for m in doc["meshes"] for p in m["primitives"] if p.get("targets"))


class Character:
    def __init__(self, source):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=source)
        self.scene = bpy.context.scene
        self.arm = next(o for o in self.scene.objects if o.type == "ARMATURE")
        self.parts, self.line = {}, {}
        self.head = 1.0
        turn = Matrix.Rotation(math.pi, 4, "Z")          # the base looks along +Y, the game kit along -Y
        self.arm.data.transform(turn)
        for o in list(self.scene.objects):
            if o.type != "MESH":
                continue
            if o.parent != self.arm and not o.find_armature():
                bpy.data.objects.remove(o)
                continue
            o.data.transform(turn, shape_keys=True)
            if o.data.shape_keys:                        # Blender drops the VRM expression names
                for k, name in zip(o.data.shape_keys.key_blocks[1:], expressions(source)):
                    k.name = name.split("Fcl_")[-1]
            self._split(o)
        self.tex = {i.name.split(".")[0]: i for i in bpy.data.images}

    def _split(self, o):
        """One object per material, welded, so each can have its own outline."""
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        if len(o.data.materials) > 1:
            before = set(self.scene.objects)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.separate(type="MATERIAL")
            bpy.ops.object.mode_set(mode="OBJECT")
            objs = [o] + [x for x in self.scene.objects if x not in before]
        else:
            objs = [o]
        for x in objs:
            key = x.data.materials[0].name.split("_")
            key = "Hair" if "HAIR" in key else key[3] if key[3] != "Face" or "SKIN" in key else key[3]
            x.name = x.data.name = key
            self.parts[key] = x

    def weld(self, key, quads=True):
        o = self.parts[key]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        if quads:
            bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=0.7, angle_shape_threshold=1.2, cmp_uvs=True)
        bm.to_mesh(o.data)
        bm.free()
        if "custom_normal" in o.data.attributes:
            o.data.attributes.remove(o.data.attributes["custom_normal"])
        o.data.shade_smooth()

    def edit(self, key, fn):
        o = self.parts[key]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        fn(bm)
        bm.to_mesh(o.data)
        bm.free()

    def surface(self, *keys):
        vs, fs = [], []
        for k in keys:
            me = self.parts[k].data
            fs += [tuple(i + len(vs) for i in p.vertices) for p in me.polygons]
            vs += [v.co.copy() for v in me.vertices]
        return BVHTree.FromPolygons(vs, fs)

    def add(self, key, geo, mat, weights, line=1.0, sub=1, flat=False):
        """New part. weights: a bone name, or a function from position to {bone: weight}."""
        me = bpy.data.meshes.new(key)
        me.from_pydata([tuple(v) for v in geo[0]], [], geo[1])
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        if not flat:
            me.shade_smooth()
        o = bpy.data.objects.new(key, me)
        self.scene.collection.objects.link(o)
        for v in me.vertices:
            for b, w in ({weights: 1.0} if isinstance(weights, str) else weights(v.co)).items():
                (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([v.index], w, "REPLACE")
        o.parent = self.arm
        o.modifiers.new("Armature", "ARMATURE").object = self.arm
        self.parts[key] = o
        self.paint(key, mat, line, sub)
        return o

    def like(self, key):
        """Weights copied from the nearest vertex of another part."""
        o = self.parts[key]
        names = {g.index: g.name for g in o.vertex_groups}
        near = KDTree(len(o.data.vertices))
        for v in o.data.vertices:
            near.insert(v.co, v.index)
        near.balance()
        return lambda co: {names[g.group]: g.weight for g in o.data.vertices[near.find(co)[1]].groups}

    def paint(self, key, mat, line=1.0, sub=0):
        o = self.parts[key]
        o.data.materials.clear()
        o.data.materials.append(mat)
        for p in o.data.polygons:
            p.material_index = 0
        a = o.data.attributes.get("rest") or o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", np.array([v.co for v in o.data.vertices], np.float32).ravel())
        if sub:
            m = o.modifiers.new("Smooth", "SUBSURF")
            m.levels = m.render_levels = sub
            bpy.context.view_layer.objects.active = o
            with bpy.context.temp_override(object=o):
                bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
        self.line[key] = line

    def outlines(self, color="#17121C", width=0.0021):
        ink = outline_material("Ink", color)
        for k, w in self.line.items():
            if not w:
                continue
            o = self.parts[k]
            o.data.materials.append(ink)
            m = o.modifiers.new("Ink", "SOLIDIFY")
            m.thickness, m.offset = width * w, 1.0
            m.use_flip_normals, m.use_rim, m.material_offset = True, False, 1

    def pose(self, turns, move=None):
        """turns: {bone: [(axis, degrees), ...]} with axes as seen in the T pose."""
        for pb in self.arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = Quaternion()
            pb.location = (0, 0, 0)
        self.arm.pose.bones["J_Bip_C_Head"].scale = (self.head,) * 3
        for name, steps in turns.items():
            q = Quaternion()
            for axis, deg in steps:
                q = Quaternion({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis], math.radians(deg)) @ q
            pb = self.arm.pose.bones[name]
            r = pb.bone.matrix_local.to_quaternion()
            pb.rotation_quaternion = r.inverted() @ q @ r
        if move:
            pb = self.arm.pose.bones["J_Bip_C_Hips"]
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ V(move)
        bpy.context.view_layer.update()

    def ground(self, lift=0.0):
        """Drop or raise the hips so the lowest sole touches the floor (plus lift)."""
        low = 9.0
        for side, x in (("L", 0.05), ("R", -0.05)):
            for bone, y in (("Foot", 0.085), ("Foot", -0.09), ("ToeBase", -0.165)):
                pb = self.arm.pose.bones[f"J_Bip_{side}_{bone}"]
                low = min(low, (pb.matrix @ pb.bone.matrix_local.inverted() @ V((x, y, 0))).z)
        pb = self.arm.pose.bones["J_Bip_C_Hips"]
        pb.location += pb.bone.matrix_local.to_3x3().inverted() @ V((0, 0, lift - low))
        bpy.context.view_layer.update()

    def clip(self, name, keys):
        """keys: {frame: (turns, sideways/forward move, lift off the floor)}. Fast poses need their own keys."""
        ad = self.arm.animation_data or self.arm.animation_data_create()
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        last = {}
        for frame in sorted(keys):
            turns, move, lift = keys[frame]
            ad.action = None
            self.pose(turns, move)
            self.ground(lift)
            ad.action = act
            for pb in self.arm.pose.bones:
                q = pb.rotation_quaternion.copy()
                if pb.name in last and last[pb.name].dot(q) < 0:
                    q.negate()
                last[pb.name] = pb.rotation_quaternion = q
                pb.keyframe_insert("rotation_quaternion", frame=frame)
            self.arm.pose.bones["J_Bip_C_Hips"].keyframe_insert("location", frame=frame)
        ad.action = None

    def studio(self, background="#2A2F3A"):
        s = self.scene
        s.render.engine = "BLENDER_EEVEE"
        s.eevee.taa_render_samples = 48
        s.view_settings.view_transform = "Standard"
        w = bpy.data.worlds.new("Studio")
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
        s.world = w
        s.render.film_transparent = True
        s.render.image_settings.color_mode = "RGBA"
        sun = bpy.data.lights.new("Key", "SUN")
        sun.energy, sun.use_shadow = math.pi, False
        self.sun = bpy.data.objects.new("Key", sun)
        s.collection.objects.link(self.sun)
        self.sun.rotation_euler = V((0.55, 0.75, -0.75)).to_track_quat("-Z", "Y").to_euler()
        cam = bpy.data.cameras.new("Cam")
        cam.type = "ORTHO"
        self.cam = bpy.data.objects.new("Cam", cam)
        s.collection.objects.link(self.cam)
        s.camera = self.cam

    def shot(self, path, target, scale, yaw=0, pitch=0, size=(700, 1000)):
        a, p = math.radians(yaw), math.radians(pitch)
        d = V((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)))
        self.cam.location = V(target) + d * 6
        self.cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        self.cam.data.ortho_scale = scale
        self.scene.render.resolution_x, self.scene.render.resolution_y = size
        self.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
