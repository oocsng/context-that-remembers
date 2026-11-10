"""Unit test gói ngữ cảnh dựng từ sổ xưng hô."""
from src.tiers.context_pack import build_context_pack
from src.tiers.t3_drpg import DRPG


def make_drpg():
    drpg = DRPG()
    drpg.add_seed({"id": "nana", "name_vi": "Nana", "self_ref_vi": "tớ", "voice": "hồn nhiên"})
    return drpg


def test_flashback_pack_has_label_cards_and_warning():
    pack = build_context_pack(make_drpg(), "p2", "flashback", ["nana"])
    assert pack.time_label == "flashback"
    assert any("Nana" in c for c in pack.character_cards)
    assert pack.warnings
    assert "[TIME] flashback" in pack.render_prompt_block()


def test_unknown_entity_is_skipped_and_present_has_no_warning():
    pack = build_context_pack(make_drpg(), "p1", "present", ["ghost"], address_lines=["b01 a -> b: tớ - cậu"])
    assert pack.character_cards == []
    assert pack.warnings == []
    assert pack.address_lines == ["b01 a -> b: tớ - cậu"]
