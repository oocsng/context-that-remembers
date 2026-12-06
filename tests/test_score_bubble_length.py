import json

import pytest

from scripts.score_bubble_length import load_bubbles, load_translations, score


def test_saved_results_match_bubbles_by_page_when_ids_repeat(tmp_path):
    annotations = tmp_path / "annotations.json"
    annotations.write_text(json.dumps({"pages": [
        {"page_id": page_id, "bubbles": [{"bubble_id": "b01", "bbox": {"x": 0, "y": 0, "w": size, "h": size}}]}
        for page_id, size in [("p1", 100), ("p2", 50)]
    ]}), encoding="utf-8")
    results = tmp_path / "results.json"
    text = "Dòng dịch dài vừa phải."
    results.write_text(json.dumps({"pages": {
        page_id: {"translations": [{"bubble_id": "b01", "vi_c1": text}]}
        for page_id in ("p1", "p2")
    }}), encoding="utf-8")

    bubbles = load_bubbles(annotations)
    counts = score(load_translations(results), bubbles)
    assert (counts["provided"], counts["fit"], counts["overflow"], counts["fit_rate"]) == (2, 1, 1, 0.5)
    assert counts["overflow_details"][0]["page_id"] == "p2"
    with pytest.raises(ValueError, match="used on multiple pages"):
        score({(None, "b01"): text}, bubbles)
