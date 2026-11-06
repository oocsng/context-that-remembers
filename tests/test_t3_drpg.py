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
    politeness_before = edge_before.politeness

    # Vào hồi tưởng: push snapshot rồi "biến thiên" trong hồi tưởng.
    g.push_snapshot("p5")
    edge = g.get_edge("sen", "nana")
    edge.politeness = "kính trọng (đổi trong hồi tưởng)"  # đột biến không đáng tin
    g.pop_snapshot("p7")

    assert g.get_edge("sen", "nana").politeness == politeness_before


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
