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
#   screen_<i>.exr  one horizontal band of the dot matrix lit (white), top first;
#              the app weights each by how many of its dots are lit
#   gel_<j>.exr     one segment of the gel lit (white), left first; the app
#              weights each by how far the level reaches, in the album colour
# Light adds linearly, so the live sum of these layers is what Cycles would
# render for any screen text, gel level and ring colour. The glow passes are
# soft, so they render at a lower resolution (EMITTER_SCALE).
#
#   blender -b --python design/plate_bake.py -- [preview] [glows]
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
RING_BAKE_STRENGTH = 10.0           # emission of each glow in its own pass (the app divides it out)
SCREEN_BANDS, GEL_SEGMENTS = 6, 4
EMITTER_SCALE = 25                  # % of 4K for the glow passes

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
def glow_only():
    """Nothing lights the scene but the emitter switched on next."""
    key.data.energy = 0.0
    next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 0.0
    for m in ("dots", "gel", "glow", "frost"):
        next(n for n in MATS[m].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 0.0


def emitter(name, verts_mm, z):
    """A camera-invisible white emitter plane (plinth mm polygon at height z)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([P(x, y, z) for x, y in verts_mm], [], [list(range(len(verts_mm)))])
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    o.data.materials.append(material(name, (0, 0, 0), emission=((1.0, 1.0, 1.0), 0.0)))
    o.visible_camera = False
    return o


# "glows" re-bakes only the glow layers (the 4K Lit, Night and ring passes stay).
for name, state, ring in () if "glows" in ARGS else (("lit", "lit", False), ("night", "night", False), ("ring", None, True)):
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

# The glows: screen bands and gel segments, one at a time.
sc.render.resolution_percentage = 25 if PREVIEW else EMITTER_SCALE
fb.inputs["Emission Strength"].default_value = 0.0
dx0, dx1 = DISPLAY_C[0] - DISPLAY_W / 2, DISPLAY_C[0] + DISPLAY_W / 2
dy1, band_h = DISPLAY_C[1] + DISPLAY_D / 2, DISPLAY_D / SCREEN_BANDS
dy0, cap = DISPLAY_C[1] - DISPLAY_D / 2, DISPLAY_W / 2


def pill_half_width(y):
    """Half width of the pill-shaped screen at height y (round ends)."""
    d = max(0.0, (dy0 + cap) - y, y - (dy1 - cap))
    return math.sqrt(max(0.0, cap * cap - d * d))


def band(i, steps=24):
    """Band i of the screen (top first), clipped to the pill."""
    ya, yb = dy1 - (i + 1) * band_h, dy1 - i * band_h
    ys = [ya + (yb - ya) * k / steps for k in range(steps + 1)]
    return [(DISPLAY_C[0] + pill_half_width(y), y) for y in ys] + [(DISPLAY_C[0] - pill_half_width(y), y) for y in reversed(ys)]


glows = [(f"screen_{i}", emitter(f"em_screen_{i}", band(i), PLINTH_H + 1.25)) for i in range(SCREEN_BANDS)]
gx0, gy0, gx1, gy1 = CAPSULE
gr, gcy, gz = (gy1 - gy0) / 2 * 0.72, (gy0 + gy1) / 2, PLINTH_H - 3.8 + (gy1 - gy0) / 2
seg = (gx1 - gx0 - (gy1 - gy0) + 2 * gr) / GEL_SEGMENTS
gstart = gx0 + (gy1 - gy0) / 2 - gr
for j in range(GEL_SEGMENTS):
    xa, xb = gstart + j * seg, gstart + (j + 1) * seg
    # A flat emitter through the gel's axis, seen from above as the gel's footprint.
    glows.append((f"gel_{j}", emitter(f"em_gel_{j}", [(xa, gcy - gr), (xb, gcy - gr), (xb, gcy + gr), (xa, gcy + gr)], gz)))
for o in bpy.data.objects:
    if o.name.startswith(("gel_body", "gel_cap")):
        o.hide_render = True
glow_only()
for name, o in glows:
    for _, other in glows:
        next(n for n in other.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = RING_BAKE_STRENGTH if other is o else 0.0
    sc.render.filepath = f"{OUT}/{name}.exr"
    bpy.ops.render.render(write_still=True)
    print("baked", name, flush=True)

# What the app needs to place and scale the bake.
import json
json.dump({"width_mm": PLINTH_D / SCREEN_H * 16 / 9, "height_mm": PLINTH_D / SCREEN_H, "centre_mm": [PLINTH_W / 2, PLINTH_D / 2],
           "ring_strength": RING_BAKE_STRENGTH, "screen_bands": SCREEN_BANDS, "gel_segments": GEL_SEGMENTS, "key_az": KEY_AZ, "key_el": KEY_EL},
          open(f"{OUT}/bake.json", "w"), indent=1)
print("wrote", f"{OUT}/bake.json", flush=True)
