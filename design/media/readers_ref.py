# Readers from the owner's own images (owner direction, 7 October 2026: the
# references, not real products). Each design names the image it comes from
# and keeps that image's form, colour and ground; only the medium inside is
# measured. Kit: readers.py; media: cassette_model.py, cd_model.py.
#
#   blender -b --python design/media/readers_ref.py -- [preview] [r=octagon] ...

import importlib.util
import math
import os
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("rm", os.path.join(HERE, "readers_media.py"))
rm = importlib.util.module_from_spec(spec); spec.loader.exec_module(rm)
rd, cs, cdm, md = rm.rd, rm.cs, rm.cdm, rm.md
MM, TEX = md.MM, md.TEX
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "preview" in ARGS
OUT = os.path.join(md.ROOT, "design", "renders", "reader")
A, rr, cy, ring, quad, disc_quad, lit, body, done, tube = rd.A, rd.rr, rd.cy, rd.ring, rd.quad, rd.disc_quad, rd.lit, rd.body, rd.done, rd.tube
mat, dots = rm.mat, rm.dots


# ---------------------------------------------------------------- kit extras
def prism(name, pts, z0, z1):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bot = [bm.verts.new(A(x, y, z0)) for x, y in pts]; top = [bm.verts.new(A(x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    n = len(pts)
    for i in range(n):
        bm.faces.new([bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]])
    bm.to_mesh(me); bm.free()
    return md._link(bpy.data.objects.new(name, me))


def chamfered(x0, y0, x1, y1, c):
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def sector(name, cx, cyy, r0, r1, a0, a1, z0, z1, segs=40):
    pts = [(cx + r1 * math.cos(a0 + (a1 - a0) * i / segs), cyy + r1 * math.sin(a0 + (a1 - a0) * i / segs)) for i in range(segs + 1)]
    pts += [(cx + r0 * math.cos(a1 - (a1 - a0) * i / segs), cyy + r0 * math.sin(a1 - (a1 - a0) * i / segs)) for i in range(segs + 1)]
    return prism(name, pts, z0, z1)


def glow(name, rgb, strength=4.0):
    m = mat(name, rgb, rough=0.4)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = strength
    return m


def gradient(name, c0, c1, x0, x1, rough=0.25, coat=1.0):
    """A colour that runs across the body from x0 to x1 (reader mm)."""
    m = mat(name, c0, rough=rough, coat=coat)
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sx.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = A(x0, 0).x; mr.inputs["From Max"].default_value = A(x1, 0).x
    nt.links.new(sx.outputs["X"], mr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs["A"].default_value = (*c0, 1); mx.inputs["B"].default_value = (*c1, 1)
    nt.links.new(mr.outputs["Result"], mx.inputs["Factor"]); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    return m


def screws(prefix, pts, z, m, r=1.8):
    out = []
    for i, (x, y) in enumerate(pts):
        s = cy(f"{prefix}{i}", x, y, r, z - 0.2, z + 0.5, 32)
        md.cut(s, rr(f"{prefix}x{i}", x - r * 0.75, y - 0.2, x + r * 0.75, y + 0.2, z + 0.2, z + 1, 0.05))
        out.append(md.finish(s, m))
    return out


# ---------------------------------------------------------------- CD readers
def octagon():
    """Your white-and-violet octagonal player (Object studies, 912b99): a
    chamfered white plate over a violet base, a round window with the disc
    and coloured arcs of light round it, a 01 plate, screws on the chamfers."""
    W, H, T = 204.0, 176.0, 24.0
    rd.D.update(W=W, H=H)
    cdm.build()
    white = mat("oc_white", (0.86, 0.85, 0.82), rough=0.42, coat=0.2)
    violet = gradient("oc_violet", (0.16, 0.06, 0.62), (0.62, 0.52, 0.92), -10, W, rough=0.3, coat=0.6)
    chrome = mat("oc_chrome", (0.88, 0.88, 0.9), metallic=1.0, rough=0.12)
    dark = mat("oc_dark", (0.03, 0.03, 0.035), rough=0.45)
    copper = mat("oc_copper", (0.55, 0.18, 0.08), metallic=0.6, rough=0.4)
    DC = (118.0, 88.0)
    # The violet lower body steps out past the white plate, as in the image.
    base = prism("oc_base", chamfered(-8, -12, W + 2, H - 6, 38), 0, 13); md.bevel(base, 1.2, 3)
    parts = [md.finish(base, violet)]
    plate = prism("oc_plate", chamfered(0, 4, W - 4, H, 32), 12, T)
    md.cut(plate, cy("oc_win", *DC, 66.0, 10, T + 1, 192))
    md.cut(plate, rr("oc_slot", 18, 66, 28, 116, T - 2, T + 1, 5))
    md.bevel(plate, 1.4, 4)
    parts.append(md.finish(plate, white))
    parts.append(done(ring("oc_bezel", *DC, 66.0, 70.0, T - 0.4, T + 2.4, 192), white, 0.6))
    parts.append(done(cy("oc_floor", *DC, 66.0, 12.0, 13.0, 192), dark))
    # Arcs of light round the disc: one per track, the current one bright.
    lens = [262, 247, 231, 198, 305, 214, 276, 189, 341, 258, 233, 294]
    tot, acc = sum(lens), 0
    cols = [(0.25, 0.45, 1.0), (1.0, 0.82, 0.2), (0.4, 0.95, 0.4)]
    for i, l in enumerate(lens):
        a0 = math.pi / 2 - 2 * math.pi * 0.9 * acc / tot; a1 = math.pi / 2 - 2 * math.pi * 0.9 * (acc + l) / tot + 0.03
        acc += l
        m = glow(f"oc_arc{i}", cols[i % 3], 6.0 if i == 2 else 1.2)
        parts.append(sector(f"oc_arc{i}", *DC, 62.5, 65.5, a1, a0, 13.0, 14.0))
        parts[-1].data.materials.append(m)
    parts.append(done(cy("oc_spindle", *DC, 7.2, 13.0, 15.8, 64), chrome, 0.3))
    parts.append(done(cy("oc_clamp", *DC, 15.0, 15.8 + 1.2, 21.0, 96), chrome, 0.8))
    plate01 = rr("oc_01", 26, 22, 48, 36, T - 0.2, T + 1.6, 4); parts.append(done(plate01, dark, 0.4))
    t = md.text("oc_01t", "01", 0, 0, 0, 9.0, 0.6, "CENTER"); t.location = A(37, 25.6, T + 1.4)
    parts.append(md.finish(t, white))
    parts.append(done(cy("oc_knob", 186, 34, 7.5, T - 0.2, T + 6, 64), chrome, 0.6))
    parts.append(done(rr("oc_heat", W - 70, -2.5, W - 14, 1.5, 3, 9, 1.0), copper, 0.4))
    parts += screws("oc_scr", [(36, 14), (W - 40, 14), (10, 40), (W - 10, 40), (10, H - 36), (W - 10, H - 36), (36, H - 8), (W - 40, H - 8)], T, chrome)
    rm.cd_at(*DC, 15.8)
    return dict(T=T + 6, floor=(0.5, 0.36, 0.08))


def pocket():
    """Your saffron disc player with the red module (Object studies, a63770):
    a saffron tray body, the disc on a dark platter, an exposed green board;
    a red module with a green dot-matrix spectrum, a speaker, a big green
    knurled knob and small orange buttons."""
    W, H, T = 236.0, 148.0, 16.0
    rd.D.update(W=W, H=H)
    cdm.build()
    saffron = mat("pk_saffron", (0.92, 0.5, 0.06), rough=0.35, coat=0.4)
    tray = mat("pk_tray", (0.08, 0.085, 0.09), metallic=0.5, rough=0.45)
    red = mat("pk_red", (0.62, 0.06, 0.05), rough=0.35, coat=0.5)
    green = mat("pk_green", (0.08, 0.5, 0.15), rough=0.35, coat=0.4)
    board = mat("pk_board", (0.05, 0.25, 0.12), rough=0.5)
    chip = mat("pk_chip", (0.02, 0.02, 0.025), rough=0.4)
    orange = mat("pk_orange", (1.0, 0.45, 0.08), rough=0.35)
    gold = mat("pk_gold", (0.9, 0.7, 0.3), metallic=1.0, rough=0.25)
    tag = mat("pk_tag", (0.92, 0.92, 0.9), rough=0.5)
    DC = (150.0, 74.0)
    b = body("pk_body", 0, 0, W, H, 0, T, 10, saffron, 1.2, [rr("pk_trayc", 78, 8, W - 8, H - 8, 9.0, T + 1, 6)])
    parts = [b, done(rr("pk_trayf", 78, 8, W - 8, H - 8, 8.8, 9.1, 6), tray)]
    plat = cy("pk_platter", *DC, 64.0, 9.0, 11.0, 256); md.bevel(plat, 0.6, 3); parts.append(md.finish(plat, tray))
    parts.append(done(cy("pk_hub", *DC, 7.2, 11.0, 13.8, 64), gold, 0.3))
    # The board, exposed in the corner.
    parts.append(done(rr("pk_board", W - 40, H - 40, W - 12, H - 12, 9.0, 10.0, 1.0), board))
    for i, (x, y, w, h) in enumerate(((W - 36, H - 22, 8, 6), (W - 25, H - 34, 10, 10), (W - 34, H - 34, 6, 4))):
        parts.append(done(rr(f"pk_chip{i}", x, y, x + w, y + h, 10.0, 11.5, 0.3), chip))
    # The red module, taller, on the left.
    mod = body("pk_mod", -4, -2, 78, H + 2, 0, T + 8, 9, red, 1.2, [rr("pk_scr_c", 6, H - 50, 52, H - 12, T + 6.8, T + 9, 2)])
    parts += [mod, quad("pk_screen", 6.3, H - 49.7, 51.7, H - 12.3, T + 6.9, lit("pk_spec", "rd_green_spec.png", 1.3))]
    parts += dots("pk_spk", 56, H - 46, 4, 8, 4.0, 1.0, T + 8, chip)
    parts.append(done(rr("pk_tag", 58, H - 9, 76, H - 3, T + 7.8, T + 8.4, 1.0), tag))
    knob = cy("pk_knob", 34, 48, 16.0, T + 7.8, T + 22, 128)
    for k in range(36):
        a = 2 * math.pi * k / 36
        md.cut(knob, cy(f"pk_kn{k}", 34 + 16.4 * math.cos(a), 48 + 16.4 * math.sin(a), 1.0, T + 9, T + 23, 12))   # knurling
    parts.append(done(knob, green, 0.6))
    parts.append(done(cy("pk_kcap", 34, 48, 9.0, T + 22, T + 23.2, 96), green, 0.4))
    for i, (x, y) in enumerate(((60, 30), (62, 46), (60, 62))):
        parts.append(done(cy(f"pk_btn{i}", x, y, 4.0, T + 7.8, T + 11, 48), orange, 0.4))
    parts.append(done(rr("pk_stripe", 78.5, 4, W - 4, 6, T - 0.2, T + 0.3, 0.5), orange))
    rm.cd_at(*DC, 11.0)
    return dict(T=T + 23, floor=(0.62, 0.62, 0.64))


def dshape():
    """Your D-shaped reader (Motion studies recording): a graphite D, the disc
    exposed round a big slotted clamp, ribbed grip arcs on the curve, a tall
    track-list screen down the straight side."""
    W, H, T = 210.0, 176.0, 18.0
    rd.D.update(W=W, H=H)
    cdm.build()
    graphite = mat("ds_body", (0.035, 0.035, 0.04), metallic=0.5, rough=0.42)
    satin = mat("ds_satin", (0.07, 0.07, 0.075), metallic=0.7, rough=0.3)
    DC, R = (122.0, 88.0), 88.0
    pts = [(0, 0), (DC[0], 0)] + [(DC[0] + R * math.cos(-math.pi / 2 + math.pi * i / 64), DC[1] + R * math.sin(-math.pi / 2 + math.pi * i / 64)) for i in range(65)] + [(DC[0], H), (0, H)]
    bodyd = prism("ds_body", pts, 0, T)
    md.cut(bodyd, cy("ds_bed", *DC, 63.0, 12, T + 1, 192))
    md.cut(bodyd, rr("ds_scr_c", 14, 24, 58, 152, T - 1.2, T + 1, 4))
    md.bevel(bodyd, 1.5, 4)
    parts = [md.finish(bodyd, graphite), done(cy("ds_bedf", *DC, 63.0, 11.8, 12.1, 192), satin)]
    parts.append(quad("ds_screen", 14.5, 24.5, 57.5, 151.5, T - 1.1, lit("ds_list", "rd_tracklist.png", 1.1)))
    # Grip arcs: raised, ribbed bands on the curve.
    for g, (a0, a1) in enumerate(((-1.25, -0.45), (-0.3, 0.3), (0.45, 1.25))):
        s = sector(f"ds_grip{g}", *DC, R - 9, R + 3, a0, a1, 2, T + 4)
        for k in range(int((a1 - a0) / 0.035)):
            a = a0 + 0.02 + k * 0.035
            md.cut(s, sector(f"ds_rib{g}_{k}", *DC, R - 9.5, R + 3.5, a, a + 0.012, T + 2.6, T + 5, 2))
        md.bevel(s, 0.6, 2)
        parts.append(md.finish(s, satin))
    # The clamp: a big puck with a screwdriver slot.
    clamp = cy("ds_clamp", *DC, 22.0, 15.2, T + 10, 128)
    md.cut(clamp, rr("ds_slot", DC[0] - 14, DC[1] - 1.6, DC[0] + 14, DC[1] + 1.6, T + 7.5, T + 11, 0.8))
    md.cut(clamp, ring("ds_groove", *DC, 17.0, 18.0, T + 9.2, T + 11, 128))
    md.bevel(clamp, 1.2, 4)
    parts.append(md.finish(clamp, satin))
    parts.append(done(cy("ds_spindle", *DC, 7.2, 12, 15.2, 64), satin, 0.3))
    for x in (20, 36):
        parts.append(done(rr(f"ds_btn{x}", x, 158, x + 12, 166, T - 0.2, T + 2, 2), satin, 0.4))
    for k in range(10):
        parts.append(done(rr(f"ds_vent{k}", 3, 30 + k * 12, 8, 38 + k * 12, T - 0.2, T + 0.8, 1.0), satin))
    rm.cd_at(*DC, 12.6)
    return dict(T=T + 10, floor=(0.015, 0.015, 0.016))


# ---------------------------------------------------------------- cassette readers
def gradient_slab():
    """Your pink-to-lavender cassette player (Object studies, d79c39): a glossy
    gradient slab, a perforated speaker field, the cassette behind violet
    glass, white piano keys with a red one, earbuds on their cable."""
    W, H, T = 214.0, 134.0, 22.0
    rd.D.update(W=W, H=H)
    cs.build(0.35)
    grad = gradient("gr_body", (0.72, 0.06, 0.32), (0.16, 0.18, 0.82), 0, W, rough=0.22, coat=0.6)
    white = mat("gr_white", (0.93, 0.92, 0.9), rough=0.3, coat=0.5)
    red = mat("gr_red", (0.9, 0.08, 0.1), rough=0.3, coat=0.5)
    violet = mat("gr_glass", (0.62, 0.5, 0.95), rough=0.03, transmission=1.0, ior=1.49)
    hole = mat("gr_hole", (0.25, 0.08, 0.2), rough=0.6)
    silver = mat("gr_silver", (0.85, 0.85, 0.88), metallic=1.0, rough=0.2)
    CX, CY = 104.0, 62.0
    b = body("gr_body", 0, 0, W, H, 0, T, 8, grad, 1.4, [rr("gr_well", CX - 3, CY - 3, CX + cs.W + 3, CY + cs.H + 3, 6, T + 1, 3),
                                                     rr("gr_keys_c", 26, 8, 150, 44, T - 4, T + 1, 3)])
    parts = [b, done(rr("gr_glass", CX - 3, CY - 3, CX + cs.W + 3, CY + cs.H + 3, T - 1.6, T - 0.4, 3), violet)]
    parts += dots("gr_spk", 12, 72, 21, 13, 4.0, 1.1, T, hole)
    for i in range(6):
        x0 = 28 + i * 20.4
        parts.append(done(rr(f"gr_key{i}", x0, 10, x0 + 18.6, 42, T - 4, T + 1.5, 1.6), red if i == 5 else white, 0.5))
    parts.append(done(cy("gr_knob", 170, 30, 10.0, T - 0.2, T + 6, 96), silver, 0.6))
    # The earbud cable out of the left side, the buds on the floor.
    parts.append(tube("gr_cable", [(0, 22, 8), (-30, 18, 1), (-60, -10, 1), (-52, -40, 1), (-20, -48, 1)], 0.9, white))
    parts.append(tube("gr_cable2", [(-52, -40, 1), (-80, -52, 1)], 0.9, white))
    for i, (x, y) in enumerate(((-20, -48), (-80, -52))):
        bud = cy(f"gr_bud{i}", x, y, 7.0, 0, 9, 48); md.bevel(bud, 3.0, 4); parts.append(md.finish(bud, white))
    rm.cassette_at(CX, CY, 6.2)
    return dict(T=T + 6, floor=(0.06, 0.14, 0.32), frame=(1.5, -10.0))


def recorder():
    """Your charcoal-and-orange recorder (Object studies, e3585b): a tall
    charcoal body, a big perforated grille, the cassette in a framed window,
    an orange band of cream keys, a thumbwheel on the side."""
    W, H, T = 172.0, 214.0, 30.0
    rd.D.update(W=W, H=H)
    cs.build(0.35)
    char = mat("rc_char", (0.05, 0.08, 0.08), metallic=0.2, rough=0.5)
    teal = mat("rc_teal", (0.08, 0.2, 0.2), rough=0.4, coat=0.3)
    orange = mat("rc_orange", (0.95, 0.36, 0.06), rough=0.38, coat=0.3)
    cream = mat("rc_cream", (0.9, 0.85, 0.72), rough=0.4)
    black = mat("rc_black", (0.01, 0.01, 0.012), rough=0.6)
    glass = mat("rc_glass", (0.85, 0.9, 0.9), rough=0.03, transmission=1.0, ior=1.49)
    CX, CY = 36.0, 76.0
    b = body("rc_body", 0, 60, W, H, 0, T, 8, char, 1.4, [rr("rc_well", CX - 3, CY - 3, CX + cs.W + 3, CY + cs.H + 3, 8, T + 1, 3)])
    parts = [b]
    frame = rr("rc_frame", CX - 7, CY - 7, CX + cs.W + 7, CY + cs.H + 7, T - 0.2, T + 2, 4)
    md.cut(frame, rr("rc_frame_in", CX - 2, CY - 2, CX + cs.W + 2, CY + cs.H + 2, T - 1, T + 3, 3))
    parts += [done(frame, teal, 0.5), done(rr("rc_glass", CX - 2.5, CY - 2.5, CX + cs.W + 2.5, CY + cs.H + 2.5, T - 1.6, T - 0.6, 3), glass)]
    g = rr("rc_grille", 18, 152, W - 18, H - 12, T - 0.2, T + 1.5, 4); parts.append(done(g, black, 0.4))
    parts += dots("rc_g", 23, 157, 32, 11, 4.0, 1.25, T + 1.5, char)
    band = body("rc_band", 0, 0, W, 64, 0, T - 6, 8, orange, 1.4)
    parts.append(band)
    for i in range(6):
        x0 = 22 + i * 21.6
        parts.append(done(rr(f"rc_key{i}", x0, 10, x0 + 19.4, 46, T - 6.2, T - 1.5, 1.6), cream, 0.5))
    parts.append(done(rr("rc_label", 22, 50, 120, 58, T - 6.2, T - 5.6, 1.0), black))
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=12 * MM, depth=6 * MM, location=A(W + 2, 112, T / 2), rotation=(0, math.pi / 2, 0))
    wh = bpy.context.active_object; wh.name = "rc_wheel"
    parts.append(done(wh, teal, 0.6))
    rm.cassette_at(CX, CY, 8.2)
    return dict(T=T + 2, floor=(0.72, 0.28, 0.06))


def silver():
    """Your silver sci-fi recorder (Object studies, 81dcb1): a silver plate
    over a black base, a round porthole over one hub and a pill window over
    the other, black knobs with red sweeps, a dot grille, a red cross button,
    toggles on the side."""
    W, H, T = 156.0, 196.0, 24.0
    rd.D.update(W=W, H=H)
    cs.build(0.35)
    silv = md.brushed(mat("sv_silver", (0.82, 0.83, 0.84), metallic=1.0, rough=0.24, aniso=0.5), strength=0.12)
    black = mat("sv_black", (0.02, 0.02, 0.022), metallic=0.4, rough=0.4)
    red = mat("sv_red", (0.9, 0.08, 0.06), rough=0.35, coat=0.4)
    glass = mat("sv_glass", (0.92, 0.95, 0.94), rough=0.02, transmission=1.0, ior=1.5)
    green = glow("sv_green", (0.3, 1.0, 0.45), 2.0)
    CX, CY = 28.0, 96.0
    hubL = (CX + cs.HUBS[0][0], CY + cs.HUBS[0][1]); hubR = (CX + cs.HUBS[1][0], CY + cs.HUBS[1][1])
    base = body("sv_base", -3, -3, W + 3, H + 3, 0, 9, 10, black, 1.0, [rr("sv_bay", CX - 2, CY - 2, CX + cs.W + 2, CY + cs.H + 2, 3, 10, 2)])
    plate = body("sv_plate", 0, 0, W, H, 9, T, 8, silv, 1.0, [cy("sv_port", *hubL, 24.0, 8, T + 1, 128), rr("sv_pill", hubR[0] - 13, hubR[1] - 30, hubR[0] + 13, hubR[1] + 30, 8, T + 1, 13)])
    parts = [base, plate]
    parts.append(done(ring("sv_port_r", *hubL, 24.0, 27.0, T - 0.2, T + 1.2, 128), black, 0.4))
    parts.append(done(cy("sv_port_g", *hubL, 24.2, T - 1.5, T - 0.5, 128), glass))
    pill = rr("sv_pill_r", hubR[0] - 15, hubR[1] - 32, hubR[0] + 15, hubR[1] + 32, T - 0.2, T + 1.2, 15)
    md.cut(pill, rr("sv_pill_ri", hubR[0] - 13, hubR[1] - 30, hubR[0] + 13, hubR[1] + 30, T - 1, T + 2, 13))
    parts += [done(pill, black, 0.4), done(rr("sv_pill_g", hubR[0] - 13.2, hubR[1] - 30.2, hubR[0] + 13.2, hubR[1] + 30.2, T - 1.5, T - 0.5, 13), glass)]
    parts.append(done(rr("sv_wave", hubR[0] - 2, hubR[1] - 26, hubR[0] + 2, hubR[1] - 14, T - 0.5, T + 0.2, 1.0), green))
    for i, x in enumerate((36, 76)):
        parts.append(done(cy(f"sv_knob{i}", x, 42, 14.0, T - 0.2, T + 9, 96), black, 0.8))
        parts.append(done(rr(f"sv_sweep{i}", x - 1.2, 42, x + 1.2, 54, T + 8.8, T + 9.4, 0.5), red))
    g = cy("sv_grille", 124, 42, 16.0, T - 1.0, T + 0.1, 96); parts.append(md.finish(g, black))
    for i in range(7):
        for j in range(7):
            x, y = 112 + i * 4, 30 + j * 4
            if (x - 124) ** 2 + (y - 42) ** 2 < 14 ** 2:
                parts.append(md.finish(cy(f"sv_g{i}{j}", x, y, 1.1, T, T + 0.3, 16), silv))
    parts.append(done(cy("sv_cross", 26, H - 22, 7.5, T - 0.2, T + 3, 64), black, 0.5))
    parts.append(done(rr("sv_cross_h", 21, H - 23.2, 31, H - 20.8, T + 2.8, T + 3.4, 0.4), red))
    parts.append(done(rr("sv_cross_v", 24.8, H - 27, 27.2, H - 17, T + 2.8, T + 3.4, 0.4), red))
    parts.append(done(rr("sv_cap", 44, H - 26, 62, H - 18, T - 0.2, T + 2.5, 4), black, 0.4))
    for k in range(4):
        parts.append(done(rr(f"sv_tog{k}", W, 100 + k * 18, W + 6, 110 + k * 18, 11, 20, 1.5), black, 0.4))
    rm.cassette_at(CX, CY, 3.2)
    return dict(T=T + 9, floor=(0.4, 0.4, 0.41))


DESIGNS = {"octagon": octagon, "pocket": pocket, "dshape": dshape, "gradient": gradient_slab, "recorder": recorder, "silver": silver}


def render(name, cfg):
    md.studio()
    # The studio is sized for a MiniDisc; scale the rig with the reader so
    # big readers (turntables) keep the same light and never see a lamp.
    s = max(1.0, max(rd.D["W"], rd.D["H"]) * cfg.get("frame", (1.16, 0.0))[0] / 1.16 / 200.0)
    for l in (o for o in bpy.data.objects if o.type == "LIGHT"):
        l.location *= s; l.data.size *= s; l.data.energy *= s * s
    f = bpy.data.objects["studio_floor"]; f.location.z = -0.0002; f.scale = (2 * s, 2 * s, 1)
    next(n for n in f.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*cfg["floor"], 1)
    sc = bpy.context.scene
    W, H, T = rd.D["W"], rd.D["H"], cfg["T"]
    big = max(W, H)
    scale, dy = cfg.get("frame", (1.16, 0.0))
    top = md.camera("cam_top", (0, dy * MM, 0.6), (0, dy * MM, 0), ortho=big * scale * MM)
    k = big / 130.0
    hero = md.camera("cam_hero", (0.16 * k, -0.24 * k, 0.22 * k), (0.0, 0.004 * k, T * 0.4 * MM), lens=70, fstop=8)
    res_top = (1800, int(1800 * H / W)) if W >= H else (int(1800 * W / H), 1800)
    os.makedirs(OUT, exist_ok=True)
    for shot, cam, res in (("top", top, res_top), ("hero", hero, (2400, 1600))):
        sc.camera = cam
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 40 if PREVIEW else 100
        sc.cycles.samples = 32 if PREVIEW else 160
        sc.render.filepath = os.path.join(OUT, f"reader_{name}_{shot}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", name, shot, flush=True)


if __name__ == "__main__":
    names = [a[2:] for a in ARGS if a.startswith("r=")] or list(DESIGNS)
    for name in names:
        md.PREVIEW = cs.md.PREVIEW = cdm.md.PREVIEW = PREVIEW
        cfg = DESIGNS[name]()
        print(name, "body mm: %.0f x %.0f" % (rd.D["W"], rd.D["H"]), flush=True)
        render(name, cfg)
