# A still from the TV camera: SHOT (file name), RES (width).
import unreal
cam = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.get_actor_label() == "tv_camera"][0]
r = globals().get("RES", 1920)
unreal.AutomationLibrary.take_high_res_screenshot(r, r * 9 // 16, r"C:/dev/listening-station/design/renders/unreal/%s.png" % SHOT, cam)
