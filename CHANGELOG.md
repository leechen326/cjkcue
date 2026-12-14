# Changelog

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
