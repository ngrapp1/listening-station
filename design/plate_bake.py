# Plate bake (owner, 16 October 2026: "bake + live extras"). The app's view
# never moves, so the parts that never move are rendered once in Cycles from
# exactly the app's camera at 4K, and the app shows them pixel for pixel; the
# moving and driven parts stay live and are drawn on top (from straight above
# every live part sits over the fixed parts beneath it).
#
# Passes, linear HDR (EXR half), into public/models/plate_bake/:
#   lit.exr    the key light and the room, Lit
#   night.exr  the room only, Night
#   ring.exr   only the ring's light (white): its spill on the plate, which
#              the app tints with the album colour and scales by ring strength
#
#   blender -b --python design/plate_bake.py -- [preview]
import math
import os
import sys

import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "preview" in ARGS
OUT = r"C:/dev/listening-station/public/models/plate_bake"
exec(open(r"C:/dev/listening-station/design/instrument_model.py", encoding="utf-8").read())

# The app's framing and key light (registry defaults: instrument.height,
# light.azimuth_deg, light.elevation_deg). Screen azimuth: 0 = right,
# positive clockwise on screen; screen up is Blender +y.
SCREEN_H = 0.86
KEY_AZ, KEY_EL = -125.0, 45.0
KEY_DIST = 1.1                      # m from the plinth centre
RING_BAKE_STRENGTH = 10.0           # emission of the ring in its own pass (the app divides it out)

sc = bpy.context.scene
cam = sc.camera
cam.data.ortho_scale = PLINTH_D / SCREEN_H * 16 / 9 * MM
sc.render.resolution_x, sc.render.resolution_y = 3840, 2160
sc.render.resolution_percentage = 25 if PREVIEW else 100
az, el = math.radians(KEY_AZ), math.radians(KEY_EL)
key = bpy.data.objects["key"]
key.location = Vector((math.cos(el) * math.cos(az), -math.cos(el) * math.sin(az), math.sin(el))) * KEY_DIST
key.rotation_euler = (-key.location).to_track_quat("-Z", "Y").to_euler()


def descendants(o):
    out = [o]
    for c in o.children:
        out += descendants(c)
    return out


arm = descendants(bpy.data.objects["arm_rot"])
platter = descendants(bpy.data.objects["platter_rot"])
LIVE_NAMES = {"display_glass", "dial", "dial_mark", "dial_skirt", "play", "speed_33", "speed_45", "light_ring", "ring_emitter"}
LIVE_MATS = {"capsule_glass", "gel"}
live = [o for o in bpy.data.objects if o.name in LIVE_NAMES or o.name.startswith("knurl")
        or (o.type == "MESH" and any(m and m.name in LIVE_MATS for m in o.data.materials))]

# Live parts are invisible to the camera; the platter, dial, jewels and gel
# still cast their (rotation-invariant or fixed) shadows into the bake; the
# arm casts nothing (the app draws its shadow live).
for o in platter + live:
    o.visible_camera = False
for o in arm:
    o.hide_render = True

sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for dev in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
    try:
        prefs.compute_device_type = dev
        prefs.get_devices()
        if any(d.type == dev for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == dev
            sc.cycles.device = "GPU"
            break
    except TypeError:
        continue
sc.cycles.samples = 64 if PREVIEW else 512
sc.cycles.use_denoising = True
sc.cycles.transmission_bounces = sc.cycles.max_bounces = 16
img = sc.render.image_settings
img.file_format = "OPEN_EXR"
img.color_depth = "16"
img.color_mode = "RGB"
img.exr_codec = "ZIP"
frost = bpy.data.materials["frosted_ring"]
fb = next(n for n in frost.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
ring_obj = bpy.data.objects["light_ring"]

os.makedirs(OUT, exist_ok=True)
for name, state, ring in (("lit", "lit", False), ("night", "night", False), ("ring", None, True)):
    if state:
        set_state(state)
        # Live glows (ring, screen, gel) must not light the fixed parts here.
        for m in ("glow", "frost", "dots", "gel"):
            next(n for n in MATS[m].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 0.0
    else:
        # Only the ring lights the scene.
        key.data.energy = 0.0
        next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 0.0
        for m in ("dots", "gel"):
            next(n for n in MATS[m].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 0.0
        fb.inputs["Emission Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        fb.inputs["Emission Strength"].default_value = RING_BAKE_STRENGTH
    sc.render.filepath = f"{OUT}/{name}.exr"
    bpy.ops.render.render(write_still=True)
    print("baked", name, flush=True)

# What the app needs to place and scale the bake.
import json
json.dump({"width_mm": PLINTH_D / SCREEN_H * 16 / 9, "height_mm": PLINTH_D / SCREEN_H, "centre_mm": [PLINTH_W / 2, PLINTH_D / 2],
           "ring_strength": RING_BAKE_STRENGTH, "key_az": KEY_AZ, "key_el": KEY_EL},
          open(f"{OUT}/bake.json", "w"), indent=1)
print("wrote", f"{OUT}/bake.json", flush=True)
