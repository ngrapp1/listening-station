# Reader blockout: the device that holds the album's MiniDisc on screen.
# Primary forms and proportions only, at real millimetres around the
# 72 x 68 mm cartridge. Language from the owner's reader references: a
# bead-blasted plate with screws, a coloured block carrying a small screen
# and a knob, a round window where the disc's art turns under glass. The
# cartridge goes in through a slot in the bottom edge, insert end first.
#
#   blender -b --python design/media/reader_blockout.py -- [preview] [render] [motion] [export]

import importlib.util
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ed", os.path.join(HERE, "minidisc_editions.py"))
ed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ed)
md = ed.md
MM = md.MM
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "preview" in ARGS
OUT = os.path.join(md.ROOT, "design", "renders", "reader")
GLB = os.path.join(md.ROOT, "public", "models", "reader.glb")

# Reader layout in reader millimetres: origin at the bottom-left corner,
# y up, the slot along y = 0.
RW, RH, RT = 120.0, 130.0, 16.0      # body
R_CORNER = 7.0
MD_AT = (24.0, 7.0)                  # cartridge's bottom-left corner when seated
MD_Z = (5.0, 10.4)                   # cavity floor and ceiling (cartridge 5 mm + clearance)
SLOT = (22.5, 97.5, 4.4, 11.0)       # x0, x1, z0, z1 of the opening in the bottom wall
DISC = (MD_AT[0] + md.DISC_C[0], MD_AT[1] + md.DISC_C[1])   # disc centre on the reader
WINDOW_R = 30.5                      # round window over the disc
BEZEL = (30.5, 34.0, 1.2)            # ring: inner, outer radius, height proud
BLOCK = (10.0, 86.0, 110.0, 122.0, 3.5)   # coloured block: x0, y0, x1, y1, height proud
SCREEN = (16.0, 91.0, 62.0, 117.0)   # display in the block
KNOB = (90.0, 104.0, 7.0, 9.0)       # x, y, radius, height
BUTTONS = [(72.0, 110.0), (72.0, 97.0)]
SCREWS = [(6.5, 6.5), (113.5, 6.5), (6.5, 79.0), (113.5, 79.0)]


def R(x, y, z=0.0):
    """Reader millimetres to metres, centred on the body."""
    return Vector(((x - RW / 2) * MM, (y - RH / 2) * MM, z * MM))


def rr(name, x0, y0, x1, y1, z0, z1, r, segs=12):
    o = md.rrect(name, 0, 0, x1 - x0, y1 - y0, z0, z1, r, segs)
    # rrect builds in cartridge coordinates (P); shift to reader coordinates.
    o.location = R(x0, y0) - md.P(0, 0)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    o.select_set(False)
    return o


def cyl(name, x, y, r, z0, z1, segs=96):
    o = md.cyl(name, 0, 0, r, z0, z1, segs)
    o.location = R(x, y) - md.P(0, 0)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    o.select_set(False)
    return o


def materials():
    body = md.mat("rd_body", (0.42, 0.43, 0.45), metallic=1.0, rough=0.55)
    block = md.mat("rd_block", (0.22, 0.025, 0.045), rough=0.42, coat=0.2)
    brass = md.mat("rd_brass", (0.83, 0.62, 0.34), metallic=1.0, rough=0.25, aniso=0.6)
    glass = md.mat("rd_glass", (1, 1, 1), rough=0.02, transmission=1.0, ior=1.5)
    dark = md.mat("rd_dark", (0.02, 0.02, 0.022), rough=0.6)
    screw = md.mat("rd_screw", (0.6, 0.61, 0.63), metallic=1.0, rough=0.3)
    screen = md.mat("rd_screen", (1, 1, 1), rough=0.2, image=os.path.join(md.TEX, "md_label_front.png"))
    sb = next(n for n in screen.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    tx = next(n for n in screen.node_tree.nodes if n.type == "TEX_IMAGE")
    screen.node_tree.links.new(tx.outputs["Color"], sb.inputs["Emission Color"])
    sb.inputs["Emission Strength"].default_value = 1.6
    return dict(body=body, block=block, brass=brass, glass=glass, dark=dark, screw=screw, screen=screen)


def build_reader(M):
    body = rr("rd_body", 0, 0, RW, RH, 0, RT, R_CORNER, 16)
    md.bevel(body, 1.2, 4)
    # The cartridge bay, the slot through the bottom wall, the window.
    md.cut(body, rr("bay", MD_AT[0] - 1.0, -5.0, MD_AT[0] + md.W + 1.0, MD_AT[1] + md.H + 1.5, MD_Z[0], MD_Z[1], 1.5))
    md.cut(body, rr("slot", SLOT[0], -5.0, SLOT[1], 4.0, SLOT[2], SLOT[3], 1.0))
    md.cut(body, cyl("win", *DISC, WINDOW_R, MD_Z[1] - 0.5, RT + 1, 192))
    md.finish(body, M["body"])
    parts = [body]
    bez = md.ring("rd_bezel", 0, 0, BEZEL[0], BEZEL[1], RT - 0.2, RT + BEZEL[2], 192)
    bez.location = R(*DISC) - md.P(0, 0); bpy.context.view_layer.objects.active = bez; bez.select_set(True); bpy.ops.object.transform_apply(location=True); bez.select_set(False)
    md.bevel(bez, 0.4, 3); parts.append(md.finish(bez, M["body"]))
    glass = cyl("rd_glass", *DISC, WINDOW_R + 0.2, RT - 1.6, RT - 0.4, 192); parts.append(md.finish(glass, M["glass"]))
    blk = rr("rd_block", BLOCK[0], BLOCK[1], BLOCK[2], BLOCK[3], RT - 0.2, RT + BLOCK[4], 4.0)
    md.cut(blk, rr("scr_cut", SCREEN[0] - 1.2, SCREEN[1] - 1.2, SCREEN[2] + 1.2, SCREEN[3] + 1.2, RT + BLOCK[4] - 1.0, RT + BLOCK[4] + 1, 1.5))
    md.bevel(blk, 0.6, 3); parts.append(md.finish(blk, M["block"]))
    # The display: the cover, lit.
    me = bpy.data.meshes.new("rd_screen")
    import bmesh
    bm = bmesh.new()
    z = RT + BLOCK[4] - 0.9
    vs = [bm.verts.new(R(x, y, z)) for x, y in ((SCREEN[0], SCREEN[1]), (SCREEN[2], SCREEN[1]), (SCREEN[2], SCREEN[3]), (SCREEN[0], SCREEN[3]))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new()
    # Crop the label art's cover area into the display's 46:26 frame.
    for loop, c in zip(f.loops, ((0.0, 0.42), (1.0, 0.42), (1.0, 0.98), (0.0, 0.98))):
        loop[uv].uv = c
    bm.to_mesh(me); bm.free()
    scr = md._link(bpy.data.objects.new("rd_screen", me)); scr.data.materials.append(M["screen"]); parts.append(scr)
    knob = cyl("rd_knob", KNOB[0], KNOB[1], KNOB[2], RT + BLOCK[4] - 0.2, RT + BLOCK[4] + KNOB[3], 96)
    md.bevel(knob, 0.8, 4); parts.append(md.finish(knob, M["brass"]))
    for i, (x, y) in enumerate(BUTTONS):
        b = cyl(f"rd_btn{i}", x, y, 3.2, RT + BLOCK[4] - 0.2, RT + BLOCK[4] + 1.0, 48); md.bevel(b, 0.4, 3); parts.append(md.finish(b, M["dark"]))
    for i, (x, y) in enumerate(SCREWS):
        sc = cyl(f"rd_scr{i}", x, y, 2.6, RT - 0.2, RT + 0.5, 48); md.bevel(sc, 0.3, 3)
        md.cut(sc, cyl(f"rd_tx{i}", x, y, 1.0, RT, RT + 1, 6))
        parts.append(md.finish(sc, M["screw"]))
    root = md._link(bpy.data.objects.new("reader", None))
    for o in parts:
        o.parent = root
    return root


def seat_cartridge():
    """The pre-recorded style cartridge: clear shell, no paper label, the
    printed disc turning; moved into the reader's bay."""
    lab = bpy.data.objects.get("md_label")
    if lab:
        bpy.data.objects.remove(lab, do_unlink=True)
    ed.disc_face("ed_disc_print.png", False)
    sh = next(n for n in bpy.data.materials["md_shell"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    sh.inputs["Base Color"].default_value = (0.86, 0.86, 0.9, 1)
    # Seated: the drive has slid the shutter open.
    bpy.data.objects["md_shutter"].location.y = md.SHUTTER_TRAVEL * MM
    root = bpy.data.objects["minidisc"]
    root.location = R(MD_AT[0] + md.W / 2, MD_AT[1] + md.H / 2, (MD_Z[0] + MD_Z[1]) / 2 - 0.2) - Vector((0, 0, 0))
    return root


def render_stills(reader):
    md.studio()
    sc = bpy.context.scene
    floor = bpy.data.objects["studio_floor"]; floor.location.z = 0
    os.makedirs(OUT, exist_ok=True)
    top = md.camera("cam_top", (0, 0, 0.4), (0, 0, 0), ortho=0.15)
    hero = md.camera("cam_hero", (0.16, -0.24, 0.22), (0.0, 0.004, 0.006), lens=70, fstop=8)
    low = md.camera("cam_low", (0.02, -0.26, 0.05), (0.0, -0.02, 0.008), lens=85, fstop=8)
    bpy.data.objects["md_disc"].rotation_euler.z = math.radians(30)
    for name, cam, res in (("top", top, (1800, 1950)), ("hero", hero, (2400, 1600)), ("slot", low, (2400, 1600))):
        sc.camera = cam
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 40 if PREVIEW else 100
        sc.cycles.samples = 32 if PREVIEW else 192
        sc.render.filepath = os.path.join(OUT, f"reader_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", name, flush=True)


def motion():
    """Insert, play, eject in EEVEE, from the app's top-down view."""
    import shutil, subprocess
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    sc.eevee.use_raytracing = True
    sc.eevee.taa_render_samples = 16 if PREVIEW else 64
    # EEVEE refracts through one clear layer well, not three: the window
    # glass becomes a thin blended sheet so the shell and disc keep theirs.
    g = bpy.data.materials["rd_glass"]; gb = next(n for n in g.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gb.inputs["Transmission Weight"].default_value = 0.0; gb.inputs["Alpha"].default_value = 0.06; gb.inputs["Roughness"].default_value = 0.02
    try:
        g.surface_render_method = "BLENDED"
    except (AttributeError, TypeError):
        pass
    for name in ("md_shell", "md_substrate"):
        m = bpy.data.materials[name]
        for attr, val in (("use_raytrace_refraction", True), ("thickness_mode", "SLAB"), ("surface_render_method", "DITHERED")):
            try:
                setattr(m, attr, val)
            except (AttributeError, TypeError):
                pass
    sc.render.fps = 30
    sc.render.resolution_x, sc.render.resolution_y = (600, 650) if PREVIEW else (1200, 1300)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.camera = bpy.data.objects["cam_top"]
    root, disc, sh = bpy.data.objects["minidisc"], bpy.data.objects["md_disc"], bpy.data.objects["md_shutter"]
    seated = root.location.copy()
    out = seated + Vector((0, -(md.H + 14) * MM, 0))
    F = 210
    for f in range(1, F + 1):
        t = f / 30
        # 0-1.4 s in, settle; 1.6-5.2 s spin; 5.6-6.8 s out.
        def e(u):
            u = min(1, max(0, u)); return u * u * (3 - 2 * u)
        k = e((t - 0.2) / 1.2) - e((t - 5.6) / 1.2)
        root.location = out.lerp(seated, k); root.keyframe_insert("location", frame=f)
        sh.location.y = md.SHUTTER_TRAVEL * MM * (e((t - 1.3) / 0.4) - e((t - 5.3) / 0.3)); sh.keyframe_insert("location", frame=f)
        spin = max(0.0, min(1.0, (t - 1.6) / 0.8)) * max(0.0, min(1.0, (5.4 - t) / 0.6))
        disc.rotation_euler.z = (disc.rotation_euler.z + spin * 2 * math.pi * 1.2 / 30) if f > 1 else 0
        disc.keyframe_insert("rotation_euler", frame=f)
    sc.frame_start, sc.frame_end = 1, F
    d = os.path.join(OUT, "frames_insert"); os.makedirs(d, exist_ok=True)
    sc.render.filepath = os.path.join(d, "f_####")
    bpy.ops.render.render(animation=True)
    ff = shutil.which("ffmpeg") or r"C:/Users/Nick/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.1-full_build/bin/ffmpeg.exe"
    subprocess.run([ff, "-v", "error", "-y", "-framerate", "30", "-i", os.path.join(d, "f_%04d.png"), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.join(OUT, "reader_insert.mp4")], check=True)
    print("rendered insert", flush=True)


if __name__ == "__main__":
    md.PREVIEW = PREVIEW
    md.build()
    M = materials()
    reader = build_reader(M)
    seat_cartridge()
    # Evidence: measured size.
    mins, maxs = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    body = bpy.data.objects["rd_body"]
    for v in body.data.vertices:
        p = body.matrix_world @ v.co
        mins = Vector(map(min, mins, p)); maxs = Vector(map(max, maxs, p))
    print("reader body mm: %.1f x %.1f x %.1f" % tuple((maxs - mins) / MM))
    if "render" in ARGS:
        render_stills(reader)
    if "motion" in ARGS:
        if "render" not in ARGS:
            md.studio(); bpy.data.objects["studio_floor"].location.z = 0
            md.camera("cam_top", (0, 0, 0.4), (0, 0, 0), ortho=0.15)
        motion()
    if "export" in ARGS:
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for o in bpy.data.objects:
            if o.type in {"MESH", "EMPTY"} and not o.name.startswith("studio"):
                o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=GLB, use_selection=True, export_extras=True, export_apply=True, export_yup=True)
        print("exported", GLB, os.path.getsize(GLB))
