# Export rebuilt Plate groups for Unreal: one mesh per material per group
# ("platter__vinyl"), vertices relative to the group's pivot, to
# unreal/parts/<group>.glb (Unreal places each group at its pivot).
#   blender -b --python design/plate_export.py -- platter [arm ...]
import os
import sys

import bpy
from mathutils import Matrix, Vector

PLATE_IMPORT = True                       # build parts here, not plate_model's own report
exec(open(os.environ.get("LS_MODEL", r"C:/dev/listening-station/design/plate_model.py"), encoding="utf-8").read())   # LS_MODEL: another model's GROUPS (nt_model.py)
OUT = os.environ.get("LS_PARTS_OUT", r"C:/dev/listening-station/unreal/parts")
os.makedirs(OUT, exist_ok=True)

groups = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(GROUPS)
for g in groups:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    res = GROUPS[g]()
    pivot = Vector(res["pivot"]) * MM
    # one material per object: split parts that carry several
    parts = []
    for o in res["parts"]:
        if len(o.data.materials) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.separate(type="MATERIAL")
            bpy.ops.object.mode_set(mode="OBJECT")
            parts += list(bpy.context.selected_objects)
        else:
            parts.append(o)
    by_mat = {}
    for o in parts:
        m = o.material_slots[o.data.polygons[0].material_index].material
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.material_slot_remove_unused()
        by_mat.setdefault(m.name, []).append(o)
    keep = []
    for m, objs in by_mat.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        o.name = o.data.name = f"{g}__{m}"
        # vertices relative to the group's pivot, object at the origin: Unreal
        # bakes node transforms into meshes, so the pivot must be in the data
        o.data.transform(Matrix.Translation(-pivot))
        keep.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in keep:
        o.select_set(True)
    path = f"{OUT}/{g}.glb"
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_yup=True, export_cameras=False, export_lights=False)
    print("exported", path, os.path.getsize(path) // 1024, "KB", sorted(o.name for o in keep), flush=True)
