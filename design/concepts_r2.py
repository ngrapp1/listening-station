# Look round 2 (owner, 23 October 2026: "skinned the same model three times").
# Three genuinely different directions, each from different kept references,
# differing in object, framing and world. Concept grade, high finish: new forms
# modelled quickly, Cycles light and materials; only the chosen one is built
# for Unreal. Each run builds one direction and renders the TV view (top-down)
# and a perspective hero view.
#   blender -b --python design/concepts_r2.py -- capsule|kissa|machine [preview]
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
WHICH = ARGS[0] if ARGS else "capsule"
PREVIEW = "preview" in ARGS
ROOT = r"C:/dev/listening-station"
OUT = ROOT + "/design/renders/look2"
CHORD_MM = 1.0                                     # concept grade: 1 mm chords
EXPOSURE = {"capsule": -1.3, "kissa": -1.3, "machine": 0.0}
exec(open(ROOT + "/design/hardsurface.py", encoding="utf-8").read())

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ------------------------------------------------------------------ materials

def mat(name, rgb=(0.8, 0.8, 0.8), metal=0.0, rough=0.4, coat=0.0, coat_rough=0.1, trans=0.0, emit=None, emit_k=0.0,
        aniso=0.0, radial=False, ior=1.5, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = coat_rough
    p.inputs["Transmission Weight"].default_value = trans
    p.inputs["IOR"].default_value = ior
    p.inputs["Alpha"].default_value = alpha
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = emit_k
    if aniso:
        p.inputs["Anisotropic"].default_value = aniso
        if radial:                                  # circular tangent about the object origin: radial highlights
            t = m.node_tree.nodes.new("ShaderNodeTangent")
            t.direction_type = "RADIAL"
            t.axis = "Z"
            m.node_tree.links.new(t.outputs["Tangent"], p.inputs["Tangent"])
    return m, p


def textured(m, p, path, socket="Base Color", scale=1.0, box=False, tint=None):
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    if socket != "Base Color":
        tex.image.colorspace_settings.name = "Non-Color"
    if box:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        tex.projection = "BOX"
        tex.projection_blend = 0.2
    out = tex.outputs["Color"]
    if tint:
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        nt.links.new(out, mul.inputs["A"])
        mul.inputs["B"].default_value = (*tint, 1)
        out = mul.outputs["Result"]
    if socket == "Normal":
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(out, nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    elif socket == "Roughness":
        nt.links.new(tex.outputs["Color"], p.inputs["Roughness"])
    else:
        nt.links.new(out, p.inputs[socket])
    return tex


def grooves(m, p, strength=0.06, scale=520.0):
    """Fine concentric rings as a bump (the record is centred on its origin)."""
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type = "RINGS"
    w.rings_direction = "Z"
    w.inputs["Scale"].default_value = scale
    w.inputs["Distortion"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = 0.0002
    nt.links.new(w.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"])


def centre(o, cx, cy):
    """Move the object's origin to (cx, cy) mm (radial tangents and rings use it)."""
    o.data.transform(Matrix.Translation((-cx * MM, -cy * MM, 0)))
    o.location = (cx * MM, cy * MM, 0)
    return o


# -------------------------------------------------------------------- shared parts

LABEL = ROOT + "/design/media/textures/rd_tt_label.png"
WALNUT = ROOT + "/design/media/textures/walnut/black_walnut_veneer_02_%s_4k.png"


def record(cx, cy, z, vinyl, label):
    r = solid("record", circle(cx, cy, 151.0), z, z + 1.8, top_r=0.6, bottom_r=0.4, mat=vinyl)
    centre(r, cx, cy)
    lab = solid("label", circle(cx, cy, 50.0), z + 1.8, z + 1.9, mat=label)
    lab.data.uv_layers[0].data.foreach_set("uv", [c for l in lab.data.loops for c in (
        (lab.data.vertices[l.vertex_index].co.x / MM - (cx - 50)) / 100, (lab.data.vertices[l.vertex_index].co.y / MM - (cy - 50)) / 100)])
    return r, lab


def label_mat():
    m, p = mat("label", rough=0.5)
    textured(m, p, LABEL)
    return m


def vinyl_mat(rough=0.12):
    m, p = mat("vinyl", (0.006, 0.006, 0.006), rough=rough, aniso=0.85, radial=True, coat=0.2, coat_rough=0.12)
    grooves(m, p)
    return m


def tonearm(pivot, target, z, arm_mat, head_mat, r=3.0, length_over=18.0, offset_deg=20.0):
    """A straight-ish tonearm from pivot towards target (mm), with a headshell and counterweight."""
    px, py = pivot
    tx, ty = target
    a = math.atan2(ty - py, tx - px)
    L = math.hypot(tx - px, ty - py) + length_over
    bend = (px + math.cos(a) * L * 0.78, py + math.sin(a) * L * 0.78)
    end = (px + math.cos(a + math.radians(offset_deg) * 0.25) * L, py + math.sin(a + math.radians(offset_deg) * 0.25) * L)
    tube("arm", [(px, py), bend, end], z, r, mat=arm_mat)
    hs = solid("headshell", rrect(0, 0, 34, 18, 3), -4, 4, top_r=1.5, bottom_r=1.5, mat=head_mat)
    place(hs, rot_z=a + math.radians(offset_deg), at=(end[0], end[1], z - 4))
    cw = solid("counterweight", circle(0, 0, 14), -24, 0, top_r=3, bottom_r=3, mat=arm_mat)
    place(cw, rot_y=math.pi / 2, rot_z=a + math.pi, at=(px - math.cos(a) * 36, py - math.sin(a) * 36, z))


def slab(name, x, y, z0, w, d, h, m):
    """A plain box (mm) for big surfaces: floors, counters, walls (no fine meshing needed)."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x * MM, y * MM, (z0 + h / 2) * MM))
    o = bpy.context.active_object
    o.name = name
    o.scale = (w * MM, d * MM, h * MM)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(m)
    return o


# ------------------------------------------------------------------- lights and cameras

def area(name, loc, look_at=(0, 0, 0), size=1.0, size_y=None, power=200.0, rgb=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA")
    d.shape = "RECTANGLE" if size_y else "SQUARE"
    d.size = size
    if size_y:
        d.size_y = size_y
    d.energy = power
    d.color = rgb
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(look_at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def point(name, loc, power=50.0, radius=0.05, rgb=(1, 1, 1)):
    d = bpy.data.lights.new(name, "POINT")
    d.energy = power
    d.shadow_soft_size = radius
    d.color = rgb
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return o


def camera(name, loc, look_at, lens=50.0, ortho=None, dof=None):
    c = bpy.data.cameras.new(name)
    if ortho:
        c.type = "ORTHO"
        c.ortho_scale = ortho
    else:
        c.lens = lens
    if dof:
        c.dof.use_dof = True
        c.dof.aperture_fstop = dof
        c.dof.focus_distance = (Vector(look_at) - Vector(loc)).length
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(look_at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def world(rgb, strength=1.0):
    w = bpy.data.worlds.new("world")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*rgb, 1)
    bg.inputs["Strength"].default_value = strength
    scene.world = w


def cyclorama(m, w=6000.0, d=4000.0, h=2500.0, r=900.0, y_back=1200.0):
    """A seamless sweep: floor curving up into a back wall (mm), for a ground with no horizon."""
    import bmesh as _bm
    bm = _bm.new()
    prof = [(-d, 0.0)]
    for i in range(25):
        t = math.pi / 2 * i / 24
        prof.append((y_back - r + r * math.sin(t), r - r * math.cos(t)))
    prof.append((y_back, h))
    rows = []
    for x in (-w / 2, w / 2):
        rows.append([bm.verts.new((x * MM, y * MM, z * MM)) for y, z in prof])
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    me = bpy.data.meshes.new("cyc")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("cyc", me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(m)
    return o


# ------------------------------------------------------------------- directions

def capsule():
    """1 Space-age capsule: Teleavia P111 remake (round soft volume), Brionvega (character, a lid
    that opens), the red speaker cube (soft radii), Vitra (objects on soft, saturated, glowing ground)."""
    cream, _ = mat("cream", (0.86, 0.83, 0.75), rough=0.3, coat=0.9, coat_rough=0.06)
    orange, _ = mat("orange anodised", (0.85, 0.16, 0.01), metal=0.9, rough=0.3)
    chrome, _ = mat("chrome", (0.95, 0.95, 0.95), metal=1.0, rough=0.06)
    satin, _ = mat("satin aluminium", (0.9, 0.9, 0.9), metal=1.0, rough=0.25, aniso=0.5, radial=True)
    glass, _ = mat("black glass", (0.01, 0.01, 0.012), rough=0.05, coat=1.0)
    lid, _ = mat("smoked acrylic", (0.30, 0.30, 0.30), rough=0.03, trans=1.0, ior=1.49)
    ground, gp = mat("teal glow", (0.008, 0.14, 0.16), rough=0.8, emit=(0.02, 0.32, 0.36), emit_k=0.03)
    rubber, _ = mat("rubber", (0.02, 0.02, 0.02), rough=0.8)
    amber, _ = mat("amber", (1.0, 0.5, 0.1), emit=(1.0, 0.45, 0.08), emit_k=8.0)

    solid("body", rrect(0, 0, 620, 400, 80), 0, 78, top_r=30, bottom_r=14, mat=cream)
    cx, cy = -115.0, 0.0
    centre(solid("platter", circle(cx, cy, 158), 78, 92, top_r=2, bottom_r=1, mat=satin), cx, cy)
    solid("mat", circle(cx, cy, 148), 92, 93.2, mat=rubber)
    record(cx, cy, 93.2, vinyl_mat(), label_mat())
    solid("spindle", circle(cx, cy, 3.6), 93, 108, top_r=2, mat=chrome)
    revolved("arm boss", [(0, 78), (34, 78), (34, 84), (26, 98), (0, 100)], 175, 120, mat=orange)
    tonearm((175, 120), (cx + 70, cy - 85), 108, chrome, orange)
    solid("knob big", circle(205, -95, 34), 78, 104, top_r=4, bottom_r=1, mat=orange)
    solid("knob small", circle(250, -10, 18), 78, 96, top_r=3, bottom_r=1, mat=orange)
    solid("window", rrect(210, 50, 120, 54, 27), 77, 80, top_r=1, mat=glass)
    solid("readout", rrect(210, 50, 92, 14, 7), 79.6, 80.2, mat=amber)
    # the lid: tinted acrylic, hinged at the back edge, open 72 degrees
    lo = solid("lid", rrect(0, -190, 600, 380, 70), 0, 5, top_r=2, bottom_r=2, mat=lid)
    place(lo, rot_y=0.0, at=(0, 0, 0))
    lo.data.transform(Matrix.Rotation(math.radians(-72), 4, "X"))   # stands up behind the body
    lo.location = (0, 190 * MM, 80 * MM)
    cyclorama(ground)
    world((0.02, 0.05, 0.06), 0.6)
    area("key", (-0.9, -0.5, 1.0), size=0.8, power=260, rgb=(1.0, 0.97, 0.92))
    area("fill", (1.2, -1.0, 0.5), size=1.2, power=35, rgb=(0.85, 0.95, 1.0))
    area("rim", (0.3, 1.4, 0.6), size=1.0, power=160, rgb=(1.0, 0.9, 0.8))
    return {"top": camera("top", (0, 0, 3.0), (0, 0, 0), ortho=0.78),
            "hero": camera("hero", (-0.55, -0.80, 0.42), (0.0, 0.03, 0.07), lens=50, dof=4.0)}


def kissa():
    """2 Kissa cabinet: JAC Hifi Cafe (walnut cabinetry, a Noguchi Akari lamp), MOGO (amber at
    night), Beogram 4000 (a very thin brushed-aluminium slab on dark)."""
    walnut, wp = mat("walnut", rough=0.45, coat=0.25, coat_rough=0.3)
    textured(walnut, wp, WALNUT % "diff", box=True, scale=1.0, tint=(0.32, 0.19, 0.11))
    textured(walnut, wp, WALNUT % "nor_gl", socket="Normal", box=True, scale=1.0)
    brushed, _ = mat("brushed aluminium", (0.86, 0.86, 0.85), metal=1.0, rough=0.28, aniso=0.7)
    platter_al, _ = mat("platter aluminium", (0.9, 0.9, 0.9), metal=1.0, rough=0.22, aniso=0.6, radial=True)
    black, _ = mat("black anodised", (0.02, 0.02, 0.022), metal=0.6, rough=0.35)
    chrome, _ = mat("chrome", (0.95, 0.95, 0.95), metal=1.0, rough=0.07)
    amber, _ = mat("amber readout", (1.0, 0.55, 0.15), emit=(1.0, 0.5, 0.12), emit_k=6.0)
    stone, _ = mat("dark stone", (0.035, 0.03, 0.028), rough=0.35, coat=0.3)
    wall, _ = mat("dark wall", (0.06, 0.035, 0.022), rough=0.9)
    paper, _ = mat("akari paper", (1.0, 0.92, 0.8), rough=0.9, trans=0.6, emit=(1.0, 0.68, 0.38), emit_k=0.15)
    sleeve, sp = mat("sleeve", rough=0.6)
    textured(sleeve, sp, ROOT + "/design/media/textures/cd_booklet.png")

    slab("counter", 0, 0, -460, 2400, 900, 40, stone)
    solid("cabinet", rrect(0, 0, 1120, 560, 8), -420, 0, top_r=3, bottom_r=2, mat=walnut)
    solid("deck", rrect(-40, 0, 640, 380, 6), -6, 6, top_r=1.5, mat=brushed)
    solid("strip", rrect(-40, -160, 640, 46, 4), 6, 6.8, mat=black)
    for i in range(4):
        solid(f"key{i}", rrect(120 + i * 34, -160, 22, 12, 3), 6.8, 9.5, top_r=1, mat=brushed)
    solid("readout", rrect(-230, -160, 120, 10, 5), 6.8, 7.2, mat=amber)
    cx, cy = -170.0, 25.0
    centre(solid("platter", circle(cx, cy, 154), 6, 12, top_r=1, mat=platter_al), cx, cy)
    record(cx, cy, 12, vinyl_mat(), label_mat())
    solid("spindle", circle(cx, cy, 3.6), 12, 26, top_r=2, mat=chrome)
    revolved("pivot", [(0, 6), (22, 6), (22, 16), (10, 24), (0, 24)], 180, 120, mat=brushed)
    tonearm((180, 120), (cx + 80, cy - 80), 26, brushed, black, r=2.6)
    so = solid("sleeve", rrect(0, 0, 314, 314, 2), 0, 3, mat=sleeve)
    place(so, rot_z=math.radians(-8), at=(430, 30, 0))
    so.data.uv_layers[0].data.foreach_set("uv", [c for l in so.data.loops for c in (
        (so.data.vertices[l.vertex_index].co.x / MM - 273) / 314, (so.data.vertices[l.vertex_index].co.y / MM + 127) / 314)])
    # the Akari: a paper sphere behind and left, the room's light
    revolved("akari", [(0, 0)] + [(180 * math.sin(math.pi * i / 24), 180 - 180 * math.cos(math.pi * i / 24)) for i in range(1, 24)] + [(0, 360)],
             -620, 360, mat=paper)
    for o in (bpy.data.objects["akari"],):
        o.location.z = 0.12
    point("akari bulb", (-0.62, 0.36, 0.30), power=60, radius=0.12, rgb=(1.0, 0.62, 0.32))
    slab("back wall", 0, 900, -460, 3000, 40, 2260, wall)
    world((0.02, 0.011, 0.005), 0.5)
    area("warm key", (-0.55, 0.15, 0.75), size=0.5, power=32, rgb=(1.0, 0.72, 0.45))
    area("ceiling amber", (0.2, 0.3, 1.6), size=1.6, power=12, rgb=(1.0, 0.62, 0.3))
    return {"top": camera("top", (0.03, 0, 3.0), (0.03, 0, 0), ortho=1.0),
            "hero": camera("hero", (0.55, -1.10, 0.42), (-0.06, 0.04, 0.0), lens=50, dof=2.8)}


def machine():
    """3 Machine on black: 2001 (white gloss against black void; a single red lens in a bezel)
    and the Unnamed Turntable (the record floats on polished feet; the arm a brushed bridge;
    a dark control box with one red point; hard, glossy reflections on black ground)."""
    blackglass, _ = mat("black glass", (0.006, 0.006, 0.007), rough=0.03, coat=1.0, coat_rough=0.02)
    floor, _ = mat("black floor", (0.004, 0.004, 0.005), rough=0.09, coat=0.6)
    white, _ = mat("white gloss", (0.92, 0.92, 0.9), rough=0.1, coat=1.0, coat_rough=0.03)
    chrome, _ = mat("chrome", (0.96, 0.96, 0.96), metal=1.0, rough=0.04)
    brushed, _ = mat("brushed bridge", (0.85, 0.85, 0.84), metal=1.0, rough=0.25, aniso=0.75)
    red, _ = mat("red lens", (0.6, 0.02, 0.01), rough=0.1, coat=1.0, emit=(1.0, 0.05, 0.02), emit_k=4.0)
    screen, _ = mat("screen", (0.01, 0.01, 0.012), rough=0.08, coat=1.0)

    slab("floor", 0, 0, -2, 8000, 8000, 2, floor)
    solid("slab", rrect(0, 0, 660, 420, 6), 0, 28, top_r=2, bottom_r=1, mat=blackglass)
    cx, cy = -100.0, 0.0
    for k in range(3):
        t = math.radians(90 + 120 * k)
        solid(f"foot{k}", circle(cx + 118 * math.cos(t), cy + 118 * math.sin(t), 7), 28, 62, top_r=3, mat=chrome)
    centre(solid("platter ring", circle(cx, cy, 152), 62, 66, top_r=1.5, bottom_r=1, mat=chrome), cx, cy)
    record(cx, cy, 66, vinyl_mat(0.10), label_mat())
    solid("spindle", circle(cx, cy, 3.6), 66, 82, top_r=2, mat=chrome)
    solid("pillar", rrect(205, 135, 30, 30, 4), 28, 112, top_r=2, mat=brushed)
    tonearm((205, 135), (cx + 75, cy - 70), 108, brushed, chrome, r=4.0)
    solid("control", rrect(230, -95, 150, 150, 20), 28, 92, top_r=12, bottom_r=2, mat=white)
    solid("screen", rrect(230, -60, 110, 34, 6), 91.5, 92.5, mat=screen)
    revolved("bezel", [(0, 92), (21, 92), (21, 96), (14, 99), (0, 99)], 230, -122, mat=chrome)
    solid("lens", circle(230, -122, 10), 96, 100.5, top_r=4, mat=red)
    world((0.0, 0.0, 0.0), 0.0)
    area("key", (-0.9, -0.55, 0.7), size=0.35, power=140, rgb=(0.92, 0.96, 1.0))
    area("rim left", (-0.75, 0.55, 0.25), size=1.4, size_y=0.04, power=120, rgb=(0.85, 0.92, 1.0))
    area("rim right", (0.85, 0.35, 0.22), size=1.2, size_y=0.04, power=90, rgb=(1.0, 1.0, 1.0))
    return {"top": camera("top", (0, 0, 3.0), (0, 0, 0), ortho=0.80),
            "hero": camera("hero", (-0.48, -1.0, 0.30), (0.0, 0.0, 0.05), lens=60, dof=3.2)}


# ------------------------------------------------------------------- render

def render(cams):
    os.makedirs(OUT, exist_ok=True)
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("HIP", "OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dev
            prefs.get_devices()
            if any(d.type == dev for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == dev
                scene.cycles.device = "GPU"
                print("cycles device", dev)
                break
        except Exception:
            continue
    scene.cycles.samples = 64 if PREVIEW else 192
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = (1280, 720) if PREVIEW else (2560, 1440)
    scene.view_settings.exposure = EXPOSURE.get(WHICH, 0.0)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    for view, cam in cams.items():
        scene.camera = cam
        scene.render.filepath = f"{OUT}/{WHICH}_{view}{'_preview' if PREVIEW else ''}.png"
        bpy.ops.render.render(write_still=True)
        print("rendered", scene.render.filepath)
    bpy.ops.wm.save_as_mainfile(filepath=f"{OUT}/{WHICH}.blend")


if not globals().get("LIBRARY_ONLY"):            # readers_r1.py execs this file for its helpers
    render({"capsule": capsule, "kissa": kissa, "machine": machine}[WHICH]())
