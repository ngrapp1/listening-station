# Transforms of the driven parts in the running game.
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
acts = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
want = ("pivot_platter", "pivot_arm", "pivot_gel_body", "pivot_gel_cap_r", "glow_screen", "glow_gel")
for a in acts:
    n = a.get_actor_label() if hasattr(a, "get_actor_label") else a.get_name()
    if n in want:
        r, l, s = a.get_actor_rotation(), a.get_actor_location(), a.get_actor_scale3d()
        extra = ""
        if isinstance(a, unreal.Light):
            extra = " intensity %.4f" % a.light_component.intensity
        print("%-16s yaw %8.2f  z %6.3f  x %7.3f  sx %5.3f%s" % (n, r.yaw, l.z, l.x, s.x, extra))
