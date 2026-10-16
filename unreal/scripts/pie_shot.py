# A still of the running game (Play in Editor) through its camera.
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
unreal.SystemLibrary.execute_console_command(w, "HighResShot 1920x1080 filename=C:/dev/listening-station/design/renders/unreal/%s.png" % SHOT)
