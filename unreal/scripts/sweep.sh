#!/bin/sh
# Tuning sweep of the packaged build at 4K (owner, 17 October 2026: tune, then
# decide). Each argument is one configuration: registry values as
# "id=value,id=value" (render.* in registry/params.toml), applied over the
# defaults. The engine must be running (ls-tool headless).
#   sh unreal/scripts/sweep.sh "" "render.gi_downsample=32" "render.screen_percentage=40"
ROOT=/c/dev/listening-station
EXE="$ROOT/unreal/Station/Packaged/Windows/Station.exe"
CSV="$ROOT/unreal/Station/Packaged/Windows/Station/Saved/Profiling/CSV"
DEFAULTS="render.max_fps=1000,render.fsr=false,render.fsr_mode=3,render.frame_generation=false,render.screen_percentage=50,render.tsr_history=200,render.reflection_max_roughness=0.4,render.reflection_hit_lighting=true,render.gi_downsample=16,render.shadow_samples=4,render.bloom_quality=5,render.motion_blur_quality=4"
set_param() {
  curl -s -X POST http://127.0.0.1:47800/api/cmd -H "Content-Type: application/json" -d "{\"cmd\":\"set\",\"id\":\"$1\",\"value\":$2}" > /dev/null
}
for cfg in "$@"; do
  for kv in $(echo "$DEFAULTS,$cfg" | tr ',' ' '); do
    set_param "${kv%%=*}" "${kv#*=}"
  done
  rm -rf "$CSV"
  "$EXE" -windowed -ResX=3840 -ResY=2160 -ForceRes -ExecCmds="r.VSync 0,csvprofile frames=1500" -csvGpuStats > /dev/null 2>&1 &
  sleep 30
  frame=$(curl -s -X POST http://127.0.0.1:47800/api/cmd -H "Content-Type: application/json" -d '{"cmd":"screenshot","source":"face"}' | python -c "import json,sys; print(json.load(sys.stdin)['result']['name'])")
  sleep 15
  taskkill //IM Station.exe > /dev/null 2>&1; sleep 4; taskkill //F //IM Station.exe > /dev/null 2>&1
  f=$(ls -t "$CSV"/*.csv 2>/dev/null | head -1)
  echo "== ${cfg:-defaults (uncapped)}  frame $frame"
  [ -n "$f" ] && cp "$f" /tmp/sweep.csv && python "$ROOT/unreal/scripts/csvstats.py" /tmp/sweep.csv | grep -E "GPUTime|fps|top"
done
