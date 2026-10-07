# Reader blockouts, MiniDisc and Turntable revisited as hybrids (owner,
# 7 October 2026: cross any references, not only those about the medium:
# forms, materials, lighting, devices and mechanisms combined freely, for
# readers that are beautiful, clever, authentic and full-featured). Each
# docstring names the sources it crosses. The media are measured (the
# MiniDisc model; a 12-inch record on the instrument's turned profile).
#
#   blender -b --python design/media/readers_ref3.py -- [preview] [r=tiles] ...

import importlib.util
import math
import os

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("r2", os.path.join(HERE, "readers_ref2.py"))
r2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r2)
rf, rm, rd, md = r2.rf, r2.rm, r2.rd, r2.md
MM, TEX = md.MM, md.TEX
A, rr, cy, ring, quad, disc_quad, lit, body, done, tube = rd.A, rd.rr, rd.cy, rd.ring, rd.quad, rd.disc_quad, rd.lit, rd.body, rd.done, rd.tube
mat, dots, glow, speckled, sphere, md_at, principled = rm.mat, rm.dots, rf.glow, r2.speckled, r2.sphere, r2.md_at, r2.principled
ARGS = rf.ARGS


# ---------------------------------------------------------------- kit extras
def groove(name, x0, y0, x1, y1, z):
    """A hairline split between tiles, cut into a top face at z."""
    return rr(name, x0, y0, x1, y1, z - 0.6, z + 1, 0.3)


def tex(name, image, rough=0.5):
    return md.mat(name, (1, 1, 1), rough=rough, image=os.path.join(TEX, image))


def hcyl(name, x, y, z, r, length, ang, m, segs=64):
    """A cylinder lying along direction ang (radians, in plan)."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r * MM, depth=length * MM, location=A(x, y, z), rotation=(0, math.pi / 2, ang))
    o = bpy.context.active_object; o.name = name
    return done(o, m, min(1.0, r * 0.2))


def box(name, x, y, z, sx, sy, sz, ang, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=A(x, y, z), rotation=(0, 0, ang))
    o = bpy.context.active_object; o.name = name; o.scale = (sx * MM, sy * MM, sz * MM)
    return done(o, m, 0.4)


# ---------------------------------------------------------------- the record
# The 12-inch profile from design/instrument_model.py (radius, height) in mm.
RECORD_PROFILE = [(3.6, 0.0), (3.6, 1.9), (49.0, 1.9), (51.0, 1.75), (55.0, 1.5), (60.0, 1.42), (146.0, 1.40),
                  (147.6, 1.62), (149.4, 1.95), (150.4, 1.85), (151.0, 1.4), (151.0, 0.0)]
GROOVE = (60.0, 146.0)


def vinyl_mat(name, rgb=(0.008, 0.008, 0.008), clear=False):
    """Vinyl with its grooves as fine rings in the normal (0.35 mm pitch)."""
    m = mat(name, rgb, rough=0.26 if not clear else 0.12, coat=0.3, transmission=0.8 if clear else 0.0, ior=1.5)
    nt = m.node_tree; b = principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "RINGS"; wv.rings_direction = "SPHERICAL"; wv.inputs["Scale"].default_value = 900.0
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.00004
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def record(name, x, y, z, m, steps=384):
    bm = bmesh.new()
    vs = [bm.verts.new((r * MM, 0.0, h * MM)) for r, h in RECORD_PROFILE]
    for a, b in zip(vs, vs[1:]):
        bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=steps, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = md._link(bpy.data.objects.new(name, me)); o.location = A(x, y, z); o.data.materials.append(m)
    lab = disc_quad(name + "_label", x, y, 50.0, z + 1.93, tex(name + "_lm", "rd_tt_label.png", 0.55))
    return [o, lab]


def arm_to(p, c, L, r):
    """Where an arm of length L from pivot p meets radius r about centre c
    (the frontmost of the two answers)."""
    dx, dy = c[0] - p[0], c[1] - p[1]; d = math.hypot(dx, dy)
    a = (L * L - r * r + d * d) / (2 * d); h = math.sqrt(max(0.0, L * L - a * a))
    mx, my = p[0] + a * dx / d, p[1] + a * dy / d
    pts = [(mx - h * dy / d, my + h * dx / d), (mx + h * dy / d, my - h * dx / d)]
    return min(pts, key=lambda q: q[1])


def tonearm(prefix, p, c, L, r, zrec, m_arm, m_base, m_head, base_r=15.0):
    """A pivoted arm with its stylus on the groove at radius r."""
    s = arm_to(p, c, L, r); ang = math.atan2(s[1] - p[1], s[0] - p[0])
    za = zrec + 14
    parts = [done(cy(prefix + "_base", *p, base_r, zrec - 6, zrec + 2, 96), m_base, 1.0),
             done(cy(prefix + "_post", *p, 6.0, zrec + 2, za + 4, 48), m_arm, 0.6)]
    bend = (s[0] - 22 * math.cos(ang), s[1] - 22 * math.sin(ang))
    parts.append(tube(prefix + "_tube", [(p[0], p[1], za), (bend[0], bend[1], za), (s[0], s[1], zrec + 7)], 3.0, m_arm))
    parts.append(box(prefix + "_head", s[0], s[1], zrec + 5.5, 22, 13, 4, ang, m_head))
    parts.append(hcyl(prefix + "_cw", p[0] - 34 * math.cos(ang), p[1] - 34 * math.sin(ang), za, 10.0, 24, ang, m_base))
    return parts


# ---------------------------------------------------------------- MiniDisc readers
def tiles():
    """Hybrid. Form: your three hinged panels (Object studies, 6a4427), red,
    blue and green slabs fanned in a chain. Material: the blue slab in tinted
    translucent acrylic (your tinted-glass card) over a steel chassis (your
    clear-shell players), so the cartridge reads through it. Screen: the kept
    pill dot matrix on the red slab; a speaker dish, green rings and a pill."""
    W, H = 228.0, 296.0
    rd.D.update(W=W, H=H)
    md.build()
    red = mat("ti_red", (0.62, 0.07, 0.06), rough=0.45, coat=0.2)
    blue = mat("ti_blue", (0.04, 0.12, 0.42), rough=0.45, coat=0.2)
    tinted = mat("ti_tinted", (0.35, 0.55, 1.0), rough=0.06, transmission=1.0, ior=1.49)
    steel = mat("ti_steel", (0.72, 0.73, 0.75), metallic=1.0, rough=0.3)
    green = mat("ti_green", (0.06, 0.3, 0.14), rough=0.45, coat=0.2)
    dark = mat("ti_dark", (0.01, 0.01, 0.012), rough=0.15, coat=1.0)
    glass = mat("ti_glass", (0.95, 0.96, 0.97), rough=0.02, transmission=1.0, ior=1.5)
    mint = glow("ti_mint", (0.5, 1.0, 0.6), 2.0)
    parts = []
    # Red, top left.
    x0, y0, z0, z1 = 0.0, 160.0, 0.0, 12.0
    cuts = [groove("ti_rg0", x0, y0 + 70, x0 + 100, y0 + 70.8, z1), groove("ti_rg1", x0 + 50, y0, x0 + 50.8, y0 + 70, z1),
            cy("ti_lens_c", x0 + 18, y0 + 118, 9.0, z1 - 2, z1 + 1, 64)]
    parts.append(body("ti_red", x0, y0, x0 + 100, y0 + 136, z0, z1, 8, red, 0.8, cuts))
    parts.append(done(cy("ti_lens", x0 + 18, y0 + 118, 8.6, z1 - 2, z1 - 0.6, 64), dark))
    parts.append(done(ring("ti_lens_r", x0 + 18, y0 + 118, 9.0, 11.0, z1 - 0.2, z1 + 0.8, 64), dark))
    parts += dots("ti_rgr", x0 + 58, y0 + 8, 9, 13, 4.2, 0.8, z1, dark)
    parts.append(done(rr("ti_pill_b", x0 + 5, y0 + 30, x0 + 46, y0 + 42, z1 - 0.2, z1 + 0.6, 6), dark))
    parts.append(quad("ti_pill_s", x0 + 6, y0 + 31, x0 + 45, y0 + 41, z1 + 0.65, lit("ti_pill_m", "rd_pill_dots.png", 1.3)))
    # Blue, overlapping red's corner.
    x0, y0, z0, z1 = 64.0, 84.0, 10.0, 22.0
    MDA = (x0 + 14, y0 + 62)
    parts.append(done(rr("ti_chassis", x0 + 6, y0 + 6, x0 + 94, y0 + 130, z0 + 0.6, z0 + 3.4, 4), steel, 0.4))
    parts.append(body("ti_blue", x0, y0, x0 + 100, y0 + 136, z0, z1, 8, tinted, 0.8,
                      [rr("ti_bay", MDA[0] - 2, MDA[1] - 2, MDA[0] + 74, MDA[1] + 70, z0 + 4, z1 + 1, 3),
                       groove("ti_bg0", x0, y0 + 56, x0 + 100, y0 + 56.8, z1), cy("ti_dish_c", x0 + 66, y0 + 28, 20.0, z1 - 3, z1 + 1, 96)]))
    parts.append(done(rr("ti_glass", MDA[0] - 2.4, MDA[1] - 2.4, MDA[0] + 74.4, MDA[1] + 70.4, z1 - 1.6, z1 - 0.6, 3), glass))
    d = sphere("ti_dish", x0 + 66, y0 + 28, z1 - 22, 22.0, blue)
    parts.append(d)
    for i, x in enumerate((x0 + 18, x0 + 34)):
        parts.append(done(cy(f"ti_bb{i}", x, y0 + 28, 5.0, z1 - 0.2, z1 + 2.2, 48), blue, 0.5))
    # Green, bottom right.
    x0, y0, z0, z1 = 128.0, 8.0, 20.0, 32.0
    parts.append(body("ti_green", x0, y0, x0 + 100, y0 + 136, z0, z1, 8, green, 0.8,
                      [groove("ti_gg0", x0 + 52, y0, x0 + 52.8, y0 + 136, z1), groove("ti_gg1", x0, y0 + 72, x0 + 100, y0 + 72.8, z1)]))
    for i, (x, y) in enumerate(((x0 + 16, y0 + 118), (x0 + 36, y0 + 118), (x0 + 16, y0 + 96), (x0 + 36, y0 + 96))):
        parts.append(done(ring(f"ti_ring{i}", x, y, 6.0, 7.4, z1 - 0.2, z1 + 0.4, 64), mint))
    parts.append(done(rr("ti_pill", x0 + 66, y0 + 18, x0 + 84, y0 + 58, z1 - 0.2, z1 + 2.5, 9), green, 0.6))
    parts.append(done(cy("ti_gbtn", x0 + 75, y0 + 100, 12.0, z1 - 0.2, z1 + 3, 96), green, 0.8))
    md_at(*MDA, z0 + 4 + 2.6)
    return dict(T=32.0, floor=(0.9, 0.9, 0.9))


def tm():
    """Hybrid. Form and colour: your blue TM-4 panel (Object studies, 5700450),
    one blue throughout, down to a blue-tinted cartridge. Light: the keys in
    frosted blue acrylic lit from inside (your acrylic-glow card). A knob
    beside a dot-matrix level, the cartridge under glass, a fader, a knob and
    a ring at the foot."""
    W, H, T = 112.0, 270.0, 14.0
    rd.D.update(W=W, H=H)
    md.build()
    blue = mat("tm_blue", (0.02, 0.17, 0.72), rough=0.4, coat=0.3)
    ink = mat("tm_ink", (0.01, 0.06, 0.3), rough=0.5)
    red = mat("tm_red", (0.85, 0.08, 0.04), rough=0.4)
    dot_on = glow("tm_on", (0.75, 0.88, 1.0), 2.5)
    glass = mat("tm_glass", (0.85, 0.9, 1.0), rough=0.02, transmission=1.0, ior=1.5)
    frost = mat("tm_frost", (0.45, 0.62, 1.0), rough=0.35, transmission=1.0, ior=1.49)
    MDA = (20.0, 76.0)
    cuts = [rr("tm_bay", MDA[0] - 2, MDA[1] - 2, MDA[0] + 74, MDA[1] + 70, 4, T + 1, 3)]
    cuts += [groove(f"tm_g{y}", 4, y, W - 4, y + 0.8, T) for y in (52, 150, 214)]
    cuts.append(groove("tm_gv", 56, 150, 56.8, 214, T))
    parts = [body("tm_body", 0, 0, W, H, 0, T, 6, blue, 1.0, cuts)]
    parts.append(done(rr("tm_glass", MDA[0] - 2.4, MDA[1] - 2.4, MDA[0] + 74.4, MDA[1] + 70.4, T - 1.6, T - 0.6, 3), glass))
    for j, y in enumerate((218.0, 243.0)):
        for i in range(4):
            x = 8 + i * 25
            parts.append(done(rr(f"tm_key{j}{i}", x, y, x + 22, y + 22, T - 0.2, T + 4, 6), frost, 1.4))
            parts.append(done(cy(f"tm_ic{j}{i}", x + 11, y + 11, 3.0, T + 0.4, T + 1.2, 24), glow(f"tm_icg{j}{i}", (1.0, 0.2, 0.1) if (j, i) == (0, 0) else (0.7, 0.85, 1.0), 4.0)))
    parts.append(done(cy("tm_knob", 30, 188, 14.0, T - 0.2, T + 6, 96), blue, 1.4))
    parts.append(done(rr("tm_knob_m", 29, 190, 31, 200, T + 5.8, T + 6.3, 0.5), ink))
    levels = [10, 7, 9, 4, 6, 3, 2, 5]
    for i in range(8):
        for j in range(12):
            on = j < levels[i]
            parts.append(md.finish(cy(f"tm_d{i}_{j}", 64 + i * 5, 156 + j * 4.8, 1.3, T - 0.4, T + 0.05, 16), dot_on if on else ink))
    parts.append(done(rr("tm_slot", 10, 62, 102, 64.4, T - 0.6, T + 0.05, 1.0), ink))
    parts.append(done(rr("tm_fader", 60, 55, 72, 71, T - 0.2, T + 8, 3), blue, 1.0))
    parts.append(done(cy("tm_k2", 30, 28, 12.0, T - 0.2, T + 5, 96), blue, 1.2))
    parts.append(done(ring("tm_ring", 80, 28, 13.0, 17.0, T - 0.2, T + 3, 96), blue, 0.8))
    parts += dots("tm_spk", 68, 5, 10, 2, 3.2, 0.7, T, ink)
    t = md.text("tm_name", "LS-4", 0, 0, 0, 5.0, 0.3, "LEFT"); t.location = A(8, 6, T); parts.append(md.finish(t, ink))
    md_at(*MDA, 4 + 2.6, shell=(0.2, 0.35, 0.95))
    return dict(T=T + 8, floor=(0.88, 0.88, 0.86))


def field():
    """Hybrid. Form: your rugged teal-and-beige handheld (Colour studies,
    07696b), a beige rubber frame with ribs, a teal top, a paper sticker.
    Screens: the kept reflective LCD (the track in brackets) beside the
    amber OLED. The cartridge under a blue-tinted window, a big orange knob
    with a silver cap, pastel keys."""
    W, H, T = 170.0, 240.0, 34.0
    rd.D.update(W=W, H=H)
    md.build()
    beige = mat("fd_beige", (0.6, 0.5, 0.36), rough=0.75)
    teal = mat("fd_teal", (0.1, 0.42, 0.52), rough=0.55, coat=0.1)
    slot = mat("fd_slot", (0.02, 0.06, 0.08), rough=0.7)
    orange = mat("fd_orange", (0.95, 0.36, 0.05), rough=0.35, coat=0.4)
    silver = md.brushed(mat("fd_silver", (0.82, 0.82, 0.84), metallic=1.0, rough=0.2, aniso=0.5), strength=0.1)
    tint = mat("fd_window", (0.7, 0.8, 1.0), rough=0.03, transmission=1.0, ior=1.5)
    MDA = (88.0, 152.0)
    parts = [body("fd_frame", 0, 0, W, H, 0, T - 2, 12, beige, 1.6, [rr("fd_well", 8, 72, W - 8, H - 8, T - 6, T + 1, 8)])]
    vents = [rr(f"fd_v{g}{k}", x, y + k * 5, x + 30, y + k * 5 + 2, T - 2, T + 1, 1) for g, (x, y) in enumerate(((16, 196),)) for k in range(7)]
    parts.append(body("fd_top", 8, 72, W - 8, H - 8, T - 6, T, 8, teal, 0.8,
                      [rr("fd_bay", MDA[0] - 3, MDA[1] - 3, MDA[0] + 75, MDA[1] + 71, T - 9, T + 1, 3), *vents]))
    parts.append(done(rr("fd_slots", 14, 190, 50, 236, T - 3, T - 1.9, 1), slot))
    parts.append(done(rr("fd_lcd_b", 14, 82, 84, 128, T - 0.2, T + 0.8, 3), slot))
    parts.append(quad("fd_lcd", 16, 84, 82, 126, T + 0.85, lit("fd_lcd_m", "rd_glcd.png", 0.9)))
    parts.append(done(rr("fd_glass", MDA[0] - 3.4, MDA[1] - 3.4, MDA[0] + 75.4, MDA[1] + 71.4, T - 1.6, T - 0.6, 3), tint))
    parts.append(quad("fd_sticker", 22, 132, 70, 186, T + 0.05, tex("fd_sticker_m", "md_label_front.png", 0.7)))
    for k in range(11):
        for x in (-3.0, W):
            parts.append(done(rr(f"fd_rib{x:.0f}_{k}", x, 20 + k * 20, x + 3, 30 + k * 20, 4, T - 8, 1.2), beige))
    parts.append(done(rr("fd_oled_b", 12, 10, 66, 44, T - 2.2, T - 1.2, 3), slot))
    parts.append(quad("fd_oled", 14, 12, 64, 42, T - 1.15, lit("fd_oled_m", "rd_fd_oled.png", 1.6)))
    parts.append(done(cy("fd_knob", 96, 32, 22.0, T - 2.2, T + 10, 128), orange, 2.0))
    parts.append(done(cy("fd_cap", 96, 32, 14.0, T + 9.8, T + 12, 96), silver, 0.8))
    pastel = [(0.55, 0.62, 0.8), (0.86, 0.78, 0.55), (0.8, 0.55, 0.55), (0.6, 0.75, 0.62), (0.86, 0.78, 0.55), (0.55, 0.62, 0.8)]
    for i in range(6):
        x, y = 128 + (i % 2) * 16, 14 + (i // 2) * 14
        parts.append(done(rr(f"fd_key{i}", x, y, x + 13, y + 10, T - 2.2, T + 1, 2), mat(f"fd_k{i}", pastel[i], rough=0.4), 0.5))
    parts.append(done(cy("fd_blue", 150, 60, 7.0, T - 2.2, T + 4, 64), mat("fd_bluek", (0.2, 0.42, 0.7), rough=0.4), 0.8))
    md_at(*MDA, T - 9 + 2.6)
    return dict(T=T + 12, floor=(0.06, 0.36, 0.42))


def dusky():
    """Hybrid. Form: your white player with green knobs (Object studies,
    b16768), a body on a chrome rim, vent slits, a green capsule of three
    black knobs, a screen with an orange half disc, chrome jacks, a yellow
    ring button. Material: the terrazzo of your modular stack (252113) for
    the body. The cartridge in a clear window below."""
    W, H, T = 140.0, 200.0, 20.0
    rd.D.update(W=W, H=H)
    md.build()
    white = speckled("du_terrazzo", (0.88, 0.87, 0.85), (0.04, 0.04, 0.04), size=0.14, scale=420.0, rough=0.4, coat=0.3)
    chrome = mat("du_chrome", (0.9, 0.9, 0.92), metallic=1.0, rough=0.08)
    green = mat("du_green", (0.16, 0.5, 0.38), rough=0.35, coat=0.5)
    black = mat("du_black", (0.015, 0.015, 0.017), rough=0.3, coat=0.4)
    yellow = mat("du_yellow", (0.95, 0.66, 0.06), rough=0.3, coat=0.5)
    glass = mat("du_glass", (0.96, 0.96, 0.97), rough=0.02, transmission=1.0, ior=1.5)
    MDA = (12.0, 22.0)
    parts = [body("du_rim", -1.5, -1.5, W + 1.5, H + 1.5, 0, 6, 14, chrome, 1.0)]
    cuts = [rr("du_bay", MDA[0] - 2, MDA[1] - 2, MDA[0] + 74, MDA[1] + 70, 4, T + 1, 4), rr("du_scr_c", 58, 112, 128, 192, T - 1.2, T + 1, 6)]
    cuts += [rr(f"du_v{k}", 3, 104 + k * 7, 9, 106.5 + k * 7, T - 3, T + 1, 1) for k in range(13)]
    parts.append(body("du_body", 0, 0, W, H, 6, T, 14, white, 1.2, cuts))
    parts.append(done(rr("du_glass", MDA[0] - 2.4, MDA[1] - 2.4, MDA[0] + 74.4, MDA[1] + 70.4, T - 1.6, T - 0.6, 4), glass))
    parts.append(quad("du_screen", 58.4, 112.4, 127.6, 191.6, T - 1.1, lit("du_scr_m", "rd_du_screen.png", 1.2)))
    parts.append(done(rr("du_capsule", 16, 112, 48, 192, T - 0.2, T + 3, 16), green, 1.0))
    for i, y in enumerate((128.0, 152.0, 176.0)):
        parts.append(done(cy(f"du_knob{i}", 32, y, 9.0, T + 2.8, T + 11, 96), black, 1.2))
        parts.append(done(ring(f"du_kr{i}", 32, y, 9.2, 10.6, T + 2.8, T + 4, 96), chrome))
    for i, x in enumerate((100.0, 124.0)):
        j = cy(f"du_jack{i}", x, 82, 8.0, T - 0.2, T + 7, 96); md.cut(j, cy(f"du_jh{i}", x, 82, 3.0, T + 3, T + 8, 32))
        parts.append(done(j, chrome, 1.0))
    parts.append(done(ring("du_yring", 112, 40, 13.0, 20.0, T - 0.2, T + 4, 128), yellow, 1.2))
    parts.append(done(cy("du_ybtn", 112, 40, 12.0, T - 0.2, T + 2.5, 96), white, 1.0))
    md_at(*MDA, 4 + 2.6)
    return dict(T=T + 11, floor=(0.85, 0.86, 0.88))


def lightbox():
    """Hybrid. Light: your glowing panel (Lighting studies, a487f0), a warm
    window with the cartridge backlit in it. Material: brass pegs and screws
    (your Brionvega and deco objects). Screen: a kept pill dot-matrix strip
    under the window. A warm ground."""
    W, H, T = 150.0, 200.0, 24.0
    rd.D.update(W=W, H=H)
    md.build()
    white = mat("lb_white", (0.84, 0.83, 0.8), rough=0.6)
    light = glow("lb_light", (1.0, 0.42, 0.08), 3.0)
    frost = mat("lb_frost", (1.0, 0.85, 0.7), rough=0.18, transmission=1.0, ior=1.49)
    chrome = mat("lb_brass", (0.62, 0.45, 0.24), metallic=1.0, rough=0.3)
    MDA = ((W - 72) / 2, 88.0)
    parts = [body("lb_plate", 0, 0, W, H, 0, T, 4, white, 1.0, [rr("lb_win", 25, 62, 125, 182, 4, T + 1, 14)])]
    parts.append(done(rr("lb_back", 25, 62, 125, 182, 3.6, 4.2, 14), light))
    parts.append(done(rr("lb_frost", 25.2, 62.2, 124.8, 181.8, T - 2.5, T - 1.0, 14), frost))
    for i, x in enumerate((40.0, 63.0, 87.0, 110.0)):
        parts.append(done(cy(f"lb_peg{i}", x, 30, 4.0, T - 0.2, T + 8, 48), chrome, 1.0))
        parts.append(done(rr(f"lb_pm{i}", x - 0.4, 31, x + 0.4, 34, T + 7.8, T + 8.2, 0.2), white))
    parts.append(done(rr("lb_strip_b", 35, 44, 115, 56, T - 0.2, T + 0.6, 6), mat("lb_dark", (0.02, 0.015, 0.012), rough=0.3)))
    parts.append(quad("lb_strip", 36.5, 45.5, 113.5, 54.5, T + 0.65, lit("lb_strip_m", "rd_pill_dots.png", 1.3)))
    rf.screws("lb_scr", [(8, 8), (W - 8, 8), (8, H - 8), (W - 8, H - 8)], T, chrome)
    md_at(*MDA, 12.0)
    return dict(T=T + 8, floor=(0.5, 0.36, 0.3))


def breadboard():
    """Hybrid. Form: your breadboard (Colour studies, 393e75), the cartridge
    plugged across the centre channel like a chip. Mechanism: the reader as
    a circuit you can read: an amber OLED module (your teal handheld) and an
    LED bar meter plugged into the rails, jumper wires, a gold and a sage
    knurled knob, a toggle, a USB port."""
    W, H, T = 260.0, 170.0, 10.0
    rd.D.update(W=W, H=H)
    md.build()
    cream = mat("bb_cream", (0.82, 0.76, 0.6), rough=0.55)
    sage = mat("bb_sage", (0.45, 0.53, 0.4), rough=0.5)
    dark = mat("bb_dark", (0.05, 0.045, 0.035), rough=0.7)
    pin = mat("bb_pin", (0.8, 0.8, 0.82), metallic=1.0, rough=0.25)
    red = mat("bb_red", (0.75, 0.08, 0.04), rough=0.4, coat=0.3)
    black = mat("bb_black", (0.02, 0.02, 0.02), rough=0.4)
    gold = mat("bb_gold", (0.75, 0.48, 0.14), metallic=0.8, rough=0.35)
    led = glow("bb_led", (1.0, 0.45, 0.05), 8.0)
    parts = [body("bb_base", -3, -3, W + 3, H + 3, 0, 4, 12, sage, 0.8)]
    parts.append(body("bb_board", 0, 0, W, H, 4, T, 10, cream, 0.8, [rr("bb_chan", 10, 83, W - 10, 87, T - 2, T + 1, 1)]))
    parts.append(quad("bb_face", 0.5, 0.5, W - 0.5, H - 0.5, T + 0.03, tex("bb_face_m", "rd_bb_holes.png", 0.55)))
    MDA = (94.0, 51.0)
    for side, x in ((0, MDA[0] - 3.5), (1, MDA[0] + 72)):
        for k in range(8):
            y = MDA[1] + 6 + k * 8
            parts.append(done(rr(f"bb_leg{side}{k}", x, y - 1, x + 3.5, y + 1, T, T + 3.5, 0.3), pin))
    zc = T + 3.5 + 2.6
    for i, (pts, m) in enumerate((([(58, 150, T), (58, 150, T + 18), (58, 108, T + 18), (58, 108, T)], red),
                                  ([(150, 154, T), (150, 154, T + 14), (172, 124, T + 14), (172, 124, T)], black),
                                  ([(30, 18, T), (30, 18, T + 10), (70, 46, T + 10), (70, 46, T)], red))):
        parts.append(tube(f"bb_wire{i}", pts, 1.2, m))
    parts.append(done(rr("bb_oled_pcb", 176, 122, 244, 158, T + 3, T + 4.6, 1.5), mat("bb_pcb", (0.04, 0.16, 0.08), rough=0.5)))
    parts.append(done(rr("bb_oled_b", 180, 128, 240, 154, T + 4.6, T + 5.4, 1), black))
    parts.append(quad("bb_oled", 182, 130, 238, 152, T + 5.45, lit("bb_oled_m", "rd_fd_oled.png", 1.6)))
    for k in range(6):
        parts.append(done(rr(f"bb_opin{k}", 184 + k * 9, 120, 186 + k * 9, 123, T, T + 3.2, 0.3), pin))
    bar = [glow(f"bb_bar{k}", (0.2, 1.0, 0.35) if k < 6 else (1.0, 0.3, 0.05), 3.0 if k < 9 else 0.0) for k in range(12)]
    for k in range(12):
        parts.append(done(rr(f"bb_seg{k}", 112 + k * 5, 128, 115.5 + k * 5, 140, T, T + 3, 0.4), bar[k]))
    parts.append(done(cy("bb_led", 214, 106, 2.5, T + 3, T + 9, 32), led, 0.8))
    parts.append(sphere("bb_ledtop", 214, 106, T + 9, 2.5, led))
    for i, (x, y, r, m) in enumerate(((205.0, 40.0, 13.0, gold), (238.0, 66.0, 11.0, sage))):
        k = cy(f"bb_knob{i}", x, y, r, T - 0.2, T + 14, 96)
        for j in range(30):
            a = 2 * math.pi * j / 30
            md.cut(k, cy(f"bb_kn{i}{j}", x + (r + 0.3) * math.cos(a), y + (r + 0.3) * math.sin(a), 0.8, T + 2, T + 15, 8))
        parts.append(done(k, m, 0.8))
    parts.append(done(rr("bb_tog_b", 18, 148, 30, 160, T - 0.2, T + 3, 2), pin, 0.4))
    parts.append(done(cy("bb_tog", 24, 154, 1.6, T + 3, T + 14, 24), pin, 0.4))
    parts.append(done(rr("bb_usb", -3.5, 70, 0.5, 80, 5, 8.5, 1.4), pin, 0.3))
    md_at(*MDA, zc, shell=(0.9, 0.9, 0.9))
    return dict(T=T + 14, floor=(0.42, 0.28, 0.15))


# ---------------------------------------------------------------- Turntable readers
def linear_arm(prefix, c, r, zrec, x0, x1, ztop, m_rail, m_car, m_rod):
    """A linear-tracking gantry: a rail across the record through its centre,
    a carriage over radius r dropping its stylus wand to the groove."""
    y = c[1]
    parts = [done(rr(prefix + "_rail", x0, y - 7, x1, y + 7, ztop - 8, ztop, 3), m_rail, 1.0)]
    cx = c[0] + r
    parts.append(done(rr(prefix + "_car", cx - 18, y - 13, cx + 18, y + 13, ztop - 12, ztop + 4, 4), m_car, 1.2))
    parts.append(done(cy(prefix + "_rod", cx, y, 2.0, zrec + 2, ztop - 11, 24), m_rod, 0.4))
    return parts


def halo():
    """Hybrid. Form: your top-down Nothing Turntable plate. Material: frosted
    acrylic (your acrylic-glow and tinted-glass cards). Light: your glowing
    ring in acrylic (eee349), here a ring under the platter in the album
    colour diffusing through the plinth. Screen: the kept pill dot matrix."""
    W, H, T = 480.0, 340.0, 36.0
    rd.D.update(W=W, H=H)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    frost = mat("ha_frost", (0.94, 0.93, 0.98), rough=0.32, transmission=1.0, ior=1.49)
    base = mat("ha_base", (0.02, 0.015, 0.03), rough=0.3, coat=0.6)
    silver = md.brushed(mat("ha_silver", (0.84, 0.84, 0.86), metallic=1.0, rough=0.18, aniso=0.6), strength=0.1)
    dark = mat("ha_dark", (0.02, 0.02, 0.025), metallic=0.4, rough=0.35)
    halo_m = glow("ha_ring", (0.92, 0.3, 0.85), 7.0)
    C = (180.0, 170.0)
    parts = [body("ha_base", -4, -4, W + 4, H + 4, 0, 6, 12, base, 0.6), body("ha_plinth", 0, 0, W, H, 6, T, 10, frost, 0.8)]
    bpy.ops.mesh.primitive_torus_add(major_segments=256, minor_segments=24, major_radius=158 * MM, minor_radius=4 * MM, location=A(*C, 16))
    t = bpy.context.active_object; t.name = "ha_halo"; bpy.ops.object.shade_smooth(); t.data.materials.append(halo_m)
    parts.append(done(cy("ha_motor", *C, 34.0, 8, 26, 96), dark, 1.0))
    parts.append(done(rr("ha_board", 300, 40, 440, 120, 8, 12, 3), dark, 0.4))
    parts.append(done(cy("ha_platter", *C, 152.0, T, T + 8, 256), silver, 1.2))
    parts += record("ha_rec", *C, T + 8, vinyl_mat("ha_vinyl"))
    parts.append(done(cy("ha_spindle", *C, 3.5, T + 8, T + 22, 32), silver, 0.6))
    parts += tonearm("ha_arm", (402.0, 292.0), C, 236.0, 118.0, T + 9.4, silver, dark, dark)
    parts.append(done(rr("ha_scr_b", 370, 186, 470, 218, T - 0.2, T + 1, 16), dark, 0.4))
    parts.append(quad("ha_screen", 374, 190, 466, 214, T + 1.05, lit("ha_pill", "rd_pill_dots.png", 1.3)))
    parts.append(done(cy("ha_dial", 420, 110, 24.0, T - 0.2, T + 9, 128), silver, 1.6))
    parts.append(done(cy("ha_led", 460, 30, 2.0, T - 0.2, T + 0.6, 24), glow("ha_ledm", (1.0, 0.25, 0.1), 4.0)))
    return dict(T=T + 22, floor=(0.04, 0.02, 0.06))


def crater():
    """Hybrid. Form: your white box with the blue bowl (9a3aba), the record
    sunk at the bottom of the crater. Mechanism: the linear-tracking arm of
    your vertical turntable (7cf2bd), as a gantry across the bowl dropping
    its wand to the groove. Accent: tangerine (your colour studies)."""
    W, H, T = 440.0, 440.0, 70.0
    rd.D.update(W=W, H=H)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    white = mat("cr_white", (0.86, 0.86, 0.85), rough=0.55)
    blue = mat("cr_blue", (0.03, 0.22, 0.72), rough=0.45, coat=0.15)
    tang = mat("cr_tang", (0.95, 0.36, 0.04), rough=0.35, coat=0.4)
    steel = md.brushed(mat("cr_steel", (0.8, 0.8, 0.82), metallic=1.0, rough=0.22, aniso=0.5), strength=0.1)
    C, FL = (220.0, 220.0), 22.0
    parts = [body("cr_body", 0, 0, W, H, 0, T, 10, white, 1.6, [cy("cr_hole", *C, 206.0, FL, T + 1, 256)])]
    liner = cy("cr_liner", *C, 205.9, FL - 0.5, T - 0.4, 256)
    md.cut(liner, r2.cone("cr_cone", *C, 160.0, 204.0, FL, T + 0.6, 256))
    parts.append(done(liner, blue))
    parts.append(done(cy("cr_platter", *C, 150.0, FL, FL + 6, 256), blue, 0.8))
    parts += record("cr_rec", *C, FL + 6, vinyl_mat("cr_vinyl"))
    parts.append(done(cy("cr_spindle", *C, 3.5, FL + 6, FL + 20, 32), steel, 0.6))
    parts += linear_arm("cr_arm", C, 112.0, FL + 7.4, 4, W - 4, T + 16, steel, tang, steel)
    for x in (4.0, W - 4):
        parts.append(done(rr(f"cr_post{x:.0f}", x - 2, C[1] - 9, x + 6, C[1] + 9, T - 0.2, T + 9, 2), steel, 0.6))
    parts.append(done(rr("cr_scr_b", 318, 402, 430, 430, T - 0.2, T + 0.8, 6), mat("cr_dark", (0.02, 0.02, 0.022), rough=0.3), 0.3))
    parts.append(quad("cr_screen", 320, 404, 428, 428, T + 0.85, lit("cr_strip", "rd_pill_dots.png", 1.3)))
    parts.append(done(cy("cr_knob", 408, 32, 16.0, T - 0.2, T + 10, 96), tang, 1.6))
    for i, (x, y) in enumerate(((22, 418), (30, 418), (22, 410), (30, 410), (22, 402), (38, 418))):
        parts.append(sphere(f"cr_dot{i}", x, y, T, 2.0, white))
    return dict(T=T + 16, floor=(0.78, 0.78, 0.78))


def terrazzo():
    """Hybrid. Material: the terrazzo and brushed chrome of your modular
    stack (252113). Form: the tiled slab of your sampler (668766), the
    platter as the biggest tile. Screens: the kept VU meters (Meters mode)
    and the Labelled tiles title; an orange speaker tile."""
    W, H = 520.0, 380.0
    rd.D.update(W=W, H=H)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    terr = speckled("tz_terr", (0.86, 0.85, 0.82), (0.05, 0.05, 0.05), size=0.1, scale=700.0, rough=0.45, coat=0.2)
    spine = mat("tz_spine", (0.02, 0.02, 0.022), rough=0.4)
    chrome = md.brushed(mat("tz_chrome", (0.86, 0.86, 0.88), metallic=1.0, rough=0.16, aniso=0.5), strength=0.1)
    rubber = mat("tz_rubber", (0.03, 0.03, 0.03), rough=0.8)
    orange = mat("tz_orange", (0.95, 0.38, 0.06), rough=0.45, coat=0.2)
    hole = mat("tz_hole", (0.1, 0.04, 0.01), rough=0.6)
    tile = mat("tz_tile", (0.04, 0.045, 0.05), rough=0.3, coat=0.5)
    C = (190.0, 190.0)
    parts = [body("tz_spine", 0, 0, W, H, 0, 6, 8, spine, 0.6)]
    parts.append(body("tz_deck", 0, 0, 366, H, 6, 30, 8, terr, 1.2, [cy("tz_well", *C, 160.0, 16, 31, 256)]))
    parts.append(done(cy("tz_platter", *C, 156.0, 16, 26, 256), chrome, 1.0))
    parts.append(done(cy("tz_mat", *C, 149.0, 26, 27.5, 256), rubber, 0.3))
    parts += record("tz_rec", *C, 27.5, vinyl_mat("tz_vinyl"))
    parts.append(done(cy("tz_spindle", *C, 3.5, 27.5, 42, 32), chrome, 0.6))
    parts += tonearm("tz_arm", (334.0, 334.0), C, 240.0, 116.0, 28.9, chrome, chrome, spine)
    parts.append(body("tz_meters", 370, 270, W, H, 6, 30, 8, terr, 1.2, [rr("tz_vu_c", 378, 290, 512, 370, 28.8, 31, 4)]))
    parts.append(quad("tz_vu", 378.3, 290.3, 511.7, 369.7, 28.9, lit("tz_vu_m", "rd_vu_l.png", 1.1)))
    parts.append(body("tz_spk", 370, 160, W, 266, 6, 30, 8, orange, 1.2))
    parts += dots("tz_g", 382, 170, 22, 16, 6.0, 1.6, 30, hole)
    parts.append(body("tz_title", 370, 0, W, 156, 6, 30, 8, tile, 1.2))
    parts.append(quad("tz_title_s", 380, 46, 480, 146, 30.05, lit("tz_title_m", "rd_sp_title.png", 1.2)))
    for i, y in enumerate((18.0, 34.0)):
        parts.append(done(rr(f"tz_btn{i}", 384, y - 5, 432, y + 5, 29.8, 33, 4), chrome, 0.6))
    parts.append(done(cy("tz_speed", 494, 70, 11.0, 29.8, 36, 64), chrome, 1.0))
    return dict(T=42.0, floor=(0.66, 0.66, 0.68))


def lantern():
    """Hybrid. Light: your glowing panel (a487f0), a warm window of light.
    Form: your vertical turntable (7cf2bd) seen face-on, as the wall-hung TV
    shows it; the record stands in the window as a silhouette ringed by
    amber, a linear arm across it. Pegs below as the controls."""
    W, H, T = 420.0, 520.0, 40.0
    rd.D.update(W=W, H=H)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    plaster = mat("ln_plaster", (0.84, 0.82, 0.78), rough=0.85)
    light = glow("ln_light", (1.0, 0.42, 0.08), 3.5)
    dark = mat("ln_dark", (0.03, 0.03, 0.032), metallic=0.4, rough=0.35)
    brass = mat("ln_brass", (0.62, 0.45, 0.24), metallic=1.0, rough=0.3)
    C = (210.0, 310.0)
    parts = [body("ln_plate", 0, 0, W, H, 0, T, 6, plaster, 1.0, [rr("ln_win", 30, 120, 390, 500, 4, T + 1, 28)])]
    parts.append(done(rr("ln_back", 30, 120, 390, 500, 3.6, 4.2, 28), light))
    parts.append(done(cy("ln_platter", *C, 150.0, 8, 14, 256), dark, 0.8))
    parts += record("ln_rec", *C, 14, vinyl_mat("ln_vinyl"))
    parts.append(done(cy("ln_stab", *C, 22.0, 15.9, 26, 128), brass, 1.6))
    parts += linear_arm("ln_arm", C, 112.0, 15.4, 32, 388, 34, brass, dark, brass)
    for i, x in enumerate((96.0, 168.0, 252.0, 324.0)):
        parts.append(done(cy(f"ln_peg{i}", x, 64, 7.0, T - 0.2, T + 14, 64), plaster, 2.0))
        parts.append(done(rr(f"ln_pm{i}", x - 0.6, 66, x + 0.6, 70.5, T + 13.8, T + 14.3, 0.3), brass))
    t = md.text("ln_name", "TELEMETRY", 0, 0, 0, 9.0, 0.4, "CENTER"); t.location = A(210, 92, T - 0.3); parts.append(md.finish(t, brass))
    rf.screws("ln_scr", [(14, 14), (W - 14, 14), (14, H - 14), (W - 14, H - 14)], T, brass, r=3.0)
    return dict(T=T + 14, floor=(0.5, 0.36, 0.3))


def cobalt():
    """Hybrid. Colour: one cobalt throughout (your TM-4 panel and your
    single-colour objects), down to the translucent vinyl. Mechanism: the
    green heat fins of your modular stack (252113), here as a cobalt fin
    stack for the motor. Screen: the TM-4 dot-matrix levels, two
    channels."""
    W, H, T = 480.0, 340.0, 32.0
    rd.D.update(W=W, H=H)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    blue = mat("cb_blue", (0.02, 0.15, 0.68), rough=0.38, coat=0.3)
    ink = mat("cb_ink", (0.01, 0.05, 0.28), rough=0.5)
    steel = mat("cb_steel", (0.8, 0.8, 0.82), metallic=1.0, rough=0.2)
    on = glow("cb_on", (0.75, 0.88, 1.0), 2.5)
    C = (180.0, 170.0)
    parts = [body("cb_body", 0, 0, W, H, 0, T, 10, blue, 1.4, [groove("cb_g0", 368, 4, 368.8, H - 4, T), groove("cb_g1", 372, 210, W - 4, 210.8, T)])]
    parts.append(done(cy("cb_platter", *C, 152.0, T, T + 8, 256), blue, 1.2))
    parts += record("cb_rec", *C, T + 8, vinyl_mat("cb_vinyl", (0.05, 0.2, 0.95), clear=True))
    parts.append(done(cy("cb_spindle", *C, 3.5, T + 8, T + 22, 32), steel, 0.6))
    parts += tonearm("cb_arm", (346.0, 300.0), C, 220.0, 116.0, T + 9.4, blue, blue, ink)
    for k in range(6):
        y0 = 20 + k * 30
        f = r2.prism_x(f"cb_fin{k}", [(y0, T), (y0 + 29, T), (y0 + 29, T + 4), (y0, T + 14)], 380, W - 10)
        parts.append(done(f, blue, 0.8))
    for ch, (a, b) in enumerate(((14, 11), (12, 9))):
        for j in range(16):
            for i in range(2):
                m = on if j < (a if i == 0 else b) else ink
                parts.append(md.finish(cy(f"cb_d{ch}{i}_{j}", 392 + ch * 34 + i * 9, 226 + j * 6.4, 2.0, T - 0.4, T + 0.05, 16), m))
    for i in range(4):
        parts.append(done(rr(f"cb_key{i}", 20 + i * 34, 14, 48 + i * 34, 40, T - 0.2, T + 4, 6), blue, 1.4))
        parts.append(done(cy(f"cb_ic{i}", 34 + i * 34, 27, 2.4, T + 3.8, T + 4.2, 24), ink))
    return dict(T=T + 22, floor=(0.74, 0.77, 0.84))


def toybox():
    """Hybrid. Form: your toy blocks (Object studies, 947b87), a wall of chunky blocks, the
    turntable in the big mint block with a white toy arm, a red block with a
    dial, a yellow block of orange buttons, a pink keyboard block, a cream
    speaker block, a teal block of four mint pads; lilac ground."""
    W, H = 500.0, 400.0
    rd.D.update(W=W, H=H)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mint = mat("tb_mint", (0.42, 0.75, 0.68), rough=0.4, coat=0.4)
    red = mat("tb_red", (0.8, 0.12, 0.06), rough=0.4, coat=0.4)
    yellow = mat("tb_yellow", (0.95, 0.68, 0.08), rough=0.4, coat=0.4)
    orange = mat("tb_orange", (0.95, 0.35, 0.05), rough=0.4, coat=0.4)
    pink = mat("tb_pink", (0.92, 0.45, 0.55), rough=0.4, coat=0.4)
    white = mat("tb_white", (0.92, 0.92, 0.9), rough=0.35, coat=0.4)
    cream = mat("tb_cream", (0.88, 0.84, 0.72), rough=0.45)
    teal = mat("tb_teal", (0.06, 0.4, 0.45), rough=0.4, coat=0.4)
    blue = mat("tb_blue", (0.3, 0.5, 0.85), rough=0.5)
    dark = mat("tb_dark", (0.03, 0.03, 0.035), rough=0.5)
    C = (335.0, 165.0)
    parts = [body("tb_tt", 170, 0, W, 330, 0, 36, 14, mint, 2.0)]
    parts.append(done(cy("tb_platter", *C, 152.0, 36, 42, 256), white, 1.0))
    parts += record("tb_rec", *C, 42, vinyl_mat("tb_vinyl"))
    parts.append(done(cy("tb_spindle", *C, 3.5, 42, 56, 32), white, 0.6))
    parts += tonearm("tb_arm", (478.0, 300.0), C, 210.0, 112.0, 43.4, white, white, orange, base_r=14.0)
    parts.append(body("tb_red", 0, 0, 166, 96, 0, 40, 12, red, 2.0))
    parts.append(done(cy("tb_dial", 83, 48, 30.0, 39.8, 50, 128), white, 2.4))
    parts.append(done(rr("tb_dial_m", 81, 56, 85, 74, 49.8, 51, 1.5), dark))
    parts.append(body("tb_yellow", 0, 100, 166, 196, 0, 32, 12, yellow, 2.0))
    for i in range(6):
        parts.append(done(cy(f"tb_ob{i}", 30 + (i % 3) * 53, 126 + (i // 3) * 44, 15.0, 31.8, 40, 96), orange, 2.4))
    parts.append(body("tb_pink", 0, 200, 166, 296, 0, 44, 12, pink, 2.0))
    for i in range(7):
        parts.append(done(rr(f"tb_wk{i}", 12 + i * 20.5, 212, 30 + i * 20.5, 284, 43.8, 48, 3), white, 1.0))
    for i in (0, 1, 3, 4, 5):
        parts.append(done(rr(f"tb_bk{i}", 25 + i * 20.5, 246, 37 + i * 20.5, 284, 47.8, 52, 2), dark, 0.8))
    parts.append(body("tb_spk", 0, 300, 166, H, 0, 36, 12, cream, 2.0))
    parts += dots("tb_g", 14, 312, 14, 8, 10.0, 3.0, 36, blue)
    parts.append(body("tb_pads", 170, 334, W, H, 0, 30, 12, teal, 2.0))
    for i in range(4):
        x = 214 + i * 62
        parts.append(done(cy(f"tb_pad{i}", x, 367, 22.0, 29.8, 34, 96), mint, 1.4))
    return dict(T=52.0, floor=(0.84, 0.82, 0.9))


DESIGNS = {"tiles": tiles, "tm": tm, "field": field, "dusky": dusky, "lightbox": lightbox, "breadboard": breadboard,
           "halo": halo, "crater": crater, "terrazzo": terrazzo, "lantern": lantern, "cobalt": cobalt, "toybox": toybox}


if __name__ == "__main__":
    names = [a[2:] for a in ARGS if a.startswith("r=")] or list(DESIGNS)
    for name in names:
        md.PREVIEW = rf.PREVIEW
        cfg = DESIGNS[name]()
        print(name, "body mm: %.0f x %.0f" % (rd.D["W"], rd.D["H"]), flush=True)
        rf.render(name, cfg)
