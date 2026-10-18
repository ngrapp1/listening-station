# Part review in Unreal (owner, 17 October 2026: part by part, then whole).
# Imports unreal/parts/<GROUP>.glb, places it on the review stage under the
# TV scene's key light, assigns library materials by name, and renders
# close-up stills through Movie Render Queue (temporal samples: clean, no
# single-frame noise) to design/renders/review/<GROUP>_<camera>.png.
#   python unreal/scripts/ue.py "GROUP='platter'; CAMS={...}" unreal/scripts/review.py
import math
import time

import unreal

G = globals()
GROUP = G["GROUP"]
CAMS = G.get("CAMS")                       # {name: ((x, y, z) cm, (pitch, yaw) deg, focal mm)}, around the pivot
OUT = r"C:/dev/listening-station/design/renders/review"
TAG = "review"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

# Import the part (meshes arrive in model space; the stage puts the pivot at the origin).
GROUPS = [GROUP] + list(G.get("WITH", []))   # parts shown together (e.g. the arm on its base)
meshes = []
for grp in GROUPS:
    if not G.get("SKIP_IMPORT"):
        t = unreal.AssetImportTask()
        t.filename = rf"C:/dev/listening-station/unreal/parts/{grp}.glb"
        t.destination_path, t.automated, t.save, t.replace_existing = f"/Game/Parts/{grp}", True, False, True
        AT.import_asset_tasks([t])
    meshes += [p for p in EAL.list_assets(f"/Game/Parts/{grp}", recursive=True) if isinstance(EAL.load_asset(p), unreal.StaticMesh)]
    if not G.get("SKIP_IMPORT"):
        for p in EAL.list_assets(f"/Game/Parts/{grp}", recursive=True):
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


# Meshes are relative to the group's pivot, which sits at the stage's origin.
off = unreal.Vector()
for p in meshes:
    sm = EAL.load_asset(p)
    a = spawn(unreal.StaticMeshActor, off, label=sm.get_name())
    a.static_mesh_component.set_static_mesh(sm)
    mat = sm.get_name().split("__", 1)[-1]
    mi = f"/Game/Library/MI_{mat}"
    if G.get("EDITION") and EAL.does_asset_exist(f"/Game/Library/MI_{mat}_{G['EDITION']}"):
        mi = f"/Game/Library/MI_{mat}_{G['EDITION']}"
    if EAL.does_asset_exist(mi):
        for i in range(sm.get_num_sections(0)):
            a.static_mesh_component.set_material(i, EAL.load_asset(mi))
    else:
        unreal.log_warning(f"review: no library material {mi}")

# Light rigs (owner, 18 October 2026: preview future environments and
# readers, not one light). Each sets the room tone (the dome's emission) and
# its lights. Illuminance on the part is kept near the TV scene's key
# (about 4.5 lux at exposure 0) so rigs compare by character, not brightness.
dome = spawn(unreal.StaticMeshActor, label="dome")
dome.static_mesh_component.set_static_mesh(EAL.load_asset("/Engine/BasicShapes/Sphere"))
dome.set_actor_scale3d(unreal.Vector(600, 600, 600))
dome.static_mesh_component.set_cast_shadow(False)
ground = spawn(unreal.StaticMeshActor, unreal.Vector(0, 0, -0.05), label="ground")
ground.static_mesh_component.set_static_mesh(EAL.load_asset("/Engine/BasicShapes/Plane"))
ground.set_actor_scale3d(unreal.Vector(3, 3, 1))
ground.static_mesh_component.set_material(0, EAL.load_asset("/Game/Library/MI_rubber"))
sky = spawn(unreal.SkyLight, label="sky")
sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)


def at(az, el, dist):
    """A point at azimuth/elevation (deg; Unreal axes, as build_level.py) and distance (cm) from the origin."""
    a, e = math.radians(az), math.radians(el)
    return unreal.Vector(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)) * dist


def light(cls, pos, label, **props):
    l = spawn(cls, pos, unreal.MathLibrary.find_look_at_rotation(pos, unreal.Vector()), label)
    c = l.light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in props.items():
        c.set_editor_property(k, v)
    return l


def rect(pos, label, size, cd, kelvin=6500):
    return light(unreal.RectLight, pos, label, source_width=size, source_height=size, barn_door_angle=90.0, attenuation_radius=1000.0,
                 intensity_units=unreal.LightUnits.CANDELAS, intensity=cd, use_temperature=True, temperature=float(kelvin),
                 allow_mega_lights=False, cast_raytraced_shadow=unreal.CastRayTracedShadow.DISABLED)


def room(level, rgb=(1.0, 1.0, 1.0)):
    path = "/Game/Review/MI_Room"
    mi = EAL.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset("MI_Room", "/Game/Review", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", EAL.load_asset("/Game/Studio/M_Dome"))
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(level * rgb[0], level * rgb[1], level * rgb[2], 1))
    unreal.MaterialEditingLibrary.update_material_instance(mi)
    EAL.save_asset(path)
    dome.static_mesh_component.set_material(0, mi)


def rig_studio():          # the TV scene's single 1.6 m soft key
    room(0.012)
    rect(at(-125, 45, 110), "key", 160.0, 5.5)


def rig_product(turn=0.0, elev=35.0):  # two medium softboxes, as the reference photographs
    room(0.02)
    rect(at(-150 + turn, elev, 80), "soft_l", 40.0, 2.5)
    rect(at(-30 + turn, elev, 80), "soft_r", 40.0, 2.5)


def rig_product_points():   # the product rig with soft point lights (A/B: do rect lights drop anisotropy?)
    room(0.02)
    for name, az in (("soft_l", -150), ("soft_r", -30)):
        light(unreal.PointLight, at(az, 35, 80), name, intensity_units=unreal.LightUnits.CANDELAS, intensity=2.5,
              source_radius=20.0, attenuation_radius=1000.0, allow_mega_lights=False)


def rig_daylight():         # sun through a window, cool sky
    room(0.05, (0.75, 0.85, 1.0))
    sun = spawn(unreal.DirectionalLight, None, unreal.Rotator(0, -30, 140), "sun")
    c = sun.light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in (("intensity", 6.0), ("use_temperature", True), ("temperature", 5600.0), ("light_source_angle", 0.53)):
        c.set_editor_property(k, v)


def rig_lamp():             # one warm, small lamp in a dark room
    room(0.003, (1.0, 0.8, 0.6))
    light(unreal.PointLight, at(-140, 50, 70), "lamp", intensity_units=unreal.LightUnits.CANDELAS, intensity=3.0,
          use_temperature=True, temperature=2700.0, source_radius=3.0, attenuation_radius=1000.0)


def rig_club():             # warm narrow spots and haze
    room(0.002, (1.0, 0.7, 0.5))
    for i, az in enumerate((-160, -90, -20)):
        light(unreal.SpotLight, at(az, 60, 150), f"spot_{i}", intensity_units=unreal.LightUnits.CANDELAS, intensity=8.0,
              use_temperature=True, temperature=2400.0, outer_cone_angle=14.0, inner_cone_angle=6.0, source_radius=1.0,
              attenuation_radius=1000.0, volumetric_scattering_intensity=2.0)
    fog = spawn(unreal.ExponentialHeightFog, unreal.Vector(0, 0, -50), None, "haze")
    fc = fog.component
    for k, v in (("fog_density", 0.02), ("enable_volumetric_fog", True), ("volumetric_fog_scattering_distribution", 0.6)):
        fc.set_editor_property(k, v)


RIG = G.get("RIG", "studio")
{"studio": rig_studio, "product": rig_product, "product_points": rig_product_points, "daylight": rig_daylight, "lamp": rig_lamp, "club": rig_club,
 "moving": lambda: rig_product(G.get("TURN", 0.0), G.get("ELEV", 35.0))}[RIG]()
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
    tag = "_".join(x for x in (GROUP, G.get("RIG"), G.get("EDITION"), name) if x)
    job.job_name = tag
    cfg = job.get_configuration()
    out = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    out.output_directory = unreal.DirectoryPath(OUT)
    out.output_resolution = unreal.IntPoint(3840, 2160)
    out.file_name_format = tag
    out.override_existing_output = True
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    # native resolution with the queue's own anti-aliasing: the FSR plugin as
    # upscaler fights the queue's jitter (ensure, then a GPU hang)
    cv = cfg.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
    cv.add_or_update_console_variable("r.FidelityFX.FSR.Enabled", 0.0)
    cv.add_or_update_console_variable("r.ScreenPercentage", 100.0)
    cv.add_or_update_console_variable("r.Lumen.AsyncCompute", 0.0)
    for k, v in G.get("CVARS", {}).items():     # test overrides, e.g. {"r.Lumen.Reflections.Allow": 0}
        cv.add_or_update_console_variable(k, float(v))
    aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    aa.override_anti_aliasing = True
    aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE
    aa.spatial_sample_count = 1
    aa.temporal_sample_count = 32
    aa.engine_warm_up_count = 32
    aa.render_warm_up_count = 32
qs.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
print("review: rendering", [n for n, _ in seqs])
