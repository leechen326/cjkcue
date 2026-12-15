"""Command line interface for cjkcue."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .align import align_cues
from .check import check, format_report, issues_to_json
from .export import EXPORTERS
from .models import get_profile
from .parse import cues_to_words, load_srt, load_whisper
from .reflow import reflow


def _profile_from_args(args: argparse.Namespace):
    return get_profile(
        args.lang,
        max_line_width=getattr(args, "max_line_width", None),
        max_cps=getattr(args, "max_cps", None),
    )


def _cmd_reflow(args: argparse.Namespace) -> int:
    src = Path(args.input)
    if src.suffix.lower() in (".srt", ".vtt"):
        words = cues_to_words(load_srt(src))
    else:
        words = load_whisper(src)
    cues = reflow(words, _profile_from_args(args))
    fmt = args.format
    if fmt is None:
        suffix = Path(args.output).suffix.lower().lstrip(".") if args.output else "srt"
        fmt = suffix if suffix in EXPORTERS else "srt"
    text = EXPORTERS[fmt](cues)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"wrote {len(cues)} cues to {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


def _cmd_align(args: argparse.Namespace) -> int:
    primary = load_srt(args.primary)
    secondary = load_srt(args.secondary)
    cues = align_cues(primary, secondary, secondary_first=args.secondary_first)
    fmt = args.format
    if fmt is None:
        suffix = Path(args.output).suffix.lower().lstrip(".") if args.output else "srt"
        fmt = suffix if suffix in EXPORTERS else "srt"
    text = EXPORTERS[fmt](cues)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"wrote {len(cues)} bilingual cues to {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    cues = load_srt(args.input)
    issues = check(cues, _profile_from_args(args))
    print(issues_to_json(issues, len(cues)) if args.json else format_report(issues, len(cues)))
    return 1 if any(i.severity == "error" for i in issues) else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cjkcue",
        description="CJK-first subtitle reflow and quality check.",
    )
    parser.add_argument("--version", action="version", version=f"cjkcue {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_reflow = sub.add_parser("reflow", help="reflow Whisper JSON / SRT into cues")
    p_reflow.add_argument("input", help="Whisper JSON or SRT/VTT file")
    p_reflow.add_argument("-o", "--output", help="output file (default: stdout)")
    p_reflow.add_argument("--lang", default="zh", choices=["zh", "ko", "ja", "en"])
    p_reflow.add_argument("--format", choices=["srt", "ass", "vtt"], default=None)
    p_reflow.add_argument("--max-line-width", type=int, default=None)
    p_reflow.add_argument("--max-cps", type=float, default=None)
    p_reflow.set_defaults(func=_cmd_reflow)

    p_align = sub.add_parser("align", help="merge two tracks into bilingual cues")
    p_align.add_argument("primary", help="primary SRT/VTT (timing is kept)")
    p_align.add_argument("secondary", help="secondary SRT/VTT (text is merged in)")
    p_align.add_argument("-o", "--output", help="output file (default: stdout)")
    p_align.add_argument("--format", choices=["srt", "ass", "vtt"], default=None)
    p_align.add_argument(
        "--secondary-first",
        action="store_true",
        help="put the secondary line on top",
    )
    p_align.set_defaults(func=_cmd_align)

    p_check = sub.add_parser("check", help="quality-check an SRT/VTT file")
    p_check.add_argument("input", help="SRT/VTT file to check")
    p_check.add_argument("--lang", default="zh", choices=["zh", "ko", "ja", "en"])
    p_check.add_argument("--json", action="store_true", help="emit JSON report")
    p_check.add_argument("--max-line-width", type=int, default=None)
    p_check.add_argument("--max-cps", type=float, default=None)
    p_check.set_defaults(func=_cmd_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
