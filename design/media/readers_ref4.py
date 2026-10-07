# Reader blockouts, CD and Cassette as hybrids (owner, 7 October 2026: cross
# any references, not only those about the medium). Each docstring names the
# kept cards it crosses. Media: cd_model.py, cassette_model.py (measured).
#
#   blender -b --python design/media/readers_ref4.py -- [preview] [r=dial] ...

import importlib.util
import math
import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("r3", os.path.join(HERE, "readers_ref3.py"))
r3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r3)
r2, rf, rm, rd, md = r3.r2, r3.rf, r3.rm, r3.rd, r3.md
cs, cdm = rf.cs, rf.cdm
MM = md.MM
A, rr, cy, ring, quad, lit, body, done, tube = rd.A, rd.rr, rd.cy, rd.ring, rd.quad, rd.lit, rd.body, rd.done, rd.tube
mat, dots, glow, box, hcyl, sphere = rm.mat, rm.dots, rf.glow, r3.box, r3.hcyl, r2.sphere
ARGS = rf.ARGS
TRACKS = [262, 247, 231, 198, 305, 214, 276, 189, 341, 258, 233, 294]  # Telemetry, seconds


# ---------------------------------------------------------------- CD readers
def dial():
    """Hybrid. Form: the Swiss railway clock (kept card, Hans Hilfiker): the
    spinning disc is the face, a white enamel ring carries one index per
    track round the album's length, a black hand points at the current
    track and Hilfiker's red paddle sweeps the time. Screen: a seven-segment
    track window at three o'clock (kept seven-segment card). Material:
    brushed steel bezel, a crown at twelve for play."""
    R = 104.0
    W = H = 2 * R
    rd.D.update(W=W, H=H)
    cdm.build()
    enamel = mat("dl_enamel", (0.9, 0.9, 0.88), rough=0.15, coat=1.0)
    black = mat("dl_black", (0.01, 0.01, 0.012), rough=0.3, coat=0.5)
    red = mat("dl_red", (0.8, 0.03, 0.02), rough=0.3, coat=0.6)
    steel = md.brushed(mat("dl_steel", (0.8, 0.8, 0.82), metallic=1.0, rough=0.2, aniso=0.6), strength=0.1)
    C = (R, R)
    T = 20.0
    parts = [done(cy("dl_body", *C, R - 4, 0, T, 256), enamel, 1.0)]
    md.cut(parts[0], cy("dl_well", *C, 62.0, 10, T + 1, 256))
    parts.append(done(cy("dl_wellf", *C, 62.0, 9.8, 10.1, 256), black))
    parts.append(done(ring("dl_bezel", *C, R - 5, R, 0, T + 4, 256), steel, 1.2))
    tot, acc = sum(TRACKS), 0
    for i, t in enumerate(TRACKS):
        a = math.pi / 2 - 2 * math.pi * acc / tot
        acc += t
        parts.append(box(f"dl_idx{i}", C[0] + 82 * math.cos(a), C[1] + 82 * math.sin(a), T + 0.3, 16, 3.2, 0.8, a, black))
    for k in range(60):
        a = math.pi / 2 - 2 * math.pi * k / 60
        if abs(math.cos(a)) > 0.985 and math.cos(a) > 0:
            continue  # leave three o'clock for the track window
        parts.append(box(f"dl_min{k}", C[0] + 93 * math.cos(a), C[1] + 93 * math.sin(a), T + 0.2, 4, 1.0, 0.5, a, black))
    parts.append(done(rr("dl_date_b", C[0] + 64, C[1] - 7, C[0] + 86, C[1] + 7, T - 0.2, T + 0.5, 1.5), black))
    parts.append(quad("dl_date", C[0] + 65, C[1] - 6, C[0] + 85, C[1] + 6, T + 0.55, lit("dl_7seg", "rd_7seg.png", 1.4), uv=((0.03, 0.1), (0.36, 0.1), (0.36, 0.9), (0.03, 0.9))))
    pos = (sum(TRACKS[:2]) + 112) / tot          # track 3, 1:52 in
    ah = math.pi / 2 - 2 * math.pi * pos
    parts.append(box("dl_hand", C[0] + 36 * math.cos(ah), C[1] + 36 * math.sin(ah), T + 6, 84, 6, 1.4, ah, black))
    asec = math.pi / 2 - 2 * math.pi * (52 / 60)
    parts.append(box("dl_sec", C[0] + 30 * math.cos(asec), C[1] + 30 * math.sin(asec), T + 8, 76, 1.6, 1.0, asec, red))
    parts.append(done(cy("dl_paddle", C[0] + 64 * math.cos(asec), C[1] + 64 * math.sin(asec), 6.5, T + 7.5, T + 8.5, 64), red))
    parts.append(done(cy("dl_cap", *C, 5.0, 12, T + 9, 48), black, 0.6))
    parts.append(hcyl("dl_crown", C[0], H + 4, T / 2, 6.0, 12, math.pi / 2, steel))
    rm.cd_at(*C, 11.0)
    return dict(T=T + 9, floor=(0.32, 0.34, 0.38))


def prism():
    """Hybrid. Material: a slab of tinted glass (your tinted-glass card) with
    the disc turning in a cavity inside it, beside a bead-blasted titanium
    spine (the titanium material study). Light: a showroom strip along the
    glass edge (the kept strip lighting study). Screen: the phosphor Scope
    mode (kept phosphor screen); a knurled knob and toggles."""
    W, H, T = 262.0, 180.0, 34.0
    rd.D.update(W=W, H=H)
    cdm.build()
    glass = mat("pr_glass", (0.55, 0.72, 0.72), rough=0.03, transmission=1.0, ior=1.5)
    ti = mat("pr_ti", (0.5, 0.5, 0.52), metallic=1.0, rough=0.48)
    dark = mat("pr_dark", (0.015, 0.015, 0.017), rough=0.3)
    strip = glow("pr_strip", (0.85, 0.95, 1.0), 9.0)
    C = (100.0, 90.0)
    parts = [body("pr_glass", 0, 0, 196, H, 0, T, 4, glass, 0.4, [cy("pr_cav", *C, 63.0, 12, 22, 256)])]
    parts.append(done(rr("pr_strip", 6, 2, 190, 4.5, 1.5, 3.5, 1), strip))
    parts.append(done(cy("pr_hub", *C, 7.2, 0.5, 14.6, 64), ti, 0.4))
    parts.append(body("pr_spine", 198, 0, W, H, 0, T + 2, 4, ti, 1.0, [rr("pr_scr_c", 204, 106, 256, 158, T + 0.8, T + 3, 3)]))
    parts.append(quad("pr_scope", 204.3, 106.3, 255.7, 157.7, T + 0.9, lit("pr_scope_m", "rd_scope.png", 1.4)))
    k = cy("pr_knob", 230, 58, 16.0, T + 1.8, T + 12, 128)
    for j in range(40):
        a = 2 * math.pi * j / 40
        md.cut(k, cy(f"pr_kn{j}", 230 + 16.3 * math.cos(a), 58 + 16.3 * math.sin(a), 0.8, T + 3, T + 13, 8))
    parts.append(done(k, ti, 0.6))
    for i, x in enumerate((214.0, 230.0, 246.0)):
        parts.append(done(rr(f"pr_tog{i}", x - 2, 18, x + 2, 30, T + 1.8, T + 6, 1), dark, 0.3))
    t = md.text("pr_name", "TELEMETRY", 0, 0, 0, 5.0, 0.2, "CENTER"); t.location = A(230, 166, T + 1.9); parts.append(md.finish(t, dark))
    rm.cd_at(*C, 14.6)
    return dict(T=T + 12, floor=(0.03, 0.03, 0.035))


def totem():
    """Hybrid. Form: the Brionvega Totem (kept Brionvega card), a cube whose
    speaker halves swing open on corner hinges. Colour: one orange lacquer
    (your single-colour objects). Screen: a cyan VFD strip. The disc lies in
    the cube's top under a chrome clamp."""
    W, H, T = 180.0, 180.0, 60.0
    rd.D.update(W=W, H=H)
    cdm.build()
    lac = mat("tt_lacquer", (0.85, 0.22, 0.03), rough=0.18, coat=1.0)
    dark = mat("tt_dark", (0.02, 0.02, 0.022), rough=0.4)
    chrome = mat("tt_chrome", (0.9, 0.9, 0.92), metallic=1.0, rough=0.08)
    C = (W / 2, 100.0)
    parts = [body("tt_cube", 0, 0, W, H, 0, T, 6, lac, 1.4, [cy("tt_well", *C, 63.0, T - 10, T + 1, 256), rr("tt_vfd_c", 20, 10, 160, 26, T - 1.2, T + 1, 3)])]
    parts.append(done(cy("tt_wellf", *C, 63.0, T - 10.2, T - 9.8, 256), dark))
    parts.append(quad("tt_vfd", 20.3, 10.3, 159.7, 25.7, T - 1.1, lit("tt_vfd_m", "rd_vfd.png", 1.4)))
    parts.append(done(cy("tt_clamp", *C, 16.0, T - 8.6, T - 4, 96), chrome, 1.0))
    # The wings: each hinged at a back corner and swung open 40 degrees.
    for side, (hx, sgn) in enumerate(((0.0, 1), (W, -1))):
        rot, D = -sgn * math.radians(40), 40.0
        ca, sa = math.cos(rot), math.sin(rot)
        rot2 = lambda u, v: (hx + u * ca - v * sa, H + u * sa + v * ca)   # about the back corner
        cx, cyy = rot2(-sgn * D / 2, -H / 2)
        parts.append(box(f"tt_wing{side}", cx, cyy, T / 2, D, H, T, rot, lac))
        for i in range(5):
            for j in range(24):
                x, y = rot2(-sgn * (6 + i * 7), -10 - j * 6.8)
                parts.append(md.finish(cy(f"tt_g{side}_{i}_{j}", x, y, 1.5, T - 0.4, T + 0.05, 16), dark))
    for i, x in enumerate((24.0, W - 24)):
        parts.append(done(cy(f"tt_knob{i}", x, H - 24, 9.0, T - 0.2, T + 8, 64), chrome, 1.0))
    rm.cd_at(*C, T - 9.8)
    return dict(T=T + 8, floor=(0.86, 0.83, 0.76), frame=(2.7, -30.0))


# ---------------------------------------------------------------- cassette readers
def algol():
    """Hybrid. Form: the Brionvega Algol (kept Brionvega card), red lacquer,
    a pillowed screen of glass, the chrome handle folded back. The cassette
    lies under the pillow where the picture tube was. Screen: the phosphor
    Scope mode in the control column; three knobs."""
    W, H, T = 200.0, 160.0, 50.0
    rd.D.update(W=W, H=H)
    cs.build(0.35)
    red = mat("al_red", (0.7, 0.05, 0.03), rough=0.2, coat=1.0)
    grey = mat("al_grey", (0.12, 0.12, 0.13), rough=0.4)
    glass = mat("al_glass", (0.92, 0.94, 0.95), rough=0.02, transmission=1.0, ior=1.5)
    chrome = mat("al_chrome", (0.9, 0.9, 0.92), metallic=1.0, rough=0.06)
    CX, CY = 20.0, 64.0
    parts = [body("al_body", 0, 0, W, H, 0, T, 22, red, 2.0, [rr("al_well", CX - 8, CY - 8, CX + cs.W + 8, CY + cs.H + 8, T - 16, T + 1, 12),
                                                         rr("al_col_c", 146, 14, 190, 146, T - 2, T + 1, 8)])]
    pillow = rr("al_pillow", CX - 8, CY - 8, CX + cs.W + 8, CY + cs.H + 8, T - 3, T + 3, 12)
    parts.append(done(pillow, glass, 2.6))
    parts.append(done(rr("al_col", 146, 14, 190, 146, T - 2.2, T - 1.8, 8), grey))
    parts.append(quad("al_scope", 150, 100, 186, 136, T - 1.75, lit("al_scope_m", "rd_scope.png", 1.4)))
    for i, y in enumerate((30.0, 54.0, 78.0)):
        parts.append(done(cy(f"al_knob{i}", 168, y, 8.0, T - 2, T + 6, 64), chrome, 1.0))
    parts.append(done(rr("al_btn", 30, 18, 120, 40, T - 0.2, T + 3, 8), grey, 1.0))
    parts.append(tube("al_handle", [(24, H - 6, T - 12), (24, H + 34, T + 4), (176, H + 34, T + 4), (176, H - 6, T - 12)], 3.4, chrome))
    rm.cassette_at(CX, CY, T - 16 + 0.2)
    return dict(T=T + 6, floor=(0.86, 0.83, 0.76), frame=(1.3, 10.0))


def lagonda():
    """Hybrid. Form and screens: the Aston Martin Lagonda dash (kept card),
    a long wedge of black glass with red LED counters and flush touch keys
    labelled in white. Materials: brushed aluminium rails and a tan leather
    base. The cassette lies under smoked glass in the middle."""
    W, H, T = 330.0, 150.0, 26.0
    rd.D.update(W=W, H=H)
    cs.build(0.35)
    leather = mat("lg_leather", (0.4, 0.2, 0.09), rough=0.75)
    black = mat("lg_black", (0.006, 0.006, 0.007), rough=0.04, coat=1.0)
    alu = md.brushed(mat("lg_alu", (0.8, 0.8, 0.82), metallic=1.0, rough=0.22, aniso=0.6), strength=0.1)
    smoke = mat("lg_smoke", (0.35, 0.35, 0.37), rough=0.02, transmission=1.0, ior=1.5)
    white = mat("lg_white", (0.9, 0.9, 0.88), rough=0.4)
    keyled = glow("lg_keyled", (1.0, 0.12, 0.05), 3.0)
    CX, CY = (W - cs.W) / 2, 50.0
    parts = [body("lg_base", -4, -4, W + 4, H + 4, 0, 10, 12, leather, 1.0)]
    parts.append(body("lg_glass", 0, 0, W, H, 10, T, 8, black, 0.6, [rr("lg_well", CX - 3, CY - 3, CX + cs.W + 3, CY + cs.H + 3, 11, T + 1, 4)]))
    parts.append(done(rr("lg_smoke", CX - 3.4, CY - 3.4, CX + cs.W + 3.4, CY + cs.H + 3.4, T - 1.6, T - 0.6, 4), smoke))
    for y in (6.0, H - 10):
        parts.append(done(rr(f"lg_rail{y:.0f}", 6, y, W - 6, y + 4, T - 0.2, T + 0.8, 2), alu, 0.4))
    parts.append(quad("lg_led", 14, 70, 100, 96, T + 0.05, lit("lg_led_m", "rd_7seg.png", 1.4)))
    t = md.text("lg_l1", "TRACK      TIME", 0, 0, 0, 4.0, 0.1, "LEFT"); t.location = A(16, 100, T); parts.append(md.finish(t, white))
    labels = ["PLAY", "STOP", "REW", "FF", "SIDE", "EJECT"]
    for i, lab in enumerate(labels):
        x, y = 232 + (i % 2) * 44, 74 - (i // 2) * 24
        parts.append(done(rr(f"lg_key{i}", x, y, x + 40, y + 20, T - 0.2, T + 0.3, 2), mat(f"lg_k{i}", (0.03, 0.03, 0.035), rough=0.2)))
        t = md.text(f"lg_kt{i}", lab, 0, 0, 0, 4.2, 0.1, "LEFT"); t.location = A(x + 4, y + 7, T + 0.3); parts.append(md.finish(t, white))
        parts.append(done(cy(f"lg_kd{i}", x + 34, y + 10, 1.4, T + 0.25, T + 0.4, 16), keyled if i == 0 else white))
    t = md.text("lg_title", "TELEMETRY  -  THE LUNAR CHOIR", 0, 0, 0, 5.0, 0.1, "LEFT"); t.location = A(14, 40, T); parts.append(md.finish(t, white))
    rm.cassette_at(CX, CY, 11.2)
    return dict(T=T + 1, floor=(0.1, 0.07, 0.05))


def monolith():
    """Hybrid. Form: the monolith of 2001 (kept card), a glossy black slab
    in 1:4:9 proportion. Mechanism: HAL's red eye as the play button.
    Screen: a 2001-style white readout. The cassette sits in a window near
    the top; stark white ground."""
    k = 36.0
    W, H, T = 4 * k, 9 * k, k
    rd.D.update(W=W, H=H)
    cs.build(0.35)
    black = mat("mo_black", (0.004, 0.004, 0.005), rough=0.05, coat=1.0)
    glass = mat("mo_glass", (0.9, 0.9, 0.92), rough=0.02, transmission=1.0, ior=1.5)
    chrome = mat("mo_chrome", (0.85, 0.85, 0.87), metallic=1.0, rough=0.1)
    eye = glow("mo_eye", (1.0, 0.08, 0.02), 6.0)
    lens = mat("mo_lens", (0.05, 0.0, 0.0), rough=0.02, transmission=0.6, ior=1.6)
    CX, CY = (W - cs.W) / 2, H - 100.0
    parts = [body("mo_slab", 0, 0, W, H, 0, T, 2, black, 0.8, [rr("mo_well", CX - 3, CY - 3, CX + cs.W + 3, CY + cs.H + 3, T - 14, T + 1, 3),
                                                          rr("mo_scr_c", 22, 120, W - 22, 196, T - 1, T + 1, 2)])]
    parts.append(done(rr("mo_glass", CX - 3.4, CY - 3.4, CX + cs.W + 3.4, CY + cs.H + 3.4, T - 1.6, T - 0.6, 3), glass))
    parts.append(quad("mo_screen", 22.3, 120.3, W - 22.3, 195.7, T - 0.9, lit("mo_hal", "rd_hal.png", 1.1)))
    E = (W / 2, 60.0)
    parts.append(done(ring("mo_eye_r", *E, 22.0, 28.0, T - 0.2, T + 3, 128), chrome, 0.8))
    parts.append(done(cy("mo_eye_g", *E, 22.0, T - 4, T - 2, 128), eye))
    parts.append(sphere("mo_lens", E[0], E[1], T - 14, 22.6, lens))
    rm.cassette_at(CX, CY, T - 14 + 0.2)
    return dict(T=T + 3, floor=(0.92, 0.92, 0.92))


DESIGNS = {"dial": dial, "prism": prism, "totem": totem, "algol": algol, "lagonda": lagonda, "monolith": monolith}


if __name__ == "__main__":
    names = [a[2:] for a in ARGS if a.startswith("r=")] or list(DESIGNS)
    for name in names:
        md.PREVIEW = cs.md.PREVIEW = cdm.md.PREVIEW = rf.PREVIEW
        cfg = DESIGNS[name]()
        print(name, "body mm: %.0f x %.0f" % (rd.D["W"], rd.D["H"]), flush=True)
        rf.render(name, cfg)
