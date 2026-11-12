"""Mọi trang trong annotation phải mở được ảnh, và bóng thoại nằm gọn trong ảnh đó."""
from pathlib import Path

import pytest

from src.chapter import load_annotations
from src.page_image import open_page_image

ROOT = Path(__file__).resolve().parent.parent
MVP = ROOT / "dataset" / "Manga109" / "annotations_mvp.json"
DEMO = ROOT / "dataset" / "demo_flashback" / "annotations.json"


@pytest.mark.parametrize("ann", [MVP, DEMO], ids=["manga109", "demo"])
def test_page_images_exist_and_contain_bubbles(ann):
    _, pages = load_annotations(ann)
    for page in pages:
        im = open_page_image(ROOT / "dataset", page)
        for b in page.bubbles:
            assert b.x + b.w <= im.width and b.y + b.h <= im.height, (page.page_id, b.bubble_id)


def test_manga109_pages_come_from_dataset_images():
    _, pages = load_annotations(MVP)
    assert all(p.image_file.startswith("Manga109/images/") for p in pages)
    half = next(p for p in pages if p.page_id == "MN109-01")
    assert open_page_image(ROOT / "dataset", half).size == (827, 1170)
