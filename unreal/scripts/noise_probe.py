# One still of the TV camera after applying console variables and key-light
# settings: CVARS (list), KEY_MEGA (bool), SHOT (name).
import unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
for c in CVARS:
    unreal.SystemLibrary.execute_console_command(w, c)
by = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
by["key"].light_component.set_editor_property("allow_mega_lights", KEY_MEGA)
unreal.AutomationLibrary.take_high_res_screenshot(3840, 2160, r"C:/dev/listening-station/design/renders/unreal/%s.png" % SHOT, by["tv_camera"])
