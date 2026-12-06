"""ChapterRunner — điều phối Tier 1 -> 4 -> dịch -> guardrails theo từng trang.

Giữ trạng thái phiên đọc: DRPG (Tier 3), bộ đệm FIFO + tóm tắt (Tier 4),
trạng thái flashback với hằng số làm mượt exit_grace (mặc định 2 trang,
theo quy ước "làm mượt hai trang liền nhau" trong proposal).
Chuyển series (source_title khác) => reset bộ nhớ — đúng hành vi đổi bộ truyện.
"""
from __future__ import annotations

import copy
import json
import time
from pathlib import Path

from .data_model import (Bubble, DialogueUnit, PageInput, PageResult, TranslationResult)
from .guardrails import check_page
from .mt.translate_mock import MockTranslator
from .mt.delivery import pause_after_phrase
from .tiers import t1_layout
from .tiers.gutter import detect_flashback
from .tiers.t3_drpg import DRPG
from .tiers.t4_buffer import Tier4Buffer
from .tiers.t2_speaker import assign_speakers
from .tiers.address_cues import extract_cues, address_terms
from .tiers.address_mapper import AddressDecision, decide_address, NEUTRAL_PAIR, THETA_DEFAULT
from .tiers.flashback_score import score_entry, score_exit, has_flashback_evidence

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
            speaker_confidence=b["speaker_confidence"],
            speaker_source=b.get("speaker_source"),
            bubble_type=b.get("bubble_type"),
            address_gold=((b["address_gold"]["self"], b["address_gold"]["target"])
                          if b.get("address_gold") else None)) for b in p["bubbles"]]
        pages.append(PageInput(
            page_id=p["page_id"], source_title=p["source_title"],
            image_file=p["image_file"], image_size=p["image_size"],
            reading_direction=p["reading_direction"],
            bubbles=bubbles, is_flashback_truth=p["is_flashback_truth"],
            image_half=p.get("image_half"), frames=p.get("frames", [])))
    return data, pages


def _repair_bubble_ids(translations: list, order: list[str]) -> list:
    """A model can echo a bubble id with a typo; map it back by position, else drop it.

    Models answer in reading order, so an unknown id at position i is the bubble order[i]
    when that bubble has no answer of its own. Dropped or missing bubbles get an empty line.
    """
    known = set(order)
    answered = {t.bubble_id for t in translations if t.bubble_id in known}
    fixed, seen = [], set()
    for i, t in enumerate(translations):
        if t.bubble_id not in known:
            if i >= len(order) or order[i] in answered:
                continue  # cannot place it safely
            t.bubble_id = order[i]
            answered.add(t.bubble_id)
        if t.bubble_id in seen:
            continue  # a bubble answered twice keeps its first line
        seen.add(t.bubble_id)
        fixed.append(t)
    fixed += [TranslationResult(bubble_id=bid, vi_c1="", vi_c0="", chosen_pronouns=None,
                                source="missing", notes="THIẾU: model không trả về")
              for bid in order if bid not in answered]
    return fixed


class ChapterRunner:
    def __init__(self, annotations_path: str | Path, image_dir: str | Path,
                 k: int = 12, exit_grace: int = EXIT_GRACE_DEFAULT,
                 translator=None, timeline_gate: bool = True,
                 address_mode: str = "ledger", theta: float = THETA_DEFAULT) -> None:
        self.data, self.pages = load_annotations(annotations_path)
        self.page_by_id = {p.page_id: p for p in self.pages}
        self.sequence = self.data["sequence"]
        self.image_dir = Path(image_dir)
        self.timeline_gate = timeline_gate
        if address_mode not in {"ledger", "none"}:
            raise ValueError("address_mode phải là ledger hoặc none")
        self.address_mode = address_mode
        self.theta = theta
        self.k = k
        self.exit_grace = exit_grace
        self.translator = translator or MockTranslator()
        self.glossary: dict[str, str] = self.data["glossary"]

        self.drpg = DRPG(timeline_gate=self.timeline_gate)
        for prof in self.data["entities"]:
            self.drpg.add_seed(prof)
        for rel in self.data["relations"]:
            start = rel.get("from_page")  # a relationship that changes at this page of the chapter
            if start is None:
                self.drpg.seed_edge(rel)
            elif start in self.sequence:
                self.drpg.seed_edge(rel, self.sequence.index(start))
            # a start page outside this chapter cannot be placed: never applied, so it cannot leak a later stage
        self.tier4 = Tier4Buffer(k=k, isolate_flashback=timeline_gate)

        self.flashback_active = False
        self._unflagged_streak = 0
        self._entered_with_visual = False
        self._current_series: str | None = None
        self._unit_counter = 0
        self.results: dict[str, PageResult] = {}
        self.prefetch_cache: dict[str, dict] = {}

    def lock_pair(self, speaker, addressee, self_p, target_p, time_scope="present", from_page=None, relation=None):
        """Khóa cặp xưng hô; from_page = id trang bắt đầu có hiệu lực (các trang trước giữ nguyên), None = cả chương.
        Khóa từ một trang khác là một giai đoạn mới của quan hệ: giai đoạn trước vẫn giữ cho các trang trước."""
        from_index = self.sequence.index(from_page) if from_page is not None else 0
        self.drpg.lock_pair(speaker, addressee, self_p, target_p, time_scope, from_index, relation)

    def unlock_pair(self, speaker, addressee, time_scope="present", from_page=None, every=True):
        """every=True: bỏ mọi giai đoạn khóa của cặp; every=False: chỉ giai đoạn bắt đầu ở from_page (None = đầu chương)."""
        from_index = None if every else (self.sequence.index(from_page) if from_page is not None else 0)
        self.drpg.unlock_pair(speaker, addressee, time_scope, from_index)

    def confirm_speaker(self, page_id: str, bubble_id: str, speaker: str | None, addressee: str | None) -> None:
        """Người đọc xác nhận ai nói và nói với ai ở một bóng: thắng nhãn và đề xuất của model đọc ảnh."""
        for b in self.page_by_id[page_id].bubbles:
            if b.bubble_id == bubble_id:
                b.speaker, b.addressee = speaker or None, addressee or None
                b.speaker_confidence, b.speaker_source = 1.0, "reader"
                return
        raise KeyError(bubble_id)

    def proposals(self) -> list[dict]:
        """Quan hệ có thể đã đổi (gợi ý từ dấu hiệu trong lời thoại, chưa áp dụng): người đọc xác nhận bằng khóa."""
        return self.drpg.proposals(self.sequence)

    def add_pages(self, pages: list[PageInput]) -> None:
        """Pages that arrived after this runner was built (an upload still running)."""
        # own copies: the two versions run at the same time. new containers: copies of this runner share the old ones
        new = [copy.deepcopy(p) for p in pages if p.page_id not in self.page_by_id]
        if new:
            self.pages = self.pages + new
            self.page_by_id = {**self.page_by_id, **{p.page_id: p for p in new}}
            self.sequence = self.sequence + [p.page_id for p in new]

    # ----- reset khi đổi series ---------------------------------------------
    def _maybe_reset(self, page: PageInput, events: list[str]) -> None:
        if self._current_series is not None and page.source_title != self._current_series:
            events.append(
                f"RESET bộ nhớ (đổi series: {self._current_series} -> {page.source_title})")
            if self.flashback_active:
                # Pop ngăn xếp trước khi xóa để event trace còn đủ chu trình push/pop.
                self.drpg.pop_snapshot(page.page_id)
                self.flashback_active = False
            self.drpg = DRPG(timeline_gate=self.timeline_gate)
            for prof in self.data["entities"]:
                self.drpg.add_seed(prof)
            for rel in self.data["relations"]:
                self.drpg.seed_edge(rel)
            self.tier4 = Tier4Buffer(k=self.k, isolate_flashback=self.timeline_gate)
            self.flashback_active = False
            self._unflagged_streak = 0
            self._entered_with_visual = False
        self._current_series = page.source_title

    # ----- xữ lý 1 trang ------------------------------------------------------
    def process_page(self, page_id: str) -> PageResult:
        page = self.page_by_id[page_id]
        events: list[str] = []
        timings: dict[str, float] = {}
        t_total0 = time.perf_counter()

        self._maybe_reset(page, events)
        self.drpg.page_index = self.sequence.index(page_id)  # để khóa "từ trang này" biết đang ở trang nào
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
        known_names = [n.name_ja for n in self.drpg.nodes.values() if n.name_ja]
        cues = {b.bubble_id: extract_cues(b.text_ja, known_names) for b in page.bubbles}
        observed = {bid: address_terms(c) for bid, c in cues.items()}
        gutter = detect_flashback(page, self.image_dir)
        timings["t3_gutter_ms"] = (time.perf_counter() - t0) * 1000

        # Ngăn xếp ngữ cảnh: PUSH/POP với làm mượt exit_grace.
        t0 = time.perf_counter()
        scene_label = "present"
        if not self.flashback_active:
            score = score_entry(page, gutter, assignments, observed,
                                {k: e.ja_terms for k, e in self.drpg.edges.items()})
            if score.fired:
                self.drpg.push_snapshot(page_id)
                self.flashback_active = True
                self._entered_with_visual = gutter.black_gutter_flag
                self._unflagged_streak = 0
                scene_label = "flashback"
                events.append(f"FLASHBACK ENTER score={score.score} {score.signals}")
        else:
            score = score_exit(page, gutter, self._entered_with_visual, assignments,
                               observed, {k: e.ja_terms for k, e in self.drpg.present_ledger().items()})
            self._unflagged_streak = (0 if has_flashback_evidence(page, gutter)
                                      else self._unflagged_streak + 1)
            if score.fired or self._unflagged_streak > self.exit_grace:
                self.drpg.pop_snapshot(page_id)
                self.flashback_active = False
                self._unflagged_streak = 0
                dropped = self.tier4.drop_time_label("flashback") if self.timeline_gate else 0
                scene_label = "return"
                reason = f"score={score.score} {score.signals}" if score.fired else "(grace)"
                events.append(f"FLASHBACK EXIT {reason}; dropped {dropped} FIFO units")
            else:
                scene_label = "flashback"
        time_label = "flashback" if self.flashback_active else "present"

        # Tier 3 (phần 2) — cập nhật DRPG.
        info = self.drpg.ingest_page(page, order, assignments, gutter,
                                     flashback_active=self.flashback_active, observed_terms=observed)
        timings["t3_drpg_ms"] = (time.perf_counter() - t0) * 1000

        decisions_by_bid = {}
        assign_by_bid = {a.bubble_id: a for a in assignments}
        for bid in order:
            a = assign_by_bid[bid]
            if self.address_mode == "none":
                pair = NEUTRAL_PAIR if a.speaker not in (None, "narrator") and a.addressee else None
                decision = AddressDecision(bid, a.speaker, a.addressee, time_label,
                                           pair, "c0" if pair else "none", a.confidence, False)
            else:
                decision = decide_address(self.drpg, page_id, bid, a.speaker, a.addressee,
                                          cues[bid], time_label, a.confidence, self.theta)
            decisions_by_bid[bid] = decision
        address_lines = [
            f"{d.bubble_id} {d.speaker} -> {d.addressee}: {d.pair_text()} ({d.source}, {d.confidence:.2f})"
            + (" [Needs Review]" if d.needs_review else "")
            for d in decisions_by_bid.values()
            if d.pair is not None]

        # Tier 4 — FIFO + đồ thị con + tóm tắt -> gói ngữ cảnh.
        t0 = time.perf_counter()
        new_entity_ids = set(info["new_entities"])
        # Các dòng đã dịch của trang trước, chụp TRƯỚC khi đẩy bóng của trang này vào: một trang có 11-17 bóng
        # lớn hơn FIFO k=12 nên sẽ đẩy chúng ra (sang tóm tắt) trước khi gói ngữ cảnh được dựng.
        earlier_units = list(self.tier4.buffer)
        page_units: list[DialogueUnit] = []
        evicted_now: list[DialogueUnit] = []
        for bid in order:
            a = next(x for x in assignments if x.bubble_id == bid)
            b = next(x for x in page.bubbles if x.bubble_id == bid)
            self._unit_counter += 1
            decision = decisions_by_bid[bid]
            unit = DialogueUnit(
                unit_id=f"u{self._unit_counter:04d}", page_id=page_id, bubble_id=bid,
                order_in_chapter=self._unit_counter, text_ja=b.text_ja,
                text_vi="",  # điền sau khi bước dịch chạy xong
                speaker=a.speaker, addressee=a.addressee,
                pronoun_pair=decision.pair,
                time_label=time_label,
                is_new_entity=a.speaker in new_entity_ids)
            page_units.append(unit)
            evicted_now += self.tier4.push(unit)
        evicted_count = len(evicted_now)
        # Units of earlier pages have their translation: summarize them now, in one entry, so this page's pack has them.
        # Units of this page pushed out by its own length (more than k bubbles) have none yet: they wait for the translation.
        self.tier4.summarize([u for u in evicted_now if u.page_id != page_id], self.drpg)
        if evicted_count:
            self.tier4.summary_events.append(
                f"T4 EVICT {evicted_count} đơn vị (FIFO k={self.k} đầy) -> nén tóm tắt "
                f"(độ dài tệp tóm tắt={len(self.tier4.summary)})")
        pack = self.tier4.build_context_pack(page_id, time_label,
                                             info["present_entities"], self.drpg,
                                             scene_label=scene_label, address_lines=address_lines,
                                             recent_units=earlier_units)
        if self.address_mode == "none":
            pack.relation_lines = []
            pack.address_lines = []
            pack.summary = ""
            pack.buffer_recent = []
            pack.character_cards = []
        timings["t4_buffer_ms"] = (time.perf_counter() - t0) * 1000

        # Bước 6 — dịch.
        t0 = time.perf_counter()
        translations = self.translator.translate_page(page, order, assignments,
                                                      self.drpg, pack, decisions=decisions_by_bid)
        translations = _repair_bubble_ids(translations, order)
        for translation in translations:
            decision = decisions_by_bid[translation.bubble_id]
            translation.scene_label = scene_label
            translation.speaker = decision.speaker
            translation.addressee = decision.addressee
            translation.address_pair = decision.pair
            translation.address_source = decision.source
            translation.needs_review = decision.needs_review
            change = translation.relation_change
            if change and decision.speaker not in (None, "narrator"):
                # labels without a listener (Manga109): the one the model named, if it is a known character
                addressee = decision.addressee or self.drpg.find_entity(change.get("listener"))
                edge = self.drpg.get_edge(decision.speaker, addressee)
                current = decision.pair if decision.addressee else (
                    (edge.self_pronoun, edge.target_pronoun) if edge else None)
                new = (change["self"], change["target"])
                if addressee and addressee != decision.speaker and new != current:
                    self.drpg.note_change(decision.speaker, addressee, decision.time_label, new,
                                          change["relation"], page_id, translation.bubble_id)
        timings["mt_ms"] = (time.perf_counter() - t0) * 1000

        # Điền bản dịch vào các đơn vị FIFO vừa đẩy (để tóm tắt sau có nội dung).
        vi_by_id = {t.bubble_id: t.vi_c1 for t in translations}
        for u in page_units:
            if u.bubble_id in vi_by_id:
                u.text_vi = vi_by_id[u.bubble_id]
        self.tier4.summarize([u for u in evicted_now if u.page_id == page_id], self.drpg)
        # For the reader only, after the context took the model's own words: the next pages ask the model
        # the same thing as before, so their cached answers still hold, and pages translated before this
        # rule get it too, at no cost.
        for translation in translations:
            translation.vi_c1 = pause_after_phrase(translation.vi_c1)

        # Bước 7 — guardrails.
        t0 = time.perf_counter()
        assign_pairs = {a.bubble_id: (a.speaker, a.addressee) for a in assignments}
        reports = check_page(page.bubbles, translations, self.drpg,
                             assign_pairs, self.glossary, decisions=decisions_by_bid)
        timings["guardrails_ms"] = (time.perf_counter() - t0) * 1000

        # Snapshot cặp xưng hô tại thời điểm trang này (phục vụ đánh giá).
        pronoun_tokens = {bid: list(d.pair) for bid, d in decisions_by_bid.items()
                          if d.pair and not d.needs_review}

        timings["total_ms"] = (time.perf_counter() - t_total0) * 1000

        result = PageResult(
            page_id=page_id, order=order, tau=round(tau, 4),
            speakers=assignments, gutter=gutter,
            flashback_active=self.flashback_active,
            translations=translations, guardrails=reports,
            context_pack=pack, pronoun_tokens=pronoun_tokens,
            scene_label=scene_label, flashback_score=score,
            decisions=list(decisions_by_bid.values()),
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
