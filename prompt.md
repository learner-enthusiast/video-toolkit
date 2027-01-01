# One-shot setup prompt

Sets up video-toolkit on a fresh machine with one prompt. Written for Linux (Ubuntu), Python 3.12, NVIDIA GPU. Without an NVIDIA GPU it still installs, but slower. Expect large downloads (models and CUDA libraries) and a long run.

## How to use

```bash
git clone https://github.com/learner-enthusiast/video-toolkit.git
cd video-toolkit
claude
```

Then type: `Read prompt.md and set up this toolkit by following it.`

To add optional parts, say so in the same message, for example: `... Also install: Hindi, Codex.`

| Optional part | What it adds | Note |
|---|---|---|
| `Hindi` | `/hindi-twin` captions | about 6.5 GB; the aligner model is CC-BY-NC 4.0 (non-commercial) |
| `Codex` | autopilot failover to Codex | needs your own Codex login |
| `delegation CLIs` | Copilot, Codex, cursor-agent for boilerplate | need your own logins |

---

## Instructions for the agent

Set up this machine for the toolkit in the repository root. This message approves installing every **required** item below, so do not stop to ask before each one. Install optional parts only if the user named them.

### Rules

- Read `CLAUDE.md`, `setup.md`, `.claude/skills/setup/SKILL.md` and `pipeline/gpu.md` first. They hold the exact commands and are the source of truth; if this file disagrees with them, follow them and report the difference.
- `/setup` cannot be started by you. Follow its steps from the file, with the approval above replacing its "Ask me" step.
- Install CLIs and models per user (shared venv `~/video-toolkit/venv`, launchers in `~/bin`, models in `~/.cache`). Never a venv per project. Never change system Python.
- Never run `sudo`. Collect every command that needs it into **one** script, `~/video-toolkit/sudo-steps.sh`, and ask the user to run it once in their own terminal (the `!` prefix has no TTY, so sudo cannot ask for a password there). Do all steps that don't depend on it while waiting.
- Skip what is already installed and working. Never upgrade a working pinned install. Never overwrite an existing launcher in `~/bin`.
- Never print, log or copy keys. Never commit or push. Never edit tracked files to make a check pass.
- Send install output to log files in a temp folder, not into the chat.
- If a step fails, find the cause and retry once. If it still fails, carry on with independent steps and list it at the end. Never use a lesser mode (for example voice cleaner `balanced`) as a substitute.

### 1. Check the machine

Report OS, `python3.12 -V`, `node -v` (needs 20 or newer), `nvidia-smi` (card and VRAM), `ffmpeg` with `h264_nvenc`, free disk space, and what is already installed. Warn the user now if disk space looks too small (allow roughly 30 GB, an estimate).

### 2. System packages (into the sudo script)

`ffmpeg python3.12-venv wamerican poppler-utils pipx`, plus whatever step 1 found missing (Node 20+), the Ollama installer and its GPU service drop-in (`setup.md`, NVIDIA on Linux), and `npx playwright install-deps chromium`. Put `~/bin` on PATH.

### 3. GPU wrapper

With an NVIDIA card, create `~/bin/gpu-run` as `pipeline/gpu.md` describes. Without one, skip it, follow `setup.md` → CPU only, and say clearly that renders and GPU checks will not pass the repository's GPU rules.

### 4. Shared Python environment

1. `bash tools/setup_prep_runtime.sh` (venv, CUDA PyTorch, Whisper, `vt-python`).
2. Install into the same venv: `mediapipe opencv-python-headless pillow transformers praatio rembg onnxruntime`.
3. Install `scenedetect==0.7.2` with `--no-deps`, then `click platformdirs tqdm`, and add the `~/bin/scenedetect` launcher (`setup.md` → Video inspection tools).
4. Create `~/bin/vt-pip` if missing: a launcher for `~/video-toolkit/venv/bin/pip`.
5. Download the MediaPipe face model (same `setup.md` section).

### 5. Voice cleaner (required)

Install DeepFilterNet 3 exactly as in `setup.md` → Voice cleaner, from `tools/deepfilternet.lock.txt`.

### 6. Video inspection

PaddleOCR in its own `~/video-toolkit/ocr-venv` with `~/bin/vt-ocr-python`; then the Ollama models chosen by VRAM (`setup.md` → Video inspection tools).

### 7. Forced aligner and other tools

- MFA through Miniforge, with `english_mfa` model and dictionary, and `~/bin/mfa` (commands in the setup skill).
- Playwright and Chromium, global (`npm i -g playwright`, `npx playwright install chromium`).
- `pipx install yt-dlp`, `pipx inject yt-dlp secretstorage`, `pipx install img2pdf`.
- `vt-python tools/fetch_remote_skills.py` from the repository root.
- `vt-python tools/music/restore.py`. A track that cannot be restored is reported, not a blocker.
- Download the Whisper `large-v3` model now so the first edit doesn't wait for it.
- If `.env` is missing, copy `.env.example` to `.env` and leave the key empty. The toolkit transcribes locally.

### 8. Optional parts (only if named)

- `Hindi`: `setup.md` → Hindi captions.
- `Codex`: `npm i -g @openai/codex`, then `vt-python tools/codex_setup.py`. The user runs `codex login`, then `/hooks` inside `codex`.
- `delegation CLIs`: as in the setup skill. Print the login commands for the user.

### 9. Verify

Run each and record pass or fail:

```bash
gpu-run nvidia-smi
gpu-run vt-python tools/jobs/check_cuda.py
vt-python tools/model_verify.py --validate-only
vt-python tools/voice_preflight.py                     # READY
vt-python -m unittest tests.test_clean_audio
vt-python tools/fetch_remote_skills.py --check
gpu-run vt-python -c "import torch, faster_whisper, mediapipe, scenedetect; print(torch.cuda.is_available())"
gpu-run vt-ocr-python -c "import paddle, paddleocr; print(paddle.device.get_device())"   # gpu:0
mfa version
ollama list
```

Then go through step 1 of the setup skill for anything not covered here.

### 10. Report

End with one table (item, version, pass or fail, cause), the commands the user still has to run themselves (sudo script, logins), and the next command to try: `/new-video my-first-reel`. Say "ready" only if every required check passed.
