"""
Bake a character to 8-direction sprite sheets for Unity (GDD D-007).
    blender --background Anime/Hero_Miscast_Anime.blend --python render_sprites.py -- <temp folder> [Clip ...]   render frames
    python render_sprites.py Hero_Miscast <temp folder>                                                   pack the sheets
Rows from the top: S, SW, W, NW, N, NE, E, SE as seen on screen. Columns are frames.
"""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PITCH = 38.0
FILL = 0.14                              # lift out of the black: the hero must read on a dark floor
INK = 0.019                              # contour thick enough to survive at game size


def every(first, last, step=1):
    return list(range(first, last + 1, step)), 30 / step


# cell: pixels; ground: height of the point between the feet inside the cell, 0-1 from the bottom
# clips: sheet name -> (action, frames, fps). The last key of a loop repeats the first and is left out.
# attack: (contact, hold) columns of the Attack sheet: the hit lands on contact, the pose is held on hold
# ranged: the same for bosses that alternate a blow with a volley (Telegraph2, Attack2)
# chin: degrees the head tips back, so that the steep camera sees the face and not only the hair
# ppu: pixels per metre, 96 unless given. Bosses use 72: still sharper than a 1080p screen, at half the memory
CHARACTERS = {
    "Hero_Miscast": dict(cell=320, ground=0.20, chin=24, clips={
        "Idle": ("Hero_Idle", *every(1, 35, 2)), "Run": ("Hero_Run", *every(1, 20)),
        "Slash": ("Hero_Slash", *every(1, 18)), "Dash": ("Hero_Dash", *every(1, 12))}),
    "NPC_Merchant": dict(cell=256, ground=0.22, chin=20, clips={
        "Idle": ("Merchant_Idle", *every(1, 47, 3)), "Wave": ("Merchant_WaveTalk", *every(1, 44, 2))}),
    "Enemy_Rootcrawler": dict(cell=240, ground=0.28, attack=(3, 6), clips={
        "Idle": ("Rootcrawler_Idle", *every(1, 30, 3)), "Move": ("Rootcrawler_Run", *every(1, 16)),
        "Telegraph": ("Rootcrawler_Telegraph", *every(1, 8)), "Attack": ("Rootcrawler_Attack", *every(1, 15)),
        "Death": ("Rootcrawler_Death", *every(1, 14))}),
    "Enemy_SporeSpitter": dict(cell=256, ground=0.28, attack=(3, 7), clips={
        "Idle": ("SporeSpitter_Idle", *every(1, 32, 2)), "Move": ("SporeSpitter_Move", *every(1, 20, 2)),
        "Telegraph": ("SporeSpitter_Telegraph", *every(1, 18)), "Attack": ("SporeSpitter_Shoot", *every(1, 16)),
        "Death": ("SporeSpitter_Death", *every(1, 18))}),
    "Enemy_BlightedSentinel": dict(cell=400, ground=0.40, attack=(4, 8), clips={
        "Idle": ("BlightedSentinel_Idle", *every(1, 40, 4)), "Move": ("BlightedSentinel_Walk", *every(1, 32, 2)),
        "Telegraph": ("BlightedSentinel_Telegraph", *every(1, 26, 2)),
        "Attack": ("BlightedSentinel_Slam", list(range(1, 10)) + list(range(16, 27, 2)), 30),     # the still part is held in Unity
        "Death": ("BlightedSentinel_Death", *every(1, 26, 2))}),
    "MidBoss_ElderSentinel": dict(cell=384, ppu=72, ground=0.31, attack=(4, 9), ranged=(4, 8), clips={
        "Idle": ("ElderSentinel_Idle", *every(1, 48, 4)), "Move": ("ElderSentinel_Walk", *every(1, 40, 2)),
        "Telegraph": ("ElderSentinel_TelegraphSlam", *every(1, 28, 2)),
        "Attack": ("ElderSentinel_Slam", list(range(1, 11)) + list(range(18, 31, 2)), 30),
        "Telegraph2": ("ElderSentinel_RootWave", *every(1, 19, 2)),
        "Attack2": ("ElderSentinel_RootWave", list(range(20, 29)) + list(range(38, 49, 2)), 30),
        "Death": ("ElderSentinel_Death", *every(1, 40, 2))}),
    "Boss_Titania": dict(cell=384, ppu=72, ground=0.235, attack=(5, 13), ranged=(4, 4), clips={
        "Idle": ("Titania_Idle", *every(1, 48, 4)), "Move": ("Titania_FloatMove", *every(1, 32, 2)),
        "Telegraph": ("Titania_Telegraph", *every(1, 26, 2)),
        "Attack": ("Titania_VineSweep", list(range(1, 15)) + list(range(16, 29, 3)), 30),
        "Telegraph2": ("Titania_SporeBarrage", *every(1, 11)),
        "Attack2": ("Titania_SporeBarrage", list(range(12, 17)) + list(range(38, 49, 2)), 30),     # one of its three bursts
        "Death": ("Titania_Death", *every(1, 48, 3))}),
}


def setup(character):
    global CHARACTER, CELL, PIVOT, CLIPS, ATTACK, RANGED, PPU, CHIN, OUT
    c = CHARACTERS[character]
    CHARACTER, CELL, PIVOT, CLIPS, ATTACK = character, c["cell"], (0.5, c["ground"]), c["clips"], c.get("attack")
    RANGED, PPU, CHIN = c.get("ranged"), c.get("ppu", 96), c.get("chin", 0)
    OUT = os.path.normpath(os.path.join(HERE, "../../Assets/_Game/Art/Sprites", character))


def frames(clip):
    return CLIPS[clip][1]


def relight(mat, bpy):
    """Swap the light painted in the rest pose for one that stays fixed on screen. Returns its direction node."""
    nt = mat.node_tree
    old = [n for n in nt.nodes if n.type == "ATTRIBUTE" and n.attribute_name == "Lit"]
    if not old:
        return None
    plane, sun, dot, add = (nt.nodes.new(k) for k in ("ShaderNodeAttribute", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath", "ShaderNodeMath"))
    plane.attribute_name, dot.operation = "Plane", "DOT_PRODUCT"
    add.inputs[1].default_value = FILL
    nt.links.new(plane.outputs["Vector"], dot.inputs[0])
    nt.links.new(sun.outputs[0], dot.inputs[1])
    nt.links.new(dot.outputs["Value"], add.inputs[0])
    for n in old:
        for ln in list(n.outputs["Fac"].links):
            nt.links.new(add.outputs[0], ln.to_socket)
    return sun


def render(tmp, clips):
    import bpy
    from mathutils import Matrix, Quaternion, Vector as V
    sys.path.insert(0, HERE)
    from miscast_ink import LIGHT
    sc = bpy.context.scene
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    painted = any("Plane" in o.data.attributes for o in bpy.data.objects if o.type == "MESH")
    key = bpy.data.objects.get("Key")                    # the anime characters are lit by a real sun instead of painted light
    if not painted and not key:
        raise SystemExit("This .blend is too old to relight. Rebuild it with its build script and --hades.")
    shine = key.rotation_euler.to_matrix() if key else None
    for o in bpy.data.objects:
        if o.type == "MESH":
            if "Smear" in o.name:                        # the slash effect is drawn live in Unity, coloured by stance
                o.hide_render = True
            if "InkContour" in o.modifiers:
                o.modifiers["InkContour"].thickness = INK
            if "Ink" in o.modifiers:
                o.modifiers["Ink"].thickness *= 3
    p = math.radians(PITCH)
    suns = [n for n in (relight(m, bpy) for m in bpy.data.materials if m.node_tree) if n]
    cam = sc.camera
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = CELL / PPU
    cam.rotation_mode = "QUATERNION"
    sc.render.resolution_x = sc.render.resolution_y = CELL
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    sc.eevee.taa_render_samples = 16
    for clip in clips:
        for f in frames(clip):
            arm.animation_data.action = bpy.data.actions[CLIPS[clip][0]]
            sc.frame_set(f)
            if CHIN:
                arm.animation_data.action = None         # the pose stays, and rendering no longer resets it
                head = arm.pose.bones.get("Head") or arm.pose.bones["J_Bip_C_Head"]
                side = head.bone.matrix_local.to_3x3().inverted() @ V((1, 0, 0))
                head.rotation_quaternion = head.rotation_quaternion @ Quaternion(side, math.radians(-CHIN))
            for k in range(8):
                turn = Matrix.Rotation(math.radians(45 * k), 3, "Z")     # orbit the camera and light, not the model
                d = turn @ V((0, -math.cos(p), math.sin(p)))
                cam.rotation_quaternion = rot = (-d).to_track_quat("-Z", "Y")
                cam.location = rot @ V((0, 1, 0)) * ((0.5 - PIVOT[1]) * CELL / PPU) + d * 20
                if key:
                    key.rotation_euler = (turn @ shine).to_euler()
                for n in suns:
                    for i, x in enumerate(turn @ LIGHT):
                        n.inputs[i].default_value = x
                sc.render.filepath = os.path.join(tmp, clip, f"{k}_{f:03d}.png")
                bpy.ops.render.render(write_still=True)
        print("[kit] SPRITES", clip, len(frames(clip)))


def pack(tmp):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    info = dict(characterId=CHARACTER, cell=CELL, pixelsPerUnit=PPU, pivotX=PIVOT[0], pivotY=PIVOT[1], pitchDegrees=PITCH, clips=[])
    if ATTACK:
        info["contactFrame"], info["holdFrame"] = ATTACK
    if RANGED:
        info["contactFrame2"], info["holdFrame2"] = RANGED
    margin, top = [CELL] * 4, CELL
    for clip, (_action, fs, fps) in CLIPS.items():
        sheet = Image.new("RGBA", (CELL * len(fs), CELL * 8))
        for k in range(8):
            for i, f in enumerate(fs):
                im = Image.open(os.path.join(tmp, clip, f"{k}_{f:03d}.png")).convert("RGBA")
                x0, y0, x1, y1 = im.getchannel("A").getbbox()
                if clip == "Idle":
                    top = min(top, y0)
                margin = [min(m, n) for m, n in zip(margin, (x0, y0, CELL - x1, CELL - y1))]
                sheet.paste(im, (i * CELL, k * CELL))
        name = f"{CHARACTER}_{clip}.png"
        sheet.save(os.path.join(OUT, name), optimize=True)
        info["clips"].append(dict(name=clip, file=name, columns=len(fs), fps=fps))
    print("smallest margins, left top right bottom:", margin)
    if min(margin) < 8:
        raise SystemExit("A pose comes closer than 8 px to the cell edge. Raise CELL or move PIVOT.")
    info["height"] = round((CELL * (1 - PIVOT[1]) - top) / PPU / math.cos(math.radians(PITCH)), 2)
    with open(os.path.join(OUT, f"{CHARACTER}_sprites.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(info, fh, indent=2)


if "--" in sys.argv:
    import bpy
    a = sys.argv[sys.argv.index("--") + 1:]
    setup(os.path.splitext(os.path.basename(bpy.data.filepath))[0].replace("_Anime", ""))
    render(a[0], a[1:] or list(CLIPS))
else:
    setup(sys.argv[1])
    pack(sys.argv[2])
