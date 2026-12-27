"""Hero_Miscast on the VRoid anime base: maroon and navy raglan sweater, glasses, jeans, boots, knight sword."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anime_base import *
from mathutils.kdtree import KDTree

SHOTS = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
HEM, HEM_FROM = 0.955, 1.20


def cut_hood(c, hem):
    """Turn the hooded top into a plain one: no hood or cords, a shorter hem that follows the waist."""
    groups = {g.name: g.index for g in c.parts["Tops"].vertex_groups}

    def cut(bm):
        uv = bm.loops.layers.uv.active
        drop = []
        for f in bm.faces:
            u = sum(l[uv].uv.x for l in f.loops) / len(f.loops) * 1024
            v = (1 - sum(l[uv].uv.y for l in f.loops) / len(f.loops)) * 1024
            m = min(u, 1024 - u)
            top = max(l.vert.co.z for l in f.loops) > 1.432 and abs(f.calc_center_median().x) < 0.118
            if (v < 431 and m > 312) or (312 < m < 370 and 428 < v < 648) or top:
                drop.append(f)
        bmesh.ops.delete(bm, geom=drop, context="FACES")
        slit = [e for e in bm.edges if e.is_boundary and 0.95 < e.verts[0].co.z < 1.25 and abs(e.verts[0].co.x) < 0.25]
        for f in bmesh.ops.holes_fill(bm, edges=slit, sides=0)["faces"]:
            f.smooth = True
            for l in f.loops:
                l[uv].uv = (0.5, 0.35)                   # plain cloth
        weights = bm.verts.layers.deform.active
        for v in bm.verts:                               # the hem used to hang on the thighs; tie it to the waist
            if v.co.z < 1.10 and abs(v.co.x) < 0.26:
                k = min(1.0, (1.10 - v.co.z) / 0.16)
                v[weights].clear()
                v[weights][groups["J_Bip_C_Hips"]] = k
                v[weights][groups["J_Bip_C_Spine"]] = 1 - k
        for v in bm.verts:
            if v.co.z < HEM_FROM and abs(v.co.x) < 0.26:
                v.co.z = HEM_FROM - (HEM_FROM - v.co.z) * (HEM_FROM - hem) / (HEM_FROM - 0.848)
                k = min(1.0, (HEM_FROM - v.co.z) / 0.12)
                v.co.x *= 1 - 0.05 * k

    c.edit("Tops", cut)
    bm = bmesh.new()
    bm.from_mesh(c.parts["Tops"].data)
    rim = [v.co.copy() for v in bm.verts if v.is_boundary and v.co.z > 1.36 and abs(v.co.x) < 0.2]
    bm.free()
    return rim


def sweater(c):
    p = Paint(c.tex["M00_006_01_Tops_01"])
    for b in ((360, 765, 425, 895, 9), (600, 765, 665, 895, 9), (290, 690, 332, 925, 5), (692, 690, 734, 925, 5),
              (8, 84, 302, 200, 6), (722, 84, 1016, 200, 6)):
        p.close(*b)                                      # pocket slits, side seams, dropped shoulder seams
    neck = p.box(376, 466, 648, 580)
    p.lum[neck] = np.maximum(p.lum[neck], 0.92)          # hood seam
    x = np.arange(p.lum.shape[1]) / p.k
    rib = np.clip(np.cos(x * 2 * math.pi / 11) * 2, -1, 1) * 0.13 - 0.10
    for y0, y1 in ((934, 981), (402, 447)):
        rows = slice(int(y0 * p.k), int(y1 * p.k))
        if y0 > 900:
            p.lum[rows] += rib
        else:
            side = (x < 312) | (x > 712)
            p.lum[rows] += np.where(side, rib, 0)
    p.ramp([(None, None, "#6A6A7C"), (0.60, 0.72, "#A9A6B2"), (0.77, 0.84, "#FFFFFF")])
    grey = p.image("Hero_Sweater")

    rim = cut_hood(c, HEM)

    def raglan(n, col, rest):
        ax = n.math("ABSOLUTE", rest.outputs[0])
        d = n.math("SUBTRACT", ax, n.math("ADD", 0.072, n.math("MULTIPLY", n.math("SUBTRACT", 1.46, rest.outputs[2]), 0.52)))
        cloth = n.mix(n.step(d, 0.0, 0.0006), lin("#8A2A35"), lin("#2F4A7E"))
        seam = n.step(n.math("ABSOLUTE", d), 0.0024, 0.0006)
        col = n.mix(1.0, col, cloth, "MULTIPLY")
        return n.mix(seam, n.mix(1.0, col, (0.35, 0.32, 0.42), "MULTIPLY"), col), None

    c.paint("Tops", toon("Mat_Hero_Sweater", image=grey, shade=(0.60, 0.50, 0.68), extra=raglan), sub=1)
    c.yoke = toon("Mat_Hero_Yoke", "#FFFFFF", shade=(0.60, 0.50, 0.68), extra=raglan)

    return rim


def shaft(z):                                        # centre and radii of the boot at a height
    t = (z - 0.06) / 0.30
    x = 0.052 + 0.010 * t
    y = 0.036 - 0.036 * min(1, t * 1.2)
    k = 0.047 + 0.016 * max(0, t) ** 0.8
    return x, y, k, k * 1.12


def jeans(c, dark="#1E2A48", low="#34486F", base="#435C8E", high="#5E7AAD"):
    p = Paint(c.tex["M00_001_01_Bottoms_01"])
    p.lum *= 3
    p.ramp([(None, None, dark), (0.10, 0.20, low), (0.24, 0.33, base), (0.40, 0.58, high)])
    c.paint("Bottoms", toon("Mat_Hero_Jeans", image=p.image("Hero_Jeans"), shade=(0.60, 0.62, 0.78)), sub=1)

    def tuck(bm):
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < 0.24], context="FACES")
        for v in bm.verts:                               # gather the trouser legs into the boot tops
            if v.co.z < 0.52:
                x, y, a, b = shaft(min(v.co.z, 0.37))
                s = 1 if v.co.x > 0 else -1
                dx, dy = v.co.x * s - x, v.co.y - y
                k = math.hypot(dx / a, dy / b) / 0.86
                if k > 1:
                    t = float(smooth(0.52, 0.385, v.co.z)) if v.co.z > 0.385 else 1.0
                    k = 1 + (1 / k - 1) * t
                    v.co.x, v.co.y = s * (x + dx * k), y + dy * k

    c.edit("Bottoms", tuck)


def boots(c, base="#7E4E33", top="#9A6642", buckle="#C9CED8"):
    p = Paint(c.tex["M00_001_01_Shoes_01"])
    p.lum *= 3
    p.ramp([(None, None, "#2A1712"), (0.12, 0.24, "#5A3524"), (0.32, 0.42, base), (0.62, 0.75, "#B07B52")])
    c.paint("Shoes", toon("Mat_Hero_Boots", image=p.image("Hero_Boots"), shade=(0.62, 0.52, 0.62)), sub=1)
    leather = toon("Mat_Hero_BootShaft", base, shade=(0.62, 0.52, 0.62))
    cuff = toon("Mat_Hero_BootCuff", top, shade=(0.62, 0.52, 0.62))
    dark = toon("Mat_Hero_Strap", "#3A231B", shade=(0.6, 0.55, 0.7))
    metal = toon("Mat_Hero_Buckle", buckle, shade=(0.55, 0.58, 0.72))

    def leg(side):
        def w(co):
            k = min(1.0, max(0.0, (co.z - 0.09) / 0.07))
            return {f"J_Bip_{side}_LowerLeg": k, f"J_Bip_{side}_Foot": 1 - k}
        return w

    def ring(z, grow=0.0):
        x, y, a, b = shaft(z)
        return V((x, y, z)), (a + grow, b + grow)

    def both(key, geo, mat, **kw):
        c.add(key + "_L", geo, mat, leg("L"), **kw)
        c.add(key + "_R", ([V((-v.x, v.y, v.z)) for v in geo[0]], [f[::-1] for f in geo[1]]), mat, leg("R"), **kw)

    rows = [ring(z, g) for z, g in ((0.055, 0.004), (0.09, 0), (0.118, 0.0035), (0.135, -0.001), (0.158, 0.003), (0.178, -0.001), (0.22, 0), (0.28, 0), (0.345, 0.001))]
    both("BootShaft", tube([r[0] for r in rows], [r[1] for r in rows], up=(0, 1, 0), seg=20), leather)
    rows = [ring(z, g) for z, g in ((0.300, 0.004), (0.296, 0.011), (0.310, 0.014), (0.340, 0.013), (0.362, 0.013), (0.370, 0.008), (0.364, 0.001), (0.340, 0.000))]
    both("BootCuff", tube([r[0] for r in rows], [r[1] for r in rows], up=(0, 1, 0), seg=20, cap=False), cuff)

    def loop(z, tilt, grow):
        x, y, a, b = shaft(z)
        return [(x + math.sin(q) * (a + grow), y - math.cos(q) * (b + grow), z + tilt * math.cos(q)) for q in (2 * math.pi * i / 24 for i in range(24))]

    both("BootStraps", join(tube(loop(0.205, 0.006, 0.002), (0.003, 0.0085), closed=True, seg=8), tube(loop(0.125, -0.012, 0.004), (0.003, 0.0085), closed=True, seg=8)), dark)
    plates = []
    for z, dz in ((0.205, 0), (0.125, 0)):
        x, y, a, b = shaft(z)
        plates.append(tube([(x + a + 0.003, y - 0.011, z), (x + a + 0.006, y - 0.010, z), (x + a + 0.006, y + 0.010, z), (x + a + 0.003, y + 0.011, z)], (0.003, 0.0125), seg=8))
    both("BootBuckles", join(*plates), metal, line=0.7)


def covered(p):
    """Skin hidden by clothes: it would only poke through."""
    return abs(p.x) < 0.57 and (p.z < 1.43 or (p.z < 1.475 and math.hypot(p.x, p.y - 0.012) > 0.070))


HERO_HAIR = ("#141729", "#232A48", "#4E5F96", "#7488C4")
HERO_EYES = ("#2B120C", "#8A4316", "#E08A22", "#FFD36B")


def face(c, hair_ramp=HERO_HAIR, eye_ramp=HERO_EYES, brow="#1D2340", mood=()):
    hair = Paint(c.tex["F00_000_Hair_00"])
    hair.ramp([(None, None, hair_ramp[0]), (0.105, 0.135, hair_ramp[1]), (0.175, 0.215, hair_ramp[2]), (0.255, 0.29, hair_ramp[3])])
    c.paint("Hair", toon("Mat_Hero_Hair", image=hair.image("Hero_Hair"), shade=(0.66, 0.62, 0.78), edge=0.36), line=0.75, sub=1)

    eye = Paint(c.tex["M00_000_00_EyeIris_00"])
    eye.ramp([(None, None, eye_ramp[0]), (0.10, 0.17, eye_ramp[1]), (0.22, 0.34, eye_ramp[2]), (0.42, 0.60, eye_ramp[3])])
    c.paint("EyeIris", toon("Mat_Hero_Iris", image=eye.image("Hero_Iris"), lit=True, alpha=True), line=0)
    c.paint("EyeHighlight", toon("Mat_Hero_EyeLight", image=c.tex["M00_000_00_EyeHighlight_00"], lit=True, alpha=True), line=0)
    c.paint("EyeWhite", toon("Mat_Hero_EyeWhite", image=c.tex["M00_000_00_EyeWhite_00"], lit=True), line=0)
    for key, flat in (("FaceEyelash", "#1C1420"), ("FaceEyeline", "#2E1A22"), ("FaceBrow", brow)):
        tex = c.tex[f"M00_000_00_{key}_00"]
        p = Paint(tex)                                   # solid ink: the soft strokes have white fringes
        p.a[..., :3] = srgb(flat)
        tex = p.image("Hero_" + key)
        c.paint(key, toon("Mat_Hero_" + key, image=tex, lit=True, alpha=True), line=0)
    c.paint("FaceMouth", toon("Mat_Hero_Mouth", image=c.tex["M00_000_00_FaceMouth_00"], lit=True), line=0)
    c.parts["EyeExtra"].hide_render = True

    skin = (0.88, 0.63, 0.60)
    p = Paint(c.tex["M00_000_00_Face_00"])
    for y0, y1 in ((430, 640),):                         # calm the red make-up around the eyes
        q = p.a[p.box(180, y0, 844, y1)]
        q[..., 1] = np.maximum(q[..., 1], q[..., 0] - 0.13)
        q[..., 2] = np.maximum(q[..., 2], q[..., 0] - 0.23)
    c.paint("Face", toon("Mat_Hero_Face", image=p.image("Hero_Face"), shade=skin, lit=True), line=0.7)

    def neck(n, col, rest):                              # the head always shades the throat
        z = rest.outputs[2]
        near = n.math("LESS_THAN", n.math("ABSOLUTE", rest.outputs[0]), 0.09)
        t = n.math("MULTIPLY", n.math("MULTIPLY", n.step(z, 1.463, 0.004), n.math("LESS_THAN", z, 1.56)), near)
        scalp = n.step(z, 1.590, 0.002)                  # hair colour wherever the locks leave a gap
        return n.mix(scalp, col, lin(hair_ramp[1])), n.math("SUBTRACT", 1.0, t)

    c.paint("Body", toon("Mat_Hero_Skin", image=c.tex["M00_001_00_Body_00"], shade=skin, extra=neck), line=0.8, sub=1)
    for key in ("FaceBrow", "FaceEyelash", "FaceEyeline", "EyeWhite", "Face", "FaceMouth", "EyeIris", "EyeHighlight"):
        ks = c.parts[key].data.shape_keys
        if ks:
            for k in ks.key_blocks:
                for tail, v in mood:
                    if k.name.endswith(tail):
                        k.value = v


def glasses(c):
    frame = toon("Mat_Hero_Glasses", "#1B1D28", lit=True)
    y = lambda x: -0.1285 + 3.4 * x * x
    z0 = 1.603
    parts = []
    for s in (1, -1):
        rim = []
        for i in range(28):
            q = 2 * math.pi * i / 28
            px = math.copysign(abs(math.cos(q)) ** 0.55, math.cos(q)) * 0.0345
            pz = math.copysign(abs(math.sin(q)) ** 0.55, math.sin(q)) * 0.0225
            px *= 1 + 0.06 * (pz / 0.0225)
            rim.append((s * (0.0445 + px), y(0.0445 + px), z0 + pz))
        parts.append(tube(rim, 0.0021, closed=True, seg=8))
        parts.append(tube([(s * 0.0800, y(0.0800), z0 + 0.010), (s * 0.0880, -0.095, z0 + 0.011), (s * 0.0935, -0.060, z0 + 0.010), (s * 0.0965, -0.005, z0 + 0.008)], 0.0015, seg=8))
    parts.append(tube([(-0.0105, y(0.0105), z0 + 0.006), (-0.004, y(0) - 0.001, z0 + 0.0095), (0.004, y(0) - 0.001, z0 + 0.0095), (0.0105, y(0.0105), z0 + 0.006)], 0.0016, seg=8))
    c.add("Glasses", join(*parts), frame, "J_Bip_C_Head", line=0)


def collar(c, rim, color="#2F4A7E"):
    """Close the shoulders up to the neck, then a ribbed crew collar."""
    n = 40
    body, cloth = c.surface("Body"), c.surface("Tops")
    mid = V((0, 0.012, 0))
    ang = [math.atan2(v.x, -(v.y - mid.y)) for v in rim]
    outer, inner = [], []
    for i in range(n):
        q = 2 * math.pi * i / n
        w = [math.exp(-(((a - q + math.pi) % (2 * math.pi) - math.pi) / 0.16) ** 2) for a in ang]
        outer.append(sum((v * k for v, k in zip(rim, w)), V()) / sum(w))
        d = V((math.sin(q), -math.cos(q), 0))
        z = 1.462 - 0.024 * math.cos(q)
        hit = body.ray_cast(mid + d * 0.4 + V((0, 0, z)), -d)[0]
        rad = min((hit - mid - V((0, 0, z))).length, 0.085)
        inner.append((d, rad, z))
    for ring in (outer,):
        m = [V(((p.x - ring[-i % n].x) / 2, (p.y + ring[-i % n].y) / 2, (p.z + ring[-i % n].z) / 2)) for i, p in enumerate(ring)]
        outer = m
    rad = [sum(inner[(i + k) % n][1] for k in range(-3, 4)) / 7 for i in range(n)]
    neck = [mid + d * (rad[i] + 0.007) + V((0, 0, z)) for i, (d, _, z) in enumerate(inner)]
    drop = lambda p: cloth.ray_cast(V((p.x, p.y, 1.60)), V((0, 0, -1)))[0]
    step = []                                            # height difference to the sweater at its edge, faded out toward the neck
    for a, b in zip(outer, neck):
        q = a.lerp(b, -0.08)
        hit = drop(q)
        step.append(hit.z - q.z if hit and abs(hit.z - q.z) < 0.03 else 0.0)
    step = [sum(step[(i + k) % n] for k in range(-2, 3)) / 5 for i in range(n)]
    vs, fs, rows = [], [], 9
    for j in range(rows):
        t = j / (rows - 1) * 1.55 - 0.55                 # tuck the first ring under the sweater edge
        for i, (a, b) in enumerate(zip(outer, neck)):
            p = a.lerp(b, t)
            p.z += step[i] * (1 - max(0, t))
            p.z += 0.007 * math.sin(math.pi * max(0, t)) + (0.0025 if t > 0 else 0.016 * t)
            hit = drop(p)
            if t < 0.15 and hit and hit.z > 1.33:        # lie just under the sweater so both agree on the seam
                p.z = hit.z - 0.0012
            vs.append(p)
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rows - 1) for i in range(n)]
    weights = lambda co: {"J_Bip_C_UpperChest": 0.8, "J_Bip_C_Neck": 0.2}
    tops = c.parts["Tops"]
    names = {g.index: g.name for g in tops.vertex_groups}
    near = KDTree(len(tops.data.vertices))
    for v in tops.data.vertices:
        near.insert(v.co, v.index)
    near.balance()

    def chest(co):                                       # follow the sweater at its edge, the chest at the neck
        out = {}
        hits = near.find_n(co, 4)
        total = sum(1 / (d + 0.002) for _, _, d in hits)
        for _, i, d in hits:
            for g in tops.data.vertices[i].groups:
                out[names[g.group]] = out.get(names[g.group], 0) + g.weight / (d + 0.002) / total
        k = float(smooth(0.030, 0.004, near.find(co)[2]))
        out = {n: w * k for n, w in out.items()}
        out["J_Bip_C_UpperChest"] = out.get("J_Bip_C_UpperChest", 0) + 1 - k
        return out

    c.add("Yoke", (vs, fs), c.yoke, chest, line=0.0)

    navy = toon("Mat_Hero_Collar", color, shade=(0.60, 0.50, 0.68))
    path = []
    for i in range(n * 3):
        a, b = neck[i // 3], neck[(i // 3 + 1) % n]
        path.append(a.lerp(b, i % 3 / 3) + V((0, 0, 0.006)))
    radii = [(0.0062 + 0.0010 * (i % 2), 0.0125 + 0.0005 * (i % 2)) for i in range(len(path))]
    c.add("Collar", tube(path, radii, closed=True, seg=10), navy, weights)


def belt_and_sword(c):
    leather = toon("Mat_Hero_Belt", "#6B4028", shade=(0.6, 0.52, 0.64))
    dark = toon("Mat_Hero_Scabbard", "#2C2230", shade=(0.6, 0.58, 0.75), rim=0.4)
    steel = toon("Mat_Sword_Steel", "#D5DCE8", shade=(0.60, 0.64, 0.80), edge=0.5)
    gold = toon("Mat_Sword_Guard", "#D9A441", shade=(0.62, 0.45, 0.50))
    grip = toon("Mat_Sword_Grip", "#5B2430", shade=(0.6, 0.52, 0.66))
    bvh = c.surface("Bottoms")
    n, path = 40, []
    for i in range(n):
        q = 2 * math.pi * i / n
        d = V((math.sin(q), -math.cos(q), 0))
        z = 0.945 - 0.018 * math.sin(q)
        hit = bvh.ray_cast(V((0, 0, z)) + d * 0.5, -d)[0]
        path.append(hit + d * 0.006)
    path = [(path[i - 1] + path[i] * 2 + path[(i + 1) % n]) / 4 for i in range(n)]
    hips = "J_Bip_C_Hips"
    c.add("Belt", tube(path, (0.005, 0.0165), closed=True, seg=10), leather, hips)
    f = path[0]
    c.add("BeltBuckle", box((f.x, f.y - 0.006, f.z), (0.046, 0.010, 0.040)), gold, hips, sub=1)
    r = path[n - 7]
    c.add("Pouch", join(box((r.x - 0.006, r.y - 0.016, r.z - 0.032), (0.066, 0.042, 0.070), 0.3), box((r.x - 0.006, r.y - 0.024, r.z - 0.012), (0.071, 0.038, 0.034), 0.35)), leather, hips)
    c.add("PouchStud", box((r.x - 0.006, r.y - 0.046, r.z - 0.024), (0.012, 0.006, 0.012), 0.5), gold, hips, line=0.6)

    s = path[11]
    a, d = V((s.x + 0.022, s.y - 0.02, s.z + 0.01)), V((0.10, 0.60, -0.79)).normalized()
    side = (lambda t, w, h: (a + d * t, (w, h)))
    rows = [side(t, w, h) for t, w, h in ((-0.02, 0.011, 0.029), (0.0, 0.012, 0.031), (0.40, 0.010, 0.026), (0.70, 0.008, 0.019))]
    c.add("Scabbard", tube([q[0] for q in rows], [q[1] for q in rows], seg=12), dark, hips)
    rows = [[side(t, w, h) for t, w, h in band] for band in (((-0.028, 0.0135, 0.033), (0.030, 0.0135, 0.033)), ((0.60, 0.0105, 0.0235), (0.70, 0.0095, 0.0205), (0.725, 0.004, 0.008)))]
    c.add("ScabbardMetal", join(*[tube([q[0] for q in b], [q[1] for q in b], seg=12) for b in rows]), gold, hips)

    # The sword is modelled in the closed right hand of the T pose: grip along Y, blade toward the thumb side.
    h = V((-0.692, -0.030, 1.366))
    hand = "J_Bip_R_Hand"
    L, W = 0.86, 0.027
    vs, fs = [], []
    for t, w in ((0.055, 1.0), (0.30, 0.93), (0.62, 0.84), (0.80, 0.74), (L, 0.0)):
        w = max(w * W, 0.0006)
        for x, z in ((0, w), (0.0052, w * 0.30), (0.0036, 0), (0.0052, -w * 0.30), (0, -w), (-0.0052, -w * 0.30), (-0.0036, 0), (-0.0052, w * 0.30)):
            k = 1 if t < L else 0.05
            vs.append(h + V((x * k, -t, z)))
    fs = [(i * 8 + k, i * 8 + (k + 1) % 8, i * 8 + 8 + (k + 1) % 8, i * 8 + 8 + k) for i in range(4) for k in range(8)] + [tuple(range(8)), tuple(range(32, 40))]
    c.add("Blade", (vs, fs), steel, hand, sub=0, flat=True)
    c.add("Guard", join(tube([h + V((0, -0.062 - 0.016 * abs(t) ** 2, 0.100 * t)) for t in (-1, -0.75, -0.4, 0, 0.4, 0.75, 1)], [(0.010, 0.010), (0.008, 0.008), (0.008, 0.009), (0.012, 0.014), (0.008, 0.009), (0.008, 0.008), (0.010, 0.010)], up=(1, 0, 0), seg=12),
                        tube([h + V((0, y, 0)) for y in (0.072, 0.078, 0.092, 0.106, 0.112)], [0.008, 0.016, 0.0195, 0.016, 0.006], seg=14)), gold, hand)
    c.add("Grip", tube([h + V((0, -0.055 + 0.0081 * i, 0)) for i in range(17)], [(0.0105 + 0.0012 * (i % 2), 0.0125 + 0.0012 * (i % 2)) for i in range(17)], seg=12), grip, hand)


def fist(side, curl):
    s = -1 if side == "R" else 1
    t = {f"J_Bip_{side}_{f}{k}": [("y", s * a * curl)] for f in ("Index", "Middle", "Ring", "Little") for k, a in ((1, 62), (2, 88), (3, 62))}
    t[f"J_Bip_{side}_Thumb1"] = [("x", 40 * curl), ("z", s * 18 * curl)]
    t[f"J_Bip_{side}_Thumb2"] = [("z", s * 42 * curl)]
    t[f"J_Bip_{side}_Thumb3"] = [("z", s * 48 * curl)]
    return t


IDLE = {
    "J_Bip_C_Hips": [("z", -14)], "J_Bip_C_Spine": [("x", 3), ("z", 4)], "J_Bip_C_UpperChest": [("z", 5)], "J_Bip_C_Neck": [("z", 3)], "J_Bip_C_Head": [("x", -2), ("z", 3)],
    "J_Bip_R_Shoulder": [("y", -6)], "J_Bip_R_UpperArm": [("y", -58), ("x", 6)], "J_Bip_R_LowerArm": [("z", 26)], "J_Bip_R_Hand": [("x", 14), ("z", -52)],
    "J_Bip_L_Shoulder": [("y", 6)], "J_Bip_L_UpperArm": [("y", 64), ("x", 8)], "J_Bip_L_LowerArm": [("z", -30)], "J_Bip_L_Hand": [("x", 8)],
    "J_Bip_L_UpperLeg": [("x", -14), ("y", -5)], "J_Bip_L_LowerLeg": [("x", 14)], "J_Bip_L_Foot": [("x", 0)],
    "J_Bip_R_UpperLeg": [("x", 12), ("y", 9)], "J_Bip_R_LowerLeg": [("x", 10)], "J_Bip_R_Foot": [("x", -18), ("y", -6)],
    **fist("R", 1.0), **fist("L", 0.42),
}
READY = {
    **IDLE,
    "J_Bip_C_Hips": [("x", 8), ("z", -30)], "J_Bip_C_Spine": [("x", 10), ("z", 6)], "J_Bip_C_UpperChest": [("x", 4), ("z", 6)], "J_Bip_C_Head": [("x", -14), ("z", 16)],
    "J_Bip_R_Shoulder": [("y", 8)], "J_Bip_R_UpperArm": [("y", 14), ("z", 4)], "J_Bip_R_LowerArm": [("y", 62), ("z", 14)], "J_Bip_R_Hand": [("z", -58)],
    "J_Bip_L_UpperArm": [("y", 44), ("z", 26)], "J_Bip_L_LowerArm": [("z", -46)],
    "J_Bip_L_UpperLeg": [("x", -52), ("y", -8)], "J_Bip_L_LowerLeg": [("x", 58)], "J_Bip_L_Foot": [("x", -14)],
    "J_Bip_R_UpperLeg": [("x", 26), ("y", 12)], "J_Bip_R_LowerLeg": [("x", 24)], "J_Bip_R_Foot": [("x", -24)],
}


def swing(side, down, forward, bend, hand=()):
    """Arm in the T pose axes: lowered, swung forward, elbow bent."""
    k = 1 if side == "L" else -1
    return {f"J_Bip_{side}_UpperArm": [("y", k * down), ("x", -forward)], f"J_Bip_{side}_LowerArm": [("z", -k * bend)], f"J_Bip_{side}_Hand": list(hand)}


def leg(side, forward, knee, foot=None, out=4):
    k = 1 if side == "L" else -1
    return {f"J_Bip_{side}_UpperLeg": [("x", -forward), ("y", -k * out)], f"J_Bip_{side}_LowerLeg": [("x", knee)],
            f"J_Bip_{side}_Foot": [("x", forward - knee if foot is None else foot)]}


def hero_clips(c):
    fists = {**fist("R", 1.0), **fist("L", 0.42)}
    still = (0, 0, 0)
    breath = {**IDLE, "J_Bip_C_Spine": [("x", 5), ("z", 4)], "J_Bip_C_UpperChest": [("x", 2), ("z", 5)], "J_Bip_C_Head": [("x", -4), ("z", 3)],
              "J_Bip_R_Shoulder": [("y", -2)], "J_Bip_L_Shoulder": [("y", 2)], "J_Bip_L_LowerArm": [("z", -35)],
              "J_Bip_L_UpperLeg": [("x", -17), ("y", -5)], "J_Bip_L_LowerLeg": [("x", 20)], "J_Bip_L_Foot": [("x", -3)],
              "J_Bip_R_UpperLeg": [("x", 10), ("y", 9)], "J_Bip_R_LowerLeg": [("x", 16)], "J_Bip_R_Foot": [("x", -22), ("y", -6)]}
    c.clip("Hero_Idle", {1: (IDLE, still, 0), 19: (breath, still, 0), 36: (IDLE, still, 0)})

    def run(q):
        s = math.sin(q)

        def step(side, a):
            up = max(0.0, math.cos(a))
            return leg(side, 46 * math.sin(a) + 10, 16 + 78 * up, 4 - 22 * max(0, -math.sin(a)) * -1 - 8 * up, 2)
        pose = {**fists, **step("L", q), **step("R", q + math.pi),
                "J_Bip_C_Hips": [("x", 12), ("z", -9 * s)], "J_Bip_C_Spine": [("x", 6), ("z", 6 * s)], "J_Bip_C_UpperChest": [("x", 4), ("z", 13 * s)], "J_Bip_C_Head": [("x", -14), ("z", -9 * s)],
                **swing("L", 66, -48 * s + 4, 82), **swing("R", 50, 14 * s - 34, 30, [("z", -84)])}
        return pose, still, 0.055 * abs(math.cos(q)) ** 2
    c.clip("Hero_Run", {1 + round(i * 2.5): run(i * math.pi / 4) for i in range(9)})

    wind = {**fists, "J_Bip_C_Hips": [("z", -26)], "J_Bip_C_Spine": [("x", 2), ("z", -12)], "J_Bip_C_UpperChest": [("x", -4), ("z", -20)], "J_Bip_C_Head": [("z", 44)],
            "J_Bip_R_Shoulder": [("y", 8)], "J_Bip_R_UpperArm": [("y", 14), ("z", -26)], "J_Bip_R_LowerArm": [("z", 62)], "J_Bip_R_Hand": [("z", -98)],
            **swing("L", 48, 46, 60), **leg("L", 34, 44, out=8), **leg("R", -14, 26, out=12)}
    hit = {**fists, "J_Bip_C_Hips": [("x", 8), ("z", 10)], "J_Bip_C_Spine": [("x", 8), ("z", 6)], "J_Bip_C_UpperChest": [("x", 6), ("z", 8)], "J_Bip_C_Head": [("x", -16), ("z", -20)],
           "J_Bip_R_Shoulder": [("z", 10)], "J_Bip_R_UpperArm": [("y", -16), ("z", 52)], "J_Bip_R_LowerArm": [("z", 14)], "J_Bip_R_Hand": [("z", -78)],
           **swing("L", 44, -34, 46), **leg("L", 56, 60, out=6), **leg("R", -34, 22, out=8)}
    through = {**hit, "J_Bip_C_Hips": [("x", 10), ("z", 24)], "J_Bip_C_Spine": [("x", 10), ("z", 14)], "J_Bip_C_UpperChest": [("x", 6), ("z", 20)], "J_Bip_C_Head": [("x", -18), ("z", -48)],
               "J_Bip_R_UpperArm": [("y", -30), ("z", 86)], "J_Bip_R_LowerArm": [("z", 40)], "J_Bip_R_Hand": [("z", -62)],
               **swing("L", 50, -52, 40), **leg("L", 62, 68, out=6), **leg("R", -40, 20, out=8)}
    c.clip("Hero_Slash", {1: (IDLE, still, 0), 4: (wind, (0, 0.05, 0), 0), 5: (wind, (0, 0.05, 0), 0), 6: (hit, (0, -0.10, 0), 0), 7: (through, (0, -0.12, 0), 0),
                          12: (through, (0, -0.12, 0), 0), 18: (IDLE, still, 0)})

    dash = {**fists, "J_Bip_C_Hips": [("x", 36), ("z", -8)], "J_Bip_C_Spine": [("x", 10)], "J_Bip_C_UpperChest": [("x", 6), ("z", 8)], "J_Bip_C_Neck": [("x", -14)], "J_Bip_C_Head": [("x", -26)],
            **swing("L", 56, -46, 26), **swing("R", 52, -46, 12, [("z", -90)]),
            **leg("L", 104, 84, -10, 4), **leg("R", 6, 34, 34, 4)}
    c.clip("Hero_Dash", {1: (IDLE, still, 0), 4: (dash, (0, -0.06, 0), 0.04), 9: (dash, (0, -0.06, 0), 0.04), 12: (IDLE, still, 0)})


def main():
    c = Character(os.path.join(OUT, "Source", "HairSample_Male.vrm"))
    c.head = 1.10
    print("[anime] parts", {k: len(o.data.polygons) for k, o in c.parts.items()})
    for k in ("Tops", "Bottoms", "Shoes", "Body", "Hair"):
        c.weld(k)
    rim = sweater(c)
    jeans(c)
    face(c)
    boots(c)
    glasses(c)
    collar(c, rim)
    c.edit("Body", lambda bm: bmesh.ops.delete(bm, geom=[f for f in bm.faces if covered(f.calc_center_median())], context="FACES"))
    belt_and_sword(c)
    c.outlines()
    c.studio()
    if SHOTS:
        for name, pose, move in (("idle", IDLE, (0, 0, -0.015)), ("ready", READY, (0, 0, -0.10))):
            c.pose(pose, move)
            j = os.path.join(SHOTS, name)
            c.shot(j + "_front.png", (0, 0, 0.90), 1.95, -12)
            if name == "idle":
                c.shot(j + "_face.png", (0, -0.02, 1.58), 0.46, -28, 4)
                c.shot(j + "_back.png", (0, 0, 0.90), 1.95, 155)
                c.shot(j + "_side.png", (0, 0, 0.90), 1.95, 70)
            if name == "idle":
                c.shot(j + "_eye.png", (0, -0.02, 1.625), 0.20, -14, 2, (1000, 700))
            c.pose({**pose, "J_Bip_C_Neck": [("x", -10)], "J_Bip_C_Head": [("x", -16)] + pose["J_Bip_C_Head"][1:]}, move)
            c.shot(j + "_game.png", (0, 0, 0.90), 2.2, 40, 38)
    hero_clips(c)
    c.pose(IDLE)
    c.ground()
    tris = 0
    dg = bpy.context.evaluated_depsgraph_get()
    for o in c.parts.values():
        me = o.evaluated_get(dg).to_mesh()
        tris += len(me.loop_triangles)
    print("[anime] triangles with outline", tris)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Hero_Miscast_Anime.blend"), compress=True)
    print("[anime] DONE")


if __name__ == "__main__":
    main()
