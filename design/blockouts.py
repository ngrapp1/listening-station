# Listening Station: blockouts of every face, to judge the whole family before
# any one face is detailed (owner, 5 October 2026). Simple forms only.
#   exec(open(r"C:/dev/listening-station/design/blockouts.py").read())
#   render_all(r"C:/some/folder")
#
# Two family approaches are drawn:
#   modular   one plinth whose left bay swaps a module per face; the right
#             column (screen, dial, dot grille) stays.
#   separate  Lathe, Needle and Plate as instruments of their own.
# And one theme strip: the Cover in four material themes, filled by role
# (body, accent, polished, glass, ink, emissive, ground).

import math
import os
import bpy

NO_BUILD = True
exec(open(r"C:/dev/listening-station/design/instrument_model.py").read())

BAY = (0.0, 0.0, 470.0, 384.0)   # modular bay: the left part of the plinth

THEMES = {
    "silver": dict(body=((0.80, 0.80, 0.79), 1.0, 0.42), accent=((0.60, 0.60, 0.60), 1.0, 0.30), polished=((0.92, 0.92, 0.91), 1.0, 0.08),
                   glass=((0.004, 0.004, 0.004), 0.0, 0.05), ink=(0.95, 0.95, 0.92), emissive=(1.0, 0.03, 0.01), ground=(0.035, 0.035, 0.035)),
    "graphite": dict(body=((0.07, 0.07, 0.075), 1.0, 0.45), accent=((0.16, 0.16, 0.17), 1.0, 0.35), polished=((0.70, 0.70, 0.72), 1.0, 0.10),
                     glass=((0.003, 0.003, 0.003), 0.0, 0.05), ink=(0.92, 0.92, 0.90), emissive=(1.0, 0.03, 0.01), ground=(0.012, 0.012, 0.012)),
    "royal": dict(body=((0.025, 0.05, 0.26), 1.0, 0.30), accent=((0.80, 0.60, 0.28), 1.0, 0.22), polished=((0.90, 0.74, 0.44), 1.0, 0.07),
                  glass=((0.003, 0.004, 0.012), 0.0, 0.05), ink=(1.0, 0.86, 0.62), emissive=(1.0, 0.70, 0.25), ground=(0.008, 0.010, 0.025)),
    "deco": dict(body=((0.95, 0.55, 0.66), 0.0, 0.45), accent=((0.98, 0.80, 0.12), 0.0, 0.35), polished=((0.15, 0.72, 0.68), 0.6, 0.20),
                 glass=((0.02, 0.02, 0.10), 0.0, 0.05), ink=(1.0, 0.95, 0.30), emissive=(1.0, 0.25, 0.10), ground=(0.96, 0.90, 0.78)),
}


def role_materials(theme):
    t = THEMES[theme]
    m = {}
    for role in ("body", "accent", "polished", "glass"):
        col, metal, rough = t[role]
        m[role] = material(f"{theme}_{role}", col, metallic=metal, rough=rough)
    m["dark"] = material(f"{theme}_dark", tuple(c * 0.08 for c in t["body"][0]), rough=0.6)
    m["ink"] = material(f"{theme}_ink", t["ink"], rough=0.5, emission=(t["ink"], 1.5))
    m["emissive"] = material(f"{theme}_emissive", t["emissive"], rough=0.5, emission=(t["emissive"], 3.0))
    m["vinyl"] = material(f"{theme}_vinyl", (0.008, 0.008, 0.008), rough=0.3, coat=0.3)
    m["label"] = material(f"{theme}_label", (0.70, 0.28, 0.10), rough=0.6)
    m["ground"] = material(f"{theme}_ground", t["ground"], rough=0.9)
    return m


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def studio(m, width_mm=PLINTH_W, centre=(PLINTH_W / 2, PLINTH_D / 2)):
    """Top-down orthographic camera, one large soft light, ground."""
    bpy.ops.object.camera_add(location=(P(*centre).x, P(*centre).y, 1.2))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = width_mm * MM * 1.12
    bpy.context.scene.camera = cam
    bpy.ops.object.light_add(type="AREA", location=(-0.45, 0.55, 0.9))
    key = bpy.context.active_object
    key.data.shape = "DISK"
    key.data.size = 1.6
    key.data.energy = 150
    key.rotation_euler = (math.radians(-28), math.radians(-24), 0)
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.02, 0.02, 0.02, 1.0)
    bg.inputs["Strength"].default_value = 0.15
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, -0.001))
    link(bpy.context.active_object, m["ground"])


# ---------------------------------------------------------------- the frame

def modular_frame(m):
    """Plinth, panels and the persistent right column: screen, dial, dot grille."""
    top = PLINTH_H
    rounded_box("base", 0, 0, PLINTH_W, PLINTH_D, 0, top - 4, PLINTH_R, m["accent"], edge=1.5)
    g = PANEL_GAP / 2
    rounded_box("bay", g, g, COLUMN_X - g, PLINTH_D - g, top - 4, top, 6, m["body"])
    rounded_box("column_top", COLUMN_X + g, STRIP_Y + g, PLINTH_W - g, PLINTH_D - g, top - 4, top, 6, m["body"])
    rounded_box("column_low", COLUMN_X + g, g, PLINTH_W - g, STRIP_Y - g, top - 4, top, 6, m["body"])
    x0, x1 = DISPLAY_C[0] - DISPLAY_W / 2, DISPLAY_C[0] + DISPLAY_W / 2
    y0, y1 = DISPLAY_C[1] - DISPLAY_D / 2, DISPLAY_C[1] + DISPLAY_D / 2
    rounded_ring("bezel", x0 - 7, y0 - 7, x1 + 7, y1 + 7, 7, top, top + 2, DISPLAY_W / 2 + 7, m["polished"], edge=0.8)
    rounded_box("screen", x0, y0, x1, y1, top + 0.4, top + 1.2, DISPLAY_W / 2, m["glass"], edge=0.3)
    for k, h in enumerate((0.55, 0.40, 0.30)):
        rounded_box(f"ink_{k}", x0 + 10, y0 + 40 - k * 9, x0 + 10 + (DISPLAY_W - 20) * h * 1.6, y0 + 43 - k * 9, top + 1.25, top + 1.3, 1, m["ink"], edge=0)
    cylinder("dial", DIAL_C, DIAL_D, top, top + 14, m["polished"], edge=1.4)
    dot_grille(m, (482, 14, 628, 102), top)


def dot_grille(m, rect, top, pitch=4.2, hole=2.0):
    """Minimal perforated grille: a hex grid of holes in a recessed plate."""
    x0, y0, x1, y1 = rect
    rounded_box("grille_plate", x0, y0, x1, y1, top - 0.6, top + 0.2, 8, m["accent"], edge=0.4)
    row = 0
    y = y0 + 6
    while y < y1 - 5:
        x = x0 + 6 + (pitch / 2 if row % 2 else 0)
        while x < x1 - 5:
            cylinder("hole", (x, y), hole, top + 0.15, top + 0.25, m["dark"], edge=0, verts=12)
            x += pitch
        y += pitch * math.sqrt(3) / 2
        row += 1


# --------------------------------------------------------------- the faces

def face_cover(m, top=PLINTH_H, sleeve=False):
    cylinder("platter", PLATTER_C, PLATTER_D, top + 2, top + PLATTER_H - 3, m["polished"], edge=1.2)
    lathe("record", RECORD_PROFILE, PLATTER_C, top + PLATTER_H - 1.5, m["vinyl"])
    cylinder("label", PLATTER_C, LABEL_D, top + PLATTER_H + 0.4, top + PLATTER_H + 0.5, m["label"], edge=0)
    cylinder("pivot", PIVOT_C, 46, top, top + 12, m["accent"], edge=0.8)
    if sleeve:
        # Sleeve: the record half out of its jacket, arm at rest.
        rounded_box("sleeve", PLATTER_C[0] - 175, PLATTER_C[1] - 158, PLATTER_C[0] + 140, PLATTER_C[1] + 158, top + PLATTER_H + 1, top + PLATTER_H + 4, 2, m["label"], edge=0.6)
        tube_curve("arm", [PIVOT_C, (PIVOT_C[0] - 20, PIVOT_C[1] - 220)], top + 24, 4, m["polished"])
    else:
        t = stylus_at(120)
        tube_curve("arm", [PIVOT_C, ((PIVOT_C[0] + t[0]) / 2 + 10, (PIVOT_C[1] + t[1]) / 2), t], top + 24, 4, m["polished"])
        cylinder("stylus", t, 3, top + 25, top + 26, m["emissive"], edge=0)


def face_lathe(m, top=PLINTH_H, bay=BAY):
    """Cutting lathe: lacquer on the platter, cutter head on a carriage rail."""
    cylinder("platter", PLATTER_C, PLATTER_D, top + 2, top + PLATTER_H - 3, m["polished"], edge=1.2)
    cylinder("lacquer", PLATTER_C, RECORD_D, top + PLATTER_H - 2, top + PLATTER_H, m["vinyl"], edge=0.4)
    rail_y = PLATTER_C[1] + 40
    rounded_box("rail", PLATTER_C[0] + 20, rail_y - 9, bay[2] - 8, rail_y + 9, top + 30, top + 36, 4, m["accent"], edge=0.6)
    rounded_box("carriage", PLATTER_C[0] + 70, rail_y - 26, PLATTER_C[0] + 120, rail_y + 26, top + 36, top + 50, 5, m["body"], edge=1)
    cylinder("cutter", (PLATTER_C[0] + 78, rail_y - 30), 14, top + 26, top + 48, m["polished"], edge=1)
    cylinder("microscope", (PLATTER_C[0] + 110, rail_y + 40), 22, top + 30, top + 70, m["polished"], edge=1.5)
    cylinder("cut_point", (PLATTER_C[0] + 78, rail_y - 40), 3, top + 27, top + 28, m["emissive"], edge=0)


def face_scope(m, top=PLINTH_H, bay=BAY):
    """A round scope screen with graticule filling the bay."""
    c = ((bay[0] + bay[2]) / 2, (bay[1] + bay[3]) / 2)
    d = min(bay[2] - bay[0], bay[3] - bay[1]) - 36
    ring("scope_bezel", c, d + 24, d, top, top + 6, m["polished"])
    cylinder("scope_glass", c, d, top + 0.5, top + 1.5, m["glass"], edge=0)
    for k in range(1, 5):
        ring(f"grat_{k}", c, d * k / 5 + 1.2, d * k / 5, top + 1.5, top + 1.6, m["ink"], edge=0)
    rounded_box("grat_v", c[0] - 0.6, c[1] - d / 2, c[0] + 0.6, c[1] + d / 2, top + 1.5, top + 1.6, 0.5, m["ink"], edge=0)
    rounded_box("grat_h", c[0] - d / 2, c[1] - 0.6, c[0] + d / 2, c[1] + 0.6, top + 1.5, top + 1.6, 0.5, m["ink"], edge=0)
    tube_curve("trace", [(c[0] + d * 0.25 * math.sin(a), c[1] + d * 0.35 * math.sin(2 * a + 0.6)) for a in [i * math.pi / 24 for i in range(49)]], top + 1.7, 0.8, m["ink"])


def meter(m, rect, top, name):
    x0, y0, x1, y1 = rect
    rounded_box(name + "_bezel", x0, y0, x1, y1, top, top + 4, 8, m["polished"], edge=1)
    rounded_box(name + "_face", x0 + 8, y0 + 8, x1 - 8, y1 - 8, top + 4, top + 4.5, 4, m["ink"], edge=0)
    # Scale arc of +-35 degrees, sized to the window width.
    cx, cy = (x0 + x1) / 2, y0 + 24
    r = min((x1 - x0 - 40) / 2 / math.sin(math.radians(35)), (y1 - y0) * 0.78)
    tube_curve(name + "_arc", [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in [math.radians(55 + i * 2) for i in range(36)]], top + 4.6, 0.7, m["dark"])
    tube_curve(name + "_needle", [(cx, cy), (cx + r * 1.05 * math.cos(math.radians(110)), cy + r * 1.05 * math.sin(math.radians(110)))], top + 5, 0.8, m["dark"])
    cylinder(name + "_hub", (cx, cy), 10, top + 4.5, top + 6, m["dark"], edge=0.5)


def face_needle(m, top=PLINTH_H, bay=BAY):
    """Twin VU meters filling the bay."""
    w = (bay[2] - bay[0] - 54) / 2
    h = bay[3] - bay[1] - 80
    for i in range(2):
        x = bay[0] + 18 + i * (w + 18)
        meter(m, (x, bay[1] + 50, x + w, bay[1] + 50 + h), top, f"vu_{i}")


def face_plate(m, top=PLINTH_H, bay=BAY):
    """Spectrogram plate: a large framed plate with a time axis."""
    x0, y0, x1, y1 = bay[0] + 18, bay[1] + 30, bay[2] - 18, bay[3] - 30
    rounded_ring("plate_frame", x0, y0, x1, y1, 10, top, top + 4, 6, m["polished"], edge=1)
    rounded_box("plate", x0 + 10, y0 + 10, x1 - 10, y1 - 10, top + 0.5, top + 1.5, 2, m["glass"], edge=0)
    for k in range(28):
        f = k / 27
        hgt = (y1 - y0 - 30) * (0.35 + 0.45 * math.sin(f * 5.1) ** 2)
        rounded_box(f"band_{k}", x0 + 16 + f * (x1 - x0 - 40), y0 + 15, x0 + 20 + f * (x1 - x0 - 40), y0 + 15 + hgt, top + 1.5, top + 1.6, 1, m["ink"], edge=0)


def face_instrument(m, top=PLINTH_H, bay=BAY):
    """Meter bridge: LUFS M/S/I and true-peak bars, correlation, spectrum."""
    x = bay[0] + 24
    for k in range(6):
        rounded_box(f"bar_{k}", x, bay[1] + 120, x + 26, bay[3] - 30, top, top + 3, 13, m["polished"], edge=0.8)
        rounded_box(f"bar_fill_{k}", x + 7, bay[1] + 128, x + 19, bay[1] + 128 + (bay[3] - bay[1] - 170) * (0.4 + 0.1 * k), top + 3, top + 3.2, 6, m["ink"], edge=0)
        x += 40
    rounded_box("correlation", x + 10, bay[3] - 70, bay[2] - 24, bay[3] - 40, top, top + 3, 15, m["polished"], edge=0.8)
    rounded_box("spectrum", bay[0] + 24, bay[1] + 24, bay[2] - 24, bay[1] + 100, top, top + 3, 8, m["glass"], edge=0.8)
    for k in range(40):
        f = k / 39
        rounded_box(f"spec_{k}", bay[0] + 32 + f * (bay[2] - bay[0] - 72), bay[1] + 30, bay[0] + 36 + f * (bay[2] - bay[0] - 72), bay[1] + 30 + 60 * (0.3 + 0.6 * math.exp(-((f - 0.3) * 3) ** 2)), top + 3, top + 3.1, 1, m["ink"], edge=0)
    rounded_box("readout", x + 10, bay[1] + 120, bay[2] - 24, bay[3] - 90, top, top + 2, 8, m["glass"], edge=0.6)


# ------------------------------------------------- separate instruments

def separate_lathe(m):
    """A cutting lathe of its own: heavy bed, headstock, platter, carriage."""
    rounded_box("bed", 0, 60, 640, 330, 0, 40, 14, m["body"], edge=2)
    rounded_box("headstock", 470, 90, 620, 300, 40, 80, 10, m["accent"], edge=2)
    cylinder("platter", (230, 195), 312, 40, 58, m["polished"], edge=1.5)
    cylinder("lacquer", (230, 195), 302, 58, 60, m["vinyl"], edge=0.4)
    rounded_box("rail", 300, 230, 600, 250, 80, 88, 4, m["polished"], edge=0.8)
    rounded_box("carriage", 330, 215, 390, 265, 88, 104, 5, m["body"], edge=1)
    cylinder("microscope", (370, 290), 26, 88, 130, m["polished"], edge=1.5)
    cylinder("cut_point", (330, 205), 3, 60, 61, m["emissive"], edge=0)


def separate_needle(m):
    """A meter box: two VU meters in their own housing, knobs below."""
    rounded_box("housing", 40, 40, 600, 344, 0, 60, 18, m["body"], edge=2.5)
    meter(m, (70, 120, 310, 320), 60, "vu_l")
    meter(m, (330, 120, 570, 320), 60, "vu_r")
    for i, x in enumerate((140, 320, 500)):
        cylinder(f"knob_{i}", (x, 78), 34, 60, 72, m["polished"], edge=1.5)


def separate_plate(m):
    """A lightbox plate on two feet."""
    rounded_box("box", 30, 50, 610, 344, 0, 34, 6, m["body"], edge=2)
    face_plate(m, top=34, bay=(30, 50, 610, 344))
    for x in (90, 550):
        rounded_box(f"foot_{x}", x - 30, 20, x + 30, 60, 0, 12, 6, m["accent"], edge=1)


# ---------------------------------------------------------------- render

def render(path, theme="silver", build=None, modular=True):
    clear()
    m = role_materials(theme)
    if modular:
        modular_frame(m)
    build(m)
    studio(m)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


FACES = [
    ("cover", lambda m: face_cover(m)),
    ("sleeve", lambda m: face_cover(m, sleeve=True)),
    ("lathe", face_lathe),
    ("scope", face_scope),
    ("needle", face_needle),
    ("plate", face_plate),
    ("instrument", face_instrument),
]
SEPARATE = [("lathe", separate_lathe), ("needle", separate_needle), ("plate", separate_plate)]


def render_all(folder):
    os.makedirs(folder, exist_ok=True)
    for name, fn in FACES:
        render(os.path.join(folder, f"modular_{name}.png"), build=fn)
    for name, fn in SEPARATE:
        render(os.path.join(folder, f"separate_{name}.png"), build=fn, modular=False)
    for theme in THEMES:
        render(os.path.join(folder, f"theme_{theme}.png"), theme=theme, build=lambda m: face_cover(m))
