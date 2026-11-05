# The new turntable (locked spec: design/fidelity/SPEC.md, 28 October 2026): blockout.
# Real dimensions, real parts, monochrome materials named for scene_nt.json; detail
# (markings, knurls, dot windows) comes after the blockout passes.
# Groups move together, each with its pivot as the origin (design/plate_export.py):
#   LS_MODEL=design/nt_model.py blender -b --python design/plate_export.py -- body platter boom carriage
import math

import bpy

PLATE_IMPORT = True
exec(open(r"C:/dev/listening-station/design/plate_model.py", encoding="utf-8").read())    # mat, disc_profile, record_profile, hardsurface

W, D = 640.0, 384.0                 # slab, plinth mm (x right, y back from the front edge)
FOOT_Z, BAND_Z, TOP = 6.0, 12.0, 40.0     # hidden feet, black band, frame top (13G)
SHOULDER = 0.8                      # machined step round the top edge (15M)
BREAK = 0.3                         # crisp edge break, anodised through (15K)
PLATE_IN, GAP = 18.0, 0.4           # plate inset and its shadow gap (13B, 15H)
PLATE_T = 6.0
REC_C = (205.0, 196.0)              # record centre
WELL_D, PLATTER_D = 312.0, 306.0    # machined tray and the platter in it
TOWER_C = (406.0, 196.0)            # cantilever tower, centred in the 91 mm between platter well and pocket (13 mm clear each side)
TOWER_STEPS = (64.0, 60.0, 56.0, 52.0)   # SPEC 2, 14H
BOOM_L, BOOM_W, BOOM_H = 165.0, 12.0, 8.0     # reaches r 60 (carriage at 141.5 from the pivot)
POCKET = (452.0, 66.0, 612.0, 352.0)    # control pocket x0, y0, x1, y1
STRIP = (452.0, 24.0, 612.0, 52.0)      # session strip window
SCREWS = [(10, 10), (630, 10), (10, 374), (630, 374), (160, 6), (320, 6), (480, 6), (160, 378), (320, 378), (480, 378)]

REC_Z = TOP + 7.5                   # record playing surface (platter 36-44, mat 1.5, record ~2)
BOOM_Z = REC_Z + 18.0               # boom underside
CARRIAGE = (22.0, 46.0, 14.0)       # along the boom, across, height


def C(x, y):
    return x - W / 2, y - D / 2


def M():
    """The monochrome library (14K): edition anodise, tiles 4 % lighter, black floors."""
    return dict(
        body=mat("anod_body", (0.80, 0.30, 0.09), 1.0, 0.42),
        tile=mat("anod_tile", (0.84, 0.34, 0.11), 1.0, 0.40),
        band=mat("band_black", (0.02, 0.02, 0.02), 0.0, 0.5),
        recess=mat("dark_recess", (0.03, 0.03, 0.03), 0.0, 0.6),
        chrome=mat("chrome", (0.92, 0.92, 0.91), 1.0, 0.06),
        steel=mat("bead_steel", (0.75, 0.75, 0.74), 1.0, 0.35),
        rubber=mat("rubber", (0.05, 0.05, 0.05), 0.0, 0.8),
        red=mat("accent", (1.0, 0.18, 0.08), 0.0, 0.4),
        led=mat("led_white", (1.0, 1.0, 1.0), 0.0, 0.3),
        frost=mat("frost_window", (0.95, 0.62, 0.45), 0.0, 0.55),
        time_dots=mat("dot_time", (0.95, 0.62, 0.45), 0.0, 0.55),     # live dot windows (14E): Godot draws them
        strip_dots=mat("dot_strip", (0.95, 0.62, 0.45), 0.0, 0.55),
    )


def tray(name, outer, pockets, z0, z1, mats, shoulder=0.0):
    """A slab with a rounded-rectangle outline and pockets cut into its top:
    outer and pocket paths are hardsurface paths; pockets = [(path, depth)].
    mats[0] on the outside, mats[1] on pocket walls and floors."""
    b = Builder()
    k = BREAK                       # 15K crisp break on every outer edge; the shoulder's outer corner gets 0.2 (15M)
    if shoulder:
        prof = [(k, z0), (0.0, z0 + k), (0.0, z1 - shoulder - 0.2), (0.2, z1 - shoulder), (shoulder, z1 - shoulder),
                (shoulder, z1 - k), (shoulder + k, z1)]
    else:
        prof = [(k, z0), (0.0, z0 + k), (0.0, z1 - k), (k, z1)]
    rings = b.sweep(outer, prof)
    b.mi = 1
    walls = [b.sweep(p, [(0.0, z1), (0.0, z1 - depth)]) for p, depth in pockets]
    for (p, depth), w in zip(pockets, walls):
        b.cap(w[-1], p, z1 - depth, up=True)
    b.mi = 0
    b.cap(rings[-1], _inset(outer, prof[-1][0]), z1, up=True, holes=[w[0] for w in walls], hole_paths=[p for p, _ in pockets])
    b.cap(rings[0], _inset(outer, k), z0, up=False)
    return b.finish(name, mats)


def rr(x0, y0, x1, y1, r):
    """Rounded rectangle path from plinth-mm corners."""
    (cx, cy) = C((x0 + x1) / 2, (y0 + y1) / 2)
    return rrect(cx, cy, x1 - x0, y1 - y0, r)


def disc(name, c, d, z0, z1, m, top_r=0.0):
    return revolved(name, disc_profile(d / 2, z0, z1, top_r=min(top_r, (z1 - z0) / 2.1)), *C(*c), m)


def pocket_tiles(m):
    """14A: two columns of tiles on 1.6 mm seams; rows from the back of the pocket."""
    x0, y0, x1, y1 = POCKET
    gap, margin = 1.6, 4.0
    cw = (x1 - x0 - 2 * margin - gap) / 2
    cols = [x0 + margin, x0 + margin + cw + gap]
    tiles, y = [], y1 - margin
    floor_z = TOP - 3.0
    parts = []
    for row, h in (("time", 62.0), ("keys", 64.0), ("knobs", 78.0), ("fader", None)):
        h = h or (y - (y0 + margin))
        spans = [(cols[0], cols[1] + cw)] if row in ("time", "fader") else [(c, c + cw) for c in cols]
        for i, (a, b2) in enumerate(spans):
            tiles.append((row, i, a, y - h, b2, y))
        y -= h + gap
    for row, i, a, b0, b2, b1 in tiles:
        parts.append(solid(f"tile_{row}_{i}", rr(a, b0, b2, b1, 4.0), floor_z, TOP, top_r=0.6, mat=m["tile"]))
        parts.append(disc(f"tile_led_{row}_{i}", (b2 - 9, b1 - 9), 2.4, TOP - 0.1, TOP + 0.05, m["led"] if (row, i) in (("time", 0), ("knobs", 1), ("fader", 0)) else m["recess"]))
        cx, cy = (a + b2) / 2, (b0 + b1) / 2
        if row == "time":
            box = (*C(a + 8, b0 + 8), *C(b2 - 22, b1 - 8))
            parts.append(solid("time_window", rr(a + 8, b0 + 8, b2 - 22, b1 - 8, 2.0), TOP - 0.6, TOP + 0.01, mat=m["time_dots"], uv_box=box))
        elif row == "keys":
            parts.append(disc(f"key_{i}", (cx, cy), 42, TOP, TOP + 9, m["tile"], top_r=2.0))
            if i == 1:
                parts.append(disc("play_dot", (cx, cy), 7, TOP + 9, TOP + 9.1, m["red"]))
        elif row == "knobs":
            parts.append(disc(f"knob_base_{i}", (cx, cy), 54, TOP - 0.4, TOP + 0.2 + (3.8 if i else 0), m["tile"], top_r=0.6))
            if i == 0:     # Speed: a bar across the disc
                parts.append(solid("speed_bar", rrect(*C(cx, cy), 40, 12, 6), TOP + 0.2, TOP + 10, top_r=2.0, mat=m["tile"]))
            else:          # Volume: the finger dimple, drawn as a dark disc for now
                parts.append(disc("volume_dimple", (cx - 15, cy), 20, TOP + 4.0, TOP + 4.05, m["recess"]))
        elif row == "fader":
            parts.append(solid("fader_slot", rr(cx - 47, cy - 1.5, cx + 47, cy + 1.5, 1.5), TOP - 0.2, TOP + 0.02, mat=m["recess"]))
            parts.append(solid("fader_cap", rrect(*C(cx - 20, cy), 8, 22, 4), TOP, TOP + 7, top_r=2.0, mat=m["tile"]))
    return parts


def build_body():
    m = M()
    parts = [disc(f"foot_{i}", c, 30, 0.0, FOOT_Z, m["rubber"]) for i, c in enumerate(((46, 46), (594, 46), (46, 338), (594, 338)))]
    parts.append(solid("band", rr(3, 3, W - 3, D - 3, 13.0), FOOT_Z, BAND_Z, mat=m["band"]))
    plate_open = rr(PLATE_IN - GAP, PLATE_IN - GAP, W - PLATE_IN + GAP, D - PLATE_IN + GAP, 12.4)
    parts.append(tray("frame", rr(0, 0, W, D, 16.0), [(plate_open, PLATE_T + 2.0)], BAND_Z, TOP, [m["body"], m["recess"]], shoulder=SHOULDER))
    well = circle(*C(*REC_C), WELL_D / 2)
    pocket = rr(*POCKET, 8.0)
    strip = rr(*STRIP, 4.0)
    parts.append(tray("plate", rr(PLATE_IN, PLATE_IN, W - PLATE_IN, D - PLATE_IN, 12.0), [(well, 8.0), (pocket, 3.0), (strip, 1.0)],
                      TOP - PLATE_T, TOP, [m["tile"], m["recess"]]))
    box = (*C(STRIP[0] + 3, STRIP[1] + 3), *C(STRIP[2] - 3, STRIP[3] - 3))
    parts.append(solid("strip_window", rr(STRIP[0] + 3, STRIP[1] + 3, STRIP[2] - 3, STRIP[3] - 3, 2.0), TOP - 1.0, TOP - 0.2, mat=m["strip_dots"], uv_box=box))
    parts += pocket_tiles(m)
    # the tower's fixed stepped rings (14H), the boom hub turns on top
    z = TOP
    for i, d in enumerate(TOWER_STEPS[:3]):
        h = (BOOM_Z - TOP - 6.0) if i == 0 else 3.0
        parts.append(disc(f"tower_{i}", TOWER_C, d, z, z + h, m["steel"] if i else m["body"], top_r=0.3))
        z += h
    # status rail LEDs (14I) and the clocked Torx on the frame (13A, 15H)
    for i, y in enumerate((300, 240, 170, 80)):
        parts.append(disc(f"rail_led_{i}", (631, y), 2.0, TOP - 0.1, TOP + 0.05, m["led"] if i < 2 else m["recess"]))
    for i, c in enumerate(SCREWS):
        parts.append(disc(f"screw_{i}", c, 4.7, TOP - 0.2, TOP + 0.01, m["steel"]))
        parts.append(disc(f"screw_socket_{i}", c, 1.8, TOP + 0.01, TOP + 0.02, m["recess"]))
    # the glowing grille on the front margin (14J): 4 x 24 holes, read as dark dots in Lit
    for r in range(4):
        for k in range(24):
            parts.append(disc(f"grille_{r}_{k}", (W - 20 - k * 4.0, 3.0 + r * 4.0), 2.2, TOP - 0.3, TOP + 0.01, m["recess"]))
    return {"pivot": (0.0, 0.0, 0.0), "parts": parts}


def build_platter():
    m = M()
    cx, cy = C(*REC_C)
    parts = [revolved("platter", disc_profile(PLATTER_D / 2, TOP - 6.0, TOP + 4.0, top_r=0.8, bottom_r=0.4), cx, cy, m["steel"])]
    parts.append(revolved("mat", disc_profile(RECORD_D / 2 - 2, TOP + 4.0, TOP + 5.5, top_r=0.3), cx, cy, m["rubber"]))
    rec_z = TOP + 5.5
    parts.append(revolved("record", [(r, rec_z + z, s) for r, z, s in record_profile()], cx, cy,
                          [mat("vinyl", (0.008, 0.008, 0.008), 0.0, 0.35), mat("vinyl_land", (0.008, 0.008, 0.008), 0.0, 0.08)]))
    lab_z = rec_z + 1.9
    parts.append(revolved("label", disc_profile(LABEL_D / 2, lab_z, lab_z + 0.08), cx, cy, mat("label_print", image="rd_tt_label.png"),
                          uv_box=(cx - LABEL_D / 2, cy - LABEL_D / 2, cx + LABEL_D / 2, cy + LABEL_D / 2)))
    parts.append(revolved("spindle", [(0.0, lab_z), (3.6, lab_z)] + arc(2.6, lab_z + 11, 1.0, 0, 90) + [(0.0, lab_z + 12)], cx, cy, m["chrome"]))
    return {"pivot": (cx, cy, TOP), "parts": parts}


def build_boom():
    """Hub on the tower and the boom, pointing along +x at rotation 0 (the
    driver turns it to the record; the carriage rides it)."""
    m = M()
    tx, ty = C(*TOWER_C)
    parts = [revolved("hub", disc_profile(TOWER_STEPS[3] / 2, BOOM_Z - 6.0, BOOM_Z + BOOM_H + 1.0, top_r=0.8), tx, ty, m["steel"])]
    parts.append(revolved("hub_dish", disc_profile(13.0, BOOM_Z + BOOM_H + 1.0, BOOM_Z + BOOM_H + 1.05), tx, ty, m["recess"]))
    parts.append(solid("boom", rrect(tx + BOOM_L / 2, ty, BOOM_L, BOOM_W, BOOM_W / 2 - 0.01), BOOM_Z, BOOM_Z + BOOM_H, top_r=2.0, bottom_r=2.0, mat=m["body"]))
    return {"pivot": (tx, ty, TOP), "parts": parts}


def build_carriage():
    """The stadium carriage, centred on its stylus (origin), riding the boom."""
    m = M()
    a, c, h = CARRIAGE
    z0 = BOOM_Z - 4.0
    parts = [solid("carriage", rrect(0, 0, a, c, a / 2 - 0.01), z0, z0 + h, top_r=3.0, bottom_r=1.0, mat=m["tile"])]
    parts.append(solid("stylus_window", rrect(0, 0, 6, 10, 1.5), z0 + h, z0 + h + 0.05, mat=m["frost"]))
    parts.append(disc("carriage_led", (W / 2, D / 2 + 17), 2.4, z0 + h, z0 + h + 0.06, m["led"]))
    parts.append(revolved("stylus_body", disc_profile(2.0, REC_Z + 1.0, z0, top_r=0.2), 0, 0, m["recess"]))
    parts.append(revolved("stylus_tip", disc_profile(0.4, REC_Z, REC_Z + 1.0), 0, 0, m["chrome"]))
    return {"pivot": (0.0, 0.0, TOP), "parts": parts}


GROUPS = {"body": build_body, "platter": build_platter, "boom": build_boom, "carriage": build_carriage}
