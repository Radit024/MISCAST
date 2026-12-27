"""
High-detail look for the MISCAST models: run any build_*.py with `-- --hd`.

Every flat colour becomes a procedural PBR material (knit, denim, leather, bark, veined marble, ...).
Two point attributes drive the textures, so they stay glued to the surface while it animates:
  Rest  position in the rest pose, metres
  Flow  straightened coordinates (x, y across the shape, z along it) and, in alpha, the mean radius
Output goes to ArtSource/Blender/HD. The game FBX files are never touched in this mode.
"""

import math
import os
import re

import bpy
from mathutils import Matrix, Vector as V, noise

import miscast_blender_core as core

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "HD")
STITCH = 0.0105 * 0.78          # height of one knit stitch, metres

# First match on the material name wins.
FAMILIES = [
    ("glow", r"Glow|SporeDim|Core$|BlightHeart|Rune|Spark|SporeAccent"),
    ("steam", r"Steam"),
    ("lens", r"Lens"),
    ("eye", r"Sclera"),
    ("ink", r"Ink|Hollow|GlassesFrame"),
    ("hair", r"Hair"),
    ("skin", r"_Skin"),
    ("ashskin", r"AshBark"),
    ("knit", r"Hero_Maroon|NavySleeves|Scarf"),
    ("denim", r"Jeans|Trousers"),
    ("leather", r"Boots|Leather|Grip|CameraBody"),
    ("rubber", r"Sole"),
    ("steel", r"Steel|Silver|Iron"),
    ("gold", r"Gold|Brass"),
    ("porcelain", r"Porcelain"),
    ("ceramic", r"Ceramic"),
    ("coffee", r"Item_Coffee"),
    ("marble", r"Marble"),
    ("moss", r"Moss"),
    ("wing", r"MothWing"),
    ("petal", r"WiltedMaroon|WitheredSage|FadedPetal"),
    ("leaf", r"Flytrap(Green|Throat)"),
    ("horn", r"Fang|Claw"),
    ("fungus", r"Fungus"),
    ("rope", r"Rope"),
    ("paper", r"Paper|Parchment"),
    ("bark", r"Bark|Vine|PaleWood|Root$"),
    ("lacquer", r"ShrineWood|Seal"),
    ("wood", r"Wood|Timber|Haft"),
    ("roof", r"Roof"),
    ("stone", r"Stone|Whetstone"),
    ("canvas", r""),
]


def family(name):
    return next(f for f, rx in FAMILIES if re.search(rx, name))


def displace(fam, w, co, scale):
    """Real relief in metres along the normal, for materials rough enough to change the outline."""
    r = w[3] if w[3] > 0 else 0.05
    if fam == "bark":
        p = V((w[0] * 26, w[1] * 26, w[2] * 3.4)) / scale
        ridge = 1 - abs(noise.noise(p)) * 2.4
        knot = noise.noise(V(w[:3]) * 9 / scale + V((4, 1, 7)))
        return (ridge * 0.006 + knot * 0.005) * scale * min(1.0, r / (0.055 * scale))
    if fam in ("knit", "denim", "canvas") and r > 0.045 * scale and w[3] > 0:
        p = V((w[0] * 7, w[1] * 7, w[2] * 19)) / scale
        pull = 1 - abs(noise.noise(p + V((2, 5, 0)))) * 3.2          # soft drag lines around the limb
        return pull * (0.0055 if fam == "knit" else 0.0030) * scale
    if fam == "moss":
        p = V(co) / scale
        return (noise.noise(p * 38) * 0.010 + noise.noise(p * 95) * 0.006) * scale
    return 0.0


# ---------------------------------------------------------- node helpers

class T:
    """Tiny expression layer over a node tree. Values are sockets or numbers."""

    def __init__(self, nt):
        self.nt = nt

    def new(self, kind, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, (tuple, list, V)) and len(sock.default_value) == 4 and len(v) == 3:
            sock.default_value = (*v, 1)
        else:
            sock.default_value = v

    def m(self, op, a, b=None, c=None):
        n = self.new("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(n.inputs[i], v)
        return n.outputs[0]

    def add(self, a, b): return self.m("ADD", a, b)
    def sub(self, a, b): return self.m("SUBTRACT", a, b)
    def mul(self, a, b): return self.m("MULTIPLY", a, b)
    def abs(self, a): return self.m("ABSOLUTE", a)

    def attr(self, name):
        return self.new("ShaderNodeAttribute", attribute_name=name)

    def vec(self, v, s):
        n = self.new("ShaderNodeVectorMath", operation="MULTIPLY")
        self.put(n.inputs[0], v)
        n.inputs[1].default_value = (s, s, s) if isinstance(s, (int, float)) else s
        return n.outputs[0]

    def xyz(self, v):
        n = self.new("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], v)
        return n.outputs

    def noise(self, v, s=1.0, detail=4, rough=0.55, dist=0.0):
        n = self.new("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], self.vec(v, s))
        n.inputs["Scale"].default_value = 1.0
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = dist
        return n.outputs[0]

    def voro(self, v, s, feature="F1"):
        n = self.new("ShaderNodeTexVoronoi", feature=feature)
        self.put(n.inputs["Vector"], self.vec(v, s))
        n.inputs["Scale"].default_value = 1.0
        return n.outputs["Distance"]

    def fit(self, x, a, b, c=0.0, d=1.0):
        n = self.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for i, v in enumerate((x, a, b, c, d)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        n = self.new("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def shade(self, col, k):
        """Colour times a scalar."""
        c = self.new("ShaderNodeCombineXYZ")
        for i in range(3):
            self.put(c.inputs[i], k)
        return self.mix(1.0, col, c.outputs[0], "MULTIPLY")

    def vein(self, v, s, width, detail=3, dist=0.6):
        """Thin lines where a noise field crosses its middle; 1 on the line."""
        return self.fit(self.abs(self.sub(self.noise(v, s, detail, 0.55, dist), 0.5)), 0.0, width, 1.0, 0.0)


def tone(c, k, sat=1.0):
    g = sum(c[:3]) / 3
    return tuple(max(0.0, min(1.0, (g + (x - g) * sat) * k)) for x in c[:3])


# -------------------------------------------------------------- materials

def material(name, color, glow=0.0, metallic=0.0, rough=0.85, scale=1.0):
    m = bpy.data.materials.new(name)
    fam = family(name)
    m["family"] = fam
    C = core.srgb_hex_to_linear(color)
    m.diffuse_color = C
    C = tuple(C[:3])
    nt = m.node_tree
    t = T(nt)
    bs = nt.nodes["Principled BSDF"]
    k = 1.0 / scale
    fl = t.attr("Flow")
    F, rm = fl.outputs["Vector"], fl.outputs["Alpha"]
    R = t.attr("Rest").outputs["Vector"]
    paint = t.attr("Paint").outputs["Color"]
    fx, fy, fs = t.xyz(F)
    height, amp, metal, extra = 0.5, 0.0, 0.0, {}
    occ = t.fit(t.xyz(paint)[0], 0.30, 0.80, 1.0, 0.0)       # 1 inside creases
    blot = t.noise(R, 6 * k, 5, 0.6)

    def across(cell):
        """Whole columns around a tube, plain width on flat shapes."""
        n = t.m("ROUND", t.mul(rm, 2 * math.pi / cell))
        ang = t.mul(t.m("ARCTAN2", fy, fx), 1 / (2 * math.pi))
        flat = t.m("LESS_THAN", rm, 0.0005)
        return t.add(t.mul(t.mul(ang, n), t.sub(1, flat)), t.mul(t.mul(t.add(fx, fy), 1 / cell), flat))

    if fam == "glow":
        n = t.noise(R, 40 * k, 4)
        hot = t.mix(t.fit(n, 0.35, 0.7), tone(C, 0.8, 1.5), tone(C, 1.15, 1.15))
        t.put(bs.inputs["Emission Color"], hot)
        t.put(bs.inputs["Emission Strength"], t.fit(n, 0.25, 0.75, 0.5 + glow * 0.16, 0.8 + glow * 0.34))
        t.put(bs.inputs["Base Color"], C)
        bs.inputs["Roughness"].default_value = 0.4
        return m
    if fam == "steam":
        t.put(bs.inputs["Base Color"], C)
        bs.inputs["Alpha"].default_value = 0.35
        bs.inputs["Roughness"].default_value = 1.0
        return m

    col, rgh = C, rough
    if fam == "knit":
        cell = 0.0105
        u = across(cell)
        fu = t.abs(t.sub(t.m("FRACT", u), 0.5))
        leg = t.sub(1.0, t.m("POWER", t.mul(t.abs(t.sub(fu, 0.25)), 4.0), 2.0))
        v = t.add(t.mul(fs, 1 / STITCH), t.mul(fu, 1.5))
        seg = t.abs(t.m("SINE", t.mul(v, math.pi)))
        h = t.mul(leg, t.add(0.35, t.mul(seg, 0.65)))
        fuzz = t.noise(R, 420, 3, 0.7)
        height, amp = t.add(h, t.mul(fuzz, 0.25)), 0.0032
        col = t.shade(t.mix(t.fit(blot, 0.3, 0.7), tone(C, 0.86), tone(C, 1.18, 1.05)), t.add(0.50, t.mul(h, 0.75)))
        col = t.mix(t.mul(t.fit(fuzz, 0.55, 0.8), 0.10), col, tone(C, 2.0, 0.8))
        rgh, extra = 0.92, {"Sheen Weight": 0.10, "Sheen Roughness": 0.5}
    elif fam in ("denim", "canvas"):
        cell = 0.0046
        u, v = across(cell), t.mul(fs, 1 / cell)
        if fam == "denim":
            w = t.add(t.mul(t.m("SINE", t.mul(t.add(u, v), 2 * math.pi)), 0.5), 0.5)
        else:
            w = t.add(t.mul(t.mul(t.m("SINE", t.mul(u, 2 * math.pi)), t.m("SINE", t.mul(v, 2 * math.pi))), 0.5), 0.5)
        yarn = t.noise(F, (300, 300, 60), 3, 0.6)
        crease = t.noise(F, (14 * k, 14 * k, 34 * k), 4, 0.6, 0.8)
        height, amp = t.add(t.add(t.mul(w, 0.22), t.mul(yarn, 0.15)), t.mul(crease, 0.9)), 0.0052 * scale
        worn = t.mul(t.fit(blot, 0.45, 0.72), t.fit(crease, 0.42, 0.68))
        col = t.shade(t.mix(t.mul(worn, 0.55 if fam == "denim" else 0.35), tone(C, 0.95), tone(C, 2.1, 0.8)), t.add(0.68, t.mul(w, 0.5)))
        col = t.mix(t.mul(t.fit(yarn, 0.56, 0.74), 0.30), col, tone(C, 2.3, 0.7))
        rgh, extra = 0.88, {"Sheen Weight": 0.04}
    elif fam == "leather":
        cr = t.voro(R, 170 * k, "DISTANCE_TO_EDGE")
        pore = t.fit(cr, 0.0, 0.16)
        wr = t.noise(R, (30 * k, 30 * k, 60 * k), 5, 0.65, 1.2)
        height, amp = t.add(t.mul(pore, 0.35), wr), (0.0009 if "Camera" in name else 0.0030) * scale
        scuff = t.mul(t.fit(t.noise(R, 22 * k, 7, 0.75), 0.54, 0.70), t.sub(1, occ))
        col = t.mix(t.mul(scuff, 0.55), t.shade(t.mix(blot, tone(C, 0.75), tone(C, 1.35)), t.add(0.72, t.mul(pore, 0.32))), tone(C, 2.6, 0.75))
        rgh, extra = t.fit(wr, 0.3, 0.7, 0.38, 0.62), {"Coat Weight": 0.12, "Coat Roughness": 0.35}
    elif fam == "rubber":
        height, amp = t.noise(R, 90, 5), 0.002
        col = t.mix(t.fit(blot, 0.4, 0.7), C, tone((0.11, 0.085, 0.06), 1.0))
        rgh = 0.9
    elif fam == "hair":
        strand = t.noise(F, (330 * k, 330 * k, 7 * k), 4, 0.65)
        lock = t.noise(F, (70 * k, 70 * k, 4 * k), 3)
        height, amp = t.add(strand, t.mul(lock, 1.2)), 0.0045 * scale
        col = t.mix(t.fit(strand, 0.30, 0.72), tone(C, 0.45), tone(C, 2.3, 1.05))
        col = t.mix(t.mul(t.fit(lock, 0.5, 0.75), 0.35), col, tone(C, 3.0))
        rgh, extra = 0.42, {"Anisotropic": 0.6, "Specular IOR Level": 0.45}
    elif fam == "skin":
        pore = t.noise(R, 520, 3, 0.7)
        height, amp = t.add(pore, t.mul(t.noise(R, 60, 4), 0.6)), 0.0007
        x, y, z = t.xyz(R)
        warm = t.fit(t.noise(R, 16, 4), 0.42, 0.66)
        col = t.mix(t.mul(warm, 0.35), tone(C, 1.0, 1.05), (C[0] * 0.98, C[1] * 0.60, C[2] * 0.52))
        col = t.mix(t.mul(t.fit(t.voro(R, 240), 0.10, 0.02), 0.25), col, tone(C, 0.5))
        rgh = t.fit(pore, 0.3, 0.7, 0.42, 0.58)
        extra = {"Subsurface Weight": 0.16, "Subsurface Radius": (0.02, 0.008, 0.004), "Subsurface Scale": 0.6}
    elif fam == "ashskin":
        grain = t.noise(F, (55 * k, 55 * k, 9 * k), 6, 0.6, 0.5)
        crk = t.vein(F, (20 * k, 20 * k, 7 * k), 0.030)
        height, amp = t.sub(grain, t.mul(crk, 0.8)), 0.0040 * scale
        col = t.mix(t.fit(grain, 0.3, 0.7), tone(C, 0.72), tone(C, 1.25, 0.9))
        col = t.mix(t.mul(crk, 0.65), col, tone(C, 0.22))
        rgh = 0.62
        extra = {"Subsurface Weight": 0.06, "Subsurface Radius": (0.02, 0.012, 0.008), "Subsurface Scale": 0.5}
    elif fam in ("steel", "gold"):
        brush = t.noise(F, (420, 420, 9), 3, 0.6)
        dent = t.noise(R, 34 * k, 4)
        scr = t.vein(R, (70 * k, 70 * k, 14 * k), 0.012, 2, 0.2)
        height, amp = t.add(t.add(t.mul(brush, 0.10), dent), t.mul(scr, -0.25)), (0.0006 if "Camera" in name else 0.0022) * scale
        tarn = t.m("MAXIMUM", t.mul(t.fit(t.noise(R, 26 * k, 8, 0.72), 0.52, 0.72), 0.75), occ)
        dark = (0.050, 0.060, 0.046) if fam == "gold" else (0.055, 0.050, 0.048)
        light = tone(C, 1.35, 1.15) if fam == "gold" else tone(C, 1.1)
        col = t.mix(t.mul(tarn, 0.85), light, dark)
        metal = t.fit(tarn, 0.2, 0.9, 1.0, 0.45)
        rgh = t.add(t.fit(tarn, 0.1, 0.9, 0.24, 0.62), t.mul(brush, 0.10))
    elif fam in ("porcelain", "ceramic"):
        crackle = t.fit(t.voro(R, (42 if fam == "porcelain" else 120) * k, "DISTANCE_TO_EDGE"), 0.0, 0.018, 1.0, 0.0)
        crackle = t.mul(crackle, t.fit(blot, 0.38, 0.60))
        stain = t.fit(t.noise(R, 11 * k, 7, 0.7), 0.48, 0.75)
        speck = t.fit(t.voro(R, 160 * k), 0.16, 0.08)
        height, amp = t.sub(t.mul(t.noise(R, 30 * k, 3), 0.7), crackle), 0.0016 * scale
        col = t.mix(t.mul(stain, 0.55), tone(C, 1.08), (C[0] * 0.62, C[1] * 0.50, C[2] * 0.34))
        col = t.mix(t.mul(crackle, 0.8), col, tone(C, 0.10))
        if fam == "ceramic":
            col = t.mix(t.mul(speck, 0.6), col, (0.10, 0.055, 0.03))
        rgh, extra = 0.32, {"Coat Weight": 0.55, "Coat Roughness": 0.12}
    elif fam == "coffee":
        height, amp, rgh = blot, 0.0005, 0.08
    elif fam == "marble":
        big = t.vein(R, 5.0 * k, 0.040, 6, 1.4)
        fine = t.vein(R, 13 * k, 0.022, 5, 1.0)
        cloud = t.noise(R, 3.4 * k, 6, 0.62, 0.8)
        pit = t.fit(t.noise(R, 75 * k, 6, 0.75), 0.60, 0.74)
        chip = t.noise(R, 20 * k, 6, 0.6)
        height, amp = t.sub(t.sub(chip, t.mul(pit, 0.8)), t.mul(big, 0.3)), 0.0042 * scale
        col = t.mix(t.fit(cloud, 0.32, 0.68), tone(C, 0.78, 0.8), tone(C, 1.22))
        col = t.mix(t.mul(big, 0.62), col, (0.10, 0.115, 0.105))
        col = t.mix(t.mul(fine, 0.38), col, (0.20, 0.17, 0.11))
        grime = t.m("MAXIMUM", t.mul(occ, 0.85), t.mul(pit, 0.55))
        col = t.mix(grime, col, (0.060, 0.062, 0.040))
        rgh = t.fit(chip, 0.3, 0.7, 0.30, 0.58)
        extra = {"Subsurface Weight": 0.05, "Subsurface Radius": (0.02, 0.018, 0.015), "Subsurface Scale": 0.5}
    elif fam == "moss":
        tuft = t.noise(R, 210 * k, 4, 0.7)
        clump = t.voro(R, 75 * k)
        height, amp = t.sub(tuft, t.mul(clump, 0.7)), 0.011 * scale
        col = t.mix(t.fit(tuft, 0.32, 0.70), tone(C, 0.32), tone((C[0] * 1.5, C[1] * 1.5, C[2] * 0.8), 1.4, 1.1))
        col = t.mix(t.mul(t.fit(blot, 0.5, 0.75), 0.5), col, (0.20, 0.145, 0.035))
        rgh, extra = 0.95, {"Sheen Weight": 0.4}
    elif fam == "wing":
        rib = t.noise(F, (75 * k, 75 * k, 5 * k), 4, 0.6)
        scl = t.noise(F, (420 * k, 420 * k, 130 * k), 2, 0.7)
        band = t.noise(F, (8 * k, 8 * k, 15 * k), 4, 0.6, 1.0)
        height, amp = t.add(rib, t.mul(scl, 0.45)), 0.0055 * scale
        col = t.mix(t.fit(rib, 0.32, 0.68), tone(C, 0.48), tone(C, 1.6, 1.15))
        col = t.mix(t.mul(t.fit(band, 0.5, 0.66), 0.6), col, tone((C[0] * 0.75, C[1] * 0.42, C[2] * 0.35), 0.9))
        col = t.shade(col, t.fit(scl, 0.25, 0.75, 0.68, 1.30))
        rgh, extra = 0.75, {"Sheen Weight": 0.6, "Sheen Roughness": 0.35}
    elif fam in ("petal", "leaf"):
        rib = t.noise(F, (95 * k, 95 * k, 4 * k), 4, 0.6, 0.3)
        net = t.fit(t.voro(F, (60 * k, 60 * k, 26 * k), "DISTANCE_TO_EDGE"), 0.0, 0.09, 1.0, 0.0)
        web = 0.35 if fam == "leaf" else 0.08
        height, amp = t.add(rib, t.mul(net, web)), 0.0062 * scale
        col = t.mix(t.fit(rib, 0.3, 0.7), tone(C, 0.55, 1.1), tone(C, 1.5))
        col = t.mix(t.mul(net, web * 0.9), col, tone(C, 0.35))
        rot = t.fit(t.noise(R, 9 * k, 7, 0.72, 0.6), 0.55, 0.68)
        col = t.mix(t.mul(rot, 0.75), col, (0.050, 0.030, 0.016))
        rgh = 0.38 if fam == "leaf" else 0.66
        extra = {"Sheen Weight": 0.04, "Subsurface Weight": 0.08, "Subsurface Radius": (0.03, 0.012, 0.008), "Subsurface Scale": 0.5}
    elif fam == "horn":
        ring = t.noise(F, (30 * k, 30 * k, 130 * k), 3)
        lng = t.noise(F, (200 * k, 200 * k, 9 * k), 4)
        height, amp = t.add(t.mul(ring, 0.5), t.mul(lng, 0.5)), 0.0030 * scale
        col = t.mix(t.fit(lng, 0.3, 0.7), tone(C, 0.55), tone(C, 1.25))
        rgh = 0.38
    elif fam == "fungus":
        spot = t.fit(t.voro(R, 48 * k), 0.34, 0.26)
        height, amp = t.add(t.noise(R, 80 * k, 4), t.mul(spot, 0.8)), 0.004 * scale
        col = t.mix(t.mul(spot, 0.75), t.mix(blot, tone(C, 0.6), tone(C, 1.5)), (0.58, 0.46, 0.30))
        rgh, extra = 0.45, {"Subsurface Weight": 0.12, "Subsurface Scale": 0.4}
    elif fam == "rope":
        ang = t.mul(t.m("ARCTAN2", fy, fx), 1 / (2 * math.pi))
        tw = t.abs(t.m("SINE", t.mul(t.add(t.mul(ang, 4), t.mul(fs, 42)), math.pi)))
        fib = t.noise(R, 330, 4, 0.7)
        height, amp = t.add(tw, t.mul(fib, 0.5)), 0.004
        col = t.shade(t.mix(t.fit(fib, 0.3, 0.7), tone(C, 0.6), tone(C, 1.45)), t.add(0.5, t.mul(tw, 0.6)))
        rgh = 0.9
    elif fam == "paper":
        fib = t.noise(R, (260, 260, 90), 5, 0.7)
        height, amp = t.add(t.mul(fib, 0.4), t.noise(R, 28, 4)), 0.003
        col = t.mix(t.mul(t.fit(t.noise(R, 18, 6, 0.7), 0.48, 0.72), 0.55), t.shade(C, t.fit(fib, 0.2, 0.8, 0.80, 1.12)), (C[0] * 0.60, C[1] * 0.42, C[2] * 0.22))
        rgh = 0.9
    elif fam == "bark":
        plate = t.noise(F, (46 * k, 46 * k, 6.5 * k), 7, 0.62, 0.7)
        crk = t.vein(F, (24 * k, 24 * k, 4.6 * k), 0.070, 4, 0.8)
        fib = t.noise(F, (300 * k, 300 * k, 22 * k), 3, 0.65)
        height, amp = t.sub(t.add(plate, t.mul(fib, 0.22)), t.mul(crk, 0.75)), 0.0125 * scale
        col = t.mix(t.fit(plate, 0.32, 0.68), tone(C, 0.52), tone(C, 2.05, 0.9))
        col = t.shade(col, t.fit(fib, 0.25, 0.75, 0.74, 1.24))
        col = t.mix(t.mul(crk, 0.85), col, tone(C, 0.14))
        nz = t.xyz(t.new("ShaderNodeNewGeometry").outputs["Normal"])[2]
        lichen = t.mul(t.mul(t.fit(nz, 0.15, 0.8), t.fit(t.noise(R, 13 * k, 6, 0.7), 0.50, 0.62)), t.fit(fib, 0.3, 0.6, 0.4, 0.9))
        col = t.mix(lichen, col, (0.075, 0.105, 0.032))
        rgh = t.fit(plate, 0.3, 0.7, 0.95, 0.72)
    elif fam in ("wood", "lacquer"):
        ring = t.noise(F, (42 * k, 42 * k, 2.6 * k), 5, 0.6, 1.1)
        grain = t.abs(t.sub(t.m("FRACT", t.mul(ring, 9.0)), 0.5))
        fib = t.noise(F, (380 * k, 380 * k, 12 * k), 3, 0.65)
        split = t.vein(F, (34 * k, 34 * k, 1.5 * k), 0.012, 3, 0.4)
        worn = t.fit(t.noise(R, 14 * k, 7, 0.72), 0.54, 0.68)
        if fam == "wood":
            height, amp = t.sub(t.add(t.mul(grain, 0.7), t.mul(fib, 0.5)), t.mul(split, 1.2)), 0.0036 * scale
            col = t.mix(t.fit(grain, 0.05, 0.42), tone(C, 0.50, 1.1), tone(C, 1.55, 1.05))
            col = t.shade(col, t.fit(fib, 0.25, 0.75, 0.70, 1.22))
            col = t.mix(t.mul(worn, 0.35), col, (0.23, 0.19, 0.145))
            col = t.mix(t.mul(split, 0.85), col, tone(C, 0.12))
            rgh = t.fit(fib, 0.3, 0.7, 0.72, 0.55)
        else:
            chip = t.mul(worn, t.fit(fib, 0.35, 0.60))
            height, amp = t.sub(t.mul(fib, 0.25), chip), 0.0026 * scale
            col = t.mix(chip, t.mix(blot, tone(C, 0.85), tone(C, 1.30)), (0.16, 0.095, 0.055))
            rgh, extra = t.fit(chip, 0.2, 0.8, 0.32, 0.85), {"Coat Weight": 0.3, "Coat Roughness": 0.2}
        col = t.mix(t.mul(occ, 0.5), col, tone(C, 0.15))
    elif fam in ("stone", "roof"):
        n1 = t.noise(R, 17 * k, 8, 0.68)
        pit = t.fit(t.voro(R, 70 * k), 0.30, 0.10)
        crk = t.vein(R, 6.0 * k, 0.014, 5, 1.0)
        height, amp = t.sub(t.sub(n1, t.mul(pit, 0.35)), t.mul(crk, 0.8)), 0.0095 * scale
        col = t.mix(t.fit(n1, 0.32, 0.68), tone(C, 0.52), tone(C, 1.65, 0.9))
        col = t.mix(t.mul(crk, 0.7), col, tone(C, 0.18))
        col = t.mix(t.mul(t.fit(t.noise(R, 8 * k, 7, 0.75), 0.54, 0.66), 0.6), col, (0.085, 0.105, 0.045))
        rgh = t.fit(n1, 0.3, 0.7, 0.92, 0.62)
    elif fam == "lens":
        rgh, extra = 0.05, {"Coat Weight": 1.0}
    elif fam == "eye":
        rgh, extra = 0.12, {"Coat Weight": 1.0, "Coat Roughness": 0.03}
    elif fam == "ink":
        height, amp, rgh = t.noise(R, 90, 3), 0.0008, 0.45

    # Painted occlusion on top, softened because Cycles adds its own.
    col = t.mix(1.0, col, t.mix(0.72, (1, 1, 1), paint), "MULTIPLY")
    t.put(bs.inputs["Base Color"], col)
    t.put(bs.inputs["Roughness"], rgh)
    t.put(bs.inputs["Metallic"], metal)
    for key, v in extra.items():
        bs.inputs[key].default_value = v
    if amp:
        b = t.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = 0.85
        t.put(b.inputs["Distance"], amp)
        t.put(b.inputs["Height"], height)
        t.put(bs.inputs["Normal"], b.outputs[0])
        if "Coat Weight" in extra:
            t.put(bs.inputs["Coat Normal"], b.outputs[0])
    return m


# ------------------------------------------------------------------ stage

def _gpu():
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA"):
            pr.compute_device_type = kind
            pr.get_devices()
            if any(d.type == kind for d in pr.devices):
                for d in pr.devices:
                    d.use = d.type == kind
                return "GPU"
    except Exception as e:  # noqa: BLE001
        print("[hd] no GPU:", e)
    return "CPU"


def stage(size):
    """Dark studio: warm key, cool rim, soft fill, ground that fades into the background."""
    sc = bpy.context.scene
    col = bpy.data.collections.new("Studio")
    sc.collection.children.link(col)
    rig = bpy.data.objects.new("Studio_Rig", None)
    col.objects.link(rig)
    for name, loc, energy, sz, c in (("Key", (-1.5, -2.1, 2.2), 210, 1.1, (1.0, 0.90, 0.78)), ("Fill", (2.3, -1.9, 1.0), 62, 2.2, (0.72, 0.82, 1.0)),
                                     ("Rim", (1.5, 2.1, 1.9), 260, 0.9, (0.62, 0.80, 1.0)), ("RimWarm", (-2.0, 1.7, 1.3), 110, 0.9, (1.0, 0.72, 0.52))):
        l = bpy.data.lights.new(name, "AREA")
        l.energy, l.size, l.color = energy * size * size / 4, sz * size / 2, c
        o = bpy.data.objects.new(name, l)
        o.location = V(loc) * size * 0.75 + V((0, 0, size * 0.35))
        o.rotation_euler = (V((0, 0, size * 0.48)) - o.location).to_track_quat("-Z", "Y").to_euler()
        o.parent = rig
        col.objects.link(o)
    me = bpy.data.meshes.new("Ground")
    # Seamless backdrop: floor that curves up behind the model and turns with the camera.
    r, back = size * 1.6, size * 1.7
    prof = [(-size * 9, 0.0), (back, 0.0)] + [(back + r * math.sin(a), r - r * math.cos(a)) for a in [k * math.pi / 32 for k in range(1, 17)]] + [(back + r, size * 9)]
    me.from_pydata([(x, y, z - 0.004) for y, z in prof for x in (-size * 9, size * 9)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    g = bpy.data.materials.new("Studio_Ground")
    p = g.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.040, 0.043, 0.050, 1)
    p.inputs["Roughness"].default_value = 0.7
    me.materials.append(g)
    cyc = bpy.data.objects.new("Backdrop", me)
    cyc.parent = rig
    col.objects.link(cyc)
    w = bpy.data.worlds.new("Studio")
    sc.world = w
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.055, 0.062, 0.078, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sc.render.engine = "CYCLES"
    sc.cycles.device = _gpu()
    sc.cycles.samples = 56
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.render.use_persistent_data = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.55
    cam = bpy.data.objects.new("Studio_Camera", bpy.data.cameras.new("Studio_Camera"))
    cam.data.lens = 85
    col.objects.link(cam)
    sc.camera = cam
    return rig, cam


def _bounds(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = V((1e9,) * 3), V((-1e9,) * 3)
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        for i in range(0, len(me.vertices), 7):
            p = e.matrix_world @ me.vertices[i].co
            pts.append(p)
            lo, hi = V(map(min, lo, p)), V(map(max, hi, p))
        e.to_mesh_clear()
    return lo, hi, pts


def _aim(cam, pts, yaw, pitch, aspect, margin=1.06, focus=None):
    y, p = math.radians(yaw), math.radians(pitch)
    d = V((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
    rot = (-d).to_track_quat("-Z", "Y")
    r, u = rot @ V((1, 0, 0)), rot @ V((0, 1, 0))
    cam.rotation_euler = rot.to_euler()
    half = 18.0 / cam.data.lens                         # tan of half the longer side
    tx, ty = (half, half / aspect) if aspect >= 1 else (half * aspect, half)
    if focus:
        c, size = V(focus[0]), focus[1]
        cam.location = c + d * (size / 2 / min(tx, ty))
        return
    c = sum(pts, V()) / len(pts)
    for _ in range(6):                                  # fit the perspective frame to the points
        xs = [(q - c).dot(r) for q in pts]
        ys = [(q - c).dot(u) for q in pts]
        c = c + r * (max(xs) + min(xs)) / 2 + u * (max(ys) + min(ys)) / 2
    dist = max(max(abs((q - c).dot(r)) / tx, abs((q - c).dot(u)) / ty) + (q - c).dot(d) for q in pts)
    cam.location = c + d * dist * margin


def render(model, cam, rig, shots, path, big=(1000, 1280), hide=(), backdrop=None):
    """One large view on the left and up to four smaller ones on the right, in one PNG."""
    import numpy as np
    sc = bpy.context.scene
    meshes = [o for o in model.objects if o.type == "MESH" and o.name not in hide]
    tiles, tmp = [], os.path.join(bpy.app.tempdir, "hd.png")
    for i, s in enumerate(shots):
        w, h = big if i == 0 else (big[0] // 2, big[1] // 2)
        if model.arm:
            ad = model.arm.animation_data
            ad.action = bpy.data.actions[s["clip"]] if s.get("clip") else None
            if not s.get("clip"):
                for pb in model.arm.pose.bones:
                    pb.matrix_basis = Matrix.Identity(4)
            sc.frame_set(s.get("frame", 1))
        only = [o for o in meshes if not s.get("only") or o.name in s["only"]]
        for o in meshes:
            o.hide_render = o not in only
        bpy.context.view_layer.update()
        focus = s.get("focus")
        if focus and focus[0] in (model.bones or {}):
            pb = model.arm.pose.bones[focus[0]]
            focus = ((pb.head + pb.tail) / 2, focus[1])
        _aim(cam, _bounds(only)[2], s["yaw"], s["pitch"], w / h, focus=focus)
        rig.rotation_euler = (0, 0, math.radians(s["yaw"]))
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp, check_existing=False)
        a = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(h, w, 4)
        tiles.append(backdrop(a) if backdrop else a)
        bpy.data.images.remove(im)
    for o in meshes:
        o.hide_render = False
    W, H = big
    hw, hh = W // 2, H // 2
    cols = 2 if len(tiles) > 3 else 1
    full = np.zeros((H, W + hw * cols, 4), dtype=np.float32)
    full[..., 3] = 1
    full[:, :W] = tiles[0]
    for i, a in enumerate(tiles[1:5]):
        cx, cy = (i % cols), (i // cols)
        full[H - (cy + 1) * hh:H - cy * hh, W + cx * hw:W + (cx + 1) * hw] = a
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = bpy.data.images.new("sheet", full.shape[1], H)
    im.pixels.foreach_set(full.ravel())
    im.filepath_raw, im.file_format = path, "PNG"
    im.save()
    bpy.data.images.remove(im)


def finish(model, poses, hide, wide):
    """Save HD/<name>.blend with studio, then render HD/<name>.png."""
    model._place(True)
    os.makedirs(OUT, exist_ok=True)
    for o in model.objects:
        if o.name in hide:
            o.location = (0.9, 0, 0.23)
            o.hide_render = True
    meshes = [o for o in model.objects if o.type == "MESH" and o.name not in hide]
    lo, hi, _p = _bounds(meshes)
    rig, cam = stage(max(hi - lo))
    big = (1280, 900) if wide else (1000, 1280)
    if model.arm:
        arm_clip = poses[0]
        shots = [dict(clip=arm_clip[0], frame=arm_clip[1], yaw=-28, pitch=10), dict(clip=arm_clip[0], frame=arm_clip[1], yaw=152, pitch=10),
                 dict(clip=arm_clip[0], frame=arm_clip[1], yaw=-24, pitch=4, focus=("Head", (hi.z - lo.z) * 0.26))]
        for p in poses[1:]:
            if p[0] != arm_clip[0] and len(shots) < 5 and p[0] not in [s["clip"] for s in shots]:
                p = (p + (-35, 14))[:4] if len(p) == 2 else p
                shots.append(dict(clip=p[0], frame=p[1], yaw=p[2], pitch=p[3]))
    else:
        shots = [dict(yaw=-24, pitch=16)]
        names = sorted((o for o in meshes), key=lambda o: -max(o.dimensions))
        shots += [dict(yaw=-28, pitch=14, only=[o.name]) for o in names[-4:]]
    ad = model.arm.animation_data if model.arm else None
    if ad:
        ad.action = bpy.data.actions[shots[0]["clip"]]
        bpy.context.scene.frame_set(1)
    _aim(cam, _bounds(meshes)[2], shots[0]["yaw"], shots[0]["pitch"], big[0] / big[1])
    rig.rotation_euler = (0, 0, math.radians(shots[0]["yaw"]))
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = big
    for scr in bpy.data.screens:                        # open with textures visible
        for a in scr.areas:
            if a.type == "VIEW_3D":
                a.spaces.active.shading.type = "MATERIAL"
                a.spaces.active.region_3d.view_perspective = "CAMERA"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, model.name + ".blend"), compress=True)
    render(model, cam, rig, shots, os.path.join(OUT, model.name + ".png"), big, hide)
    print("[kit] DONE HD", model.name)
