"""Ánh xạ xưng hô: khóa người đọc → sổ quan hệ → suy luận → cặp trung tính."""
from __future__ import annotations

from dataclasses import dataclass, field

from .address_cues import KINSHIP, RoleCues
from .t3_drpg import DRPG, EntityProfile, RelationEdge

THETA_DEFAULT = 0.7
NEUTRAL_PAIR = ("tôi", "bạn")
HIER_TARGETS = {"chị", "anh", "mẹ", "bố", "bà", "ông", "thầy", "cô"}
SYMMETRIC_PAIRS = {("tớ", "cậu"), ("tao", "mày"), ("tôi", "bạn"), ("mình", "cậu")}
TITLE_PAIRS = {"部長": ("tôi", "trưởng phòng"), "社長": ("tôi", "giám đốc"),
               "課長": ("tôi", "trưởng nhóm"), "校長": ("em", "thầy hiệu trưởng")}


@dataclass
class AddressDecision:
    bubble_id: str
    speaker: str | None
    addressee: str | None
    time_label: str
    pair: tuple[str, str] | None
    source: str
    confidence: float
    needs_review: bool
    evidence: list[str] = field(default_factory=list)

    def pair_text(self) -> str:
        return " - ".join(self.pair) if self.pair else ""


def infer_pair(cues: RoleCues, speaker_node: EntityProfile | None,
               addressee_node: EntityProfile | None, reverse_edge: RelationEdge | None,
               ) -> tuple[tuple[str, str], float, str] | None:
    """Chọn quy tắc đầu tiên phù hợp; không tự đoán giới tính khi thiếu hồ sơ."""
    gender = addressee_node.gender if addressee_node else None
    if cues.kinship:
        term = cues.kinship[0]
        return KINSHIP[term], 0.9, f"kinship:{term}"
    if cues.titles:
        title = cues.titles[0]
        if title == "先生":
            pair = ("em", "cô" if gender == "F" else "thầy")
            confidence = 0.85 if gender in {"M", "F"} else 0.6
        elif title == "先輩":
            pair = ("em", "chị" if gender == "F" else "anh")
            confidence = 0.8 if gender in {"M", "F"} else 0.6
        else:
            pair, confidence = TITLE_PAIRS[title], 0.85
        return pair, confidence, f"title:{title}"
    if cues.keigo:
        if gender in {"M", "F"}:
            return ("tôi", "anh" if gender == "M" else "chị"), 0.75, "keigo"
        return NEUTRAL_PAIR, 0.5, "keigo"
    if reverse_edge and reverse_edge.self_pronoun and reverse_edge.target_pronoun:
        pair = (reverse_edge.self_pronoun, reverse_edge.target_pronoun)
        if pair in SYMMETRIC_PAIRS:
            return pair, min(0.75, reverse_edge.confidence), "mirror"
        if reverse_edge.target_pronoun in HIER_TARGETS:
            return (pair[1], pair[0]), min(0.8, reverse_edge.confidence), "mirror"
    if not cues.keigo and (cues.rough or cues.names or cues.casual):
        speaker_age = speaker_node.age_group if speaker_node else None
        addressee_age = addressee_node.age_group if addressee_node else None
        confidence = 0.72 if speaker_age is None or addressee_age is None or speaker_age == addressee_age else 0.5
        if cues.rough:
            return ("tao", "mày"), confidence, "rough-peer"
        return ("tớ", "cậu"), confidence, "casual-peer"
    return None


def _note_if_cues_disagree(drpg: DRPG, page_id: str, bubble_id: str, speaker: str, addressee: str, tl: str,
                           cues: RoleCues, ledger_pair: tuple[str, str], speaker_conf: float, theta: float) -> None:
    """The ledger still decides; a confident cue for another pair is only counted, so the reader can be asked
    whether the relationship changed (DRPG.proposals). The listener's own words never count (no mirror)."""
    if speaker_conf < theta:
        return
    inferred = infer_pair(cues, drpg.nodes.get(speaker), drpg.nodes.get(addressee), None)
    if not inferred or inferred[1] < theta or inferred[0] == ledger_pair:
        return
    # Only a cue that names a role (お兄ちゃん, 先輩, 先生, 部長) says who the listener is to the speaker. Keigo, rough
    # or casual endings are tone: on the 5 OpenMantra series (no relationship changes there) they raised 17
    # questions in 214 pages, none of them a real change.
    if not inferred[2].startswith(("kinship:", "title:")):
        return
    if inferred[0][1] == ledger_pair[1]:
        return  # the listener is called the same; only the speaker's own word differs (em/tôi - anh)
    drpg.note_contradiction(speaker, addressee, tl, inferred[0], page_id, bubble_id)


def decide_address(drpg: DRPG, page_id: str, bubble_id: str, speaker: str | None,
                   addressee: str | None, cues: RoleCues, time_label: str,
                   speaker_conf: float, theta: float = THETA_DEFAULT) -> AddressDecision:
    """Chỉ ghi suy luận đủ tin cậy; cặp chưa chắc chắn luôn cần người đọc kiểm tra."""
    tl = "flashback" if time_label == "flashback" else "present"
    if speaker is None or addressee is None or speaker == "narrator":
        return AddressDecision(bubble_id, speaker, addressee, tl, None, "none", speaker_conf, False)
    locked = drpg.get_lock(speaker, addressee, tl)
    if locked is not None:
        return AddressDecision(bubble_id, speaker, addressee, tl, locked, "locked", 1.0, False,
                               ["reader lock"])
    staged = drpg.table_stage(speaker, addressee, tl)
    if staged is not None:  # the table says the relationship changed at a page already read: the new stage holds
        drpg.set_pair(speaker, addressee, staged.pair, "seed", 1.0, f"{page_id}/{bubble_id}: {staged.evidence}", tl)
        return AddressDecision(bubble_id, speaker, addressee, tl, staged.pair, "ledger", 1.0, False,
                               [staged.evidence])
    edge = drpg.get_edge(speaker, addressee)
    if tl == "present" and not (edge and edge.self_pronoun and edge.target_pronoun):
        # a present-time table row never stands in for what a flashback shows; beats a guess from one line's politeness
        edge = drpg.table_fallback(speaker, addressee) or edge
    confidence = speaker_conf
    reason = "không có tín hiệu vai"
    if edge and edge.self_pronoun and edge.target_pronoun:
        confidence = min(speaker_conf, edge.confidence)
        if confidence >= theta:
            _note_if_cues_disagree(drpg, page_id, bubble_id, speaker, addressee, tl, cues,
                                   (edge.self_pronoun, edge.target_pronoun), speaker_conf, theta)
            return AddressDecision(bubble_id, speaker, addressee, tl,
                                   (edge.self_pronoun, edge.target_pronoun), "ledger", confidence,
                                   False, edge.evidence[-3:])
        reason = f"conf {confidence:.2f} < θ {theta:.2f}"
    else:
        inferred = infer_pair(cues, drpg.nodes.get(speaker), drpg.nodes.get(addressee),
                              drpg.get_edge(addressee, speaker))
        if inferred:
            pair, inferred_conf, rule = inferred
            confidence = min(speaker_conf, inferred_conf)
            evidence = f"{page_id}/{bubble_id}: {rule}"
            if confidence >= theta:
                drpg.set_pair(speaker, addressee, pair, "inferred", confidence, evidence, tl)
                return AddressDecision(bubble_id, speaker, addressee, tl, pair, "inferred",
                                       confidence, False, [evidence])
            reason = f"conf {confidence:.2f} < θ {theta:.2f}"
    return AddressDecision(bubble_id, speaker, addressee, tl, NEUTRAL_PAIR, "neutral",
                           confidence, True, [reason])
