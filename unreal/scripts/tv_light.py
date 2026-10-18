# TV-scene lighting variants for review (owner, 18 October 2026: the single
# 1.6 m soft key leaves the record flat and grey). Run on the built Plate level
# (build_level.py with STATE='lit'); adds the variant's lights unsaved and
# shoots the TV camera to design/renders/unreal/tv_<VARIANT>.png.
#   VARIANT: base | small_key | medium | accents
import math
import unreal

G = globals()
VARIANT = G.get("VARIANT", "base")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
acts = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
for label, a in acts.items():
    if label.startswith("variant_"):
        eas.destroy_actor(a)
# ponytail: variants written for the old single rect key; on the two-point key
# only the cvar tests (CVARS) and new variants apply.
key = acts["key"].light_component if "key" in acts else None
C = unreal.Vector(-13.0, -0.2, 6.0)                  # record centre, cm


def rect(name, az, el, dist, size, cd, rgb=(1.0, 1.0, 1.0)):
    a, e = math.radians(az), math.radians(el)
    p = C + unreal.Vector(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)) * dist
    l = eas.spawn_actor_from_class(unreal.RectLight, p, unreal.MathLibrary.find_look_at_rotation(p, C))
    l.set_actor_label(f"variant_{name}")
    c = l.light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in (("source_width", size), ("source_height", size), ("barn_door_angle", 90.0), ("attenuation_radius", 1000.0),
                 ("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", cd)):
        c.set_editor_property(k, v)
    c.set_light_color(unreal.LinearColor(*rgb, 1))


if VARIANT == "small_key":
    key.set_editor_property("source_width", 40.0)
    key.set_editor_property("source_height", 40.0)
elif VARIANT == "medium":                             # room-motivated: window, lamp, ceiling
    key.set_editor_property("attenuation_radius", 1.0)
    rect("window", -160, 35, 120, 60, 3.0, (0.92, 0.96, 1.0))
    rect("lamp", 40, 50, 90, 25, 2.0, (1.0, 0.86, 0.68))
    rect("ceiling", -80, 70, 150, 50, 2.0)
elif VARIANT == "points":                            # the review stage's product_points rig, in the TV scene
    key.set_editor_property("attenuation_radius", 1.0)
    for name, az in (("soft_l", -150), ("soft_r", -30)):
        a, e = math.radians(az), math.radians(35)
        p = C + unreal.Vector(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)) * 80
        l = eas.spawn_actor_from_class(unreal.PointLight, p); l.set_actor_label(f"variant_{name}")
        c = l.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE)
        for k, v in (("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", 2.5), ("source_radius", 20.0), ("attenuation_radius", 1000.0)):
            c.set_editor_property(k, v)
elif VARIANT.startswith("ground"):                   # the instrument on a saturated colour ground (GROUND rgb)
    L = unreal.MaterialEditingLibrary
    gp = "/Game/Library/MI_ground"
    gm = unreal.EditorAssetLibrary.load_asset(gp) if unreal.EditorAssetLibrary.does_asset_exist(gp) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "MI_ground", "/Game/Library", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    gm.set_editor_property("parent", unreal.EditorAssetLibrary.load_asset("/Game/Library/M_LS_Surface"))
    L.set_material_instance_vector_parameter_value(gm, "BaseColor", unreal.LinearColor(*G["GROUND"], 1))
    L.set_material_instance_scalar_parameter_value(gm, "Roughness", 0.7)
    L.update_material_instance(gm)
    acts["studio_ground"].static_mesh_component.set_material(0, gm)
elif VARIANT == "nokey":                             # test: what the record shows without the key
    key.set_editor_property("attenuation_radius", 1.0)
elif VARIANT == "accents":                            # the key stays; small lights make the wedges
    for name, az in (("a1", -40), ("a2", 150), ("a3", 80)):
        rect(name, az, 40, 90, 12, 1.5)

# No live driver in the render (it would take over lights and window mode);
# build_level.py respawns it.
if "driver" in acts:
    eas.destroy_actor(acts["driver"])
EAL, AT = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools()
path = f"/Game/Review/Seq_tv_{VARIANT}"
if EAL.does_asset_exist(path):
    EAL.delete_asset(path)
seq = AT.create_asset(f"Seq_tv_{VARIANT}", "/Game/Review", unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
seq.set_display_rate(unreal.FrameRate(24, 1)); seq.set_playback_start(0); seq.set_playback_end(1)
b = seq.add_possessable(acts["tv_camera"])
sec = seq.add_track(unreal.MovieSceneCameraCutTrack).add_section(); sec.set_range(0, 1)
sec.set_camera_binding_id(seq.get_portable_binding_id(seq, b))
EAL.save_asset(path)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
qs = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem); q = qs.get_queue(); q.delete_all_jobs()
job = q.allocate_new_job(unreal.MoviePipelineExecutorJob)
job.sequence = unreal.SoftObjectPath(seq.get_path_name())
job.map = unreal.SoftObjectPath(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name())
cfg = job.get_configuration()
out = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
out.output_directory = unreal.DirectoryPath(r"C:/dev/listening-station/design/renders/unreal")
out.output_resolution = unreal.IntPoint(3840, 2160); out.file_name_format = f"tv_{VARIANT}"; out.override_existing_output = True
cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
cv = cfg.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
for k, v in (("r.FidelityFX.FSR.Enabled", 0.0), ("r.ScreenPercentage", 100.0), ("r.Lumen.AsyncCompute", 0.0)):
    cv.add_or_update_console_variable(k, v)
for k, v in G.get("CVARS", {}).items():               # test overrides
    cv.add_or_update_console_variable(k, float(v))
aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
aa.override_anti_aliasing = True; aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE
aa.temporal_sample_count = 16; aa.engine_warm_up_count = 32; aa.render_warm_up_count = 32
qs.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
print("tv_light:", VARIANT)
