"""Input parsers: Whisper / WhisperX JSON and SRT."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .models import Cue, Word, text_width

_TOKEN_RE = re.compile(
    r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*"  # latin words / numbers
    r"|[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]"  # kana / han chars
    r"|[\uac00-\ud7a3]+[.,!?…]*"  # hangul word (+ trailing punct)
    r"|[^\s]"  # any other single char (punctuation)
)


def tokenize(text: str) -> list[str]:
    """Split text into tokens: Latin words, Hangul words, single Han/kana."""
    return _TOKEN_RE.findall(text)


def _segment_words(seg: dict) -> list[Word]:
    words: list[Word] = []
    for w in seg.get("words") or []:
        text = str(w.get("word", w.get("text", ""))).strip()
        if not text:
            continue
        start = float(w.get("start", seg.get("start", 0.0)))
        end = float(w.get("end", seg.get("end", start)))
        words.append(Word(text, start, max(end, start)))
    if words:
        return words
    # Fallback: no word timestamps, spread segment time by token width.
    text = str(seg.get("text", "")).strip()
    tokens = tokenize(text)
    if not tokens:
        return []
    start = float(seg.get("start", 0.0))
    end = float(seg.get("end", start))
    total = sum(max(1, text_width(t)) for t in tokens)
    out, cursor = [], start
    for tok in tokens:
        span = (end - start) * max(1, text_width(tok)) / total
        out.append(Word(tok, cursor, cursor + span))
        cursor += span
    if out:
        out[-1] = Word(out[-1].text, out[-1].start, end)
    return out


def parse_whisper(data: dict | list) -> list[Word]:
    """Parse Whisper verbose JSON or WhisperX JSON into timed words.

    Also accepts a bare list: either a list of segment dicts (each with
    ``text``/``start``/``end`` and optional ``words``) or a flat list of
    word dicts, as produced by some Whisper wrappers.
    """
    words: list[Word] = []
    if isinstance(data, list):
        if data and all(isinstance(item, dict) and "word" in item for item in data):
            segments = [{"words": data}]
        else:
            segments = [item for item in data if isinstance(item, dict)]
    else:
        segments = data.get("segments")
        if segments is None and "words" in data:
            segments = [{"words": data["words"], "text": data.get("text", "")}]
    for seg in segments or []:
        words.extend(_segment_words(seg))
    words.sort(key=lambda w: (w.start, w.end))
    return words


def load_whisper(path: str | Path) -> list[Word]:
    """Load a Whisper/WhisperX JSON file into timed words."""
    with open(path, encoding="utf-8") as fh:
        return parse_whisper(json.load(fh))


_TS_RE = re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*(\d+):(\d{2}):(\d{2})[,.](\d{1,3})"
)


def _ts(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000


def parse_srt(text: str) -> list[Cue]:
    """Parse SRT (or WebVTT) text into cues."""
    cues: list[Cue] = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip())
    for block in blocks:
        lines = [ln for ln in block.split("\n") if ln.strip()]
        if not lines or lines[0].strip().upper() == "WEBVTT":
            lines = lines[1:] if lines else []
            if not lines:
                continue
        idx = next((i for i, ln in enumerate(lines) if "-->" in ln), None)
        if idx is None:
            continue
        m = _TS_RE.search(lines[idx])
        if not m:
            continue
        body = lines[idx + 1 :]
        body = [re.sub(r"<[^>]+>", "", ln).strip() for ln in body]
        body = [ln for ln in body if ln]
        cues.append(
            Cue(_ts(*m.groups()[:4]), _ts(*m.groups()[4:]), "\n".join(body), body)
        )
    return cues


def load_srt(path: str | Path) -> list[Cue]:
    """Load an SRT/VTT file into cues."""
    return parse_srt(Path(path).read_text(encoding="utf-8-sig"))


def cues_to_words(cues: list[Cue]) -> list[Word]:
    """Convert existing cues back to timed words (for reflow)."""
    words: list[Word] = []
    for cue in cues:
        words.extend(
            _segment_words(
                {"text": cue.plain_text, "start": cue.start, "end": cue.end}
            )
        )
    return words
