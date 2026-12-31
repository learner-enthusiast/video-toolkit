#!/usr/bin/env bash
# Restore the shared Python 3.12 Prep runtime on the toolkit's CUDA 12.6 host.
set -euo pipefail

case "${1:-}" in
  ""|--enable-auto-repair) ;;
  *) echo "usage: bash tools/setup_prep_runtime.sh [--enable-auto-repair]" >&2; exit 2 ;;
esac

runtime="$HOME/video-toolkit"
venv="$runtime/venv"
mkdir -p "$runtime" "$HOME/bin"
# Several projects can start together. Recheck each dependency under the same lock.
exec 9>"$runtime/prep-install.lock"
flock 9
if ! "$venv/bin/python" -V >/dev/null 2>&1; then
  python3.12 -m venv "$venv"
fi
if ! "$venv/bin/python" -c "import torch; assert torch.version.cuda" >/dev/null 2>&1; then
  "$venv/bin/python" -m pip install --index-url https://download.pytorch.org/whl/cu126 'torch==2.14.1+cu126'
fi
if ! "$venv/bin/python" -c 'import numpy, scipy, soundfile, faster_whisper' >/dev/null 2>&1 ||
   ! "$venv/bin/whisper-ctranslate2" --help >/dev/null 2>&1; then
  "$venv/bin/python" -m pip install numpy scipy soundfile faster-whisper==1.2.1 ctranslate2==4.8.4 whisper-ctranslate2==0.5.8
  if [[ ! -x "$venv/bin/whisper-ctranslate2" ]]; then
    "$venv/bin/python" -m pip install --force-reinstall --no-deps whisper-ctranslate2==0.5.8
  fi
fi

# Keep existing host wrappers, including local GPU settings.
for tool in python whisper-ctranslate2; do
  launcher="$HOME/bin/$tool"
  if [[ "$tool" == python ]]; then launcher="$HOME/bin/vt-python"; fi
  if [[ ! -e "$launcher" && ! -L "$launcher" ]]; then
    tmp=$(mktemp "$HOME/bin/.prep-launcher.XXXXXX")
    cat > "$tmp" <<EOF
#!/bin/bash
venv="\$HOME/video-toolkit/venv"
for lib in "\$venv"/lib/python*/site-packages/nvidia/*/lib; do
  export LD_LIBRARY_PATH="\$lib:\${LD_LIBRARY_PATH:-}"
done
exec "\$venv/bin/$tool" "\$@"
EOF
    chmod 755 "$tmp"
    mv -T "$tmp" "$launcher"
  fi
done
vt-python -P -c 'import numpy, scipy, soundfile, faster_whisper, torch; assert torch.version.cuda'
whisper-ctranslate2 --help >/dev/null
if [[ "${1:-}" == --enable-auto-repair ]]; then
  touch "$runtime/auto-repair-prep"
fi
echo "Shared Prep runtime ready."
