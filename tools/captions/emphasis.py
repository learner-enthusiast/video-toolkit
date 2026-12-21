"""Map only author-marked occurrences to verified word times, then freeze caption lines."""
from collections import defaultdict
from difflib import SequenceMatcher
import json
from pathlib import Path


def align(script, words, matched, norm, hi_report=None):
    """The QA ledger references word indices so later onset corrections apply automatically."""
    sections = defaultdict(list)
    for i, word in enumerate(words):
        sections[word['b']].append(i)
    by_beat = defaultdict(list)
    for mark in script.power:
        by_beat[mark['beat']].append(mark)

    hindi = None
    if hi_report:
        path = Path(hi_report)
        indices = json.loads(path.read_text()).get('script_indices', []) if path.exists() else []
        hindi = {k: i for i, k in enumerate(indices) if k is not None} if len(indices) == len(words) else {}

    ledger = []
    offset = 0
    for section in script.beats:
        beat = section['beat']
        said = [norm(w) for w in section['words']]
        here = sections[beat]
        shown = [norm(words[i]['raw']) for i in here]
        mapping = {}
        if hindi is None:
            for a, b, n in SequenceMatcher(None, said, shown, autojunk=False).get_matching_blocks():
                mapping.update((a + j, here[b + j]) for j in range(n))
        for mark in by_beat[beat]:
            k = mark['index']
            i = mapping.get(k) if hindi is None else hindi.get(offset + k)
            entry = dict(beat=beat, word=mark['word'], index=k)
            ledger.append(entry)
            if (i not in matched or i not in here or not said[k]
                    or norm(words[i]['raw']) != said[k]):
                entry['skip'] = 'unmatched'
            elif not words[i]['w']:
                entry['skip'] = 'merged display'
            elif words[i]['warn']:
                entry['skip'] = 'warning style'
            else:
                entry['token'] = i
                words[i]['hl'] = True
        offset += len(said)
    return ledger


def paginate(words, marks, limit):
    """Same page breaks for rendering and QA. Duration ranks excess marks, ties keep script order."""
    if limit not in (1, 2, 3):
        raise ValueError('page_words must be 1, 2 or 3')
    pages = []
    for i, w in enumerate(words):
        if not w['w']:
            continue
        row = pages[-1] if pages else []
        prev = words[row[-1]] if row else None
        if (not row or len(row) >= limit or prev['p'] or w['s'] - prev['e'] > 9
                or w['b'] != prev['b'] or sum(len(words[j]['w']) + 1 for j in row) + len(w['w']) > 16):
            pages.append([])
        w['page'] = len(pages) - 1
        pages[-1].append(i)
    entries = {m['token']: m for m in marks if 'token' in m}
    for row in pages:
        marked = [i for i in row if i in entries]
        marked.sort(key=lambda i: words[i]['s'] - words[i]['e'])
        for i in marked[2:]:
            words[i]['hl'] = False
            entries[i]['skip'] = 'line limit'
