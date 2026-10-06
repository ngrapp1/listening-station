# MiniDisc: a high-fidelity model of the cartridge, built from code so every
# dimension is named. Measured from the owner's reference photos (Sony Color
# Collection, clear shells) and the 72 x 68 x 5 mm cartridge size.
#
#   blender -b --python design/media/minidisc_model.py -- [render] [export]
#
# Front coordinates in millimetres: x 0..72 to the right, y 0..68 up (the top
# edge is the "insert this end" edge), z out of the label face. The model is
# centred on the shell; Blender units are metres.

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX = os.path.join(ROOT, "design", "media", "textures")
RENDERS = os.path.join(ROOT, "design", "renders", "minidisc")
GLB = os.path.join(ROOT, "public", "models", "minidisc.glb")
BLEND = os.path.join(ROOT, "design", "media", "minidisc.blend")
MM = 0.001
PREVIEW = False

# ------------------------------------------------------------------ dimensions
W, H, T = 72.0, 68.0, 5.0            # cartridge
CORNER_R = 1.8                       # plan-view corner radius
EDGE_BEVEL = 0.35                    # rounding on every outer edge
SEAM = 0.08                          # parting line between the halves
FACE = 0.9                           # face plate thickness of each half
WALL = 1.0                           # perimeter wall thickness

DISC_C = (33.0, 34.8)                # disc centre
DISC_R = 32.0                        # 64 mm disc
DISC_T = 1.2
DATA_R = (14.6, 30.8)                # recorded band (inner, outer radius)
SUBSTRATE_HOLE_R = 5.6
CLAMP_R, CLAMP_HOLE_R = 7.3, 1.5     # steel clamping plate

LABEL = (3.4, 5.0, 41.0, 60.0)       # front label recess (x0, y0, x1, y1)
LABEL_DEPTH = 0.25
PAPER = 0.08

SHUTTER = (42.9, 24.0, 43.4)         # x start, y bottom, y top (wraps the right edge)
SHUTTER_POCKET_BOTTOM = 5.0          # the shutter opens downward into this pocket
SHUTTER_TRAVEL = -19.0               # open: slid away from the insert end
SHEET = 0.2                          # stainless sheet
SLOT = (37.5, 29.6, 69.5, 39.4)      # head (front) and laser (back) windows

HUB_OPENING_R = 12.5                 # back face, around the clamp plate
# Back-face anatomy, measured from a straight-on photo of a real cartridge
# (13.6 px/mm) and mirrored into front coordinates.
SCREWS = [(65.5, 66.2), (6.0, 65.4), (66.0, 2.9), (7.5, 7.8)]
SCREW_R = 1.17                       # Phillips pan head
OVALS = [(60.5, 64.9), (60.5, 3.1)]  # vertical oval holes, 1.6 x 2.9
WRITE_PROTECT = (61.2, 51.1, 68.9, 63.4)
PILLOWS = [(6.4, 60.5), (4.6, 8.6)]  # clear domed pads
DIMPLES = [(55.7, 65.6), (49.8, 65.6), (22.0, 65.6), (15.4, 65.6), (2.0, 40.0), (2.0, 22.0), (2.0, 14.0),
           (66.2, 48.9), (66.2, 20.2), (66.2, 13.6)]  # ejector-pin marks
DETENTS = [50.0, 46.4]               # notches on the shutter edge strip
STEP_CUT = [(1.3, 2.7, 10.8, 5.3, 0.3), (4.5, 2.7, 10.8, 4.2, 0.55)]
SPINE = (6.0, 66.0)                  # label recess on the bottom (back) edge
RIB_R = (32.8, 33.6)                 # ring wall around the disc

SHELL_TINT = (0.62, 0.6, 1.0)      # Color Collection violet


def P(x, y, z=0.0):
    return Vector(((x - W / 2) * MM, (y - H / 2) * MM, z * MM))


# ---------------------------------------------------------------- geometry kit
def _link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def rrect(name, x0, y0, x1, y1, z0, z1, r, segs=10):
    """Rounded-rectangle prism in front coordinates."""
    r = max(0.0, min(r, (x1 - x0) / 2 - 1e-4, (y1 - y0) / 2 - 1e-4))
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(segs + 1):
            a = math.radians(a0 + 90 * i / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return prism(name, pts, z0, z1)


def prism(name, pts, z0, z1):
    bm = bmesh.new()
    bot = [bm.verts.new(P(x, y, z0)) for x, y in pts]
    top = [bm.verts.new(P(x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return _link(bpy.data.objects.new(name, me))


def cyl(name, cx, cy, r, z0, z1, segs=96):
    return prism(name, [(cx + r * math.cos(2 * math.pi * i / segs), cy + r * math.sin(2 * math.pi * i / segs)) for i in range(segs)], z0, z1)


def ring(name, cx, cy, r0, r1, z0, z1, segs=192):
    o = cyl(name, cx, cy, r1, z0, z1, segs)
    cut(o, cyl(name + "_h", cx, cy, r0, z0 - 1, z1 + 1, segs))
    return o


def boolean(target, cutter, op):
    m = target.modifiers.new("b", "BOOLEAN")
    m.object, m.operation, m.solver = cutter, op, "EXACT"
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def cut(target, cutter):
    boolean(target, cutter, "DIFFERENCE")


def bevel(o, width, segs=4, angle=40):
    m = o.modifiers.new("bevel", "BEVEL")
    m.width, m.segments, m.limit_method = width * MM, segs, "ANGLE"
    m.angle_limit = math.radians(angle)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=m.name)


def join(target, *parts):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in (target, *parts):
        o.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.join()
    return target


def finish(o, mat, smooth_angle=35):
    o.data.materials.clear()
    o.data.materials.append(mat)
    bpy.context.view_layer.objects.active = o
    for p in o.data.polygons:
        p.use_smooth = True
    try:
        o.data.set_sharp_from_angle(angle=math.radians(smooth_angle))
    except AttributeError:
        pass
    wn = o.modifiers.new("wn", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    return o


def dimple(name, x, y, r, z_face, depth):
    """A flattened sphere centred on a face: cut it for an ejector-pin dimple,
    join it for a domed pad."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r * MM, location=P(x, y, z_face))
    o = bpy.context.active_object
    o.name = name
    o.scale.z = depth / r
    bpy.ops.object.transform_apply(scale=True)
    return o


def text(name, body, x, y, z, size, depth, align="LEFT", rot=0.0, flip=False):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x = body, size * MM, depth * MM / 2, align
    o = _link(bpy.data.objects.new(name, cu))
    o.location = P(x, y, z + depth / 2)
    o.rotation_euler = (math.pi if flip else 0, 0, rot)
    for s in bpy.context.selected_objects:
        s.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH")
    return o


# ---------------------------------------------------------------- materials
def mat(name, base, metallic=0.0, rough=0.5, transmission=0.0, ior=1.45, coat=0.0, aniso=0.0, tangent_axis=None, film=0.0, image=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Transmission Weight"].default_value = transmission
    b.inputs["IOR"].default_value = ior
    b.inputs["Coat Weight"].default_value = coat
    if aniso:
        b.inputs["Anisotropic"].default_value = aniso
        tg = nt.nodes.new("ShaderNodeTangent")
        tg.direction_type = "RADIAL"
        tg.axis = tangent_axis or "Z"
        nt.links.new(tg.outputs["Tangent"], b.inputs["Tangent"])
    if film:
        b.inputs["Thin Film Thickness"].default_value = film
        b.inputs["Thin Film IOR"].default_value = 1.6
    if image:
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = bpy.data.images.load(image, check_existing=True)
        tx.interpolation = "Cubic"
        nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    return m


def diffraction(name):
    """The recorded band: a metal whose colour follows the angle between the
    viewing direction and the circular tracks, approximating the rainbow a
    grating throws (thin film alone gives a single tint)."""
    m = mat(name, (0.8, 0.8, 0.82), metallic=1.0, rough=0.14, aniso=0.85)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tg = next(n for n in nt.nodes if n.type == "TANGENT")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    # Grating colour depends on the track direction against the light and the
    # view: add a fixed key-light direction to the view vector, so the colour
    # sweeps around the disc in wedges, as on a real disc.
    add = nt.nodes.new("ShaderNodeVectorMath"); add.operation = "ADD"
    add.inputs[1].default_value = (-0.55, 0.45, 0.0)
    nt.links.new(geo.outputs["Incoming"], add.inputs[0])
    dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    nt.links.new(tg.outputs["Tangent"], dot.inputs[0]); nt.links.new(add.outputs["Vector"], dot.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1.6
    nt.links.new(dot.outputs["Value"], mul.inputs[0])
    frac = nt.nodes.new("ShaderNodeMath"); frac.operation = "FRACT"
    nt.links.new(mul.outputs["Value"], frac.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    stops = [(0.0, (1, 0.25, 0.3)), (0.17, (1, 0.85, 0.3)), (0.34, (0.35, 1, 0.45)), (0.5, (0.3, 0.9, 1)), (0.67, (0.35, 0.4, 1)), (0.84, (0.95, 0.35, 1)), (1.0, (1, 0.25, 0.3))]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*stops[0][1], 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, c in stops[1:-1]:
        e = cr.elements.new(pos); e.color = (*c, 1)
    nt.links.new(frac.outputs["Value"], ramp.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs["Factor"].default_value = 0.88
    mix.inputs["A"].default_value = (0.82, 0.83, 0.86, 1)
    nt.links.new(ramp.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


def brushed(m, scale=(30.0, 2400.0, 30.0), strength=0.25):
    """Fine directional grain: noise stretched across the brushing direction,
    driving a bump and a little roughness variation."""
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = strength; bump.inputs["Distance"].default_value = 0.00001
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.22; rr.inputs["To Max"].default_value = 0.34
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    return m


def paper_backed(m):
    """Printed face in front, plain paper behind (seen through clear shells)."""
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tx = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    nt.links.new(geo.outputs["Backfacing"], mix.inputs["Factor"])
    nt.links.new(tx.outputs["Color"], mix.inputs["A"])
    mix.inputs["B"].default_value = (0.86, 0.86, 0.84, 1)
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


def materials():
    return {
        "shell": mat("md_shell", SHELL_TINT, rough=0.04, transmission=1.0, ior=1.49),
        "disc": mat("md_substrate", (1, 1, 1), rough=0.01, transmission=1.0, ior=1.58),
        "data": diffraction("md_data"),
        "steel": mat("md_clamp", (0.74, 0.75, 0.77), metallic=1.0, rough=0.2, aniso=0.8),
        "shutter": brushed(mat("md_shutter", (0.30, 0.31, 0.33), metallic=1.0, rough=0.28, aniso=0.8, tangent_axis="Y")),
        "ink": mat("md_ink", (0.93, 0.93, 0.92), rough=0.45),
        "slider": mat("md_slider", (0.62, 0.63, 0.66), rough=0.45, transmission=0.6),
        "screw": mat("md_screw", (0.72, 0.73, 0.75), metallic=1.0, rough=0.26, aniso=0.5),
        "pin": mat("md_pin", (0.03, 0.03, 0.035), metallic=0.6, rough=0.35),
        "label": paper_backed(mat("label_art", (1, 1, 1), rough=0.55, coat=0.0, image=os.path.join(TEX, "md_label_front.png"))),
        "spine": paper_backed(mat("label_spine", (1, 1, 1), rough=0.45, coat=0.1, image=os.path.join(TEX, "md_label_spine.png"))),
    }


# ---------------------------------------------------------------- the parts
def shell_half(side, M):
    """One moulded half. side=+1 is the front (label) half, -1 the back."""
    s = side
    z_out, z_in = s * T / 2, s * SEAM / 2
    z0, z1 = sorted((z_in, z_out))
    o = rrect(f"md_shell_{'front' if s > 0 else 'back'}", 0, 0, W, H, z0, z1, CORNER_R, 16)
    bevel(o, EDGE_BEVEL, 4)
    # Hollow: perimeter wall and a face plate.
    cz0, cz1 = sorted((z_in - s * 0.1, z_out - s * FACE))
    cut(o, rrect("cav", WALL, WALL, W - WALL, H - WALL, cz0, cz1, 0.8))
    face = lambda depth: sorted((z_out - s * depth, z_out + s * 0.5))
    # Shutter track recess and the head/laser window under it.
    cut(o, rrect("track", SHUTTER[0] - 0.3, SHUTTER_POCKET_BOTTOM, W + 1, SHUTTER[2] + 0.6, *face(SHEET + 0.1), 0.8))
    cut(o, rrect("slot", *SLOT, *sorted((z_out + s, z_out - s * 2.2)), (SLOT[3] - SLOT[1]) / 2))
    # Edge groove the shutter's bend slides in, and the spine label recess.
    cut(o, rrect("groove", W - 0.45, SHUTTER_POCKET_BOTTOM, W + 1, SHUTTER[2] + 0.6, -2.0, 2.0, 0.2))
    cut(o, rrect("spine", SPINE[0], -1, SPINE[1], 0.25, -1.75, 1.75, 0.3))
    if s > 0:
        cut(o, rrect("label", *LABEL, *face(LABEL_DEPTH), 1.2))
        # Moulded marks, raised 0.1 mm: an arrow and "insert this end".
        tri = prism("arrow", [(38.2, 62.6), (40.6, 62.6), (39.4, 64.9)], z_out - 0.01, z_out + 0.1)
        words = text("insert", "INSERT THIS END", 36.8, 63.0, z_out - 0.01, 1.7, 0.11, "RIGHT")
        mark = text("mark", "80", 68.0, 47.4, z_out - 0.01, 6.0, 0.12, "RIGHT")
        mins = text("min", "MIN", 59.0, 47.4, z_out - 0.01, 1.6, 0.1, "RIGHT")
        join(o, tri, words, mark, mins)
    else:
        thru = (-3, -T / 2 + FACE + 0.2)
        cut(o, cyl("hub", *DISC_C, HUB_OPENING_R, *thru, 128))
        cut(o, rrect("wp", *WRITE_PROTECT, *thru, 0.8))
        for i, (x, y) in enumerate(OVALS):
            cut(o, rrect(f"oval{i}", x - 0.8, y - 1.45, x + 0.8, y + 1.45, *thru, 0.8))
        for i, (x, y) in enumerate(SCREWS):
            cut(o, cyl(f"cb{i}", x, y, SCREW_R + 0.18, -3, -T / 2 + 0.45, 64))      # counterbore
            cut(o, cyl(f"shk{i}", x, y, 0.62, -3, -T / 2 + FACE + 0.3, 32))         # shank
        for i, (x, y) in enumerate(DIMPLES):
            cut(o, dimple(f"dim{i}", x, y, 1.0, -T / 2, 0.035))
        for i, (x0, y0, x1, y1, d) in enumerate(STEP_CUT):
            cut(o, rrect(f"step{i}", x0, y0, x1, y1, -3, -T / 2 + d, 0.25))
        for i, y in enumerate(DETENTS):
            cut(o, rrect(f"det{i}", W - 1.6, y - 0.4, W + 1, y + 0.4, -3, -T / 2 + 0.6, 0.15))
        pads = [dimple(f"pad{i}", x, y, 1.6, -T / 2, 0.28) for i, (x, y) in enumerate(PILLOWS)]
        words = text("rec", "RECORDABLE  ·  80 MIN", 22.0, 3.7, -T / 2 + 0.01, 1.5, 0.1, "CENTER", flip=True)
        origin = text("origin", "JAPAN", 1.9, 46.5, -T / 2 + 0.01, 1.2, 0.1, "LEFT", rot=math.pi / 2, flip=True)
        frame = rrect("jfr", 0.9, 46.0, 3.3, 52.6, -T / 2 - 0.1, -T / 2 + 0.01, 0.3)
        cut(frame, rrect("jfr_in", 1.15, 46.25, 3.05, 52.35, -T / 2 - 1, -T / 2 + 1, 0.2))
        join(o, *pads, words, origin, frame)
    # Inside, visible through the clear plastic: a ring wall and four bosses.
    rz0, rz1 = sorted((z_in, z_out - s * FACE))
    rib = ring("rib", *DISC_C, *RIB_R, rz0, rz1)
    boolean(rib, rrect("keep", WALL, WALL, W - WALL, H - WALL, rz0 - 1, rz1 + 1, 0.8), "INTERSECT")
    cut(rib, rrect("ribslot", *SLOT, rz0 - 1, rz1 + 1, 4.9))
    keep = lambda: rrect("keep", WALL, WALL, W - WALL, H - WALL, rz0 - 1, rz1 + 1, 0.8)
    inner = []
    for i, (x, y) in enumerate(SCREWS):
        b = cyl(f"boss{i}", x, y, 1.7, rz0, rz1, 48)
        cut(b, cyl(f"bh{i}", x, y, 0.62, rz0 - 1, rz1 + 1, 32))
        fr = rrect(f"fr{i}", x - 3.4, y - 3.4, x + 3.4, y + 3.4, rz0, rz1, 0.6)
        cut(fr, rrect(f"fri{i}", x - 2.8, y - 2.8, x + 2.8, y + 2.8, rz0 - 1, rz1 + 1, 0.4))
        boolean(fr, keep(), "INTERSECT")
        inner += [b, fr]
    # Moulded stiffeners from the ring wall out to the edges.
    for i, (x0, y0, x1, y1) in enumerate([(14.0, 64.0, 14.6, H - WALL), (52.0, 64.0, 52.6, H - WALL), (14.0, WALL, 14.6, 4.6), (WALL, 34.4, 1.9, 35.2)]):
        inner.append(rrect(f"st{i}", x0, y0, x1, y1, rz0, rz1, 0.1))
    join(o, rib, *inner)
    return finish(o, M["shell"])


def disc(M):
    g = []
    sub = ring("md_substrate", *DISC_C, SUBSTRATE_HOLE_R, DISC_R, -DISC_T / 2, DISC_T / 2, 256)
    bevel(sub, 0.15, 3)
    g.append(finish(sub, M["disc"]))
    g.append(finish(ring("md_data", *DISC_C, *DATA_R, 0.0, 0.04, 256), M["data"]))
    clamp = ring("md_clamp", *DISC_C, CLAMP_HOLE_R, CLAMP_R, -DISC_T / 2 - 0.3, -0.1, 128)
    cut(clamp, ring("cl_step", *DISC_C, 3.2, 5.2, -DISC_T / 2 - 0.5, -DISC_T / 2 - 0.15, 128))
    bevel(clamp, 0.12, 3)
    g.append(finish(clamp, M["steel"]))
    root = bpy.data.objects.new("md_disc", None)
    _link(root)
    root.location = P(*DISC_C)
    bpy.context.view_layer.update()
    for o in g:
        o.parent = root
        o.matrix_parent_inverse = root.matrix_world.inverted()
    return root


def shutter(M):
    x0, y0, y1 = SHUTTER
    front = rrect("sh_f", x0, y0, W - 0.45 + SHEET, y1, T / 2 - SHEET - 0.08, T / 2 - 0.08, 1.0)
    back = rrect("sh_b", x0, y0, W - 0.45 + SHEET, y1, -T / 2 + 0.08, -T / 2 + SHEET + 0.08, 1.0)
    bend = rrect("sh_bend", W - 0.45, y0, W - 0.45 + SHEET, y1, -T / 2 + 0.08, T / 2 - 0.08, 0.05)
    o = join(front, back, bend)
    o.name = "md_shutter"
    bevel(o, 0.06, 2, 30)
    finish(o, M["shutter"])
    ink = text("sh_ink", "80", 69.0, 28.0, T / 2 - 0.08, 6.2, 0.012, "RIGHT")
    sq = rrect("sh_sq", 46.0, 28.4, 51.0, 33.4, T / 2 - 0.08, T / 2 - 0.068, 0.6)
    cut(sq, rrect("sh_sq_in", 46.5, 28.9, 50.5, 32.9, T / 2 - 0.2, T / 2, 0.4))
    ink = join(ink, sq)
    finish(ink, M["ink"])
    ink.parent = o
    return o


def labels(M):
    lx0, ly0, lx1, ly1 = LABEL[0] + 0.5, LABEL[1] + 0.5, LABEL[2] - 0.5, LABEL[3] - 0.5
    z = T / 2 - LABEL_DEPTH
    me = bpy.data.meshes.new("md_label")
    bm = bmesh.new()
    vs = [bm.verts.new(P(x, y, z + PAPER)) for x, y in ((lx0, ly0), (lx1, ly0), (lx1, ly1), (lx0, ly1))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for loop, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = c
    bm.to_mesh(me)
    bm.free()
    lab = _link(bpy.data.objects.new("md_label", me))
    lab.data.materials.append(M["label"])
    # Spine label on the bottom edge, facing -y.
    me2 = bpy.data.meshes.new("md_spine")
    bm = bmesh.new()
    y = 0.25 - PAPER
    sx0, sx1, h = SPINE[0] + 0.4, SPINE[1] - 0.4, 1.6
    vs = [bm.verts.new(P(x, y, zz)) for x, zz in ((sx1, -h), (sx0, -h), (sx0, h), (sx1, h))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for loop, c in zip(f.loops, ((1, 0), (0, 0), (0, 1), (1, 1))):
        loop[uv].uv = c
    bm.to_mesh(me2)
    bm.free()
    sp = _link(bpy.data.objects.new("md_spine", me2))
    sp.data.materials.append(M["spine"])
    return lab, sp


def write_protect(M):
    """The record-protect slider: a frosted plate in its window, with a clear
    domed pad to push it by."""
    x0, y0, x1, y1 = WRITE_PROTECT
    o = rrect("md_write_protect", x0 + 0.4, y0 + 4.2, x1 - 0.4, y1 - 0.4, -T / 2 + 0.25, -T / 2 + 1.5, 0.6)
    bevel(o, 0.1, 2)
    pad = dimple("wp_pad", (x0 + x1) / 2, y1 - 3.2, 1.45, -T / 2 + 0.25, 0.3)
    finish(pad, M["shell"])
    finish(o, M["slider"])
    pad.parent = o
    return o


def screws(M):
    """Phillips pan-head screws seated in their counterbores on the back."""
    parts = []
    for i, (x, y) in enumerate(SCREWS):
        head = cyl(f"scr{i}", x, y, SCREW_R, -T / 2 + 0.45 - 0.55, -T / 2 + 0.45, 64)
        bevel(head, 0.18, 4, 30)
        for j, (dx, dy) in enumerate(((0.95, 0.16), (0.16, 0.95))):
            cut(head, rrect(f"x{i}{j}", x - dx, y - dy, x + dx, y + dy, -T / 2 - 1, -T / 2 + 0.05, 0.05))
        parts.append(head)
    o = join(*parts)
    o.name = "md_screws"
    return finish(o, M["screw"])


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = materials()
    front, back = shell_half(+1, M), shell_half(-1, M)
    d = disc(M)
    sh = shutter(M)
    scr = screws(M)
    lab, spine = labels(M)
    wp = write_protect(M)
    root = bpy.data.objects.new("minidisc", None)
    _link(root)
    for o in (front, back, d, sh, lab, spine, wp, scr):
        o.parent = root
    root["width_mm"], root["height_mm"], root["thickness_mm"] = W, H, T
    root["disc_center_mm"] = list(DISC_C)
    root["shutter_travel_mm"] = SHUTTER_TRAVEL
    root["label_art"] = "label_art"
    return root


# ---------------------------------------------------------------- studio
def studio():
    sc = bpy.context.scene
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
                print("cycles device", dev)
                break
        except TypeError:
            continue
    sc.cycles.samples = 48 if PREVIEW else 384
    sc.render.resolution_percentage = 40 if PREVIEW else 100
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 24
    sc.cycles.transmission_bounces = 24
    sc.cycles.transparent_max_bounces = 24
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.3
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.02, 0.02, 0.022, 1)
    bg.inputs["Strength"].default_value = 1.0
    # A dark seamless sweep under the cartridge.
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0, 0, -T / 2 * MM - 0.0002))
    floor = bpy.context.active_object
    floor.name = "studio_floor"
    floor.data.materials.append(mat("studio_floor", (0.012, 0.012, 0.013), rough=0.55))

    def area(name, loc, size, power, color=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.active_object
        l.name = name
        l.data.size, l.data.energy, l.data.color = size, power, color
        l.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return l

    # A large soft key the metal and the disc reflect, a cool rim, a weak fill.
    area("key", (-0.12, 0.1, 0.2), 0.36, 1.1)
    area("rim", (0.2, -0.16, 0.05), 0.14, 1.2, (0.85, 0.9, 1.0))
    area("fill", (0.12, 0.2, 0.12), 0.3, 0.5)


def camera(name, loc, target, lens=None, ortho=None, fstop=None, focus=None):
    cam = bpy.data.cameras.new(name)
    o = _link(bpy.data.objects.new(name, cam))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.type, cam.ortho_scale = "ORTHO", ortho
    else:
        cam.lens = lens
    if fstop:
        cam.dof.use_dof, cam.dof.aperture_fstop = True, fstop
        cam.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    cam.clip_start = 0.001
    return o


def render(root):
    studio()
    sc = bpy.context.scene
    os.makedirs(RENDERS, exist_ok=True)
    only = [a[5:] for a in sys.argv if a.startswith("shot=")]
    shots = [
        ("hero", camera("cam_hero", (0.11, -0.17, 0.15), (0.0, 0.002, 0.0), lens=70, fstop=5.6), (2400, 1600), {}),
        ("front", camera("cam_front", (0, 0, 0.3), (0, 0, 0), ortho=0.086), (1800, 1800), {}),
        ("back", camera("cam_back", (0, 0, 0.3), (0, 0, 0), ortho=0.086), (1800, 1800), {"flip": True}),
        ("macro", camera("cam_macro", (0.085, -0.055, 0.045), (0.026, 0.004, 0.0), lens=105, fstop=11, focus=(0.03, 0.0, 0.0)), (2400, 1600), {}),
        ("open", camera("cam_open", (0.1, -0.14, 0.16), (0.004, 0.004, 0.0), lens=70, fstop=8), (2400, 1600), {"open": True}),
    ]
    sh = bpy.data.objects["md_shutter"]
    disc_root = bpy.data.objects["md_disc"]
    for name, cam, (rx, ry), opt in shots:
        if only and name not in only:
            continue
        sc.camera = cam
        sc.render.resolution_x, sc.render.resolution_y = rx, ry
        root.rotation_euler = (0, math.pi if opt.get("flip") else 0, 0)
        sh.location.y = SHUTTER_TRAVEL * MM if opt.get("open") else 0
        disc_root.rotation_euler.z = math.radians(40)
        sc.render.filepath = os.path.join(RENDERS, f"minidisc_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", name)
    root.rotation_euler = (0, 0, 0)
    sh.location.y = 0


def export():
    os.makedirs(os.path.dirname(GLB), exist_ok=True)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    keep = [o for o in bpy.data.objects if o.type in {"MESH", "EMPTY", "CURVE"} and not o.name.startswith("studio")]
    for o in keep:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=GLB, use_selection=True, export_extras=True, export_apply=True, export_yup=True, export_image_format="AUTO")
    print("exported", GLB, os.path.getsize(GLB))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    PREVIEW = "preview" in args
    root = build()
    # Evidence: the cartridge's measured size.
    mins = Vector((1e9, 1e9, 1e9))
    maxs = -mins
    for o in (bpy.data.objects["md_shell_front"], bpy.data.objects["md_shell_back"]):
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            mins = Vector(map(min, mins, p))
            maxs = Vector(map(max, maxs, p))
    size = (maxs - mins) / MM
    print("shell size mm: %.2f x %.2f x %.2f" % tuple(size))
    print("vertices:", sum(len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH"))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    if "export" in args:
        export()
    if "render" in args:
        render(root)
