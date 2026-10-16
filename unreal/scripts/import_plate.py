# (Re)import the merged Plate (design/unreal_export.py) into /Game/Plate.
import time
import unreal
t = unreal.AssetImportTask()
t.filename = r"C:/dev/listening-station/unreal/plate.glb"
t.destination_path = "/Game/Plate"
t.automated = True
t.save = False
t.replace_existing = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
for p in unreal.EditorAssetLibrary.list_assets("/Game/Plate/plate", recursive=True):
    for _ in range(5):          # saves fail now and then (file locks): retry
        if unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False):
            break
        time.sleep(1)
    else:
        print("SAVE FAILED", p)
print("imported")
