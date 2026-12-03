"""Unit test Tier 3 — DRPG: nhân vật lạ, đóng băng hồi tưởng, push/pop ngữ cảnh."""
from src.data_model import Bubble, GutterResult, PageInput, SpeakerAssignment
from src.tiers.t3_drpg import DRPG


def make_page(page_id="p1", pairs=None):
    pairs = pairs or []
    bubbles = [Bubble(f"b{i+1}", 10 * i, 10, 50, 50, text_ja="")
               for i in range(len(pairs))]
    assigns = [SpeakerAssignment(b.bubble_id, spk, adr, 0.9, "annotation")
               for b, (spk, adr) in zip(bubbles, pairs)]
    return PageInput(page_id=page_id, source_title="t", image_file="",
                     image_size={"w": 800, "h": 1200},
                     reading_direction="RTL", bubbles=bubbles), assigns


def gutter(flag=False, pid="p1"):
    return GutterResult(page_id=pid, ring_dark_ratio=0.9 if flag else 0.0,
                        gutter_dark_ratio=0.9 if flag else 0.0,
                        black_gutter_flag=flag, time_cues=[], flashback_flag=flag)


def test_unknown_entity_provisional_no_gender_guess():
    g = DRPG()
    page, assigns = make_page(pairs=[("stranger", "nana", )])
    g.ensure_node("nana", "p1", "seed")
    info = g.ingest_page(page, [a.bubble_id for a in assigns], assigns,
                         gutter(False), flashback_active=False)
    node = g.nodes["stranger"]
    assert node.provisional is True
    assert node.gender is None  # không ép đoán khi thiếu bằng chứng
    assert "stranger" in info["new_entities"]


def test_yakuwarigo_selfref_is_gender_evidence():
    from src.tiers.t2_speaker import infer_gender_evidence
    assert infer_gender_evidence("あたしはナナ")[0] == "F"
    assert infer_gender_evidence("俺の名はノラボス")[0] == "M"
    assert infer_gender_evidence("こんにちは") is None


def test_flashback_freeze_and_pop_restores_edge():
    g = DRPG()
    g.seed_edge({"speaker": "sen", "addressee": "nana", "self": "tao", "target": "mày"})
    edge_before = g.get_edge("sen", "nana")
    # Sổ hiện tại bị ẩn; mọi cạnh tạm bị bỏ khi thoát hồi tưởng.
    g.push_snapshot("p5")
    assert g.get_edge("sen", "nana") is None
    g.set_pair("sen", "nana", ("em", "chị"), "inferred", 0.9, "p5/b1", "flashback")
    g.pop_snapshot("p7")
    assert g.get_edge("sen", "nana") is edge_before
    assert (edge_before.self_pronoun, edge_before.target_pronoun) == ("tao", "mày")
    assert edge_before.evidence == ["seed: annotation nhóm"]


def test_new_edge_in_flashback_kept_but_tagged():
    g = DRPG()
    page, assigns = make_page("p6", pairs=[("sen", "nora_boss")])
    g.ingest_page(page, [a.bubble_id for a in assigns], assigns,
                  gutter(True, "p6"), flashback_active=True)
    edge = g.get_edge("sen", "nora_boss")
    assert edge is not None
    assert edge.state_version.startswith("flashback")


def test_mention_updates_last_seen():
    g = DRPG()
    g.add_seed({"id": "nana", "name_vi": "Nana", "name_ja": "ナナ"})
    page, assigns = make_page("p2", pairs=[("sen", None)])
    page.bubbles[0].text_ja = "ナナ！出てきなさい"
    g.ensure_node("sen", "p2", "test")
    g.ingest_page(page, ["b1"], assigns, gutter(False), False)
    assert g.nodes["nana"].last_seen == "p2"
    assert g.nodes["nana"].mention_count == 1  # 0 (seed) + 1 lần nhắc tên


def test_observed_terms_and_ledger_views_are_isolated():
    g = DRPG()
    g.seed_edge({"speaker": "sen", "addressee": "nana", "time": "any", "ja_terms": ["先生"]})
    original = g.get_edge("sen", "nana")
    g.push_snapshot("p2")
    page, assigns = make_page("p2", pairs=[("sen", "nana"), ("new", "nana")])
    g.ingest_page(page, ["b1", "b2"], assigns, gutter(True), True,
                  observed_terms={"b1": ["先生", "君"], "b2": ["あなた"]})
    assert original.ja_terms == ["先生"]
    assert g.get_edge("sen", "nana").ja_terms == ["先生", "君"]
    e = g.get_edge("new", "nana")
    assert (e.source, e.time_scope, e.confidence) == ("observed", "flashback", 0.9)
    view = g.ledger_view()
    assert view["active"] == g.snapshot_edges_view()
    assert view["active"][1]["ja_terms"] == ["あなた"]
    assert view["frozen_present"][0]["ja_terms"] == ["先生"]
    assert "(observed)" in e.render() and "[p2/b2]" in e.render()
    g.push_snapshot("p3")
    assert g.present_ledger()[("sen", "nana")] is original
    g.pop_snapshot("p4")
    assert g.get_edge("new", "nana") is e
    g.pop_snapshot("p5")
    assert g.get_edge("new", "nana") is None


def test_a_table_row_from_the_other_time_is_the_fallback_but_never_enters_the_ledger():
    from src.tiers.address_cues import extract_cues
    from src.tiers.address_mapper import decide_address
    g = DRPG()
    g.seed_edge({"speaker": "tsubame", "addressee": "suzume", "self": "chị", "target": "em", "time": "flashback"})
    g.seed_edge({"speaker": "a", "addressee": "b", "self": "tôi", "target": "bạn", "time": "present"})
    assert g.get_edge("tsubame", "suzume") is None              # the gate and Algorithm 1 see what they saw before
    d = decide_address(g, "p1", "b1", "tsubame", "suzume", extract_cues("分かっているでしょう?"), "present", 0.9)
    assert (d.pair, d.source, d.confidence) == (("chị", "em"), "ledger", 0.75)  # not keigo's "tôi - chị"
    assert g.get_edge("tsubame", "suzume") is None
    assert g.table_fallback("x", "y") is None


def test_card_names_a_gender_only_when_known():
    from src.tiers.t3_drpg import EntityProfile
    assert "giới tính: nữ" in EntityProfile("a", "A", gender="F").card()
    assert "giới tính: nam" in EntityProfile("a", "A", gender="M").card()
    assert "giới tính" not in EntityProfile("a", "A", gender="?").card()  # neutral 私 is no evidence


def test_a_present_row_never_stands_in_inside_a_flashback():
    from src.tiers.address_cues import extract_cues
    from src.tiers.address_mapper import decide_address
    g = DRPG()
    g.seed_edge({"speaker": "tsubame", "addressee": "suzume", "self": "chị", "target": "em", "time": "present"})
    g.push_snapshot("p9")  # a flashback with no row of its own for this pair
    d = decide_address(g, "p9", "b1", "tsubame", "suzume", extract_cues("分かっているでしょう?"), "flashback", 0.9)
    assert d.source != "ledger" and d.pair != ("chị", "em")
