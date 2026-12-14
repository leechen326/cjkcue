import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cjkcue import Cue, check, format_report, issues_to_json, to_ass, to_srt, to_vtt


def kinds(cues, lang="zh"):
    return {i.kind for i in check(cues, lang)}


class TestCheck(unittest.TestCase):
    def test_clean_cues_no_issues(self):
        cues = [Cue(0, 2, "你好世界"), Cue(2.5, 4.5, "这是一个测试")]
        self.assertEqual(check(cues, "zh"), [])

    def test_overlap_is_error(self):
        issues = check([Cue(0, 2, "第一句"), Cue(1.5, 3, "第二句")], "zh")
        overlap = [i for i in issues if i.kind == "overlap"]
        self.assertEqual(len(overlap), 1)
        self.assertEqual(overlap[0].severity, "error")
        self.assertEqual(overlap[0].cue_index, 0)

    def test_too_short(self):
        self.assertIn("too_short", kinds([Cue(0, 0.3, "短")]))

    def test_too_long(self):
        self.assertIn("too_long", kinds([Cue(0, 9, "很长的一句")]))

    def test_cps_too_high(self):
        self.assertIn("cps_too_high", kinds([Cue(0, 1, "这句话说得实在是太快了根本看不清")]))

    def test_line_too_long(self):
        cue = Cue(0, 5, "这是一行特别特别长的字幕内容超过了每行的上限啊", ["这是一行特别特别长的字幕内容超过了每行的上限啊"])
        self.assertIn("line_too_long", kinds([cue]))

    def test_too_many_lines(self):
        cue = Cue(0, 3, "一\n二\n三", ["一", "二", "三"])
        self.assertIn("too_many_lines", kinds([cue]))

    def test_empty_cue(self):
        issues = check([Cue(0, 1, "")], "zh")
        self.assertEqual(issues[0].kind, "empty")
        self.assertEqual(issues[0].severity, "error")

    def test_gap_too_small(self):
        cues = [Cue(0, 2, "第一句"), Cue(2.02, 4, "第二句")]
        self.assertIn("gap_too_small", kinds(cues))

    def test_invalid_duration(self):
        self.assertIn("invalid_duration", kinds([Cue(2, 1, "倒置")]))

    def test_report_text(self):
        report = format_report(check([Cue(0, 0.3, "短")], "zh"), 1)
        self.assertIn("cue 1", report)
        self.assertIn("too_short", report)

    def test_report_ok(self):
        self.assertIn("no issues", format_report([], 3))

    def test_report_json(self):
        data = json.loads(issues_to_json(check([Cue(0, 2, "一"), Cue(1, 3, "二")], "zh"), 2))
        self.assertEqual(data["cues"], 2)
        self.assertEqual(data["errors"], 1)
        self.assertEqual(data["issues"][0]["kind"], "overlap")


class TestExport(unittest.TestCase):
    def setUp(self):
        self.cues = [Cue(0.5, 2.25, "你好\n世界", ["你好", "世界"]), Cue(3661.0, 3663.5, "第二句")]

    def test_srt_format(self):
        out = to_srt(self.cues)
        self.assertIn("1\n00:00:00,500 --> 00:00:02,250\n你好\n世界", out)
        self.assertIn("01:01:01,000 --> 01:01:03,500", out)

    def test_vtt_format(self):
        out = to_vtt(self.cues)
        self.assertTrue(out.startswith("WEBVTT"))
        self.assertIn("00:00:00.500 --> 00:00:02.250", out)

    def test_ass_format(self):
        out = to_ass(self.cues)
        self.assertIn("[Script Info]", out)
        self.assertIn("Style: Default,Arial,48", out)
        self.assertIn(r"Dialogue: 0,0:00:00.50,0:00:02.25,Default,,0,0,0,,你好\N世界", out)

    def test_ass_custom_style(self):
        from cjkcue import AssStyle

        out = to_ass(self.cues, AssStyle(font_name="Noto Sans CJK SC", font_size=54, margin_v=60))
        self.assertIn("Noto Sans CJK SC,54", out)
        self.assertIn(",60,1", out)

    def test_empty_export(self):
        self.assertEqual(to_srt([]), "")
        self.assertTrue(to_vtt([]).startswith("WEBVTT"))


if __name__ == "__main__":
    unittest.main()
