"""NPC_Merchant on the VRoid anime base: olive field jacket, scarf, chest pack (Item Box) and the cafe camera."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_hero_anime as kit
from anime_base import *

SHOTS = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
OLIVE, SHADE = "#74804A", (0.60, 0.58, 0.66)
CHEST = "J_Bip_C_UpperChest"


def tousle(c):
    """Same base hair, another cut: mirrored parting, no cowlick, lifted fringe, tips flicked outward."""
    def fn(bm):
        seen, mid = set(), V((0, 0.0, 1.655))
        for v in list(bm.verts):
            if v in seen:
                continue
            lock, todo = [], [v]
            seen.add(v)
            while todo:
                a = todo.pop()
                lock.append(a)
                for e in a.link_edges:
                    b = e.other_vert(a)
                    if b not in seen:
                        seen.add(b)
                        todo.append(b)
            top = max(p.co.z for p in lock)
            low = min(p.co.z for p in lock)
            center = sum((p.co for p in lock), V()) / len(lock)
            if low > 1.735:                              # the cowlick
                bmesh.ops.delete(bm, geom=lock, context="VERTS")
                continue
            turn = 0.16 * math.sin(center.x * 57 + center.y * 91)
            for p in lock:
                t = (top - p.co.z) / max(0.02, top - low)
                d = p.co - mid
                flat = V((d.x, d.y, 0))
                if center.y < -0.05:                     # fringe up off the eyes
                    p.co.z += 0.020 * t * t
                    p.co.x += 0.016 * t * t
                p.co += flat.normalized() * (0.004 + 0.020 * t ** 3)
                p.co.x += turn * 0.10 * t * t
                p.co.z += 0.006 + 0.008 * t ** 3
        for v in bm.verts:
            v.co.x = -v.co.x
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    c.edit("Hair", fn)


def jacket(c):
    p = Paint(c.tex["M00_006_01_Tops_01"])
    neck = p.box(376, 466, 648, 580)
    p.lum[neck] = np.maximum(p.lum[neck], 0.92)
    p.ramp([(None, None, "#62626E"), (0.60, 0.72, "#A6A4AE"), (0.77, 0.84, "#FFFFFF")])
    rim = kit.cut_hood(c, 0.885)

    def cloth(n, col, rest):                             # open front over a cream shirt, with a stitched edge
        ax = n.math("ABSOLUTE", rest.outputs[0])
        d = n.math("SUBTRACT", ax, n.math("ADD", 0.034, n.math("MULTIPLY", n.math("MAXIMUM", n.math("SUBTRACT", rest.outputs[2], 1.12), 0.0), 0.16)))
        front = n.math("LESS_THAN", rest.outputs[1], -0.02)
        shirt = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.step(d, 0.0, 0.0006)), front)
        edge = n.math("MULTIPLY", n.step(n.math("ABSOLUTE", d), 0.0030, 0.0006), 1.0)
        stitch = n.step(n.math("ABSOLUTE", n.math("SUBTRACT", d, 0.017)), 0.0016, 0.0006)
        line = n.math("MULTIPLY", n.math("SUBTRACT", 1.0, n.math("MULTIPLY", edge, stitch)), front)
        out = n.mix(1.0, col, n.mix(shirt, lin(OLIVE), lin("#F0E3CB")), "MULTIPLY")
        return n.mix(line, out, lin("#363B26")), None

    c.paint("Tops", toon("Mat_Merchant_Jacket", image=p.image("Merchant_Jacket"), shade=SHADE, extra=cloth), sub=1)
    c.yoke = toon("Mat_Merchant_Yoke", "#FFFFFF", shade=SHADE, extra=cloth)
    kit.collar(c, rim, "#F0E3CB")
    dark = toon("Mat_Merchant_Cuff", "#59633A", shade=SHADE)
    for side, s in (("L", 1), ("R", -1)):                # rolled cuffs
        x = [0.560, 0.566, 0.585, 0.612, 0.618, 0.612]
        r = [0.047, 0.053, 0.055, 0.055, 0.050, 0.040]
        c.add("Cuff_" + side, tube([(s * a, -0.022, 1.394) for a in x], r, seg=20, cap=False), dark, f"J_Bip_{side}_LowerArm")


def scarf(c):
    wool = toon("Mat_Merchant_Scarf", "#E3A23B", shade=(0.74, 0.52, 0.50))
    loops = []
    for k, (z, rx, ry, w) in enumerate(((1.462, 0.088, 0.086, 0.030), (1.428, 0.112, 0.104, 0.030))):
        path, radii = [], []
        for i in range(48):
            a = 2 * math.pi * i / 48
            path.append((rx * math.sin(a), 0.006 - ry * math.cos(a) - 0.012 * max(0, math.cos(a)), z - 0.030 * math.cos(a) + 0.008 * math.sin(2 * a + k * 2)))
            f = 1 + 0.10 * math.sin(7 * a + k)
            radii.append((0.024 * f, w * (1 + 0.08 * math.sin(5 * a + 1))))
        loops.append(tube(path, radii, closed=True, seg=14))
    c.add("Scarf", join(*loops), wool, lambda co: {CHEST: 0.7, "J_Bip_C_Neck": 0.3})
    c.add("ScarfTail", tube([(0.052, -0.098, 1.435), (0.092, -0.150, 1.360), (0.104, -0.158, 1.270), (0.112, -0.156, 1.180), (0.122, -0.150, 1.090), (0.126, -0.146, 1.070)],
                            [(0.026, 0.014), (0.036, 0.013), (0.042, 0.010), (0.045, 0.009), (0.047, 0.008), (0.046, 0.004)], up=(0, 1, 0), seg=14), wool, CHEST)
    stripe = toon("Mat_Merchant_ScarfStripe", "#B8562F", shade=(0.70, 0.55, 0.60))
    for i, z in enumerate((1.150, 1.122)):
        x = 0.1155 + 0.004 * i
        c.add(f"ScarfStripe{i}", tube([(x, -0.1535, z + 0.006), (x + 0.001, -0.153, z - 0.006)], (0.0475, 0.0098), up=(0, 1, 0), seg=14, cap=False), stripe, CHEST, line=0)


def pack(c):
    leather = toon("Mat_Merchant_Pack", "#8A5A38", shade=(0.62, 0.52, 0.62))
    flap = toon("Mat_Merchant_PackFlap", "#6E442B", shade=(0.62, 0.52, 0.62))
    brass = toon("Mat_Merchant_Brass", "#E0AC45", shade=(0.64, 0.47, 0.48))
    navy = toon("Mat_Merchant_Bedroll", "#35568C", shade=(0.60, 0.56, 0.74))
    paper = toon("Mat_Merchant_Paper", "#EFE2C6", shade=(0.70, 0.64, 0.72))
    red = toon("Mat_Merchant_Ribbon", "#B8562F", shade=(0.70, 0.55, 0.60))
    glow = toon("Mat_Merchant_Glow", "#7DF0F2", lit=True)
    y = 0.250
    c.add("PackBody", box((0, y, 1.190), (0.330, 0.190, 0.390), 0.12), leather, CHEST)
    c.add("PackFlap", join(tube([(-0.170, y, 1.372), (0.170, y, 1.372)], (0.103, 0.060), seg=20), box((0, y + 0.012, 1.310), (0.342, 0.200, 0.150), 0.12)), flap, CHEST)
    rails = [box((x, y + d, 1.190), (0.030, 0.030, 0.400), 0.25) for x in (-0.158, 0.158) for d in (-0.088, 0.092)]
    rails += [box((0, y + 0.096, z), (0.330, 0.024, 0.026), 0.25) for z in (1.012,)]
    seal = [(0.050 * math.cos(a), y + 0.120, 1.235 + 0.050 * math.sin(a)) for a in (2 * math.pi * i / 24 for i in range(24))]
    c.add("PackBrass", join(*rails, tube(seal, 0.0085, closed=True, seg=8, up=(0, 1, 0))), brass, CHEST)
    c.add("PackSeal", tube([(0, y + 0.108, 1.235), (0, y + 0.120, 1.235), (0, y + 0.126, 1.235)], [0.040, 0.040, 0.026], up=(1, 0, 0), seg=20), glow, CHEST, line=0)
    c.add("Bedroll", tube([(-0.232, y, 1.492), (-0.226, y, 1.492), (0.226, y, 1.492), (0.232, y, 1.492)], [0.050, 0.064, 0.064, 0.050], seg=24), navy, CHEST)
    belts = [tube([(x, y + 0.067 * math.cos(a), 1.492 + 0.067 * math.sin(a)) for a in (2 * math.pi * i / 24 for i in range(24))], (0.0035, 0.012), closed=True, seg=8, up=(1, 0, 0)) for x in (-0.13, 0.13)]
    c.add("BedrollBelts", join(*belts), flap, CHEST)
    c.add("Scroll", tube([(-0.200, y + 0.02, 1.07), (-0.200, y + 0.02, 1.33)], 0.028, up=(0, 1, 0), seg=18), paper, CHEST)
    c.add("ScrollRibbon", tube([(-0.200, y + 0.02, 1.185), (-0.200, y + 0.02, 1.215)], 0.031, up=(0, 1, 0), seg=18), red, CHEST, line=0.6)
    lamp = [(1.105, 0.020), (1.112, 0.036), (1.125, 0.036), (1.127, 0.028), (1.185, 0.028), (1.187, 0.036), (1.198, 0.034), (1.215, 0.012)]
    c.add("Lantern", join(tube([(0.212, y, z) for z, _ in lamp[:3]], [q for _, q in lamp[:3]], up=(0, 1, 0)), tube([(0.212, y, z) for z, _ in lamp[5:]], [q for _, q in lamp[5:]], up=(0, 1, 0)),
                          tube([(0.180, y, 1.265), (0.205, y, 1.258), (0.212, y, 1.213)], 0.004, up=(0, 1, 0), seg=8)), brass, CHEST)
    c.add("LanternGlass", tube([(0.212, y, 1.124), (0.212, y, 1.188)], 0.029, up=(0, 1, 0), seg=16), glow, CHEST, line=0.6)

    top = c.surface("Tops", "Yoke")
    straps = []
    for s in (1, -1):
        path = [V((s * 0.118, 0.165, 1.40)), V((s * 0.118, 0.115, 1.455))]
        for x, py in ((0.118, 0.055), (0.119, 0.0), (0.121, -0.045)):
            hit = top.ray_cast(V((s * x, py, 1.7)), V((0, 0, -1)))[0]
            path.append(hit + V((0, 0, 0.013)))
        for x, z in ((0.126, 1.36), (0.132, 1.30), (0.138, 1.23), (0.146, 1.16)):
            hit = top.ray_cast(V((s * x, -0.5, z)), V((0, 1, 0)))[0]
            path.append(hit + V((0, -0.009, 0)))
        path += [V((s * 0.182, 0.0, 1.09)), V((s * 0.165, 0.150, 1.05))]
        straps.append(tube(path, (0.017, 0.0055), up=(0, -0.7, 0.7), seg=10))
    c.add("PackStraps", join(*straps), flap, c.like("Tops"))


def camera(c):
    """The gold-trimmed camera hangs on the chest, lens forward."""
    body = toon("Mat_Merchant_Camera", "#2B2A36", shade=(0.62, 0.60, 0.78))
    silver = toon("Mat_Merchant_CameraTop", "#D3D8E2", shade=(0.60, 0.62, 0.78))
    gold = toon("Mat_Merchant_CameraRing", "#E8B64C", shade=(0.64, 0.47, 0.48))
    glass = toon("Mat_Merchant_Lens", "#5CC9E8", lit=True)
    strap = toon("Mat_Merchant_CameraStrap", "#4A2D20", shade=(0.62, 0.55, 0.66))
    top = c.surface("Tops")
    z = 1.165
    y = top.ray_cast(V((-0.01, -0.5, z)), V((0, 1, 0)))[0].y - 0.032
    x = -0.022
    c.add("CameraBody", box((x, y, z), (0.128, 0.050, 0.076), 0.16), body, CHEST)
    c.add("CameraTop", join(box((x, y, z + 0.041), (0.130, 0.052, 0.018), 0.25), box((x, y, z + 0.056), (0.046, 0.044, 0.022), 0.3), tube([(x - 0.046, y, z + 0.046), (x - 0.046, y, z + 0.060)], 0.009, up=(0, 1, 0), seg=12)), silver, CHEST)
    ring = lambda a, b, r: tube([(x, y - a, z - 0.002), (x, y - b, z - 0.002)], r, up=(0, 0, 1), seg=24)
    c.add("CameraBarrel", ring(0.022, 0.052, 0.031), body, CHEST)
    c.add("CameraRing", join(ring(0.024, 0.031, 0.0345), ring(0.049, 0.054, 0.0325)), gold, CHEST, line=0.5)
    c.add("CameraLens", ring(0.050, 0.0555, 0.024), glass, CHEST, line=0)
    cords = []
    for s in (1, -1):
        cords.append(tube([(x + s * 0.064, y, z + 0.030), (x + s * 0.072, y - 0.002, z + 0.09), (s * 0.078, y + 0.006, z + 0.17), (s * 0.082, -0.100, 1.400), (s * 0.080, -0.050, 1.445)], (0.0055, 0.0025), up=(0, -1, 0), seg=8))
    c.add("CameraStrap", join(*cords), strap, CHEST, line=0.7)


STAND = {
    "J_Bip_C_Hips": [("z", 8)], "J_Bip_C_Spine": [("x", 2), ("y", 2)], "J_Bip_C_UpperChest": [("x", 2), ("z", -4)], "J_Bip_C_Head": [("x", 0), ("y", -5), ("z", -4)],
    **kit.swing("L", 68, 4, 26), **kit.swing("R", 60, 22, 98, [("x", -20)]),
    **kit.leg("L", 6, 8), **kit.leg("R", -4, 6, out=7),
    **kit.fist("R", 0.75), **kit.fist("L", 0.30),
}
WAVE = {
    **STAND, "J_Bip_C_Spine": [("y", -4)], "J_Bip_C_Head": [("x", -2), ("y", 7), ("z", -4)],
    "J_Bip_L_Shoulder": [("y", -6)], "J_Bip_L_UpperArm": [("y", 26), ("x", -14)], "J_Bip_L_LowerArm": [("x", -80), ("y", -104)], "J_Bip_L_Hand": [("y", -10)],
    **kit.fist("L", 0.06),
}


def main():
    c = Character(os.path.join(OUT, "Source", "HairSample_Male.vrm"))
    for k in ("Tops", "Bottoms", "Shoes", "Body", "Hair"):
        c.weld(k)
    c.head = 1.10
    tousle(c)
    kit.jeans(c, "#22222E", "#3A3A4B", "#4E4E63", "#6A6A82")
    kit.face(c, ("#2E1712", "#6B3A24", "#A9633D", "#DB9763"), ("#0B2624", "#1D6E68", "#3DB79F", "#A6F0D6"), "#4A2719",
             (("BRW_Fun", 0.8), ("MTH_Fun", 0.9), ("EYE_Spread", 0.3)))
    jacket(c)
    c.edit("Body", lambda bm: bmesh.ops.delete(bm, geom=[f for f in bm.faces if kit.covered(f.calc_center_median())], context="FACES"))
    kit.boots(c, "#8E5C38", "#B07A4C", "#E0AC45")
    scarf(c)
    pack(c)
    camera(c)
    c.outlines()
    c.studio()
    if SHOTS:
        for name, pose in (("m_stand", STAND), ("m_wave", WAVE)):
            c.pose(pose)
            c.ground()
            c.shot(os.path.join(SHOTS, name + "_front.png"), (0, 0, 0.90), 1.95, -16)
            if pose is STAND:
                c.shot(os.path.join(SHOTS, name + "_face.png"), (0, -0.02, 1.55), 0.52, -28, 4)
                c.shot(os.path.join(SHOTS, name + "_back.png"), (0, 0, 0.90), 1.95, 150)
                c.shot(os.path.join(SHOTS, name + "_side.png"), (0, 0, 0.90), 1.95, 75)
                c.shot(os.path.join(SHOTS, name + "_game.png"), (0, 0, 0.90), 1.95, 40, 38)
    c.clip("Merchant_Idle", {1: (STAND, (0, 0, 0), 0), 24: ({**STAND, "J_Bip_C_UpperChest": [("x", 5), ("z", -4)], "J_Bip_C_Head": [("x", -3), ("y", -5), ("z", -4)]}, (0, 0, 0), 0), 48: (STAND, (0, 0, 0), 0)})
    away = {**WAVE, "J_Bip_L_LowerArm": [("x", -80), ("y", -74)]}
    c.clip("Merchant_WaveTalk", {1: (STAND, (0, 0, 0), 0), 9: (WAVE, (0, 0, 0), 0), 15: (away, (0, 0, 0), 0), 21: (WAVE, (0, 0, 0), 0), 27: (away, (0, 0, 0), 0), 33: (WAVE, (0, 0, 0), 0), 45: (STAND, (0, 0, 0), 0)})
    c.pose(STAND)
    c.ground()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "NPC_Merchant_Anime.blend"), compress=True)
    print("[anime] DONE")


if __name__ == "__main__":
    main()
