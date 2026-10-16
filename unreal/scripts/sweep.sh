#!/bin/sh
# Tuning sweep of the packaged build at 4K (owner, 17 October 2026: tune, then
# decide). Each config is "max_fps screen_percentage reflection_downsample
# megalights"; the engine must be running (ls-tool headless).
#   sh unreal/scripts/sweep.sh "120 50 1 true" "60 50 1 true" ...
ROOT=/c/dev/listening-station
EXE=$(find "$ROOT/unreal/Station/Packaged" -maxdepth 2 -name "Station.exe" | head -1)
CSV="$ROOT/unreal/Station/Packaged/Windows/Station/Saved/Profiling/CSV"
set_param() {
  curl -s -X POST http://127.0.0.1:47800/api/cmd -H "Content-Type: application/json" -d "{\"cmd\":\"set\",\"id\":\"$1\",\"value\":$2}" > /dev/null
}
for cfg in "$@"; do
  set -- $cfg
  set_param render.max_fps "$1"
  set_param render.screen_percentage "$2"
  set_param render.reflection_downsample "$3"
  set_param render.megalights "$4"
  rm -rf "$CSV"
  "$EXE" -windowed -ResX=3840 -ResY=2160 -ForceRes -ExecCmds="r.VSync 0,csvprofile frames=1500" -csvGpuStats &
  sleep 25
  util=$(typeperf "\\GPU Engine(*engtype_3D)\\Utilization Percentage" -sc 10 2>/dev/null | python -c "
import sys, csv
rows = [r for r in csv.reader(sys.stdin) if len(r) > 1][1:]
tot = [sum(float(x) for x in r[1:] if x.strip()) for r in rows if all(x.replace('.', '', 1).strip().isdigit() or not x.strip() for x in r[1:])]
print('%.0f' % (sum(tot) / len(tot)) if tot else '?')")
  sleep 20
  taskkill //IM Station.exe > /dev/null 2>&1; sleep 4; taskkill //F //IM Station.exe > /dev/null 2>&1
  f=$(ls -t "$CSV"/*.csv 2>/dev/null | head -1)
  echo "== max_fps $1, screen $2%, reflections /$3, megalights $4: GPU 3D util ${util}%"
  [ -n "$f" ] && cp "$f" /tmp/sweep.csv && python "$ROOT/unreal/scripts/csvstats.py" /tmp/sweep.csv | head -5
done
