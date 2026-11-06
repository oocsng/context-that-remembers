"""ChapterRunner — điều phối Tier 1 -> 4 -> dịch -> guardrails theo từng trang.

Giữ trạng thái phiên đọc: DRPG (Tier 3), bộ đệm FIFO + tóm tắt (Tier 4),
trạng thái flashback với hằng số làm mượt exit_grace (mặc định 2 trang,
theo quy ước "làm mượt hai trang liền nhau" trong proposal).
Chuyển series (source_title khác) => reset bộ nhớ — đúng hành vi đổi bộ truyện.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from .data_model import (Bubble, DialogueUnit, PageInput, PageResult)
from .guardrails import check_page
from .mt.translate_mock import MockTranslator
from .tiers import t1_layout
from .tiers.gutter import detect_flashback
from .tiers.t3_drpg import DRPG
from .tiers.t4_buffer import Tier4Buffer
from .tiers.t2_speaker import assign_speakers

EXIT_GRACE_DEFAULT = 2


def load_annotations(path: str | Path) -> tuple[dict, list[PageInput]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    pages: list[PageInput] = []
    for p in data["pages"]:
        bubbles = [Bubble(
            bubble_id=b["bubble_id"], x=b["bbox"]["x"], y=b["bbox"]["y"],
            w=b["bbox"]["w"], h=b["bbox"]["h"], text_ja=b["ja"],
            text_vi_gold=b["vi_gold"], reading_order_truth=b["reading_order_truth"],
            speaker=b["speaker"], addressee=b["addressee"],
            speaker_confidence=b["speaker_confidence"]) for b in p["bubbles"]]
        pages.append(PageInput(
            page_id=p["page_id"], source_title=p["source_title"],
            image_file=p["image_file"], image_size=p["image_size"],
            reading_direction=p["reading_direction"],
            bubbles=bubbles, is_flashback_truth=p["is_flashback_truth"]))
    return data, pages


class ChapterRunner:
    def __init__(self, annotations_path: str | Path, image_dir: str | Path,
                 k: int = 12, exit_grace: int = EXIT_GRACE_DEFAULT,
                 translator=None) -> None:
        self.data, self.pages = load_annotations(annotations_path)
        self.page_by_id = {p.page_id: p for p in self.pages}
        self.sequence = self.data["sequence"]
        self.image_dir = Path(image_dir)
        self.k = k
        self.exit_grace = exit_grace
        self.translator = translator or MockTranslator()
        self.glossary: dict[str, str] = self.data["glossary"]

        self.drpg = DRPG()
        for prof in self.data["entities"]:
            self.drpg.add_seed(prof)
        for rel in self.data["relations"]:
            self.drpg.seed_edge(rel)
        self.tier4 = Tier4Buffer(k=k)

        self.flashback_active = False
        self._unflagged_streak = 0
        self._current_series: str | None = None
        self._unit_counter = 0
        self.results: dict[str, PageResult] = {}
        self.prefetch_cache: dict[str, dict] = {}

    # ----- reset khi đổi series ---------------------------------------------
    def _maybe_reset(self, page: PageInput, events: list[str]) -> None:
        if self._current_series is not None and page.source_title != self._current_series:
            events.append(
                f"RESET bộ nhớ (đổi series: {self._current_series} -> {page.source_title})")
            if self.flashback_active:
                # Pop ngăn xếp trước khi xóa để event trace còn đủ chu trình push/pop.
                self.drpg.pop_snapshot(page.page_id)
                self.flashback_active = False
            self.drpg = DRPG()
            for prof in self.data["entities"]:
                self.drpg.add_seed(prof)
            for rel in self.data["relations"]:
                self.drpg.seed_edge(rel)
            self.tier4 = Tier4Buffer(k=self.k)
            self.flashback_active = False
            self._unflagged_streak = 0
        self._current_series = page.source_title

    # ----- xữ lý 1 trang ------------------------------------------------------
    def process_page(self, page_id: str) -> PageResult:
        page = self.page_by_id[page_id]
        events: list[str] = []
        timings: dict[str, float] = {}
        t_total0 = time.perf_counter()

        self._maybe_reset(page, events)
        # Event của DRPG/Tier4 ghi đè theo từng trang (không tích lũy).
        self.drpg.events = []
        self.tier4.summary_events = []

        # Tier 1 — thứ tự đọc.
        t0 = time.perf_counter()
        order = t1_layout.compute_reading_order(page)
        truth = [b.bubble_id for b in sorted(page.bubbles,
                                             key=lambda b: b.reading_order_truth or 0)]
        tau = t1_layout.kendall_tau(truth, order)
        timings["t1_reading_order_ms"] = (time.perf_counter() - t0) * 1000

        # Tier 2 — gán người nói.
        t0 = time.perf_counter()
        assignments = assign_speakers(page.bubbles)
        timings["t2_speaker_ms"] = (time.perf_counter() - t0) * 1000

        # Tier 3 (phần 1) — bộ dò gutter/cue.
        t0 = time.perf_counter()
        gutter = detect_flashback(page, self.image_dir)
        timings["t3_gutter_ms"] = (time.perf_counter() - t0) * 1000

        # Ngăn xếp ngữ cảnh: PUSH/POP với làm mượt exit_grace.
        t0 = time.perf_counter()
        if gutter.flashback_flag and not self.flashback_active:
            self.drpg.push_snapshot(page_id)
            self.flashback_active = True
            self._unflagged_streak = 0
            events.append(f"FLASHBACK ENTER (tín hiệu: "
                          f"{'gutter đen + ' if gutter.black_gutter_flag else ''}"
                          f"cue {gutter.time_cues})")
        elif gutter.flashback_flag and self.flashback_active:
            self._unflagged_streak = 0
        elif self.flashback_active:
            self._unflagged_streak += 1
            if self._unflagged_streak > self.exit_grace:
                self.drpg.pop_snapshot(page_id)
                self.flashback_active = False
                self._unflagged_streak = 0
                events.append("FLASHBACK EXIT (hết tín hiệu quá số trang làm mượt)")
        time_label = "flashback" if self.flashback_active else "present"

        # Tier 3 (phần 2) — cập nhật DRPG.
        info = self.drpg.ingest_page(page, order, assignments, gutter,
                                     flashback_active=self.flashback_active)
        timings["t3_drpg_ms"] = (time.perf_counter() - t0) * 1000

        # Tier 4 — FIFO + đồ thị con + tóm tắt -> gói ngữ cảnh.
        t0 = time.perf_counter()
        new_entity_ids = set(info["new_entities"])
        evicted_count = 0
        for bid in order:
            a = next(x for x in assignments if x.bubble_id == bid)
            b = next(x for x in page.bubbles if x.bubble_id == bid)
            self._unit_counter += 1
            edge = self.drpg.get_edge(a.speaker, a.addressee)
            unit = DialogueUnit(
                unit_id=f"u{self._unit_counter:04d}", page_id=page_id, bubble_id=bid,
                order_in_chapter=self._unit_counter, text_ja=b.text_ja,
                text_vi="",  # điền sau khi bước dịch chạy xong
                speaker=a.speaker, addressee=a.addressee,
                pronoun_pair=(edge.self_pronoun, edge.target_pronoun) if edge else None,
                time_label=time_label,
                is_new_entity=a.speaker in new_entity_ids)
            evicted = self.tier4.push(unit)
            evicted_count += len(evicted)
            if evicted:
                self.tier4.summarize(evicted, self.drpg)
        if evicted_count:
            self.tier4.summary_events.append(
                f"T4 EVICT {evicted_count} đơn vị (FIFO k={self.k} đầy) -> nén tóm tắt "
                f"(độ dài tệp tóm tắt={len(self.tier4.summary)})")
        pack = self.tier4.build_context_pack(page_id, time_label,
                                             info["present_entities"], self.drpg)
        timings["t4_buffer_ms"] = (time.perf_counter() - t0) * 1000

        # Bước 6 — dịch.
        t0 = time.perf_counter()
        translations = self.translator.translate_page(page, order, assignments,
                                                      self.drpg, pack)
        timings["mt_ms"] = (time.perf_counter() - t0) * 1000

        # Điền bản dịch vào các đơn vị FIFO vừa đẩy (để tóm tắt sau có nội dung).
        vi_by_id = {t.bubble_id: t.vi_c1 for t in translations}
        for u in self.tier4.buffer:
            if u.page_id == page_id and u.bubble_id in vi_by_id:
                u.text_vi = vi_by_id[u.bubble_id]

        # Bước 7 — guardrails.
        t0 = time.perf_counter()
        assign_pairs = {a.bubble_id: (a.speaker, a.addressee) for a in assignments}
        reports = check_page(page.bubbles, translations, self.drpg,
                             assign_pairs, self.glossary)
        timings["guardrails_ms"] = (time.perf_counter() - t0) * 1000

        # Snapshot cặp xưng hô tại thời điểm trang này (phục vụ đánh giá).
        pronoun_tokens = {}
        for a in assignments:
            edge = self.drpg.get_edge(a.speaker, a.addressee)
            if edge:
                toks = [t for t in (edge.self_pronoun, edge.target_pronoun) if t]
                if toks:
                    pronoun_tokens[a.bubble_id] = toks

        timings["total_ms"] = (time.perf_counter() - t_total0) * 1000

        result = PageResult(
            page_id=page_id, order=order, tau=round(tau, 4),
            speakers=assignments, gutter=gutter,
            flashback_active=self.flashback_active,
            translations=translations, guardrails=reports,
            context_pack=pack, pronoun_tokens=pronoun_tokens,
            events=events + self.drpg.events + self.tier4.summary_events,
            timings_ms={k_: round(v, 2) for k_, v in timings.items()})
        self.results[page_id] = result
        return result

    # ----- Bước 9: prefetch trang kế (Tier 1-2 chạy trước, chưa dịch) ----------
    def prefetch(self, page_id: str) -> str | None:
        idx = self.sequence.index(page_id)
        if idx + 1 >= len(self.sequence):
            return None
        nxt = self.sequence[idx + 1]
        if nxt not in self.prefetch_cache:
            page = self.page_by_id[nxt]
            self.prefetch_cache[nxt] = {
                "order": t1_layout.compute_reading_order(page),
                "speakers": [a.bubble_id for a in assign_speakers(page.bubbles)],
            }
        return nxt
