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
