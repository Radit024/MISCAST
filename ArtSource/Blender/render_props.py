"""
Bake props to single-view sprites for Unity, seen from the game camera (45 degrees from the left, 38 down).
    blender --background Hades/<file>.blend --python render_props.py -- <temp folder>
    python render_props.py <temp folder>
The first step bakes the props that belong to the opened file, the second packs whatever the folder holds.
Columns of a table: 0 with the goods, 1 sold out.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PITCH, YAW, PPU, INK = 38.0, -45.0, 128, 0.014
TOP = 0.65


def single(name, cell, ground, grow=1.0):
    return dict(file="Prop_CampAndBossGate", cell=cell, ground=ground, grow=grow, columns=[[(name, (0, 0, 0), 1.0)]])


def camp_gate():
    parts = [("Prop_ForestGate", (0, 0, 0), 1.0), ("Prop_ForestVeil", (0, 0, 0), 1.0)]
    return dict(file="Prop_Biome1_GatesAndShrine", cell=608, ground=0.22, grow=1.25, columns=[parts])


def reward_gate():
    # Same order as RewardGateStates in BiomeRunDirector.cs
    kinds = ("Karasu", "Raiju", "Komainu", "Heal", "Coins", "Merchant")
    columns = [[("Prop_ForestGate", (0, 0, 0), 1.0), (f"Prop_Veil_{k}", (0, 0, 0), 1.0)] for k in kinds]
    return dict(file="Prop_Biome1_GatesAndShrine", cell=576, ground=0.23, grow=1.1, columns=columns)


def pillar(name):
    return dict(file="Prop_Biome1_GatesAndShrine", cell=416, ground=0.27, grow=1.0, columns=[[(name, (0, 0, 0), 1.0)]])


def walls(height, cell):
    # Runs along X in three variants, runs along Z in three variants, corner post
    names = [f"Prop_Wall_{height}_{run}_{v}" for run in "XZ" for v in "ABC"] + [f"Prop_WallPost_{height}"]
    return dict(file="Prop_WallsAndBriar", cell=cell, ground=0.30, grow=1.0, columns=[[(n, (0, 0, 0), 1.0)] for n in names])


def table(item, size, at=(0, 0)):
    stand = ("Prop_ShopTable", (0, 0, 0), 1.0)
    return dict(file="Prop_MerchantCart", cell=320, ground=0.32, grow=1.0, columns=[[stand, (item, (at[0], at[1], TOP), size)], [stand]])


# grow: size in the game compared to the model
PROPS = {
    "Prop_MerchantCart": dict(file="Prop_MerchantCart", cell=608, ground=0.36, grow=1.25, columns=[[("Prop_MerchantCart", (0, 0, 0), 1.0)]]),
    "Prop_ShopCoffee": table("Prop_WarmCoffee", 2.2),
    "Prop_ShopScroll": table("Prop_SpiritScroll", 1.9, (0, 0.08)),
    "Prop_ShopWhetstone": table("Prop_FlashWhetstone", 2.2),
    "Prop_BossGate": single("Prop_BossGate", 704, 0.22, 1.2),
    "Prop_CampForge": single("Prop_CampForge", 448, 0.27, 1.15),
    "Prop_CampRune": single("Prop_CampRune", 416, 0.24, 1.15),
    "Prop_CampAltar": single("Prop_CampAltar", 416, 0.30, 1.15),
    "Prop_CampKitchen": single("Prop_CampKitchen", 448, 0.28, 1.15),
    "Prop_CafeTable": single("Prop_CafeTable", 544, 0.40),
    "Prop_CampGate": camp_gate(),
    "Prop_RewardGate": reward_gate(),
    "Prop_ArenaPillar_A": pillar("Prop_ArenaPillar_A"),
    "Prop_ArenaPillar_B": pillar("Prop_ArenaPillar_B"),
    "Prop_WallTall": walls("Tall", 416),
    "Prop_WallLow": walls("Low", 320),
    "Prop_BriarHedge": dict(file="Prop_WallsAndBriar", cell=448, ground=0.30, grow=1.0, columns=[[("Prop_BriarHedge", (0, 0, 0), 1.0)]]),
}


def render(tmp):
    import bpy
    from mathutils import Vector as V
    sc = bpy.context.scene
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    p, y = math.radians(PITCH), math.radians(YAW)
    d = V((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
    cam = sc.camera
    cam.data.type = "ORTHO"
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = rot = (-d).to_track_quat("-Z", "Y")
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    sc.eevee.taa_render_samples = 32
    opened = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
    for name, c in PROPS.items():
        if c["file"] != opened:
            continue
        size = c["cell"] / PPU
        cam.data.ortho_scale = size
        cam.location = rot @ V((0, 1, 0)) * ((0.5 - c["ground"]) * size) + d * 20
        sc.render.resolution_x = sc.render.resolution_y = c["cell"]
        for i, shown in enumerate(c["columns"]):
            for o in meshes:
                o.hide_render = True
            for part, at, scale in shown:
                o = bpy.data.objects[part]
                o.hide_render, o.location, o.scale = False, at, (scale,) * 3
                o.modifiers["InkContour"].thickness = INK / scale
            sc.render.filepath = os.path.join(tmp, f"{name}_{i}.png")
            bpy.ops.render.render(write_still=True)
        print("[kit] PROP", name)


def pack(tmp):
    from PIL import Image
    for name, c in PROPS.items():
        if not os.path.exists(os.path.join(tmp, f"{name}_0.png")):
            continue
        out = os.path.normpath(os.path.join(HERE, "../../Assets/_Game/Art/Sprites", name))
        os.makedirs(out, exist_ok=True)
        cell, n = c["cell"], len(c["columns"])
        sheet = Image.new("RGBA", (cell * n, cell))
        for i in range(n):
            im = Image.open(os.path.join(tmp, f"{name}_{i}.png")).convert("RGBA")
            x0, y0, x1, y1 = im.getchannel("A").getbbox()
            margin = min(x0, y0, cell - x1, cell - y1)
            print(name, i, "margins", x0, y0, cell - x1, cell - y1)
            if margin < 6:
                raise SystemExit(f"{name} touches the cell edge. Raise cell or move ground.")
            sheet.paste(im, (i * cell, 0))
        sheet.save(os.path.join(out, f"{name}_Idle.png"), optimize=True)
        info = dict(characterId=name, cell=cell, pixelsPerUnit=PPU / c["grow"], pivotX=0.5, pivotY=c["ground"], pitchDegrees=PITCH, rows=1,
                    clips=[dict(name="Idle", file=f"{name}_Idle.png", columns=n, fps=0.0)])
        with open(os.path.join(out, f"{name}_sprites.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(info, fh, indent=2)


if "--" in sys.argv:
    render(sys.argv[sys.argv.index("--") + 1])
else:
    pack(sys.argv[1])
