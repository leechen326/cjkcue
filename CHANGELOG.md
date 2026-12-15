# Changelog

## 0.2.1

- Fix `align` gluing wrapped lines together without a space
  ("next door" + "aesthetic" became "next dooraesthetic"). Latin
  lines now join with a space; CJK lines still join without one.

## 0.2.0

- Bilingual alignment: `cjkcue align primary.srt secondary.srt` merges
  two tracks into two-line bilingual cues (primary timing kept,
  secondary text assigned by best time overlap). Library API:
  `align_cues(primary, secondary, secondary_first=False)`.

## 0.1.2

- Documentation only: README install instructions for the PyPI release.

## 0.1.1

- Accept bare-list Whisper JSON (list of segments or flat word list).
- Fix threshold false positives: a gap/duration exactly at the limit
  (0.08s / 0.8s) is no longer flagged due to float rounding.
- Korean break quality: avoid stranding case particles, connective
  endings and modifiers at cue/line ends, and avoid splitting a
  connective form from its auxiliary verb (벌어지고 있는).
- Line-wrap overflow is penalized more heavily (no 37>36 lines when a
  compliant wrap exists).

## 0.1.0

- Initial release.
- Parse Whisper verbose JSON and WhisperX JSON (word timestamps,
  with segment-level fallback when words are missing).
- Reflow timed words into readable cues with zh/ko/ja/en profiles:
  punctuation- and pause-aware break points, line-width, duration and
  reading-speed (CPS) limits, balanced two-line wrapping.
- Quality check for overlap, duration, CPS, line width/count, empty
  cues and tiny gaps; text and JSON reports.
- Export SRT, WebVTT and ASS (configurable basic style).
- CLI: `cjkcue reflow`, `cjkcue check`, `cjkcue --version`.
