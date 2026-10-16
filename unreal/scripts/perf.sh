#!/bin/sh
# 4K frame-time capture of the Plate level, standalone (no editor).
#   sh unreal/scripts/perf.sh <screen_percentage> <label>
SP=${1:-100}; LABEL=${2:-native}
UE="/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe"
"$UE" "C:/dev/listening-station/unreal/Station/Station.uproject" -game -windowed -ResX=3840 -ResY=2160 -ForceRes -nosplash \
  -ExecCmds="r.VSync 0,t.MaxFPS ${MAXFPS:-0},r.ScreenPercentage $SP,csvprofile frames=1800" -csvGpuStats -csvMetadata="label=$LABEL" &
sleep 75
taskkill //IM UnrealEditor.exe > /dev/null 2>&1; sleep 5; taskkill //F //IM UnrealEditor.exe > /dev/null 2>&1
ls -t /c/dev/listening-station/unreal/Station/Saved/Profiling/CSV/*.csv 2>/dev/null | head -1
