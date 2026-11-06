"""Tạo các trang ảnh tổng hợp cho chương demo (page_black.png, page_white.png).

Sử dụng numpy (với seed cố định 7) và PIL để tạo hai ảnh grayscale 827x1170.
Đảm bảo detect_flashback cho kết quả:
  - page_black.png: black_gutter_flag = True (ring_dark_ratio > 0.3, gutter_dark_ratio > 0.5)
  - page_white.png: black_gutter_flag = False
"""
from __future__ import annotations

from pathlib import Path
import sys

# Đảm bảo import được src khi chạy từ bất kỳ đâu
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import numpy as np
from PIL import Image

from src.data_model import Bubble, PageInput
from src.tiers.gutter import detect_flashback

WIDTH = 827
HEIGHT = 1170

PANELS = [
    (60, 60, 767, 400),
    (60, 440, 400, 1110),
    (440, 440, 767, 770),
    (440, 810, 767, 1110),
]


def render_page(bg_val: int, border_val: int, seed: int = 7) -> np.ndarray:
    """Tạo mảng 2D grayscale cho trang ảnh."""
    rng = np.random.default_rng(seed)
    arr = np.full((HEIGHT, WIDTH), bg_val, dtype=np.uint8)
    for x0, y0, x1, y1 in PANELS:
        # Viền panel 3px
        arr[y0:y1, x0:x1] = border_val
        # Texture ngẫu nhiên bên trong panel: 0 với xác suất 0.4, ngược lại 255
        inner_h = (y1 - 3) - (y0 + 3)
        inner_w = (x1 - 3) - (x0 + 3)
        texture = np.where(rng.random((inner_h, inner_w)) < 0.4, 0, 255).astype(np.uint8)
        arr[y0 + 3 : y1 - 3, x0 + 3 : x1 - 3] = texture
    return arr


def main() -> None:
    output_dir = Path("dataset/demo_flashback")
    output_dir.mkdir(parents=True, exist_ok=True)

    black_path = output_dir / "page_black.png"
    white_path = output_dir / "page_white.png"

    arr_black = render_page(bg_val=0, border_val=255)
    arr_white = render_page(bg_val=255, border_val=0)

    Image.fromarray(arr_black).save(black_path)
    Image.fromarray(arr_white).save(white_path)

    # Chạy kiểm tra bằng detect_flashback
    dummy_bubble = Bubble("b01", 0, 0, 10, 10, text_ja="ダミー")

    page_black = PageInput(
        page_id="D-black",
        source_title="Kenta demo (constructed)",
        image_file="demo_flashback/page_black.png",
        image_size={"w": WIDTH, "h": HEIGHT},
        reading_direction="RTL",
        bubbles=[dummy_bubble],
    )
    res_black = detect_flashback(page_black, "dataset")
    print(
        f"page_black.png -> ring_dark_ratio: {res_black.ring_dark_ratio:.4f}, "
        f"gutter_dark_ratio: {res_black.gutter_dark_ratio:.4f}, "
        f"black_gutter_flag: {res_black.black_gutter_flag}"
    )

    page_white = PageInput(
        page_id="D-white",
        source_title="Kenta demo (constructed)",
        image_file="demo_flashback/page_white.png",
        image_size={"w": WIDTH, "h": HEIGHT},
        reading_direction="RTL",
        bubbles=[dummy_bubble],
    )
    res_white = detect_flashback(page_white, "dataset")
    print(
        f"page_white.png -> ring_dark_ratio: {res_white.ring_dark_ratio:.4f}, "
        f"gutter_dark_ratio: {res_white.gutter_dark_ratio:.4f}, "
        f"black_gutter_flag: {res_white.black_gutter_flag}"
    )


if __name__ == "__main__":
    main()
