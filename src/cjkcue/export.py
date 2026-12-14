"""Export cues to SRT, WebVTT and ASS."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Cue


def _fmt_srt(t: float) -> str:
    t = max(0.0, t)
    ms = round(t * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _fmt_vtt(t: float) -> str:
    return _fmt_srt(t).replace(",", ".")


def _fmt_ass(t: float) -> str:
    t = max(0.0, t)
    cs = round(t * 100)
    h, cs = divmod(cs, 360_000)
    m, cs = divmod(cs, 6_000)
    s, cs = divmod(cs, 100)
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def to_srt(cues: list[Cue]) -> str:
    """Serialize cues as SubRip (SRT) text."""
    blocks = []
    for i, cue in enumerate(cues, 1):
        blocks.append(
            f"{i}\n{_fmt_srt(cue.start)} --> {_fmt_srt(cue.end)}\n"
            + "\n".join(cue.lines)
        )
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def to_vtt(cues: list[Cue]) -> str:
    """Serialize cues as WebVTT text."""
    blocks = ["WEBVTT"]
    for cue in cues:
        blocks.append(
            f"{_fmt_vtt(cue.start)} --> {_fmt_vtt(cue.end)}\n" + "\n".join(cue.lines)
        )
    return "\n\n".join(blocks) + "\n"


@dataclass(frozen=True)
class AssStyle:
    """Basic ASS style settings."""

    font_name: str = "Arial"
    font_size: int = 48
    primary_color: str = "&H00FFFFFF"
    outline_color: str = "&H00000000"
    outline: float = 2.0
    shadow: float = 0.0
    margin_v: int = 40
    play_res_x: int = 1920
    play_res_y: int = 1080


def to_ass(cues: list[Cue], style: AssStyle | None = None, title: str = "cjkcue") -> str:
    """Serialize cues as ASS text with a single default style."""
    style = style or AssStyle()
    header = f"""[Script Info]
Title: {title}
ScriptType: v4.00+
PlayResX: {style.play_res_x}
PlayResY: {style.play_res_y}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{style.font_name},{style.font_size},{style.primary_color},&H000000FF,{style.outline_color},&H64000000,0,0,0,0,100,100,0,0,1,{style.outline:g},{style.shadow:g},2,40,40,{style.margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for cue in cues:
        text = r"\N".join(
            line.replace("{", "(").replace("}", ")") for line in cue.lines
        )
        events.append(
            f"Dialogue: 0,{_fmt_ass(cue.start)},{_fmt_ass(cue.end)},"
            f"Default,,0,0,0,,{text}"
        )
    return header + "\n".join(events) + "\n"


EXPORTERS = {"srt": to_srt, "vtt": to_vtt, "ass": to_ass}
