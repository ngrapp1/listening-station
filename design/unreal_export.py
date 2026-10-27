# Plate v3 for the Unreal 5 spike (owner, 16 October 2026): the same model as
# the app's, merged into few meshes so Unreal imports quickly. Each moving
# part keeps its own pivot as its origin; everything fixed is merged per
# material. All parts are unparented, in world space (glTF, metres).
#   blender -b --python design/unreal_export.py
import bpy
from mathutils import Vector

CHORD_MM = 0.2        # no curve segment longer than about one 4K pixel at the TV framing
exec(open(r"C:/dev/listening-station/design/instrument_model.py", encoding="utf-8").read())
import os
OUT = os.environ.get("LS_PLATE_OUT", r"C:/dev/listening-station/unreal/plate.glb")
# Moving parts: group -> pivot object (origin) and members.
DIAL_PARTS = ("dial", "dial_mark")
GENERATED = ("dot_matrix", "label_art")      # materials mapped by Generated coordinates


def descendants(o):
    out = [o]
    for c in o.children:
        out += descendants(c)
    return out


inst = bpy.data.collections["instrument"]
bpy.data.objects["arm_rot"].rotation_euler.z = 0.0
pivots = {"platter": bpy.data.objects["platter_rot"], "arm": bpy.data.objects["arm_rot"]}
group = {}
for g, p in pivots.items():
    for o in descendants(p):
        group[o.name] = g
for o in descendants(bpy.data.objects["gel_level"])[1:]:
    group[o.name] = o.name                      # each gel part on its own
for o in inst.all_objects:
    if o.name in DIAL_PARTS or o.name.startswith("knurl"):
        group[o.name] = "dial"
origin = {g: p.matrix_world.translation.copy() for g, p in pivots.items()}
origin["dial"] = P(*DIAL_C, PLINTH_H)
origin.update({n: bpy.data.objects[n].matrix_world.translation.copy() for n in group if n.startswith("gel_")})

# Bake everything to plain meshes in world space (modifiers, text, booleans).
dg = bpy.context.evaluated_depsgraph_get()
parts = {}
for o in list(inst.all_objects):
    if o.hide_render or o.type not in ("MESH", "CURVE", "FONT"):
        continue
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    if any(m and m.name in GENERATED for m in me.materials):
        # Images mapped over the object's bounds (Generated) -> real UVs.
        xs, ys = [v.co.x for v in me.vertices], [v.co.y for v in me.vertices]
        x0, y0, dx, dy = min(xs), min(ys), (max(xs) - min(xs)) or 1, (max(ys) - min(ys)) or 1
        uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            co = me.vertices[loop.vertex_index].co
            uv.data[loop.index].uv = ((co.x - x0) / dx, (co.y - y0) / dy)
    me.transform(o.matrix_world)
    g = group.get(o.name, "fixed")
    for i, m in enumerate(me.materials):
        if m is None:
            continue
        parts.setdefault((g, m.name), []).append((me, i))

out = bpy.data.collections.new("unreal")
bpy.context.scene.collection.children.link(out)
import bmesh
for (g, mname), pieces in sorted(parts.items()):
    bm = bmesh.new()
    for me, i in pieces:
        tmp = bmesh.new()
        tmp.from_mesh(me)
        bmesh.ops.delete(tmp, geom=[f for f in tmp.faces if f.material_index != i], context="FACES")
        for f in tmp.faces:
            f.material_index = 0
        m2 = bpy.data.meshes.new("tmp")
        tmp.to_mesh(m2)
        tmp.free()
        bm.from_mesh(m2)
        bpy.data.meshes.remove(m2)
    if not bm.faces:
        bm.free()
        continue
    o0 = origin.get(g, Vector())
    bmesh.ops.translate(bm, verts=bm.verts, vec=-o0)
    me = bpy.data.meshes.new(f"{g}__{mname}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[mname])
    o = bpy.data.objects.new(me.name, me)
    o.location = o0
    out.objects.link(o)

for c in list(bpy.context.scene.collection.children):
    if c is not out:
        bpy.context.scene.collection.children.unlink(c)
use_collection(out)
bpy.ops.export_scene.gltf(filepath=OUT, use_active_collection=True, export_apply=True, export_yup=True, export_cameras=False, export_lights=False)
print("exported", OUT, len(out.objects), "parts:", sorted(o.name for o in out.objects), flush=True)
