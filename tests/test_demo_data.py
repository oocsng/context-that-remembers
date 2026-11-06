"""Kiểm thử dữ liệu chương demo tự dựng (Task 4)."""
import json
from pathlib import Path
import pytest

from src.chapter import load_annotations
from src.tiers.gutter import detect_flashback


DEMO_JSON = Path("dataset/demo_flashback/annotations.json")
DATASET_DIR = Path("dataset")


def test_demo_json_loads_and_sequence():
    assert DEMO_JSON.exists(), "annotations.json của demo phải tồn tại"
    data = json.loads(DEMO_JSON.read_text(encoding="utf-8"))
    assert data["sequence"] == [f"D-{i:02d}" for i in range(1, 9)]
    assert len(data["pages"]) == 8
    page_ids = [p["page_id"] for p in data["pages"]]
    assert page_ids == data["sequence"]


def test_demo_images_exist_and_gutter_flags():
    data, pages = load_annotations(DEMO_JSON)
    assert len(pages) == 8

    black_flagged = []
    for p in pages:
        img_path = DATASET_DIR / p.image_file
        assert img_path.exists(), f"Ảnh {img_path} phải tồn tại"
        res = detect_flashback(p, DATASET_DIR)
        if res.black_gutter_flag:
            black_flagged.append(p.page_id)

    assert black_flagged == ["D-03", "D-04", "D-08"]


def test_address_gold_count():
    data = json.loads(DEMO_JSON.read_text(encoding="utf-8"))
    gold_count = 0
    total_bubbles = 0
    for p in data["pages"]:
        for b in p["bubbles"]:
            total_bubbles += 1
            if b.get("address_gold") is not None:
                gold_count += 1
                assert "self" in b["address_gold"]
                assert "target" in b["address_gold"]

    assert total_bubbles == 19
    assert gold_count == 18


def test_load_annotations_compatibility():
    data, pages = load_annotations(DEMO_JSON)
    assert len(pages) == 8
    # Kiểm tra bóng thoại của D-01 được đọc đúng
    d01 = pages[0]
    assert len(d01.bubbles) == 2
    assert d01.bubbles[0].bubble_id == "b01"
    assert d01.bubbles[0].text_ja == "先生、おはようございます！"
