"""
Anime look for the human characters (GDD D-003). Used by `--hades` builds of a Model with anime=True.

Clean cel shading: one base, one shadow, a thin highlight, an even contour, no pen texture.
Head helpers use the same rest coordinates as miscast_model_kit.py; Model._proportions enlarges the head.
"""

import math
import random

import bpy
import numpy as np
from mathutils import Vector as V

import miscast_blender_core as core
import miscast_hd as hd
import miscast_model_kit as kit

LINE = (0.010, 0.008, 0.016)
HEAD = V((0, 0.008, 1.640))              # face and hair are shaded as if they were one round form
EYE_Z = 1.594


def material(name, color, glow=0.0, rim="#D8E6F0"):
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
    out, em = t.new("ShaderNodeOutputMaterial"), t.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0])
    if glow or any(k in name for k in ("Eye", "Iris", "Ink", "Lens", "Glasses", "Mouth")):
        em.inputs[0].default_value = (*(tuple(min(1, c * 1.25 + 0.03) for c in C) if glow else C), 1)
        return m

    def step(x, at, soft=0.012):
        return t.fit(x, at - soft, at + soft)

    def shade(k, mul):
        return tuple(min(1.0, a * k * b) for a, b in zip(C, mul))
    lit, occ = t.attr("Lit").outputs["Fac"], t.attr("Occ").outputs["Fac"]
    v = t.sub(lit, t.mul(occ, 0.45))
    shadow, high = shade(0.42, (0.92, 0.82, 1.22)), shade(1.45, (1.06, 1.02, 0.94))
    sh_at, hi_at = 0.24, 0.97
    if fam == "skin":
        shadow, sh_at, high = shade(0.62, (1.0, 0.74, 0.80)), -0.34, C
    elif fam in ("steel", "gold"):
        high, hi_at = shade(2.0, (1, 1, 1)), 0.66
    elif fam == "leather":
        hi_at = 0.86
    col = t.mix(step(v, sh_at), shadow, C)
    col = t.mix(step(v, hi_at), col, high)
    if fam == "hair":                                    # the ring of light that anime hair carries
        z = t.xyz(t.attr("Plane").outputs["Vector"])[2]
        ring = t.mul(step(z, 0.60), t.sub(1.0, step(z, 0.76)))
        col = t.mix(t.mul(ring, step(v, 0.10)), col, tuple(min(1, a * 2.6 + b) for a, b in zip(C, (0.020, 0.026, 0.045))))
    col = t.mix(1.0, col, t.attr("Paint").outputs["Color"], "MULTIPLY")
    nv = t.new("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="CAMERA")
    nt.links.new(t.new("ShaderNodeNewGeometry").outputs["Normal"], nv.inputs[0])
    x, y, _z = t.xyz(nv.outputs[0])
    facing = t.new("ShaderNodeLayerWeight").outputs["Facing"]
    edge = t.mul(step(facing, 0.74, 0.02), step(t.add(t.mul(x, 0.90), t.mul(y, 0.42)), 0.70, 0.02))
    col = t.mix(edge, col, tuple(0.5 * a + 0.5 * r for a, r in zip(high, core.srgb_hex_to_linear(rim)[:3])))
    nt.links.new(col, em.inputs[0])
    return m


def decal(sf, outline, lift, rings=4, thick=0.0006):
    """Thin closed patch laid on the face; outline is (x, z) seen from the front."""
    n = len(outline)
    cx, cz = sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n
    pts = [(cx, cz)] + [(cx + (x - cx) * r / rings, cz + (z - cz) * r / rings) for r in range(1, rings + 1) for x, z in outline]
    front, back = [], []
    for x, z in pts:
        p, _n = sf.hit((x, -1, z), (0, 1, 0))
        front.append(p + V((0, -lift - thick, 0)))
        back.append(p + V((0, -lift, 0)))
    o, f = len(pts), []
    for k in range(n):
        l = (k + 1) % n
        f += [(0, 1 + k, 1 + l), (o, o + 1 + l, o + 1 + k)]
        for r in range(rings - 1):
            a, b = 1 + r * n, 1 + (r + 1) * n
            f += [(a + k, b + k, b + l, a + l), (o + a + l, o + b + l, o + b + k, o + a + k)]
        e = 1 + (rings - 1) * n
        f.append((e + k, o + e + k, o + e + l, e + l))
    return kit.Geo(front + back, f)


def oval(cx, cz, rx, rz, n=24, top=9.0, tilt=0.0):
    """Ellipse whose upper part is cut flat at height `top`."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, z = rx * math.cos(a), rz * math.sin(a)
        out.append((cx + x, min(cz + z + tilt * x, top)))
    return out


def stroke(pts, widths, sub=5):
    """Tapered brush stroke as a closed (x, z) outline."""
    rows = kit.spline([(x, z, w) for (x, z), w in zip(pts, widths)], sub)
    a, b = [], []
    for i, (x, z, w) in enumerate(rows):
        p, q = rows[max(0, i - 1)], rows[min(len(rows) - 1, i + 1)]
        dx, dz = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(dx, dz) or 1
        a.append((x - dz / ln * w, z + dx / ln * w))
        b.append((x + dz / ln * w, z - dx / ln * w))
    return a, b


def ribbon(sf, pts, widths, lift):
    """Stroke laid on the face, built as a strip so that curved strokes stay clean."""
    a, b = stroke(pts, widths)
    n, g = len(a), kit.Geo()
    for k in (0.0008, 0.0):
        for x, z in a + b:
            p, _n = sf.hit((x, -1, z), (0, 1, 0))
            g.v.append(p + V((0, -lift - k, 0)))
    o = 2 * n
    for i in range(n - 1):
        g.f += [(i, i + 1, n + i + 1, n + i), (o + i, o + n + i, o + n + i + 1, o + i + 1),
                (i, o + i, o + i + 1, i + 1), (n + i, n + i + 1, o + n + i + 1, o + n + i)]
    g.f += [(0, n, o + n, o), (n - 1, o + n - 1, o + o - 1, o - 1)]
    return g


def skull(seg=128, sub=7):
    """Anime head as one smooth surface: flat face, small pointed chin, a nose that is only a tip."""
    #        z     front   back    side y  half width
    rows = [(1.4995, -0.0790, -0.0660, -0.073, 0.007), (1.5040, -0.0895, -0.0480, -0.068, 0.0175), (1.5130, -0.0940, -0.0230, -0.054, 0.0290), (1.5270, -0.0958, 0.0020, -0.034, 0.0425),
            (1.5450, -0.0972, 0.0280, -0.016, 0.0555), (1.5650, -0.0985, 0.0600, -0.004, 0.0670), (1.5880, -0.0995, 0.0930, 0.004, 0.0765), (1.6150, -0.1030, 0.1130, 0.008, 0.0835),
            (1.6450, -0.1060, 0.1220, 0.011, 0.0880), (1.6750, -0.1030, 0.1190, 0.013, 0.0870), (1.7050, -0.0920, 0.1070, 0.014, 0.0790), (1.7320, -0.0700, 0.0820, 0.014, 0.0610),
            (1.7500, -0.0400, 0.0510, 0.014, 0.0370), (1.7570, -0.0080, 0.0200, 0.014, 0.0110)]
    dense = kit.spline(rows, sub)
    g = kit.Geo()
    for z, yf, yb, ys, w in dense:
        for k in range(seg):
            a = 2 * math.pi * k / seg
            c, n = math.sin(a), math.cos(a)
            p = 0.86 if n > 0 else 1.0                   # squarer in front, so the eyes sit on a flat plane
            x = w * math.copysign(abs(c) ** p, c)
            y = ys + (yf - ys) * abs(n) ** p if n > 0 else ys + (yb - ys) * abs(n)
            if n > 0:
                g2 = (lambda cx, cz, sx, sz: math.exp(-((x - cx) / sx) ** 2 - ((z - cz) / sz) ** 2))
                y -= 0.0115 * g2(0, 1.5625, 0.0075, 0.0075) + 0.0035 * g2(0, 1.583, 0.0070, 0.018)       # nose tip and bridge
                y += 0.0045 * (g2(0.040, 1.597, 0.022, 0.020) + g2(-0.040, 1.597, 0.022, 0.020))         # eye sockets
                y -= 0.0020 * g2(0, 1.5335, 0.016, 0.006)                                                # lips
            g.v.append(V((x, y, z)))
    n = len(dense)
    for i in range(n - 1):
        g.f += [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for k in range(seg)]
    g.f += [tuple(range(seg)), tuple(range((n - 1) * seg, n * seg))]
    return g


def face(m, brow=0.0, smile=0.0, sharp=0.0):
    """Head, eyes, brows and mouth. brow: -1 worried to 1 stern; sharp: 0 round eyes to 1 keen eyes. Returns its Surface."""
    head = skull()
    m.add(head, "skin", "Head", ao=0.0, round=0.80, cast=True,
          line=[max(0.0, min(1.0, ((c - V((0, -0.100, 1.566))).length - 0.020) / 0.045)) for c in head.v])     # the contour fades out around the nose
    m.add(kit.tube([(0, 0.026, 1.40), (0, 0.022, 1.47), (0, 0.014, 1.56)], [(0.043, 0.042), (0.036, 0.036), (0.038, 0.040)], seg=20), "skin", ["Head", "Neck"], ao=0.35, round=0.80)
    ear = kit.fuse(kit.tube([(0.082, 0.020, 1.622), (0.095, 0.031, 1.617), (0.094, 0.026, 1.590), (0.080, 0.016, 1.566)], [0.008, 0.013, 0.011, 0.006], seg=10), 0.0045, 2, 900)
    m.add(ear.both(), "skin", "Head", ao=0.3, round=0.5)
    sf = kit.Surface(head)
    D = dict(ao=0, line=0.0)
    for s in (1, -1):
        cx, cz = s * 0.0420, EYE_Z
        out = (lambda x: cx + s * x)                     # x grows towards the ear
        big = (lambda pts: [(cx + (x - cx) * 1.16, cz + (z - cz) * 1.30) for x, z in pts])     # oversized, to survive at game size
        lid = 0.0175 - 0.0035 * sharp
        white = [(out(x), cz + z) for x, z in ((-0.0215, -0.004), (-0.019, 0.008), (-0.010, lid), (0.004, lid + 0.0015), (0.016, lid - 0.002),
                                              (0.0245, 0.005), (0.0225, -0.006), (0.014, -0.0165), (0.0, -0.019), (-0.013, -0.0155))]
        m.add(decal(sf, big(white), 0.0004), "sclera", "Head", **D)
        ix, iz, top = out(-0.0005), cz - 0.0010, cz + lid
        m.add(decal(sf, big(oval(ix, iz, 0.0135, 0.0185, top=top)), 0.0014), "ink", "Head", **D)
        m.add(decal(sf, big(oval(ix, iz - 0.0010, 0.0115, 0.0160, top=top)), 0.0024), "iris", "Head", **D)
        m.add(decal(sf, big(oval(ix, iz - 0.0095, 0.0082, 0.0060)), 0.0034), "irisglow", "Head", **D)
        m.add(decal(sf, big(oval(ix, iz + 0.0030, 0.0056, 0.0085)), 0.0044), "ink", "Head", **D)
        m.add(decal(sf, big(oval(ix - 0.0050, iz + 0.0085, 0.0040, 0.0050, 14)), 0.0054), "sclera", "Head", **D)
        m.add(decal(sf, big(oval(ix + 0.0055, iz - 0.0085, 0.0020, 0.0024, 12)), 0.0054), "sclera", "Head", **D)
        m.add(ribbon(sf, big([(out(-0.019), cz + lid - 0.0045), (out(0.002), cz + lid - 0.0020), (out(0.021), cz + lid - 0.0055)]), [0.0010, 0.0034, 0.0010], 0.0012), "eyeshade", "Head", **D)
        m.add(ribbon(sf, big([(out(-0.0235), cz + 0.001), (out(-0.013), cz + lid - 0.001), (out(0.004), cz + lid + 0.003), (out(0.018), cz + lid - 0.001), (out(0.0285), cz + 0.0035 + 0.004 * sharp)]),
                     [0.0012, 0.0040, 0.0052, 0.0056, 0.0010], 0.0062), "ink", "Head", **D)
        m.add(ribbon(sf, big([(out(0.002), cz - 0.0195), (out(0.014), cz - 0.0170), (out(0.0235), cz - 0.0060)]), [0.0004, 0.0015, 0.0012], 0.0030), "ink", "Head", **D)
        m.add(ribbon(sf, [(out(-0.024), cz + 0.038 - 0.007 * brow), (out(-0.004), cz + 0.0425 - 0.002 * brow), (out(0.014), cz + 0.0425 + 0.003 * brow), (out(0.031), cz + 0.033 + 0.005 * brow)],
                     [0.0030, 0.0042, 0.0034, 0.0006], 0.0030), "ink", "Head", **D)
    m.add(ribbon(sf, [(-0.0125, 1.5335 + 0.0030 * smile), (0.0, 1.5325 - 0.0010 * smile), (0.0135, 1.5340 + 0.0045 * smile)], [0.0006, 0.0014, 0.0007], 0.0010), "mouth", "Head", **D)
    m.add(decal(sf, [(0.0005, 1.5650), (0.0055, 1.5590), (-0.0025, 1.5575)], 0.0012, 2), "mouth", "Head", **D)
    return sf


def glasses(m, sf):
    """Thin rims without lens surfaces, so the eyes stay readable at game size."""
    D = dict(ao=0, line=0.0)
    for s in (1, -1):
        cx, z = s * 0.0435, EYE_Z - 0.001
        rim = []
        for dx, dz in ((-1, .45), (-.72, 1), (.72, 1), (1, .55), (.96, -.45), (.62, -1), (-.55, -1), (-.95, -.45)):
            x = cx + s * dx * 0.0355
            rim.append((x, -0.119 + 3.2 * x * x, z + dz * 0.0285))
        m.add(kit.tube(rim, (0.0023, 0.0026), seg=6, sub=3, closed=True), "frame", "Head", **D)
        m.add(kit.tube([(s * 0.0765, -0.101, z + 0.012), (s * 0.096, -0.055, z + 0.013), (s * 0.103, 0.012, z + 0.010)], 0.0024, seg=6), "frame", "Head", **D)
    m.add(kit.tube([(-0.011, -0.119, EYE_Z + 0.006), (0, -0.122, EYE_Z + 0.009), (0.011, -0.119, EYE_Z + 0.006)], 0.0024, seg=6), "frame", "Head", **D)


def strand(pts, w, thick, c0, ridge=0.35, taper=0.42):
    """One lock: a smooth leaf-shaped blade that hugs the head, thin at the edges, pointed at the tip."""
    rows = kit.spline(pts, 9)
    n, seg, g = len(rows), 12, kit.Geo()
    for i, p in enumerate(rows):
        t = i / (n - 1)
        p = V(p)
        tan = (V(rows[min(i + 1, n - 1)]) - V(rows[max(i - 1, 0)])).normalized()
        out = p - c0
        out = (out - tan * out.dot(tan)).normalized()
        side = tan.cross(out)
        k = max(0.0, min(1.0, 0.55 + 1.3 * t)) * (1 - max(0.0, (t - taper) / (1 - taper)) ** 1.5)
        for j in range(seg):
            a = 2 * math.pi * j / seg
            c, h = math.cos(a), math.sin(a)
            bulge = h * thick * (0.35 + 0.65 * k) * (1 + ridge * (1 - abs(c))) * (1.0 if h > 0 else 0.45)
            g.v.append(p + side * (c * max(w * k, 0.0004)) + out * (bulge * min(1.0, k * 2.5) - 0.18 * abs(c) ** 2 * w * k))
    for i in range(n - 1):
        g.f += [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for j in range(seg)]
    g.f += [tuple(range(seg)), tuple(range((n - 1) * seg, n * seg))]
    return g


def hair(m, seed=1, part=1, fluff=0.0, length=1.0):
    """Layered locks from one whorl: nape, back, sides, fringe, then a loose crown layer.
    part: side the fringe sweeps to; fluff: how far tips lift off."""
    rnd = random.Random(seed)
    c0, rad = V((0, 0.012, 1.650)), V((0.099, 0.119, 0.112))

    def on(az, el, k):
        a, e = math.radians(az), math.radians(el)
        return c0 + V((math.sin(a) * math.cos(e) * rad.x, -math.cos(a) * math.cos(e) * rad.y, math.sin(e) * rad.z)) * k

    cap = kit.ball(c0 + V((0, 0.008, 0.010)), (0.100, 0.118, 0.110), seg=32, rings=20)
    cap = kit.Geo(cap.v, [f for f in cap.f if kit._cap_keep(sum((cap.v[i] for i in f), V()) / len(f) - V((0, 0, 0.012)))])
    m.add(cap, "hair", "Head", round=0.8, line=0.0)

    def lock(path, w, thick=0.011, split=0, taper=0.42):
        """Main blade plus `split` thinner ones that leave it near the tip."""
        for j in range(split + 1):
            s = 1.0 - 0.10 * (j % 2) - rnd.uniform(0, 0.10)
            d = 0 if not j else (1 if j % 2 else -1) * (2.2 + 1.4 * j)
            q = [(az + d * (i / (len(path) - 1)) * 2.0, el + (rnd.uniform(3, 9) if j and i == len(path) - 1 else 0), k - 0.012 * j) for i, (az, el, k) in enumerate(path)]
            m.add(strand([tuple(on(*p)) for p in q], w * (0.62 if j else 1.0), thick, c0, taper=taper), "hair", "Head", tint=lambda c, n, s=s: (s, s, s), ao=0.55, round=0.45,
                  line=0.75)

    for i in range(11):                                  # nape: short, lies close to the neck
        az = 96 + i * 16.8
        lock([(az, 24, 1.03), (az, 0, 1.07), (az + 2 * part, -22, 1.03), (az + 6 * part, -40 * length, 0.99), (az + 9 * part, (-55 - 7 * (i % 2)) * length, 1.03 + 0.08 * (i % 2) + 0.05 * fluff)], 0.022, 0.011, 1, 0.36)
    for i in range(12):                                  # back and sides
        az, up = 80 + i * 18.2, i % 2
        lock([(az - 16 * part, 80, 1.05), (az - 7 * part, 56, 1.12), (az, 28, 1.14), (az + 4 * part, 2 + 5 * up, 1.13), (az + 9 * part, (-24 + 14 * up) * length, 1.20 + 0.14 * up + 0.16 * fluff)], 0.029, 0.014, 2, 0.34)
    for s in (1, -1):                                    # sides: one lock before the ear, two over its top
        lock([(s * 66, 66, 1.08), (s * 74, 38, 1.11), (s * 78, 10, 1.08), (s * 76, -16, 1.045), (s * 71, -41 * length, 1.03)], 0.0165, 0.010, 1)
        lock([(s * 82, 66, 1.08), (s * 90, 38, 1.13), (s * 94, 12, 1.12), (s * 97, -4, 1.11), (s * 101, -19 * length, 1.13 + 0.12 * fluff)], 0.024, 0.012, 1)
    fringe = [(-60, -26, 0.0200, 1.10), (-40, -3, 0.0265, 1.13), (-17, -15, 0.0285, 1.15), (7, 0, 0.0240, 1.13), (29, -13, 0.0280, 1.15), (52, -24, 0.0205, 1.11)]
    for i, (az, tip, w, k) in enumerate(fringe):         # wide roots, long points: skin shows between the tips
        az *= part
        lock([(az * 0.55 - 26 * part, 80, 1.05), (az * 0.78 - 17 * part, 60, k + 0.03), (az * 0.95 - 7 * part, 40, k + 0.05), (az + 1 * part, 20, k + 0.025), (az + 9 * part, tip, k - 0.035)], w, 0.013, 1, 0.30)
    crown = [(-25, 1.32), (20, 1.38), (66, 1.42), (112, 1.48), (158, 1.52), (204, 1.50), (250, 1.45), (298, 1.38)]
    for i, (az, k) in enumerate(crown):                  # tufts that curl up and break the round outline
        d = 56 - 14 * (i % 2)
        lock([(az - 48 * part, 84, 1.02), (az - 32 * part, 74, 1.13), (az - 18 * part, 63, 1.19), (az - 6 * part, d, 1.26), (az + 8 * part, d - 3, k + 0.12 * fluff)], 0.027, 0.015, 1, 0.34)


def hand(relaxed):
    """Left hand. The gripping one closes around the front-to-back axis at GRIP_L."""
    z, x = kit.ARM_DIR, V((0, -1, 0))
    y = V((-0.785, 0, -0.612)).normalized()
    o = V((0.505, -0.018, 0.995))
    at = (lambda a, b, c: tuple(o + x * a + y * b + z * c))
    g = kit.tube([at(0, 0, -0.045), at(0, 0, -0.010), at(0, 0.001, 0.025), at(-0.001, 0.002, 0.058), at(-0.001, 0.003, 0.070)],
                 [(0.019, 0.022), (0.0165, 0.0225), (0.0155, 0.033), (0.0135, 0.0385), (0.0115, 0.037)], up=x, seg=16)
    for i, a in enumerate((-0.0295, -0.0100, 0.0100, 0.0290)):
        ln, r = (0.80, 0.95, 1.0, 0.93)[i], (0.0084, 0.0094, 0.0097, 0.0094)[i]
        if relaxed:
            pts = [at(a * 0.95, 0.001, 0.052), at(a, 0.004, 0.052 + 0.030 * ln), at(a * 1.02, 0.014, 0.052 + 0.056 * ln), at(a * 0.98, 0.030, 0.052 + 0.076 * ln), at(a * 0.94, 0.044, 0.052 + 0.086 * ln)]
            g = g + kit.tube(pts, [r * 1.05, r, r * 0.95, r * 0.86, r * 0.66], seg=12, sub=3)
        else:
            pts = [at(a, 0.000, 0.060), at(a, 0.004, 0.092), at(a, 0.022, 0.106), at(a, 0.042, 0.096), at(a, 0.044, 0.074)]
            g = g + kit.tube(pts, [r * 1.12, r * 1.1, r * 1.08, r * 1.02, r * 0.95], seg=12, sub=3)
    if relaxed:
        thumb = [at(0.018, 0.006, 0.004), at(0.036, 0.016, 0.026), at(0.045, 0.024, 0.050), at(0.045, 0.032, 0.072)]
    else:
        g = g + kit.ball(at(0, 0.022, 0.078), (0.037, 0.029, 0.031))
        thumb = [at(0.020, 0.006, 0.010), at(0.037, 0.022, 0.034), at(0.030, 0.044, 0.056), at(0.012, 0.054, 0.072)]
    return kit.fuse(g + kit.tube(thumb, [0.0125, 0.0118, 0.0098, 0.0072], seg=12, sub=3), 0.0044, 1, 4000)


# ------------------------------------------------------------------ body

class Limb:
    """A tapered sleeve or trouser leg that knows its own surface, so folds can be placed on it by angle."""

    def __init__(self, pts, radii, seg=20):
        self.pts, self.radii = pts, radii
        self.geo = kit.tube(pts, radii, seg=seg)
        self.rows = kit.spline([tuple(p) + tuple(r) for p, r in zip(pts, radii)], 8)

    def at(self, t, ang):
        """Surface point at length t (0-1); angle 0 faces front, 90 the outside, 180 the back."""
        i = max(0.0, min(1.0, t)) * (len(self.rows) - 1)
        k = min(int(i), len(self.rows) - 2)
        a, b = self.rows[k], self.rows[k + 1]
        q = [u + (v - u) * (i - k) for u, v in zip(a, b)]
        d = (V(b[:3]) - V(a[:3])).normalized()
        front = (V((0, -1, 0)) - d * -d.y).normalized()
        side = d.cross(front)
        side = side if side.x > 0 else -side
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        return tuple(V(q[:3]) + front * (c * q[4]) + side * (s * q[3]))

    def ring(self, t, a0, a1, slope=0.0, n=7):
        """Points running around the limb from angle a0 to a1 while moving along it by slope."""
        return [self.at(t + slope * i / (n - 1), a0 + (a1 - a0) * i / (n - 1)) for i in range(n)]


def fold(g, creases, both=True):
    """Press cloth folds into a dense mesh. crease: (points, width, height); a fold has one soft and one steep side,
    which gives a clean shadow shape under two-tone shading."""
    co = np.array([c[:] for c in g.v])
    me = bpy.data.meshes.new("_n")
    me.from_pydata([tuple(c) for c in g.v], [], g.f)
    me.update()
    nr = np.zeros(len(co) * 3)
    me.vertices.foreach_get("normal", nr)
    nr = nr.reshape(-1, 3)
    bpy.data.meshes.remove(me)
    move = np.zeros(len(co))
    if both:
        creases = creases + [([(-x, y, z) for x, y, z in p], w, h) for p, w, h in creases]
    for pts, w, h in creases:
        line = np.array(kit.spline(pts, 6))
        t = np.linspace(0, 1, len(line))
        tan = np.gradient(line, axis=0)
        tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-9)
        near = np.where(((co > line.min(0) - 3 * w) & (co < line.max(0) + 3 * w)).all(1))[0]
        if not len(near):
            continue
        d = co[near][:, None] - line[None]
        j = (d ** 2).sum(2).argmin(1)
        q = d[np.arange(len(near)), j]
        up = np.cross(tan[j], nr[near])
        s = (q * up).sum(1) / w
        off = np.linalg.norm(q - (q * up).sum(1)[:, None] * up, axis=1) / w
        taper = np.sin(np.pi * np.clip(t[j] * 0.94 + 0.03, 0, 1)) ** 0.7
        shape = np.where(s < 0, np.exp(-(s / 1.15) ** 2), np.exp(-(s / 0.50) ** 2)) - 0.42 * np.exp(-((s - 1.15) / 0.55) ** 2)
        move[near] += h * taper * shape * np.exp(-(off / 1.2) ** 2)
    out = kit.Geo([V(c + n * k) for c, n, k in zip(co, nr, move)], g.f, g.flow())
    return out


def ribbed(points, radii, ribs, amp=0.0016, **kw):
    """Knitted cuff, hem or collar: a tube whose section carries fine ribs."""
    seg = ribs * 4
    g = kit.tube(points, radii, seg=seg, **kw)                 # kit.tube doubles seg for dense builds
    ring = seg * 2
    rows = len(g.v) // ring
    for i in range(rows):
        c = sum((g.v[i * ring + k] for k in range(ring)), V()) / ring
        for k in range(ring):
            v = g.v[i * ring + k]
            g.v[i * ring + k] = v + (v - c).normalized() * (amp * math.cos(2 * math.pi * k * ribs / ring))
    return g


def ink(m, sf, key, bones, pts, width=0.0022, direction=(0, 1, 0), **kw):
    """Tapered line drawn on a surface: seams and the deepest folds."""
    n = len(pts)
    rr = [width * (0.25 + 0.75 * math.sin(math.pi * (i + 0.35) / (n - 0.3))) for i in range(n)]
    out = kit.tube([tuple(sf.nearest(p)[0] + sf.nearest(p)[1] * 0.0006) for p in kit.spline(pts, 4)],
                   [(max(0.0003, r), max(0.0003, r) * 0.6) for r in np.interp(np.linspace(0, n - 1, len(kit.spline(pts, 4))), range(n), rr)], seg=6, sub=1)
    m.add(out, key, bones, ao=0, line=0.0, **kw)


def trousers(m, cloth, line):
    """Slim trousers with knee and ankle folds, side seams, pockets and a fly."""
    leg = Limb([(0.084, 0.012, 0.93), (0.096, 0.008, 0.80), (0.103, -0.002, 0.66), (0.107, -0.012, 0.53), (0.110, 0.004, 0.42), (0.113, 0.012, 0.32), (0.115, 0.016, 0.24)],
               [(0.076, 0.092), (0.078, 0.088), (0.069, 0.076), (0.0585, 0.063), (0.0585, 0.066), (0.052, 0.058), (0.047, 0.052)])
    pelvis = kit.ball((0, 0.012, 0.935), (0.150, 0.106, 0.100))
    seat = kit.ball((0.064, 0.052, 0.885), (0.076, 0.070, 0.082))
    g = kit.fuse((leg.geo + seat).both() + pelvis, 0.0088, 4, 12000)
    r, f = leg.ring, []
    f += [(r(0.17, -70, 25, -0.05), 0.014, 0.0042), (r(0.23, -80, 5, -0.04), 0.013, 0.0034)]      # from the crotch
    f += [(r(0.50, -100, 20, 0.03), 0.011, 0.0050), (r(0.545, 110, -30, 0.035), 0.012, 0.0060), (r(0.60, -95, 40, -0.02), 0.011, 0.0055)]      # knee
    f += [(r(0.53, 120, 235, 0.02), 0.011, 0.0060), (r(0.575, 240, 130, 0.02), 0.011, 0.0060), (r(0.63, 125, 225, 0.02), 0.010, 0.0045)]        # back of the knee
    f += [(r(0.76, -120, 60, 0.03), 0.010, 0.0050), (r(0.81, 100, -60, 0.03), 0.010, 0.0055), (r(0.86, -100, 80, 0.02), 0.010, 0.0060), (r(0.78, 110, 230, 0.03), 0.010, 0.0050)]
    f += [([(0.030, 0.095, 0.875), (0.075, 0.112, 0.850), (0.125, 0.090, 0.860)], 0.011, 0.0050)]
    g = fold(g, f)
    bones = ["Hips", "UpperLeg.L", "LowerLeg.L", "UpperLeg.R", "LowerLeg.R"]
    m.add(g, cloth, bones, ao=0.8)
    sf = kit.Surface(g)
    for s in (1, -1):
        flip = (lambda pts: [(s * x, y, z) for x, y, z in pts])
        ink(m, sf, line, bones, flip([leg.at(t, 92) for t in (0.06, 0.2, 0.35, 0.5, 0.65, 0.8, 0.92)]), 0.0018)
        ink(m, sf, line, bones, flip([(0.070, -0.100, 0.935), (0.098, -0.095, 0.905), (0.140, -0.050, 0.880)]), 0.0022)
        ink(m, sf, line, bones, flip(leg.ring(0.565, 95, -20, 0.03)), 0.0020)
        ink(m, sf, line, bones, flip(leg.ring(0.835, 85, -40, 0.03)), 0.0020)
        ink(m, sf, line, bones, flip([(0.045, 0.110, 0.900), (0.045, 0.125, 0.850), (0.075, 0.125, 0.835), (0.105, 0.110, 0.850), (0.105, 0.100, 0.900)]), 0.0016)
    ink(m, sf, line, "Hips", [(0.004, -0.110, 0.940), (0.004, -0.110, 0.895), (0.000, -0.095, 0.850)], 0.0020)


def boots(m, leather, sole, metal, line):
    """Fitted knee-low boots: folded top, laced front, two straps, stacked heel."""
    shaft = kit.tube([(0.115, 0.018, 0.315), (0.115, 0.020, 0.25), (0.115, 0.022, 0.18), (0.115, 0.020, 0.12), (0.115, 0.018, 0.07)],
                     [(0.062, 0.067), (0.058, 0.064), (0.050, 0.056), (0.043, 0.050), (0.042, 0.052)], seg=20)
    foot = kit.tube([(0.115, 0.058, 0.055), (0.115, 0.020, 0.066), (0.117, -0.035, 0.066), (0.120, -0.090, 0.052), (0.122, -0.138, 0.042), (0.123, -0.166, 0.036)],
                    [(0.036, 0.040), (0.041, 0.048), (0.043, 0.046), (0.0475, 0.036), (0.045, 0.028), (0.030, 0.019)], up=(0, 0, 1), seg=20)
    boot = kit.fuse(shaft + foot, 0.0068, 3, 5000)
    ring = (lambda z, a0, a1, dz, r=(0.046, 0.054): [(0.115 + r[0] * math.sin(math.radians(a)), 0.020 - r[1] * math.cos(math.radians(a)), z + dz * i / 6) for i, a in enumerate(np.linspace(a0, a1, 7))])
    boot = fold(boot, [(ring(0.150, 60, 200, 0.012), 0.010, 0.0045), (ring(0.122, -40, -190, 0.010), 0.010, 0.0050), (ring(0.115, 50, 190, 0.012), 0.009, 0.0045), (ring(0.180, -60, -170, 0.010), 0.010, 0.0035),
                       ([(0.080, -0.075, 0.075), (0.118, -0.082, 0.092), (0.158, -0.072, 0.072)], 0.009, 0.0035)], both=False)
    skin = kit.Surface(boot)
    m.mirror_add(boot, leather, ["LowerLeg.L", "Foot.L"], ao=0.7)
    dark = (lambda c, n: (0.70, 0.66, 0.66))
    m.mirror_add(kit.tube([(0.115, 0.018, 0.336), (0.115, 0.018, 0.326), (0.115, 0.019, 0.290), (0.115, 0.020, 0.272)], [(0.063, 0.068), (0.070, 0.075), (0.069, 0.074), (0.063, 0.069)], seg=24, sub=4, round_caps=False),
                 leather, "LowerLeg.L", tint=dark, ao=0.4)
    m.mirror_add(kit.tube([(0.115, 0.082, 0.014), (0.115, 0.045, 0.013), (0.116, -0.010, 0.014), (0.121, -0.090, 0.014), (0.123, -0.150, 0.015), (0.124, -0.184, 0.019)],
                          [(0.034, 0.013), (0.043, 0.013), (0.040, 0.013), (0.052, 0.013), (0.047, 0.012), (0.026, 0.010)], up=(0, 0, 1), seg=20), sole, "Foot.L", ao=0.3)
    m.mirror_add(kit.box((0.115, 0.052, 0.010), (0.070, 0.056, 0.020), bevel=0.006), sole, "Foot.L", ao=0.3)
    for z, tilt in ((0.232, 0.004), (0.098, 0.016)):
        loop = [skin.nearest((0.115 + math.sin(a) * 0.07, 0.020 - math.cos(a) * 0.08, z + math.cos(a) * tilt)) for a in [k * math.pi / 8 for k in range(16)]]
        m.mirror_add(kit.tube([tuple(p + n * 0.002) for p, n in loop], (0.0035, 0.0100), seg=8, sub=3, closed=True, up=(0, 0, 1)), sole, ["LowerLeg.L", "Foot.L"], ao=0.2, line=0.6)
        p, n = skin.nearest((0.20, -0.015, z))
        m.mirror_add(kit.box(p + n * 0.0055, (0.007, 0.024, 0.027), (0, 0, 10), 0.003), metal, "LowerLeg.L", ao=0.1, line=0.6)
    for side in (1, -1):                                 # lacing drawn on the instep
        for z in (0.140, 0.160, 0.180, 0.200):
            pts = [tuple(skin.nearest((0.115 + side * s * 0.016, -0.06, z + 0.010 * s))[0] + V((0, -0.0012, 0))) for s in (-1, 0, 1)]
            m.mirror_add(kit.tube(pts, 0.0022, seg=6, sub=2), sole, "LowerLeg.L", ao=0, line=0.0)
    for s in (1, -1):
        ink(m, kit.Surface(boot if s > 0 else boot.mirrored()), line, f"Foot.{'L' if s > 0 else 'R'}", [(s * x, y, z) for x, y, z in ((0.078, -0.092, 0.040), (0.095, -0.104, 0.074), (0.121, -0.110, 0.084), (0.147, -0.104, 0.074), (0.166, -0.092, 0.040))], 0.0018)
