#!/bin/bash
# usage: tools/jobs/gpu_or_cpu.sh <cmd...>   (pipeline/gpu.md, CPU fallback)
# For jobs whose output is the same on the CPU (Whisper, OCR/video-inspect, voice cleaning, CTC, music checks);
# NEVER Remotion renders or encodes. Runs <cmd> on the GPU through gpu_wait.sh (waits for a shared card, retries
# on OOM). If the card stays busy past VT_GPU_WAIT seconds (default 600), or the GPU run fails with a CUDA error
# or OOM, it runs <cmd> again with VT_DEVICE=cpu and no visible CUDA device: slower, same model, same output.
# Never silent: "CPU FALLBACK" in the job log, a line in logs/cpu-fallback.log and in autopilot/flags.md.
# Exit: the command's (the CPU run's, after a fallback).
wait_s=${VT_GPU_WAIT:-600}
cpu_run() {   # cpu_run <why> <cmd...>
  local why=$1; shift
  echo "CPU FALLBACK: $why · running on the CPU (slower, same output)" >&2
  mkdir -p logs autopilot 2>/dev/null
  echo "$(date -Is) · ${JOB_ID:-job} · $why · $*" | cut -c1-400 >> logs/cpu-fallback.log 2>/dev/null
  echo "- GPU · ${JOB_ID:-a job} ran on the CPU · $why (same output, slower)" >> autopilot/flags.md 2>/dev/null
  VT_DEVICE=cpu CUDA_VISIBLE_DEVICES="" "$@"
}
# busy = less than VT_GPU_NEED_MB free (default 2000): an idle desktop app (a terminal holds ~200 MB) is not busy
need=${VT_GPU_NEED_MB:-2000}
busy() { local free; free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -1 | tr -dc 0-9); [ "${free:-0}" -lt "$need" ]; }
if ! nvidia-smi -L >/dev/null 2>&1; then cpu_run "no working NVIDIA GPU (nvidia-smi failed)" "$@"; exit $?; fi
for ((k = 0; k < wait_s; k += 5)); do busy || break; sleep 5; done
if busy; then cpu_run "GPU busy for ${wait_s}s (${need} MB not free; $(nvidia-smi --query-compute-apps=process_name --format=csv,noheader | xargs -n1 basename | sort -u | tr '\n' ' '))" "$@"; exit $?; fi
log=$(mktemp); "$@" 2>&1 | tee "$log"; rc=${PIPESTATUS[0]}
why=$(grep -oiE "out of memory|CUDA (error|driver)[^.]{0,60}|no CUDA[^.]{0,40}|CUBLAS_STATUS[A-Z_]*|cudnn[^.]{0,40}" -m1 "$log")
rm -f "$log"
if [ "$rc" != 0 ] && [ -n "$why" ]; then cpu_run "GPU run failed: $why" "$@"; exit $?; fi
exit "$rc"
