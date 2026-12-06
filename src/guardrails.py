"""Bước 7 — Guardrails kiểm tra bản dịch (độ dài, glossary, nhất quán đại từ).

Độ dài: heuristic chars-vs-diện-tích. Hằng số gốc trong scripts/mock_pipeline_test.py
là 800 px²/ký tự (ước lượng cho hộp giả lập); trên ảnh Manga109 thật (827x1170) với
font Việt ~20px nó quá gắt, được TINH CHỈNH còn 300 px²/ký tự (ghi nhận trong
official docs/mvp_finetune_log.md mục Guardrails).
"""
from __future__ import annotations

import re

from .data_model import Bubble, GuardrailReport, TranslationResult
from .mt.translate_api import JA_CHARS
from .tiers.t3_drpg import DRPG, RelationEdge

AREA_PER_CHAR = 300.0
MIN_MAX_CHARS = 8

# Đại từ ngôi 1/2 tiếng Việt — nếu bản dịch DÙNG đại từ mà không trùng cặp chốt
# từ DRPG thì mới coi là lỗi (câu tỉnh lược chủ ngữ hợp lệ được bỏ qua).
PRONOUN_VOCAB = [
    "tôi", "bạn", "tớ", "cậu", "mày", "tao", "ta", "mình", "ông", "bà",
    "anh", "chị", "em", "ngươi", "thầy", "bọn em", "chúng em", "chúng tôi", "cô", "cháu", "mẹ", "bố",
]  # "con" is left out: "con mèo", "con người" are not pronouns

_LETTER = r"[a-zA-Zà-ỹÀ-Ỹ]"


def contains_token(text: str, token: str) -> bool:
    """Khớp token như một từ (không nằm trong từ dài hơn), không phân biệt hoa."""
    pat = rf"(?<!{_LETTER}){re.escape(token)}(?!{_LETTER})"
    return re.search(pat, text, re.IGNORECASE) is not None


# "cô giáo", "bà cụ", "chúng ta", "tự mình", "một mình": the word is part of a noun or a compound, not an address
_COMPOUND = (rf"(?<!một )(?<!tự )(?<!chúng )(?<!{_LETTER}){{w}}(?!{_LETTER})"
             rf"(?! (?:ấy|ta|kia|gái|trai|họ|ruột|sĩ|giáo|đơn|bé|cụ|chủ)(?!{_LETTER}))")


def uses_any_pronoun(text: str) -> bool:
    low = text.lower()
    return any(contains_token(low, p) for p in PRONOUN_VOCAB)


def stray_pronouns(text: str, tokens: list[str]) -> list[str]:
    """Pronouns in the line that are not part of the pair `tokens` (a line with both "em" and "tao" mixes two pairs)."""
    allowed = {w for t in tokens for w in [t.lower(), *t.lower().split()]}
    low = text.lower()
    return [p for p in PRONOUN_VOCAB if p not in allowed and re.search(_COMPOUND.format(w=re.escape(p)), low)]


def _expected_tokens(edge: RelationEdge | None) -> list[str]:
    if edge is None:
        return []
    return [t for t in (edge.self_pronoun, edge.target_pronoun) if t]


def bubble_char_limit(bubble: Bubble) -> int:
    """Ước lượng số ký tự tối đa theo diện tích hộp thoại."""
    return max(MIN_MAX_CHARS, int(bubble.w * bubble.h / AREA_PER_CHAR))


def check_bubble(bubble: Bubble, translation: TranslationResult,
                 edge: RelationEdge | None, glossary: dict[str, str], decision=None) -> GuardrailReport:
    warnings: list[str] = []

    # 1) Độ dài so với bong bóng.
    max_chars = bubble_char_limit(bubble)
    length_ok = len(translation.vi_c1) <= max_chars
    if not length_ok:
        warnings.append(f"TRÀN BONG BÓNG: {len(translation.vi_c1)} ký tự > ~{max_chars} cho phép — cần cô đọng")

    # 2) Glossary: thuật ngữ JA xuất hiện trong câu gốc phải có trong bản dịch.
    missing_terms = [vi for ja, vi in glossary.items()
                     if ja in bubble.text_ja
                     and not contains_token(translation.vi_c1, vi)]
    glossary_ok = not missing_terms
    if not glossary_ok:
        warnings.append(f"GLOSSARY thiếu: {', '.join(missing_terms)}")

    # 3) Nhất quán đại từ với DRPG: đúng token chốt thì đạt; nếu bản dịch có
    #    DÙNG đại từ ngôi 1/2 mà lệch cặp chốt mới lỗi; câu tỉnh lược bỏ qua.
    tokens = (_expected_tokens(edge) if decision is None else
              list(decision.pair) if decision.pair and not decision.needs_review else [])
    if decision is not None and decision.needs_review:
        warnings.append("CẦN REVIEW XƯNG HÔ: " + "; ".join(decision.evidence))
    # 4) Chữ Nhật/Trung còn sót trong câu dịch (kana đã bị cắt khi dịch; còn lại là kanji).
    leftover = sorted(set(JA_CHARS.findall(translation.vi_c1)))
    if leftover:
        warnings.append(f"CÒN CHỮ NHẬT: {' '.join(leftover)}")
    pronoun_ok = True
    if tokens:
        if any(contains_token(translation.vi_c1, t) for t in tokens):
            stray = stray_pronouns(translation.vi_c1, tokens)
            if stray:  # the right term is there but so is another pair's
                pronoun_ok = False
                warnings.append(f"XƯNG HÔ: lẫn đại từ ngoài cặp chốt {' / '.join(tokens)}: {', '.join(stray)}")
        elif uses_any_pronoun(translation.vi_c1):
            pronoun_ok = False
            warnings.append(
                f"XƯNG HÔ: bản dịch có đại từ nhưng lệch cặp chốt {' / '.join(tokens)}")

    return GuardrailReport(bubble_id=bubble.bubble_id, length_ok=length_ok,
                           glossary_ok=glossary_ok, pronoun_ok=pronoun_ok,
                           warnings=warnings)


def check_page(bubbles: list[Bubble], translations: list[TranslationResult],
               drpg: DRPG, assignments: dict[str, tuple[str | None, str | None]],
               glossary: dict[str, str], decisions=None) -> list[GuardrailReport]:
    bmap = {b.bubble_id: b for b in bubbles}
    tmap = {t.bubble_id: t for t in translations}
    reports = []
    for bid, t in tmap.items():
        spk, adr = assignments.get(bid, (None, None))
        edge = drpg.get_edge(spk, adr) if decisions is None else None
        reports.append(check_bubble(bmap[bid], t, edge, glossary,
                                    decision=decisions.get(bid) if decisions is not None else None))
    return reports
