#!/bin/bash
# usage (from work/): tools/jobs/render_chain.sh [--segments [--dirty B03,B07]] [comp ...]   (default: every comp)
# Config (config/render_chain.json): {"outputs": {"<comp>": {"name": "<file without .mp4>", "mix": "audio/mix.wav"}}}
# Optional "out_dir" (relative to work/, default ../out): a re-compose in work/v2/ sets "../../out/v2".
# Optional per output "speed" (a sped-up trailer, pipeline/trailer.md): the picture is retimed at the encode;
# the mix must already be at that speed (tools/compose/mix.py reads it from audio/trailer_ranges.json).
# ENCODE_ONLY=1: skip the Remotion render and re-encode from the existing render/<comp>.mov (a new audio mix only).
# Loudness targets are CLAUDE.md -> House numbers.
# A Hindi twin ignores the config's names: tools/twin/outputs.py puts its two videos in the ENGLISH out/
# (-hindi names) and stops before any render if one exists that this twin didn't write.
# ProRes master per comp -> mux with the offline mix (audio/mix*.wav, pipeline/sound.md) + 2-pass loudnorm -> out/
# Concurrency: remotion_concurrency in config/machine.json (MACHINE_JSON overrides; fallback 3). A render that runs
# out of memory is retried once at concurrency - 2 (logged). Every mix is measured first, in parallel; the
# ebur128/probe/decode checks run on the CPU beside the next comp; with nvenc_beside_render the encode does too.
# --segments (fix loops, after the first full render): render/seg/<comp>/<from>-<to>.mov at beat starts from the
# timeline (~20-30 s; optional per output "timeline", default remotion/public/data/timeline.json), joined with
# the concat demuxer (-c copy). Only missing segments and those --dirty beats touch are rendered. Before the encode
# 3 frames per segment (start+12, middle, end-12) are rendered from the current code (one bundle, half scale) and diffed against the
# join; a stale segment re-renders. A join whose frame count differs from the comp's falls back to a full render.
. "$(cd "$(dirname "$0")" && pwd)/gl_env.sh"
TOOLS="$(cd "$(dirname "$0")/.." && pwd)"
SEG=0; DIRTY=""
while [ $# -gt 0 ]; do
  case $1 in
    --segments) SEG=1; shift ;;
    --dirty) [ -n "${2:-}" ] || { echo "--dirty needs beat ids" >&2; exit 2; }; SEG=1; DIRTY=$2; shift 2 ;;
    *) break ;;
  esac
done
MJ="${MACHINE_JSON:-$(dirname "$TOOLS")/config/machine.json}"
mget() { python3 "$TOOLS/jobs/machine_probe.py" --out "$MJ" --get "$1" "$2"; }
CONC=$(mget remotion_concurrency 3); NVENC_BESIDE=$(mget nvenc_beside_render false)
[[ $CONC =~ ^[1-9][0-9]*$ ]] || CONC=3
W="$PWD"; CFG="${RENDER_CONFIG:-$W/config/render_chain.json}"
[ -d "$W/remotion" ] || { echo "run from the project's work/ folder (no remotion/ here)" >&2; exit 2; }
ROWS=$(python3 -c 'import json,sys
for c, o in json.load(open(sys.argv[1]))["outputs"].items(): print(c, o["name"], o["mix"], o.get("speed", 1), o.get("timeline", "remotion/public/data/timeline.json"), sep="\t")' "$CFG") || { echo "bad config $CFG" >&2; exit 2; }
declare -A NAME MIX SPD TL; ALL=()
while IFS=$'\t' read -r c name mix spd tl; do NAME[$c]=$name; SPD[$c]=$spd; case $mix in /*) MIX[$c]=$mix;; *) MIX[$c]="$W/$mix";; esac
  case $tl in /*) TL[$c]=$tl;; *) TL[$c]="$W/$tl";; esac; ALL+=("$c"); done <<< "$ROWS"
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
# Named cues before any render: a cue added since the last timeline step fails here, not 40 s into Chromium.
if [ "${ENCODE_ONLY:-}" != 1 ]; then
  python3 "$TOOLS/captions/resolve_cues.py" --ensure --src src || { echo "cue_frames.json is stale or a cue fails: fix it, then render" >&2; exit 2; }
fi
SEGPY="$TOOLS/jobs/segments.py"
# One Remotion render with the house settings; out of memory -> once more at concurrency - 2.
master() {  # <comp> <out.mov> <log> [extra flags]
  local c=$1 out=$2 log=$3 conc=$CONC rc; shift 3
  timeout 3600 gpu-run npx remotion render src/index.ts "$c" "$out" --codec=prores --prores-profile=standard --gl="$REMOTION_GL" --concurrency=$conc --offthreadvideo-cache-size-in-bytes=2000000000 --timeout=120000 --muted "$@" > "$log" 2>&1
  rc=$?
  if [ $rc -ne 0 ] && [ $rc -ne 124 ] && grep -qiE "out of memory|ENOMEM|heap limit|SIGKILL|Killed" "$log"; then
    conc=$(( CONC - 2 )); [ $conc -lt 1 ] && conc=1
    echo "OOM $c at concurrency $CONC: retrying once at $conc $(date +%T)" | tee -a "$W/logs/render-oom.log"
    mv "$log" "$log.oom"
    timeout 3600 gpu-run npx remotion render src/index.ts "$c" "$out" --codec=prores --prores-profile=standard --gl="$REMOTION_GL" --concurrency=$conc --offthreadvideo-cache-size-in-bytes=2000000000 --timeout=120000 --muted "$@" > "$log" 2>&1
    rc=$?
  fi
  return $rc
}
join_segs() {  # <comp> <seg dir> <ranges>
  local a b; : > "$2/list.txt"
  while read -r a b; do echo "file '$2/$a-$b.mov'" >> "$2/list.txt"; done <<< "$3"
  ffmpeg -hide_banner -nostats -nostdin -y -f concat -safe 0 -i "$2/list.txt" -c copy "$W/render/$1.mov" >> "$W/logs/render-$1.log" 2>&1
}
seg_render() {  # <comp>: the segment cache path of one comp (header)
  local c=$1 S="$W/render/seg/$1" B="$W/render/seg/.bundle" LOG="$W/logs/render-$1.log" info FR FPS RANGES DR a b f n mid share stale
  mkdir -p "$S/.check"; : > "$LOG"
  if [ -z "${BUNDLED:-}" ]; then
    rm -rf "$B"; npx remotion bundle src/index.ts --out-dir="$B" >> "$W/logs/render-bundle.log" 2>&1 || { echo "bundle failed (logs/render-bundle.log)"; return 1; }
    BUNDLED=1
  fi
  info=$(timeout 600 gpu-run npx remotion compositions "$B" --gl="$REMOTION_GL" --timeout=120000 2>>"$LOG" | awk -v c="$c" '$1 == c {print $4, $2}')
  read -r FR FPS <<< "$info"
  [[ ${FR:-} =~ ^[0-9]+$ ]] || { echo "SEGMENTS $c: no frame count from remotion compositions; full render"; master "$c" "$W/render/$c.mov" "$LOG"; return; }
  RANGES=$(python3 "$SEGPY" plan "$S" "$FR" "$FPS" "${TL[$c]}") || return 1
  DR=""; if [ -n "$DIRTY" ]; then DR=$(python3 "$SEGPY" dirty "$S" "${TL[$c]}" "$DIRTY") || return 1; fi
  while read -r a b; do
    f="$S/$a-$b.mov"
    if [ ! -s "$f" ] || grep -qx "$a $b" <<< "$DR"; then
      echo "SEGMENT $c $a-$b render $(date +%T)"; master "$c" "$f" "$S/$a-$b.log" --frames="$a-$b" || { rm -f "$f"; return 1; }
    fi
  done <<< "$RANGES"
  for pass in 1 2; do
    join_segs "$c" "$S" "$RANGES" || return 1
    n=$(python3 "$SEGPY" frames "$W/render/$c.mov")
    if [ "$n" != "$FR" ]; then
      echo "SEGMENTS $c: join has $n frames, comp has $FR; full render" | tee -a "$W/logs/render-segments.log"
      master "$c" "$W/render/$c.mov" "$LOG"; return
    fi
    [ $pass = 2 ] && break
    # safety net: 3 frames of every segment (start+12, middle, end-12, clamped), from the current code, against the join
    stale=0
    while read -r a b; do
      for f in $(printf '%s\n' $(( a + 12 < b ? a + 12 : b )) $(( (a + b) / 2 )) $(( b - 12 > a ? b - 12 : a )) | awk '!seen[$0]++'); do
        timeout 600 gpu-run npx remotion still "$B" "$c" "$S/.check/$f-code.png" --frame=$f --scale=0.5 --gl="$REMOTION_GL" --timeout=120000 >> "$LOG" 2>&1 || return 1
        ffmpeg -hide_banner -nostdin -v error -y -i "$W/render/$c.mov" -vf "select=eq(n\,$f),scale=iw/2:ih/2" -frames:v 1 "$S/.check/$f-join.png" || return 1
        share=$(python3 "$SEGPY" diff "$S/.check/$f-code.png" "$S/.check/$f-join.png") || return 1
        if python3 -c "import sys; sys.exit(0 if float(sys.argv[1]) > 0.002 else 1)" "$share"; then
          echo "SEGMENT $c $a-$b stale (frame $f differs on $share of pixels): re-render" | tee -a "$W/logs/render-segments.log"
          master "$c" "$S/$a-$b.mov" "$S/$a-$b.log" --frames="$a-$b" || return 1; stale=1
          break
        fi
      done
    done <<< "$RANGES"
    [ $stale = 0 ] && break
  done
  echo "SEGMENTS $c ok: $(wc -l <<< "$RANGES") segment(s), $FR frames"
}
# Measure every mix first, in parallel (CPU); the encode applies the measured values.
for c in "${COMPS[@]}"; do
  ffmpeg -hide_banner -nostats -nostdin -i "${MIX[$c]}" -af alimiter=limit=0.69:level=false,loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p' > "$W/render/.loud-$c.json" &
done
wait
encode() {  # <comp>: the delivery encode; exit code to logs/chain-<comp>.rc
  local c=$1 D="${DEST[$1]}" A="${MIX[$1]}" M rc
  M=$(cat "$W/render/.loud-$c.json")
  g(){ echo "$M" | grep "\"$1\"" | sed 's/.*: "\(.*\)".*/\1/'; }
  LN="alimiter=limit=0.69:level=false,loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true,aresample=48000"
  VF=(); [ "${SPD[$c]}" != 1 ] && VF=(-vf "setpts=PTS/${SPD[$c]},fps=30")
  timeout 1800 gpu-run ffmpeg -hide_banner -nostats -nostdin -y -i "$W/render/$c.mov" -i "$A" -map 0:v -map 1:a "${VF[@]}" -af "$LN" -c:v h264_nvenc -preset p6 -tune hq -rc vbr -cq 19 -b:v 0 -maxrate 20M -profile:v high -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ac 2 -shortest -movflags +faststart "$D" >> "$W/logs/render-$c.log" 2>&1
  rc=$?; echo "EXIT encode $c $rc $(date +%T)"; echo $rc > "$W/logs/chain-$c.rc"
}
checks() {  # <comp>: ebur128, probe and decode check of the delivery, to logs/chain-<comp>.checks
  local D="${DEST[$1]}"
  { ffmpeg -hide_banner -nostats -nostdin -i "$D" -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):" | tr -s ' ' | tr '\n' ' '; echo
    ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate,nb_frames -of compact "$D"
    ffmpeg -v error -nostdin -i "$D" -f null - 2>&1 | head -3; echo "DECODE_CHECK $1 done"; } > "$W/logs/chain-$1.checks"
}
fail=0
for c in "${COMPS[@]}"; do
  rm -f "$W/logs/chain-$c.out" "$W/logs/chain-$c.rc" "$W/logs/chain-$c.checks"
  echo "=== $c render start $(date +%T)"
  if [ "${ENCODE_ONLY:-}" = 1 ]; then
    [ -s "$W/render/$c.mov" ] || { echo "ENCODE_ONLY: no $W/render/$c.mov" >&2; fail=1; continue; }
    echo "ENCODE_ONLY: reusing render/$c.mov"; : > "$W/logs/render-$c.log"
  elif [ $SEG = 1 ]; then
    seg_render "$c"; rc=$?; echo "EXIT render $c $rc $(date +%T)"; [ $rc -ne 0 ] && { fail=1; continue; }
  else
    master "$c" "$W/render/$c.mov" "$W/logs/render-$c.log"
    rc=$?; echo "EXIT render $c $rc $(date +%T)"; [ $rc -ne 0 ] && { fail=1; continue; }
  fi
  # NVENC beside the next render only when machine.json allows it; the checks always run beside it (CPU)
  if [ "$NVENC_BESIDE" = true ]; then { encode "$c"; checks "$c"; } > "$W/logs/chain-$c.out" 2>&1 &
  else encode "$c" > "$W/logs/chain-$c.out" 2>&1; checks "$c" & fi
done
wait
for c in "${COMPS[@]}"; do
  [ -f "$W/logs/chain-$c.rc" ] || continue
  cat "$W/logs/chain-$c.out" "$W/logs/chain-$c.checks" 2>/dev/null
  [ "$(cat "$W/logs/chain-$c.rc")" = 0 ] || fail=1
done
echo EXIT_CHAIN
exit $fail
