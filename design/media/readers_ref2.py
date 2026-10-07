# Reader blockouts, set four: six more from the owner's own images, none used
# before. Each names its source image and keeps its form, colour and ground;
# only the medium inside is measured. Kit and render: readers_ref.py.
#
#   blender -b --python design/media/readers_ref2.py -- [preview] [r=bowl] ...

import importlib.util
import math
import os
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("rf", os.path.join(HERE, "readers_ref.py"))
rf = importlib.util.module_from_spec(spec); spec.loader.exec_module(rf)
rm, rd, cs, cdm, md = rf.rm, rf.rd, rf.cs, rf.cdm, rf.md
MM = md.MM
A, rr, cy, ring, quad, lit, body, done, tube = rd.A, rd.rr, rd.cy, rd.ring, rd.quad, rd.lit, rd.body, rd.done, rd.tube
mat, dots, glow = rm.mat, rm.dots, rf.glow
ARGS = rf.ARGS


# ---------------------------------------------------------------- kit extras
def principled(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def speckled(name, base, fleck, size=0.12, scale=1400.0, rough=0.5, coat=0.0):
    """Terrazzo / speckled plastic: Voronoi cells in object space, the cells'
    centres as flecks of a second colour."""
    m = mat(name, base, rough=rough, coat=coat)
    nt = m.node_tree; b = principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = size
    nt.links.new(vo.outputs["Distance"], lt.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs["A"].default_value = (*base, 1); mx.inputs["B"].default_value = (*fleck, 1)
    nt.links.new(lt.outputs["Value"], mx.inputs["Factor"]); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    return m


def prism_x(name, pts, x0, x1):
    """A profile in (y, z) extruded along x."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    a = [bm.verts.new(A(x0, y, z)) for y, z in pts]; b = [bm.verts.new(A(x1, y, z)) for y, z in pts]
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    n = len(pts)
    for i in range(n):
        bm.faces.new([a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    return md._link(bpy.data.objects.new(name, me))


def cone(name, x, y, r0, r1, z0, z1, segs=192):
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r0 * MM, radius2=r1 * MM, depth=(z1 - z0) * MM, location=A(x, y, (z0 + z1) / 2))
    o = bpy.context.active_object; o.name = name
    return o


def sphere(name, x, y, z, r, m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r * MM, location=A(x, y, z))
    o = bpy.context.active_object; o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


def md_at(x, y, z_mid, shutter_open=True, shell=None):
    """Seat the built MiniDisc with its bottom-left corner at (x, y), its
    mid-plane at z_mid; optionally retint the shell."""
    if shutter_open:
        bpy.data.objects["md_shutter"].location.y = md.SHUTTER_TRAVEL * MM
    if shell:
        principled(bpy.data.materials["md_shell"]).inputs["Base Color"].default_value = (*shell, 1)
    root = bpy.data.objects["minidisc"]
    root.location = A(x + md.W / 2, y + md.H / 2, z_mid)
    bpy.data.objects["md_disc"].rotation_euler.z = math.radians(30)
    return root


# ---------------------------------------------------------------- CD readers
def bowl():
    """Your white wall box with the deep blue bowl (Colour studies, 9a3aba):
    a white block, a blue cone sunk into it, the printed disc lying at the
    bottom where the yellow disc sits; finger notches, pin holes round the
    bowl, a braille-like dot mark in the corner."""
    W, H, T = 200.0, 200.0, 58.0
    rd.D.update(W=W, H=H)
    cdm.build()
    white = mat("bw_white", (0.86, 0.86, 0.85), rough=0.55)
    blue = mat("bw_blue", (0.03, 0.22, 0.72), rough=0.45, coat=0.15)
    DC, FL = (100.0, 100.0), 12.0
    hole = [cy("bw_hole", *DC, 86.0, FL, T + 1, 192)]
    hole += [cy(f"bw_pin{i}", DC[0] + 93 * math.cos(a), DC[1] + 93 * math.sin(a), 0.9, T - 3, T + 1, 16) for i, a in enumerate(math.radians(d) for d in range(22, 360, 45))]
    hole += [cy(f"bw_epin{i}", x, y, 0.9, T - 3, T + 1, 16) for i, (x, y) in enumerate(((8, 60), (8, 140), (192, 60), (192, 140), (60, 8), (140, 8)))]
    parts = [body("bw_body", 0, 0, W, H, 0, T, 6, white, 1.4, hole)]
    liner = cy("bw_liner", *DC, 85.9, FL - 0.5, T - 0.4, 192)
    md.cut(liner, cone("bw_cone", *DC, 64.0, 85.0, FL, T + 0.6))
    for i, a in enumerate((math.radians(205), math.radians(292))):
        md.cut(liner, cy(f"bw_notch{i}", DC[0] + 65 * math.cos(a), DC[1] + 65 * math.sin(a), 5.0, FL - 1, FL + 6, 48))
    parts.append(done(liner, blue))
    parts.append(done(cy("bw_spindle", *DC, 7.2, FL, FL + 3.4, 64), blue, 0.4))
    for i, (x, y) in enumerate(((178, 186), (184, 186), (178, 180), (184, 180), (178, 174), (190, 186))):
        parts.append(sphere(f"bw_dot{i}", x, y, T, 1.2, white))
    rm.cd_at(*DC, FL + 1.0)
    return dict(T=T, floor=(0.78, 0.78, 0.78))


def column():
    """Your tall modular stack (Object studies, 252113): blocks on a dark
    spine; terrazzo, brushed chrome, green fins, black knobs, red with an
    orange handle, yellow with a white ball; the cyan block holds the disc
    inside its pink ring."""
    W, H = 210.0, 440.0
    rd.D.update(W=W, H=H)
    cdm.build()
    spine = mat("co_spine", (0.02, 0.02, 0.022), metallic=0.3, rough=0.4)
    yellow = mat("co_yellow", (0.95, 0.62, 0.05), rough=0.35, coat=0.4)
    red = mat("co_red", (0.72, 0.08, 0.04), rough=0.35, coat=0.4)
    orange = mat("co_orange", (0.95, 0.38, 0.08), rough=0.35, coat=0.3)
    cyan = mat("co_cyan", (0.3, 0.72, 0.76), rough=0.3, coat=0.5)
    pink = mat("co_pink", (0.85, 0.42, 0.6), rough=0.35, coat=0.4)
    green = mat("co_green", (0.4, 0.66, 0.24), rough=0.4, coat=0.3)
    black = mat("co_black", (0.025, 0.025, 0.028), rough=0.3, coat=0.6)
    whiteb = mat("co_ball", (0.92, 0.92, 0.9), rough=0.2, coat=0.6)
    chrome = md.brushed(mat("co_chrome", (0.84, 0.85, 0.87), metallic=1.0, rough=0.18, aniso=0.5), strength=0.1)
    knob = mat("co_knob", (0.7, 0.71, 0.74), metallic=1.0, rough=0.22)
    terr = speckled("co_terrazzo", (0.86, 0.86, 0.84), (0.05, 0.05, 0.05), size=0.1, scale=900.0)
    gold = mat("co_gold", (0.9, 0.68, 0.3), metallic=1.0, rough=0.3)
    DC = (139.0, 118.0)
    parts = [body("co_spine", 0, 0, W, H, 0, 6, 4, spine, 0.6)]
    parts.append(body("co_yellow", 0, 0, 64, 44, 6, 30, 5, yellow, 1.2))
    parts.append(sphere("co_ball", 32, 22, 30, 14.0, whiteb))
    parts.append(body("co_bar", 68, 0, W, 44, 6, 26, 4, black, 1.0))
    parts.append(done(rr("co_drawer", 190, 7, 246, 37, 9, 23, 2), chrome, 0.6))
    parts.append(body("co_red", 0, 48, 64, 112, 6, 30, 5, red, 1.2, [cy("co_redhole", 32, 80, 14.0, 18, 31, 96)]))
    parts.append(done(cy("co_redfloor", 32, 80, 14.0, 17.8, 18.2, 96), black))
    parts.append(tube("co_handle", [(1, 62, 18), (-16, 62, 18), (-16, 98, 18), (1, 98, 18)], 2.6, orange))
    parts.append(body("co_cyan", 68, 48, W, 188, 6, 32, 6, cyan, 1.4, [cy("co_bed", *DC, 62.5, 14, 33, 192)]))
    parts.append(done(cy("co_bedf", *DC, 62.5, 13.8, 14.1, 192), black))
    parts.append(done(ring("co_pink", *DC, 63.0, 74.0, 31.5, 37.0, 192), pink, 2.0))
    parts.append(done(cy("co_spindle", *DC, 7.2, 14, 16.8, 64), knob, 0.3))
    parts.append(body("co_knobs", 0, 116, 64, 300, 6, 28, 5, black, 1.2))
    for i, y in enumerate((170.0, 246.0)):
        parts.append(done(cy(f"co_knob{i}", 32, y, 18.0, 27.8, 35.0, 128), knob, 4.0))
        parts.append(done(ring(f"co_knobr{i}", 32, y, 18.5, 20.0, 27.8, 28.6, 128), spine))
    parts.append(body("co_finbase", 68, 192, W, 330, 6, 20, 4, green, 0.8))
    for k in range(4):
        y0 = 192 + k * 34.5
        f = prism_x(f"co_fin{k}", [(y0, 20), (y0 + 33.5, 20), (y0 + 33.5, 24), (y0, 37)], 68.5, W - 0.5)
        parts.append(done(f, green, 1.0))
    parts.append(body("co_terrazzo", 0, 304, 64, H, 6, 36, 5, terr, 1.2))
    parts.append(done(rr("co_chip", 20, 408, 44, 428, 35.6, 37.4, 2), black, 0.3))
    for i in range(4):
        parts.append(done(rr(f"co_pin{i}", 23 + i * 5.2, 412, 26 + i * 5.2, 416, 37.2, 37.6, 0.3), gold))
    parts.append(body("co_chrome", 68, 334, W, H, 6, 30, 4, chrome, 1.0, [rr("co_win_c", 84, 392, 194, 420, 28.8, 31, 6)]))
    parts.append(quad("co_screen", 84.3, 392.3, 193.7, 419.7, 28.9, lit("co_pill", "rd_pill_dots.png", 1.3)))
    rm.cd_at(*DC, 15.0)
    return dict(T=37.0, floor=(0.85, 0.85, 0.84), frame=(1.08, 0.0))


# ---------------------------------------------------------------- cassette readers
def sampler():
    """Your dark speckled sampler (Object studies, 668766): a black speckled
    slab of tiles; an orange speaker tile, a green title tile, a now-playing
    tile with the cover and an orange spectrum, an orange number tile, an Up
    Next tile, faders, a glowing pad; the cassette takes the middle tiles
    behind smoked glass. The tiles are the Labelled tiles screen study."""
    W, H, T = 302.0, 244.0, 12.0
    rd.D.update(W=W, H=H)
    cs.build(0.35)
    slab = speckled("sp_slab", (0.03, 0.03, 0.034), (0.75, 0.75, 0.72), size=0.08, scale=1600.0, rough=0.55)
    tile = mat("sp_tile", (0.05, 0.055, 0.06), rough=0.35, coat=0.4)
    orange = mat("sp_orange", (0.95, 0.42, 0.08), rough=0.45, coat=0.2)
    hole = mat("sp_hole", (0.12, 0.05, 0.01), rough=0.6)
    cream = mat("sp_cream", (0.88, 0.85, 0.78), rough=0.4)
    grey = mat("sp_grey", (0.55, 0.56, 0.58), rough=0.3, coat=0.5)
    silver = mat("sp_silver", (0.8, 0.8, 0.82), metallic=1.0, rough=0.25)
    smoke = mat("sp_smoke", (0.55, 0.55, 0.6), rough=0.03, transmission=1.0, ior=1.49)
    olive = mat("sp_olive", (0.3, 0.26, 0.14), rough=0.6)
    pad = glow("sp_pad", (0.62, 0.8, 0.95), 1.6)
    led = glow("sp_led", (0.2, 1.0, 0.4), 4.0)
    X = [14.0, 84.0, 154.0, 224.0]
    YB, YM, YT = 14.0, 84.0, 166.0
    CX, CY = 84 + (134 - cs.W) / 2, YM + (76 - cs.H) / 2
    parts = [body("sp_slab", 0, 0, W, H, 0, T, 18, slab, 1.4, [rr("sp_well", CX - 3, CY - 3, CX + cs.W + 3, CY + cs.H + 3, 4, T + 1, 3)])]
    z0, z1 = T - 0.5, T + 2.5

    def t(name, x0, y0, x1, y1, m, cuts=()):
        o = rr(name, x0, y0, x1, y1, z0, z1, 4)
        for c in cuts:
            md.cut(o, c)
        parts.append(done(o, m, 0.6))

    def screen(name, x0, y0, x1, y1, img, s=1.2):
        t(name + "_t", x0, y0, x1, y1, tile)
        parts.append(quad(name, x0 + 1.5, y0 + 1.5, x1 - 1.5, y1 - 1.5, z1 + 0.05, lit(name + "_m", img, s)))

    # Top row: speaker, buttons, now playing.
    t("sp_spk", X[0], YT, X[0] + 64, YT + 64, orange)
    parts += dots("sp_g", X[0] + 6.8, YT + 6.8, 10, 10, 5.6, 1.3, z1, hole)
    t("sp_btns", X[1], YT, X[1] + 64, YT + 64, tile)
    parts.append(done(cy("sp_b0", X[1] + 18, YT + 32, 10.0, z1 - 0.2, z1 + 3, 64), orange, 0.6))
    parts.append(done(cy("sp_b1", X[1] + 46, YT + 32, 10.0, z1 - 0.2, z1 + 3, 64), cream, 0.6))
    screen("sp_now", X[2], YT, X[3] + 64, YT + 64, "rd_sp_now.png")
    # Middle row: title, the cassette, faders.
    t("sp_title_t", X[0], YM, X[0] + 64, YM + 76, tile)
    parts.append(quad("sp_title", X[0] + 2, YM + 8, X[0] + 62, YM + 68, z1 + 0.05, lit("sp_title_m", "rd_sp_title.png", 1.2)))
    t("sp_frame", X[1], YM, X[2] + 64, YM + 76, tile, [rr("sp_frame_c", CX - 2, CY - 2, CX + cs.W + 2, CY + cs.H + 2, z0 - 1, z1 + 1, 3)])
    parts.append(done(rr("sp_glass", CX - 2.5, CY - 2.5, CX + cs.W + 2.5, CY + cs.H + 2.5, T - 1.4, T - 0.4, 3), smoke))
    t("sp_fad", X[3], YM, X[3] + 64, YM + 76, tile)
    for i, fy in enumerate((0.3, 0.7, 0.45)):
        x = X[3] + 14 + i * 18
        parts.append(done(rr(f"sp_slot{i}", x - 1.2, YM + 8, x + 1.2, YM + 68, z1 - 0.3, z1 + 0.05, 1.0), hole))
        y = YM + 10 + fy * 54
        parts.append(done(rr(f"sp_cap{i}", x - 5, y - 3.5, x + 5, y + 3.5, z1, z1 + 4, 1.2), silver, 0.5))
    # Bottom row: pad, number, grey pad, up next.
    t("sp_pad", X[0], YB, X[0] + 64, YB + 64, pad)
    screen("sp_num", X[1], YB, X[1] + 64, YB + 64, "rd_sp_num.png", 1.0)
    t("sp_grey", X[2], YB, X[2] + 64, YB + 64, grey)
    screen("sp_next", X[3], YB, X[3] + 64, YB + 64, "rd_sp_next.png")
    for k in range(4):
        parts.append(done(cy(f"sp_led{k}", 6, 150 + k * 8, 1.1, T - 0.2, T + 0.4, 16), led))
    parts.append(tube("sp_cable0", [(40, H - 4, 6), (40, H + 26, 6), (30, H + 70, 3), (14, H + 120, 3)], 3.0, olive))
    parts.append(tube("sp_cable1", [(64, H - 4, 6), (64, H + 30, 6), (70, H + 80, 3), (92, H + 124, 3)], 2.6, tile))
    for i, (x, m) in enumerate(((40, orange), (64, mat("sp_blue", (0.1, 0.3, 0.9), rough=0.4)))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=5 * MM, depth=14 * MM, location=A(x, H + 6, 6), rotation=(math.pi / 2, 0, 0))
        c = bpy.context.active_object; c.name = f"sp_plug{i}"; parts.append(done(c, m, 0.6))
    rm.cassette_at(CX, CY, 4.3)
    return dict(T=T + 4, floor=(0.62, 0.62, 0.66), frame=(1.22, 18.0))


def salmon():
    """Your salmon panel (Colour studies, 3882278): a flat salmon plate on
    teal-grey, a black screen with a teal arc spectrum, black knobs in pairs
    down both sides and in a row at the foot, a black strip with two pink
    outlined squares; the cassette sits in the black screen above the arc."""
    W, H, T = 190.0, 270.0, 14.0
    rd.D.update(W=W, H=H)
    cs.build(0.35)
    salm = mat("sa_salmon", (0.8, 0.3, 0.22), rough=0.5, coat=0.15)
    ringm = mat("sa_ring", (0.5, 0.17, 0.12), rough=0.4)
    black = mat("sa_black", (0.02, 0.02, 0.022), rough=0.3, coat=0.6)
    knobm = mat("sa_knob", (0.03, 0.03, 0.032), rough=0.35, coat=0.3)
    smoke = mat("sa_smoke", (0.5, 0.5, 0.55), rough=0.03, transmission=1.0, ior=1.49)
    gold = mat("sa_gold", (0.85, 0.65, 0.35), metallic=1.0, rough=0.3)
    CX, CY = W / 2 - cs.W / 2, 176.0
    well = rr("sa_well", CX - 2, CY - 2, CX + cs.W + 2, CY + cs.H + 2, 4, T + 2, 3)
    parts = [body("sa_plate", 0, 0, W, H, 0, T, 6, salm, 1.2, [rr("sa_well2", CX - 2, CY - 2, CX + cs.W + 2, CY + cs.H + 2, 4, T + 2, 3)])]
    bez = rr("sa_bezel", 36, 104, 154, 250, T - 0.2, T + 0.8, 6); md.cut(bez, well)
    parts += [done(bez, black, 0.3), done(rr("sa_glass", CX - 2.5, CY - 2.5, CX + cs.W + 2.5, CY + cs.H + 2.5, T - 0.8, T + 0.2, 3), smoke)]
    parts.append(quad("sa_arc", 46, 112, 144, 169, T + 0.85, lit("sa_arc_m", "rd_sa_arc.png", 1.3)))
    parts.append(done(rr("sa_strip", 17, 76, 173, 98, T - 0.2, T + 0.8, 3), black, 0.3))
    parts.append(quad("sa_strip_s", 19, 78, 171, 97, T + 0.85, lit("sa_strip_m", "rd_sa_strip.png", 1.2)))
    parts.append(done(rr("sa_line", 18, 64, 172, 68, T - 0.2, T + 0.5, 1.5), black))

    def knob(name, x, y, r):
        parts.append(done(ring(name + "r", x, y, r + 0.8, r + 2.2, T - 0.2, T + 0.6, 96), ringm))
        parts.append(done(cy(name, x, y, r, T - 0.2, T + 7, 96), knobm, min(1.6, r * 0.2)))
        parts.append(done(rr(name + "m", x - 0.5, y + r * 0.35, x + 0.5, y + r * 0.9, T + 6.8, T + 7.2, 0.2), salm))

    for side, x in ((0, 22.0), (1, 168.0)):
        for i, (y, r) in enumerate(((236, 7.0), (204, 5.5), (148, 9.0))):
            knob(f"sa_k{side}{i}", x, y, r)
        knob(f"sa_kc{side}", x, 22, 9.0)
        parts.append(done(cy(f"sa_btn{side}", x, 46, 2.6, T - 0.2, T + 1.5, 32), knobm, 0.3))
    for i, x in enumerate((65.0, 95.0, 125.0)):
        knob(f"sa_kb{i}", x, 44, 8.5)
        parts.append(done(ring(f"sa_jack{i}", x, 18, 1.4, 2.4, T - 0.2, T + 0.8, 32), gold))
    for x in (40, 150):
        parts.append(done(rr(f"sa_post{x}", x - 4, H - 1, x + 4, H + 3, 5, 9, 1), gold))
    rm.cassette_at(CX, CY, 4.5)
    return dict(T=T + 7, floor=(0.3, 0.43, 0.44))


# ---------------------------------------------------------------- MiniDisc readers
def glow_block():
    """Your glowing ring in frosted acrylic (Lighting studies, eee349): a clear
    block on a dark plinth, the MiniDisc suspended inside, a ring of light
    under it in the album's colour diffusing through the frost; dark violet
    ground."""
    W, H, T = 150.0, 150.0, 46.0
    rd.D.update(W=W, H=H)
    md.build()
    acrylic = mat("gl_acrylic", (0.96, 0.95, 0.98), rough=0.12, transmission=1.0, ior=1.49)
    plinth = mat("gl_plinth", (0.02, 0.012, 0.03), rough=0.25, coat=0.6)
    halo = glow("gl_ring", (0.95, 0.3, 0.85), 5.0)
    MDA = ((W - md.W) / 2, (H - md.H) / 2)
    DCx, DCy = MDA[0] + md.DISC_C[0], MDA[1] + md.DISC_C[1]
    parts = [body("gl_plinth", -6, -6, W + 6, H + 6, 0, 4, 6, plinth, 0.6)]
    parts.append(body("gl_block", 0, 0, W, H, 4, T, 3, acrylic, 0.6))
    bpy.ops.mesh.primitive_torus_add(major_segments=192, minor_segments=24, major_radius=46 * MM, minor_radius=5 * MM, location=A(DCx, DCy, 13))
    tor = bpy.context.active_object; tor.name = "gl_halo"; bpy.ops.object.shade_smooth(); tor.data.materials.append(halo)
    md_at(*MDA, 27.0)
    return dict(T=T, floor=(0.05, 0.025, 0.08))


def orange():
    """Your orange block (Colour studies, efdd27): a soft orange cube, the
    blue cartridge standing out of a slot in its top edge, two big dials with
    bar grips (one upright, one across), a round grille, a pale square
    screen."""
    W, H, T = 150.0, 150.0, 40.0
    rd.D.update(W=W, H=H)
    md.build()
    org = mat("or_orange", (0.62, 0.11, 0.02), rough=0.5, coat=0.1)
    hole = mat("or_hole", (0.18, 0.04, 0.01), rough=0.6)
    pale = mat("or_pale", (0.82, 0.82, 0.83), rough=0.35, coat=0.3)
    zc = T / 2
    parts = [body("or_body", 0, 0, W, H, 0, T, 14, org, 2.0, [rr("or_slot", (W - md.W) / 2 - 1.5, H - 34, (W + md.W) / 2 + 1.5, H + 3, zc - 3.5, zc + 3.5, 1.5)])]
    for i, (x, y, vertical) in enumerate(((42, 104, True), (108, 104, False))):
        parts.append(done(cy(f"or_dial{i}", x, y, 30.0, T - 0.2, T + 6, 128), org, 2.0))
        g = rr(f"or_grip{i}", x - 6, y - 24, x + 6, y + 24, T + 5.8, T + 16, 6) if vertical else rr(f"or_grip{i}", x - 24, y - 6, x + 24, y + 6, T + 5.8, T + 16, 6)
        parts.append(done(g, org, 2.0))
    parts.append(done(cy("or_grille", 42, 40, 28.0, T - 0.2, T + 3, 128), org, 1.2))
    for i in range(14):
        for j in range(14):
            x, y = 42 - 23.4 + i * 3.6, 40 - 23.4 + j * 3.6
            if (x - 42) ** 2 + (y - 40) ** 2 < 24.5 ** 2:
                parts.append(md.finish(cy(f"or_h{i}_{j}", x, y, 1.05, T + 2.6, T + 3.05, 16), hole))
    parts.append(done(rr("or_screen_b", 84, 16, 132, 64, T - 0.2, T + 3, 7), pale, 1.0))
    parts.append(quad("or_screen", 88, 20, 128, 60, T + 3.05, lit("or_cover", "rd_cover_sq.png", 0.9)))
    md_at((W - md.W) / 2, H - 44, zc, shutter_open=False, shell=(0.06, 0.14, 0.85))
    return dict(T=T + 16, floor=(0.9, 0.9, 0.93), frame=(1.3, 8.0))


DESIGNS = {"bowl": bowl, "column": column, "sampler": sampler, "salmon": salmon, "glow": glow_block, "orange": orange}


if __name__ == "__main__":
    names = [a[2:] for a in ARGS if a.startswith("r=")] or list(DESIGNS)
    for name in names:
        md.PREVIEW = cs.md.PREVIEW = cdm.md.PREVIEW = rf.PREVIEW
        cfg = DESIGNS[name]()
        print(name, "body mm: %.0f x %.0f" % (rd.D["W"], rd.D["H"]), flush=True)
        rf.render(name, cfg)
