"""
Render clips from Hades/<model>.blend with the game camera (pitch 38) at 30 fps.
    blender --background Hades/X.blend --python preview_anim.py -- <out folder> Clip [Clip ...]
"""

import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import miscast_hd as hd  # noqa: E402

out, *clips = sys.argv[sys.argv.index("--") + 1:]
sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
sc.render.resolution_x = sc.render.resolution_y = 400
sc.eevee.taa_render_samples = 8
sc.render.film_transparent = False
cam = sc.camera
for clip in clips:
    act = bpy.data.actions[clip]
    arm.animation_data.action = act
    a, b = (int(x) for x in act.frame_range)
    boxes = []
    for f in range(a, b + 1, 3):                         # one framing for the whole clip
        sc.frame_set(f)
        boxes += hd._bounds([o for o in meshes if "Smear" not in o.name])[2]
    hd._aim(cam, boxes, -45, 38, 1.0)
    for f in range(a, b + 1):
        sc.frame_set(f)
        for o in meshes:                                 # collapsed smear must not leave a speck
            if "Smear" in o.name:
                o.hide_render = arm.pose.bones["Smear"].scale.x < 0.01
        sc.render.filepath = os.path.join(out, clip, f"{f:03d}.png")
        bpy.ops.render.render(write_still=True)
    print("[kit] CLIP", clip, b - a + 1)
