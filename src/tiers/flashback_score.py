"""Thuật toán 1: Tính điểm hồi tưởng (Flashback score).

Quyết định vào/ra hồi tưởng dựa trên tổng điểm các tín hiệu thị giác, lời thoại
dẫn chuyện, lời thoại trực tiếp và sự thay đổi xưng hô.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

from ..data_model import Bubble, GutterResult, PageInput, SpeakerAssignment, is_narration
from .gutter import PRESENT_CUE_PATTERNS, TIME_CUE_PATTERNS

W_VISUAL = 2
W_NARRATION_LOOKBACK = 3
W_ADDRESS_SHIFT = 1
W_SPEECH_LOOKBACK_WHITE = -2
W_PRESENT_NO_LOOKBACK = -1
ENTER_THRESHOLD = 3

W_VISUAL_RETURN = 2
W_PRESENT_NARRATION = 3
W_PRESENT_ADDRESS = 1
EXIT_THRESHOLD = 3


@dataclass
class FlashbackScore:
    kind: str                         # "enter" | "exit"
    score: int
    signals: list[tuple[str, int]]    # chỉ các tín hiệu khác 0, vd ("narration_lookback:b01:十年前", 3)
    fired: bool                       # score >= ngưỡng tương ứng


def lookback_matches(text_ja: str) -> list[str]:
    """Tìm mọi match của TIME_CUE_PATTERNS trong text_ja, trả về group(0)."""
    matches: list[tuple[int, str]] = []
    for pat in TIME_CUE_PATTERNS:
        for m in re.finditer(pat, text_ja):
            matches.append((m.start(), m.group(0)))
    matches.sort(key=lambda x: x[0])
    return [m[1] for m in matches]


def present_matches(text_ja: str) -> list[str]:
    """Tìm mọi match của PRESENT_CUE_PATTERNS trong text_ja, trả về group(0)."""
    matches: list[tuple[int, str]] = []
    for pat in PRESENT_CUE_PATTERNS:
        for m in re.finditer(pat, text_ja):
            matches.append((m.start(), m.group(0)))
    matches.sort(key=lambda x: x[0])
    return [m[1] for m in matches]


def has_flashback_evidence(page: PageInput, gutter: GutterResult) -> bool:
    """Kiểm tra trang có chứng cứ hồi tưởng (gutter đen hoặc có time cue)."""
    if gutter.black_gutter_flag:
        return True
    return any(bool(lookback_matches(b.text_ja)) for b in page.bubbles)


def _normalize_assignments(assignments: Any) -> list[tuple[str, str | None, str | None]]:
    if isinstance(assignments, list):
        return [(a.bubble_id, a.speaker, a.addressee) for a in assignments]
    if isinstance(assignments, dict):
        res = []
        for bid, a in assignments.items():
            if isinstance(a, tuple):
                res.append((bid, a[0] if len(a) > 0 else None, a[1] if len(a) > 1 else None))
            elif hasattr(a, "speaker"):
                res.append((bid, a.speaker, a.addressee))
            else:
                res.append((bid, None, None))
        return res
    return []


def score_entry(
    page: PageInput,
    gutter: GutterResult,
    assignments: Any,
    observed: dict[str, list[str]],
    ledger_terms: dict[tuple[str, str], list[str]],
) -> FlashbackScore:
    """Tính điểm kích hoạt vào hồi tưởng (score >= 3)."""
    signals: list[tuple[str, int]] = []

    # 1. Tín hiệu thị giác (visual)
    if gutter.black_gutter_flag:
        signals.append(("visual:black_gutter", W_VISUAL))

    # 2. Quét cue hồi tưởng từ bóng thoại
    narration_lookback: tuple[str, str] | None = None
    speech_lookback: tuple[str, str] | None = None
    has_any_lookback = False

    for b in page.bubbles:
        lb = lookback_matches(b.text_ja)
        if lb:
            has_any_lookback = True
            if is_narration(b):
                if narration_lookback is None:
                    narration_lookback = (b.bubble_id, lb[0])
            else:
                if speech_lookback is None:
                    speech_lookback = (b.bubble_id, lb[0])

    if narration_lookback is not None:
        bid, match_str = narration_lookback
        signals.append((f"narration_lookback:{bid}:{match_str}", W_NARRATION_LOOKBACK))
    elif speech_lookback is not None and not gutter.black_gutter_flag:
        bid, match_str = speech_lookback
        signals.append((f"speech_lookback_white:{bid}:{match_str}", W_SPEECH_LOOKBACK_WHITE))

    if not has_any_lookback:
        signals.append(("present_no_lookback", W_PRESENT_NO_LOOKBACK))

    # 3. address_shift: xưng hô khác với sổ xưng hô đã biết
    norm_assignments = _normalize_assignments(assignments)
    for bid, spk, adr in norm_assignments:
        if spk and adr:
            terms = observed.get(bid, [])
            known = ledger_terms.get((spk, adr), [])
            if terms and known and set(terms).isdisjoint(set(known)):
                signals.append((f"address_shift:{spk}->{adr}", W_ADDRESS_SHIFT))
                break

    score = sum(val for _, val in signals)
    fired = score >= ENTER_THRESHOLD
    return FlashbackScore(kind="enter", score=score, signals=signals, fired=fired)


def score_exit(
    page: PageInput,
    gutter: GutterResult,
    entered_with_visual: bool,
    assignments: Any,
    observed: dict[str, list[str]],
    present_terms: dict[tuple[str, str], list[str]],
) -> FlashbackScore:
    """Tính điểm thoát khỏi hồi tưởng (score >= 3)."""
    signals: list[tuple[str, int]] = []

    # 1. Quay lại trang trắng nếu trước đó vào bằng gutter đen
    if entered_with_visual and not gutter.black_gutter_flag:
        signals.append(("visual_return", W_VISUAL_RETURN))

    # 2. Dẫn chuyện hiện tại
    for b in page.bubbles:
        if is_narration(b):
            pm = present_matches(b.text_ja)
            if pm:
                signals.append((f"present_narration:{b.bubble_id}:{pm[0]}", W_PRESENT_NARRATION))
                break

    # 3. Xưng hô thời hiện tại
    norm_assignments = _normalize_assignments(assignments)
    for bid, spk, adr in norm_assignments:
        if spk and adr:
            terms = set(observed.get(bid, []))
            known = set(present_terms.get((spk, adr), []))
            if terms & known:
                signals.append((f"present_address:{spk}->{adr}", W_PRESENT_ADDRESS))
                break

    score = sum(val for _, val in signals)
    fired = score >= EXIT_THRESHOLD
    return FlashbackScore(kind="exit", score=score, signals=signals, fired=fired)
