# Readers for the cassette and the CD: three each, from different references
# in the library, around the high-fidelity media (cassette_model.py,
# cd_model.py). Primary forms at real millimetres. Kit: readers.py.
#
#   blender -b --python design/media/readers_media.py -- [preview] [r=deck] ... [motion]

import importlib.util
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


rd = load("rd", "readers.py")
cs = load("cs", "cassette_model.py")
cdm = load("cdm", "cd_model.py")
md = rd.md
MM = md.MM
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "preview" in ARGS
OUT = os.path.join(md.ROOT, "design", "renders", "reader")
A, rr, cy, ring, quad, disc_quad, lit, body, done, tube = rd.A, rd.rr, rd.cy, rd.ring, rd.quad, rd.disc_quad, rd.lit, rd.body, rd.done, rd.tube


def mat(*a, **k):
    return md.mat(*a, **k)


def dots(prefix, x0, y0, cols, rows, pitch, r, z, m):
    out = []
    for i in range(cols):
        for j in range(rows):
            out.append(md.finish(cy(f"{prefix}{i}_{j}", x0 + i * pitch, y0 + j * pitch, r, z - 0.4, z + 0.02, 16), m))
    return out


# ---------------------------------------------------------------- media
def cassette_at(x, y, z_bottom):
    """Place the built cassette with its bottom-left corner at (x, y),
    label up, its underside at z_bottom."""
    root = bpy.data.objects["cassette"]
    root.location = A(x + cs.W / 2, y + cs.H / 2, z_bottom + cs.T / 2)
    return root


def cd_at(x, y, z_bottom):
    """Keep only the disc from cd_model's build; put its centre at (x, y)."""
    for o in list(bpy.data.objects):
        if o.name.startswith(("cd_base", "cd_inlay", "cd_tray", "cd_rosette", "cd_lid", "cd_booklet", "cd_hinge", "cd_tooth", "cd_tab")):
            bpy.data.objects.remove(o, do_unlink=True)
    root = bpy.data.objects["cd"]
    disc = bpy.data.objects["cd_disc"]
    disc.location.z = 0
    off = Vector(((cdm.DISC_C[0] - cdm.CW / 2) * MM, (cdm.DISC_C[1] - cdm.CH / 2) * MM, 0))
    root.location = A(x, y, z_bottom) - off
    return disc


# ---------------------------------------------------------------- cassette readers
def deck():
    """Revox and Nakamichi, and your cassette players with piano keys: a
    brushed plate, the cassette under a smoked window over its head, pinch
    roller and capstan; two VU meters; chrome piano keys, Play in orange."""
    W, H, T = 196.0, 150.0, 22.0
    rd.D.update(W=W, H=H)
    cs.build(0.35)
    alu = md.brushed(mat("dk_alu", (0.7, 0.71, 0.72), metallic=1.0, rough=0.32, aniso=0.6, tangent_axis="X"), strength=0.2)
    black = mat("dk_black", (0.03, 0.03, 0.035), metallic=0.7, rough=0.38)
    smoke = mat("dk_smoke", (0.35, 0.35, 0.37), rough=0.03, transmission=1.0, ior=1.49)
    chrome = mat("dk_chrome", (0.9, 0.9, 0.92), metallic=1.0, rough=0.08)
    rubber = mat("dk_rubber", (0.02, 0.02, 0.02), rough=0.7)
    orange = mat("dk_orange", (1.0, 0.3, 0.05), rough=0.35)
    CX, CY = 24.0, 66.0                  # cassette's bottom-left in the well
    parts = [body("dk_body", 0, 0, W, H, 0, T, 6, alu, 1.0, [rr("dk_well", CX - 3, CY - 14, CX + cs.W + 3, CY + cs.H + 3, 6.0, T + 1, 3)])]
    # The door: a black frame with a smoked window.
    frame = rr("dk_frame", CX - 6, CY - 17, CX + cs.W + 6, CY + cs.H + 6, T - 0.2, T + 2.4, 3)
    md.cut(frame, rr("dk_frame_in", CX - 1, CY - 12, CX + cs.W + 1, CY + cs.H + 1, T - 1, T + 4, 2))
    parts.append(done(frame, black, 0.5))
    parts.append(done(rr("dk_window", CX - 1.5, CY - 12.5, CX + cs.W + 1.5, CY + cs.H + 1.5, T + 0.6, T + 1.8, 2), smoke))
    # Under the head edge: the head, the pinch roller against the capstan.
    parts.append(done(rr("dk_head", CX + 45.6, CY - 6.0, CX + 54.8, CY + 1.5, 6.0, 15.0, 1.2), chrome, 0.4))
    parts.append(done(cy("dk_pinch", CX + 73.9 + 4.2, CY - 3.4, 4.6, 6.0, 15.5, 48), rubber, 0.4))
    parts.append(done(cy("dk_capstan", CX + 73.9, CY + 4.8, 1.0, 6.0, 15.5, 24), chrome))
    for x in (CX + 10.2, CX + 90.2):
        parts.append(done(cy(f"dk_guide{x:.0f}", x, CY - 6, 1.6, 6.0, 15.0, 24), chrome))
    # Two VU meters across the top.
    for i, img in enumerate(("rd_vu_l.png", "rd_vu_r.png")):
        x0, y0 = 136.0, 108.0 - i * 34
        m = md.mat(f"dk_vu{i}", (1, 1, 1), rough=0.3, image=os.path.join(md.TEX, img))
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); tx = next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
        m.node_tree.links.new(tx.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.35
        bez = rr(f"dk_vub{i}", x0 - 2, y0 - 2, x0 + 52, y0 + 32, T - 0.2, T + 1.6, 2.5)
        md.cut(bez, rr(f"dk_vuc{i}", x0, y0, x0 + 50, y0 + 30, T - 1, T + 3, 1.5))
        parts += [done(bez, black, 0.4), quad(f"dk_vuface{i}", x0, y0, x0 + 50, y0 + 30, T + 0.05, m),
                  done(rr(f"dk_vuglass{i}", x0, y0, x0 + 50, y0 + 30, T + 0.8, T + 1.2, 1.5), mat("dk_glass", (1, 1, 1), rough=0.02, transmission=1.0, ior=1.5))]
    # Piano keys: rewind, play, fast forward, stop, record, pause.
    for i in range(6):
        x0 = 22 + i * 18.4
        key = rr(f"dk_key{i}", x0, 14, x0 + 16.6, 40, T - 0.2, T + 5.0, 1.6)
        parts.append(done(key, orange if i == 1 else alu, 0.6))
    for x, y in ((150, 30), (176, 30)):
        parts.append(done(cy(f"dk_knob{x}", x, y, 9.0, T - 0.2, T + 9, 96), alu, 0.8))
        parts.append(done(rr(f"dk_kmark{x}", x - 0.6, y + 3.5, x + 0.6, y + 8, T + 8.8, T + 9.2, 0.3), orange))
    for x, y in ((6, 6), (W - 6, 6), (6, H - 6), (W - 6, H - 6)):
        s = cy(f"dk_scr{x:.0f}{y:.0f}", x, y, 2.2, T - 0.2, T + 0.5, 32); md.cut(s, cy(f"dk_tx{x:.0f}{y:.0f}", x, y, 0.8, T + 0.1, T + 1, 6))
        parts.append(md.finish(s, chrome))
    cassette_at(CX, CY, 6.2)
    return dict(T=T, kind="cassette")


def pioner():
    """The white cassette deck in your reference (the one showing ERROR 404):
    panels screwed together, two chrome knobs, an orange dot-perforated
    speaker, a perforated silver frame round the cassette, the green LCD,
    transport keys and a red power key."""
    W, H, T = 168.0, 112.0, 30.0
    rd.D.update(W=W, H=H)
    cs.build(0.35)
    white = mat("pn_white", (0.88, 0.87, 0.85), rough=0.38, coat=0.3)
    orange = mat("pn_orange", (0.98, 0.35, 0.18), rough=0.45)
    deep = mat("pn_deep", (0.45, 0.08, 0.04), rough=0.6)
    silver = md.brushed(mat("pn_silver", (0.78, 0.79, 0.8), metallic=1.0, rough=0.3, aniso=0.5, tangent_axis="X"), strength=0.15)
    chrome = mat("pn_chrome", (0.9, 0.9, 0.92), metallic=1.0, rough=0.1)
    red = mat("pn_red", (0.95, 0.25, 0.15), rough=0.35, coat=0.4)
    dark = mat("pn_dark", (0.02, 0.02, 0.022), rough=0.5)
    gap = 1.2
    parts = []
    # Left column: knob panel over a speaker panel.
    parts.append(body("pn_knobs", 0, 58, 48, H, 0, T, 4, white, 0.8))
    for x in (14.0, 34.0):
        k = cy(f"pn_knob{x:.0f}", x, 90, 8.5, T - 0.2, T + 7, 96)
        md.cut(k, rr(f"pn_kcut{x:.0f}", x - 10, 90 - 1.2, x + 10, 90 + 10, T + 3.2, T + 8, 0.2))
        parts.append(done(k, chrome, 0.5))
        parts.append(done(ring(f"pn_kdial{x:.0f}", x, 90, 9.8, 10.4, T - 0.2, T + 0.05), dark))
    spk = body("pn_spk", 0, 0, 48, 58 - gap, 0, T, 4, white, 0.8, [rr("pn_spk_in", 4, 4, 44, 52.8, T - 3, T + 1, 3)])
    parts.append(spk)
    parts.append(done(rr("pn_spk_face", 4, 4, 44, 52.8, T - 3.2, T - 2.8, 3), orange))
    parts += dots("pn_hole", 8.0, 8.0, 9, 11, 4.0, 1.25, T - 2.8, deep)
    # Right: the cassette bay with a perforated silver frame, then the control strip.
    BX0 = 48 + gap
    bay = body("pn_bay", BX0, 30, W, H, 0, T, 4, white, 0.8, [rr("pn_bay_in", BX0 + 8, 36, W - 6, H - 6, 10, T + 1, 2.5)])
    parts.append(bay)
    frame = rr("pn_frame", BX0 + 6, 34, W - 4, H - 4, T - 0.2, T + 1.6, 3)
    md.cut(frame, rr("pn_frame_in", BX0 + 12, 40, W - 10, H - 10, T - 1, T + 3, 2))
    parts.append(done(frame, silver, 0.4))
    parts += dots("pn_fd_t", BX0 + 9, H - 7.5, 26, 1, 4.0, 0.55, T + 1.6, dark)
    parts += dots("pn_fd_b", BX0 + 9, 37, 26, 1, 4.0, 0.55, T + 1.6, dark)
    ctl = body("pn_ctl", BX0, 0, W, 30 - gap, 0, T, 4, white, 0.8, [rr("pn_lcd_c", BX0 + 5, 5, BX0 + 37, 24, T - 1.2, T + 1, 1.5)])
    parts += [ctl, quad("pn_lcd", BX0 + 5.3, 5.3, BX0 + 36.7, 23.7, T - 1.1, lit("pn_lcd_m", "rd_glcd.png", 0.9))]
    for i in range(4):
        x0 = BX0 + 42 + i * 15
        parts.append(done(rr(f"pn_key{i}", x0, 6, x0 + 13, 23, T - 0.2, T + 2.4, 1.5), white, 0.4))
    parts.append(done(rr("pn_power", W - 20, 7, W - 6, 22, T - 0.2, T + 2.6, 2.5), red, 0.5))
    for x, y in ((3.5, 61.5), (44.5, 61.5), (3.5, H - 3.5), (44.5, H - 3.5), (BX0 + 3.5, 33.5), (W - 3.5, 33.5), (BX0 + 3.5, H - 3.5), (W - 3.5, H - 3.5)):
        parts.append(done(cy(f"pn_scr{x:.0f}{y:.0f}", x, y, 1.6, T - 0.2, T + 0.4, 24), chrome))
    cassette_at(BX0 + 12 + (W - 10 - BX0 - 12 - cs.W) / 2, 40 + (H - 10 - 40 - cs.H) / 2, 10.2)
    return dict(T=T, kind="cassette")


def ringdeck():
    """CA-T: analogue loading, digital display. A graphite slab, the cassette
    in a window on the left, a big round screen with a ring readout."""
    W, H, T = 176.0, 90.0, 20.0
    rd.D.update(W=W, H=H)
    cs.build(0.35)
    graphite = mat("rg_body", (0.06, 0.06, 0.065), metallic=0.6, rough=0.5)
    glass = mat("rg_glass", (1, 1, 1), rough=0.02, transmission=1.0, ior=1.5)
    alu = mat("rg_alu", (0.75, 0.76, 0.77), metallic=1.0, rough=0.25)
    CX, CY = 10.0, 13.1
    b = body("rg_body", 0, 0, W, H, 0, T, 10, graphite, 1.2, [rr("rg_well", CX - 2, CY - 2, CX + cs.W + 2, CY + cs.H + 2, 6, T + 1, 3),
                                                       cy("rg_scr_c", 141, 45, 31, T - 1.5, T + 1, 128)])
    parts = [b, done(rr("rg_glass", CX - 2, CY - 2, CX + cs.W + 2, CY + cs.H + 2, T - 1.6, T - 0.4, 3), glass)]
    parts.append(disc_quad("rg_screen", 141, 45, 29.5, T - 1.4, lit("rg_ring", "rd_ring.png", 1.2)))
    parts.append(done(ring("rg_bezel", 141, 45, 29.6, 31.4, T - 0.2, T + 1.2, 192), alu, 0.3))
    cassette_at(CX, CY, 6.2)
    return dict(T=T, kind="cassette")


# ---------------------------------------------------------------- CD readers
def turntable():
    """Vivia: a CD player treated as a turntable. A white plinth, an
    aluminium platter carrying the disc, an orange clamp, a straight pickup
    arm over the reading radius; a pill screen and a knob."""
    W, H, T = 190.0, 150.0, 20.0
    rd.D.update(W=W, H=H)
    cdm.build()
    white = mat("tt_white", (0.88, 0.87, 0.85), rough=0.35, coat=0.3)
    alu = md.brushed(mat("tt_alu", (0.8, 0.81, 0.82), metallic=1.0, rough=0.22, aniso=0.6), strength=0.12)
    orange = mat("tt_orange", (1.0, 0.32, 0.06), rough=0.3, coat=0.5)
    dark = mat("tt_dark", (0.02, 0.02, 0.022), rough=0.5)
    PC = (78.0, 75.0)
    parts = [body("tt_body", 0, 0, W, H, 0, T, 10, white, 1.2)]
    plat = cy("tt_platter", *PC, 63.0, T - 0.2, T + 4.0, 256); md.bevel(plat, 0.8, 3)
    parts.append(md.finish(plat, alu))
    parts.append(done(ring("tt_mat", *PC, 8.0, 61.0, T + 4.0, T + 4.6), dark))
    parts.append(done(cy("tt_clamp", *PC, 14.0, T + 6.0, T + 11.0, 96), orange, 1.2))
    # The arm: a pivot at the back right, a straight tube to a small sled.
    pv = (166.0, 128.0)
    parts.append(done(cy("tt_pivot", *pv, 9.0, T - 0.2, T + 9.0, 64), alu, 0.8))
    tip = (PC[0] + 34.0, PC[1] + 20.0)
    parts.append(tube("tt_arm", [(pv[0], pv[1], T + 8.0), (tip[0], tip[1], T + 8.0)], 2.2, alu))
    parts.append(done(rr("tt_sled", tip[0] - 4, tip[1] - 6, tip[0] + 4, tip[1] + 6, T + 6.4, T + 10.0, 1.2), dark, 0.4))
    parts.append(done(rr("tt_pill_c", 148, 20, 182, 32, T - 0.6, T + 0.02, 6), dark))
    parts.append(quad("tt_pill", 149, 21, 181, 31, T + 0.03, lit("tt_pill_m", "rd_pill_dots.png", 1.2)))
    parts.append(done(cy("tt_knob", 165, 56, 9.5, T - 0.2, T + 8, 96), alu, 0.8))
    cd_at(*PC, T + 4.6)
    return dict(T=T, kind="cd")


def sandwich():
    """SYITREN RM1: two clear acrylic plates held apart by metal corner posts;
    the disc clips onto an exposed hub and turns in full view."""
    W, H, T = 152.0, 152.0, 30.0
    rd.D.update(W=W, H=H)
    cdm.build()
    acrylic = mat("sw_acrylic", (0.97, 0.97, 0.99), rough=0.02, transmission=1.0, ior=1.49)
    steel = md.brushed(mat("sw_steel", (0.76, 0.77, 0.78), metallic=1.0, rough=0.24, aniso=0.5), strength=0.12)
    dark = mat("sw_dark", (0.02, 0.02, 0.022), rough=0.5)
    parts = [body("sw_base", 0, 0, W, H, 0, 6, 8, acrylic, 0.4), body("sw_top", 0, 0, W, H, T - 6, T, 8, acrylic, 0.4,
                                                                    [cy("sw_top_hole", W / 2, H / 2, 64.0, T - 7, T + 1, 192)])]
    for x, y in ((9, 9), (W - 9, 9), (9, H - 9), (W - 9, H - 9)):
        parts.append(done(cy(f"sw_post{x:.0f}{y:.0f}", x, y, 4.0, 6, T - 6, 48), steel, 0.4))
        parts.append(done(cy(f"sw_cap{x:.0f}{y:.0f}", x, y, 4.6, T, T + 1.6, 48), steel, 0.4))
    parts.append(done(cy("sw_motor", W / 2, H / 2, 14.0, 6, 14.0, 96), steel, 0.6))
    parts.append(done(cy("sw_hub", W / 2, H / 2, 7.3, 14.0, 17.2, 64), steel, 0.4))
    parts.append(done(rr("sw_strip", 30, 6.5, W - 30, 14, T - 0.2, T + 0.4, 3), dark))
    cd_at(W / 2, H / 2, 14.0)
    return dict(T=T + 1.6, kind="cd")


def wall():
    """Fukasawa's MUJI CD player: a square box on the wall, the disc turning
    on its face over a fine grille, a pull cord to start it. Seen face-on."""
    W, H, T = 172.0, 172.0, 40.0
    rd.D.update(W=W, H=H)
    cdm.build()
    white = mat("wl_white", (0.9, 0.89, 0.87), rough=0.45)
    grey = mat("wl_grey", (0.62, 0.62, 0.6), rough=0.6)
    steel = mat("wl_steel", (0.8, 0.8, 0.82), metallic=1.0, rough=0.25)
    cord = mat("wl_cord", (0.92, 0.92, 0.9), rough=0.8)
    parts = [body("wl_body", 0, 0, W, H, 0, T, 14, white, 2.0, [cy("wl_grille_c", W / 2, H / 2, 72.0, T - 1.2, T + 1, 192)])]
    parts.append(done(cy("wl_grille", W / 2, H / 2, 72.0, T - 1.25, T - 1.15, 192), grey))
    parts.append(done(cy("wl_hub", W / 2, H / 2, 7.2, T - 1.2, T + 3.4, 64), steel, 0.4))
    parts.append(tube("wl_cord", [(W - 22, 20, T - 2), (W - 22, -40, T - 2)], 0.9, cord))
    parts.append(done(cy("wl_pull", W - 22, -44, 3.2, T - 5, T + 1, 48), white, 0.8))
    cd_at(W / 2, H / 2, T + 2.2)
    return dict(T=T + 4, kind="cd")


DESIGNS = {"deck": deck, "pioner": pioner, "ringdeck": ringdeck, "turntable": turntable, "sandwich": sandwich, "wall": wall}


def render(name, cfg):
    md.studio()
    bpy.data.objects["studio_floor"].location.z = -0.0002
    sc = bpy.context.scene
    W, H, T = rd.D["W"], rd.D["H"], cfg["T"]
    big = max(W, H)
    extra = 1.32 if name == "wall" else 1.14
    dy = -18.0 if name == "wall" else 0.0
    top = md.camera("cam_top", (0, dy * MM, 0.6), (0, dy * MM, 0), ortho=big * extra * MM)
    k = big / 130.0
    hero = md.camera("cam_hero", (0.16 * k, -0.24 * k, 0.22 * k), (0.0, 0.004 * k, T * 0.4 * MM), lens=70, fstop=8)
    res_top = (1800, int(1800 * H / W)) if W >= H else (int(1800 * W / H), 1800)
    if name == "wall":
        res_top = (1600, 1800)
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
