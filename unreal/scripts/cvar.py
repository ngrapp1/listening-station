import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
for c in CMDS:
    unreal.SystemLibrary.execute_console_command(w, c)
