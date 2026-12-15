# cjkcue

CJK-first subtitle reflow and quality check for Whisper output.

Whisper gives you word timestamps; it does not give you readable
subtitles. Raw segments are often one very long sentence or a stream
of fragments. cjkcue turns timed words into subtitle cues that follow
Chinese, Korean and Japanese reading conventions — line width counted
in East Asian display width, breaks at punctuation and pauses,
reading-speed (CPS) limits per language — and exports SRT, WebVTT or
ASS. It can also quality-check existing subtitle files.

Pure standard library, zero dependencies, Python 3.10+.

[中文说明](README.zh-CN.md)

## Why CJK-first

Most subtitle QA tools encode English broadcast rules: 42 characters
per line, 20 CPS. Those numbers do not transfer. A Chinese character
is double-width, Chinese and Japanese have no spaces to break on,
Korean spacing and reading speed differ again, and break points are
driven by CJK punctuation (`。！？，、；：`). cjkcue measures width with
`unicodedata.east_asian_width` and ships a readability profile per
language instead of one English rule set.

## Install

```bash
pip install cjkcue
```

From a checkout (for development): `pip install .`

## Quick start (CLI)

Reflow Whisper verbose JSON (word timestamps) into SRT:

```bash
cjkcue reflow examples/zh_whisper.json -o out.srt --lang zh
cjkcue reflow examples/ko_whisper.json -o out.ass --lang ko --format ass
```

Output for the Chinese example (excerpt):

```srt
2
00:00:04,880 --> 00:00:06,880
很多人用语音识别生成字幕，

3
00:00:06,960 --> 00:00:10,000
结果一句话特别长，
观众根本来不及看完。
```

Quality-check an existing file (exit code 1 if any error-level issue):

```bash
cjkcue check out.srt --lang zh
# OK: 6 cues, no issues found.
cjkcue check out.srt --lang zh --json
```

`reflow` also accepts an existing SRT/VTT file and re-segments it.
Tune limits with `--max-line-width` and `--max-cps`.

Merge two tracks into bilingual cues (primary timing is kept, the
secondary text is assigned by time overlap):

```bash
cjkcue align en.srt zh.srt -o bilingual.srt
cjkcue align en.srt zh.srt --secondary-first   # translation on top
```

## Library API

```python
from cjkcue import load_whisper, reflow, check, to_srt, to_ass

words = load_whisper("whisper.json")      # Whisper / WhisperX JSON
cues = reflow(words, "zh")                # list[Cue]
issues = check(cues, "zh")                # list[Issue]
open("out.srt", "w", encoding="utf-8").write(to_srt(cues))
open("out.ass", "w", encoding="utf-8").write(to_ass(cues))
```

If the JSON has no word timestamps, segment time is distributed over
tokens by display width as a fallback. Existing SRT files can be read
with `load_srt` / `parse_srt` for checking.

## Language profiles

Widths and CPS are in half-width display units (one CJK character = 2).

| lang | max line width | ≈ chars/line | max lines | duration (s) | max CPS | pause break (s) |
|------|---------------:|-------------:|----------:|-------------:|--------:|----------------:|
| zh   | 32 | 16 CJK | 2 | 0.8–6.0 | 18 | 0.45 |
| ko   | 36 | 18 Hangul | 2 | 0.8–6.0 | 24 | 0.40 |
| ja   | 32 | 16 CJK | 2 | 0.8–6.0 | 18 | 0.45 |
| en   | 42 | 42 Latin | 2 | 0.8–6.0 | 20 | 0.40 |

Override any field via `get_profile("zh", max_line_width=28)` or the
CLI flags. Segmentation is a dynamic-programming search over word
boundaries scoring punctuation breaks, pauses, width, duration and
CPS, avoiding orphan characters and punctuation-led cues; two-line
cues are wrapped with balanced line lengths.

Checks cover: overlap (error), empty cue (error), invalid duration
(error), too short/long duration, CPS too high, line too long, too
many lines, and gaps that are too small.

## Roadmap

- GitHub Action / pre-commit hook to gate subtitle files in CI.
- More input formats (Whisper.cpp JSON variants, TTML).

## License

MIT. See [LICENSE](LICENSE).
