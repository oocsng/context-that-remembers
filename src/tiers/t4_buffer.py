"""Tier 4 — Bộ đệm FIFO k đơn vị nội dung + truy xuất đồ thị con + tệp tóm tắt.

Theo proposal mục 4.4:
  - FIFO k đơn vị nội dung gần nhất làm ngữ cảnh làm việc (k CHƯA CHỐT — tham số
    truyền vào, sẽ quét lưới giá trị ở giai đoạn thực nghiệm).
  - Sub-graph RAG: nhớ dài hạn nằm trong DRPG, mỗi trang chỉ trích đồ thị con của
    nhân vật có mặt trên trang (kể cả nhân vật bị nhắc tên).
  - Khi FIFO đầy: các đơn vị bị đẩy ra được nén thành tệp tóm tắt dài hạn.
    MVP dùng tóm tắt trích xuất theo quy tắc (placeholder cho CoD Summarization
    của Lippmann et al., COLING 2025 — sẽ thay bằng LLM ở chế độ live).
"""
from __future__ import annotations

from collections import deque

from ..data_model import ContextPack, DialogueUnit
from .t3_drpg import DRPG

MAX_SUMMARY_CHARS = 1600
RECENT_UNITS = 6  # số đơn vị gần nhất đưa nguyên văn vào gói ngữ cảnh


class Tier4Buffer:
    def __init__(self, k: int, isolate_flashback: bool = True) -> None:
        self.k = k
        self.isolate_flashback = isolate_flashback
        self.buffer: deque[DialogueUnit] = deque()
        self.summary: str = ""
        self.summary_events: list[str] = []

    def push(self, unit: DialogueUnit) -> list[DialogueUnit]:
        """Đưa đơn vị mới vào; trả về danh sách đơn vị bị đẩy ra (nếu đầy)."""
        evicted: list[DialogueUnit] = []
        self.buffer.append(unit)
        while len(self.buffer) > self.k:
            evicted.append(self.buffer.popleft())
        return evicted

    def drop_time_label(self, label: str) -> int:
        """Loại đơn vị thuộc mốc thời gian và trả số lượng đã bỏ."""
        before = len(self.buffer)
        self.buffer = deque(u for u in self.buffer if u.time_label != label)
        return before - len(self.buffer)

    # ----- tóm tắt ------------------------------------------------------------
    def summarize(self, evicted: list[DialogueUnit], drpg: DRPG) -> None:
        """Nén các đơn vị bị đẩy ra thành bullet giàu thực thể (quy tắc, không LLM)."""
        if self.isolate_flashback:
            evicted = [u for u in evicted if u.time_label != "flashback"]
        if not evicted:
            return
        bullets: list[str] = []
        entity_hits: dict[str, int] = {}
        for u in evicted:
            speaker = u.speaker or "narrator"
            node = drpg.nodes.get(speaker)
            label = node.name_vi if node else speaker
            entity_hits[label] = entity_hits.get(label, 0) + 1
            # Chỉ giữ câu có nhân vật xưng hô hoặc đơn vị mang thực thể mới.
            if u.is_new_entity or u.pronoun_pair or (node and not node.provisional
                                                     and speaker != "narrator"):
                text = u.text_vi.replace("\n", " ")
                if len(text) > 90:
                    text = text[:87] + "..."
                bullets.append(f"tr.{u.page_id} {label}: “{text}”")
        roster = ", ".join(f"{name} ({cnt} lời)"
                           for name, cnt in sorted(entity_hits.items(), key=lambda x: -x[1]))
        chunk = "; ".join(bullets[:6])
        add = (f"[{evicted[0].page_id}..{evicted[-1].page_id}] Nhân vật hoạt động: {roster}. "
               f"Diễn tiến: {chunk}")
        self.summary = (self.summary + " || " + add).strip(" |")
        parts = self.summary.split(" || ")
        while len(parts) > 1 and len(" || ".join(parts)) > MAX_SUMMARY_CHARS:  # drop whole old entries, never half a word
            parts.pop(0)
        self.summary = " || ".join(parts)[-MAX_SUMMARY_CHARS:]  # one entry longer than the cap is still cut

    # ----- truy xuất ------------------------------------------------------------
    def build_context_pack(self, page_id: str, time_label: str,
                           present_entities: list[str], drpg: DRPG,
                           scene_label="present", address_lines=None, recent_units=None) -> ContextPack:
        cards = []
        for eid in present_entities:
            node = drpg.nodes.get(eid)
            if node:
                cards.append(node.card())
        # Chỉ các dòng của trang trước (recent_units, chụp trước khi trang này vào bộ đệm). Bóng của trang đang dịch
        # đã nằm trong bộ đệm nhưng chưa có bản dịch; lấy chúng thì khối này chỉ còn tên người nói.
        earlier = recent_units if recent_units is not None else [u for u in self.buffer if u.page_id != page_id]
        recent = [f"{u.speaker or 'narrator'}: {u.text_vi}" for u in earlier[-RECENT_UNITS:]]
        warnings = []
        if time_label == "flashback":
            warnings.append("đang trong hồi tưởng — giữ thì quá khứ, không cập nhật quan hệ hiện tại")
        return ContextPack(
            page_id=page_id,
            time_label=time_label,
            summary=self.summary,
            buffer_recent=recent,
            character_cards=cards,
            relation_lines=drpg.subgraph_lines(present_entities),
            warnings=warnings, scene_label=scene_label,
            address_lines=list(address_lines or []),
        )

    def view(self) -> list[dict]:
        return [
            {"unit_id": u.unit_id, "page": u.page_id, "speaker": u.speaker,
             "vi": u.text_vi[:70]}
            for u in self.buffer
        ]
