# Export rebuilt Plate groups for Unreal: one mesh per material per group
# ("platter__vinyl"), origin at the group's pivot, to unreal/parts/<group>.glb.
#   blender -b --python design/plate_export.py -- platter [arm ...]
import os
import sys

import bpy
from mathutils import Matrix, Vector

PLATE_IMPORT = True                       # build parts here, not plate_model's own report
exec(open(r"C:/dev/listening-station/design/plate_model.py", encoding="utf-8").read())
OUT = r"C:/dev/listening-station/unreal/parts"
os.makedirs(OUT, exist_ok=True)

groups = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(GROUPS)
for g in groups:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    res = GROUPS[g]()
    pivot = Vector(res["pivot"]) * MM
    by_mat = {}
    for o in res["parts"]:
        by_mat.setdefault(o.data.materials[0].name, []).append(o)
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
        o.data.transform(Matrix.Translation(-pivot))
        o.location = pivot
        keep.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in keep:
        o.select_set(True)
    path = f"{OUT}/{g}.glb"
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_yup=True, export_cameras=False, export_lights=False)
    print("exported", path, os.path.getsize(path) // 1024, "KB", sorted(o.name for o in keep), flush=True)
