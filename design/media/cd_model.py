# Compact Disc and jewel case, high fidelity, from code.
# Disc: IEC 60908 / Wikipedia (120 mm, 1.2 mm, 15 mm hole, programme from
# r 25 to 58 mm, 1.6 µm pitch); hub rings measured from a straight-on photo
# of the read side (Wikimedia Commons, Verbatim CD-R, CC BY-SA 4.0) at
# 14.0 px/mm. Jewel case: 142 x 125 x 10.4 mm (Wikipedia); tray, rosette and
# tabs measured from a straight-on photo (Wikimedia Commons, CC0) at
# 12.15 px/mm. Origin: the case's bottom-left corner; the hinge on the left.
#
#   blender -b --python design/media/cd_model.py -- [preview] [render] [motion] [export]

import importlib.util
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("es", os.path.join(HERE, "minidisc_edition_studies.py"))
es = importlib.util.module_from_spec(spec)
spec.loader.exec_module(es)
md = es.md
MM, TEX, ROOT = md.MM, md.TEX, md.ROOT
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "preview" in ARGS
OUT = os.path.join(ROOT, "design", "renders", "cd")
GLB = os.path.join(ROOT, "public", "models", "cd.glb")

# ---------------------------------------------------------------- disc (mm)
R_DISC, R_HOLE, T_DISC = 60.0, 7.5, 1.2
R_STACK = (16.5, 17.5)              # stacking ring on the read side, 0.1 proud
R_METAL = (22.0, 58.6)              # aluminium layer (mirror band from 22, programme from 25)
# ---------------------------------------------------------------- case (mm)
CW, CH, CT = 142.0, 125.0, 10.4
BASE_T, LID_T = 7.4, 3.0
WALL = 1.2
TRAY = (6.0, 3.0, 140.0, 122.0)
TRAY_Z = (1.4, 6.6)
SPINE = (6.0, 17.3)                 # the tray's ribbed spine section
DISC_C = (77.0, 62.5)               # disc centre on the tray
RECESS_R = 60.6
ROSETTE = (5.8, 11.5, 13.2)         # inner hole, teeth tips/out, outer ring
TEETH = 12
TABS = [(33.7, 3.4), (117.7, 3.4), (33.7, 121.6), (117.7, 121.6)]
BOOKLET = (19.5, 2.5, 139.5, 122.5)
INLAY = (2.0, 3.5, 140.0, 121.5)


def A(x, y, z=0.0):
    return Vector(((x - CW / 2) * MM, (y - CH / 2) * MM, z * MM))


def _apply(o):
    for s in bpy.context.selected_objects:
        s.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True)
    o.select_set(False)
    return o


def _place(o, x, y):
    o.location = A(x, y) - md.P(0, 0)
    return _apply(o)


def rr(name, x0, y0, x1, y1, z0, z1, r, segs=10):
    return _place(md.rrect(name, 0, 0, x1 - x0, y1 - y0, z0, z1, r, segs), x0, y0)


def cy(name, x, y, r, z0, z1, segs=128):
    return _place(md.cyl(name, 0, 0, r, z0, z1, segs), x, y)


def ring(name, x, y, r0, r1, z0, z1, segs=256):
    return _place(md.ring(name, 0, 0, r0, r1, z0, z1, segs), x, y)


def local_rr(name, x0, y0, x1, y1, z0, z1, r, angle, at):
    o = rr(name, CW / 2 + x0, CH / 2 + y0, CW / 2 + x1, CH / 2 + y1, z0, z1, r)
    o.rotation_euler.z = angle; o.location = A(*at)
    return _apply(o)


def flat(name, x0, y0, x1, y1, z, mat, flip=False):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new(A(x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    f = bm.faces.new(vs if not flip else list(reversed(vs)))
    lay = bm.loops.layers.uv.new()
    uvs = ((0, 0), (1, 0), (1, 1), (0, 1))
    for loop, c in zip(f.loops, uvs if not flip else [(u, v) for u, v in reversed(uvs)]):
        loop[lay].uv = c
    bm.to_mesh(me); bm.free()
    o = md._link(bpy.data.objects.new(name, me)); o.data.materials.append(mat)
    return o


def disc_face(name, r, z, mat, flip=False, segs=256):
    """A flat disc with planar UVs across the 120 mm square."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    cx, cyy = DISC_C
    c = bm.verts.new(A(cx, cyy, z)); rim = [bm.verts.new(A(cx + r * math.cos(2 * math.pi * i / segs), cyy + r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)]
    lay = bm.loops.layers.uv.new()
    for i in range(segs):
        vs = [c, rim[i], rim[(i + 1) % segs]]
        f = bm.faces.new(vs if not flip else list(reversed(vs)))
        for loop in f.loops:
            p = loop.vert.co; q = A(cx, cyy)
            loop[lay].uv = ((p.x - q.x) / (120 * MM) + 0.5, (p.y - q.y) / (120 * MM) + 0.5)
    bm.to_mesh(me); bm.free()
    o = md._link(bpy.data.objects.new(name, me)); o.data.materials.append(mat)
    return o


def image_mat(name, image, rough=0.5, coat=0.0, alpha=False):
    m = md.mat(name, (1, 1, 1), rough=rough, coat=coat, image=os.path.join(TEX, image))
    if alpha:
        b = es.bsdf(m); tx = next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
        m.node_tree.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    return m


# ---------------------------------------------------------------- materials
def materials():
    data = md.diffraction("cd_metal")
    # Pressed to the album's length: the band texture, projected across the disc.
    nt = data.node_tree; b = es.bsdf(data)
    rainbow = b.inputs["Base Color"].links[0].from_socket
    band = es.planar(data, "cd_band.png", (120, 120), ((DISC_C[0] - CW / 2), (DISC_C[1] - CH / 2)))
    nt.links.new(es.mix_rgb(nt, (0.9, 0.9, 0.92), rainbow, band.outputs["Color"]), b.inputs["Base Color"])
    nt.links.new(es.mix_float(nt, 0.05, 0.14, band.outputs["Color"]), b.inputs["Roughness"])
    return {
        "poly": md.mat("cd_poly", (1, 1, 1), rough=0.01, transmission=1.0, ior=1.58),
        "metal": data,
        "print": image_mat("cd_print_m", "cd_print.png", rough=0.4, coat=0.2, alpha=True),
        "case": md.mat("cd_case", (0.97, 0.97, 0.98), rough=0.03, transmission=1.0, ior=1.59),
        "tray": md.mat("cd_tray", (0.02, 0.02, 0.022), rough=0.55),
        "booklet": image_mat("cd_booklet_m", "cd_booklet.png", rough=0.45, coat=0.15),
        "inlay": image_mat("cd_inlay_m", "cd_inlay.png", rough=0.55),
    }


# ---------------------------------------------------------------- parts
def disc(M):
    cx, cyy = DISC_C
    z0 = 0.0
    sub = ring("cd_substrate", cx, cyy, R_HOLE, R_DISC, z0, z0 + T_DISC, 256)
    md.bevel(sub, 0.25, 3)
    stack = ring("cd_stack", cx, cyy, R_STACK[0], R_STACK[1], z0 - 0.1, z0 + 0.05, 192)
    md.join(sub, stack)
    md.finish(sub, M["poly"])
    metal = ring("cd_metal_layer", cx, cyy, R_METAL[0], R_METAL[1], z0 + T_DISC - 0.03, z0 + T_DISC - 0.01, 256)
    md.finish(metal, M["metal"])
    face = disc_face("cd_print", R_DISC - 1.0, z0 + T_DISC + 0.012, M["print"])
    root = md._link(bpy.data.objects.new("cd_disc", None)); root.location = A(cx, cyy, 0)
    bpy.context.view_layer.update()
    for o in (sub, metal, face):
        o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()
    return root


def case(M):
    parts = {}
    # Base: clear, hollow, the inlay printed side up under the tray.
    base = rr("cd_base", 0, 0, CW, CH, 0, BASE_T, 1.2, 8)
    md.cut(base, rr("cd_base_in", WALL, WALL, CW - WALL, CH - WALL, WALL, BASE_T + 1, 0.6))
    md.bevel(base, 0.3, 2)
    parts["base"] = md.finish(base, M["case"])
    parts["inlay"] = flat("cd_inlay", *INLAY, WALL + 0.05, M["inlay"])
    # Tray: black, the disc recess, the rosette of sprung teeth, the ribbed spine.
    tray = rr("cd_tray", *TRAY, *TRAY_Z, 1.0)
    md.cut(tray, cy("cd_recess", *DISC_C, RECESS_R, TRAY_Z[1] - 1.6, TRAY_Z[1] + 1, 256))
    md.cut(tray, cy("cd_ros_hole", *DISC_C, ROSETTE[2] + 0.4, TRAY_Z[1] - 3.0, TRAY_Z[1] + 1, 128))
    for k in range(int((SPINE[1] - SPINE[0] - 1.2) / 0.9)):
        x = SPINE[0] + 0.8 + k * 0.9
        md.cut(tray, rr(f"cd_sp{k}", x, TRAY[1] + 1.0, x + 0.35, TRAY[3] - 1.0, TRAY_Z[1] - 0.25, TRAY_Z[1] + 1, 0.1))
    md.bevel(tray, 0.25, 2)
    parts["tray"] = md.finish(tray, M["tray"])
    ros = ring("cd_rosette", *DISC_C, ROSETTE[1] + 0.2, ROSETTE[2], TRAY_Z[1] - 3.0, TRAY_Z[1] - 1.0, 128)
    for k in range(TEETH):
        a = 2 * math.pi * k / TEETH
        tooth = local_rr(f"cd_tooth{k}", -0.85, ROSETTE[0], 0.85, ROSETTE[1] + 0.6, TRAY_Z[1] - 3.0, TRAY_Z[1] - 1.0 + 1.1, 0.4, a, DISC_C)
        md.boolean(ros, tooth, "UNION")
    md.bevel(ros, 0.15, 2)
    parts["rosette"] = md.finish(ros, M["tray"])
    # Lid: clear, the booklet under it, held by four tabs; hinge on the left.
    lid = rr("cd_lid", 0, 0, CW, CH, BASE_T, CT, 1.2, 8)
    md.cut(lid, rr("cd_lid_in", WALL, WALL, CW - WALL, CH - WALL, BASE_T - 1, CT - 1.0, 0.6))
    for i, (x, y) in enumerate(TABS):
        tab = cy(f"cd_tab{i}", x, y, 4.6, CT - 2.0, CT - 1.0, 64)
        md.cut(tab, rr(f"cd_tabcut{i}", x - 6, y - (8 if y < CH / 2 else 0), x + 6, y + (0 if y < CH / 2 else 8), CT - 3, CT, 0.1))
        md.boolean(lid, tab, "UNION")
    md.bevel(lid, 0.3, 2)
    md.finish(lid, M["case"])
    book = flat("cd_booklet", *BOOKLET, CT - 1.05, M["booklet"])
    hinge = md._link(bpy.data.objects.new("cd_hinge", None)); hinge.location = A(1.5, CH / 2, BASE_T + 1.5)
    bpy.context.view_layer.update()
    for o in (lid, book):
        o.parent = hinge; o.matrix_parent_inverse = hinge.matrix_world.inverted()
    parts["lid"] = hinge
    return parts


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = materials()
    parts = case(M)
    d = disc(M)
    d.location.z = (TRAY_Z[1] - 1.0 + 0.4) * MM       # resting on the rosette's ring
    root = md._link(bpy.data.objects.new("cd", None))
    for o in (*parts.values(), d):
        o.parent = root
    root["case_mm"] = [CW, CH, CT]
    root["disc_centre_mm"] = list(DISC_C)
    return root, parts, d


# ---------------------------------------------------------------- render
def render(parts, d):
    md.studio()
    bpy.data.objects["studio_floor"].location.z = -0.0002
    sc = bpy.context.scene
    os.makedirs(OUT, exist_ok=True)
    lid = parts["lid"]
    case_objs = [o for o in bpy.data.objects if o.name.startswith(("cd_base", "cd_inlay", "cd_tray", "cd_rosette", "cd_lid", "cd_booklet"))]
    disc_objs = [o for o in bpy.data.objects if o.name.startswith(("cd_substrate", "cd_metal_layer", "cd_print"))]

    def show(objs, on):
        for o in objs:
            o.hide_render = not on

    shots = []
    # The disc alone: label side and read side, from above.
    top = md.camera("cam_disc", A(*DISC_C, 300), A(*DISC_C, 0), ortho=0.128)
    hero_disc = md.camera("cam_disc_hero", A(DISC_C[0] + 120, DISC_C[1] - 190, 150), A(*DISC_C, 0), lens=70, fstop=5.6)
    case_top = md.camera("cam_case", (0, 0, 0.5), (0, 0, 0), ortho=0.152)
    case_hero = md.camera("cam_case_hero", (0.2, -0.27, 0.24), (0.0, 0.004, 0.0), lens=70, fstop=8)
    rosette = md.camera("cam_rosette", A(DISC_C[0] + 40, DISC_C[1] - 60, 55), A(*DISC_C, 4), lens=100, fstop=11)

    def shot(name, cam, res, samples=256):
        sc.camera = cam
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 40 if PREVIEW else 100
        sc.cycles.samples = 32 if PREVIEW else samples
        sc.render.filepath = os.path.join(OUT, f"cd_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", name, flush=True)

    show(case_objs, False); d.location.z = 0
    d.rotation_euler = (0, 0, math.radians(20)); shot("disc_label", top, (1800, 1800))
    d.rotation_euler = (math.pi, 0, math.radians(20)); d.location.z = T_DISC * MM; shot("disc_read", top, (1800, 1800))
    d.rotation_euler = (0, 0, math.radians(20)); d.location.z = 0; shot("disc_hero", hero_disc, (2400, 1600))
    show(case_objs, True); d.location.z = (TRAY_Z[1] - 1.0 + 0.4) * MM
    shot("case_closed", case_top, (2000, 1760))
    lid.rotation_euler.y = -math.radians(100); shot("case_open", case_hero, (2400, 1600))
    show([o for o in bpy.data.objects if o.name.startswith("cd_lid") or o.name.startswith("cd_booklet")], False)
    show(disc_objs, False); shot("rosette", rosette, (2400, 1600))
    show(disc_objs, True)
    show([o for o in bpy.data.objects if o.name.startswith("cd_lid") or o.name.startswith("cd_booklet")], True)
    lid.rotation_euler.y = 0


def motion(parts, d):
    """EEVEE, from above: the disc turning on its own. The rainbow spokes stay
    where the light puts them while the printed label turns under them."""
    import shutil, subprocess
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    sc.eevee.use_raytracing = True
    sc.eevee.taa_render_samples = 16 if PREVIEW else 64
    for n in ("cd_poly", "cd_case"):
        m = bpy.data.materials[n]
        for attr, val in (("use_raytrace_refraction", True), ("thickness_mode", "SLAB"), ("surface_render_method", "DITHERED")):
            try:
                setattr(m, attr, val)
            except (AttributeError, TypeError):
                pass
    sc.render.fps = 30
    sc.render.resolution_x, sc.render.resolution_y = (600, 600) if PREVIEW else (1200, 1200)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    for o in bpy.data.objects:
        if o.name.startswith(("cd_base", "cd_inlay", "cd_tray", "cd_rosette", "cd_lid", "cd_booklet")):
            o.hide_render = True
    d.location.z = 0
    sc.camera = bpy.data.objects.get("cam_disc") or md.camera("cam_disc", A(*DISC_C, 300), A(*DISC_C, 0), ortho=0.128)
    # Read side up: the rainbow is the subject. A CD at the start of a disc
    # turns at about 500 rpm; shown at 1/10 so the label can be followed.
    d.rotation_euler = (math.pi, 0, 0); d.location.z = T_DISC * MM
    F = 180
    for f in range(1, F + 1):
        d.rotation_euler.z = 2 * math.pi * (500 / 60 / 10) * (f - 1) / 30
        d.keyframe_insert("rotation_euler", frame=f)
    sc.frame_start, sc.frame_end = 1, F
    dd = os.path.join(OUT, "frames_spin"); os.makedirs(dd, exist_ok=True)
    sc.render.filepath = os.path.join(dd, "f_####")
    bpy.ops.render.render(animation=True)
    ff = shutil.which("ffmpeg") or r"C:/Users/Nick/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.1-full_build/bin/ffmpeg.exe"
    subprocess.run([ff, "-v", "error", "-y", "-framerate", "30", "-i", os.path.join(dd, "f_%04d.png"), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.join(OUT, "cd_spin.mp4")], check=True)
    print("rendered spin", flush=True)


def export():
    os.makedirs(os.path.dirname(GLB), exist_ok=True)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in bpy.data.objects:
        if o.type in {"MESH", "EMPTY"} and not o.name.startswith(("studio", "cam_")):
            o.select_set(True)
    # The 1000 dpi print, booklet and inlay are PNG in Blender; WebP keeps the
    # file a size the app can load (it was 30 MB with PNG).
    bpy.ops.export_scene.gltf(filepath=GLB, use_selection=True, export_extras=True, export_apply=True, export_yup=True,
                              export_image_format="WEBP", export_image_quality=88)
    print("exported", GLB, os.path.getsize(GLB))


if __name__ == "__main__":
    md.PREVIEW = PREVIEW
    root, parts, d = build()
    for n in ("cd_base", "cd_substrate"):
        o = bpy.data.objects[n]
        ws = [o.matrix_world @ v.co for v in o.data.vertices]
        mn = [min(w[i] for w in ws) / MM for i in range(3)]; mx = [max(w[i] for w in ws) / MM for i in range(3)]
        print(n, "mm: %.2f x %.2f x %.2f" % tuple(mx[i] - mn[i] for i in range(3)))
    print("vertices:", sum(len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH"))
    if "export" in ARGS:
        export()
    if "render" in ARGS:
        render(parts, d)
    if "motion" in ARGS:
        if "render" not in ARGS:
            md.studio(); bpy.data.objects["studio_floor"].location.z = -0.0002
        motion(parts, d)
