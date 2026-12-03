"""Tier 3 — Sổ thực thể động DRPG (Directed Relational Pronoun Graph) + bộ lọc hồi tưởng.

Theo đặc tả proposal mục 4.3:
  - Nút: hồ sơ nhân vật (mã, tên Ja/Vi, giới tính CHỈ khi có bằng chứng, nhóm tuổi,
    tự xưng Ja/Vi, giọng Yakuwarigo, nguồn bằng chứng).
  - Cạnh có hướng speaker -> addressee: self/target (cặp xưng hô), third_person_ref,
    politeness, transient_mood, state_version (present | flashback:<page>), weight.
  - Chính sách cập nhật: cặp xưng hô cố định chỉ đổi khi có "Sự kiện Biến thiên
    Trạng thái Quan hệ" đủ tin cậy (MVP: chưa có — cần bằng chứng nhiều trang);
    cảm xúc thoáng qua chỉ ghi transient_mood.
  - Cổng thời gian: PUSH giữ nguyên sổ hiện tại và mở sổ hồi tưởng tạm;
    POP bỏ toàn bộ sổ tạm và phục hồi sổ đã giữ. Có thể tắt cổng để đối chứng.
  - Nhân vật lạ: tạo hồ sơ provisional, KHÔNG đoán giới tính nếu thiếu bằng chứng.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..data_model import Bubble, GutterResult, PageInput, SpeakerAssignment
from .t2_speaker import infer_gender_evidence


@dataclass
class EntityProfile:
    entity_id: str
    name_vi: str
    name_ja: str | None = None
    gender: str | None = None          # chỉ ghi khi có bằng chứng
    age_group: str | None = None
    self_ref_ja: str | None = None
    self_ref_vi: str | None = None
    voice: str | None = None
    provisional: bool = False
    evidence: list[str] = field(default_factory=list)
    first_seen: str | None = None
    last_seen: str | None = None
    mention_count: int = 0

    def card(self) -> str:
        bits = [f"{self.name_vi}"]
        if self.self_ref_vi:
            bits.append(f"tự xưng: {self.self_ref_vi}")
        if self.voice:
            bits.append(f"giọng: {self.voice}")
        if self.gender in ("M", "F"):  # "?" (neutral 私) is no evidence of either
            bits.append(f"giới tính: {'nữ' if self.gender == 'F' else 'nam'}")
        tag = " [tạm, chưa đủ bằng chứng]" if self.provisional else ""
        return "- " + " | ".join(bits) + tag


@dataclass
class RelationEdge:
    speaker: str
    addressee: str
    self_pronoun: str | None = None
    target_pronoun: str | None = None
    third_person_ref: str | None = None
    politeness: str | None = None
    transient_mood: str | None = None
    state_version: str = "present"
    weight: float = 0.0
    evidence: list[str] = field(default_factory=list)

    time_scope: str = "present"
    source: str = "seed"
    confidence: float = 1.0
    ja_terms: list[str] = field(default_factory=list)

    def render(self) -> str:
        pair = " - ".join(p for p in (self.self_pronoun, self.target_pronoun) if p)
        head = f"{self.speaker} -> {self.addressee}"
        parts = [f"{head}: {pair or '(chưa chốt)'}"]
        if self.politeness:
            parts.append(f"({self.politeness})")
        if self.transient_mood:
            parts.append(f"[mood: {self.transient_mood}]")
        if self.state_version != "present":
            parts.append(f"[{self.state_version}]")
        parts.append(f"({self.source})")
        if self.evidence:
            parts.append(f"[{self.evidence[-1]}]")
        return " ".join(parts)


class DRPG:
    def __init__(self, timeline_gate: bool = True) -> None:
        self.nodes: dict[str, EntityProfile] = {}
        self.edges: dict[tuple[str, str], RelationEdge] = {}
        self.context_stack: list[dict[tuple[str, str], RelationEdge]] = []
        self.events: list[str] = []
        self.timeline_gate = timeline_gate
        self.seed_relations: list[dict] = []
        self.locks: dict[tuple[str, str, str], tuple[str, str]] = {}
        # Khóa có hiệu lực từ trang thứ mấy của chương (0 = cả chương); page_index do ChapterRunner đặt cho từng trang.
        self.lock_from: dict[tuple[str, str, str], int] = {}
        self.page_index = 0

    # ----- nút -------------------------------------------------------------
    def ensure_node(self, entity_id: str, page_id: str, evidence: str) -> tuple[EntityProfile, bool]:
        """Trả về (hồ sơ, vừa_mới_tạo). Nhân vật lạ -> provisional, không đoán."""
        if entity_id in self.nodes:
            node = self.nodes[entity_id]
            node.last_seen = page_id
            node.mention_count += 1
            return node, False
        node = EntityProfile(
            entity_id=entity_id, name_vi=entity_id.replace("_", " "),
            provisional=True, first_seen=page_id, last_seen=page_id,
            mention_count=1, evidence=[f"{page_id}: {evidence}"])
        self.nodes[entity_id] = node
        self.events.append(f"T3 NEW-ENTITY {entity_id} ({page_id}) — provisional, chưa đoán giới tính")
        return node, True

    def add_seed(self, profile: dict) -> None:
        self.nodes[profile["id"]] = EntityProfile(
            entity_id=profile["id"], name_vi=profile["name_vi"],
            name_ja=profile.get("name_ja"), gender=profile.get("gender"),
            age_group=profile.get("age_group"),
            self_ref_ja=profile.get("self_ref_ja"),
            self_ref_vi=profile.get("self_ref_vi"),
            voice=profile.get("voice"), provisional=False,
            evidence=["seed: annotation nhóm"])

    # ----- cạnh ------------------------------------------------------------
    @staticmethod
    def _seed_relation(rel: dict, state_version: str = "present") -> RelationEdge:
        """Tạo cạnh mới, không chia sẻ danh sách tín hiệu với dữ liệu gốc."""
        return RelationEdge(
            speaker=rel["speaker"], addressee=rel["addressee"],
            self_pronoun=rel.get("self"), target_pronoun=rel.get("target"),
            third_person_ref=rel.get("third_person_ref"),
            politeness=rel.get("politeness"), state_version=state_version,
            time_scope=rel.get("time", "present"), ja_terms=list(rel.get("ja_terms", [])),
            evidence=["seed: annotation nhóm"])

    def seed_edge(self, rel: dict) -> None:
        self.seed_relations.append(rel)
        key = (rel["speaker"], rel["addressee"])
        if self.timeline_gate:
            if rel.get("time", "present") in {"present", "any"}:
                self.edges[key] = self._seed_relation(rel)
        elif key not in self.edges:
            self.edges[key] = self._seed_relation(rel)

    def table_fallback(self, speaker: str, addressee: str) -> RelationEdge | None:
        """The table's row for this pair from the other time (sisters, father and son: who the two are to each
        other holds in both); never stored, so the timeline gate and Algorithm 1 see the same ledger."""
        for rel in self.seed_relations:
            if (rel["speaker"], rel["addressee"]) == (speaker, addressee) and rel.get("self") and rel.get("target"):
                edge = self._seed_relation(rel)
                edge.source, edge.confidence = "seed-other-time", 0.75  # below a row for this time, above θ
                return edge
        return None

    def update_edge(self, speaker: str, addressee: str, page_id: str, bubble_id: str,
                    flashback_active: bool, confidence: float = 1.0,
                    ja_terms: list[str] | None = None) -> RelationEdge:
        key = (speaker, addressee)
        edge = self.edges.get(key)
        if edge is None:
            edge = RelationEdge(speaker=speaker, addressee=addressee,
                                source="observed", confidence=confidence,
                                time_scope="flashback" if flashback_active else "present",
                                state_version=f"flashback:{page_id}" if flashback_active else "present",
                                evidence=[f"{page_id}/{bubble_id}"])
            self.edges[key] = edge
            self.events.append(
                f"T3 NEW-EDGE {speaker}->{addressee} "
                f"({'flashback' if flashback_active else 'present'}, {page_id})")
        else:
            edge.weight += confidence
            edge.evidence.append(f"{page_id}/{bubble_id}")
            if not flashback_active:
                edge.state_version = "present"
        for term in ja_terms or []:
            if term not in edge.ja_terms:
                edge.ja_terms.append(term)
        return edge

    def get_edge(self, speaker: str | None, addressee: str | None) -> RelationEdge | None:
        if not speaker or not addressee:
            return None
        return self.edges.get((speaker, addressee))

    def set_pair(self, speaker: str, addressee: str, pair: tuple[str, str],
                 source: str, confidence: float, evidence: str, time_label: str) -> None:
        """Chỉ ghi cặp xưng hô vào sổ đang hoạt động."""
        key = (speaker, addressee)
        if key not in self.edges:
            self.edges[key] = RelationEdge(speaker, addressee)
        edge = self.edges[key]
        edge.self_pronoun, edge.target_pronoun = pair
        edge.source = source
        edge.confidence = confidence
        edge.evidence.append(evidence)
        edge.time_scope = "flashback" if time_label == "flashback" else "present"

    def lock_pair(self, speaker: str, addressee: str, self_p: str, target_p: str,
                  time_scope: str = "present", from_index: int = 0) -> None:
        self.locks[(speaker, addressee, time_scope)] = (self_p, target_p)
        self.lock_from[(speaker, addressee, time_scope)] = from_index

    def unlock_pair(self, speaker: str, addressee: str, time_scope: str = "present") -> None:
        self.locks.pop((speaker, addressee, time_scope), None)
        self.lock_from.pop((speaker, addressee, time_scope), None)

    def get_lock(self, speaker: str, addressee: str, time_label: str) -> tuple[str, str] | None:
        scope = "flashback" if time_label == "flashback" else "present"
        key = (speaker, addressee, scope)
        if key not in self.locks or self.page_index < self.lock_from.get(key, 0):
            return None  # chưa tới trang mà khóa bắt đầu có hiệu lực
        return self.locks[key]

    # ----- ngăn xếp ngữ cảnh ----------------------------------------------
    def push_snapshot(self, page_id: str) -> None:
        if self.timeline_gate:
            self.context_stack.append(self.edges)
            self.edges = {
                (rel["speaker"], rel["addressee"]): self._seed_relation(rel, f"flashback:{page_id}")
                for rel in self.seed_relations if rel.get("time", "present") in {"flashback", "any"}
            }
        else:
            self.context_stack.append({})
        self.events.append(f"T3 PUSH ngữ cảnh (vào flashback, {page_id}) — depth={len(self.context_stack)}")

    def pop_snapshot(self, page_id: str) -> None:
        if not self.context_stack:
            return
        snapshot = self.context_stack.pop()
        dropped = 0
        if self.timeline_gate:
            dropped = len(self.edges)
            self.edges = snapshot
        self.events.append(
            f"T3 POP ngữ cảnh (ra flashback, {page_id}) — depth={len(self.context_stack)}, bỏ {dropped} cạnh tạm")

    def present_ledger(self) -> dict[tuple[str, str], RelationEdge]:
        if self.timeline_gate and self.context_stack:
            return self.context_stack[0]
        return self.edges

    # ----- nạp trang ---------------------------------------------------------
    def ingest_page(self, page: PageInput, order: list[str],
                    assignments: list[SpeakerAssignment], gutter: GutterResult,
                    flashback_active: bool,
                    observed_terms: dict[str, list[str]] | None = None) -> dict:
        """Cập nhật DRPG sau Tier 1-2. Trả về thông tin phục vụ Tier 4."""
        assign = {a.bubble_id: a for a in assignments}
        bubbles = {b.bubble_id: b for b in page.bubbles}
        new_entities: list[str] = []
        mentioned: set[str] = set()

        for bid in order:
            a = assign.get(bid)
            if a is None or a.speaker is None:
                continue
            b = bubbles[bid]

            node, created = self.ensure_node(a.speaker, page.page_id, f"thoại {bid}")
            if created:
                new_entities.append(a.speaker)
                # Bằng chứng giới tính từ tự xưng trong thoại (yakuwarigo) — chỉ
                # ghi khi hồ sơ chưa có giới tính.
                ev = infer_gender_evidence(b.text_ja)
                if ev and node.gender is None:
                    node.gender, source = ev
                    node.evidence.append(f"{page.page_id}/{bid}: {source}")

            if a.addressee:
                self.ensure_node(a.addressee, page.page_id, f"được nói chuyện trong {bid}")
                self.update_edge(a.speaker, a.addressee, page.page_id, bid,
                                 flashback_active, a.confidence,
                                 (observed_terms or {}).get(bid))

            # Nhắc tên nhân vật khác trong thoại -> mention (không tạo cạnh).
            for other_id, other in self.nodes.items():
                if other.name_ja and other.name_ja in b.text_ja and other_id != a.speaker:
                    mentioned.add(other_id)
                    other.mention_count += 1
                    other.last_seen = page.page_id

        present = {a.speaker for a in assignments if a.speaker}
        present |= {a.addressee for a in assignments if a.addressee}
        present |= mentioned
        present.discard(None)
        return {
            "present_entities": sorted(present),
            "new_entities": new_entities,
            "mentioned": sorted(mentioned),
        }

    # ----- xuất ----------------------------------------------------------------
    def subgraph_lines(self, present_entities: list[str]) -> list[str]:
        lines = []
        for (spk, adr), e in sorted(self.edges.items()):
            if spk in present_entities or adr in present_entities:
                lines.append(e.render())
        return lines

    @staticmethod
    def _edges_view(edges: dict[tuple[str, str], RelationEdge]) -> list[dict]:
        return [
            {"speaker": e.speaker, "addressee": e.addressee,
             "self": e.self_pronoun, "target": e.target_pronoun,
             "politeness": e.politeness, "state_version": e.state_version,
             "weight": round(e.weight, 2),
             "evidence": e.evidence[-3:], "time_scope": e.time_scope,
             "source": e.source, "confidence": e.confidence, "ja_terms": list(e.ja_terms)}
            for e in edges.values()
        ]

    def snapshot_edges_view(self) -> list[dict]:
        return self._edges_view(self.edges)

    def ledger_view(self) -> dict:
        frozen = self.present_ledger() if self.timeline_gate and self.context_stack else {}
        return {"active": self.snapshot_edges_view(), "frozen_present": self._edges_view(frozen)}
