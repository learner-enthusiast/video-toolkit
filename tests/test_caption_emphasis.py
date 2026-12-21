import unittest

from tools.captions.emphasis import paginate
from tools.qa.caption_emphasis import check_still, samples


class EmphasisQA(unittest.TestCase):
    def test_duration_limit_hook_and_timing_adjustment(self):
        words = [dict(w=w, b="B01", s=s, e=e, hl=True, p="")
                 for w, s, e in [("hook", 2, 7), ("ek", 120, 127), ("do", 127, 130), ("teen", 130, 142)]]
        marks = [{"token": i} for i in range(4)]
        paginate(words, marks, 3)
        words[1].update(s=121.2, e=127.7)  # final onset pass
        jobs, skipped, errors = samples(dict(words=words, emphasis=marks), 120)
        self.assertEqual(jobs, {1: 124, 3: 133})
        self.assertEqual([(m["token"], m["skip"]) for m in skipped], [(0, "hook"), (2, "line limit")])
        self.assertEqual(errors, [])

    def test_missing_pop_reflow_and_overflow_are_real_failures(self):
        word = {"w": "sahi"}
        box = dict(token=0, text="sahi", x=700, y=1190, w=158, h=61, scale=1)
        errors = check_still(0, word, {"stable": False, "boxes": [box]})
        self.assertEqual(errors, ["missing word pop", "caption reflow", "unsafe bounds for sahi"])

    def test_delivery_marks_even_outside_sampled_words(self):
        words = [dict(w=text, hl=False) for text in ("A/B", "go/", "//")]
        jobs, _, errors = samples(dict(words=words, emphasis=[]), 120)
        self.assertEqual(jobs, {})
        self.assertEqual(errors, ["token 1: stray delivery mark", "token 2: stray delivery mark"])
