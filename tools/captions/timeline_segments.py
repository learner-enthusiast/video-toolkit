"""timeline.json picture segments, on the same held timeline as the cut voice (tools/cut/render_cut.py)."""


def segments(edl, holds, k, fps=30):
    """edl: [[start_s, end_s]] source seconds; holds: [[at, n]] n frames held before 1x cut frame `at`.

    Returns (segments, held_1x_frames). A held frame is its own segment with "hold": true."""
    pending = sorted((int(a), int(n)) for a, n in holds)
    out, cut, pos = [], 0, 0

    def emit(src_in, src_out, length, hold=False):
        nonlocal pos
        seg = {"srcIn": src_in, "srcOut": src_out, "from": round(pos / k), "to": round((pos + length) / k)}
        if hold:
            seg["hold"] = True
        if seg["to"] > seg["from"]:
            out.append(seg)
        pos += length

    for a, b in edl:
        src, end = round(a * fps), round(b * fps)
        while src < end:
            if pending and pending[0][0] == cut and out:
                last = out[-1]["srcOut"] - 1
                emit(last, last + 1, pending.pop(0)[1], hold=True)
                continue
            step = end - src
            if pending and cut < pending[0][0] < cut + step:
                step = pending[0][0] - cut
            emit(src, src + step, step)
            src, cut = src + step, cut + step
    if pending:
        raise ValueError(f"holds outside the cut: {pending}")
    return out, pos
