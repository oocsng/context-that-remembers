"""Mọi trang trong annotation phải mở được ảnh, và bóng thoại nằm gọn trong ảnh đó."""
from pathlib import Path

import pytest
from PIL import Image

from src.chapter import load_annotations
from src.data_model import PageInput
from src.page_image import open_page_image

ROOT = Path(__file__).resolve().parent.parent
MVP = ROOT / "dataset" / "Manga109" / "annotations_mvp.json"
DEMO = ROOT / "dataset" / "demo_flashback" / "annotations.json"


@pytest.mark.parametrize("ann", [pytest.param(MVP, marks=pytest.mark.manga109), DEMO], ids=["manga109", "demo"])
def test_page_images_exist_and_contain_bubbles(ann):
    _, pages = load_annotations(ann)
    for page in pages:
        im = open_page_image(ROOT / "dataset", page)
        for b in page.bubbles:
            assert b.x + b.w <= im.width and b.y + b.h <= im.height, (page.page_id, b.bubble_id)


@pytest.mark.manga109
def test_manga109_pages_come_from_dataset_images():
    _, pages = load_annotations(MVP)
    assert all(p.image_file.startswith("Manga109/images/") for p in pages)
    half = next(p for p in pages if p.page_id == "MN109-01")
    assert open_page_image(ROOT / "dataset", half).size == (827, 1170)


# the boxes come from the sidecar, which rotates a JPEG or WebP by EXIF and leaves a PNG as stored
@pytest.mark.parametrize("ext, half, size", [("jpg", None, (400, 300)), ("jpg", "R", (200, 300)),
                                             ("webp", None, (400, 300)), ("png", None, (300, 400))])
def test_exif_orientation_matches_the_sidecar(tmp_path, ext, half, size):
    exif = Image.Exif()
    exif[274] = 6  # Orientation: rotate 90 degrees clockwise to display
    Image.new("RGB", (300, 400), "white").save(tmp_path / f"photo.{ext}", exif=exif)
    page = PageInput("p", "t", f"photo.{ext}", {}, "RTL", [], image_half=half)
    assert open_page_image(tmp_path, page).size == size
