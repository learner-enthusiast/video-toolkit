#!/usr/bin/env bash
# Deterministic heavy-job runner (pipeline/delegation.md §5, the only place that explains lanes).
# usage: tools/jobs/batch.sh projects/<name>/work/jobs/<name>.batch
# One job per line, `#` comments allowed:
#   NN-name | timeout-seconds | output-path | command (bash; may contain pipes)
#   NN-name | timeout-seconds | output-path | lane[,mem=6G][,after=02-a+03-b][,excl] | command
# A batch with no lane field runs exactly as before: one job at a time, in file order, stopping at the first
# failure. With lanes (gpu 1 slot · enc shares it unless machine.json says nvenc_beside_render · cpu · net 2),
# a job starts when its lane has a slot, its `after` jobs are done, MemAvailable > mem (default 1G) + 1G and the
# 1-min load < cores x 0.9; `excl` runs alone; a line without a lane in a laned batch runs alone after every
# earlier line. The first failure stops new starts; running jobs finish; jobs not started are `skipped`.
# Jobs run from the work/ folder (the parent of the batch file's folder), through run.sh.
# Exit: 0 all done · 1 a job failed · 2 bad batch file (nothing ran) · 3 another batch is running.
set -u
FILE=${1:-}
[ -f "$FILE" ] || { echo "usage: batch.sh <batch-file>" >&2; exit 2; }
JOBS=$(cd "$(dirname "$FILE")" && pwd); WORK=$(dirname "$JOBS")
HERE="$(cd "$(dirname "$0")" && pwd)"; RUN="$HERE/run.sh"
trim() { local s=$1; s="${s#"${s%%[![:space:]]*}"}"; printf '%s' "${s%"${s##*[![:space:]]}"}"; }
LANE_RE='^(gpu|enc|cpu|net)(,(mem=[1-9][0-9]*[GM]|after=[A-Za-z0-9][A-Za-z0-9._-]*(\+[A-Za-z0-9][A-Za-z0-9._-]*)*|excl))*$'

# Parse and check the whole file before running anything.
ids=(); limits=(); outputs=(); commands=(); lanes=(); n=0; laned=0; declare -A seen idx
while IFS= read -r line || [ -n "$line" ]; do
  n=$((n+1)); line=$(trim "$line")
  [ -z "$line" ] && continue
  [[ $line == \#* ]] && continue
  IFS='|' read -r id limit output command <<< "$line"
  id=$(trim "$id"); limit=$(trim "${limit:-}"); output=$(trim "${output:-}"); command=$(trim "${command:-}")
  lane=""
  if [[ $command == *"|"* ]]; then
    first=$(trim "${command%%|*}")
    if [[ $first =~ $LANE_RE ]]; then lane=$first; command=$(trim "${command#*|}"); laned=1; fi
  fi
  if ! [[ $id =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ && $limit =~ ^[1-9][0-9]*$ ]] || [ -z "$output" ] || [ -z "$command" ]; then
    echo "batch.sh: line $n: expected 'id | timeout | output | [lane |] command'" >&2; exit 2
  fi
  [ -z "${seen[$id]:-}" ] || { echo "batch.sh: line $n: duplicate job id $id" >&2; exit 2; }
  if [[ $lane == *after=* ]]; then
    deps=${lane#*after=}; deps=${deps%%,*}
    for d in ${deps//+/ }; do
      [ -n "${seen[$d]:-}" ] || { echo "batch.sh: line $n: after=$d is not an earlier job" >&2; exit 2; }
    done
  fi
  seen[$id]=1; idx[$id]=${#ids[@]}
  ids+=("$id"); limits+=("$limit"); outputs+=("$output"); commands+=("$command"); lanes+=("$lane")
done < "$FILE"
[ ${#ids[@]} -gt 0 ] || { echo "batch.sh: no jobs in $FILE" >&2; exit 2; }

exec 9> "$JOBS/.batch.lock"
flock -n 9 || { echo "batch.sh: another batch is running in $JOBS" >&2; exit 3; }

# Stale results from an earlier run must not read as this run's.
for id in "${ids[@]}"; do rm -f "$JOBS/$id.status" "$JOBS/$id.status.tmp" "$JOBS/$id.log"; done

if [ $laned = 0 ]; then
  for i in "${!ids[@]}"; do
    id=${ids[$i]}
    echo "START $id ($((i+1))/${#ids[@]}) $(date +%T)"
    # 9>&-: a job must not inherit the lock.
    (cd "$WORK" && JOBS_DIR="$JOBS" bash "$RUN" "$id" "${limits[$i]}" "${outputs[$i]}" -- bash -c "set -o pipefail; ${commands[$i]}" 9>&-)
    rc=$?
    if [ $rc -ne 0 ]; then
      echo "BATCH FAILED at $id exit=$rc (status: $JOBS/$id.status); $(( ${#ids[@]} - i - 1 )) job(s) not run"
      exit 1
    fi
    echo "DONE $id $(date +%T)"
  done
  echo "BATCH DONE ${#ids[@]} job(s)"
  exit 0
fi

# ---- Lanes -------------------------------------------------------------------------------------------------
M="${MACHINE_JSON:-$(dirname "$(dirname "$HERE")")/config/machine.json}"
[ -f "$M" ] || python3 "$HERE/machine_probe.py" --out "$M" || echo "batch.sh: machine probe failed; using nproc" >&2
get() { python3 "$HERE/machine_probe.py" --out "$M" --get "$1" "$2"; }
CORES=$(get cores "$(nproc)"); NVENC_BESIDE=$(get nvenc_beside_render false)
CPU_BUSY=$(( CORES / 2 - 1 )); [ $CPU_BUSY -lt 1 ] && CPU_BUSY=1
CPU_IDLE=$(( CORES - 1 )); [ $CPU_IDLE -lt 1 ] && CPU_IDLE=1
LOAD_MAX=$(( CORES * 9 ))   # compared with load x 10
FORCE_AFTER=${BATCH_FORCE_AFTER:-600}   # nothing of ours running and still not admitted: start anyway, logged

N=${#ids[@]}; declare -a state pid ready t_start lane_of mem_of excl_of deps_of
for i in "${!ids[@]}"; do
  l=${lanes[$i]}; state[$i]=pending; pid[$i]=""; ready[$i]=""; mem_of[$i]=1024; excl_of[$i]=0; deps_of[$i]=""
  if [ -z "$l" ]; then
    # a line without a lane: alone, after every earlier line (the old behaviour)
    lane_of[$i]=serial; excl_of[$i]=1; deps_of[$i]="${ids[*]:0:$i}"
  else
    lane_of[$i]=${l%%,*}
    IFS=',' read -ra opts <<< "$l"
    for o in "${opts[@]:1}"; do
      case $o in
        excl) excl_of[$i]=1 ;;
        mem=*G) mem_of[$i]=$(( ${o:4:-1} * 1024 )) ;;
        mem=*M) mem_of[$i]=${o:4:-1} ;;
        after=*) deps_of[$i]="${o#after=}"; deps_of[$i]=${deps_of[$i]//+/ } ;;
      esac
    done
  fi
done

mem_avail_mb() { awk '/^MemAvailable:/ {print int($2/1024)}' /proc/meminfo; }
load10() { awk '{printf "%d", $1*10}' /proc/loadavg; }
running_in() { local c=0 j; for j in "${!ids[@]}"; do [ "${state[$j]}" = running ] && [ "${lane_of[$j]}" = "$1" ] && c=$((c+1)); done; echo $c; }
n_running() { local c=0 j; for j in "${!ids[@]}"; do [ "${state[$j]}" = running ] && c=$((c+1)); done; echo $c; }
excl_running() { local j; for j in "${!ids[@]}"; do [ "${state[$j]}" = running ] && [ "${excl_of[$j]}" = 1 ] && return 0; done; return 1; }

# 0 ready · 1 waiting · 2 a dependency failed or was skipped
deps_state() {
  local d s
  for d in ${deps_of[$1]}; do
    s=${state[${idx[$d]}]}
    case $s in done) ;; failed|skipped) return 2 ;; *) return 1 ;; esac
  done
  return 0
}

slot_free() {
  local i=$1 gpu enc
  gpu=$(running_in gpu); enc=$(running_in enc)
  case ${lane_of[$i]} in
    serial) return 0 ;;
    gpu) [ $gpu -eq 0 ] && { [ "$NVENC_BESIDE" = true ] || [ $enc -eq 0 ]; } ;;
    enc) if [ "$NVENC_BESIDE" = true ]; then [ $enc -eq 0 ]; else [ $gpu -eq 0 ] && [ $enc -eq 0 ]; fi ;;
    cpu) local cap=$CPU_IDLE; { [ $gpu -gt 0 ] || [ $enc -gt 0 ]; } && cap=$CPU_BUSY; [ "$(running_in cpu)" -lt $cap ] ;;
    net) [ "$(running_in net)" -lt 2 ] ;;
  esac
}

start_job() {
  local i=$1 id=${ids[$1]} now waited
  now=$(date +%s); waited=$(( now - ${ready[$i]:-$now} )); t_start[$i]=$now
  echo "START $id lane=${lane_of[$i]} ($((i+1))/$N) $(date +%T)${2:-}"
  (cd "$WORK" && JOBS_DIR="$JOBS" JOB_LANE="${lane_of[$i]}" JOB_STARTED="$(date +%FT%T)" JOB_WAITED="$waited" \
     bash "$RUN" "$id" "${limits[$i]}" "${outputs[$i]}" -- bash -c "set -o pipefail; ${commands[$i]}" 9>&-) &
  pid[$i]=$!; state[$i]=running
}

skip_job() {
  local i=$1 id=${ids[$1]}
  state[$i]=skipped
  { echo "state=skipped"; echo "seconds=0"; echo "output=${outputs[$i]}"; echo "lane=${lane_of[$i]}"
    echo "log_tail<<"; echo "$2"; } > "$JOBS/$id.status.tmp" && mv "$JOBS/$id.status.tmp" "$JOBS/$id.status"
  echo "SKIPPED $id ($2)"
}

trap 'for p in "${pid[@]}"; do [ -n "$p" ] && kill "$p" 2>/dev/null; done; exit 1' INT TERM
stopped=""; first_fail=""; first_rc=0; t_batch=$(date +%s)
while :; do
  # reap
  for i in "${!ids[@]}"; do
    [ "${state[$i]}" = running ] || continue
    kill -0 "${pid[$i]}" 2>/dev/null && continue
    wait "${pid[$i]}"; rc=$?
    if [ $rc -eq 0 ]; then state[$i]=done; echo "DONE ${ids[$i]} $(date +%T)"
    else
      state[$i]=failed; echo "FAILED ${ids[$i]} exit=$rc $(date +%T)"
      [ -z "$stopped" ] && { stopped=1; first_fail=${ids[$i]}; first_rc=$rc; }
    fi
  done
  # admit, in file order
  for i in "${!ids[@]}"; do
    [ "${state[$i]}" = pending ] || continue
    deps_state "$i"; ds=$?
    if [ $ds = 2 ]; then skip_job "$i" "a job it runs after did not finish"; continue; fi
    if [ -n "$stopped" ]; then skip_job "$i" "batch stopped at $first_fail"; continue; fi
    [ $ds = 0 ] || continue
    [ -n "${ready[$i]}" ] || ready[$i]=$(date +%s)
    excl_running && break
    if [ "${excl_of[$i]}" = 1 ]; then [ "$(n_running)" -eq 0 ] || continue; fi
    slot_free "$i" || continue
    note=""
    if [ $(( $(mem_avail_mb) )) -le $(( ${mem_of[$i]} + 1024 )) ] || [ "$(load10)" -ge $LOAD_MAX ]; then
      # memory or load is short; with nothing of ours running, wait at most FORCE_AFTER s
      [ "$(n_running)" -eq 0 ] && [ $(( $(date +%s) - ${ready[$i]} )) -ge "$FORCE_AFTER" ] || continue
      note=" (admitted after ${FORCE_AFTER}s: MemAvailable $(mem_avail_mb)M, load $(awk '{print $1}' /proc/loadavg))"
    fi
    start_job "$i" "$note"
    [ "${excl_of[$i]}" = 1 ] && break
  done
  left=0; for i in "${!ids[@]}"; do case ${state[$i]} in pending|running) left=1 ;; esac; done
  [ $left = 0 ] && break
  sleep 1
done

nd=0; ns=0; for i in "${!ids[@]}"; do case ${state[$i]} in done) nd=$((nd+1)) ;; skipped) ns=$((ns+1)) ;; esac; done
if [ -n "$first_fail" ]; then
  echo "BATCH FAILED at $first_fail exit=$first_rc (status: $JOBS/$first_fail.status); $ns job(s) skipped; $(( $(date +%s) - t_batch ))s"
  echo "report: python3 $(dirname "$HERE")/job_report.py $JOBS"
  exit 1
fi
echo "BATCH DONE $nd job(s) $(( $(date +%s) - t_batch ))s"
echo "report: python3 $(dirname "$HERE")/job_report.py $JOBS"
