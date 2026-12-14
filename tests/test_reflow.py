import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cjkcue import Word, get_profile, reflow, text_width, wrap_lines
from cjkcue.parse import tokenize


def timed(text, lang="zh", per=0.16, start=0.0, gaps=None):
    toks = text.split(" ") if lang in ("ko", "en") else tokenize(text)
    words, t = [], start
    for i, tok in enumerate(toks):
        d = per * max(1, len(tok)) if lang in ("ko", "en") else per
        words.append(Word(tok, t, t + d))
        t += d + (gaps.get(i, 0.0) if gaps else 0.0)
    return words


class TestWidth(unittest.TestCase):
    def test_cjk_double_width(self):
        self.assertEqual(text_width("字幕"), 4)

    def test_latin_single_width(self):
        self.assertEqual(text_width("subtitle"), 8)

    def test_mixed_width(self):
        self.assertEqual(text_width("第1集"), 5)

    def test_profiles_exist(self):
        for lang in ("zh", "ko", "ja", "en"):
            self.assertEqual(get_profile(lang).lang, lang)

    def test_profile_override(self):
        self.assertEqual(get_profile("zh", max_line_width=20).max_line_width, 20)

    def test_unknown_language(self):
        with self.assertRaises(ValueError):
            get_profile("fr")


class TestReflow(unittest.TestCase):
    def test_chinese_long_sentence_splits(self):
        cues = reflow(
            timed("很多人用语音识别生成字幕，结果一句话特别长，观众根本来不及看完。"),
            "zh",
        )
        self.assertGreaterEqual(len(cues), 2)
        for cue in cues:
            self.assertLessEqual(len(cue.lines), 2)
            for line in cue.lines:
                self.assertLessEqual(text_width(line), 32)

    def test_chinese_no_space_after_punctuation(self):
        cues = reflow(timed("大家好，今天天气很好。"), "zh")
        joined = "".join(c.plain_text for c in cues)
        self.assertNotIn("， ", joined)
        self.assertIn("大家好，今天天气很好。", joined)

    def test_punctuation_break_point(self):
        cues = reflow(
            timed("第一句话说完了。第二句话接着说，内容也不短，需要继续往下讲。"),
            "zh",
        )
        self.assertTrue(any(c.plain_text.endswith("。") for c in cues[:-1]) or len(cues) >= 2)
        # No cue should contain a sentence boundary in the middle.
        for cue in cues:
            body = cue.plain_text[:-1]
            self.assertNotIn("。", body)

    def test_pause_break_point(self):
        words = timed("你好世界这是一个测试", gaps={3: 1.2})
        cues = reflow(words, "zh")
        self.assertGreaterEqual(len(cues), 2)
        self.assertLessEqual(cues[0].end, words[4].start)

    def test_korean_reflow_keeps_spaces(self):
        cues = reflow(
            timed("안녕하세요 오늘은 자막 이야기를 해 보겠습니다", "ko", per=0.09),
            "ko",
        )
        self.assertTrue(cues)
        self.assertIn(" ", "".join(c.plain_text for c in cues))

    def test_japanese_reflow(self):
        cues = reflow(timed("こんにちは、今日は字幕の話をします。よろしくお願いします。"), "ja")
        self.assertTrue(cues)
        for cue in cues:
            self.assertNotIn("。", cue.plain_text[:-1])

    def test_english_reflow(self):
        cues = reflow(
            timed(
                "Hello everyone today we are going to talk about readable subtitles",
                "en",
                per=0.045,
            ),
            "en",
        )
        self.assertTrue(cues)
        for cue in cues:
            for line in cue.lines:
                self.assertLessEqual(text_width(line), 42)

    def test_empty_input(self):
        self.assertEqual(reflow([], "zh"), [])

    def test_cue_times_monotonic(self):
        cues = reflow(timed("这是一个比较长的句子，需要被拆成几条字幕来显示才行。"), "zh")
        for a, b in zip(cues, cues[1:]):
            self.assertLessEqual(a.end, b.start + 0.001)

    def test_wrap_balanced_lines(self):
        lines = wrap_lines("大家好，今天我们来聊一聊如何把字幕做得更好看。", get_profile("zh"))
        self.assertEqual(len(lines), 2)
        widths = [text_width(ln) for ln in lines]
        self.assertLessEqual(abs(widths[0] - widths[1]), 10)

    def test_wrap_short_text_one_line(self):
        self.assertEqual(wrap_lines("你好", get_profile("zh")), ["你好"])


if __name__ == "__main__":
    unittest.main()
