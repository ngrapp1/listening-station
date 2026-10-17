#!/bin/sh
# The running face's live numbers and the current graphics tier.
python - <<'EOF'
import json, urllib.request
get = lambda p: json.load(urllib.request.urlopen("http://127.0.0.1:47800" + p))
q = get("/api/bootstrap")["values"]["render.quality"]
f = get("/api/state")["face_stats"]
print("%s | %s %dx%d | %.1f fps (p50 %.2f ms, p99.9 %.2f ms) | GPU %.2f ms (max %.2f) | dropped %d of %d" % (
    q, f["output"], f["width"], f["height"], f["fps"], f["frame_ms_p50"], f["frame_ms_p999"], f["gpu_ms_p50"] or 0, f["gpu_ms_max"] or 0, f["dropped"], f["frames"]))
EOF
