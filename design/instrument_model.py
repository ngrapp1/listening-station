# Listening Station instrument: design model (PLAN.md §3c), built from code
# so every dimension is named and versioned. Run inside Blender:
#   exec(open(r"C:/dev/listening-station/design/instrument_model.py").read())
# Real scale in millimetres, around a 12-inch record. Top-down orthographic
# camera, one large soft light: the design still the owner judges.

import math
import bmesh
import bpy
from mathutils import Vector

MM = 0.001

# ------------------------------------------------------------------ layout
# Plinth: x to the right, y away from the viewer (top of the screen), z up.
PLINTH_W, PLINTH_D, PLINTH_H = 640.0, 384.0, 46.0
PLINTH_R = 9.0            # corner radius
PANEL_GAP = 1.2           # hairline gap between modular panels
COLUMN_X = 470.0          # right column starts here (from the left edge)
STRIP_Y = 116.0           # lower strip ends here (from the front edge)

RECORD_D = 302.0          # 12-inch record
PLATTER_D = 312.0
PLATTER_C = (190.0, 194.0)
PLATTER_H = 22.0          # above the deck
LABEL_D = 100.0

PIVOT_C = (420.0, 318.0)
ARM_EFFECTIVE = 268.0     # pivot to stylus
NULL_R = 90.0             # radius of zero tracking error
REST_DEG = -98.0          # arm direction at rest (degrees, 0 = +x, ccw)
CUE_HEIGHT = 6.0          # lift of the arm when cued up
GROOVE_OUTER_R = 146.0    # lead-in
GROOVE_INNER_R = 60.0     # lead-out

DISPLAY_C = (555.0, 268.0)
DISPLAY_W, DISPLAY_D = 96.0, 170.0
DIAL_C = (555.0, 150.0)
DIAL_D = 58.0

# Plate (owner, 15 October 2026): a precise white plate, and a frosted
# acrylic ring set into it around the platter, lit from below (the Night ring).
RING_GAP, RING_W = 2.0, 9.0          # gap from the platter's edge; ring width
RING_RGB = (1.0, 0.42, 0.12)         # stands in for the album colour
TEXTURES = r"C:/dev/listening-station/design/media/textures"
# Per state: key light (W), world strength, ring and display emission.
STATES = {
    "lit": dict(key=22.0, world=0.6, ring=1.5, dots=2.0),
    "night": dict(key=0.0, world=1.0, ring=14.0, dots=4.0),
}
MATS = {}                            # materials the states drive


def P(x, y, z=0.0):
    """Plinth millimetres (origin at the front-left corner) to Blender metres."""
    return Vector(((x - PLINTH_W / 2) * MM, (y - PLINTH_D / 2) * MM, z * MM))


# ---------------------------------------------------------------- materials

def material(name, base, metallic=0.0, rough=0.5, coat=0.0, aniso=0.0, transmission=0.0, emission=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Anisotropic"].default_value = aniso
    bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission[0], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission[1]
    return m


def image_emission(name, image, emit=True):
    """Black glass (or a printed label, emit=False) carrying an image mapped
    over the object's own bounds (generated coordinates, top face)."""
    m = material(name, (0.0, 0.0, 0.0), rough=0.08, coat=1.0 if emit else 0.0)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(TEXTURES + "/" + image, check_existing=True)
    tex.extension = "CLIP"
    nt.links.new(tc.outputs["Generated"], tex.inputs["Vector"])
    if emit:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.0
    else:
        bsdf.inputs["Roughness"].default_value = 0.6
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def set_state(name):
    """Lit or Night: the key light, the world, and what glows."""
    s = STATES[name]
    bpy.data.objects["key"].data.energy = s["key"]
    bg = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Strength"].default_value = s["world"]
    for key, strength in (("glow", s["ring"]), ("frost", s["ring"] * 0.25), ("dots", s["dots"])):
        bsdf = next(n for n in MATS[key].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Emission Strength"].default_value = strength


def add_grain(m, scale=900.0, strength=0.04):
    """Bead-blasted micro texture: fine noise into the normal."""
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def add_ridges(m, pitch_mm=0.6, strength=0.25):
    """Concentric machining around the object's own origin."""
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    length = nt.nodes.new("ShaderNodeMath")
    length.operation = "POWER"
    sq = []
    for axis in ("X", "Y"):
        s = nt.nodes.new("ShaderNodeMath")
        s.operation = "MULTIPLY"
        nt.links.new(sep.outputs[axis], s.inputs[0])
        nt.links.new(sep.outputs[axis], s.inputs[1])
        sq.append(s)
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    nt.links.new(sq[0].outputs[0], add.inputs[0])
    nt.links.new(sq[1].outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], length.inputs[0])
    length.inputs[1].default_value = 0.5
    wave = nt.nodes.new("ShaderNodeMath")
    wave.operation = "SINE"
    scale = nt.nodes.new("ShaderNodeMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = 2 * math.pi / (pitch_mm * MM)
    nt.links.new(length.outputs[0], scale.inputs[0])
    nt.links.new(scale.outputs[0], wave.inputs[0])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.0002
    nt.links.new(wave.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


# ------------------------------------------------------------------ shapes

def link(obj, mat=None, parent=None):
    if mat:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def bevel(obj, width_mm, segments=4, angle=30.0):
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = width_mm * MM
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle)
    mod.harden_normals = True
    return obj


def rounded_box(name, x0, y0, x1, y1, z0, z1, r, mat, edge=0.8):
    """Rounded rectangle slab, plinth millimetres, with a small edge bevel."""
    bm = bmesh.new()
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    pts = []
    steps = 16
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            pts.append(P(cx + r * math.cos(a), cy + r * math.sin(a), z0))
    verts = [bm.verts.new(p) for p in pts]
    face = bm.faces.new(verts)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    for v in [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += (z1 - z0) * MM
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    link(obj, mat)
    bevel(obj, edge, segments=3)
    return obj


def rounded_ring(name, x0, y0, x1, y1, inset, z0, z1, r, mat, edge=0.6):
    """Rounded-rectangle frame: an outer slab minus an inset opening."""
    outer = rounded_box(name, x0, y0, x1, y1, z0, z1, r, mat, edge)
    cut = rounded_box(name + "_cut", x0 + inset, y0 + inset, x1 - inset, y1 - inset, z0 - 1, z1 + 1, max(r - inset, 0.5), mat, 0)
    cut.hide_render = cut.hide_viewport = True
    mod = outer.modifiers.new("cut", "BOOLEAN")
    mod.object = cut
    mod.operation = "DIFFERENCE"
    outer.modifiers.move(outer.modifiers.find("cut"), 0)
    return outer


def cylinder(name, c, d, z0, z1, mat, edge=0.4, verts=192, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=d / 2 * MM, depth=(z1 - z0) * MM, location=P(c[0], c[1], (z0 + z1) / 2))
    obj = bpy.context.active_object
    obj.name = name
    link(obj, mat, parent)
    if edge:
        bevel(obj, edge, segments=3)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def ring(name, c, d_out, d_in, z0, z1, mat, edge=0.3):
    outer = cylinder(name, c, d_out, z0, z1, mat, edge)
    inner = cylinder(name + "_cut", c, d_in, z0 - 1, z1 + 1, mat, 0)
    mod = outer.modifiers.new("cut", "BOOLEAN")
    mod.object = inner
    mod.operation = "DIFFERENCE"
    inner.hide_render = True
    inner.hide_viewport = True
    outer.modifiers.move(outer.modifiers.find("cut"), 0)
    return outer


def screw(c, z, d=5.0, mat=None, slot_mat=None):
    """Countersunk screw with concentric machining and a hex socket."""
    head = cylinder("screw", c, d, z - 0.6, z + 0.2, mat, edge=0.5, verts=96)
    socket = cylinder("socket", c, d * 0.42, z - 0.2, z + 0.4, slot_mat, edge=0, verts=6)
    return head, socket


def text(name, body, c, z, size, mat, rot=0.0, align="CENTER", extrude=0.05):
    bpy.ops.object.text_add(location=P(c[0], c[1], z))
    obj = bpy.context.active_object
    obj.name = name
    obj.data.body = body
    obj.data.size = size * MM
    obj.data.align_x = align
    obj.data.align_y = "CENTER"
    obj.data.extrude = extrude * MM
    obj.rotation_euler.z = math.radians(rot)
    link(obj, mat)
    return obj


def tube_curve(name, pts_mm, z, radius, mat):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius * MM
    curve.bevel_resolution = 8
    curve.use_fill_caps = True
    sp = curve.splines.new("BEZIER")
    sp.bezier_points.add(len(pts_mm) - 1)
    for bp, (x, y) in zip(sp.bezier_points, pts_mm):
        bp.co = P(x, y, z)
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def empty(name, c, z):
    o = bpy.data.objects.new(name, None)
    o.location = P(c[0], c[1], z)
    bpy.context.collection.objects.link(o)
    return o


def parent_keep(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


def stylus_at(r):
    """Stylus on the groove of radius r: arm circle meets groove circle, on
    the front side (toward the viewer) of the pivot-to-spindle line."""
    (px, py), (sx, sy), L = PIVOT_C, PLATTER_C, ARM_EFFECTIVE
    dx, dy = sx - px, sy - py
    d = math.hypot(dx, dy)
    a = (L * L - r * r + d * d) / (2 * d)
    h = math.sqrt(L * L - a * a)
    bx, by = px + a * dx / d, py + a * dy / d
    c1 = (bx - h * dy / d, by + h * dx / d)
    c2 = (bx + h * dy / d, by - h * dx / d)
    return c1 if c1[1] < c2[1] else c2


def headshell_offset():
    """Angle from the arm line to the cartridge axis, tangent at NULL_R."""
    t = stylus_at(NULL_R)
    ux, uy = (t[0] - PIVOT_C[0]) / ARM_EFFECTIVE, (t[1] - PIVOT_C[1]) / ARM_EFFECTIVE
    tx, ty = -(PLATTER_C[1] - t[1]), PLATTER_C[0] - t[0]
    if tx * ux + ty * uy < 0:
        tx, ty = -tx, -ty
    return math.atan2(ux * ty - uy * tx, ux * tx + uy * ty)


def arm_angle(r):
    t = stylus_at(r)
    return math.atan2(t[1] - PIVOT_C[1], t[0] - PIVOT_C[0])


# Lower-right panel: a small speaker behind embossed fins, and the light
# sensor's lens island beside it.
GRILLE = (482.0, 14.0, 578.0, 102.0)    # x0, y0, x1, y1
GRILLE_FINS = 24
LENS_ISLAND = (590.0, 14.0, 628.0, 102.0)


def speaker_grille(top, mats):
    """Raised fins over a dark recess. Each fin bends around the hidden
    driver (a smooth bump in x), the embossed-wave reference."""
    x0, y0, x1, y1 = GRILLE
    # A real opening in the panel, with a dark well below the fins.
    panel = bpy.data.objects["column_low"]
    cut = rounded_box("grille_cut", x0, y0, x1, y1, top - 6, top + 1, 6, mats["dark"], edge=0)
    cut.hide_render = cut.hide_viewport = True
    mod = panel.modifiers.new("grille_cut", "BOOLEAN")
    mod.object = cut
    mod.operation = "DIFFERENCE"
    panel.modifiers.move(panel.modifiers.find("grille_cut"), 0)
    rounded_ring("grille_frame", x0 - 3, y0 - 3, x1 + 3, y1 + 3, 3, top, top + 1.2, 8, mats["satin"], edge=0.5)
    # Just above the base tray (which ends at top - 4), so the tray cannot show.
    rounded_box("grille_well", x0, y0, x1, y1, top - 3.9, top - 3.6, 6, mats["dark"], edge=0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    driver_r = (y1 - y0) * 0.34
    pitch = (x1 - x0) / (GRILLE_FINS + 1)
    for i in range(GRILLE_FINS):
        fx = x0 + pitch * (i + 1)
        pts = []
        steps = 24
        for k in range(steps + 1):
            fy = y0 + 4 + (y1 - y0 - 8) * k / steps
            d = (fy - cy) / driver_r
            # Fins part around the driver: displaced away from the centre line.
            bump = math.exp(-d * d * 1.6) * (fx - cx) / (x1 - x0) * pitch * 2.2
            pts.append((fx + bump, fy))
        tube_curve(f"grille_fin_{i}", pts, top - 1.4, 1.35, mats["satin"])


def lens_island(top, mats):
    """Machined pill with concentric ridges around it and two coated lenses
    under black glass (the camera reference)."""
    x0, y0, x1, y1 = LENS_ISLAND
    for k in range(5):
        g = 2.0 + k * 1.6
        rounded_ring(f"lens_ridge_{k}", x0 - g, y0 - g, x1 + g, y1 + g, 0.7, top, top + 0.6, (x1 - x0) / 2 + g, mats["satin"], edge=0.25)
    rounded_box("lens_bezel", x0, y0, x1, y1, top, top + 3.0, (x1 - x0) / 2, mats["satin"], edge=0.8)
    rounded_box("lens_black", x0 + 3, y0 + 3, x1 - 3, y1 - 3, top + 3.0, top + 3.4, (x1 - x0) / 2 - 3, mats["glass"], edge=0.3)
    cx = (x0 + x1) / 2
    for name, cy, d in (("lens_a", y1 - 22, 24.0), ("lens_b", y0 + 26, 17.0)):
        cylinder(name + "_barrel", (cx, cy), d, top + 3.0, top + 3.8, mats["dark"], edge=0.3, verts=96)
        for j, (dd, z) in enumerate(((d * 0.82, 4.0), (d * 0.62, 4.3), (d * 0.42, 4.6))):
            cylinder(f"{name}_ring_{j}", (cx, cy), dd, top + 3.8, top + z, mats["lens_ring"], edge=0.2, verts=96)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=d * 0.24 * MM, location=P(cx, cy, top + 4.6))
        dome = bpy.context.active_object
        dome.name = name + "_glass"
        dome.scale.z = 0.45
        link(dome, mats["lens_glass"])
        for poly in dome.data.polygons:
            poly.use_smooth = True
    cylinder("sensor_led", (cx, y0 + 46), 2.0, top + 3.0, top + 3.6, mats["red"], edge=0, verts=32)


# The record's turned profile (radius, height above its base), millimetres:
# spindle hole, thicker label area, a gently lower groove field, and the raised
# edge bead that lets records stack. Real LPs are about 1.4 mm in the grooves
# and 2 mm at the label and bead.
RECORD_PROFILE = [
    (3.6, 0.0), (3.6, 1.9), (49.0, 1.9), (51.0, 1.75), (55.0, 1.5),
    (60.0, 1.42), (146.0, 1.40), (147.6, 1.62), (149.4, 1.95), (150.4, 1.85),
    (151.0, 1.4), (151.0, 0.0),
]


def lathe(name, profile, c, z0, mat, steps=512):
    """Solid of revolution about the vertical axis through c (plinth mm)."""
    bm = bmesh.new()
    verts = [bm.verts.new((r * MM, 0.0, h * MM)) for r, h in profile]
    for a, b in zip(verts, verts[1:]):
        bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=steps, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = P(c[0], c[1], z0)
    bpy.context.collection.objects.link(obj)
    link(obj, mat)
    return obj


# ------------------------------------------------------------------- build

def collection(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def use_collection(c):
    lc = bpy.context.view_layer.layer_collection.children[c.name]
    bpy.context.view_layer.active_layer_collection = lc


def build():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    instrument, studio = collection("instrument"), collection("studio")
    use_collection(instrument)

    body = material("white_plate", (0.84, 0.84, 0.82), rough=0.36, coat=0.1)
    add_grain(body, scale=1400.0, strength=0.015)
    tray = material("graphite_tray", (0.05, 0.05, 0.05), metallic=0.6, rough=0.4)
    frost = material("frosted_ring", (0.95, 0.95, 0.95), rough=0.5, transmission=1.0, emission=(RING_RGB, 0.0))
    glow = material("ring_light", (0.0, 0.0, 0.0), emission=(RING_RGB, 0.0))
    dots = image_emission("dot_matrix", "pl_dots.png")
    label_art = image_emission("label_art", "rd_tt_label.png", emit=False)
    MATS.update(frost=frost, glow=glow, dots=dots)
    anod = material("satin_anodised", (0.62, 0.62, 0.61), metallic=1.0, rough=0.30)
    add_grain(anod, strength=0.02)
    polished = material("polished", (0.92, 0.92, 0.91), metallic=1.0, rough=0.08)
    machined = material("machined", (0.86, 0.86, 0.85), metallic=1.0, rough=0.22, aniso=0.6)
    add_ridges(machined)
    dark = material("dark_recess", (0.03, 0.03, 0.03), rough=0.6)
    glass = material("black_glass", (0.004, 0.004, 0.004), rough=0.06, coat=0.4)
    vinyl = material("vinyl", (0.008, 0.008, 0.008), rough=0.32, coat=0.25)
    add_ridges(vinyl, pitch_mm=0.35, strength=0.08)
    label = material("label", (0.75, 0.32, 0.12), rough=0.6)
    engraved = material("engraved", (0.30, 0.30, 0.29), rough=0.6)
    red = material("playhead_red", (0.8, 0.02, 0.01), rough=0.4, emission=((1.0, 0.03, 0.01), 2.0))
    rubber = material("rubber", (0.05, 0.05, 0.05), rough=0.8)
    satin = material("satin_fins", (0.70, 0.70, 0.70), metallic=1.0, rough=0.35)
    lens_ring = material("lens_ring", (0.02, 0.02, 0.025), metallic=0.6, rough=0.25)
    lens_glass = material("lens_glass", (0.01, 0.02, 0.06), rough=0.02, coat=1.0)
    lg = next(n for n in lens_glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    lg.inputs["Thin Film Thickness"].default_value = 420.0
    lg.inputs["Thin Film IOR"].default_value = 1.38
    parts = {"machined": machined, "dark": dark, "satin": satin, "glass": glass, "lens_ring": lens_ring, "lens_glass": lens_glass, "red": red}

    # Base tray and modular top panels with hairline gaps.
    rounded_box("base", 0, 0, PLINTH_W, PLINTH_D, 0, PLINTH_H - 4, PLINTH_R, tray, edge=1.5)
    g = PANEL_GAP / 2
    rounded_box("deck", g, STRIP_Y + g, COLUMN_X - g, PLINTH_D - g, PLINTH_H - 4, PLINTH_H, 6, body)
    rounded_box("strip", g, g, COLUMN_X - g, STRIP_Y - g, PLINTH_H - 4, PLINTH_H, 6, body)
    rounded_box("column_top", COLUMN_X + g, STRIP_Y + g, PLINTH_W - g, PLINTH_D - g, PLINTH_H - 4, PLINTH_H, 6, body)
    rounded_box("column_low", COLUMN_X + g, g, PLINTH_W - g, STRIP_Y - g, PLINTH_H - 4, PLINTH_H, 6, body)

    top = PLINTH_H
    # Fasteners in the panel corners.
    for (x0, y0, x1, y1) in ((0, STRIP_Y, COLUMN_X, PLINTH_D), (0, 0, COLUMN_X, STRIP_Y), (COLUMN_X, STRIP_Y, PLINTH_W, PLINTH_D), (COLUMN_X, 0, PLINTH_W, STRIP_Y)):
        for (sx, sy) in ((x0 + 9, y0 + 9), (x1 - 9, y0 + 9), (x0 + 9, y1 - 9), (x1 - 9, y1 - 9)):
            screw((sx, sy), top, mat=machined, slot_mat=dark)

    # Platter assembly under one pivot at the spindle, so the app turns it
    # (empty "platter_rot"; rotation about z, clockwise when playing).
    # The light ring: a frosted acrylic ring set flush into the plate, an
    # emitter under it, a dark well inside it under the platter.
    ring_in, ring_out = PLATTER_D + 2 * RING_GAP, PLATTER_D + 2 * (RING_GAP + RING_W)
    cutter = cylinder("ring_cutter", PLATTER_C, ring_out, top - 9, top + 1, dark, edge=0)
    cutter.hide_render = cutter.hide_viewport = True
    for name in ("deck", "strip"):
        mod = bpy.data.objects[name].modifiers.new("ring_cut", "BOOLEAN")
        mod.object, mod.operation = cutter, "DIFFERENCE"
        bpy.data.objects[name].modifiers.move(bpy.data.objects[name].modifiers.find("ring_cut"), 0)
    cylinder("ring_well", PLATTER_C, ring_out, top - 9, top - 8, dark, edge=0)
    cylinder("platter_well", PLATTER_C, ring_in, top - 8, top - 4, dark, edge=0)
    ring("ring_emitter", PLATTER_C, ring_out - 3, ring_in + 3, top - 7.5, top - 7, glow, edge=0)
    ring("light_ring", PLATTER_C, ring_out, ring_in, top - 4, top - 0.3, frost, edge=0.5)
    platter_rot = empty("platter_rot", PLATTER_C, top)
    turning = [cylinder("platter", PLATTER_C, PLATTER_D, top + 2, top + PLATTER_H - 3, machined, edge=1.2)]
    for i in range(180):
        a = 2 * math.pi * i / 180
        cx = PLATTER_C[0] + (PLATTER_D / 2 - 2.4) * math.cos(a)
        cy = PLATTER_C[1] + (PLATTER_D / 2 - 2.4) * math.sin(a)
        turning.append(cylinder(f"strobe_{i}", (cx, cy), 1.6, top + PLATTER_H - 3.2, top + PLATTER_H - 2.8, dark, edge=0, verts=16))
    turning.append(cylinder("mat", PLATTER_C, RECORD_D - 4, top + PLATTER_H - 3, top + PLATTER_H - 1.5, rubber, edge=0.3))
    rec_z = top + PLATTER_H - 1.5
    turning.append(lathe("record", RECORD_PROFILE, PLATTER_C, rec_z, vinyl))
    label_top = rec_z + 1.9
    turning.append(cylinder("label", PLATTER_C, LABEL_D, label_top, label_top + 0.08, label_art, edge=0))
    turning.append(cylinder("spindle", PLATTER_C, 7.2, top + PLATTER_H, top + PLATTER_H + 14, polished, edge=1.5, verts=64))
    for o in turning:
        parent_keep(o, platter_rot)

    # Tonearm: bearing stack on a machined plate (fixed); the moving arm under
    # one pivot ("arm_rot", rotation about z), built pointing along +x with the
    # stylus at ARM_EFFECTIVE. The headshell is turned by the offset angle that
    # makes the cartridge tangent to the groove at the null radius.
    ring("pivot_plate", PIVOT_C, 92, 0, top, top + 2.5, machined)
    cylinder("bearing_base", PIVOT_C, 46, top + 2.5, top + 12, anod, edge=0.8)
    arm_rot = empty("arm_rot", PIVOT_C, top)
    beta = headshell_offset()
    L = ARM_EFFECTIVE
    px, py = PIVOT_C
    stylus = (px + L, py)
    hx, hy = math.cos(beta), math.sin(beta)
    elbow = (stylus[0] - hx * 30, stylus[1] - hy * 30)
    arm = [cylinder("bearing_cap", PIVOT_C, 30, top + 12, top + 26, polished, edge=1.0)]
    arm.append(tube_curve("arm_tube", [(px, py), (px + L * 0.5, py), (elbow[0] - hx * 26, elbow[1] - hy * 26), elbow], top + 24, 4.0, polished))
    arm.append(tube_curve("arm_stub", [(px, py), (px - 58, py)], top + 24, 3.2, polished))
    weight = cylinder("counterweight", (PLINTH_W / 2, PLINTH_D / 2), 30, -10, 10, machined, edge=1.2)
    weight.rotation_euler = (0, math.radians(90), 0)
    weight.location = P(px - 44, py, top + 24)
    grip = cylinder("counterweight_grip", (PLINTH_W / 2, PLINTH_D / 2), 31, -3, 3, dark, edge=0.4)
    grip.rotation_euler = weight.rotation_euler
    grip.location = weight.location
    arm += [weight, grip]
    # Headshell parts are built around the world origin (plinth centre), then
    # turned to the headshell axis and moved to the stylus.
    cx, cy = PLINTH_W / 2, PLINTH_D / 2
    shell_rot = beta - math.pi / 2
    for name, box, z0, z1, r, mat_, e in (
        ("headshell", (cx - 9, cy - 22, cx + 9, cy + 8), top + 21, top + 25, 3, anod, 0.5),
        ("cartridge", (cx - 7, cy - 14, cx + 7, cy + 4), top + 15, top + 21, 1.5, dark, 0.4),
        ("finger_lift", (cx + 8, cy - 8, cx + 22, cy - 4), top + 23, top + 24.5, 2, polished, 0.4),
    ):
        o = rounded_box(name, *box, z0, z1, r, mat_, edge=e)
        o.rotation_euler.z = shell_rot
        o.location = P(stylus[0], stylus[1], 0)
        arm.append(o)
    arm.append(cylinder("stylus_point", stylus, 2.4, top + 25, top + 26, red, edge=0, verts=32))
    for o in arm:
        parent_keep(o, arm_rot)
    # Geometry the app needs, carried as glTF extras on the arm pivot
    # (plinth millimetres, origin front-left, y away from the viewer).
    arm_rot["pivot_mm"] = list(PIVOT_C)
    arm_rot["spindle_mm"] = list(PLATTER_C)
    arm_rot["arm_length"] = L
    arm_rot["record_r"] = RECORD_D / 2
    arm_rot["groove_outer_r"] = GROOVE_OUTER_R
    arm_rot["groove_inner_r"] = GROOVE_INNER_R
    arm_rot["null_r"] = NULL_R
    arm_rot["headshell_offset"] = beta
    arm_rot["rest_angle"] = math.radians(REST_DEG)
    arm_rot["cue_height"] = CUE_HEIGHT
    arm_rot["plinth"] = [PLINTH_W, PLINTH_D, PLINTH_H]
    # Arm rest under the parked arm, at 62 % of its length.
    rest = (PIVOT_C[0] + math.cos(math.radians(REST_DEG)) * 0.62 * ARM_EFFECTIVE, PIVOT_C[1] + math.sin(math.radians(REST_DEG)) * 0.62 * ARM_EFFECTIVE)
    cylinder("arm_rest_post", rest, 9, top, top + 20, polished, edge=0.8, verts=64)
    cylinder("arm_rest_cup", rest, 14, top + 20, top + 24, rubber, edge=0.6, verts=64)
    cue = (PIVOT_C[0] + 46, PIVOT_C[1] - 34)
    cylinder("cue_boss", cue, 14, top, top + 6, machined, edge=0.6, verts=96)
    tube_curve("cue_lever", [(cue[0], cue[1]), (cue[0] + 18, cue[1] - 10)], top + 8, 1.8, polished)
    cylinder("cue_knob", (cue[0] + 19, cue[1] - 10.5), 7, top + 5, top + 11, polished, edge=1.5, verts=64)

    # Display module: bezel, recessed black glass, dial, two buttons.
    x0, x1 = DISPLAY_C[0] - DISPLAY_W / 2, DISPLAY_C[0] + DISPLAY_W / 2
    y0, y1 = DISPLAY_C[1] - DISPLAY_D / 2, DISPLAY_C[1] + DISPLAY_D / 2
    rounded_ring("display_bezel", x0 - 7, y0 - 7, x1 + 7, y1 + 7, 7, top, top + 2.0, DISPLAY_W / 2 + 7, machined, edge=0.8)
    rounded_box("display_well", x0, y0, x1, y1, top - 3, top - 2, DISPLAY_W / 2, dark, edge=0)
    rounded_box("display_glass", x0, y0, x1, y1, top + 0.4, top + 1.2, DISPLAY_W / 2, dots, edge=0.4)
    cylinder("dial_skirt", DIAL_C, DIAL_D + 10, top, top + 1.5, dark, edge=0.3)
    dial = cylinder("dial", DIAL_C, DIAL_D, top + 1.5, top + 14, machined, edge=1.4)
    for i in range(120):
        a = 2 * math.pi * i / 120
        cx = DIAL_C[0] + (DIAL_D / 2) * math.cos(a)
        cy = DIAL_C[1] + (DIAL_D / 2) * math.sin(a)
        k = cylinder("knurl", (cx, cy), 1.1, top + 3, top + 12.5, dark, edge=0, verts=8)
    cylinder("dial_mark", (DIAL_C[0], DIAL_C[1] + DIAL_D * 0.36), 2.2, top + 14, top + 14.2, red, edge=0, verts=24)
    for i, bx in enumerate((DIAL_C[0] - 52, DIAL_C[0] + 52)):
        cylinder(f"button_{i}", (bx, DIAL_C[1]), 13, top, top + 2.5, anod, edge=0.7, verts=96)

    # Lower strip: power button, play/stop key, speed selectors, engraved labels.
    cylinder("power", (34, 70), 14, top, top + 3, anod, edge=0.8)
    cylinder("power_led", (34, 88), 2.2, top, top + 0.4, red, edge=0, verts=24)
    rounded_box("play_key", 22, 22, 92, 46, top, top + 3, 6, anod, edge=0.6)
    text("play_label", "PLAY / STOP", (57, 34), top + 3.05, 4.2, engraved)
    for i, sx in enumerate((360, 400)):
        cylinder(f"speed_{i}", (sx, 58), 26, top, top + 6, machined, edge=0.8)
        rounded_box(f"speed_mark_{i}", sx - 1, 58 + 5, sx + 1, 58 + 11, top + 6, top + 6.2, 1, dark, edge=0)
    text("speed_33", "33", (360, 82), top + 0.05, 4.2, engraved)
    text("speed_45", "45", (400, 82), top + 0.05, 4.2, engraved)
    text("model", "LISTENING STATION  /  01", (190, 18), top + 0.05, 3.6, engraved)
    text("arm_scale", "0   1   2   3   4", (PIVOT_C[0] + 30, PIVOT_C[1] + 40), top + 2.55, 2.6, engraved, rot=-30)

    speaker_grille(top, parts)
    lens_island(top, parts)

    # Studio (not exported): camera, light, ground.
    use_collection(studio)
    # Camera: orthographic, straight down; light: one very large soft area.
    bpy.ops.object.camera_add(location=(0, 0, 1.2), rotation=(0, 0, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = PLINTH_W * MM * 1.12
    bpy.context.scene.camera = cam
    bpy.ops.object.light_add(type="AREA", location=(-0.45, 0.55, 0.9))
    key = bpy.context.active_object
    key.name = "key"
    key.data.shape = "DISK"
    key.data.size = 1.6
    key.data.energy = 900
    key.rotation_euler = (math.radians(-28), math.radians(-24), 0)
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.02, 0.02, 0.02, 1.0)
    bg.inputs["Strength"].default_value = 0.6
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, -0.001))
    floor = bpy.context.active_object
    floor.name = "ground"
    link(floor, material("ground", (0.035, 0.035, 0.035), rough=0.9))

    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.render.resolution_percentage = 100


# Other design scripts (blockouts.py) reuse the helpers above without building.
if not globals().get("NO_BUILD"):
    build()
print("built", len(bpy.data.objects), "objects")


def pose(play_r=None):
    """Design renders: arm on the groove at radius play_r (rest if None)."""
    arm = bpy.data.objects["arm_rot"]
    arm.rotation_euler.z = arm_angle(play_r) if play_r else math.radians(REST_DEG)


def export_glb(path=r"C:/dev/listening-station/public/models/instrument.glb"):
    """glTF for the app: the instrument collection with its hierarchy, modifiers
    applied, extras carried; pivots exported at rotation 0 (the app sets them)."""
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    arm = bpy.data.objects["arm_rot"]
    saved = arm.rotation_euler.z
    arm.rotation_euler.z = 0.0
    use_collection(bpy.data.collections["instrument"])
    bpy.ops.export_scene.gltf(filepath=path, use_active_collection=True, use_visible=True, export_apply=True, export_extras=True, export_yup=True, export_cameras=False, export_lights=False)
    arm.rotation_euler.z = saved
    print("exported", path, os.path.getsize(path) // 1024, "KB")
