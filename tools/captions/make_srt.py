# SRTs from the final timeline words (pipeline/subtitles.md). Main + trailer, 9:16 only (reel).
# usage (from work/): vt-python tools/captions/make_srt.py --out ../out/<name>_9x16.srt
#   [--trailer-ranges audio/trailer_ranges.json --trailer-out ../out/<name>_trailer_9x16.srt] [--timeline ...]
# A Hindi twin leaves out --out / --trailer-out: both SRTs go to the English out/ (-hindi names, tools/twin/common.py).
import argparse, json, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from tools.twin import common
ap = argparse.ArgumentParser(); ap.add_argument('--timeline', default='remotion/public/data/timeline.json'); ap.add_argument('--out')
ap.add_argument('--trailer-ranges'); ap.add_argument('--trailer-out')
args = ap.parse_args()
project = common.project_of('.')
if common.is_twin(project):
    english = common.english_of(project)
    kinds = ['main_srt'] + (['trailer_srt'] if args.trailer_ranges else [])
    paths = dict(zip(kinds, common.claim(project, kinds)))
    for given, kind in ((args.out, 'main_srt'), (args.trailer_out, 'trailer_srt')):
        if given and os.path.realpath(given) != os.path.realpath(paths.get(kind, '')):
            ap.error(f'a twin writes its SRTs to the English out/: leave out --out and --trailer-out (got {given})')
    args.out, args.trailer_out = paths['main_srt'], paths.get('trailer_srt')
if not args.out: ap.error('--out is required')
if bool(args.trailer_ranges) != bool(args.trailer_out): ap.error('--trailer-ranges and --trailer-out go together')
TL = json.load(open(args.timeline))
W = TL['words']; FPS = 30
for w in W: w['t'] = (w['w'].rstrip('!') + ('' if w['w'].endswith('?') else w['p'])) if w['w'] else ''

def cues(words, offset=0):
    out, cur = [], []
    def flush():
        if cur: out.append(cur[:]); cur.clear()
    for i, w in enumerate(words):
        if not w['t']: continue
        txt = ' '.join(x['t'] for x in cur + [w])
        prev = ' '.join(x['t'] for x in cur)
        gap = cur and w['s'] - cur[-1]['e'] > 18 and (cur[-1]['p'] or len(prev) >= 24)  # short CTC words leave fake gaps mid-phrase
        # a sentence's last word may run a little over (two 42-char lines still hold it), so it is never left alone
        too_long = len(txt) > (82 if w['p'] in ('.', '?', '!') else 76)
        if cur and (too_long or gap or (w['s'] - cur[0]['s']) > 5.5 * FPS):
            carry = []  # a cue never ends on an article or preposition: it moves to the next one
            while len(cur) > 1 and not cur[-1]['p'] and cur[-1]['t'].lower() in ('a', 'an', 'the', 'your', 'to', 'of', 'in', 'with'): carry.insert(0, cur.pop())
            flush(); cur.extend(carry)
        cur.append(w)
        if w['p'] in '.?!' and w['p'] and len(' '.join(x['t'] for x in cur)) > 20: flush()
        elif w['p'] == ',' and len(' '.join(x['t'] for x in cur)) > 40: flush()
    flush()
    res = []
    for c in out:
        text = ' '.join(x['t'] for x in c)
        if len(text) > 42:  # two lines, break near the middle at a space (prefer after punctuation)
            words_ = text.split(' '); best, bi = 1e9, 1
            for k in range(1, len(words_)):
                a = ' '.join(words_[:k]); score = abs(len(a) - len(text) / 2) - (8 if a[-1] in ',.:?' else 0)
                if words_[k - 1].lower() in ('a', 'an', 'the', 'your', 'to', 'of', 'in', 'with'): score += 20
                if score < best: best, bi = score, k
            text = ' '.join(words_[:bi]) + '\n' + ' '.join(words_[bi:])
        s = c[0]['s'] - offset; e = c[-1]['e'] - offset + 6
        res.append([s, e, text])
    for i in range(len(res) - 1):  # no overlaps; min 1 s where possible
        res[i][1] = min(max(res[i][1], res[i][0] + FPS), res[i + 1][0])
    return res

def ts(f):
    ms = round(f / FPS * 1000); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"
def write(path, cs):
    with open(path, 'w') as fh:
        for i, (s, e, t) in enumerate(cs, 1): fh.write(f"{i}\n{ts(s)} --> {ts(e)}\n{t}\n\n")
    print(path, len(cs), 'cues, last ends', ts(cs[-1][1]))

write(args.out, cues(W))
if args.trailer_ranges:
    # = TRAILER in remotion/src/plan.ts (the short cut mapped to recorded lines), exported as {"ranges": [[from, to], ...]} in frames
    data = json.load(open(args.trailer_ranges)); speed = data.get('speed', 1)  # speed: a sped-up trailer
    TR = [tuple(r) for r in data['ranges']]
    allc, off = [], 0
    for a, b in TR:
        seg = [w for w in W if a - 1 < w['s'] < b]  # a cut on a cue frame is rounded: the word may start a fraction before it
        for s_, e, t in cues(seg, a): allc.append([max(0, s_) + off, min(e, b - a) + off, t])
        off += b - a
    allc = [[s / speed, e / speed, t] for s, e, t in allc]
    print('trailer frames (without end card):', round(off / speed), f'{off/speed/FPS:.2f}s at {speed}x')
    write(args.trailer_out, allc)
