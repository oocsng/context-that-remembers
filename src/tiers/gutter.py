"""Bộ dò gutter đen + cue lời thoại thời gian (đầu vào cho Context Stack Tier 3).

Cài đặt lại từ mô tả thí nghiệm trong proposal (Bảng 7):
  Bộ dò A (viền/ring): tỉ lệ điểm tối ở dải 4% mép trang.
  Bộ dò C (dải phân cách): dải hàng/cột ĐỒNG NHẤT (>=90% pixel cùng lớp tối
  hoặc cùng lớp trắng) bên trong vùng đã bỏ mép — proxy cho các dải gutter
  giữa panel; C = diện tích dải tối / tổng diện tích dải phân cách.
  Lưu ý thích nghi: XY-cut gốc tìm dải TRẮNG làm gutter nên không thể phát
  hiện gutter đen (tự mâu thuẫn); bản MVP đo dải đồng nhất BOTH lớp —
  ghi nhận trong official docs/mvp_finetune_log.md.
  Cờ đen = A > tau_a (0.3) VÀ C > tau_c (0.5) — theo quyết định thiết kế A+C.

Quyết định thiết kế quan trọng (proposal mục 4.3.3): KHÔNG kết luận hồi tưởng
chỉ từ độ sáng; cờ đen chỉ là tín hiệu gợi ý, kết hợp với cue lời thoại
("数年前…", "昔…"…) rồi tầng 3 mới push/pop ngăn xếp ngữ cảnh.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from ..data_model import Bubble, GutterResult, PageInput
from ..page_image import open_page_image

TAU_A = 0.30
TAU_C = 0.50
RING_FRAC = 0.04
DARK_THR = 100   # < 100/255 coi là tối
WHITE_THR = 200  # >= 200 coi là trắng
UNIFORM_FRAC = 0.90  # dải đồng nhất khi >=90% pixel cùng lớp

TIME_CUE_PATTERNS = [
    r"数年前", r"多年前", r"[0-9０-９]+年前", r"昔", r"あの頃|あのころ",
    r"当時", r"思い出", r"むかし", r"その日", r"あの日",
    r"[一二三四五六七八九十百]+年前", r"子供の頃|子どもの頃|小さい頃|幼い頃", r"かつて",
]

PRESENT_CUE_PATTERNS = [
    r"現在", r"そして今", r"今では", r"今や", r"現代", r"あれから",
]


def ring_dark_ratio(arr: np.ndarray) -> float:
    """Bộ dò A: dải 4% quanh mép trang."""
    h, w = arr.shape
    mx, my = max(1, int(w * RING_FRAC)), max(1, int(h * RING_FRAC))
    mask = np.zeros((h, w), dtype=bool)
    mask[:my, :] = True
    mask[-my:, :] = True
    mask[:, :mx] = True
    mask[:, -mx:] = True
    return float((arr[mask] < DARK_THR).mean())


def _axis_gutter_areas(frac_dark: np.ndarray, frac_white: np.ndarray,
                       cross_len: int, min_band: int) -> tuple[int, int, int]:
    """Diện tích dải phân cách trên một trục: run đồng nhất (tối/trắng) nằm
    GIỮA hai khối có mực (content). Trả về (diện_tích_tối, diện_tích_trắng, số dải)."""
    cls = []
    for d, w in zip(frac_dark, frac_white):
        if d >= UNIFORM_FRAC:
            cls.append("D")
        elif w >= UNIFORM_FRAC:
            cls.append("W")
        else:
            cls.append("C")  # có mực trộn lẫn — coi là nội dung panel
    n = len(cls)
    has_left = [False] * n
    seen = False
    for i in range(n):
        has_left[i] = seen
        if cls[i] == "C":
            seen = True
    has_right = [False] * n
    seen = False
    for i in range(n - 1, -1, -1):
        has_right[i] = seen
        if cls[i] == "C":
            seen = True

    dark_area = white_area = 0
    n_bands = 0
    i = 0
    while i < n:
        if cls[i] in ("D", "W"):
            j = i
            while j < n and cls[j] == cls[i]:
                j += 1
            length = j - i
            if has_left[i] and has_right[j - 1] and length >= min_band:
                if cls[i] == "D":
                    dark_area += length * cross_len
                else:
                    white_area += length * cross_len
                n_bands += 1
            i = j
        else:
            i += 1
    return dark_area, white_area, n_bands


def gutter_band_score(arr: np.ndarray) -> tuple[float, int]:
    """Bộ dò C: dải phân cách đồng nhất — trả về (tỉ lệ diện tích tối, số dải).

    Dải hàng/cột đồng nhất (>= UNIFORM_FRAC pixel cùng lớp tối hoặc trắng)
    được tính là gutter khi nằm giữa hai khối có mực; bỏ dải 4% mép trang
    (việc của bộ dò A).
    """
    h, w = arr.shape
    mx, my = max(1, int(w * RING_FRAC)), max(1, int(h * RING_FRAC))
    inner = arr[my:h - my, mx:w - mx] if (h - my > my and w - mx > mx) else arr
    dark = inner < DARK_THR
    white = inner >= WHITE_THR
    ih, iw = inner.shape
    min_band = max(2, int(0.01 * min(ih, iw)))

    d_rows, w_rows, nr = _axis_gutter_areas(dark.mean(axis=1), white.mean(axis=1),
                                            iw, min_band)
    d_cols, w_cols, nc = _axis_gutter_areas(dark.mean(axis=0), white.mean(axis=0),
                                            ih, min_band)
    dark_area = d_rows + d_cols
    total = dark_area + w_rows + w_cols
    if total == 0:
        return 0.0, nr + nc
    return float(dark_area / total), nr + nc


def detect_time_cues(bubbles: list[Bubble]) -> list[str]:
    cues: list[str] = []
    for b in bubbles:
        for pat in TIME_CUE_PATTERNS:
            m = re.search(pat, b.text_ja)
            if m:
                cues.append(f"{b.bubble_id}: {m.group(0)}")
    return cues


_ratios: dict[tuple, tuple[float, float]] = {}  # replays and the two runners read every page again


def _image_ratios(image_dir: str | Path, page: PageInput, img_path: Path) -> tuple[float, float]:
    """(A, C) of the page image; keyed by mtime and size too, so a rewritten file is read again."""
    st = img_path.stat()
    key = (str(img_path), page.image_half, st.st_mtime_ns, st.st_size)
    if key not in _ratios:
        im = open_page_image(image_dir, page).convert("L")
        im.thumbnail((500, 500))
        arr = np.asarray(im)
        _ratios[key] = (ring_dark_ratio(arr), gutter_band_score(arr)[0])
    return _ratios[key]


def detect_flashback(page: PageInput, image_dir: str | Path) -> GutterResult:
    """Chạy bộ dò A + C trên ảnh thật (nếu có) và quét cue lời thoại."""
    a_ratio, c_ratio = 0.0, 0.0
    img_path = Path(image_dir) / page.image_file
    if img_path.exists():
        a_ratio, c_ratio = _image_ratios(image_dir, page, img_path)
    black_flag = a_ratio > TAU_A and c_ratio > TAU_C
    cues = detect_time_cues(page.bubbles)
    return GutterResult(
        page_id=page.page_id,
        ring_dark_ratio=round(a_ratio, 4),
        gutter_dark_ratio=round(c_ratio, 4),
        black_gutter_flag=black_flag,
        time_cues=cues,
        flashback_flag=black_flag or bool(cues),
    )
