import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cjkcue import parse_srt, parse_whisper
from cjkcue.cli import main

WHISPER = {
    "language": "zh",
    "segments": [
        {
            "start": 0.0,
            "end": 2.0,
            "text": "你好世界",
            "words": [
                {"word": "你", "start": 0.0, "end": 0.5},
                {"word": "好", "start": 0.5, "end": 1.0},
                {"word": "世界", "start": 1.0, "end": 2.0},
            ],
        }
    ],
}

WHISPERX = {
    "segments": [
        {
            "start": 0.0,
            "end": 1.6,
            "text": "안녕하세요",
            "words": [
                {"word": "안녕하세요", "start": 0.0, "end": 1.6, "score": 0.9}
            ],
        }
    ]
}


class TestParse(unittest.TestCase):
    def test_whisper_words(self):
        words = parse_whisper(WHISPER)
        self.assertEqual([w.text for w in words], ["你", "好", "世界"])
        self.assertEqual(words[-1].end, 2.0)

    def test_whisperx_words(self):
        words = parse_whisper(WHISPERX)
        self.assertEqual(len(words), 1)
        self.assertEqual(words[0].text, "안녕하세요")

    def test_segment_fallback_without_words(self):
        data = {"segments": [{"start": 1.0, "end": 3.0, "text": "你好世界。"}]}
        words = parse_whisper(data)
        self.assertEqual("".join(w.text for w in words), "你好世界。")
        self.assertAlmostEqual(words[0].start, 1.0)
        self.assertAlmostEqual(words[-1].end, 3.0)

    def test_segment_fallback_english(self):
        data = {"segments": [{"start": 0.0, "end": 2.0, "text": "hello world"}]}
        words = parse_whisper(data)
        self.assertEqual([w.text for w in words], ["hello", "world"])

    def test_parse_srt(self):
        cues = parse_srt(
            "1\n00:00:00,500 --> 00:00:02,000\n你好\n世界\n\n"
            "2\n00:00:02,500 --> 00:00:04,000\n第二句\n"
        )
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].lines, ["你好", "世界"])
        self.assertAlmostEqual(cues[1].start, 2.5)

    def test_parse_vtt(self):
        cues = parse_srt("WEBVTT\n\n00:00:00.500 --> 00:00:02.000\n你好\n")
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0].plain_text, "你好")


class TestCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_version(self):
        out = io.StringIO()
        with redirect_stdout(out):
            with self.assertRaises(SystemExit) as ctx:
                main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("0.2.1", out.getvalue())

    def test_reflow_to_srt_file(self):
        src = self.dir / "in.json"
        src.write_text(json.dumps(WHISPER, ensure_ascii=False), encoding="utf-8")
        dst = self.dir / "out.srt"
        with redirect_stderr(io.StringIO()):
            code = main(["reflow", str(src), "-o", str(dst), "--lang", "zh"])
        self.assertEqual(code, 0)
        self.assertIn("你好世界", dst.read_text(encoding="utf-8"))

    def test_reflow_ass_format_flag(self):
        src = self.dir / "in.json"
        src.write_text(json.dumps(WHISPER, ensure_ascii=False), encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["reflow", str(src), "--lang", "zh", "--format", "ass"])
        self.assertEqual(code, 0)
        self.assertIn("[Events]", out.getvalue())

    def test_reflow_srt_input(self):
        src = self.dir / "in.srt"
        src.write_text(
            "1\n00:00:00,000 --> 00:00:04,000\n"
            "很多人用语音识别生成字幕，结果一句话特别长，观众根本来不及看完。\n",
            encoding="utf-8",
        )
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["reflow", str(src), "--lang", "zh"])
        self.assertEqual(code, 0)
        self.assertIn("-->", out.getvalue())

    def test_check_clean_exit_zero(self):
        src = self.dir / "ok.srt"
        src.write_text("1\n00:00:00,000 --> 00:00:02,000\n你好世界\n", encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(["check", str(src), "--lang", "zh"]), 0)

    def test_check_overlap_exit_one(self):
        src = self.dir / "bad.srt"
        src.write_text(
            "1\n00:00:00,000 --> 00:00:02,000\n第一句\n\n"
            "2\n00:00:01,000 --> 00:00:03,000\n第二句\n",
            encoding="utf-8",
        )
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["check", str(src), "--lang", "zh", "--json"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out.getvalue())["errors"], 1)


if __name__ == "__main__":
    unittest.main()
