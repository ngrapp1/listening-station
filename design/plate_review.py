# Plate review (owner, 15 October 2026): Lit and Night stills at 4K in Cycles
# and EEVEE, framed as the app frames the instrument, and the model saved for
# EEVEE so the owner can open it and look around.
#   blender -b --python design/plate_review.py -- [preview]
import math
import os
import sys

import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "preview" in ARGS
OUT = r"C:/dev/listening-station/design/renders/plate"
exec(open(r"C:/dev/listening-station/design/instrument_model.py", encoding="utf-8").read())

PLAY_R = 120.0                 # arm on the groove, about a third into the side
SCREEN_H = 0.86                # plinth height as a share of screen height (registry instrument.height)

sc = bpy.context.scene
cam = sc.camera
cam.data.ortho_scale = PLINTH_D / SCREEN_H * 16 / 9 * MM
pose(PLAY_R)
sc.render.resolution_x, sc.render.resolution_y = 3840, 2160
sc.render.resolution_percentage = 25 if PREVIEW else 100
sc.view_settings.view_transform = "AgX"
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
EEVEE = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"


def cycles():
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
    sc.cycles.samples = 64 if PREVIEW else 256
    sc.cycles.use_denoising = True
    sc.cycles.transmission_bounces = sc.cycles.max_bounces = 16


def eevee():
    sc.render.engine = EEVEE
    ee = sc.eevee
    for attr, val in (("use_raytracing", True), ("taa_render_samples", 64 if PREVIEW else 256), ("use_shadows", True), ("use_fast_gi", True)):
        if hasattr(ee, attr):
            setattr(ee, attr, val)


os.makedirs(OUT, exist_ok=True)
for engine, setup in (("cycles", cycles), ("eevee", eevee)):
    setup()
    for state in STATES:
        set_state(state)
        sc.render.filepath = f"{OUT}/plate_{state}_{engine}{'_preview' if PREVIEW else ''}.png"
        bpy.ops.render.render(write_still=True)
        print("rendered", state, engine, flush=True)

if not PREVIEW:
    eevee()
    set_state("lit")
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/plate.blend", compress=True)
    print("saved", f"{OUT}/plate.blend", flush=True)
