"""The two gold sets: shape, images, candidate filter, label-safe rebuilds and CSV round trips."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLASHBACK = ROOT / "dataset" / "Manga109" / "flashback_gold.json"
ADDRESS = ROOT / "dataset" / "openmantra" / "address_gold.json"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gold = _load("build_gold_sets", ROOT / "scripts" / "build_gold_sets.py")
tool = _load("manage_benchmark", ROOT / "tools" / "manage_benchmark.py")


def test_flashback_set_is_5_series_by_40_pages_with_images():
    pages = json.loads(FLASHBACK.read_text(encoding="utf-8"))
    per_series = {}
    for p in pages:
        per_series[p["book_title"]] = per_series.get(p["book_title"], 0) + 1
        assert (ROOT / "dataset" / p["image_file"]).exists(), p["page_id"]
        if p["selected_by"] != "original":
            assert p["is_flashback"] is None  # new pages stay unlabelled until a person decides
    assert set(per_series) == set(gold.FLASHBACK_SERIES) and set(per_series.values()) == {40}


def test_address_set_covers_openmantra_and_images_exist():
    pages = json.loads(ADDRESS.read_text(encoding="utf-8"))
    assert len(pages) == 214
    assert all((ROOT / "dataset" / p["image_file"]).exists() for p in pages)
    assert any(b["candidate"] for p in pages for b in p["bubbles"])


def test_candidate_filter_catches_address_without_english_pronoun():
    assert gold.candidate_reasons("部長、確認をお願いします。", "Please check this, chief.") == ["ja_cue"]
    assert gold.candidate_reasons("お姉ちゃん、手をつないで。", "Sis, hold hands.") == ["ja_cue"]
    assert gold.candidate_reasons("健太くん、ありがとう。", "Thanks, Kenta.") == ["ja_cue"]
    assert gold.candidate_reasons("雨だ。", "It's raining.") == []
    assert "en_pronoun" in gold.candidate_reasons("待ってる。", "I'll wait here.")


def test_rebuilding_address_set_keeps_labels(tmp_path, monkeypatch):
    target = tmp_path / "address_gold.json"
    monkeypatch.setattr(gold, "ADDRESS", target)
    pages = gold.build_address()
    box = pages[0]["bubbles"][0]
    box["gold"]["address_terms"] = ["chị"]
    box["human_verified"] = True
    target.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    again = gold.build_address()
    assert again[0]["bubbles"][0]["gold"]["address_terms"] == ["chị"]
    assert again[0]["bubbles"][0]["human_verified"] is True


def test_flashback_csv_round_trip_keeps_unlabelled_pages_empty(tmp_path):
    js, cs = tmp_path / "f.json", tmp_path / "f.csv"
    pages = json.loads(FLASHBACK.read_text(encoding="utf-8"))
    js.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    tool.export_json_to_csv(str(js), str(cs))
    tool.import_csv_to_json(str(cs), str(js))
    after = {p["page_id"]: p["is_flashback"] for p in json.loads(js.read_text(encoding="utf-8"))}
    assert after == {p["page_id"]: p["is_flashback"] for p in pages}


def test_address_csv_round_trip_parses_lists(tmp_path):
    js, cs = tmp_path / "a.json", tmp_path / "a.csv"
    pages = json.loads(ADDRESS.read_text(encoding="utf-8"))
    pages[0]["bubbles"][0]["gold"].update(address_terms=["chị", "chị ơi"], needs_context=True)
    js.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    tool.export_address_csv(str(js), str(cs))
    tool.import_address_csv(str(cs), str(js))
    g = json.loads(js.read_text(encoding="utf-8"))[0]["bubbles"][0]["gold"]
    assert g["address_terms"] == ["chị", "chị ơi"] and g["needs_context"] is True


def test_manga109dialog_speakers_are_sourced_and_cover_most_bubbles():
    bubbles = [b for p in json.loads(FLASHBACK.read_text(encoding="utf-8")) for b in p["bubbles"]]
    filled = [b for b in bubbles if b.get("speaker_source") == "manga109dialog"]
    assert len(filled) / len(bubbles) > 0.75
    assert all(b["pronoun_ground_truth"]["speaker"] for b in filled)


def test_covering_speaker_needs_most_of_the_box_inside_an_old_box():
    old = [((0, 0, 100, 100), "Ayumi")]
    assert gold._covering_speaker((10, 10, 50, 50), old) == "Ayumi"     # fully inside
    assert gold._covering_speaker((80, 80, 180, 180), old) is None      # 4% overlap


def test_drafts_are_marked_and_unverified():
    boxes = [b for p in json.loads(ADDRESS.read_text(encoding="utf-8")) for b in p["bubbles"]]
    drafted = [b for b in boxes if b.get("drafted_by")]
    assert drafted, "expected AI-drafted rows"
    assert all(not b["human_verified"] for b in drafted)   # a person must confirm each one
    assert all(b["candidate"] and b["gold"]["speaker"] for b in drafted)


def test_every_flashback_bubble_has_the_label_fields():
    for p in json.loads(FLASHBACK.read_text(encoding="utf-8")):
        for b in p["bubbles"]:
            assert "is_narration" in b and "time" in b, (p["page_id"], b["bubble_id"])
