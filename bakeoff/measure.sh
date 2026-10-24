#!/bin/bash
# Bake-off measurement, same for every renderer (bakeoff/RESULTS.md method):
# playing: engine stats sampled 5 times over 10 s; paused: a 12-frame burst, pixels
# changing by more than 60 of 255 between any frames, display column (x >= 2650) excluded.
# Usage: bakeoff/measure.sh <label> <burst glob, newest 12 used>
cd "$(dirname "$0")/.."
cmd() { curl -s -X POST http://127.0.0.1:47800/api/cmd -H Content-Type:application/json -d "$1" >/dev/null; }
cmd '{"cmd":"play"}'; sleep 15
f0=$(curl -s http://127.0.0.1:47800/api/state | python -c "import json,sys; print(json.load(sys.stdin)['face_stats']['frames'])"); sleep 3
f1=$(curl -s http://127.0.0.1:47800/api/state | python -c "import json,sys; print(json.load(sys.stdin)['face_stats']['frames'])")
[ "$f1" -gt "$f0" ] || { echo "$1: stats are stale (frames $f0 -> $f1); is the renderer connected?"; exit 1; }
for i in 1 2 3 4 5; do curl -s http://127.0.0.1:47800/api/state | python -c "import json,sys; s=json.load(sys.stdin)['face_stats']; print('$1 playing', round(s['fps'],1), round(s['frame_ms_p50'],2), round(s['frame_ms_p999'],2), 'gpu', round(s.get('gpu_ms_p50') or 0,2), s['output'])"; sleep 2; done
cmd '{"cmd":"pause"}'; sleep 8
cmd "{\"cmd\":\"set\",\"id\":\"system.capture_burst\",\"value\":$RANDOM}"; sleep 15
python - "$1" "$2" <<'PY'
import sys, glob, os
import numpy as np
from PIL import Image
files = sorted(glob.glob(sys.argv[2]), key=os.path.getmtime)[-12:]
a = np.stack([np.asarray(Image.open(f).convert('L'), dtype=np.int16)[:, :2650] for f in files])
print(sys.argv[1], 'paused flicker pixels >60:', int(((a.max(0) - a.min(0)) > 60).sum()), 'frames', len(files))
PY
cmd '{"cmd":"play"}'
