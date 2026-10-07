# MiniDisc edition studies: nine variants beyond the first three editions,
# three per tier, each built from a real disc or a real finishing process:
# casing (windows in opaque shells, sparkle, chrome, pearl, soft-touch),
# embossing (blind-embossed labels, in-mould texture, foil) and the disc
# itself (a pressed album's band ends where the album ends).
#
#   python design/media/edition_masks.py   (maps first)
#   blender -b --python design/media/minidisc_edition_studies.py -- [preview] [v=b_ring] ...

import importlib.util
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ed", os.path.join(HERE, "minidisc_editions.py"))
ed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ed)
md = ed.md
MM, TEX, W, H = md.MM, md.TEX, md.W, md.H
OUT = os.path.join(md.ROOT, "design", "renders", "minidisc", "edition_studies")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "preview" in ARGS
GOLD = ed.GOLD
DISC_OFF = (md.DISC_C[0] - W / 2, md.DISC_C[1] - H / 2)   # disc centre in shell-centred mm


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def M(name):
    return bpy.data.materials[name]


def planar(m, image, size_mm, centre_mm=(0.0, 0.0)):
    """An image projected straight down in object space, size_mm across."""
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / (size_mm[0] * MM), 1 / (size_mm[1] * MM), 1)
    mp.inputs["Location"].default_value = (0.5 - centre_mm[0] / size_mm[0], 0.5 - centre_mm[1] / size_mm[1], 0)
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(os.path.join(TEX, image), check_existing=True)
    tx.image.colorspace_settings.name = "Non-Color"
    tx.extension, tx.interpolation = "EXTEND", "Cubic"
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
    return tx


def mix_rgb(nt, a, b, fac, blend="MIX"):
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = blend
    for sock, v in (("A", a), ("B", b), ("Factor", fac)):
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, mx.inputs[sock])
        else:
            mx.inputs[sock].default_value = (*v, 1) if sock != "Factor" else v
    return mx.outputs["Result"]


def mix_float(nt, a, b, fac):
    mr = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(fac, mr.inputs["Value"]); mr.inputs["To Min"].default_value = a; mr.inputs["To Max"].default_value = b
    return mr.outputs["Result"]


# ---------------------------------------------------------------- the disc
def pressed(gold=False):
    """Pits only as far as the album runs: rainbow inside, mirror beyond, a
    faint ring at each track gap. Gold: a gold reflective layer (TDK)."""
    m = M("md_data"); nt = m.node_tree; b = bsdf(m)
    rainbow = b.inputs["Base Color"].links[0].from_socket
    band = planar(m, "em_pressed_band.png", (64, 64), DISC_OFF)
    col = mix_rgb(nt, (0.9, 0.9, 0.92), rainbow, band.outputs["Color"])
    if gold:
        # Mostly gold, the rainbow showing through as a sheen.
        col = mix_rgb(nt, col, (1.0, 0.8, 0.45), 0.6)
        col = mix_rgb(nt, col, (1.0, 0.78, 0.42), 1.0, "MULTIPLY")
    nt.links.new(col, b.inputs["Base Color"])
    nt.links.new(mix_float(nt, 0.05, 0.14, band.outputs["Color"]), b.inputs["Roughness"])


# ---------------------------------------------------------------- the shell
def shell(colour, rough=0.04, transmission=1.0, coat=0.0, window=None, film=0.0):
    """Shell plastic. With a window map: opaque colour outside, clear inside."""
    m = M("md_shell"); nt = m.node_tree; b = bsdf(m)
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Transmission Weight"].default_value = transmission
    b.inputs["Coat Weight"].default_value = coat
    if film:
        b.inputs["Thin Film Thickness"].default_value = film
        b.inputs["Thin Film IOR"].default_value = 1.5
    if window:
        w = planar(m, window, (W, H)).outputs["Color"]
        nt.links.new(mix_rgb(nt, colour, (0.96, 0.96, 0.97), w), b.inputs["Base Color"])
        nt.links.new(mix_float(nt, transmission, 1.0, w), b.inputs["Transmission Weight"])
        nt.links.new(mix_float(nt, rough, 0.03, w), b.inputs["Roughness"])
    return m


def surface_out(m, shader_socket):
    """Route a new shader into the material output in place of the BSDF."""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.links.new(shader_socket, out.inputs["Surface"])


def sparkle(tint, density=0.1):
    """Victor PopBeat: silver flakes in tinted clear plastic. (Render shortcut:
    the flakes sit at the surface, not through the moulding.)"""
    m = shell(tint, rough=0.05); nt = m.node_tree; b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 6500.0
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    small = nt.nodes.new("ShaderNodeMath"); small.operation = "LESS_THAN"; small.inputs[1].default_value = 0.22
    nt.links.new(vo.outputs["Distance"], small.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], sep.inputs["Color"])
    few = nt.nodes.new("ShaderNodeMath"); few.operation = "LESS_THAN"; few.inputs[1].default_value = density
    nt.links.new(sep.outputs["Red"], few.inputs[0])
    flake = nt.nodes.new("ShaderNodeMath"); flake.operation = "MULTIPLY"
    nt.links.new(small.outputs["Value"], flake.inputs[0]); nt.links.new(few.outputs["Value"], flake.inputs[1])
    # Each flake tilted its own way.
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tilt = nt.nodes.new("ShaderNodeVectorMath"); tilt.operation = "SUBTRACT"; tilt.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(vo.outputs["Color"], tilt.inputs[0])
    sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs["Scale"].default_value = 1.4
    nt.links.new(tilt.outputs["Vector"], sc.inputs[0])
    add = nt.nodes.new("ShaderNodeVectorMath"); add.operation = "ADD"
    nt.links.new(geo.outputs["Normal"], add.inputs[0]); nt.links.new(sc.outputs["Vector"], add.inputs[1])
    nrm = nt.nodes.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; nt.links.new(add.outputs["Vector"], nrm.inputs[0])
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.08
    gl.inputs["Color"].default_value = (0.95, 0.95, 1.0, 1)
    nt.links.new(nrm.outputs["Vector"], gl.inputs["Normal"])
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(flake.outputs["Value"], ms.inputs["Fac"]); nt.links.new(b.outputs["BSDF"], ms.inputs[1]); nt.links.new(gl.outputs["BSDF"], ms.inputs[2])
    surface_out(m, ms.outputs["Shader"])


def shattered_chrome(window):
    """Axia Major Hits: chrome with the look of shattered glass: every shard a
    slightly different angle, a dark seam between them; a clear window."""
    m = shell((0.86, 0.87, 0.89), rough=0.16, transmission=0.0, window=window); nt = m.node_tree; b = bsdf(m)
    b.inputs["Metallic"].default_value = 1.0
    w = next(n for n in nt.nodes if n.type == "TEX_IMAGE").outputs["Color"]
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    nt.links.new(w, inv.inputs[1])
    nt.links.new(inv.outputs["Value"], b.inputs["Metallic"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "2D"; vo.inputs["Scale"].default_value = 260.0
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    edge = nt.nodes.new("ShaderNodeTexVoronoi"); edge.voronoi_dimensions = "2D"; edge.feature = "DISTANCE_TO_EDGE"; edge.inputs["Scale"].default_value = 260.0
    nt.links.new(tc.outputs["Object"], edge.inputs["Vector"])
    seam = nt.nodes.new("ShaderNodeMath"); seam.operation = "LESS_THAN"; seam.inputs[1].default_value = 0.025
    nt.links.new(edge.outputs["Distance"], seam.inputs[0])
    seam_out = nt.nodes.new("ShaderNodeMath"); seam_out.operation = "MULTIPLY"
    nt.links.new(seam.outputs["Value"], seam_out.inputs[0]); nt.links.new(inv.outputs["Value"], seam_out.inputs[1])
    base = b.inputs["Base Color"].links[0].from_socket
    nt.links.new(mix_rgb(nt, base, (0.02, 0.02, 0.025), seam_out.outputs["Value"]), b.inputs["Base Color"])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tilt = nt.nodes.new("ShaderNodeVectorMath"); tilt.operation = "SUBTRACT"; tilt.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(vo.outputs["Color"], tilt.inputs[0])
    sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"
    nt.links.new(tilt.outputs["Vector"], sc.inputs[0]); nt.links.new(inv.outputs["Value"], sc.inputs["Scale"])
    sc2 = nt.nodes.new("ShaderNodeVectorMath"); sc2.operation = "SCALE"; sc2.inputs["Scale"].default_value = 0.012
    nt.links.new(sc.outputs["Vector"], sc2.inputs[0])
    add = nt.nodes.new("ShaderNodeVectorMath"); add.operation = "ADD"
    nt.links.new(geo.outputs["Normal"], add.inputs[0]); nt.links.new(sc2.outputs["Vector"], add.inputs[1])
    nrm = nt.nodes.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; nt.links.new(add.outputs["Vector"], nrm.inputs[0])
    nt.links.new(nrm.outputs["Vector"], b.inputs["Normal"])


def turned_texture(m, strength=0.35):
    """In-mould texture: fine concentric rings on the shell faces."""
    nt = m.node_tree; b = bsdf(m)
    t = planar(m, "em_turned_rings.png", (W, H))
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = strength; bump.inputs["Distance"].default_value = 0.000015
    nt.links.new(t.outputs["Color"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])


# ---------------------------------------------------------------- labels
def blind_emboss(strength=0.9):
    """Paper pressed from behind: the cover's light shapes stand proud."""
    m = M("label_art"); nt = m.node_tree; b = bsdf(m)
    tx = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = strength; bump.inputs["Distance"].default_value = 0.00008
    nt.links.new(tx.outputs["Color"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return bump


def foil(holographic=True, threshold=(0.55, 0.8)):
    """Hot-stamped foil where the art is light: a rainbow hologram foil, or
    gold. The paper stays where the art is dark."""
    m = M("label_art"); nt = m.node_tree; b = bsdf(m)
    tx = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    lum = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(tx.outputs["Color"], lum.inputs["Color"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = threshold
    nt.links.new(lum.outputs["Val"], mr.inputs["Value"])
    f = nt.nodes.new("ShaderNodeBsdfPrincipled"); f.inputs["Metallic"].default_value = 1.0; f.inputs["Roughness"].default_value = 0.14
    if holographic:
        # Colour follows the view across a fine grating, like stamped hologram foil.
        geo = nt.nodes.new("ShaderNodeNewGeometry"); tc = nt.nodes.new("ShaderNodeTexCoord")
        dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; dot.inputs[1].default_value = (1.0, 0.35, 0.0)
        nt.links.new(geo.outputs["Incoming"], dot.inputs[0])
        sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sx.inputs["Vector"])
        k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY_ADD"; k.inputs[1].default_value = 90.0
        nt.links.new(sx.outputs["X"], k.inputs[0]); nt.links.new(dot.outputs["Value"], k.inputs[2])
        k2 = nt.nodes.new("ShaderNodeMath"); k2.operation = "MULTIPLY"; k2.inputs[1].default_value = 2.4
        nt.links.new(k.outputs["Value"], k2.inputs[0])
        fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"; nt.links.new(k2.outputs["Value"], fr.inputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
        stops = [(0.0, (1, 0.45, 0.5)), (0.2, (1, 0.9, 0.5)), (0.4, (0.5, 1, 0.6)), (0.6, (0.45, 0.85, 1)), (0.8, (0.75, 0.55, 1)), (1.0, (1, 0.45, 0.5))]
        cr.elements[0].position, cr.elements[0].color = stops[0][0], (*stops[0][1], 1)
        cr.elements[1].position, cr.elements[1].color = 1.0, (*stops[-1][1], 1)
        for p, c in stops[1:-1]:
            e = cr.elements.new(p); e.color = (*c, 1)
        nt.links.new(fr.outputs["Value"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], f.inputs["Base Color"])
    else:
        f.inputs["Base Color"].default_value = (*GOLD, 1)
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], ms.inputs["Fac"]); nt.links.new(b.outputs["BSDF"], ms.inputs[1]); nt.links.new(f.outputs["BSDF"], ms.inputs[2])
    surface_out(m, ms.outputs["Shader"])
    return f


# ---------------------------------------------------------------- variants
NAVY = (0.075, 0.09, 0.26)      # Telemetry's shell colour (#30397d), linear
ORANGE = (1.0, 0.32, 0.08)      # its accent (#ff6a1f)


def dress(label="md_label_front.png", spine="ed_spine_basic.png", shutter=None, emblem=False, film=False):
    ed.image_node(M("label_art"), label)
    if film:
        ed.gold_film_label()
    ed.image_node(M("label_spine"), spine)
    if shutter:
        bsdf(M("md_shutter")).inputs["Base Color"].default_value = (*shutter, 1)
    if emblem:
        ink = bpy.data.objects.get("sh_ink")
        if ink:
            bpy.data.objects.remove(ink, do_unlink=True)
        ed.emblem()


VARIANTS = {
    # Basic: the album's colour, mass-produced finishes.
    "b_crystal": ("Basic", "Crystal", lambda: (shell((1.0, 0.62, 0.42)), pressed(), dress())),
    "b_ring": ("Basic", "Ring window", lambda: (shell(NAVY, rough=0.42, transmission=0.0, window="em_ring_window.png"), pressed(), dress())),
    "b_sparkle": ("Basic", "Sparkle", lambda: (sparkle((0.55, 0.5, 1.0)), pressed(), dress())),
    # Premium: windows in opaque shells, embossing, foil.
    "p_teardrop": ("Premium", "Teardrop window", lambda: (shell((0.05, 0.05, 0.055), rough=0.3, transmission=0.0, coat=0.4, window="em_teardrop_window.png"),
                                                          pressed(), dress(shutter=(0.3, 0.31, 0.33), emblem=True), blind_emboss())),
    # The teardrop's siblings (owner note: "several other shapes").
    **{f"p_win_{k}": ("Premium", f"{k.capitalize()} window", (lambda k=k: (shell((0.05, 0.05, 0.055), rough=0.3, transmission=0.0, coat=0.4, window=f"em_{k}_window.png"),
                                                                              pressed(), dress(shutter=(0.3, 0.31, 0.33), emblem=True), blind_emboss())))
       for k in ("porthole", "pill", "octagon", "d")},
    "p_pearl": ("Premium", "Pearl", lambda: (turned_texture(shell((0.86, 0.85, 0.83), rough=0.22, transmission=0.0, coat=1.0, window="em_ring_window.png", film=420.0)),
                                             pressed(), dress(label="ed_label_tracklist.png", shutter=(0.3, 0.31, 0.33), emblem=True))),
    "p_holo": ("Premium", "Hologram foil", lambda: (shell((0.3, 0.3, 0.32)), pressed(), dress(shutter=(0.3, 0.31, 0.33), emblem=True), foil(True))),
    # Gold: gold reflective layer, metal shells, foil.
    "g_musicjack": ("Gold", "Gold in clear", lambda: (shell((0.93, 0.93, 0.9)), pressed(gold=True), dress(label="ed_label_goldfilm.png", spine="ed_spine_gold.png", film=True, shutter=GOLD, emblem=True))),
    "g_chrome": ("Gold", "Shattered chrome", lambda: (shattered_chrome("em_ring_window.png"), pressed(gold=True), dress(label="ed_label_tracklist.png", spine="ed_spine_gold.png", shutter=GOLD, emblem=True))),
    "g_soft": ("Gold", "Soft-touch and gold", lambda: (shell((0.012, 0.012, 0.013), rough=0.62, transmission=0.0, window="em_teardrop_window.png"), pressed(gold=True),
                                                     dress(spine="ed_spine_gold.png", shutter=GOLD, emblem=True), blind_emboss(0.7), foil(False, (0.6, 0.85)))),
}


def render(key):
    sc = bpy.context.scene
    front = md.camera("cam_front", (0, 0, 0.3), (0, 0, 0), ortho=0.086)
    hero = md.camera("cam_hero", (0.11, -0.17, 0.15), (0.0, 0.002, 0.0), lens=70, fstop=5.6)
    bpy.data.objects["md_disc"].rotation_euler.z = math.radians(25)
    only = [a[5:] for a in ARGS if a.startswith("shot=")]
    for name, cam, res in (("front", front, (1800, 1800)), ("hero", hero, (2400, 1600))):
        if only and name not in only:
            continue
        sc.camera = cam
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 40 if PREVIEW else 100
        sc.cycles.samples = 32 if PREVIEW else 256
        sc.render.filepath = os.path.join(OUT, f"es_{key}_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", key, name, flush=True)


# ---------------------------------------------------------------- studies
# Each study builds the variant that shows its subject best.
from mathutils import Vector


def setup(key):
    md.PREVIEW = PREVIEW
    md.build()
    VARIANTS[key][2]()
    md.studio()
    bpy.data.objects["md_disc"].rotation_euler.z = math.radians(25)
    return {
        "front": md.camera("cam_front", (0, 0, 0.3), (0, 0, 0), ortho=0.086),
        "hero": md.camera("cam_hero", (0.11, -0.17, 0.15), (0.0, 0.002, 0.0), lens=70, fstop=5.6),
        "macro": md.camera("cam_macro", (0.085, -0.055, 0.045), (0.026, 0.004, 0.0), lens=105, fstop=11, focus=(0.03, 0.0, 0.0)),
    }


def shot(name, cam, res, samples=192):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 40 if PREVIEW else 100
    sc.cycles.samples = 32 if PREVIEW else samples
    sc.render.filepath = os.path.join(OUT, f"es_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name, flush=True)


def aim(o, loc, target=(0, 0, 0)):
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def srgb(hexv):
    c = [((hexv >> s) & 255) / 255 for s in (16, 8, 0)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def light_studies():
    # Raking: a key at the horizon pulls out the blind emboss and moulded marks.
    cams = setup("p_teardrop"); k = bpy.data.objects["key"]
    aim(k, (-0.3, 0.05, 0.025)); k.data.energy = 2.4; bpy.data.objects["fill"].data.energy = 0.05
    shot("light_raking_emboss", cams["hero"], (2400, 1600))
    # Backlit: light only through the window; the opaque shell goes dark.
    cams = setup("b_ring"); fb = bsdf(M("studio_floor"))
    fb.inputs["Emission Color"].default_value = (1.0, 0.97, 0.94, 1); fb.inputs["Emission Strength"].default_value = 1.4
    bpy.data.objects["key"].data.energy = 0.15; bpy.data.objects["fill"].data.energy = 0.0
    shot("light_backlit_window", cams["front"], (1800, 1800), 256)
    # Strip: one long thin light, as in a shop case, its reflection crossing the foil.
    cams = setup("p_holo")
    for n in ("key", "fill"):
        bpy.data.objects[n].data.energy = 0.08
    bpy.ops.object.light_add(type="AREA", location=(0.0, 0.0, 0.2)); s = bpy.context.active_object
    s.data.shape, s.data.size, s.data.size_y, s.data.energy = "RECTANGLE", 0.5, 0.012, 2.6
    aim(s, (-0.02, 0.09, 0.2), (0, -0.01, 0))
    shot("light_strip_foil", cams["hero"], (2400, 1600))
    # Kissa: low warm key on black and gold.
    cams = setup("g_soft"); k = bpy.data.objects["key"]
    k.data.color, k.data.energy = (1.0, 0.68, 0.4), 1.5
    bpy.data.objects["rim"].data.color = (1.0, 0.55, 0.25); bpy.data.objects["fill"].data.energy = 0.08
    bsdf(M("studio_floor")).inputs["Base Color"].default_value = (0.05, 0.025, 0.014, 1)
    shot("light_kissa_gold", cams["hero"], (2400, 1600))


ALBUM_COLOURS = [("telemetry", 0x30397D), ("instrument_panel", 0xD8F23A), ("phosphor", 0xA2674C)]


def colour_studies():
    # The shell takes the album's colour: opaque with the ring window, and clear.
    for album, hexv in ALBUM_COLOURS:
        c = srgb(hexv)
        cams = setup("b_ring")
        mix = bsdf(M("md_shell")).inputs["Base Color"].links[0].from_node
        mix.inputs["A"].default_value = (*c, 1)
        shot(f"colour_ring_{album}", cams["front"], (1400, 1400), 160)
        cams = setup("b_crystal")
        bsdf(M("md_shell")).inputs["Base Color"].default_value = (*[0.35 + 0.65 * v for v in c], 1)
        shot(f"colour_crystal_{album}", cams["front"], (1400, 1400), 160)


SHUTTERS = [
    ("stainless", dict(base=(0.30, 0.31, 0.33), rough=0.28)),
    ("anodised_orange", dict(base=(0.85, 0.22, 0.05), rough=0.36)),
    ("gold_pvd", dict(base=GOLD, rough=0.2)),
    ("black_dlc", dict(base=(0.035, 0.035, 0.04), rough=0.3)),
]


def material_studies():
    # Shutter finishes on the premium teardrop, close up.
    for name, f in SHUTTERS:
        cams = setup("p_teardrop")
        b = bsdf(M("md_shutter")); b.inputs["Base Color"].default_value = (*f["base"], 1)
        rr = next((n for n in M("md_shutter").node_tree.nodes if n.type == "MAP_RANGE"), None)
        if rr:
            rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = f["rough"] - 0.06, f["rough"] + 0.06
        shot(f"material_shutter_{name}", cams["macro"], (2400, 1600))


def motion_studies():
    """EEVEE clips where the finish only shows in motion."""
    import shutil, subprocess
    ff = shutil.which("ffmpeg") or r"C:/Users/Nick/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.1-full_build/bin/ffmpeg.exe"

    def eevee():
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
        sc.eevee.use_raytracing = True
        sc.eevee.taa_render_samples = 16 if PREVIEW else 64
        for name in ("md_shell", "md_substrate"):
            m = M(name)
            for attr, val in (("use_raytrace_refraction", True), ("thickness_mode", "SLAB"), ("surface_render_method", "DITHERED")):
                try:
                    setattr(m, attr, val)
                except (AttributeError, TypeError):
                    pass
        sc.render.fps = 30
        sc.render.resolution_x, sc.render.resolution_y = (640, 400) if PREVIEW else (1280, 800)
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = "PNG"
        return sc

    def clip(name, cam, frames, animate):
        sc = eevee()
        sc.camera, sc.frame_start, sc.frame_end = cam, 1, frames
        animate()
        d = os.path.join(OUT, "frames_" + name); os.makedirs(d, exist_ok=True)
        sc.render.filepath = os.path.join(d, "f_####")
        bpy.ops.render.render(animation=True)
        subprocess.run([ff, "-v", "error", "-y", "-framerate", "30", "-i", os.path.join(d, "f_%04d.png"), "-c:v", "libx264", "-crf", "20",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.join(OUT, f"es_{name}.mp4")], check=True)
        print("rendered", name, flush=True)

    # Tilt: the hologram foil and the disc band shift as the cartridge rocks.
    cams = setup("p_holo"); root = bpy.data.objects["minidisc"]
    cam = md.camera("cam_tilt", (0.0, -0.16, 0.2), (0, 0, 0), lens=60)

    def tilt():
        for f in range(1, 121):
            a = 2 * math.pi * (f - 1) / 120
            root.rotation_euler = (math.radians(9) * math.sin(a), math.radians(11) * math.sin(2 * a + 0.6), 0)
            root.keyframe_insert("rotation_euler", frame=f)
    clip("motion_tilt_foil", cam, 120, tilt)

    # Spin: the gold disc turning under the window; the track-gap rings and
    # the edge of the programme catch the light as they pass.
    cams = setup("g_musicjack"); disc = bpy.data.objects["md_disc"]; sh = bpy.data.objects["md_shutter"]
    sh.location.y = md.SHUTTER_TRAVEL * MM

    def spin():
        for f in range(1, 121):
            disc.rotation_euler.z = 2 * math.pi * 1.5 * (f - 1) / 120
            disc.keyframe_insert("rotation_euler", frame=f)
    clip("motion_spin_gold", cams["hero"], 120, spin)

    # Sweep: a light passes over the sparkle shell; the flakes flash in turn.
    cams = setup("b_sparkle"); k = bpy.data.objects["key"]
    for n in ("fill", "rim"):
        bpy.data.objects[n].data.energy *= 0.3

    def sweep():
        for f in range(1, 121):
            x = -0.25 + 0.5 * (f - 1) / 119
            aim(k, (x, 0.12, 0.16)); k.keyframe_insert("location", frame=f); k.keyframe_insert("rotation_euler", frame=f)
    clip("motion_sweep_sparkle", cams["hero"], 120, sweep)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    study = [a for a in ARGS if a in ("light", "color", "material", "motion")]
    if not study:
        keys = [a[2:] for a in ARGS if a.startswith("v=")] or list(VARIANTS)
        for key in keys:
            setup(key)
            render(key)
    if "light" in study: light_studies()
    if "color" in study: colour_studies()
    if "material" in study: material_studies()
    if "motion" in study: motion_studies()
