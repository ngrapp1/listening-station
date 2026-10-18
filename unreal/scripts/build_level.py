# Unreal 5 spike: build the Plate level from the imported model (run inside
# the editor; idempotent). Plinth millimetres -> Unreal cm: x right, y toward
# the viewer (Unreal is left-handed: Blender +y is Unreal -y), z up.
# Overrides: set STATE, EMISSIVE_SCALE, KEY_SCALE, EXPOSURE_BIAS, ARM_DEG as
# globals before exec.
import math
import unreal

PLINTH_W, PLINTH_D, PLINTH_H = 640.0, 384.0, 46.0
PLATTER_C, PIVOT_C, DIAL_C = (190.0, 194.0), (420.0, 318.0), (555.0, 150.0)
SCREEN_H = 0.86                       # plinth height share of the screen (registry instrument.height)
CAM_DIST = 1000.0                     # cm: a long lens, near orthographic
RING_RGB = (1.0, 0.42, 0.12)
STATES = {  # as design/instrument_model.py
    "lit": dict(key=10.0, world=0.6, ring=3.0, ring_rgb=(1.0, 0.97, 0.92), dots=2.0, gel=0.3),
    "night": dict(key=0.0, world=1.0, ring=14.0, ring_rgb=RING_RGB, dots=4.0, gel=3.0),
}
G = globals()
STATE = G.get("STATE", "night")
EMISSIVE_SCALE = G.get("EMISSIVE_SCALE", 1.0)   # Blender emission strength -> Unreal emissive
KEY_SCALE = G.get("KEY_SCALE", 0.25)            # Blender W -> Unreal candela (matched to Cycles at exposure 0)
EXPOSURE_BIAS = G.get("EXPOSURE_BIAS", 0.0)
ARM_DEG = G.get("ARM_DEG", 0.0)                 # arm rotation about its pivot, degrees ccw from +x
MESHES = "/Game/Plate/plate/StaticMeshes"
MATS = "/Game/Plate/plate/Materials"
TAG = "ls"


def U(x, y, z=0.0):
    return unreal.Vector((x - PLINTH_W / 2) / 10, -(y - PLINTH_D / 2) / 10, z / 10)


eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not unreal.EditorAssetLibrary.does_asset_exist("/Game/Plate"):
    les.new_level("/Game/Plate")
elif unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name() != "/Game/Plate.Plate":
    les.load_level("/Game/Plate")           # always the TV scene's own level, never whatever is open
for a in eas.get_all_level_actors():
    if TAG in [str(t) for t in a.tags] or a.get_class().get_name() in ("DirectionalLight", "SkyLight", "SkyAtmosphere", "ExponentialHeightFog", "VolumetricCloud"):
        eas.destroy_actor(a)


def spawn(cls, loc=None, rot=None, label=""):
    a = eas.spawn_actor_from_class(cls, loc or unreal.Vector(), rot or unreal.Rotator())
    a.tags = [TAG]
    a.set_actor_label(label)
    return a


def mesh_actor(path, label, movable=False):
    a = spawn(unreal.StaticMeshActor, label=label)
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE if movable else unreal.ComponentMobility.STATIC)
    c.set_static_mesh(unreal.EditorAssetLibrary.load_asset(path))
    return a


# The model: imported meshes are in world space; moving groups hang off a pivot.
pivots = {}
# The gel (design/instrument_model.py gel_capsule): the body scales in x from
# its left end; the right cap rides at the fill.
CAPSULE, LEVEL = (318.0, 26.0, 426.0, 44.0), 0.62
GEL_R = (CAPSULE[3] - CAPSULE[1]) / 2
GEL_CORE = CAPSULE[2] - CAPSULE[0] - 2 * GEL_R
GEL_LEFT = (CAPSULE[0] + GEL_R, (CAPSULE[1] + CAPSULE[3]) / 2)
GEL_Z = PLINTH_H - 3.8 + GEL_R
for g, c, z in (("platter", PLATTER_C, PLINTH_H), ("arm", PIVOT_C, PLINTH_H), ("dial", DIAL_C, PLINTH_H),
                ("gel_body", GEL_LEFT, GEL_Z), ("gel_cap_r", (GEL_LEFT[0] + GEL_CORE * LEVEL, GEL_LEFT[1]), GEL_Z)):
    p = spawn(unreal.StaticMeshActor, U(*c, z), label="pivot_" + g)
    p.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    pivots[g] = p
# Groups rebuilt in the model pass (design/plate_model.py, imported by
# unreal/scripts/review.py into /Game/Parts/<group>) replace the old meshes:
# their vertices are relative to the group's pivot, their materials come from
# the library (unreal/scripts/materials.py).
EAL = unreal.EditorAssetLibrary
rebuilt = {g for g in pivots if EAL.does_directory_exist(f"/Game/Parts/{g}")}
for path in EAL.list_assets(MESHES):
    name = path.split(".")[-1]
    g = name.split("__")[0]
    if g in rebuilt:
        continue
    a = mesh_actor(path, name, movable=g != "fixed")
    if g in pivots:
        a.attach_to_actor(pivots[g], "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD)
for g in rebuilt:
    for path in EAL.list_assets(f"/Game/Parts/{g}", recursive=True):
        sm = EAL.load_asset(path)
        if not isinstance(sm, unreal.StaticMesh):
            continue
        a = mesh_actor(path, sm.get_name(), movable=True)
        a.set_actor_location(pivots[g].get_actor_location(), False, False)
        if g == "platter" and sm.get_name() in ("platter__vinyl", "platter__vinyl_land"):
            # The record spins (held still, FSR averaged its grooves flat: the
            # life is in the motion); it is marked in custom stencil bit 0 so
            # FSR can trust each frame over history there (render.record_reactive),
            # which stops the still headshell's shadow being dragged into a trail.
            a.static_mesh_component.set_render_custom_depth(True)
            a.static_mesh_component.set_custom_depth_stencil_value(1)
        a.attach_to_actor(pivots[g], "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD)
        mi = f"/Game/Library/MI_{sm.get_name().split('__', 1)[-1]}"
        if EAL.does_asset_exist(mi):
            for i in range(sm.get_num_sections(0)):
                a.static_mesh_component.set_material(i, EAL.load_asset(mi))
pivots["arm"].set_actor_rotation(unreal.Rotator(0, 0, -ARM_DEG), False)

# Emitters: the state's emission (Blender strength x EMISSIVE_SCALE).
s = STATES[STATE]


exec(open(r"C:/dev/listening-station/unreal/scripts/emitters.py", encoding="utf-8").read())
GLOWS = {  # mesh actor prefix -> its emitter instance
    "fixed__ring_light": instance("MI_ring_light", s["ring_rgb"], s["ring"] * EMISSIVE_SCALE),
    "fixed__frosted_ring": instance("MI_frosted_ring", s["ring_rgb"], s["ring"] * 0.25 * EMISSIVE_SCALE, base=(0.9, 0.9, 0.9), rough=0.5),
    "fixed__dot_matrix": instance("MI_dot_matrix", (1.0, 1.0, 1.0), s["dots"] * EMISSIVE_SCALE, tex=f"/Game/Plate/plate/Textures/pl_dots", rough=0.08),
    "gel_": instance("MI_gel", RING_RGB, s["gel"] * EMISSIVE_SCALE, base=RING_RGB, rough=0.15),
    "arm__accent_point": instance("MI_accent", (1.0, 0.30, 0.04), 2.0 * EMISSIVE_SCALE, base=(1.0, 0.30, 0.04), rough=0.4),
}
for act in eas.get_all_level_actors():
    for prefix, mi in GLOWS.items():
        if act.get_actor_label().startswith(prefix):
            act.static_mesh_component.set_material(0, mi)
            if "ring" in prefix:      # the ring's own lights sit inside it
                act.static_mesh_component.set_cast_shadow(False)


# Each glow is also a real area light (Lumen alone under-lights small bright
# emitters): the screen a rect light emitting its own image, the gel a tube,
# the ring a circle of soft points. Ray-traced shadows on all of them.
RING_D = 312.0 + 2 * (2.0 + 9.0 / 2)          # ring centreline (platter + gap + half width)
RING_LIGHTS = 48
DISPLAY_C, DISPLAY_W, DISPLAY_D = (555.0, 268.0), 96.0, 170.0
LIGHT_GAIN = G.get("LIGHT_GAIN", 1.0)          # glow light vs its surface, tuned against Cycles


def glow_light(cls, loc, rot, rgb, nits, label):
    l = spawn(cls, loc, rot, label)
    c = l.light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", unreal.LightUnits.NITS)
    c.set_editor_property("intensity", nits * LIGHT_GAIN)
    c.set_light_color(unreal.LinearColor(*rgb, 1))
    c.set_editor_property("use_temperature", False)
    c.set_editor_property("attenuation_radius", 80.0)
    # Diffuse light only: glossy surfaces see the glowing part itself in
    # Lumen's ray-traced reflections (its true shape and image).
    c.set_editor_property("specular_scale", 0.0)
    return l


SCREEN_LIT = G.get("SCREEN_LIT", 0.084)       # share of the screen lit (mean of pl_dots); live: the dot matrix's lit share
scr = glow_light(unreal.RectLight, U(*DISPLAY_C, PLINTH_H + 1.4), unreal.Rotator(0, 90, 0), (1, 1, 1), s["dots"] * SCREEN_LIT * EMISSIVE_SCALE, "glow_screen")
scr.light_component.set_editor_property("source_width", DISPLAY_D / 10)
scr.light_component.set_editor_property("source_height", DISPLAY_W / 10)
scr.light_component.set_editor_property("barn_door_angle", 88.0)
gx0, gy0, gx1, gy1 = CAPSULE
gr = (gy1 - gy0) / 2
glen = (gx1 - gx0 - 2 * gr) * LEVEL
gel_l = glow_light(unreal.PointLight, U(gx0 + gr + glen / 2, (gy0 + gy1) / 2, PLINTH_H - 3.8 + gr), unreal.Rotator(0, 0, 0), RING_RGB, s["gel"] * EMISSIVE_SCALE, "glow_gel")
gel_l.light_component.set_editor_property("source_length", glen / 10)
gel_l.light_component.set_editor_property("source_radius", gr * 0.72 / 10)
for i in range(RING_LIGHTS):
    t = 2 * math.pi * i / RING_LIGHTS
    p = glow_light(unreal.PointLight, U(PLATTER_C[0] + RING_D / 2 * math.cos(t), PLATTER_C[1] + RING_D / 2 * math.sin(t), PLINTH_H), None,
                   s["ring_rgb"], s["ring"] * 0.125 * EMISSIVE_SCALE, "glow_ring_%02d" % i)
    p.light_component.set_editor_property("source_radius", 0.45)
    p.light_component.set_editor_property("soft_source_radius", 2.0)

# Studio: a dark room (an emissive dome, so Lumen sees it), ground, key light.
at = unreal.AssetToolsHelpers.get_asset_tools()
if not unreal.EditorAssetLibrary.does_asset_exist("/Game/Studio/M_Dome"):
    m = at.create_asset("M_Dome", "/Game/Studio", unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    col = unreal.MaterialEditingLibrary.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -300, 0)
    col.set_editor_property("parameter_name", "Color")
    unreal.MaterialEditingLibrary.connect_material_property(col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    unreal.MaterialEditingLibrary.recompile_material(m)
    unreal.EditorAssetLibrary.save_asset("/Game/Studio/M_Dome")
    mi = at.create_asset("MI_Dome", "/Game/Studio", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", m)
mi = unreal.EditorAssetLibrary.load_asset("/Game/Studio/MI_Dome")
w = 0.02 * s["world"]
unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(w, w, w, 1))
unreal.MaterialEditingLibrary.update_material_instance(mi)
unreal.EditorAssetLibrary.save_asset("/Game/Studio/MI_Dome")
dome = mesh_actor("/Engine/BasicShapes/Sphere", "studio_dome")
dome.set_actor_scale3d(unreal.Vector(600, 600, 600))
dome.static_mesh_component.set_material(0, mi)
dome.static_mesh_component.set_cast_shadow(False)
ground = mesh_actor("/Engine/BasicShapes/Plane", "studio_ground")
ground.set_actor_location(unreal.Vector(0, 0, -0.1), False, False)
ground.set_actor_scale3d(unreal.Vector(3, 3, 1))
ground.static_mesh_component.set_material(0, unreal.EditorAssetLibrary.load_asset("/Game/Library/MI_ground"))   # colour ground (album art)
sky = spawn(unreal.SkyLight, label="studio_sky")
sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
sky.light_component.set_editor_property("real_time_capture", False)
sky.light_component.recapture_sky()

# Key: two soft point lights round the record (owner, 18 October 2026: the
# single 1.6 m soft key smeared the record grey; small sources draw its
# bowtie). The driver places them live from light.key_*; these are the defaults.
KEY_CENTRE = unreal.Vector(-13.0, -0.2, 6.0)      # record centre, cm
for name, az in (("key_l", -150.0), ("key_r", -30.0)):
    a, e = math.radians(az), math.radians(35.0)
    kp = KEY_CENTRE + unreal.Vector(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)) * 80.0
    key = spawn(unreal.PointLight, kp, None, name)
    lc = key.light_component
    lc.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in (("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", s["key"] * KEY_SCALE), ("source_radius", 20.0),
                 ("attenuation_radius", 1000.0)):
        lc.set_editor_property(k, v)
    lc.set_visibility(s["key"] > 0)
# Fill: the former 1.6 m soft key, diffuse only (specular 0, light.fill_*),
# so the white plate keeps its soft light and the record stays black.
FILL_CD = 22.0 * KEY_SCALE
az, el = math.radians(-125.0), math.radians(45.0)
fp = unreal.Vector(math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)) * 110.0
fill = spawn(unreal.RectLight, fp, unreal.MathLibrary.find_look_at_rotation(fp, unreal.Vector()), "fill")
fc = fill.light_component
fc.set_mobility(unreal.ComponentMobility.MOVABLE)
for k, v in (("source_width", 160.0), ("source_height", 160.0), ("barn_door_angle", 90.0), ("attenuation_radius", 1000.0),
             ("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", FILL_CD * 0.6 if STATE == "lit" else 0.0), ("specular_scale", 0.0)):
    fc.set_editor_property(k, v)

# Camera: straight down, screen up = plinth +y, the plinth SCREEN_H of the height.
half_w = PLINTH_D / SCREEN_H * 16 / 9 / 2 / 10
cam = spawn(unreal.CameraActor, unreal.Vector(0, 0, CAM_DIST), unreal.Rotator(0, -90, -90), "tv_camera")
cc = cam.camera_component
cc.set_editor_property("field_of_view", math.degrees(2 * math.atan(half_w / CAM_DIST)))
cc.set_editor_property("aspect_ratio", 16 / 9)
cc.set_editor_property("constrain_aspect_ratio", True)
cam.set_editor_property("auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)

ppv = spawn(unreal.PostProcessVolume, label="look")
ppv.set_editor_property("unbound", True)
pp = ppv.settings
for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL), ("auto_exposure_apply_physical_camera_exposure", False),
             ("auto_exposure_bias", EXPOSURE_BIAS), ("motion_blur_amount", 0.0), ("bloom_intensity", 0.4),
             # Lumen at high quality (owner: start from ultra)
             ("lumen_final_gather_quality", 1.0), ("lumen_reflection_quality", 2.0), ("lumen_scene_lighting_quality", 2.0),
             ("lumen_scene_detail", 2.0), ("lumen_max_trace_distance", 2000.0)):
    pp.set_editor_property("override_" + k, True)
    pp.set_editor_property(k, v)
ppv.set_editor_property("settings", pp)


# The live drive (unreal/Station/Source/Station/LSDriver.cpp): the engine's
# stream moves the parts and sets the glows; this hands it parts, geometry and
# the Lit/Night values.
DRIVER = unreal.load_class(None, "/Script/Station.LSDriver")
if DRIVER:
    by = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
    d = spawn(DRIVER, label="driver")
    lit, night = STATES["lit"], STATES["night"]
    V2 = lambda k, f=1.0: unreal.Vector2D(night[k] * f, lit[k] * f)
    for k, v in (("camera", by["tv_camera"]), ("framing_half_width_cm", PLINTH_D / SCREEN_H * 16 / 9 / 2 / 10), ("platter_pivot", by["pivot_platter"]), ("arm_pivot", by["pivot_arm"]), ("gel_body_pivot", by["pivot_gel_body"]),
                 ("gel_cap_pivot", by["pivot_gel_cap_r"]), ("gel_meshes", [by[n] for n in by if n.startswith("gel_")]),
                 ("screen_mesh", by["fixed__dot_matrix"]), ("ring_mesh", by["fixed__ring_light"]), ("frost_mesh", by["fixed__frosted_ring"]),
                 ("dome", by["studio_dome"]), ("key_lights", [by["key_l"], by["key_r"]]), ("key_centre", KEY_CENTRE), ("fill_light", by["fill"]), ("ground_mesh", by["studio_ground"]), ("fill_cd", unreal.Vector2D(0.0, FILL_CD)), ("screen_light", by["glow_screen"]), ("gel_light", by["glow_gel"]),
                 ("ring_lights", [by[n] for n in sorted(by) if n.startswith("glow_ring_")]),
                 ("record_meshes", [by[n] for n in by if n == "platter__vinyl"]),
                 ("plinth_d_mm", PLINTH_D), ("pivot_mm", unreal.Vector2D(*PIVOT_C)), ("spindle_mm", unreal.Vector2D(*PLATTER_C)),
                 ("gel_core_mm", GEL_CORE), ("gel_model_fill", LEVEL), ("display_w_mm", DISPLAY_W), ("display_d_mm", DISPLAY_D),
                 ("key_cd", V2("key", KEY_SCALE)), ("ring_strength", V2("ring", EMISSIVE_SCALE)), ("dots_strength", V2("dots", EMISSIVE_SCALE)),
                 ("gel_strength", V2("gel", EMISSIVE_SCALE)), ("dome_level", V2("world", 0.02)),
                 ("ring_night_rgb", unreal.LinearColor(*night["ring_rgb"], 1)), ("ring_lit_rgb", unreal.LinearColor(*lit["ring_rgb"], 1)),
                 ("gel_rgb", unreal.LinearColor(*RING_RGB, 1)), ("ring_light_share", 0.125), ("frost_share", 0.25), ("light_gain", LIGHT_GAIN)):
        d.set_editor_property(k, v)

les.save_current_level()
les.pilot_level_actor(cam)
unreal.log("LS built %s" % STATE)
