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
    h_img = page.image_size["h"]
    w_img = page.image_size["w"]

    margin_cols: list[Bubble] = []
    normal: list[Bubble] = []
    for b in page.bubbles:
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

    reverse = page.reading_direction == "RTL"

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
