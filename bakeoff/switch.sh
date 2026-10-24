#!/bin/bash
# TV comparison: close whichever renderer is running and start the other on the engine stream.
# Usage: bakeoff/switch.sh unreal|godot
taskkill //IM Station.exe //F >/dev/null 2>&1
taskkill //IM Godot_v4.7.2-stable_win64_console.exe //F >/dev/null 2>&1
taskkill //IM Godot_v4.7.2-stable_win64.exe //F >/dev/null 2>&1
case "$1" in
  unreal) powershell -c "Start-Process 'C:\dev\listening-station\unreal\Station\Packaged\Windows\Station.exe'" ;;
  godot) (cd "$(dirname "$0")/godot" && /c/dev/tools/godot/Godot_v4.7.2-stable_win64.exe --path . >/dev/null 2>&1 &) ;;
  *) echo "usage: $0 unreal|godot"; exit 1 ;;
esac
