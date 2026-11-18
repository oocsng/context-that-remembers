"""Bước dịch — chế độ offline-deterministic (không cần mạng).

Nguyên tắc minh bạch (ghi rõ trong official docs/mvp_finetune_log.md):
  - vi_c1 = bản dịch gold do nhóm chuẩn bị trong annotation (Tier 3–4 đã góp
    cặp xưng hô / mốc thời gian để BẮT BUỘC hiển thị trong UI).
  - vi_c0 = GIẢ LẬP bản dịch không ngữ cảnh: trung hòa hóa các đại từ xưng hô
    đã chốt thành "tôi/bạn" — chỉ nhằm minh họa ablation C0/C1 của cơ chế
    guardrail, KHÔNG phải kết quả mô hình dịch thật. Số C0/C1 thật lấy từ
    thí điểm Qwen (Bảng 6 proposal) và các lần chạy live API.
"""
from __future__ import annotations

import re

from ..data_model import ContextPack, PageInput, SpeakerAssignment, TranslationResult
from ..tiers.t3_drpg import DRPG

GENERIC_SELF = "tôi"
GENERIC_TARGET = "bạn"


def neutralize_pronouns(text_vi: str, expected: tuple[str | None, str | None]) -> str:
    """Thay cặp xưng hô chốt bằng đại từ xã giao chung — mô phỏng MT không ngữ cảnh."""
    out = text_vi
    self_p, target_p = expected
    for token in (target_p, self_p):  # thay token dài trước để tránh lồng nhau
        if token and token not in (GENERIC_SELF, GENERIC_TARGET):
            generic = GENERIC_TARGET if token is target_p else GENERIC_SELF
            out = re.sub(re.escape(token), generic, out, flags=re.IGNORECASE)
    return out


class MockTranslator:
    name = "mock-offline"

    def translate_page(self, page: PageInput, order: list[str],
                       assignments: list[SpeakerAssignment],
                       drpg: DRPG, pack: ContextPack, decisions=None) -> list[TranslationResult]:
        bubbles = {b.bubble_id: b for b in page.bubbles}
        assign = {a.bubble_id: a for a in assignments}
        results: list[TranslationResult] = []
        for bid in order:
            b = bubbles[bid]
            a = assign.get(bid)
            edge = (drpg.get_edge(a.speaker if a else None, a.addressee if a else None)
                    if decisions is None else None)
            vi_c1 = b.text_vi_gold or ""
            pair: tuple[str | None, str | None] | None = None
            decision = decisions.get(bid) if decisions is not None else None
            if decision is not None:
                pair = decision.pair
            elif decisions is None and edge and (edge.self_pronoun or edge.target_pronoun):
                pair = (edge.self_pronoun, edge.target_pronoun)
            vi_c0 = neutralize_pronouns(vi_c1, pair) if pair else vi_c1
            notes = []
            if pack.time_label == "flashback":
                notes.append("flashback: giữ giọng kể chuyện quá khứ")
            if decisions is None and edge is None and a and a.speaker not in (None, "narrator") and a.addressee:
                notes.append("nhân vật lạ/quan hệ chưa chốt — không ép đại từ")
            if decision and decision.needs_review:
                notes.append("cần review xưng hô: " + "; ".join(decision.evidence))
            results.append(TranslationResult(
                bubble_id=bid, vi_c1=vi_c1, vi_c0=vi_c0,
                chosen_pronouns=(f"{pair[0]} - {pair[1]}" if pair and all(pair)
                                 else (pair[0] or pair[1] if pair else None)),
                source="mock", notes="; ".join(notes),
                scene_label=pack.scene_label, speaker=a.speaker if a else None,
                addressee=a.addressee if a else None, address_pair=pair,
                address_source=decision.source if decision else "",
                needs_review=decision.needs_review if decision else False))
        return results
