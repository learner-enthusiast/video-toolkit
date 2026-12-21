"""Check one peak still per marked word in a Remotion composition. Run from work/."""
import argparse
from collections import Counter
import json
from math import ceil
from pathlib import Path
import subprocess
import tempfile


def samples(timeline, hook_end):
    words = timeline["words"]
    jobs, skipped, errors = {}, [], []
    if "emphasis" not in timeline:
        errors.append("Missing emphasis data. Rebuild the timeline.")
    expected = set()
    for mark in timeline.get("emphasis", []):
        if "skip" in mark:
            skipped.append(mark)
            continue
        i = mark["token"]
        expected.add(i)
        w = words[i]
        start, end = ceil(w["s"]), ceil(w["e"])
        if start < hook_end:
            skipped.append({**mark, "skip": "hook"})
            continue
        if end <= start:
            errors.append(f"token {i}: empty timing")
            continue
        jobs[i] = start + min(3, (end - start - 1) // 2)
    for i, w in enumerate(words):
        if bool(w.get("hl")) != (i in expected):
            errors.append(f"token {i}: highlight disagrees with script match")
        if any(part in ("/", "//") or part.endswith("/") for part in w["w"].split()
               if "://" not in part):
            errors.append(f"token {i}: stray delivery mark")
    if any(n > 2 for n in Counter(words[i]["page"] for i in jobs).values()):
        errors.append("More than two emphasized words on a line")
    return jobs, skipped, errors


def check_still(i, word, sample, reel=True):
    if not sample:
        return ["caption missing at peak"]
    errors = []
    boxes = sample["boxes"]
    active = next((b for b in boxes if b["token"] == i), None)
    if not active or active["scale"] <= 1.01 or active["text"].casefold() != word["w"].casefold():
        errors.append("missing word pop")
    if not sample["stable"] or len({round(b["y"] + b["h"] / 2) for b in boxes}) > 1:
        errors.append("caption reflow")
    for b in boxes:
        x, y = b["x"], b["y"]
        right, bottom = x + b["w"], y + b["h"]
        if reel:
            safe = x >= 230 and right <= 850 and y >= 288 and bottom <= 1248
        else:
            safe = x >= 96 and right <= 1824 and y >= 54 and bottom <= 1026
        if not safe:
            errors.append(f"unsafe bounds for {b['text']}")
    if any(a["x"] + a["w"] > b["x"] + 0.5 for a, b in zip(boxes, boxes[1:])):
        errors.append("overlapping words")
    return errors


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--remotion", type=Path, default=Path("remotion"))
    ap.add_argument("--comp", default="Main")
    ap.add_argument("--hook", type=Path, default=Path("config/hook.json"))
    ap.add_argument("--long-form", action="store_true")
    ap.add_argument("--out", type=Path, default=Path("qa/caption-emphasis.json"))
    args = ap.parse_args()
    timeline = json.loads((args.remotion / "public/data/timeline.json").read_text())
    end = 0 if args.long_form else round(json.loads(args.hook.read_text())["end_s"] * timeline["fps"])
    jobs, skipped, errors = samples(timeline, end)
    with tempfile.TemporaryDirectory() as td:
        plan, result = Path(td) / "jobs.json", Path(td) / "boxes.json"
        if jobs:
            plan.write_text(json.dumps([dict(comp=args.comp, frame=f) for f in sorted(set(jobs.values()))]))
            subprocess.run(["node", Path(__file__).resolve().with_name("layout_boxes.mjs"), ".",
                            plan, result, "--captions"], cwd=args.remotion, check=True)
            stills = json.loads(result.read_text())
            for i, frame in jobs.items():
                word = timeline["words"][i]
                sample = stills.get(f"{args.comp}:{frame}")
                for problem in check_still(i, word, sample, not args.long_form):
                    errors.append(f"{word['b']} {word['w']} frame {frame}: {problem}")
    args.out.parent.mkdir(exist_ok=True, parents=True)
    args.out.write_text(json.dumps(dict(samples=jobs, skipped=skipped, errors=errors), indent=2, ensure_ascii=False) + "\n")
    print(f"{len(jobs)} words sampled, {len(skipped)} skipped, {len(errors)} errors · {args.out}")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
