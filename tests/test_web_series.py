from src.web.series import build_registry


def test_registry_lists_all_series_with_flags_from_data(tmp_path):
    reg = build_registry(tmp_path)
    assert [s.group for s in reg.values()].count("OpenMantra") == 5
    assert [s.group for s in reg.values()].count("Manga109") == 5
    om = [s.id for s in reg.values() if s.group == "OpenMantra"]
    assert om == ["tojime_no_siora", "balloon_dream", "tencho_isoro", "boureisougi", "rasetugari"]  # all labelled: gold order
    assert {s.id for s in reg.values() if s.translatable} == {
        "tojime_no_siora", "tencho_isoro", "balloon_dream", "boureisougi", "rasetugari",
        "BurariTessenTorimonocho", "Hamlet",
        "PrismHeart", "UchiNoNyan'sDiary", "YumeNoKayoiji"}
    assert {s.id for s in reg.values() if s.address_gold} == {
        "tojime_no_siora", "tencho_isoro", "balloon_dream", "boureisougi", "rasetugari"}
    assert reg["UchiNoNyan'sDiary"].flashback_labels and not reg["tojime_no_siora"].flashback_labels
    assert reg["tojime_no_siora"].title == "Tojime no siora" and reg["tojime_no_siora"].pages == 46
