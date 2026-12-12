#!/bin/bash
# Motion tests (pipeline/motion.md): render each clip at half size through gpu-run, then its motion strips.
# usage (from work/ or work/v2/): <toolkit>/tools/motion/motion_test.sh config/motion.json [clip ...]
# Config: {"clips": [{"name": "hook", "comp": "Main", "from": 0, "to": 170,
#                     "strips": [{"name": "scan to fleet", "from": 90, "to": 130}]}], "transitions": [...]}
# Output: qa/motion/<clip>.mp4 (voice from audio/voice.wav + audio/sfx.wav muxed in), qa/motion/strips/<clip>/*.jpg and, with "full_beats", qa/fill_check.json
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
# named cues first (resolve_cues.py --ensure): a stale cue_frames.json fails here, before any clip renders
python3 "$TOOLS/captions/resolve_cues.py" --ensure --src src || { echo "cue_frames.json is stale or a cue fails: fix it, then rerun" >&2; exit 2; }
# the cut voice for Studio previews (Main.tsx plays it only outside a render, pipeline/sound.md)
[ -f "$W/audio/voice.wav" ] && mkdir -p public && cp "$W/audio/voice.wav" public/voice.wav
while IFS=$'\t' read -r name comp from to; do
  echo "=== $name render $(date +%T)"
  timeout 1800 gpu-run npx remotion render src/index.ts "$comp" "$OUT/$name.mp4" --frames="$from-$to" --scale=0.5 --gl="$REMOTION_GL" --concurrency=2 --codec=h264 --crf=18 --offthreadvideo-cache-size-in-bytes=1000000000 --timeout=120000 > "$W/logs/motion-$name.log" 2>&1 < /dev/null
  rc=$?; echo "EXIT render $name $rc $(date +%T)"; [ $rc -ne 0 ] && { fail=1; tail -15 "$W/logs/motion-$name.log"; continue; }
  rm -rf "$OUT/strips/$name"
  # Remotion's render is silent (pipeline/sound.md §7): mux this clip's slice of the cut voice (+ the SFX track when there is one)
  if [ -f "$W/audio/voice.wav" ]; then
    SS=$(python3 -c "print($from/30)"); DUR=$(python3 -c "print(($to-$from+1)/30)")
    if [ -f "$W/audio/sfx.wav" ]; then
      ffmpeg -nostdin -y -hide_banner -loglevel error -i "$OUT/$name.mp4" -ss "$SS" -t "$DUR" -i "$W/audio/voice.wav" -ss "$SS" -t "$DUR" -i "$W/audio/sfx.wav" \
        -filter_complex "[1:a][2:a]amix=inputs=2:normalize=0[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest "$OUT/$name.mux.mp4"
    else
      ffmpeg -nostdin -y -hide_banner -loglevel error -i "$OUT/$name.mp4" -ss "$SS" -t "$DUR" -i "$W/audio/voice.wav" \
        -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest "$OUT/$name.mux.mp4"
    fi
    if [ $? -eq 0 ]; then mv "$OUT/$name.mux.mp4" "$OUT/$name.mp4"; echo "muxed audio into $name"; else echo "WARN: audio mux failed for $name" >&2; fail=1; fi
    # lip sync, before any full render (a Main clip's frames are rough-cut frames)
    if [ "$comp" = Main ] && [ -f "$W/../out/roughcut_preview.mp4" ] && command -v vt-python > /dev/null; then
      vt-python "$TOOLS/qa/av_sync.py" "$OUT/$name.mp4" --ref "$W/../out/roughcut_preview.mp4" --range "$from:$((to+1))" \
        --out "$W/qa/av_sync_motion_$name.json" < /dev/null || fail=1
    fi
  else
    echo "WARN: $W/audio/voice.wav missing: $name has no sound" >&2
  fi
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
