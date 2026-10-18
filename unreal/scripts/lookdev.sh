#!/bin/sh
# Look-development set for a part (owner, 18 October 2026): every light rig on
# the default edition, the moving light at a few angles, every record edition
# under the product rig. Runs review.py once per configuration (the editor
# must be open) and waits for each render.
#   sh unreal/scripts/lookdev.sh platter
ROOT=/c/dev/listening-station
GROUP=${1:-platter}
OUT=$ROOT/design/renders/review
HERO="'hero': ((-30,40,22), (-22,-53), 50)"
TOP="'top': ((0,0,100), (-90,-90), 100)"
run() {   # prelude, expected file names... (skipped when all exist: delete them to re-render)
  pre=$1; shift
  missing=0
  for f in "$@"; do [ -f "$OUT/$f.png" ] || missing=1; done
  if [ $missing = 0 ]; then echo "kept $*"; return; fi
  python "$ROOT/unreal/scripts/ue.py" "GROUP='$GROUP'; SKIP_IMPORT=True; $pre" "$ROOT/unreal/scripts/review.py" | grep -E "FAILED|Error" | head -3
  for f in "$@"; do
    n=0
    until [ -f "$OUT/$f.png" ] || [ $n -ge 240 ]; do sleep 5; n=$((n + 1)); done
    [ -f "$OUT/$f.png" ] && echo "rendered $f" || echo "MISSING $f"
  done
}
for rig in studio product daylight lamp club; do
  run "RIG='$rig'; EDITION='black'; CAMS={$HERO, $TOP}" "${GROUP}_${rig}_black_hero" "${GROUP}_${rig}_black_top"
done
for turn in 0 45 90; do
  run "RIG='moving'; TURN=$turn; EDITION='black'; CAMS={'top$turn': ((0,0,100), (-90,-90), 100)}" "${GROUP}_moving_black_top$turn"
done
for turn in 0 45 90; do   # lights high, near the TV's viewing axis
  run "RIG='moving'; TURN=$turn; ELEV=70; EDITION='black'; CAMS={'hightop$turn': ((0,0,100), (-90,-90), 100)}" "${GROUP}_moving_black_hightop$turn"
done
for ed in black smoke red orange silver iridescent; do
  run "RIG='product'; EDITION='$ed'; CAMS={$HERO}" "${GROUP}_product_${ed}_hero"
done
