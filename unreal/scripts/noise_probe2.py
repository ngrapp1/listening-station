import unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
unreal.SystemLibrary.execute_console_command(w, "r.MegaLights.NumSamplesPerPixel 4")
by = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
k = by["key"].light_component
k.set_editor_property("allow_mega_lights", MEGA)
k.set_editor_property("mega_lights_shadow_method", getattr(unreal.MegaLightsShadowMethod, METHOD))
k.set_editor_property("cast_raytraced_shadow", getattr(unreal.CastRayTracedShadow, RT))
unreal.AutomationLibrary.take_high_res_screenshot(3840, 2160, r"C:/dev/listening-station/design/renders/unreal/%s.png" % SHOT, by["tv_camera"])
