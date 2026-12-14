"""Regression tests from real-world Korean subtitle testing (2026-12-14)."""

import unittest

from cjkcue.check import check
from cjkcue.models import Cue, Word
from cjkcue.parse import parse_whisper
from cjkcue.reflow import reflow


def words(spec):
    """spec: list of (text, start, end)."""
    return [Word(t, s, e) for t, s, e in spec]


class TestListJson(unittest.TestCase):
    def test_list_of_segments(self):
        data = [
            {"text": "안녕하세요", "start": 0.0, "end": 1.0},
            {"text": "반갑습니다", "start": 1.2, "end": 2.2},
        ]
        result = parse_whisper(data)
        self.assertTrue(result)
        self.assertEqual(result[0].start, 0.0)

    def test_list_of_words(self):
        data = [
            {"word": "안녕", "start": 0.0, "end": 0.5},
            {"word": "하세요", "start": 0.5, "end": 1.0},
        ]
        result = parse_whisper(data)
        self.assertEqual([w.text for w in result], ["안녕", "하세요"])


class TestThresholdEpsilon(unittest.TestCase):
    def test_exact_min_gap_not_flagged(self):
        cues = [Cue(0.0, 1.0, "첫째"), Cue(1.08, 2.08, "둘째")]
        kinds = [i.kind for i in check(cues, "ko")]
        self.assertNotIn("gap_too_small", kinds)

    def test_exact_min_duration_not_flagged(self):
        cues = [Cue(0.0, 0.8, "짧다")]
        kinds = [i.kind for i in check(cues, "ko")]
        self.assertNotIn("too_short", kinds)


class TestKoreanBreaks(unittest.TestCase):
    def test_particle_not_stranded(self):
        # "그 기집애에 빡쳐가지고" should not split after 에.
        ws = words([
            ("아", 0.0, 0.3), ("내가", 0.3, 0.7), ("안", 0.7, 0.9),
            ("그래도", 0.9, 1.4), ("그", 1.4, 1.6), ("기집애에", 1.6, 2.2),
            ("빡쳐가지고", 2.25, 3.0), ("그", 3.0, 3.2), ("차에", 3.2, 3.6),
            ("장난질", 3.6, 4.1), ("좀", 4.1, 4.3), ("쳐놨지.", 4.3, 5.0),
        ])
        cues = reflow(ws, "ko")
        for cue in cues[:-1]:
            self.assertFalse(
                cue.plain_text.rstrip().endswith("기집애에"),
                f"particle stranded: {cue.text!r}",
            )

    def test_auxiliary_not_split(self):
        ws = words([
            ("요새", 0.0, 0.4), ("벌어지고", 0.4, 1.0), ("있는", 1.05, 1.4),
            ("일련의", 1.4, 1.9), ("일들이", 1.9, 2.4),
            ("정말", 2.4, 2.8), ("이상해요.", 2.8, 3.5),
        ])
        cues = reflow(ws, "ko")
        for cue in cues[:-1]:
            self.assertFalse(cue.plain_text.rstrip().endswith("벌어지고"))


if __name__ == "__main__":
    unittest.main()
