#!/bin/bash
# DCT-Net's own Python (TensorFlow + its CUDA libraries); used by the toolkit's /cartoonize skill. GPU: gpu-run dctnet-python …
V="$HOME/.local/share/dctnet/venv"
for d in "$V"/lib/python3.11/site-packages/nvidia/*/lib; do L="$d:$L"; done
export LD_LIBRARY_PATH="$L$LD_LIBRARY_PATH"
exec "$V/bin/python" "$@"
