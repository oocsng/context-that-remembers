"""Tier 2 — Định danh người nói - người nghe (mức lai ghép, bản MVP).

Ba nguồn tín hiệu theo proposal (chỉ triển khai 2 nguồn ở mức MVP):
  (a) nhãn annotation (thay thế mô hình đuôi thoại / SGG ở mức mô phỏng);
  (c) phân tích Yakuwarigo: tự xưng + trợ từ cuối câu -> gợi ý giới tính/khoảnh
      tuổi/giọng của người nói (chạy chế độ "shadow" để đối chiếu và làm bằng
      chứng cho hồ sơ thực thể ở Tier 3).

Đầu ra: SpeakerAssignment cho từng bóng thoại, đúng định dạng Tier 3 cần.
"""
from __future__ import annotations

import re

from ..data_model import Bubble, SpeakerAssignment

# Từ tự xưng thường gặp -> (giới tính suy ra, nhóm tuổi/giọng, nhãn hint)
SELF_REF_PATTERNS: list[tuple[str, str, str, str]] = [
    (r"あたし|アタシ", "F", "trẻ/nữ trẻ", "self:あたし (nữ, trẻ)"),
    (r"わたし|私", "?", "trung lập", "self:私 (trung lập)"),
    (r"僕|ぼく", "M", "nam nhu mì", "self:僕 (nam, mềm)"),
    (r"俺|オレ|おれ", "M", "nam thô", "self:俺 (nam, thô/cứng)"),
    (r"わし", "M", "cao tuổi", "self:わし (cao tuổi)"),
]

# Trợ từ cuối câu (yakuwarigo) -> gợi ý
ENDING_PARTICLES: list[tuple[str, str, str]] = [
    (r"かしら|〜わ$|わ。|わ！|わ♪", "F", "đuôi câu nữ (わ/かしら)"),
    (r"だぜ|だぞ|ぜ。|ぞ。|だろ", "M", "đuôi câu nam thô (ぜ/ぞ/だろ)"),
    (r"じゃろ|わい", "?", "đuôi câu cao tuổi (じゃろ/わい)"),
    (r"ですわ|ですの", "F", "kính ngữ tiểu thư (ですわ)"),
    (r"ニャ|にゃ", "?", "mèo kêu (ニャ) — giọng nhân vật mèo"),
]


def yakuwarigo_hints(text_ja: str) -> list[str]:
    hints: list[str] = []
    for pat, _g, _a, label in SELF_REF_PATTERNS:
        if re.search(pat, text_ja):
            hints.append(label)
    for pat, _g, label in ENDING_PARTICLES:
        if re.search(pat, text_ja):
            hints.append(label)
    return hints


def infer_gender_evidence(text_ja: str) -> tuple[str, str] | None:
    """Trả về (giới tính, nguồn bằng chứng) nếu câu thoại tự bộc lộ —
    chỉ dùng làm BẰNG CHỨNG cho hồ sơ thực thể, không ép đoán."""
    for pat, gender, _age, label in SELF_REF_PATTERNS:
        if re.search(pat, text_ja):
            return gender, label
    return None


def assign_speakers(bubbles: list[Bubble]) -> list[SpeakerAssignment]:
    """MVP: dùng nhãn annotation làm nguồn chính; hint Yakuwarigo gắn kèm.

    Khi không có nhãn (bubble ngoài annotation): suy luận theo phép luân phiên
    thoại trong cùng panel — hai bóng liên tiếp thường đổi người nói.
    """
    out: list[SpeakerAssignment] = []
    last_speaker: str | None = None
    for b in bubbles:
        hints = yakuwarigo_hints(b.text_ja)
        if b.speaker is not None:
            out.append(SpeakerAssignment(
                bubble_id=b.bubble_id, speaker=b.speaker, addressee=b.addressee,
                confidence=b.speaker_confidence, source=b.speaker_source or "annotation",
                yakuwarigo_hints=hints))
            last_speaker = b.speaker
        else:
            if b.speaker_source == "upload":
                # trang tải lên: không đoán; dẫn chuyện giữ "narrator" vì đó là tín hiệu duy nhất bộ dịch nhận được
                guess = "narrator" if b.bubble_type == "narration" else None
            else:
                # Fallback luân phiên: đổi người so với bóng thoại có nhãn trước đó.
                guess = "narrator" if last_speaker in (None, "narrator") else None
            out.append(SpeakerAssignment(
                bubble_id=b.bubble_id, speaker=guess, addressee=None,
                confidence=0.3 if guess else 0.0,
                source="none" if b.speaker_source == "upload" and not guess else "heuristic",
                yakuwarigo_hints=hints))
    return out


def shadow_agreement(assignments: list[SpeakerAssignment],
                     truth_speakers: dict[str, str]) -> float:
    """Tỉ lệ hint Yakuwarigo nhất quán với nhãn người gán (đo minh bạch)."""
    if not truth_speakers:
        return 0.0
    hit = sum(1 for a in assignments
              if truth_speakers.get(a.bubble_id) == a.speaker)
    return hit / len(truth_speakers)
