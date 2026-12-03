"""Unit test Tier 4 — FIFO k, tóm tắt khi đầy, truy xuất đồ thị con."""
from src.data_model import DialogueUnit
from src.tiers.t3_drpg import DRPG
from src.tiers.t4_buffer import Tier4Buffer


def unit(i, page="p1", speaker="nana", pronoun=("tớ", "cậu"), new=False):
    return DialogueUnit(unit_id=f"u{i}", page_id=page, bubble_id=f"b{i}",
                        order_in_chapter=i, text_ja=f"ja{i}",
                        text_vi=f"Bản dịch số {i}", speaker=speaker,
                        addressee="sen", pronoun_pair=pronoun,
                        time_label="present", is_new_entity=new)


def test_fifo_evicts_oldest_first():
    buf = Tier4Buffer(k=3)
    for i in range(1, 4):
        assert buf.push(unit(i)) == []
    evicted = buf.push(unit(4))
    assert [u.unit_id for u in evicted] == ["u1"]
    assert [u.unit_id for u in buf.buffer] == ["u2", "u3", "u4"]


def test_summary_grows_on_eviction():
    drpg = DRPG()
    drpg.ensure_node("nana", "p1", "test")
    buf = Tier4Buffer(k=2)
    buf.push(unit(1)); buf.push(unit(2))
    evicted = buf.push(unit(3))
    assert evicted
    before = len(buf.summary)
    buf.summarize(evicted, drpg)
    assert len(buf.summary) > before
    assert "p1" in buf.summary  # có mốc trang


def test_context_pack_flashback_label_and_cards():
    drpg = DRPG()
    drpg.add_seed({"id": "nana", "name_vi": "Nana", "self_ref_vi": "tớ",
                   "voice": "hồn nhiên"})
    buf = Tier4Buffer(k=5)
    buf.push(unit(1))
    pack = buf.build_context_pack("p2", "flashback", ["nana"], drpg)
    assert pack.time_label == "flashback"
    assert any("Nana" in c for c in pack.character_cards)
    assert pack.warnings  # có cảnh báo giữ thì quá khứ
    assert "[TIME] flashback" in pack.render_prompt_block()


def test_recent_units_capped():
    buf = Tier4Buffer(k=20)
    for i in range(1, 11):
        buf.push(unit(i))
    pack = buf.build_context_pack("p1", "present", [], DRPG())
    assert len(pack.buffer_recent) <= 6


def test_summary_is_trimmed_on_entry_boundaries():
    from src.tiers.t4_buffer import MAX_SUMMARY_CHARS
    drpg = DRPG()
    drpg.ensure_node("nana", "p1", "test")
    buf = Tier4Buffer(k=1)
    for i in range(80):
        buf.summarize([unit(i, page=f"p{i}")], drpg)
    assert len(buf.summary) <= MAX_SUMMARY_CHARS and buf.summary.startswith("[p")
