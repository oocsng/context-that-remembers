"""Kiểm thử cổng thời gian và ánh xạ xưng hô theo độ tin cậy."""
import pytest

from src.tiers.address_cues import extract_cues
from src.tiers.t3_drpg import DRPG, EntityProfile, RelationEdge


def decide(g, text="", speaker="kenta", addressee="ryo", conf=0.95, time="present", theta=0.7):
    from src.tiers.address_mapper import decide_address
    return decide_address(g, "p1", "b1", speaker, addressee,
                          extract_cues(text, ["健太", "涼"]), time, conf, theta)


@pytest.mark.parametrize("gate,expected", [(True, ("tôi", "anh")), (False, ("tớ", "cậu"))])
def test_gate_controls_restoration_and_discards_temporary_edges(gate, expected):
    g = DRPG(timeline_gate=gate)
    g.seed_edge({"speaker": "kenta", "addressee": "ryo", "self": "tôi", "target": "anh"})
    present = g.edges
    g.push_snapshot("p2")
    assert (g.get_edge("kenta", "ryo") is None) == gate
    assert g.present_ledger() is present
    g.set_pair("kenta", "ryo", ("tớ", "cậu"), "inferred", 0.8, "p2/b1", "flashback")
    g.set_pair("new", "ryo", ("em", "anh"), "inferred", 0.8, "p2/b2", "flashback")
    assert bool(g.ledger_view()["frozen_present"]) == gate
    g.pop_snapshot("p3")
    e = g.get_edge("kenta", "ryo")
    assert (e.self_pronoun, e.target_pronoun) == expected
    assert (g.get_edge("new", "ryo") is None) == gate
    assert g.ledger_view()["frozen_present"] == []
    assert "PUSH" in g.events[0] and "depth=1" in g.events[0]
    assert "POP" in g.events[-1]
    g.pop_snapshot("p4")
    assert g.edges is present


def test_scoped_seeds_are_fresh_and_single_ledger_keeps_first():
    g = DRPG()
    rel = {"speaker": "kenta", "addressee": "ryo", "self": "tớ", "target": "cậu",
           "time": "flashback", "ja_terms": ["健太"]}
    g.seed_edge(rel)
    assert g.get_edge("kenta", "ryo") is None
    g.push_snapshot("p2")
    e = g.get_edge("kenta", "ryo")
    assert e.state_version == "flashback:p2"
    e.ja_terms.append("君")
    g.pop_snapshot("p3")
    assert g.get_edge("kenta", "ryo") is None
    g.push_snapshot("p4")
    assert g.get_edge("kenta", "ryo") is not e
    assert g.get_edge("kenta", "ryo").ja_terms == ["健太"]
    single = DRPG(timeline_gate=False)
    single.seed_edge(rel)
    single.seed_edge(dict(rel, self="tôi", target="anh", time="present"))
    assert single.get_edge("kenta", "ryo").self_pronoun == "tớ"
    assert len(single.seed_relations) == 2


def test_locks_override_ledger_persist_and_respect_scope():
    g = DRPG()
    g.seed_edge({"speaker": "kenta", "addressee": "ryo", "self": "tớ", "target": "cậu"})
    g.lock_pair("kenta", "ryo", "tôi", "anh")
    g.lock_pair("kenta", "ryo", "em", "anh", "flashback")
    d = decide(g, conf=0.1, time="return")
    assert (d.pair, d.source, d.confidence, d.evidence) == (("tôi", "anh"), "locked", 1.0, ["reader lock"])
    assert d.time_label == "present" and d.pair_text() == "tôi - anh"
    g.push_snapshot("p2")
    assert decide(g, time="flashback").pair == ("em", "anh")
    g.pop_snapshot("p3")
    assert decide(g).source == "locked"
    g.unlock_pair("kenta", "ryo")
    assert decide(g).source == "ledger"
    g.unlock_pair("kenta", "ryo")


@pytest.mark.parametrize("text,conf", [("姉ちゃん、ありがとう。", 0.5), ("", 0.95)])
def test_uncertain_inference_never_writes(text, conf):
    g = DRPG()
    d = decide(g, text, conf=conf)
    assert (d.pair, d.source, d.needs_review) == (("tôi", "bạn"), "neutral", True)
    assert d.evidence and not g.edges


def test_low_confidence_ledger_does_not_reinfer_or_mutate():
    g = DRPG()
    g.set_pair("kenta", "ryo", ("em", "anh"), "inferred", 0.5, "old", "present")
    before = g.snapshot_edges_view()
    d = decide(g, "姉ちゃん、ありがとう。")
    assert d.pair == ("tôi", "bạn") and d.needs_review
    assert g.snapshot_edges_view() == before


def test_kinship_writes_then_mirrors_before_casual():
    g = DRPG()
    d = decide(g, "姉ちゃん、ありがとう。")
    assert (d.pair, d.source, d.confidence) == (("em", "chị"), "inferred", 0.9)
    assert g.get_edge("kenta", "ryo").evidence == ["p1/b1: kinship:姉ちゃん"]
    reverse = decide(g, "健太、しっかりしなさい。", speaker="ryo", addressee="kenta")
    assert reverse.pair == ("chị", "em")
    assert decide(g).source == "ledger"


def test_keigo_and_casual_peers():
    g = DRPG()
    g.add_seed({"id": "ryo", "name_vi": "Ryo", "gender": "M", "age_group": "người lớn"})
    g.add_seed({"id": "kenta", "name_vi": "Kenta", "age_group": "người lớn"})
    assert decide(g, "涼さん、お久しぶりです。").pair == ("tôi", "anh")
    peers = DRPG()
    peers.add_seed({"id": "ryo", "name_vi": "Ryo", "age_group": "người lớn"})
    peers.add_seed({"id": "kenta", "name_vi": "Kenta", "age_group": "người lớn"})
    d = decide(peers, "健太、早く来いよ！", speaker="ryo", addressee="kenta")
    assert (d.pair, d.confidence) == (("tớ", "cậu"), 0.72)


def test_low_confidence_reverse_does_not_write():
    g = DRPG()
    g.set_pair("ryo", "kenta", ("em", "chị"), "inferred", 0.5, "old", "present")
    d = decide(g, "しっかりしなさい。")
    assert d.pair == ("tôi", "bạn") and d.needs_review
    assert g.get_edge("kenta", "ryo") is None


@pytest.mark.parametrize("speaker,addressee", [("narrator", "ryo"), (None, "ryo"), ("kenta", None)])
def test_narration_and_missing_participants(speaker, addressee):
    d = decide(DRPG(), speaker=speaker, addressee=addressee)
    assert d.pair is None and d.source == "none" and not d.needs_review
    assert d.confidence == 0.95 and d.pair_text() == ""


@pytest.mark.parametrize("text,gender,pair,conf", [
    ("先生、", "M", ("em", "thầy"), 0.85),
    ("先生、", "F", ("em", "cô"), 0.85),
    ("先生、", None, ("em", "thầy"), 0.6),
    ("先輩、", "M", ("em", "anh"), 0.8),
    ("先輩、", "F", ("em", "chị"), 0.8),
    ("先輩、", None, ("em", "anh"), 0.6),
    ("部長、", None, ("tôi", "trưởng phòng"), 0.85),
    ("社長、", None, ("tôi", "giám đốc"), 0.85),
    ("課長、", None, ("tôi", "trưởng nhóm"), 0.85),
    ("校長、", None, ("em", "thầy hiệu trưởng"), 0.85),
    ("ありがとうございます。", "F", ("tôi", "chị"), 0.75),
    ("ありがとうございます。", None, ("tôi", "bạn"), 0.5),
    ("俺だぞ！", None, ("tao", "mày"), 0.72),
])
def test_inference_rules(text, gender, pair, conf):
    from src.tiers.address_mapper import infer_pair
    node = EntityProfile("ryo", "Ryo", gender=gender)
    result = infer_pair(extract_cues(text), None, node, None)
    assert result[:2] == (pair, conf)


def test_mirror_confidence_age_mismatch_and_threshold_boundary():
    from src.tiers.address_mapper import infer_pair
    cues = extract_cues("健太、", ["健太"])
    adult = EntityProfile("a", "A", age_group="người lớn")
    child = EntityProfile("b", "B", age_group="trẻ em")
    assert infer_pair(cues, adult, child, None) == (("tớ", "cậu"), 0.5, "casual-peer")
    for pair in [("tớ", "cậu"), ("tao", "mày"), ("tôi", "bạn"), ("mình", "cậu")]:
        edge = RelationEdge("b", "a", *pair, confidence=0.9)
        assert infer_pair(cues, adult, child, edge) == (pair, 0.75, "mirror")
    g = DRPG()
    d = decide(g, "姉ちゃん、", conf=0.7)
    assert d.source == "inferred" and d.confidence == 0.7
    g.get_edge("kenta", "ryo").evidence.extend(["two", "three", "four"])
    d = decide(g, conf=0.7)
    assert d.source == "ledger" and d.evidence == ["two", "three", "four"]
