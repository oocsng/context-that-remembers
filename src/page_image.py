"""Mở ảnh trang. Trang có thể là một nửa của ảnh trải đôi trong dataset/Manga109/images."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps

from .data_model import PageInput


def open_page_image(image_dir: str | Path, page: PageInput) -> Image.Image:
    """image_half "R"/"L" = cắt nửa phải/trái của ảnh trải đôi (manga đọc phải sang trái)."""
    im = Image.open(Path(image_dir) / page.image_file)
    # as the redraw sidecar decodes (its boxes must fit): it rotates JPEG and WebP only
    if im.format != "PNG" and im.getexif().get(274, 1) != 1:  # unrotated pages stay lazy: .size reads the header
        im = ImageOps.exif_transpose(im)
    if page.image_half:
        w, h = im.size
        im = im.crop((w // 2, 0, w, h) if page.image_half == "R" else (0, 0, w // 2, h))
    return im
