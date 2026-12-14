"""Cue segmentation: turn timed words into readable subtitle cues."""

from __future__ import annotations

import re

from .models import Cue, Profile, Word, get_profile, text_width

SENTENCE_END = set("。！？!?…‥")
CLAUSE_END = set("，、；：,;:·")
CLOSING = set("」』）)】》”’")
OPENING = set("「『（(【《“‘")
_NO_SPACE_BEFORE = SENTENCE_END | CLAUSE_END | CLOSING | set(".%)")
_CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7a3\uf900-\ufaff]")

# Korean endings that should not be stranded at a cue/line end: case
# particles and connective verb endings expect a following word.
_KO_PARTICLE_ENDINGS = (
    "에서", "에게", "한테", "으로", "까지", "부터", "처럼", "보다",
    "에", "로", "를", "을", "이", "가", "은", "는", "의", "와", "과",
    "도", "만", "랑",
)
_KO_CONNECTIVE_ENDINGS = (
    "으면서", "면서", "아서", "어서", "니까", "지만", "는데", "은데",
    "도록", "려고", "고", "며", "면", "서",
)
# Adverbs/determiners that modify the next word; stranding them at a
# break reads badly (e.g. "너는 아까 / 같은 실수").
_KO_MODIFIERS = {"아까", "지금", "너무", "정말", "진짜", "아주", "매우", "같은", "다른", "모든", "어떤", "무슨"}
# Auxiliary verbs that belong with the preceding connective form
# (e.g. "벌어지고 / 있는" should stay together).
_KO_AUXILIARY_STARTS = ("있는", "있어", "있다", "없는", "없어", "없다", "하는", "해요", "했다", "되는", "돼요", "됐다", "주는", "주세", "보는", "봐요")


def _ko_break_penalty(last: str, nxt: str = "") -> float:
    """Penalty for breaking after ``last`` (before ``nxt``) in Korean."""
    token = last.strip().rstrip("".join(CLAUSE_END))
    if not token or token[-1] in SENTENCE_END:
        return 0.0
    penalty = 0.0
    if token in _KO_MODIFIERS:
        penalty += 25.0
    if any(token.endswith(e) and len(token) > len(e) for e in _KO_PARTICLE_ENDINGS):
        penalty += 25.0
    if any(token.endswith(e) and len(token) > len(e) for e in _KO_CONNECTIVE_ENDINGS):
        penalty += 20.0
    # Latin name/number + comma stranded before a Korean noun (B1A4,).
    if re.fullmatch(r"[A-Za-z0-9]+,", last.strip()):
        penalty += 20.0
    if nxt and any(nxt.strip().startswith(a) for a in _KO_AUXILIARY_STARTS):
        penalty += 25.0
    return penalty


def _is_cjk(text: str) -> bool:
    return bool(_CJK_RE.search(text))


def join_tokens(tokens: list[str]) -> str:
    """Join tokens with language-appropriate spacing."""
    out = ""
    for tok in tokens:
        tok = tok.strip()
        if not tok:
            continue
        if not out:
            out = tok
        elif tok[0] in _NO_SPACE_BEFORE or out[-1] in OPENING:
            out += tok
        elif _is_cjk(tok[0]) and out[-1] in (SENTENCE_END | CLAUSE_END) and not (
            "\uac00" <= tok[0] <= "\ud7a3"
        ):
            out += tok  # no space after CJK punctuation before Han/kana
        elif _is_cjk(out[-1]) and _is_cjk(tok[0]):
            # Han/kana: no spaces. Hangul words keep spaces unless the
            # previous token already ended a clause.
            if "\uac00" <= out[-1] <= "\ud7a3" and "\uac00" <= tok[0] <= "\ud7a3":
                out += " " + tok
            else:
                out += tok
        else:
            out += " " + tok
    return out


def _break_units(text: str) -> list[str]:
    """Split text into wrap units (Latin words stay whole)."""
    units, buf = [], ""
    for ch in text:
        if ch == " ":
            if buf:
                units.append(buf + " ")
                buf = ""
        elif _is_cjk(ch) and not ("\uac00" <= ch <= "\ud7a3"):
            if buf:
                units.append(buf)
                buf = ""
            units.append(ch)
        else:
            buf += ch
    if buf:
        units.append(buf)
    # Glue leading punctuation onto the previous unit.
    glued: list[str] = []
    for unit in units:
        if glued and unit.strip() and unit.strip()[0] in _NO_SPACE_BEFORE:
            glued[-1] += unit
        else:
            glued.append(unit)
    return glued


def wrap_lines(text: str, profile: Profile) -> list[str]:
    """Wrap cue text into balanced lines within the profile width."""
    text = text.strip()
    if text_width(text) <= profile.max_line_width or profile.max_lines == 1:
        return [text] if text else []
    units = _break_units(text)
    n = len(units)
    # DP: minimize (overflow, line count, imbalance) over <= max_lines.
    best: dict[tuple[int, int], tuple[float, list[str]]] = {}

    def solve(i: int, lines_left: int) -> tuple[float, list[str]]:
        if i >= n:
            return 0.0, []
        if lines_left == 1:
            line = "".join(units[i:]).strip()
            over = max(0, text_width(line) - profile.max_line_width)
            return over * 1000.0, [line]
        key = (i, lines_left)
        if key in best:
            return best[key]
        result = (float("inf"), [])
        width = 0
        for j in range(i, n):
            line = "".join(units[i : j + 1]).strip()
            width = text_width(line)
            over = max(0, width - profile.max_line_width)
            rest_cost, rest = solve(j + 1, lines_left - 1)
            # Prefer lines close to half the total when two lines remain.
            balance = abs(width - text_width(text) * 0.55) if lines_left == 2 else 0
            # Prefer breaking after punctuation over mid-phrase breaks.
            punct_bonus = -8.0 if line and line[-1] in (SENTENCE_END | CLAUSE_END) else 0.0
            ko_penalty = 0.0
            if profile.lang == "ko" and line:
                last_word = line.split()[-1] if line.split() else ""
                rest_text = "".join(units[j + 1 :]).strip()
                next_word = rest_text.split()[0] if rest_text.split() else ""
                ko_penalty = _ko_break_penalty(last_word, next_word)
            cost = over * 1000.0 + balance * 0.5 + punct_bonus + ko_penalty + rest_cost
            if cost < result[0]:
                result = (cost, [line] + rest)
            if width > profile.max_line_width * 1.5:
                break
        best[key] = result
        return result

    _, lines = solve(0, profile.max_lines)
    return [ln for ln in lines if ln]


def _segment_cost(words: list[Word], i: int, j: int, profile: Profile) -> float:
    """Cost of making words[i:j] one cue; lower is better."""
    seg = words[i:j]
    text = join_tokens([w.text for w in seg])
    width = text_width(text)
    duration = max(0.05, seg[-1].end - seg[0].start)
    cost = 8.0  # per-cue base cost: discourages fragmentation

    # Width / duration / reading-speed limits.
    if width > profile.max_cue_width:
        cost += (width - profile.max_cue_width) * 8.0
    if duration > profile.max_duration:
        cost += (duration - profile.max_duration) * 30.0
    if duration < profile.min_duration:
        cost += (profile.min_duration - duration) * 10.0
    cps = width / duration
    if cps > profile.max_cps:
        cost += (cps - profile.max_cps) * 2.0
    # Under-filled cues waste screen time; mildly prefer fuller cues.
    cost += max(0, profile.max_line_width - width) * 0.08
    # Near-capacity two-line cues wrap awkwardly; prefer splitting at
    # a clause boundary instead.
    cost += max(0.0, width - profile.max_line_width * 1.75) * 1.5

    last = seg[-1].text.strip()
    first = seg[0].text.strip()
    # Strongly avoid swallowing a sentence boundary inside one cue.
    for a, b in zip(seg, seg[1:]):
        t = a.text.strip()
        if t and t[-1] in SENTENCE_END:
            cost += 60.0
        if b.start - a.end >= profile.pause_threshold:
            cost += 30.0  # do not swallow a long pause
    # Break-point quality.
    if last and last[-1] in SENTENCE_END:
        cost -= 18.0
    elif last and last[-1] in CLAUSE_END:
        cost -= 10.0
    if j < len(words):
        gap = words[j].start - seg[-1].end
        if gap >= profile.pause_threshold:
            cost -= 10.0
        elif gap >= profile.pause_threshold / 2:
            cost -= 3.0
    # Avoid orphan single character/word and punctuation-led cues.
    if len(seg) > 1 and text_width(last.rstrip("".join(SENTENCE_END | CLAUSE_END))) <= 2:
        if not (last and last[-1] in SENTENCE_END):
            cost += 6.0
    if first and first[0] in _NO_SPACE_BEFORE:
        cost += 50.0
    # Korean: do not strand particles/connectives/modifiers at cue end,
    # and do not split a connective form from its auxiliary verb.
    if profile.lang == "ko" and j < len(words):
        cost += _ko_break_penalty(last, words[j].text)
    return cost


def reflow(words: list[Word], profile: Profile | str = "zh") -> list[Cue]:
    """Segment timed words into readable cues for the given profile."""
    if isinstance(profile, str):
        profile = get_profile(profile)
    words = [w for w in words if w.text.strip()]
    if not words:
        return []
    n = len(words)
    # DP over word index; look ahead while a cue could still fit.
    INF = float("inf")
    dp = [INF] * (n + 1)
    nxt = [n] * (n + 1)
    dp[n] = 0.0
    for i in range(n - 1, -1, -1):
        width = 0
        for j in range(i + 1, n + 1):
            width += text_width(words[j - 1].text.strip()) + 1
            duration = words[j - 1].end - words[i].start
            if j > i + 1 and (
                width > profile.max_cue_width * 1.6
                or duration > profile.max_duration * 1.8
            ):
                break
            cost = _segment_cost(words, i, j, profile) + dp[j]
            if cost < dp[i]:
                dp[i], nxt[i] = cost, j
    cues: list[Cue] = []
    i = 0
    while i < n:
        j = nxt[i] if nxt[i] > i else i + 1
        seg = words[i:j]
        text = join_tokens([w.text for w in seg])
        start, end = seg[0].start, max(seg[-1].end, seg[0].start + 0.1)
        # Extend very short cues toward min_duration if room allows.
        if end - start < profile.min_duration:
            limit = words[j].start - profile.min_gap if j < n else end + profile.min_duration
            end = max(end, min(start + profile.min_duration, limit))
        # Leave a minimum gap before the next cue when duration allows.
        if j < n and end > words[j].start - profile.min_gap:
            trimmed = words[j].start - profile.min_gap
            if trimmed - start >= profile.min_duration:
                end = trimmed
        lines = wrap_lines(text, profile)
        cues.append(Cue(start, end, "\n".join(lines), lines))
        i = j
    return cues
