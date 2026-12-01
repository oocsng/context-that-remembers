"""The OpenMantra adapter: format conversion, oracle speakers, and one output line per box."""
import importlib.util
import json
from pathlib import Path

from src.data_model import TranslationResult

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("translate_openmantra", ROOT / "scripts" / "translate_openmantra.py")
tom = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tom)


class EchoPairTranslator:
    """Writes the address pair the pipeline chose, so the test sees what reached the translator."""
    def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
        return [TranslationResult(bubble_id=bid, vi_c1=" - ".join(decisions[bid].pair or ("",)),
                                  vi_c0="", chosen_pronouns=None, source="test") for bid in order]


def test_every_box_gets_a_line_and_speakers_reach_the_pipeline(tmp_path):
    book = "tencho_isoro"
    out = tom.translate([book], EchoPairTranslator(), "ledger", "gold", tmp_path)
    pages = json.loads(tom.GOLD.read_text(encoding="utf-8"))
    ids = {b["bubble_id"] for p in pages if p["book_title"] == book for b in p["bubbles"]}
    assert set(out) == ids
    assert any(line for line in out.values())  # speakers given -> some address pairs were decided


def test_no_speakers_means_no_pairs(tmp_path):
    out = tom.translate(["tencho_isoro"], EchoPairTranslator(), "ledger", "none", tmp_path)
    assert not any(out.values())


def test_character_tables_cover_the_speakers():
    pages = json.loads(tom.GOLD.read_text(encoding="utf-8"))
    for book in ("tojime_no_siora", "balloon_dream", "tencho_isoro", "boureisougi", "rasetugari"):
        chapter = tom.to_chapter(pages, book, "gold")
        ids = {e["id"] for e in chapter["entities"]}
        assert chapter["relations"]
        for rel in chapter["relations"]:
            assert rel["speaker"] in ids and rel["addressee"] in ids
            assert rel["self"] and rel["target"]
        speakers = {b["gold"]["speaker"] for p in pages if p["book_title"] == book
                    for b in p["bubbles"] if b["human_verified"] and b["gold"]["speaker"]}
        assert speakers <= ids


def test_table_makes_the_ledger_pick_a_pair_the_baseline_cannot(tmp_path):
    ledger = tom.translate(["tojime_no_siora"], EchoPairTranslator(), "ledger", "gold", tmp_path)
    assert "em - chị" in ledger.values() and "chị - em" in ledger.values()


def test_page_flashback_truth_follows_bubble_time():
    page = lambda *times: {"page_id": "p", "page_index": 0, "image_file": "x", "image_size": {},
                           "reading_direction": "RTL", "book_title": "b",
                           "bubbles": [{"bubble_id": f"b{i}", "reading_order": i, "bbox": [0, 0, 1, 1],
                                        "text_ja": "", "human_verified": False,
                                        "gold": {"speaker": "", "listener": "", "time": t}}
                                       for i, t in enumerate(times)]}
    truth = lambda *t: tom.to_chapter([page(*t)], "b", "gold")["pages"][0]["is_flashback_truth"]
    assert truth("present", "flashback") is True
    assert truth("present", "") is False
    assert truth("", "") is None
