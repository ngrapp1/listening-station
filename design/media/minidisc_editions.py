# MiniDisc editions: the v1 model dressed per album. Tier comes from your own
# listening (basic, premium, gold); artist data adds details (hometown on the
# rim, popularity on the shutter). Artwork: edition_art.py.
#
#   blender -b --python design/media/minidisc_editions.py -- [preview] [ed=basic] ...

import importlib.util
import math
import os
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("md", os.path.join(HERE, "minidisc_model.py"))
md = importlib.util.module_from_spec(spec)
spec.loader.exec_module(md)
MM, TEX = md.MM, md.TEX
OUT = os.path.join(md.ROOT, "design", "renders", "minidisc", "editions")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "preview" in ARGS
POPULARITY = 68  # artist popularity, 0..100 (Spotify's score, when connected)

GOLD = (1.0, 0.71, 0.29)
TIERS = {
    "basic": dict(shell=md.SHELL_TINT, disc="ed_disc_print.png", gold_disc=False, label="md_label_front.png", film=False, spine="ed_spine_basic.png", shutter=None, emblem=False),
    "premium": dict(shell=(0.52, 0.52, 0.56), disc="ed_disc_print.png", gold_disc=False, label="ed_label_tracklist.png", film=False, spine="ed_spine_basic.png", shutter=(0.30, 0.31, 0.33), emblem=True),
    "gold": dict(shell=(0.34, 0.31, 0.28), disc="ed_disc_gold.png", gold_disc=True, label="ed_label_goldfilm.png", film=True, spine="ed_spine_gold.png", shutter=GOLD, emblem=True),
}


def image_node(m, path):
    tx = next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
    tx.image = bpy.data.images.load(os.path.join(TEX, path), check_existing=True)
    return tx


def disc_face(path, gold):
    """A printed (or gold-engraved) face on the disc's label side, spinning with it."""
    R = md.DISC_R
    bm = bmesh.new()
    seg = 256
    centre = bm.verts.new((0, 0, 0))
    rim = [bm.verts.new((R * MM * math.cos(2 * math.pi * i / seg), R * MM * math.sin(2 * math.pi * i / seg), 0)) for i in range(seg)]
    uv = bm.loops.layers.uv.new()
    for i in range(seg):
        f = bm.faces.new([centre, rim[i], rim[(i + 1) % seg]])
        for loop in f.loops:
            co = loop.vert.co
            loop[uv].uv = (co.x / (2 * R * MM) + 0.5, co.y / (2 * R * MM) + 0.5)
    me = bpy.data.meshes.new("md_disc_face")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("md_disc_face", me)
    bpy.context.scene.collection.objects.link(o)
    root = bpy.data.objects["md_disc"]
    o.parent = root
    o.location = (0, 0, (md.DISC_T / 2 + 0.01) * MM)
    m = bpy.data.materials.new("disc_face")
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(os.path.join(TEX, path), check_existing=True)
    tx.interpolation = "Cubic"
    nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    if gold:
        # Gold plate; the engraving cuts rougher, darker lines into it.
        b.inputs["Base Color"].default_value = (*GOLD, 1)
        b.inputs["Metallic"].default_value = 1.0
        b.inputs["Anisotropic"].default_value = 0.6
        tg = nt.nodes.new("ShaderNodeTangent"); tg.direction_type = "RADIAL"; tg.axis = "Z"
        nt.links.new(tg.outputs["Tangent"], b.inputs["Tangent"])
        rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.1; rr.inputs["To Max"].default_value = 0.5
        nt.links.new(tx.outputs["Color"], rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.00003
        inv = nt.nodes.new("ShaderNodeInvert")
        nt.links.new(tx.outputs["Color"], inv.inputs["Color"]); nt.links.new(inv.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs["A"].default_value = (*GOLD, 1); mix.inputs["B"].default_value = (0.45, 0.3, 0.12, 1)
        nt.links.new(tx.outputs["Color"], mix.inputs["Factor"]); nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    else:
        nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.42
        b.inputs["Coat Weight"].default_value = 0.3
    o.data.materials.append(m)
    return o


def gold_film_label():
    """Gold ink on clear film: metallic where the ink is, invisible elsewhere."""
    m = bpy.data.materials["label_art"]
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tx = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    for l in list(b.inputs["Base Color"].links):
        nt.links.remove(l)
    b.inputs["Base Color"].default_value = (*GOLD, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.22
    nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])


def emblem():
    """Pressed into the shutter: the cover's disc and blades, raised 0.06 mm,
    and a popularity meter of ten ticks."""
    z0, z1 = md.T / 2 - 0.08, md.T / 2 - 0.08 + 0.16
    parts = [md.ring("em_ring", 50.6, 33.7, 2.4, 3.2, z0, z1, 96)]
    for i, h in enumerate((5.0, 7.6, 4.0, 8.8, 6.2, 9.6)):
        x = 55.4 + i * 2.2
        parts.append(md.rrect(f"em_bar{i}", x, 29.0, x + 1.2, 29.0 + h, z0, z1, 0.3))
    lit = round(POPULARITY / 10)
    for i in range(10):
        zt = z1 if i < lit else z0 + 0.02
        parts.append(md.rrect(f"em_tick{i}", 45.6 + i * 1.4, 25.4, 45.6 + i * 1.4 + 0.7, 26.6, z0, zt, 0.15))
    o = md.join(*parts)
    o.name = "md_emblem"
    md.bevel(o, 0.03, 2, 30)
    sh = bpy.data.objects["md_shutter"]
    o.data.materials.clear()
    o.data.materials.append(sh.data.materials[0])
    o.parent = sh
    return o


def dress(tier):
    T = TIERS[tier]
    _, b = (lambda m: (m, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")))(bpy.data.materials["md_shell"])
    b.inputs["Base Color"].default_value = (*T["shell"], 1)
    disc_face(T["disc"], T["gold_disc"])
    image_node(bpy.data.materials["label_art"], T["label"])
    if T["film"]:
        gold_film_label()
    image_node(bpy.data.materials["label_spine"], T["spine"])
    if T["shutter"]:
        sb = next(n for n in bpy.data.materials["md_shutter"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        sb.inputs["Base Color"].default_value = (*T["shutter"], 1)
    if T["emblem"]:
        ink = bpy.data.objects.get("sh_ink")
        if ink:
            bpy.data.objects.remove(ink, do_unlink=True)
        emblem()


def render(tier):
    sc = bpy.context.scene
    front = md.camera("cam_front", (0, 0, 0.3), (0, 0, 0), ortho=0.086)
    hero = md.camera("cam_hero", (0.11, -0.17, 0.15), (0.0, 0.002, 0.0), lens=70, fstop=5.6)
    bpy.data.objects["md_disc"].rotation_euler.z = math.radians(25)
    for name, cam, res in (("front", front, (1800, 1800)), ("hero", hero, (2400, 1600))):
        sc.camera = cam
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 40 if PREVIEW else 100
        sc.cycles.samples = 32 if PREVIEW else 256
        sc.render.filepath = os.path.join(OUT, f"edition_{tier}_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", tier, name, flush=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    tiers = [a[3:] for a in ARGS if a.startswith("ed=")] or list(TIERS)
    for tier in tiers:
        md.PREVIEW = PREVIEW
        md.build()
        dress(tier)
        md.studio()
        render(tier)
