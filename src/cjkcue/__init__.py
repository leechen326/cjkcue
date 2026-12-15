"""cjkcue: CJK-first subtitle reflow and quality check.

Turns Whisper word timestamps into readable Chinese/Korean/Japanese
(and English) subtitle cues, exports SRT/ASS/WebVTT, and reports
readability issues. Pure standard library, zero dependencies.
"""

from .align import align_cues
from .check import Issue, check, format_report, issues_to_json
from .export import AssStyle, to_ass, to_srt, to_vtt
from .models import PROFILES, Cue, Profile, Word, get_profile, text_width
from .parse import load_srt, load_whisper, parse_srt, parse_whisper
from .reflow import reflow, wrap_lines

__version__ = "0.2.1"

__all__ = [
    "AssStyle",
    "Cue",
    "Issue",
    "PROFILES",
    "Profile",
    "Word",
    "__version__",
    "align_cues",
    "check",
    "format_report",
    "get_profile",
    "issues_to_json",
    "load_srt",
    "load_whisper",
    "parse_srt",
    "parse_whisper",
    "reflow",
    "text_width",
    "to_ass",
    "to_srt",
    "to_vtt",
    "wrap_lines",
]
