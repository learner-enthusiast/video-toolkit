#!/bin/bash
# usage (from work/): tools/jobs/render_chain.sh [comp ...]   (default: every comp in the config, in order)
# Config (config/render_chain.json): {"outputs": {"<comp>": {"name": "<file without .mp4>", "mix": "audio/mix.wav"}}}
# Optional "out_dir" (relative to work/, default ../out): a re-compose in work/v2/ sets "../../out/v2".
# Optional per output "speed" (a sped-up trailer, pipeline/trailer.md): the picture is retimed at the encode;
# the mix must already be at that speed (tools/compose/mix.py reads it from audio/trailer_ranges.json).
# ENCODE_ONLY=1: skip the Remotion render and re-encode from the existing render/<comp>.mov (a new audio mix only).
# Loudness targets are CLAUDE.md -> House numbers.
# A Hindi twin ignores the config's names: tools/twin/outputs.py puts its two videos in the ENGLISH out/
# (-hindi names) and stops before any render if one exists that this twin didn't write.
# ProRes master per comp -> mux with the offline mix (audio/mix*.wav, pipeline/sound.md) + 2-pass loudnorm -> out/
. "$(cd "$(dirname "$0")" && pwd)/gl_env.sh"
TOOLS="$(cd "$(dirname "$0")/.." && pwd)"
W="$PWD"; CFG="${RENDER_CONFIG:-$W/config/render_chain.json}"
[ -d "$W/remotion" ] || { echo "run from the project's work/ folder (no remotion/ here)" >&2; exit 2; }
ROWS=$(python3 -c 'import json,sys
for c, o in json.load(open(sys.argv[1]))["outputs"].items(): print(c, o["name"], o["mix"], o.get("speed", 1), sep="\t")' "$CFG") || { echo "bad config $CFG" >&2; exit 2; }
declare -A NAME MIX SPD; ALL=()
while IFS=$'\t' read -r c name mix spd; do NAME[$c]=$name; SPD[$c]=$spd; case $mix in /*) MIX[$c]=$mix;; *) MIX[$c]="$W/$mix";; esac; ALL+=("$c"); done <<< "$ROWS"
OUT_REL=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("out_dir", "../out"))' "$CFG")
case $OUT_REL in /*) OUT="$OUT_REL";; *) OUT="$W/$OUT_REL";; esac; mkdir -p "$W/render" "$W/logs"; cd "$W/remotion"
COMPS=("$@"); [ ${#COMPS[@]} -eq 0 ] && COMPS=("${ALL[@]}")
for c in "${COMPS[@]}"; do [ -n "${NAME[$c]:-}" ] || { echo "comp $c is not in $CFG" >&2; exit 2; }; done
declare -A DEST
for c in "${COMPS[@]}"; do DEST[$c]="$OUT/${NAME[$c]}.mp4"; done
NAMES=(); for c in "${COMPS[@]}"; do NAMES+=("${NAME[$c]}"); done
TARGETS=$(python3 "$TOOLS/twin/outputs.py" "$W" render "${NAMES[@]}") || exit 2
if [ -n "$TARGETS" ]; then
  [ "$OUT_REL" = "../out" ] || { echo "a twin has no out_dir: remove it from $CFG" >&2; exit 2; }
  i=0; while IFS= read -r t; do DEST[${COMPS[$i]}]=$t; i=$((i+1)); done <<< "$TARGETS"
else
  mkdir -p "$OUT"
fi
fail=0
for c in "${COMPS[@]}"; do
  D="${DEST[$c]}"
  echo "=== $c render start $(date +%T)"
  if [ "${ENCODE_ONLY:-}" = 1 ]; then
    [ -s "$W/render/$c.mov" ] || { echo "ENCODE_ONLY: no $W/render/$c.mov" >&2; fail=1; continue; }
    echo "ENCODE_ONLY: reusing render/$c.mov"; : > "$W/logs/render-$c.log"
  else
  timeout 3600 gpu-run npx remotion render src/index.ts "$c" "$W/render/$c.mov" --codec=prores --prores-profile=standard --gl="$REMOTION_GL" --concurrency=3 --offthreadvideo-cache-size-in-bytes=2000000000 --timeout=120000 --muted > "$W/logs/render-$c.log" 2>&1
  rc=$?; echo "EXIT render $c $rc $(date +%T)"; [ $rc -ne 0 ] && { fail=1; continue; }
  fi
  A="${MIX[$c]}"
  M=$(ffmpeg -hide_banner -nostats -i "$A" -af alimiter=limit=0.69:level=false,loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
  g(){ echo "$M" | grep "\"$1\"" | sed 's/.*: "\(.*\)".*/\1/'; }
  LN="alimiter=limit=0.69:level=false,loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true,aresample=48000"
  VF=(); [ "${SPD[$c]}" != 1 ] && VF=(-vf "setpts=PTS/${SPD[$c]},fps=30")
  timeout 1800 gpu-run ffmpeg -hide_banner -nostats -y -i "$W/render/$c.mov" -i "$A" -map 0:v -map 1:a "${VF[@]}" -af "$LN" -c:v h264_nvenc -preset p6 -tune hq -rc vbr -cq 19 -b:v 0 -maxrate 20M -profile:v high -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ac 2 -shortest -movflags +faststart "$D" >> "$W/logs/render-$c.log" 2>&1
  rc=$?; echo "EXIT encode $c $rc $(date +%T)"; [ $rc -ne 0 ] && fail=1
  ffmpeg -hide_banner -nostats -i "$D" -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):" | tr -s ' ' | tr '\n' ' '; echo
  ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate,nb_frames -of compact "$D"
  ffmpeg -v error -i "$D" -f null - 2>&1 | head -3; echo "DECODE_CHECK $c done"
done
echo EXIT_CHAIN
exit $fail
