"""Subtitle quality checks."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from .models import Cue, Profile, get_profile, text_width


@dataclass(frozen=True)
class Issue:
    """One quality problem found in a cue."""

    cue_index: int  # 0-based
    kind: str
    message: str
    severity: str  # "error" | "warning"


def check(cues: list[Cue], profile: Profile | str = "zh") -> list[Issue]:
    """Check cues against a profile and return structured issues."""
    if isinstance(profile, str):
        profile = get_profile(profile)
    issues: list[Issue] = []
    for idx, cue in enumerate(cues):
        def add(kind: str, message: str, severity: str = "warning") -> None:
            issues.append(Issue(idx, kind, message, severity))

        if not cue.plain_text.strip():
            add("empty", "cue text is empty", "error")
            continue
        if cue.end <= cue.start:
            add("invalid_duration", f"end {cue.end:.2f} <= start {cue.start:.2f}", "error")
        elif round(cue.duration, 3) < profile.min_duration:
            add("too_short", f"duration {cue.duration:.2f}s < {profile.min_duration}s")
        elif round(cue.duration, 3) > profile.max_duration:
            add("too_long", f"duration {cue.duration:.2f}s > {profile.max_duration}s")
        if cue.duration > 0 and cue.cps > profile.max_cps:
            add(
                "cps_too_high",
                f"reading speed {cue.cps:.1f} width/s > {profile.max_cps}",
            )
        if len(cue.lines) > profile.max_lines:
            add("too_many_lines", f"{len(cue.lines)} lines > {profile.max_lines}")
        for line in cue.lines:
            if text_width(line) > profile.max_line_width:
                add(
                    "line_too_long",
                    f"line width {text_width(line)} > {profile.max_line_width}: {line!r}",
                )
        if idx + 1 < len(cues):
            gap = cues[idx + 1].start - cue.end
            if gap < 0:
                add("overlap", f"overlaps next cue by {-gap:.2f}s", "error")
            elif round(gap, 3) < profile.min_gap:
                add("gap_too_small", f"gap to next cue {gap:.2f}s < {profile.min_gap}s")
    return issues


def format_report(issues: list[Issue], total_cues: int) -> str:
    """Render issues as a human-readable text report."""
    if not issues:
        return f"OK: {total_cues} cues, no issues found."
    errors = sum(1 for i in issues if i.severity == "error")
    lines = [
        f"{total_cues} cues checked, {len(issues)} issue(s) "
        f"({errors} error(s), {len(issues) - errors} warning(s)):"
    ]
    for issue in issues:
        lines.append(
            f"  cue {issue.cue_index + 1} [{issue.severity}] "
            f"{issue.kind}: {issue.message}"
        )
    return "\n".join(lines)


def issues_to_json(issues: list[Issue], total_cues: int) -> str:
    """Render issues as a JSON string."""
    return json.dumps(
        {
            "cues": total_cues,
            "errors": sum(1 for i in issues if i.severity == "error"),
            "warnings": sum(1 for i in issues if i.severity == "warning"),
            "issues": [asdict(i) for i in issues],
        },
        ensure_ascii=False,
        indent=2,
    )
