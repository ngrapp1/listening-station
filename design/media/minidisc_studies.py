# MiniDisc studies: the v1 model rendered in shell colourways, materials and
# lighting setups (stills), and short motion clips. Uses minidisc_model.py.
#
#   blender -b --python design/media/minidisc_studies.py -- [color] [material] [light] [motion] [preview]

import importlib.util
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("md", os.path.join(HERE, "minidisc_model.py"))
md = importlib.util.module_from_spec(spec)
spec.loader.exec_module(md)
OUT = os.path.join(md.ROOT, "design", "renders", "minidisc", "studies")
MM = md.MM
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "preview" in ARGS


def bsdf(name):
    m = bpy.data.materials[name]
    return m, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def set_shell(color=None, rough=None, transmission=None, metallic=None, coat=None):
    _, b = bsdf("md_shell")
    if color is not None:
        b.inputs["Base Color"].default_value = (*color, 1)
    for k, v in (("Roughness", rough), ("Transmission Weight", transmission), ("Metallic", metallic), ("Coat Weight", coat)):
        if v is not None:
            b.inputs[k].default_value = v


def set_shutter(color=None, rough=None):
    _, b = bsdf("md_shutter")
    if color is not None:
        b.inputs["Base Color"].default_value = (*color, 1)
    if rough is not None:
        b.inputs["Roughness"].default_value = rough


def reset():
    set_shell(md.SHELL_TINT, 0.04, 1.0, 0.0, 0.0)
    set_shutter((0.30, 0.31, 0.33), 0.28)


def shot(name, cam, res, samples):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 40 if PREVIEW else 100
    sc.cycles.samples = 32 if PREVIEW else samples
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name, flush=True)


def lights():
    return {o.name: o for o in bpy.data.objects if o.type == "LIGHT"}


def colours(front, hero):
    for key, c in [("violet", md.SHELL_TINT), ("lime", (0.82, 1.0, 0.22)), ("smoke", (0.32, 0.32, 0.35)), ("clear", (1, 1, 1)),
                   ("amber", (1.0, 0.6, 0.28)), ("red", (1.0, 0.28, 0.3)), ("aqua", (0.45, 0.95, 0.95)), ("pink", (1.0, 0.62, 0.86))]:
        reset(); set_shell(color=c)
        shot(f"color_{key}", front, (1200, 1200), 160)
    reset()


def materials_(hero):
    variants = [
        ("clear", {}),
        ("frosted", {"shell": dict(color=(0.92, 0.92, 1.0), rough=0.32)}),
        ("opaque_white", {"shell": dict(color=(0.92, 0.92, 0.9), transmission=0.0, rough=0.35, coat=0.6)}),
        ("matte_black", {"shell": dict(color=(0.03, 0.03, 0.035), transmission=0.0, rough=0.6), "shutter": dict(color=(0.55, 0.56, 0.58))}),
        ("machined", {"shell": dict(color=(0.78, 0.79, 0.8), transmission=0.0, metallic=1.0, rough=0.3)}),
        ("smoke_gold", {"shell": dict(color=(0.3, 0.3, 0.33)), "shutter": dict(color=(0.86, 0.66, 0.32), rough=0.24)}),
    ]
    for key, v in variants:
        reset()
        if "shell" in v:
            set_shell(**v["shell"])
        if "shutter" in v:
            set_shutter(**v["shutter"])
        shot(f"material_{key}", hero, (1800, 1200), 192)
    reset()


def lighting(hero, front, wall_cam):
    L = lights()
    base = {k: (l.data.energy, tuple(l.data.color)) for k, l in L.items()}
    floor_m, floor_b = bsdf("studio_floor")
    w = bpy.context.scene.world.node_tree.nodes["Background"]

    def restore():
        for k, (e, c) in base.items():
            L[k].data.energy, L[k].data.color = e, c
        floor_b.inputs["Base Color"].default_value = (0.012, 0.012, 0.013, 1)
        floor_b.inputs["Emission Strength"].default_value = 0.0
        w.inputs["Color"].default_value = (0.02, 0.02, 0.022, 1)

    restore(); shot("light_studio", hero, (1800, 1200), 192)
    # Night: no key, a cool rim and a faint fill; the shell edges draw the shape.
    restore(); L["key"].data.energy = 0.0; L["fill"].data.energy = 0.05; L["rim"].data.energy = 2.5
    w.inputs["Color"].default_value = (0.002, 0.002, 0.003, 1)
    shot("light_night", hero, (1800, 1200), 192)
    # Kissa: a low warm key and dark warm ground.
    restore(); L["key"].data.color = (1.0, 0.68, 0.4); L["key"].data.energy = 1.4; L["rim"].data.color = (1.0, 0.55, 0.25); L["fill"].data.energy = 0.1
    floor_b.inputs["Base Color"].default_value = (0.05, 0.025, 0.014, 1)
    shot("light_kissa", hero, (1800, 1200), 192)
    # Backlit: the floor glows under the clear shell; light comes through the plastic.
    restore(); L["key"].data.energy = 0.25; L["fill"].data.energy = 0.0
    floor_b.inputs["Emission Color"].default_value = (1.0, 0.97, 0.94, 1); floor_b.inputs["Emission Strength"].default_value = 1.2
    shot("light_backlit", front, (1200, 1200), 256)
    # Raking: the key drops to the horizon and skims the surface.
    restore(); k = L["key"]; old = k.location.copy(); k.location = (-0.3, 0.05, 0.03)
    k.rotation_euler = (Vector((0, 0, 0)) - k.location).to_track_quat("-Z", "Y").to_euler(); k.data.energy = 2.2
    shot("light_raking", hero, (1800, 1200), 192)
    k.location = old; k.rotation_euler = (Vector((0, 0, 0)) - old).to_track_quat("-Z", "Y").to_euler()
    # On the wall: face-on, lit from above, the shadow falls down.
    restore(); root = bpy.data.objects["minidisc"]; floor = bpy.data.objects["studio_floor"]
    root.rotation_euler = (math.pi / 2, 0, 0); root.location = (0, -(md.T / 2 * MM + 0.0003), 0.04)
    floor.rotation_euler = (math.pi / 2, 0, 0); floor.location = (0, 0.0, 0.04)
    floor_b.inputs["Base Color"].default_value = (0.6, 0.6, 0.58, 1)
    k.location = (0.0, -0.08, 0.2); k.rotation_euler = (Vector((0, 0.0, 0.04)) - k.location).to_track_quat("-Z", "Y").to_euler()
    shot("light_wall", wall_cam, (1200, 1200), 192)
    root.rotation_euler = (0, 0, 0); root.location = (0, 0, 0)
    floor.rotation_euler = (0, 0, 0); floor.location = (0, 0, -md.T / 2 * MM - 0.0002)
    k.location = old; k.rotation_euler = (Vector((0, 0, 0)) - old).to_track_quat("-Z", "Y").to_euler()
    restore()


def motion():
    """Short clips in EEVEE: the shutter opens as the disc spins up; an insert
    from above; an orbit."""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    try:
        sc.eevee.use_raytracing = True
        sc.eevee.taa_render_samples = 64
    except AttributeError:
        pass
    # Real-time engines only refract when a material asks for it: the clear
    # shell and the disc substrate opt into ray-traced refraction.
    for name, thick in (("md_shell", 0.0009), ("md_substrate", 0.0012)):
        m = bpy.data.materials[name]
        for attr, val in (("use_raytrace_refraction", True), ("thickness_mode", "SLAB"), ("surface_render_method", "DITHERED")):
            try:
                setattr(m, attr, val)
            except (AttributeError, TypeError):
                print("eevee material option missing:", attr)
    sc.render.fps = 30
    sc.render.resolution_x, sc.render.resolution_y = (1280, 800) if not PREVIEW else (640, 400)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    root, sh, disc = bpy.data.objects["minidisc"], bpy.data.objects["md_shutter"], bpy.data.objects["md_disc"]

    def clip(name, cam, frames, animate):
        sc.camera, sc.frame_start, sc.frame_end = cam, 1, frames
        animate()
        frames_dir = os.path.join(OUT, "frames_" + name)
        os.makedirs(frames_dir, exist_ok=True)
        sc.render.filepath = os.path.join(frames_dir, "f_####")
        bpy.ops.render.render(animation=True)
        # Blender 5 writes frames; ffmpeg encodes the clip.
        import shutil, subprocess
        ff = shutil.which("ffmpeg") or r"C:/Users/Nick/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.1-full_build/bin/ffmpeg.exe"
        subprocess.run([ff, "-v", "error", "-y", "-framerate", "30", "-i", os.path.join(frames_dir, "f_%04d.png"), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.join(OUT, name + ".mp4")], check=True)
        for o in (root, sh, disc, cam):
            o.animation_data_clear()
        root.location, root.rotation_euler, sh.location, disc.rotation_euler = (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)
        print("rendered", name, flush=True)

    def key(o, path, f, v, interp="BEZIER"):
        setattr(o, path, v)
        o.keyframe_insert(path, frame=f)

    hero = bpy.data.objects["cam_hero"]

    def open_spin():
        key(sh, "location", 1, (0, 0, 0)); key(sh, "location", 25, (0, 0, 0)); key(sh, "location", 45, (0, md.SHUTTER_TRAVEL * MM, 0))
        key(sh, "location", 110, (0, md.SHUTTER_TRAVEL * MM, 0)); key(sh, "location", 125, (0, 0, 0))
        # Spin-up: angle grows as an ease-in, then at constant speed.
        for f in range(1, 126):
            t = max(0.0, (f - 40) / 30)
            ang = 2 * math.pi * 2.2 * (t * t / 2 if t < 1 else t - 0.5) * (1 if f < 108 else max(0.0, 1 - (f - 108) / 17))
            disc.rotation_euler.z = ang
            disc.keyframe_insert("rotation_euler", frame=f)
    clip("motion_open_spin", hero, 125, open_spin)

    top = bpy.data.objects["cam_front"]

    def insert():
        key(root, "location", 1, (0, 0.11, 0)); key(root, "location", 34, (0, -0.002, 0)); key(root, "location", 42, (0, 0.0, 0))
        key(root, "location", 80, (0, 0.0, 0)); key(sh, "location", 42, (0, 0, 0)); key(sh, "location", 58, (0, md.SHUTTER_TRAVEL * MM, 0)); key(sh, "location", 80, (0, md.SHUTTER_TRAVEL * MM, 0))
    clip("motion_insert", top, 80, insert)

    orbit = bpy.data.objects["cam_hero"]

    def orbit_anim():
        p0 = orbit.location.copy()
        r = math.hypot(p0.x, p0.y)
        for f in range(1, 151):
            a = math.atan2(p0.y, p0.x) + 2 * math.pi * (f - 1) / 150
            orbit.location = (r * math.cos(a), r * math.sin(a), p0.z)
            orbit.rotation_euler = (Vector((0, 0.002, 0)) - orbit.location).to_track_quat("-Z", "Y").to_euler()
            orbit.keyframe_insert("location", frame=f); orbit.keyframe_insert("rotation_euler", frame=f)
    clip("motion_orbit", orbit, 150, orbit_anim)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    md.PREVIEW = PREVIEW
    md.build()
    md.studio()
    front = md.camera("cam_front", (0, 0, 0.3), (0, 0, 0), ortho=0.086)
    hero = md.camera("cam_hero", (0.11, -0.17, 0.15), (0.0, 0.002, 0.0), lens=70, fstop=5.6)
    wall = md.camera("cam_wall", (0.0, -0.3, 0.05), (0.0, 0.0, 0.04), lens=135)
    bpy.data.objects["md_disc"].rotation_euler.z = math.radians(40)
    if "color" in ARGS: colours(front, hero)
    if "material" in ARGS: materials_(hero)
    if "light" in ARGS: lighting(hero, front, wall)
    if "motion" in ARGS: motion()
