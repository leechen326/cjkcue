"""Bilingual alignment: pair two subtitle tracks into two-line cues.

The primary track keeps its timing and segmentation (it is the track
that was reflowed for readability). Each secondary cue is assigned to
the primary cue it overlaps most; secondary cues that overlap several
primary cues go to the best match only, and several secondary cues
landing on one primary cue are joined in time order. The result is a
bilingual track: one line per language, in the order requested.
"""

from __future__ import annotations

from .models import Cue


def _join_lines(lines: list[str]) -> str:
    """Join wrapped lines back into one line without gluing words.

    Latin-script lines need a space at the seam; CJK lines must not
    gain one. Join with a space, then drop spaces flanked by CJK
    characters on both sides.
    """
    text = " ".join(ln.strip() for ln in lines if ln.strip())
    out = []
    for i, ch in enumerate(text):
        if ch == " " and 0 < i < len(text) - 1:
            prev, nxt = text[i - 1], text[i + 1]
            if ord(prev) > 0x2E7F and ord(nxt) > 0x2E7F:
                continue
        out.append(ch)
    return "".join(out)


def _overlap(a: Cue, b: Cue) -> float:
    return max(0.0, min(a.end, b.end) - max(a.start, b.start))


def align_cues(
    primary: list[Cue],
    secondary: list[Cue],
    *,
    secondary_first: bool = False,
    joiner: str = " ",
) -> list[Cue]:
    """Merge ``secondary`` text into ``primary`` cues by time overlap.

    Primary timing is preserved exactly. A primary cue with no
    overlapping secondary cue keeps only its own line; a secondary cue
    that overlaps nothing is dropped (it has nowhere readable to go).
    With ``secondary_first`` the secondary line goes on top, otherwise
    the primary line stays first.
    """
    assigned: dict[int, list[Cue]] = {i: [] for i in range(len(primary))}
    for sec in secondary:
        best_i = -1
        best_ov = 0.0
        for i, pri in enumerate(primary):
            ov = _overlap(pri, sec)
            if ov > best_ov:
                best_ov = ov
                best_i = i
        if best_i >= 0:
            assigned[best_i].append(sec)

    out: list[Cue] = []
    for i, pri in enumerate(primary):
        secs = sorted(assigned[i], key=lambda c: c.start)
        sec_text = joiner.join(_join_lines(c.lines) for c in secs if c.lines)
        pri_text = _join_lines(pri.lines)
        if sec_text and pri_text:
            lines = [sec_text, pri_text] if secondary_first else [pri_text, sec_text]
        elif sec_text:
            lines = [sec_text]
        else:
            lines = [pri_text] if pri_text else []
        out.append(Cue(start=pri.start, end=pri.end, text="\n".join(lines), lines=lines))
    return out
