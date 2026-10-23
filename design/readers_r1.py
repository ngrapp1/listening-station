# Readers, round 1 of concept frames (owner, 23 October 2026: "show me some other
# reader ideas as well, not just turntables"). Four readers from concepts the
# owner kept on the board (design/concepts.py), one medium each, each in its
# own world, concept grade in Cycles; the media are drawn to real size.
#   blender -b --python design/readers_r1.py -- movement|fold|fresnel|glassstack [preview]
import math
import sys

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
LIBRARY_ONLY = True
exec(open(r"C:/dev/listening-station/design/concepts_r2.py", encoding="utf-8").read())
WHICH = ARGS[0] if ARGS else "movement"
OUT = ROOT + "/design/renders/readers"
TEX = ROOT + "/design/media/textures/"
EXPOSURE.update({"movement": -0.3, "fold": -1.0, "fresnel": -0.8, "glassstack": -0.9})


def printed(name, path, rough=0.5):
    m, p = mat(name, rough=rough)
    textured(m, p, TEX + path)
    return m


def uv_box(o, x0, y0, w, d):
    """Planar UVs over a box (mm), for printed art."""
    vs = o.data.vertices
    o.data.uv_layers[0].data.foreach_set("uv", [c for l in o.data.loops for c in (
        ((vs[l.vertex_index].co.x + o.location.x) / MM - x0) / w, ((vs[l.vertex_index].co.y + o.location.y) / MM - y0) / d)])


# ------------------------------------------------------------------- media, real size

def cassette(cx, cy, z, shell_mat, label_mat, hub_mat, tape_mat):
    """Compact Cassette: 100.4 x 63.8 x 12 mm; hubs 42.5 mm apart; tape packs in the window."""
    solid("cassette shell", rrect(cx, cy, 100.4, 63.8, 2.5), z, z + 12, top_r=0.8, bottom_r=0.8, mat=shell_mat)
    lab = solid("cassette label", rrect(cx, cy + 6, 88, 42, 2), z + 12, z + 12.15, mat=label_mat)
    uv_box(lab, cx - 44, cy - 15, 88, 42)
    for dx in (-21.25, 21.25):
        solid("tape pack", circle(cx + dx, cy + 2, 19 if dx < 0 else 13), z + 3, z + 9.5, mat=tape_mat)
        solid("hub", circle(cx + dx, cy + 2, 6.5), z + 12.15, z + 12.6, mat=hub_mat)


def minidisc(cx, cy, z, shell_mat, shutter_mat, label_mat):
    """MiniDisc: 72 x 68 x 5 mm, a metal shutter over the lower half, the label above."""
    solid("md shell", rrect(cx, cy, 72, 68, 3), z, z + 5, top_r=0.6, bottom_r=0.6, mat=shell_mat)
    solid("md shutter", rrect(cx, cy - 14, 44, 38, 1.5), z + 5, z + 5.3, top_r=0.2, mat=shutter_mat)
    lab = solid("md label", rrect(cx, cy + 22, 64, 20, 2), z + 5, z + 5.12, mat=label_mat)
    uv_box(lab, cx - 32, cy + 12, 64, 20)


def cd(cx, cy, z, print_mat):
    """Compact Disc: 120 mm across, a 15 mm hole, printed to the edge."""
    d = solid("cd", circle(cx, cy, 60), z, z + 1.2, mat=print_mat)
    uv_box(d, cx - 60, cy - 60, 120, 120)
    return d


# ------------------------------------------------------------------- readers

def movement():
    """Cassette as a fine watch movement (kept concept 'movement'): bridges with Cotes de Geneve
    striping span the cassette, openings over the hubs, ruby jewels, blued screws, a gear train."""
    plate, _ = mat("black DLC plate", (0.01, 0.01, 0.011), metal=1.0, rough=0.4, aniso=0.4, radial=True)
    rhodium, rp = mat("rhodium bridge", (0.86, 0.86, 0.85), metal=1.0, rough=0.18, aniso=0.7)
    nt = rhodium.node_tree                          # Cotes de Geneve: broad parallel bands in the polish
    w = nt.nodes.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "X"; w.inputs["Scale"].default_value = 18.0
    tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeMapRange"); ramp.inputs["To Min"].default_value = 0.08; ramp.inputs["To Max"].default_value = 0.3
    nt.links.new(w.outputs["Fac"], ramp.inputs["Value"]); nt.links.new(ramp.outputs["Result"], rp.inputs["Roughness"])
    gold, _ = mat("gold", (0.9, 0.58, 0.18), metal=1.0, rough=0.22)
    ruby, _ = mat("ruby", (0.75, 0.02, 0.05), rough=0.02, trans=0.9, ior=1.77)
    blued, _ = mat("blued steel", (0.05, 0.12, 0.45), metal=1.0, rough=0.15)
    smoke, _ = mat("smoked shell", (0.12, 0.10, 0.09), rough=0.08, trans=0.7, ior=1.5)
    tape, _ = mat("tape", (0.08, 0.04, 0.02), rough=0.5)
    floor, _ = mat("black velvet", (0.01, 0.01, 0.01), rough=0.95)

    slab("floor", 0, 0, -2, 4000, 4000, 2, floor)
    solid("plate", rrect(0, 0, 250, 170, 14), 0, 10, top_r=1.5, bottom_r=1, mat=plate)
    cassette(0, 0, 10, smoke, printed("cassette label", "cs_label_a.png"), gold, tape)
    # bridges over the cassette, raised on pillars, with openings over the hubs
    for name, (bx, by, bw, bd, br) in {"bridge left": (-55, 34, 120, 28, 10), "bridge right": (62, -36, 110, 26, 10)}.items():
        solid(name, rrect(bx, by, bw, bd, br), 26, 30, top_r=1.2, bottom_r=0.6, mat=rhodium)
        for sx in (bx - bw / 2 + 10, bx + bw / 2 - 10):
            solid(name + " screw", circle(sx, by, 3.2), 30, 31.2, top_r=0.6, mat=blued)
            solid(name + " pillar", circle(sx, by, 4), 10, 26, mat=rhodium)
    for dx in (-21.25, 21.25):
        solid("hub bridge", rrect(dx, 2, 22, 22, 11), 26, 29, top_r=1, mat=rhodium)
        solid("jewel", circle(dx, 2, 3.4), 29, 31, top_r=1.2, mat=ruby)
    for k, (gx, gy, gr) in enumerate(((95, 55, 16), (108, 25, 10), (-100, -50, 13))):
        solid(f"gear{k}", circle(gx, gy, gr), 10, 12, top_r=0.3, mat=gold)
        solid(f"gear{k} jewel", circle(gx, gy, 1.8), 12, 13, top_r=0.6, mat=ruby)
    world((0.0, 0.0, 0.0), 0.0)
    area("key", (-0.35, -0.3, 0.55), size=0.18, power=40, rgb=(1.0, 0.95, 0.88))
    area("soft side", (0.45, -0.1, 0.35), size=0.5, power=6, rgb=(0.95, 0.97, 1.0))
    area("rim", (0.4, 0.45, 0.15), size=0.6, size_y=0.03, power=25)
    return {"top": camera("top", (0, 0, 2.0), (0, 0, 0), ortho=0.30),
            "hero": camera("hero", (-0.12, -0.26, 0.13), (0.0, 0.0, 0.02), lens=65, dof=2.0)}


def fold():
    """MiniDisc in one folded sheet (kept concepts 'fold' and 'foldii'): one bead-blasted anodised
    sheet folded once over the cartridge; a round window over the disc; a hairline display along the fold."""
    anod, _ = mat("orange anodised", (0.80, 0.17, 0.02), metal=0.85, rough=0.38)
    clear, _ = mat("clear md", (0.75, 0.85, 0.95), rough=0.05, trans=0.95, ior=1.5)
    shutter, _ = mat("shutter", (0.85, 0.86, 0.88), metal=1.0, rough=0.25, aniso=0.6)
    seg, _ = mat("hairline display", (1.0, 0.6, 0.2), emit=(1.0, 0.55, 0.15), emit_k=6.0)
    ground, _ = mat("cobalt", (0.02, 0.07, 0.35), rough=0.75)
    lower = solid("lower leaf", rrect(0, -8, 150, 156, 6), 0, 3, top_r=1.2, bottom_r=1.2, mat=anod)
    upper = solid("upper leaf", rrect(0, 4, 150, 132, 6), 14, 17, top_r=1.2, bottom_r=1.2, mat=anod)
    bpy.ops.mesh.primitive_cylinder_add(radius=31 * MM, depth=20 * MM, location=(0, 10 * MM, 15 * MM))
    cutter = bpy.context.active_object
    cut = upper.modifiers.new("window", "BOOLEAN"); cut.object = cutter; cut.operation = "DIFFERENCE"
    cutter.hide_render = True
    # the fold: a half-tube joining the leaves along the back edge
    import bmesh as _bm
    bm = _bm.new()
    rings = []
    for i in range(25):
        t = math.pi * i / 24
        y, z = 70 + 8.5 * math.sin(t), 8.5 - 8.5 * math.cos(t)
        rings.append([bm.verts.new((x * MM, y * MM, z * MM)) for x in (-69, 69)])
    for a, b in zip(rings, rings[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))
    me = bpy.data.meshes.new("fold"); bm.to_mesh(me); bm.free()
    fo = bpy.data.objects.new("fold", me); bpy.context.collection.objects.link(fo); fo.data.materials.append(anod)
    fo.modifiers.new("thick", "SOLIDIFY").thickness = 3 * MM
    # the window over the disc, cut as a dark ring on the leaf (concept grade: an inset glass disc)
    revolved("window rim", [(31.0, 13.5), (33.5, 13.5), (33.5, 17.6), (31.0, 17.6)], 0, 10, mat=shutter)
    minidisc(0, 4, 3.5, clear, shutter, printed("md label", "md_label_front.png"))
    for k in range(12):                                # the fold's twelve hairline segments
        solid(f"seg{k}", rrect(-55 + k * 10, -61, 7, 1.2, 0.6), 17.0, 17.3, mat=seg if k < 7 else anod)
    cyclorama(ground)
    world((0.02, 0.03, 0.08), 0.5)
    area("key", (-0.5, -0.35, 0.7), size=0.6, power=70, rgb=(1.0, 0.97, 0.92))
    area("rim", (0.35, 0.45, 0.25), size=0.5, power=35, rgb=(0.85, 0.9, 1.0))
    return {"top": camera("top", (0, 0, 2.0), (0, 0, 0), ortho=0.36),
            "hero": camera("hero", (-0.20, -0.36, 0.20), (0.0, 0.0, 0.01), lens=60, dof=2.4)}


def fresnel():
    """CD under a Fresnel lens (kept concept 'fresnel'): a lens turned in clear acrylic over the
    disc, the printed cover swimming under the ridges; a Rams-plain white body."""
    white, _ = mat("white body", (0.88, 0.88, 0.86), rough=0.35, coat=0.3)
    acrylic, _ = mat("acrylic", (1, 1, 1), rough=0.0, trans=1.0, ior=1.49)
    alu, _ = mat("aluminium", (0.88, 0.88, 0.88), metal=1.0, rough=0.22, aniso=0.6, radial=True)
    oled, _ = mat("screen", (0.01, 0.01, 0.01), rough=0.1, coat=1.0)
    ground, _ = mat("warm grey", (0.30, 0.28, 0.26), rough=0.85)
    solid("body", rrect(0, 0, 230, 230, 24), 0, 32, top_r=6, bottom_r=3, mat=white)
    solid("well", circle(-10, 10, 66), 31.5, 32.2, mat=alu)
    centre(cd(-10, 10, 32.2, printed("cd print", "cd_print.png", rough=0.25)), -10, 10)
    # the Fresnel: a sawtooth profile of 22 rings turned about the disc's axis, flat underneath
    rings, prof = 22, [(0.0, 34.0), (70.0, 34.0), (70.0, 36.0)]     # counter-clockwise: base out, rim up, then inward
    for i in reversed(range(rings)):
        r0, h = 70.0 * i / rings, 1.6 * (1.0 - 0.5 * i / rings)        # each ring rises inward, then steps down
        prof += [(r0 + 0.05, 36.0 + h), (r0 + 0.02, 36.0)] if i else [(0.0, 36.0 + h)]
    revolved("fresnel", prof, -10, 10, mat=acrylic)
    solid("knob", circle(80, -80, 16), 32, 46, top_r=2, mat=alu)
    solid("screen", rrect(70, 70, 54, 22, 4), 31.6, 32.3, mat=oled)
    scr = solid("screen face", rrect(70, 70, 50, 18, 3), 32.3, 32.35, mat=printed("screen face", "rd_sp_now.png", rough=0.1))
    uv_box(scr, 45, 61, 50, 18)
    cyclorama(ground)
    world((0.25, 0.25, 0.25), 0.3)
    area("key", (-0.6, -0.4, 0.9), size=0.9, power=120, rgb=(1.0, 0.98, 0.95))
    area("glint", (0.35, -0.3, 0.35), size=0.15, power=20)
    return {"top": camera("top", (0, 0, 2.0), (0, 0, 0), ortho=0.42),
            "hero": camera("hero", (-0.22, -0.40, 0.24), (-0.01, 0.01, 0.03), lens=60, dof=2.4)}


def glassstack():
    """MiniDisc under floating panes (kept concepts 'glassmd' and 'lensmd'): three frosted panes
    hover at different heights over a ceramic plinth, each one screen mode; the cartridge beneath."""
    ceramic, _ = mat("ceramic", (0.92, 0.91, 0.88), rough=0.55)
    frost, _ = mat("frosted glass", (0.95, 0.97, 1.0), rough=0.35, trans=1.0, ior=1.5)
    clearmd, _ = mat("violet md", (0.45, 0.25, 0.85), rough=0.05, trans=0.9)
    shutter, _ = mat("shutter", (0.86, 0.86, 0.88), metal=1.0, rough=0.25, aniso=0.6)
    post, _ = mat("post", (0.9, 0.9, 0.9), metal=1.0, rough=0.15)
    ground, _ = mat("pale", (0.62, 0.60, 0.57), rough=0.9)
    solid("plinth", rrect(0, 0, 260, 180, 30), 0, 22, top_r=10, bottom_r=4, mat=ceramic)
    minidisc(-60, 0, 22, clearmd, shutter, printed("md label", "md_label_front.png"))
    for k, (px, py, z, tex) in enumerate(((10, 30, 46, "rd_sp_now.png"), (40, 0, 66, "rd_tracklist.png"), (70, -30, 86, "rd_vfd.png"))):
        solid(f"pane{k}", rrect(px, py, 120, 72, 6), z, z + 3, top_r=0.8, bottom_r=0.8, mat=frost)
        face = solid(f"pane{k} face", rrect(px, py, 108, 60, 4), z + 1.4, z + 1.6, mat=printed(f"face{k}", tex, rough=0.3))
        uv_box(face, px - 54, py - 30, 108, 60)
        solid(f"pane{k} post", circle(px + 50, py + 26, 2), 22, z, mat=post)
    cyclorama(ground)
    world((0.5, 0.5, 0.5), 0.35)
    area("window", (-0.7, 0.1, 0.6), size=1.2, size_y=0.8, power=140, rgb=(1.0, 0.98, 0.95))
    area("fill", (0.6, -0.6, 0.5), size=0.8, power=25, rgb=(0.95, 0.97, 1.0))
    return {"top": camera("top", (0, 0, 2.0), (0, 0, 0), ortho=0.44),
            "hero": camera("hero", (-0.30, -0.40, 0.26), (0.0, 0.0, 0.05), lens=55, dof=2.8)}


render({"movement": movement, "fold": fold, "fresnel": fresnel, "glassstack": glassstack}[WHICH]())
