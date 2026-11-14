"""Tier 1 — Thứ tự đọc (reading order): phân cụm panel + phải-sang-trái.

Phiên bản đơn giản hóa của "panel-first DAG + topo sort" trong Plan B:
  1. Tách cột chú thích mép (margin column) — hộp cao > 50% trang và hẹp < 15% trang.
  2. Phân cụm các hộp còn lại theo giao đoạn dọc (single-linkage, ngưỡng 0.3*min(h)).
  3. Xếp cụm theo độ cao; cột mép chèn theo tung độ tâm.
  4. Trong cụm: xếp phải sang trái (manga Nhật) theo -tâm_x.

Baseline so sánh: `naive_order` giữ cách sort (-x, y) từng dùng trong
scripts/mock_pipeline_test.py — dùng đo Kendall τ để thấy lợi ích của phân cụm panel.
"""
from __future__ import annotations

from ..data_model import Bubble, PageInput

MARGIN_COL_H_FRAC = 0.50   # hộp cao hơn 50% chiều cao trang => ứng viên cột mép
MARGIN_COL_W_FRAC = 0.15   # và hẹp hơn 15% chiều rộng trang
OVERLAP_MIN_FRAC = 0.30    # hộp nhập cụm khi giao đoạn dọc >= 30% chiều cao nhỏ hơn


def _cy(b: Bubble) -> float:
    return b.y + b.h / 2


def _cx(b: Bubble) -> float:
    return b.x + b.w / 2


def naive_order(bubbles: list[Bubble]) -> list[str]:
    """Baseline cũ: sort toàn trang theo (-x, y) — bỏ qua ranh giới panel."""
    ordered = sorted(bubbles, key=lambda b: (-_cx(b), b.y))
    return [b.bubble_id for b in ordered]


def compute_reading_order(page: PageInput) -> list[str]:
    """Panel trước (nếu có khung tranh), rồi bóng thoại trong từng vùng panel."""
    reverse = page.reading_direction == "RTL"
    if not page.frames:
        return _order_bubbles(page.bubbles, page.image_size, reverse)
    regions = order_panels(page.frames, page.image_size, reverse)
    panels = [f for region in regions for f in region]
    region_of = [i for i, region in enumerate(regions) for _ in region]
    groups: list[list[Bubble]] = [[] for _ in regions]
    for b in page.bubbles:
        groups[region_of[_best_panel(b, panels)]].append(b)
    return [bid for g in groups for bid in _order_bubbles(g, page.image_size, reverse)]


def _box(f) -> tuple[float, float, float, float]:
    return f["x"], f["y"], f["x"] + f["w"], f["y"] + f["h"]


def _best_panel(b: Bubble, panels: list[dict]) -> int:
    """Panel phủ bóng thoại nhiều nhất; không phủ thì panel có tâm gần nhất."""
    bx0, by0, bx1, by1 = b.x, b.y, b.x + b.w, b.y + b.h
    def overlap(f):
        x0, y0, x1, y1 = _box(f)
        return max(0, min(bx1, x1) - max(bx0, x0)) * max(0, min(by1, y1) - max(by0, y0))
    def dist(f):
        x0, y0, x1, y1 = _box(f)
        return ((x0 + x1) / 2 - _cx(b)) ** 2 + ((y0 + y1) / 2 - _cy(b)) ** 2
    scores = [overlap(f) for f in panels]
    if max(scores) > 0:
        return scores.index(max(scores))
    return min(range(len(panels)), key=lambda i: dist(panels[i]))


CUT_TOLERANCE_FRAC = 0.03  # khung tranh vẽ tay hay lấn nhau vài pixel; vẫn coi là có khe cắt


def order_panels(frames: list[dict], size: dict, reverse: bool = True) -> list[list[dict]]:
    """Các vùng panel theo thứ tự đọc. Trang đôi: trang phải trước (RTL); trong trang: XY-cut đệ quy.

    Một vùng là một panel, hoặc nhóm panel chồng lấn không cắt rời được (panel lồng, khung lệch);
    bóng thoại trong một vùng nhiều panel được xếp như khi không có khung.
    """
    tol = CUT_TOLERANCE_FRAC * max(size["w"], size["h"])
    if size["w"] > size["h"]:  # ảnh trải đôi: tách theo gáy sách
        mid = size["w"] / 2
        right = [f for f in frames if f["x"] + f["w"] / 2 >= mid]
        left = [f for f in frames if f["x"] + f["w"] / 2 < mid]
        first, second = (right, left) if reverse else (left, right)
        return _xy_cut(first, reverse, tol) + _xy_cut(second, reverse, tol)
    return _xy_cut(frames, reverse, tol)


def _xy_cut(frames: list[dict], reverse: bool, tol: float) -> list[list[dict]]:
    """Cắt ngang trước (trên rồi dưới), không được thì cắt dọc (phải rồi trái với RTL)."""
    if len(frames) <= 1:
        return [list(frames)] if frames else []
    for axis in ("y", "x"):
        lo, hi = (1, 3) if axis == "y" else (0, 2)
        spans = sorted((_box(f)[lo], _box(f)[hi]) for f in frames)
        reach = spans[0][1]
        for start, end in spans[1:]:
            if start >= reach - tol:
                cut = (reach + start) / 2
                a = [f for f in frames if (_box(f)[lo] + _box(f)[hi]) / 2 < cut]
                b = [f for f in frames if (_box(f)[lo] + _box(f)[hi]) / 2 >= cut]
                if a and b:
                    if axis == "x" and reverse:
                        a, b = b, a
                    return _xy_cut(a, reverse, tol) + _xy_cut(b, reverse, tol)
            reach = max(reach, end)
    return [list(frames)]


def _order_bubbles(bubbles: list[Bubble], size: dict, reverse: bool) -> list[str]:
    h_img = size["h"]
    w_img = size["w"]

    margin_cols: list[Bubble] = []
    normal: list[Bubble] = []
    for b in bubbles:
        if b.h > MARGIN_COL_H_FRAC * h_img and b.w < MARGIN_COL_W_FRAC * w_img:
            margin_cols.append(b)
        else:
            normal.append(b)

    # Phân cụm theo giao đoạn dọc (single-linkage).
    normal.sort(key=lambda b: b.y)
    clusters: list[list[Bubble]] = []
    for b in normal:
        placed = False
        for cl in clusters:
            lo = min(m.y for m in cl)
            hi = max(m.y + m.h for m in cl)
            overlap = min(hi, b.y + b.h) - max(lo, b.y)
            min_h = min(min(m.h for m in cl), b.h)
            if overlap >= OVERLAP_MIN_FRAC * min_h:
                cl.append(b)
                placed = True
                break
        if not placed:
            clusters.append([b])

    def within_key(b: Bubble) -> float:
        return -_cx(b) if reverse else _cx(b)

    def cluster_top(cl: list[Bubble]) -> float:
        return min(m.y for m in cl)

    # Các cụm panel + cột mép cùng xếp theo "đỉnh" của chúng; cột mép dùng
    # tung độ tâm làm mỏ neo (cột chú thích đọc sau các panel ngang phần trên).
    items: list[tuple[float, list[Bubble]]] = [(cluster_top(cl), cl) for cl in clusters]
    items += [(_cy(col), [col]) for col in margin_cols]
    items.sort(key=lambda t: t[0])

    result: list[str] = []
    for _top, group in items:
        result.extend(b.bubble_id for b in sorted(group, key=within_key))
    return result


def kendall_tau(seq_truth: list[str], seq_pred: list[str]) -> float:
    """Kendall τ (tau-a) giữa hai hoán vị của cùng một tập id."""
    assert sorted(seq_truth) == sorted(seq_pred), "hai dãy phải chứa cùng tập id"
    n = len(seq_truth)
    if n < 2:
        return 1.0
    rank_t = {v: i for i, v in enumerate(seq_truth)}
    discordant = 0
    for i in range(n):
        for j in range(i + 1, n):
            a, b = seq_pred[i], seq_pred[j]
            if (rank_t[a] - rank_t[b]) * (i - j) < 0:
                discordant += 1
    return 1.0 - 2.0 * discordant / (n * (n - 1) / 2)
