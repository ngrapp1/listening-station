# Reader blockouts, set two: five more readers from the reference library,
# each pairing a reference's form with a palette or material from elsewhere
# in the library. Primary forms and proportions at real millimetres around
# the 72 x 68 mm cartridge. The first reader is reader_blockout.py.
#
#   blender -b --python design/media/readers.py -- [preview] [r=clear] ... [motion]
#
# Reader coordinates: millimetres, origin at the body's bottom-left corner,
# y up, the body's base at z = 0. A cartridge's label reads upright, so it
# enters insert end first moving up (a slot in the bottom edge) or drops in
# from above (a lid).

import importlib.util
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ed", os.path.join(HERE, "minidisc_editions.py"))
ed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ed)
md = ed.md
MM, TEX = md.MM, md.TEX
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "preview" in ARGS
OUT = os.path.join(md.ROOT, "design", "renders", "reader")
D = {"W": 100.0, "H": 100.0}


# ---------------------------------------------------------------- kit
def A(x, y, z=0.0):
    return Vector(((x - D["W"] / 2) * MM, (y - D["H"] / 2) * MM, z * MM))


def _apply(o):
    for s in bpy.context.selected_objects:
        s.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True)
    o.select_set(False)
    return o


def _place(o, x, y):
    o.location = A(x, y) - md.P(0, 0)
    return _apply(o)


def rr(name, x0, y0, x1, y1, z0, z1, r, segs=12):
    return _place(md.rrect(name, 0, 0, x1 - x0, y1 - y0, z0, z1, r, segs), x0, y0)


def cy(name, x, y, r, z0, z1, segs=96):
    return _place(md.cyl(name, 0, 0, r, z0, z1, segs), x, y)


def ring(name, x, y, r0, r1, z0, z1, segs=192):
    return _place(md.ring(name, 0, 0, r0, r1, z0, z1, segs), x, y)


def quad(name, x0, y0, x1, y1, z, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new(A(x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    f = bm.faces.new(vs); lay = bm.loops.layers.uv.new()
    for loop, c in zip(f.loops, uv):
        loop[lay].uv = c
    bm.to_mesh(me); bm.free()
    o = md._link(bpy.data.objects.new(name, me)); o.data.materials.append(mat)
    return o


def disc_quad(name, x, y, r, z, mat, segs=96):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    c = bm.verts.new(A(x, y, z)); rim = [bm.verts.new(A(x + r * math.cos(2 * math.pi * i / segs), y + r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)]
    lay = bm.loops.layers.uv.new()
    for i in range(segs):
        f = bm.faces.new([c, rim[i], rim[(i + 1) % segs]])
        for loop in f.loops:
            p = loop.vert.co; loop[lay].uv = ((p.x - A(x, y).x) / (2 * r * MM) + 0.5, (p.y - A(x, y).y) / (2 * r * MM) + 0.5)
    bm.to_mesh(me); bm.free()
    o = md._link(bpy.data.objects.new(name, me)); o.data.materials.append(mat)
    return o


def lit(name, image, strength=1.4):
    m = md.mat(name, (1, 1, 1), rough=0.25, image=os.path.join(TEX, image))
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    tx = next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
    m.node_tree.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    b.inputs["Coat Weight"].default_value = 1.0
    return m


def body(name, x0, y0, x1, y1, z0, z1, r, mat, bev=1.0, cuts=()):
    o = rr(name, x0, y0, x1, y1, z0, z1, r, 16)
    for c in cuts:
        md.cut(o, c)
    if bev:
        md.bevel(o, bev, 3)
    return md.finish(o, mat)


def done(o, mat, bev=0.0):
    if bev:
        md.bevel(o, bev, 3)
    return md.finish(o, mat)


def tube(name, pts, radius, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = radius * MM; cu.bevel_resolution = 6
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, (x, y, z) in zip(sp.points, pts):
        p.co = (*A(x, y, z), 1)
    o = md._link(bpy.data.objects.new(name, cu)); o.data.materials.append(mat)
    return o


# ---------------------------------------------------------------- designs
def clear():
    """Players in clear shells (your clear cassette player with the orange
    handle, the yellow rounded shells) and SYITREN's acrylic: a clear
    squircle body over orange internals, a chrome handle, CA-T's round ring
    screen. Top-loading: the clear lid lifts and the cartridge drops in."""
    W, H, T = 112.0, 108.0, 22.0
    D.update(W=W, H=H)
    shell = md.mat("cl_shell", (0.97, 0.97, 0.99), rough=0.03, transmission=1.0, ior=1.49)
    orange = md.mat("cl_orange", (0.95, 0.27, 0.05), rough=0.35, coat=0.3)
    white = md.mat("cl_white", (0.88, 0.87, 0.85), rough=0.45)
    chrome = md.mat("cl_chrome", (0.92, 0.92, 0.94), metallic=1.0, rough=0.07)
    steel = md.mat("cl_steel", (0.7, 0.71, 0.73), metallic=1.0, rough=0.3)
    # Walls are 2.2-2.4 mm: a bevel wider than a third of that folds the
    # surface over itself, and clear material renders the fold black.
    base = body("cl_base", 0, 0, W, H, 0, T - 7, 22, shell, 0.4, [rr("cl_hollow", 2.4, 2.4, W - 2.4, H - 2.4, 2.0, T, 19.6)])
    hinge = md._link(bpy.data.objects.new("cl_hinge", None)); hinge.location = A(W / 2, H - 4, T - 7)
    lid = body("cl_lid", 0, 0, W, H, T - 7, T, 22, shell, 0.4, [rr("cl_lid_in", 2.4, 2.4, W - 2.4, H - 2.4, T - 8, T - 2.2, 19.6)])
    lid.parent = hinge; lid.matrix_parent_inverse = hinge.matrix_world.inverted()
    MDA = (20.0, 30.0)
    chassis = rr("cl_chassis", 8, 26, W - 8, H - 8, 2.0, 4.0, 6)
    md.cut(chassis, cy("cl_c_hole", MDA[0] + 33, MDA[1] + 34.8, 14, 1, 5))
    parts = [done(chassis, orange, 0.4)]
    parts.append(done(cy("cl_motor", MDA[0] + 33, MDA[1] + 34.8, 9, 2.0, 5.8, 64), steel, 0.4))
    for x in (MDA[0] - 2.5, MDA[0] + 72 + 0.5):
        parts.append(done(rr(f"cl_rail{x:.0f}", x, MDA[1] + 2, x + 2, MDA[1] + 66, 4.0, 7.5, 0.5), white, 0.2))
    blk = rr("cl_front", W - 44, 5, W - 8, 24, 2.0, T - 8.0, 4); parts.append(done(blk, white, 0.6))
    parts.append(disc_quad("cl_ring", W - 26, 14.5, 8.5, T - 7.9, lit("cl_ring_m", "rd_ring.png", 1.2)))
    for i in range(4):
        parts.append(done(rr(f"cl_btn{i}", 10 + i * 13, 8, 19 + i * 13, 19, 2.0, T - 9.0, 2.5), orange, 0.4))
    # The handle: a chrome tube over the top edge, orange end caps.
    hz = T - 3.5
    parts.append(tube("cl_handle", [(24, H - 6, hz), (24, H + 13, hz), (W - 24, H + 13, hz), (W - 24, H - 6, hz)], 2.4, chrome))
    for x in (24, W - 24):
        parts.append(done(cy(f"cl_cap{x:.0f}", x, H - 7, 4.2, T - 7, T + 0.6, 48), orange, 0.6))
    return dict(T=T, md_at=MDA, md_z=4.0 + 2.5 + 3.5, label=True, shutter=False, parts=[base, hinge, *parts], lid=hinge, frame=(1.3, 6.0))


def plate():
    """Nothing Turntable (1): a white plate, the cartridge laid in an open bed
    under clear acrylic on metal posts, a pill dot-matrix screen, a round
    dial, a dot grille; a Beogram bridge that travels over the cartridge as
    the album plays."""
    W, H, T = 164.0, 112.0, 12.0
    D.update(W=W, H=H)
    white = md.mat("pl_white", (0.86, 0.86, 0.84), rough=0.36, coat=0.25)
    silver = md.brushed(md.mat("pl_silver", (0.78, 0.79, 0.8), metallic=1.0, rough=0.25, aniso=0.6, tangent_axis="Y"))
    acrylic = md.mat("pl_acrylic", (0.97, 0.97, 0.98), rough=0.03, transmission=1.0, ior=1.49)
    dark = md.mat("pl_dark", (0.02, 0.02, 0.022), rough=0.5)
    orange = md.mat("pl_orange", (1.0, 0.3, 0.05), rough=0.4)
    MDA = (16.0, 22.0)
    rails = [rr(f"pl_rail{y}", 13, y - 1, 91, y + 1, T - 1.0, T + 1, 0.8) for y in (17.0, 95.0)]
    plt = body("pl_body", 0, 0, W, H, 0, T, 8, white, 1.0, [rr("pl_bed", MDA[0] - 3, MDA[1] - 3, MDA[0] + 75, MDA[1] + 71, T - 6.4, T + 1, 3),
                                                        rr("pl_pill", 101.5, 85.5, 156.5, 100.5, T - 0.7, T + 1, 7.5), *rails])
    parts = [plt]
    parts.append(quad("pl_screen", 102, 86, 156, 100, T - 0.6, lit("pl_pill_m", "rd_pill_dots.png", 1.3)))
    cover = body("pl_cover", MDA[0] - 7, MDA[1] - 7, MDA[0] + 79, MDA[1] + 75, T + 8, T + 10, 6, acrylic, 0.6)
    parts.append(cover)
    for x, y in ((MDA[0] - 4, MDA[1] - 4), (MDA[0] + 76, MDA[1] - 4), (MDA[0] - 4, MDA[1] + 72), (MDA[0] + 76, MDA[1] + 72)):
        parts.append(done(cy(f"pl_post{x:.0f}{y:.0f}", x, y, 2.0, T - 0.2, T + 8, 32), silver, 0.3))
    bridge = done(rr("pl_bridge", -3, 14.5, 3, 97.5, T + 1.0, T + 4.2, 1.2), silver, 0.5)
    dot = done(cy("pl_bdot", 0, 56, 1.3, T + 4.1, T + 4.5, 24), orange)
    bx = md._link(bpy.data.objects.new("pl_bridge_x", None)); bx.location = A(0, 0) - A(0, 0)
    for o in (bridge, dot):
        o.parent = bx
    bx.location.x = (MDA[0] + 22 - 0) * MM
    parts += [bx, bridge, dot]
    parts.append(done(cy("pl_dial", 116, 56, 13.0, T - 0.2, T + 5.5, 128), silver, 0.8))
    parts.append(ring("pl_dial_ring", 116, 56, 15.2, 15.8, T - 0.2, T + 0.05))
    parts[-1] = md.finish(parts[-1], dark)
    parts.append(done(cy("pl_speed", 144, 56, 6.5, T - 0.2, T + 3.0, 64), dark, 0.5))
    for i in range(7):
        for j in range(5):
            parts.append(md.finish(cy(f"pl_g{i}{j}", 132 + i * 3.4, 22 + j * 3.4, 0.85, T - 0.4, T + 0.02, 16), dark))
    parts.append(done(cy("pl_led", 156, 72, 1.0, T - 0.2, T + 0.3, 24), orange))
    return dict(T=T, md_at=MDA, md_z=T - 6.4 + 2.6, label=True, shutter=True, parts=parts, bridge=bx, bridge_range=((MDA[0] + 6) * MM, (MDA[0] + 66) * MM))


def blocks():
    """Modular and toy-like devices: the reader as blocks that click
    together, toybox primaries, an oversized knob, soft radii. The bay block
    takes the cartridge through a slot in its bottom edge and shows it
    through a big window."""
    W, H, T = 134.0, 116.0, 20.0
    D.update(W=W, H=H)
    blue = md.mat("bk_blue", (0.03, 0.16, 0.68), rough=0.4, coat=0.3)
    yellow = md.mat("bk_yellow", (0.95, 0.6, 0.04), rough=0.4, coat=0.3)
    red = md.mat("bk_red", (0.82, 0.08, 0.05), rough=0.4, coat=0.3)
    cream = md.mat("bk_cream", (0.88, 0.83, 0.7), rough=0.5)
    white = md.mat("bk_white", (0.92, 0.91, 0.89), rough=0.3, coat=0.5)
    dark = md.mat("bk_dark", (0.02, 0.02, 0.022), rough=0.5)
    glass = md.mat("bk_glass", (1, 1, 1), rough=0.02, transmission=1.0, ior=1.5)
    MDA = (10.0, 8.0)
    bay = body("bk_bay", 0, 0, 92, 92, 0, T, 6, blue, 1.2, [rr("bk_cav", MDA[0] - 1, -5, MDA[0] + 73, MDA[1] + 69.5, 6.0, 12.0, 1.5),
                                                       rr("bk_win", MDA[0] + 2, MDA[1] + 2, MDA[0] + 70, MDA[1] + 66, 11.0, T + 1, 4)])
    parts = [bay, done(rr("bk_glass", MDA[0] + 1.8, MDA[1] + 1.8, MDA[0] + 70.2, MDA[1] + 66.2, T - 2.2, T - 0.8, 4), glass)]
    spk = body("bk_spk", 0, 93.6, W, H, 0, T, 6, cream, 1.2)
    parts.append(spk)
    for i in range(30):
        for j in range(3):
            parts.append(md.finish(cy(f"bk_g{i}{j}", 9 + i * 4.0, 99.5 + j * 4.6, 1.05, T - 0.4, T + 0.02, 16), dark))
    scr = body("bk_scr", 93.6, 47, W, 92, 0, T, 6, yellow, 1.2, [rr("bk_scr_c", 98.6, 54, 129, 85, T - 1.2, T + 1, 3)])
    parts += [scr, quad("bk_screen", 99, 54.4, 128.6, 84.6, T - 1.1, lit("bk_cover", "rd_cover_sq.png", 1.0))]
    kb = body("bk_knob_blk", 93.6, 0, W, 45.4, 0, T, 6, red, 1.2)
    parts.append(kb)
    parts.append(done(cy("bk_knob", 113.8, 24, 13.0, T - 0.2, T + 12, 96), white, 1.6))
    parts.append(done(rr("bk_mark", 112.8, 27, 114.8, 35, T + 11.6, T + 12.4, 0.6), dark))
    parts.append(done(rr("bk_switch_slot", 99, 4, 129, 8, T - 0.6, T + 1, 1.8), dark))
    parts.append(done(rr("bk_switch", 102, 3.4, 110, 8.6, T - 0.4, T + 2.4, 1.6), white, 0.4))
    return dict(T=T, md_at=MDA, md_z=6.0 + 2.6, label=True, shutter=False, parts=parts)


def scanner():
    """The card scanner from your recording: a pale metal body, a U-frame
    round a bay that shows the whole cartridge like the trading card, open
    at the bottom where it goes in; a dark side column with a small screen,
    status points, two pill buttons and a knob."""
    W, H, T = 126.0, 118.0, 18.0
    D.update(W=W, H=H)
    grey = md.mat("sc_grey", (0.6, 0.61, 0.63), metallic=0.6, rough=0.48)
    dark = md.mat("sc_dark", (0.03, 0.03, 0.033), rough=0.45)
    glass = md.mat("sc_glass", (1, 1, 1), rough=0.02, transmission=1.0, ior=1.5)
    green = md.mat("sc_green", (0.2, 1.0, 0.45), rough=0.3); gb = next(n for n in green.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); gb.inputs["Emission Color"].default_value = (0.2, 1, 0.45, 1); gb.inputs["Emission Strength"].default_value = 3
    redl = md.mat("sc_red", (1.0, 0.1, 0.08), rough=0.3); rb = next(n for n in redl.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); rb.inputs["Emission Color"].default_value = (1, 0.1, 0.08, 1); rb.inputs["Emission Strength"].default_value = 2
    MDA = (44.0, 14.0)
    b = body("sc_body", 0, 0, W, H, 0, T, 9, grey, 1.2, [rr("sc_cav", MDA[0] - 1, -5, MDA[0] + 73, MDA[1] + 70, 5.0, 11.0, 1.5),
                                                     rr("sc_win", MDA[0] + 1.5, MDA[1] + 1.5, MDA[0] + 70.5, MDA[1] + 66.5, 10.0, T + 1, 3),
                                                     rr("sc_col", 6, 10, 36, 108, T - 1.2, T + 1, 4),
                                                     *[rr(f"sc_vent{i}", 98 + i * 4, 104, 100 + i * 4, 112, T - 1.5, T + 1, 1) for i in range(5)]])
    parts = [b, done(rr("sc_glass", MDA[0] + 1.3, MDA[1] + 1.3, MDA[0] + 70.7, MDA[1] + 66.7, T - 2.2, T - 0.8, 3), glass)]
    frame = rr("sc_frame", MDA[0] - 4.5, 4, MDA[0] + 76.5, MDA[1] + 74, T - 0.2, T + 1.8, 5)
    md.cut(frame, rr("sc_frame_in", MDA[0] + 1.5, -5, MDA[0] + 70.5, MDA[1] + 66.5, T - 1, T + 3, 3))
    parts.append(done(frame, grey, 0.6))
    parts.append(done(rr("sc_colpanel", 6.2, 10.2, 35.8, 107.8, T - 1.2, T - 0.9, 4), dark))
    parts.append(quad("sc_screen", 9, 80, 33, 104, T - 0.85, lit("sc_cover", "rd_cover_sq.png", 1.1)))
    for i, m in enumerate((green, redl, redl)):
        parts.append(done(cy(f"sc_led{i}", 12 + i * 5, 72, 1.1, T - 0.9, T - 0.5, 20), m))
    for y in (58.0, 48.0):
        parts.append(done(rr(f"sc_btn{y:.0f}", 10, y, 32, y + 5, T - 0.9, T + 0.8, 2.5), grey, 0.4))
    parts.append(done(cy("sc_knob", 21, 24, 7.0, T - 0.9, T + 6, 96), dark, 0.8))
    parts.append(done(rr("sc_title", MDA[0] - 2, 98, 92, 104, T - 0.5, T + 0.02, 1.5), dark))
    for x, y in ((MDA[0] - 2, 8), (MDA[0] + 74, 8), (MDA[0] - 2, MDA[1] + 70.5), (MDA[0] + 74, MDA[1] + 70.5), (6, 113), (120, 6)):
        s = cy(f"sc_scr{x:.0f}{y:.0f}", x, y, 1.6, T + 1.6, T + 2.2, 32); md.cut(s, cy(f"sc_tx{x:.0f}{y:.0f}", x, y, 0.6, T + 1.9, T + 3, 6))
        parts.append(md.finish(s, grey))
    return dict(T=T, md_at=MDA, md_z=5.0 + 2.6, label=True, shutter=True, parts=parts)


def monolith():
    """PP-1, SL-10 and Beogram 4000: a slab milled from one block, the size
    of its medium. The cartridge lies flush in an open pocket; parallel
    grooves and a black touch strip with status points; one button on the
    side."""
    W, H, T = 90.0, 102.0, 11.0
    D.update(W=W, H=H)
    alu = md.brushed(md.mat("mo_alu", (0.74, 0.75, 0.76), metallic=1.0, rough=0.3, aniso=0.6, tangent_axis="X"), strength=0.2)
    MDA = (9.0, 8.0)
    grooves = [rr(f"mo_gr{i}", 9, 80 + i * 1.5, 81, 80.6 + i * 1.5, T - 0.4, T + 1, 0.2) for i in range(9)]
    b = body("mo_body", 0, 0, W, H, 0, T, 3, alu, 0.8, [rr("mo_pocket", MDA[0] - 0.4, -5, MDA[0] + 72.4, MDA[1] + 68.4, T - 5.7, T + 1, 1.8),
                                                    rr("mo_strip_c", 9, 95, 81, 98.5, T - 0.5, T + 1, 1.7), *grooves])
    parts = [b, quad("mo_strip", 9.2, 95.2, 80.8, 98.3, T - 0.45, lit("mo_strip_m", "rd_strip.png", 1.5))]
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.2 * MM, depth=2.2 * MM, location=A(W + 0.9, 62, T / 2), rotation=(0, math.pi / 2, 0))
    btn = bpy.context.active_object; btn.name = "mo_button"; parts.append(done(btn, alu, 0.3))
    return dict(T=T, md_at=MDA, md_z=T - 5.7 + 2.55, label=True, shutter=True, parts=parts)


DESIGNS = {"clear": clear, "plate": plate, "blocks": blocks, "scanner": scanner, "monolith": monolith}


# ---------------------------------------------------------------- scene
def seat(cfg):
    if not cfg["label"]:
        lab = bpy.data.objects.get("md_label")
        if lab:
            bpy.data.objects.remove(lab, do_unlink=True)
    if cfg["shutter"]:
        bpy.data.objects["md_shutter"].location.y = md.SHUTTER_TRAVEL * MM
    root = bpy.data.objects["minidisc"]
    x, y = cfg["md_at"]
    root.location = A(x + md.W / 2, y + md.H / 2, cfg["md_z"])
    bpy.data.objects["md_disc"].rotation_euler.z = math.radians(30)
    return root


def cameras(cfg):
    W, H, T = D["W"], D["H"], cfg["T"]
    big = max(W, H)
    scale, dy = cfg.get("frame", (1.14, 0.0))
    top = md.camera("cam_top", (0, dy * MM, 0.5), (0, dy * MM, 0), ortho=big * scale * MM)
    k = big / 130.0
    hero = md.camera("cam_hero", (0.16 * k, -0.24 * k, 0.22 * k), (0.0, 0.004 * k, T * 0.4 * MM), lens=70, fstop=8)
    return top, hero


def render(name, cfg):
    md.studio()
    bpy.data.objects["studio_floor"].location.z = -0.0002
    sc = bpy.context.scene
    top, hero = cameras(cfg)
    os.makedirs(OUT, exist_ok=True)
    W, H = D["W"], D["H"]
    res_top = (1800, int(1800 * H / W)) if W >= H else (int(1800 * W / H), 1800)
    for shot, cam, res in (("top", top, res_top), ("hero", hero, (2400, 1600))):
        sc.camera = cam
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 40 if PREVIEW else 100
        sc.cycles.samples = 32 if PREVIEW else 160
        sc.render.filepath = os.path.join(OUT, f"reader_{name}_{shot}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", name, shot, flush=True)


def motion(name, cfg):
    """EEVEE: the clear reader's lid lifts and the cartridge drops in; the
    plate's bridge travels across the cartridge as the album plays."""
    import shutil, subprocess
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    sc.eevee.use_raytracing = True
    sc.eevee.taa_render_samples = 16 if PREVIEW else 64
    for m in bpy.data.materials:
        b = next((n for n in (m.node_tree.nodes if m.node_tree else []) if n.type == "BSDF_PRINCIPLED"), None)
        if b and b.inputs["Transmission Weight"].default_value > 0.5:
            for attr, val in (("use_raytrace_refraction", True), ("thickness_mode", "SLAB"), ("surface_render_method", "DITHERED")):
                try:
                    setattr(m, attr, val)
                except (AttributeError, TypeError):
                    pass
    sc.render.fps = 30
    sc.render.resolution_x, sc.render.resolution_y = (640, 427) if PREVIEW else (1280, 853)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.camera = bpy.data.objects["cam_hero"]
    root, disc = bpy.data.objects["minidisc"], bpy.data.objects["md_disc"]
    e = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))
    F = 210
    seated = root.location.copy()
    for f in range(1, F + 1):
        t = f / 30
        if name == "clear":
            lid = cfg["lid"]
            lid.rotation_euler.x = -math.radians(68) * (e((t - 0.3) / 1.0) - e((t - 3.0) / 1.0))
            lid.keyframe_insert("rotation_euler", frame=f)
            root.location = seated + Vector((0, 0, 0.045 * (1 - e((t - 1.2) / 1.2)))); root.keyframe_insert("location", frame=f)
            spin = e((t - 4.2) / 0.8)
        else:
            bx = cfg["bridge"]; a, b = cfg["bridge_range"]
            bx.location.x = a + (b - a) * min(1.0, t / 7.0); bx.keyframe_insert("location", frame=f)
            spin = 1.0
        disc.rotation_euler.z = (disc.rotation_euler.z + spin * 2 * math.pi * 1.2 / 30) if f > 1 else math.radians(30)
        disc.keyframe_insert("rotation_euler", frame=f)
    sc.frame_start, sc.frame_end = 1, F
    d = os.path.join(OUT, f"frames_{name}"); os.makedirs(d, exist_ok=True)
    sc.render.filepath = os.path.join(d, "f_####")
    bpy.ops.render.render(animation=True)
    ff = shutil.which("ffmpeg") or r"C:/Users/Nick/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.1-full_build/bin/ffmpeg.exe"
    subprocess.run([ff, "-v", "error", "-y", "-framerate", "30", "-i", os.path.join(d, "f_%04d.png"), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.join(OUT, f"reader_{name}.mp4")], check=True)
    print("rendered", name, "motion", flush=True)


if __name__ == "__main__":
    names = [a[2:] for a in ARGS if a.startswith("r=")] or list(DESIGNS)
    for name in names:
        md.PREVIEW = PREVIEW
        md.build()
        cfg = DESIGNS[name]()
        seat(cfg)
        print(name, "body mm: %.0f x %.0f x %.0f" % (D["W"], D["H"], cfg["T"]), flush=True)
        if "motion" in ARGS:
            if name in ("clear", "plate"):
                md.studio(); bpy.data.objects["studio_floor"].location.z = -0.0002; cameras(cfg)
                motion(name, cfg)
        else:
            render(name, cfg)
