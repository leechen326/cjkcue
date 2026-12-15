# cjkcue

CJK-first 字幕断句与质检库，专为 Whisper 输出设计。

Whisper 给的是词级时间戳，不是能直接看的字幕：原始分段要么一句特别长，
要么碎成一片。cjkcue 把带时间戳的词整理成符合中文、韩文、日文阅读
习惯的字幕条——行宽按东亚字符显示宽度计算，在标点和停顿处断句，
按语言控制阅读速度（CPS）——导出 SRT、WebVTT 或 ASS，也能对已有
字幕文件做质检。

纯标准库、零依赖，Python 3.10+。

[English README](README.md)

## 为什么 CJK-first

多数字幕质检工具套的是英文广播标准：每行 42 字符、20 CPS。这套数字
搬到中文上不成立：汉字是双宽字符，中日文没有空格可断，韩文的空格和
阅读速度又是另一套，断句点由 CJK 标点（`。！？，、；：`）决定。
cjkcue 用 `unicodedata.east_asian_width` 计算宽度，并为每种语言提供
独立的可读性参数，而不是一套英文规则走天下。

## 安装

```bash
pip install cjkcue
```

源码安装（开发用）：在源码目录下 `pip install .`。

## 快速上手（CLI）

把 Whisper verbose JSON（词级时间戳）重排成 SRT：

```bash
cjkcue reflow examples/zh_whisper.json -o out.srt --lang zh
cjkcue reflow examples/ko_whisper.json -o out.ass --lang ko --format ass
```

中文示例输出（节选）：

```srt
2
00:00:04,880 --> 00:00:06,880
很多人用语音识别生成字幕，

3
00:00:06,960 --> 00:00:10,000
结果一句话特别长，
观众根本来不及看完。
```

质检已有字幕文件（有 error 级问题时退出码为 1）：

```bash
cjkcue check out.srt --lang zh
# OK: 6 cues, no issues found.
cjkcue check out.srt --lang zh --json
```

`reflow` 也接受已有 SRT/VTT 文件并重新断句。可用
`--max-line-width`、`--max-cps` 调整上限。

把两条字幕轨合成双语字幕（保留主轨时间，副轨文字按时间重叠配对）：

```bash
cjkcue align en.srt zh.srt -o bilingual.srt
cjkcue align en.srt zh.srt --secondary-first   # 译文在上
```

## 库 API

```python
from cjkcue import load_whisper, reflow, check, to_srt, to_ass

words = load_whisper("whisper.json")      # Whisper / WhisperX JSON
cues = reflow(words, "zh")                # list[Cue]
issues = check(cues, "zh")                # list[Issue]
open("out.srt", "w", encoding="utf-8").write(to_srt(cues))
open("out.ass", "w", encoding="utf-8").write(to_ass(cues))
```

JSON 里没有词级时间戳时，会按显示宽度把 segment 时间分摊到各词作为
退回方案。已有 SRT 可用 `load_srt` / `parse_srt` 读入质检。

## 语言参数

宽度与 CPS 均以半角显示单位计（一个 CJK 字符 = 2）。

| 语言 | 每行最大宽度 | 约每行字数 | 最大行数 | 时长（秒） | 最大 CPS | 停顿断句（秒） |
|------|------------:|----------:|--------:|----------:|--------:|--------------:|
| zh   | 32 | 16 汉字 | 2 | 0.8–6.0 | 18 | 0.45 |
| ko   | 36 | 18 谚文 | 2 | 0.8–6.0 | 24 | 0.40 |
| ja   | 32 | 16 字符 | 2 | 0.8–6.0 | 18 | 0.45 |
| en   | 42 | 42 拉丁 | 2 | 0.8–6.0 | 20 | 0.40 |

可用 `get_profile("zh", max_line_width=28)` 或 CLI 参数覆盖任意字段。
断句算法是在词边界上做动态规划搜索，综合评分标点断点、停顿、行宽、
时长与 CPS，避免孤字结尾和标点开头；两行字幕做均衡换行。

质检覆盖：重叠（error）、空字幕（error）、时长无效（error）、时长
过短/过长、CPS 过高、行过长、行数过多、间隔过小。

## 路线图

- GitHub Action / pre-commit hook，在 CI 里把关字幕文件。
- 更多输入格式（Whisper.cpp JSON 变体、TTML）。

## 许可证

MIT，见 [LICENSE](LICENSE)。
