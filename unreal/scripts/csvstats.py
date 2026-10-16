# Summarise an Unreal CSV profile: frame and GPU times (ms), skipping warm-up.
#   python unreal/scripts/csvstats.py <profile.csv>
import csv
import statistics
import sys

rows = list(csv.reader(open(sys.argv[1], encoding="utf-8", errors="ignore")))
head = rows[0]
fi = head.index("FrameTime")


def num(s):
    try:
        return float(s)
    except ValueError:
        return None


data = [r for r in rows[1:] if len(r) > fi and num(r[fi]) is not None]
data = data[len(data) // 6:]                      # skip the first sixth (shader/streaming warm-up)
cols = ["FrameTime", "GameThreadTime", "RenderThreadTime", "GPUTime"]
gpu = {h: statistics.median([num(r[i]) or 0 for r in data if len(r) > i]) for i, h in enumerate(head) if h.startswith("GPU/")}
for col in cols:
    if col in head:
        i = head.index(col)
        v = sorted(num(r[i]) for r in data if len(r) > i and num(r[i]) is not None)
        print("%-18s p50 %6.2f  p99 %6.2f  ms" % (col, statistics.median(v), v[int(len(v) * 0.99)]))
ft = [num(r[fi]) for r in data]
print("frames %d, fps %.1f" % (len(ft), 1000 / statistics.mean(ft)))
print("top GPU passes (p50 ms):", ", ".join("%s %.2f" % (k[4:], v) for k, v in sorted(gpu.items(), key=lambda kv: -kv[1])[:10]))
