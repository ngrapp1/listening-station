# Look board variants (owner, 23 October 2026): three finished TV frames from
# the kept references, each in the top-down TV view and a perspective hero
# view, rendered with the Movie Render Queue. Run on the Plate level built Lit
# (build_level.py with STATE='lit'); changes are saved into the level, so run
# build_level.py again afterwards.
#   VARIANT: colour | bar | barbody
import math
import unreal

G = globals()
VARIANT = G.get("VARIANT", "colour")
EAL, AT, L = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
acts = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
for label, a in acts.items():
    if label.startswith("look_"):
        eas.destroy_actor(a)
TEX = "C:/dev/listening-station/design/media/textures/walnut/black_walnut_veneer_02_%s_4k.png"
C = unreal.Vector(-13.0, -0.2, 6.0)                   # record centre, cm
FILL_CD = 22.0 * 0.25


def texture(kind):
    path = f"/Game/Look/T_walnut_{kind}"
    if not EAL.does_asset_exist(path):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name, t.automated, t.save = TEX % kind, "/Game/Look", f"T_walnut_{kind}", True, True
        AT.import_asset_tasks([t])
        tex = EAL.load_asset(path)
        if kind == "nor_gl":
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property("srgb", False)
        elif kind == "rough":
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)
            tex.set_editor_property("srgb", False)
        EAL.save_asset(path)
    return EAL.load_asset(path)


def wood():
    """Walnut, projected from above in world space (the veneer is 1 m square)."""
    path = "/Game/Look/M_Walnut"
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    m = AT.create_asset("M_Walnut", "/Game/Look", unreal.Material, unreal.MaterialFactoryNew())
    e = lambda cls, x, y: L.create_material_expression(m, cls, x, y)
    wp = e(unreal.MaterialExpressionWorldPosition, -1200, 0)
    xy = e(unreal.MaterialExpressionComponentMask, -1050, 0); xy.set_editor_property("r", True); xy.set_editor_property("g", True)
    xy.set_editor_property("b", False); xy.set_editor_property("a", False)
    L.connect_material_expressions(wp, "", xy, "")
    sc = e(unreal.MaterialExpressionScalarParameter, -1050, 120); sc.set_editor_property("parameter_name", "Tiling"); sc.set_editor_property("default_value", 0.01)
    uv = e(unreal.MaterialExpressionMultiply, -900, 0)
    L.connect_material_expressions(xy, "", uv, "A"); L.connect_material_expressions(sc, "", uv, "B")
    tint = e(unreal.MaterialExpressionVectorParameter, -600, -200); tint.set_editor_property("parameter_name", "Tint")
    tint.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
    for i, (kind, prop, stype) in enumerate((("diff", unreal.MaterialProperty.MP_BASE_COLOR, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR),
                                             ("nor_gl", unreal.MaterialProperty.MP_NORMAL, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
                                             ("rough", unreal.MaterialProperty.MP_ROUGHNESS, unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE))):
        s = e(unreal.MaterialExpressionTextureSample, -700, i * 250)
        s.set_editor_property("texture", texture(kind)); s.set_editor_property("sampler_type", stype)
        L.connect_material_expressions(uv, "", s, "UVs")
        if kind == "diff":
            mul = e(unreal.MaterialExpressionMultiply, -350, -100)
            L.connect_material_expressions(s, "RGB", mul, "A"); L.connect_material_expressions(tint, "", mul, "B")
            L.connect_material_property(mul, "", prop)
        elif kind == "rough":
            L.connect_material_property(s, "R", prop)
        else:
            L.connect_material_property(s, "RGB", prop)
    L.recompile_material(m)
    EAL.save_asset(path)
    return m


def mi(name, parent, vecs=(), scalars=()):
    path = f"/Game/Look/{name}"
    i = EAL.load_asset(path) if EAL.does_asset_exist(path) else AT.create_asset(name, "/Game/Look", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    i.set_editor_property("parent", parent)
    for k, v in vecs:
        L.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*v, 1))
    for k, v in scalars:
        L.set_material_instance_scalar_parameter_value(i, k, v)
    L.update_material_instance(i)
    EAL.save_asset(path)
    return i


def light(cls, label, loc, **props):
    a = eas.spawn_actor_from_class(cls, loc)
    a.set_actor_label(label)
    c = a.light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in props.items():
        if k == "color":
            c.set_light_color(unreal.LinearColor(*v, 1))
        else:
            c.set_editor_property(k, v)
    return a


surface = EAL.load_asset("/Game/Library/M_LS_Surface")
fill = acts["fill"].light_component
fill.set_editor_property("intensity", FILL_CD * 0.35)        # the live default (light.fill_gain)
WARM = (1.0, 0.74, 0.48)                                      # ~2700 K
if VARIANT == "colour":
    acts["studio_ground"].static_mesh_component.set_material(0, mi("MI_look_orange", surface, [("BaseColor", (0.81, 0.10, 0.01))], [("Roughness", 0.7)]))
else:
    for k in ("key_l", "key_r"):
        acts[k].light_component.set_light_color(unreal.LinearColor(1.0, 0.86, 0.7, 1))
    fill.set_light_color(unreal.LinearColor(*WARM, 1))
    fill.set_editor_property("intensity", FILL_CD * 0.1)
    # the Akari: a soft paper lamp above-left, close enough to fall off across the instrument
    light(unreal.PointLight, "look_akari", C + unreal.Vector(-30.0, 22.0, 45.0), intensity_units=unreal.LightUnits.CANDELAS,
          intensity=6.0, source_radius=18.0, soft_source_radius=10.0, attenuation_radius=600.0, color=WARM)
    dome = EAL.load_asset("/Game/Studio/MI_Dome")
    L.set_material_instance_vector_parameter_value(dome, "Color", unreal.LinearColor(0.010, 0.006, 0.003, 1))
    L.update_material_instance(dome)
    walnut = mi("MI_look_walnut", wood(), [("Tint", (0.42, 0.27, 0.17))], [("Tiling", 0.01)])   # the veneer scans pale: warm and darken to walnut
    if VARIANT == "bar":
        acts["studio_ground"].static_mesh_component.set_material(0, walnut)
    else:                                                      # barbody: walnut body on a deep warm ground
        acts["fixed__white_plate"].static_mesh_component.set_material(0, walnut)
        acts["studio_ground"].static_mesh_component.set_material(0, mi("MI_look_umber", surface, [("BaseColor", (0.035, 0.018, 0.010))], [("Roughness", 0.8)]))

# Hero view: in front of the instrument, a little to the left, looking down at its centre.
hp = unreal.Vector(18.0, 95.0, 62.0)                  # the front of the instrument is +y (the TV image is drawn with +y down)
hero = eas.spawn_actor_from_class(unreal.CameraActor, hp, unreal.MathLibrary.find_look_at_rotation(hp, unreal.Vector(0.0, -2.0, 4.0)))
hero.set_actor_label("look_hero")
hc = hero.camera_component
hc.set_editor_property("field_of_view", 38.0)
hc.set_editor_property("aspect_ratio", 16 / 9)
hc.set_editor_property("constrain_aspect_ratio", True)

if "driver" in acts:                                           # no live driver in the render
    eas.destroy_actor(acts["driver"])
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
qs = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem); q = qs.get_queue(); q.delete_all_jobs()
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name()
for view, cam in (("top", acts["tv_camera"]), ("hero", hero)):
    path = f"/Game/Review/Seq_look_{VARIANT}_{view}"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    seq = AT.create_asset(f"Seq_look_{VARIANT}_{view}", "/Game/Review", unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(24, 1)); seq.set_playback_start(0); seq.set_playback_end(1)
    b = seq.add_possessable(cam)
    sec = seq.add_track(unreal.MovieSceneCameraCutTrack).add_section(); sec.set_range(0, 1)
    sec.set_camera_binding_id(seq.get_portable_binding_id(seq, b))
    EAL.save_asset(path)
    job = q.allocate_new_job(unreal.MoviePipelineExecutorJob)
    job.sequence = unreal.SoftObjectPath(seq.get_path_name()); job.map = unreal.SoftObjectPath(world)
    cfg = job.get_configuration()
    out = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    out.output_directory = unreal.DirectoryPath(r"C:/dev/listening-station/design/renders/look")
    out.output_resolution = unreal.IntPoint(3840, 2160); out.file_name_format = f"{VARIANT}_{view}"; out.override_existing_output = True
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    cv = cfg.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
    for k, v in (("r.FidelityFX.FSR.Enabled", 0.0), ("r.ScreenPercentage", 100.0), ("r.Lumen.AsyncCompute", 0.0)):
        cv.add_or_update_console_variable(k, v)
    aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    aa.override_anti_aliasing = True; aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE
    aa.temporal_sample_count = 16; aa.engine_warm_up_count = 32; aa.render_warm_up_count = 32
qs.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
print("look_board:", VARIANT)
