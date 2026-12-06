"""Mô hình dữ liệu dùng chung của pipeline MVP."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class Bubble:
    bubble_id: str
    x: int
    y: int
    w: int
    h: int
    text_ja: str
    text_vi_gold: Optional[str] = None
    reading_order_truth: Optional[int] = None  # nhãn người gán — chỉ để đánh giá
    speaker: Optional[str] = None              # nhãn annotation (đầu vào Tier 2)
    addressee: Optional[str] = None
    speaker_confidence: float = 1.0
    bubble_type: Optional[str] = None                  # "speech" | "narration" | None
    address_gold: Optional[tuple[str, str]] = None     # (tự xưng, gọi người nghe) — chỉ để đánh giá
    speaker_source: Optional[str] = None               # "vision": model đọc ảnh đề xuất; "upload": trang tải lên, không rõ ai nói


def is_narration(b: Bubble) -> bool:
    """Xác định bóng thoại có phải dẫn chuyện (narration) hay không."""
    return b.bubble_type == "narration" or (b.bubble_type is None and b.speaker == "narrator")


@dataclass
class PageInput:
    page_id: str
    source_title: str
    image_file: str
    image_size: dict
    reading_direction: str  # "RTL" | "LTR"
    bubbles: list[Bubble]
    is_flashback_truth: bool = False  # chỉ dùng đánh giá, pipeline không đọc
    image_half: Optional[str] = None  # "R"/"L" nếu trang là một nửa của ảnh trải đôi
    frames: list = field(default_factory=list)  # khung tranh {x, y, w, h}; rỗng = không có thông tin panel


@dataclass
class SpeakerAssignment:
    bubble_id: str
    speaker: Optional[str]
    addressee: Optional[str]
    confidence: float
    source: str                      # "annotation" | "heuristic" | "vision" | "none"
    yakuwarigo_hints: list[str] = field(default_factory=list)


@dataclass
class GutterResult:
    page_id: str
    ring_dark_ratio: float           # bộ dò A
    gutter_dark_ratio: float         # bộ dò C
    black_gutter_flag: bool          # A > tau_a và C > tau_c
    time_cues: list[str]             # cue lời thoại kiểu "数年前…"
    flashback_flag: bool             # black_gutter_flag hoặc có time_cue


@dataclass
class DialogueUnit:
    """Đơn vị nội dung k của Tier 4 — một bóng thoại đã qua Tier 1–3."""
    unit_id: str
    page_id: str
    bubble_id: str
    order_in_chapter: int
    text_ja: str
    text_vi: str
    speaker: Optional[str]
    addressee: Optional[str]
    pronoun_pair: Optional[tuple[str, str]]
    time_label: str  # "present" | "flashback"
    is_new_entity: bool = False


@dataclass
class GuardrailReport:
    bubble_id: str
    length_ok: bool
    glossary_ok: bool
    pronoun_ok: bool
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.length_ok and self.glossary_ok and self.pronoun_ok


@dataclass
class TranslationResult:
    bubble_id: str
    vi_c1: str              # bản dịch có ngữ cảnh (Tier 3–4 đưa vào)
    vi_c0: str              # bản dịch giả lập KHÔNG ngữ cảnh (chỉ để so sánh ablation)
    chosen_pronouns: Optional[str]
    source: str             # "mock" | "api"
    notes: str = ""
    scene_label: str = "present"
    speaker: Optional[str] = None
    addressee: Optional[str] = None
    address_pair: Optional[tuple[str, str]] = None
    address_source: str = ""
    needs_review: bool = False
    relation_change: Optional[dict] = None  # rule 9: {relation, self, target} when the line shows the pair changed

    @property
    def display_line(self) -> str:
        return "[Needs Review] " + self.vi_c1 if self.needs_review else self.vi_c1


@dataclass
class ContextPack:
    """Gói ngữ cảnh Tier 4 ghép vào prompt dịch."""
    page_id: str
    time_label: str
    summary: str
    buffer_recent: list[str]
    character_cards: list[str]
    relation_lines: list[str]
    warnings: list[str] = field(default_factory=list)

    scene_label: str = "present"
    address_lines: list[str] = field(default_factory=list)

    def render_prompt_block(self) -> str:
        parts = [f"[TIME] {self.time_label}", f"[SCENE] {self.scene_label}"]
        if self.address_lines:
            parts.append("[XUNG_HO_TUNG_BONG]\n" + "\n".join(self.address_lines))
        if self.summary:
            parts.append(f"[TOM_TAT_TRUOC_DO] {self.summary}")
        if self.character_cards:
            parts.append("[NHAN_VAT_TREN_TRANG]\n" + "\n".join(self.character_cards))
        if self.relation_lines:
            parts.append("[QUAN_HE_XUNG_HO]\n" + "\n".join(self.relation_lines))
        if self.buffer_recent:
            parts.append("[THOAI_GAN_DAY]\n" + "\n".join(self.buffer_recent))
        if self.warnings:
            parts.append("[CANH_BAO] " + "; ".join(self.warnings))
        return "\n\n".join(parts)


@dataclass
class PageResult:
    page_id: str
    order: list[str]                       # bubble_id theo thứ tự đọc Tier 1
    tau: float                             # Kendall τ so với nhãn người gán
    speakers: list[SpeakerAssignment]
    gutter: Optional[GutterResult]
    flashback_active: bool
    translations: list[TranslationResult]
    guardrails: list[GuardrailReport]
    context_pack: Optional[ContextPack]
    # Snapshot cặp xưng hô DRPG TẠI THỜI ĐIỂM trang này (bubble_id -> tokens)
    # — dùng cho đánh giá, tránh đối chiếu với đồ thị đã đổi sau này.
    pronoun_tokens: dict[str, list[str]] = field(default_factory=dict)
    events: list[str] = field(default_factory=list)
    timings_ms: dict[str, float] = field(default_factory=dict)
    scene_label: str = "present"
    flashback_score: Optional[Any] = None
    decisions: list = field(default_factory=list)
