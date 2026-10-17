# Part review in Unreal (owner, 17 October 2026: part by part, then whole).
# Imports unreal/parts/<GROUP>.glb, places it on the review stage under the
# TV scene's key light, assigns library materials by name, and renders
# close-up stills through Movie Render Queue (temporal samples: clean, no
# single-frame noise) to design/renders/review/<GROUP>_<camera>.png.
#   python unreal/scripts/ue.py "GROUP='platter'; PIVOT=(-130,2,46)" unreal/scripts/review.py
import math
import time

import unreal

G = globals()
GROUP = G["GROUP"]
PIVOT = G.get("PIVOT", (0, 0, 0))          # the group's pivot, model mm (origin at the plinth centre)
CAMS = G.get("CAMS")                       # {name: ((x, y, z) cm, (pitch, yaw) deg, focal mm)}, around the pivot
OUT = r"C:/dev/listening-station/design/renders/review"
TAG = "review"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

# Import the part (meshes arrive in model space; the stage puts the pivot at the origin).
t = unreal.AssetImportTask()
t.filename = rf"C:/dev/listening-station/unreal/parts/{GROUP}.glb"
t.destination_path, t.automated, t.save, t.replace_existing = f"/Game/Parts/{GROUP}", True, False, True
AT.import_asset_tasks([t])
meshes = [p for p in EAL.list_assets(f"/Game/Parts/{GROUP}", recursive=True) if isinstance(EAL.load_asset(p), unreal.StaticMesh)]
for p in EAL.list_assets(f"/Game/Parts/{GROUP}", recursive=True):
    for _ in range(5):
        if EAL.save_asset(p, only_if_is_dirty=False):
            break
        time.sleep(1)

if not EAL.does_asset_exist("/Game/Review"):
    LES.new_level("/Game/Review")
else:
    LES.load_level("/Game/Review")
for a in EAS.get_all_level_actors():
    if TAG in [str(x) for x in a.tags]:
        EAS.destroy_actor(a)


def spawn(cls, loc=None, rot=None, label=""):
    a = EAS.spawn_actor_from_class(cls, loc or unreal.Vector(), rot or unreal.Rotator())
    a.tags = [TAG]
    a.set_actor_label(label)
    return a


# Model mm -> Unreal cm (y flips: Unreal is left-handed); pivot to the origin.
off = unreal.Vector(-PIVOT[0] / 10, PIVOT[1] / 10, -PIVOT[2] / 10)
for p in meshes:
    sm = EAL.load_asset(p)
    a = spawn(unreal.StaticMeshActor, off, label=sm.get_name())
    a.static_mesh_component.set_static_mesh(sm)
    mat = sm.get_name().split("__", 1)[-1]
    mi = f"/Game/Library/MI_{mat}"
    if EAL.does_asset_exist(mi):
        for i in range(sm.get_num_sections(0)):
            a.static_mesh_component.set_material(i, EAL.load_asset(mi))
    else:
        unreal.log_warning(f"review: no library material {mi}")

# Studio: as the TV scene (unreal/scripts/build_level.py): dark room, key at
# azimuth -125, elevation 45, 1.1 m, 1.6 m square, Lit strength.
dome = spawn(unreal.StaticMeshActor, label="dome")
dome.static_mesh_component.set_static_mesh(EAL.load_asset("/Engine/BasicShapes/Sphere"))
dome.set_actor_scale3d(unreal.Vector(600, 600, 600))
dome.static_mesh_component.set_material(0, EAL.load_asset("/Game/Studio/MI_Dome"))
dome.static_mesh_component.set_cast_shadow(False)
ground = spawn(unreal.StaticMeshActor, unreal.Vector(0, 0, -0.05), label="ground")
ground.static_mesh_component.set_static_mesh(EAL.load_asset("/Engine/BasicShapes/Plane"))
ground.set_actor_scale3d(unreal.Vector(3, 3, 1))
ground.static_mesh_component.set_material(0, EAL.load_asset("/Game/Library/MI_rubber"))
sky = spawn(unreal.SkyLight, label="sky")
sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
az, el = math.radians(-125.0), math.radians(45.0)
kp = unreal.Vector(math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)) * 110.0
key = spawn(unreal.RectLight, kp, unreal.MathLibrary.find_look_at_rotation(kp, unreal.Vector()), "key")
lc = key.light_component
lc.set_mobility(unreal.ComponentMobility.MOVABLE)
for k, v in (("source_width", 160.0), ("source_height", 160.0), ("barn_door_angle", 90.0), ("attenuation_radius", 1000.0),
             ("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", 5.5), ("allow_mega_lights", False),
             ("cast_raytraced_shadow", unreal.CastRayTracedShadow.DISABLED)):
    lc.set_editor_property(k, v)
ppv = spawn(unreal.PostProcessVolume, label="look")
ppv.set_editor_property("unbound", True)
pp = ppv.settings
for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL), ("auto_exposure_apply_physical_camera_exposure", False),
             ("auto_exposure_bias", 0.0), ("motion_blur_amount", 0.0), ("bloom_intensity", 0.2)):
    pp.set_editor_property("override_" + k, True)
    pp.set_editor_property(k, v)
ppv.set_editor_property("settings", pp)

# Cameras and one-frame sequences.
seqs = []
for name, (loc, (pitch, yaw), focal) in (CAMS or {}).items():
    cam = spawn(unreal.CineCameraActor, unreal.Vector(*loc), unreal.Rotator(0, pitch, yaw), f"cam_{name}")
    cc = cam.get_cine_camera_component()
    cc.set_editor_property("current_focal_length", focal)
    fs = cc.get_editor_property("focus_settings")
    fs.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE)
    cc.set_editor_property("focus_settings", fs)
    fb = cc.get_editor_property("filmback")
    fb.set_editor_property("sensor_width", 36.0)
    fb.set_editor_property("sensor_height", 20.25)
    cc.set_editor_property("filmback", fb)
    path = f"/Game/Review/Seq_{name}"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    seq = AT.create_asset(f"Seq_{name}", "/Game/Review", unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(24, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(1)
    binding = seq.add_possessable(cam)
    cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
    sec = cut.add_section()
    sec.set_range(0, 1)
    sec.set_camera_binding_id(seq.get_portable_binding_id(seq, binding) if hasattr(seq, "get_portable_binding_id") else unreal.MovieSceneSequenceExtensions.get_binding_id(seq, binding))
    EAL.save_asset(path)
    seqs.append((name, seq))
LES.save_current_level()

qs = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
q = qs.get_queue()
q.delete_all_jobs()
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
for name, seq in seqs:
    job = q.allocate_new_job(unreal.MoviePipelineExecutorJob)
    job.sequence = unreal.SoftObjectPath(seq.get_path_name())
    job.map = unreal.SoftObjectPath(world.get_path_name())
    job.job_name = f"{GROUP}_{name}"
    cfg = job.get_configuration()
    out = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    out.output_directory = unreal.DirectoryPath(OUT)
    out.output_resolution = unreal.IntPoint(3840, 2160)
    out.file_name_format = f"{GROUP}_{name}"
    out.override_existing_output = True
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    aa.override_anti_aliasing = True
    aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE
    aa.spatial_sample_count = 1
    aa.temporal_sample_count = 32
    aa.engine_warm_up_count = 32
    aa.render_warm_up_count = 32
qs.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
print("review: rendering", [n for n, _ in seqs])
