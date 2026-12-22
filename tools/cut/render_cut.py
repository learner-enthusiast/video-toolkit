# writes filter scripts for the cut voice (1x and sped) and the 720p rough preview (select-based picture, no per-segment buffering)
# usage (from work/): vt-python tools/cut/render_cut.py K [--edl edl.json] [--out-dir scripts]
#   [--topup 28.08,117.59 --tone 14.0:15.0 [--wav audio/clean.wav]]
# --topup: source times of `//` beats with too little silence. Each is topped up to the beat pause with room
# tone (--tone, a silent source range) in the voice AND the same number of held frames in the picture.
# --extend 151.66:1.9,...: hold that much longer (seconds at 1x) before the word at that source time, so a clip on
# screen can play on under room tone. Same tone, same held frames.
# The choice is kept in holds.json next to the EDL and re-applied (re-measured) on every later run.
import argparse, json, os, sys

BEAT_PAUSE_S, QUIET_DB = 0.45, -29
ap = argparse.ArgumentParser(); ap.add_argument('K', type=float, nargs='?', default=1.05)
ap.add_argument('--edl', default='edl.json'); ap.add_argument('--out-dir', default='scripts')
ap.add_argument('--topup'); ap.add_argument('--extend'); ap.add_argument('--tone'); ap.add_argument('--wav', default='audio/clean.wav')
args = ap.parse_args(); K = args.K; D = args.out_dir; os.makedirs(D, exist_ok=True)
S = json.load(open(args.edl))['segments']
fr = [(round(a*30), round(b*30)) for a, b in S]
# `select` emits frames in source order, so an out-of-order or overlapping segment would desync the picture
bad = [S[i] for i in range(1, len(fr)) if fr[i][0] < fr[i-1][1]]
if bad: sys.exit(f"EDL segments out of source order (the picture can't follow): {bad}; use --topup for room tone")

HOLDS = os.path.join(os.path.dirname(args.edl), 'holds.json')
old = json.load(open(HOLDS)) if os.path.isfile(HOLDS) else {}
topup = [float(t) for t in args.topup.split(',')] if args.topup else old.get('topup', [])
extend = [[float(v) for v in e.split(':')] for e in args.extend.split(',')] if args.extend else old.get('extend', [])
tone = [float(t) for t in args.tone.split(':')] if args.tone else old.get('tone')
if old.get('holds_1x_frames') and not topup and not extend:
    sys.exit(f"{HOLDS} has holds but no topup list: pass --topup and --tone, or delete it")


def cut_frame(t):  # source seconds -> 1x cut frame
    acc = 0
    for a, b in fr:
        if a <= t*30 < b: return int(acc + t*30 - a)
        acc += b - a
    sys.exit(f"hold at {t}: not inside a kept segment")


holds = []
if topup or extend:
    import numpy as np, soundfile as sf
    if not tone: sys.exit("--topup/--extend need --tone start:end (a silent source range)")
    x, sr = sf.read(args.wav); assert sr == 48000
    v = np.concatenate([x[a*1600:b*1600] for a, b in fr])
    quiet = lambda j: 20*np.log10(np.sqrt((v[j*480:(j+1)*480]**2).mean()) + 1e-9) <= QUIET_DB
    for t, more in [(t, None) for t in topup] + [tuple(e) for e in extend]:
        o = cut_frame(t) / 30
        # longest silent run near the onset: a breath or click right before the word must not hide the pause
        best, run = (0, 0), 0
        for j in range(max(0, int((o-0.8)*100)), int((o+0.15)*100)):
            run = run + 1 if quiet(j) else 0
            if run > best[0]: best = (run, j + 1 - run)
        n = round((BEAT_PAUSE_S - best[0]/100) * 30) if more is None else round(more * 30)
        if n > 0: holds.append([max(1, int((best[1] + best[0]/2) * 0.3)), n])
    holds.sort()
    longest = max((n for _, n in holds), default=0)
    if longest > (tone[1] - tone[0]) * 30: sys.exit(f"--tone is shorter than the longest hold ({longest} frames)")

# voice pieces in output order: ('cut', source frames) and ('tone', n frames)
pieces, cum, pending = [], 0, list(holds)
for f0, f1 in fr:
    src = f0
    while src < f1:
        if pending and pending[0][0] <= cum:
            pieces.append(('tone', pending.pop(0)[1])); continue
        step = min(f1 - src, pending[0][0] - cum) if pending else f1 - src
        pieces.append(('cut', src, src + step)); src += step; cum += step
if pending: sys.exit(f"holds outside the cut: {pending}")
A = []
for i, p in enumerate(pieces):
    if p[0] == 'cut':
        A.append(f"[0:a]atrim=start_sample={p[1]*1600}:end_sample={p[2]*1600},asetpts=PTS-STARTPTS[a{i}]")
    else:
        s0, length = round(tone[0]*48000), p[1]*1600
        A.append(f"[0:a]atrim=start_sample={s0}:end_sample={s0+length},asetpts=PTS-STARTPTS,"
                 f"afade=t=in:ss=0:ns=240,afade=t=out:ss={length-240}:ns=240[a{i}]")
n = len(pieces)
cat = ";\n".join(A) + ";\n" + "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1"
open(f'{D}/voice1x.fg', 'w').write(cat + "[out]")
open(f'{D}/voice.fg', 'w').write(cat + f",atempo={K}[out]")
sel = "+".join(f"between(n\\,{f0}\\,{f1-1})" for f0, f1 in fr)
# the gap a hold opens in the timestamps is filled by fps=30 with the frame before it
shift = "N" + "".join(f"+{h}*gte(N\\,{at})" for at, h in holds)
held = f"setpts='({shift})/(30*TB)'," if holds else ""
open(f'{D}/preview.fg', 'w').write(f"[0:v]select='{sel}',setpts=N/(30*TB),{held}setpts=PTS/{K},fps=30,scale=720:1280[vout]")
json.dump({"topup": topup, "extend": extend, "tone": tone, "holds_1x_frames": holds, "speed": K,
           "note": "[at,n]: n frames inserted before 1x cut frame `at`"}, open(HOLDS, 'w'))
tot = sum(f1 - f0 for f0, f1 in fr) + sum(h for _, h in holds)
print("cut_frames", tot, "out_frames", round(tot / K), "out_s", round(tot / K / 30, 3), "holds", holds)
