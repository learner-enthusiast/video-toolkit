#!/bin/bash
# Motion tests (pipeline/motion.md): render each clip at half size through gpu-run, then its motion strips.
# usage (from work/ or work/v2/): <toolkit>/tools/motion/motion_test.sh config/motion.json [clip ...]
# Config: {"clips": [{"name": "hook", "comp": "Main", "from": 0, "to": 170,
#                     "strips": [{"name": "scan to fleet", "from": 90, "to": 130}]}], "transitions": [...]}
# Output: qa/motion/<clip>.mp4 (with audio), qa/motion/strips/<clip>/*.jpg and, with "full_beats", qa/fill_check.json
W="$PWD"; TOOLS="$(cd "$(dirname "$0")/.." && pwd)"
. "$TOOLS/jobs/gl_env.sh"
CFG="${1:-}"; [ -f "$CFG" ] || { echo "usage: motion_test.sh <config.json> [clip ...]" >&2; exit 2; }
CFG="$(cd "$(dirname "$CFG")" && pwd)/$(basename "$CFG")"; shift
[ -d "$W/remotion" ] || { echo "run from the work folder (no remotion/ here)" >&2; exit 2; }
ROWS=$(python3 - "$CFG" "$@" <<'PY'
import json, sys
clips = json.load(open(sys.argv[1]))["clips"]
want = sys.argv[2:]
unknown = set(want) - {c["name"] for c in clips}
if unknown:
    sys.exit(f"unknown clip(s): {sorted(unknown)}")
for c in clips:
    if want and c["name"] not in want:
        continue
    seconds = (c["to"] - c["from"] + 1) / 30
    if not 4 <= seconds <= 8:
        sys.exit(f"clip {c['name']}: {seconds:.1f} s; a motion test is 4-8 s")
    print(c["name"], c["comp"], c["from"], c["to"], sep="\t")
PY
) || { echo "bad config $CFG" >&2; exit 2; }
OUT="$W/qa/motion"; mkdir -p "$OUT/strips" "$W/logs"; cd "$W/remotion"; fail=0; STRIPPED=()
while IFS=$'\t' read -r name comp from to; do
  echo "=== $name render $(date +%T)"
  timeout 1800 gpu-run npx remotion render src/index.ts "$comp" "$OUT/$name.mp4" --frames="$from-$to" --scale=0.5 --gl="$REMOTION_GL" --concurrency=2 --codec=h264 --crf=18 --offthreadvideo-cache-size-in-bytes=1000000000 --timeout=120000 > "$W/logs/motion-$name.log" 2>&1 < /dev/null
  rc=$?; echo "EXIT render $name $rc $(date +%T)"; [ $rc -ne 0 ] && { fail=1; tail -15 "$W/logs/motion-$name.log"; continue; }
  rm -rf "$OUT/strips/$name"
  # the strip is CPU work: build it while the next clip renders (pipeline/delegation.md §5, cpu lane)
  ( python3 "$TOOLS/motion/motion_strip.py" "$OUT/$name.mp4" --config "$CFG" --clip "$name" --out "$OUT/strips/$name" < /dev/null > "$W/logs/motion-strips-$name.log" 2>&1
    echo $? > "$W/logs/motion-strips-$name.rc" ) &
  STRIPPED+=("$name")
done <<< "$ROWS"
wait
for name in "${STRIPPED[@]}"; do
  cat "$W/logs/motion-strips-$name.log"; rc=$(cat "$W/logs/motion-strips-$name.rc")
  echo "EXIT strips $name $rc"; [ "$rc" != 0 ] && fail=1
done
# Fill check + geometry lint (pipeline/fill-check.md): flags are fixed before vision-qa; only a broken run fails here.
if python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); sys.exit(0 if c.get("full_beats") or c.get("geometry_beats") or any(x["from"] == 0 for x in c["clips"]) else 1)' "$CFG"; then
  PY=python3; command -v vt-python > /dev/null && PY=vt-python
  "$PY" "$TOOLS/qa/fill_check.py" --config "$CFG" --clips-dir "$OUT" --remotion "$W/remotion" --out "$W/qa/fill_check.json" < /dev/null
  rc=$?; echo "EXIT fill_check $rc"; [ $rc -ne 0 ] && fail=1
else
  echo 'fill_check skipped: no "full_beats", "geometry_beats" or opening clip in the config'
fi
echo EXIT_CHAIN
exit $fail
