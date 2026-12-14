"""Core data models for cjkcue."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field


def char_width(ch: str) -> int:
    """Return display width of one character (East Asian wide/full = 2)."""
    if unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def text_width(text: str) -> int:
    """Return display width of text in half-width units."""
    return sum(char_width(ch) for ch in text)


@dataclass(frozen=True)
class Word:
    """A single timed token from an ASR engine."""

    text: str
    start: float
    end: float

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


@dataclass
class Cue:
    """One subtitle cue."""

    start: float
    end: float
    text: str
    lines: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.text = self.text.strip()
        if not self.lines:
            self.lines = [ln for ln in self.text.split("\n") if ln.strip()] or (
                [self.text] if self.text else []
            )
        else:
            self.lines = [ln.strip() for ln in self.lines if ln.strip()]
            if not self.text:
                self.text = "\n".join(self.lines)

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)

    @property
    def plain_text(self) -> str:
        return "".join(self.lines) if self.lines else self.text.replace("\n", "")

    @property
    def width(self) -> int:
        return text_width(self.plain_text)

    @property
    def cps(self) -> float:
        """Reading speed in display-width units per second."""
        return self.width / self.duration if self.duration > 0 else float("inf")


@dataclass(frozen=True)
class Profile:
    """Language-specific subtitle readability parameters.

    Widths and CPS are measured in half-width display units, so one
    Chinese/Korean/Japanese character counts as 2 and one Latin
    character counts as 1.
    """

    lang: str
    max_line_width: int
    max_lines: int = 2
    max_duration: float = 6.0
    min_duration: float = 0.8
    max_cps: float = 18.0
    pause_threshold: float = 0.45
    min_gap: float = 0.08

    @property
    def max_cue_width(self) -> int:
        return self.max_line_width * self.max_lines


PROFILES: dict[str, Profile] = {
    # zh: 16 CJK chars/line, ~9 CJK chars/sec
    "zh": Profile("zh", max_line_width=32, max_cps=18.0, pause_threshold=0.45),
    # ko: 18 Hangul chars/line, Korean tolerates slightly faster reading
    "ko": Profile("ko", max_line_width=36, max_cps=24.0, pause_threshold=0.40),
    # ja: 16 chars/line
    "ja": Profile("ja", max_line_width=32, max_cps=18.0, pause_threshold=0.45),
    # en: 42 chars/line, 20 CPS (common broadcast guideline)
    "en": Profile("en", max_line_width=42, max_cps=20.0, pause_threshold=0.40),
}


def get_profile(lang: str, **overrides) -> Profile:
    """Return a built-in profile, optionally overriding fields."""
    key = lang.lower().split("-")[0]
    if key not in PROFILES:
        raise ValueError(
            f"unsupported language {lang!r}; choose from {sorted(PROFILES)}"
        )
    base = PROFILES[key]
    if not overrides:
        return base
    from dataclasses import replace

    return replace(base, **{k: v for k, v in overrides.items() if v is not None})
