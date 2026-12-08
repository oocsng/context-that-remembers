import json

from src.openmantra import GOLD, to_chapter
from src.web.series import build_registry
from tests.conftest import MANGA109


def test_registry_lists_all_series_with_flags_from_data(tmp_path):
    reg = build_registry(tmp_path)
    assert [s.group for s in reg.values()].count("OpenMantra") == 5
    assert [s.group for s in reg.values()].count("Manga109") == (5 if MANGA109 else 0)
    om = [s.id for s in reg.values() if s.group == "OpenMantra"]
    assert om == ["tojime_no_siora", "balloon_dream", "tencho_isoro", "boureisougi", "rasetugari"]  # all labelled: gold order
    manga109 = {"BurariTessenTorimonocho", "Hamlet", "PrismHeart", "UchiNoNyan'sDiary", "YumeNoKayoiji"} if MANGA109 else set()
    assert {s.id for s in reg.values() if s.translatable} == {
        "tojime_no_siora", "tencho_isoro", "balloon_dream", "boureisougi", "rasetugari"} | manga109
    assert {s.id for s in reg.values() if s.address_gold} == {
        "tojime_no_siora", "tencho_isoro", "balloon_dream", "boureisougi", "rasetugari"}
    assert not MANGA109 or reg["UchiNoNyan'sDiary"].flashback_labels
    assert not reg["tojime_no_siora"].flashback_labels
    assert reg["tojime_no_siora"].title == "Tojime no siora" and reg["tojime_no_siora"].pages == 46


def test_web_chapter_holds_the_two_balloons_of_page_008_but_the_eval_chapter_does_not(tmp_path):
    reg = build_registry(tmp_path)
    page = next(p for p in json.loads(reg["tojime_no_siora"].path.read_text(encoding="utf-8"))["pages"]
                if p["page_id"] == "OM-tojime_no_siora-008")
    by_id = {b["bubble_id"]: b for b in page["bubbles"]}
    assert by_id["tojime_no_siora-008-02"]["ja"].endswith("少々重め")
    assert by_id["tojime_no_siora-008-02b"]["ja"] == "スリーサイズは..."
    assert by_id["tojime_no_siora-008-02b"]["speaker"] == by_id["tojime_no_siora-008-02"]["speaker"]
    assert len(page["bubbles"]) == 17
    scored = next(p for p in to_chapter(json.loads(GOLD.read_text(encoding="utf-8")), "tojime_no_siora", "gold")["pages"]
                  if p["page_id"] == "OM-tojime_no_siora-008")
    assert len(scored["bubbles"]) == 16  # the scored gold and the eval chapter keep one row
