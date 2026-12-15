import unittest

from cjkcue import Cue, align_cues


def cue(start, end, text):
    return Cue(start=start, end=end, text=text)


class AlignTests(unittest.TestCase):
    def test_one_to_one_bilingual(self):
        pri = [cue(0, 2, "你好世界"), cue(2, 4, "再见")]
        sec = [cue(0, 2, "Hello world"), cue(2, 4, "Goodbye")]
        out = align_cues(pri, sec)
        self.assertEqual(out[0].lines, ["你好世界", "Hello world"])
        self.assertEqual(out[1].lines, ["再见", "Goodbye"])
        self.assertEqual((out[0].start, out[0].end), (0, 2))

    def test_secondary_first(self):
        out = align_cues([cue(0, 2, "你好")], [cue(0, 2, "Hello")], secondary_first=True)
        self.assertEqual(out[0].lines, ["Hello", "你好"])

    def test_many_secondary_join_in_order(self):
        pri = [cue(0, 6, "一整句话")]
        sec = [cue(3, 6, "second half"), cue(0, 3, "first half")]
        out = align_cues(pri, sec)
        self.assertEqual(out[0].lines, ["一整句话", "first half second half"])

    def test_secondary_goes_to_best_overlap_only(self):
        pri = [cue(0, 2, "甲"), cue(2, 5, "乙")]
        sec = [cue(1.5, 4.5, "mostly second")]
        out = align_cues(pri, sec)
        self.assertEqual(out[0].lines, ["甲"])
        self.assertEqual(out[1].lines, ["乙", "mostly second"])

    def test_wrapped_lines_join_with_space_latin_not_cjk(self):
        pri = [Cue(0, 3, "Like the college girl next door\naesthetic was popular.")]
        sec = [Cue(0, 3, "就像邻家大学女孩的\n审美曾经很流行。")]
        out = align_cues(pri, sec)
        self.assertEqual(
            out[0].lines,
            ["Like the college girl next door aesthetic was popular.",
             "就像邻家大学女孩的审美曾经很流行。"],
        )

    def test_unmatched_secondary_dropped_primary_kept(self):
        pri = [cue(0, 2, "甲")]
        sec = [cue(10, 12, "orphan")]
        out = align_cues(pri, sec)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].lines, ["甲"])


if __name__ == "__main__":
    unittest.main()
