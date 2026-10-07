# Compact Cassette, high fidelity, from code. Dimensions from IEC 60094 and
# Wikipedia (100.4 x 63.8 mm, tape 3.81 mm); the anatomy measured from a
# straight-on photo of a clear TDK D90 (Wikimedia Commons, CC BY-SA 3.0) at
# 14.8 px/mm. Origin: the shell's bottom-left corner, the head edge along
# y = 0, z = 0 the parting line.
#
#   blender -b --python design/media/cassette_model.py -- [preview] [render] [motion] [export] [p=0.35]

import importlib.util
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("md", os.path.join(HERE, "minidisc_model.py"))
md = importlib.util.module_from_spec(spec)
spec.loader.exec_module(md)
MM, TEX, ROOT = md.MM, md.TEX, md.ROOT
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "preview" in ARGS
OUT = os.path.join(ROOT, "design", "renders", "cassette")
GLB = os.path.join(ROOT, "public", "models", "cassette.glb")
PROGRESS = next((float(a[2:]) for a in ARGS if a.startswith("p=")), 0.35)

# ---------------------------------------------------------------- measured
W, H, T = 100.4, 63.8, 12.0          # shell
WALL, FACE = 1.3, 1.1                # perimeter wall, face thickness
CORNER_R = 2.2
HUBS = [(28.95, 33.5), (71.45, 33.5)]  # 42.5 mm apart (IEC); y measured
HUB_R, HUB_CORE_R, BORE_R = 11.0, 5.6, 4.2
HUB_HOLE_R = 6.6                     # the opening in the shell over each hub
TEETH = 6
TAPE_W = 3.81
PACK_R = (11.0, 25.0)                # empty hub, full pack (C90-class)
SCREWS = [(3.5, 60.4), (96.9, 60.4), (3.5, 3.1), (96.9, 3.1)]
SCREW_R = 1.9
PILOTS = [(6.3, 46.8), (94.1, 46.8)]
CENTRE_PIN = (50.2, 55.3)
BAND = (25.6, 45.3)                  # moulded lines bounding the clear band
TABS = [(7.0, 13.5), (86.9, 93.4)]   # erase-prevention tab cavities, top edge
RIB_TOP = 16.5                       # fine horizontal ribs from the head edge up
RIB_PITCH = 0.78
TRAP = [(16.5, 0.0), (83.9, 0.0), (80.9, 15.6), (19.5, 15.6)]   # raised trapezoid
CAPSTANS = [(26.5, 4.8), (73.9, 4.8)]
CAPSTAN_R = 2.2
SIDE_RECT = [(33.5, 37.0), (63.4, 66.9)]
HEAD_OPEN = (43.5, 56.9, 5.2)        # x0, x1, depth into the shell
PATH_OPEN = [(4.5, 17.0), (83.4, 95.9)]
GUIDES = [(10.2, 6.5), (90.2, 6.5)]  # round tape-guide recesses / rollers
GUIDE_R = 4.4
LABEL = (5.0, 18.0, 95.4, 59.5)      # cassette_art.py uses the same numbers


def A(x, y, z=0.0):
    return Vector(((x - W / 2) * MM, (y - H / 2) * MM, z * MM))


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


def local_rr(name, x0, y0, x1, y1, z0, z1, r, angle, at):
    """A rounded box given in coordinates about its own pivot, turned by
    `angle` about that pivot, then set down at `at` on the cassette."""
    o = rr(name, W / 2 + x0, H / 2 + y0, W / 2 + x1, H / 2 + y1, z0, z1, r)   # pivot at the world origin
    o.rotation_euler.z = angle
    o.location = A(*at)
    return _apply(o)


def cy(name, x, y, r, z0, z1, segs=96):
    return _place(md.cyl(name, 0, 0, r, z0, z1, segs), x, y)


def ring(name, x, y, r0, r1, z0, z1, segs=192):
    return _place(md.ring(name, 0, 0, r0, r1, z0, z1, segs), x, y)


def prism(name, pts, z0, z1):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bot = [bm.verts.new(A(x, y, z0)) for x, y in pts]; top = [bm.verts.new(A(x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    n = len(pts)
    for i in range(n):
        bm.faces.new([bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]])
    bm.to_mesh(me); bm.free()
    return md._link(bpy.data.objects.new(name, me))


def label_plane(name, image, z, flip=False):
    x0, y0, x1, y1 = LABEL
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    pts = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    vs = [bm.verts.new(A(x, y, z)) for x, y in pts]
    f = bm.faces.new(vs if not flip else list(reversed(vs)))
    lay = bm.loops.layers.uv.new()
    uvs = ((0, 0), (1, 0), (1, 1), (0, 1))
    for loop, c in zip(f.loops, uvs if not flip else [(1 - u, v) for u, v in reversed(uvs)]):
        loop[lay].uv = c
    bm.to_mesh(me); bm.free()
    o = md._link(bpy.data.objects.new(name, me))
    m = md.mat(name + "_m", (1, 1, 1), rough=0.55, image=os.path.join(TEX, image))
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); tx = next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
    m.node_tree.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    o.data.materials.append(m)
    return o


# ---------------------------------------------------------------- materials
SHELL_TINT = (0.9, 0.9, 0.93)


def materials():
    tape = md.mat("cs_tape", (0.11, 0.065, 0.035), rough=0.26, aniso=0.75)    # oxide edge, radial sheen
    return {
        "shell": md.mat("cs_shell", SHELL_TINT, rough=0.04, transmission=1.0, ior=1.55),
        "hub": md.mat("cs_hub", (0.9, 0.89, 0.86), rough=0.4),
        "clip": md.mat("cs_clip", (0.85, 0.08, 0.06), rough=0.4),
        "tape": tape,
        "tape_face": md.mat("cs_tape_face", (0.03, 0.02, 0.015), rough=0.22),
        "roller": md.mat("cs_roller", (0.93, 0.93, 0.92), rough=0.3),
        "felt": md.mat("cs_felt", (0.55, 0.48, 0.36), rough=1.0),
        "spring": md.mat("cs_spring", (0.78, 0.55, 0.3), metallic=1.0, rough=0.3),
        "shield": md.mat("cs_shield", (0.7, 0.71, 0.73), metallic=1.0, rough=0.35),
        "screw": md.mat("cs_screw", (0.06, 0.06, 0.065), metallic=0.8, rough=0.35),
    }


# ---------------------------------------------------------------- parts
def shell_half(side, M):
    s = side
    z_out, z_in = s * T / 2, 0.0
    z0, z1 = sorted((z_in, z_out))
    o = rr(f"cs_shell_{'a' if s > 0 else 'b'}", 0, 0, W, H, z0, z1, CORNER_R, 12)
    md.bevel(o, 0.35, 3)
    cz0, cz1 = sorted((z_in - s * 0.1, z_out - s * FACE))
    md.cut(o, rr("cav", WALL, WALL, W - WALL, H - WALL, cz0, cz1, 0.8))
    thru = sorted((z_out + s, z_in - s))
    for i, (x, y) in enumerate(HUBS):
        md.cut(o, cy(f"hubhole{i}", x, y, HUB_HOLE_R, *thru, 96))
    for i, (x, y) in enumerate(PILOTS):
        md.cut(o, cy(f"pilot{i}", x, y, 0.95, *thru, 32))
    # The head edge: openings into the shell, through both halves.
    edge = (-3.0, 3.0)
    md.cut(o, rr("head", HEAD_OPEN[0], -2, HEAD_OPEN[1], HEAD_OPEN[2], *edge, 0.6))
    for i, (a, b) in enumerate(SIDE_RECT):
        md.cut(o, rr(f"srect{i}", a, -2, b, 7.0, -2.4, 2.4, 0.4))
    for i, (a, b) in enumerate(PATH_OPEN):
        md.cut(o, rr(f"path{i}", a, -2, b, 3.6, -2.4, 2.4, 0.5))
    for i, (x, y) in enumerate(CAPSTANS):
        md.cut(o, cy(f"cap{i}", x, y, CAPSTAN_R, *thru, 48))
    if s > 0:
        # Screw counterbores, the label recess, the moulded band lines, the
        # ribbed head area with its raised trapezoid, the guide recesses.
        for i, (x, y) in enumerate(SCREWS):
            md.cut(o, cy(f"cb{i}", x, y, SCREW_R + 0.25, z_out - 1.2, z_out + 1, 48))
        md.cut(o, rr("lab", LABEL[0], LABEL[1], LABEL[2], LABEL[3], z_out - 0.2, z_out + 1, 1.0))
        for i, y in enumerate(BAND):
            md.cut(o, rr(f"band{i}", 2.0, y - 0.12, W - 2.0, y + 0.12, z_out - 0.35, z_out + 1, 0.1))
        for k in range(int((RIB_TOP - 1.0) / RIB_PITCH)):
            y = 1.0 + k * RIB_PITCH
            md.cut(o, rr(f"rib{k}", 1.6, y, W - 1.6, y + 0.26, z_out - 0.14, z_out + 1, 0.1))
        for i, (x, y) in enumerate(GUIDES):
            md.cut(o, cy(f"gr{i}", x, y, GUIDE_R, z_out - 0.4, z_out + 1, 96))
        trap = prism("trap", TRAP, z_out - 0.05, z_out + 0.35)
        md.bevel(trap, 0.12, 2)
        md.join(o, trap)
        pin = cy("cpin", *CENTRE_PIN, 0.7, z_out - 0.1, z_out + 0.05, 24)
        md.join(o, pin)
        for i, (a, b) in enumerate(TABS):
            md.cut(o, rr(f"tab{i}", a, H - 3.6, b, H + 1, z_out - 3.0, z_out + 1, 0.4))
    else:
        md.cut(o, rr("labb", LABEL[0], LABEL[1], LABEL[2], LABEL[3], z_out - 1, z_out + 0.2, 1.0))
    return md.finish(o, M["shell"])


def hub(i, M):
    x, y = HUBS[i]
    h = TAPE_W + 0.2
    o = cy(f"cs_hub{i}", x, y, HUB_R, -h / 2, h / 2, 128)
    md.cut(o, cy(f"bore{i}", x, y, BORE_R, -5, 5, 64))
    for k in range(TEETH):
        a = 2 * math.pi * k / TEETH
        # A true union: joined overlapping meshes break the slot cuts that follow.
        md.boolean(o, local_rr(f"t{i}{k}", -0.6, BORE_R - 1.1, 0.6, BORE_R + 0.4, -h / 2, h / 2, 0.15, a, (x, y)), "UNION")
    # The flange's ring of slots, as moulded.
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        md.cut(o, local_rr(f"sl{i}{k}", -1.4, 8.7, 1.4, 9.4, -5, 5, 0.3, a, (x, y)))
    md.bevel(o, 0.2, 2)
    md.finish(o, M["hub"])
    clip = local_rr(f"cs_clip{i}", -1.6, 9.0, 1.6, HUB_R + 0.05, -h / 2 - 0.05, h / 2 + 0.05, 0.4, math.radians(-35 if i == 0 else 35), (x, y))
    md.finish(clip, M["clip"])
    root = md._link(bpy.data.objects.new(f"cs_spool{i}", None)); root.location = A(x, y)
    bpy.context.view_layer.update()
    for c in (o, clip):
        c.parent = root; c.matrix_parent_inverse = root.matrix_world.inverted()
    return root


def pack_radii(p):
    """Tape moves from the left pack to the right; area is conserved."""
    r0, R = PACK_R
    a = R * R - r0 * r0
    return math.sqrt(r0 * r0 + a * (1 - p)), math.sqrt(r0 * r0 + a * p)


def packs(M, p):
    """Each pack is a 1 mm disc scaled to its radius (the hub hides the
    middle), so its size can be keyed as tape moves across."""
    out = []
    for i, r in enumerate(pack_radii(p)):
        o = cy(f"cs_pack{i}", W / 2, H / 2, 1.0, -TAPE_W / 2, TAPE_W / 2, 192)   # at the origin
        o.location = A(*HUBS[i])
        o.scale = (r, r, 1)
        md.finish(o, M["tape"])
        out.append(o)
    return out


def tape_path(M, p):
    """The tape from each pack round its guide roller and along the head edge."""
    rL, rR = pack_radii(p)
    y = 1.9
    parts = []
    for i, (gx, gy) in enumerate(GUIDES):
        r = cy(f"cs_roller{i}", gx, gy, 2.0, -TAPE_W / 2 - 0.4, TAPE_W / 2 + 0.4, 48)
        parts.append(md.finish(r, M["roller"]))
    run = rr("cs_tape_run", GUIDES[0][0], y - 0.05, GUIDES[1][0], y + 0.05, -TAPE_W / 2, TAPE_W / 2, 0.02)
    parts.append(md.finish(run, M["tape_face"]))
    # From each pack's outer edge down to its roller: a 1 mm strip from its
    # pivot, aimed and stretched by legs() so it follows the pack's size.
    for i in range(2):
        st = rr(f"cs_tape_leg{i}", W / 2 - 0.05, H / 2, W / 2 + 0.05, H / 2 + 1.0, -TAPE_W / 2, TAPE_W / 2, 0.02)
        parts.append(md.finish(st, M["tape_face"]))
    legs(p)
    pad = rr("cs_pad", 47.2, 2.15, 53.2, 3.3, -1.6, 1.6, 0.2); parts.append(md.finish(pad, M["felt"]))
    spring = rr("cs_spring", 42.0, 3.3, 58.4, 3.6, -1.4, 1.4, 0.1); parts.append(md.finish(spring, M["spring"]))
    shield = rr("cs_shield", 45.6, 3.6, 54.8, 4.1, -3.4, 3.4, 0.1); parts.append(md.finish(shield, M["shield"]))
    return parts


def legs(p):
    for i, ((hx, hy), (gx, gy), r) in enumerate(zip(HUBS, GUIDES, pack_radii(p))):
        sx = hx - r if i == 0 else hx + r
        tx = gx - 2.0 if i == 0 else gx + 2.0
        dx, dy = tx - sx, gy - hy
        o = bpy.data.objects[f"cs_tape_leg{i}"]
        o.location = A(sx, hy)
        o.rotation_euler = (0, 0, math.atan2(dy, dx) - math.pi / 2)
        o.scale = (1, math.hypot(dx, dy), 1)


def screws(M):
    out = []
    for i, (x, y) in enumerate(SCREWS):
        h = cy(f"cs_screw{i}", x, y, SCREW_R, T / 2 - 1.2, T / 2 - 0.3, 48)
        md.bevel(h, 0.25, 3, 30)
        for j, (dx, dy) in enumerate(((1.4, 0.22), (0.22, 1.4))):
            md.cut(h, rr(f"x{i}{j}", x - dx, y - dy, x + dx, y + dy, T / 2 - 0.7, T / 2, 0.05))
        out.append(md.finish(h, M["screw"]))
    return out


def build(p=PROGRESS):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = materials()
    a, b = shell_half(+1, M), shell_half(-1, M)
    spools = [hub(0, M), hub(1, M)]
    pk = packs(M, p)
    tp = tape_path(M, p)
    sc = screws(M)
    la = label_plane("cs_label_a", "cs_label_a.png", T / 2 - 0.18)
    lb = label_plane("cs_label_b", "cs_label_b.png", -T / 2 + 0.18, flip=True)
    root = md._link(bpy.data.objects.new("cassette", None))
    for o in (a, b, *spools, *pk, *tp, *sc, la, lb):
        o.parent = root
    root["width_mm"], root["height_mm"], root["thickness_mm"] = W, H, T
    root["hubs_mm"] = [list(h) for h in HUBS]
    root["pack_radii_mm"] = list(PACK_R)
    root["progress"] = p
    return root


# ---------------------------------------------------------------- render
def mid_floor():
    """A mid-grey floor: a clear shell and dark tape vanish on near-black."""
    md.studio()
    f = bpy.data.objects["studio_floor"]
    f.location.z = -T / 2 * MM - 0.0002
    next(n for n in f.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.2, 0.2, 0.205, 1)


def render(root):
    mid_floor()
    sc = bpy.context.scene
    os.makedirs(OUT, exist_ok=True)
    shots = [
        ("front", md.camera("cam_front", (0, 0, 0.35), (0, 0, 0), ortho=0.112), (1800, 1240)),
        ("hero", md.camera("cam_hero", (0.13, -0.2, 0.17), (0.0, 0.003, 0.0), lens=70, fstop=5.6), (2400, 1600)),
        ("edge", md.camera("cam_edge", (0.03, -0.22, 0.03), (0.0, -0.03, 0.0), lens=100, fstop=32, focus=(0.0, -0.032, 0.0)), (2400, 1600)),
    ]
    for name, cam, res in shots:
        sc.camera = cam
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 40 if PREVIEW else 100
        sc.cycles.samples = 32 if PREVIEW else 256
        sc.render.filepath = os.path.join(OUT, f"cassette_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", name, flush=True)


def motion():
    """EEVEE, top-down (the app's view). Play: true tape speed, 4.76 cm/s;
    each hub turns at v / r. Time-lapse: a whole side in six seconds."""
    import shutil, subprocess
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    sc.eevee.use_raytracing = True
    sc.eevee.taa_render_samples = 16 if PREVIEW else 64
    m = bpy.data.materials["cs_shell"]
    for attr, val in (("use_raytrace_refraction", True), ("thickness_mode", "SLAB"), ("surface_render_method", "DITHERED")):
        try:
            setattr(m, attr, val)
        except (AttributeError, TypeError):
            pass
    sc.render.fps = 30
    sc.render.resolution_x, sc.render.resolution_y = (720, 496) if PREVIEW else (1440, 992)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.camera = bpy.data.objects["cam_front"]
    spools = [bpy.data.objects[f"cs_spool{i}"] for i in range(2)]
    pk = [bpy.data.objects[f"cs_pack{i}"] for i in range(2)]
    legs_o = [bpy.data.objects[f"cs_tape_leg{i}"] for i in range(2)]
    V = 47.625                      # mm/s
    SIDE_S = 45 * 60                # a C90 side
    ff = shutil.which("ffmpeg") or r"C:/Users/Nick/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.1-full_build/bin/ffmpeg.exe"

    def clip(name, frames, progress_at, speed_at):
        ang = [0.0, 0.0]
        for f in range(1, frames + 1):
            p = progress_at(f / 30)
            rs = pack_radii(p)
            for i in range(2):
                ang[i] += V * speed_at(f / 30) / max(rs[i], PACK_R[0]) / 30
                spools[i].rotation_euler.z = ang[i]; spools[i].keyframe_insert("rotation_euler", frame=f)
                pk[i].scale = (rs[i], rs[i], 1); pk[i].keyframe_insert("scale", frame=f)
            legs(p)
            for o in legs_o:
                o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f); o.keyframe_insert("scale", frame=f)
        sc.frame_start, sc.frame_end = 1, frames
        d = os.path.join(OUT, "frames_" + name); os.makedirs(d, exist_ok=True)
        sc.render.filepath = os.path.join(d, "f_####")
        bpy.ops.render.render(animation=True)
        subprocess.run([ff, "-v", "error", "-y", "-framerate", "30", "-i", os.path.join(d, "f_%04d.png"), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.join(OUT, f"cassette_{name}.mp4")], check=True)
        for o in (*spools, *pk, *legs_o):
            o.animation_data_clear()
        print("rendered", name, flush=True)

    clip("play", 150, lambda t: PROGRESS + t / SIDE_S, lambda t: 1.0)
    # A whole side in six seconds: the tape's speed is SIDE_S / 6 times play.
    clip("timelapse", 180, lambda t: min(1.0, t / 6.0), lambda t: SIDE_S / 6.0)


def export():
    os.makedirs(os.path.dirname(GLB), exist_ok=True)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in bpy.data.objects:
        if o.type in {"MESH", "EMPTY"} and not o.name.startswith(("studio", "cam_")):
            o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=GLB, use_selection=True, export_extras=True, export_apply=True, export_yup=True)
    print("exported", GLB, os.path.getsize(GLB))


if __name__ == "__main__":
    md.PREVIEW = PREVIEW
    root = build()
    mins, maxs = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for n in ("cs_shell_a", "cs_shell_b"):
        o = bpy.data.objects[n]
        for v in o.data.vertices:
            q = o.matrix_world @ v.co
            mins = Vector(map(min, mins, q)); maxs = Vector(map(max, maxs, q))
    print("shell mm: %.2f x %.2f x %.2f" % tuple((maxs - mins) / MM))
    print("pack radii mm at p=%.2f: %.2f, %.2f" % (PROGRESS, *pack_radii(PROGRESS)))
    print("vertices:", sum(len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH"))
    if "export" in ARGS:
        export()
    if "render" in ARGS:
        render(root)
    if "motion" in ARGS:
        if "render" not in ARGS:
            mid_floor()
            md.camera("cam_front", (0, 0, 0.35), (0, 0, 0), ortho=0.112)
        motion()
