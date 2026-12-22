---
name: cartoonize
description: Turn a chosen time range of a talking-head video into a cartoon with DCT-Net on the local GPU, keeping the frame count and the audio unchanged. Use when the user says "cartoonize", "cartoon effect", "make me a cartoon from X to Y", or a script cue asks for a cartoon look.
argument-hint: <video> <from s> <to s> [style]
---

# Cartoonize

DCT-Net is a pretrained neural network that restyles each frame. It runs locally; nothing is uploaded.

## Run
On the **already cut, already sped-up** face video, never on `raw/` directly. From the toolkit root, as a `gpu` lane job when other GPU work is queued:
```bash
gpu-run dctnet-python tools/cartoon/cartoonize.py <in.mp4> projects/<name>/work/cartoon/<out>.mp4 \
  --style <style> --from <seconds> --to <seconds> --report projects/<name>/work/cartoon/<out>.json
```
- `--from` / `--to` come from the word timestamps (`--to` is exclusive). Leave both out for the whole video.
- Styles: `anime`, `3d`, `handdrawn`, `sketch`, `artstyle`, `sd-design`, `sd-illustration`.
- The output is the whole video with only that range restyled. It swaps in for the input: same frames, size, frame rate and audio.
- The input must be constant frame rate (Prep's CFR copy is). The tool refuses a variable one.

## Check
- Exit 0 means the tool itself verified the frame count, size, frame rate and audio (packet hash) against the input, and saw its own process on the NVIDIA card in `nvidia-smi`. Exit 3 = no GPU: fix that, never run it on the CPU.
- `frames_without_face` in the report should be 0. In those frames the face position is guessed from its neighbours.
- Flicker: `dctnet-python tools/cartoon/flicker.py <in.mp4> <out.mp4>` on the range only. Report the number and look at the clip; a still can't show flicker.
- Lip sync: the styling can confuse `av_sync.py`. If it fails only inside the cartoon range, also check a render with the unstyled video, and report both.

## Installed once (shared by every project)
- Python: `~/.local/share/dctnet/venv` through `~/bin/dctnet-python`. Code: `~/.local/share/dctnet/DCT-Net`. Weights: `~/.cache/dctnet`, with `SHA256SUMS`.
- Rebuild: the commands at the top of `tools/cartoon/dctnet.lock.txt`; the launcher is a copy of `tools/cartoon/dctnet-python.sh`.
- Licences: DCT-Net's code and all seven weight sets are listed as Apache 2.0; its bundled MTCNN code is MIT.
