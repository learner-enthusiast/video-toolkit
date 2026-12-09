---
name: setup
description: Check which video tools are installed, ask before installing the missing ones, then re-check. Run once per machine.
disable-model-invocation: true
---

# Setup

1. **Check.** Run these probes (directly; installs run as a heavy-job batch, `pipeline/delegation.md`) to report each item as present (with version) or missing, without installing anything:
   - `ffmpeg`/`ffprobe`, and whether `-encoders` lists `h264_nvenc` and `-filters` lists `arnndn`/`afftdn`/`loudnorm`
   - `nvidia-smi`, `~/bin/gpu-run`, and `~/bin` on PATH
   - Node ≥ 20 and `npx`
   - A Python env with torch + CUDA, faster-whisper (or whisper-ctranslate2), mediapipe, opencv, and transformers (for forced alignment); `vt-python -c "import numpy, scipy, soundfile"` for voice-cleaner WPE
   - Voice cleaner DeepFilterNet 3 (required for the voice-cleaning gate, `setup.md` → Voice cleaner): `vt-python tools/voice_preflight.py` prints `READY` (it checks the launcher, the versions pinned in `tools/deepfilternet.lock.txt`, CUDA and the cached model); `vt-python -m unittest tests.test_clean_audio` passes. If any is missing, list it for install (it blocks every talking-head video); never suggest `--mode balanced`/`performance` as a substitute
   - Cached models: faster-whisper large-v3, wav2vec2 alignment model
   - Delegation CLIs (`pipeline/delegation.md`): `copilot --version` and `gh auth status`; `codex --version` and `codex login status`; `cursor-agent --version` and `cursor-agent status`. Each must be installed **and** logged in; also report the Copilot usage reading (`gh api /copilot_internal/user`) and the cursor-agent canary result. Missing ones: ask, then install globally
   - `rembg` (optional, used for thumbnails)
   - Playwright for web captures (`pipeline/web-capture.md`): `npx -y playwright --version` resolves to the global install (`npm ls -g playwright`), Chromium is in `~/.cache/ms-playwright`, and `claude mcp list` shows whether the Playwright MCP server is connected. `node tools/capture_sources.mjs 2>&1 | grep usage` prints the usage line (the script and `tools/capture_lib.mjs` load). Missing: `npm i -g playwright` and `npx playwright install chromium`; print `sudo npx playwright install-deps chromium` for me to run if system libraries are missing
   - Hindi captions (`setup.md` → Hindi captions): `gpu-run vt-xlit-python -c "import torch, fairseq; print(torch.cuda.is_available())"` prints `True`, `~/.cache/ai4bharat-xlit` exists, and the MMS aligner is cached in `~/.cache/huggingface`
   - Music (`setup.md` → Background music): `yt-dlp --version` (my own uploads and `/motion-refs` study shots only, never music), and `vt-python tools/music/restore.py` lists no missing track
   - `img2pdf` on PATH (for `/carousel` PDFs; install with `pipx install img2pdf`)
   - `praatio` in the shared venv, and `~/bin/mfa` with the `english_mfa` acoustic model and dictionary (for `/cut-video`)
   - Downloaded skills and code (`skills-remote.json`; gitignored, so a fresh clone lacks them): `vt-python tools/fetch_remote_skills.py --check` prints `ok` for every item
   - The vendored motion skills came with the clone: `.claude/skills/{motion-design,remotion-bits,remocn}/SKILL.md` (committed; nothing to install)
   - World kits and swipe file (committed; nothing to install): `components/worlds.md`, `components/code/worlds/`, `tools/worlds/`, `.claude/skills/motion-refs/SKILL.md`, `motion-refs/inbox.md`. Code Hike installs per project (`tools/scaffold_remotion.py --code` + `npm i`), never globally
   - Swipe file CLIs (global): `yt-dlp --version` (missing: `pipx install yt-dlp`; Instagram/X need `pipx inject yt-dlp secretstorage` so Chrome cookies decrypt) and `ffmpeg` with the `drawtext` filter; `vt-python tools/motion_refs/refs.py status` runs
   - Video inspection (`pipeline/video-inspect.md`): `scenedetect version`; `~/bin/vt-ocr-python` and `gpu-run vt-ocr-python -c "import paddle, paddleocr; print(paddle.device.get_device())"` prints `gpu:0`; `~/.cache/mediapipe/face_landmarker.task`; `ollama list` shows `qwen2.5vl:3b` (default; the 7b on cards with ≥ 8 GB) and `moondream` (fallback); `systemctl cat ollama` shows the drop-in with the PRIME variables; `/usr/share/dict/american-english`
2. **Ask me.** Show one table of what is missing and the proposed install method for each (see the Installs rule in `CLAUDE.md`). Wait for my answer.
3. **Install** only what I approved. Delegation CLIs install **globally**, never per project: `npm i -g @github/copilot`, `npm i -g @openai/codex`, `curl https://cursor.com/install -fsS | bash`. Logins (`copilot login`, `codex login`, `cursor-agent login`) are interactive: print them for me to run with `!`. On Ubuntu 24.04, `pip install --user` is blocked (PEP 668): use one shared user-level venv with small launcher scripts in `~/bin`, not a venv per project.
   - **Downloaded skills and code** (project scope only, never `-g`): `vt-python tools/fetch_remote_skills.py`, from the repo root. It's safe to re-run and names any item that fails: report it, don't work around it. Local files that differ from the pin are kept; `--force` replaces them, so ask me first.
   - **praatio:** `vt-pip install praatio`
   - **MFA** (Montreal Forced Aligner; there's no apt package, conda-forge is the supported route). Install Miniforge in batch mode, which doesn't touch `~/.bashrc`:
     ```bash
     # The checksum is only published for the versioned file name (the unversioned .sha256 is a 404).
     # Get the current tag: curl -s https://api.github.com/repos/conda-forge/miniforge/releases/latest | grep tag_name
     V=26.9.4-1; B=https://github.com/conda-forge/miniforge/releases/download/$V
     D=$(mktemp -d) && cd "$D"
     curl -fsSLO $B/Miniforge3-$V-Linux-x86_64.sh && curl -fsSLO $B/Miniforge3-$V-Linux-x86_64.sh.sha256
     sha256sum -c Miniforge3-$V-Linux-x86_64.sh.sha256 && bash Miniforge3-$V-Linux-x86_64.sh -b -p ~/miniforge3
     ~/miniforge3/bin/conda create -n mfa -c conda-forge montreal-forced-aligner -y
     printf '#!/bin/bash\n# Montreal Forced Aligner launcher (conda env "mfa"). Used by /cut-video.\nexport PATH="$HOME/miniforge3/envs/mfa/bin:$PATH"\nexec "$HOME/miniforge3/envs/mfa/bin/mfa" "$@"\n' > ~/bin/mfa && chmod +x ~/bin/mfa
     mfa model download acoustic english_mfa && mfa model download dictionary english_mfa
     ```
   - **Video inspection tools:** the exact commands are in `setup.md` → "Video inspection tools". PySceneDetect goes into the shared venv with `--no-deps` (its `opencv-python` dep clashes with the installed headless OpenCV). PaddleOCR gets its own user-wide venv, `~/video-toolkit/ocr-venv`, because `paddlepaddle-gpu` pins cuDNN 9.5 and would downgrade torch's 9.10. Ollama needs sudo: print the two commands (installer and service drop-in) for me to run, and don't try to run them yourself. Pick the vision models from `nvidia-smi` VRAM.
4. **GPU.** Create `gpu-run` as described in `pipeline/gpu.md` and run its checks. WebGL renders (maps, 3D) get their flags from `tools/jobs/gl_env.sh`; nothing to install. Also prove that each inspection tool uses the card: `nvidia-smi --query-compute-apps` lists the OCR process during a predict, and `journalctl -u ollama` shows `offloaded N/N layers to GPU` after a `moondream` call, and `ollama ps` shows the GPU share of `qwen2.5vl:3b` (partial on 4 GB cards: report it).
5. **Re-check.** Run step 1 again and show the final table. Anything still failing gets named, with its cause.

Write install logs to a temp folder or `work/logs/`. Never paste them into the chat.
